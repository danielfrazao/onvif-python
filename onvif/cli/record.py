# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import dataclasses
import datetime as _dt
import re
import threading
import time
from typing import Callable, Optional, TextIO

from .. import gojson
from ..goerrors import GoError, errorf
from ..networking import ClientInfo
from ..sdk import Item, Notification
from . import state


@dataclasses.dataclass
class EventRecord:
    """One line of `subscribe` output: one ONVIF notification, flattened.

    The keys are lower case and ours; the names inside source, key and data are the
    device's own, copied verbatim, because they come from the message description the
    camera publishes (ONVIF Core section 9.4.1). Every value is a string, so that one jq
    filter works on every camera. Field order is JSON order: identity first, payload last.
    """

    Time: str = dataclasses.field(default="", metadata={"json": "time"})
    Received: str = dataclasses.field(default="", metadata={"json": "received"})
    Xaddr: str = dataclasses.field(default="", metadata={"json": "xaddr"})
    Uuid: str = dataclasses.field(default="", metadata={"json": "uuid,omitempty"})
    Topic: str = dataclasses.field(default="", metadata={"json": "topic"})
    Operation: str = dataclasses.field(default="", metadata={"json": "operation,omitempty"})
    Source: Optional[dict[str, str]] = dataclasses.field(default=None, metadata={"json": "source,omitempty"})
    Key: Optional[dict[str, str]] = dataclasses.field(default=None, metadata={"json": "key,omitempty"})
    Data: Optional[dict[str, str]] = dataclasses.field(default=None, metadata={"json": "data,omitempty"})


def format_rfc3339_nano(seconds: int, nanos: int) -> str:
    """time.RFC3339Nano in UTC for an instant given as whole seconds and nanoseconds."""
    t = _dt.datetime.fromtimestamp(seconds, _dt.timezone.utc)
    s = t.strftime("%Y-%m-%dT%H:%M:%S")
    if nanos:
        s += ("." + "%09d" % nanos).rstrip("0")
    return s + "Z"


def now_ns() -> int:
    return time.time_ns()


def new_event_record(now_ns_: int, dev: ClientInfo, n: Notification) -> EventRecord:
    """Shape one notification. The instant is an argument, so the rendering is a golden
    line in a test. uuid is absent, never "-", when the camera reported none."""
    return EventRecord(
        Time=event_time(n.UtcTime),
        Received=format_rfc3339_nano(now_ns_ // 1_000_000_000, now_ns_ % 1_000_000_000),
        Xaddr=dev.Xaddr,
        Uuid=dev.Uuid,
        Topic=n.Topic,
        Operation=n.Operation,
        Source=item_map(n.Source),
        Key=item_map(n.Key),
        Data=item_map(n.Data),
    )


_RFC3339 = re.compile(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?"
                      r"(Z|[+-]\d{2}:\d{2})\Z")


def event_time(utc: str) -> str:
    """Normalise the device's stamp to RFC3339Nano in UTC, so that "...Z" and "...+00:00"
    compare equal as text. Never corrected by the clock offset, and passed through unchanged
    when it will not parse: it is the device's own answer."""
    if not utc:
        return ""
    m = _RFC3339.match(utc)
    if not m:
        return utc
    y, mo, d, h, mi, s, frac, tz = m.groups()
    try:
        t = _dt.datetime(int(y), int(mo), int(d), int(h), int(mi), int(s), tzinfo=_dt.timezone.utc)
        if tz != "Z":
            sign = 1 if tz[0] == "+" else -1
            th, tm = int(tz[1:3]), int(tz[4:6])
            if th > 23 or tm > 59:
                return utc
            t -= sign * _dt.timedelta(hours=th, minutes=tm)
    except (ValueError, OverflowError):
        return utc
    nanos = int((frac or "0")[:9].ljust(9, "0"))
    return format_rfc3339_nano(int(t.timestamp()), nanos)


def item_map(items: list[Item]) -> Optional[dict[str, str]]:
    """One message group as name -> value; None for an empty one, so the key is omitted. A
    repeated name (which section 9.4.1 forbids) keeps the last, and says so at trace."""
    if not items:
        return None
    out: dict[str, str] = {}
    for item in items:
        if item.Name in out:
            state.Logger.trace().str("item", item.Name).msg(
                "duplicate item name in one message group, keeping the last")
        out[item.Name] = item.Value
    return out


class RecordWriter:
    """Owns the only thing in `subscribe` that writes to stdout.

    The lock is held across the whole write so that another camera cannot splice itself
    into the middle of a line. No buffering: `subscribe | jq` is watched live. A write that
    fails ends the run through ``cancel``.
    """

    def __init__(self, out: TextIO, cancel: Callable[[], None]):
        self._out = out
        self._cancel = cancel
        self._lock = threading.Lock()
        self._err: Optional[BaseException] = None
        self._count = 0

    def write(self, record: EventRecord) -> None:
        with self._lock:
            if self._err is not None:
                raise self._err
            try:
                self._out.write(gojson.encode_line(record))
                self._out.flush()
            except (OSError, ValueError) as e:
                self._err = errorf("writing to stdout: %w", GoError(str(e)))
                self._cancel()
                raise self._err from None
            self._count += 1

    def failure(self) -> Optional[BaseException]:
        with self._lock:
            return self._err

    def written(self) -> int:
        with self._lock:
            return self._count
