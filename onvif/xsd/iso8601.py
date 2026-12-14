# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# Portions of this file derive from the goonvif project, now use-go/onvif,
# originally distributed under the MIT License, see LICENSE.MIT,
# Copyright (c) 2018 Yakovlev Dmitry, Zhorzh Palanjyan, Crazybber.
#
# SPDX-License-Identifier: MIT

"""ISO 8601 durations, as xs:duration spells them."""

from __future__ import annotations

import re

__all__ = ["Duration", "new_duration"]

# Empty means absent, which is why the quantifier is * rather than + with an alternation.
# Go's $ matches only at the very end of the text, which is Python's \Z; the Go spelling is
# kept for the error message.
_UNSIGNED_INTEGER = (re.compile(r"^[0-9]*\Z"), r"^[0-9]*$")
_UNSIGNED_DECIMAL = (re.compile(r"^([0-9]+(\.[0-9]+)?)?\Z"), r"^([0-9]+(\.[0-9]+)?)?$")


class Duration:
    """An xs:duration, one string per component, empty meaning absent."""

    __slots__ = ("years", "months", "days", "hours", "minutes", "seconds")

    def __init__(self, years: str = "", months: str = "", days: str = "", hours: str = "",
                 minutes: str = "", seconds: str = ""):
        self.years, self.months, self.days = years, months, days
        self.hours, self.minutes, self.seconds = hours, minutes, seconds

    def iso8601_duration(self) -> str:
        result = "P"
        if self.years:
            result += self.years + "Y"
        if self.months:
            result += self.months + "M"
        if self.days:
            result += self.days + "D"
        # Any of the three, not all three. The condition read && , so a duration carrying
        # only seconds -- which is what a PullMessages Timeout is (ONVIF Core section 9.1.2)
        # -- skipped the whole time section and came back as "PT0S".
        if self.hours or self.minutes or self.seconds:
            result += "T"
            if self.hours:
                result += self.hours + "H"
            if self.minutes:
                result += self.minutes + "M"
            if self.seconds:
                result += self.seconds + "S"
        if len(result) == 1:
            result += "T0S"
        return result

    ISO8601Duration = iso8601_duration


def new_duration(years: str, months: str, days: str, hours: str, minutes: str,
                 seconds: str) -> Duration:
    """Build a Duration, or raise ValueError naming the component that is not a number.

    Each component is validated whole: a schema pattern constrains the whole literal, which
    is what the anchors say. The lexical space is XML Schema Part 2 section 3.2.6: each
    component an unsigned integer and only the seconds fractional. Empty means absent.
    """
    for name, value, (pattern, spelled) in (
        ("years", years, _UNSIGNED_INTEGER),
        ("months", months, _UNSIGNED_INTEGER),
        ("days", days, _UNSIGNED_INTEGER),
        ("hours", hours, _UNSIGNED_INTEGER),
        ("minutes", minutes, _UNSIGNED_INTEGER),
        ("seconds", seconds, _UNSIGNED_DECIMAL),
    ):
        if not pattern.match(value):
            raise ValueError(f"{name} value = {value} does not match pattern {spelled}")
    return Duration(years, months, days, hours, minutes, seconds)


NewDuration = new_duration
