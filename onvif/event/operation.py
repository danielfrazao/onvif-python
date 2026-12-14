# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# Portions of this file derive from the goonvif project, now use-go/onvif,
# originally distributed under the MIT License, see LICENSE.MIT,
# Copyright (c) 2018 Yakovlev Dmitry, Zhorzh Palanjyan, Crazybber.
#
# SPDX-License-Identifier: MIT

"""ONVIF event types, translated from event/operation.go of the Go library."""

from __future__ import annotations

from typing import NewType, Optional

from .. import goxml, xsd
from ..goxml import struct, xf
from ..xsd import onvif
from .types import *  # noqa: F401,F403 -- the same Go package
from .types import AbsoluteOrRelativeTimeType, Capabilities, CurrentTime, EndpointReferenceType, FilterType, FixedTopicSet, NotificationMessage, TerminationTime, TopicExpressionDialect, TopicSet  # noqa: F401


@struct
class GetServiceCapabilities:
    """GetServiceCapabilities action"""

    __xml_name__ = "tev:GetServiceCapabilities"


@struct
class GetServiceCapabilitiesResponse:
    """GetServiceCapabilitiesResponse type"""

    Capabilities: Capabilities = xf("", factory=lambda: Capabilities())


@struct
class SubscriptionPolicy:
    """SubscriptionPolicy action"""

    ChangedOnly: xsd.Boolean = xf("ChangedOnly,attr", False)

# tev http://www.onvif.org/ver10/events/wsdl


@struct
class Subscribe:
    """Subscribe action for subscribe event topic"""

    __xml_name__ = "wsnt:Subscribe"
    ConsumerReference: EndpointReferenceType = xf("wsnt:ConsumerReference", factory=lambda: EndpointReferenceType())
    Filter: FilterType = xf("wsnt:Filter", factory=lambda: FilterType())
    SubscriptionPolicy: SubscriptionPolicy = xf("wsnt:SubscriptionPolicy", factory=lambda: SubscriptionPolicy())
    InitialTerminationTime: TerminationTime = xf("wsnt:InitialTerminationTime")

# http://docs.oasis-open.org/wsn/b-2.xsd


@struct
class SubscribeResponse:
    """SubscribeResponse message for subscribe event topic"""

    # SubscriptionReference, not ConsumerReference: b-2.xsd declares the response's local
    # element as SubscriptionReference (ConsumerReference belongs to the Subscribe request).
    # The old field carried the wrong name and an unmatchable tag, so it never bound.
    SubscriptionReference: EndpointReferenceType = xf("http://docs.oasis-open.org/wsn/b-2 SubscriptionReference", factory=lambda: EndpointReferenceType())
    CurrentTime: CurrentTime = xf("http://docs.oasis-open.org/wsn/b-2 CurrentTime")
    TerminationTime: TerminationTime = xf("http://docs.oasis-open.org/wsn/b-2 TerminationTime")

# http://docs.oasis-open.org/wsn/b-2.xsd


@struct
class Renew:
    """Renew action for refresh event topic subscription

    XMLName, like Subscribe above: without it xml.Marshal names the element after the Go
    type, so the request went out as an unqualified <Renew> instead of <wsnt:Renew>. b-2.xsd
    declares Renew in http://docs.oasis-open.org/wsn/b-2 with elementFormDefault="qualified",
    so an unqualified element is a different element as far as the device is concerned.
    """

    __xml_name__ = "wsnt:Renew"
    TerminationTime: AbsoluteOrRelativeTimeType = xf("wsnt:TerminationTime")
    # To addresses the request to a subscription manager; see actions.go.
    To: str = xf("-")

# http://docs.oasis-open.org/wsn/b-2.xsd


@struct
class RenewResponse:
    """RenewResponse for Renew action"""

    TerminationTime: TerminationTime = xf("http://docs.oasis-open.org/wsn/b-2 TerminationTime")
    CurrentTime: CurrentTime = xf("http://docs.oasis-open.org/wsn/b-2 CurrentTime")

# http://docs.oasis-open.org/wsn/b-2.xsd


@struct
class Unsubscribe:
    """Unsubscribe action for Unsubscribe event topic

    Same missing XMLName as Renew had. The Any field went with it: b-2.xsd gives Unsubscribe
    an optional xs:any, and an untagged string field marshalled as a stray empty <Any>
    element inside the request body.
    """

    __xml_name__ = "wsnt:Unsubscribe"
    # To addresses the request to a subscription manager; see actions.go.
    To: str = xf("-")

# http://docs.oasis-open.org/wsn/b-2.xsd


@struct
class UnsubscribeResponse:
    """UnsubscribeResponse message for Unsubscribe event topic"""

    Any: str = xf("")

# http://docs.oasis-open.org/wsn/b-2.xsd


@struct
class CreatePullPointSubscription:
    """CreatePullPointSubscription action.

    Every child is minOccurs="0" (docs/wsdl/event.wsdl:79-98) and every one is a pointer, so
    that an unset one is left out of the request. encoding/xml has no other way to say that:
    its omitempty ignores struct kinds -- isEmptyValue handles strings, slices, maps, the
    numerics, interfaces and pointers, and nothing else -- so a value field emitted its
    element whatever it held. The zero request therefore went out carrying an empty
    <wsnt:TopicExpression Dialect="">, which is a topic expression in no dialect and which b-2
    answers with a fault, and that is the one request that starts a subscription.

    ONVIF Core section 9.1.1 is what makes the empty request meaningful: "If no Filter element
    is specified the pullpoint shall notify all occurring events to the client." The reference
    request in section 9.10.3 carries a Filter and an InitialTerminationTime and no
    SubscriptionPolicy at all.

    The two tag forms here are not interchangeable and both are deliberate. The space form
    emits xmlns="...events/wsdl" as a *default* namespace on the element, which an unprefixed
    child would inherit; it is safe only because these two carry character data and an
    attribute and never a child element.
    """

    __xml_name__ = "tev:CreatePullPointSubscription"
    Filter: Optional[FilterType] = xf("tev:Filter", None)
    InitialTerminationTime: Optional[AbsoluteOrRelativeTimeType] = xf("http://www.onvif.org/ver10/events/wsdl InitialTerminationTime", None)
    SubscriptionPolicy: Optional[SubscriptionPolicy] = xf("http://www.onvif.org/ver10/events/wsdl SubscriptionPolicy", None)


@struct
class CreatePullPointSubscriptionResponse:
    """CreatePullPointSubscriptionResponse action.

    Untagged, like PullMessagesResponse and for the same reason -- and here it is load-bearing
    rather than merely tolerant. docs/wsdl/event.wsdl:106 declares SubscriptionReference as a
    local element of the tev schema, so section 9.10.4 shows <tet:SubscriptionReference>, while
    b-2 declares SubscribeResponse's in wsnt. One untagged field binds both. This is the field
    the whole event flow hangs on, and event/namespace_test.go pins it.
    """

    SubscriptionReference: EndpointReferenceType = xf("", factory=lambda: EndpointReferenceType())
    CurrentTime: CurrentTime = xf("")
    TerminationTime: TerminationTime = xf("")


@struct
class GetEventProperties:
    """GetEventProperties action"""

    __xml_name__ = "tev:GetEventProperties"


@struct
class GetEventPropertiesResponse:
    """GetEventPropertiesResponse action"""

    TopicNamespaceLocation: xsd.AnyURI = xf("")
    FixedTopicSet: FixedTopicSet = xf("", False)
    TopicSet: TopicSet = xf("", factory=lambda: TopicSet())
    TopicExpressionDialect: TopicExpressionDialect = xf("")
    MessageContentFilterDialect: xsd.AnyURI = xf("")
    ProducerPropertiesFilterDialect: xsd.AnyURI = xf("")
    MessageContentSchemaLocation: xsd.AnyURI = xf("")

# Port type PullPointSubscription


@struct
class PullMessages:
    """PullMessages Action"""

    __xml_name__ = "tev:PullMessages"
    Timeout: xsd.Duration = xf("tev:Timeout")
    MessageLimit: xsd.Int = xf("tev:MessageLimit", 0)
    # To addresses the request to a subscription manager; see actions.go.
    To: str = xf("-")


@struct
class PullMessagesResponse:
    """PullMessagesResponse response type.

    NotificationMessage is a slice: docs/wsdl/event.wsdl:156 declares it minOccurs="0"
    maxOccurs="unbounded", ONVIF Core section 9.1.2 Table 81 says [0][unbounded], and the
    reference response in section 9.10.6 carries two. It was a single value, so encoding/xml
    assigned each match to the same field in turn and only the last survived -- and with a
    MessageLimit above one, several messages in a reply is the normal case rather than the
    exception.

    The fields stay untagged, and that absence is the decision. Binding on the local name
    accepts whatever namespace the device qualified the element with, which here is both the
    tolerant and the correct answer: the same two local names live in two namespaces across
    this one flow -- CurrentTime and TerminationTime are local tev elements in this response
    (docs/wsdl/event.wsdl:146,151) but wsnt refs in CreatePullPointSubscriptionResponse
    (:111,116), exactly as the examples in sections 9.10.6 and 9.10.4 show. The local names
    within each parent are unique, so a namespace in the tag would add no discrimination and
    could only turn a device that qualifies differently from the WSDL into a silently empty
    result. Requests are the opposite case: there the tag is what puts the element into a
    namespace, so it has to be exact.
    """

    CurrentTime: CurrentTime = xf("")
    TerminationTime: TerminationTime = xf("")
    NotificationMessage: list[NotificationMessage] = xf("", factory=list)


@struct
class PullMessagesFaultResponse:
    """PullMessagesFaultResponse response type"""

    MaxTimeout: xsd.Duration = xf("")
    MaxMessageLimit: xsd.Int = xf("", 0)


@struct
class Seek:
    """Seek action"""

    __xml_name__ = "tev:Seek"
    UtcTime: xsd.DateTime = xf("tev:UtcTime")
    Reverse: xsd.Boolean = xf("tev:Reverse", False)
    # To addresses the request to a subscription manager; see actions.go.
    To: str = xf("-")


@struct
class SeekResponse:
    """SeekResponse action"""


@struct
class SetSynchronizationPoint:
    """SetSynchronizationPoint action"""

    __xml_name__ = "tev:SetSynchronizationPoint"
    # To addresses the request to a subscription manager; see actions.go.
    To: str = xf("-")


@struct
class SetSynchronizationPointResponse:
    """SetSynchronizationPointResponse action"""

