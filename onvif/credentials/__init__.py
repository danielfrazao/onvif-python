# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Which credentials should be presented to the camera bearing this identifier?

A fleet is rarely uniform. The identifier is the device's WS-Discovery endpoint reference,
so the answer can be kept per camera in $BASEDIR/credentials/*.json and looked up by
whatever discovery reported, with a blanket credential behind it for the fleet that does
share one account.

The package sits below sdk: it raises errors and logs nothing. Never add a request class to
it: networking routes a request by the package its class lives in, and no device serves a
"credentials" endpoint.
"""

from .errorz import ErrDuplicateEntry, ErrMalformedFile
from .resolver import Chain, Resolver, Static, canonical_id, is_uuid
from .store import (MAX_FILE_BYTES, SUB_DIR, Store, insecure_mode, load, load_base,
                    load_base_if_present, load_fs)

__all__ = ["ErrDuplicateEntry", "ErrMalformedFile", "Chain", "Resolver", "Static",
           "canonical_id", "is_uuid", "MAX_FILE_BYTES", "SUB_DIR", "Store", "insecure_mode",
           "load", "load_base", "load_base_if_present", "load_fs"]
