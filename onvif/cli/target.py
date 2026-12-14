# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import dataclasses

from .. import credentials
from ..goerrors import GoError, go_quote


@dataclasses.dataclass
class DeviceTarget:
    """What a TARGET argument designates: an address to connect to, or the WS-Discovery
    identifier of a camera to look up first. Exactly one field is set."""

    Xaddr: str = ""
    Uuid: str = ""  # canonical "urn:uuid:<lowercase uuid>"


def parse_device_target(arg: str) -> DeviceTarget:
    """Decide what the operator typed.

    Not "does it contain a colon": an IPv6 literal is full of them. An identifier is
    recognised positively -- either prefix, whatever follows it, or a bare UUID -- and
    everything else is an address passed through untouched. A DNS label spelled exactly
    like a UUID is read as an identifier; adding the port makes it an address again.
    """
    arg = arg.strip()
    if not arg:
        raise GoError("empty argument: expected IP:PORT or urn:uuid:<uuid>")
    lower = arg.lower()
    for prefix in ("urn:uuid:", "uuid:"):
        if not lower.startswith(prefix):
            continue
        if arg[len(prefix):] == "":
            raise GoError(f"invalid device identifier {go_quote(arg)}: {prefix} must be followed by "
                          "the identifier, as printed in the UUID column of `onvif-cli discover`")
        return DeviceTarget(Uuid=canonical_uuid(arg))
    if credentials.is_uuid(arg):
        return DeviceTarget(Uuid=canonical_uuid(arg))
    return DeviceTarget(Xaddr=arg)


def canonical_uuid(id: str) -> str:
    """The form ONVIF Core section 7.1 asks for, which `discover` prints."""
    return "urn:uuid:" + credentials.canonical_id(id)


def uuid_column(uuid: str) -> str:
    """The third column of `discover` and `streams`: "-" for a device that reported no
    endpoint reference. A rendering and nothing else -- it never reaches a lookup."""
    return uuid or "-"
