# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""An HTTP client with the semantics of Go's ``net/http.Client`` that this library uses.

What matters, and why it is not plain :mod:`http.client`:

* a request is bounded by its :class:`~onvif.context.Context` -- cancellation and deadline
  reach a blocked read, because the connection is shut down when the context ends;
* ``Client.timeout`` bounds the whole exchange, body read included, as Go's does;
* ``Transport.max_conns_per_host`` queues the surplus inside :meth:`Client.do` instead of
  letting an embedded camera web server reset it (bin/onvif-cli uses 4);
* redirects are followed unless ``check_redirect`` says otherwise, and returning
  :data:`ErrUseLastResponse` hands the 3xx back unread -- which is how
  :func:`onvif.networking.new_client` refuses to replay a credential-bearing body.
"""

from __future__ import annotations

import http.client
import socket
import ssl
import threading
import time
from typing import Any, Callable, Iterable, Optional

from .. import context as gocontext
from ..goerrors import ConstError, GoError, errors_is, go_quote
from . import gourl

__all__ = ["Client", "Transport", "Request", "Response", "Header", "ErrUseLastResponse",
           "URLError", "new_request_with_context", "STATUS_OK", "STATUS_UNAUTHORIZED",
           "STATUS_FORBIDDEN", "status_text"]

STATUS_OK = 200
STATUS_UNAUTHORIZED = 401
STATUS_FORBIDDEN = 403

ErrUseLastResponse = ConstError("net/http: use last response")


def status_text(code: int) -> str:
    try:
        return http.client.responses[code]
    except KeyError:
        return ""


class URLError(GoError):
    """*url.Error: ``Post "http://host/path": cause``."""

    def __init__(self, op: str, url: str, err: BaseException):
        super().__init__(f"{op} {go_quote(url)}: {err}", err)
        self.op, self.url, self.err = op, url, err

    def timeout(self) -> bool:
        t = getattr(self.err, "timeout", None)
        return bool(t()) if callable(t) else isinstance(self.err, (socket.timeout, TimeoutError))


class _ClientTimeoutError(GoError):
    def timeout(self) -> bool:
        return True


class Header:
    """http.Header: case-insensitive, multi-valued, insertion ordered."""

    def __init__(self, items: Optional[Iterable[tuple[str, str]]] = None):
        self._items: list[tuple[str, str]] = []
        for k, v in items or ():
            self.add(k, v)

    @staticmethod
    def _canon(k: str) -> str:
        return "-".join(p[:1].upper() + p[1:].lower() for p in k.split("-"))

    def add(self, key: str, value: str) -> None:
        self._items.append((self._canon(key), value))

    def set(self, key: str, value: str) -> None:
        c = self._canon(key)
        self._items = [(k, v) for k, v in self._items if k != c]
        self._items.append((c, value))

    def get(self, key: str) -> str:
        c = self._canon(key)
        for k, v in self._items:
            if k == c:
                return v
        return ""

    def values(self, key: str) -> list[str]:
        c = self._canon(key)
        return [v for k, v in self._items if k == c]

    def delete(self, key: str) -> None:
        c = self._canon(key)
        self._items = [(k, v) for k, v in self._items if k != c]

    def items(self) -> list[tuple[str, str]]:
        return list(self._items)

    def __contains__(self, key: str) -> bool:
        return bool(self.values(key))

    def __repr__(self) -> str:
        return f"Header({self._items!r})"


class Request:
    def __init__(self, ctx: gocontext.Context, method: str, url: str, body: bytes = b"",
                 header: Optional[Header] = None):
        self.ctx = ctx
        self.method = method
        self.url = url
        self.parsed = gourl.parse(url)
        self.body = body
        self.header = header if header is not None else Header()


def new_request_with_context(ctx: gocontext.Context, method: str, url: str,
                             body: bytes | str = b"") -> Request:
    """http.NewRequestWithContext: fails on a URL that will not parse."""
    if isinstance(body, str):
        body = body.encode("utf-8")
    req = Request(ctx, method, url, body)
    if req.parsed.scheme not in ("http", "https"):
        if not req.parsed.scheme:
            raise URLError(method[:1] + method[1:].lower(), url,
                           GoError("unsupported protocol scheme \"\""))
    return req


class _Body:
    """The response body: read(n) and close(); returns the connection to the pool at EOF."""

    def __init__(self, resp: http.client.HTTPResponse, release: Callable[[bool], None],
                 ctx: gocontext.Context, on_close: Callable[[], None]):
        self._resp = resp
        self._release = release
        self._ctx = ctx
        self._on_close = on_close
        self._done = False

    def read(self, n: int = -1) -> bytes:
        if self._done:
            return b""
        try:
            data = self._resp.read() if n is None or n < 0 else self._read_upto(n)
        except (OSError, http.client.HTTPException, ValueError, AttributeError) as e:
            err = self._ctx.err()
            self._finish(False)
            if err is not None:
                raise err from e
            raise GoError(str(e) or type(e).__name__) from e
        if self._resp.isclosed() or (n is not None and n >= 0 and len(data) < n):
            self._finish(not self._resp.will_close)
        elif n is None or n < 0:
            self._finish(not self._resp.will_close)
        return data

    def _read_upto(self, n: int) -> bytes:
        chunks = []
        left = n
        while left > 0:
            b = self._resp.read(min(left, 65536))
            if not b:
                break
            chunks.append(b)
            left -= len(b)
        return b"".join(chunks)

    def _finish(self, reusable: bool) -> None:
        if self._done:
            return
        self._done = True
        try:
            self._release(reusable and self._resp.isclosed())
        finally:
            self._on_close()

    def close(self) -> None:
        if not self._done:
            try:
                self._resp.close()
            except Exception:
                pass
            self._finish(False)


class Response:
    """http.Response."""

    def __init__(self, status_code: int, status: str, header: Header, body: Any,
                 request: Optional[Request] = None):
        self.status_code = status_code
        self.status = status
        self.header = header
        self.body = body
        self.request = request

    # Go spells these StatusCode, Status, Header, Body.
    @property
    def StatusCode(self) -> int:
        return self.status_code


class _HostPool:
    def __init__(self) -> None:
        self.cond = threading.Condition()
        self.total = 0
        self.idle: list[http.client.HTTPConnection] = []


class Transport:
    """http.Transport: connection reuse and the per-host connection cap."""

    def __init__(self, max_conns_per_host: int = 0, max_idle_conns_per_host: int = 2,
                 ssl_context: Optional[ssl.SSLContext] = None):
        self.max_conns_per_host = max_conns_per_host
        self.max_idle_conns_per_host = max_idle_conns_per_host
        self.ssl_context = ssl_context
        self._lock = threading.Lock()
        self._pools: dict[tuple[str, str, int], _HostPool] = {}

    def _pool(self, key: tuple[str, str, int]) -> _HostPool:
        with self._lock:
            p = self._pools.get(key)
            if p is None:
                p = self._pools[key] = _HostPool()
            return p

    def _acquire(self, ctx: gocontext.Context, key: tuple[str, str, int],
                 timeout: Optional[float]) -> tuple[http.client.HTTPConnection, bool, _HostPool]:
        pool = self._pool(key)
        with pool.cond:
            while True:
                if pool.idle:
                    return pool.idle.pop(), True, pool
                if self.max_conns_per_host <= 0 or pool.total < self.max_conns_per_host:
                    pool.total += 1
                    break
                err = ctx.err()
                if err is not None:
                    raise err
                pool.cond.wait(0.05)
        scheme, host, port = key
        try:
            if scheme == "https":
                conn: http.client.HTTPConnection = http.client.HTTPSConnection(
                    host, port, timeout=timeout,
                    context=self.ssl_context or ssl.create_default_context())
            else:
                conn = http.client.HTTPConnection(host, port, timeout=timeout)
        except Exception:
            self._discard(pool)
            raise
        return conn, False, pool

    def _discard(self, pool: _HostPool) -> None:
        with pool.cond:
            pool.total -= 1
            pool.cond.notify_all()

    def _release(self, pool: _HostPool, conn: http.client.HTTPConnection, reusable: bool) -> None:
        with pool.cond:
            if reusable and len(pool.idle) < max(self.max_idle_conns_per_host, 0):
                pool.idle.append(conn)
                pool.cond.notify_all()
                return
            pool.total -= 1
            pool.cond.notify_all()
        try:
            conn.close()
        except Exception:
            pass

    def close_idle_connections(self) -> None:
        with self._lock:
            pools = list(self._pools.values())
        for pool in pools:
            with pool.cond:
                idle, pool.idle = pool.idle, []
                pool.total -= len(idle)
                pool.cond.notify_all()
            for c in idle:
                c.close()

    def round_trip(self, req: Request, ctx: gocontext.Context) -> Response:
        u = req.parsed
        scheme = u.scheme
        host = u.hostname()
        port = int(u.port()) if u.port() else (443 if scheme == "https" else 80)
        key = (scheme, host, port)
        path = u.escaped_path() or "/"
        if u.raw_query or u.force_query:
            path += "?" + u.raw_query
        headers = {k: v for k, v in req.header.items()}
        headers.setdefault("User-Agent", "Go-http-client/1.1")

        for attempt in range(2):
            remaining = ctx.remaining()
            if remaining is not None and remaining <= 0:
                raise ctx.err() or gocontext.DeadlineExceeded
            conn, reused, pool = self._acquire(ctx, key, remaining)
            if remaining is not None:
                conn.timeout = remaining

            def interrupt(c: http.client.HTTPConnection = conn) -> None:
                sock = c.sock
                if sock is not None:
                    try:
                        sock.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
            stop = gocontext.after_func(ctx, interrupt)
            try:
                if conn.sock is None:
                    conn.connect()
                elif remaining is not None:
                    conn.sock.settimeout(remaining)
                conn.request(req.method, path, body=req.body, headers=headers)
                resp = conn.getresponse()
            except (http.client.RemoteDisconnected, BrokenPipeError,
                    ConnectionResetError) as e:
                stop()
                self._release(pool, conn, False)
                if reused and attempt == 0 and ctx.err() is None:
                    continue
                raise (ctx.err() or e) from e
            except BaseException as e:
                stop()
                self._release(pool, conn, False)
                err = ctx.err()
                if err is not None:
                    raise err from e
                raise
            header = Header()
            for k, v in resp.getheaders():
                header.add(k, v)
            status = f"{resp.status} {resp.reason}".rstrip()
            body = _Body(resp, lambda ok, p=pool, c=conn: self._release(p, c, ok), ctx,
                         lambda: stop())
            return Response(resp.status, status, header, body, req)
        raise GoError("unreachable")


DEFAULT_TRANSPORT = Transport()


class Client:
    """http.Client."""

    def __init__(self, timeout: float = 0.0, transport: Optional[Transport] = None,
                 check_redirect: Optional[Callable[[Request, list[Request]],
                                                   Optional[BaseException]]] = None):
        self.timeout = timeout
        self.transport = transport
        self.check_redirect = check_redirect

    def copy(self) -> "Client":
        return Client(self.timeout, self.transport, self.check_redirect)

    def do(self, req: Request) -> Response:
        transport = self.transport or DEFAULT_TRANSPORT
        op = req.method[:1] + req.method[1:].lower()
        via: list[Request] = []
        while True:
            ctx = req.ctx
            cancel: Callable[[], None] = lambda: None
            if self.timeout and self.timeout > 0:
                ctx, cancel = gocontext.with_timeout(req.ctx, self.timeout)
            try:
                resp = transport.round_trip(req, ctx)
            except BaseException as e:
                cancel()
                if e is gocontext.DeadlineExceeded and req.ctx.err() is None and self.timeout:
                    e = _ClientTimeoutError(
                        "context deadline exceeded (Client.Timeout exceeded while awaiting "
                        "headers)", gocontext.DeadlineExceeded)
                if isinstance(e, (socket.timeout, TimeoutError)):
                    e = _ClientTimeoutError(f"{e or 'i/o timeout'}", gocontext.DeadlineExceeded)
                if not isinstance(e, BaseException) or isinstance(e, (KeyboardInterrupt, SystemExit)):
                    raise
                raise URLError(op, req.url, e if isinstance(e, Exception) else GoError(str(e))) from e
            # The body keeps the timeout running until it is closed or read to the end, as Go's
            # does; release it then.
            if isinstance(resp.body, _Body):
                prev = resp.body._on_close

                def on_close(prev: Callable[[], None] = prev, cancel: Callable[[], None] = cancel) -> None:
                    prev()
                    cancel()
                resp.body._on_close = on_close

            if resp.status_code not in (301, 302, 303, 307, 308):
                return resp
            loc = resp.header.get("Location")
            if not loc:
                return resp
            try:
                target = _resolve(req.parsed, loc)
            except gourl.URLParseError as e:
                resp.body.close()
                raise URLError(op, req.url, GoError(f"failed to parse Location header {go_quote(loc)}: {e}"))
            method, body = req.method, req.body
            if resp.status_code in (301, 302, 303) and method not in ("GET", "HEAD"):
                method, body = "GET", b""
            nreq = Request(req.ctx, method, target, body)
            for k, v in req.header.items():
                if gourl.parse(target).hostname() != req.parsed.hostname() and \
                        k in ("Authorization", "Www-Authenticate", "Cookie", "Cookie2"):
                    continue
                nreq.header.add(k, v)
            via.append(req)
            if self.check_redirect is not None:
                err = self.check_redirect(nreq, via)
            else:
                err = GoError("stopped after 10 redirects") if len(via) >= 10 else None
            if err is not None:
                if errors_is(err, ErrUseLastResponse):
                    return resp
                resp.body.close()
                raise URLError(op, req.url, err)
            resp.body.close()
            req = nreq


def _resolve(base: gourl.URL, ref: str) -> str:
    r = gourl.parse(ref)
    if r.scheme:
        return str(r)
    out = gourl.parse(str(base))
    if r.host:
        out.host, out.path, out.raw_path, out.raw_query = r.host, r.path, r.raw_path, r.raw_query
        out.user = r.user
        return str(out)
    if r.path.startswith("/"):
        out.path, out.raw_path = r.path, r.raw_path
    elif r.path:
        d = out.path.rsplit("/", 1)[0]
        out.path, out.raw_path = d + "/" + r.path, ""
    out.raw_query = r.raw_query
    out.fragment = ""
    return str(out)
