# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Ports of sdk/{absence,auth_report,clock_offset,profile_s,fanout,ptz_token,stream_uri,
uri_redaction}_test.go."""

import dataclasses
import datetime as dt
import io
import re
import threading
import time
import typing

import pytest

from onvif import context, goxml, networking, ptz, sdk, utils, xsd, zlog
from onvif.goerrors import errors_is
from onvif.networking import ClientAuth, ClientInfo, new_client
from onvif.sdk import appliance_log
from onvif.sdk.clock import device_clock_offset
from onvif.sdk.redact import redact_uris
from onvif.xsd import onvif

from httptest import Reply
from sdkstub import CT, capabilities, fault_body, profile_s, soap, stub

SDT = soap("<tds:GetSystemDateAndTimeResponse/>")


@pytest.fixture
def servers():
    made = []
    yield made
    for s in made:
        s.close()


# -- absence_test.go ----------------------------------------------------------------------

def test_a_field_never_answered_is_not_reported_as_a_value(servers):
    def h(req, host):
        if "GetSystemDateAndTime" in req:
            return SDT
        if "GetCapabilities" in req:
            return capabilities(host, ("Device", "Media", "Events", "PTZ"))
        return Reply(400, fault_body("ter:ActionNotSupported", "Operation not supported"), CT)
    srv = stub(h)
    servers.append(srv)
    p = profile_s(srv, ClientAuth("operator", "hunter2"))
    ctx = context.background()
    assert p.fetch_device_security(ctx).ClientCertificateMode is None
    assert p.fetch_event(ctx).Capabilities is None
    assert p.fetch_ptz(ctx).Capabilities is None
    assert p.fetch_media(ctx).Capabilities is None


# -- auth_report_test.go --------------------------------------------------------------------

def rejecting_stub(servers, challenge=""):
    def h(req, host):
        if "GetSystemDateAndTime" in req:
            return SDT
        if "GetCapabilities" in req:
            return capabilities(host)
        if challenge:
            return Reply(401, headers=[("WWW-Authenticate", challenge)])
        return Reply(400, fault_body("ter:NotAuthorized", "Sender not Authorized"), CT)
    srv = stub(h)
    servers.append(srv)
    return profile_s(srv, ClientAuth("operator", "wrong"))


@pytest.fixture
def sink():
    buf = io.StringIO()
    saved, level = appliance_log.Logger, zlog.global_level()
    appliance_log.Logger = zlog.Logger(zlog.JSONWriter(buf), timestamp=False)
    zlog.set_global_level(zlog.TRACE)

    def lines(level_name):
        return [l for l in buf.getvalue().splitlines() if f'"level":"{level_name}"' in l]
    yield lines
    appliance_log.Logger = saved
    zlog.set_global_level(level)


def test_a_rejected_credential_is_reported_once_per_appliance(servers, sink):
    p = rejecting_stub(servers)
    ctx = context.background()
    p.fetch_device_system(ctx)
    p.fetch_device_security(ctx)
    p.fetch_media(ctx)
    p.fetch_media_profiles(ctx)
    warnings = sink("warn")
    assert len(warnings) == 1, warnings
    assert "NotAuthorized" in warnings[0]
    assert sink("trace")


def test_a_digest_challenge_is_named_without_excusing_the_credentials(servers, sink):
    p = rejecting_stub(servers, 'Digest realm="IP Camera", nonce="deadbeef"')
    p.fetch_device_system(context.background())
    p.fetch_media_profiles(context.background())
    warnings = sink("warn")
    assert len(warnings) == 1
    assert "digest" in warnings[0].lower()
    assert "rejected the credentials" in warnings[0]


# -- clock_offset_test.go -----------------------------------------------------------------

CREATED = re.compile(r"<(?:[A-Za-z0-9]+:)?Created[^>]*>([^<]+)</(?:[A-Za-z0-9]+:)?Created>")


def system_date_and_time(at):
    return soap("<tds:GetSystemDateAndTimeResponse><tds:SystemDateAndTime>"
                "<tt:DateTimeType>NTP</tt:DateTimeType><tt:DaylightSavings>false</tt:DaylightSavings>"
                f"<tt:UTCDateTime><tt:Time><tt:Hour>{at.hour}</tt:Hour><tt:Minute>{at.minute}</tt:Minute>"
                f"<tt:Second>{at.second}</tt:Second></tt:Time><tt:Date><tt:Year>{at.year}</tt:Year>"
                f"<tt:Month>{at.month}</tt:Month><tt:Day>{at.day}</tt:Day></tt:Date></tt:UTCDateTime>"
                "</tds:SystemDateAndTime></tds:GetSystemDateAndTimeResponse>")


def clock_stub(servers, sdt_reply):
    created = []

    def h(req, host):
        if "GetSystemDateAndTime" not in req:
            m = CREATED.search(req)
            if m and not created:
                created.append(m.group(1))
        if "GetSystemDateAndTime" in req:
            return sdt_reply
        if "GetCapabilities" in req:
            return capabilities(host)
        return soap("<tds:Empty/>")
    srv = stub(h)
    servers.append(srv)
    profile_s(srv, ClientAuth("admin", "secret")).fetch_device_descriptor(context.background())
    assert created, "no Created stamp captured"
    raw = created[0]
    return raw, dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))


def test_ws_security_created_uses_the_device_clock(servers):
    device_clock = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=10)
    raw, stamped = clock_stub(servers, system_date_and_time(device_clock))
    assert abs((stamped - device_clock).total_seconds()) <= 2
    assert (stamped - dt.datetime.now(dt.timezone.utc)).total_seconds() >= 300
    assert raw.endswith("Z")


def test_clock_offset_is_zero_when_utc_date_time_is_absent(servers):
    _, stamped = clock_stub(servers, SDT)
    assert abs((stamped - dt.datetime.now(dt.timezone.utc)).total_seconds()) <= 5


LOCAL = dt.datetime(2026, 8, 31, 12, 0, 0, tzinfo=dt.timezone.utc)


def sdt(y, mo, d, h, mi, s):
    return onvif.SystemDateTime(UTCDateTime=onvif.DateTime(
        Date=onvif.Date(Year=y, Month=mo, Day=d), Time=onvif.Time(Hour=h, Minute=mi, Second=s)))


def test_device_clock_offset():
    assert device_clock_offset(LOCAL, sdt(2026, 8, 31, 12, 10, 0)) == 600
    assert device_clock_offset(LOCAL, sdt(2026, 8, 31, 11, 30, 0)) == -1800
    assert device_clock_offset(LOCAL, onvif.SystemDateTime()) == 0
    assert device_clock_offset(LOCAL, sdt(1970, 1, 1, 0, 0, 0)) < -100000 * 3600


def test_device_now_is_utc():
    c = new_client(ClientInfo(Xaddr="192.0.2.1:80"), None)
    c.set_clock_offset(90 * 60)
    assert c.clock_offset() == 5400
    assert c.device_now().utcoffset() == dt.timedelta(0)


# -- profile_s_test.go ----------------------------------------------------------------------

def stub_appliance(servers, *services):
    def h(req, host):
        if "GetCapabilities" not in req:
            return SDT
        return capabilities(host, services)
    srv = stub(h)
    servers.append(srv)
    client = new_client(ClientInfo(Xaddr=srv.addr), None)
    sdk.wrap_client(context.background(), client, ClientAuth())
    return client


def test_profile_s_gate_ignores_conditional_services(servers):
    p, ok = sdk.new_profile_s(stub_appliance(servers, "Device", "Media"))
    assert ok and not p.has_ptz() and not p.has_event()


def test_profile_s_conditional_operation_reports_err_no_service(servers):
    p, ok = sdk.new_profile_s(stub_appliance(servers, "Device", "Media"))
    with pytest.raises(Exception) as e:
        p.ContinuousMove(context.background(), ptz.ContinuousMove())
    assert errors_is(e.value, utils.ErrNoService)


@pytest.mark.parametrize("services", [("Device",), ("Imaging",)])
def test_profile_s_gate_requires_mandatory_services(servers, services):
    assert not sdk.new_profile_s(stub_appliance(servers, *services))[1]


# -- fanout_test.go -----------------------------------------------------------------------

REPLY_DELAY = 0.04
KNOWN_OPERATIONS = ["GetVideoSourceConfigurations", "GetAudioSourceConfigurations",
                    "GetVideoSources", "GetAudioSources", "GetProfile", "GetProfiles"]


class ConcurrencyStub:
    def __init__(self, body):
        self.lock = threading.Lock()
        self.in_flight = self.peak = 0
        self.counts = {}

        def h(req, host):
            with self.lock:
                self.in_flight += 1
                self.peak = max(self.peak, self.in_flight)
            try:
                if "GetSystemDateAndTime" not in req and "GetCapabilities" not in req:
                    with self.lock:
                        for op in KNOWN_OPERATIONS:
                            if any(f"<{p}:{op}{e}" in req for p in ("tds", "trt") for e in ("/>", ">")):
                                self.counts[op] = self.counts.get(op, 0) + 1
                                break
                    time.sleep(REPLY_DELAY)
                return body(req, host)
            finally:
                with self.lock:
                    self.in_flight -= 1
        self.srv = stub(h)

    def count(self, op):
        with self.lock:
            return self.counts.get(op, 0)


def cap3(host):
    return capabilities(host, ("Device", "Media", "PTZ"))


def test_fetch_device_system_issues_its_calls_concurrently(servers):
    s = ConcurrencyStub(lambda req, host: cap3(host) if "GetCapabilities" in req else
                        SDT if "GetSystemDateAndTime" in req else soap("<tds:Empty/>"))
    servers.append(s.srv)
    p = profile_s(s.srv, ClientAuth("admin", "admin"))
    start = time.time()
    p.fetch_device_system(context.background())
    elapsed = time.time() - start
    assert s.peak >= 2
    assert elapsed <= 9 * REPLY_DELAY / 2 + 0.3  # some slack for Python thread start-up


def test_fetch_media_profiles_populates_every_profile(servers):
    tokens = ["Profile_1", "Profile_2", "Profile_3", "Profile_4"]

    def body(req, host):
        if "GetSystemDateAndTime" in req:
            return SDT
        if "GetCapabilities" in req:
            return cap3(host)
        if "GetProfiles" in req:
            return soap("<trt:GetProfilesResponse>" + "".join(
                f'<tt:Profiles token="{t}"></tt:Profiles>' for t in tokens) + "</trt:GetProfilesResponse>")
        return soap("<tds:Empty/>")
    s = ConcurrencyStub(body)
    servers.append(s.srv)
    profiles = profile_s(s.srv, ClientAuth("admin", "admin")).fetch_media_profiles(context.background())
    assert sorted(profiles.Profiles) == tokens
    assert all(v is not None for v in profiles.Profiles.values())
    assert s.count("GetProfile") == len(tokens)


def test_source_configurations_are_fetched_once(servers):
    def body(req, host):
        if "GetSystemDateAndTime" in req:
            return SDT
        if "GetCapabilities" in req:
            return cap3(host)
        if "GetVideoSources" in req:
            return soap("<trt:GetVideoSourcesResponse>" + "".join(
                f'<trt:VideoSources token="VS_{i}"></trt:VideoSources>' for i in (1, 2, 3)) +
                "</trt:GetVideoSourcesResponse>")
        if "GetVideoSourceConfigurations" in req:
            return soap('<trt:GetVideoSourceConfigurationsResponse><trt:Configurations token="VSC_1">'
                        "</trt:Configurations></trt:GetVideoSourceConfigurationsResponse>")
        return soap("<tds:Empty/>")
    s = ConcurrencyStub(body)
    servers.append(s.srv)
    video = profile_s(s.srv, ClientAuth("admin", "admin")).fetch_media_video(context.background())
    assert len(video.Sources) == 3
    assert s.count("GetVideoSourceConfigurations") == 1
    assert all(len(src.Configurations) == 1 for src in video.Sources)


def test_fetch_media_audio_outputs_stay_consistent(servers):
    def body(req, host):
        if "GetSystemDateAndTime" in req:
            return SDT
        if "GetCapabilities" in req:
            return cap3(host)
        if "GetAudioOutputConfigurations" in req:
            return soap('<trt:GetAudioOutputConfigurationsResponse><trt:Configurations token="AOC_1">'
                        "<tt:OutputToken>AO_1</tt:OutputToken></trt:Configurations>"
                        "</trt:GetAudioOutputConfigurationsResponse>")
        if "GetAudioOutputs" in req:
            return soap('<trt:GetAudioOutputsResponse><trt:AudioOutputs token="AO_1"></trt:AudioOutputs>'
                        "</trt:GetAudioOutputsResponse>")
        return soap("<tds:Empty/>")
    s = ConcurrencyStub(body)
    servers.append(s.srv)
    audio = profile_s(s.srv, ClientAuth("admin", "admin")).fetch_media_audio(context.background())
    assert list(audio.Outputs) == ["AO_1"]
    out = audio.Outputs["AO_1"]
    assert out.Output.Token == "AO_1"
    assert [c.Token for c in out.Configurations] == ["AOC_1"]


# -- ptz_token_test.go ----------------------------------------------------------------------

def test_ptz_configuration_is_fetched_by_configuration_token(servers):
    seen = {}
    prof, cfg = "Profile_1", "PTZCfg_9"
    ptz_xml = f'<tt:PTZConfiguration token="{cfg}"><tt:NodeToken>Node_1</tt:NodeToken></tt:PTZConfiguration>'

    def h(req, host):
        if "GetSystemDateAndTime" in req:
            return SDT
        if "GetCapabilities" in req:
            return cap3(host)
        if "GetProfiles" in req:
            return soap(f'<trt:GetProfilesResponse><tt:Profiles token="{prof}">{ptz_xml}</tt:Profiles></trt:GetProfilesResponse>')
        if "GetProfile" in req:
            return soap(f'<trt:GetProfileResponse><trt:Profile token="{prof}">{ptz_xml}</trt:Profile></trt:GetProfileResponse>')
        if "GetConfigurationOptions" in req:
            seen["GetConfigurationOptions"] = req
            return soap("<tptz:GetConfigurationOptionsResponse/>")
        if "GetConfiguration" in req:
            seen["GetConfiguration"] = req
            return soap("<tptz:GetConfigurationResponse/>")
        return soap("<tds:Empty/>")
    srv = stub(h)
    servers.append(srv)
    profile_s(srv).fetch_media_profiles(context.background())
    for op in ("GetConfiguration", "GetConfigurationOptions"):
        assert op in seen
        assert cfg in seen[op] and prof not in seen[op]


# -- stream_uri_test.go ---------------------------------------------------------------------

def stream_token(req):
    i = req.find("<trt:ProfileToken>")
    if i < 0:
        return "unknown"
    rest = req[i + len("<trt:ProfileToken>"):]
    return rest[:rest.find("<")]


def stream_stub(servers, *tokens, fault_for=""):
    def h(req, host):
        if "GetSystemDateAndTime" in req:
            return SDT
        if "GetCapabilities" in req:
            return capabilities(host)
        if "GetProfiles" in req:
            return soap("<trt:GetProfilesResponse>" + "".join(
                f'<tt:Profiles token="{t}"></tt:Profiles>' for t in tokens) + "</trt:GetProfilesResponse>")
        if "GetStreamUri" in req:
            if fault_for and f">{fault_for}<" in req:
                return Reply(400, fault_body("ter:InvalidArgVal", "No stream for this profile"), CT)
            return soap(f"<trt:GetStreamUriResponse><trt:MediaUri><tt:Uri>rtsp://{host}/stream/"
                        f"{stream_token(req)}</tt:Uri></trt:MediaUri></trt:GetStreamUriResponse>")
        return soap("<tds:Empty/>")
    srv = stub(h)
    servers.append(srv)
    return profile_s(srv, ClientAuth("operator", "hunter2"))


def test_stream_uri_carries_no_credentials(servers):
    uri = stream_stub(servers, "Profile_1").fetch_stream_uri(context.background())
    assert uri.startswith("rtsp://")
    assert "hunter2" not in uri and "operator" not in uri and "@" not in uri


def test_stream_uri_is_deterministic(servers):
    p = stream_stub(servers, "Profile_9", "Profile_2", "Profile_1")
    first = p.fetch_stream_uri(context.background())
    assert first
    for _ in range(10):
        assert p.fetch_stream_uri(context.background()) == first


def test_stream_uri_skips_a_profile_that_has_no_uri(servers):
    uri = stream_stub(servers, "Profile_1", "Profile_2", fault_for="Profile_1").fetch_stream_uri(context.background())
    assert uri.endswith("/Profile_2")


def test_stream_uri_is_empty_when_no_profile_answers(servers):
    assert stream_stub(servers, "Profile_1", fault_for="Profile_1").fetch_stream_uri(context.background()) == ""


# -- uri_redaction_test.go -----------------------------------------------------------------

def credentialed_stub(servers):
    creds = "admin:s3cret@"

    def h(req, host):
        if "GetSystemDateAndTime" in req:
            return SDT
        if "GetCapabilities" in req:
            return capabilities(host, ("Device", "Media", "Events"), creds)
        if "GetProfiles" in req:
            return soap('<trt:GetProfilesResponse><tt:Profiles token="Profile_1"></tt:Profiles></trt:GetProfilesResponse>')
        if "GetStreamUri" in req:
            return soap(f"<trt:GetStreamUriResponse><trt:MediaUri><tt:Uri>rtsp://{creds}192.168.9.9:554/"
                        "h264Preview_01_main</tt:Uri></trt:MediaUri></trt:GetStreamUriResponse>")
        if "GetSnapshotUri" in req:
            return soap(f"<trt:GetSnapshotUriResponse><trt:MediaUri><tt:Uri>http://{creds}192.168.9.9:80/"
                        "snap.jpg</tt:Uri></trt:MediaUri></trt:GetSnapshotUriResponse>")
        return soap("<tds:Empty/>")
    srv = stub(h)
    servers.append(srv)
    return profile_s(srv, ClientAuth("operator", "hunter2"))


def test_stream_and_snapshot_uris_drop_their_userinfo(servers):
    uris = credentialed_stub(servers).fetch_media_profile_uris(
        context.background(), sdk.ProtocolRTSP, "Profile_1", sdk.StreamTypeDefault)
    assert uris.Stream.Uri == "rtsp://192.168.9.9:554/h264Preview_01_main"
    assert uris.Snapshot.Uri == "http://192.168.9.9:80/snap.jpg"


def test_dumped_capabilities_carry_no_userinfo(servers):
    d = credentialed_stub(servers).fetch_device_descriptor(context.background())
    assert d.Capabilities is not None
    for got in (d.Capabilities.Device.XAddr, d.Capabilities.Media.XAddr, d.Capabilities.Events.XAddr):
        assert got.startswith("http://") and "@" not in got and "s3cret" not in got


def for_each_uri(v, fn):
    """Visit every field declared xsd.AnyURI reachable from v, filling None and empty lists
    on the way so that every one of them exists."""
    n = 0
    if isinstance(v, list):
        for item in v:
            n += for_each_uri(item, fn)
        return n
    if not dataclasses.is_dataclass(v):
        return 0
    hints = typing.get_type_hints(type(v))
    for f in dataclasses.fields(v):
        h = hints[f.name]
        if h is xsd.AnyURI:
            setattr(v, f.name, fn(getattr(v, f.name)))
            n += 1
            continue
        d = goxml.describe(h)
        cur = getattr(v, f.name)
        if d.kind == goxml.K_PTR and cur is None and d.elem.kind == goxml.K_STRUCT:
            cur = d.elem.cls()
            setattr(v, f.name, cur)
        n += for_each_uri(cur, fn)
    return n


def test_every_uri_in_a_capabilities_is_redacted():
    caps = onvif.Capabilities()
    dirty = "http://admin@10.0.0.1/onvif/x"
    filled = for_each_uri(caps, lambda _: dirty)
    assert filled >= 13
    redact_uris(caps)
    leaked = []
    for_each_uri(caps, lambda u: leaked.append(u) or u if "@" in u else u)
    assert not leaked
