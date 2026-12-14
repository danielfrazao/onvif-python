# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

from .. import utils, zlog
from ..goerrors import errors_is
from ..networking import Client
from . import appliance_log


def rpc_failure(client: Client, err: BaseException, rpc: str) -> zlog.Event:
    """The one place that decides how loudly a swallowed per-call failure is reported.

    Trace for almost all of them -- ONVIF makes whole services and many operations
    conditional, so a fault is usually the camera describing itself, and the zero field left
    behind is the truthful record of that. Warn for one cause only, and once per appliance:
    the device rejected our credentials, which says nothing about the camera and which every
    other call will repeat. client.note_auth_rejected answers True exactly once.
    """
    log = appliance_log.Logger
    if errors_is(err, utils.ErrNotAuthorized) and client.note_auth_rejected():
        log.warn().err(err).str("addr", client.xaddr()).str("rpc", rpc).msg(auth_advice(err))
    return log.trace().err(err).str("rpc", rpc)


def auth_advice(err: BaseException) -> str:
    """The sentence that tells the operator what to change: the credentials first, the
    scheme only once the password is certainly right."""
    rejected = "Camera rejected the credentials, whatever it reports will be incomplete"
    if errors_is(err, utils.ErrDigestOffered):
        return (rejected + "; it also offers HTTP digest, which this library does not speak, "
                "so a correct password can still be refused")
    return rejected
