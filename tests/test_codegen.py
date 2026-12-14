# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Ports of bin/onvif-codegen/{main,sdk}_test.go, plus the CI gate: regenerating every
generated file must reproduce what is committed."""

import filecmp
import glob
import os
import shutil

import pytest

from onvif import codegen
from onvif.codegen import CodegenError, GENERATED_SUFFIX, Method, get_methods

from conftest import REPO


def calls_file(tmp_path, content):
    p = tmp_path / "calls.txt"
    p.write_text(content)
    return str(p)


def test_get_methods_accepts_the_documented_syntax(tmp_path):
    content = ("# a comment\n\nGetProfiles\n  GetCapabilities  \nGetStreamUri # a trailing comment\n"
               "   # an indented comment\nSystemReboot")
    assert [m.name for m in get_methods(calls_file(tmp_path, content))] == [
        "GetProfiles", "GetCapabilities", "GetStreamUri", "SystemReboot"]


@pytest.mark.parametrize("content", ["getProfiles", "Get-Profiles", "../escape", "a/b", "",
                                     "# nothing here\n\n# still nothing"])
def test_get_methods_rejects_an_unusable_name(tmp_path, content):
    with pytest.raises(CodegenError):
        get_methods(calls_file(tmp_path, content))


def test_get_methods_reports_a_missing_file(tmp_path):
    with pytest.raises(CodegenError):
        get_methods(str(tmp_path / "absent.txt"))


def test_output_dir_requires_a_matching_package_directory(tmp_path):
    matching = tmp_path / "device"
    matching.mkdir()
    assert codegen._output_dir("device", str(matching / "calls.txt")) == str(matching)
    with pytest.raises(CodegenError) as e:
        codegen._output_dir("media", str(matching / "calls.txt"))
    assert "media" in str(e.value) and "device" in str(e.value)


def test_report_orphans_names_the_stale_file(tmp_path):
    for name in ("GetProfiles" + GENERATED_SUFFIX, "GetStreamUri" + GENERATED_SUFFIX, "types.py"):
        (tmp_path / name).write_text("x = 1\n")
    codegen._report_orphans(str(tmp_path), [Method("GetProfiles"), Method("GetStreamUri")])
    with pytest.raises(CodegenError) as e:
        codegen._report_orphans(str(tmp_path), [Method("GetProfiles")])
    assert "GetStreamUri" + GENERATED_SUFFIX in str(e.value)
    assert (tmp_path / ("GetStreamUri" + GENERATED_SUFFIX)).exists()
    assert "types.py" not in str(e.value)


def test_generated_files_are_current(tmp_path):
    """`go generate ./... && git diff --quiet`: regenerate into a copy and compare."""
    src = os.path.join(REPO, "onvif")
    copy = tmp_path / "onvif"
    shutil.copytree(src, copy, ignore=shutil.ignore_patterns("__pycache__"))
    for pkg in ("device", "media", "ptz", "event"):
        codegen.codegen_sdk(pkg, str(copy / pkg / "calls.txt"))
    codegen.codegen_profile("sdk", str(copy / "sdk" / "profiles"))
    generated = [p for p in glob.glob(os.path.join(src, "**", "*_auto.py"), recursive=True)]
    generated += [os.path.join(src, pkg, "calls.py") for pkg in ("device", "media", "ptz", "event")]
    assert len(generated) == 89 + 79 + 28 + 9 + 1 + 4
    for path in generated:
        rel = os.path.relpath(path, src)
        assert filecmp.cmp(path, copy / rel, shallow=False), f"{rel} is stale: run onvif-codegen"


def test_profile_manifest_rejects_an_unknown_operation(tmp_path):
    root = tmp_path / "root"
    shutil.copytree(os.path.join(REPO, "onvif"), root, ignore=shutil.ignore_patterns("__pycache__", "*.py"))
    manifest = root / "sdk" / "profiles" / "S.profile"
    manifest.write_text(manifest.read_text() + "\ndevice  Reboot  O  7.5\n")
    with pytest.raises(CodegenError) as e:
        codegen.codegen_profile("sdk", str(root / "sdk" / "profiles"))
    assert "Reboot" in str(e.value)
