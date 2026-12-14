# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""A small zerolog: the structured, levelled logger the Go library and its CLI use.

Kept rather than replaced by :mod:`logging` because the library's diagnostics are written
against its shape -- ``Logger.trace().err(e).str("rpc", name).msg("device")`` -- and because
the CLI's promise about stderr (warnings and errors always, the rest by ``-v`` count) is a
statement about zerolog's levels and its global level gate.

Output is zerolog's ConsoleWriter format: time, three-letter level, message, then the
fields sorted by name with ``error`` first.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import sys
import threading
from typing import Any, Callable, Iterable, Optional, TextIO

__all__ = ["Logger", "Event", "TRACE", "DEBUG", "INFO", "WARN", "ERROR", "FATAL", "PANIC",
           "DISABLED", "set_global_level", "global_level", "new_console_logger",
           "ConsoleWriter", "JSONWriter"]

TRACE, DEBUG, INFO, WARN, ERROR, FATAL, PANIC = -1, 0, 1, 2, 3, 4, 5
NO_LEVEL, DISABLED = 6, 7

_LEVEL_NAMES = {TRACE: "trace", DEBUG: "debug", INFO: "info", WARN: "warn", ERROR: "error",
                FATAL: "fatal", PANIC: "panic"}
_LEVEL_SHORT = {TRACE: "TRC", DEBUG: "DBG", INFO: "INF", WARN: "WRN", ERROR: "ERR",
                FATAL: "FTL", PANIC: "PNC"}
_LEVEL_COLOR = {TRACE: 35, DEBUG: 33, INFO: 32, WARN: 31, ERROR: 31, FATAL: 31, PANIC: 31}

_global_level = TRACE
_global_lock = threading.Lock()


def set_global_level(level: int) -> None:
    """zerolog.SetGlobalLevel: gates every logger in the process."""
    global _global_level
    with _global_lock:
        _global_level = level


def global_level() -> int:
    return _global_level


def level_name(level: int) -> str:
    return _LEVEL_NAMES.get(level, "")


def _needs_quote(s: str) -> bool:
    return any(c in ' \\"=' or c < " " or c == "\x7f" for c in s) or s == ""


def _go_quote(s: str) -> str:
    from .goerrors import go_quote
    return go_quote(s)


class ConsoleWriter:
    """zerolog.ConsoleWriter with TimeFormat RFC3339."""

    def __init__(self, out: Optional[TextIO] = None, no_color: Optional[bool] = None):
        self.out = out
        self.no_color = no_color
        self._lock = threading.Lock()

    def _stream(self) -> TextIO:
        return self.out if self.out is not None else sys.stderr

    def write(self, level: int, fields: list[tuple[str, Any]], message: str,
              timestamp: Optional[_dt.datetime]) -> None:
        stream = self._stream()
        color = self.no_color is False or (self.no_color is None and _isatty(stream))

        def c(code: int, s: str) -> str:
            return f"\x1b[{code}m{s}\x1b[0m" if color else s

        parts: list[str] = []
        if timestamp is not None:
            parts.append(c(90, timestamp.astimezone().replace(microsecond=0).isoformat()
                           .replace("+00:00", "Z")))
        lv = _LEVEL_SHORT.get(level)
        if lv is not None:
            parts.append(c(_LEVEL_COLOR[level], lv) if level != INFO else c(32, lv))
        if message:
            parts.append(c(1, message) if level >= ERROR and color else message)
        names = sorted(n for n, _ in fields)
        if "error" in names:
            names.remove("error")
            names.insert(0, "error")
        values = {}
        for n, v in fields:
            values[n] = v
        for n in names:
            v = values[n]
            if isinstance(v, str):
                rendered = _go_quote(v) if _needs_quote(v) else v
            elif isinstance(v, bool):
                rendered = "true" if v else "false"
            elif v is None:
                rendered = "null"
            elif isinstance(v, (list, tuple)):
                rendered = json.dumps(list(v), ensure_ascii=False, separators=(",", ":"))
            else:
                rendered = str(v)
            if n == "error":
                parts.append(c(36, n + "=") + c(31, rendered))
            else:
                parts.append(c(36, n + "=") + rendered)
        line = " ".join(parts) + "\n"
        with self._lock:
            try:
                stream.write(line)
                stream.flush()
            except (OSError, ValueError):
                pass


class JSONWriter:
    """zerolog's default output: one JSON object per line."""

    def __init__(self, out: Optional[TextIO] = None):
        self.out = out
        self._lock = threading.Lock()

    def write(self, level: int, fields: list[tuple[str, Any]], message: str,
              timestamp: Optional[_dt.datetime]) -> None:
        obj: dict[str, Any] = {}
        if level in _LEVEL_NAMES:
            obj["level"] = _LEVEL_NAMES[level]
        for n, v in fields:
            obj[n] = v
        if timestamp is not None:
            obj["time"] = timestamp.astimezone().replace(microsecond=0).isoformat()
        if message:
            obj["message"] = message
        stream = self.out if self.out is not None else sys.stderr
        with self._lock:
            stream.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n")
            stream.flush()


def _isatty(stream: TextIO) -> bool:
    try:
        return stream.isatty() and os.environ.get("NO_COLOR") is None
    except (AttributeError, ValueError):
        return False


class Event:
    """One log line under construction. A disabled level yields a no-op Event."""

    __slots__ = ("_logger", "_level", "_fields", "_enabled")

    def __init__(self, logger: "Logger", level: int, enabled: bool):
        self._logger, self._level, self._enabled = logger, level, enabled
        self._fields: list[tuple[str, Any]] = []

    def enabled(self) -> bool:
        return self._enabled

    def _add(self, key: str, value: Any) -> "Event":
        if self._enabled:
            self._fields.append((key, value))
        return self

    def str(self, key: str, value: Any) -> "Event":
        return self._add(key, "" if value is None else f"{value}")

    def strs(self, key: str, values: Iterable[Any]) -> "Event":
        return self._add(key, [f"{v}" for v in (values or [])])

    def int(self, key: str, value: int) -> "Event":
        return self._add(key, int(value))

    def bool(self, key: str, value: bool) -> "Event":
        return self._add(key, bool(value))

    def float(self, key: str, value: float) -> "Event":
        return self._add(key, value)

    def dur(self, key: str, seconds: float) -> "Event":
        """A duration, rendered in milliseconds as zerolog does by default."""
        ms = seconds * 1000.0
        return self._add(key, int(ms) if ms == int(ms) else ms)

    def err(self, error: Optional[BaseException]) -> "Event":
        if error is None:
            return self
        return self._add("error", f"{error}")

    def interface(self, key: str, value: Any) -> "Event":
        return self._add(key, value)

    def msg(self, message: str = "") -> None:
        if not self._enabled:
            return
        self._logger._emit(self._level, self._fields, message)
        if self._level == FATAL:
            sys.exit(1)

    def msgf(self, fmt: str, *args: Any) -> None:
        self.msg(fmt % args if args else fmt)

    def send(self) -> None:
        self.msg("")


class Logger:
    """A zerolog.Logger: a writer, a minimum level and the fields of its context."""

    def __init__(self, writer: Any = None, level: int = TRACE, timestamp: bool = True,
                 context: Optional[list[tuple[str, Any]]] = None):
        self.writer = writer if writer is not None else ConsoleWriter()
        self.level = level
        self.timestamp = timestamp
        self.context = list(context or [])

    def with_level(self, level: int) -> "Logger":
        return Logger(self.writer, level, self.timestamp, self.context)

    def with_str(self, key: str, value: str) -> "Logger":
        return Logger(self.writer, self.level, self.timestamp, self.context + [(key, value)])

    def _event(self, level: int) -> Event:
        enabled = level >= self.level and level >= _global_level and level < NO_LEVEL
        if level in (FATAL, PANIC):
            enabled = True if _global_level <= level else enabled
        return Event(self, level, enabled)

    def _emit(self, level: int, fields: list[tuple[str, Any]], message: str) -> None:
        ts = _dt.datetime.now(_dt.timezone.utc) if self.timestamp else None
        self.writer.write(level, self.context + fields, message, ts)

    def trace(self) -> Event:
        return self._event(TRACE)

    def debug(self) -> Event:
        return self._event(DEBUG)

    def info(self) -> Event:
        return self._event(INFO)

    def warn(self) -> Event:
        return self._event(WARN)

    def error(self) -> Event:
        return self._event(ERROR)

    def fatal(self) -> Event:
        return self._event(FATAL)


def new_console_logger(out: Optional[TextIO] = None) -> Logger:
    """zerolog.New(ConsoleWriter{Out: os.Stderr, TimeFormat: RFC3339}).With().Timestamp()"""
    return Logger(ConsoleWriter(out), TRACE, True)
