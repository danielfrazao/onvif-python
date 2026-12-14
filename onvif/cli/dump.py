# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import dataclasses
import sys
from typing import Any, Callable

from .. import gojson, sdk
from ..context import Context
from ..goerrors import GoError, errorf
from ..networking import ClientInfo
from ..sdk._fanout import WaitGroup
from . import state
from .credentials import credentials_for

# The paragraph every command taking a TARGET shows.
TARGET_HELP = """TARGET is either the camera's address, the XADDR column of `onvif-cli discover`,
or its WS-Discovery identifier, the UUID column.

The identifier form probes the LAN to find the address, so it takes a few seconds longer
and finds only a camera that answers discovery on a non-virtual interface. It is also the
only form that selects a per-camera credentials file: an address carries no identifier, so
a camera named that way always gets the blanket credentials. A host whose name happens to
be spelled like a UUID is told apart by adding the port."""


@dataclasses.dataclass
class OnvifFullOutput:
    Descriptor: sdk.DeviceDescriptor = dataclasses.field(default_factory=sdk.DeviceDescriptor)
    DeviceSystem: sdk.DeviceSystem = dataclasses.field(default_factory=sdk.DeviceSystem)
    DeviceSecurity: sdk.DeviceSecurity = dataclasses.field(default_factory=sdk.DeviceSecurity)
    DeviceNetwork: sdk.DeviceNetwork = dataclasses.field(default_factory=sdk.DeviceNetwork)
    Media: sdk.Media = dataclasses.field(default_factory=sdk.Media)
    Ptz: sdk.Ptz = dataclasses.field(default_factory=sdk.Ptz)
    Profiles: sdk.MediaProfiles = dataclasses.field(default_factory=sdk.MediaProfiles)
    Events: sdk.Event = dataclasses.field(default_factory=sdk.Event)


@dataclasses.dataclass
class OnvifDeviceOutput:
    Descriptor: sdk.DeviceDescriptor = dataclasses.field(default_factory=sdk.DeviceDescriptor)
    DeviceSystem: sdk.DeviceSystem = dataclasses.field(default_factory=sdk.DeviceSystem)
    DeviceSecurity: sdk.DeviceSecurity = dataclasses.field(default_factory=sdk.DeviceSecurity)
    DeviceNetwork: sdk.DeviceNetwork = dataclasses.field(default_factory=sdk.DeviceNetwork)


@dataclasses.dataclass
class DescriptorOutput:
    Services: dict[str, str] = dataclasses.field(default_factory=dict)
    UUID: str = ""
    Descriptor: sdk.DeviceDescriptor = dataclasses.field(default_factory=sdk.DeviceDescriptor)


def _parallel(ctx: Context, s: sdk.ProfileS, out: Any, plan: dict[str, Callable[[], Any]]) -> Any:
    wg = WaitGroup()
    for attr, fetch in plan.items():
        def one(attr: str = attr, fetch: Callable[[], Any] = fetch) -> None:
            setattr(out, attr, fetch())
        wg.go(one)
    wg.wait()
    return out


def dump_all(ctx: Context, params: ClientInfo) -> None:
    def gen(app: sdk.Appliance, s: sdk.ProfileS) -> Any:
        return _parallel(ctx, s, OnvifFullOutput(), {
            "Descriptor": lambda: s.fetch_device_descriptor(ctx),
            "DeviceNetwork": lambda: s.fetch_device_network(ctx),
            "DeviceSystem": lambda: s.fetch_device_system(ctx),
            "DeviceSecurity": lambda: s.fetch_device_security(ctx),
            "Media": lambda: s.fetch_media(ctx),
            "Ptz": lambda: s.fetch_ptz(ctx),
            "Events": lambda: s.fetch_event(ctx),
            "Profiles": lambda: s.fetch_media_profiles(ctx),
        })
    dump_something(ctx, params, gen)


def dump_media(ctx: Context, params: ClientInfo) -> None:
    dump_something(ctx, params, lambda app, s: s.fetch_media(ctx))


def dump_descriptor(ctx: Context, params: ClientInfo) -> None:
    def gen(app: sdk.Appliance, s: sdk.ProfileS) -> Any:
        return DescriptorOutput(Services=app.get_services(), UUID=app.get_uuid(),
                                Descriptor=s.fetch_device_descriptor(ctx))
    dump_something(ctx, params, gen)


def dump_ptz(ctx: Context, params: ClientInfo) -> None:
    dump_something(ctx, params, lambda app, s: s.fetch_ptz(ctx))


def dump_events(ctx: Context, params: ClientInfo) -> None:
    dump_something(ctx, params, lambda app, s: s.fetch_event(ctx))


def dump_device(ctx: Context, params: ClientInfo) -> None:
    def gen(app: sdk.Appliance, s: sdk.ProfileS) -> Any:
        return _parallel(ctx, s, OnvifDeviceOutput(), {
            "Descriptor": lambda: s.fetch_device_descriptor(ctx),
            "DeviceNetwork": lambda: s.fetch_device_network(ctx),
            "DeviceSystem": lambda: s.fetch_device_system(ctx),
            "DeviceSecurity": lambda: s.fetch_device_security(ctx),
        })
    dump_something(ctx, params, gen)


def dump_profiles(ctx: Context, params: ClientInfo) -> None:
    dump_something(ctx, params, lambda app, s: s.fetch_media_profiles(ctx))


# ErrNoProfileS: every dump is built from Profile S operations, so without that client
# there is nothing to print -- and an object full of zero values would look like a camera
# that answered nothing rather than one that was never asked.
ErrNoProfileS = GoError("the appliance advertises no ONVIF Profile S services (device, media)")


def dump_something(ctx: Context, params: ClientInfo,
                   generate: Callable[[sdk.Appliance, sdk.ProfileS], Any]) -> None:
    auth, source = credentials_for(params.Uuid)
    try:
        dev = sdk.new_device(ctx, params, auth, state.http_client)
    except Exception as err:
        # Naming the source turns the most confusing failure into an actionable one.
        raise errorf("connecting to %s with the %s credentials: %w", params.Xaddr, source, err) from None
    profile_s, ok = dev.profile_s()
    if not ok:
        raise ErrNoProfileS
    out = generate(dev, profile_s)
    # fetch_* swallows a per-call fault deliberately; a context expiry is our deadline, and
    # encoding it anyway would print a plausible camera with no features and exit 0.
    err = ctx.err()
    if err is not None:
        raise errorf("the dump of %s is incomplete: %w", params.Xaddr, err)
    sys.stdout.write(gojson.encode_line(out, indent="  "))
    sys.stdout.flush()
