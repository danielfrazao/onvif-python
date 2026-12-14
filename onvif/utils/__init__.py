# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The sentinel errors shared by every layer.

Each is a :class:`~onvif.goerrors.ConstError`: compared by identity, so that
:func:`~onvif.goerrors.errors_is` keeps working through a wrapping chain. Match them with
``errors_is(err, utils.ErrHTTP)``, never by message.
"""

from ..goerrors import ConstError

__all__ = ["ErrHTTP", "ErrNotOnvif", "ErrSOAPFault", "ErrNotAuthorized", "ErrDigestOffered",
           "ErrNoService"]

# ErrHTTP reports a non-200 reply from the device. Callers wrap it with the status.
ErrHTTP = ConstError("http request error")

# ErrNotOnvif reports a host that answered but does not speak ONVIF.
ErrNotOnvif = ConstError("not an ONVIF device")

# ErrSOAPFault reports that the device answered with a SOAP 1.2 fault rather than the
# response the operation declares. It is separate from ErrHTTP because the two answer
# different questions and a reply can be both. ONVIF Core section 5.11.2.1 makes the fault
# the only channel for an operation error and section 5.11.2.2 makes the ter: subcode the
# discriminator, while the HTTP status only says which half of SOAP 1.2's binding the fault
# fell into -- 400 for env:Sender, 500 for env:Receiver. A device that answers a fault with
# 200, which is not conformant and is common, yields this and no ErrHTTP at all.
ErrSOAPFault = ConstError("soap fault")

# ErrNotAuthorized reports that the device rejected our credentials. It is wrapped
# alongside ErrSOAPFault or ErrHTTP rather than instead of them.
#
# It exists because this one cause has to be told from every other per-call failure. ONVIF
# makes whole services and many operations conditional, so a fault usually means "this
# camera does not do that" -- which sdk deliberately swallows into an empty field. A rejected
# credential is not an answer about the camera at all: every other call will fail the same
# way. ONVIF Core section 5.11.2.2 Table 5 gives it the subcode ter:NotAuthorized; the HTTP
# binding gives it 401 or 403.
ErrNotAuthorized = ConstError("not authorized")

# ErrDigestOffered reports that the device's rejection carried an HTTP Digest challenge. It
# is wrapped alongside ErrNotAuthorized, never instead of it.
#
# Read it as "the device also speaks digest", not as "the device speaks only digest": every
# camera on the development bench sends this challenge on a refused password and then
# accepts WS-UsernameToken once the password is right. It is still worth surfacing, because
# ONVIF Core 5.12.1 makes digest the scheme a device shall be protected with and
# WS-UsernameToken the legacy exception, and only the exception is implemented here.
ErrDigestOffered = ConstError("device offered HTTP digest authentication")

# ErrNoService reports that the appliance advertises no endpoint for the service a request
# was addressed to. It is a property of the device, not a failure of the exchange: nothing
# was sent. ONVIF makes whole services conditional, so this is the error a conditional
# capability yields, and it must not be reported as a fault.
ErrNoService = ConstError("no endpoint for the service")
