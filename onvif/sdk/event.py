# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import dataclasses
from typing import Optional

from .. import event
from ..context import Context
from ._fanout import WaitGroup
from .rpcfailure import rpc_failure


@dataclasses.dataclass
class Event:
    # Optional, so that a failed GetServiceCapabilities is null in a dump.
    Capabilities: Optional[event.Capabilities] = None
    Properties: event.GetEventPropertiesResponse = dataclasses.field(
        default_factory=event.GetEventPropertiesResponse)


class FetchEventMixin:
    _client: "object"

    def fetch_event(self, ctx: Context) -> Event:
        """Two operations concurrently, each writing its own field. Not first-error-cancels:
        a camera without the events service errors on both calls."""
        out = Event()
        c = self._client
        wg = WaitGroup()

        def capabilities() -> None:
            try:
                out.Capabilities = event.call_GetServiceCapabilities(
                    ctx, c, event.GetServiceCapabilities()).Capabilities
            except Exception as err:
                rpc_failure(c, err, "GetServiceCapabilities").msg("event")

        def properties() -> None:
            try:
                out.Properties = event.call_GetEventProperties(ctx, c, event.GetEventProperties())
            except Exception as err:
                rpc_failure(c, err, "GetEventProperties").msg("event")

        wg.go(capabilities)
        wg.go(properties)
        wg.wait()
        return out
