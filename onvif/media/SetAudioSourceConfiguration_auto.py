# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

# Code generated : DO NOT EDIT.

from __future__ import annotations

from ..context import Context
from ..goxml import struct, xf
from ..networking import Client, read_and_parse
from .types import SetAudioSourceConfiguration, SetAudioSourceConfigurationResponse


@struct
class _Body:
    SetAudioSourceConfigurationResponse: SetAudioSourceConfigurationResponse = xf(factory=SetAudioSourceConfigurationResponse)


@struct
class _Envelope:
    Header: _Empty = xf(factory=lambda: _Empty())
    Body: _Body = xf(factory=_Body)


@struct
class _Empty:
    pass


def call_SetAudioSourceConfiguration(ctx: Context, dev: Client, request: SetAudioSourceConfiguration) -> SetAudioSourceConfigurationResponse:
    """Forward the call to dev.call_method(), then parse the payload of the reply as a
    SetAudioSourceConfigurationResponse."""
    reply = _Envelope()
    http_reply = dev.call_method(ctx, request)
    read_and_parse(http_reply, reply, "SetAudioSourceConfiguration")
    return reply.Body.SetAudioSourceConfigurationResponse
