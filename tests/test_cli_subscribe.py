# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Port of bin/onvif-cli/subscribe_test.go."""

import dataclasses
import io
import json
import threading

import pytest

from onvif import context, sdk
from onvif.cli import state
from onvif.cli.discover import dedupe_targets, resolve_targets
from onvif.cli.subscribe import (MIN_PULL_INTERVAL, ONE_SHOT_DEADLINE, PULL_TIMEOUT,
                                 RESUBSCRIBE_DELAY_MAX, RESUBSCRIBE_DELAY_MIN, ErrNoEventService,
                                 establish_error, pull_throttle, resubscribe_delay, run_one_shot,
                                 stream_fleet)
from onvif.goerrors import GoError, errorf
from onvif.networking import ClientInfo

from test_cli_parts import CROSSING


def no_delay(attempt):
    return 0.0


ONE_CAMERA = [ClientInfo("192.168.1.70:80")]


class FakeStream:
    def __init__(self, pull):
        self._pull = pull
        self.lock = threading.Lock()
        self.pulls = 0
        self.released = 0

    def pull(self, ctx):
        with self.lock:
            self.pulls += 1
            call = self.pulls
        return self._pull(ctx, call)

    def unsubscribe(self, ctx):
        with self.lock:
            self.released += 1


def lines(out):
    out = out.rstrip("\n")
    return out.split("\n") if out else []


@pytest.mark.parametrize("established,targets,want_err", [(0, 1, True), (0, 5, True), (1, 5, False), (5, 5, False)])
def test_nothing_subscribed_is_a_failure(established, targets, want_err):
    err = establish_error(established, targets)
    assert (err is not None) == want_err
    if want_err:
        assert str(targets) in str(err)


def test_stopping_is_not_a_failure():
    ctx, cancel = context.with_cancel(context.background())
    opens = []

    def pull(p, call):
        if call == 1:
            return [CROSSING]
        cancel()
        p.wait()
        raise errorf('Post %q: %w', "http://cam/Subscription", context.Canceled)

    def open_(c, dev):
        opens.append(1)
        return FakeStream(pull)
    out = io.StringIO()
    assert stream_fleet(ctx, ONE_CAMERA, out, open_, no_delay) is None
    assert len(lines(out.getvalue())) == 1 and len(opens) == 1


def test_a_failure_while_stopping_is_not_fatal():
    ctx, cancel = context.with_cancel(context.background())

    def pull(p, call):
        if call == 1:
            return [CROSSING]
        cancel()
        raise GoError("500 Internal Server Error")
    assert stream_fleet(ctx, ONE_CAMERA, io.StringIO(), lambda c, d: FakeStream(pull), no_delay) is None


def test_a_lost_subscription_is_resubscribed():
    ctx, cancel = context.with_cancel(context.background())
    opens = []

    def broken(p, call):
        raise GoError("http request error: PullMessages: 500 Internal Server Error")

    def good(p, call):
        if call == 1:
            return [CROSSING]
        cancel()
        p.wait()
        raise p.err()

    def open_(c, dev):
        opens.append(1)
        return FakeStream(broken if len(opens) == 1 else good)
    out = io.StringIO()
    assert stream_fleet(ctx, ONE_CAMERA, out, open_, no_delay) is None
    assert len(opens) == 2 and len(lines(out.getvalue())) == 1


def test_both_a_lost_and_a_live_pull_point_are_released():
    ctx, cancel = context.with_cancel(context.background())

    def lost_pull(p, call):
        raise GoError('Post "http://cam/Subscription": context deadline exceeded (Client.Timeout exceeded)')

    def live_pull(p, call):
        cancel()
        p.wait()
        raise p.err()
    lost, live = FakeStream(lost_pull), FakeStream(live_pull)
    opens = []

    def open_(c, dev):
        opens.append(1)
        return lost if len(opens) == 1 else live
    assert stream_fleet(ctx, ONE_CAMERA, io.StringIO(), open_, no_delay) is None
    assert lost.released == 1 and live.released == 1


def test_resubscribe_delay_is_bounded_and_never_zero():
    previous = 0.0
    for attempt in range(20):
        got = resubscribe_delay(attempt)
        assert RESUBSCRIBE_DELAY_MIN <= got <= RESUBSCRIBE_DELAY_MAX
        assert got >= previous
        previous = got
    assert resubscribe_delay(20) == RESUBSCRIBE_DELAY_MAX


def test_concurrent_cameras_do_not_interleave_stdout():
    cameras, per_camera = 32, 50
    want_total = cameras * per_camera
    cams = [ClientInfo(f"10.0.0.{i + 1}:80") for i in range(cameras)]
    ctx, cancel = context.with_cancel(context.background())
    emitted = [0]
    lock = threading.Lock()

    def open_(c, dev):
        sent = [0]

        def pull(p, call):
            if sent[0] >= per_camera:
                p.wait()
                raise p.err()
            sent[0] += 1
            n = CROSSING
            if sent[0] == 1:
                n = dataclasses.replace(CROSSING, Data=[sdk.Item("Blob", "x" * (8 << 10))])
            with lock:
                emitted[0] += 1
                if emitted[0] == want_total:
                    cancel()
            return [n]
        return FakeStream(pull)
    out = io.StringIO()
    assert stream_fleet(ctx, cams, out, open_, no_delay) is None
    got = lines(out.getvalue())
    assert len(got) == want_total
    per = {}
    for line in got:
        x = json.loads(line)["xaddr"]
        per[x] = per.get(x, 0) + 1
    assert len(per) == cameras and set(per.values()) == {per_camera}


def test_pull_timeout_fits_the_http_client_timeout():
    assert PULL_TIMEOUT < state.http_client.timeout
    assert state.http_client.timeout - PULL_TIMEOUT >= 5


def test_streaming_carries_no_deadline():
    ctx, cancel = context.with_cancel(context.background())
    problems = []

    def pull(p, call):
        if p.deadline() is not None:
            problems.append("the pull carries a deadline")
        cancel()
        p.wait()
        raise p.err()

    def open_(establishing, dev):
        if establishing.deadline() is None:
            problems.append("establishing carries no deadline")
        return FakeStream(pull)
    assert stream_fleet(ctx, ONE_CAMERA, io.StringIO(), open_, no_delay) is None
    assert not problems


def test_run_one_shot_bounds_its_callee():
    called = []

    def run(ctx):
        called.append(1)
        assert ctx.deadline() is not None
        assert ctx.remaining() <= ONE_SHOT_DEADLINE
    run_one_shot(context.background(), run)
    assert called


def test_one_dead_camera_does_not_stop_the_fleet():
    ctx, cancel = context.with_cancel(context.background())
    cams = [ClientInfo("192.168.1.70:80"), ClientInfo("192.168.1.71:80")]

    def pull(p, call):
        if call == 1:
            return [CROSSING]
        cancel()
        p.wait()
        raise p.err()

    def open_(c, dev):
        if dev.Xaddr == "192.168.1.71:80":
            raise ErrNoEventService
        return FakeStream(pull)
    out = io.StringIO()
    assert stream_fleet(ctx, cams, out, open_, no_delay) is None
    assert len(lines(out.getvalue())) == 1


def test_a_fleet_that_subscribed_to_nothing_fails():
    def open_(c, dev):
        raise ErrNoEventService
    out = io.StringIO()
    assert stream_fleet(context.background(), ONE_CAMERA, out, open_, no_delay) is not None
    assert out.getvalue() == ""


def test_stopping_while_subscribing_is_not_a_failure():
    ctx, cancel = context.with_cancel(context.background())

    def open_(establishing, dev):
        cancel()
        establishing.wait()
        raise errorf("connecting to %s: %w", dev.Xaddr, context.Canceled)
    out = io.StringIO()
    assert stream_fleet(ctx, ONE_CAMERA, out, open_, no_delay) is None
    assert out.getvalue() == ""


@pytest.mark.parametrize("inp,want", [
    ([ClientInfo("192.168.1.70:80", "urn:uuid:a"), ClientInfo("192.168.1.70:80", "urn:uuid:a")],
     [ClientInfo("192.168.1.70:80", "urn:uuid:a")]),
    ([ClientInfo("192.168.1.70:80"), ClientInfo("192.168.1.70:80", "urn:uuid:a")],
     [ClientInfo("192.168.1.70:80", "urn:uuid:a")]),
    ([ClientInfo("192.168.1.71:80"), ClientInfo("192.168.1.70:80")],
     [ClientInfo("192.168.1.71:80"), ClientInfo("192.168.1.70:80")]),
])
def test_duplicate_targets_are_subscribed_once(inp, want):
    assert dedupe_targets(inp) == want


@pytest.mark.parametrize("messages,elapsed,want", [
    (3, 0, 0), (1, 9, 0), (0, 0, MIN_PULL_INTERVAL), (0, 0.9, 0.1), (0, PULL_TIMEOUT, 0), (0, MIN_PULL_INTERVAL, 0)])
def test_pull_throttle(messages, elapsed, want):
    assert pull_throttle(messages, elapsed) == pytest.approx(want)
    assert MIN_PULL_INTERVAL < PULL_TIMEOUT


@pytest.mark.parametrize("args,want", [
    (["192.168.1.70:80"], ["192.168.1.70:80"]),
    (["192.168.1.70:80", "192.168.1.70:80"], ["192.168.1.70:80"]),
    (["192.168.1.71:80", "192.168.1.70:80", "192.168.1.71:80"], ["192.168.1.71:80", "192.168.1.70:80"]),
    (["192.168.1.70:80", "192.168.1.71:80"], ["192.168.1.70:80", "192.168.1.71:80"]),
])
def test_a_target_named_twice_is_subscribed_once(args, want):
    assert [c.Xaddr for c in resolve_targets(context.background(), args)] == want


def test_subscriptions_opened_before_the_stop_are_released():
    ctx, cancel = context.with_cancel(context.background())
    cams = [ClientInfo("192.168.1.70:80"), ClientInfo("192.168.1.71:80")]
    problems = []

    def pull(p, call):
        problems.append("pulled after the stop")
        return []
    live = FakeStream(pull)
    subscribed = threading.Event()

    def open_(establishing, dev):
        if dev.Xaddr == cams[0].Xaddr:
            subscribed.set()
            return live
        subscribed.wait()
        cancel()
        establishing.wait()
        raise errorf("connecting to %s: %w", dev.Xaddr, context.Canceled)
    out = io.StringIO()
    assert stream_fleet(ctx, cams, out, open_, no_delay) is None
    assert live.released == 1 and out.getvalue() == "" and not problems
