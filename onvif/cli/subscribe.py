# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import sys
import time
from typing import Callable, Optional, Protocol, TextIO

from .. import context as gocontext
from .. import sdk
from ..context import Context
from ..goerrors import GoError, errorf
from ..networking import ClientInfo
from ..sdk._fanout import WaitGroup
from . import state
from .credentials import credentials_for
from .discover import resolve_targets
from .dump import ErrNoProfileS
from .record import RecordWriter, new_event_record, now_ns
from .target import uuid_column

SUBSCRIBE_HELP = """Every identifier named is resolved from a single WS-Discovery probe, so ten cameras cost
one probe and not ten. An identifier no device claims fails the command before anything is
streamed, naming the identifiers that did answer.

One JSON object per line goes to stdout, one line per event, and nothing else does. The run
ends when it is interrupted -- Ctrl-C, or the SIGTERM a supervisor sends -- and that is a
success: a subscription has no other way to end. A camera that drops its pull point is
resubscribed; a camera that never answered at all is named on stderr and left out, and the
command fails only if not one of them could be subscribed.

There is no --all. Unlike `discover`, this command authenticates to every target, and a
discovery answer is not an authentication -- so name the cameras, or pipe them in from
`discover`."""

# The PullMessages long-poll window (ONVIF Core section 9.1.2). It MUST stay below the HTTP
# client's timeout: a pull is ONE exchange, and a window at or above that limit is cut off
# on our side every round, making a working camera look like one that never answers.
PULL_TIMEOUT = 10.0

# Caps one reply, not the run; a device may return fewer (section 9.1.2).
PULL_MESSAGE_LIMIT = 100

# Bounds one attempt at connecting to a camera and creating its pull point.
ONE_SHOT_DEADLINE = 60.0
ESTABLISH_TIMEOUT = ONE_SHOT_DEADLINE

# The wait between attempts to get a dropped subscription back: doubling, capped, reset by
# a subscription that came back. A rebooting camera takes tens of seconds, and a tight loop
# is a small denial of service against an embedded web server.
RESUBSCRIBE_DELAY_MIN = 1.0
RESUBSCRIBE_DELAY_MAX = 30.0

# Floors the gap between two pulls of one camera, against firmware that ignores
# tev:Timeout and answers an empty reply at once. Never delays a reply that carried
# messages.
MIN_PULL_INTERVAL = 1.0

# The camera advertises no event service: knowable before anything is sent.
ErrNoEventService = GoError("the appliance advertises no ONVIF event service")


class Stream(Protocol):
    """One camera's live subscription; sdk.PullPoint satisfies it."""

    def pull(self, ctx: Context) -> list[sdk.Notification]: ...

    def unsubscribe(self, ctx: Context) -> None: ...


Opener = Callable[[Context, ClientInfo], Stream]


def run_one_shot(ctx: Context, run: Callable[[Context], None]) -> None:
    """Run a command, or the bounded phase of one, under the one-minute deadline. Nothing
    long-lived may be created inside: it is bound to a context cancelled on the way out."""
    c, cancel = gocontext.with_timeout(ctx, ONE_SHOT_DEADLINE)
    try:
        run(c)
    finally:
        cancel()


def subscribe(ctx: Context, args: list[str]) -> None:
    cams: list[ClientInfo] = []

    def resolve(c: Context) -> None:
        cams.extend(resolve_targets(c, args))
    # Resolution is the bounded phase; streaming runs on the signal context itself.
    run_one_shot(ctx, resolve)
    err = stream_fleet(ctx, cams, sys.stdout, open_pull_point, resubscribe_delay)
    if err is not None:
        raise err


def stream_fleet(ctx: Context, cams: list[ClientInfo], out: TextIO, open: Opener,
                 delay: Callable[[int], float]) -> Optional[BaseException]:
    """Subscribe to every camera, then stream them all onto one writer.

    A WaitGroup and not first-error-cancels: the first camera to fail must not cancel its
    siblings. The first round of subscriptions decides the exit status, and happens before
    any camera enters its retry loop.
    """
    ctx, cancel = gocontext.with_cancel(ctx)
    try:
        writer = RecordWriter(out, cancel)
        opened: list[Optional[Stream]] = [None] * len(cams)
        establishing = WaitGroup()
        for i, dev in enumerate(cams):
            def one(i: int = i, dev: ClientInfo = dev) -> None:
                opened[i] = establish(ctx, dev, open)
            establishing.go(one)
        establishing.wait()

        live = sum(1 for s in opened if s is not None)
        if ctx.err() is not None:
            # Stopped while still connecting: a success, and what was opened in the moment
            # before the signal still has to be released -- MaxPullPoints is one to four on
            # real firmware.
            releasing = WaitGroup()
            for i, dev in enumerate(cams):
                s = opened[i]
                if s is None:
                    continue

                def release(s: Stream = s, dev: ClientInfo = dev) -> None:
                    try:
                        s.unsubscribe(ctx)
                    except Exception as err:
                        state.Logger.debug().str("addr", dev.Xaddr).err(err).msg("pull point not released")
                releasing.go(release)
            releasing.wait()
            state.Logger.debug().int("subscribed", live).msg("stopped while subscribing")
            return None
        err = establish_error(live, len(cams))
        if err is not None:
            return err
        state.Logger.info().int("subscribed", live).int("targets", len(cams)) \
            .dur("window", PULL_TIMEOUT).int("limit", PULL_MESSAGE_LIMIT) \
            .msg("streaming events until interrupted")

        streaming = WaitGroup()
        for i, dev in enumerate(cams):
            s = opened[i]
            if s is None:
                continue

            def run(dev: ClientInfo = dev, s: Stream = s) -> None:
                stream_camera(ctx, dev, s, writer, open, delay)
            streaming.go(run)
        streaming.wait()
        state.Logger.info().int("records", writer.written()).int("cameras", live).msg("subscription stopped")
        return writer.failure()
    finally:
        cancel()


def establish(ctx: Context, dev: ClientInfo, open: Opener) -> Optional[Stream]:
    """One attempt at subscribing to one camera, None on failure. The per-attempt context is
    cancelled as soon as the attempt is over: nothing in the chain retains it."""
    attempt, cancel = gocontext.with_timeout(ctx, ESTABLISH_TIMEOUT)
    try:
        return open(attempt, dev)
    except Exception as err:
        if ctx.err() is None:
            state.Logger.error().str("addr", dev.Xaddr).str("uuid", uuid_column(dev.Uuid)).err(err) \
                .msg("no subscription on this camera")
        return None
    finally:
        cancel()


def stream_camera(ctx: Context, dev: ClientInfo, subscription: Optional[Stream],
                  out: RecordWriter, open: Opener, delay: Callable[[int], float]) -> None:
    """Hold one camera's subscription for as long as the run lasts.

    There is no Renew: the pull is its own keep-alive (ONVIF Core section 9.1), so the only
    failure left to handle is a pull point that has gone, and the answer is a new
    subscription. Whether this camera stopped because the run did is decided by asking the
    context, never by the shape of the error.
    """
    try:
        attempt = 0
        while True:
            if ctx.err() is not None:
                return
            if subscription is None:
                resubscribed = establish_again(ctx, dev, open, attempt)
                if resubscribed is None:
                    if ctx.err() is not None:
                        return
                    attempt += 1
                    if not pause(ctx, delay(attempt)):
                        return
                    continue
                subscription = resubscribed
                attempt = 0
                state.Logger.info().str("addr", dev.Xaddr).msg("resubscribed")

            started = time.monotonic()
            try:
                notifications = subscription.pull(ctx)
            except Exception as err:
                if ctx.err() is not None:
                    state.Logger.debug().str("addr", dev.Xaddr).err(err).msg("pull interrupted")
                    return
                state.Logger.warn().str("addr", dev.Xaddr).err(err).msg("pull point lost")
                # Released rather than dropped: a failed pull does not establish that the
                # pull point is gone, and an orphan lives until its termination time.
                try:
                    subscription.unsubscribe(ctx)
                except Exception as uerr:
                    state.Logger.debug().str("addr", dev.Xaddr).err(uerr).msg("lost pull point not released")
                subscription = None
                attempt += 1
                if not pause(ctx, delay(attempt)):
                    return
                continue

            # Per round and never per record: an idle subscription must be tellable from a
            # stuck one at -vvv.
            state.Logger.trace().str("addr", dev.Xaddr).int("messages", len(notifications)).msg("pulled")
            for n in notifications:
                try:
                    out.write(new_event_record(now_ns(), dev, n))
                except Exception:
                    return
            wait = pull_throttle(len(notifications), time.monotonic() - started)
            if wait > 0 and not pause(ctx, wait):
                return
    finally:
        if subscription is not None:
            try:
                subscription.unsubscribe(ctx)
            except Exception as err:
                state.Logger.warn().str("addr", dev.Xaddr).err(err).msg("pull point not released")


def pull_throttle(messages: int, elapsed: float) -> float:
    """How long to wait before pulling this camera again; see MIN_PULL_INTERVAL."""
    if messages > 0 or elapsed >= MIN_PULL_INTERVAL:
        return 0.0
    return MIN_PULL_INTERVAL - elapsed


def establish_again(ctx: Context, dev: ClientInfo, open: Opener, attempt: int) -> Optional[Stream]:
    """Retry one camera's subscription; the first failure of an outage is louder than the
    ones that follow it."""
    retry, cancel = gocontext.with_timeout(ctx, ESTABLISH_TIMEOUT)
    try:
        return open(retry, dev)
    except Exception as err:
        if ctx.err() is not None:
            return None
        if attempt == 0:
            state.Logger.warn().str("addr", dev.Xaddr).err(err).msg("subscribing again failed")
        else:
            state.Logger.info().str("addr", dev.Xaddr).int("attempt", attempt + 1).err(err) \
                .msg("subscribing again failed")
        return None
    finally:
        cancel()


def open_pull_point(ctx: Context, dev: ClientInfo) -> Stream:
    """Connect to the camera with its own credentials and create a pull point on it."""
    auth, source = credentials_for(dev.Uuid)
    try:
        cam = sdk.new_device(ctx, dev, auth, state.http_client)
    except Exception as err:
        raise errorf("connecting to %s with the %s credentials: %w", dev.Xaddr, source, err) from None
    profile_s, ok = cam.profile_s()
    if not ok:
        raise ErrNoProfileS
    if not profile_s.has_event():
        raise ErrNoEventService
    pp = profile_s.new_pull_point(PULL_TIMEOUT, PULL_MESSAGE_LIMIT)
    pp.subscribe(ctx)
    return pp


def establish_error(established: int, targets: int) -> Optional[BaseException]:
    """The exit-status policy: a run that subscribed to nothing prints an empty stream that
    says the same as a quiet fleet, so it fails at once; any other run succeeds."""
    if established > 0:
        return None
    return GoError(f"no subscription could be established on any of the {targets} target(s); "
                   "the failures are named on stderr, and `onvif-cli dump event TARGET` says "
                   "whether a camera offers the event service at all")


def resubscribe_delay(attempt: int) -> float:
    """The wait before the attempt-th retry, doubling and capped; never zero."""
    attempt = max(attempt, 1)
    delay = RESUBSCRIBE_DELAY_MIN
    for _ in range(attempt - 1):
        if delay >= RESUBSCRIBE_DELAY_MAX:
            break
        delay *= 2
    return min(delay, RESUBSCRIBE_DELAY_MAX)


def pause(ctx: Context, delay: float) -> bool:
    """Wait out a back-off; False when the run ended first."""
    return not ctx.wait(delay)
