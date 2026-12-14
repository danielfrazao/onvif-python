# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""wsa:Action for the event operations, and wsa:To for those addressed to a subscription
manager.

ONVIF requires WS-Addressing for the event service. Only this package declares actions: the
device, media and PTZ examples in the specification carry no addressing header, and adding
one to all 205 operations would be unrequested risk against devices that work today.
networking.WSAActor is the opt-in.

The strings are the soapAction literals of docs/wsdl/event.wsdl, copied rather than derived
from the operation name, because the two groups are spelled differently: ONVIF's own port
types live under http://www.onvif.org/ver10/events/wsdl/, while Subscribe, Renew and
Unsubscribe come from the OASIS bw-2 port types. Each line names the WSDL line it came from.

The action alone is not enough for five of the nine. ONVIF addresses the operations of the
PullPointSubscription and bw-2 SubscriptionManager port types to the subscription manager
returned in CreatePullPointSubscriptionResponse: they carry a wsa:To of that URI and are
POSTed there rather than to the event service endpoint (compare ONVIF Core sections 9.10.5
and 9.10.7 with 9.10.3). The four operations of EventPortType and of the bw-2
NotificationProducer must NOT declare a destination; tests/test_event_wsa_to.py reads that
grouping out of calls.txt and holds it.

The methods are attached to the classes here, which is the Python spelling of the Go
package declaring methods in a file of their own.
"""

from __future__ import annotations

from .operation import (CreatePullPointSubscription, GetEventProperties,
                        GetServiceCapabilities, PullMessages, Renew, Seek,
                        SetSynchronizationPoint, Subscribe, Unsubscribe)

# docs/wsdl/event.wsdl:444
ACTION_GET_SERVICE_CAPABILITIES = "http://www.onvif.org/ver10/events/wsdl/EventPortType/GetServiceCapabilitiesRequest"
# docs/wsdl/event.wsdl:453
ACTION_CREATE_PULL_POINT_SUBSCRIPTION = "http://www.onvif.org/ver10/events/wsdl/EventPortType/CreatePullPointSubscriptionRequest"
# docs/wsdl/event.wsdl:498
ACTION_GET_EVENT_PROPERTIES = "http://www.onvif.org/ver10/events/wsdl/EventPortType/GetEventPropertiesRequest"
# docs/wsdl/event.wsdl:411
ACTION_PULL_MESSAGES = "http://www.onvif.org/ver10/events/wsdl/PullPointSubscription/PullMessagesRequest"
# docs/wsdl/event.wsdl:423
ACTION_SEEK = "http://www.onvif.org/ver10/events/wsdl/PullPointSubscription/SeekRequest"
# docs/wsdl/event.wsdl:432
ACTION_SET_SYNCHRONIZATION_POINT = "http://www.onvif.org/ver10/events/wsdl/PullPointSubscription/SetSynchronizationPointRequest"
# docs/wsdl/event.wsdl:543 -- OASIS bw-2, not ONVIF
ACTION_SUBSCRIBE = "http://docs.oasis-open.org/wsn/bw-2/NotificationProducer/SubscribeRequest"
# docs/wsdl/event.wsdl:510 -- OASIS bw-2, not ONVIF
ACTION_RENEW = "http://docs.oasis-open.org/wsn/bw-2/SubscriptionManager/RenewRequest"
# docs/wsdl/event.wsdl:525 -- OASIS bw-2, not ONVIF
ACTION_UNSUBSCRIBE = "http://docs.oasis-open.org/wsn/bw-2/SubscriptionManager/UnsubscribeRequest"

_ACTIONS = {
    GetServiceCapabilities: ACTION_GET_SERVICE_CAPABILITIES,
    CreatePullPointSubscription: ACTION_CREATE_PULL_POINT_SUBSCRIPTION,
    GetEventProperties: ACTION_GET_EVENT_PROPERTIES,
    PullMessages: ACTION_PULL_MESSAGES,
    Seek: ACTION_SEEK,
    SetSynchronizationPoint: ACTION_SET_SYNCHRONIZATION_POINT,
    Subscribe: ACTION_SUBSCRIBE,
    Renew: ACTION_RENEW,
    Unsubscribe: ACTION_UNSUBSCRIBE,
}


def _action_of(action: str):
    def wsa_action(self) -> str:
        return action
    return wsa_action


for _cls, _action in _ACTIONS.items():
    _cls.wsa_action = _action_of(_action)


def _wsa_to(self) -> str:
    """The subscription manager this request is addressed to: the To field, which is
    tagged xml:"-" so that it never reaches the body."""
    return self.To


# The remaining four deliberately have no such method: GetServiceCapabilities,
# CreatePullPointSubscription and GetEventProperties belong to EventPortType and Subscribe to
# the bw-2 NotificationProducer, and all four are addressed to the service.
for _cls in (PullMessages, Seek, SetSynchronizationPoint, Renew, Unsubscribe):
    _cls.wsa_to = _wsa_to

del _cls, _action
