# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import dataclasses
from typing import Optional

from .. import device
from ..context import Context
from ..xsd import onvif
from ._fanout import WaitGroup
from .redact import redact_uris
from .rpcfailure import rpc_failure


@dataclasses.dataclass
class DeviceDescriptor:
    Capabilities: Optional[onvif.Capabilities] = None
    ServiceCapabilities: Optional[device.DeviceServiceCapabilities] = None
    Information: Optional[device.GetDeviceInformationResponse] = None
    Service: list[device.Service] = dataclasses.field(default_factory=list)
    SystemDateAndTime: Optional[onvif.SystemDateTime] = None
    Scopes: list[onvif.Scope] = dataclasses.field(default_factory=list)
    EndpointReference: str = ""
    WsdlUrl: str = ""


@dataclasses.dataclass
class DeviceSystem:
    SystemLog: Optional[str] = None
    AccessLog: Optional[str] = None
    SupportInformation: str = ""
    DiscoveryMode: str = ""
    RemoteDiscoveryMode: str = ""
    Location: Optional[onvif.LocationEntity] = None
    Hostname: Optional[onvif.HostnameInformation] = None
    SystemUris: Optional[device.GetSystemUrisResponse] = None
    StorageConfigurations: list[device.StorageConfiguration] = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class CertificateX:
    Certificate: onvif.Certificate = dataclasses.field(default_factory=onvif.Certificate)
    Pkcs10Response: onvif.BinaryData = dataclasses.field(default_factory=onvif.BinaryData)
    Information: onvif.CertificateInformation = dataclasses.field(default_factory=onvif.CertificateInformation)


@dataclasses.dataclass
class DeviceSecurity:
    RemoteUser: Optional[onvif.RemoteUser] = None
    Users: list[onvif.User] = dataclasses.field(default_factory=list)
    AccessPolicy: Optional[onvif.BinaryData] = None
    # Optional, unlike a plain bool, because every other field here can say "absent": a
    # faulted GetClientCertificateMode dumped as false read as the camera confirming that
    # client certificates are off rather than never having been asked.
    ClientCertificateMode: Optional[bool] = None
    NvtCertificate: list[CertificateX] = dataclasses.field(default_factory=list)
    CACertificate: list[CertificateX] = dataclasses.field(default_factory=list)
    CertificateStatus: list[onvif.CertificateStatus] = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class NetworkInterfaceX:
    """One network interface as the device reports it.

    It held two more fields, Dot1XConfiguration and Status, and nothing ever assigned
    either; a dump then showed a populated-looking but empty 802.1X identity and wireless
    status for every NIC, when neither question was ever asked.
    """

    NetworkInterface: onvif.NetworkInterface = dataclasses.field(default_factory=onvif.NetworkInterface)


@dataclasses.dataclass
class DeviceNetwork:
    DPAddress: list[onvif.NetworkHost] = dataclasses.field(default_factory=list)
    NetworkProtocols: list[onvif.NetworkProtocol] = dataclasses.field(default_factory=list)
    RelayOutputs: list[onvif.RelayOutput] = dataclasses.field(default_factory=list)
    NICs: dict[onvif.ReferenceToken, Optional[NetworkInterfaceX]] = dataclasses.field(default_factory=dict)
    Dot1XConfiguration: dict[onvif.ReferenceToken, Optional[onvif.Dot1XConfiguration]] = \
        dataclasses.field(default_factory=dict)
    NTP: Optional[onvif.NTPInformation] = None
    DNS: Optional[onvif.DNSInformation] = None
    DynDNS: Optional[onvif.DynamicDNSInformation] = None
    NetworkGateway: Optional[onvif.NetworkGateway] = None
    ZeroConfiguration: Optional[onvif.NetworkZeroConfiguration] = None
    IPAddressFilter: Optional[onvif.IPAddressFilter] = None


class FetchDeviceMixin:
    """The Fetch* methods of the core Device service, mixed into ProfileS."""

    _client: "object"

    def fetch_device_descriptor(self, ctx: Context) -> DeviceDescriptor:
        out = DeviceDescriptor()
        c = self._client
        wg = WaitGroup()

        def capabilities() -> None:
            try:
                capa = device.call_GetCapabilities(ctx, c, device.GetCapabilities(Category="All"))
            except Exception as err:
                rpc_failure(c, err, "GetCapabilities").msg("device")
                return
            # The device's own reply, handed back whole and dumped whole: its XAddr fields
            # never pass through add_endpoint, so the account is stripped here too.
            redact_uris(capa.Capabilities)
            out.Capabilities = capa.Capabilities

        def service_capabilities() -> None:
            try:
                out.ServiceCapabilities = device.call_GetServiceCapabilities(
                    ctx, c, device.GetServiceCapabilities()).Capabilities
            except Exception as err:
                rpc_failure(c, err, "GetServiceCapabilities").msg("device")

        def information() -> None:
            try:
                out.Information = device.call_GetDeviceInformation(ctx, c, device.GetDeviceInformation())
            except Exception as err:
                rpc_failure(c, err, "GetDeviceInformation").msg("device")

        def services() -> None:
            try:
                out.Service = device.call_GetServices(ctx, c, device.GetServices()).Service
            except Exception as err:
                rpc_failure(c, err, "GetServices").msg("device")

        def date_and_time() -> None:
            try:
                out.SystemDateAndTime = device.call_GetSystemDateAndTime(
                    ctx, c, device.GetSystemDateAndTime()).SystemDateAndTime
            except Exception as err:
                rpc_failure(c, err, "GetSystemDateAndTime").msg("device")

        def scopes() -> None:
            try:
                out.Scopes = device.call_GetScopes(ctx, c, device.GetScopes()).Scopes
            except Exception as err:
                rpc_failure(c, err, "GetScopes").msg("device")

        def wsdl_url() -> None:
            try:
                out.WsdlUrl = str(device.call_GetWsdlUrl(ctx, c, device.GetWsdlUrl()).WsdlUrl)
            except Exception as err:
                rpc_failure(c, err, "GetWsdlUrl").msg("device")

        def endpoint_reference() -> None:
            try:
                out.EndpointReference = device.call_GetEndpointReference(
                    ctx, c, device.GetEndpointReference()).GUID
            except Exception as err:
                rpc_failure(c, err, "GetEndpointReference").msg("device")

        for f in (capabilities, service_capabilities, information, services, date_and_time,
                  scopes, wsdl_url, endpoint_reference):
            wg.go(f)
        wg.wait()
        return out

    def fetch_device_system(self, ctx: Context) -> DeviceSystem:
        out = DeviceSystem()
        c = self._client
        wg = WaitGroup()

        def location() -> None:
            try:
                out.Location = device.call_GetGeoLocation(ctx, c, device.GetGeoLocation()).Location
            except Exception as err:
                rpc_failure(c, err, "GetGeoLocation").msg("device")

        def system_log() -> None:
            try:
                out.SystemLog = device.call_GetSystemLog(
                    ctx, c, device.GetSystemLog(LogType="System")).SystemLog.String
            except Exception as err:
                rpc_failure(c, err, "GetSystemLog").str("type", "system").msg("device")

        def access_log() -> None:
            try:
                out.AccessLog = device.call_GetSystemLog(
                    ctx, c, device.GetSystemLog(LogType="Access")).SystemLog.String
            except Exception as err:
                rpc_failure(c, err, "GetSystemLog").str("type", "access").msg("device")

        def discovery_mode() -> None:
            try:
                out.DiscoveryMode = str(device.call_GetDiscoveryMode(
                    ctx, c, device.GetDiscoveryMode()).DiscoveryMode)
            except Exception as err:
                rpc_failure(c, err, "GetDiscoveryMode").msg("device")

        def remote_discovery_mode() -> None:
            try:
                out.RemoteDiscoveryMode = str(device.call_GetRemoteDiscoveryMode(
                    ctx, c, device.GetRemoteDiscoveryMode()).RemoteDiscoveryMode)
            except Exception as err:
                rpc_failure(c, err, "GetRemoteDiscoveryMode").msg("device")

        def hostname() -> None:
            try:
                out.Hostname = device.call_GetHostname(ctx, c, device.GetHostname()).HostnameInformation
            except Exception as err:
                rpc_failure(c, err, "GetHostname").msg("device")

        def system_uris() -> None:
            try:
                out.SystemUris = device.call_GetSystemUris(ctx, c, device.GetSystemUris())
            except Exception as err:
                rpc_failure(c, err, "GetSystemUris").msg("device")

        def support_information() -> None:
            try:
                out.SupportInformation = device.call_GetSystemSupportInformation(
                    ctx, c, device.GetSystemSupportInformation()).SupportInformation.String
            except Exception as err:
                rpc_failure(c, err, "GetSystemSupportInformation").msg("device")

        def storage() -> None:
            try:
                out.StorageConfigurations = device.call_GetStorageConfigurations(
                    ctx, c, device.GetStorageConfigurations()).StorageConfigurations
            except Exception as err:
                rpc_failure(c, err, "GetStorageConfigurations").msg("device")

        for f in (location, system_log, access_log, discovery_mode, remote_discovery_mode,
                  hostname, system_uris, support_information, storage):
            wg.go(f)
        wg.wait()
        return out

    def fetch_device_security(self, ctx: Context) -> DeviceSecurity:
        out = DeviceSecurity()
        c = self._client
        wg = WaitGroup()

        def remote_user() -> None:
            try:
                out.RemoteUser = device.call_GetRemoteUser(ctx, c, device.GetRemoteUser()).RemoteUser
            except Exception as err:
                rpc_failure(c, err, "GetRemoteUser").msg("device")

        def users() -> None:
            try:
                out.Users = device.call_GetUsers(ctx, c, device.GetUsers()).User
            except Exception as err:
                rpc_failure(c, err, "GetUsers").msg("device")

        def access_policy() -> None:
            try:
                out.AccessPolicy = device.call_GetAccessPolicy(ctx, c, device.GetAccessPolicy()).PolicyFile
            except Exception as err:
                rpc_failure(c, err, "GetAccessPolicy").msg("device")

        def certificates() -> None:
            try:
                certs = device.call_GetCertificates(ctx, c, device.GetCertificates())
            except Exception as err:
                rpc_failure(c, err, "GetCertificates").msg("device")
                return
            for cert in certs.NvtCertificate:
                latest = CertificateX(Certificate=cert)
                self._load_certificate(ctx, latest)
                out.NvtCertificate.append(latest)

        def certificates_status() -> None:
            try:
                out.CertificateStatus = device.call_GetCertificatesStatus(
                    ctx, c, device.GetCertificatesStatus()).CertificateStatus
            except Exception as err:
                rpc_failure(c, err, "GetCertificatesStatus").msg("device")

        def client_certificate_mode() -> None:
            try:
                out.ClientCertificateMode = bool(device.call_GetClientCertificateMode(
                    ctx, c, device.GetClientCertificateMode()).Enabled)
            except Exception as err:
                rpc_failure(c, err, "GetClientCertificateMode").msg("device")

        def ca_certificates() -> None:
            try:
                cs = device.call_GetCACertificates(ctx, c, device.GetCACertificates())
            except Exception as err:
                rpc_failure(c, err, "GetCACertificates").msg("device")
                return
            for cert in cs.CACertificate:
                latest = CertificateX(Certificate=cert)
                self._load_certificate(ctx, latest)
                out.CACertificate.append(latest)

        for f in (remote_user, users, access_policy, certificates, certificates_status,
                  client_certificate_mode, ca_certificates):
            wg.go(f)
        wg.wait()
        return out

    def fetch_device_network(self, ctx: Context) -> DeviceNetwork:
        out = DeviceNetwork()
        c = self._client
        wg = WaitGroup()

        def dp_addresses() -> None:
            try:
                out.DPAddress = device.call_GetDPAddresses(ctx, c, device.GetDPAddresses()).DPAddress
            except Exception as err:
                rpc_failure(c, err, "GetDPAddresses").msg("device")

        def dns() -> None:
            try:
                out.DNS = device.call_GetDNS(ctx, c, device.GetDNS()).DNSInformation
            except Exception as err:
                rpc_failure(c, err, "GetDNS").msg("device")

        def dyn_dns() -> None:
            try:
                out.DynDNS = device.call_GetDynamicDNS(ctx, c, device.GetDynamicDNS()).DynamicDNSInformation
            except Exception as err:
                rpc_failure(c, err, "GetDynamicDNS").msg("device")

        def ntp() -> None:
            try:
                out.NTP = device.call_GetNTP(ctx, c, device.GetNTP()).NTPInformation
            except Exception as err:
                rpc_failure(c, err, "GetNTP").msg("device")

        def nics() -> None:
            try:
                got = device.call_GetNetworkInterfaces(ctx, c, device.GetNetworkInterfaces())
            except Exception as err:
                rpc_failure(c, err, "GetNetworkInterfaces").msg("device")
                return
            for nic in got.NetworkInterfaces:
                out.NICs[nic.Token] = NetworkInterfaceX(NetworkInterface=nic)

        def protocols() -> None:
            try:
                out.NetworkProtocols = device.call_GetNetworkProtocols(
                    ctx, c, device.GetNetworkProtocols()).NetworkProtocols
            except Exception as err:
                rpc_failure(c, err, "GetNetworkProtocols").msg("device")

        def gateway() -> None:
            try:
                out.NetworkGateway = device.call_GetNetworkDefaultGateway(
                    ctx, c, device.GetNetworkDefaultGateway()).NetworkGateway
            except Exception as err:
                rpc_failure(c, err, "GetNetworkDefaultGateway").msg("device")

        def zero_configuration() -> None:
            try:
                out.ZeroConfiguration = device.call_GetZeroConfiguration(
                    ctx, c, device.GetZeroConfiguration()).ZeroConfiguration
            except Exception as err:
                rpc_failure(c, err, "GetZeroConfiguration").msg("device")

        def ip_address_filter() -> None:
            try:
                out.IPAddressFilter = device.call_GetIPAddressFilter(
                    ctx, c, device.GetIPAddressFilter()).IPAddressFilter
            except Exception as err:
                rpc_failure(c, err, "GetIPAddressFilter").msg("device")

        def relay_outputs() -> None:
            try:
                out.RelayOutputs = device.call_GetRelayOutputs(ctx, c, device.GetRelayOutputs()).RelayOutputs
            except Exception as err:
                rpc_failure(c, err, "GetRelayOutputs").msg("device")

        def dot1x() -> None:
            try:
                x = device.call_GetDot1XConfigurations(ctx, c, device.GetDot1XConfigurations())
            except Exception as err:
                rpc_failure(c, err, "GetDot1XConfigurations").msg("device")
                return
            for cfg in x.Dot1XConfiguration:
                out.Dot1XConfiguration[cfg.Dot1XConfigurationToken] = cfg

        for f in (dp_addresses, dns, dyn_dns, ntp, nics, protocols, gateway,
                  zero_configuration, ip_address_filter, relay_outputs, dot1x):
            wg.go(f)
        # TODO(jfsmig): ScanAvailableDot11Networks, and GetDot11Status per interface.
        wg.wait()
        return out

    def _load_certificate(self, ctx: Context, out: CertificateX) -> None:
        c = self._client
        try:
            out.Pkcs10Response = device.call_GetPkcs10Request(
                ctx, c, device.GetPkcs10Request(CertificateID=out.Certificate.CertificateID)).Pkcs10Request
        except Exception as err:
            rpc_failure(c, err, "GetPkcs10Request").msg("device")
        try:
            out.Information = device.call_GetCertificateInformation(
                ctx, c, device.GetCertificateInformation(
                    CertificateID=out.Certificate.CertificateID)).CertificateInformation
        except Exception as err:
            rpc_failure(c, err, "GetCertificateInformation").msg("device")
