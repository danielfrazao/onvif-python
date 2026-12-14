# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""onvif.simulator: the fake cameras answer this library, the RTSP publisher speaks RFC 6184
correctly, WS-Discovery finds the cameras, and the bundled MediaMTX accepts the streams."""

import hashlib
import os
import platform
import socket
import struct
import threading
import time

import pytest

from onvif import context, media, ptz, sdk, wsd, xsd
from onvif.goerrors import errors_is
from onvif.networking import ClientAuth, ClientInfo, HTTPClient
from onvif.utils import ErrNotAuthorized
from onvif.xsd import onvif as tt
from onvif.simulator import camera_uuid, clips
from onvif.simulator import mediamtx as mtx
from onvif.simulator.camera import CameraConfig, FakeCamera
from onvif.simulator.discovery import Responder
from onvif.simulator.rtsp import Publisher, packetize, read_access_units, split_nals

from conftest import REPO


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


@pytest.fixture
def cam():
    c = FakeCamera(CameraConfig(index=1, name="cam1", host="127.0.0.1", port=free_port(),
                                stream_uri="rtsp://127.0.0.1:8554/cam1",
                                snapshot_path=str(clips()[0][1]), motion_period=0))
    c.start()
    yield c
    c.close()


def profile_s(c, user="", password=""):
    dev = sdk.new_device(context.background(), ClientInfo(Xaddr=f"127.0.0.1:{c.cfg.port}"),
                         ClientAuth(user, password), HTTPClient())
    p, ok = dev.profile_s()
    assert ok
    return p


# -- the clips ------------------------------------------------------------------------------

def test_the_bundled_clips_loop_cleanly():
    pairs = clips()
    assert len(pairs) == 4
    for clip, snapshot in pairs:
        assert snapshot.exists()
        frames, sps, pps = read_access_units(str(clip))
        assert len(frames) == 500, clip  # 20 s at 25 fps
        assert sps[0] & 0x1F == 7 and pps[0] & 0x1F == 8
        # Starts on an IDR with its parameter sets, one IDR per second, so the loop is seamless.
        types = [[n[0] & 0x1F for n in f] for f in frames]
        assert 7 in types[0] and 8 in types[0] and types[0][-1] == 5
        assert sum(1 for t in types if t[-1] == 5) == 20


def test_split_nals_handles_three_and_four_byte_start_codes():
    data = b"\x00\x00\x00\x01\x67\xaa\x00\x00\x01\x68\xbb\x00\x00\x00\x01\x65\xcc\xdd"
    assert split_nals(data) == [b"\x67\xaa", b"\x68\xbb", b"\x65\xcc\xdd"]


def test_fu_a_fragments_reassemble():
    nal = bytes([0x65]) + os.urandom(5000)
    packets = list(packetize(nal, True))
    assert len(packets) > 1
    assert all(len(p) <= 1400 for p, _ in packets)
    assert [m for _, m in packets] == [False] * (len(packets) - 1) + [True]
    first, last = packets[0][0], packets[-1][0]
    assert first[0] & 0x1F == 28 and first[1] & 0x80 and last[1] & 0x40
    rebuilt = bytes([(first[0] & 0xE0) | (first[1] & 0x1F)]) + b"".join(p[2:] for p, _ in packets)
    assert rebuilt == nal
    assert list(packetize(b"\x41\x01", False)) == [(b"\x41\x01", False)]


class RTSPSink:
    """A minimal RTSP server that accepts one publisher and reassembles what it sends."""

    def __init__(self):
        self.srv = socket.socket()
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(1)
        self.port = self.srv.getsockname()[1]
        self.methods, self.sdp, self.packets = [], b"", []
        self.got = threading.Event()
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        conn, _ = self.srv.accept()
        buf = b""
        while True:
            data = conn.recv(65536)
            if not data:
                return
            buf += data
            while buf:
                if buf[:1] == b"$":
                    if len(buf) < 4:
                        break
                    n = struct.unpack("!H", buf[2:4])[0]
                    if len(buf) < 4 + n:
                        break
                    self.packets.append(buf[4:4 + n])
                    buf = buf[4 + n:]
                    if len(self.packets) > 200:
                        self.got.set()
                    continue
                if b"\r\n\r\n" not in buf:
                    break
                head, rest = buf.split(b"\r\n\r\n", 1)
                lines = head.decode().split("\r\n")
                hdrs = {l.split(":", 1)[0].lower(): l.split(":", 1)[1].strip() for l in lines[1:]}
                n = int(hdrs.get("content-length", 0))
                if len(rest) < n:
                    break
                body, buf = rest[:n], rest[n:]
                method = lines[0].split()[0]
                self.methods.append(method)
                if method == "ANNOUNCE":
                    self.sdp = body
                extra = "Session: 12345678;timeout=60\r\n" if method in ("SETUP", "RECORD") else ""
                if method == "SETUP":
                    extra += f"Transport: {hdrs['transport']}\r\n"
                conn.sendall(f"RTSP/1.0 200 OK\r\nCSeq: {hdrs['cseq']}\r\n{extra}\r\n".encode())


def test_the_publisher_speaks_rfc6184():
    sink = RTSPSink()
    clip = str(clips()[3][0])
    p = Publisher(f"rtsp://127.0.0.1:{sink.port}/cam4", clip, fps=250)
    p.connect()
    ctx, cancel = context.with_cancel(context.background())
    t = threading.Thread(target=p.run, args=(ctx,), daemon=True)
    t.start()
    assert sink.got.wait(10)
    cancel()
    t.join(5)
    assert sink.methods[:4] == ["OPTIONS", "ANNOUNCE", "SETUP", "RECORD"]
    assert b"H264/90000" in sink.sdp and b"sprop-parameter-sets=" in sink.sdp
    # Rebuild the first frames from RTP and compare them with the file.
    frames, _, _ = read_access_units(clip)
    rebuilt, current, nal, ts = [], [], b"", None
    seqs = []
    for pkt in sink.packets:
        assert pkt[0] == 0x80 and pkt[1] & 0x7F == 96
        seqs.append(struct.unpack("!H", pkt[2:4])[0])
        payload, marker = pkt[12:], bool(pkt[1] & 0x80)
        if payload[0] & 0x1F == 28:
            if payload[1] & 0x80:
                nal = bytes([(payload[0] & 0xE0) | (payload[1] & 0x1F)])
            nal += payload[2:]
            if payload[1] & 0x40:
                current.append(nal)
        else:
            current.append(payload)
        if marker:
            rebuilt.append(current)
            current = []
    assert all((b - a) & 0xFFFF == 1 for a, b in zip(seqs, seqs[1:]))
    assert len(rebuilt) > 10
    assert rebuilt[:10] == frames[:10]


# -- the ONVIF side ---------------------------------------------------------------------------

def test_profiles_stream_and_snapshot(cam):
    p = profile_s(cam)
    ctx = context.background()
    info = p.GetDeviceInformation(ctx, sdk_device().GetDeviceInformation())
    assert info.Manufacturer == "ONVIF Simulator" and info.SerialNumber == "SIM000001"
    profiles = p.GetProfiles(ctx, media.GetProfiles()).Profiles
    assert [x.Token for x in profiles] == ["Profile_1"]
    assert profiles[0].VideoEncoderConfiguration.Resolution.Width == 1280
    uri = p.GetStreamUri(ctx, media.GetStreamUri(ProfileToken="Profile_1")).MediaUri.Uri
    assert uri == "rtsp://127.0.0.1:8554/cam1"
    import urllib.request
    with urllib.request.urlopen(f"http://127.0.0.1:{cam.cfg.port}/snapshot.jpg") as r:
        assert r.read(3) == b"\xff\xd8\xff"


def sdk_device():
    from onvif import device
    return device


def test_ptz_moves(cam):
    p = profile_s(cam)
    assert p.has_ptz()
    ctx = context.background()
    p.AbsoluteMove(ctx, ptz.AbsoluteMove(ProfileToken="Profile_1", Position=tt.PTZVector(
        PanTilt=tt.Vector2D(X=0.5, Y=-0.25), Zoom=tt.Vector1D(X=0.75))))
    st = p.GetStatus(ctx, ptz.GetStatus(ProfileToken="Profile_1")).PTZStatus
    assert (st.Position.PanTilt.X, st.Position.PanTilt.Y, st.Position.Zoom.X) == (0.5, -0.25, 0.75)


def test_events_reach_a_pull_point(cam):
    p = profile_s(cam)
    pp = p.new_pull_point(2.0, 10)
    ctx = context.background()
    pp.subscribe(ctx)
    first = pp.pull(ctx)
    assert [n.Topic for n in first] == ["tns1:VideoSource/MotionAlarm"]
    threading.Timer(0.3, cam.trigger_motion, args=(True,)).start()
    t0 = time.monotonic()
    second = pp.pull(ctx)
    assert time.monotonic() - t0 < 1.9  # the pull returned as soon as the event came
    assert [(d.Name, d.Value) for d in second[0].Data] == [("State", "true")]
    pp.unsubscribe(ctx)
    assert not cam.subs


def test_authentication_is_enforced():
    c = FakeCamera(CameraConfig(index=2, name="cam2", host="127.0.0.1", port=free_port(),
                                stream_uri="rtsp://x/cam2", user="admin", password="s3cret",
                                motion_period=0))
    c.start()
    try:
        from onvif import device
        ok = profile_s(c, "admin", "s3cret")
        assert ok.GetDeviceInformation(context.background(), device.GetDeviceInformation()).Model
        bad = profile_s(c, "admin", "wrong")
        with pytest.raises(Exception) as e:
            bad.GetDeviceInformation(context.background(), device.GetDeviceInformation())
        assert errors_is(e.value, ErrNotAuthorized)
    finally:
        c.close()


def test_unknown_operations_get_action_not_supported(cam):
    status, body, _ = cam.handle("/onvif/device_service",
                                 '<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope"><s:Body>'
                                 '<SetHostname xmlns="http://www.onvif.org/ver10/device/wsdl"/></s:Body></s:Envelope>')
    assert status == 400 and "ter:ActionNotSupported" in body


# -- discovery --------------------------------------------------------------------------------

@pytest.mark.parametrize("flavor", ["FLAVOR_DRAFT2005", "FLAVOR_OASIS11"])
def test_the_responder_answers_a_probe(flavor):
    devices = [(camera_uuid(i), f"http://10.0.0.{i}:8081/onvif/device_service", ["onvif://x"]) for i in (1, 2)]
    r = Responder(lambda: devices, port=0)
    try:
        dialect = wsd._dialect(getattr(wsd, flavor))
        mid = wsd.new_message_id()
        probe = wsd.build_probe_message(mid, [], [], dialect).string().encode()
        replies = r.answer(probe)
        assert len(replies) == 2
        found = [m for rep in replies for m in wsd.parse_probe_matches(rep.decode(), mid)]
        assert [m.UUID for m in found] == [d[0] for d in devices]
        assert wsd._is_onvif_device(found[0].Types)
    finally:
        r.close()


# -- MediaMTX ---------------------------------------------------------------------------------

def test_the_vendored_archives_match_their_checksums():
    vendor = os.path.join(REPO, "vendor", "mediamtx")
    if not os.path.isdir(vendor):
        pytest.skip("vendor/mediamtx not present")
    with open(os.path.join(vendor, "checksums.sha256")) as f:
        sums = {n.lstrip("*"): h for h, n in (line.split() for line in f if line.strip())}
    archives = [n for n in os.listdir(vendor) if n.startswith("mediamtx_")]
    assert len(archives) == 5
    for name in archives:
        with open(os.path.join(vendor, name), "rb") as f:
            assert hashlib.sha256(f.read()).hexdigest() == sums[name], name
    assert os.path.exists(os.path.join(vendor, "LICENSE"))


def test_archive_names():
    assert mtx.archive_name("Linux", "x86_64") == "mediamtx_v1.22.1_linux_amd64.tar.gz"
    assert mtx.archive_name("Linux", "aarch64") == "mediamtx_v1.22.1_linux_arm64.tar.gz"
    assert mtx.archive_name("Windows", "AMD64") == "mediamtx_v1.22.1_windows_amd64.zip"
    assert mtx.archive_name("Darwin", "arm64") == "mediamtx_v1.22.1_darwin_arm64.tar.gz"


def rtsp_describe(port, path):
    s = socket.create_connection(("127.0.0.1", port), timeout=5)
    s.sendall(f"DESCRIBE rtsp://127.0.0.1:{port}/{path} RTSP/1.0\r\nCSeq: 1\r\nAccept: application/sdp\r\n\r\n".encode())
    data = b""
    while b"\r\n\r\n" not in data:
        data += s.recv(4096)
    head = data.split(b"\r\n\r\n", 1)[0].decode()
    n = int([l.split(":")[1] for l in head.split("\r\n") if l.lower().startswith("content-length")][0] or 0) \
        if "content-length" in head.lower() else 0
    body = data.split(b"\r\n\r\n", 1)[1]
    while len(body) < n:
        body += s.recv(4096)
    s.close()
    return int(head.split()[1]), body


def test_mediamtx_serves_what_the_publisher_sends():
    try:
        binary = mtx.locate()
    except RuntimeError as e:
        pytest.skip(str(e))
    port = free_port()
    server = mtx.start(binary, port)
    ctx, cancel = context.with_cancel(context.background())
    try:
        deadline = time.monotonic() + 10
        while True:
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
                break
            except OSError:
                assert time.monotonic() < deadline, "MediaMTX did not start"
                time.sleep(0.2)
        p = Publisher(f"rtsp://127.0.0.1:{port}/test", str(clips()[3][0]))
        p.connect()
        threading.Thread(target=p.run, args=(ctx,), daemon=True).start()
        time.sleep(1)
        status, sdp = rtsp_describe(port, "test")
        assert status == 200 and b"H264" in sdp
    finally:
        cancel()
        server.terminate()
        server.wait(5)
