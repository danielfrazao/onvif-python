# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# Portions of this file derive from the goonvif project, now use-go/onvif,
# originally distributed under the MIT License, see LICENSE.MIT,
# Copyright (c) 2018 Yakovlev Dmitry, Zhorzh Palanjyan, Crazybber.
#
# SPDX-License-Identifier: MIT

"""ONVIF onvif types, translated from xsd/onvif/onvif.go of the Go library."""

from __future__ import annotations

from typing import NewType, Optional

from ... import goxml, xsd
from ...goxml import struct, xf


# BUG(r): Enum types implemented as simple string

# TODO: enumerations
# TODO: type <typeName> struct {Any string} convert to type <typeName> AnyType
# TODO: process restrictions

# Capabilities is deliberately not one type: ONVIF gives each service its own element of
# that name with its own content, which is why MediaCapabilities, PTZCapabilities and their
# siblings exist separately below rather than sharing one.

# todo Add in buit in

# minLength value="3"
ContentType = NewType("ContentType", str)

DNSName = NewType("DNSName", xsd.Token)

ReferenceToken = NewType("ReferenceToken", xsd.String)

Name = NewType("Name", xsd.String)

OSDType = NewType("OSDType", xsd.String)

OSDPosConfigurationExtension = NewType("OSDPosConfigurationExtension", xsd.AnyType)

OSDReference = NewType("OSDReference", ReferenceToken)

OSDTextConfigurationExtension = NewType("OSDTextConfigurationExtension", xsd.AnyType)

OSDImgConfigurationExtension = NewType("OSDImgConfigurationExtension", xsd.AnyType)

OSDConfigurationExtension = NewType("OSDConfigurationExtension", xsd.AnyType)

BacklightCompensationMode = NewType("BacklightCompensationMode", xsd.String)

ExposureMode = NewType("ExposureMode", xsd.String)

ExposurePriority = NewType("ExposurePriority", xsd.String)

AutoFocusMode = NewType("AutoFocusMode", xsd.String)

IrCutFilterMode = NewType("IrCutFilterMode", xsd.String)

WideDynamicMode = NewType("WideDynamicMode", xsd.String)

WhiteBalanceMode = NewType("WhiteBalanceMode", xsd.String)

ImagingSettingsExtension = NewType("ImagingSettingsExtension", xsd.AnyType)

FocusConfiguration20Extension = NewType("FocusConfiguration20Extension", xsd.AnyType)

WhiteBalance20Extension = NewType("WhiteBalance20Extension", xsd.AnyType)

ImageStabilizationMode = NewType("ImageStabilizationMode", xsd.String)

ImageStabilizationExtension = NewType("ImageStabilizationExtension", xsd.AnyType)

IrCutFilterAutoAdjustmentExtension = NewType("IrCutFilterAutoAdjustmentExtension", xsd.AnyType)

ToneCompensationExtension = NewType("ToneCompensationExtension", xsd.AnyType)

DefoggingExtension = NewType("DefoggingExtension", xsd.AnyType)

ImagingSettingsExtension204 = NewType("ImagingSettingsExtension204", xsd.AnyType)

VideoSourceExtension2 = NewType("VideoSourceExtension2", xsd.AnyType)

RotateMode = NewType("RotateMode", xsd.String)

RotateExtension = NewType("RotateExtension", xsd.AnyType)

SceneOrientationMode = NewType("SceneOrientationMode", xsd.String)

VideoEncoding = NewType("VideoEncoding", xsd.String)

Mpeg4Profile = NewType("Mpeg4Profile", xsd.String)

H264Profile = NewType("H264Profile", xsd.String)

IPType = NewType("IPType", xsd.String)

# IPv4 address
IPv4Address = NewType("IPv4Address", xsd.Token)

# IPv6 address
IPv6Address = NewType("IPv6Address", xsd.Token)

AudioEncoding = NewType("AudioEncoding", xsd.String)

ItemListExtension = NewType("ItemListExtension", xsd.AnyType)

AnalyticsEngineConfigurationExtension = NewType("AnalyticsEngineConfigurationExtension", xsd.AnyType)

RuleEngineConfigurationExtension = NewType("RuleEngineConfigurationExtension", xsd.AnyType)

EFlipMode = NewType("EFlipMode", xsd.String)

ReverseMode = NewType("ReverseMode", xsd.String)

PTControlDirectionExtension = NewType("PTControlDirectionExtension", xsd.AnyType)

PTZConfigurationExtension2 = NewType("PTZConfigurationExtension2", xsd.AnyType)

FilterType = NewType("FilterType", xsd.AnyType)

SubscriptionPolicy = NewType("SubscriptionPolicy", xsd.AnyType)

MetadataConfigurationExtension = NewType("MetadataConfigurationExtension", xsd.AnyType)

ProfileExtension2 = NewType("ProfileExtension2", xsd.AnyType)

RotateOptionsExtension = NewType("RotateOptionsExtension", xsd.AnyType)

VideoEncoderOptionsExtension2 = NewType("VideoEncoderOptionsExtension2", xsd.AnyType)

AudioSourceOptionsExtension = NewType("AudioSourceOptionsExtension", xsd.AnyType)

PTZStatusFilterOptionsExtension = NewType("PTZStatusFilterOptionsExtension", xsd.AnyType)

MetadataConfigurationOptionsExtension2 = NewType("MetadataConfigurationOptionsExtension2", xsd.AnyType)

AudioDecoderConfigurationOptionsExtension = NewType("AudioDecoderConfigurationOptionsExtension", xsd.AnyType)

StreamType = NewType("StreamType", xsd.String)

# enum
TransportProtocol = NewType("TransportProtocol", xsd.String)

VideoSourceModeExtension = NewType("VideoSourceModeExtension", xsd.AnyType)

OSDColorOptionsExtension = NewType("OSDColorOptionsExtension", xsd.AnyType)

OSDTextOptionsExtension = NewType("OSDTextOptionsExtension", xsd.AnyType)

OSDImgOptionsExtension = NewType("OSDImgOptionsExtension", xsd.AnyType)

OSDConfigurationOptionsExtension = NewType("OSDConfigurationOptionsExtension", xsd.AnyType)

PTZSpacesExtension = NewType("PTZSpacesExtension", xsd.AnyType)

# TODO: restriction
AuxiliaryData = NewType("AuxiliaryData", xsd.String)

PTZPresetTourOperation = NewType("PTZPresetTourOperation", xsd.String)

PTZPresetTourSupportedExtension = NewType("PTZPresetTourSupportedExtension", xsd.AnyType)

PTZNodeExtension2 = NewType("PTZNodeExtension2", xsd.AnyType)

EFlipOptionsExtension = NewType("EFlipOptionsExtension", xsd.AnyType)

ReverseOptionsExtension = NewType("ReverseOptionsExtension", xsd.AnyType)

PTControlDirectionOptionsExtension = NewType("PTControlDirectionOptionsExtension", xsd.AnyType)

PTZConfigurationOptions2 = NewType("PTZConfigurationOptions2", xsd.AnyType)

PTZPresetTourState = NewType("PTZPresetTourState", xsd.String)

PTZPresetTourTypeExtension = NewType("PTZPresetTourTypeExtension", xsd.AnyType)

PTZPresetTourSpotExtension = NewType("PTZPresetTourSpotExtension", xsd.AnyType)

PTZPresetTourStatusExtension = NewType("PTZPresetTourStatusExtension", xsd.AnyType)

PTZPresetTourDirection = NewType("PTZPresetTourDirection", xsd.String)

PTZPresetTourStartingConditionExtension = NewType("PTZPresetTourStartingConditionExtension", xsd.AnyType)

PTZPresetTourExtension = NewType("PTZPresetTourExtension", xsd.AnyType)

PTZPresetTourStartingConditionOptionsExtension = NewType("PTZPresetTourStartingConditionOptionsExtension", xsd.AnyType)

PTZPresetTourPresetDetailOptionsExtension = NewType("PTZPresetTourPresetDetailOptionsExtension", xsd.AnyType)

SetDateTimeType = NewType("SetDateTimeType", xsd.String)

SystemDateTimeExtension = NewType("SystemDateTimeExtension", xsd.AnyType)

FactoryDefaultType = NewType("FactoryDefaultType", xsd.String)

SystemLogType = NewType("SystemLogType", xsd.String)

ScopeDefinition = NewType("ScopeDefinition", xsd.String)

DiscoveryMode = NewType("DiscoveryMode", xsd.String)

NetworkHostType = NewType("NetworkHostType", xsd.String)

NetworkHostExtension = NewType("NetworkHostExtension", xsd.String)

UserLevel = NewType("UserLevel", xsd.String)

UserExtension = NewType("UserExtension", xsd.String)

CapabilityCategory = NewType("CapabilityCategory", xsd.String)

# NetworkCapabilitiesExtension2 Extension2
NetworkCapabilitiesExtension2 = NewType("NetworkCapabilitiesExtension2", xsd.AnyType)

SystemCapabilitiesExtension2 = NewType("SystemCapabilitiesExtension2", xsd.AnyType)

IOCapabilitiesExtension2 = NewType("IOCapabilitiesExtension2", xsd.AnyType)

DeviceCapabilitiesExtension = NewType("DeviceCapabilitiesExtension", xsd.AnyType)

RealTimeStreamingCapabilitiesExtension = NewType("RealTimeStreamingCapabilitiesExtension", xsd.AnyType)

AnalyticsDeviceExtension = NewType("AnalyticsDeviceExtension", xsd.AnyType)

CapabilitiesExtension2 = NewType("CapabilitiesExtension2", xsd.AnyType)

HostnameInformationExtension = NewType("HostnameInformationExtension", xsd.AnyType)

DNSInformationExtension = NewType("DNSInformationExtension", xsd.AnyType)

NTPInformationExtension = NewType("NTPInformationExtension", xsd.AnyType)

# TODO: enumeration
DynamicDNSType = NewType("DynamicDNSType", xsd.String)

DynamicDNSInformationExtension = NewType("DynamicDNSInformationExtension", xsd.AnyType)

HwAddress = NewType("HwAddress", xsd.Token)

IANA_IfTypes = NewType("IANA_IfTypes", xsd.Int)

# TODO: enum
Duplex = NewType("Duplex", xsd.String)

NetworkInterfaceExtension2 = NewType("NetworkInterfaceExtension2", xsd.AnyType)

Dot11SecurityConfigurationExtension = NewType("Dot11SecurityConfigurationExtension", xsd.AnyType)

Dot11PSKSetExtension = NewType("Dot11PSKSetExtension", xsd.AnyType)

Dot11PSKPassphrase = NewType("Dot11PSKPassphrase", xsd.String)

Dot11PSK = NewType("Dot11PSK", xsd.HexBinary)

# TODO: enumeration
Dot11Cipher = NewType("Dot11Cipher", xsd.String)

# TODO: enumeration
Dot11SecurityMode = NewType("Dot11SecurityMode", xsd.String)

# TODO: restrictions
NetworkInterfaceConfigPriority = NewType("NetworkInterfaceConfigPriority", xsd.Integer)

# TODO: enumeration
Dot11StationMode = NewType("Dot11StationMode", xsd.String)

# TODO: restrictions
Dot11SSIDType = NewType("Dot11SSIDType", xsd.HexBinary)

Dot3Configuration = NewType("Dot3Configuration", xsd.String)

IPv6ConfigurationExtension = NewType("IPv6ConfigurationExtension", xsd.AnyType)

# TODO: enumeration
IPv6DHCPConfiguration = NewType("IPv6DHCPConfiguration", xsd.String)

NetworkInterfaceSetConfigurationExtension2 = NewType("NetworkInterfaceSetConfigurationExtension2", xsd.AnyType)

NetworkProtocolExtension = NewType("NetworkProtocolExtension", xsd.AnyType)

# TODO: enumeration
NetworkProtocolType = NewType("NetworkProtocolType", xsd.String)

NetworkZeroConfigurationExtension2 = NewType("NetworkZeroConfigurationExtension2", xsd.AnyType)

IPAddressFilterExtension = NewType("IPAddressFilterExtension", xsd.AnyType)

# enum { 'Allow', 'Deny' }
# TODO: enumeration
IPAddressFilterType = NewType("IPAddressFilterType", xsd.String)

# TODO:enumeration
RelayIdleState = NewType("RelayIdleState", xsd.String)

# TODO: enumeration
RelayMode = NewType("RelayMode", xsd.String)

# TODO: enumeration
RelayLogicalState = NewType("RelayLogicalState", xsd.String)

CertificateInformationExtension = NewType("CertificateInformationExtension", xsd.AnyType)

Dot1XConfigurationExtension = NewType("Dot1XConfigurationExtension", xsd.AnyType)

EapMethodExtension = NewType("EapMethodExtension", xsd.AnyType)

# TODO: enumeration
Dot11SignalStrength = NewType("Dot11SignalStrength", xsd.String)

Dot11AvailableNetworksExtension = NewType("Dot11AvailableNetworksExtension", xsd.AnyType)

# TODO: enumeration
Dot11AuthAndMangementSuite = NewType("Dot11AuthAndMangementSuite", xsd.String)


@struct
class DeviceEntity:
    Token: ReferenceToken = xf("token,attr")


@struct
class IntRectangle:
    X: int = xf("x,attr", 0)
    Y: int = xf("y,attr", 0)
    Width: int = xf("width,attr", 0)
    Height: int = xf("height,attr", 0)


@struct
class IntRectangleRange:
    XRange: IntRange = xf("", factory=lambda: IntRange())
    YRange: IntRange = xf("", factory=lambda: IntRange())
    WidthRange: IntRange = xf("", factory=lambda: IntRange())
    HeightRange: IntRange = xf("", factory=lambda: IntRange())


@struct
class IntRange:
    Min: int = xf("", 0)
    Max: int = xf("", 0)


@struct
class FloatRange:
    Min: float = xf("Min", 0.0)
    Max: float = xf("Max", 0.0)


@struct
class OSDConfiguration(DeviceEntity):
    __xml_order__ = ('Token', 'VideoSourceConfigurationToken', 'Type', 'Position', 'TextString', 'Image', 'Extension')
    VideoSourceConfigurationToken: OSDReference = xf("http://www.onvif.org/ver10/schema VideoSourceConfigurationToken")
    Type: OSDType = xf("http://www.onvif.org/ver10/schema Type")
    Position: OSDPosConfiguration = xf("http://www.onvif.org/ver10/schema Position", factory=lambda: OSDPosConfiguration())
    TextString: OSDTextConfiguration = xf("http://www.onvif.org/ver10/schema TextString", factory=lambda: OSDTextConfiguration())
    Image: OSDImgConfiguration = xf("http://www.onvif.org/ver10/schema Image", factory=lambda: OSDImgConfiguration())
    Extension: OSDConfigurationExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class OSDPosConfiguration:
    Type: str = xf("http://www.onvif.org/ver10/schema Type")
    Pos: Vector = xf("http://www.onvif.org/ver10/schema Pos", factory=lambda: Vector())
    Extension: OSDPosConfigurationExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class Vector:
    X: float = xf("x,attr", 0.0)
    Y: float = xf("y,attr", 0.0)


@struct
class OSDTextConfiguration:
    IsPersistentText: xsd.Boolean = xf("IsPersistentText,attr", False)
    Type: xsd.String = xf("http://www.onvif.org/ver10/schema Type")
    DateFormat: xsd.String = xf("http://www.onvif.org/ver10/schema DateFormat")
    TimeFormat: xsd.String = xf("http://www.onvif.org/ver10/schema TimeFormat")
    FontSize: xsd.Int = xf("http://www.onvif.org/ver10/schema FontSize", 0)
    FontColor: OSDColor = xf("http://www.onvif.org/ver10/schema FontColor", factory=lambda: OSDColor())
    BackgroundColor: OSDColor = xf("http://www.onvif.org/ver10/schema BackgroundColor", factory=lambda: OSDColor())
    PlainText: xsd.String = xf("http://www.onvif.org/ver10/schema PlainText")
    Extension: OSDTextConfigurationExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class OSDColor:
    Transparent: int = xf("Transparent,attr", 0)
    Color: Color = xf("http://www.onvif.org/ver10/schema Color", factory=lambda: Color())


@struct
class Color:
    X: float = xf("X,attr", 0.0)
    Y: float = xf("Y,attr", 0.0)
    Z: float = xf("Z,attr", 0.0)
    Colorspace: xsd.AnyURI = xf("Colorspace,attr")


@struct
class OSDImgConfiguration:
    ImgPath: xsd.AnyURI = xf("http://www.onvif.org/ver10/schema ImgPath")
    Extension: OSDImgConfigurationExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class VideoSource(DeviceEntity):
    __xml_order__ = ('Token', 'Framerate', 'Resolution', 'Imaging', 'Extension')
    Framerate: float = xf("", 0.0)
    Resolution: VideoResolution = xf("", factory=lambda: VideoResolution())
    Imaging: ImagingSettings = xf("", factory=lambda: ImagingSettings())
    Extension: VideoSourceExtension = xf("", factory=lambda: VideoSourceExtension())


@struct
class VideoResolution:
    Width: xsd.Int = xf("http://www.onvif.org/ver10/schema Width", 0)
    Height: xsd.Int = xf("http://www.onvif.org/ver10/schema Height", 0)


@struct
class ImagingSettings:
    BacklightCompensation: BacklightCompensation = xf("", factory=lambda: BacklightCompensation())
    Brightness: float = xf("", 0.0)
    ColorSaturation: float = xf("", 0.0)
    Contrast: float = xf("", 0.0)
    Exposure: Exposure = xf("", factory=lambda: Exposure())
    Focus: FocusConfiguration = xf("", factory=lambda: FocusConfiguration())
    IrCutFilter: IrCutFilterMode = xf("")
    Sharpness: float = xf("", 0.0)
    WideDynamicRange: WideDynamicRange = xf("", factory=lambda: WideDynamicRange())
    WhiteBalance: WhiteBalance = xf("", factory=lambda: WhiteBalance())
    Extension: ImagingSettingsExtension = xf("")


@struct
class BacklightCompensation:
    Mode: BacklightCompensationMode = xf("")
    Level: float = xf("", 0.0)


@struct
class Exposure:
    Mode: ExposureMode = xf("")
    Priority: ExposurePriority = xf("")
    Window: Rectangle = xf("", factory=lambda: Rectangle())
    MinExposureTime: float = xf("", 0.0)
    MaxExposureTime: float = xf("", 0.0)
    MinGain: float = xf("", 0.0)
    MaxGain: float = xf("", 0.0)
    MinIris: float = xf("", 0.0)
    MaxIris: float = xf("", 0.0)
    ExposureTime: float = xf("", 0.0)
    Gain: float = xf("", 0.0)
    Iris: float = xf("", 0.0)


@struct
class Rectangle:
    Bottom: float = xf("bottom,attr", 0.0)
    Top: float = xf("top,attr", 0.0)
    Right: float = xf("right,attr", 0.0)
    Left: float = xf("left,attr", 0.0)


@struct
class FocusConfiguration:
    AutoFocusMode: AutoFocusMode = xf("")
    DefaultSpeed: float = xf("", 0.0)
    NearLimit: float = xf("", 0.0)
    FarLimit: float = xf("", 0.0)


@struct
class WideDynamicRange:
    Mode: WideDynamicMode = xf("http://www.onvif.org/ver10/schema Mode")
    Level: float = xf("http://www.onvif.org/ver10/schema Level", 0.0)


@struct
class WhiteBalance:
    Mode: WhiteBalanceMode = xf("")
    CrGain: float = xf("", 0.0)
    CbGain: float = xf("", 0.0)


@struct
class VideoSourceExtension:
    Imaging: ImagingSettings20 = xf("", factory=lambda: ImagingSettings20())
    Extension: VideoSourceExtension2 = xf("")


@struct
class ImagingSettings20:
    BacklightCompensation: BacklightCompensation20 = xf("http://www.onvif.org/ver10/schema BacklightCompensation", factory=lambda: BacklightCompensation20())
    Brightness: float = xf("http://www.onvif.org/ver10/schema Brightness", 0.0)
    ColorSaturation: float = xf("http://www.onvif.org/ver10/schema ColorSaturation", 0.0)
    Contrast: float = xf("http://www.onvif.org/ver10/schema Contrast", 0.0)
    Exposure: Exposure20 = xf("http://www.onvif.org/ver10/schema Exposure", factory=lambda: Exposure20())
    Focus: FocusConfiguration20 = xf("http://www.onvif.org/ver10/schema Focus", factory=lambda: FocusConfiguration20())
    IrCutFilter: IrCutFilterMode = xf("http://www.onvif.org/ver10/schema IrCutFilter")
    Sharpness: float = xf("http://www.onvif.org/ver10/schema Sharpness", 0.0)
    WideDynamicRange: WideDynamicRange20 = xf("http://www.onvif.org/ver10/schema WideDynamicRange", factory=lambda: WideDynamicRange20())
    WhiteBalance: WhiteBalance20 = xf("http://www.onvif.org/ver10/schema WhiteBalance", factory=lambda: WhiteBalance20())
    Extension: ImagingSettingsExtension20 = xf("http://www.onvif.org/ver10/schema Extension", factory=lambda: ImagingSettingsExtension20())


@struct
class BacklightCompensation20:
    Mode: BacklightCompensationMode = xf("http://www.onvif.org/ver10/schema Mode")
    Level: float = xf("http://www.onvif.org/ver10/schema Level", 0.0)


@struct
class Exposure20:
    Mode: ExposureMode = xf("http://www.onvif.org/ver10/schema Mode")
    Priority: ExposurePriority = xf("http://www.onvif.org/ver10/schema Priority")
    Window: Rectangle = xf("http://www.onvif.org/ver10/schema Window", factory=lambda: Rectangle())
    MinExposureTime: float = xf("http://www.onvif.org/ver10/schema MinExposureTime", 0.0)
    MaxExposureTime: float = xf("http://www.onvif.org/ver10/schema MaxExposureTime", 0.0)
    MinGain: float = xf("http://www.onvif.org/ver10/schema MinGain", 0.0)
    MaxGain: float = xf("http://www.onvif.org/ver10/schema MaxGain", 0.0)
    MinIris: float = xf("http://www.onvif.org/ver10/schema MinIris", 0.0)
    MaxIris: float = xf("http://www.onvif.org/ver10/schema MaxIris", 0.0)
    ExposureTime: float = xf("http://www.onvif.org/ver10/schema ExposureTime", 0.0)
    Gain: float = xf("http://www.onvif.org/ver10/schema Gain", 0.0)
    Iris: float = xf("http://www.onvif.org/ver10/schema Iris", 0.0)


@struct
class FocusConfiguration20:
    AutoFocusMode: AutoFocusMode = xf("http://www.onvif.org/ver10/schema AutoFocusMode")
    DefaultSpeed: float = xf("http://www.onvif.org/ver10/schema DefaultSpeed", 0.0)
    NearLimit: float = xf("http://www.onvif.org/ver10/schema NearLimit", 0.0)
    FarLimit: float = xf("http://www.onvif.org/ver10/schema FarLimit", 0.0)
    Extension: FocusConfiguration20Extension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class WideDynamicRange20:
    Mode: WideDynamicMode = xf("http://www.onvif.org/ver10/schema Mode")
    Level: float = xf("http://www.onvif.org/ver10/schema Level", 0.0)


@struct
class WhiteBalance20:
    Mode: WhiteBalanceMode = xf("http://www.onvif.org/ver10/schema Mode")
    CrGain: float = xf("http://www.onvif.org/ver10/schema CrGain", 0.0)
    CbGain: float = xf("http://www.onvif.org/ver10/schema CbGain", 0.0)
    Extension: WhiteBalance20Extension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class ImagingSettingsExtension20:
    ImageStabilization: ImageStabilization = xf("http://www.onvif.org/ver10/schema ImageStabilization", factory=lambda: ImageStabilization())
    Extension: ImagingSettingsExtension202 = xf("http://www.onvif.org/ver10/schema Extension", factory=lambda: ImagingSettingsExtension202())


@struct
class ImageStabilization:
    Mode: ImageStabilizationMode = xf("http://www.onvif.org/ver10/schema Mode")
    Level: float = xf("http://www.onvif.org/ver10/schema Level", 0.0)
    Extension: ImageStabilizationExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class ImagingSettingsExtension202:
    IrCutFilterAutoAdjustment: IrCutFilterAutoAdjustment = xf("http://www.onvif.org/ver10/schema IrCutFilterAutoAdjustment", factory=lambda: IrCutFilterAutoAdjustment())
    Extension: ImagingSettingsExtension203 = xf("http://www.onvif.org/ver10/schema Extension", factory=lambda: ImagingSettingsExtension203())


@struct
class IrCutFilterAutoAdjustment:
    BoundaryType: str = xf("http://www.onvif.org/ver10/schema BoundaryType")
    BoundaryOffset: float = xf("http://www.onvif.org/ver10/schema BoundaryOffset", 0.0)
    ResponseTime: xsd.Duration = xf("http://www.onvif.org/ver10/schema ResponseTime")
    Extension: IrCutFilterAutoAdjustmentExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class ImagingSettingsExtension203:
    ToneCompensation: ToneCompensation = xf("http://www.onvif.org/ver10/schema ToneCompensation", factory=lambda: ToneCompensation())
    Defogging: Defogging = xf("http://www.onvif.org/ver10/schema Defogging", factory=lambda: Defogging())
    NoiseReduction: NoiseReduction = xf("http://www.onvif.org/ver10/schema NoiseReduction", factory=lambda: NoiseReduction())
    Extension: ImagingSettingsExtension204 = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class ToneCompensation:
    Mode: str = xf("http://www.onvif.org/ver10/schema Mode")
    Level: float = xf("http://www.onvif.org/ver10/schema Level", 0.0)
    Extension: ToneCompensationExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class Defogging:
    Mode: str = xf("")
    Level: float = xf("", 0.0)
    Extension: DefoggingExtension = xf("")


@struct
class NoiseReduction:
    Level: float = xf("http://www.onvif.org/ver10/schema Level", 0.0)


@struct
class AudioSource(DeviceEntity):
    __xml_order__ = ('Token', 'Channels')
    Channels: int = xf("", 0)


@struct
class AudioOutput(DeviceEntity):
    __xml_order__ = ('Token',)


@struct
class Profile:
    Token: ReferenceToken = xf("token,attr")
    Fixed: bool = xf("fixed,attr", False)
    Name: Name = xf("")
    VideoSourceConfiguration: VideoSourceConfiguration = xf("", factory=lambda: VideoSourceConfiguration())
    AudioSourceConfiguration: AudioSourceConfiguration = xf("", factory=lambda: AudioSourceConfiguration())
    VideoEncoderConfiguration: VideoEncoderConfiguration = xf("", factory=lambda: VideoEncoderConfiguration())
    AudioEncoderConfiguration: AudioEncoderConfiguration = xf("", factory=lambda: AudioEncoderConfiguration())
    VideoAnalyticsConfiguration: VideoAnalyticsConfiguration = xf("", factory=lambda: VideoAnalyticsConfiguration())
    PTZConfiguration: PTZConfiguration = xf("", factory=lambda: PTZConfiguration())
    MetadataConfiguration: MetadataConfiguration = xf("", factory=lambda: MetadataConfiguration())
    Extension: ProfileExtension = xf("", factory=lambda: ProfileExtension())


@struct
class ConfigurationEntity:
    Token: ReferenceToken = xf("token,attr")
    Name: Name = xf("http://www.onvif.org/ver10/schema Name")
    UseCount: int = xf("http://www.onvif.org/ver10/schema UseCount", 0)


@struct
class VideoSourceConfiguration(ConfigurationEntity):
    __xml_order__ = ('Token', 'Name', 'UseCount', 'ViewMode', 'SourceToken', 'Bounds', 'Extension')
    ViewMode: str = xf("ViewMode,attr")
    SourceToken: ReferenceToken = xf("http://www.onvif.org/ver10/schema SourceToken")
    Bounds: IntRectangle = xf("http://www.onvif.org/ver10/schema Bounds", factory=lambda: IntRectangle())
    Extension: VideoSourceConfigurationExtension = xf("http://www.onvif.org/ver10/schema Extension", factory=lambda: VideoSourceConfigurationExtension())


@struct
class VideoSourceConfigurationExtension:
    Rotate: Rotate = xf("http://www.onvif.org/ver10/schema Rotate", factory=lambda: Rotate())
    Extension: VideoSourceConfigurationExtension2 = xf("http://www.onvif.org/ver10/schema Extension", factory=lambda: VideoSourceConfigurationExtension2())


@struct
class Rotate:
    Mode: RotateMode = xf("http://www.onvif.org/ver10/schema Mode")
    Degree: xsd.Int = xf("http://www.onvif.org/ver10/schema Degree", 0)
    Extension: RotateExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class VideoSourceConfigurationExtension2:
    LensDescription: LensDescription = xf("http://www.onvif.org/ver10/schema LensDescription", factory=lambda: LensDescription())
    SceneOrientation: SceneOrientation = xf("http://www.onvif.org/ver10/schema SceneOrientation", factory=lambda: SceneOrientation())


@struct
class LensDescription:
    FocalLength: float = xf("FocalLength,attr", 0.0)
    Offset: LensOffset = xf("http://www.onvif.org/ver10/schema Offset", factory=lambda: LensOffset())
    Projection: LensProjection = xf("http://www.onvif.org/ver10/schema Projection", factory=lambda: LensProjection())
    XFactor: float = xf("http://www.onvif.org/ver10/schema XFactor", 0.0)


@struct
class LensOffset:
    X: float = xf("x,attr", 0.0)
    Y: float = xf("y,attr", 0.0)


@struct
class LensProjection:
    Angle: float = xf("http://www.onvif.org/ver10/schema Angle", 0.0)
    Radius: float = xf("http://www.onvif.org/ver10/schema Radius", 0.0)
    Transmittance: float = xf("http://www.onvif.org/ver10/schema Transmittance", 0.0)


@struct
class SceneOrientation:
    Mode: SceneOrientationMode = xf("http://www.onvif.org/ver10/schema Mode")
    Orientation: xsd.String = xf("http://www.onvif.org/ver10/schema Orientation")


@struct
class AudioSourceConfiguration(ConfigurationEntity):
    __xml_order__ = ('Token', 'Name', 'UseCount', 'SourceToken')
    SourceToken: ReferenceToken = xf("http://www.onvif.org/ver10/schema SourceToken")


@struct
class VideoEncoderConfiguration(ConfigurationEntity):
    __xml_order__ = ('Token', 'Name', 'UseCount', 'Encoding', 'Resolution', 'Quality', 'RateControl', 'MPEG4', 'H264', 'Multicast', 'SessionTimeout')
    Encoding: VideoEncoding = xf("http://www.onvif.org/ver10/schema Encoding")
    Resolution: VideoResolution = xf("http://www.onvif.org/ver10/schema Resolution", factory=lambda: VideoResolution())
    Quality: float = xf("http://www.onvif.org/ver10/schema Quality", 0.0)
    RateControl: VideoRateControl = xf("http://www.onvif.org/ver10/schema RateControl", factory=lambda: VideoRateControl())
    MPEG4: Mpeg4Configuration = xf("http://www.onvif.org/ver10/schema MPEG4", factory=lambda: Mpeg4Configuration())
    H264: H264Configuration = xf("http://www.onvif.org/ver10/schema H264", factory=lambda: H264Configuration())
    Multicast: MulticastConfiguration = xf("http://www.onvif.org/ver10/schema Multicast", factory=lambda: MulticastConfiguration())
    SessionTimeout: xsd.Duration = xf("http://www.onvif.org/ver10/schema SessionTimeout")


@struct
class VideoRateControl:
    FrameRateLimit: xsd.Int = xf("http://www.onvif.org/ver10/schema FrameRateLimit", 0)
    EncodingInterval: xsd.Int = xf("http://www.onvif.org/ver10/schema EncodingInterval", 0)
    BitrateLimit: xsd.Int = xf("http://www.onvif.org/ver10/schema BitrateLimit", 0)


@struct
class Mpeg4Configuration:
    GovLength: xsd.Int = xf("http://www.onvif.org/ver10/schema GovLength", 0)
    Mpeg4Profile: Mpeg4Profile = xf("http://www.onvif.org/ver10/schema Mpeg4Profile")


@struct
class H264Configuration:
    GovLength: xsd.Int = xf("http://www.onvif.org/ver10/schema GovLength", 0)
    H264Profile: H264Profile = xf("http://www.onvif.org/ver10/schema H264Profile")


@struct
class MulticastConfiguration:
    Address: IPAddress = xf("http://www.onvif.org/ver10/schema Address", factory=lambda: IPAddress())
    Port: int = xf("http://www.onvif.org/ver10/schema Port", 0)
    TTL: int = xf("http://www.onvif.org/ver10/schema TTL", 0)
    AutoStart: xsd.Boolean = xf("http://www.onvif.org/ver10/schema AutoStart", False)


@struct
class IPAddress:
    Type: IPType = xf("http://www.onvif.org/ver10/schema Type")
    IPv4Address: IPv4Address = xf("http://www.onvif.org/ver10/schema IPv4Address")
    IPv6Address: IPv6Address = xf("http://www.onvif.org/ver10/schema IPv6Address")


@struct
class AudioEncoderConfiguration(ConfigurationEntity):
    __xml_order__ = ('Token', 'Name', 'UseCount', 'Encoding', 'Bitrate', 'SampleRate', 'Multicast', 'SessionTimeout')
    Encoding: AudioEncoding = xf("http://www.onvif.org/ver10/schema Encoding")
    Bitrate: int = xf("http://www.onvif.org/ver10/schema Bitrate", 0)
    SampleRate: int = xf("http://www.onvif.org/ver10/schema SampleRate", 0)
    Multicast: MulticastConfiguration = xf("http://www.onvif.org/ver10/schema Multicast", factory=lambda: MulticastConfiguration())
    SessionTimeout: xsd.Duration = xf("http://www.onvif.org/ver10/schema SessionTimeout")


@struct
class VideoAnalyticsConfiguration(ConfigurationEntity):
    __xml_order__ = ('Token', 'Name', 'UseCount', 'AnalyticsEngineConfiguration', 'RuleEngineConfiguration')
    AnalyticsEngineConfiguration: AnalyticsEngineConfiguration = xf("http://www.onvif.org/ver10/schema AnalyticsEngineConfiguration", factory=lambda: AnalyticsEngineConfiguration())
    RuleEngineConfiguration: RuleEngineConfiguration = xf("http://www.onvif.org/ver10/schema RuleEngineConfiguration", factory=lambda: RuleEngineConfiguration())


@struct
class AnalyticsEngineConfiguration:
    AnalyticsModule: Config = xf("http://www.onvif.org/ver10/schema AnalyticsModule", factory=lambda: Config())
    Extension: AnalyticsEngineConfigurationExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class Config:
    Name: str = xf("Name,attr")
    Type: xsd.QName = xf("Type,attr")
    Parameters: ItemList = xf("http://www.onvif.org/ver10/schema Parameters", factory=lambda: ItemList())


@struct
class ItemList:
    """ItemList holds the Source, Key and Data groups of a Message and the Parameters of a
    Config.

    SimpleItem and ElementItem are slices: ONVIF Core section 9.4.1 says each group "can hold
    an arbitrary number of items of type SimpleItem or ElementItem", and the notification in
    section 9.10.6 puts three tt:SimpleItem in one tt:Source. They were single values, so
    encoding/xml overwrote the field for each item it met and only the last survived -- in a
    notification the event's own source identity collapsed to its last token, and in an
    analytics dump every module carrying more than one parameter reported one.
    """

    SimpleItem: list[SimpleItem] = xf("http://www.onvif.org/ver10/schema SimpleItem", factory=list)
    ElementItem: list[ElementItem] = xf("http://www.onvif.org/ver10/schema ElementItem", factory=list)
    Extension: ItemListExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class Message:
    """Message is tt:Message, the ONVIF payload of every notification.

    ONVIF Core section 9.4.1: UtcTime is when the event described by the message occurred,
    Topic and Source identify its origin, Data carries one or more values describing it, and an
    optional Key extends the Source identifier. Source, Key and Data are item lists.

    It lives here with the rest of the tt: schema rather than in event/: the element is in
    http://www.onvif.org/ver10/schema, its three groups are the ItemList above, and the same
    type travels in analytics metadata. event/ holds only the WS-Notification holder that
    quotes it.

    TODO(jfs): tt:MessageExtension is not modelled. onvif.xsd is not in this tree, so its
    shape cannot be cited the way everything else here is; encoding/xml drops what no field
    claims, so the cost is a vendor extension and not an ONVIF one.
    """

    # Unqualified attributes, for the reason SimpleItem's carry below: onvif.xsd declares
    # them locally and sets no attributeFormDefault, so they belong to no namespace.
    UtcTime: xsd.DateTime = xf("UtcTime,attr")
    # PropertyOperation appears only on a property event, where section 9.4.2 makes it
    # mandatory and gives it Initialized, Changed or Deleted. Omitted when empty rather than
    # sent blank, so an ordinary event does not claim to be a property one.
    PropertyOperation: str = xf("PropertyOperation,attr,omitempty")
    Source: ItemList = xf("http://www.onvif.org/ver10/schema Source", factory=lambda: ItemList())
    Key: ItemList = xf("http://www.onvif.org/ver10/schema Key", factory=lambda: ItemList())
    Data: ItemList = xf("http://www.onvif.org/ver10/schema Data", factory=lambda: ItemList())


@struct
class SimpleItem:
    """A note on the secret-hygiene rule, because this is where its mechanism stops.

    AGENTS.md has a secret-bearing field carry json:"-" while keeping its xml: tag, and
    redaction_test.go pins both directions. That covers fields *this schema declares*. A
    tt:ItemList is not one: it is a key/value channel whose names the device chooses, from the
    MessageDescription it publishes (ONVIF Core section 9.4.3) and from vendor extensions, so
    an item called "Password" arrives as data under a key no Go field corresponds to. There is
    nothing to tag, and tagging ItemList itself would delete the whole of what `onvif-cli
    subscribe` and `dump media` exist to print.

    So the invariant here is a property of the callers rather than of this struct, and it is
    worth knowing that this payload widened: an ElementItem's value used to be dropped on
    unmarshal and is now carried, and ItemList is reachable from `dump media` and `dump all`
    through VideoAnalyticsConfiguration. redaction_test.go pins the decision in the opposite
    direction, so that nobody "fixes" it by adding a tag.
    """

    # Unqualified: onvif.xsd declares these locally and sets no attributeFormDefault, so
    # they belong to no namespace. Qualifying them broke both directions — a camera's plain
    # Name= did not bind, and we emitted a namespaced one it would not recognise.
    Name: str = xf("Name,attr")
    Value: xsd.AnySimpleType = xf("Value,attr")


@struct
class ElementItem:
    """ElementItem is a named item whose value is one XML element (ONVIF Core section 9.4.1).

    Value keeps that element verbatim. Without it the value was discarded -- encoding/xml
    drops what no field claims -- so a rule configuration read back through Config.Parameters
    lost every polygon it contained. Verbatim rather than typed because the element is
    whatever the topic's MessageDescription declares (section 9.4.3), which varies by topic and
    by vendor.

    Note that ,innerxml captures the fragment as it stands, so a prefix declared on an
    ancestor is not carried with it: the value is faithful inside its own envelope and is not
    a standalone document. That is the right trade for a dump, and it is the whole of what can
    be promised about an element nobody here has a schema for.

    It is an unmarshal-side capture, and encoding/xml writes it back verbatim and unescaped --
    so a Config read from a device and marshalled into a request (analytics/types.go carries
    one in Rule and AnalyticsModule) splices the device's own bytes, prefixes included, into
    an envelope this library built. networking.Xlmns declares tt alongside onvif for exactly
    that reason, which covers the prefix every ONVIF example uses; a device that picked a third
    one would produce an envelope that is not namespace-well-formed and that it would then
    reject whole. A caller re-sending a Config it read has to re-encode this value rather than
    trust the round trip.
    """

    Name: str = xf("Name,attr")
    Value: str = xf(",innerxml")


@struct
class RuleEngineConfiguration:
    Rule: Config = xf("http://www.onvif.org/ver10/schema Rule", factory=lambda: Config())
    Extension: RuleEngineConfigurationExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class PTZConfiguration(ConfigurationEntity):
    __xml_order__ = ('Token', 'Name', 'UseCount', 'MoveRamp', 'PresetRamp', 'PresetTourRamp', 'NodeToken', 'DefaultAbsolutePantTiltPositionSpace', 'DefaultAbsoluteZoomPositionSpace', 'DefaultRelativePanTiltTranslationSpace', 'DefaultRelativeZoomTranslationSpace', 'DefaultContinuousPanTiltVelocitySpace', 'DefaultContinuousZoomVelocitySpace', 'DefaultPTZSpeed', 'DefaultPTZTimeout', 'PanTiltLimits', 'ZoomLimits', 'Extension')
    MoveRamp: int = xf("MoveRamp,attr", 0)
    PresetRamp: int = xf("PresetRamp,attr", 0)
    PresetTourRamp: int = xf("PresetTourRamp,attr", 0)
    NodeToken: ReferenceToken = xf("NodeToken")
    DefaultAbsolutePantTiltPositionSpace: xsd.AnyURI = xf("DefaultAbsolutePantTiltPositionSpace")
    DefaultAbsoluteZoomPositionSpace: xsd.AnyURI = xf("DefaultAbsoluteZoomPositionSpace")
    DefaultRelativePanTiltTranslationSpace: xsd.AnyURI = xf("DefaultRelativePanTiltTranslationSpace")
    DefaultRelativeZoomTranslationSpace: xsd.AnyURI = xf("DefaultRelativeZoomTranslationSpace")
    DefaultContinuousPanTiltVelocitySpace: xsd.AnyURI = xf("DefaultContinuousPanTiltVelocitySpace")
    DefaultContinuousZoomVelocitySpace: xsd.AnyURI = xf("DefaultContinuousZoomVelocitySpace")
    DefaultPTZSpeed: PTZSpeed = xf("DefaultPTZSpeed", factory=lambda: PTZSpeed())
    DefaultPTZTimeout: xsd.Duration = xf("DefaultPTZTimeout")
    PanTiltLimits: PanTiltLimits = xf("PanTiltLimits", factory=lambda: PanTiltLimits())
    ZoomLimits: ZoomLimits = xf("ZoomLimits", factory=lambda: ZoomLimits())
    Extension: PTZConfigurationExtension = xf("Extension", factory=lambda: PTZConfigurationExtension())


@struct
class PTZSpeed:
    PanTilt: Vector2D = xf("http://www.onvif.org/ver10/schema PanTilt", factory=lambda: Vector2D())
    Zoom: Vector1D = xf("http://www.onvif.org/ver10/schema Zoom", factory=lambda: Vector1D())


@struct
class Vector2D:
    """TODO(jfsmig): Space has no ",omitempty", so every vector this library sends carries
    space="". Whether that is legal, and whether the attribute is optional at all, is defined in
    onvif.xsd -- which docs/wsdl/ptz.wsdl imports and which this tree does not vendor, as
    docs/README.md records. Omitting it is probably right, by the same absent-is-not-false
    reasoning that made ptz.Stop's PanTilt and Zoom pointers, but "probably" is not the standard
    for anything on the wire: if the attribute turns out to be required, dropping it breaks
    every move. Vendoring onvif.xsd would settle it. Unverified, not approved.
    """

    X: float = xf("x,attr", 0.0)
    Y: float = xf("y,attr", 0.0)
    Space: xsd.AnyURI = xf("space,attr")


@struct
class Vector1D:
    X: float = xf("x,attr", 0.0)
    Space: xsd.AnyURI = xf("space,attr")


@struct
class PanTiltLimits:
    Range: Space2DDescription = xf("Range", factory=lambda: Space2DDescription())


@struct
class Space2DDescription:
    URI: xsd.AnyURI = xf("URI")
    XRange: FloatRange = xf("XRange", factory=lambda: FloatRange())
    YRange: FloatRange = xf("YRange", factory=lambda: FloatRange())


@struct
class ZoomLimits:
    Range: Space1DDescription = xf("Range", factory=lambda: Space1DDescription())


@struct
class Space1DDescription:
    URI: xsd.AnyURI = xf("URI")
    XRange: FloatRange = xf("XRange", factory=lambda: FloatRange())


@struct
class PTZConfigurationExtension:
    PTControlDirection: PTControlDirection = xf("http://www.onvif.org/ver10/schema PTControlDirection", factory=lambda: PTControlDirection())
    Extension: PTZConfigurationExtension2 = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class PTControlDirection:
    EFlip: EFlip = xf("http://www.onvif.org/ver10/schema EFlip", factory=lambda: EFlip())
    Reverse: Reverse = xf("http://www.onvif.org/ver10/schema Reverse", factory=lambda: Reverse())
    Extension: PTControlDirectionExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class EFlip:
    Mode: EFlipMode = xf("http://www.onvif.org/ver10/schema Mode")


@struct
class Reverse:
    Mode: ReverseMode = xf("http://www.onvif.org/ver10/schema Mode")


@struct
class MetadataConfiguration(ConfigurationEntity):
    __xml_order__ = ('Token', 'Name', 'UseCount', 'CompressionType', 'PTZStatus', 'Events', 'Analytics', 'Multicast', 'SessionTimeout', 'AnalyticsEngineConfiguration', 'Extension')
    CompressionType: str = xf("CompressionType,attr")
    PTZStatus: PTZFilter = xf("http://www.onvif.org/ver10/schema PTZStatus", factory=lambda: PTZFilter())
    Events: EventSubscription = xf("http://www.onvif.org/ver10/schema Events", factory=lambda: EventSubscription())
    Analytics: xsd.Boolean = xf("http://www.onvif.org/ver10/schema Analytics", False)
    Multicast: MulticastConfiguration = xf("http://www.onvif.org/ver10/schema Multicast", factory=lambda: MulticastConfiguration())
    SessionTimeout: xsd.Duration = xf("http://www.onvif.org/ver10/schema SessionTimeout")
    AnalyticsEngineConfiguration: AnalyticsEngineConfiguration = xf("http://www.onvif.org/ver10/schema AnalyticsEngineConfiguration", factory=lambda: AnalyticsEngineConfiguration())
    Extension: MetadataConfigurationExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class PTZFilter:
    Status: bool = xf("http://www.onvif.org/ver10/schema Status", False)
    Position: bool = xf("http://www.onvif.org/ver10/schema Position", False)


@struct
class EventSubscription:
    Filter: FilterType = xf("http://www.onvif.org/ver10/schema Filter")
    SubscriptionPolicy: SubscriptionPolicy = xf("http://www.onvif.org/ver10/schema SubscriptionPolicy")


@struct
class ProfileExtension:
    AudioOutputConfiguration: AudioOutputConfiguration = xf("", factory=lambda: AudioOutputConfiguration())
    AudioDecoderConfiguration: AudioDecoderConfiguration = xf("", factory=lambda: AudioDecoderConfiguration())
    Extension: ProfileExtension2 = xf("")


@struct
class AudioOutputConfiguration(ConfigurationEntity):
    __xml_order__ = ('Token', 'Name', 'UseCount', 'OutputToken', 'SendPrimacy', 'OutputLevel')
    OutputToken: ReferenceToken = xf("http://www.onvif.org/ver10/schema OutputToken")
    SendPrimacy: xsd.AnyURI = xf("http://www.onvif.org/ver10/schema SendPrimacy")
    OutputLevel: int = xf("http://www.onvif.org/ver10/schema OutputLevel", 0)


@struct
class AudioDecoderConfiguration(ConfigurationEntity):
    __xml_order__ = ('Token', 'Name', 'UseCount')


@struct
class VideoSourceConfigurationOptions:
    MaximumNumberOfProfiles: int = xf("MaximumNumberOfProfiles,attr", 0)
    BoundsRange: IntRectangleRange = xf("", factory=lambda: IntRectangleRange())
    VideoSourceTokensAvailable: ReferenceToken = xf("")
    Extension: VideoSourceConfigurationOptionsExtension = xf("", factory=lambda: VideoSourceConfigurationOptionsExtension())


@struct
class VideoSourceConfigurationOptionsExtension:
    Rotate: RotateOptions = xf("", factory=lambda: RotateOptions())
    Extension: VideoSourceConfigurationOptionsExtension2 = xf("", factory=lambda: VideoSourceConfigurationOptionsExtension2())


@struct
class RotateOptions:
    Mode: RotateMode = xf("")
    DegreeList: IntList = xf("", factory=lambda: IntList())
    Extension: RotateOptionsExtension = xf("")


@struct
class IntList:
    Items: list[int] = xf("", factory=list)


@struct
class VideoSourceConfigurationOptionsExtension2:
    SceneOrientationMode: SceneOrientationMode = xf("")


@struct
class VideoEncoderConfigurationOptions:
    QualityRange: IntRange = xf("", factory=lambda: IntRange())
    JPEG: JpegOptions = xf("", factory=lambda: JpegOptions())
    MPEG4: Mpeg4Options = xf("", factory=lambda: Mpeg4Options())
    H264: H264Options = xf("", factory=lambda: H264Options())
    Extension: VideoEncoderOptionsExtension = xf("", factory=lambda: VideoEncoderOptionsExtension())


@struct
class JpegOptions:
    ResolutionsAvailable: VideoResolution = xf("", factory=lambda: VideoResolution())
    FrameRateRange: IntRange = xf("", factory=lambda: IntRange())
    EncodingIntervalRange: IntRange = xf("", factory=lambda: IntRange())


@struct
class Mpeg4Options:
    ResolutionsAvailable: VideoResolution = xf("", factory=lambda: VideoResolution())
    GovLengthRange: IntRange = xf("", factory=lambda: IntRange())
    FrameRateRange: IntRange = xf("", factory=lambda: IntRange())
    EncodingIntervalRange: IntRange = xf("", factory=lambda: IntRange())
    Mpeg4ProfilesSupported: Mpeg4Profile = xf("")


@struct
class H264Options:
    ResolutionsAvailable: VideoResolution = xf("", factory=lambda: VideoResolution())
    GovLengthRange: IntRange = xf("", factory=lambda: IntRange())
    FrameRateRange: IntRange = xf("", factory=lambda: IntRange())
    EncodingIntervalRange: IntRange = xf("", factory=lambda: IntRange())
    H264ProfilesSupported: H264Profile = xf("")


@struct
class VideoEncoderOptionsExtension:
    JPEG: JpegOptions2 = xf("", factory=lambda: JpegOptions2())
    MPEG4: Mpeg4Options2 = xf("", factory=lambda: Mpeg4Options2())
    H264: H264Options2 = xf("", factory=lambda: H264Options2())
    Extension: VideoEncoderOptionsExtension2 = xf("")


@struct
class JpegOptions2(JpegOptions):
    __xml_order__ = ('ResolutionsAvailable', 'FrameRateRange', 'EncodingIntervalRange', 'BitrateRange')
    BitrateRange: IntRange = xf("", factory=lambda: IntRange())


@struct
class Mpeg4Options2(Mpeg4Options):
    __xml_order__ = ('ResolutionsAvailable', 'GovLengthRange', 'FrameRateRange', 'EncodingIntervalRange', 'Mpeg4ProfilesSupported', 'BitrateRange')
    BitrateRange: IntRange = xf("", factory=lambda: IntRange())


@struct
class H264Options2(H264Options):
    __xml_order__ = ('ResolutionsAvailable', 'GovLengthRange', 'FrameRateRange', 'EncodingIntervalRange', 'H264ProfilesSupported', 'BitrateRange')
    BitrateRange: IntRange = xf("", factory=lambda: IntRange())


@struct
class AudioSourceConfigurationOptions:
    InputTokensAvailable: ReferenceToken = xf("")
    Extension: AudioSourceOptionsExtension = xf("")


@struct
class AudioEncoderConfigurationOptions:
    Options: AudioEncoderConfigurationOption = xf("", factory=lambda: AudioEncoderConfigurationOption())


@struct
class AudioEncoderConfigurationOption:
    Encoding: AudioEncoding = xf("")
    BitrateList: IntList = xf("", factory=lambda: IntList())
    SampleRateList: IntList = xf("", factory=lambda: IntList())


@struct
class MetadataConfigurationOptions:
    PTZStatusFilterOptions: PTZStatusFilterOptions = xf("", factory=lambda: PTZStatusFilterOptions())
    Extension: MetadataConfigurationOptionsExtension = xf("", factory=lambda: MetadataConfigurationOptionsExtension())


@struct
class PTZStatusFilterOptions:
    PanTiltStatusSupported: bool = xf("", False)
    ZoomStatusSupported: bool = xf("", False)
    PanTiltPositionSupported: bool = xf("", False)
    ZoomPositionSupported: bool = xf("", False)
    Extension: PTZStatusFilterOptionsExtension = xf("")


@struct
class MetadataConfigurationOptionsExtension:
    CompressionType: str = xf("")
    Extension: MetadataConfigurationOptionsExtension2 = xf("")


@struct
class AudioOutputConfigurationOptions:
    OutputTokensAvailable: ReferenceToken = xf("")
    SendPrimacyOptions: xsd.AnyURI = xf("")
    OutputLevelRange: IntRange = xf("", factory=lambda: IntRange())


@struct
class AudioDecoderConfigurationOptions:
    AACDecOptions: AACDecOptions = xf("", factory=lambda: AACDecOptions())
    G711DecOptions: G711DecOptions = xf("", factory=lambda: G711DecOptions())
    G726DecOptions: G726DecOptions = xf("", factory=lambda: G726DecOptions())
    Extension: AudioDecoderConfigurationOptionsExtension = xf("")


@struct
class AACDecOptions:
    Bitrate: IntList = xf("", factory=lambda: IntList())
    SampleRateRange: IntList = xf("", factory=lambda: IntList())


@struct
class G711DecOptions:
    Bitrate: IntList = xf("", factory=lambda: IntList())
    SampleRateRange: IntList = xf("", factory=lambda: IntList())


@struct
class G726DecOptions:
    Bitrate: IntList = xf("", factory=lambda: IntList())
    SampleRateRange: IntList = xf("", factory=lambda: IntList())


@struct
class StreamSetup:
    Stream: StreamType = xf("http://www.onvif.org/ver10/schema Stream")
    Transport: Transport = xf("http://www.onvif.org/ver10/schema Transport", factory=lambda: Transport())


@struct
class Transport:
    Protocol: TransportProtocol = xf("http://www.onvif.org/ver10/schema Protocol")
    Tunnel: Optional[Transport] = xf("http://www.onvif.org/ver10/schema Tunnel", None)


@struct
class MediaUri:
    Uri: xsd.AnyURI = xf("")
    InvalidAfterConnect: bool = xf("", False)
    InvalidAfterReboot: bool = xf("", False)
    Timeout: xsd.Duration = xf("")


@struct
class VideoSourceMode:
    Token: ReferenceToken = xf("token,attr")
    Enabled: bool = xf("Enabled,attr", False)
    MaxFramerate: float = xf("", 0.0)
    MaxResolution: VideoResolution = xf("", factory=lambda: VideoResolution())
    Encodings: EncodingTypes = xf("", factory=lambda: EncodingTypes())
    Reboot: bool = xf("", False)
    Description: Description = xf("", factory=lambda: Description())
    Extension: VideoSourceModeExtension = xf("")


@struct
class EncodingTypes:
    EncodingTypes: list[str] = xf("", factory=list)


@struct
class Description:
    Description: str = xf("")


@struct
class OSDConfigurationOptions:
    MaximumNumberOfOSDs: MaximumNumberOfOSDs = xf("", factory=lambda: MaximumNumberOfOSDs())
    Type: OSDType = xf("")
    PositionOption: str = xf("")
    TextOption: OSDTextOptions = xf("", factory=lambda: OSDTextOptions())
    ImageOption: OSDImgOptions = xf("", factory=lambda: OSDImgOptions())
    Extension: OSDConfigurationOptionsExtension = xf("")


@struct
class MaximumNumberOfOSDs:
    Total: int = xf("Total,attr", 0)
    Image: int = xf("Image,attr", 0)
    PlainText: int = xf("PlainText,attr", 0)
    Date: int = xf("Date,attr", 0)
    Time: int = xf("Time,attr", 0)
    DateAndTime: int = xf("DateAndTime,attr", 0)


@struct
class OSDTextOptions:
    Type: str = xf("")
    FontSizeRange: IntRange = xf("", factory=lambda: IntRange())
    DateFormat: str = xf("")
    TimeFormat: str = xf("")
    FontColor: OSDColorOptions = xf("", factory=lambda: OSDColorOptions())
    BackgroundColor: OSDColorOptions = xf("", factory=lambda: OSDColorOptions())
    Extension: OSDTextOptionsExtension = xf("")


@struct
class OSDColorOptions:
    Color: ColorOptions = xf("", factory=lambda: ColorOptions())
    Transparent: IntRange = xf("", factory=lambda: IntRange())
    Extension: OSDColorOptionsExtension = xf("")


@struct
class ColorOptions:
    ColorList: Color = xf("", factory=lambda: Color())
    ColorspaceRange: ColorspaceRange = xf("", factory=lambda: ColorspaceRange())


@struct
class ColorspaceRange:
    X: FloatRange = xf("", factory=lambda: FloatRange())
    Y: FloatRange = xf("", factory=lambda: FloatRange())
    Z: FloatRange = xf("", factory=lambda: FloatRange())
    Colorspace: xsd.AnyURI = xf("")


@struct
class OSDImgOptions:
    FormatsSupported: StringAttrList = xf("FormatsSupported,attr", factory=lambda: StringAttrList())
    MaxSize: int = xf("MaxSize,attr", 0)
    MaxWidth: int = xf("MaxWidth,attr", 0)
    MaxHeight: int = xf("MaxHeight,attr", 0)
    ImagePath: xsd.AnyURI = xf("")
    Extension: OSDImgOptionsExtension = xf("")


@struct
class StringAttrList:
    AttrList: list[str] = xf("", factory=list)

# PTZ


@struct
class PTZNode(DeviceEntity):
    __xml_order__ = ('Token', 'FixedHomePosition', 'GeoMove', 'Name', 'SupportedPTZSpaces', 'MaximumNumberOfPresets', 'HomeSupported', 'AuxiliaryCommands', 'Extension')
    FixedHomePosition: xsd.Boolean = xf("FixedHomePosition,attr", False)
    GeoMove: xsd.Boolean = xf("GeoMove,attr", False)
    Name: Name = xf("")
    SupportedPTZSpaces: PTZSpaces = xf("", factory=lambda: PTZSpaces())
    MaximumNumberOfPresets: int = xf("", 0)
    HomeSupported: xsd.Boolean = xf("", False)
    AuxiliaryCommands: AuxiliaryData = xf("")
    Extension: PTZNodeExtension = xf("", factory=lambda: PTZNodeExtension())


@struct
class PTZSpaces:
    AbsolutePanTiltPositionSpace: Space2DDescription = xf("", factory=lambda: Space2DDescription())
    AbsoluteZoomPositionSpace: Space1DDescription = xf("", factory=lambda: Space1DDescription())
    RelativePanTiltTranslationSpace: Space2DDescription = xf("", factory=lambda: Space2DDescription())
    RelativeZoomTranslationSpace: Space1DDescription = xf("", factory=lambda: Space1DDescription())
    ContinuousPanTiltVelocitySpace: Space2DDescription = xf("", factory=lambda: Space2DDescription())
    ContinuousZoomVelocitySpace: Space1DDescription = xf("", factory=lambda: Space1DDescription())
    PanTiltSpeedSpace: Space1DDescription = xf("", factory=lambda: Space1DDescription())
    ZoomSpeedSpace: Space1DDescription = xf("", factory=lambda: Space1DDescription())
    Extension: PTZSpacesExtension = xf("")


@struct
class PTZNodeExtension:
    SupportedPresetTour: PTZPresetTourSupported = xf("", factory=lambda: PTZPresetTourSupported())
    Extension: PTZNodeExtension2 = xf("")


@struct
class PTZPresetTourSupported:
    MaximumNumberOfPresetTours: int = xf("", 0)
    PTZPresetTourOperation: PTZPresetTourOperation = xf("")
    Extension: PTZPresetTourSupportedExtension = xf("")


@struct
class PTZConfigurationOptions:
    PTZRamps: IntAttrList = xf("PTZRamps,attr", factory=lambda: IntAttrList())
    Spaces: PTZSpaces = xf("", factory=lambda: PTZSpaces())
    PTZTimeout: DurationRange = xf("", factory=lambda: DurationRange())
    PTControlDirection: PTControlDirectionOptions = xf("", factory=lambda: PTControlDirectionOptions())
    Extension: PTZConfigurationOptions2 = xf("")


@struct
class IntAttrList:
    IntAttrList: list[int] = xf("", factory=list)


@struct
class DurationRange:
    Min: xsd.Duration = xf("")
    Max: xsd.Duration = xf("")


@struct
class PTControlDirectionOptions:
    EFlip: EFlipOptions = xf("", factory=lambda: EFlipOptions())
    Reverse: ReverseOptions = xf("", factory=lambda: ReverseOptions())
    Extension: PTControlDirectionOptionsExtension = xf("")


@struct
class EFlipOptions:
    Mode: EFlipMode = xf("")
    Extension: EFlipOptionsExtension = xf("")


@struct
class ReverseOptions:
    Mode: ReverseMode = xf("")
    Extension: ReverseOptionsExtension = xf("")


@struct
class PTZPreset:
    Token: ReferenceToken = xf("token,attr")
    Name: Name = xf("")
    PTZPosition: PTZVector = xf("", factory=lambda: PTZVector())


@struct
class PTZVector:
    PanTilt: Vector2D = xf("http://www.onvif.org/ver10/schema PanTilt", factory=lambda: Vector2D())
    Zoom: Vector1D = xf("http://www.onvif.org/ver10/schema Zoom", factory=lambda: Vector1D())


@struct
class PTZStatus:
    Position: PTZVector = xf("", factory=lambda: PTZVector())
    MoveStatus: PTZMoveStatus = xf("", factory=lambda: PTZMoveStatus())
    Error: str = xf("")
    UtcTime: xsd.DateTime = xf("")


@struct
class PTZMoveStatus:
    PanTilt: MoveStatus = xf("", factory=lambda: MoveStatus())
    Zoom: MoveStatus = xf("", factory=lambda: MoveStatus())


@struct
class MoveStatus:
    Status: str = xf("")


@struct
class GeoLocation:
    Lon: xsd.Double = xf("lon,attr", 0.0)
    Lat: xsd.Double = xf("lat,attr", 0.0)
    Elevation: xsd.Float = xf("elevation,attr", 0.0)


@struct
class PresetTour:
    Token: ReferenceToken = xf("token,attr")
    Name: Name = xf("http://www.onvif.org/ver10/schema Name")
    Status: PTZPresetTourStatus = xf("http://www.onvif.org/ver10/schema Status", factory=lambda: PTZPresetTourStatus())
    AutoStart: xsd.Boolean = xf("http://www.onvif.org/ver10/schema AutoStart", False)
    StartingCondition: PTZPresetTourStartingCondition = xf("http://www.onvif.org/ver10/schema StartingCondition", factory=lambda: PTZPresetTourStartingCondition())
    TourSpot: PTZPresetTourSpot = xf("http://www.onvif.org/ver10/schema TourSpot", factory=lambda: PTZPresetTourSpot())
    Extension: PTZPresetTourExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class PTZPresetTourStatus:
    State: PTZPresetTourState = xf("http://www.onvif.org/ver10/schema State")
    CurrentTourSpot: PTZPresetTourSpot = xf("http://www.onvif.org/ver10/schema CurrentTourSpot", factory=lambda: PTZPresetTourSpot())
    Extension: PTZPresetTourStatusExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class PTZPresetTourSpot:
    PresetDetail: PTZPresetTourPresetDetail = xf("http://www.onvif.org/ver10/schema PresetDetail", factory=lambda: PTZPresetTourPresetDetail())
    Speed: PTZSpeed = xf("http://www.onvif.org/ver10/schema Speed", factory=lambda: PTZSpeed())
    StayTime: xsd.Duration = xf("http://www.onvif.org/ver10/schema StayTime")
    Extension: PTZPresetTourSpotExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class PTZPresetTourPresetDetail:
    PresetToken: ReferenceToken = xf("http://www.onvif.org/ver10/schema PresetToken")
    Home: xsd.Boolean = xf("http://www.onvif.org/ver10/schema Home", False)
    PTZPosition: PTZVector = xf("http://www.onvif.org/ver10/schema PTZPosition", factory=lambda: PTZVector())
    TypeExtension: PTZPresetTourTypeExtension = xf("http://www.onvif.org/ver10/schema TypeExtension")


@struct
class PTZPresetTourStartingCondition:
    RandomPresetOrder: xsd.Boolean = xf("RandomPresetOrder,attr", False)
    RecurringTime: xsd.Int = xf("http://www.onvif.org/ver10/schema RecurringTime", 0)
    RecurringDuration: xsd.Duration = xf("http://www.onvif.org/ver10/schema RecurringDuration")
    Direction: PTZPresetTourDirection = xf("http://www.onvif.org/ver10/schema Direction")
    Extension: PTZPresetTourStartingConditionExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class PTZPresetTourOptions:
    AutoStart: xsd.Boolean = xf("", False)
    StartingCondition: PTZPresetTourStartingConditionOptions = xf("", factory=lambda: PTZPresetTourStartingConditionOptions())
    TourSpot: PTZPresetTourSpotOptions = xf("", factory=lambda: PTZPresetTourSpotOptions())


@struct
class PTZPresetTourStartingConditionOptions:
    RecurringTime: IntRange = xf("", factory=lambda: IntRange())
    RecurringDuration: DurationRange = xf("", factory=lambda: DurationRange())
    Direction: PTZPresetTourDirection = xf("")
    Extension: PTZPresetTourStartingConditionOptionsExtension = xf("")


@struct
class PTZPresetTourSpotOptions:
    PresetDetail: PTZPresetTourPresetDetailOptions = xf("", factory=lambda: PTZPresetTourPresetDetailOptions())
    StayTime: DurationRange = xf("", factory=lambda: DurationRange())


@struct
class PTZPresetTourPresetDetailOptions:
    PresetToken: ReferenceToken = xf("")
    Home: xsd.Boolean = xf("", False)
    PanTiltPositionSpace: Space2DDescription = xf("", factory=lambda: Space2DDescription())
    ZoomPositionSpace: Space1DDescription = xf("", factory=lambda: Space1DDescription())
    Extension: PTZPresetTourPresetDetailOptionsExtension = xf("")

# Device


@struct
class OnvifVersion:
    Major: int = xf("", 0)
    Minor: int = xf("", 0)


@struct
class TimeZone:
    TZ: xsd.Token = xf("http://www.onvif.org/ver10/schema TZ")


@struct
class SystemDateTime:
    """SystemDateTime is the body of a GetSystemDateAndTime reply.

    UTCDateTime and LocalDateTime are tt:DateTime -- the structured element declared just
    below as DateTime, with Date and Time children -- and not a lexical xs:dateTime. They
    were typed xsd.DateTime, which is a string alias, and encoding/xml collects only
    character data for a string-kind target: both fields bound to the whitespace between
    <tt:Date> and <tt:Time> and never held a value, so onvif-cli reported every camera's
    clock as blank. The request side, device.SetSystemDateAndTime.UTCDateTime, was already
    onvif.DateTime.

    Verified against docs/wsdl/devicemgmt.wsdl:447, which declares
    <xs:element name="SystemDateAndTime" type="tt:SystemDateTime">, and :2688, which says
    "A device shall provide the UTCDateTime information."

    The tags are explicit because onvif.xsd is elementFormDefault="qualified", so a real
    camera sends these children in the schema namespace -- as the neighbouring TimeZone.TZ
    already records.
    """

    DateTimeType: SetDateTimeType = xf("http://www.onvif.org/ver10/schema DateTimeType")
    DaylightSavings: xsd.Boolean = xf("http://www.onvif.org/ver10/schema DaylightSavings", False)
    TimeZone: TimeZone = xf("http://www.onvif.org/ver10/schema TimeZone", factory=lambda: TimeZone())
    UTCDateTime: DateTime = xf("http://www.onvif.org/ver10/schema UTCDateTime", factory=lambda: DateTime())
    LocalDateTime: DateTime = xf("http://www.onvif.org/ver10/schema LocalDateTime", factory=lambda: DateTime())
    Extension: SystemDateTimeExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class AttachmentData:
    # ref="xmime:contentType" in onvif.xsd, the schema's only global attribute, so this one
    # is qualified — same as BinaryData.X.
    ContentType: ContentType = xf("http://www.w3.org/2005/05/xmlmime contentType,attr")
    Include: Include = xf("http://www.w3.org/2004/08/xop/include Include", factory=lambda: Include())


@struct
class Include:
    Href: xsd.AnyURI = xf("href,attr")


@struct
class BackupFile:
    Name: str = xf("http://www.onvif.org/ver10/schema Name")
    Data: AttachmentData = xf("http://www.onvif.org/ver10/schema Data", factory=lambda: AttachmentData())


@struct
class SystemLog:
    Binary: AttachmentData = xf("", factory=lambda: AttachmentData())
    String: str = xf("")


@struct
class SupportInformation:
    Binary: AttachmentData = xf("", factory=lambda: AttachmentData())
    String: str = xf("")


@struct
class Scope:
    ScopeDef: ScopeDefinition = xf("")
    ScopeItem: xsd.AnyURI = xf("")


@struct
class NetworkHost:
    Type: NetworkHostType = xf("http://www.onvif.org/ver10/schema Type")
    IPv4Address: IPv4Address = xf("http://www.onvif.org/ver10/schema IPv4Address")
    IPv6Address: IPv6Address = xf("http://www.onvif.org/ver10/schema IPv6Address")
    DNSname: DNSName = xf("http://www.onvif.org/ver10/schema DNSname")
    Extension: NetworkHostExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class RemoteUser:
    """Secrets below carry json:"-" so they are never serialised into a dump: sdk.DeviceSecurity
    and DeviceNetwork are JSON-encoded to stdout by onvif-cli. The xml tags are untouched, so
    requests that legitimately carry a secret to the device (CreateUsers, SetUser) still work,
    and the fields stay readable from Go.
    """

    Username: str = xf("http://www.onvif.org/ver10/schema Username")
    Password: str = xf("http://www.onvif.org/ver10/schema Password", json="-")
    UseDerivedPassword: xsd.Boolean = xf("http://www.onvif.org/ver10/schema UseDerivedPassword", False)


@struct
class User:
    Username: str = xf("http://www.onvif.org/ver10/schema Username")
    Password: str = xf("http://www.onvif.org/ver10/schema Password", json="-")
    UserLevel: UserLevel = xf("http://www.onvif.org/ver10/schema UserLevel")
    Extension: UserExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class Capabilities:
    """Capabilities of device"""

    Analytics: AnalyticsCapabilities = xf("", factory=lambda: AnalyticsCapabilities())
    Device: DeviceCapabilities = xf("", factory=lambda: DeviceCapabilities())
    Events: EventCapabilities = xf("", factory=lambda: EventCapabilities())
    Imaging: ImagingCapabilities = xf("", factory=lambda: ImagingCapabilities())
    Media: MediaCapabilities = xf("", factory=lambda: MediaCapabilities())
    PTZ: PTZCapabilities = xf("", factory=lambda: PTZCapabilities())
    Extension: CapabilitiesExtension = xf("", factory=lambda: CapabilitiesExtension())


@struct
class AnalyticsCapabilities:
    """AnalyticsCapabilities Check"""

    XAddr: xsd.AnyURI = xf("")
    RuleSupport: xsd.Boolean = xf("", False)
    AnalyticsModuleSupport: xsd.Boolean = xf("", False)


@struct
class DeviceCapabilities:
    """DeviceCapabilities Check"""

    XAddr: xsd.AnyURI = xf("")
    Network: NetworkCapabilities = xf("", factory=lambda: NetworkCapabilities())
    System: SystemCapabilities = xf("", factory=lambda: SystemCapabilities())
    IO: IOCapabilities = xf("", factory=lambda: IOCapabilities())
    Security: SecurityCapabilities = xf("", factory=lambda: SecurityCapabilities())
    Extension: DeviceCapabilitiesExtension = xf("")


@struct
class NetworkCapabilities:
    """NetworkCapabilities Check"""

    IPFilter: xsd.Boolean = xf("", False)
    ZeroConfiguration: xsd.Boolean = xf("", False)
    IPVersion6: xsd.Boolean = xf("", False)
    DynDNS: xsd.Boolean = xf("", False)
    Extension: NetworkCapabilitiesExtension = xf("", factory=lambda: NetworkCapabilitiesExtension())


@struct
class NetworkCapabilitiesExtension:
    """NetworkCapabilitiesExtension Check"""

    Dot11Configuration: xsd.Boolean = xf("", False)
    Extension: NetworkCapabilitiesExtension2 = xf("")


@struct
class SystemCapabilities:
    """SystemCapabilities check"""

    DiscoveryResolve: xsd.Boolean = xf("", False)
    DiscoveryBye: xsd.Boolean = xf("", False)
    RemoteDiscovery: xsd.Boolean = xf("", False)
    SystemBackup: xsd.Boolean = xf("", False)
    SystemLogging: xsd.Boolean = xf("", False)
    FirmwareUpgrade: xsd.Boolean = xf("", False)
    SupportedVersions: OnvifVersion = xf("", factory=lambda: OnvifVersion())
    Extension: SystemCapabilitiesExtension = xf("", factory=lambda: SystemCapabilitiesExtension())


@struct
class SystemCapabilitiesExtension:
    HttpFirmwareUpgrade: xsd.Boolean = xf("", False)
    HttpSystemBackup: xsd.Boolean = xf("", False)
    HttpSystemLogging: xsd.Boolean = xf("", False)
    HttpSupportInformation: xsd.Boolean = xf("", False)
    Extension: SystemCapabilitiesExtension2 = xf("")


@struct
class IOCapabilities:
    InputConnectors: int = xf("", 0)
    RelayOutputs: int = xf("", 0)
    Extension: IOCapabilitiesExtension = xf("", factory=lambda: IOCapabilitiesExtension())


@struct
class IOCapabilitiesExtension:
    Auxiliary: xsd.Boolean = xf("", False)
    AuxiliaryCommands: AuxiliaryData = xf("")
    Extension: IOCapabilitiesExtension2 = xf("")


@struct
class SecurityCapabilities:
    TLS1_1: xsd.Boolean = xf("", False)
    TLS1_2: xsd.Boolean = xf("", False)
    OnboardKeyGeneration: xsd.Boolean = xf("", False)
    AccessPolicyConfig: xsd.Boolean = xf("", False)
    X_509Token: xsd.Boolean = xf("", False)
    SAMLToken: xsd.Boolean = xf("", False)
    KerberosToken: xsd.Boolean = xf("", False)
    RELToken: xsd.Boolean = xf("", False)
    Extension: SecurityCapabilitiesExtension = xf("", factory=lambda: SecurityCapabilitiesExtension())


@struct
class SecurityCapabilitiesExtension:
    TLS1_0: xsd.Boolean = xf("", False)
    Extension: SecurityCapabilitiesExtension2 = xf("", factory=lambda: SecurityCapabilitiesExtension2())


@struct
class SecurityCapabilitiesExtension2:
    Dot1X: xsd.Boolean = xf("", False)
    SupportedEAPMethod: int = xf("", 0)
    RemoteUserHandling: xsd.Boolean = xf("", False)


@struct
class EventCapabilities:
    XAddr: xsd.AnyURI = xf("")
    WSSubscriptionPolicySupport: xsd.Boolean = xf("", False)
    WSPullPointSupport: xsd.Boolean = xf("", False)
    WSPausableSubscriptionManagerInterfaceSupport: xsd.Boolean = xf("", False)


@struct
class ImagingCapabilities:
    XAddr: xsd.AnyURI = xf("")


@struct
class MediaCapabilities:
    XAddr: xsd.AnyURI = xf("")
    StreamingCapabilities: RealTimeStreamingCapabilities = xf("", factory=lambda: RealTimeStreamingCapabilities())
    Extension: MediaCapabilitiesExtension = xf("", factory=lambda: MediaCapabilitiesExtension())


@struct
class RealTimeStreamingCapabilities:
    RTPMulticast: xsd.Boolean = xf("", False)
    RTP_TCP: xsd.Boolean = xf("", False)
    RTP_RTSP_TCP: xsd.Boolean = xf("", False)
    Extension: RealTimeStreamingCapabilitiesExtension = xf("")


@struct
class MediaCapabilitiesExtension:
    ProfileCapabilities: ProfileCapabilities = xf("", factory=lambda: ProfileCapabilities())


@struct
class ProfileCapabilities:
    MaximumNumberOfProfiles: int = xf("", 0)


@struct
class PTZCapabilities:
    XAddr: xsd.AnyURI = xf("")


@struct
class CapabilitiesExtension:
    DeviceIO: DeviceIOCapabilities = xf("", factory=lambda: DeviceIOCapabilities())
    Display: DisplayCapabilities = xf("", factory=lambda: DisplayCapabilities())
    Recording: RecordingCapabilities = xf("", factory=lambda: RecordingCapabilities())
    Search: SearchCapabilities = xf("", factory=lambda: SearchCapabilities())
    Replay: ReplayCapabilities = xf("", factory=lambda: ReplayCapabilities())
    Receiver: ReceiverCapabilities = xf("", factory=lambda: ReceiverCapabilities())
    AnalyticsDevice: AnalyticsDeviceCapabilities = xf("", factory=lambda: AnalyticsDeviceCapabilities())
    Extensions: CapabilitiesExtension2 = xf("")


@struct
class DeviceIOCapabilities:
    XAddr: xsd.AnyURI = xf("")
    VideoSources: int = xf("", 0)
    VideoOutputs: int = xf("", 0)
    AudioSources: int = xf("", 0)
    AudioOutputs: int = xf("", 0)
    RelayOutputs: int = xf("", 0)


@struct
class DisplayCapabilities:
    XAddr: xsd.AnyURI = xf("")
    FixedLayout: xsd.Boolean = xf("", False)


@struct
class RecordingCapabilities:
    XAddr: xsd.AnyURI = xf("")
    ReceiverSource: xsd.Boolean = xf("", False)
    MediaProfileSource: xsd.Boolean = xf("", False)
    DynamicRecordings: xsd.Boolean = xf("", False)
    DynamicTracks: xsd.Boolean = xf("", False)
    MaxStringLength: int = xf("", 0)


@struct
class SearchCapabilities:
    XAddr: xsd.AnyURI = xf("")
    MetadataSearch: xsd.Boolean = xf("", False)


@struct
class ReplayCapabilities:
    XAddr: xsd.AnyURI = xf("")


@struct
class ReceiverCapabilities:
    XAddr: xsd.AnyURI = xf("")
    RTP_Multicast: xsd.Boolean = xf("", False)
    RTP_TCP: xsd.Boolean = xf("", False)
    RTP_RTSP_TCP: xsd.Boolean = xf("", False)
    SupportedReceivers: int = xf("", 0)
    MaximumRTSPURILength: int = xf("", 0)


@struct
class AnalyticsDeviceCapabilities:
    XAddr: xsd.AnyURI = xf("")
    RuleSupport: xsd.Boolean = xf("", False)
    Extension: AnalyticsDeviceExtension = xf("")


@struct
class HostnameInformation:
    FromDHCP: xsd.Boolean = xf("", False)
    Name: xsd.Token = xf("")
    Extension: HostnameInformationExtension = xf("")


@struct
class DNSInformation:
    FromDHCP: xsd.Boolean = xf("", False)
    SearchDomain: xsd.Token = xf("")
    DNSFromDHCP: IPAddress = xf("", factory=lambda: IPAddress())
    DNSManual: IPAddress = xf("", factory=lambda: IPAddress())
    Extension: DNSInformationExtension = xf("")


@struct
class NTPInformation:
    FromDHCP: xsd.Boolean = xf("", False)
    NTPFromDHCP: NetworkHost = xf("", factory=lambda: NetworkHost())
    NTPManual: NetworkHost = xf("", factory=lambda: NetworkHost())
    Extension: NTPInformationExtension = xf("")


@struct
class DynamicDNSInformation:
    Type: DynamicDNSType = xf("")
    Name: DNSName = xf("")
    TTL: xsd.Duration = xf("")
    Extension: DynamicDNSInformationExtension = xf("")


@struct
class NetworkInterface(DeviceEntity):
    __xml_order__ = ('Token', 'Enabled', 'Info', 'Link', 'IPv4', 'IPv6', 'Extension')
    Enabled: xsd.Boolean = xf("", False)
    Info: NetworkInterfaceInfo = xf("", factory=lambda: NetworkInterfaceInfo())
    Link: NetworkInterfaceLink = xf("", factory=lambda: NetworkInterfaceLink())
    IPv4: IPv4NetworkInterface = xf("", factory=lambda: IPv4NetworkInterface())
    IPv6: IPv6NetworkInterface = xf("", factory=lambda: IPv6NetworkInterface())
    Extension: NetworkInterfaceExtension = xf("", factory=lambda: NetworkInterfaceExtension())


@struct
class NetworkInterfaceInfo:
    Name: xsd.String = xf("")
    HwAddress: HwAddress = xf("")
    MTU: xsd.Int = xf("", 0)


@struct
class NetworkInterfaceLink:
    AdminSettings: NetworkInterfaceConnectionSetting = xf("", factory=lambda: NetworkInterfaceConnectionSetting())
    OperSettings: NetworkInterfaceConnectionSetting = xf("", factory=lambda: NetworkInterfaceConnectionSetting())
    InterfaceType: IANA_IfTypes = xf("IANA-IfTypes", 0)


@struct
class NetworkInterfaceConnectionSetting:
    AutoNegotiation: xsd.Boolean = xf("http://www.onvif.org/ver10/schema AutoNegotiation", False)
    Speed: xsd.Int = xf("http://www.onvif.org/ver10/schema Speed", 0)
    Duplex: Duplex = xf("http://www.onvif.org/ver10/schema Duplex")


@struct
class NetworkInterfaceExtension:
    InterfaceType: IANA_IfTypes = xf("", 0)
    Dot3: Dot3Configuration = xf("")
    Dot11: Dot11Configuration = xf("", factory=lambda: Dot11Configuration())
    Extension: NetworkInterfaceExtension2 = xf("")


@struct
class Dot11Configuration:
    SSID: Dot11SSIDType = xf("http://www.onvif.org/ver10/schema SSID")
    Mode: Dot11StationMode = xf("http://www.onvif.org/ver10/schema Mode")
    Alias: Name = xf("http://www.onvif.org/ver10/schema Alias")
    Priority: NetworkInterfaceConfigPriority = xf("http://www.onvif.org/ver10/schema Priority", 0)
    Security: Dot11SecurityConfiguration = xf("http://www.onvif.org/ver10/schema Security", factory=lambda: Dot11SecurityConfiguration())


@struct
class Dot11SecurityConfiguration:
    Mode: Dot11SecurityMode = xf("http://www.onvif.org/ver10/schema Mode")
    Algorithm: Dot11Cipher = xf("http://www.onvif.org/ver10/schema Algorithm")
    PSK: Dot11PSKSet = xf("http://www.onvif.org/ver10/schema PSK", factory=lambda: Dot11PSKSet())
    Dot1X: ReferenceToken = xf("http://www.onvif.org/ver10/schema Dot1X")
    Extension: Dot11SecurityConfigurationExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class Dot11PSKSet:
    Key: Dot11PSK = xf("http://www.onvif.org/ver10/schema Key", json="-")
    Passphrase: Dot11PSKPassphrase = xf("http://www.onvif.org/ver10/schema Passphrase", json="-")
    Extension: Dot11PSKSetExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class IPv6NetworkInterface:
    Enabled: xsd.Boolean = xf("", False)
    Config: IPv6Configuration = xf("", factory=lambda: IPv6Configuration())


@struct
class IPv6Configuration:
    AcceptRouterAdvert: xsd.Boolean = xf("", False)
    DHCP: IPv6DHCPConfiguration = xf("")
    Manual: PrefixedIPv6Address = xf("", factory=lambda: PrefixedIPv6Address())
    LinkLocal: PrefixedIPv6Address = xf("", factory=lambda: PrefixedIPv6Address())
    FromDHCP: PrefixedIPv6Address = xf("", factory=lambda: PrefixedIPv6Address())
    FromRA: PrefixedIPv6Address = xf("", factory=lambda: PrefixedIPv6Address())
    Extension: IPv6ConfigurationExtension = xf("")


@struct
class PrefixedIPv6Address:
    Address: IPv6Address = xf("http://www.onvif.org/ver10/schema Address")
    PrefixLength: xsd.Int = xf("http://www.onvif.org/ver10/schema PrefixLength", 0)


@struct
class IPv4NetworkInterface:
    Enabled: xsd.Boolean = xf("", False)
    Config: IPv4Configuration = xf("", factory=lambda: IPv4Configuration())


@struct
class IPv4Configuration:
    Manual: PrefixedIPv4Address = xf("", factory=lambda: PrefixedIPv4Address())
    LinkLocal: PrefixedIPv4Address = xf("", factory=lambda: PrefixedIPv4Address())
    FromDHCP: PrefixedIPv4Address = xf("", factory=lambda: PrefixedIPv4Address())
    DHCP: xsd.Boolean = xf("", False)


@struct
class PrefixedIPv4Address:
    """optional, unbounded"""

    Address: IPv4Address = xf("http://www.onvif.org/ver10/schema Address")
    PrefixLength: xsd.Int = xf("http://www.onvif.org/ver10/schema PrefixLength", 0)


@struct
class NetworkInterfaceSetConfiguration:
    Enabled: xsd.Boolean = xf("http://www.onvif.org/ver10/schema Enabled", False)
    Link: NetworkInterfaceConnectionSetting = xf("http://www.onvif.org/ver10/schema Link", factory=lambda: NetworkInterfaceConnectionSetting())
    MTU: xsd.Int = xf("http://www.onvif.org/ver10/schema MTU", 0)
    IPv4: IPv4NetworkInterfaceSetConfiguration = xf("http://www.onvif.org/ver10/schema IPv4", factory=lambda: IPv4NetworkInterfaceSetConfiguration())
    IPv6: IPv6NetworkInterfaceSetConfiguration = xf("http://www.onvif.org/ver10/schema IPv6", factory=lambda: IPv6NetworkInterfaceSetConfiguration())
    Extension: NetworkInterfaceSetConfigurationExtension = xf("http://www.onvif.org/ver10/schema Extension", factory=lambda: NetworkInterfaceSetConfigurationExtension())


@struct
class NetworkInterfaceSetConfigurationExtension:
    Dot3: Dot3Configuration = xf("http://www.onvif.org/ver10/schema Dot3")
    Dot11: Dot11Configuration = xf("http://www.onvif.org/ver10/schema Dot11", factory=lambda: Dot11Configuration())
    Extension: NetworkInterfaceSetConfigurationExtension2 = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class IPv6NetworkInterfaceSetConfiguration:
    Enabled: xsd.Boolean = xf("http://www.onvif.org/ver10/schema Enabled", False)
    AcceptRouterAdvert: xsd.Boolean = xf("http://www.onvif.org/ver10/schema AcceptRouterAdvert", False)
    Manual: PrefixedIPv6Address = xf("http://www.onvif.org/ver10/schema Manual", factory=lambda: PrefixedIPv6Address())
    DHCP: IPv6DHCPConfiguration = xf("http://www.onvif.org/ver10/schema DHCP")


@struct
class IPv4NetworkInterfaceSetConfiguration:
    Enabled: xsd.Boolean = xf("http://www.onvif.org/ver10/schema Enabled", False)
    Manual: PrefixedIPv4Address = xf("http://www.onvif.org/ver10/schema Manual", factory=lambda: PrefixedIPv4Address())
    DHCP: xsd.Boolean = xf("http://www.onvif.org/ver10/schema DHCP", False)


@struct
class NetworkProtocol:
    Name: NetworkProtocolType = xf("http://www.onvif.org/ver10/schema Name")
    Enabled: xsd.Boolean = xf("http://www.onvif.org/ver10/schema Enabled", False)
    Port: xsd.Int = xf("http://www.onvif.org/ver10/schema Port", 0)
    Extension: NetworkProtocolExtension = xf("http://www.onvif.org/ver10/schema Extension")


@struct
class NetworkGateway:
    IPv4Address: IPv4Address = xf("")
    IPv6Address: IPv6Address = xf("")


@struct
class NetworkZeroConfiguration:
    InterfaceToken: ReferenceToken = xf("")
    Enabled: xsd.Boolean = xf("", False)
    Addresses: IPv4Address = xf("")
    Extension: NetworkZeroConfigurationExtension = xf("", factory=lambda: NetworkZeroConfigurationExtension())


@struct
class NetworkZeroConfigurationExtension:
    Additional: Optional[NetworkZeroConfiguration] = xf("", None)
    Extension: NetworkZeroConfigurationExtension2 = xf("")


@struct
class IPAddressFilter:
    Type: IPAddressFilterType = xf("http://www.onvif.org/ver10/schema Type")
    IPv4Address: PrefixedIPv4Address = xf("http://www.onvif.org/ver10/schema IPv4Address,omitempty", factory=lambda: PrefixedIPv4Address())
    IPv6Address: PrefixedIPv6Address = xf("http://www.onvif.org/ver10/schema IPv6Address,omitempty", factory=lambda: PrefixedIPv6Address())
    Extension: IPAddressFilterExtension = xf("http://www.onvif.org/ver10/schema Extension,omitempty")


@struct
class BinaryData:
    """TODO: attribite <xs:attribute ref="xmime:contentType" use="optional"/>"""

    X: ContentType = xf("http://www.w3.org/2005/05/xmlmime contentType,attr")
    Data: xsd.Base64Binary = xf("http://www.onvif.org/ver10/schema Data")


@struct
class Certificate:
    CertificateID: xsd.Token = xf("http://www.onvif.org/ver10/schema CertificateID")
    Certificate: BinaryData = xf("http://www.onvif.org/ver10/schema Certificate", factory=lambda: BinaryData())


@struct
class CertificateStatus:
    CertificateID: xsd.Token = xf("http://www.onvif.org/ver10/schema CertificateID")
    Status: xsd.Boolean = xf("http://www.onvif.org/ver10/schema Status", False)


@struct
class RelayOutput(DeviceEntity):
    __xml_order__ = ('Token', 'Properties')
    Properties: RelayOutputSettings = xf("", factory=lambda: RelayOutputSettings())


@struct
class RelayOutputSettings:
    Mode: RelayMode = xf("http://www.onvif.org/ver10/schema Mode")
    DelayTime: xsd.Duration = xf("http://www.onvif.org/ver10/schema DelayTime")
    IdleState: RelayIdleState = xf("http://www.onvif.org/ver10/schema IdleState")


@struct
class CertificateWithPrivateKey:
    CertificateID: xsd.Token = xf("http://www.onvif.org/ver10/schema CertificateID")
    Certificate: BinaryData = xf("http://www.onvif.org/ver10/schema Certificate", factory=lambda: BinaryData())
    PrivateKey: BinaryData = xf("http://www.onvif.org/ver10/schema PrivateKey", factory=lambda: BinaryData(), json="-")


@struct
class CertificateInformation:
    CertificateID: xsd.Token = xf("")
    IssuerDN: xsd.String = xf("")
    SubjectDN: xsd.String = xf("")
    KeyUsage: CertificateUsage = xf("", factory=lambda: CertificateUsage())
    ExtendedKeyUsage: CertificateUsage = xf("", factory=lambda: CertificateUsage())
    KeyLength: xsd.Int = xf("", 0)
    Version: xsd.String = xf("")
    SerialNum: xsd.String = xf("")
    SignatureAlgorithm: xsd.String = xf("")
    Validity: DateTimeRange = xf("", factory=lambda: DateTimeRange())
    Extension: CertificateInformationExtension = xf("")


@struct
class DateTimeRange:
    From: xsd.DateTime = xf("")
    Until: xsd.DateTime = xf("")


@struct
class CertificateUsage:
    Critical: xsd.Boolean = xf("Critical,attr", False)
    CertificateUsage: xsd.String = xf("")


@struct
class Dot1XConfiguration:
    Dot1XConfigurationToken: ReferenceToken = xf("http://www.onvif.org/ver10/schema Dot1XConfigurationToken")
    Identity: xsd.String = xf("http://www.onvif.org/ver10/schema Identity")
    AnonymousID: xsd.String = xf("http://www.onvif.org/ver10/schema AnonymousID,omitempty")
    EAPMethod: xsd.Int = xf("http://www.onvif.org/ver10/schema EAPMethod", 0)
    CACertificateID: xsd.Token = xf("http://www.onvif.org/ver10/schema CACertificateID,omitempty")
    EAPMethodConfiguration: EAPMethodConfiguration = xf("http://www.onvif.org/ver10/schema EAPMethodConfiguration,omitempty", factory=lambda: EAPMethodConfiguration())
    Extension: Dot1XConfigurationExtension = xf("http://www.onvif.org/ver10/schema Extension,omitempty")


@struct
class EAPMethodConfiguration:
    TLSConfiguration: TLSConfiguration = xf("http://www.onvif.org/ver10/schema TLSConfiguration,omitempty", factory=lambda: TLSConfiguration())
    Password: xsd.String = xf("http://www.onvif.org/ver10/schema Password,omitempty", json="-")
    Extension: EapMethodExtension = xf("http://www.onvif.org/ver10/schema Extension,omitempty")


@struct
class TLSConfiguration:
    CertificateID: xsd.Token = xf("http://www.onvif.org/ver10/schema CertificateID,omitempty")


@struct
class Dot11Capabilities:
    TKIP: xsd.Boolean = xf("", False)
    ScanAvailableNetworks: xsd.Boolean = xf("", False)
    MultipleConfiguration: xsd.Boolean = xf("", False)
    AdHocStationMode: xsd.Boolean = xf("", False)
    WEP: xsd.Boolean = xf("", False)


@struct
class Dot11Status:
    SSID: Dot11SSIDType = xf("")
    BSSID: xsd.String = xf("")
    PairCipher: Dot11Cipher = xf("")
    GroupCipher: Dot11Cipher = xf("")
    SignalStrength: Dot11SignalStrength = xf("")
    ActiveConfigAlias: ReferenceToken = xf("")


@struct
class Dot11AvailableNetworks:
    SSID: Dot11SSIDType = xf("")
    BSSID: xsd.String = xf("")
    AuthAndMangementSuite: Dot11AuthAndMangementSuite = xf("")
    PairCipher: Dot11Cipher = xf("")
    GroupCipher: Dot11Cipher = xf("")
    SignalStrength: Dot11SignalStrength = xf("")
    Extension: Dot11AvailableNetworksExtension = xf("")


@struct
class SystemLogUriList:
    SystemLog: SystemLogUri = xf("", factory=lambda: SystemLogUri())


@struct
class SystemLogUri:
    Type: SystemLogType = xf("")
    Uri: xsd.AnyURI = xf("")


@struct
class LocationEntity:
    Entity: xsd.String = xf("Entity,attr")
    Token: ReferenceToken = xf("Token,attr")
    Fixed: xsd.Boolean = xf("Fixed,attr", False)
    GeoSource: xsd.AnyURI = xf("GeoSource,attr")
    AutoGeo: xsd.Boolean = xf("AutoGeo,attr", False)
    GeoLocation: GeoLocation = xf("http://www.onvif.org/ver10/schema GeoLocation", factory=lambda: GeoLocation())
    GeoOrientation: GeoOrientation = xf("http://www.onvif.org/ver10/schema GeoOrientation", factory=lambda: GeoOrientation())
    LocalLocation: LocalLocation = xf("http://www.onvif.org/ver10/schema LocalLocation", factory=lambda: LocalLocation())
    LocalOrientation: LocalOrientation = xf("http://www.onvif.org/ver10/schema LocalOrientation", factory=lambda: LocalOrientation())


@struct
class LocalOrientation:
    Lon: xsd.Double = xf("lon,attr", 0.0)
    Lat: xsd.Double = xf("lat,attr", 0.0)
    Elevation: xsd.Float = xf("elevation,attr", 0.0)


@struct
class LocalLocation:
    X: xsd.Float = xf("x,attr", 0.0)
    Y: xsd.Float = xf("y,attr", 0.0)
    Z: xsd.Float = xf("z,attr", 0.0)


@struct
class GeoOrientation:
    Roll: xsd.Float = xf("roll,attr", 0.0)
    Pitch: xsd.Float = xf("pitch,attr", 0.0)
    Yaw: xsd.Float = xf("yaw,attr", 0.0)


@struct
class FocusMove:
    Absolute: AbsoluteFocus = xf("http://www.onvif.org/ver10/schema Absolute", factory=lambda: AbsoluteFocus())
    Relative: RelativeFocus = xf("http://www.onvif.org/ver10/schema Relative", factory=lambda: RelativeFocus())
    Continuous: ContinuousFocus = xf("http://www.onvif.org/ver10/schema Continuous", factory=lambda: ContinuousFocus())


@struct
class ContinuousFocus:
    Speed: xsd.Float = xf("http://www.onvif.org/ver10/schema Speed", 0.0)


@struct
class RelativeFocus:
    Distance: xsd.Float = xf("http://www.onvif.org/ver10/schema Distance", 0.0)
    Speed: xsd.Float = xf("http://www.onvif.org/ver10/schema Speed", 0.0)


@struct
class AbsoluteFocus:
    Position: xsd.Float = xf("http://www.onvif.org/ver10/schema Position", 0.0)
    Speed: xsd.Float = xf("http://www.onvif.org/ver10/schema Speed", 0.0)


@struct
class DateTime:
    Time: Time = xf("http://www.onvif.org/ver10/schema Time", factory=lambda: Time())
    Date: Date = xf("http://www.onvif.org/ver10/schema Date", factory=lambda: Date())


@struct
class Time:
    Hour: xsd.Int = xf("http://www.onvif.org/ver10/schema Hour", 0)
    Minute: xsd.Int = xf("http://www.onvif.org/ver10/schema Minute", 0)
    Second: xsd.Int = xf("http://www.onvif.org/ver10/schema Second", 0)


@struct
class Date:
    Year: xsd.Int = xf("http://www.onvif.org/ver10/schema Year", 0)
    Month: xsd.Int = xf("http://www.onvif.org/ver10/schema Month", 0)
    Day: xsd.Int = xf("http://www.onvif.org/ver10/schema Day", 0)
