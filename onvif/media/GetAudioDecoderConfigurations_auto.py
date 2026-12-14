# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

# Code generated : DO NOT EDIT.

from __future__ import annotations

from ..context import Context
from ..goxml import struct, xf
from ..networking import Client, read_and_parse
from .types import GetAudioDecoderConfigurations, GetAudioDecoderConfigurationsResponse


@struct
class _Body:
    GetAudioDecoderConfigurationsResponse: GetAudioDecoderConfigurationsResponse = xf(factory=GetAudioDecoderConfigurationsResponse)


@struct
class _Envelope:
    Header: _Empty = xf(factory=lambda: _Empty())
    Body: _Body = xf(factory=_Body)


@struct
class _Empty:
    pass


def call_GetAudioDecoderConfigurations(ctx: Context, dev: Client, request: GetAudioDecoderConfigurations) -> GetAudioDecoderConfigurationsResponse:
    """Forward the call to dev.call_method(), then parse the payload of the reply as a
    GetAudioDecoderConfigurationsResponse."""
    reply = _Envelope()
    http_reply = dev.call_method(ctx, request)
    read_and_parse(http_reply, reply, "GetAudioDecoderConfigurations")
    return reply.Body.GetAudioDecoderConfigurationsResponse
