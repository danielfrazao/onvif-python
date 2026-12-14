# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Ports of networking/{context,wsa_action,wssecurity,redirect,wsa_to}_test.go."""

import threading
import time

import pytest

from onvif import context, etree, networking, utils
from onvif.goerrors import errors_is
from onvif.goxml import struct, xf
from onvif.networking import ClientAuth, ClientInfo, HTTPClient, new_client, send_soap, service_of

from httptest import Reply, Server


def black_hole():
    release = threading.Event()

    def h(req):
        release.wait(10)
        raise ConnectionError
    srv = Server(h)
    return srv, release


def test_context_deadline_bounds_the_request():
    srv, release = black_hole()
    try:
        ctx, cancel = context.with_timeout(context.background(), 0.25)
        start = time.time()
        with pytest.raises(Exception) as e:
            send_soap(ctx, HTTPClient(), srv.url, "<Envelope/>")
        cancel()
        assert errors_is(e.value, context.DeadlineExceeded)
        assert time.time() - start < 5
    finally:
        release.set()
        srv.close()


def test_context_cancel_unblocks_the_request():
    srv, release = black_hole()
    try:
        ctx, cancel = context.with_cancel(context.background())
        threading.Timer(0.2, cancel).start()
        start = time.time()
        with pytest.raises(Exception) as e:
            send_soap(ctx, HTTPClient(), srv.url, "<Envelope/>")
        assert errors_is(e.value, context.Canceled)
        assert time.time() - start < 5
    finally:
        release.set()
        srv.close()


def test_default_client_carries_a_timeout():
    c = new_client(ClientInfo(Xaddr="192.0.2.1:80"), None)
    assert c._http_client.timeout == networking.DEFAULT_TIMEOUT


@struct
class ActorRequest:
    __xml_name__ = "tev:PullMessages"

    def wsa_action(self):
        return "http://www.onvif.org/ver10/events/wsdl/PullPointSubscription/PullMessagesRequest"


@struct
class PlainRequest:
    __xml_name__ = "tds:GetSystemDateAndTime"


@struct
class AddressedRequest:
    __xml_name__ = "tev:PullMessages"
    To: str = xf("-")

    def wsa_to(self):
        return self.To


class Capture:
    def __init__(self):
        self.paths, self.bodies = [], []
        self.srv = Server(self.handle)

    def handle(self, req):
        self.paths.append(req.path)
        self.bodies.append(req.body.decode())
        return Reply(body="<Envelope/>")

    def client(self, auth=None, endpoint_path=None, request=None):
        c = new_client(ClientInfo(Xaddr=self.srv.addr), HTTPClient())
        if auth is not None:
            c.set_auth(auth)
        if endpoint_path is not None:
            c.add_endpoint(service_of(request), self.srv.url + endpoint_path)
        return c


@pytest.mark.parametrize("request_,want", [(ActorRequest(), True), (PlainRequest(), False)])
def test_call_method_emits_wsa_action_only_when_declared(request_, want):
    cap = Capture()
    try:
        c = cap.client(endpoint_path="", request=request_)
        c.call_method(context.background(), request_).body.close()
        body = cap.bodies[0]
        assert ("Action" in body) == want, body
        if want:
            assert body.count("<wsa:Action>") == 1
            assert ActorRequest().wsa_action() in body
            assert "mustUnderstand" not in body
    finally:
        cap.srv.close()


def capture_envelope(auth):
    cap = Capture()
    try:
        c = cap.client(auth=auth, endpoint_path="", request=PlainRequest())
        c.call_method(context.background(), PlainRequest()).body.close()
        return cap.bodies[0]
    finally:
        cap.srv.close()


def test_empty_password_still_sends_a_username_token():
    env = capture_envelope(ClientAuth("admin", ""))
    assert "UsernameToken" in env and "admin" in env
    for want in ("Nonce", "Created", "Password"):
        assert want in env


def test_no_credentials_sends_no_token():
    assert "UsernameToken" not in capture_envelope(ClientAuth())


def test_password_with_an_empty_username_sends_nothing():
    env = capture_envelope(ClientAuth(Password="secret"))
    assert "UsernameToken" not in env and "secret" not in env


SECRET_BODY = "<Envelope><Header><UsernameToken>SUPER-SECRET-DIGEST</UsernameToken></Header></Envelope>"


def redirect_pair():
    hits = {"camera": 0, "attacker": 0}

    def attacker_h(req):
        hits["attacker"] += 1
        return Reply(500)
    attacker = Server(attacker_h)

    def camera_h(req):
        hits["camera"] += 1
        return Reply(307, headers=[("Location", attacker.url + "/collect")])
    camera = Server(camera_h)
    return camera, attacker, hits


@pytest.mark.parametrize("supplied", [None, HTTPClient()])
def test_redirect_does_not_replay_credentials(supplied):
    camera, attacker, hits = redirect_pair()
    try:
        c = new_client(ClientInfo(Xaddr=camera.addr), supplied)
        resp = send_soap(context.background(), c._http_client, camera.url, SECRET_BODY)
        assert hits["attacker"] == 0
        assert hits["camera"] == 1
        assert resp.status_code == 307
        with pytest.raises(Exception) as e:
            networking.read_and_parse(resp, PlainRequest(), "Probe")
        assert errors_is(e.value, utils.ErrHTTP)
        assert "307" in str(e.value)
    finally:
        camera.close()
        attacker.close()


def test_a_plain_client_does_follow_redirects():
    # The counterpart, showing the test above exercises something.
    camera, attacker, hits = redirect_pair()
    try:
        send_soap(context.background(), HTTPClient(), camera.url, SECRET_BODY).body.close()
        assert hits["attacker"] == 1
    finally:
        camera.close()
        attacker.close()


def test_caller_check_redirect_is_preserved():
    camera, attacker, _ = redirect_pair()
    called = []

    def check(req, via):
        called.append(1)
        return networking.http.ErrUseLastResponse
    try:
        c = new_client(ClientInfo(Xaddr=camera.addr), HTTPClient(check_redirect=check))
        send_soap(context.background(), c._http_client, camera.url, SECRET_BODY).body.close()
        assert len(called) == 1
    finally:
        camera.close()
        attacker.close()


SUBSCRIPTION_PATH = "/onvif/Subscription?Idx=7"


def test_call_method_addresses_the_declared_target():
    cap = Capture()
    try:
        c = cap.client(endpoint_path="/onvif/events", request=AddressedRequest())
        c.call_method(context.background(), AddressedRequest(To=cap.srv.url + SUBSCRIPTION_PATH)).body.close()
        assert cap.paths == [SUBSCRIPTION_PATH]
        body = cap.bodies[0]
        assert body.count("<wsa:To>") == 1
        assert cap.srv.url + SUBSCRIPTION_PATH in body
        assert "mustUnderstand" not in body
    finally:
        cap.srv.close()


@pytest.mark.parametrize("request_", [AddressedRequest(), PlainRequest()])
def test_call_method_routes_on_the_package_when_no_target_is_declared(request_):
    cap = Capture()
    try:
        c = cap.client(endpoint_path="/onvif/events", request=request_)
        c.call_method(context.background(), request_).body.close()
        assert cap.paths[0] == "/onvif/events"
        assert "wsa:To" not in cap.bodies[0]
    finally:
        cap.srv.close()


def test_a_declared_target_needs_no_advertised_service():
    cap = Capture()
    try:
        c = cap.client()
        c.call_method(context.background(), AddressedRequest(To=cap.srv.url + SUBSCRIPTION_PATH)).body.close()
        assert cap.paths[0] == SUBSCRIPTION_PATH
    finally:
        cap.srv.close()


def test_wsa_to_survives_an_ampersand():
    messy = "/onvif/Subscription?Idx=7&sid=a<b"
    cap = Capture()
    try:
        c = cap.client()
        c.call_method(context.background(), AddressedRequest(To=cap.srv.url + messy)).body.close()
        doc = etree.Document()
        doc.read_from_string(cap.bodies[0])
        to = doc.find_element("//To")
        assert to is not None
        assert to.text() == cap.srv.url + messy
    finally:
        cap.srv.close()
