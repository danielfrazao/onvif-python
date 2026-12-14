# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Ports of event/{namespace,wsa_action,wsa_to}_test.go and sdk/routing_test.go."""

import os

import pytest

from onvif import device, event, goxml, media, ptz
from onvif.goxml import struct, xf
from envhelp import body_of
from onvif.networking import ClientInfo, WSAActor, WSAAddressee, new_client, service_of

from conftest import REPO

PULL_POINT_RESPONSE = """<?xml version="1.0"?>
<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope"
            xmlns:tev="http://www.onvif.org/ver10/events/wsdl"
            xmlns:wsnt="http://docs.oasis-open.org/wsn/b-2"
            xmlns:wsa="http://www.w3.org/2005/08/addressing">
 <s:Body>
  <tev:CreatePullPointSubscriptionResponse>
    <tev:SubscriptionReference>
      <wsa:Address>http://192.168.1.70:8000/onvif/Subscription?Idx=7</wsa:Address>
    </tev:SubscriptionReference>
    <wsnt:CurrentTime>2026-08-31T10:00:00Z</wsnt:CurrentTime>
  </tev:CreatePullPointSubscriptionResponse>
 </s:Body>
</s:Envelope>"""


def test_pull_point_address_unmarshals():
    r = body_of(PULL_POINT_RESPONSE, event.CreatePullPointSubscriptionResponse)
    assert r.SubscriptionReference.Address == "http://192.168.1.70:8000/onvif/Subscription?Idx=7"


def test_endpoint_reference_marshals_in_the_addressing_namespace():
    b = goxml.marshal(event.EndpointReferenceType(Address="http://listener/notify"))
    assert "http://www.w3.org/2005/08/addressing" in b and "http://listener/notify" in b


def test_filter_unmarshals_from_the_notification_namespace():
    doc = """<Filter xmlns:wsnt="http://docs.oasis-open.org/wsn/b-2">
      <wsnt:TopicExpression Dialect="http://www.onvif.org/ver10/tev/topicExpression/ConcreteSet">tns1:VideoSource//.</wsnt:TopicExpression>
    </Filter>"""
    assert "VideoSource" in goxml.unmarshal(doc, event.FilterType).TopicExpression.TopicKinds


SUBSCRIBE_RESPONSE = """<?xml version="1.0"?>
<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope"
            xmlns:wsnt="http://docs.oasis-open.org/wsn/b-2"
            xmlns:wsa="http://www.w3.org/2005/08/addressing">
 <s:Body><wsnt:SubscribeResponse>
   <wsnt:SubscriptionReference><wsa:Address>http://cam/onvif/Subscription?Idx=3</wsa:Address></wsnt:SubscriptionReference>
   <wsnt:CurrentTime>2026-08-31T10:00:00Z</wsnt:CurrentTime>
   <wsnt:TerminationTime>2026-08-31T10:05:00Z</wsnt:TerminationTime>
 </wsnt:SubscribeResponse></s:Body></s:Envelope>"""


def test_subscribe_response_unmarshals():
    r = body_of(SUBSCRIBE_RESPONSE, event.SubscribeResponse)
    assert r.SubscriptionReference.Address == "http://cam/onvif/Subscription?Idx=3"
    assert "2026-08-31" in r.CurrentTime and "10:05" in r.TerminationTime


def test_renew_response_unmarshals():
    doc = """<RenewResponse xmlns:wsnt="http://docs.oasis-open.org/wsn/b-2">
      <wsnt:TerminationTime>2026-08-31T11:00:00Z</wsnt:TerminationTime>
      <wsnt:CurrentTime>2026-08-31T10:00:00Z</wsnt:CurrentTime>
    </RenewResponse>"""
    r = goxml.unmarshal(doc, event.RenewResponse)
    assert "11:00" in r.TerminationTime and "10:00" in r.CurrentTime


def test_create_pull_point_request_element_names():
    got = goxml.marshal(event.CreatePullPointSubscription(
        InitialTerminationTime="PT1M", SubscriptionPolicy=event.SubscriptionPolicy(ChangedOnly=True)))
    assert "sSubscriptionPolicy" not in got
    assert '<SubscriptionPolicy xmlns="http://www.onvif.org/ver10/events/wsdl"' in got
    assert '<InitialTerminationTime xmlns="http://www.onvif.org/ver10/events/wsdl"' in got


def test_subscribe_request_wire_format_unchanged():
    b = goxml.marshal(event.Subscribe())
    for want in ("<wsnt:Subscribe>", "<wsnt:ConsumerReference>", "<wsnt:Filter>"):
        assert want in b


def test_topic_documentation_is_captured():
    out = goxml.unmarshal("<TopicSet><documentation>what this topic means</documentation></TopicSet>",
                          event.TopicSetType)
    assert "what this topic means" in out.Documentation


ACTIONS = [
    (444, event.GetServiceCapabilities, "http://www.onvif.org/ver10/events/wsdl/EventPortType/GetServiceCapabilitiesRequest"),
    (453, event.CreatePullPointSubscription, "http://www.onvif.org/ver10/events/wsdl/EventPortType/CreatePullPointSubscriptionRequest"),
    (498, event.GetEventProperties, "http://www.onvif.org/ver10/events/wsdl/EventPortType/GetEventPropertiesRequest"),
    (411, event.PullMessages, "http://www.onvif.org/ver10/events/wsdl/PullPointSubscription/PullMessagesRequest"),
    (423, event.Seek, "http://www.onvif.org/ver10/events/wsdl/PullPointSubscription/SeekRequest"),
    (432, event.SetSynchronizationPoint, "http://www.onvif.org/ver10/events/wsdl/PullPointSubscription/SetSynchronizationPointRequest"),
    (543, event.Subscribe, "http://docs.oasis-open.org/wsn/bw-2/NotificationProducer/SubscribeRequest"),
    (510, event.Renew, "http://docs.oasis-open.org/wsn/bw-2/SubscriptionManager/RenewRequest"),
    (525, event.Unsubscribe, "http://docs.oasis-open.org/wsn/bw-2/SubscriptionManager/UnsubscribeRequest"),
]


@pytest.mark.parametrize("line,cls,want", ACTIONS)
def test_event_actions_match_the_wsdl_bindings(line, cls, want):
    assert cls().wsa_action() == want, f"docs/wsdl/event.wsdl:{line}"


def calls(pkg):
    path = os.path.join(REPO, "onvif", pkg, "calls.txt")
    with open(path) as f:
        return [l.split()[0] for l in (x.strip() for x in f) if l and not l.startswith("#")]


def test_every_event_operation_declares_an_action():
    by_name = {cls.__name__: cls for _, cls, _ in ACTIONS}
    ops = calls("event")
    for name in ops:
        assert name in by_name, f"calls.txt lists {name}, which declares no wsa:Action"
        assert isinstance(by_name[name](), WSAActor) and by_name[name]().wsa_action()
    assert len(ops) == len(by_name)


def test_renew_and_unsubscribe_marshal_in_the_notification_namespace():
    assert goxml.marshal(event.Renew()).startswith("<wsnt:Renew>")
    u = goxml.marshal(event.Unsubscribe())
    assert u.startswith("<wsnt:Unsubscribe>") and "<Any>" not in u


MANAGER = {"PullMessages": True, "Seek": True, "SetSynchronizationPoint": True, "Renew": True,
           "Unsubscribe": True, "GetServiceCapabilities": False,
           "CreatePullPointSubscription": False, "GetEventProperties": False, "Subscribe": False}


def test_only_manager_addressed_operations_declare_a_destination():
    ops = calls("event")
    for name in ops:
        assert name in MANAGER
        declares = isinstance(getattr(event, name)(), WSAAddressee)
        assert declares == MANAGER[name], name
    assert len(ops) == len(MANAGER)


@pytest.mark.parametrize("cls", [event.PullMessages, event.Seek, event.SetSynchronizationPoint,
                                 event.Renew, event.Unsubscribe])
def test_the_destination_never_reaches_the_wire(cls):
    got = goxml.marshal(cls(To="http://192.168.1.70:8000/onvif/Subscription?Idx=7"))
    assert "Subscription?Idx=7" not in got and "<To>" not in got


@pytest.mark.parametrize("request_,advertised", [
    (device.GetCapabilities(), "Device"), (media.GetProfiles(), "Media"),
    (ptz.GetNodes(), "PTZ"), (event.GetEventProperties(), "Events")])
def test_request_packages_name_their_onvif_service(request_, advertised):
    c = new_client(ClientInfo(Xaddr="10.0.0.1:80"), None)
    c.add_endpoint(advertised, "http://10.0.0.1/onvif/service")
    assert c.has_endpoint(service_of(request_))[1], service_of(request_)


def test_generated_counts():
    # AGENTS.md: device 89, media 79, ptz 28, event 9, one wrapper per calls.txt line.
    for pkg, n in (("device", 89), ("media", 79), ("ptz", 28), ("event", 9)):
        ops = calls(pkg)
        assert len(ops) == n
        mod = __import__(f"onvif.{pkg}", fromlist=["x"])
        for op in ops:
            assert callable(getattr(mod, "call_" + op))
