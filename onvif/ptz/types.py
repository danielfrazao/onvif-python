# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# Portions of this file derive from the goonvif project, now use-go/onvif,
# originally distributed under the MIT License, see LICENSE.MIT,
# Copyright (c) 2018 Yakovlev Dmitry, Zhorzh Palanjyan, Crazybber.
#
# SPDX-License-Identifier: MIT

"""ONVIF ptz types, translated from ptz/types.go of the Go library."""

from __future__ import annotations

from typing import NewType, Optional

from .. import goxml, xsd
from ..goxml import struct, xf
from ..xsd import onvif


@struct
class Capabilities:
    EFlip: xsd.Boolean = xf("EFlip,attr", False)
    Reverse: xsd.Boolean = xf("Reverse,attr", False)
    GetCompatibleConfigurations: xsd.Boolean = xf("GetCompatibleConfigurations,attr", False)
    MoveStatus: xsd.Boolean = xf("MoveStatus,attr", False)
    StatusPosition: xsd.Boolean = xf("StatusPosition,attr", False)

# PTZ main types


@struct
class GetServiceCapabilities:
    __xml_name__ = "tptz:GetServiceCapabilities"


@struct
class GetServiceCapabilitiesResponse:
    Capabilities: Capabilities = xf("", factory=lambda: Capabilities())


@struct
class GetNodes:
    __xml_name__ = "tptz:GetNodes"


@struct
class GetNodesResponse:
    PTZNode: list[onvif.PTZNode] = xf("", factory=list)


@struct
class GetNode:
    __xml_name__ = "tptz:GetNode"
    NodeToken: onvif.ReferenceToken = xf("tptz:NodeToken")


@struct
class GetNodeResponse:
    PTZNode: onvif.PTZNode = xf("", factory=lambda: onvif.PTZNode())


@struct
class GetConfiguration:
    __xml_name__ = "tptz:GetConfiguration"
    # ptz.wsdl names this child PTZConfigurationToken, and it is a PTZ *configuration*
    # token, not a profile token. It used to be both misnamed and mistagged, so the device
    # received no token it recognised.
    PTZConfigurationToken: onvif.ReferenceToken = xf("tptz:PTZConfigurationToken")


@struct
class GetConfigurationResponse:
    PTZConfiguration: onvif.PTZConfiguration = xf("", factory=lambda: onvif.PTZConfiguration())


@struct
class GetConfigurations:
    __xml_name__ = "tptz:GetConfigurations"


@struct
class GetConfigurationsResponse:
    PTZConfiguration: list[onvif.PTZConfiguration] = xf("", factory=list)


@struct
class SetConfiguration:
    __xml_name__ = "tptz:SetConfiguration"
    PTZConfiguration: onvif.PTZConfiguration = xf("tptz:PTZConfiguration", factory=lambda: onvif.PTZConfiguration())
    ForcePersistence: xsd.Boolean = xf("tptz:ForcePersistence", False)


@struct
class SetConfigurationResponse:
    pass


@struct
class GetConfigurationOptions:
    __xml_name__ = "tptz:GetConfigurationOptions"
    # ptz.wsdl names this child ConfigurationToken -- note it differs from
    # GetConfiguration's PTZConfigurationToken -- and it too takes a configuration token.
    ConfigurationToken: onvif.ReferenceToken = xf("tptz:ConfigurationToken")


@struct
class GetConfigurationOptionsResponse:
    PTZConfigurationOptions: onvif.PTZConfigurationOptions = xf("", factory=lambda: onvif.PTZConfigurationOptions())


@struct
class SendAuxiliaryCommand:
    __xml_name__ = "tptz:SendAuxiliaryCommand"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    AuxiliaryData: onvif.AuxiliaryData = xf("tptz:AuxiliaryData")


@struct
class SendAuxiliaryCommandResponse:
    AuxiliaryResponse: onvif.AuxiliaryData = xf("")


@struct
class GetPresets:
    __xml_name__ = "tptz:GetPresets"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")


@struct
class GetPresetsResponse:
    Preset: list[onvif.PTZPreset] = xf("", factory=list)


@struct
class SetPreset:
    __xml_name__ = "tptz:SetPreset"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    PresetName: xsd.String = xf("tptz:PresetName")
    PresetToken: onvif.ReferenceToken = xf("tptz:PresetToken,omitempty")


@struct
class SetPresetResponse:
    PresetToken: onvif.ReferenceToken = xf("")


@struct
class RemovePreset:
    __xml_name__ = "tptz:RemovePreset"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    PresetToken: onvif.ReferenceToken = xf("tptz:PresetToken")


@struct
class RemovePresetResponse:
    pass


@struct
class GotoPreset:
    __xml_name__ = "tptz:GotoPreset"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    PresetToken: onvif.ReferenceToken = xf("tptz:PresetToken")
    Speed: Optional[onvif.PTZSpeed] = xf("tptz:Speed,omitempty", None)


@struct
class GotoPresetResponse:
    pass


@struct
class GotoHomePosition:
    __xml_name__ = "tptz:GotoHomePosition"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    Speed: Optional[onvif.PTZSpeed] = xf("tptz:Speed,omitempty", None)


@struct
class GotoHomePositionResponse:
    pass


@struct
class SetHomePosition:
    __xml_name__ = "tptz:SetHomePosition"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")


@struct
class SetHomePositionResponse:
    pass


@struct
class ContinuousMove:
    __xml_name__ = "tptz:ContinuousMove"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    Velocity: onvif.PTZSpeed = xf("tptz:Velocity", factory=lambda: onvif.PTZSpeed())
    Timeout: xsd.Duration = xf("tptz:Timeout,omitempty")


@struct
class ContinuousMoveResponse:
    pass


@struct
class RelativeMove:
    __xml_name__ = "tptz:RelativeMove"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    Translation: onvif.PTZVector = xf("tptz:Translation", factory=lambda: onvif.PTZVector())
    Speed: Optional[onvif.PTZSpeed] = xf("tptz:Speed,omitempty", None)


@struct
class RelativeMoveResponse:
    pass


@struct
class GetStatus:
    __xml_name__ = "tptz:GetStatus"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")


@struct
class GetStatusResponse:
    PTZStatus: onvif.PTZStatus = xf("", factory=lambda: onvif.PTZStatus())


@struct
class AbsoluteMove:
    __xml_name__ = "tptz:AbsoluteMove"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    Position: onvif.PTZVector = xf("tptz:Position", factory=lambda: onvif.PTZVector())
    Speed: Optional[onvif.PTZSpeed] = xf("tptz:Speed,omitempty", None)


@struct
class AbsoluteMoveResponse:
    pass


@struct
class GeoMove:
    __xml_name__ = "tptz:GeoMove"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    Target: onvif.GeoLocation = xf("tptz:Target", factory=lambda: onvif.GeoLocation())
    Speed: Optional[onvif.PTZSpeed] = xf("tptz:Speed,omitempty", None)
    AreaHeight: xsd.Float = xf("tptz:AreaHeight,omitempty", 0.0)
    AreaWidth: xsd.Float = xf("tptz:AreaWidth,omitempty", 0.0)


@struct
class GeoMoveResponse:
    pass


@struct
class Stop:
    """Stop halts the axes it names, and every axis when it names none.

    PanTilt and Zoom are pointers because docs/wsdl/ptz.wsdl:540 gives both minOccurs="0" and
    makes the absence, not the value, the instruction: "If PanTilt arguments are not present,
    this command stops these movements." So nil stops the axis, false explicitly leaves it
    running, and a plain bool could not hold the difference -- the zero Stop used to send
    false for both, which is a well-formed request to stop nothing at all.
    """

    __xml_name__ = "tptz:Stop"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    PanTilt: Optional[xsd.Boolean] = xf("tptz:PanTilt,omitempty", None)
    Zoom: Optional[xsd.Boolean] = xf("tptz:Zoom,omitempty", None)


@struct
class StopResponse:
    pass


@struct
class GetPresetTours:
    __xml_name__ = "tptz:GetPresetTours"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")


@struct
class GetPresetToursResponse:
    PresetTour: list[onvif.PresetTour] = xf("", factory=list)


@struct
class GetPresetTour:
    __xml_name__ = "tptz:GetPresetTour"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    PresetTourToken: onvif.ReferenceToken = xf("tptz:PresetTourToken")


@struct
class GetPresetTourResponse:
    PresetTour: onvif.PresetTour = xf("", factory=lambda: onvif.PresetTour())


@struct
class GetPresetTourOptions:
    __xml_name__ = "tptz:GetPresetTourOptions"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    PresetTourToken: onvif.ReferenceToken = xf("tptz:PresetTourToken")


@struct
class GetPresetTourOptionsResponse:
    Options: onvif.PTZPresetTourOptions = xf("", factory=lambda: onvif.PTZPresetTourOptions())


@struct
class CreatePresetTour:
    __xml_name__ = "tptz:CreatePresetTour"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")


@struct
class CreatePresetTourResponse:
    PresetTourToken: onvif.ReferenceToken = xf("")


@struct
class ModifyPresetTour:
    __xml_name__ = "tptz:ModifyPresetTour"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    PresetTour: onvif.PresetTour = xf("tptz:PresetTour", factory=lambda: onvif.PresetTour())


@struct
class ModifyPresetTourResponse:
    pass


@struct
class OperatePresetTour:
    __xml_name__ = "tptz:OperatePresetTour"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    PresetTourToken: onvif.ReferenceToken = xf("tptz:PresetTourToken")
    Operation: onvif.PTZPresetTourOperation = xf("tptz:Operation")


@struct
class OperatePresetTourResponse:
    pass


@struct
class RemovePresetTour:
    __xml_name__ = "tptz:RemovePresetTour"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")
    PresetTourToken: onvif.ReferenceToken = xf("tptz:PresetTourToken")


@struct
class RemovePresetTourResponse:
    pass


@struct
class GetCompatibleConfigurations:
    __xml_name__ = "tptz:GetCompatibleConfigurations"
    ProfileToken: onvif.ReferenceToken = xf("tptz:ProfileToken")


@struct
class GetCompatibleConfigurationsResponse:
    PTZConfiguration: onvif.PTZConfiguration = xf("", factory=lambda: onvif.PTZConfiguration())
