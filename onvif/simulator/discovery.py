# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The device side of WS-Discovery: answer Probe messages with a ProbeMatch per camera.

One responder serves every simulated camera, since they share one host and the port 3702
can be bound once. Each Probe gets one datagram per camera, sent back to the address and port
it came from, with RelatesTo set to its MessageID. The answer uses the addressing namespace of
the probe, so both the 2004/08 and 2005/04 dialects work.
"""

from __future__ import annotations

import socket
import struct
import threading
import uuid as _uuid
from typing import Callable, Optional

from .. import etree

__all__ = ["Responder", "MULTICAST_GROUP", "PORT"]

MULTICAST_GROUP = "239.255.255.250"
PORT = 3702

_WSA_2004 = "http://schemas.xmlsoap.org/ws/2004/08/addressing"
_WSD_2005 = "http://schemas.xmlsoap.org/ws/2005/04/discovery"
_WSA_2005 = "http://www.w3.org/2005/08/addressing"
_WSD_2009 = "http://docs.oasis-open.org/ws-dd/ns/discovery/2009/01"


class Responder:
    def __init__(self, devices: Callable[[], list[tuple[str, str, list[str]]]],
                 interface_ip: str = "0.0.0.0", port: int = PORT, log: Optional[object] = None):
        """devices returns, for each camera: its urn:uuid, its XAddr and its scope URIs."""
        self.devices = devices
        self.log = log
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if hasattr(socket, "SO_REUSEPORT"):
            try:
                self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except OSError:
                pass
        self.sock.bind(("", port))
        mreq = struct.pack("4s4s", socket.inet_aton(MULTICAST_GROUP), socket.inet_aton(interface_ip))
        try:
            self.sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
        except OSError as e:  # no multicast route: unicast probes still work
            if log is not None:
                log.warn().err(e).msg("cannot join the WS-Discovery multicast group")
        self.sock.settimeout(0.5)
        self.stop = threading.Event()

    def start(self) -> None:
        threading.Thread(target=self._serve, daemon=True).start()

    def close(self) -> None:
        self.stop.set()
        self.sock.close()

    def _serve(self) -> None:
        while not self.stop.is_set():
            try:
                data, src = self.sock.recvfrom(65536)
            except socket.timeout:
                continue
            except OSError:
                return
            for reply in self.answer(data):
                try:
                    self.sock.sendto(reply, src)
                except OSError:
                    pass

    def answer(self, data: bytes) -> list[bytes]:
        """The replies to one datagram: one ProbeMatches per camera, or none."""
        doc = etree.Document()
        try:
            doc.read_from_string(data)
        except Exception:
            return []
        root = doc.root()
        if root is None or root.find_element("./Body/Probe") is None:
            return []
        mid = root.find_element("./Header/MessageID")
        message_id = mid.text().strip() if mid is not None else ""
        # Answer in the dialect of the probe.
        wsa = _WSA_2005 if _WSA_2005.encode() in data else _WSA_2004
        wsd = _WSD_2009 if _WSD_2009.encode() in data else _WSD_2005
        if self.log is not None:
            self.log.debug().str("message_id", message_id).msg("probe")
        return [self._match(wsa, wsd, message_id, uid, xaddr, scopes).encode()
                for uid, xaddr, scopes in self.devices()]

    @staticmethod
    def _match(wsa: str, wsd: str, relates_to: str, uid: str, xaddr: str, scopes: list[str]) -> str:
        return ('<?xml version="1.0" encoding="UTF-8"?>'
                '<SOAP-ENV:Envelope xmlns:SOAP-ENV="http://www.w3.org/2003/05/soap-envelope" '
                f'xmlns:wsa="{wsa}" xmlns:d="{wsd}" xmlns:dn="http://www.onvif.org/ver10/network/wsdl" '
                'xmlns:tds="http://www.onvif.org/ver10/device/wsdl">'
                "<SOAP-ENV:Header>"
                f"<wsa:MessageID>urn:uuid:{_uuid.uuid4()}</wsa:MessageID>"
                f"<wsa:RelatesTo>{relates_to}</wsa:RelatesTo>"
                f"<wsa:To>{wsa}{'/anonymous' if wsa == _WSA_2005 else '/role/anonymous'}</wsa:To>"
                f"<wsa:Action>{wsd}/ProbeMatches</wsa:Action>"
                "</SOAP-ENV:Header><SOAP-ENV:Body><d:ProbeMatches><d:ProbeMatch>"
                f"<wsa:EndpointReference><wsa:Address>{uid}</wsa:Address></wsa:EndpointReference>"
                "<d:Types>dn:NetworkVideoTransmitter tds:Device</d:Types>"
                f"<d:Scopes>{' '.join(scopes)}</d:Scopes>"
                f"<d:XAddrs>{xaddr}</d:XAddrs><d:MetadataVersion>1</d:MetadataVersion>"
                "</d:ProbeMatch></d:ProbeMatches></SOAP-ENV:Body></SOAP-ENV:Envelope>")
