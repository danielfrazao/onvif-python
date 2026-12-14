# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""new_device connects to a camera, loads the service endpoints it advertises, and hands
back an Appliance offering one client per ONVIF Profile.

The contract that governs almost everything here, and that surprises people: a fetch_*
method returns a struct and raises nothing. A sub-call that failed is logged at trace level
on Logger and leaves its field empty, so that one operation a camera does not implement
cannot lose a whole dump. A field that swallowing can leave empty is Optional wherever its
zero value would also be a legal answer, so null in a dump means "never answered". And an
expired or cancelled context is not swallowed by this rule at all: it is the caller's own
deadline, so check ctx.err() before treating a returned struct as a reading.

PullPoint is the deliberate exception, and its name says so: it raises.
"""

from __future__ import annotations

import abc
import datetime as _dt
from typing import Optional

from .. import device, etree, utils
from ..context import Context
from ..goerrors import errorf
from ..networking import (MAX_RESPONSE_BYTES, Client, ClientAuth, ClientInfo, HTTPClient,
                          new_client)
from .clock import device_clock_offset


class Appliance(abc.ABC):
    """One connection to one ONVIF device.

    Every fetch_* issues its independent operations concurrently, so one call can offer a
    dozen or more requests to the device at once. Give new_device an HTTPClient whose
    Transport has a small max_conns_per_host -- onvif-cli uses 4 -- or the concurrency costs
    more than it saves on an embedded web server.

    Do not implement this interface outside the package: it gains a method for every Profile
    that becomes supported. Build one with new_device or wrap_client.
    """

    @abc.abstractmethod
    def get_uuid(self) -> str:
        """The unique identifier of the remote appliance, usually known after discovery."""

    @abc.abstractmethod
    def get_device_endpoint(self) -> str: ...

    @abc.abstractmethod
    def get_endpoint(self, name: str) -> str: ...

    @abc.abstractmethod
    def get_services(self) -> dict[str, str]: ...

    @abc.abstractmethod
    def profile_s(self) -> tuple[Optional["ProfileS"], bool]:  # noqa: F821
        """A client for the operations of ONVIF Profile S, and whether the appliance
        advertises the services that Profile requires unconditionally."""


class _DeviceWrapper(Appliance):
    def __init__(self, client: Client):
        self.client = client

    def load(self, ctx: Context) -> "_DeviceWrapper":
        # GetSystemDateAndTime is both the liveness probe and the clock probe: the device's
        # own clock is what the WS-Security Created stamp has to be expressed in. It still
        # works as a bootstrap on a skewed device because ONVIF places it in the
        # pre-authentication access class.
        try:
            dt = device.call_GetSystemDateAndTime(ctx, self.client, device.GetSystemDateAndTime())
        except Exception as err:
            raise errorf("%w: %w", utils.ErrNotOnvif, err) from None
        self.client.set_clock_offset(device_clock_offset(_dt.datetime.now(_dt.timezone.utc),
                                                         dt.SystemDateAndTime))

        try:
            resp = self.client.call_method(ctx, device.GetCapabilities(Category="All"))
        except Exception as err:
            raise errorf("%w: %w", utils.ErrNotOnvif, err) from None
        try:
            if resp.status_code != 200:
                raise errorf("%w: %s", utils.ErrNotOnvif, resp.status)
            # Bounded and checked: this body is whatever the device chose to send.
            try:
                data = resp.body.read(MAX_RESPONSE_BYTES + 1)
            except Exception as err:
                raise errorf("GetCapabilities: %w", err) from None
        finally:
            resp.body.close()
        if len(data) > MAX_RESPONSE_BYTES:
            raise errorf("GetCapabilities: reply exceeds %d bytes", MAX_RESPONSE_BYTES)
        doc = etree.Document()
        try:
            doc.read_from_bytes(data)
        except etree.ETreeError as err:
            raise errorf("GetCapabilities: %w", err) from None
        for j in doc.find_elements("./Envelope/Body/GetCapabilitiesResponse/Capabilities/*/XAddr"):
            self.client.add_endpoint(j.parent.Tag, j.text())
        for j in doc.find_elements("./Envelope/Body/GetCapabilitiesResponse/Capabilities/Extension/*/XAddr"):
            self.client.add_endpoint(j.parent.Tag, j.text())
        return self

    def get_uuid(self) -> str:
        return self.client.get_uuid()

    def get_services(self) -> dict[str, str]:
        return self.client.get_services()

    def get_endpoint(self, name: str) -> str:
        return self.client.get_endpoint(name)

    def get_device_endpoint(self) -> str:
        return self.get_endpoint("device")

    def profile_s(self):  # type: ignore[override]
        from .profile_S_auto import new_profile_s
        return new_profile_s(self.client)


def new_device(ctx: Context, info: ClientInfo, auth: ClientAuth,
               http_client: Optional[HTTPClient] = None) -> Appliance:
    """Connect to a camera and load the endpoints it advertises."""
    client = new_client(info, http_client)
    return wrap_client(ctx, client, auth)


def wrap_client(ctx: Context, client: Client, auth: ClientAuth) -> Appliance:
    client.set_auth(auth)
    return _DeviceWrapper(client).load(ctx)


class StreamURIMixin:
    def fetch_stream_uri(self, ctx: Context) -> str:
        """The stream URI of the first media profile that has one, or "".

        It carries no credentials in either direction: ours are never interpolated, and any
        account the device embedded is dropped, because this string is printed on stdout by
        `onvif-cli streams`. A caller that needs authenticated RTSP adds its own at the point
        of use. "First" is the lowest profile token in lexicographic order, and a profile
        whose GetStreamUri faulted is skipped rather than reported as "no stream".
        """
        profiles = self.fetch_media_profiles(ctx)  # type: ignore[attr-defined]
        for token in sorted(profiles.Profiles):
            uri = str(profiles.Profiles[token].Uris.Stream.Uri)
            if uri:
                return uri
        return ""
