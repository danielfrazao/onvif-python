# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""scripts/repo-check.sh, the part a script decides: every Python file carries the MIT
notice, the files with upstream code carry the provenance block, and the package below sdk
logs nothing."""

import glob
import os
import re

from conftest import REPO

NOTICE = "# Copyright (C) 2026 Daniel Frazão\n# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI\n#\n"
PROVENANCE = ["onvif/xsd/__init__.py", "onvif/xsd/iso8601.py", "onvif/xsd/onvif/__init__.py",
              "onvif/device/types.py", "onvif/media/types.py", "onvif/ptz/types.py",
              "onvif/event/types.py", "onvif/event/operation.py", "onvif/imaging/types.py",
              "onvif/analytics/types.py", "onvif/networking/__init__.py"]


def py_files():
    for path in glob.glob(os.path.join(REPO, "**", "*.py"), recursive=True):
        rel = os.path.relpath(path, REPO)
        if rel.startswith(("build", ".")) or "__pycache__" in rel:
            continue
        yield rel, path


def test_every_file_carries_the_licence_notice():
    for rel, path in py_files():
        with open(path) as f:
            head = f.read(600)
        if os.path.getsize(path) == 0:
            continue
        assert head.startswith(NOTICE), rel
        assert "SPDX-License-Identifier: MIT" in head, rel


def test_the_provenance_set():
    for rel in PROVENANCE:
        with open(os.path.join(REPO, rel)) as f:
            assert "Portions of this file derive from the goonvif project" in f.read(800), rel


def test_nothing_below_sdk_logs():
    for rel, path in py_files():
        if not rel.startswith("onvif/") or rel.startswith(("onvif/sdk/", "onvif/cli/", "onvif/codegen/", "onvif/simulator/")):
            continue
        with open(path) as f:
            src = f.read()
        assert not re.search(r"^\s*(import logging|from \.+ import .*\bzlog\b|print\()", src, re.M), rel
