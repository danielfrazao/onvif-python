# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The hand-written methods of each Profile client.

The generated profile_<Letter>_auto.py declares ``class Profile<Letter>(Profile<Letter>Ext)``:
its operations are generated from the manifest, and what is written by hand -- the fetch_*
snapshots, the pull point -- is mixed in from here. This is the Python spelling of the Go
package declaring methods of one type across several files.
"""

from __future__ import annotations

from .appliance import StreamURIMixin
from .device import FetchDeviceMixin
from .event import FetchEventMixin
from .media import FetchMediaMixin
from .profiles import FetchProfilesMixin
from .ptz import FetchPTZMixin
from .pullpoint import PullPoint


class ProfileSExt(FetchDeviceMixin, FetchMediaMixin, FetchPTZMixin, FetchEventMixin,
                  FetchProfilesMixin, StreamURIMixin):
    _client: object

    def new_pull_point(self, timeout: float, limit: int) -> PullPoint:
        """Prepare a pull-point subscription against this appliance, sending nothing.

        timeout is the PullMessages Timeout in seconds -- the longest one pull blocks on an
        idle camera -- and must stay below the HTTP client's timeout, since a pull is one
        exchange. limit caps one reply; ONVIF Core section 9.1.2 makes it a request, not a
        contract. has_event says whether the service is advertised at all.
        """
        return PullPoint(self, timeout, limit)  # type: ignore[arg-type]
