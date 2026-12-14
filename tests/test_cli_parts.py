# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Ports of bin/onvif-cli/{credentials,target,interfaces,record}_test.go."""

import io
import json

import pytest

from onvif import context, credentials, sdk
from onvif.cli.credentials import (SOURCE_BUILT_IN, SOURCE_ENVIRONMENT, blanket_credentials,
                                   credentials_search_path)
from onvif.cli.interfaces import is_virtual_interface_name, probeable_interface_names
from onvif.cli.record import RecordWriter, event_time, item_map, new_event_record
from onvif.cli.target import parse_device_target, uuid_column
from onvif.networking import ClientInfo
from onvif.wsd import interfaces as I

HOME = "/home/operator"


@pytest.mark.parametrize("flag,env,home,want,explicit", [
    ("", "", HOME, ["/home/operator/.onvif", "/etc/onvif"], False),
    ("/srv/onvif", "", HOME, ["/srv/onvif"], True),
    ("", "/opt/onvif", HOME, ["/opt/onvif"], True),
    ("/srv/onvif", "/opt/onvif", HOME, ["/srv/onvif"], True),
    ("", "", "", ["/etc/onvif"], False),
    ("/srv/onvif", "", "", ["/srv/onvif"], True),
])
def test_credentials_search_path(flag, env, home, want, explicit):
    assert credentials_search_path(flag, env, home) == (want, explicit)


@pytest.mark.parametrize("home", ["", ".", "relative/home"])
def test_credentials_search_path_never_yields_a_relative_path(home):
    assert all(b.startswith("/") for b in credentials_search_path("", "", home)[0])


@pytest.mark.parametrize("user,password,set_,source,wuser,wpass", [
    ("", "", False, SOURCE_BUILT_IN, "admin", "admin"),
    ("operator", "s3cret", True, SOURCE_ENVIRONMENT, "operator", "s3cret"),
    ("", "s3cret", True, SOURCE_ENVIRONMENT, "admin", "s3cret"),
    ("operator", "", True, SOURCE_ENVIRONMENT, "operator", ""),
])
def test_blanket_credentials_labels_what_it_actually_sends(user, password, set_, source, wuser, wpass):
    got_source, auth = blanket_credentials(user, password, set_)
    assert got_source == source and auth.Username == wuser and auth.Password == wpass


U = "1419d68a-1dd2-11b2-a105-f44d2e2b1234"
URN = "urn:uuid:" + U


@pytest.mark.parametrize("arg,uuid,xaddr,err", [
    (URN, URN, "", False), ("URN:UUID:" + U, URN, "", False),
    ("urn:uuid:1419D68A-1DD2-11B2-A105-F44D2E2B1234", URN, "", False),
    ("uuid:" + U, URN, "", False), (U, URN, "", False), ("  " + URN + "  ", URN, "", False),
    ("urn:uuid:", "", "", True), ("", "", "", True),
    ("urn:uuid:CAMERA-IN-THE-LOBBY", "urn:uuid:CAMERA-IN-THE-LOBBY", "", False),
    ("urn:uuid:1419d68a-1dd2-11b2-a105-f44d2e2b123", "urn:uuid:1419d68a-1dd2-11b2-a105-f44d2e2b123", "", False),
    ("192.168.1.70:8000", "", "192.168.1.70:8000", False), ("192.168.1.70", "", "192.168.1.70", False),
    ("[2001:db8::1]:80", "", "[2001:db8::1]:80", False), ("2001:db8::1", "", "2001:db8::1", False),
    ("camera.lan:80", "", "camera.lan:80", False), ("nvr", "", "nvr", False),
    (U + ":80", "", U + ":80", False),
])
def test_parse_device_target(arg, uuid, xaddr, err):
    if err:
        with pytest.raises(Exception):
            parse_device_target(arg)
        return
    t = parse_device_target(arg)
    assert (t.Uuid, t.Xaddr) == (uuid, xaddr)
    assert (t.Uuid == "") != (t.Xaddr == "")


@pytest.mark.parametrize("arg", [URN, "URN:UUID:" + U, "uuid:" + U, U, "urn:uuid:CAMERA-IN-THE-LOBBY"])
def test_parse_device_target_and_the_store_agree_on_the_identifier(arg):
    assert credentials.canonical_id(parse_device_target(arg).Uuid) == credentials.canonical_id(arg)


def test_uuid_column_is_output_only():
    assert uuid_column("") == "-" and uuid_column(URN) == URN


VIRTUAL = ["docker0", "docker_gwbridge", "br-e967edea9dcc", "veth1f1a98b", "virbr0", "virbr0-nic",
           "vnet3", "vmnet1", "vboxnet0", "lxdbr0", "lxcbr0", "incusbr0", "fwbr100i0", "podman1",
           "cni-podman0", "nerdctl0", "cni0", "flannel.1", "cali7a3f0b2c1d9", "cilium_host",
           "vxlan.calico", "weave", "datapath", "kube-ipvs0", "genev_sys_6081", "vxlan_sys_4789",
           "ovs-system", "dummy0", "ifb0", "gre0", "gretap0", "tunl0", "sit0", "ip_vti0", "ip6tnl0",
           "ip6gre0", "zt7a3f0b2c1d"]
REAL = ["eth0", "enp4s0", "eno1", "ens33", "enx244bfedfea3e", "wlp3s0", "bond0", "team0", "vlan10",
        "eth0.100", "br0", "bridge0", "br-lan", "br-e967edea9dc", "br-e967edea9dccf", "tun0", "wg0",
        "tailscale0"]


@pytest.mark.parametrize("name", VIRTUAL)
def test_is_virtual_interface_name_true(name):
    assert is_virtual_interface_name(name)


@pytest.mark.parametrize("name", REAL)
def test_is_virtual_interface_name_false(name):
    assert not is_virtual_interface_name(name)


NIC = I.FLAG_UP | I.FLAG_BROADCAST | I.FLAG_MULTICAST
LOOP = I.FLAG_UP | I.FLAG_LOOPBACK
VPN = I.FLAG_UP | I.FLAG_POINT_TO_POINT


def itf(name, flags):
    return I.Interface(0, name, flags)


DEV_HOST = [itf("lo", LOOP), itf("enp4s0", NIC), itf("docker0", NIC), itf("br-e967edea9dcc", NIC),
            itf("veth1f1a98b", NIC), itf("veth1c299c1", NIC), itf("veth6ac5881", NIC)]


@pytest.mark.parametrize("interfaces,all_,probeable,skipped", [
    (DEV_HOST, False, ["enp4s0"], ["docker0", "br-e967edea9dcc", "veth1f1a98b", "veth1c299c1", "veth6ac5881"]),
    (DEV_HOST, True, ["enp4s0", "docker0", "br-e967edea9dcc", "veth1f1a98b", "veth1c299c1", "veth6ac5881"], []),
    ([itf("lo", LOOP), itf("eth0", NIC)], False, ["eth0"], []),
    ([itf("lo", LOOP), itf("docker0", NIC), itf("veth1f1a98b", NIC)], False, [], ["docker0", "veth1f1a98b"]),
    ([itf("wg0", VPN)], False, [], ["wg0"]),
    ([itf("wg0", VPN)], True, ["wg0"], []),
    ([itf("enp4s0", I.FLAG_BROADCAST | I.FLAG_MULTICAST)], False, [], []),
    ([itf("enp4s0", I.FLAG_BROADCAST | I.FLAG_MULTICAST)], True, [], []),
    ([itf("lo", LOOP)], True, [], []),
    ([itf("eth2", NIC), itf("eth0", NIC), itf("eth1", NIC)], False, ["eth2", "eth0", "eth1"], []),
])
def test_probeable_interface_names(interfaces, all_, probeable, skipped):
    assert probeable_interface_names(interfaces, all_) == (probeable, skipped)


RECORDED_AT = 1789048952 * 1_000_000_000 + 118_000_000  # 2026-09-10T14:02:32.118Z
CROSSING = sdk.Notification(
    Topic="tns1:RuleEngine/LineDetector/Crossed", UtcTime="2008-10-10T12:24:57.321Z",
    Source=[sdk.Item("VideoSourceConfigurationToken", "1"), sdk.Item("VideoAnalyticsConfigurationToken", "2"),
            sdk.Item("Rule", "MyImportantFence1")],
    Data=[sdk.Item("ObjectId", "15")])


def encode_records(*records):
    buf = io.StringIO()
    w = RecordWriter(buf, lambda: None)
    for r in records:
        w.write(r)
    return buf.getvalue()


def test_event_record_shape():
    want = ('{"time":"2008-10-10T12:24:57.321Z","received":"2026-09-10T14:02:32.118Z",'
            '"xaddr":"192.168.1.70:80","uuid":"urn:uuid:a3f1c2d4-5b6e-4f70-8a9b-c1d2e3f4a5b6",'
            '"topic":"tns1:RuleEngine/LineDetector/Crossed",'
            '"source":{"Rule":"MyImportantFence1","VideoAnalyticsConfigurationToken":"2",'
            '"VideoSourceConfigurationToken":"1"},"data":{"ObjectId":"15"}}\n')
    dev = ClientInfo("192.168.1.70:80", "urn:uuid:a3f1c2d4-5b6e-4f70-8a9b-c1d2e3f4a5b6")
    assert encode_records(new_event_record(RECORDED_AT, dev, CROSSING)) == want


def test_a_camera_named_by_address_has_no_uuid_key():
    got = encode_records(new_event_record(RECORDED_AT, ClientInfo("192.168.1.71:8000"), CROSSING))
    assert '"uuid"' not in got and '"-"' not in got


def test_one_compact_object_per_line():
    import dataclasses
    spaced = dataclasses.replace(CROSSING, Source=[sdk.Item("Rule", "My Important Fence 1")])
    large = dataclasses.replace(CROSSING, Data=[sdk.Item("Blob", "x" * (8 << 10))])
    dev = ClientInfo("192.168.1.70:80")
    got = encode_records(*(new_event_record(RECORDED_AT, dev, n) for n in (CROSSING, spaced, large)))
    assert got.count("\n") == 3
    for line in got.rstrip("\n").split("\n"):
        assert not line.startswith((" ", "\t"))
        json.loads(line)
    assert '"My Important Fence 1"' in got


def test_every_value_is_a_string():
    import dataclasses
    typed = dataclasses.replace(CROSSING, Data=[sdk.Item("ObjectId", "15"), sdk.Item("State", "true"),
                                                sdk.Item("Likelihood", "0.5")])
    data = json.loads(encode_records(new_event_record(RECORDED_AT, ClientInfo("192.168.1.70:80"), typed)))["data"]
    assert all(isinstance(v, str) for v in data.values())


def test_no_record_contains_a_newline():
    line = encode_records(new_event_record(RECORDED_AT, ClientInfo("192.168.1.70:80"), CROSSING))
    assert line.count("\n") == 1 and "\\n" not in line


@pytest.mark.parametrize("inp,want", [
    ("2008-10-10T12:24:57.321Z", "2008-10-10T12:24:57.321Z"),
    ("2026-09-10T16:02:31+02:00", "2026-09-10T14:02:31Z"),
    ("2026-09-10T14:02:31Z", "2026-09-10T14:02:31Z"),
    ("not a time", "not a time"),
    ("", ""),
])
def test_event_time(inp, want):
    assert event_time(inp) == want


def test_a_duplicate_item_name_keeps_the_last():
    assert item_map([sdk.Item("Rule", "first"), sdk.Item("Rule", "last")]) == {"Rule": "last"}


def test_an_empty_group_is_omitted():
    line = encode_records(new_event_record(RECORDED_AT, ClientInfo("192.168.1.70:80"),
                                           sdk.Notification(Topic="tns1:Device/HardwareFailure/FanFailure")))
    for absent in ('"source"', '"key"', '"data"', '"operation"'):
        assert absent not in line


class _Broken(io.StringIO):
    def write(self, s):
        raise OSError(28, "no space left on device")


def test_a_failed_write_ends_the_run():
    ctx, cancel = context.with_cancel(context.background())
    w = RecordWriter(_Broken(), cancel)
    record = new_event_record(RECORDED_AT, ClientInfo("192.168.1.70:80"), CROSSING)
    with pytest.raises(Exception):
        w.write(record)
    assert ctx.err() is not None
    with pytest.raises(Exception):
        w.write(record)
    assert w.written() == 0 and w.failure() is not None
