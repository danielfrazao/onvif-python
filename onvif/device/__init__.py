# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The ONVIF device service: its request and reply types and one call_<Method> per operation.

The package name is load-bearing: networking routes a request to the endpoint named after
the package its class lives in.
"""

from .types import *  # noqa: F401,F403
from .calls import *  # noqa: F401,F403
