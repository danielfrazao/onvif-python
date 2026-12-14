# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The process-wide state of the CLI: one logger, one HTTP client, one resolver.

Each is written before any camera is contacted and only read afterwards, which is the whole
of their concurrency story -- reloading credentials later would have to swap the reference
atomically, or not happen.
"""

from __future__ import annotations

from typing import Optional

from .. import zlog
from ..credentials import Resolver
from ..networking import DEFAULT_TIMEOUT, HTTPClient, Transport

Logger: zlog.Logger = zlog.new_console_logger()

# Per-request backstop, and for `subscribe` the only budget there is. The connection cap is
# the counterpart of the sdk fan-out: an embedded camera web server accepts a handful of
# connections and resets the rest, so the surplus queues inside do() instead.
http_client = HTTPClient(timeout=DEFAULT_TIMEOUT,
                         transport=Transport(max_conns_per_host=4, max_idle_conns_per_host=4))

# Built once by the root command before any camera is contacted.
resolver: Optional[Resolver] = None

# --basedir; empty means "not named", which tells a mistyped path from an absent default.
base_dir: str = ""

# The count of -v flags.
verbosity: int = 0
