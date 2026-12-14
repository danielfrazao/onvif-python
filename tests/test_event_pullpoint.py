# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Port of event/pullpoint_test.go."""

from onvif import event, goxml

from envhelp import body_of

PULL_MESSAGES_RESPONSE = """<?xml version="1.0" encoding="UTF-8"?>
<SOAP-ENV:Envelope
  xmlns:SOAP-ENV="http://www.w3.org/2003/05/soap-envelope"
  xmlns:wsnt="http://docs.oasis-open.org/wsn/b-2"
  xmlns:tet="http://www.onvif.org/ver10/events/wsdl"
  xmlns:tns1="http://www.onvif.org/ver10/topics"
  xmlns:tt="http://www.onvif.org/ver10/schema">
  <SOAP-ENV:Body>
    <tet:PullMessagesResponse>
      <tet:CurrentTime>
        2008-10-10T12:24:58
      </tet:CurrentTime>
      <tet:TerminationTime>
        2008-10-10T12:25:58
      </tet:TerminationTime>
      <wsnt:NotificationMessage>
        <wsnt:Topic Dialect="http://www.onvif.org/ver10/tev/topicExpression/ConcreteSet">
          tns1:RuleEngine/LineDetector/Crossed
        </wsnt:Topic>
        <wsnt:Message>
          <tt:Message UtcTime="2008-10-10T12:24:57.321Z">
            <tt:Source>
              <tt:SimpleItem Name="VideoSourceConfigurationToken" Value="1"/>
              <tt:SimpleItem Name="VideoAnalyticsConfigurationToken" Value="2"/>
              <tt:SimpleItem Value="MyImportantFence1" Name="Rule"/>
            </tt:Source>
            <tt:Data>
              <tt:SimpleItem Name="ObjectId" Value="15"/>
            </tt:Data>
          </tt:Message>
        </wsnt:Message>
      </wsnt:NotificationMessage>
      <wsnt:NotificationMessage>
        <wsnt:Topic Dialect="http://www.onvif.org/ver10/tev/topicExpression/ConcreteSet">
          tns1:RuleEngine/LineDetector/Crossed
        </wsnt:Topic>
        <wsnt:Message>
          <tt:Message UtcTime="2008-10-10T12:24:57.789Z">
            <tt:Source>
              <tt:SimpleItem Name="VideoSourceConfigurationToken" Value="1"/>
              <tt:SimpleItem Name="VideoAnalyticsConfigurationToken" Value="2"/>
              <tt:SimpleItem Value="MyImportantFence2" Name="Rule"/>
            </tt:Source>
            <tt:Data>
              <tt:SimpleItem Name="ObjectId" Value="19"/>
            </tt:Data>
          </tt:Message>
        </wsnt:Message>
      </wsnt:NotificationMessage>
    </tet:PullMessagesResponse>
  </SOAP-ENV:Body>
</SOAP-ENV:Envelope>"""


def pulled():
    return body_of(PULL_MESSAGES_RESPONSE, event.PullMessagesResponse)


def test_pull_messages_response_keeps_every_notification():
    reply = pulled()
    assert len(reply.NotificationMessage) == 2
    for i, want in enumerate(["MyImportantFence1", "MyImportantFence2"]):
        source = reply.NotificationMessage[i].Message.Message[0].Source.SimpleItem
        assert any(item.Name == "Rule" and item.Value == want for item in source)


def test_notification_carries_its_message_payload():
    first = pulled().NotificationMessage[0]
    assert first.Topic.TopicKinds.strip() == "tns1:RuleEngine/LineDetector/Crossed"
    assert len(first.Message.Message) == 1
    payload = first.Message.Message[0]
    assert payload.UtcTime == "2008-10-10T12:24:57.321Z"
    assert {i.Name: i.Value for i in payload.Source.SimpleItem} == {
        "VideoSourceConfigurationToken": "1", "VideoAnalyticsConfigurationToken": "2",
        "Rule": "MyImportantFence1"}
    assert len(payload.Data.SimpleItem) == 1 and payload.Data.SimpleItem[0].Value == "15"
    assert payload.PropertyOperation == ""


def test_character_data_arrives_indented():
    reply = pulled()
    assert reply.CurrentTime != reply.CurrentTime.strip()
    assert reply.NotificationMessage[0].Topic.TopicKinds != reply.NotificationMessage[0].Topic.TopicKinds.strip()


def test_property_operation_binds():
    doc = """<wsnt:NotificationMessage
  xmlns:wsnt="http://docs.oasis-open.org/wsn/b-2"
  xmlns:tt="http://www.onvif.org/ver10/schema">
  <wsnt:Topic>tns1:VideoSource/MotionAlarm</wsnt:Topic>
  <wsnt:Message>
    <tt:Message UtcTime="2026-09-10T14:02:40Z" PropertyOperation="Initialized">
      <tt:Source><tt:SimpleItem Name="VideoSourceConfigurationToken" Value="1"/></tt:Source>
      <tt:Data><tt:SimpleItem Name="State" Value="true"/></tt:Data>
    </tt:Message>
  </wsnt:Message>
</wsnt:NotificationMessage>"""
    m = goxml.unmarshal(doc, event.NotificationMessage)
    assert m.Message.Message[0].PropertyOperation == "Initialized"


def test_create_pull_point_subscription_omits_what_is_not_set():
    got = goxml.marshal(event.CreatePullPointSubscription())
    for unwanted in ("Filter", "SubscriptionPolicy", "InitialTerminationTime"):
        assert unwanted not in got


def test_initial_termination_time_is_one_simple_value():
    got = goxml.marshal(event.CreatePullPointSubscription(InitialTerminationTime="PT1M"))
    assert ">PT1M<" in got and "DateTime" not in got and "Duration" not in got


def test_a_topic_filter_carries_no_empty_message_content():
    got = goxml.marshal(event.CreatePullPointSubscription(Filter=event.FilterType(
        TopicExpression=event.TopicExpressionType(
            Dialect="http://www.onvif.org/ver10/tev/topicExpression/ConcreteSet",
            TopicKinds="tns1:RuleEngine//."))))
    assert "tns1:RuleEngine//." in got and "MessageContent" not in got


def test_every_message_in_one_holder_is_kept():
    batched = """<?xml version="1.0" encoding="UTF-8"?>
<SOAP-ENV:Envelope
  xmlns:SOAP-ENV="http://www.w3.org/2003/05/soap-envelope"
  xmlns:wsnt="http://docs.oasis-open.org/wsn/b-2"
  xmlns:tet="http://www.onvif.org/ver10/events/wsdl"
  xmlns:tt="http://www.onvif.org/ver10/schema">
  <SOAP-ENV:Body>
    <tet:PullMessagesResponse>
      <tet:CurrentTime>2008-10-10T12:24:58Z</tet:CurrentTime>
      <tet:TerminationTime>2008-10-10T12:25:58Z</tet:TerminationTime>
      <wsnt:NotificationMessage>
        <wsnt:Topic>tns1:RuleEngine/LineDetector/Crossed</wsnt:Topic>
        <wsnt:Message>
          <tt:Message UtcTime="2008-10-10T12:24:57.321Z">
            <tt:Data><tt:SimpleItem Name="ObjectId" Value="15"/></tt:Data>
          </tt:Message>
          <tt:Message UtcTime="2008-10-10T12:24:57.999Z">
            <tt:Data><tt:SimpleItem Name="ObjectId" Value="16"/></tt:Data>
          </tt:Message>
        </wsnt:Message>
      </wsnt:NotificationMessage>
    </tet:PullMessagesResponse>
  </SOAP-ENV:Body>
</SOAP-ENV:Envelope>"""
    held = body_of(batched, event.PullMessagesResponse).NotificationMessage[0].Message.Message
    assert [(m.UtcTime, [i.Value for i in m.Data.SimpleItem]) for m in held] == [
        ("2008-10-10T12:24:57.321Z", ["15"]), ("2008-10-10T12:24:57.999Z", ["16"])]
