# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# Portions of this file derive from the goonvif project, now use-go/onvif,
# originally distributed under the MIT License, see LICENSE.MIT,
# Copyright (c) 2018 Yakovlev Dmitry, Zhorzh Palanjyan, Crazybber.
#
# SPDX-License-Identifier: MIT

"""The SOAP client underneath everything else.

:meth:`Client.call_method` marshals a request dataclass, wraps it in a SOAP 1.2 envelope,
signs it with a WS-Security UsernameToken and POSTs it; :func:`read_and_parse` turns the
reply back into a dataclass or into an error naming the operation and, when the device sent
one, the ``ter:`` subcode of its fault.

The trap to know before adding anything here: ``call_method`` chooses the service endpoint
from the Python *package* the request class lives in. So the package names ``device``,
``media``, ``ptz`` and ``event`` are entries in a routing table rather than organisation, and
renaming one silently routes its calls to no endpoint at all -- which is what
tests/test_routing.py exists to catch. A new service package is named after its ONVIF
endpoint. One request type may override the choice by implementing ``wsa_to``, and only the
event service does.

Like every package below sdk, this one raises errors and logs nothing.
"""

from __future__ import annotations

import dataclasses
import datetime as _dt
import re
import sys
import threading
from typing import Any, Optional, Protocol, runtime_checkable

from .. import context as gocontext
from .. import etree, goxml, gosoap, utils
from ..goerrors import GoError, errorf
from . import gourl
from .http import (Client as HTTPClient, ErrUseLastResponse, Request, Response, Transport,
                   new_request_with_context)

__all__ = ["DEFAULT_TIMEOUT", "XLMNS", "Client", "ClientAuth", "ClientInfo", "new_client",
           "without_userinfo", "send_soap", "read_and_parse", "MAX_RESPONSE_BYTES",
           "WSAActor", "WSAAddressee", "refuse_redirect", "HTTPClient", "Transport",
           "Response"]

# DEFAULT_TIMEOUT bounds a single SOAP exchange on the client new_client builds for itself.
# It is a backstop, not the primary mechanism: cancellation and deadlines normally arrive
# through the context passed to call_method.
DEFAULT_TIMEOUT = 30.0

# XLMNS is every namespace prefix declared on the envelope root.
#
# It has to cover the prefixes a request's *character data* can carry and not only the ones
# its element names use, which is why two of these look redundant:
#
#   - tns1 is the ONVIF topic namespace. A ConcreteSet topic expression is a QName in
#     character data (ONVIF Core section 9.6.3), so a filter reading "tns1:RuleEngine//."
#     needs it bound. Without it a device answers InvalidTopicExpressionFault.
#   - tt is the same URI as onvif, deliberately. Every ONVIF example spells the schema
#     namespace tt:, and an ElementItem's value is captured as raw XML and written back
#     verbatim -- so a rule read from a camera and modified carries the device's own tt:
#     prefix into an envelope this library builds.
#
# Exported to be read, never to be written: call_method hands it to add_root_namespaces on
# every call, from every thread of an sdk fan-out.
XLMNS: dict[str, str] = {
    "onvif": "http://www.onvif.org/ver10/schema",
    "tt": "http://www.onvif.org/ver10/schema",
    "tns1": "http://www.onvif.org/ver10/topics",
    "tds": "http://www.onvif.org/ver10/device/wsdl",
    "trt": "http://www.onvif.org/ver10/media/wsdl",
    "tev": "http://www.onvif.org/ver10/events/wsdl",
    "tptz": "http://www.onvif.org/ver20/ptz/wsdl",
    "timg": "http://www.onvif.org/ver20/imaging/wsdl",
    "tan": "http://www.onvif.org/ver20/analytics/wsdl",
    "xmime": "http://www.w3.org/2005/05/xmlmime",
    "wsnt": "http://docs.oasis-open.org/wsn/b-2",
    "xop": "http://www.w3.org/2004/08/xop/include",
    "wsa": "http://www.w3.org/2005/08/addressing",
    "wstop": "http://docs.oasis-open.org/wsn/t-1",
    "wsntw": "http://docs.oasis-open.org/wsn/bw-2",
    "wsrf-rw": "http://docs.oasis-open.org/wsrf/rw-2",
    "wsaw": "http://www.w3.org/2006/05/addressing/wsdl",
}
Xlmns = XLMNS


@dataclasses.dataclass
class ClientAuth:
    """A credential. Never log one: its repr hides the password."""

    Username: str = ""
    Password: str = dataclasses.field(default="", repr=False)


@dataclasses.dataclass
class ClientInfo:
    Xaddr: str = ""
    Uuid: str = ""


@runtime_checkable
class WSAActor(Protocol):
    """A request that must travel with a wsa:Action header (see onvif/event/actions.py)."""

    def wsa_action(self) -> str: ...


@runtime_checkable
class WSAAddressee(Protocol):
    """A request that carries its own destination.

    ONVIF Core section 9.1 gives a pull-point subscription a subscription manager of its
    own: the operations of the PullPointSubscription and bw-2 SubscriptionManager port types
    are POSTed there rather than to the event service, with that URI repeated in a wsa:To
    header. An empty result means "route on the package name".
    """

    def wsa_to(self) -> str: ...


def refuse_redirect(req: Request, via: list[Request]) -> BaseException:
    """Stop the HTTP client from following a 3xx.

    The ONVIF credential travels in the SOAP body, so a 307 or 308 would replay the whole
    envelope -- UsernameToken included -- at whatever host the Location names. Returning
    ErrUseLastResponse hands the 3xx back, and read_and_parse reports it as
    "http request error: 307 ...".
    """
    return ErrUseLastResponse


class Client:
    """One connection to one ONVIF device: identity, credentials and service endpoints.

    Ownership rule: xaddr, username, password, uuid and endpoints are written during
    construction and by sdk's load, both of which complete before the Appliance is handed to
    a caller. add_endpoint, set_auth and set_uuid are construction-time setters. The clock
    offset and the auth-rejected flag are the exceptions and are guarded.
    """

    def __init__(self, ref: ClientInfo, http_client: Optional[HTTPClient]):
        self._xaddr = ref.Xaddr
        self._uuid = ref.Uuid
        self._username = ""
        self._password = ""
        self._http_client = http_client
        self._endpoints: dict[str, str] = {}
        # deviceUTC - localUTC, in seconds; see set_clock_offset.
        self._clock_offset = 0.0
        self._auth_rejected = False
        self._lock = threading.Lock()

    def __repr__(self) -> str:
        return f"<networking.Client {self._xaddr}>"

    # -- identity -------------------------------------------------------------------------
    def get_uuid(self) -> str:
        return self._uuid

    def set_uuid(self, uuid: str) -> None:
        self._uuid = uuid

    def set_auth(self, auth: ClientAuth) -> None:
        self._username = auth.Username
        self._password = auth.Password

    def get_auth(self) -> ClientAuth:
        return ClientAuth(self._username, self._password)

    def set_clock_offset(self, offset: float) -> None:
        """Record deviceUTC - localUTC for this device, in seconds.

        sdk computes it from the GetSystemDateAndTime it already issues as its liveness
        probe. Zero reproduces the behaviour of stamping in local time.
        """
        with self._lock:
            self._clock_offset = float(offset)

    def clock_offset(self) -> float:
        with self._lock:
            return self._clock_offset

    def device_now(self) -> _dt.datetime:
        """The current instant as the device sees it, in UTC."""
        return _dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(seconds=self.clock_offset())

    def xaddr(self) -> str:
        """The address this client was built for, where every request goes."""
        return self._xaddr

    def note_auth_rejected(self) -> bool:
        """Record that the device refused our credentials; True the first time only.

        So a caller that logs the fact prints one line per appliance rather than one per
        operation: a whole fan-out discovers the same rejection at once, and exactly one of
        its threads should say so.
        """
        with self._lock:
            if self._auth_rejected:
                return False
            self._auth_rejected = True
            return True

    # -- endpoints ------------------------------------------------------------------------
    def get_services(self) -> dict[str, str]:
        """A copy of the endpoints the device advertised: the map is the routing table."""
        return dict(self._endpoints)

    def get_endpoint(self, name: str) -> str:
        """The address advertised for a service, through has_endpoint, or ""."""
        url, _ = self.has_endpoint(name)
        return url

    def add_endpoint(self, key: str, value: str) -> None:
        """Record an endpoint the device advertised, re-pointed at our xaddr.

        The key is lowercased, so that Events, EVENTS and events are one. An address that
        will not parse is not recorded at all: has_endpoint then reports the service absent
        and the caller gets ErrNoService naming it, which is the accurate answer. Any
        account the device embedded is dropped, see without_userinfo.
        """
        low = key.lower()
        try:
            u = gourl.parse(value)
        except gourl.URLParseError:
            return
        u.host = self._xaddr
        u.user = None
        self._endpoints[low] = str(u)

    def at_device_host(self, raw: str) -> str:
        """Re-point a URI the device handed out at the host it is reachable at.

        The port is kept only when the device named the host we already reach it at -- a
        pull-point subscription commonly answers on a port of its own. A different host is
        the device describing itself from a vantage point other than ours, so both halves
        are ours. A relative reference gets the http scheme. A URI that will not parse
        comes back unchanged.
        """
        try:
            u = gourl.parse(raw)
        except gourl.URLParseError:
            return raw
        u.user = None
        host = self._xaddr
        port = u.port()
        if port and u.hostname() == _hostname_of(self._xaddr):
            host = gourl.join_host_port(u.hostname(), port)
        u.host = host
        if not u.scheme:
            u.scheme = "http"
            u.omit_host = False
        return str(u)

    def has_endpoint(self, name: str) -> tuple[str, bool]:
        """Resolve a service name to the endpoint the device advertised for it.

        The exact key, then the aliases in _SERVICE_ENDPOINT_KEYS, then -- as a concession
        to vendors who invent key names -- the shortest, then lexicographically first, key
        that contains the name and is not itself a known ONVIF service: `analytics` must
        never resolve to `analyticsdevice`.
        """
        for key in [name] + _SERVICE_ENDPOINT_KEYS.get(name, []):
            if key in self._endpoints:
                return self._endpoints[key], True
        best = ""
        for key in self._endpoints:
            if key in _KNOWN_SERVICE_KEYS or name not in key:
                continue
            if not best or len(key) < len(best) or (len(key) == len(best) and key < best):
                best = key
        if not best:
            return "", False
        return self._endpoints[best], True

    def _get_endpoint(self, endpoint: str) -> str:
        url, found = self.has_endpoint(endpoint)
        if not found:
            raise errorf("%w: %s", utils.ErrNoService, endpoint)
        return url

    def method_endpoint(self, method: Any) -> str:
        """Where a request is POSTed: its own destination, else its package's endpoint."""
        if isinstance(method, WSAAddressee):
            to = method.wsa_to()
            if to:
                return to
        return self._get_endpoint(service_of(method))

    # -- the call -------------------------------------------------------------------------
    def call_method(self, ctx: gocontext.Context, method: Any) -> Response:
        """Send one request and return the raw HTTP response.

        WS-Addressing is opt-in per request type: ONVIF requires it for the event service
        only. The UsernameToken is stamped in device time, and the guard is on the username
        alone -- an account with an empty password still gets a token.
        """
        endpoint = self.method_endpoint(method)
        output = goxml.marshal_indent(method, "  ", "    ")
        soap = _build_method_soap(output)
        soap.add_root_namespaces(XLMNS)
        if isinstance(method, WSAActor):
            soap.add_action(method.wsa_action())
        if isinstance(method, WSAAddressee):
            _add_wsa_to(soap, method.wsa_to())
        if self._username:
            soap.add_ws_security_at(self._username, self._password, self.device_now())
        return send_soap(ctx, self._http_client, endpoint, soap.string())


# serviceEndpointKeys: only `event` needs more than its own name -- the package is event
# because that is what the WSDL calls the port type, while GetCapabilities reports `Events`.
_SERVICE_ENDPOINT_KEYS: dict[str, list[str]] = {"event": ["events", "event"]}

# Every endpoint key sdk's load can extract from a GetCapabilities reply. Each names a
# distinct ONVIF service, which is what makes them ineligible for the substring fallback.
_KNOWN_SERVICE_KEYS = {"device", "media", "ptz", "events", "imaging", "analytics", "deviceio",
                       "display", "recording", "search", "replay", "receiver", "analyticsdevice"}


def service_of(method: Any) -> str:
    """The service a request routes to: the last segment of its class's package, lowered."""
    modname = type(method).__module__
    mod = sys.modules.get(modname)
    pkg = getattr(mod, "__package__", None) or modname.rpartition(".")[0] or modname
    return pkg.rsplit(".", 1)[-1].lower()


def _hostname_of(authority: str) -> str:
    try:
        host, _ = gourl.split_host_port(authority)
        return host
    except GoError:
        return authority.strip("[]")


def new_client(ref: ClientInfo, http_client: Optional[HTTPClient] = None) -> Client:
    """Construct a Client; it is guaranteed to refuse HTTP redirects.

    With no http_client a fresh one is built, timeout DEFAULT_TIMEOUT. One without a
    check_redirect of its own is copied with refuse_redirect set, rather than mutated: the
    copy keeps the same transport, so pooling and the timeout are preserved. A caller who
    has set check_redirect is left alone.
    """
    if http_client is None:
        hc = HTTPClient(timeout=DEFAULT_TIMEOUT, check_redirect=refuse_redirect)
    elif http_client.check_redirect is None:
        hc = http_client.copy()
        hc.check_redirect = refuse_redirect
    else:
        hc = http_client
    dev = Client(ref, hc)
    dev.add_endpoint("Device", "http://" + dev._xaddr + "/onvif/device_service")
    return dev


NewClient = new_client


def without_userinfo(raw: str) -> str:
    """Drop any account a device embedded in a URI it handed out.

    Firmware answers GetStreamUri with rtsp://admin@host/... (password included) and advertises XAddrs
    the same way; those strings get printed and dumped, and a secret must not reach a log or
    a dump. A URI that will not parse comes back as it stands.
    """
    try:
        u = gourl.parse(raw)
    except gourl.URLParseError:
        return raw
    if u.user is None:
        return raw
    u.user = None
    return str(u)


WithoutUserinfo = without_userinfo


def send_soap(ctx: gocontext.Context, http_client: Optional[HTTPClient], endpoint: str,
              message: str) -> Response:
    """POST a SOAP message. The caller owns http_client: one built elsewhere follows
    redirects unless told otherwise."""
    req = new_request_with_context(ctx, "POST", endpoint, message.encode("utf-8"))
    req.header.set("Content-Type", "application/soap+xml; charset=utf-8")
    return (http_client or HTTPClient()).do(req)


# MAX_RESPONSE_BYTES bounds one SOAP reply: a device that streams forever must not exhaust
# memory. Generous, because GetSystemLog returns device text wholesale.
MAX_RESPONSE_BYTES = 32 << 20


def read_and_parse(http_reply: Response, reply: Any, tag: str) -> Any:
    """Consume the reply body and bind it into ``reply`` (an instance); return it.

    ``tag`` names the ONVIF operation and appears in every error. The body is read whatever
    the status, so that the fault explaining a non-200 is not discarded. A rejected
    credential -- 401, 403 or ter:NotAuthorized -- is wrapped as utils.ErrNotAuthorized
    beside the other errors, and utils.ErrDigestOffered beside that when the device's
    challenge offered digest.
    """
    try:
        b = http_reply.body.read(MAX_RESPONSE_BYTES + 1)
    except BaseException as e:
        raise errorf("%s: %w", tag, e) from None
    finally:
        try:
            http_reply.body.close()
        except Exception:
            pass
    if len(b) > MAX_RESPONSE_BYTES:
        raise errorf("%s: reply exceeds %d bytes", tag, MAX_RESPONSE_BYTES)

    status = http_reply.status_code
    rejected = status in (401, 403)
    digest = rejected and offers_digest(http_reply.header.values("WWW-Authenticate"))

    fault = parse_soap_fault(b)
    if fault is not None:
        rejected = rejected or fault.not_authorized()
        if status != 200 and rejected:
            raise _and_digest(digest, errorf("%w: %w: %w: %s: %s", utils.ErrHTTP,
                                             utils.ErrSOAPFault, utils.ErrNotAuthorized, tag, fault))
        if status != 200:
            raise errorf("%w: %w: %s: %s", utils.ErrHTTP, utils.ErrSOAPFault, tag, fault)
        if rejected:
            raise _and_digest(digest, errorf("%w: %w: %s: %s", utils.ErrSOAPFault,
                                             utils.ErrNotAuthorized, tag, fault))
        raise errorf("%w: %s: %s", utils.ErrSOAPFault, tag, fault)

    if status != 200:
        if rejected:
            raise _and_digest(digest, errorf("%w: %w: %s: %s", utils.ErrHTTP,
                                             utils.ErrNotAuthorized, tag, http_reply.status))
        raise errorf("%w: %s: %s", utils.ErrHTTP, tag, http_reply.status)

    try:
        return goxml.unmarshal(b, reply)
    except goxml.XMLError as e:
        raise errorf("%s: %w", tag, e) from None
    except Exception as e:  # pragma: no cover - parse errors of other shapes
        raise errorf("%s: %w", tag, GoError(str(e))) from None


ReadAndParse = read_and_parse


@goxml.struct
class _Subcode:
    Value: str = goxml.xf("Value")


@goxml.struct
class _Code:
    Value: str = goxml.xf("Value")
    Subcode: _Subcode = goxml.xf("Subcode", factory=_Subcode)


@goxml.struct
class _Reason:
    Text: str = goxml.xf("Text")


@goxml.struct
class SoapFault:
    """The SOAP 1.2 fault, reduced to the three parts that identify it.

    None of the tags names a namespace, so each matches on local name alone: the fault
    arrives under whatever prefix the device bound, and the Subcode value is itself a
    prefixed QName whose prefix is equally the device's choice -- kept verbatim, because it
    is what the specification's tables print.
    """

    Code: _Code = goxml.xf("Code", factory=_Code)
    Reason: _Reason = goxml.xf("Reason", factory=_Reason)

    def not_authorized(self) -> bool:
        """The one subcode sdk acts on, compared on its local part (ONVIF Core 5.11.2.2)."""
        sub = self.Code.Subcode.Value
        i = sub.rfind(":")
        if i >= 0:
            sub = sub[i + 1:]
        return sub == "NotAuthorized"

    def __str__(self) -> str:
        code = self.Code.Value
        if self.Code.Subcode.Value:
            code += "/" + self.Code.Subcode.Value
        if not self.Reason.Text:
            return code
        return code + ": " + self.Reason.Text


@goxml.struct
class _FaultBody:
    Fault: SoapFault = goxml.xf("Fault", factory=SoapFault)


@goxml.struct
class _FaultEnvelope:
    Body: _FaultBody = goxml.xf("Body", factory=_FaultBody)


def parse_soap_fault(b: bytes) -> Optional[SoapFault]:
    """The fault an envelope carries, None when it carries none.

    Cheap first: a body without the five bytes "Fault" cannot be one. A fault answered with
    HTTP 200 -- common in firmware -- must not reach a caller as an empty success.
    """
    if b"Fault" not in b:
        return None
    try:
        env = goxml.unmarshal(b, _FaultEnvelope)
    except Exception:
        return None
    f = env.Body.Fault
    if f.Code.Value or f.Reason.Text:
        return f
    return None


def _and_digest(digest: bool, err: GoError) -> GoError:
    if not digest:
        return err
    return errorf("%w: %w", err, utils.ErrDigestOffered)


# RE2's \s is ASCII and its $ is the end of the text, hence the spelling.
_DIGEST_SCHEME = re.compile(r"(?i)(?:^|,)[\t\n\f\r ]*digest(?:[\t\n\f\r ,]|\Z)")


def offers_digest(challenges: list[str]) -> bool:
    """Whether a WWW-Authenticate challenge offered HTTP Digest (RFC 7235 section 4.1).

    Every header line is examined, the scheme is matched case-insensitively and only where
    a scheme can appear, and quoted strings are blanked first so that a realm named
    "Digest" is not misread.
    """
    for c in challenges:
        if _DIGEST_SCHEME.search(_strip_quoted(c)):
            return True
    return False


def _strip_quoted(s: str) -> str:
    out = []
    in_quote = escaped = False
    for ch in s:
        if escaped:
            escaped = False
        elif in_quote and ch == "\\":
            escaped = True
        elif ch == '"':
            in_quote = not in_quote
            out.append(ch)
        elif not in_quote:
            out.append(ch)
    return "".join(out)


def _add_wsa_to(soap: gosoap.SoapMessage, to: str) -> None:
    """The wsa:To header of a request addressed to a subscription manager; nothing when
    empty. Built as an element so that etree escapes a query string's ampersand."""
    if not to:
        return
    element = etree.Element("wsa:To")
    element.set_text(to)
    soap.add_header_content(element)


def _build_method_soap(msg: str) -> gosoap.SoapMessage:
    doc = etree.Document()
    doc.read_from_string(msg)
    soap = gosoap.new_empty_soap()
    soap.add_body_content(doc.root())
    return soap
