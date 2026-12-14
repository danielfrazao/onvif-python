# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The parts of Go's ``net/url`` and ``net`` host helpers the networking layer relies on.

The endpoint rules -- refuse an advertised XAddr that will not parse, drop an embedded
account, re-point a URI at the host we actually reach -- are stated in terms of what
``url.Parse`` accepts and what ``URL.String`` writes, so those two are reproduced here
rather than approximated with :mod:`urllib.parse`, which accepts more and writes less.
"""

from __future__ import annotations

from typing import Optional

from ..goerrors import GoError, go_quote

__all__ = ["URL", "parse", "URLParseError", "join_host_port", "split_host_port"]

_HEX = "0123456789ABCDEF"


class URLParseError(GoError):
    """*url.Error for a parse: ``parse "raw": message``."""

    def __init__(self, raw: str, message: str):
        super().__init__(f"parse {go_quote(raw)}: {message}")
        self.raw, self.reason = raw, message


ENC_PATH, ENC_PATH_SEGMENT, ENC_HOST, ENC_ZONE, ENC_USER_PASSWORD, ENC_QUERY_COMPONENT, \
    ENC_FRAGMENT = range(7)


def _should_escape(c: str, mode: int) -> bool:
    if c.isascii() and (c.isalnum()):
        return False
    if mode in (ENC_HOST, ENC_ZONE):
        if c in "!$&'()*+,;=:[]<>\"":
            return False
    if c in "-_.~":
        return False
    if c in "$&+,/:;=?@":
        if mode == ENC_PATH:
            return c == "?"
        if mode == ENC_PATH_SEGMENT:
            return c in "/;,?"
        if mode == ENC_USER_PASSWORD:
            return c in "@/?:"
        if mode == ENC_QUERY_COMPONENT:
            return True
        if mode == ENC_FRAGMENT:
            return False
    if mode == ENC_FRAGMENT and c in "!()*":
        return False
    return True


def _escape(s: str, mode: int) -> str:
    out = []
    for ch in s:
        for b in ch.encode("utf-8"):
            c = chr(b)
            if b < 0x80 and not _should_escape(c, mode):
                out.append(c)
            else:
                out.append("%" + _HEX[b >> 4] + _HEX[b & 15])
    return "".join(out)


def _unescape(s: str, mode: int, raw: str) -> str:
    """url.unescape: validates escapes and, for hosts, characters."""
    i = 0
    n = len(s)
    has_plus = False
    while i < n:
        c = s[i]
        if c == "%":
            if i + 2 >= n or not _ishex(s[i + 1]) or not _ishex(s[i + 2]):
                tail = s[i:i + 3]
                raise URLParseError(raw, f"invalid URL escape {go_quote(tail)}")
            if mode == ENC_HOST and int(s[i + 1:i + 3], 16) < 0x80 and s[i:i + 3] != "%25":
                raise URLParseError(raw, f"invalid URL escape {go_quote(s[i:i + 3])}")
            i += 3
        elif c == "+":
            has_plus = mode == ENC_QUERY_COMPONENT
            i += 1
        else:
            if mode in (ENC_HOST, ENC_ZONE) and ord(c) < 0x80 and _should_escape(c, mode):
                raise URLParseError(raw, f"invalid character {go_quote(c)} in host name")
            i += 1
    out = bytearray()
    i = 0
    while i < n:
        c = s[i]
        if c == "%":
            out.append(int(s[i + 1:i + 3], 16))
            i += 3
        elif c == "+" and has_plus:
            out.append(0x20)
            i += 1
        else:
            out.extend(c.encode("utf-8"))
            i += 1
    return out.decode("utf-8", "surrogateescape")


def _ishex(c: str) -> bool:
    return c in "0123456789abcdefABCDEF"


class Userinfo:
    __slots__ = ("username", "password", "password_set")

    def __init__(self, username: str, password: str = "", password_set: bool = False):
        self.username, self.password, self.password_set = username, password, password_set

    def __str__(self) -> str:
        s = _escape(self.username, ENC_USER_PASSWORD)
        if self.password_set:
            s += ":" + _escape(self.password, ENC_USER_PASSWORD)
        return s


class URL:
    """url.URL, reduced to the fields this library reads or writes."""

    def __init__(self) -> None:
        self.scheme = ""
        self.opaque = ""
        self.user: Optional[Userinfo] = None
        self.host = ""
        self.path = ""
        self.raw_path = ""
        self.raw_query = ""
        self.fragment = ""
        self.raw_fragment = ""
        self.force_query = False
        self.omit_host = False

    # -- accessors ------------------------------------------------------------------------
    def hostname(self) -> str:
        host, _ = _split_host_port_lax(self.host)
        return host

    def port(self) -> str:
        _, port = _split_host_port_lax(self.host)
        return port

    def escaped_path(self) -> str:
        if self.raw_path and _valid_encoded(self.raw_path, ENC_PATH):
            try:
                if _unescape(self.raw_path, ENC_PATH, self.raw_path) == self.path:
                    return self.raw_path
            except URLParseError:
                pass
        if self.path == "*":
            return "*"
        return _escape(self.path, ENC_PATH)

    def escaped_fragment(self) -> str:
        if self.raw_fragment and _valid_encoded(self.raw_fragment, ENC_FRAGMENT):
            return self.raw_fragment
        return _escape(self.fragment, ENC_FRAGMENT)

    def __str__(self) -> str:
        buf: list[str] = []
        if self.scheme:
            buf.append(self.scheme + ":")
        if self.opaque:
            buf.append(self.opaque)
        else:
            if self.scheme or self.host or self.user is not None:
                if self.omit_host and not self.host and self.user is None:
                    pass
                else:
                    if self.host or self.path or self.user is not None:
                        buf.append("//")
                    if self.user is not None:
                        buf.append(str(self.user) + "@")
                    if self.host:
                        buf.append(_escape(self.host, ENC_HOST))
            path = self.escaped_path()
            if path and path[0] != "/" and self.host:
                buf.append("/")
            if not "".join(buf):
                seg = path.split("/", 1)[0]
                if ":" in seg:
                    buf.append("./")
            buf.append(path)
        if self.force_query or self.raw_query:
            buf.append("?" + self.raw_query)
        if self.fragment:
            buf.append("#" + self.escaped_fragment())
        return "".join(buf)

    def string(self) -> str:
        return str(self)


def _valid_encoded(s: str, mode: int) -> bool:
    for c in s:
        if c in "!$&'()*+,;=:@[]":
            continue
        if c == "%":
            continue
        if ord(c) < 0x80 and _should_escape(c, mode):
            return False
    return True


def _get_scheme(raw: str) -> tuple[str, str]:
    for i, c in enumerate(raw):
        if c.isascii() and c.isalpha():
            continue
        if c.isascii() and (c.isdigit() or c in "+-."):
            if i == 0:
                return "", raw
            continue
        if c == ":":
            if i == 0:
                raise URLParseError(raw, "missing protocol scheme")
            return raw[:i], raw[i + 1:]
        return "", raw
    return "", raw


def parse(raw: str) -> URL:
    """url.Parse."""
    u, frag = raw, ""
    if "#" in raw:
        u, frag = raw.split("#", 1)
    url = _parse(u, raw, False)
    if frag:
        _set_fragment(url, frag, raw)
    return url


def _set_fragment(url: URL, f: str, raw: str) -> None:
    frag = _unescape(f, ENC_FRAGMENT, raw)
    url.fragment = frag
    url.raw_fragment = f if _escape(frag, ENC_FRAGMENT) != f else ""


def _parse(rawurl: str, whole: str, via_request: bool) -> URL:
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in rawurl):
        raise URLParseError(whole, "net/url: invalid control character in URL")
    if rawurl == "" and via_request:
        raise URLParseError(whole, "empty url")
    url = URL()
    if rawurl == "*":
        url.path = "*"
        return url
    url.scheme, rest = _get_scheme(rawurl)
    url.scheme = url.scheme.lower()
    if rest.endswith("?") and rest.count("?") == 1:
        url.force_query = True
        rest = rest[:-1]
    else:
        if "?" in rest:
            rest, url.raw_query = rest.split("?", 1)
    if not rest.startswith("/"):
        if url.scheme:
            url.opaque = rest
            return url
        if via_request:
            raise URLParseError(whole, "invalid URI for request")
        colon = rest.find(":")
        slash = rest.find("/")
        if colon >= 0 and (slash < 0 or colon < slash):
            raise URLParseError(whole, "first path segment in URL cannot contain colon")
    if (url.scheme or not via_request) and not rest.startswith("///") and rest.startswith("//"):
        authority, rest = rest[2:], ""
        i = min([x for x in (authority.find("/"),) if x >= 0] or [len(authority)])
        authority, rest = authority[:i], authority[i:]
        url.user, url.host = _parse_authority(authority, whole)
    elif url.scheme and rest.startswith("/"):
        url.omit_host = True
    _set_path(url, rest, whole)
    return url


def _parse_authority(authority: str, whole: str) -> tuple[Optional[Userinfo], str]:
    i = authority.rfind("@")
    if i < 0:
        host = _parse_host(authority, whole)
        return None, host
    host = _parse_host(authority[i + 1:], whole)
    userinfo = authority[:i]
    for c in userinfo:
        if not (c.isascii() and (c.isalnum() or c in "-._:~!$&'()*+,;=%@")):
            raise URLParseError(whole, "net/url: invalid userinfo")
    if ":" in userinfo:
        uname, pw = userinfo.split(":", 1)
        return Userinfo(_unescape(uname, ENC_USER_PASSWORD, whole),
                        _unescape(pw, ENC_USER_PASSWORD, whole), True), host
    return Userinfo(_unescape(userinfo, ENC_USER_PASSWORD, whole)), host


def _valid_optional_port(port: str) -> bool:
    if port == "":
        return True
    if port[0] != ":":
        return False
    return all(c.isascii() and c.isdigit() for c in port[1:])


def _parse_host(host: str, whole: str) -> str:
    if host.startswith("["):
        i = host.rfind("]")
        if i < 0:
            raise URLParseError(whole, "missing ']' in host")
        colon_port = host[i + 1:]
        if not _valid_optional_port(colon_port):
            raise URLParseError(whole, f"invalid port {go_quote(colon_port)} after host")
        zone = host[:i].find("%25")
        if zone >= 0:
            host1 = _unescape(host[:zone], ENC_HOST, whole)
            host2 = _unescape(host[zone:i], ENC_ZONE, whole)
            host3 = _unescape(host[i:], ENC_HOST, whole)
            return host1 + host2 + host3
    else:
        i = host.rfind(":")
        if i != -1:
            colon_port = host[i:]
            if not _valid_optional_port(colon_port):
                raise URLParseError(whole, f"invalid port {go_quote(colon_port)} after host")
    return _unescape(host, ENC_HOST, whole)


def _set_path(url: URL, p: str, whole: str) -> None:
    path = _unescape(p, ENC_PATH, whole)
    url.path = path
    esc = _escape(path, ENC_PATH)
    url.raw_path = "" if p == esc else p


# -- net.SplitHostPort / JoinHostPort -----------------------------------------------------

class AddrError(GoError):
    def __init__(self, err: str, addr: str):
        super().__init__(f"address {addr}: {err}")


def split_host_port(hostport: str) -> tuple[str, str]:
    """net.SplitHostPort."""
    missing_port, too_many = "missing port in address", "too many colons in address"
    j = k = 0
    i = hostport.rfind(":")
    if i < 0:
        raise AddrError(missing_port, hostport)
    if hostport.startswith("["):
        end = hostport.find("]")
        if end < 0:
            raise AddrError("missing ']' in address", hostport)
        if end + 1 == len(hostport):
            raise AddrError(missing_port, hostport)
        if end + 1 != i:
            if hostport[end + 1] == ":":
                raise AddrError(too_many, hostport)
            raise AddrError(missing_port, hostport)
        host = hostport[1:end]
        j, k = 1, end + 1
    else:
        host = hostport[:i]
        if ":" in host:
            raise AddrError(too_many, hostport)
    if "[" in hostport[j:]:
        raise AddrError("unexpected '[' in address", hostport)
    if "]" in hostport[k:]:
        raise AddrError("unexpected ']' in address", hostport)
    return host, hostport[i + 1:]


def join_host_port(host: str, port: str) -> str:
    """net.JoinHostPort."""
    if ":" in host:
        return "[" + host + "]:" + port
    return host + ":" + port


def _split_host_port_lax(hostport: str) -> tuple[str, str]:
    """url.URL's Hostname and Port: port is digits after the last colon past any bracket."""
    host, port = hostport, ""
    colon = host.rfind(":")
    if colon != -1 and _valid_optional_port(host[colon:]):
        host, port = host[:colon], host[colon + 1:]
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    return host, port
