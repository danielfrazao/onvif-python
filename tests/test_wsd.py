# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The WS-Discovery parsing the Go library takes from go-wsd."""

from onvif import context, wsd
from onvif.wsd import _Reply, _discover_on_interface, parse_probe_matches


def match(msg_id, uuid, xaddrs, types="dn:NetworkVideoTransmitter"):
    return ('<?xml version="1.0"?><s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope" '
            'xmlns:a="http://schemas.xmlsoap.org/ws/2004/08/addressing" '
            'xmlns:d="http://schemas.xmlsoap.org/ws/2005/04/discovery" '
            'xmlns:dn="http://www.onvif.org/ver10/network/wsdl">'
            f'<s:Header><a:RelatesTo>{msg_id}</a:RelatesTo></s:Header><s:Body><d:ProbeMatches><d:ProbeMatch>'
            f'<a:EndpointReference><a:Address>{uuid}</a:Address></a:EndpointReference>'
            f'<d:Types>{types}</d:Types><d:XAddrs>{xaddrs}</d:XAddrs>'
            '</d:ProbeMatch></d:ProbeMatches></s:Body></s:Envelope>')


def test_probe_match_is_bound_to_its_probe():
    assert parse_probe_matches(match("urn:uuid:other", "urn:uuid:x", "http://10.0.0.1/onvif/device_service"),
                               "urn:uuid:mine") == []
    got = parse_probe_matches(match("urn:uuid:mine", "urn:uuid:x", "http://10.0.0.1/onvif/device_service"),
                              "urn:uuid:mine")
    assert got[0].UUID == "urn:uuid:x"
    assert got[0].Types == ["{http://www.onvif.org/ver10/network/wsdl}NetworkVideoTransmitter"]


def test_xaddrs_carrying_an_account_or_another_scheme_are_dropped():
    got = parse_probe_matches(match("m", "urn:uuid:x", "http://admin@10.0.0.1/a ftp://10.0.0.1/ "
                                    "http://[fe80::1]:8080/onvif/device_service"), "m")
    assert got[0].XAddrs == ["http://[fe80::1]:8080/onvif/device_service"]


def test_discover_keeps_the_first_xaddr_and_dedupes():
    payload = match("m", "urn:uuid:x", "http://10.0.0.1:80/onvif/device_service http://10.0.0.2/x")
    other = match("m", "urn:uuid:y", "http://10.0.0.3/x", types="p:Printer")

    def send(ctx, itf, opts):
        return "m", [_Reply(payload, ("10.0.0.1", 3702)), _Reply(payload, ("10.0.0.1", 3702)),
                     _Reply(other, ("10.0.0.3", 3702))]
    got = _discover_on_interface(context.background(), "eth0", wsd.ProbeOptions(), send)
    assert [(d.Xaddr, d.UUID) for d in got] == [("10.0.0.1:80", "urn:uuid:x")]


def test_the_probe_message_is_the_2005_draft_by_default():
    msg = wsd.build_probe_message("urn:uuid:1", [], [], wsd.DRAFT2005).string()
    assert "http://schemas.xmlsoap.org/ws/2005/04/discovery/Probe" in msg
    assert "<a:MessageID>urn:uuid:1</a:MessageID>" in msg
    assert "<d:Types/>" in msg
