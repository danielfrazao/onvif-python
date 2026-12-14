# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import dataclasses
from typing import Optional

from .. import media
from ..context import Context
from ..xsd import onvif
from ._fanout import WaitGroup
from .rpcfailure import rpc_failure


@dataclasses.dataclass
class AudioSource:
    Source: onvif.AudioSource = dataclasses.field(default_factory=onvif.AudioSource)
    Configurations: list[onvif.AudioSourceConfiguration] = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class AudioEncoderConfiguration:
    Configuration: onvif.AudioEncoderConfiguration = dataclasses.field(default_factory=onvif.AudioEncoderConfiguration)
    Options: onvif.AudioEncoderConfigurationOptions = dataclasses.field(default_factory=onvif.AudioEncoderConfigurationOptions)


@dataclasses.dataclass
class AudioOutput:
    Output: onvif.AudioOutput = dataclasses.field(default_factory=onvif.AudioOutput)
    Configurations: list[onvif.AudioOutputConfiguration] = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class Audio:
    Sources: list[AudioSource] = dataclasses.field(default_factory=list)
    Encoders: list[AudioEncoderConfiguration] = dataclasses.field(default_factory=list)
    Outputs: dict[onvif.ReferenceToken, Optional[AudioOutput]] = dataclasses.field(default_factory=dict)


@dataclasses.dataclass
class VideoSource:
    Source: onvif.VideoSource = dataclasses.field(default_factory=onvif.VideoSource)
    Configurations: list[onvif.VideoSourceConfiguration] = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class VideoEncoderConfiguration:
    Configuration: onvif.VideoEncoderConfiguration = dataclasses.field(default_factory=onvif.VideoEncoderConfiguration)
    Options: onvif.VideoEncoderConfigurationOptions = dataclasses.field(default_factory=onvif.VideoEncoderConfigurationOptions)


@dataclasses.dataclass
class Video:
    Sources: list[VideoSource] = dataclasses.field(default_factory=list)
    Encoders: list[VideoEncoderConfiguration] = dataclasses.field(default_factory=list)
    AnalyticsConfigurations: list[onvif.VideoAnalyticsConfiguration] = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class Media:
    Video: Video = dataclasses.field(default_factory=Video)
    Audio: Audio = dataclasses.field(default_factory=Audio)
    # Optional, so that a failed GetServiceCapabilities is null in a dump rather than a
    # struct of false bools, which reads as a camera that supports nothing.
    Capabilities: Optional[media.Capabilities] = None


class FetchMediaMixin:
    _client: "object"

    def fetch_media(self, ctx: Context) -> Media:
        """The service capabilities, the video tree and the audio tree, concurrently."""
        out = Media()
        c = self._client
        wg = WaitGroup()

        def capabilities() -> None:
            try:
                out.Capabilities = media.call_GetServiceCapabilities(
                    ctx, c, media.GetServiceCapabilities()).Capabilities
            except Exception as err:
                rpc_failure(c, err, "GetServiceCapabilities").msg("media")

        def video() -> None:
            out.Video = self.fetch_media_video(ctx)

        def audio() -> None:
            out.Audio = self.fetch_media_audio(ctx)

        for f in (capabilities, video, audio):
            wg.go(f)
        wg.wait()
        return out

    def fetch_media_video(self, ctx: Context) -> Video:
        """The sources, the analytics configurations and the encoders, concurrently."""
        out = Video()
        c = self._client
        wg = WaitGroup()

        def sources() -> None:
            try:
                srcs = media.call_GetVideoSources(ctx, c, media.GetVideoSources())
            except Exception as err:
                rpc_failure(c, err, "GetVideoSources").msg("video")
                return
            # Hoisted out of the loop: GetVideoSourceConfigurations takes no argument and
            # returns every configuration of the service.
            shared: list[onvif.VideoSourceConfiguration] = []
            try:
                shared = media.call_GetVideoSourceConfigurations(
                    ctx, c, media.GetVideoSourceConfigurations()).Configurations
            except Exception as err:
                rpc_failure(c, err, "GetVideoSourceConfigurations").msg("video")
            for src in srcs.VideoSources:
                out.Sources.append(VideoSource(Source=src, Configurations=shared))

        def analytics() -> None:
            try:
                configs = media.call_GetVideoAnalyticsConfigurations(
                    ctx, c, media.GetVideoAnalyticsConfigurations())
            except Exception as err:
                rpc_failure(c, err, "GetVideoAnalyticsConfigurations").msg("video")
                return
            for cfg in configs.Configurations:
                try:
                    detail = media.call_GetVideoAnalyticsConfiguration(
                        ctx, c, media.GetVideoAnalyticsConfiguration(ConfigurationToken=cfg.Token))
                    out.AnalyticsConfigurations.append(detail.Configuration)
                except Exception as err:
                    rpc_failure(c, err, "GetVideoAnalyticsConfiguration").msg("video")

        def encoders() -> None:
            try:
                configs = media.call_GetVideoEncoderConfigurations(
                    ctx, c, media.GetVideoEncoderConfigurations())
            except Exception as err:
                rpc_failure(c, err, "GetVideoEncoderConfigurations").msg("video")
                return
            for cfg in configs.Configurations:
                ve = VideoEncoderConfiguration()
                try:
                    ve.Configuration = media.call_GetVideoEncoderConfiguration(
                        ctx, c, media.GetVideoEncoderConfiguration(ConfigurationToken=cfg.Token)).Configuration
                except Exception as err:
                    rpc_failure(c, err, "GetVideoEncoderConfiguration").msg("video")
                try:
                    ve.Options = media.call_GetVideoEncoderConfigurationOptions(
                        ctx, c, media.GetVideoEncoderConfigurationOptions(ConfigurationToken=cfg.Token)).Options
                except Exception as err:
                    rpc_failure(c, err, "GetVideoEncoderConfigurationOptions").msg("video")
                out.Encoders.append(ve)

        for f in (sources, analytics, encoders):
            wg.go(f)
        wg.wait()
        return out

    def fetch_media_audio(self, ctx: Context) -> Audio:
        out = Audio()
        c = self._client
        wg = WaitGroup()

        def sources() -> None:
            try:
                srcs = media.call_GetAudioSources(ctx, c, media.GetAudioSources())
            except Exception as err:
                rpc_failure(c, err, "GetAudioSources").msg("audio")
                return
            shared: list[onvif.AudioSourceConfiguration] = []
            try:
                shared = media.call_GetAudioSourceConfigurations(
                    ctx, c, media.GetAudioSourceConfigurations()).Configurations
            except Exception as err:
                rpc_failure(c, err, "GetAudioSourceConfigurations").msg("audio")
            for src in srcs.AudioSources:
                out.Sources.append(AudioSource(Source=src, Configurations=shared))

        def encoders() -> None:
            try:
                configs = media.call_GetAudioEncoderConfigurations(
                    ctx, c, media.GetAudioEncoderConfigurations())
            except Exception as err:
                rpc_failure(c, err, "GetAudioEncoderConfigurations").msg("audio")
                return
            for cfg in configs.Configurations:
                ae = AudioEncoderConfiguration()
                try:
                    ae.Configuration = media.call_GetAudioEncoderConfiguration(
                        ctx, c, media.GetAudioEncoderConfiguration(ConfigurationToken=cfg.Token)).Configuration
                except Exception as err:
                    rpc_failure(c, err, "GetAudioEncoderConfiguration").msg("audio")
                try:
                    ae.Options = media.call_GetAudioEncoderConfigurationOptions(
                        ctx, c, media.GetAudioEncoderConfigurationOptions(ConfigurationToken=cfg.Token)).Options
                except Exception as err:
                    rpc_failure(c, err, "GetAudioEncoderConfigurationOptions").msg("audio")
                out.Encoders.append(ae)

        # These two stay in one thread, in this order: GetAudioOutputConfigurations reads back
        # what GetAudioOutputs wrote, to attach each configuration to its output.
        def outputs() -> None:
            try:
                got = media.call_GetAudioOutputs(ctx, c, media.GetAudioOutputs())
                for output in got.AudioOutputs:
                    out.Outputs[output.Token] = AudioOutput(Output=output)
            except Exception as err:
                rpc_failure(c, err, "GetAudioOutputs").msg("audio")
            try:
                configurations = media.call_GetAudioOutputConfigurations(
                    ctx, c, media.GetAudioOutputConfigurations())
            except Exception as err:
                rpc_failure(c, err, "GetAudioOutputConfigurations").msg("audio")
                return
            for config in configurations.Configurations:
                ao = out.Outputs.get(config.OutputToken)
                if ao is None:
                    ao = out.Outputs[config.OutputToken] = AudioOutput()
                ao.Configurations.append(config)

        for f in (sources, encoders, outputs):
            wg.go(f)
        wg.wait()
        return out
