# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The network interfaces of this host, with the flags discovery decides on: Go's
``net.Interfaces`` for the standard library, which has none.

Linux reads flags and addresses through the classic ioctls (and /proc for IPv6); macOS and
the BSDs use their own request numbers. Elsewhere every interface reported by
``socket.if_nameindex`` is assumed up and multicast-capable, and only one named ``lo`` is
taken for the loopback.
"""

from __future__ import annotations

import dataclasses
import socket
import struct
import sys

from ..goerrors import GoError

__all__ = ["Interface", "interfaces", "interface_by_name", "FLAG_UP", "FLAG_LOOPBACK",
           "FLAG_MULTICAST", "set_ipv4_multicast_interface"]

# Portable flag bits, Go's net.Flags.
FLAG_UP = 1 << 0
FLAG_BROADCAST = 1 << 1
FLAG_LOOPBACK = 1 << 2
FLAG_POINT_TO_POINT = 1 << 3
FLAG_MULTICAST = 1 << 4
FLAG_RUNNING = 1 << 5

_LINUX = sys.platform.startswith("linux")
_DARWIN = sys.platform == "darwin" or "bsd" in sys.platform

if _LINUX:
    _SIOCGIFFLAGS, _SIOCGIFADDR = 0x8913, 0x8915
    _IFF_UP, _IFF_BROADCAST, _IFF_LOOPBACK, _IFF_PTP, _IFF_RUNNING, _IFF_MULTICAST = \
        0x1, 0x2, 0x8, 0x10, 0x40, 0x1000
elif _DARWIN:
    _SIOCGIFFLAGS, _SIOCGIFADDR = 0xC0206911, 0xC0206921
    _IFF_UP, _IFF_BROADCAST, _IFF_LOOPBACK, _IFF_PTP, _IFF_RUNNING, _IFF_MULTICAST = \
        0x1, 0x2, 0x8, 0x10, 0x40, 0x8000
else:
    _SIOCGIFFLAGS = _SIOCGIFADDR = 0


@dataclasses.dataclass
class Interface:
    index: int
    name: str
    flags: int

    def has_ipv6(self) -> bool:
        if not _LINUX:
            return False
        try:
            with open("/proc/net/if_inet6", encoding="ascii") as f:
                return any(line.split()[-1] == self.name for line in f if line.strip())
        except OSError:
            return False

    def ipv4(self) -> str:
        return _ipv4_of(self.name)


def _ioctl(name: str, request: int) -> bytes:
    import fcntl  # not on Windows
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        return fcntl.ioctl(s.fileno(), request, struct.pack("256s", name.encode()[:15]))
    finally:
        s.close()


def _flags_of(name: str) -> int:
    if not _SIOCGIFFLAGS:
        return FLAG_UP | FLAG_MULTICAST | (FLAG_LOOPBACK if name == "lo" else 0)
    try:
        raw = struct.unpack("H", _ioctl(name, _SIOCGIFFLAGS)[16:18])[0]
    except OSError:
        return 0
    out = 0
    for native, portable in ((_IFF_UP, FLAG_UP), (_IFF_BROADCAST, FLAG_BROADCAST),
                             (_IFF_LOOPBACK, FLAG_LOOPBACK), (_IFF_PTP, FLAG_POINT_TO_POINT),
                             (_IFF_MULTICAST, FLAG_MULTICAST), (_IFF_RUNNING, FLAG_RUNNING)):
        if raw & native:
            out |= portable
    return out


def _ipv4_of(name: str) -> str:
    if not _SIOCGIFADDR:
        return ""
    try:
        return socket.inet_ntoa(_ioctl(name, _SIOCGIFADDR)[20:24])
    except OSError:
        return ""


def interfaces() -> list[Interface]:
    """net.Interfaces: every interface, in index order."""
    return [Interface(i, n, _flags_of(n)) for i, n in sorted(socket.if_nameindex())]


def interface_by_name(name: str) -> Interface:
    for i, n in socket.if_nameindex():
        if n == name:
            return Interface(i, n, _flags_of(n))
    raise GoError("route ip+net: no such network interface")


def set_ipv4_multicast_interface(s: socket.socket, iface: Interface) -> None:
    """Send multicast out of this interface: by index on Linux, by address elsewhere."""
    if _LINUX:
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF,
                     struct.pack("4s4si", b"\0" * 4, b"\0" * 4, iface.index))
        return
    addr = iface.ipv4()
    if not addr:
        raise GoError(f"setsockopt: no IPv4 address on {iface.name}")
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(addr))
