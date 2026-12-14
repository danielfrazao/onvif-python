# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING, Optional

from .. import context as gocontext
from .. import event, xsd
from ..goerrors import GoError, errorf
from ..xsd import onvif
from . import appliance_log

if TYPE_CHECKING:  # pragma: no cover
    from .profile_S_auto import ProfileS

# ErrNoPullPoint reports a device that accepted the subscription without saying where it
# lives: the address is the whole result of CreatePullPointSubscription.
ErrNoPullPoint = GoError("the device returned no pull-point subscription reference")

# terminationMargin multiplies the pull timeout to get the InitialTerminationTime asked of
# the device, and minTermination floors it. PullMessages is the keep-alive (ONVIF Core
# section 9.1.1), so the margin only has to cover the gap between two pulls; the floor is
# the value of the example in section 9.10.3.
TERMINATION_MARGIN = 3
MIN_TERMINATION = 60.0

# unsubscribeTimeout bounds the Unsubscribe of a subscription being released, on a context
# of its own; see PullPoint.unsubscribe.
UNSUBSCRIBE_TIMEOUT = 5.0


@dataclasses.dataclass
class Item:
    """One tt:SimpleItem or tt:ElementItem of a message group (ONVIF Core section 9.4.1).

    Value is a SimpleItem's Value attribute, or an ElementItem's element as raw XML.
    """

    Name: str = ""
    Value: str = ""


@dataclasses.dataclass
class Notification:
    """One event, projected onto what a caller prints or forwards; every string trimmed.

    Topic is the topic expression as the device spelled it, prefixed ("tns1:..."). UtcTime
    is when the event occurred, as the device stated it -- never corrected by the clock
    offset. Operation is tt:Message/@PropertyOperation, set only on a property event.
    """

    Topic: str = ""
    UtcTime: str = ""
    Operation: str = ""
    Source: list[Item] = dataclasses.field(default_factory=list)
    Key: list[Item] = dataclasses.field(default_factory=list)
    Data: list[Item] = dataclasses.field(default_factory=list)


class PullPoint:
    """One ONVIF real-time pull-point subscription (ONVIF Core section 9.1).

    The client-initiated half of ONVIF eventing, and the only half implemented: the push
    interface would need an inbound listener. Unlike the Fetch* family it raises errors: a
    subscription is a chain in which every link is load-bearing, with no partial result to
    hand back. One PullPoint is owned by one thread; several, one per camera, is the
    intended shape. It holds no credential and logs only the manager URI and the
    termination time, at debug.
    """

    def __init__(self, profile: "ProfileS", timeout: float, limit: int):
        self._profile = profile
        self._timeout = timeout
        self._limit = limit
        # The subscription manager URI, empty before subscribe and after unsubscribe.
        self._manager = ""
        self._termination_time = ""

    def manager(self) -> str:
        return self._manager

    def termination_time(self) -> str:
        return self._termination_time

    def subscribe(self, ctx: gocontext.Context) -> None:
        """Create the pull point, replacing any this PullPoint already held.

        No Filter is sent, which asks for everything (ONVIF Core section 9.1.1), and no
        SubscriptionPolicy: tev:ChangedOnly would suppress the Initialized messages that
        tell a subscriber the current state of every property.
        """
        termination = event.AbsoluteOrRelativeTimeType(seconds_duration(self._termination()))
        try:
            reply = self._profile.CreatePullPointSubscription(
                ctx, event.CreatePullPointSubscription(InitialTerminationTime=termination))
        except Exception as err:
            raise errorf("CreatePullPointSubscription: %w", err) from None
        # Trimmed, and not for looks: section 9.10.4 puts the URI on its own indented line.
        address = str(reply.SubscriptionReference.Address).strip()
        if not address:
            raise ErrNoPullPoint
        self._manager = self._profile._client.at_device_host(address)
        self._termination_time = str(reply.TerminationTime).strip()
        appliance_log.Logger.debug().str("manager", self._manager) \
            .str("terminates", self._termination_time).msg("pull point created")

    def pull(self, ctx: gocontext.Context) -> list[Notification]:
        """Whatever the device has, blocking until it has something or the timeout expires.

        An empty result is the normal idle answer (ONVIF Core section 9.1.2). The request is
        addressed to the subscription manager, which is what PullMessages.To expresses.
        """
        if not self._manager:
            raise ErrNoPullPoint
        try:
            reply = self._profile.PullMessages(ctx, event.PullMessages(
                To=self._manager, Timeout=seconds_duration(self._timeout),
                MessageLimit=xsd.Int(self._limit)))
        except Exception as err:
            raise errorf("PullMessages: %w", err) from None
        termination = str(reply.TerminationTime).strip()
        if termination:
            self._termination_time = termination
        out: list[Notification] = []
        for message in reply.NotificationMessage:
            out.extend(notifications(message))
        return out

    def unsubscribe(self, ctx: gocontext.Context) -> None:
        """Release the pull point now rather than at its termination time (sections 9.1.4,
        9.10.7); a no-op when nothing is subscribed.

        It runs on a context derived with without_cancel, because by the time this is wanted
        the caller's context is normally already cancelled -- an interrupt is how a
        subscription ends -- and MaxPullPoints is a small number on real devices. The
        timeout is what stops this becoming a way to hang on the way out. The manager is
        cleared first, so a deferred call cannot retry a released pull point.
        """
        if not self._manager:
            return
        to = self._manager
        self._manager = ""
        self._termination_time = ""
        uctx, cancel = gocontext.with_timeout(gocontext.without_cancel(ctx), UNSUBSCRIBE_TIMEOUT)
        try:
            self._profile.Unsubscribe(uctx, event.Unsubscribe(To=to))
        except Exception as err:
            raise errorf("Unsubscribe: %w", err) from None
        finally:
            cancel()
        appliance_log.Logger.debug().str("manager", to).msg("pull point released")

    def _termination(self) -> float:
        return max(self._timeout * TERMINATION_MARGIN, MIN_TERMINATION)


def seconds_duration(d: float) -> xsd.Duration:
    """A whole number of seconds as the xs:duration a PullMessages Timeout is typed as."""
    return xsd.Duration("PT" + str(int(d)) + "S")


def notifications(message: event.NotificationMessage) -> list[Notification]:
    """One raw holder, one event per tt:Message it holds; the topic is the holder's."""
    topic = str(message.Topic.TopicKinds).strip()
    return [Notification(
        Topic=topic,
        UtcTime=str(payload.UtcTime).strip(),
        Operation=payload.PropertyOperation.strip(),
        Source=items(payload.Source),
        Key=items(payload.Key),
        Data=items(payload.Data),
    ) for payload in message.Message.Message]


def items(lst: onvif.ItemList) -> list[Item]:
    """One tt:ItemList flattened in the device's order, simple items first."""
    if not lst.SimpleItem and not lst.ElementItem:
        return []
    out = [Item(Name=i.Name.strip(), Value=str(i.Value).strip()) for i in lst.SimpleItem]
    out += [Item(Name=i.Name.strip(), Value=i.Value.strip()) for i in lst.ElementItem]
    return out
