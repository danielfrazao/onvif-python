# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# Portions of this file derive from the goonvif project, now use-go/onvif,
# originally distributed under the MIT License, see LICENSE.MIT,
# Copyright (c) 2018 Yakovlev Dmitry, Zhorzh Palanjyan, Crazybber.
#
# SPDX-License-Identifier: MIT

"""ONVIF device types, translated from device/types.go of the Go library."""

from __future__ import annotations

from typing import NewType, Optional

from .. import goxml, xsd
from ..goxml import struct, xf
from ..xsd import onvif


@struct
class Capabilities:
    Any: str = xf("")


@struct
class Service(Capabilities):
    __xml_order__ = ('Namespace', 'XAddr', 'Any', 'Version')
    Namespace: xsd.AnyURI = xf("")
    XAddr: xsd.AnyURI = xf("")
    Version: onvif.OnvifVersion = xf("", factory=lambda: onvif.OnvifVersion())


@struct
class DeviceServiceCapabilities:
    Network: NetworkCapabilities = xf("", factory=lambda: NetworkCapabilities())
    Security: SecurityCapabilities = xf("", factory=lambda: SecurityCapabilities())
    System: SystemCapabilities = xf("", factory=lambda: SystemCapabilities())
    Misc: MiscCapabilities = xf("", factory=lambda: MiscCapabilities())


@struct
class NetworkCapabilities:
    IPFilter: xsd.Boolean = xf("IPFilter,attr", False)
    ZeroConfiguration: xsd.Boolean = xf("ZeroConfiguration,attr", False)
    IPVersion6: xsd.Boolean = xf("IPVersion6,attr", False)
    DynDNS: xsd.Boolean = xf("DynDNS,attr", False)
    Dot11Configuration: xsd.Boolean = xf("Dot11Configuration,attr", False)
    Dot1XConfigurations: int = xf("Dot1XConfigurations,attr", 0)
    HostnameFromDHCP: xsd.Boolean = xf("HostnameFromDHCP,attr", False)
    NTP: int = xf("NTP,attr", 0)
    DHCPv6: xsd.Boolean = xf("DHCPv6,attr", False)


@struct
class SecurityCapabilities:
    TLS1_0: xsd.Boolean = xf("TLS1_0,attr", False)
    TLS1_1: xsd.Boolean = xf("TLS1_1,attr", False)
    TLS1_2: xsd.Boolean = xf("TLS1_2,attr", False)
    OnboardKeyGeneration: xsd.Boolean = xf("OnboardKeyGeneration,attr", False)
    AccessPolicyConfig: xsd.Boolean = xf("AccessPolicyConfig,attr", False)
    DefaultAccessPolicy: xsd.Boolean = xf("DefaultAccessPolicy,attr", False)
    Dot1X: xsd.Boolean = xf("Dot1X,attr", False)
    RemoteUserHandling: xsd.Boolean = xf("RemoteUserHandling,attr", False)
    X_509Token: xsd.Boolean = xf("X_509Token,attr", False)
    SAMLToken: xsd.Boolean = xf("SAMLToken,attr", False)
    KerberosToken: xsd.Boolean = xf("KerberosToken,attr", False)
    UsernameToken: xsd.Boolean = xf("UsernameToken,attr", False)
    HttpDigest: xsd.Boolean = xf("HttpDigest,attr", False)
    RELToken: xsd.Boolean = xf("RELToken,attr", False)
    SupportedEAPMethods: EAPMethodTypes = xf("SupportedEAPMethods,attr", factory=lambda: EAPMethodTypes())
    MaxUsers: int = xf("MaxUsers,attr", 0)
    MaxUserNameLength: int = xf("MaxUserNameLength,attr", 0)
    MaxPasswordLength: int = xf("MaxPasswordLength,attr", 0)


@struct
class EAPMethodTypes:
    Types: list[int] = xf("", factory=list)


@struct
class SystemCapabilities:
    DiscoveryResolve: xsd.Boolean = xf("DiscoveryResolve,attr", False)
    DiscoveryBye: xsd.Boolean = xf("DiscoveryBye,attr", False)
    RemoteDiscovery: xsd.Boolean = xf("RemoteDiscovery,attr", False)
    SystemBackup: xsd.Boolean = xf("SystemBackup,attr", False)
    SystemLogging: xsd.Boolean = xf("SystemLogging,attr", False)
    FirmwareUpgrade: xsd.Boolean = xf("FirmwareUpgrade,attr", False)
    HttpFirmwareUpgrade: xsd.Boolean = xf("HttpFirmwareUpgrade,attr", False)
    HttpSystemBackup: xsd.Boolean = xf("HttpSystemBackup,attr", False)
    HttpSystemLogging: xsd.Boolean = xf("HttpSystemLogging,attr", False)
    HttpSupportInformation: xsd.Boolean = xf("HttpSupportInformation,attr", False)
    StorageConfiguration: xsd.Boolean = xf("StorageConfiguration,attr", False)
    MaxStorageConfigurations: int = xf("MaxStorageConfigurations,attr", 0)
    GeoLocationEntries: int = xf("GeoLocationEntries,attr", 0)
    AutoGeo: onvif.StringAttrList = xf("AutoGeo,attr", factory=lambda: onvif.StringAttrList())


@struct
class MiscCapabilities:
    AuxiliaryCommands: onvif.StringAttrList = xf("AuxiliaryCommands,attr", factory=lambda: onvif.StringAttrList())


@struct
class StorageConfiguration(onvif.DeviceEntity):
    __xml_order__ = ('Token', 'Data')
    Data: StorageConfigurationData = xf("http://www.onvif.org/ver10/device/wsdl Data", factory=lambda: StorageConfigurationData())


@struct
class StorageConfigurationData:
    Type: xsd.String = xf("type,attr")
    LocalPath: xsd.AnyURI = xf("http://www.onvif.org/ver10/device/wsdl LocalPath")
    StorageUri: xsd.AnyURI = xf("http://www.onvif.org/ver10/device/wsdl StorageUri")
    User: UserCredential = xf("http://www.onvif.org/ver10/device/wsdl User", factory=lambda: UserCredential())
    Extension: xsd.AnyURI = xf("http://www.onvif.org/ver10/device/wsdl Extension")


@struct
class UserCredential:
    UserName: xsd.String = xf("http://www.onvif.org/ver10/device/wsdl UserName")
    Password: xsd.String = xf("http://www.onvif.org/ver10/device/wsdl Password", json="-")
    Extension: xsd.AnyType = xf("http://www.onvif.org/ver10/device/wsdl Extension")

# Device main types


@struct
class GetServices:
    __xml_name__ = "tds:GetServices"
    IncludeCapability: xsd.Boolean = xf("tds:IncludeCapability", False)


@struct
class GetServicesResponse:
    Service: list[Service] = xf("", factory=list)


@struct
class GetServiceCapabilities:
    __xml_name__ = "tds:GetServiceCapabilities"


@struct
class GetServiceCapabilitiesResponse:
    Capabilities: DeviceServiceCapabilities = xf("", factory=lambda: DeviceServiceCapabilities())


@struct
class GetDeviceInformation:
    __xml_name__ = "tds:GetDeviceInformation"


@struct
class GetDeviceInformationResponse:
    Manufacturer: str = xf("")
    Model: str = xf("")
    FirmwareVersion: str = xf("")
    SerialNumber: str = xf("")
    HardwareId: str = xf("")


@struct
class SetSystemDateAndTime:
    __xml_name__ = "tds:SetSystemDateAndTime"
    DateTimeType: onvif.SetDateTimeType = xf("tds:DateTimeType")
    DaylightSavings: xsd.Boolean = xf("tds:DaylightSavings", False)
    TimeZone: onvif.TimeZone = xf("tds:TimeZone", factory=lambda: onvif.TimeZone())
    UTCDateTime: onvif.DateTime = xf("tds:UTCDateTime", factory=lambda: onvif.DateTime())


@struct
class SetSystemDateAndTimeResponse:
    pass


@struct
class GetSystemDateAndTime:
    __xml_name__ = "tds:GetSystemDateAndTime"


@struct
class GetSystemDateAndTimeResponse:
    SystemDateAndTime: onvif.SystemDateTime = xf("", factory=lambda: onvif.SystemDateTime())


@struct
class SetSystemFactoryDefault:
    __xml_name__ = "tds:SetSystemFactoryDefault"
    FactoryDefault: onvif.FactoryDefaultType = xf("tds:FactoryDefault")


@struct
class SetSystemFactoryDefaultResponse:
    pass


@struct
class UpgradeSystemFirmware:
    __xml_name__ = "tds:UpgradeSystemFirmware"
    Firmware: onvif.AttachmentData = xf("tds:Firmware", factory=lambda: onvif.AttachmentData())


@struct
class UpgradeSystemFirmwareResponse:
    Message: str = xf("")


@struct
class SystemReboot:
    __xml_name__ = "tds:SystemReboot"


@struct
class SystemRebootResponse:
    Message: str = xf("")


@struct
class RestoreSystem:
    """TODO: one or more repetitions"""

    __xml_name__ = "tds:RestoreSystem"
    BackupFiles: onvif.BackupFile = xf("tds:BackupFiles", factory=lambda: onvif.BackupFile())


@struct
class RestoreSystemResponse:
    pass


@struct
class GetSystemBackup:
    __xml_name__ = "tds:GetSystemBackup"


@struct
class GetSystemBackupResponse:
    BackupFiles: onvif.BackupFile = xf("", factory=lambda: onvif.BackupFile())


@struct
class GetSystemLog:
    __xml_name__ = "tds:GetSystemLog"
    LogType: onvif.SystemLogType = xf("tds:LogType")


@struct
class GetSystemLogResponse:
    SystemLog: onvif.SystemLog = xf("", factory=lambda: onvif.SystemLog())


@struct
class GetSystemSupportInformation:
    __xml_name__ = "tds:GetSystemSupportInformation"


@struct
class GetSystemSupportInformationResponse:
    SupportInformation: onvif.SupportInformation = xf("", factory=lambda: onvif.SupportInformation())


@struct
class GetScopes:
    __xml_name__ = "tds:GetScopes"


@struct
class GetScopesResponse:
    Scopes: list[onvif.Scope] = xf("", factory=list)


@struct
class SetScopes:
    """TODO: one or more scopes"""

    __xml_name__ = "tds:SetScopes"
    Scopes: xsd.AnyURI = xf("tds:Scopes")


@struct
class SetScopesResponse:
    pass


@struct
class AddScopes:
    """TODO: list of scopes"""

    __xml_name__ = "tds:AddScopes"
    ScopeItem: xsd.AnyURI = xf("tds:ScopeItem")


@struct
class AddScopesResponse:
    pass


@struct
class RemoveScopes:
    """TODO: One or more repetitions"""

    __xml_name__ = "tds:RemoveScopes"
    ScopeItem: xsd.AnyURI = xf("http://www.onvif.org/ver10/device/wsdl ScopeItem")


@struct
class RemoveScopesResponse:
    ScopeItem: xsd.AnyURI = xf("")


@struct
class GetDiscoveryMode:
    __xml_name__ = "tds:GetDiscoveryMode"


@struct
class GetDiscoveryModeResponse:
    DiscoveryMode: onvif.DiscoveryMode = xf("")


@struct
class SetDiscoveryMode:
    __xml_name__ = "tds:SetDiscoveryMode"
    DiscoveryMode: onvif.DiscoveryMode = xf("tds:DiscoveryMode")


@struct
class SetDiscoveryModeResponse:
    pass


@struct
class GetRemoteDiscoveryMode:
    __xml_name__ = "tds:GetRemoteDiscoveryMode"


@struct
class GetRemoteDiscoveryModeResponse:
    RemoteDiscoveryMode: onvif.DiscoveryMode = xf("")


@struct
class SetRemoteDiscoveryMode:
    __xml_name__ = "tds:SetRemoteDiscoveryMode"
    RemoteDiscoveryMode: onvif.DiscoveryMode = xf("tds:RemoteDiscoveryMode")


@struct
class SetRemoteDiscoveryModeResponse:
    pass


@struct
class GetDPAddresses:
    __xml_name__ = "tds:GetDPAddresses"


@struct
class GetDPAddressesResponse:
    DPAddress: list[onvif.NetworkHost] = xf("", factory=list)


@struct
class SetDPAddresses:
    __xml_name__ = "tds:SetDPAddresses"
    DPAddress: list[onvif.NetworkHost] = xf("tds:DPAddress", factory=list)


@struct
class SetDPAddressesResponse:
    pass


@struct
class GetEndpointReference:
    __xml_name__ = "tds:GetEndpointReference"


@struct
class GetEndpointReferenceResponse:
    GUID: str = xf("")


@struct
class GetRemoteUser:
    __xml_name__ = "tds:GetRemoteUser"


@struct
class GetRemoteUserResponse:
    RemoteUser: onvif.RemoteUser = xf("", factory=lambda: onvif.RemoteUser())


@struct
class SetRemoteUser:
    __xml_name__ = "tds:SetRemoteUser"
    RemoteUser: onvif.RemoteUser = xf("tds:RemoteUser", factory=lambda: onvif.RemoteUser())


@struct
class SetRemoteUserResponse:
    pass


@struct
class GetUsers:
    __xml_name__ = "tds:GetUsers"


@struct
class GetUsersResponse:
    User: list[onvif.User] = xf("", factory=list)


@struct
class CreateUsers:
    __xml_name__ = "tds:CreateUsers"
    User: list[onvif.User] = xf("tds:User,omitempty", factory=list)


@struct
class CreateUsersResponse:
    pass


@struct
class DeleteUsers:
    __xml_name__ = "tds:DeleteUsers"
    Username: list[xsd.String] = xf("tds:Username", factory=list)


@struct
class DeleteUsersResponse:
    pass


@struct
class SetUser:
    __xml_name__ = "tds:SetUser"
    User: onvif.User = xf("tds:User", factory=lambda: onvif.User())


@struct
class SetUserResponse:
    pass


@struct
class GetWsdlUrl:
    __xml_name__ = "tds:GetWsdlUrl"


@struct
class GetWsdlUrlResponse:
    WsdlUrl: xsd.AnyURI = xf("")


@struct
class GetCapabilities:
    __xml_name__ = "tds:GetCapabilities"
    Category: onvif.CapabilityCategory = xf("tds:Category")


@struct
class GetCapabilitiesResponse:
    Capabilities: onvif.Capabilities = xf("", factory=lambda: onvif.Capabilities())


@struct
class GetHostname:
    __xml_name__ = "tds:GetHostname"


@struct
class GetHostnameResponse:
    HostnameInformation: onvif.HostnameInformation = xf("", factory=lambda: onvif.HostnameInformation())


@struct
class SetHostname:
    __xml_name__ = "tds:SetHostname"
    Name: xsd.Token = xf("tds:Name")


@struct
class SetHostnameResponse:
    pass


@struct
class SetHostnameFromDHCP:
    __xml_name__ = "tds:SetHostnameFromDHCP"
    FromDHCP: xsd.Boolean = xf("tds:FromDHCP", False)


@struct
class SetHostnameFromDHCPResponse:
    RebootNeeded: xsd.Boolean = xf("", False)


@struct
class GetDNS:
    __xml_name__ = "tds:GetDNS"


@struct
class GetDNSResponse:
    DNSInformation: onvif.DNSInformation = xf("", factory=lambda: onvif.DNSInformation())


@struct
class SetDNS:
    __xml_name__ = "tds:SetDNS"
    FromDHCP: xsd.Boolean = xf("tds:FromDHCP", False)
    SearchDomain: xsd.Token = xf("tds:SearchDomain")
    DNSManual: onvif.IPAddress = xf("tds:DNSManual", factory=lambda: onvif.IPAddress())


@struct
class SetDNSResponse:
    pass


@struct
class GetNTP:
    __xml_name__ = "tds:GetNTP"


@struct
class GetNTPResponse:
    NTPInformation: onvif.NTPInformation = xf("", factory=lambda: onvif.NTPInformation())


@struct
class SetNTP:
    __xml_name__ = "tds:SetNTP"
    FromDHCP: xsd.Boolean = xf("tds:FromDHCP", False)
    NTPManual: onvif.NetworkHost = xf("tds:NTPManual", factory=lambda: onvif.NetworkHost())


@struct
class SetNTPResponse:
    pass


@struct
class GetDynamicDNS:
    __xml_name__ = "tds:GetDynamicDNS"


@struct
class GetDynamicDNSResponse:
    DynamicDNSInformation: onvif.DynamicDNSInformation = xf("", factory=lambda: onvif.DynamicDNSInformation())


@struct
class SetDynamicDNS:
    """SetDynamicDNS carries only the parts the caller means to set.

    docs/wsdl/devicemgmt.wsdl gives Name and TTL minOccurs="0", and both are string kinds whose
    zero value is "". Without omitempty an unset TTL went out as <tds:TTL></tds:TTL>, and the
    empty string is not in the lexical space of xs:duration, which requires P and at least one
    component -- so a validating device rejects the whole request over a field the caller never
    meant to send.
    """

    __xml_name__ = "tds:SetDynamicDNS"
    Type: onvif.DynamicDNSType = xf("tds:Type")
    Name: onvif.DNSName = xf("tds:Name,omitempty")
    TTL: xsd.Duration = xf("tds:TTL,omitempty")


@struct
class SetDynamicDNSResponse:
    pass


@struct
class GetNetworkInterfaces:
    __xml_name__ = "tds:GetNetworkInterfaces"


@struct
class GetNetworkInterfacesResponse:
    NetworkInterfaces: list[onvif.NetworkInterface] = xf("", factory=list)


@struct
class SetNetworkInterfaces:
    __xml_name__ = "tds:SetNetworkInterfaces"
    InterfaceToken: onvif.ReferenceToken = xf("tds:InterfaceToken")
    NetworkInterface: onvif.NetworkInterfaceSetConfiguration = xf("tds:NetworkInterface", factory=lambda: onvif.NetworkInterfaceSetConfiguration())


@struct
class SetNetworkInterfacesResponse:
    RebootNeeded: xsd.Boolean = xf("", False)


@struct
class GetNetworkProtocols:
    __xml_name__ = "tds:GetNetworkProtocols"


@struct
class GetNetworkProtocolsResponse:
    NetworkProtocols: list[onvif.NetworkProtocol] = xf("", factory=list)


@struct
class SetNetworkProtocols:
    __xml_name__ = "tds:SetNetworkProtocols"
    NetworkProtocols: list[onvif.NetworkProtocol] = xf("tds:NetworkProtocols", factory=list)


@struct
class SetNetworkProtocolsResponse:
    pass


@struct
class GetNetworkDefaultGateway:
    __xml_name__ = "tds:GetNetworkDefaultGateway"


@struct
class GetNetworkDefaultGatewayResponse:
    NetworkGateway: onvif.NetworkGateway = xf("", factory=lambda: onvif.NetworkGateway())


@struct
class SetNetworkDefaultGateway:
    __xml_name__ = "tds:SetNetworkDefaultGateway"
    IPv4Address: onvif.IPv4Address = xf("tds:IPv4Address")
    IPv6Address: onvif.IPv6Address = xf("tds:IPv6Address")


@struct
class SetNetworkDefaultGatewayResponse:
    pass


@struct
class GetZeroConfiguration:
    __xml_name__ = "tds:GetZeroConfiguration"


@struct
class GetZeroConfigurationResponse:
    ZeroConfiguration: onvif.NetworkZeroConfiguration = xf("", factory=lambda: onvif.NetworkZeroConfiguration())


@struct
class SetZeroConfiguration:
    __xml_name__ = "tds:SetZeroConfiguration"
    InterfaceToken: onvif.ReferenceToken = xf("tds:InterfaceToken")
    Enabled: xsd.Boolean = xf("tds:Enabled", False)


@struct
class SetZeroConfigurationResponse:
    pass


@struct
class GetIPAddressFilter:
    __xml_name__ = "tds:GetIPAddressFilter"


@struct
class GetIPAddressFilterResponse:
    IPAddressFilter: onvif.IPAddressFilter = xf("", factory=lambda: onvif.IPAddressFilter())


@struct
class SetIPAddressFilter:
    __xml_name__ = "tds:SetIPAddressFilter"
    IPAddressFilter: onvif.IPAddressFilter = xf("tds:IPAddressFilter", factory=lambda: onvif.IPAddressFilter())


@struct
class SetIPAddressFilterResponse:
    pass


@struct
class AddIPAddressFilter:
    """This operation adds an IP filter address to a device.
    If the device supports device access control based on
    IP filtering rules (denied or accepted ranges of IP addresses),
    the device shall support adding of IP filtering addresses through
    the AddIPAddressFilter command.
    """

    __xml_name__ = "tds:AddIPAddressFilter"
    IPAddressFilter: onvif.IPAddressFilter = xf("tds:IPAddressFilter", factory=lambda: onvif.IPAddressFilter())


@struct
class AddIPAddressFilterResponse:
    pass


@struct
class RemoveIPAddressFilter:
    __xml_name__ = "tds:RemoveIPAddressFilter"
    IPAddressFilter: onvif.IPAddressFilter = xf("http://www.onvif.org/ver10/device/wsdl IPAddressFilter", factory=lambda: onvif.IPAddressFilter())


@struct
class RemoveIPAddressFilterResponse:
    pass


@struct
class GetAccessPolicy:
    __xml_name__ = "tds:GetAccessPolicy"


@struct
class GetAccessPolicyResponse:
    PolicyFile: onvif.BinaryData = xf("", factory=lambda: onvif.BinaryData())


@struct
class SetAccessPolicy:
    __xml_name__ = "tds:SetAccessPolicy"
    PolicyFile: onvif.BinaryData = xf("tds:PolicyFile", factory=lambda: onvif.BinaryData())


@struct
class SetAccessPolicyResponse:
    pass


@struct
class CreateCertificate:
    __xml_name__ = "tds:CreateCertificate"
    CertificateID: xsd.Token = xf("tds:CertificateID,omitempty")
    Subject: str = xf("tds:Subject,omitempty")
    ValidNotBefore: xsd.DateTime = xf("tds:ValidNotBefore,omitempty")
    ValidNotAfter: xsd.DateTime = xf("tds:ValidNotAfter,omitempty")


@struct
class CreateCertificateResponse:
    NvtCertificate: onvif.Certificate = xf("", factory=lambda: onvif.Certificate())


@struct
class GetCertificates:
    __xml_name__ = "tds:GetCertificates"


@struct
class GetCertificatesResponse:
    NvtCertificate: list[onvif.Certificate] = xf("", factory=list)


@struct
class GetCertificatesStatus:
    __xml_name__ = "tds:GetCertificatesStatus"


@struct
class GetCertificatesStatusResponse:
    CertificateStatus: list[onvif.CertificateStatus] = xf("", factory=list)


@struct
class SetCertificatesStatus:
    __xml_name__ = "tds:SetCertificatesStatus"
    CertificateStatus: list[onvif.CertificateStatus] = xf("tds:CertificateStatus", factory=list)


@struct
class SetCertificatesStatusResponse:
    pass


@struct
class DeleteCertificates:
    __xml_name__ = "tds:DeleteCertificates"
    CertificateID: list[xsd.Token] = xf("tds:CertificateID", factory=list)


@struct
class DeleteCertificatesResponse:
    pass


@struct
class GetPkcs10Request:
    """The Attributes BinaryData carries its payload by reference, as "cid:<content-id>",
    which is an XOP/MTOM attachment reference: SOAP 1.2 Part 1 section 5.3 and the XOP
    recommendation. This client sends the value inline and does not build MIME parts, so
    a device that insists on the attachment form is not supported here.
    """

    __xml_name__ = "tds:GetPkcs10Request"
    CertificateID: xsd.Token = xf("tds:CertificateID")
    Subject: xsd.String = xf("tds:Subject")
    Attributes: onvif.BinaryData = xf("tds:Attributes", factory=lambda: onvif.BinaryData())


@struct
class GetPkcs10RequestResponse:
    Pkcs10Request: onvif.BinaryData = xf("", factory=lambda: onvif.BinaryData())


@struct
class LoadCertificates:
    __xml_name__ = "tds:LoadCertificates"
    NVTCertificate: list[onvif.Certificate] = xf("tds:NVTCertificate", factory=list)


@struct
class LoadCertificatesResponse:
    pass


@struct
class GetClientCertificateMode:
    __xml_name__ = "tds:GetClientCertificateMode"


@struct
class GetClientCertificateModeResponse:
    Enabled: xsd.Boolean = xf("", False)


@struct
class SetClientCertificateMode:
    __xml_name__ = "tds:SetClientCertificateMode"
    Enabled: xsd.Boolean = xf("tds:Enabled", False)


@struct
class SetClientCertificateModeResponse:
    pass


@struct
class GetRelayOutputs:
    __xml_name__ = "tds:GetRelayOutputs"


@struct
class GetRelayOutputsResponse:
    RelayOutputs: list[onvif.RelayOutput] = xf("", factory=list)


@struct
class SetRelayOutputSettings:
    __xml_name__ = "tds:SetRelayOutputSettings"
    RelayOutputToken: onvif.ReferenceToken = xf("tds:RelayOutputToken")
    Properties: onvif.RelayOutputSettings = xf("tds:Properties", factory=lambda: onvif.RelayOutputSettings())


@struct
class SetRelayOutputSettingsResponse:
    pass


@struct
class SetRelayOutputState:
    __xml_name__ = "tds:SetRelayOutputState"
    RelayOutputToken: onvif.ReferenceToken = xf("tds:RelayOutputToken")
    LogicalState: onvif.RelayLogicalState = xf("tds:LogicalState")


@struct
class SetRelayOutputStateResponse:
    pass


@struct
class SendAuxiliaryCommand:
    __xml_name__ = "tds:SendAuxiliaryCommand"
    AuxiliaryCommand: onvif.AuxiliaryData = xf("tds:AuxiliaryCommand")


@struct
class SendAuxiliaryCommandResponse:
    AuxiliaryCommandResponse: onvif.AuxiliaryData = xf("")


@struct
class GetCACertificates:
    __xml_name__ = "tds:GetCACertificates"


@struct
class GetCACertificatesResponse:
    CACertificate: list[onvif.Certificate] = xf("", factory=list)


@struct
class LoadCertificateWithPrivateKey:
    __xml_name__ = "tds:LoadCertificateWithPrivateKey"
    CertificateWithPrivateKey: list[onvif.CertificateWithPrivateKey] = xf("tds:CertificateWithPrivateKey", factory=list)


@struct
class LoadCertificateWithPrivateKeyResponse:
    pass


@struct
class GetCertificateInformation:
    __xml_name__ = "tds:GetCertificateInformation"
    CertificateID: xsd.Token = xf("tds:CertificateID")


@struct
class GetCertificateInformationResponse:
    CertificateInformation: onvif.CertificateInformation = xf("", factory=lambda: onvif.CertificateInformation())


@struct
class LoadCACertificates:
    __xml_name__ = "tds:LoadCACertificates"
    CACertificate: onvif.Certificate = xf("tds:CACertificate", factory=lambda: onvif.Certificate())


@struct
class LoadCACertificatesResponse:
    pass


@struct
class CreateDot1XConfiguration:
    __xml_name__ = "tds:CreateDot1XConfiguration"
    Dot1XConfiguration: onvif.Dot1XConfiguration = xf("tds:Dot1XConfiguration", factory=lambda: onvif.Dot1XConfiguration())


@struct
class CreateDot1XConfigurationResponse:
    pass


@struct
class SetDot1XConfiguration:
    __xml_name__ = "tds:SetDot1XConfiguration"
    Dot1XConfiguration: onvif.Dot1XConfiguration = xf("tds:Dot1XConfiguration", factory=lambda: onvif.Dot1XConfiguration())


@struct
class SetDot1XConfigurationResponse:
    pass


@struct
class GetDot1XConfiguration:
    __xml_name__ = "tds:GetDot1XConfiguration"
    Dot1XConfigurationToken: onvif.ReferenceToken = xf("tds:Dot1XConfigurationToken")


@struct
class GetDot1XConfigurationResponse:
    Dot1XConfiguration: onvif.Dot1XConfiguration = xf("", factory=lambda: onvif.Dot1XConfiguration())


@struct
class GetDot1XConfigurations:
    __xml_name__ = "tds:GetDot1XConfigurations"


@struct
class GetDot1XConfigurationsResponse:
    Dot1XConfiguration: list[onvif.Dot1XConfiguration] = xf("", factory=list)


@struct
class DeleteDot1XConfiguration:
    __xml_name__ = "tds:DeleteDot1XConfiguration"
    Dot1XConfigurationToken: onvif.ReferenceToken = xf("tds:Dot1XConfigurationToken")


@struct
class DeleteDot1XConfigurationResponse:
    pass


@struct
class GetDot11Capabilities:
    __xml_name__ = "tds:GetDot11Capabilities"


@struct
class GetDot11CapabilitiesResponse:
    Capabilities: onvif.Dot11Capabilities = xf("", factory=lambda: onvif.Dot11Capabilities())


@struct
class GetDot11Status:
    __xml_name__ = "tds:GetDot11Status"
    InterfaceToken: onvif.ReferenceToken = xf("tds:InterfaceToken")


@struct
class GetDot11StatusResponse:
    Status: onvif.Dot11Status = xf("", factory=lambda: onvif.Dot11Status())


@struct
class ScanAvailableDot11Networks:
    __xml_name__ = "tds:ScanAvailableDot11Networks"
    InterfaceToken: onvif.ReferenceToken = xf("tds:InterfaceToken")


@struct
class ScanAvailableDot11NetworksResponse:
    Networks: onvif.Dot11AvailableNetworks = xf("", factory=lambda: onvif.Dot11AvailableNetworks())


@struct
class GetSystemUris:
    __xml_name__ = "tds:GetSystemUris"


@struct
class GetSystemUrisResponse:
    SystemLogUris: onvif.SystemLogUriList = xf("", factory=lambda: onvif.SystemLogUriList())
    SupportInfoUri: xsd.AnyURI = xf("")
    SystemBackupUri: xsd.AnyURI = xf("")
    Extension: xsd.AnyType = xf("")


@struct
class StartFirmwareUpgrade:
    __xml_name__ = "tds:StartFirmwareUpgrade"


@struct
class StartFirmwareUpgradeResponse:
    UploadUri: xsd.AnyURI = xf("")
    UploadDelay: xsd.Duration = xf("")
    ExpectedDownTime: xsd.Duration = xf("")


@struct
class StartSystemRestore:
    __xml_name__ = "tds:StartSystemRestore"


@struct
class StartSystemRestoreResponse:
    UploadUri: xsd.AnyURI = xf("")
    ExpectedDownTime: xsd.Duration = xf("")


@struct
class GetStorageConfigurations:
    __xml_name__ = "tds:GetStorageConfigurations"


@struct
class GetStorageConfigurationsResponse:
    StorageConfigurations: list[StorageConfiguration] = xf("", factory=list)


@struct
class CreateStorageConfiguration:
    __xml_name__ = "tds:CreateStorageConfiguration"
    StorageConfiguration: StorageConfigurationData = xf("", factory=lambda: StorageConfigurationData())


@struct
class CreateStorageConfigurationResponse:
    Token: onvif.ReferenceToken = xf("")


@struct
class GetStorageConfiguration:
    __xml_name__ = "tds:GetStorageConfiguration"
    Token: onvif.ReferenceToken = xf("tds:Token")


@struct
class GetStorageConfigurationResponse:
    StorageConfiguration: StorageConfiguration = xf("", factory=lambda: StorageConfiguration())


@struct
class SetStorageConfiguration:
    __xml_name__ = "tds:SetStorageConfiguration"
    StorageConfiguration: StorageConfiguration = xf("tds:StorageConfiguration", factory=lambda: StorageConfiguration())


@struct
class SetStorageConfigurationResponse:
    pass


@struct
class DeleteStorageConfiguration:
    __xml_name__ = "tds:DeleteStorageConfiguration"
    Token: onvif.ReferenceToken = xf("tds:Token")


@struct
class DeleteStorageConfigurationResponse:
    pass


@struct
class GetGeoLocation:
    __xml_name__ = "tds:GetGeoLocation"


@struct
class GetGeoLocationResponse:
    Location: onvif.LocationEntity = xf("", factory=lambda: onvif.LocationEntity())


@struct
class SetGeoLocation:
    """TODO: one or more Location"""

    __xml_name__ = "tds:SetGeoLocation"
    Location: onvif.LocationEntity = xf("tds:Location", factory=lambda: onvif.LocationEntity())


@struct
class SetGeoLocationResponse:
    pass


@struct
class DeleteGeoLocation:
    __xml_name__ = "tds:DeleteGeoLocation"
    Location: onvif.LocationEntity = xf("tds:Location", factory=lambda: onvif.LocationEntity())


@struct
class DeleteGeoLocationResponse:
    pass
