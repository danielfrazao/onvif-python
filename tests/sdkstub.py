# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The stub cameras of the sdk tests."""

from onvif import context, sdk
from onvif.networking import ClientAuth, ClientInfo

from httptest import Reply, Server

CT = [("Content-Type", "application/soap+xml")]


def soap(body):
    return ('<?xml version="1.0"?><s:Envelope '
            'xmlns:s="http://www.w3.org/2003/05/soap-envelope" '
            'xmlns:tds="http://www.onvif.org/ver10/device/wsdl" '
            'xmlns:trt="http://www.onvif.org/ver10/media/wsdl" '
            'xmlns:tptz="http://www.onvif.org/ver20/ptz/wsdl" '
            'xmlns:tt="http://www.onvif.org/ver10/schema"><s:Body>' + body + '</s:Body></s:Envelope>')


def capabilities(host, services=("Device", "Media"), creds=""):
    caps = "".join(f"<tt:{s}><tt:XAddr>http://{creds}{host}/onvif/{s.lower()}_service</tt:XAddr></tt:{s}>"
                   for s in services)
    return soap(f"<tds:GetCapabilitiesResponse><tds:Capabilities>{caps}</tds:Capabilities></tds:GetCapabilitiesResponse>")


def fault_body(subcode, reason):
    return soap("<env:Fault><env:Code><env:Value>env:Sender</env:Value>"
                f"<env:Subcode><env:Value>{subcode}</env:Value></env:Subcode></env:Code>"
                f'<env:Reason><env:Text xml:lang="en">{reason}</env:Text></env:Reason></env:Fault>')


def stub(handler):
    """A server whose handler sees (request body, host) and returns a Reply or a string."""
    holder = {}

    def h(req):
        out = handler(req.body.decode(), holder["srv"].addr)
        return out if isinstance(out, Reply) else Reply(body=out, headers=CT)
    srv = Server(h)
    holder["srv"] = srv
    return srv


def profile_s(srv, auth=ClientAuth(), http_client=None):
    dev = sdk.new_device(context.background(), ClientInfo(Xaddr=srv.addr), auth, http_client)
    p, ok = dev.profile_s()
    assert ok
    return p
