# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""onvif-cli: discover, describe and watch the ONVIF cameras of the LAN.

Data goes to stdout and diagnostics to stderr, so ``onvif-cli dump all IP:PORT | jq`` works
as it looks. See README.md for the commands, the per-camera credentials and the verbosity.
"""

from __future__ import annotations

import argparse
import signal
import sys
from typing import Callable, Optional

from .. import context as gocontext
from .. import zlog
from ..context import Context
from ..goerrors import GoError
from . import state
from .credentials import build_resolver
from .discover import DiscoverOptions, discover, resolve_target
from .dump import (TARGET_HELP, dump_all, dump_descriptor, dump_device, dump_events,
                   dump_media, dump_profiles, dump_ptz)
from .interfaces import ALL_INTERFACES_HELP
from .subscribe import SUBSCRIBE_HELP, run_one_shot, subscribe

__all__ = ["main", "verbosity_level", "SHUTDOWN_SIGNALS", "ErrMissingSubcommand",
           "new_root_parser"]

ErrMissingSubcommand = GoError("missing sub-command")

# A graceful stop can be built on these. SIGKILL cannot be caught; SIGTERM is what kill,
# systemd and a container stop send.
SHUTDOWN_SIGNALS = [signal.SIGINT, signal.SIGTERM]


def verbosity_level(count: int) -> int:
    """A count of -v flags to the level below which nothing is printed.

    The default is warn, so that a run in which everything worked prints nothing on stderr;
    warnings and errors are not verbosity. One -v says what the tool is doing, two what it
    loaded and which credential it chose, three is the wire.
    """
    if count <= 0:
        return zlog.WARN
    if count == 1:
        return zlog.INFO
    if count == 2:
        return zlog.DEBUG
    return zlog.TRACE


class UsageError(GoError):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        self.print_usage(sys.stderr)
        raise UsageError(message)


_DUMP_LEAVES = [
    ("all", ["full"], "Dump the configuration of the given camera", dump_all),
    ("descriptor", ["minimal", "mini"], "Dump a general descriptor of the given camera", dump_descriptor),
    ("media", [], "Dump the information related to the Media service of the camera", dump_media),
    ("ptz", ["PTZ"], "Dump the information related to the PTZ service of the camera", dump_ptz),
    ("event", ["events", "evt"], "Dump the information related to the Events service of the camera", dump_events),
    ("profile", ["profiles", "prof"], "Dump the information related to the Profiles of the camera", dump_profiles),
    ("device", ["devices", "dev"], "Dump the information related to the core Device service of the camera", dump_device),
]

_PERSISTENT_HELP = """global options (before or after the command):
  --basedir DIR    base directory of the per-camera credential files, read from
                   DIR/credentials/*.json (default $ONVIF_BASEDIR, else ~/.onvif, else /etc/onvif)
  -v, --verbose    print more on stderr: -v what the tool is doing, -vv what it loaded and
                   which credentials it chose, -vvv the discovery probe and every per-call
                   failure. Warnings and errors are printed either way"""


def new_root_parser() -> argparse.ArgumentParser:
    fmt = argparse.RawDescriptionHelpFormatter
    root = _Parser(prog="onvif-cli", description="CLI Client for OnVif devices",
                   epilog=_PERSISTENT_HELP, formatter_class=fmt)
    sub = root.add_subparsers(dest="command", metavar="COMMAND", parser_class=_Parser)

    p = sub.add_parser("discover", aliases=["find", "crawl", "probe"], help="Discover the local cameras",
                       epilog=_PERSISTENT_HELP, formatter_class=fmt)
    p.add_argument("-a", "--all", action="store_true", help=ALL_INTERFACES_HELP)
    p.set_defaults(run=lambda ctx, a: run_one_shot(
        ctx, lambda c: discover(c, DiscoverOptions(all_interfaces=a.all))))

    p = sub.add_parser("streams", aliases=["stream"],
                       help="Print the stream URL for the cameras locally discovered",
                       epilog=_PERSISTENT_HELP, formatter_class=fmt)
    p.add_argument("-a", "--all", action="store_true", help=ALL_INTERFACES_HELP)
    p.set_defaults(run=lambda ctx, a: run_one_shot(
        ctx, lambda c: discover(c, DiscoverOptions(streams=True, all_interfaces=a.all))))

    p = sub.add_parser(
        "subscribe", aliases=["watch", "pull"],
        help="Stream the events of the given cameras, one JSON object per line",
        description="Stream the events of the given cameras, one JSON object per line.\n\n"
                    + TARGET_HELP + "\n\n" + SUBSCRIBE_HELP,
        epilog="examples:\n  onvif-cli subscribe 192.168.1.70:80\n"
               "  onvif-cli subscribe urn:uuid:a3f1c2d4-5b6e-4f70-8a9b-c1d2e3f4a5b6 192.168.1.71:80\n"
               "  onvif-cli discover | awk '$3 != \"-\" { print $3 }' | xargs onvif-cli subscribe\n\n"
               + _PERSISTENT_HELP,
        formatter_class=fmt)
    p.add_argument("targets", nargs="+", metavar="TARGET")
    p.set_defaults(run=lambda ctx, a: subscribe(ctx, a.targets))

    # "all" is deliberately not an alias of dump: a child of it already owns that name.
    dump = sub.add_parser("dump", aliases=["detail", "details"],
                          help="Dump the configuration of the given camera",
                          epilog=_PERSISTENT_HELP, formatter_class=fmt)
    leaves = dump.add_subparsers(dest="section", metavar="SUBCOMMAND", parser_class=_Parser)
    dump.set_defaults(run=None, missing=dump)
    for use, aliases, short, run in _DUMP_LEAVES:
        leaf = leaves.add_parser(
            use, aliases=aliases, help=short, description=short + ".\n\n" + TARGET_HELP,
            epilog=f"examples:\n  onvif-cli dump {use} 192.168.1.70:80\n"
                   f"  onvif-cli dump {use} urn:uuid:a3f1c2d4-5b6e-4f70-8a9b-c1d2e3f4a5b6\n\n"
                   + _PERSISTENT_HELP,
            formatter_class=fmt)
        leaf.add_argument("target", metavar="TARGET")
        leaf.set_defaults(run=_dump_runner(run), missing=None)
    root.set_defaults(run=None, missing=root)
    return root


def _dump_runner(run: Callable[[Context, object], None]) -> Callable[[Context, argparse.Namespace], None]:
    def go(ctx: Context, a: argparse.Namespace) -> None:
        def bounded(c: Context) -> None:
            run(c, resolve_target(c, a.target))
        run_one_shot(ctx, bounded)
    return go


def _extract_persistent(argv: list[str]) -> tuple[list[str], str, int]:
    """Pull the persistent flags out wherever they stand, as cobra's persistent flags do."""
    rest: list[str] = []
    basedir = ""
    count = 0
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--":
            rest.extend(argv[i:])
            break
        if a == "--basedir":
            if i + 1 >= len(argv):
                raise UsageError("flag needs an argument: --basedir")
            basedir = argv[i + 1]
            i += 2
            continue
        if a.startswith("--basedir="):
            basedir = a.split("=", 1)[1]
        elif a == "--verbose":
            count += 1
        elif a.startswith("-") and not a.startswith("--") and len(a) > 1 and set(a[1:]) == {"v"}:
            count += len(a) - 1
        else:
            rest.append(a)
        i += 1
    return rest, basedir, count


def main(argv: Optional[list[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    # The default level is set before parsing, because --help never reaches the line below.
    zlog.set_global_level(verbosity_level(0))

    ctx, cancel = gocontext.with_cancel(gocontext.background())
    installed = _install_signals(cancel)
    try:
        try:
            rest, state.base_dir, state.verbosity = _extract_persistent(args)
            parser = new_root_parser()
            ns = parser.parse_args(rest)
            if ns.run is None:
                # The usage error that the help is the answer to -- on stderr, since stdout
                # carries data.
                ns.missing.print_help(sys.stderr)
                raise ErrMissingSubcommand
            # Before anything that logs, including the credential loading.
            zlog.set_global_level(verbosity_level(state.verbosity))
            state.resolver = build_resolver(state.base_dir)
            ns.run(ctx, ns)
        except SystemExit as e:  # --help
            return int(e.code or 0)
        except BrokenPipeError:
            return 141
        except Exception as e:
            try:
                state.Logger.fatal().err(e).msg("Aborting")  # exits 1, as zerolog's Fatal
            except SystemExit:
                pass
            return 1
        state.Logger.debug().msg("Exiting")
        return 0
    finally:
        cancel()
        _restore_signals(installed)


def _install_signals(cancel: Callable[[], None]) -> dict:
    """The first signal asks for a graceful stop; the handlers are then restored to their
    default, so that the second one takes it -- `subscribe | less` left unread would
    otherwise only end with SIGKILL. A closed pipe ends the run the way it ends every other
    Unix filter."""
    previous: dict = {}
    try:
        previous[signal.SIGPIPE] = signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    except (AttributeError, ValueError):
        pass

    def handler(signum: int, frame: object) -> None:
        for s in SHUTDOWN_SIGNALS:
            try:
                signal.signal(s, signal.SIG_DFL)
            except ValueError:
                pass
        cancel()

    for s in SHUTDOWN_SIGNALS:
        try:
            previous[s] = signal.signal(s, handler)
        except ValueError:  # not the main thread
            pass
    return previous


def _restore_signals(previous: dict) -> None:
    for s, h in previous.items():
        try:
            signal.signal(s, h)
        except (ValueError, TypeError):
            pass
