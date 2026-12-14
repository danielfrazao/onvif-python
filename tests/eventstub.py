# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""A camera that speaks just enough of the event service: the stub of sdk/pullpoint_test.go."""

import threading

from onvif import context, sdk
from onvif.networking import ClientAuth, ClientInfo, HTTPClient

from httptest import Reply, Server

EVENTS_PATH = "/onvif/events"
SUBSCRIPTION_PATH = "/onvif/Subscription"


def event_soap(body):
    return ('<?xml version="1.0"?><s:Envelope '
            'xmlns:s="http://www.w3.org/2003/05/soap-envelope" '
            'xmlns:tds="http://www.onvif.org/ver10/device/wsdl" '
            'xmlns:tet="http://www.onvif.org/ver10/events/wsdl" '
            'xmlns:wsnt="http://docs.oasis-open.org/wsn/b-2" '
            'xmlns:wsa="http://www.w3.org/2005/08/addressing" '
            'xmlns:tt="http://www.onvif.org/ver10/schema"><s:Body>' + body + '</s:Body></s:Envelope>')


def subscribe_reply(address):
    return ("""<tet:CreatePullPointSubscriptionResponse>
    <tet:SubscriptionReference>
      <wsa:Address>
        """ + address + """
      </wsa:Address>
    </tet:SubscriptionReference>
    <wsnt:CurrentTime>2026-09-10T14:00:00Z</wsnt:CurrentTime>
    <wsnt:TerminationTime>2026-09-10T14:01:00Z</wsnt:TerminationTime>
  </tet:CreatePullPointSubscriptionResponse>""")


PULL_REPLY = """<tet:PullMessagesResponse>
  <tet:CurrentTime>2026-09-10T14:00:05Z</tet:CurrentTime>
  <tet:TerminationTime>2026-09-10T14:01:05Z</tet:TerminationTime>
  <wsnt:NotificationMessage>
    <wsnt:Topic Dialect="http://www.onvif.org/ver10/tev/topicExpression/ConcreteSet">
      tns1:RuleEngine/LineDetector/Crossed
    </wsnt:Topic>
    <wsnt:Message>
      <tt:Message UtcTime="2026-09-10T14:00:04.500Z">
        <tt:Source><tt:SimpleItem Name="Rule" Value="MyImportantFence1"/></tt:Source>
        <tt:Data><tt:SimpleItem Name="ObjectId" Value="15"/></tt:Data>
      </tt:Message>
    </wsnt:Message>
  </wsnt:NotificationMessage>
</tet:PullMessagesResponse>"""

BATCHED_PULL_REPLY = """<tet:PullMessagesResponse>
  <tet:CurrentTime>2026-09-10T14:00:05Z</tet:CurrentTime>
  <tet:TerminationTime>2026-09-10T14:01:05Z</tet:TerminationTime>
  <wsnt:NotificationMessage>
    <wsnt:Topic>tns1:RuleEngine/LineDetector/Crossed</wsnt:Topic>
    <wsnt:Message>
      <tt:Message UtcTime="2026-09-10T14:00:04.500Z">
        <tt:Data><tt:SimpleItem Name="ObjectId" Value="15"/></tt:Data>
      </tt:Message>
      <tt:Message UtcTime="2026-09-10T14:00:04.900Z">
        <tt:Data><tt:SimpleItem Name="ObjectId" Value="16"/></tt:Data>
      </tt:Message>
    </wsnt:Message>
  </wsnt:NotificationMessage>
</tet:PullMessagesResponse>"""


class EventStub:
    def __init__(self):
        self.lock = threading.Lock()
        self.calls = []  # (path, body)
        self.subscribe_replies = []
        self.pull_failures = 0
        self.advertised_host = ""
        self.pull_reply = ""
        self.srv = Server(self.serve)

    def host(self):
        return self.srv.addr

    def close(self):
        self.srv.close()

    def received(self):
        with self.lock:
            return list(self.calls)

    def counted(self, path):
        return sum(1 for p, _ in self.received() if p == path)

    def serve(self, req):
        request = req.body.decode()
        with self.lock:
            self.calls.append((req.path.split("?", 1)[0], request))
        ct = [("Content-Type", "application/soap+xml")]
        if "GetSystemDateAndTime" in request:
            return Reply(body=event_soap("<tds:GetSystemDateAndTimeResponse/>"), headers=ct)
        if "GetCapabilities" in request:
            h = self.host()
            return Reply(body=event_soap(
                "<tds:GetCapabilitiesResponse><tds:Capabilities>"
                f"<tt:Device><tt:XAddr>http://{h}/onvif/device_service</tt:XAddr></tt:Device>"
                f"<tt:Media><tt:XAddr>http://{h}/onvif/media_service</tt:XAddr></tt:Media>"
                f"<tt:Events><tt:XAddr>http://{h}{EVENTS_PATH}</tt:XAddr></tt:Events>"
                "</tds:Capabilities></tds:GetCapabilitiesResponse>"), headers=ct)
        if "CreatePullPointSubscription" in request:
            return Reply(body=self.next_subscribe_reply(), headers=ct)
        if "PullMessages" in request:
            if self.pull_reply:
                return Reply(body=event_soap(self.pull_reply), headers=ct)
            if self.take_pull_failure():
                return Reply(500, event_soap("<s:Fault/>"), ct)
            return Reply(body=event_soap(PULL_REPLY), headers=ct)
        if "Unsubscribe" in request:
            return Reply(body=event_soap("<wsnt:UnsubscribeResponse/>"), headers=ct)
        return Reply(body=event_soap("<tds:Empty/>"), headers=ct)

    def next_subscribe_reply(self):
        with self.lock:
            if not self.subscribe_replies:
                host = self.advertised_host or self.host()
                return event_soap(subscribe_reply(f"http://{host}{SUBSCRIPTION_PATH}?Idx=7"))
            reply = self.subscribe_replies[0]
            if len(self.subscribe_replies) > 1:
                self.subscribe_replies = self.subscribe_replies[1:]
            return reply

    def take_pull_failure(self):
        with self.lock:
            if self.pull_failures == 0:
                return False
            self.pull_failures -= 1
            return True


def subscribed(stub, timeout=2.0):
    appliance = sdk.new_device(context.background(), ClientInfo(Xaddr=stub.host()),
                               ClientAuth("admin", "admin"), HTTPClient())
    profile_s, ok = appliance.profile_s()
    assert ok
    assert profile_s.has_event()
    pp = profile_s.new_pull_point(timeout, 10)
    pp.subscribe(context.background())
    return pp
