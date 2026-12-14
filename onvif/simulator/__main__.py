# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""python -m onvif.simulator: run fake ONVIF cameras until interrupted."""

from __future__ import annotations

import argparse
import signal
import sys
import threading
import time
from typing import Optional

from .. import context, zlog
from . import Options, clips
from . import mediamtx as mtx
from .camera import CameraConfig, FakeCamera
from .discovery import Responder
from .rtsp import publish


def parse_args(argv: Optional[list[str]] = None) -> tuple[Options, int]:
    p = argparse.ArgumentParser(prog="onvif-simulator", description=__doc__)
    p.add_argument("-n", "--cameras", type=int, default=4, help="how many cameras (default 4)")
    p.add_argument("--host", default="", help="address the cameras advertise (default: this machine's main IP)")
    p.add_argument("--base-port", type=int, default=8081, help="ONVIF port of the first camera (default 8081)")
    p.add_argument("--rtsp-host", default="", help="host in the stream URIs (default: --host)")
    p.add_argument("--rtsp-port", type=int, default=8554, help="MediaMTX RTSP port (default 8554)")
    p.add_argument("--user", default="", help="require WS-Security with this user name")
    p.add_argument("--password", default="", help="the password that goes with --user")
    p.add_argument("--no-ptz", action="store_true", help="cameras without PTZ")
    p.add_argument("--motion-period", type=float, default=20.0,
                   help="seconds between motion events per camera, 0 for none (default 20)")
    p.add_argument("--no-discovery", action="store_true", help="do not answer WS-Discovery probes")
    p.add_argument("--no-mediamtx", action="store_true", help="do not start MediaMTX (one is already running)")
    p.add_argument("--mediamtx", default="", help="path of the MediaMTX binary to run")
    p.add_argument("--no-publish", action="store_true", help="do not publish video (ONVIF only)")
    p.add_argument("-v", "--verbose", action="count", default=0)
    a = p.parse_args(argv)
    if a.user and not a.password:
        p.error("--user needs --password")
    return Options(cameras=a.cameras, host=a.host, base_port=a.base_port, rtsp_host=a.rtsp_host,
                   rtsp_port=a.rtsp_port, user=a.user, password=a.password, ptz=not a.no_ptz,
                   motion_period=a.motion_period, discovery=not a.no_discovery,
                   mediamtx=not a.no_mediamtx, mediamtx_path=a.mediamtx,
                   publish=not a.no_publish), a.verbose


def _wait_port(host: str, port: int, timeout: float) -> bool:
    import socket
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            socket.create_connection((host, port), timeout=0.5).close()
            return True
        except OSError:
            time.sleep(0.2)
    return False


def main(argv: Optional[list[str]] = None) -> int:
    opts, verbosity = parse_args(argv)
    zlog.set_global_level([zlog.INFO, zlog.DEBUG, zlog.TRACE][min(verbosity, 2)])
    log = zlog.new_console_logger(sys.stderr)
    host = opts.resolved_host()
    rtsp_host = opts.rtsp_host or host
    media = clips()
    if not media:
        log.error().msg("no clips in onvif/simulator/media")
        return 1

    ctx, cancel = context.with_cancel(context.background())
    stopping = threading.Event()

    def on_signal(signum: int, frame: object) -> None:
        stopping.set()
        cancel()
    signal.signal(signal.SIGINT, on_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, on_signal)

    server = None
    if opts.mediamtx and opts.publish:
        try:
            binary = mtx.locate(opts.mediamtx_path)
        except RuntimeError as e:
            log.error().err(e).msg("cannot run MediaMTX")
            return 1
        if _wait_port("127.0.0.1", opts.rtsp_port, 0.3):
            log.error().int("rtsp_port", opts.rtsp_port) \
                .msg("the RTSP port is taken: is a MediaMTX already running? then use --no-mediamtx")
            return 1
        server = mtx.start(binary, opts.rtsp_port, quiet=verbosity < 2)
        if not _wait_port("127.0.0.1", opts.rtsp_port, 10):
            log.error().str("binary", str(binary)).msg("MediaMTX did not start")
            server.terminate()
            return 1
        log.info().str("binary", str(binary)).int("rtsp_port", opts.rtsp_port).msg("MediaMTX started")

    cameras: list[FakeCamera] = []
    threads = []
    try:
        for i in range(opts.cameras):
            clip, snapshot = media[i % len(media)]
            name = f"cam{i + 1}"
            cfg = CameraConfig(index=i + 1, name=name, host=host, port=opts.base_port + i,
                               stream_uri=f"rtsp://{rtsp_host}:{opts.rtsp_port}/{name}",
                               snapshot_path=str(snapshot) if snapshot.exists() else "",
                               user=opts.user, password=opts.password, ptz=opts.ptz,
                               motion_period=opts.motion_period)
            cam = FakeCamera(cfg, log)
            cam.start()
            cameras.append(cam)
            if opts.publish:
                t = threading.Thread(target=publish, daemon=True, args=(
                    ctx, f"rtsp://127.0.0.1:{opts.rtsp_port}/{name}", str(clip)), kwargs={"log": log})
                t.start()
                threads.append(t)
            log.info().str("camera", name).str("xaddr", cam.xaddr).str("stream", cfg.stream_uri) \
                .str("clip", clip.name).msg("camera ready")

        responder = None
        if opts.discovery:
            def devices() -> list[tuple[str, str, list[str]]]:
                return [(c.cfg.uuid, c.xaddr, ["onvif://www.onvif.org/Profile/Streaming",
                                               f"onvif://www.onvif.org/name/{c.cfg.name}",
                                               "onvif://www.onvif.org/location/simulator"])
                        for c in cameras]
            try:
                responder = Responder(devices, log=log)
                responder.start()
                log.info().msg("answering WS-Discovery probes on udp/3702")
            except OSError as e:
                log.warn().err(e).msg("WS-Discovery disabled")

        if opts.user:
            log.info().str("user", opts.user).msg("WS-Security required")
        log.info().msg("running, Ctrl-C to stop")
        while not stopping.wait(0.5):
            if server is not None and server.poll() is not None:
                log.error().int("status", server.returncode).msg("MediaMTX exited")
                return 1
    finally:
        cancel()
        for cam in cameras:
            cam.close()
        if server is not None:
            server.terminate()
            try:
                server.wait(5)
            except Exception:
                server.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
