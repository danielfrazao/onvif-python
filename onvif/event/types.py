# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# Portions of this file derive from the goonvif project, now use-go/onvif,
# originally distributed under the MIT License, see LICENSE.MIT,
# Copyright (c) 2018 Yakovlev Dmitry, Zhorzh Palanjyan, Crazybber.
#
# SPDX-License-Identifier: MIT

"""ONVIF event types, translated from event/types.go of the Go library."""

from __future__ import annotations

from typing import NewType, Optional

from .. import goxml, xsd
from ..goxml import struct, xf
from ..xsd import onvif


# Address Alias
Address = NewType("Address", xsd.String)

# CurrentTime alias
# wsnt http://docs.oasis-open.org/wsn/b-2.xsd
CurrentTime = NewType("CurrentTime", xsd.DateTime)

# TerminationTime alias
# wsnt http://docs.oasis-open.org/wsn/b-2.xsd
TerminationTime = NewType("TerminationTime", xsd.DateTime)

# FixedTopicSet alias
# wsnt http://docs.oasis-open.org/wsn/b-2.xsd
FixedTopicSet = NewType("FixedTopicSet", xsd.Boolean)

# Documentation alias
# wstop http://docs.oasis-open.org/wsn/t-1.xsd
Documentation = NewType("Documentation", xsd.AnyType)

# TopicExpressionDialect alias
TopicExpressionDialect = NewType("TopicExpressionDialect", xsd.AnyURI)

# AttributedURIType in ws-addr
# wsa https://www.w3.org/2005/08/addressing/ws-addr.xsd
AttributedURIType = NewType("AttributedURIType", xsd.AnyURI)

# ActionType for AttributedURIType
ActionType = NewType("ActionType", AttributedURIType)

# AbsoluteOrRelativeTimeType is b-2's <xsd:union memberTypes="xsd:dateTime xsd:duration"/>.
#
# A union has no structure: its lexical space is that of either member, so the Go type is
# the string carrying whichever form the caller chose -- "PT1M" or "2026-08-31T10:05:00Z".
# It used to embed xsd.DateTime and xsd.Duration, and encoding/xml does not flatten an
# anonymous field whose type is not a struct -- getTypeInfo only recurses into a struct, and
# otherwise names the element after the field, which for an embedded field is its type. So
# both InitialTerminationTime and wsnt:TerminationTime went out carrying <DateTime/> and
# <Duration/> children, which appear in no schema and which a union admits none of. This is
# the BUG(r) marker that stood on CreatePullPointSubscription.
# wsnt http://docs.oasis-open.org/wsn/b-2.xsd
AbsoluteOrRelativeTimeType = NewType("AbsoluteOrRelativeTimeType", xsd.AnySimpleType)


@struct
class EndpointReferenceType:
    """EndpointReferenceType in ws-addr.

    The children live in the WS-Addressing namespace, not WS-Notification: the tags used to
    read wsnt:, which was wrong twice over — Go's tag separator is a space, not a colon, so
    the whole string became the element name and a device's <wsa:Address> never bound. That
    left CreatePullPointSubscriptionResponse.SubscriptionReference.Address empty, and with it
    the pull-point flow.
    """

    Address: AttributedURIType = xf("http://www.w3.org/2005/08/addressing Address")
    ReferenceParameters: ReferenceParametersType = xf("http://www.w3.org/2005/08/addressing ReferenceParameters", factory=lambda: ReferenceParametersType())
    Metadata: MetadataType = xf("http://www.w3.org/2005/08/addressing Metadata", factory=lambda: MetadataType())

# wsa http://www.w3.org/2005/08/addressing/ws-addr.xsd


@struct
class FilterType:
    """FilterType is b-2's wsnt:FilterType: a filter carries the expressions the subscriber
    wants and nothing else.

    Both fields are pointers, for the reason CreatePullPointSubscription's children are: a
    caller filtering on a topic alone must not also send an empty message-content filter,
    which is not a filter any dialect accepts. ONVIF Core section 9.10.3 shows both present,
    section 9.6.3 lists the dialects, and Dialect is what an empty expression lacks.

    The b-2 Subscribe request in operation.go still holds this by value, so it still marshals
    an empty wsnt:Filter, and that is deliberate rather than an oversight: this library
    implements the real-time pull-point interface only -- push notification would need an
    inbound listener, which does not exist here -- so Subscribe has no caller to be wrong for,
    and TestSubscribeRequestWireFormatUnchanged pins its bytes on purpose. Give it a pointer
    when something first sends it, against a camera.
    """

    TopicExpression: Optional[TopicExpressionType] = xf("http://docs.oasis-open.org/wsn/b-2 TopicExpression", None)
    MessageContent: Optional[QueryExpressionType] = xf("http://docs.oasis-open.org/wsn/b-2 MessageContent", None)


@struct
class ReferenceParametersType:
    """ReferenceParametersType in ws-addr"""


@struct
class MetadataType:
    """MetadataType in ws-addr"""


# wstop http://docs.oasis-open.org/wsn/t-1.xsd

# here can be any element


@struct
class ExtensibleDocumented:
    """ExtensibleDocumented struct"""

    # Tagged, because the element is spelled "documentation" in lower case --
    # xsd/onvif/t-1.xsd:10 -- and encoding/xml matches a field name against an element name
    # case-sensitively. Untagged, this field therefore bound to nothing: a device's topic
    # documentation was parsed, matched no field, and was dropped without a word. The
    # upstream comment here flagged the lower-case spelling and stopped short of the
    # consequence.
    Documentation: Documentation = xf("documentation")


@struct
class TopicSetType(ExtensibleDocumented):
    """TopicSetType alias"""

    __xml_order__ = ('Documentation',)


@struct
class NotificationMessageHolderType:
    """NotificationMessageHolderType is b-2's holder for one notification, the element a
    PullMessagesResponse repeats (ONVIF Core section 9.4).

    The fields are untagged, which binds them on the local name whatever namespace the device
    qualified them with. That is deliberate here and the reasoning is PullMessagesResponse's;
    the local names within this holder are unique, so a namespace would add no discrimination
    and could only turn a device that qualifies differently into a silently empty result.
    """

    # wsnt http://docs.oasis-open.org/wsn/b-2.xsd
    SubscriptionReference: SubscriptionReference = xf("", factory=lambda: SubscriptionReference())
    Topic: Topic = xf("", factory=lambda: Topic())
    ProducerReference: ProducerReference = xf("", factory=lambda: ProducerReference())
    Message: MessageHolder = xf("", factory=lambda: MessageHolder())


@struct
class MessageHolder:
    """MessageHolder is the anonymous complexType of wsnt:NotificationMessage/wsnt:Message, whose
    children are the ONVIF payload.

    It replaces a field whose type was Message = xsd.AnyType, that is a string, so
    encoding/xml bound the character data of <wsnt:Message> -- whitespace, since its content is
    an element and not text. Every notification therefore arrived with its topic and without
    its event, which is the whole of what a subscriber wanted.

    Message is a slice because ONVIF Core section 9.4 (page 107) restates b-2's
    NotificationMessageHolderType with

    	<tt:element name="Message" type="tt:Message" maxOccurs="unbounded"/>

    and says in prose that the holder carries "one or more notification messages of type
    tt:Message". b-2.xsd is not vendored in this tree, so section 9.4 is the citation.

    A single value here did not merely drop the extra messages, it fabricated one: encoding/xml
    assigned each tt:Message to the same field in turn, so UtcTime and PropertyOperation came
    from the LAST of them while Source, Key and Data -- slices, since ItemList went plural --
    appended across all of them. One record went out stamped with the second event's time
    carrying the first event's data items, which is an event that never occurred rather than an
    event that went missing.
    """

    Message: list[onvif.Message] = xf("", factory=list)


@struct
class QueryExpressionType:
    """QueryExpressionType struct for wsnt:MessageContent"""

    Dialect: xsd.AnyURI = xf("Dialect,attr")
    MessageKind: xsd.String = xf(",chardata")  # boolean(ncex:Producer="15")


@struct
class TopicExpressionType:
    """TopicExpressionType struct for wsnt:TopicExpression"""

    Dialect: xsd.AnyURI = xf("Dialect,attr")
    TopicKinds: xsd.String = xf(",chardata")


@struct
class Capabilities:
    """Capabilities of event"""

    WSSubscriptionPolicySupport: xsd.Boolean = xf("WSSubscriptionPolicySupport,attr", False)
    WSPullPointSupport: xsd.Boolean = xf("WSPullPointSupport,attr", False)
    WSPausableSubscriptionManagerInterfaceSupport: xsd.Boolean = xf("WSPausableSubscriptionManagerInterfaceSupport,attr", False)
    MaxNotificationProducers: xsd.Int = xf("MaxNotificationProducers,attr", 0)
    MaxPullPoints: xsd.Int = xf("MaxPullPoints,attr", 0)
    PersistentNotificationStorage: xsd.Boolean = xf("PersistentNotificationStorage,attr", False)

# tev


@struct
class ResourceUnknownFault:
    """ResourceUnknownFault response type"""


@struct
class InvalidFilterFault:
    """InvalidFilterFault response type"""


@struct
class TopicExpressionDialectUnknownFault:
    """TopicExpressionDialectUnknownFault response type"""


@struct
class InvalidTopicExpressionFault:
    """InvalidTopicExpressionFault response type"""


@struct
class TopicNotSupportedFault:
    """TopicNotSupportedFault response type"""


@struct
class InvalidProducerPropertiesExpressionFault:
    """InvalidProducerPropertiesExpressionFault response type"""


@struct
class InvalidMessageContentExpressionFault:
    """InvalidMessageContentExpressionFault response type"""


@struct
class UnacceptableInitialTerminationTimeFault:
    """UnacceptableInitialTerminationTimeFault response type"""


@struct
class UnrecognizedPolicyRequestFault:
    """UnrecognizedPolicyRequestFault response type"""


@struct
class UnsupportedPolicyRequestFault:
    """UnsupportedPolicyRequestFault response type"""


@struct
class NotifyMessageNotSupportedFault:
    """NotifyMessageNotSupportedFault response type"""


@struct
class SubscribeCreationFailedFault:
    """SubscribeCreationFailedFault response type"""


# EndpointReference alais
EndpointReference = EndpointReferenceType

# wsa https://www.w3.org/2005/08/addressing/ws-addr.xsd

# Here can be anyAttribute

# Metadata in ws-addr
# wsa https://www.w3.org/2005/08/addressing/ws-addr.xsd
Metadata = MetadataType

# wsa https://www.w3.org/2005/08/addressing/ws-addr.xsd

# Here can be anyAttribute

# TopicSet alias
# wstop http://docs.oasis-open.org/wsn/t-1.xsd
TopicSet = TopicSetType

# wstop http://docs.oasis-open.org/wsn/t-1.xsd

# here can be anyAttribute

# ProducerReference Alias
ProducerReference = EndpointReferenceType

# SubscriptionReference Alias
SubscriptionReference = EndpointReferenceType

# NotificationMessage Alias
# wsnt http://docs.oasis-open.org/wsn/b-2.xsd
NotificationMessage = NotificationMessageHolderType

# wsnt http://docs.oasis-open.org/wsn/b-2.xsd

# MessageContentType Alias
MessageContentType = QueryExpressionType

# QueryExpression Alias
QueryExpression = QueryExpressionType

# wsnt http://docs.oasis-open.org/wsn/b-2.xsd

# Topic Alias
Topic = TopicExpressionType
