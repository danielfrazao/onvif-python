# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Publish an H.264 Annex-B file to an RTSP server, in a loop and in real time.

This is the "camera" half of a fake camera: it plays a pre-encoded clip into a media server
such as MediaMTX (RTSP ANNOUNCE/RECORD, RTP interleaved over the TCP connection, RFC 6184
packetization), so that the server can then hand the stream to any player -- RTSP, WebRTC,
HLS. Pure standard library, so it needs no FFmpeg on the machine it runs on.

The clip must be H.264 without B-frames, with SPS and PPS repeated before every IDR, and
its length a whole number of GOPs, so that looping is seamless. The clips shipped in
onvif/simulator/media are encoded that way.
"""

from __future__ import annotations

import base64
import hashlib
import os
import random
import socket
import struct
import threading
import time
from typing import Iterator, Optional
from urllib.parse import urlsplit

from .. import context as gocontext
from ..context import Context

__all__ = ["read_access_units", "Publisher", "publish", "RTSPError"]

MAX_PAYLOAD = 1400


class RTSPError(Exception):
    pass


def split_nals(data: bytes) -> list[bytes]:
    """The NAL units of an Annex-B byte stream, start codes removed."""
    out = []
    i, n = 0, len(data)
    starts = []
    while True:
        j = data.find(b"\x00\x00\x01", i)
        if j < 0:
            break
        starts.append(j + 3)
        i = j + 3
    for k, s in enumerate(starts):
        end = starts[k + 1] - 3 if k + 1 < len(starts) else n
        nal = data[s:end]
        # A four-byte start code leaves a trailing zero on the previous unit.
        while nal.endswith(b"\x00") and k + 1 < len(starts):
            nal = nal[:-1]
        if nal:
            out.append(nal)
    return out


def read_access_units(path: str) -> tuple[list[list[bytes]], bytes, bytes]:
    """The frames of a clip (each a list of NAL units), and its SPS and PPS.

    Without B-frames and with one slice per picture, every VCL NAL unit (types 1 and 5)
    closes a frame; the parameter sets and SEI before it belong to it.
    """
    with open(path, "rb") as f:
        nals = split_nals(f.read())
    sps = pps = b""
    frames: list[list[bytes]] = []
    pending: list[bytes] = []
    for nal in nals:
        t = nal[0] & 0x1F
        if t == 7 and not sps:
            sps = nal
        elif t == 8 and not pps:
            pps = nal
        if t == 9:  # access unit delimiters carry nothing over RTP
            continue
        pending.append(nal)
        if t in (1, 5):
            frames.append(pending)
            pending = []
    if not frames or not sps or not pps:
        raise RTSPError(f"{path}: not an H.264 Annex-B stream with SPS, PPS and pictures")
    return frames, sps, pps


def _profile_level_id(sps: bytes) -> str:
    return sps[1:4].hex()


def packetize(nal: bytes, last_of_frame: bool) -> Iterator[tuple[bytes, bool]]:
    """RFC 6184: a single-NAL-unit packet, or FU-A fragments; with the marker flag."""
    if len(nal) <= MAX_PAYLOAD:
        yield nal, last_of_frame
        return
    header = nal[0]
    fu_indicator = (header & 0xE0) | 28
    payload = nal[1:]
    first = True
    while payload:
        chunk, payload = payload[:MAX_PAYLOAD - 2], payload[MAX_PAYLOAD - 2:]
        fu_header = header & 0x1F
        if first:
            fu_header |= 0x80
        if not payload:
            fu_header |= 0x40
        first = False
        yield bytes([fu_indicator, fu_header]) + chunk, (not payload) and last_of_frame


class Publisher:
    """One RTSP publishing session: connect, announce, record, then send frames."""

    def __init__(self, url: str, clip: str, fps: float = 25.0, user: str = "", password: str = ""):
        self.url = url
        self.clip = clip
        self.fps = fps
        self.user, self.password = user, password
        self.frames, self.sps, self.pps = read_access_units(clip)
        self.cseq = 0
        self.session = ""
        self.sock: Optional[socket.socket] = None
        self.ssrc = random.getrandbits(32)
        self.seq = random.getrandbits(16)
        self._buf = b""
        self._auth: Optional[tuple[str, str, str]] = None  # realm, nonce, scheme
        self._lock = threading.Lock()

    # -- RTSP ------------------------------------------------------------------------------
    def _request(self, method: str, url: str, headers: dict[str, str], body: bytes = b"") -> tuple[int, dict, bytes]:
        for _ in range(2):
            self.cseq += 1
            lines = [f"{method} {url} RTSP/1.0", f"CSeq: {self.cseq}", "User-Agent: onvif-simulator"]
            if self.session:
                lines.append(f"Session: {self.session}")
            auth = self._authorization(method, url)
            if auth:
                lines.append(f"Authorization: {auth}")
            lines += [f"{k}: {v}" for k, v in headers.items()]
            if body:
                lines.append(f"Content-Length: {len(body)}")
            self.sock.sendall(("\r\n".join(lines) + "\r\n\r\n").encode() + body)  # type: ignore[union-attr]
            status, hdrs, rbody = self._response()
            if status == 401 and self.user and self._auth is None:
                self._auth = _parse_challenge(hdrs.get("www-authenticate", ""))
                continue
            return status, hdrs, rbody
        return status, hdrs, rbody

    def _authorization(self, method: str, url: str) -> str:
        if not self._auth:
            return ""
        realm, nonce, scheme = self._auth
        if scheme == "basic":
            return "Basic " + base64.b64encode(f"{self.user}:{self.password}".encode()).decode()
        ha1 = hashlib.md5(f"{self.user}:{realm}:{self.password}".encode()).hexdigest()
        ha2 = hashlib.md5(f"{method}:{url}".encode()).hexdigest()
        resp = hashlib.md5(f"{ha1}:{nonce}:{ha2}".encode()).hexdigest()
        return (f'Digest username="{self.user}", realm="{realm}", nonce="{nonce}", '
                f'uri="{url}", response="{resp}"')

    def _read_more(self) -> None:
        data = self.sock.recv(65536)  # type: ignore[union-attr]
        if not data:
            raise RTSPError("the server closed the connection")
        self._buf += data

    def _response(self) -> tuple[int, dict, bytes]:
        while b"\r\n\r\n" not in self._buf:
            self._read_more()
        head, self._buf = self._buf.split(b"\r\n\r\n", 1)
        lines = head.decode("latin-1").split("\r\n")
        status = int(lines[0].split()[1])
        hdrs = {}
        for line in lines[1:]:
            k, _, v = line.partition(":")
            hdrs[k.strip().lower()] = v.strip()
        n = int(hdrs.get("content-length", "0"))
        while len(self._buf) < n:
            self._read_more()
        body, self._buf = self._buf[:n], self._buf[n:]
        return status, hdrs, body

    def _sdp(self) -> bytes:
        sprop = (base64.b64encode(self.sps).decode() + "," + base64.b64encode(self.pps).decode())
        return ("v=0\r\no=- 0 0 IN IP4 127.0.0.1\r\ns=onvif-simulator\r\nc=IN IP4 0.0.0.0\r\nt=0 0\r\n"
                "m=video 0 RTP/AVP 96\r\na=rtpmap:96 H264/90000\r\n"
                f"a=fmtp:96 packetization-mode=1; profile-level-id={_profile_level_id(self.sps)}; "
                f"sprop-parameter-sets={sprop}\r\na=control:trackID=0\r\n").encode()

    def connect(self, timeout: float = 10.0) -> None:
        u = urlsplit(self.url)
        if u.username:
            self.user, self.password = u.username, u.password or ""
        host, port = u.hostname or "127.0.0.1", u.port or 554
        clean = f"rtsp://{host}:{port}{u.path}"
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        st, _, _ = self._request("OPTIONS", clean, {})
        st, _, _ = self._request("ANNOUNCE", clean, {"Content-Type": "application/sdp"}, self._sdp())
        if st != 200:
            raise RTSPError(f"ANNOUNCE {clean}: {st}")
        st, h, _ = self._request("SETUP", clean + "/trackID=0",
                                 {"Transport": "RTP/AVP/TCP;unicast;interleaved=0-1;mode=record"})
        if st != 200:
            raise RTSPError(f"SETUP {clean}: {st}")
        self.session = h.get("session", "").split(";")[0]
        st, _, _ = self._request("RECORD", clean, {"Range": "npt=0.000-"})
        if st != 200:
            raise RTSPError(f"RECORD {clean}: {st}")
        self.sock.settimeout(None)
        # The server sends RTCP and may send keep-alive replies: drain them so the socket
        # buffer never fills and blocks the server.
        threading.Thread(target=self._drain, daemon=True).start()

    def _drain(self) -> None:
        try:
            while self.sock is not None:
                if not self.sock.recv(65536):
                    return
        except OSError:
            return

    def _send_rtp(self, payload: bytes, marker: bool, ts: int) -> None:
        self.seq = (self.seq + 1) & 0xFFFF
        header = struct.pack("!BBHII", 0x80, (0x80 if marker else 0) | 96, self.seq, ts & 0xFFFFFFFF, self.ssrc)
        packet = header + payload
        self.sock.sendall(b"$\x00" + struct.pack("!H", len(packet)) + packet)  # type: ignore[union-attr]

    def run(self, ctx: Context) -> None:
        """Send the clip in a loop until ctx ends."""
        period = 1.0 / self.fps
        ticks = int(90000 / self.fps)
        start = time.monotonic()
        n = 0
        ts0 = random.getrandbits(32)
        try:
            while ctx.err() is None:
                frame = self.frames[n % len(self.frames)]
                ts = ts0 + n * ticks
                for i, nal in enumerate(frame):
                    for payload, marker in packetize(nal, i == len(frame) - 1):
                        self._send_rtp(payload, marker, ts)
                n += 1
                delay = start + n * period - time.monotonic()
                if delay > 0 and ctx.wait(delay):
                    break
        finally:
            self.close()

    def close(self) -> None:
        s, self.sock = self.sock, None
        if s is not None:
            try:
                s.close()
            except OSError:
                pass


def _parse_challenge(value: str) -> tuple[str, str, str]:
    scheme = value.split(" ", 1)[0].lower()
    params = {}
    for part in value[len(scheme):].split(","):
        k, _, v = part.strip().partition("=")
        params[k.strip().lower()] = v.strip().strip('"')
    return params.get("realm", ""), params.get("nonce", ""), scheme


def publish(ctx: Context, url: str, clip: str, fps: float = 25.0, retry: float = 2.0,
            log=None) -> None:
    """Keep publishing clip to url until ctx ends, reconnecting when the server goes away."""
    while ctx.err() is None:
        p = Publisher(url, clip, fps)
        try:
            p.connect()
            if log:
                log.info().str("url", url).str("clip", os.path.basename(clip)).msg("publishing")
            p.run(ctx)
        except (OSError, RTSPError) as e:
            if log:
                log.warn().str("url", url).err(e).msg("publishing failed, retrying")
            p.close()
        if ctx.err() is None:
            ctx.wait(retry)
