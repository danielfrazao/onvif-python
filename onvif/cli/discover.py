# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import dataclasses
import sys
from typing import Callable, Optional

from .. import credentials, sdk, wsd
from ..context import Context
from ..goerrors import GoError
from ..networking import ClientInfo
from ..sdk._fanout import WaitGroup
from ..wsd import interfaces as _itf
from . import state
from .credentials import credentials_for
from .interfaces import probeable_interface_names
from .target import DeviceTarget, parse_device_target, uuid_column

# The zero Flavor is the April 2005 draft that ONVIF mandates; HopLimit carries over the TTL
# of the previous implementation.
PROBE_OPTIONS = wsd.ProbeOptions(HopLimit=4)


@dataclasses.dataclass
class FoundDevice:
    itf: str
    dev: ClientInfo


@dataclasses.dataclass
class ItfProbe:
    name: str
    devices: list[wsd.Device] = dataclasses.field(default_factory=list)
    err: Optional[BaseException] = None


@dataclasses.dataclass
class DiscoverOptions:
    streams: bool = False  # report each device's media profiles, not just its address
    all_interfaces: bool = False  # keep the container, VM and overlay devices


Prober = Callable[[Context, str], list[wsd.Device]]


def probe_lan(ctx: Context, all_interfaces: bool) -> list[ItfProbe]:
    """One WS-Discovery probe per probeable interface, concurrently -- every probe waits out
    a fixed window, so in sequence a host with a dozen veth devices ran out of time before
    the real NIC. An empty probe set is not an error: it yields no probes, having said on
    stderr which of the two empty cases happened."""
    probeable, skipped = probeable_interface_names(_itf.interfaces(), all_interfaces)
    if not probeable:
        warn_nothing_to_probe(skipped)
        return []
    state.Logger.info().strs("probing", probeable).int("skipped", len(skipped)).msg("lan discovery started")
    probes = fan_out_probes(ctx, probeable, lambda ctx, itf: wsd.discover(ctx, itf, PROBE_OPTIONS))
    state.Logger.trace().int("interfaces", len(probes)).msg("lan discovery ended")
    return probes


def fan_out_probes(ctx: Context, names: list[str], send: Prober) -> list[ItfProbe]:
    """Probe every named interface at once; the outcomes come back in the order given. Each
    thread owns one ItfProbe."""
    probes = [ItfProbe(name) for name in names]
    wg = WaitGroup()
    for probe in probes:
        def one(probe: ItfProbe = probe) -> None:
            try:
                probe.devices = send(ctx, probe.name)
            except Exception as e:
                probe.err = e
        wg.go(one)
    wg.wait()
    return probes


def discover(ctx: Context, opts: DiscoverOptions) -> None:
    probes = probe_lan(ctx, opts.all_interfaces)
    # Flattened before anything is fetched or printed: the output order is settled by
    # discovery, not by whichever camera is quickest to answer.
    found: list[FoundDevice] = []
    for probe in probes:
        if probe.err is not None:
            state.Logger.warn().str("itf", probe.name).err(probe.err).msg("lan discovery failed")
            continue
        state.Logger.trace().str("itf", probe.name).int("devices", len(probe.devices)).msg("lan discovery")
        for dev in probe.devices:
            found.append(FoundDevice(probe.name, ClientInfo(Xaddr=dev.Xaddr, Uuid=dev.UUID)))

    if not opts.streams:
        for f in found:
            print(f.itf, f.dev.Xaddr, uuid_column(f.dev.Uuid), flush=True)
        return

    # One thread per camera, each writing only its own slot; how large a fleet this takes is
    # bounded by the process file-descriptor limit and by nothing here.
    lines: list[list[str]] = [[] for _ in found]
    wg = WaitGroup()
    for i, f in enumerate(found):
        def one(i: int = i, f: FoundDevice = f) -> None:
            lines[i] = stream_lines(ctx, f.itf, f.dev)
        wg.go(one)
    wg.wait()

    silent = 0
    for camera in lines:
        if not camera:
            silent += 1
        for line in camera:
            sys.stdout.write(line)
    sys.stdout.flush()
    # A camera that answered discovery and then reported no stream is the shape a wrong
    # password takes here; counting them is what makes a partial failure visible at all.
    if silent > 0:
        state.Logger.warn().int("cameras", len(found)).int("silent", silent).msg(
            "Cameras answered discovery but reported no stream, re-run with -vvv for the cause")


def stream_lines(ctx: Context, itf: str, dev: ClientInfo) -> list[str]:
    """One line per media profile of one camera, sorted by token; none for a camera that
    could not be reached. The per-camera credentials are chosen here."""
    auth, source = credentials_for(dev.Uuid)
    try:
        cam = sdk.new_device(ctx, dev, auth, state.http_client)
    except Exception as err:
        state.Logger.error().str("itf", itf).str("addr", dev.Xaddr).str("uuid", uuid_column(dev.Uuid)) \
            .str("credentials", source).err(err).msg("Camera instantiation failure")
        return []
    profile_s, ok = cam.profile_s()
    if not ok:
        state.Logger.warn().str("itf", itf).str("addr", dev.Xaddr).str("uuid", uuid_column(dev.Uuid)) \
            .msg("No ONVIF Profile S service advertised, no stream to report")
        return []
    profiles = profile_s.fetch_media_profiles(ctx).Profiles
    # Same boundary dump draws: an expired deadline is ours, not the camera's answer.
    err = ctx.err()
    if err is not None:
        state.Logger.warn().str("itf", itf).str("addr", dev.Xaddr).str("uuid", uuid_column(dev.Uuid)) \
            .err(err).msg("Camera not fully queried before the deadline, no stream reported")
        return []
    out = []
    for token in sorted(profiles):
        p = profiles[token]
        out.append(" ".join([itf, dev.Xaddr, uuid_column(dev.Uuid), token,
                             p.Uris.Stream.Uri, p.Uris.Snapshot.Uri]) + "\n")
    return out


def resolve_target(ctx: Context, arg: str) -> ClientInfo:
    """An address is taken as it stands, an identifier is looked up on the LAN."""
    target = parse_device_target(arg)
    if target.Xaddr:
        return ClientInfo(Xaddr=target.Xaddr)
    return lookup_by_uuid(ctx, target.Uuid)


def lookup_by_uuid(ctx: Context, uuid: str) -> ClientInfo:
    """The address of the device that claims an identifier, probing the default interface
    set. A device that answered on several interfaces is not an error: the first in
    interface order is used and the rest are named."""
    state.Logger.info().str("uuid", uuid).msg("resolving the identifier by WS-Discovery")
    probes = probe_lan(ctx, False)
    by_id, answered = probed_devices(probes)
    return resolve_identifier(probes, by_id, answered, uuid)


def probed_devices(probes: list[ItfProbe]) -> tuple[dict[str, list[ClientInfo]], int]:
    """What one probe round found, by canonical identifier, and how many answered."""
    by_id: dict[str, list[ClientInfo]] = {}
    answered = 0
    for probe in probes:
        if probe.err is not None:
            state.Logger.warn().str("itf", probe.name).err(probe.err).msg("lan discovery failed")
            continue
        for found in probe.devices:
            answered += 1
            by_id.setdefault(credentials.canonical_id(found.UUID), []).append(
                ClientInfo(Xaddr=found.Xaddr, Uuid=found.UUID))
    return by_id, answered


def resolve_identifier(probes: list[ItfProbe], by_id: dict[str, list[ClientInfo]],
                       answered: int, uuid: str) -> ClientInfo:
    """The device claiming one identifier, with the same three errors whoever asks:
    nothing probed, a dead link, a wrong identifier."""
    matches = by_id.get(credentials.canonical_id(uuid), [])
    if not probes:
        raise GoError("no interface was probed, so no camera could be found by its identifier; "
                      "pass the camera's IP:PORT instead")
    if not matches and answered == 0:
        raise GoError(f"no device answered discovery on {len(probes)} interface(s); check the "
                      "link, or pass the camera's IP:PORT")
    if not matches:
        raise GoError(f"no device with identifier {uuid} among the {answered} that answered; "
                      "run `onvif-cli discover` to list them")
    if len(matches) > 1:
        state.Logger.warn().str("uuid", uuid).strs("addr", [m.Xaddr for m in matches]) \
            .str("using", matches[0].Xaddr).msg("the identifier answered on several links; pass IP:PORT to choose")
    return matches[0]


def resolve_targets(ctx: Context, args: list[str]) -> list[ClientInfo]:
    """The positionals of `subscribe`, probing the LAN at most once however many
    identifiers were named. An identifier no device claims fails the whole command."""
    targets: list[DeviceTarget] = []
    identifiers = 0
    for arg in args:
        t = parse_device_target(arg)
        if t.Uuid:
            identifiers += 1
        targets.append(t)
    probes: list[ItfProbe] = []
    by_id: dict[str, list[ClientInfo]] = {}
    answered = 0
    if identifiers > 0:
        state.Logger.info().int("identifiers", identifiers).msg("resolving the identifiers by WS-Discovery")
        probes = probe_lan(ctx, False)
        by_id, answered = probed_devices(probes)
    out: list[ClientInfo] = []
    for t in targets:
        if t.Xaddr:
            out.append(ClientInfo(Xaddr=t.Xaddr))
            continue
        out.append(resolve_identifier(probes, by_id, answered, t.Uuid))
    return dedupe_targets(out)


def dedupe_targets(cams: list[ClientInfo]) -> list[ClientInfo]:
    """Drop targets that resolved to the same camera; the first keeps its position, and an
    identifier named later is not lost to an address named first."""
    out: list[ClientInfo] = []
    seen: dict[str, int] = {}
    for cam in cams:
        at = seen.get(cam.Xaddr)
        if at is None:
            seen[cam.Xaddr] = len(out)
            out.append(ClientInfo(cam.Xaddr, cam.Uuid))
            continue
        if not out[at].Uuid and cam.Uuid:
            out[at].Uuid = cam.Uuid
        state.Logger.warn().str("addr", cam.Xaddr).str("uuid", uuid_column(cam.Uuid)) \
            .msg("target named more than once, subscribing to it once")
    return out


def warn_nothing_to_probe(skipped: list[str]) -> None:
    """Which of the two empty cases happened: only the filtered one has a way around it."""
    if not skipped:
        state.Logger.warn().msg("no interface to probe, none is up and non-loopback")
        return
    state.Logger.warn().strs("skipped", skipped).msg(
        "no interface left to probe, pass --all to probe the filtered ones too")
