# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

# Code generated from profiles/S.profile : DO NOT EDIT.

from __future__ import annotations

from typing import Optional

from .. import device, event, media, ptz
from ..context import Context
from ..networking import Client
from .profile_ext import ProfileSExt


class ProfileS(ProfileSExt):
    """The operations that the ONVIF Profile S specification lists for a
    client, over one connection to one appliance.

    It is not a conformance statement. This library is not certified, the ONVIF
    conformance test tool is not run against it, and an appliance advertising the
    required services may still reject any of these operations. Membership is
    curated by hand from the specification, one cited section per line, in
    profiles/S.profile.

    Not to be confused with an ONVIF *media* profile, which is a per-stream
    configuration on the appliance and is reached through the media service.
    """

    def __init__(self, client: Client):
        self._client = client

    def has_event(self) -> bool:
        """Whether the appliance advertises the event service, which Profile
        S treats as conditional."""
        _, ok = self._client.has_endpoint("event")
        return ok

    def has_ptz(self) -> bool:
        """Whether the appliance advertises the ptz service, which Profile
        S treats as conditional."""
        _, ok = self._client.has_endpoint("ptz")
        return ok

    def AbsoluteMove(self, ctx: Context, request: ptz.AbsoluteMove) -> ptz.AbsoluteMoveResponse:
        """Perform the ONVIF ptz operation AbsoluteMove.

        Profile S 8.4 PTZ – Absolute Positioning, mandatory for clients.
        """
        return ptz.call_AbsoluteMove(ctx, self._client, request)

    def AddAudioEncoderConfiguration(self, ctx: Context, request: media.AddAudioEncoderConfiguration) -> media.AddAudioEncoderConfigurationResponse:
        """Perform the ONVIF media operation AddAudioEncoderConfiguration.

        Profile S 8.9 Audio Streaming, mandatory for clients.
        """
        return media.call_AddAudioEncoderConfiguration(ctx, self._client, request)

    def AddAudioSourceConfiguration(self, ctx: Context, request: media.AddAudioSourceConfiguration) -> media.AddAudioSourceConfigurationResponse:
        """Perform the ONVIF media operation AddAudioSourceConfiguration.

        Profile S 8.9 Audio Streaming, mandatory for clients.
        """
        return media.call_AddAudioSourceConfiguration(ctx, self._client, request)

    def AddIPAddressFilter(self, ctx: Context, request: device.AddIPAddressFilter) -> device.AddIPAddressFilterResponse:
        """Perform the ONVIF device operation AddIPAddressFilter.

        Profile S 8.17 IP Address Filtering, mandatory for clients.
        """
        return device.call_AddIPAddressFilter(ctx, self._client, request)

    def AddMetadataConfiguration(self, ctx: Context, request: media.AddMetadataConfiguration) -> media.AddMetadataConfigurationResponse:
        """Perform the ONVIF media operation AddMetadataConfiguration.

        Profile S 7.13 Metadata Configuration, optional.
        """
        return media.call_AddMetadataConfiguration(ctx, self._client, request)

    def AddPTZConfiguration(self, ctx: Context, request: media.AddPTZConfiguration) -> media.AddPTZConfigurationResponse:
        """Perform the ONVIF media operation AddPTZConfiguration.

        Profile S 8.3 PTZ, mandatory for clients.
        """
        return media.call_AddPTZConfiguration(ctx, self._client, request)

    def AddScopes(self, ctx: Context, request: device.AddScopes) -> device.AddScopesResponse:
        """Perform the ONVIF device operation AddScopes.

        Profile S 7.3 Discovery, optional.
        """
        return device.call_AddScopes(ctx, self._client, request)

    def AddVideoEncoderConfiguration(self, ctx: Context, request: media.AddVideoEncoderConfiguration) -> media.AddVideoEncoderConfigurationResponse:
        """Perform the ONVIF media operation AddVideoEncoderConfiguration.

        Profile S 7.10 Video Encoder Configuration, optional.
        """
        return media.call_AddVideoEncoderConfiguration(ctx, self._client, request)

    def AddVideoSourceConfiguration(self, ctx: Context, request: media.AddVideoSourceConfiguration) -> media.AddVideoSourceConfigurationResponse:
        """Perform the ONVIF media operation AddVideoSourceConfiguration.

        Profile S 7.12 Video Source Configuration, mandatory for clients.
        """
        return media.call_AddVideoSourceConfiguration(ctx, self._client, request)

    def ContinuousMove(self, ctx: Context, request: ptz.ContinuousMove) -> ptz.ContinuousMoveResponse:
        """Perform the ONVIF ptz operation ContinuousMove.

        Profile S 8.3 PTZ, mandatory for clients.
        """
        return ptz.call_ContinuousMove(ctx, self._client, request)

    def CreateProfile(self, ctx: Context, request: media.CreateProfile) -> media.CreateProfileResponse:
        """Perform the ONVIF media operation CreateProfile.

        Profile S 7.11 Media Profile Configuration, mandatory for clients.
        """
        return media.call_CreateProfile(ctx, self._client, request)

    def CreatePullPointSubscription(self, ctx: Context, request: event.CreatePullPointSubscription) -> event.CreatePullPointSubscriptionResponse:
        """Perform the ONVIF event operation CreatePullPointSubscription.

        Profile S 7.7 Event Handling, mandatory for clients, subject to the footnote of that section.
        """
        return event.call_CreatePullPointSubscription(ctx, self._client, request)

    def CreateUsers(self, ctx: Context, request: device.CreateUsers) -> device.CreateUsersResponse:
        """Perform the ONVIF device operation CreateUsers.

        Profile S 7.6 User Handling, mandatory for clients.
        """
        return device.call_CreateUsers(ctx, self._client, request)

    def DeleteProfile(self, ctx: Context, request: media.DeleteProfile) -> media.DeleteProfileResponse:
        """Perform the ONVIF media operation DeleteProfile.

        Profile S 7.11 Media Profile Configuration, optional.
        """
        return media.call_DeleteProfile(ctx, self._client, request)

    def DeleteUsers(self, ctx: Context, request: device.DeleteUsers) -> device.DeleteUsersResponse:
        """Perform the ONVIF device operation DeleteUsers.

        Profile S 7.6 User Handling, mandatory for clients.
        """
        return device.call_DeleteUsers(ctx, self._client, request)

    def GetAudioEncoderConfiguration(self, ctx: Context, request: media.GetAudioEncoderConfiguration) -> media.GetAudioEncoderConfigurationResponse:
        """Perform the ONVIF media operation GetAudioEncoderConfiguration.

        Profile S 8.9 Audio Streaming, optional.
        """
        return media.call_GetAudioEncoderConfiguration(ctx, self._client, request)

    def GetAudioEncoderConfigurationOptions(self, ctx: Context, request: media.GetAudioEncoderConfigurationOptions) -> media.GetAudioEncoderConfigurationOptionsResponse:
        """Perform the ONVIF media operation GetAudioEncoderConfigurationOptions.

        Profile S 8.9 Audio Streaming, optional.
        """
        return media.call_GetAudioEncoderConfigurationOptions(ctx, self._client, request)

    def GetAudioEncoderConfigurations(self, ctx: Context, request: media.GetAudioEncoderConfigurations) -> media.GetAudioEncoderConfigurationsResponse:
        """Perform the ONVIF media operation GetAudioEncoderConfigurations.

        Profile S 8.9 Audio Streaming, optional.
        """
        return media.call_GetAudioEncoderConfigurations(ctx, self._client, request)

    def GetAudioSourceConfiguration(self, ctx: Context, request: media.GetAudioSourceConfiguration) -> media.GetAudioSourceConfigurationResponse:
        """Perform the ONVIF media operation GetAudioSourceConfiguration.

        Profile S 8.9 Audio Streaming, optional.
        """
        return media.call_GetAudioSourceConfiguration(ctx, self._client, request)

    def GetAudioSourceConfigurationOptions(self, ctx: Context, request: media.GetAudioSourceConfigurationOptions) -> media.GetAudioSourceConfigurationOptionsResponse:
        """Perform the ONVIF media operation GetAudioSourceConfigurationOptions.

        Profile S 8.9 Audio Streaming, optional.
        """
        return media.call_GetAudioSourceConfigurationOptions(ctx, self._client, request)

    def GetAudioSourceConfigurations(self, ctx: Context, request: media.GetAudioSourceConfigurations) -> media.GetAudioSourceConfigurationsResponse:
        """Perform the ONVIF media operation GetAudioSourceConfigurations.

        Profile S 8.9 Audio Streaming, optional.
        """
        return media.call_GetAudioSourceConfigurations(ctx, self._client, request)

    def GetAudioSources(self, ctx: Context, request: media.GetAudioSources) -> media.GetAudioSourcesResponse:
        """Perform the ONVIF media operation GetAudioSources.

        Profile S 8.9 Audio Streaming, optional.
        """
        return media.call_GetAudioSources(ctx, self._client, request)

    def GetCapabilities(self, ctx: Context, request: device.GetCapabilities) -> device.GetCapabilitiesResponse:
        """Perform the ONVIF device operation GetCapabilities.

        Profile S 7.2 Capabilities, mandatory for clients.
        """
        return device.call_GetCapabilities(ctx, self._client, request)

    def GetCompatibleAudioEncoderConfigurations(self, ctx: Context, request: media.GetCompatibleAudioEncoderConfigurations) -> media.GetCompatibleAudioEncoderConfigurationsResponse:
        """Perform the ONVIF media operation GetCompatibleAudioEncoderConfigurations.

        Profile S 8.9 Audio Streaming, mandatory for clients.
        """
        return media.call_GetCompatibleAudioEncoderConfigurations(ctx, self._client, request)

    def GetCompatibleAudioSourceConfigurations(self, ctx: Context, request: media.GetCompatibleAudioSourceConfigurations) -> media.GetCompatibleAudioSourceConfigurationsResponse:
        """Perform the ONVIF media operation GetCompatibleAudioSourceConfigurations.

        Profile S 8.9 Audio Streaming, mandatory for clients.
        """
        return media.call_GetCompatibleAudioSourceConfigurations(ctx, self._client, request)

    def GetCompatibleMetadataConfigurations(self, ctx: Context, request: media.GetCompatibleMetadataConfigurations) -> media.GetCompatibleMetadataConfigurationsResponse:
        """Perform the ONVIF media operation GetCompatibleMetadataConfigurations.

        Profile S 7.13 Metadata Configuration, optional.
        """
        return media.call_GetCompatibleMetadataConfigurations(ctx, self._client, request)

    def GetCompatibleVideoEncoderConfigurations(self, ctx: Context, request: media.GetCompatibleVideoEncoderConfigurations) -> media.GetCompatibleVideoEncoderConfigurationsResponse:
        """Perform the ONVIF media operation GetCompatibleVideoEncoderConfigurations.

        Profile S 7.10 Video Encoder Configuration, optional.
        """
        return media.call_GetCompatibleVideoEncoderConfigurations(ctx, self._client, request)

    def GetCompatibleVideoSourceConfigurations(self, ctx: Context, request: media.GetCompatibleVideoSourceConfigurations) -> media.GetCompatibleVideoSourceConfigurationsResponse:
        """Perform the ONVIF media operation GetCompatibleVideoSourceConfigurations.

        Profile S 7.12 Video Source Configuration, mandatory for clients.
        """
        return media.call_GetCompatibleVideoSourceConfigurations(ctx, self._client, request)

    def GetConfiguration(self, ctx: Context, request: ptz.GetConfiguration) -> ptz.GetConfigurationResponse:
        """Perform the ONVIF ptz operation GetConfiguration.

        Profile S 8.3 PTZ, optional.
        """
        return ptz.call_GetConfiguration(ctx, self._client, request)

    def GetConfigurationOptions(self, ctx: Context, request: ptz.GetConfigurationOptions) -> ptz.GetConfigurationOptionsResponse:
        """Perform the ONVIF ptz operation GetConfigurationOptions.

        Profile S 8.3 PTZ, optional.
        """
        return ptz.call_GetConfigurationOptions(ctx, self._client, request)

    def GetConfigurations(self, ctx: Context, request: ptz.GetConfigurations) -> ptz.GetConfigurationsResponse:
        """Perform the ONVIF ptz operation GetConfigurations.

        Profile S 8.3 PTZ, mandatory for clients.
        """
        return ptz.call_GetConfigurations(ctx, self._client, request)

    def GetDNS(self, ctx: Context, request: device.GetDNS) -> device.GetDNSResponse:
        """Perform the ONVIF device operation GetDNS.

        Profile S 7.4 Network Configuration, optional.
        """
        return device.call_GetDNS(ctx, self._client, request)

    def GetDeviceInformation(self, ctx: Context, request: device.GetDeviceInformation) -> device.GetDeviceInformationResponse:
        """Perform the ONVIF device operation GetDeviceInformation.

        Profile S 7.5 System, mandatory for clients.
        """
        return device.call_GetDeviceInformation(ctx, self._client, request)

    def GetDiscoveryMode(self, ctx: Context, request: device.GetDiscoveryMode) -> device.GetDiscoveryModeResponse:
        """Perform the ONVIF device operation GetDiscoveryMode.

        Profile S 7.3 Discovery, optional.
        """
        return device.call_GetDiscoveryMode(ctx, self._client, request)

    def GetDynamicDNS(self, ctx: Context, request: device.GetDynamicDNS) -> device.GetDynamicDNSResponse:
        """Perform the ONVIF device operation GetDynamicDNS.

        Profile S 8.15 Dynamic DNS, mandatory for clients.
        """
        return device.call_GetDynamicDNS(ctx, self._client, request)

    def GetEventProperties(self, ctx: Context, request: event.GetEventProperties) -> event.GetEventPropertiesResponse:
        """Perform the ONVIF event operation GetEventProperties.

        Profile S 7.7 Event Handling, optional.
        """
        return event.call_GetEventProperties(ctx, self._client, request)

    def GetGuaranteedNumberOfVideoEncoderInstances(self, ctx: Context, request: media.GetGuaranteedNumberOfVideoEncoderInstances) -> media.GetGuaranteedNumberOfVideoEncoderInstancesResponse:
        """Perform the ONVIF media operation GetGuaranteedNumberOfVideoEncoderInstances.

        Profile S 7.10 Video Encoder Configuration, optional.
        """
        return media.call_GetGuaranteedNumberOfVideoEncoderInstances(ctx, self._client, request)

    def GetHostname(self, ctx: Context, request: device.GetHostname) -> device.GetHostnameResponse:
        """Perform the ONVIF device operation GetHostname.

        Profile S 7.4 Network Configuration, optional.
        """
        return device.call_GetHostname(ctx, self._client, request)

    def GetIPAddressFilter(self, ctx: Context, request: device.GetIPAddressFilter) -> device.GetIPAddressFilterResponse:
        """Perform the ONVIF device operation GetIPAddressFilter.

        Profile S 8.17 IP Address Filtering, mandatory for clients.
        """
        return device.call_GetIPAddressFilter(ctx, self._client, request)

    def GetMetadataConfiguration(self, ctx: Context, request: media.GetMetadataConfiguration) -> media.GetMetadataConfigurationResponse:
        """Perform the ONVIF media operation GetMetadataConfiguration.

        Profile S 7.13 Metadata Configuration, optional.
        """
        return media.call_GetMetadataConfiguration(ctx, self._client, request)

    def GetMetadataConfigurationOptions(self, ctx: Context, request: media.GetMetadataConfigurationOptions) -> media.GetMetadataConfigurationOptionsResponse:
        """Perform the ONVIF media operation GetMetadataConfigurationOptions.

        Profile S 7.13 Metadata Configuration, mandatory for clients.
        """
        return media.call_GetMetadataConfigurationOptions(ctx, self._client, request)

    def GetMetadataConfigurations(self, ctx: Context, request: media.GetMetadataConfigurations) -> media.GetMetadataConfigurationsResponse:
        """Perform the ONVIF media operation GetMetadataConfigurations.

        Profile S 7.13 Metadata Configuration, optional.
        """
        return media.call_GetMetadataConfigurations(ctx, self._client, request)

    def GetNTP(self, ctx: Context, request: device.GetNTP) -> device.GetNTPResponse:
        """Perform the ONVIF device operation GetNTP.

        Profile S 8.14 NTP, mandatory for clients.
        """
        return device.call_GetNTP(ctx, self._client, request)

    def GetNetworkDefaultGateway(self, ctx: Context, request: device.GetNetworkDefaultGateway) -> device.GetNetworkDefaultGatewayResponse:
        """Perform the ONVIF device operation GetNetworkDefaultGateway.

        Profile S 7.4 Network Configuration, mandatory for clients.
        """
        return device.call_GetNetworkDefaultGateway(ctx, self._client, request)

    def GetNetworkInterfaces(self, ctx: Context, request: device.GetNetworkInterfaces) -> device.GetNetworkInterfacesResponse:
        """Perform the ONVIF device operation GetNetworkInterfaces.

        Profile S 7.4 Network Configuration, mandatory for clients.
        """
        return device.call_GetNetworkInterfaces(ctx, self._client, request)

    def GetNetworkProtocols(self, ctx: Context, request: device.GetNetworkProtocols) -> device.GetNetworkProtocolsResponse:
        """Perform the ONVIF device operation GetNetworkProtocols.

        Profile S 7.4 Network Configuration, optional.
        """
        return device.call_GetNetworkProtocols(ctx, self._client, request)

    def GetNode(self, ctx: Context, request: ptz.GetNode) -> ptz.GetNodeResponse:
        """Perform the ONVIF ptz operation GetNode.

        Profile S 8.3 PTZ, mandatory for clients.
        """
        return ptz.call_GetNode(ctx, self._client, request)

    def GetNodes(self, ctx: Context, request: ptz.GetNodes) -> ptz.GetNodesResponse:
        """Perform the ONVIF ptz operation GetNodes.

        Profile S 8.3 PTZ, mandatory for clients.
        """
        return ptz.call_GetNodes(ctx, self._client, request)

    def GetPresets(self, ctx: Context, request: ptz.GetPresets) -> ptz.GetPresetsResponse:
        """Perform the ONVIF ptz operation GetPresets.

        Profile S 8.6 PTZ – Presets, mandatory for clients.
        """
        return ptz.call_GetPresets(ctx, self._client, request)

    def GetProfile(self, ctx: Context, request: media.GetProfile) -> media.GetProfileResponse:
        """Perform the ONVIF media operation GetProfile.

        Profile S 7.11 Media Profile Configuration, optional.
        """
        return media.call_GetProfile(ctx, self._client, request)

    def GetProfiles(self, ctx: Context, request: media.GetProfiles) -> media.GetProfilesResponse:
        """Perform the ONVIF media operation GetProfiles.

        Profile S 7.8 Video Streaming, mandatory for clients.
        """
        return media.call_GetProfiles(ctx, self._client, request)

    def GetRelayOutputs(self, ctx: Context, request: device.GetRelayOutputs) -> device.GetRelayOutputsResponse:
        """Perform the ONVIF device operation GetRelayOutputs.

        Profile S 8.13 Relay Outputs, mandatory for clients.
        """
        return device.call_GetRelayOutputs(ctx, self._client, request)

    def GetScopes(self, ctx: Context, request: device.GetScopes) -> device.GetScopesResponse:
        """Perform the ONVIF device operation GetScopes.

        Profile S 7.3 Discovery, optional.
        """
        return device.call_GetScopes(ctx, self._client, request)

    def GetStatus(self, ctx: Context, request: ptz.GetStatus) -> ptz.GetStatusResponse:
        """Perform the ONVIF ptz operation GetStatus.

        Profile S 8.3 PTZ, optional.
        """
        return ptz.call_GetStatus(ctx, self._client, request)

    def GetStreamUri(self, ctx: Context, request: media.GetStreamUri) -> media.GetStreamUriResponse:
        """Perform the ONVIF media operation GetStreamUri.

        Profile S 7.8 Video Streaming, mandatory for clients.
        """
        return media.call_GetStreamUri(ctx, self._client, request)

    def GetSystemDateAndTime(self, ctx: Context, request: device.GetSystemDateAndTime) -> device.GetSystemDateAndTimeResponse:
        """Perform the ONVIF device operation GetSystemDateAndTime.

        Profile S 7.5 System, optional.
        """
        return device.call_GetSystemDateAndTime(ctx, self._client, request)

    def GetUsers(self, ctx: Context, request: device.GetUsers) -> device.GetUsersResponse:
        """Perform the ONVIF device operation GetUsers.

        Profile S 7.6 User Handling, mandatory for clients.
        """
        return device.call_GetUsers(ctx, self._client, request)

    def GetVideoEncoderConfiguration(self, ctx: Context, request: media.GetVideoEncoderConfiguration) -> media.GetVideoEncoderConfigurationResponse:
        """Perform the ONVIF media operation GetVideoEncoderConfiguration.

        Profile S 7.10 Video Encoder Configuration, optional.
        """
        return media.call_GetVideoEncoderConfiguration(ctx, self._client, request)

    def GetVideoEncoderConfigurationOptions(self, ctx: Context, request: media.GetVideoEncoderConfigurationOptions) -> media.GetVideoEncoderConfigurationOptionsResponse:
        """Perform the ONVIF media operation GetVideoEncoderConfigurationOptions.

        Profile S 7.10 Video Encoder Configuration, mandatory for clients.
        """
        return media.call_GetVideoEncoderConfigurationOptions(ctx, self._client, request)

    def GetVideoEncoderConfigurations(self, ctx: Context, request: media.GetVideoEncoderConfigurations) -> media.GetVideoEncoderConfigurationsResponse:
        """Perform the ONVIF media operation GetVideoEncoderConfigurations.

        Profile S 7.10 Video Encoder Configuration, optional.
        """
        return media.call_GetVideoEncoderConfigurations(ctx, self._client, request)

    def GetVideoSourceConfiguration(self, ctx: Context, request: media.GetVideoSourceConfiguration) -> media.GetVideoSourceConfigurationResponse:
        """Perform the ONVIF media operation GetVideoSourceConfiguration.

        Profile S 7.12 Video Source Configuration, optional.
        """
        return media.call_GetVideoSourceConfiguration(ctx, self._client, request)

    def GetVideoSourceConfigurationOptions(self, ctx: Context, request: media.GetVideoSourceConfigurationOptions) -> media.GetVideoSourceConfigurationOptionsResponse:
        """Perform the ONVIF media operation GetVideoSourceConfigurationOptions.

        Profile S 7.12 Video Source Configuration, mandatory for clients.
        """
        return media.call_GetVideoSourceConfigurationOptions(ctx, self._client, request)

    def GetVideoSourceConfigurations(self, ctx: Context, request: media.GetVideoSourceConfigurations) -> media.GetVideoSourceConfigurationsResponse:
        """Perform the ONVIF media operation GetVideoSourceConfigurations.

        Profile S 7.12 Video Source Configuration, optional.
        """
        return media.call_GetVideoSourceConfigurations(ctx, self._client, request)

    def GetVideoSources(self, ctx: Context, request: media.GetVideoSources) -> media.GetVideoSourcesResponse:
        """Perform the ONVIF media operation GetVideoSources.

        Profile S 7.12 Video Source Configuration, optional.
        """
        return media.call_GetVideoSources(ctx, self._client, request)

    def GetWsdlUrl(self, ctx: Context, request: device.GetWsdlUrl) -> device.GetWsdlUrlResponse:
        """Perform the ONVIF device operation GetWsdlUrl.

        Profile S 7.2 Capabilities, optional.
        """
        return device.call_GetWsdlUrl(ctx, self._client, request)

    def GetZeroConfiguration(self, ctx: Context, request: device.GetZeroConfiguration) -> device.GetZeroConfigurationResponse:
        """Perform the ONVIF device operation GetZeroConfiguration.

        Profile S 8.16 Zero Configuration, mandatory for clients.
        """
        return device.call_GetZeroConfiguration(ctx, self._client, request)

    def GotoHomePosition(self, ctx: Context, request: ptz.GotoHomePosition) -> ptz.GotoHomePositionResponse:
        """Perform the ONVIF ptz operation GotoHomePosition.

        Profile S 8.7 PTZ – Home Position, mandatory for clients.
        """
        return ptz.call_GotoHomePosition(ctx, self._client, request)

    def GotoPreset(self, ctx: Context, request: ptz.GotoPreset) -> ptz.GotoPresetResponse:
        """Perform the ONVIF ptz operation GotoPreset.

        Profile S 8.6 PTZ – Presets, mandatory for clients.
        """
        return ptz.call_GotoPreset(ctx, self._client, request)

    def PullMessages(self, ctx: Context, request: event.PullMessages) -> event.PullMessagesResponse:
        """Perform the ONVIF event operation PullMessages.

        Profile S 7.7 Event Handling, mandatory for clients, subject to the footnote of that section.
        """
        return event.call_PullMessages(ctx, self._client, request)

    def RelativeMove(self, ctx: Context, request: ptz.RelativeMove) -> ptz.RelativeMoveResponse:
        """Perform the ONVIF ptz operation RelativeMove.

        Profile S 8.5 PTZ – Relative Positioning, mandatory for clients.
        """
        return ptz.call_RelativeMove(ctx, self._client, request)

    def RemoveAudioEncoderConfiguration(self, ctx: Context, request: media.RemoveAudioEncoderConfiguration) -> media.RemoveAudioEncoderConfigurationResponse:
        """Perform the ONVIF media operation RemoveAudioEncoderConfiguration.

        Profile S 8.9 Audio Streaming, optional.
        """
        return media.call_RemoveAudioEncoderConfiguration(ctx, self._client, request)

    def RemoveAudioSourceConfiguration(self, ctx: Context, request: media.RemoveAudioSourceConfiguration) -> media.RemoveAudioSourceConfigurationResponse:
        """Perform the ONVIF media operation RemoveAudioSourceConfiguration.

        Profile S 8.9 Audio Streaming, optional.
        """
        return media.call_RemoveAudioSourceConfiguration(ctx, self._client, request)

    def RemoveIPAddressFilter(self, ctx: Context, request: device.RemoveIPAddressFilter) -> device.RemoveIPAddressFilterResponse:
        """Perform the ONVIF device operation RemoveIPAddressFilter.

        Profile S 8.17 IP Address Filtering, mandatory for clients.
        """
        return device.call_RemoveIPAddressFilter(ctx, self._client, request)

    def RemoveMetadataConfiguration(self, ctx: Context, request: media.RemoveMetadataConfiguration) -> media.RemoveMetadataConfigurationResponse:
        """Perform the ONVIF media operation RemoveMetadataConfiguration.

        Profile S 7.13 Metadata Configuration, optional.
        """
        return media.call_RemoveMetadataConfiguration(ctx, self._client, request)

    def RemovePTZConfiguration(self, ctx: Context, request: media.RemovePTZConfiguration) -> media.RemovePTZConfigurationResponse:
        """Perform the ONVIF media operation RemovePTZConfiguration.

        Profile S 8.3 PTZ, optional.
        """
        return media.call_RemovePTZConfiguration(ctx, self._client, request)

    def RemovePreset(self, ctx: Context, request: ptz.RemovePreset) -> ptz.RemovePresetResponse:
        """Perform the ONVIF ptz operation RemovePreset.

        Profile S 8.6 PTZ – Presets, optional.
        """
        return ptz.call_RemovePreset(ctx, self._client, request)

    def RemoveScopes(self, ctx: Context, request: device.RemoveScopes) -> device.RemoveScopesResponse:
        """Perform the ONVIF device operation RemoveScopes.

        Profile S 7.3 Discovery, optional.
        """
        return device.call_RemoveScopes(ctx, self._client, request)

    def RemoveVideoEncoderConfiguration(self, ctx: Context, request: media.RemoveVideoEncoderConfiguration) -> media.RemoveVideoEncoderConfigurationResponse:
        """Perform the ONVIF media operation RemoveVideoEncoderConfiguration.

        Profile S 7.10 Video Encoder Configuration, optional.
        """
        return media.call_RemoveVideoEncoderConfiguration(ctx, self._client, request)

    def RemoveVideoSourceConfiguration(self, ctx: Context, request: media.RemoveVideoSourceConfiguration) -> media.RemoveVideoSourceConfigurationResponse:
        """Perform the ONVIF media operation RemoveVideoSourceConfiguration.

        Profile S 7.12 Video Source Configuration, optional.
        """
        return media.call_RemoveVideoSourceConfiguration(ctx, self._client, request)

    def Renew(self, ctx: Context, request: event.Renew) -> event.RenewResponse:
        """Perform the ONVIF event operation Renew.

        Profile S 7.7 Event Handling, mandatory for clients, subject to the footnote of that section.
        """
        return event.call_Renew(ctx, self._client, request)

    def SendAuxiliaryCommandPTZ(self, ctx: Context, request: ptz.SendAuxiliaryCommand) -> ptz.SendAuxiliaryCommandResponse:
        """Perform the ONVIF ptz operation SendAuxiliaryCommand.

        Profile S 8.8 PTZ – Auxiliary Command Position, mandatory for clients.
        """
        return ptz.call_SendAuxiliaryCommand(ctx, self._client, request)

    def SetAudioEncoderConfiguration(self, ctx: Context, request: media.SetAudioEncoderConfiguration) -> media.SetAudioEncoderConfigurationResponse:
        """Perform the ONVIF media operation SetAudioEncoderConfiguration.

        Profile S 8.9 Audio Streaming, optional.
        """
        return media.call_SetAudioEncoderConfiguration(ctx, self._client, request)

    def SetAudioSourceConfiguration(self, ctx: Context, request: media.SetAudioSourceConfiguration) -> media.SetAudioSourceConfigurationResponse:
        """Perform the ONVIF media operation SetAudioSourceConfiguration.

        Profile S 8.9 Audio Streaming, optional.
        """
        return media.call_SetAudioSourceConfiguration(ctx, self._client, request)

    def SetConfiguration(self, ctx: Context, request: ptz.SetConfiguration) -> ptz.SetConfigurationResponse:
        """Perform the ONVIF ptz operation SetConfiguration.

        Profile S 8.3 PTZ, optional.
        """
        return ptz.call_SetConfiguration(ctx, self._client, request)

    def SetDNS(self, ctx: Context, request: device.SetDNS) -> device.SetDNSResponse:
        """Perform the ONVIF device operation SetDNS.

        Profile S 7.4 Network Configuration, optional.
        """
        return device.call_SetDNS(ctx, self._client, request)

    def SetDiscoveryMode(self, ctx: Context, request: device.SetDiscoveryMode) -> device.SetDiscoveryModeResponse:
        """Perform the ONVIF device operation SetDiscoveryMode.

        Profile S 7.3 Discovery, optional.
        """
        return device.call_SetDiscoveryMode(ctx, self._client, request)

    def SetDynamicDNS(self, ctx: Context, request: device.SetDynamicDNS) -> device.SetDynamicDNSResponse:
        """Perform the ONVIF device operation SetDynamicDNS.

        Profile S 8.15 Dynamic DNS, mandatory for clients.
        """
        return device.call_SetDynamicDNS(ctx, self._client, request)

    def SetHomePosition(self, ctx: Context, request: ptz.SetHomePosition) -> ptz.SetHomePositionResponse:
        """Perform the ONVIF ptz operation SetHomePosition.

        Profile S 8.7 PTZ – Home Position, optional.
        """
        return ptz.call_SetHomePosition(ctx, self._client, request)

    def SetHostname(self, ctx: Context, request: device.SetHostname) -> device.SetHostnameResponse:
        """Perform the ONVIF device operation SetHostname.

        Profile S 7.4 Network Configuration, optional.
        """
        return device.call_SetHostname(ctx, self._client, request)

    def SetIPAddressFilter(self, ctx: Context, request: device.SetIPAddressFilter) -> device.SetIPAddressFilterResponse:
        """Perform the ONVIF device operation SetIPAddressFilter.

        Profile S 8.17 IP Address Filtering, mandatory for clients.
        """
        return device.call_SetIPAddressFilter(ctx, self._client, request)

    def SetMetadataConfiguration(self, ctx: Context, request: media.SetMetadataConfiguration) -> media.SetMetadataConfigurationResponse:
        """Perform the ONVIF media operation SetMetadataConfiguration.

        Profile S 7.13 Metadata Configuration, mandatory for clients.
        """
        return media.call_SetMetadataConfiguration(ctx, self._client, request)

    def SetNTP(self, ctx: Context, request: device.SetNTP) -> device.SetNTPResponse:
        """Perform the ONVIF device operation SetNTP.

        Profile S 8.14 NTP, mandatory for clients.
        """
        return device.call_SetNTP(ctx, self._client, request)

    def SetNetworkDefaultGateway(self, ctx: Context, request: device.SetNetworkDefaultGateway) -> device.SetNetworkDefaultGatewayResponse:
        """Perform the ONVIF device operation SetNetworkDefaultGateway.

        Profile S 7.4 Network Configuration, mandatory for clients.
        """
        return device.call_SetNetworkDefaultGateway(ctx, self._client, request)

    def SetNetworkInterfaces(self, ctx: Context, request: device.SetNetworkInterfaces) -> device.SetNetworkInterfacesResponse:
        """Perform the ONVIF device operation SetNetworkInterfaces.

        Profile S 7.4 Network Configuration, mandatory for clients.
        """
        return device.call_SetNetworkInterfaces(ctx, self._client, request)

    def SetNetworkProtocols(self, ctx: Context, request: device.SetNetworkProtocols) -> device.SetNetworkProtocolsResponse:
        """Perform the ONVIF device operation SetNetworkProtocols.

        Profile S 7.4 Network Configuration, optional.
        """
        return device.call_SetNetworkProtocols(ctx, self._client, request)

    def SetPreset(self, ctx: Context, request: ptz.SetPreset) -> ptz.SetPresetResponse:
        """Perform the ONVIF ptz operation SetPreset.

        Profile S 8.6 PTZ – Presets, optional.
        """
        return ptz.call_SetPreset(ctx, self._client, request)

    def SetRelayOutputSettings(self, ctx: Context, request: device.SetRelayOutputSettings) -> device.SetRelayOutputSettingsResponse:
        """Perform the ONVIF device operation SetRelayOutputSettings.

        Profile S 8.13 Relay Outputs, mandatory for clients.
        """
        return device.call_SetRelayOutputSettings(ctx, self._client, request)

    def SetRelayOutputState(self, ctx: Context, request: device.SetRelayOutputState) -> device.SetRelayOutputStateResponse:
        """Perform the ONVIF device operation SetRelayOutputState.

        Profile S 8.13 Relay Outputs, mandatory for clients.
        """
        return device.call_SetRelayOutputState(ctx, self._client, request)

    def SetScopes(self, ctx: Context, request: device.SetScopes) -> device.SetScopesResponse:
        """Perform the ONVIF device operation SetScopes.

        Profile S 7.3 Discovery, optional.
        """
        return device.call_SetScopes(ctx, self._client, request)

    def SetSynchronizationPointEvent(self, ctx: Context, request: event.SetSynchronizationPoint) -> event.SetSynchronizationPointResponse:
        """Perform the ONVIF event operation SetSynchronizationPoint.

        Profile S 7.7 Event Handling, optional.
        """
        return event.call_SetSynchronizationPoint(ctx, self._client, request)

    def SetSynchronizationPointMedia(self, ctx: Context, request: media.SetSynchronizationPoint) -> media.SetSynchronizationPointResponse:
        """Perform the ONVIF media operation SetSynchronizationPoint.

        Profile S 8.1 Video Streaming – MPEG4, optional.
        """
        return media.call_SetSynchronizationPoint(ctx, self._client, request)

    def SetSystemDateAndTime(self, ctx: Context, request: device.SetSystemDateAndTime) -> device.SetSystemDateAndTimeResponse:
        """Perform the ONVIF device operation SetSystemDateAndTime.

        Profile S 7.5 System, optional.
        """
        return device.call_SetSystemDateAndTime(ctx, self._client, request)

    def SetSystemFactoryDefault(self, ctx: Context, request: device.SetSystemFactoryDefault) -> device.SetSystemFactoryDefaultResponse:
        """Perform the ONVIF device operation SetSystemFactoryDefault.

        Profile S 7.5 System, optional.
        """
        return device.call_SetSystemFactoryDefault(ctx, self._client, request)

    def SetUser(self, ctx: Context, request: device.SetUser) -> device.SetUserResponse:
        """Perform the ONVIF device operation SetUser.

        Profile S 7.6 User Handling, mandatory for clients.
        """
        return device.call_SetUser(ctx, self._client, request)

    def SetVideoEncoderConfiguration(self, ctx: Context, request: media.SetVideoEncoderConfiguration) -> media.SetVideoEncoderConfigurationResponse:
        """Perform the ONVIF media operation SetVideoEncoderConfiguration.

        Profile S 7.10 Video Encoder Configuration, mandatory for clients.
        """
        return media.call_SetVideoEncoderConfiguration(ctx, self._client, request)

    def SetVideoSourceConfiguration(self, ctx: Context, request: media.SetVideoSourceConfiguration) -> media.SetVideoSourceConfigurationResponse:
        """Perform the ONVIF media operation SetVideoSourceConfiguration.

        Profile S 7.12 Video Source Configuration, mandatory for clients.
        """
        return media.call_SetVideoSourceConfiguration(ctx, self._client, request)

    def SetZeroConfiguration(self, ctx: Context, request: device.SetZeroConfiguration) -> device.SetZeroConfigurationResponse:
        """Perform the ONVIF device operation SetZeroConfiguration.

        Profile S 8.16 Zero Configuration, mandatory for clients.
        """
        return device.call_SetZeroConfiguration(ctx, self._client, request)

    def StartMulticastStreaming(self, ctx: Context, request: media.StartMulticastStreaming) -> media.StartMulticastStreamingResponse:
        """Perform the ONVIF media operation StartMulticastStreaming.

        Profile S 8.12 Multicast Streaming, conditional.
        """
        return media.call_StartMulticastStreaming(ctx, self._client, request)

    def Stop(self, ctx: Context, request: ptz.Stop) -> ptz.StopResponse:
        """Perform the ONVIF ptz operation Stop.

        Profile S 8.3 PTZ, mandatory for clients.
        """
        return ptz.call_Stop(ctx, self._client, request)

    def StopMulticastStreaming(self, ctx: Context, request: media.StopMulticastStreaming) -> media.StopMulticastStreamingResponse:
        """Perform the ONVIF media operation StopMulticastStreaming.

        Profile S 8.12 Multicast Streaming, conditional.
        """
        return media.call_StopMulticastStreaming(ctx, self._client, request)

    def Subscribe(self, ctx: Context, request: event.Subscribe) -> event.SubscribeResponse:
        """Perform the ONVIF event operation Subscribe.

        Profile S 7.7 Event Handling, mandatory for clients, subject to the footnote of that section.
        """
        return event.call_Subscribe(ctx, self._client, request)

    def SystemReboot(self, ctx: Context, request: device.SystemReboot) -> device.SystemRebootResponse:
        """Perform the ONVIF device operation SystemReboot.

        Profile S 7.5 System, optional.
        """
        return device.call_SystemReboot(ctx, self._client, request)

    def Unsubscribe(self, ctx: Context, request: event.Unsubscribe) -> event.UnsubscribeResponse:
        """Perform the ONVIF event operation Unsubscribe.

        Profile S 7.7 Event Handling, optional.
        """
        return event.call_Unsubscribe(ctx, self._client, request)


def new_profile_s(client: Client) -> tuple[Optional[ProfileS], bool]:
    """Build the client and report whether the appliance advertises the services
    that Profile S requires unconditionally (device, media).

    It reports on the endpoints already learnt when the appliance was loaded, so it
    sends nothing and a true result means "worth trying", not "will succeed".

    The remaining services are conditional in this Profile (event, ptz), so their
    absence does not make the client unusable: their operations raise
    utils.ErrNoService, and the has_* predicates let a caller check first.
    """
    if not client.has_endpoint("device")[1]:
        return None, False
    if not client.has_endpoint("media")[1]:
        return None, False
    return ProfileS(client), True
