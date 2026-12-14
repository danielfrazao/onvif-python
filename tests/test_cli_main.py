# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Port of bin/onvif-cli/main_test.go, for the argparse tree."""

import ast
import io
import os
import signal
import sys

import pytest

from onvif import cli, context, zlog
from onvif.cli import _extract_persistent, _install_signals, _restore_signals, main, new_root_parser, verbosity_level

from conftest import REPO


def subparsers(parser):
    for action in parser._actions:
        if action.__class__.__name__ == "_SubParsersAction":
            return action
    return None


def test_basedir_and_verbose_are_one_flag_for_the_whole_tool():
    # Persistent flags are taken out wherever they stand, as cobra's are.
    for argv in (["--basedir", "/srv", "-vv", "dump", "all", "x"],
                 ["dump", "-v", "all", "--basedir=/srv", "-v", "x"]):
        rest, basedir, count = _extract_persistent(argv)
        assert basedir == "/srv" and count == 2 and rest == ["dump", "all", "x"]


@pytest.mark.parametrize("count,want", [(0, zlog.WARN), (1, zlog.INFO), (2, zlog.DEBUG), (3, zlog.TRACE), (9, zlog.TRACE)])
def test_verbosity_level(count, want):
    assert verbosity_level(count) == want
    assert verbosity_level(0) <= zlog.WARN


def test_every_dump_leaf_documents_its_argument():
    dump = subparsers(new_root_parser()).choices["dump"]
    leaves = subparsers(dump).choices
    assert {"all", "descriptor", "media", "ptz", "event", "profile", "device"} <= set(leaves)
    for name, leaf in leaves.items():
        assert "urn:uuid:" in leaf.epilog, name
        assert "TARGET" in leaf.format_usage(), name


def test_subscribe_documents_its_targets_and_takes_no_discovery_flag():
    root = new_root_parser()
    sub = subparsers(root).choices["subscribe"]
    assert "TARGET [TARGET ...]" in sub.format_usage()
    assert "urn:uuid:" in sub.epilog and "192.168.1.70:80" in sub.epilog
    assert not any("--all" in a.option_strings for a in sub._actions)
    with pytest.raises(cli.UsageError):
        root.parse_args(["subscribe"])
    assert root.parse_args(["subscribe", "a", "b", "c"]).targets == ["a", "b", "c"]


def _main_function():
    with open(os.path.join(REPO, "onvif", "cli", "__init__.py")) as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "main":
            return node
    pytest.fail("no main() in onvif/cli/__init__.py")


def test_main_does_not_bound_the_whole_process():
    for n in ast.walk(_main_function()):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
                and n.func.attr in ("with_timeout", "with_deadline"):
            pytest.fail("main() bounds the whole process; the budget belongs to run_one_shot")


def test_main_lets_a_second_signal_through():
    ctx, cancel = context.with_cancel(context.background())
    prev = _install_signals(cancel)
    try:
        handler = signal.getsignal(signal.SIGTERM)
        assert callable(handler)
        handler(signal.SIGTERM, None)
        assert ctx.err() is not None
        assert signal.getsignal(signal.SIGTERM) == signal.SIG_DFL
        assert signal.getsignal(signal.SIGINT) == signal.SIG_DFL
    finally:
        _restore_signals(prev)


@pytest.mark.parametrize("args", [[], ["dump"]])
def test_a_bare_invocation_says_which_commands_exist(args, capsys):
    assert main(args) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "COMMAND" in err or "SUBCOMMAND" in err
    assert ("discover" in err) if not args else ("descriptor" in err)
    assert "missing sub-command" in err
