# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Ports of device/namespace_test.go and {media,ptz,analytics}/wsdl_conformance_test.go."""

import pytest

from onvif import analytics, device, gojson, goxml, media, ptz
from onvif.goxml import struct, xf

STORAGE_RESPONSE = """<?xml version="1.0"?>
<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope"
            xmlns:tds="http://www.onvif.org/ver10/device/wsdl">
 <s:Body>
  <tds:GetStorageConfigurationsResponse>
   <tds:StorageConfigurations token="disk0">
     <tds:Data>
       <tds:LocalPath>/mnt/sd0</tds:LocalPath>
       <tds:StorageUri>nfs://192.168.1.9/export</tds:StorageUri>
       <tds:User>
         <tds:UserName>storage-account</tds:UserName>
         <tds:Password>STORAGE-SECRET</tds:Password>
       </tds:User>
     </tds:Data>
   </tds:StorageConfigurations>
  </tds:GetStorageConfigurationsResponse>
 </s:Body>
</s:Envelope>"""


@struct
class _Body:
    GetStorageConfigurationsResponse: device.GetStorageConfigurationsResponse = xf(
        factory=device.GetStorageConfigurationsResponse)


@struct
class _Env:
    Body: _Body = xf(factory=_Body)


def test_storage_configuration_unmarshals():
    got = goxml.unmarshal(STORAGE_RESPONSE, _Env).Body.GetStorageConfigurationsResponse.StorageConfigurations
    assert len(got) == 1
    assert got[0].Data.LocalPath == "/mnt/sd0"
    assert got[0].Data.User.UserName == "storage-account"


def test_storage_credential_password_is_not_serialised_to_json():
    b = gojson.marshal(device.UserCredential(UserName="storage-account", Password="STORAGE-SECRET"))
    assert "STORAGE-SECRET" not in b and "storage-account" in b
    assert "STORAGE-SECRET" in goxml.marshal(device.UserCredential(Password="STORAGE-SECRET"))


def test_device_request_wire_format_unchanged():
    got = goxml.marshal(device.GetCapabilities(Category="All"))
    assert "<tds:GetCapabilities>" in got and "<tds:Category>All</tds:Category>" in got


def test_set_dynamic_dns_omits_what_it_was_not_given():
    got = goxml.marshal(device.SetDynamicDNS(Type="ServerUpdates"))
    assert "<tds:TTL>" not in got and "<tds:Name>" not in got
    assert "<tds:Type>ServerUpdates</tds:Type>" in got


def test_set_metadata_configuration_names_its_own_operation():
    got = goxml.marshal(media.SetMetadataConfiguration())
    assert "GetDeviceInformation" not in got
    assert got.startswith("<trt:SetMetadataConfiguration>")


@pytest.mark.parametrize("cls", [
    media.GetVideoSourceConfigurationOptions, media.GetVideoEncoderConfigurationOptions,
    media.GetAudioSourceConfigurationOptions, media.GetAudioEncoderConfigurationOptions,
    media.GetMetadataConfigurationOptions, media.GetAudioOutputConfigurationOptions,
    media.GetAudioDecoderConfigurationOptions])
def test_configuration_options_follow_the_wsdl_sequence(cls):
    got = goxml.marshal(cls(ConfigurationToken="C1"))
    assert "ProfileToken" not in got
    assert "<trt:ConfigurationToken>C1</trt:ConfigurationToken>" in got


def test_configuration_options_order():
    got = goxml.marshal(media.GetVideoEncoderConfigurationOptions(ConfigurationToken="C1", ProfileToken="P1"))
    assert 0 <= got.index("ConfigurationToken") < got.index("ProfileToken")


def test_operate_preset_tour_children_use_the_service_namespace():
    got = goxml.marshal(ptz.OperatePresetTour())
    assert "onvif:" not in got
    assert "<tptz:PresetTourToken>" in got and "<tptz:Operation>" in got


def test_get_configuration_sends_the_configuration_token():
    got = goxml.marshal(ptz.GetConfiguration(PTZConfigurationToken="PTZCfg_9"))
    assert "ProfileToken" not in got
    assert "<tptz:PTZConfigurationToken>PTZCfg_9</tptz:PTZConfigurationToken>" in got


def test_get_configuration_options_sends_the_configuration_token():
    got = goxml.marshal(ptz.GetConfigurationOptions(ConfigurationToken="PTZCfg_9"))
    assert "ProfileToken" not in got
    assert "<tptz:ConfigurationToken>PTZCfg_9</tptz:ConfigurationToken>" in got


def test_stop_with_no_axis_named_stops_everything():
    got = goxml.marshal(ptz.Stop(ProfileToken="Profile_1"))
    assert "<tptz:PanTilt>" not in got and "<tptz:Zoom>" not in got
    assert "<tptz:PanTilt>true</tptz:PanTilt>" in goxml.marshal(ptz.Stop(ProfileToken="Profile_1", PanTilt=True))


@pytest.mark.parametrize("request_,absent", [
    (ptz.GotoPreset(ProfileToken="P1", PresetToken="Preset_3"), "Speed"),
    (ptz.GotoHomePosition(ProfileToken="P1"), "Speed"),
    (ptz.RelativeMove(ProfileToken="P1"), "Speed"),
    (ptz.AbsoluteMove(ProfileToken="P1"), "Speed"),
    (ptz.GeoMove(ProfileToken="P1"), "Speed"),
    (ptz.ContinuousMove(ProfileToken="P1"), "Timeout"),
])
def test_optional_move_parameters_are_omitted_when_unset(request_, absent):
    got = goxml.marshal(request_)
    assert absent not in got
    assert "<tptz:ProfileToken>P1</tptz:ProfileToken>" in got


def test_create_analytics_modules_uses_the_analytics_namespace():
    got = goxml.marshal(analytics.CreateAnalyticsModules())
    assert "tev:" not in got and got.startswith("<tan:CreateAnalyticsModules>")
