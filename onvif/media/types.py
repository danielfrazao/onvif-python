# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# Portions of this file derive from the goonvif project, now use-go/onvif,
# originally distributed under the MIT License, see LICENSE.MIT,
# Copyright (c) 2018 Yakovlev Dmitry, Zhorzh Palanjyan, Crazybber.
#
# SPDX-License-Identifier: MIT

"""ONVIF media types, translated from media/types.go of the Go library."""

from __future__ import annotations

from typing import NewType, Optional

from .. import goxml, xsd
from ..goxml import struct, xf
from ..xsd import onvif


@struct
class Capabilities:
    SnapshotUri: bool = xf("SnapshotUri,attr", False)
    Rotation: bool = xf("Rotation,attr", False)
    VideoSourceMode: bool = xf("VideoSourceMode,attr", False)
    OSD: bool = xf("OSD,attr", False)
    TemporaryOSDText: bool = xf("TemporaryOSDText,attr", False)
    EXICompression: bool = xf("EXICompression,attr", False)
    ProfileCapabilities: ProfileCapabilities = xf("", factory=lambda: ProfileCapabilities())
    StreamingCapabilities: StreamingCapabilities = xf("", factory=lambda: StreamingCapabilities())


@struct
class ProfileCapabilities:
    MaximumNumberOfProfiles: int = xf("MaximumNumberOfProfiles,attr", 0)


@struct
class StreamingCapabilities:
    RTPMulticast: bool = xf("RTPMulticast,attr", False)
    RTP_TCP: bool = xf("RTP_TCP,attr", False)
    RTP_RTSP_TCP: bool = xf("RTP_RTSP_TCP,attr", False)
    NonAggregateControl: bool = xf("NonAggregateControl,attr", False)
    NoRTSPStreaming: bool = xf("NoRTSPStreaming,attr", False)

# Media main types


@struct
class GetServiceCapabilities:
    __xml_name__ = "trt:GetServiceCapabilities"


@struct
class GetServiceCapabilitiesResponse:
    Capabilities: Capabilities = xf("", factory=lambda: Capabilities())


@struct
class GetVideoSources:
    __xml_name__ = "trt:GetVideoSources"


@struct
class GetVideoSourcesResponse:
    VideoSources: list[onvif.VideoSource] = xf("", factory=list)


@struct
class GetAudioSources:
    __xml_name__ = "trt:GetAudioSources"


@struct
class GetAudioSourcesResponse:
    AudioSources: list[onvif.AudioSource] = xf("", factory=list)


@struct
class GetAudioOutputs:
    __xml_name__ = "trt:GetAudioOutputs"


@struct
class GetAudioOutputsResponse:
    AudioOutputs: list[onvif.AudioOutput] = xf("", factory=list)


@struct
class CreateProfile:
    __xml_name__ = "trt:CreateProfile"
    Name: onvif.Name = xf("trt:Name")
    Token: onvif.ReferenceToken = xf("trt:Token")


@struct
class CreateProfileResponse:
    Profile: onvif.Profile = xf("", factory=lambda: onvif.Profile())


@struct
class GetProfile:
    __xml_name__ = "trt:GetProfile"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class GetProfileResponse:
    Profile: onvif.Profile = xf("", factory=lambda: onvif.Profile())


@struct
class GetProfiles:
    __xml_name__ = "trt:GetProfiles"


@struct
class GetProfilesResponse:
    Profiles: list[onvif.Profile] = xf("", factory=list)


@struct
class AddVideoEncoderConfiguration:
    __xml_name__ = "trt:AddVideoEncoderConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class AddVideoEncoderConfigurationResponse:
    pass


@struct
class RemoveVideoEncoderConfiguration:
    __xml_name__ = "trt:RemoveVideoEncoderConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class RemoveVideoEncoderConfigurationResponse:
    pass


@struct
class AddVideoSourceConfiguration:
    __xml_name__ = "trt:AddVideoSourceConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class AddVideoSourceConfigurationResponse:
    pass


@struct
class RemoveVideoSourceConfiguration:
    __xml_name__ = "trt:RemoveVideoSourceConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class RemoveVideoSourceConfigurationResponse:
    pass


@struct
class AddAudioEncoderConfiguration:
    __xml_name__ = "trt:AddAudioEncoderConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class AddAudioEncoderConfigurationResponse:
    pass


@struct
class RemoveAudioEncoderConfiguration:
    __xml_name__ = "trt:RemoveAudioEncoderConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class RemoveAudioEncoderConfigurationResponse:
    pass


@struct
class AddAudioSourceConfiguration:
    __xml_name__ = "trt:AddAudioSourceConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class AddAudioSourceConfigurationResponse:
    pass


@struct
class RemoveAudioSourceConfiguration:
    __xml_name__ = "trt:RemoveAudioSourceConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class RemoveAudioSourceConfigurationResponse:
    pass


@struct
class AddPTZConfiguration:
    __xml_name__ = "trt:AddPTZConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class AddPTZConfigurationResponse:
    pass


@struct
class RemovePTZConfiguration:
    __xml_name__ = "trt:RemovePTZConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class RemovePTZConfigurationResponse:
    pass


@struct
class AddVideoAnalyticsConfiguration:
    __xml_name__ = "trt:AddVideoAnalyticsConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class AddVideoAnalyticsConfigurationResponse:
    pass


@struct
class RemoveVideoAnalyticsConfiguration:
    __xml_name__ = "trt:RemoveVideoAnalyticsConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class RemoveVideoAnalyticsConfigurationResponse:
    pass


@struct
class AddMetadataConfiguration:
    __xml_name__ = "trt:AddMetadataConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class AddMetadataConfigurationResponse:
    pass


@struct
class RemoveMetadataConfiguration:
    __xml_name__ = "trt:RemoveMetadataConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class RemoveMetadataConfigurationResponse:
    pass


@struct
class AddAudioOutputConfiguration:
    __xml_name__ = "trt:AddAudioOutputConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class AddAudioOutputConfigurationResponse:
    pass


@struct
class RemoveAudioOutputConfiguration:
    __xml_name__ = "trt:RemoveAudioOutputConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class RemoveAudioOutputConfigurationResponse:
    pass


@struct
class AddAudioDecoderConfiguration:
    __xml_name__ = "trt:AddAudioDecoderConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class AddAudioDecoderConfigurationResponse:
    pass


@struct
class RemoveAudioDecoderConfiguration:
    __xml_name__ = "trt:RemoveAudioDecoderConfiguration"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class RemoveAudioDecoderConfigurationResponse:
    pass


@struct
class DeleteProfile:
    __xml_name__ = "trt:DeleteProfile"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class DeleteProfileResponse:
    pass


@struct
class GetVideoSourceConfigurations:
    __xml_name__ = "trt:GetVideoSourceConfigurations"


@struct
class GetVideoSourceConfigurationsResponse:
    Configurations: list[onvif.VideoSourceConfiguration] = xf("", factory=list)


@struct
class GetVideoEncoderConfigurations:
    __xml_name__ = "trt:GetVideoEncoderConfigurations"


@struct
class GetVideoEncoderConfigurationsResponse:
    Configurations: list[onvif.VideoEncoderConfiguration] = xf("", factory=list)


@struct
class GetAudioSourceConfigurations:
    __xml_name__ = "trt:GetAudioSourceConfigurations"


@struct
class GetAudioSourceConfigurationsResponse:
    Configurations: list[onvif.AudioSourceConfiguration] = xf("", factory=list)


@struct
class GetAudioEncoderConfigurations:
    __xml_name__ = "trt:GetAudioEncoderConfigurations"


@struct
class GetAudioEncoderConfigurationsResponse:
    Configurations: list[onvif.AudioEncoderConfiguration] = xf("", factory=list)


@struct
class GetVideoAnalyticsConfigurations:
    __xml_name__ = "trt:GetVideoAnalyticsConfigurations"


@struct
class GetVideoAnalyticsConfigurationsResponse:
    Configurations: list[onvif.VideoAnalyticsConfiguration] = xf("", factory=list)


@struct
class GetMetadataConfigurations:
    __xml_name__ = "trt:GetMetadataConfigurations"


@struct
class GetMetadataConfigurationsResponse:
    Configurations: list[onvif.MetadataConfiguration] = xf("", factory=list)


@struct
class GetAudioOutputConfigurations:
    __xml_name__ = "trt:GetAudioOutputConfigurations"


@struct
class GetAudioOutputConfigurationsResponse:
    Configurations: list[onvif.AudioOutputConfiguration] = xf("", factory=list)


@struct
class GetAudioDecoderConfigurations:
    __xml_name__ = "trt:GetAudioDecoderConfigurations"


@struct
class GetAudioDecoderConfigurationsResponse:
    Configurations: list[onvif.AudioDecoderConfiguration] = xf("", factory=list)


@struct
class GetVideoSourceConfiguration:
    __xml_name__ = "trt:GetVideoSourceConfiguration"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class GetVideoSourceConfigurationResponse:
    Configuration: onvif.VideoSourceConfiguration = xf("", factory=lambda: onvif.VideoSourceConfiguration())


@struct
class GetVideoEncoderConfiguration:
    __xml_name__ = "trt:GetVideoEncoderConfiguration"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class GetVideoEncoderConfigurationResponse:
    Configuration: onvif.VideoEncoderConfiguration = xf("", factory=lambda: onvif.VideoEncoderConfiguration())


@struct
class GetAudioSourceConfiguration:
    __xml_name__ = "trt:GetAudioSourceConfiguration"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class GetAudioSourceConfigurationResponse:
    Configuration: onvif.AudioSourceConfiguration = xf("", factory=lambda: onvif.AudioSourceConfiguration())


@struct
class GetAudioEncoderConfiguration:
    __xml_name__ = "trt:GetAudioEncoderConfiguration"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class GetAudioEncoderConfigurationResponse:
    Configuration: onvif.AudioEncoderConfiguration = xf("", factory=lambda: onvif.AudioEncoderConfiguration())


@struct
class GetVideoAnalyticsConfiguration:
    __xml_name__ = "trt:GetVideoAnalyticsConfiguration"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class GetVideoAnalyticsConfigurationResponse:
    Configuration: onvif.VideoAnalyticsConfiguration = xf("", factory=lambda: onvif.VideoAnalyticsConfiguration())


@struct
class GetMetadataConfiguration:
    __xml_name__ = "trt:GetMetadataConfiguration"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class GetMetadataConfigurationResponse:
    Configuration: onvif.MetadataConfiguration = xf("", factory=lambda: onvif.MetadataConfiguration())


@struct
class GetAudioOutputConfiguration:
    __xml_name__ = "trt:GetAudioOutputConfiguration"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class GetAudioOutputConfigurationResponse:
    Configuration: onvif.AudioOutputConfiguration = xf("", factory=lambda: onvif.AudioOutputConfiguration())


@struct
class GetAudioDecoderConfiguration:
    __xml_name__ = "trt:GetAudioDecoderConfiguration"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class GetAudioDecoderConfigurationResponse:
    Configuration: onvif.AudioDecoderConfiguration = xf("", factory=lambda: onvif.AudioDecoderConfiguration())


@struct
class GetCompatibleVideoEncoderConfigurations:
    __xml_name__ = "trt:GetCompatibleVideoEncoderConfigurations"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class GetCompatibleVideoEncoderConfigurationsResponse:
    Configurations: list[onvif.VideoEncoderConfiguration] = xf("", factory=list)


@struct
class GetCompatibleVideoSourceConfigurations:
    __xml_name__ = "trt:GetCompatibleVideoSourceConfigurations"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class GetCompatibleVideoSourceConfigurationsResponse:
    Configurations: list[onvif.VideoSourceConfiguration] = xf("", factory=list)


@struct
class GetCompatibleAudioEncoderConfigurations:
    __xml_name__ = "trt:GetCompatibleAudioEncoderConfigurations"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class GetCompatibleAudioEncoderConfigurationsResponse:
    Configurations: list[onvif.AudioEncoderConfiguration] = xf("", factory=list)


@struct
class GetCompatibleAudioSourceConfigurations:
    __xml_name__ = "trt:GetCompatibleAudioSourceConfigurations"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class GetCompatibleAudioSourceConfigurationsResponse:
    Configurations: list[onvif.AudioSourceConfiguration] = xf("", factory=list)


@struct
class GetCompatibleVideoAnalyticsConfigurations:
    __xml_name__ = "trt:GetCompatibleVideoAnalyticsConfigurations"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class GetCompatibleVideoAnalyticsConfigurationsResponse:
    Configurations: list[onvif.VideoAnalyticsConfiguration] = xf("", factory=list)


@struct
class GetCompatibleMetadataConfigurations:
    __xml_name__ = "trt:GetCompatibleMetadataConfigurations"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class GetCompatibleMetadataConfigurationsResponse:
    Configurations: list[onvif.MetadataConfiguration] = xf("", factory=list)


@struct
class GetCompatibleAudioOutputConfigurations:
    __xml_name__ = "trt:GetCompatibleAudioOutputConfigurations"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class GetCompatibleAudioOutputConfigurationsResponse:
    Configurations: list[onvif.AudioOutputConfiguration] = xf("", factory=list)


@struct
class GetCompatibleAudioDecoderConfigurations:
    __xml_name__ = "trt:GetCompatibleAudioDecoderConfigurations"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class GetCompatibleAudioDecoderConfigurationsResponse:
    Configurations: list[onvif.AudioDecoderConfiguration] = xf("", factory=list)


@struct
class SetVideoSourceConfiguration:
    __xml_name__ = "trt:SetVideoSourceConfiguration"
    Configuration: onvif.VideoSourceConfiguration = xf("trt:Configuration", factory=lambda: onvif.VideoSourceConfiguration())
    ForcePersistence: xsd.Boolean = xf("trt:ForcePersistence", False)


@struct
class SetVideoSourceConfigurationResponse:
    pass


@struct
class SetVideoEncoderConfiguration:
    __xml_name__ = "trt:SetVideoEncoderConfiguration"
    Configuration: onvif.VideoEncoderConfiguration = xf("trt:Configuration", factory=lambda: onvif.VideoEncoderConfiguration())
    ForcePersistence: xsd.Boolean = xf("trt:ForcePersistence", False)


@struct
class SetVideoEncoderConfigurationResponse:
    pass


@struct
class SetAudioSourceConfiguration:
    __xml_name__ = "trt:SetAudioSourceConfiguration"
    Configuration: onvif.AudioSourceConfiguration = xf("trt:Configuration", factory=lambda: onvif.AudioSourceConfiguration())
    ForcePersistence: xsd.Boolean = xf("trt:ForcePersistence", False)


@struct
class SetAudioSourceConfigurationResponse:
    pass


@struct
class SetAudioEncoderConfiguration:
    __xml_name__ = "trt:SetAudioEncoderConfiguration"
    Configuration: onvif.AudioEncoderConfiguration = xf("trt:Configuration", factory=lambda: onvif.AudioEncoderConfiguration())
    ForcePersistence: xsd.Boolean = xf("trt:ForcePersistence", False)


@struct
class SetAudioEncoderConfigurationResponse:
    pass


@struct
class SetVideoAnalyticsConfiguration:
    __xml_name__ = "trt:SetVideoAnalyticsConfiguration"
    Configuration: onvif.VideoAnalyticsConfiguration = xf("trt:Configuration", factory=lambda: onvif.VideoAnalyticsConfiguration())
    ForcePersistence: bool = xf("trt:ForcePersistence", False)


@struct
class SetVideoAnalyticsConfigurationResponse:
    pass


@struct
class SetMetadataConfiguration:
    __xml_name__ = "trt:SetMetadataConfiguration"
    Configuration: onvif.MetadataConfiguration = xf("trt:Configuration", factory=lambda: onvif.MetadataConfiguration())
    ForcePersistence: xsd.Boolean = xf("trt:ForcePersistence", False)


@struct
class SetMetadataConfigurationResponse:
    pass


@struct
class SetAudioOutputConfiguration:
    __xml_name__ = "trt:SetAudioOutputConfiguration"
    Configuration: onvif.AudioOutputConfiguration = xf("trt:Configuration", factory=lambda: onvif.AudioOutputConfiguration())
    ForcePersistence: bool = xf("trt:ForcePersistence", False)


@struct
class SetAudioOutputConfigurationResponse:
    pass


@struct
class SetAudioDecoderConfiguration:
    __xml_name__ = "trt:SetAudioDecoderConfiguration"
    Configuration: onvif.AudioDecoderConfiguration = xf("trt:Configuration", factory=lambda: onvif.AudioDecoderConfiguration())
    ForcePersistence: xsd.Boolean = xf("trt:ForcePersistence", False)


@struct
class SetAudioDecoderConfigurationResponse:
    pass


@struct
class GetVideoSourceConfigurationOptions:
    """The seven Get*ConfigurationOptions requests below all declare ConfigurationToken before
    ProfileToken, and both omitempty, because that is what docs/wsdl/media.wsdl declares: a
    two-element xs:sequence, ConfigurationToken first, both minOccurs="0". The schema sets
    elementFormDefault="qualified", so the order is normative and a transposed pair is a fault
    rather than a nicety -- and an optional token that is always emitted asks the device for
    the configuration whose token is the empty string.
    """

    __xml_name__ = "trt:GetVideoSourceConfigurationOptions"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken,omitempty")
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken,omitempty")


@struct
class GetVideoSourceConfigurationOptionsResponse:
    Options: onvif.VideoSourceConfigurationOptions = xf("", factory=lambda: onvif.VideoSourceConfigurationOptions())


@struct
class GetVideoEncoderConfigurationOptions:
    __xml_name__ = "trt:GetVideoEncoderConfigurationOptions"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken,omitempty")
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken,omitempty")


@struct
class GetVideoEncoderConfigurationOptionsResponse:
    Options: onvif.VideoEncoderConfigurationOptions = xf("", factory=lambda: onvif.VideoEncoderConfigurationOptions())


@struct
class GetAudioSourceConfigurationOptions:
    __xml_name__ = "trt:GetAudioSourceConfigurationOptions"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken,omitempty")
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken,omitempty")


@struct
class GetAudioSourceConfigurationOptionsResponse:
    Options: onvif.AudioSourceConfigurationOptions = xf("", factory=lambda: onvif.AudioSourceConfigurationOptions())


@struct
class GetAudioEncoderConfigurationOptions:
    __xml_name__ = "trt:GetAudioEncoderConfigurationOptions"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken,omitempty")
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken,omitempty")


@struct
class GetAudioEncoderConfigurationOptionsResponse:
    Options: onvif.AudioEncoderConfigurationOptions = xf("", factory=lambda: onvif.AudioEncoderConfigurationOptions())


@struct
class GetMetadataConfigurationOptions:
    __xml_name__ = "trt:GetMetadataConfigurationOptions"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken,omitempty")
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken,omitempty")


@struct
class GetMetadataConfigurationOptionsResponse:
    Options: onvif.MetadataConfigurationOptions = xf("", factory=lambda: onvif.MetadataConfigurationOptions())


@struct
class GetAudioOutputConfigurationOptions:
    __xml_name__ = "trt:GetAudioOutputConfigurationOptions"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken,omitempty")
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken,omitempty")


@struct
class GetAudioOutputConfigurationOptionsResponse:
    Options: onvif.AudioOutputConfigurationOptions = xf("", factory=lambda: onvif.AudioOutputConfigurationOptions())


@struct
class GetAudioDecoderConfigurationOptions:
    __xml_name__ = "trt:GetAudioDecoderConfigurationOptions"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken,omitempty")
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken,omitempty")


@struct
class GetAudioDecoderConfigurationOptionsResponse:
    Options: onvif.AudioDecoderConfigurationOptions = xf("", factory=lambda: onvif.AudioDecoderConfigurationOptions())


@struct
class GetGuaranteedNumberOfVideoEncoderInstances:
    __xml_name__ = "trt:GetGuaranteedNumberOfVideoEncoderInstances"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class GetGuaranteedNumberOfVideoEncoderInstancesResponse:
    TotalNumber: int = xf("", 0)
    JPEG: int = xf("", 0)
    H264: int = xf("", 0)
    MPEG4: int = xf("", 0)


@struct
class GetStreamUri:
    __xml_name__ = "trt:GetStreamUri"
    StreamSetup: onvif.StreamSetup = xf("trt:StreamSetup", factory=lambda: onvif.StreamSetup())
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class GetStreamUriResponse:
    MediaUri: onvif.MediaUri = xf("", factory=lambda: onvif.MediaUri())


@struct
class StartMulticastStreaming:
    __xml_name__ = "trt:StartMulticastStreaming"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class StartMulticastStreamingResponse:
    pass


@struct
class StopMulticastStreaming:
    __xml_name__ = "trt:StopMulticastStreaming"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class StopMulticastStreamingResponse:
    pass


@struct
class SetSynchronizationPoint:
    __xml_name__ = "trt:SetSynchronizationPoint"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class SetSynchronizationPointResponse:
    pass


@struct
class GetSnapshotUri:
    __xml_name__ = "trt:GetSnapshotUri"
    ProfileToken: onvif.ReferenceToken = xf("trt:ProfileToken")


@struct
class GetSnapshotUriResponse:
    MediaUri: onvif.MediaUri = xf("", factory=lambda: onvif.MediaUri())


@struct
class GetVideoSourceModes:
    __xml_name__ = "trt:GetVideoSourceModes"
    VideoSourceToken: onvif.ReferenceToken = xf("trt:VideoSourceToken")


@struct
class GetVideoSourceModesResponse:
    VideoSourceModes: list[onvif.VideoSourceMode] = xf("", factory=list)


@struct
class SetVideoSourceMode:
    __xml_name__ = "trt:SetVideoSourceMode"
    VideoSourceToken: onvif.ReferenceToken = xf("trt:VideoSourceToken")
    VideoSourceModeToken: onvif.ReferenceToken = xf("trt:VideoSourceModeToken")


@struct
class SetVideoSourceModeResponse:
    Reboot: bool = xf("", False)


@struct
class GetOSDs:
    __xml_name__ = "trt:GetOSDs"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class GetOSDsResponse:
    OSDs: onvif.OSDConfiguration = xf("", factory=lambda: onvif.OSDConfiguration())


@struct
class GetOSD:
    __xml_name__ = "trt:GetOSD"
    OSDToken: onvif.ReferenceToken = xf("trt:OSDToken")


@struct
class GetOSDResponse:
    OSD: onvif.OSDConfiguration = xf("", factory=lambda: onvif.OSDConfiguration())


@struct
class GetOSDOptions:
    __xml_name__ = "trt:GetOSDOptions"
    ConfigurationToken: onvif.ReferenceToken = xf("trt:ConfigurationToken")


@struct
class GetOSDOptionsResponse:
    OSDOptions: onvif.OSDConfigurationOptions = xf("", factory=lambda: onvif.OSDConfigurationOptions())


@struct
class SetOSD:
    __xml_name__ = "trt:SetOSD"
    OSD: onvif.OSDConfiguration = xf("trt:OSD", factory=lambda: onvif.OSDConfiguration())


@struct
class SetOSDResponse:
    pass


@struct
class CreateOSD:
    __xml_name__ = "trt:CreateOSD"
    OSD: onvif.OSDConfiguration = xf("trt:OSD", factory=lambda: onvif.OSDConfiguration())


@struct
class CreateOSDResponse:
    OSDToken: onvif.ReferenceToken = xf("")


@struct
class DeleteOSD:
    __xml_name__ = "trt:DeleteOSD"
    OSDToken: onvif.ReferenceToken = xf("trt:OSDToken")


@struct
class DeleteOSDResponse:
    pass
