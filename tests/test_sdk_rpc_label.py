# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Port of sdk/rpc_label_test.go: every call_<Op> in the hand-written sdk is reported under
its own name, or its error is raised to the caller -- never dropped, never mislabelled."""

import ast
import glob
import os

from conftest import REPO

SDK = os.path.join(REPO, "onvif", "sdk")


def sdk_files():
    out = []
    for path in sorted(glob.glob(os.path.join(SDK, "*.py"))):
        if path.endswith("_auto.py"):
            continue
        with open(path) as f:
            out.append((path, ast.parse(f.read())))
    assert out
    return out


def wrapped_operation(node):
    for n in ast.walk(node):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr.startswith("call_"):
            return n.func.attr[len("call_"):]
    return None


def rpc_labels(node):
    found = []
    for n in ast.walk(node):
        if not isinstance(n, ast.Call):
            continue
        if isinstance(n.func, ast.Name) and n.func.id == "rpc_failure" and len(n.args) == 3:
            if isinstance(n.args[2], ast.Constant) and isinstance(n.args[2].value, str):
                found.append(n.args[2].value)
        if isinstance(n.func, ast.Attribute) and n.func.attr == "str" and len(n.args) == 2:
            k, v = n.args
            if isinstance(k, ast.Constant) and k.value == "rpc" and isinstance(v, ast.Constant):
                found.append(v.value)
    return found


def raises(handler):
    return any(isinstance(n, ast.Raise) for n in ast.walk(handler))


def call_sites():
    for path, tree in sdk_files():
        for node in ast.walk(tree):
            if isinstance(node, ast.Try):
                body = ast.Module(body=node.body, type_ignores=[])
                op = wrapped_operation(body)
                if op is not None:
                    yield path, node, op


def test_trace_label_matches_the_operation():
    sites = 0
    for path, node, op in call_sites():
        sites += 1
        where = f"{os.path.basename(path)}:{node.lineno}"
        assert node.handlers, f"{where}: call_{op} drops its error with nowhere to report it"
        handler = ast.Module(body=[h for h in node.handlers], type_ignores=[])
        labels = rpc_labels(handler)
        if not labels:
            assert raises(handler), f"{where}: call_{op} neither logs an rpc label nor raises"
            continue
        assert labels == [op], f"{where}: call_{op} logs rpc={labels}"
    assert sites >= 70, f"matched only {sites} call sites"


def operation_names():
    out = {}
    for pkg in ("device", "media", "ptz", "event"):
        with open(os.path.join(REPO, "onvif", pkg, "calls.txt")) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    out[line.split()[0]] = pkg
    assert out
    return out


def test_trace_labels_name_real_operations():
    ops = operation_names()
    for path, tree in sdk_files():
        for label in rpc_labels(tree):
            assert label in ops, f"{os.path.basename(path)}: rpc={label!r} is in no calls.txt"
