# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Go's ``context`` package, for threads.

Every operation of the Go library takes a ``context.Context`` first, and the library's
behaviour leans on its semantics in ways worth keeping: a Fetch* fan-out stops when the
caller's deadline expires, ``Unsubscribe`` runs on ``WithoutCancel`` so that a pull point is
released after an interrupt, the CLI bounds one-shot commands with a deadline and streams
under a signal context. So the Python port keeps an explicit context argument rather than
inventing a different cancellation story.

Durations are float seconds throughout the Python port.
"""

from __future__ import annotations

import threading
import time
from typing import Any, Callable, Optional

from .goerrors import GoError

__all__ = ["Context", "background", "todo", "with_cancel", "with_timeout", "with_deadline",
           "without_cancel", "with_value", "after_func", "Canceled", "DeadlineExceeded",
           "CancelFunc"]


class _CanceledError(GoError):
    pass


class _DeadlineExceededError(GoError):
    # A deadline is also a timeout, as Go's DeadlineExceeded answers Timeout() true.
    def timeout(self) -> bool:
        return True


Canceled = _CanceledError("context canceled")
DeadlineExceeded = _DeadlineExceededError("context deadline exceeded")

CancelFunc = Callable[[], None]


class Context:
    """A context: a done signal, the error that closed it, a deadline and values."""

    def __init__(self, parent: Optional["Context"] = None, cancelable: bool = True):
        self._parent = parent
        self._lock = threading.Lock()
        self._done = threading.Event()
        self._err: Optional[BaseException] = None
        self._children: list[Context] = []
        self._callbacks: list[Callable[[], None]] = []
        self._deadline: Optional[float] = parent.deadline() if parent is not None else None
        self._timer: Optional[threading.Timer] = None
        self._key: Any = None
        self._value: Any = None
        self._has_value = False
        if parent is not None and cancelable:
            parent._register(self)

    # -- the Context interface -----------------------------------------------------------
    def deadline(self) -> Optional[float]:
        """The instant (time.time()) the context expires, or None."""
        return self._deadline

    def done(self) -> threading.Event:
        return self._done

    def err(self) -> Optional[BaseException]:
        with self._lock:
            return self._err

    def value(self, key: Any) -> Any:
        c: Optional[Context] = self
        while c is not None:
            if c._has_value and c._key == key:
                return c._value
            c = c._parent
        return None

    def wait(self, timeout: Optional[float] = None) -> bool:
        """Block until done or the timeout elapses; True when done."""
        return self._done.wait(timeout)

    def remaining(self) -> Optional[float]:
        """Seconds left before the deadline, None without one."""
        if self._deadline is None:
            return None
        return self._deadline - time.time()

    # -- internals -------------------------------------------------------------------------
    def _register(self, child: "Context") -> None:
        with self._lock:
            err = self._err
            if err is None:
                self._children.append(child)
        if err is not None:
            child._cancel(err)

    def _unregister(self, child: "Context") -> None:
        with self._lock:
            try:
                self._children.remove(child)
            except ValueError:
                pass

    def _cancel(self, err: BaseException) -> None:
        with self._lock:
            if self._err is not None:
                return
            self._err = err
            children, self._children = self._children, []
            callbacks, self._callbacks = self._callbacks, []
            timer, self._timer = self._timer, None
        if timer is not None:
            timer.cancel()
        self._done.set()
        for c in children:
            c._cancel(err)
        for cb in callbacks:
            threading.Thread(target=cb, daemon=True).start()

    def _on_done(self, cb: Callable[[], None]) -> Callable[[], bool]:
        with self._lock:
            if self._err is None:
                self._callbacks.append(cb)

                def stop() -> bool:
                    with self._lock:
                        try:
                            self._callbacks.remove(cb)
                            return True
                        except ValueError:
                            return False
                return stop
        threading.Thread(target=cb, daemon=True).start()
        return lambda: False

    def __repr__(self) -> str:
        return f"<Context err={self.err()!s} deadline={self._deadline}>"


class _Background(Context):
    def __init__(self) -> None:
        super().__init__(None, cancelable=False)

    def _cancel(self, err: BaseException) -> None:  # never done
        return

    def __repr__(self) -> str:
        return "context.Background"


_BACKGROUND = _Background()


def background() -> Context:
    return _BACKGROUND


def todo() -> Context:
    return _BACKGROUND


def with_cancel(parent: Context) -> tuple[Context, CancelFunc]:
    ctx = Context(parent)

    def cancel() -> None:
        ctx._cancel(Canceled)
        if parent is not None:
            parent._unregister(ctx)
    return ctx, cancel


def with_deadline(parent: Context, deadline: float) -> tuple[Context, CancelFunc]:
    """Expire at ``deadline`` (a time.time() instant) or with the parent, whichever first."""
    pd = parent.deadline()
    if pd is not None and pd <= deadline:
        return with_cancel(parent)
    ctx = Context(parent)
    ctx._deadline = deadline
    delay = deadline - time.time()
    if delay <= 0:
        ctx._cancel(DeadlineExceeded)
    else:
        t = threading.Timer(delay, ctx._cancel, (DeadlineExceeded,))
        t.daemon = True
        with ctx._lock:
            if ctx._err is None:
                ctx._timer = t
                t.start()

    def cancel() -> None:
        ctx._cancel(Canceled)
        parent._unregister(ctx)
    return ctx, cancel


def with_timeout(parent: Context, timeout: float) -> tuple[Context, CancelFunc]:
    return with_deadline(parent, time.time() + timeout)


class _WithoutCancel(Context):
    """Keeps the parent's values, drops its cancellation and its deadline."""

    def __init__(self, parent: Context):
        super().__init__(None, cancelable=False)
        self._vparent = parent

    def value(self, key: Any) -> Any:
        return self._vparent.value(key)


def without_cancel(parent: Context) -> Context:
    return _WithoutCancel(parent)


def with_value(parent: Context, key: Any, value: Any) -> Context:
    ctx = Context(parent)
    ctx._key, ctx._value, ctx._has_value = key, value, True
    return ctx


def after_func(ctx: Context, f: Callable[[], None]) -> Callable[[], bool]:
    """context.AfterFunc: run f in its own thread once ctx is done. Returns a stop function."""
    return ctx._on_done(f)


def sleep(ctx: Context, delay: float) -> Optional[BaseException]:
    """Wait out a delay unless ctx ends first; returns ctx.err() in that case."""
    if ctx.wait(max(0.0, delay)):
        return ctx.err()
    return None
