# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The sdk's Logger, in a module of its own so that every sdk module can import it."""

from __future__ import annotations

from .. import zlog

# Logger gathers the format and the destination of the diagnostics written here, and is a
# module variable so that it can be replaced -- by assigning sdk.appliance_log.Logger, before
# the first call: every fan-out thread reads it.
Logger: zlog.Logger = zlog.new_console_logger()
