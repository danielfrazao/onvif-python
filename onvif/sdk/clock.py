# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import datetime as _dt

from ..xsd import onvif


def device_clock_offset(local: _dt.datetime, sdt: onvif.SystemDateTime) -> float:
    """deviceUTC - local, in seconds, or zero when the device reported no usable UTCDateTime.

    UTCDateTime and not LocalDateTime: the WS-Security Created stamp is a UTC instant, and
    the only offset a device reports beside LocalDateTime is a POSIX TZ string whose DST
    rules are not parsed here. docs/wsdl/devicemgmt.wsdl:2688 requires UTCDateTime.

    A zero Year means the optional element was absent or unparsed; the offset is then zero,
    which reproduces stamping in local time. There is deliberately no sanity clamp: a camera
    whose clock reads 1970 wants its token stamped in 1970. Out-of-range components are
    normalised the way Go's time.Date normalises them (month 13 is January of next year).
    """
    d = sdt.UTCDateTime
    if d.Date.Year == 0:
        return 0.0
    try:
        y, m = d.Date.Year, d.Date.Month
        y += (m - 1) // 12
        m = (m - 1) % 12 + 1
        device_utc = (_dt.datetime(y, m, 1, tzinfo=_dt.timezone.utc)
                      + _dt.timedelta(days=d.Date.Day - 1, hours=d.Time.Hour,
                                      minutes=d.Time.Minute, seconds=d.Time.Second))
    except (ValueError, OverflowError):
        return 0.0
    if local.tzinfo is None:
        local = local.replace(tzinfo=_dt.timezone.utc)
    return (device_utc - local.astimezone(_dt.timezone.utc)).total_seconds()
