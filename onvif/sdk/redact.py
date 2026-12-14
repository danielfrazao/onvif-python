# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import dataclasses
import typing
from typing import Any

from .. import xsd
from ..networking import without_userinfo


def redact_uris(v: Any) -> None:
    """Drop the account a device embedded in any URI reachable from v, in place.

    It exists for the structs this package hands back whole: a Capabilities block alone
    carries thirteen XAddr fields nested six types deep, and none of them passes through
    networking's add_endpoint. Reflective rather than thirteen assignments, so that a
    capability struct added later cannot reintroduce the leak silently.

    Only a field declared exactly xsd.AnyURI is rewritten: every URI in the ONVIF schema has
    that type, and nothing else does, so the walk cannot touch a field that merely looks
    like one.
    """
    _redact_value(v)


def _redact_value(v: Any) -> None:
    if v is None:
        return
    if isinstance(v, list):
        for item in v:
            _redact_value(item)
    elif isinstance(v, dict):
        for item in v.values():
            _redact_value(item)
    elif dataclasses.is_dataclass(v) and not isinstance(v, type):
        hints = typing.get_type_hints(type(v))
        for f in dataclasses.fields(v):
            if f.name.startswith("_"):
                continue
            fv = getattr(v, f.name)
            if hints.get(f.name) is xsd.AnyURI:
                if isinstance(fv, str):
                    setattr(v, f.name, without_userinfo(fv))
                continue
            _redact_value(fv)
