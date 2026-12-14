# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Fake ONVIF cameras with real video, for developing and testing without hardware.

    python -m onvif.simulator --cameras 4

starts, on this machine:

- MediaMTX on rtsp://HOST:8554 (bundled in vendor/mediamtx, MIT licence);
- one publisher per camera, playing a test clip from onvif/simulator/media into
  rtsp://HOST:8554/camN, in a loop and in real time;
- one ONVIF endpoint per camera, http://HOST:8081/onvif/device_service for the first,
  8082 for the second, and so on, whose GetStreamUri points at its MediaMTX path;
- a WS-Discovery responder, so that ``onvif-cli discover`` and any VMS find the cameras.

Everything is Python's standard library plus the MediaMTX binary; FFmpeg is not needed.
"""

from __future__ import annotations

import os
import socket
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .camera import CameraConfig, FakeCamera, camera_uuid

__all__ = ["CameraConfig", "FakeCamera", "camera_uuid", "media_dir", "clips", "primary_ip", "Options"]


def media_dir() -> Path:
    return Path(__file__).resolve().parent / "media"


def clips() -> list[tuple[Path, Path]]:
    """The bundled (clip, snapshot) pairs, in camera order."""
    out = []
    for clip in sorted(media_dir().glob("cam*.h264")):
        out.append((clip, clip.with_suffix(".jpg")))
    return out


def primary_ip() -> str:
    """The address of the interface that holds the default route, 127.0.0.1 without one."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))  # TEST-NET-1: no packet is sent
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


@dataclass
class Options:
    cameras: int = 4
    host: str = ""
    base_port: int = 8081
    rtsp_host: str = ""
    rtsp_port: int = 8554
    user: str = ""
    password: str = field(default="", repr=False)
    ptz: bool = True
    motion_period: float = 20.0
    discovery: bool = True
    mediamtx: bool = True
    mediamtx_path: str = ""
    publish: bool = True

    def resolved_host(self) -> str:
        return self.host or os.environ.get("ONVIF_SIM_HOST") or primary_ip()
