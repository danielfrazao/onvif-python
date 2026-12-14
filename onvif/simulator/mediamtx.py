# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Find and run MediaMTX, the media server that holds the simulated cameras' streams.

MediaMTX (https://github.com/bluenviron/mediamtx, MIT licence) ships as a single binary.
The repository carries the release archives of the main platforms in vendor/mediamtx, so
that the simulator works on a machine without Internet access; the archive for this platform
is unpacked once into a cache directory.
"""

from __future__ import annotations

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path
from typing import Optional

__all__ = ["VERSION", "vendor_dir", "archive_name", "locate", "start"]

VERSION = "v1.22.1"


def vendor_dir() -> Path:
    """vendor/mediamtx at the root of the source tree, or $ONVIF_SIM_VENDOR."""
    env = os.environ.get("ONVIF_SIM_VENDOR")
    if env:
        return Path(env)
    source_tree = Path(__file__).resolve().parents[2] / "vendor" / "mediamtx"
    if source_tree.is_dir():
        return source_tree
    return Path.cwd() / "vendor" / "mediamtx"  # an installed package run from the checkout


def archive_name(system: Optional[str] = None, machine: Optional[str] = None) -> str:
    system = (system or platform.system()).lower()
    machine = (machine or platform.machine()).lower()
    arch = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(machine)
    if arch is None:
        raise RuntimeError(f"no bundled MediaMTX for the {machine} architecture")
    if system == "windows":
        return f"mediamtx_{VERSION}_windows_{arch}.zip"
    if system in ("linux", "darwin"):
        return f"mediamtx_{VERSION}_{system}_{arch}.tar.gz"
    raise RuntimeError(f"no bundled MediaMTX for {system}")


def _cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or (
        os.environ.get("LOCALAPPDATA") if sys.platform == "win32" else None) or str(Path.home() / ".cache")
    return Path(base) / "onvif-simulator"


def _verify(archive: Path) -> None:
    sums = archive.parent / "checksums.sha256"
    if not sums.exists():
        return
    for line in sums.read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == archive.name:
            h = hashlib.sha256(archive.read_bytes()).hexdigest()
            if h != parts[0]:
                raise RuntimeError(f"{archive}: checksum mismatch")
            return


def locate(explicit: str = "") -> Path:
    """The MediaMTX binary: the one given, one on PATH, or the bundled one unpacked."""
    if explicit:
        return Path(explicit)
    exe = "mediamtx.exe" if sys.platform == "win32" else "mediamtx"
    found = shutil.which("mediamtx")
    if found:
        return Path(found)
    archive = vendor_dir() / archive_name()
    target = _cache_dir() / archive.name.replace(".tar.gz", "").replace(".zip", "")
    binary = target / exe
    if binary.exists():
        return binary
    if not archive.exists():
        raise RuntimeError(f"MediaMTX not found: install it, pass --mediamtx, or provide {archive}")
    _verify(archive)
    target.mkdir(parents=True, exist_ok=True)
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            z.extractall(target)
    else:
        with tarfile.open(archive) as t:
            if hasattr(tarfile, "data_filter"):
                t.extractall(target, filter="data")
            else:
                t.extractall(target)
    binary.chmod(0o755)
    return binary


def start(binary: Path, rtsp_port: int = 8554, quiet: bool = True) -> subprocess.Popen:
    """Run MediaMTX with its own configuration file, the RTSP port set by environment.

    Its HLS (8888) and WebRTC (8889) servers stay on, so a browser can play the streams too:
    http://HOST:8888/cam1 or http://HOST:8889/cam1.
    """
    env = dict(os.environ, MTX_RTSPADDRESS=f":{rtsp_port}", MTX_RTMP="no", MTX_SRT="no")
    args = [str(binary)]
    config = binary.parent / "mediamtx.yml"
    if config.exists():
        args.append(str(config))
    out = subprocess.DEVNULL if quiet else None
    return subprocess.Popen(args, cwd=str(binary.parent), env=env, stdout=out, stderr=out)
