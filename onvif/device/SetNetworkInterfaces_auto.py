# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

# Code generated : DO NOT EDIT.

from __future__ import annotations

from ..context import Context
from ..goxml import struct, xf
from ..networking import Client, read_and_parse
from .types import SetNetworkInterfaces, SetNetworkInterfacesResponse


@struct
class _Body:
    SetNetworkInterfacesResponse: SetNetworkInterfacesResponse = xf(factory=SetNetworkInterfacesResponse)


@struct
class _Envelope:
    Header: _Empty = xf(factory=lambda: _Empty())
    Body: _Body = xf(factory=_Body)


@struct
class _Empty:
    pass


def call_SetNetworkInterfaces(ctx: Context, dev: Client, request: SetNetworkInterfaces) -> SetNetworkInterfacesResponse:
    """Forward the call to dev.call_method(), then parse the payload of the reply as a
    SetNetworkInterfacesResponse."""
    reply = _Envelope()
    http_reply = dev.call_method(ctx, request)
    read_and_parse(http_reply, reply, "SetNetworkInterfaces")
    return reply.Body.SetNetworkInterfacesResponse
