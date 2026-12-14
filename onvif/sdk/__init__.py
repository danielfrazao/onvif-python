# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The layer a caller wants: new_device connects to a camera and hands back an Appliance
offering one client per ONVIF Profile. See onvif.sdk.appliance for the contract."""

from . import appliance_log
from .appliance import Appliance, new_device, wrap_client
from .device import (CertificateX, DeviceDescriptor, DeviceNetwork, DeviceSecurity,
                     DeviceSystem, NetworkInterfaceX)
from .event import Event
from .media import (Audio, AudioEncoderConfiguration, AudioOutput, AudioSource, Media,
                    Video, VideoEncoderConfiguration, VideoSource)
from .profile_S_auto import ProfileS, new_profile_s
from .profiles import (MediaProfile, MediaProfiles, ProfileMedia, ProfilePTZ, ProfileUris,
                       ProtocolRTSP, StreamTypeDefault)
from .ptz import Ptz
from .pullpoint import ErrNoPullPoint, Item, Notification, PullPoint


def __getattr__(name: str):
    # sdk.Logger reads through to the replaceable module variable.
    if name == "Logger":
        return appliance_log.Logger
    raise AttributeError(name)
