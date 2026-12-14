# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Port of sdk/pullpoint_test.go."""

import pytest

from onvif import context, sdk
from onvif.goerrors import errors_is
from onvif.networking import ClientAuth, ClientInfo, HTTPClient
from onvif.sdk.pullpoint import PullPoint, seconds_duration

from eventstub import (BATCHED_PULL_REPLY, EVENTS_PATH, SUBSCRIPTION_PATH, EventStub,
                       event_soap, subscribed)


@pytest.fixture
def stub():
    s = EventStub()
    yield s
    s.close()


def test_pull_messages_goes_to_the_subscription_manager(stub):
    pp = subscribed(stub)
    assert pp.manager().endswith(SUBSCRIPTION_PATH + "?Idx=7")
    notifications = pp.pull(context.background())
    assert stub.counted(EVENTS_PATH) == 1
    assert stub.counted(SUBSCRIPTION_PATH) == 1
    pull = [b for p, b in stub.received() if p == SUBSCRIPTION_PATH][0]
    assert "<wsa:To>" in pull and SUBSCRIPTION_PATH in pull
    assert len(notifications) == 1
    n = notifications[0]
    assert n.Topic == "tns1:RuleEngine/LineDetector/Crossed"
    assert n.UtcTime == "2026-09-10T14:00:04.500Z"
    assert len(n.Data) == 1 and n.Data[0].Name == "ObjectId"


def test_an_advertised_host_is_re_pointed_at_the_device(stub):
    stub.advertised_host = "160.10.64.10:" + stub.host().split(":")[1]
    pp = subscribed(stub)
    pp.pull(context.background())
    assert stub.counted(SUBSCRIPTION_PATH) == 1


def test_subscribe_without_an_address_is_reported(stub):
    stub.subscribe_replies = [event_soap(
        "<tet:CreatePullPointSubscriptionResponse><tet:SubscriptionReference>"
        "</tet:SubscriptionReference></tet:CreatePullPointSubscriptionResponse>")]
    appliance = sdk.new_device(context.background(), ClientInfo(Xaddr=stub.host()), ClientAuth(), HTTPClient())
    profile_s, _ = appliance.profile_s()
    with pytest.raises(Exception) as e:
        profile_s.new_pull_point(2.0, 10).subscribe(context.background())
    assert errors_is(e.value, sdk.ErrNoPullPoint)


def test_unsubscribe_survives_a_cancelled_context(stub):
    pp = subscribed(stub)
    ctx, cancel = context.with_cancel(context.background())
    cancel()
    pp.unsubscribe(ctx)
    assert stub.counted(SUBSCRIPTION_PATH) == 1
    assert pp.manager() == ""


def test_pull_without_a_subscription_is_reported(stub):
    pp = subscribed(stub)
    pp.unsubscribe(context.background())
    with pytest.raises(Exception) as e:
        pp.pull(context.background())
    assert errors_is(e.value, sdk.ErrNoPullPoint)


@pytest.mark.parametrize("timeout", [1.0, 10.0, 60.0])
def test_the_termination_time_asked_for_outlives_a_pull(timeout):
    assert PullPoint(None, timeout, 0)._termination() > timeout


@pytest.mark.parametrize("seconds,want", [(10, "PT10S"), (60, "PT60S"), (90, "PT90S")])
def test_seconds_duration(seconds, want):
    assert seconds_duration(seconds) == want


def test_a_batched_holder_becomes_one_notification_per_message(stub):
    stub.pull_reply = BATCHED_PULL_REPLY
    got = subscribed(stub).pull(context.background())
    assert [(n.UtcTime, [d.Value for d in n.Data], n.Topic) for n in got] == [
        ("2026-09-10T14:00:04.500Z", ["15"], "tns1:RuleEngine/LineDetector/Crossed"),
        ("2026-09-10T14:00:04.900Z", ["16"], "tns1:RuleEngine/LineDetector/Crossed")]
