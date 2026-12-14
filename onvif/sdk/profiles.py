# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import dataclasses
from typing import Optional

from .. import media, ptz, xsd
from ..context import Context
from ..networking import without_userinfo
from ..xsd import onvif
from ._fanout import WaitGroup
from . import appliance_log
from .rpcfailure import rpc_failure


@dataclasses.dataclass
class ProfileUris:
    Stream: onvif.MediaUri = dataclasses.field(default_factory=onvif.MediaUri)
    Snapshot: onvif.MediaUri = dataclasses.field(default_factory=onvif.MediaUri)


@dataclasses.dataclass
class ProfileMedia:
    CompatibleMetadata: list[onvif.ReferenceToken] = dataclasses.field(default_factory=list)
    CompatibleVideoSources: list[onvif.ReferenceToken] = dataclasses.field(default_factory=list)
    CompatibleVideoEncoders: list[onvif.ReferenceToken] = dataclasses.field(default_factory=list)
    CompatibleVideoAnalytics: list[onvif.ReferenceToken] = dataclasses.field(default_factory=list)
    CompatibleAudioSources: list[onvif.ReferenceToken] = dataclasses.field(default_factory=list)
    CompatibleAudioEncoders: list[onvif.ReferenceToken] = dataclasses.field(default_factory=list)
    CompatibleAudioOutputs: list[onvif.ReferenceToken] = dataclasses.field(default_factory=list)
    CompatibleAudioDecoders: list[onvif.ReferenceToken] = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class ProfilePTZ:
    Status: onvif.PTZStatus = dataclasses.field(default_factory=onvif.PTZStatus)
    Configuration: onvif.PTZConfiguration = dataclasses.field(default_factory=onvif.PTZConfiguration)
    Options: onvif.PTZConfigurationOptions = dataclasses.field(default_factory=onvif.PTZConfigurationOptions)
    Preset: list[onvif.PTZPreset] = dataclasses.field(default_factory=list)
    PresetTour: list[onvif.PresetTour] = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class MediaProfile:
    Profile: onvif.Profile = dataclasses.field(default_factory=onvif.Profile)
    Uris: ProfileUris = dataclasses.field(default_factory=ProfileUris)
    Media: ProfileMedia = dataclasses.field(default_factory=ProfileMedia)
    PTZ: ProfilePTZ = dataclasses.field(default_factory=ProfilePTZ)


@dataclasses.dataclass
class MediaProfiles:
    Profiles: dict[onvif.ReferenceToken, Optional[MediaProfile]] = dataclasses.field(default_factory=dict)


ProtocolRTSP = onvif.TransportProtocol("RTSP")

# StreamTypeDefault is the StreamSetup.Stream value sent with every GetStreamUri here.
#
# Not a spelling docs/wsdl/media.wsdl uses -- its documented setups say "RTP_unicast" -- but
# inherited from upstream and working against the cameras this has been run on, which is
# the only evidence there is. Confirm against real hardware before touching it.
StreamTypeDefault = onvif.StreamType("000")


class FetchProfilesMixin:
    _client: "object"

    def fetch_media_profiles(self, ctx: Context) -> MediaProfiles:
        """Hydrate every media profile, all of them at once.

        Each profile costs about thirteen round trips, so doing them in sequence made a
        four-profile camera run out of the CLI's one-minute budget. The map is filled with
        empty entries first and then only read, so each thread writes through its own entry.
        """
        out = MediaProfiles()
        c = self._client
        try:
            profiles = media.call_GetProfiles(ctx, c, media.GetProfiles())
        except Exception as err:
            rpc_failure(c, err, "GetProfiles").msg("profile")
            return out
        for profile in profiles.Profiles:
            # A malformed reply repeating a token must not hand one entry to two threads.
            if profile.Token in out.Profiles:
                appliance_log.Logger.trace().str("token", profile.Token).msg("duplicate media profile token")
                continue
            out.Profiles[profile.Token] = MediaProfile()

        results: dict[str, MediaProfile] = {}
        wg = WaitGroup()
        for token in list(out.Profiles):
            def one(token: str = token) -> None:
                results[token] = self.fetch_media_profile(ctx, token)
            wg.go(one)
        wg.wait()
        for token, mp in results.items():
            out.Profiles[token] = mp
        return out

    def fetch_media_profile_uris(self, ctx: Context, protocol: str, token: str,
                                 s_type: str) -> ProfileUris:
        """The stream and snapshot URIs of one profile, accounts stripped.

        Redacted, because these two URIs are the whole output of `onvif-cli streams`:
        firmware commonly answers rtsp://admin@host/... (password included), and a secret must not reach a
        log or a dump. A URI from here will therefore not authenticate on its own.
        """
        out = ProfileUris()
        c = self._client
        req = media.GetStreamUri(
            StreamSetup=onvif.StreamSetup(Stream=s_type, Transport=onvif.Transport(Protocol=protocol, Tunnel=None)),
            ProfileToken=token)
        try:
            uris = media.call_GetStreamUri(ctx, c, req)
            out.Stream = uris.MediaUri
            out.Stream.Uri = xsd.AnyURI(without_userinfo(uris.MediaUri.Uri))
        except Exception as err:
            rpc_failure(c, err, "GetStreamUri").msg("profile")
        try:
            uris = media.call_GetSnapshotUri(ctx, c, media.GetSnapshotUri(ProfileToken=token))
            out.Snapshot = uris.MediaUri
            out.Snapshot.Uri = xsd.AnyURI(without_userinfo(uris.MediaUri.Uri))
        except Exception as err:
            rpc_failure(c, err, "GetSnapshotUri").msg("profile")
        return out

    def fetch_media_profile(self, ctx: Context, profile_token: str) -> MediaProfile:
        out = MediaProfile()
        c = self._client
        try:
            out.Profile = media.call_GetProfile(ctx, c, media.GetProfile(ProfileToken=profile_token)).Profile
        except Exception as err:
            rpc_failure(c, err, "GetProfile").msg("profile")
        out.Uris = self.fetch_media_profile_uris(ctx, ProtocolRTSP, profile_token, StreamTypeDefault)
        out.Media = self._load_profile_media(ctx, profile_token)
        out.PTZ = self._load_profile_ptz(ctx, profile_token, out.Profile.PTZConfiguration.Token)
        return out

    def _load_profile_ptz(self, ctx: Context, profile_token: str, ptz_config_token: str) -> ProfilePTZ:
        """Two different tokens: GetStatus, GetPresets and GetPresetTours take the profile;
        GetConfiguration and GetConfigurationOptions take the PTZ *configuration* the profile
        references."""
        out = ProfilePTZ()
        c = self._client
        wg = WaitGroup()

        def status() -> None:
            try:
                out.Status = ptz.call_GetStatus(ctx, c, ptz.GetStatus(ProfileToken=profile_token)).PTZStatus
            except Exception as err:
                rpc_failure(c, err, "GetStatus").msg("profile")

        def configuration() -> None:
            try:
                out.Configuration = ptz.call_GetConfiguration(
                    ctx, c, ptz.GetConfiguration(PTZConfigurationToken=ptz_config_token)).PTZConfiguration
            except Exception as err:
                rpc_failure(c, err, "GetConfiguration").msg("profile")

        def options() -> None:
            try:
                out.Options = ptz.call_GetConfigurationOptions(
                    ctx, c, ptz.GetConfigurationOptions(ConfigurationToken=ptz_config_token)).PTZConfigurationOptions
            except Exception as err:
                rpc_failure(c, err, "GetConfigurationOptions").msg("profile")

        def presets() -> None:
            try:
                out.Preset = ptz.call_GetPresets(ctx, c, ptz.GetPresets(ProfileToken=profile_token)).Preset
            except Exception as err:
                rpc_failure(c, err, "GetPresets").msg("profile")

        def preset_tours() -> None:
            try:
                out.PresetTour = ptz.call_GetPresetTours(
                    ctx, c, ptz.GetPresetTours(ProfileToken=profile_token)).PresetTour
            except Exception as err:
                rpc_failure(c, err, "GetPresetTours").msg("profile")

        wg.go(status)
        if ptz_config_token:
            wg.go(configuration)
            wg.go(options)
        wg.go(presets)
        wg.go(preset_tours)
        wg.wait()
        return out

    def _load_profile_media(self, ctx: Context, profile_token: str) -> ProfileMedia:
        out = ProfileMedia()
        c = self._client
        wg = WaitGroup()

        def compatible_metadata() -> None:
            try:
                got = media.call_GetCompatibleMetadataConfigurations(ctx, c, media.GetCompatibleMetadataConfigurations(ProfileToken=profile_token))
            except Exception as err:
                rpc_failure(c, err, "GetCompatibleMetadataConfigurations").msg("profile")
                return
            out.CompatibleMetadata = [x.Token for x in got.Configurations]

        def compatible_video_sources() -> None:
            try:
                got = media.call_GetCompatibleVideoSourceConfigurations(ctx, c, media.GetCompatibleVideoSourceConfigurations(ProfileToken=profile_token))
            except Exception as err:
                rpc_failure(c, err, "GetCompatibleVideoSourceConfigurations").msg("profile")
                return
            out.CompatibleVideoSources = [x.Token for x in got.Configurations]

        def compatible_video_encoders() -> None:
            try:
                got = media.call_GetCompatibleVideoEncoderConfigurations(ctx, c, media.GetCompatibleVideoEncoderConfigurations(ProfileToken=profile_token))
            except Exception as err:
                rpc_failure(c, err, "GetCompatibleVideoEncoderConfigurations").msg("profile")
                return
            out.CompatibleVideoEncoders = [x.Token for x in got.Configurations]

        def compatible_video_analytics() -> None:
            try:
                got = media.call_GetCompatibleVideoAnalyticsConfigurations(ctx, c, media.GetCompatibleVideoAnalyticsConfigurations(ProfileToken=profile_token))
            except Exception as err:
                rpc_failure(c, err, "GetCompatibleVideoAnalyticsConfigurations").msg("profile")
                return
            out.CompatibleVideoAnalytics = [x.Token for x in got.Configurations]

        def compatible_audio_sources() -> None:
            try:
                got = media.call_GetCompatibleAudioSourceConfigurations(ctx, c, media.GetCompatibleAudioSourceConfigurations(ProfileToken=profile_token))
            except Exception as err:
                rpc_failure(c, err, "GetCompatibleAudioSourceConfigurations").msg("profile")
                return
            out.CompatibleAudioSources = [x.Token for x in got.Configurations]

        def compatible_audio_encoders() -> None:
            try:
                got = media.call_GetCompatibleAudioEncoderConfigurations(ctx, c, media.GetCompatibleAudioEncoderConfigurations(ProfileToken=profile_token))
            except Exception as err:
                rpc_failure(c, err, "GetCompatibleAudioEncoderConfigurations").msg("profile")
                return
            out.CompatibleAudioEncoders = [x.Token for x in got.Configurations]

        def compatible_audio_outputs() -> None:
            try:
                got = media.call_GetCompatibleAudioOutputConfigurations(ctx, c, media.GetCompatibleAudioOutputConfigurations(ProfileToken=profile_token))
            except Exception as err:
                rpc_failure(c, err, "GetCompatibleAudioOutputConfigurations").msg("profile")
                return
            out.CompatibleAudioOutputs = [x.Token for x in got.Configurations]

        def compatible_audio_decoders() -> None:
            try:
                got = media.call_GetCompatibleAudioDecoderConfigurations(ctx, c, media.GetCompatibleAudioDecoderConfigurations(ProfileToken=profile_token))
            except Exception as err:
                rpc_failure(c, err, "GetCompatibleAudioDecoderConfigurations").msg("profile")
                return
            out.CompatibleAudioDecoders = [x.Token for x in got.Configurations]

        for f in (compatible_metadata, compatible_video_sources, compatible_video_encoders, compatible_video_analytics, compatible_audio_sources, compatible_audio_encoders, compatible_audio_outputs, compatible_audio_decoders):
            wg.go(f)
        wg.wait()
        return out
