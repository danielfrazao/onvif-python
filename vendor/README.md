# vendor/

Third-party files carried in the repository so that everything works on a machine without
Internet access. Nothing here is modified; `checksums.sha256` in each directory lets you check
that.

## mediamtx/ — MediaMTX v1.22.1

Media server (RTSP, RTMP, HLS, WebRTC, SRT) used by `onvif-simulator` to serve the cameras'
video. Release archives copied unchanged from
https://github.com/bluenviron/mediamtx/releases/tag/v1.22.1, with the upstream checksum file.

- Licence: **MIT** — see `mediamtx/LICENSE`.
- Platforms: Linux amd64 and arm64, Windows amd64, macOS amd64 and arm64.
- `onvif-simulator` unpacks the archive for the current platform into
  `~/.cache/onvif-simulator/` (Windows: `%LOCALAPPDATA%\onvif-simulator\`) on first use,
  after checking its SHA-256.

## wheels/ — pytest and its dependencies

To install the library and run its tests offline:

    python -m venv .venv
    .venv/bin/pip install --no-index --find-links vendor/wheels pytest .
    .venv/bin/python -m pytest

(on Windows: `.venv\Scripts\pip ...` and `.venv\Scripts\python ...`)

| Wheel | Licence | Why |
|---|---|---|
| pytest 9.2.0 | MIT | test runner |
| pluggy 1.7.0 | MIT | pytest |
| iniconfig 2.3.1 | MIT | pytest |
| exceptiongroup 1.3.2 | MIT | pytest, Python 3.10 only |
| tomli 2.5.0 | MIT | pytest, Python 3.10 only |
| setuptools 84.2.1 | MIT | builds `pip install .` without network |
| packaging 26.4 | Apache-2.0 OR BSD-2-Clause | pytest |
| pygments 2.21.0 | BSD-2-Clause | pytest |
| colorama 0.4.6 | BSD-3-Clause | pytest, Windows only |
| typing_extensions 4.16.0 | PSF-2.0 | exceptiongroup, Python 3.10–3.12 only |

The last four are not MIT but are permissive licences of the same family (no copyleft); pytest
cannot be installed without them.

The library itself, the CLI and the simulator need nothing outside Python's standard library.

## Not included

FFmpeg is not needed and not included (LGPL/GPL). The test clips in
`onvif/simulator/media/` were generated with it once, from its built-in test sources
(`testsrc`, `testsrc2`, `smptehdbars`, a drawn box); they are synthetic images with no
third-party content. Each is H.264 Constrained Baseline, 1280×720, 25 fps, 20 s, one IDR per
second with SPS/PPS repeated, so it loops seamlessly.
