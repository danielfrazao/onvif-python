# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# Portions of this file derive from the goonvif project, now use-go/onvif,
# originally distributed under the MIT License, see LICENSE.MIT,
# Copyright (c) 2018 Yakovlev Dmitry, Zhorzh Palanjyan, Crazybber.
#
# SPDX-License-Identifier: MIT

"""ONVIF imaging types, translated from imaging/types.go of the Go library."""

from __future__ import annotations

from typing import NewType, Optional

from .. import goxml, xsd
from ..goxml import struct, xf
from ..xsd import onvif


@struct
class GetServiceCapabilities:
    __xml_name__ = "timg:GetServiceCapabilities"


@struct
class GetImagingSettings:
    __xml_name__ = "timg:GetImagingSettings"
    VideoSourceToken: onvif.ReferenceToken = xf("timg:VideoSourceToken")


@struct
class SetImagingSettings:
    __xml_name__ = "timg:SetImagingSettings"
    VideoSourceToken: onvif.ReferenceToken = xf("timg:VideoSourceToken")
    ImagingSettings: onvif.ImagingSettings20 = xf("timg:ImagingSettings", factory=lambda: onvif.ImagingSettings20())
    ForcePersistence: xsd.Boolean = xf("timg:ForcePersistence", False)


@struct
class GetOptions:
    __xml_name__ = "timg:GetOptions"
    VideoSourceToken: onvif.ReferenceToken = xf("timg:VideoSourceToken")


@struct
class Move:
    __xml_name__ = "timg:Move"
    VideoSourceToken: onvif.ReferenceToken = xf("timg:VideoSourceToken")
    Focus: onvif.FocusMove = xf("timg:Focus", factory=lambda: onvif.FocusMove())


@struct
class GetMoveOptions:
    __xml_name__ = "timg:GetMoveOptions"
    VideoSourceToken: onvif.ReferenceToken = xf("timg:VideoSourceToken")


@struct
class Stop:
    __xml_name__ = "timg:Stop"
    VideoSourceToken: onvif.ReferenceToken = xf("timg:VideoSourceToken")


@struct
class GetStatus:
    __xml_name__ = "timg:GetStatus"
    VideoSourceToken: onvif.ReferenceToken = xf("timg:VideoSourceToken")


@struct
class GetPresets:
    __xml_name__ = "timg:GetPresets"
    VideoSourceToken: onvif.ReferenceToken = xf("timg:VideoSourceToken")


@struct
class GetCurrentPreset:
    __xml_name__ = "timg:GetCurrentPreset"
    VideoSourceToken: onvif.ReferenceToken = xf("timg:VideoSourceToken")


@struct
class SetCurrentPreset:
    __xml_name__ = "timg:SetCurrentPreset"
    VideoSourceToken: onvif.ReferenceToken = xf("timg:VideoSourceToken")
    PresetToken: onvif.ReferenceToken = xf("timg:PresetToken")
