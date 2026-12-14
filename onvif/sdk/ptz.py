# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import dataclasses
from typing import Optional

from .. import ptz
from ..context import Context
from ..xsd import onvif
from ._fanout import WaitGroup
from .rpcfailure import rpc_failure


@dataclasses.dataclass
class Ptz:
    # Optional, so that a failed GetServiceCapabilities is null in a dump.
    Capabilities: Optional[ptz.Capabilities] = None
    Nodes: list[onvif.PTZNode] = dataclasses.field(default_factory=list)
    Configuration: list[onvif.PTZConfiguration] = dataclasses.field(default_factory=list)


class FetchPTZMixin:
    _client: "object"

    def fetch_ptz(self, ctx: Context) -> Ptz:
        """Three independent operations concurrently, and the per-node detail fetches
        concurrently within one of them -- into a pre-sized list by index, so the result
        keeps the device's node order instead of finishing order."""
        out = Ptz()
        c = self._client
        wg = WaitGroup()

        def capabilities() -> None:
            try:
                out.Capabilities = ptz.call_GetServiceCapabilities(
                    ctx, c, ptz.GetServiceCapabilities()).Capabilities
            except Exception as err:
                rpc_failure(c, err, "GetServiceCapabilities").msg("ptz")

        def nodes() -> None:
            try:
                got = ptz.call_GetNodes(ctx, c, ptz.GetNodes())
            except Exception as err:
                rpc_failure(c, err, "GetNodes").msg("ptz")
                return
            detailed: list[Optional[onvif.PTZNode]] = [None] * len(got.PTZNode)
            inner = WaitGroup()
            for i, n in enumerate(got.PTZNode):
                def one(i: int = i, n: onvif.PTZNode = n) -> None:
                    try:
                        detailed[i] = ptz.call_GetNode(ctx, c, ptz.GetNode(NodeToken=n.Token)).PTZNode
                    except Exception as err:
                        rpc_failure(c, err, "GetNode").msg("ptz")
                inner.go(one)
            inner.wait()
            out.Nodes.extend(n for n in detailed if n is not None)

        def configurations() -> None:
            try:
                out.Configuration = ptz.call_GetConfigurations(ctx, c, ptz.GetConfigurations()).PTZConfiguration
            except Exception as err:
                rpc_failure(c, err, "GetConfigurations").msg("ptz")

        for f in (capabilities, nodes, configurations):
            wg.go(f)
        wg.wait()
        return out
