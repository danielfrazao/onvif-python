# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Ports of bin/onvif-cli/{signal,probe,dump}_test.go."""

import io
import os
import signal
import sys
import threading

import pytest

from onvif import context, sdk, wsd
from onvif.cli import SHUTDOWN_SIGNALS, _install_signals, _restore_signals
from onvif.cli import dump as dumpmod
from onvif.cli.discover import fan_out_probes
from onvif.goerrors import errors_is
from onvif.networking import ClientInfo

from httptest import Reply
from sdkstub import capabilities, soap, stub


def test_shutdown_signals_are_catchable():
    for s in SHUTDOWN_SIGNALS:
        assert s not in (signal.SIGKILL, signal.SIGSTOP)
    assert signal.SIGTERM in SHUTDOWN_SIGNALS and signal.SIGINT in SHUTDOWN_SIGNALS


def test_sigterm_cancels_the_context():
    ctx, cancel = context.with_cancel(context.background())
    prev = _install_signals(cancel)
    try:
        os.kill(os.getpid(), signal.SIGTERM)
        assert ctx.wait(5), "SIGTERM did not cancel the context"
    finally:
        _restore_signals(prev)


def test_fan_out_probes_keeps_one_probe_per_interface():
    names = [f"itf{i:02d}" for i in range(64)]

    def send(ctx, itf):
        if itf == names[0]:
            raise RuntimeError("group join refused")
        return [wsd.Device(Xaddr=itf + ":80", UUID="urn:uuid:" + itf)]
    probes = fan_out_probes(context.background(), names, send)
    assert [p.name for p in probes] == names
    assert probes[0].err is not None
    for i, p in enumerate(probes[1:], 1):
        assert p.err is None and [d.UUID for d in p.devices] == ["urn:uuid:" + names[i]]


def test_fan_out_probes_on_an_empty_set():
    assert fan_out_probes(context.background(), [], lambda c, i: pytest.fail("no probe")) == []


def test_a_dump_that_ran_out_of_time_is_not_printed(monkeypatch):
    release = threading.Event()

    def h(req, host):
        if "GetSystemDateAndTime" in req:
            return soap("<tds:GetSystemDateAndTimeResponse/>")
        if "GetCapabilities" in req:
            return capabilities(host)
        release.wait(5)
        raise ConnectionError
    srv = stub(h)
    out = io.StringIO()
    monkeypatch.setattr(sys, "stdout", out)
    try:
        ctx, cancel = context.with_timeout(context.background(), 0.3)
        with pytest.raises(Exception) as e:
            dumpmod.dump_something(ctx, ClientInfo(Xaddr=srv.addr),
                                   lambda app, s: s.fetch_media_profiles(ctx))
        cancel()
        assert errors_is(e.value, context.DeadlineExceeded)
        assert out.getvalue() == ""
    finally:
        release.set()
        srv.close()
