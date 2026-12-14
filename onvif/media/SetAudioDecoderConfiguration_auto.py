# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

# Code generated : DO NOT EDIT.

from __future__ import annotations

from ..context import Context
from ..goxml import struct, xf
from ..networking import Client, read_and_parse
from .types import SetAudioDecoderConfiguration, SetAudioDecoderConfigurationResponse


@struct
class _Body:
    SetAudioDecoderConfigurationResponse: SetAudioDecoderConfigurationResponse = xf(factory=SetAudioDecoderConfigurationResponse)


@struct
class _Envelope:
    Header: _Empty = xf(factory=lambda: _Empty())
    Body: _Body = xf(factory=_Body)


@struct
class _Empty:
    pass


def call_SetAudioDecoderConfiguration(ctx: Context, dev: Client, request: SetAudioDecoderConfiguration) -> SetAudioDecoderConfigurationResponse:
    """Forward the call to dev.call_method(), then parse the payload of the reply as a
    SetAudioDecoderConfigurationResponse."""
    reply = _Envelope()
    http_reply = dev.call_method(ctx, request)
    read_and_parse(http_reply, reply, "SetAudioDecoderConfiguration")
    return reply.Body.SetAudioDecoderConfigurationResponse
