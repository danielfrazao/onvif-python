# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

# Code generated : DO NOT EDIT.

from __future__ import annotations

from ..context import Context
from ..goxml import struct, xf
from ..networking import Client, read_and_parse
from .types import SetDot1XConfiguration, SetDot1XConfigurationResponse


@struct
class _Body:
    SetDot1XConfigurationResponse: SetDot1XConfigurationResponse = xf(factory=SetDot1XConfigurationResponse)


@struct
class _Envelope:
    Header: _Empty = xf(factory=lambda: _Empty())
    Body: _Body = xf(factory=_Body)


@struct
class _Empty:
    pass


def call_SetDot1XConfiguration(ctx: Context, dev: Client, request: SetDot1XConfiguration) -> SetDot1XConfigurationResponse:
    """Forward the call to dev.call_method(), then parse the payload of the reply as a
    SetDot1XConfigurationResponse."""
    reply = _Envelope()
    http_reply = dev.call_method(ctx, request)
    read_and_parse(http_reply, reply, "SetDot1XConfiguration")
    return reply.Body.SetDot1XConfigurationResponse
