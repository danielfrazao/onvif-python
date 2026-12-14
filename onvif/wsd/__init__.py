# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""WS-Discovery: find the ONVIF devices answering on one network interface.

A port of the ``wsd`` package of github.com/ontavu/go-wsd, the part the Go library uses:
:func:`discover` sends a Probe to the WS-Discovery multicast group from one named interface
(IPv4, plus IPv6 when the interface has an address of that family), collects the
ProbeMatches that answer *this* probe -- matched by wsa:RelatesTo -- for a bounded window,
and returns one :class:`Device` per endpoint.

The dialect is the April 2005 draft ONVIF mandates, unless ProbeOptions.flavor says OASIS
1.1. A reply's XAddrs are filtered to http(s) URLs carrying no account, and only the first is
kept, as the ONVIF Application Programmer's Guide advises.
"""

from __future__ import annotations

import dataclasses
import os
import secrets
import socket
import struct as _struct
import sys
import time
import uuid as _uuid
from typing import Callable, Optional

from .. import context as gocontext
from .. import etree, gosoap
from ..goerrors import GoError
from ..networking import gourl
from . import interfaces

__all__ = ["Device", "ProbeOptions", "TypeName", "discover", "send_probe", "Flavor",
           "FLAVOR_DRAFT2005", "FLAVOR_OASIS11", "parse_type_name", "well_known_type_names",
           "MATCH_TIMEOUT", "DEFAULT_PROBE_TIMEOUT", "MAX_PROBE_TIMEOUT", "DEFAULT_HOP_LIMIT"]

BUF_SIZE = 65536
MAX_REPLIES = 512
MAX_REPLY_BYTES = 8 << 20
MAX_UNKNOWN_REPLIES = 64

MULTICAST_UDP_REPEAT = 2
UDP_MIN_DELAY = 0.050
UDP_MAX_DELAY = 0.250
UDP_UPPER_DELAY = 0.500

APP_MAX_DELAY = 1.0
MATCH_TIMEOUT = APP_MAX_DELAY + 0.1
DEFAULT_PROBE_TIMEOUT = 3.0
MAX_PROBE_TIMEOUT = 90.0
DEFAULT_PROBE_ATTEMPTS = MULTICAST_UDP_REPEAT + 1
DEFAULT_HOP_LIMIT = 1

DISCOVERY_PORT = 3702
IPV4_GROUP = "239.255.255.250"
IPV6_GROUP = "ff02::c"

ONVIF_DEVICE_NAMESPACE = "http://www.onvif.org/ver10/device/wsdl"
ONVIF_NETWORK_NAMESPACE = "http://www.onvif.org/ver10/network/wsdl"


@dataclasses.dataclass(frozen=True)
class TypeName:
    Namespace: str
    Local: str

    def __str__(self) -> str:
        return "{" + self.Namespace + "}" + self.Local


TypeONVIFDevice = TypeName(ONVIF_DEVICE_NAMESPACE, "Device")
TypeONVIFNetworkVideoTransmitter = TypeName(ONVIF_NETWORK_NAMESPACE, "NetworkVideoTransmitter")
TypeONVIFNetworkVideoDisplay = TypeName(ONVIF_NETWORK_NAMESPACE, "NetworkVideoDisplay")
TypeONVIFNetworkVideoStorage = TypeName(ONVIF_NETWORK_NAMESPACE, "NetworkVideoStorage")
TypeONVIFNetworkVideoAnalytics = TypeName(ONVIF_NETWORK_NAMESPACE, "NetworkVideoAnalytics")

_WELL_KNOWN = {
    "onvif-device": TypeONVIFDevice,
    "onvif-nvt": TypeONVIFNetworkVideoTransmitter,
    "onvif-nvd": TypeONVIFNetworkVideoDisplay,
    "onvif-nvs": TypeONVIFNetworkVideoStorage,
    "onvif-nva": TypeONVIFNetworkVideoAnalytics,
    "dpws-device": TypeName("http://schemas.xmlsoap.org/ws/2006/02/devprof", "Device"),
    "dpws11-device": TypeName("http://docs.oasis-open.org/ws-dd/ns/dpws/2009/01", "Device"),
    "windows": TypeName("http://schemas.microsoft.com/windows/pnpx/2005/10", "Device"),
    "printer": TypeName("http://schemas.microsoft.com/windows/2006/08/wdp/print", "PrintDeviceType"),
    "scanner": TypeName("http://schemas.microsoft.com/windows/2006/08/wdp/scan", "ScanDeviceType"),
}


def well_known_type_names() -> list[str]:
    return sorted(_WELL_KNOWN)


def parse_type_name(raw: str) -> TypeName:
    raw = raw.strip()
    known = _WELL_KNOWN.get(raw.lower())
    if known is not None:
        return known
    if raw.startswith("{"):
        i = raw.find("}")
        if i > 1 and i + 1 < len(raw):
            return TypeName(raw[1:i], raw[i + 1:])
    raise GoError(f'unknown port type "{raw}": use {{namespace}}LocalName, or one of '
                  + ", ".join(well_known_type_names()))


@dataclasses.dataclass(frozen=True)
class _Dialect:
    name: str
    discovery: str
    to: str
    probe_action: str
    addressing: str
    anonymous: str


DRAFT2005 = _Dialect(
    "draft2005", "http://schemas.xmlsoap.org/ws/2005/04/discovery",
    "urn:schemas-xmlsoap-org:ws:2005:04:discovery",
    "http://schemas.xmlsoap.org/ws/2005/04/discovery/Probe",
    "http://schemas.xmlsoap.org/ws/2004/08/addressing",
    "http://schemas.xmlsoap.org/ws/2004/08/addressing/role/anonymous")
OASIS11 = _Dialect(
    "oasis11", "http://docs.oasis-open.org/ws-dd/ns/discovery/2009/01",
    "urn:docs-oasis-open-org:ws-dd:ns:discovery:2009:01",
    "http://docs.oasis-open.org/ws-dd/ns/discovery/2009/01/Probe",
    "http://www.w3.org/2005/08/addressing",
    "http://www.w3.org/2005/08/addressing/anonymous")

Flavor = int
FLAVOR_DRAFT2005 = 0
FLAVOR_OASIS11 = 1


def _dialect(flavor: int) -> _Dialect:
    return OASIS11 if flavor == FLAVOR_OASIS11 else DRAFT2005


@dataclasses.dataclass
class Device:
    """One device that answered: Xaddr is host[:port] of its first XAddr."""

    Xaddr: str = ""
    UUID: str = ""
    DeviceServiceURL: str = ""
    From: tuple = ()


@dataclasses.dataclass
class ProbeOptions:
    Timeout: float = 0.0
    Attempts: int = 0
    HopLimit: int = 0
    PortTypes: list[TypeName] = dataclasses.field(default_factory=list)
    Scopes: list[str] = dataclasses.field(default_factory=list)
    IncludeNonOnvif: bool = False
    Flavor: int = FLAVOR_DRAFT2005

    def timeout(self) -> float:
        if self.Timeout <= 0:
            return DEFAULT_PROBE_TIMEOUT
        return min(max(self.Timeout, MATCH_TIMEOUT), MAX_PROBE_TIMEOUT)

    def attempts(self) -> int:
        return self.Attempts if self.Attempts > 0 else DEFAULT_PROBE_ATTEMPTS

    def hop_limit(self) -> int:
        return self.HopLimit if self.HopLimit > 0 else DEFAULT_HOP_LIMIT


@dataclasses.dataclass
class _Reply:
    payload: str
    src: tuple


@dataclasses.dataclass
class _Match:
    UUID: str
    Types: list[str]
    XAddrs: list[str]


# -- the probe message ----------------------------------------------------------------------

def new_message_id() -> str:
    return "urn:uuid:" + str(_uuid.uuid4())


def build_probe_message(message_id: str, scopes: list[str], types: list[TypeName],
                        fl: _Dialect) -> gosoap.SoapMessage:
    msg = gosoap.new_empty_soap()
    msg.add_root_namespaces({"a": fl.addressing})
    action = etree.Element("a:Action")
    action.set_text(fl.probe_action)
    action.create_attr("soap-env:mustUnderstand", "1")
    msg_id = etree.Element("a:MessageID")
    msg_id.set_text(message_id)
    reply_to = etree.Element("a:ReplyTo")
    reply_to.create_element("a:Address").set_text(fl.anonymous)
    to = etree.Element("a:To")
    to.set_text(fl.to)
    to.create_attr("soap-env:mustUnderstand", "1")
    msg.add_header_contents([action, msg_id, reply_to, to])

    probe = etree.Element("d:Probe")
    probe.create_attr("xmlns:d", fl.discovery)
    types_tag = probe.create_element("d:Types")
    if types:
        prefixes: dict[str, str] = {}
        qnames = []
        for t in types:
            if not t.Namespace or not t.Local:
                continue
            prefix = prefixes.get(t.Namespace)
            if prefix is None:
                prefix = f"t{len(prefixes)}"
                prefixes[t.Namespace] = prefix
                types_tag.create_attr("xmlns:" + prefix, t.Namespace)
            qnames.append(prefix + ":" + t.Local)
        types_tag.set_text(" ".join(qnames))
    if scopes:
        probe.create_element("d:Scopes").set_text(" ".join(scopes))
    msg.add_body_content(probe)
    return msg


# -- parsing the matches -----------------------------------------------------------------------

def parse_probe_matches(payload: str, want_message_id: str) -> list[_Match]:
    doc = etree.Document()
    try:
        doc.read_from_string(payload)
    except Exception:
        return []
    root = doc.root()
    if root is None or not _relates_to(root, want_message_id):
        return []
    out = []
    scopes: dict[int, dict[str, str]] = {}
    for element in root.find_elements("./Body/ProbeMatches/ProbeMatch"):
        found = _Match(
            UUID=_child_text(element, "./EndpointReference/Address"),
            Types=_types_of(scopes, element),
            XAddrs=_parse_xaddrs(" ".join(e.text() for e in element.find_elements("./XAddrs"))),
        )
        if not found.XAddrs:
            continue
        out.append(found)
    return out


def _relates_to(root: etree.Element, want: str) -> bool:
    if not want:
        return True
    return any(e.text().strip() == want for e in root.find_elements("./Header/RelatesTo"))


def _child_text(element: etree.Element, path: str) -> str:
    found = element.find_element(path)
    return found.text().strip() if found is not None else ""


def _scope_of(scopes: dict[int, dict[str, str]], element: Optional[etree.Element]) -> dict[str, str]:
    if element is None:
        return {}
    if id(element) in scopes:
        return scopes[id(element)]
    scope = _scope_of(scopes, element.parent)
    cloned = False
    for a in element.Attr:
        if a.Space == "xmlns":
            prefix = a.Key
        elif not a.Space and a.Key == "xmlns":
            prefix = ""
        else:
            continue
        if not a.Value:
            continue
        if not cloned:
            scope = dict(scope)
            cloned = True
        scope[prefix] = a.Value
    scopes[id(element)] = scope
    return scope


def _types_of(scopes: dict[int, dict[str, str]], element: etree.Element) -> list[str]:
    types = element.find_element("./Types")
    if types is None:
        return []
    scope = _scope_of(scopes, types)
    out = []
    for qname in types.text().split():
        i = qname.rfind(":")
        prefix, local = (qname[:i], qname[i + 1:]) if i >= 0 else ("", qname)
        out.append("{" + scope.get(prefix, "") + "}" + local)
    return out


def _parse_xaddrs(raw: str) -> list[str]:
    out = []
    for f in raw.split():
        try:
            u = gourl.parse(f)
        except gourl.URLParseError:
            continue
        if not u.host or u.scheme not in ("http", "https") or u.user is not None:
            continue
        out.append(str(u))
    return out


_ONVIF_TYPE_NAMES = {"Device", "NetworkVideoTransmitter"}
_ONVIF_NAMESPACES = {ONVIF_DEVICE_NAMESPACE, ONVIF_NETWORK_NAMESPACE}


def _is_onvif_device(types: list[str]) -> bool:
    if not types:
        return True
    for resolved in types:
        ns, local = "", resolved
        if resolved.startswith("{") and "}" in resolved:
            i = resolved.index("}")
            ns, local = resolved[1:i], resolved[i + 1:]
        if local in _ONVIF_TYPE_NAMES and ns in _ONVIF_NAMESPACES:
            return True
    return False


def _device_of(found: _Match, src: tuple) -> Optional[Device]:
    if not found.XAddrs:
        return None
    first = found.XAddrs[0]
    try:
        u = gourl.parse(first)
    except gourl.URLParseError:
        return None
    if not u.host:
        return None
    return Device(Xaddr=u.host, UUID=found.UUID, DeviceServiceURL=first, From=src)


def _dedup_key(found: _Match, d: Device) -> str:
    if found.UUID:
        return "uuid:" + found.UUID + "\x00" + d.DeviceServiceURL
    return "addr:" + d.Xaddr


# -- the exchange ---------------------------------------------------------------------------------

Prober = Callable[[gocontext.Context, str, ProbeOptions], tuple[str, list[_Reply]]]


def discover(ctx: gocontext.Context, interface_name: str, opts: Optional[ProbeOptions] = None) -> list[Device]:
    """Probe one interface and return the ONVIF devices that answered this probe."""
    return _discover_on_interface(ctx, interface_name, opts or ProbeOptions(), _probe)


def _discover_on_interface(ctx: gocontext.Context, interface_name: str, opts: ProbeOptions,
                           send: Prober) -> list[Device]:
    message_id, replies = send(ctx, interface_name, opts)
    devices: list[Device] = []
    seen: set[str] = set()
    for r in replies:
        if ctx.err() is not None:
            return devices
        for found in parse_probe_matches(r.payload, message_id):
            if not opts.IncludeNonOnvif and not _is_onvif_device(found.Types):
                continue
            d = _device_of(found, r.src)
            if d is None:
                continue
            key = _dedup_key(found, d)
            if key in seen:
                continue
            seen.add(key)
            devices.append(d)
    return devices


def send_probe(ctx: gocontext.Context, interface_name: str, opts: Optional[ProbeOptions] = None) -> list[str]:
    _, replies = _probe(ctx, interface_name, opts or ProbeOptions())
    return [r.payload for r in replies]


def _probe(ctx: gocontext.Context, interface_name: str, opts: ProbeOptions) -> tuple[str, list[_Reply]]:
    iface = interfaces.interface_by_name(interface_name)
    message_id = new_message_id()
    message = build_probe_message(message_id, opts.Scopes, opts.PortTypes,
                                  _dialect(opts.Flavor)).string().encode("utf-8")
    payloads: list[_Reply] = []
    last_err: Optional[BaseException] = None
    exchanged = 0
    targets = [socket.AF_INET] + ([socket.AF_INET6] if iface.has_ipv6() else [])
    for family in targets:
        try:
            payloads.extend(_exchange(ctx, iface, family, message_id, message, opts))
            exchanged += 1
        except (OSError, GoError) as e:
            last_err = e
    if exchanged == 0 and last_err is not None:
        raise last_err
    if not payloads:
        err = ctx.err()
        if err is not None:
            raise err
    return message_id, payloads


def _dial(iface: "interfaces.Interface", family: int, hop_limit: int) -> socket.socket:
    s = socket.socket(family, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    try:
        if family == socket.AF_INET:
            s.bind(("0.0.0.0", 0))
            interfaces.set_ipv4_multicast_interface(s, iface)
            s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, hop_limit)
        else:
            s.bind(("::", 0))
            s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_IF, iface.index)
            s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_HOPS, hop_limit)
    except BaseException:
        s.close()
        raise
    return s


def _exchange(ctx: gocontext.Context, iface: "interfaces.Interface", family: int,
              message_id: str, message: bytes, opts: ProbeOptions) -> list[_Reply]:
    conn = _dial(iface, family, opts.hop_limit())
    try:
        err = ctx.err()
        if err is not None:
            raise err
        dst = (IPV4_GROUP, DISCOVERY_PORT) if family == socket.AF_INET else \
            (IPV6_GROUP, DISCOVERY_PORT, 0, iface.index)
        _transmit(ctx, conn, dst, message, opts.attempts())
        return _read_replies(ctx, conn, opts.timeout(), message_id)
    finally:
        conn.close()


def _transmit(ctx: gocontext.Context, conn: socket.socket, dst: tuple, data: bytes,
              attempts: int) -> None:
    delay = _random_delay(UDP_MIN_DELAY, UDP_MAX_DELAY)
    for i in range(attempts):
        conn.sendto(data, dst)
        if i == attempts - 1:
            break
        err = gocontext.sleep(ctx, delay)
        if err is not None:
            raise err
        delay = min(delay * 2, UDP_UPPER_DELAY)


def _read_replies(ctx: gocontext.Context, conn: socket.socket, window: float,
                  want: str) -> list[_Reply]:
    window = min(window, MAX_PROBE_TIMEOUT)
    deadline = time.time() + window
    d = ctx.deadline()
    if d is not None and d < deadline:
        deadline = d
    result: list[_Reply] = []
    matched = unknown = retained = 0
    wanted = want.encode()
    while True:
        if ctx.err() is not None:
            break
        left = deadline - time.time()
        if left <= 0:
            break
        conn.settimeout(min(left, 0.2))
        try:
            data, src = conn.recvfrom(BUF_SIZE)
        except socket.timeout:
            continue
        except OSError:
            if ctx.err() is not None:
                break
            raise
        n = len(data)
        if n == BUF_SIZE:
            continue
        if retained >= MAX_REPLY_BYTES:
            continue
        if wanted and wanted in data:
            if matched >= MAX_REPLIES:
                continue
            matched += 1
        else:
            if unknown >= MAX_UNKNOWN_REPLIES:
                continue
            unknown += 1
        host = src[0]
        if host.startswith("::ffff:"):
            host = host[7:]
        result.append(_Reply(data.decode("utf-8", "replace"), (host, src[1])))
        retained += n
    return result


def _random_delay(lo: float, hi: float) -> float:
    span_ms = int((hi - lo) * 1000)
    if span_ms <= 0:
        return lo
    return lo + secrets.randbelow(span_ms + 1) / 1000.0
