# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""sync.WaitGroup with its Go method, for threads.

Every Fetch* issues its independent operations at once, one thread each, and each thread
owns one destination -- a field of the result, or one slot of a pre-sized list -- which is
why there is no lock. A WaitGroup and not a "first error cancels the rest" group: a camera
without a service errors on every call of it, and cancelling the siblings would turn a
partial result into an empty one.

An exception escaping a thread is a bug (every Fetch* catches the failures it expects), and
Go would crash on the equivalent panic; it is re-raised from wait() so it is not lost.
"""

from __future__ import annotations

import threading
from typing import Callable, Optional


class WaitGroup:
    def __init__(self) -> None:
        self._threads: list[threading.Thread] = []
        self._error: Optional[BaseException] = None
        self._lock = threading.Lock()

    def go(self, fn: Callable[[], None]) -> None:
        def run() -> None:
            try:
                fn()
            except BaseException as e:  # noqa: BLE001 - re-raised by wait()
                with self._lock:
                    if self._error is None:
                        self._error = e
        t = threading.Thread(target=run, daemon=True)
        self._threads.append(t)
        t.start()

    def wait(self) -> None:
        for t in self._threads:
            t.join()
        if self._error is not None:
            raise self._error
