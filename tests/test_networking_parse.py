# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Ports of networking/{readandparse,endpoint}_test.go."""

import threading

import pytest

from onvif import context, networking, utils
from onvif.goerrors import errors_is
from onvif.goxml import struct, xf
from onvif.networking import ClientInfo, HTTPClient, new_client, read_and_parse, send_soap

from httptest import Reply, Server


@struct
class _Empty:
    pass


@struct
class _Body:
    GetProfilesResponse: _Empty = xf(factory=_Empty)


@struct
class _Out:
    Body: _Body = xf(factory=_Body)


def reply(handler):
    srv = Server(handler)
    resp = send_soap(context.background(), HTTPClient(), srv.url, "<Probe/>")
    return srv, resp


def parse(handler, tag="GetProfiles"):
    srv, resp = reply(handler)
    try:
        read_and_parse(resp, _Out(), tag)
    except Exception as e:
        return e
    finally:
        srv.close()
    return None


def test_read_and_parse_names_the_operation_malformed():
    err = parse(lambda r: Reply(body="this is not XML at all"), "GetCapabilities")
    assert err is not None and "GetCapabilities" in str(err)


def test_read_and_parse_names_the_operation_non_200():
    err = parse(lambda r: Reply(500))
    assert errors_is(err, utils.ErrHTTP)
    assert "GetProfiles" in str(err) and "500" in str(err)


def test_read_and_parse_bounds_the_response_size():
    chunk = b"A" * (1 << 16)
    srv, resp = reply(lambda r: Reply(stream=lambda: chunk))
    result = []

    def run():
        try:
            read_and_parse(resp, _Out(), "GetSystemLog")
            result.append(None)
        except Exception as e:
            result.append(e)
    t = threading.Thread(target=run)
    t.start()
    t.join(60)
    srv.close()
    assert result, "the response size is unbounded"
    err = result[0]
    assert err is not None and "GetSystemLog" in str(err) and "exceeds" in str(err)


FAULT_NOT_AUTHORIZED = """<?xml version="1.0"?>
<env:Envelope xmlns:env="http://www.w3.org/2003/05/soap-envelope"
              xmlns:ter="http://www.onvif.org/ver10/error">
 <env:Body><env:Fault>
  <env:Code><env:Value>env:Sender</env:Value>
   <env:Subcode><env:Value>ter:NotAuthorized</env:Value></env:Subcode></env:Code>
  <env:Reason><env:Text xml:lang="en">Sender not Authorized</env:Text></env:Reason>
 </env:Fault></env:Body>
</env:Envelope>"""


@pytest.mark.parametrize("status", [200, 400, 500])
def test_read_and_parse_surfaces_the_soap_fault(status):
    err = parse(lambda r: Reply(status, FAULT_NOT_AUTHORIZED, [("Content-Type", "application/soap+xml")]))
    assert errors_is(err, utils.ErrSOAPFault)
    assert "ter:NotAuthorized" in str(err) and "GetProfiles" in str(err)
    if status != 200:
        assert errors_is(err, utils.ErrHTTP)


@pytest.mark.parametrize("status,body,want", [
    (400, FAULT_NOT_AUTHORIZED, True),
    (200, FAULT_NOT_AUTHORIZED, True),
    (401, "not xml at all", True),
    (403, "", True),
    (400, FAULT_NOT_AUTHORIZED.replace("ter:NotAuthorized", "ter:ActionNotSupported"), False),
    (500, "boom", False),
])
def test_read_and_parse_recognises_a_rejected_credential(status, body, want):
    err = parse(lambda r: Reply(status, body))
    assert err is not None
    assert errors_is(err, utils.ErrNotAuthorized) == want


@pytest.mark.parametrize("challenges,want", [
    (['Digest realm="IP Camera", nonce="deadbeef"'], True),
    ([], False),
    (['Basic realm="IP Camera"'], False),
    (['Basic realm="x"', 'Digest realm="y"'], True),
    (['Basic realm="x", Digest realm="y"'], True),
    (['digest realm="x"'], True),
    (['Basic realm="Digest"'], False),
])
def test_read_and_parse_names_a_digest_challenge(challenges, want):
    err = parse(lambda r: Reply(401, headers=[("WWW-Authenticate", c) for c in challenges]))
    assert errors_is(err, utils.ErrNotAuthorized)
    assert errors_is(err, utils.ErrDigestOffered) == want


def client_with_endpoints(*keys):
    c = networking.Client(ClientInfo(Xaddr="192.0.2.1:80"), None)
    for k in keys:
        c._endpoints[k] = "http://192.0.2.1/onvif/" + k
    return c


@pytest.mark.parametrize("endpoints,query,want", [
    (["device", "media"], "media", "media"),
    (["device", "events"], "event", "events"),
    (["device", "media"], "ptz", ""),
    ([], "device", ""),
    (["device", "analyticsdevice"], "device", "device"),
    (["device", "analyticsdevice"], "analytics", ""),
    (["analyticsdevice", "analytics"], "analytics", "analytics"),
    (["device", "ptzservice"], "ptz", "ptzservice"),
])
def test_has_endpoint_resolution(endpoints, query, want):
    got, found = client_with_endpoints(*endpoints).has_endpoint(query)
    if not want:
        assert not found
    else:
        assert found and got == "http://192.0.2.1/onvif/" + want


def test_has_endpoint_is_deterministic():
    c = client_with_endpoints("ptzextended", "ptzsvc", "device")
    for _ in range(200):
        assert c.has_endpoint("ptz") == ("http://192.0.2.1/onvif/ptzsvc", True)


def test_get_endpoint_reports_err_no_service():
    with pytest.raises(Exception) as e:
        client_with_endpoints("device", "media")._get_endpoint("ptz")
    assert errors_is(e.value, utils.ErrNoService) and "ptz" in str(e.value)


def test_get_services_returns_a_copy():
    c = client_with_endpoints("device", "media")
    services = c.get_services()
    assert len(services) == 2
    services["media"] = "http://attacker.example/onvif/media"
    del services["device"]
    services["ptz"] = "http://attacker.example/onvif/ptz"
    assert c.get_endpoint("media") == "http://192.0.2.1/onvif/media"
    assert c.has_endpoint("device")[1]
    assert not c.has_endpoint("ptz")[1]


@pytest.mark.parametrize("xaddr,raw,want", [
    ("192.168.1.70:80", "http://192.168.1.70:8000/onvif/Subscription?Idx=7",
     "http://192.168.1.70:8000/onvif/Subscription?Idx=7"),
    ("192.0.2.1:80", "http://160.10.64.10/Subscription?Idx=0", "http://192.0.2.1:80/Subscription?Idx=0"),
    ("203.0.113.5:8080", "http://192.168.1.70:80/onvif/Subscription?Idx=0",
     "http://203.0.113.5:8080/onvif/Subscription?Idx=0"),
    ("192.168.1.70:80", "/onvif/Subscription?Idx=7", "http://192.168.1.70:80/onvif/Subscription?Idx=7"),
    ("[2001:db8::1]:80", "http://[2001:db8::1]:8000/onvif/Subscription?Idx=7",
     "http://[2001:db8::1]:8000/onvif/Subscription?Idx=7"),
    ("192.168.1.70:80", "http://admin@192.168.1.70:8000/onvif/Subscription?Idx=0",
     "http://192.168.1.70:8000/onvif/Subscription?Idx=0"),
    ("192.168.1.70:80", "http://admin@160.10.64.10/onvif/Subscription?Idx=0",
     "http://192.168.1.70:80/onvif/Subscription?Idx=0"),
    ("192.168.1.70:80", "http://[oops", "http://[oops"),
])
def test_at_device_host(xaddr, raw, want):
    assert new_client(ClientInfo(Xaddr=xaddr), None).at_device_host(raw) == want


def test_add_endpoint_drops_an_embedded_credential():
    c = new_client(ClientInfo(Xaddr="192.168.1.70:80"), None)
    c.add_endpoint("Media", "http://admin@192.168.1.70/onvif/media_service")
    assert c.get_endpoint("media") == "http://192.168.1.70:80/onvif/media_service"


def test_get_endpoint_resolves_the_same_way_call_method_does():
    c = new_client(ClientInfo(Xaddr="10.0.0.1:80"), None)
    c.add_endpoint("Events", "http://10.0.0.1/onvif/event_service")
    want, found = c.has_endpoint("event")
    assert found
    assert c.get_endpoint("event") == want
    assert c.get_endpoint("ptz") == ""


@pytest.mark.parametrize("bad", ["http://user@10.0.0.1/onvif/%zz",
                                 "http://user@10.0.0.1:80/bad%", ":://nonsense"])
def test_add_endpoint_refuses_an_unparseable_xaddr(bad):
    c = new_client(ClientInfo(Xaddr="10.0.0.1:80"), None)
    c.add_endpoint("Media", bad)
    assert not c.has_endpoint("media")[1]


def test_add_endpoint_keeps_a_well_formed_xaddr():
    c = new_client(ClientInfo(Xaddr="10.0.0.1:80"), None)
    c.add_endpoint("Media", "http://user@192.168.9.9/onvif/media_service")
    assert c.has_endpoint("media") == ("http://10.0.0.1:80/onvif/media_service", True)
