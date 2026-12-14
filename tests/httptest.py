# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""net/http/httptest for the tests: a local server running a handler function."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable, Optional


@dataclass
class Request:
    method: str
    path: str  # the request URI, query included
    headers: dict
    body: bytes


@dataclass
class Reply:
    status: int = 200
    body: bytes | str = b""
    headers: list = field(default_factory=list)
    stream: Optional[Callable[[], bytes]] = None  # called until it raises or the peer goes


Handler = Callable[[Request], Optional[Reply]]


class Server:
    def __init__(self, handler: Handler):
        self.handler = handler
        outer = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):  # silence
                pass

            def _serve(self):
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n) if n else b""
                req = Request(self.command, self.path, dict(self.headers), body)
                try:
                    reply = outer.handler(req) or Reply()
                except ConnectionError:
                    return
                data = reply.body.encode() if isinstance(reply.body, str) else reply.body
                if reply.stream is not None:
                    try:
                        self.send_response(reply.status)
                        self.send_header("Connection", "close")
                        self.end_headers()
                        while True:
                            self.wfile.write(reply.stream())
                    except (BrokenPipeError, ConnectionResetError, OSError):
                        self.close_connection = True
                    return
                try:
                    self.send_response(reply.status)
                    for k, v in reply.headers:
                        self.send_header(k, v)
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            do_POST = do_GET = _serve

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.httpd.daemon_threads = True
        self.thread = threading.Thread(target=self.httpd.serve_forever, args=(0.05,), daemon=True)
        self.thread.start()
        host, port = self.httpd.server_address[:2]
        self.addr = f"{host}:{port}"
        self.url = f"http://{self.addr}"

    def close(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()

    def __enter__(self) -> "Server":
        return self

    def __exit__(self, *a) -> None:
        self.close()


def envelope(body: str, header: str = "") -> str:
    return ('<?xml version="1.0" encoding="UTF-8"?>'
            '<SOAP-ENV:Envelope xmlns:SOAP-ENV="http://www.w3.org/2003/05/soap-envelope" '
            'xmlns:tt="http://www.onvif.org/ver10/schema" '
            'xmlns:tds="http://www.onvif.org/ver10/device/wsdl" '
            'xmlns:trt="http://www.onvif.org/ver10/media/wsdl" '
            'xmlns:tptz="http://www.onvif.org/ver20/ptz/wsdl" '
            'xmlns:tev="http://www.onvif.org/ver10/events/wsdl" '
            'xmlns:wsnt="http://docs.oasis-open.org/wsn/b-2" '
            'xmlns:wsa="http://www.w3.org/2005/08/addressing" '
            'xmlns:ter="http://www.onvif.org/ver10/error">'
            f'<SOAP-ENV:Header>{header}</SOAP-ENV:Header><SOAP-ENV:Body>{body}</SOAP-ENV:Body>'
            '</SOAP-ENV:Envelope>')


def fault(code: str = "SOAP-ENV:Sender", subcode: str = "ter:ActionNotSupported",
          reason: str = "not supported") -> str:
    return envelope('<SOAP-ENV:Fault><SOAP-ENV:Code><SOAP-ENV:Value>' + code + '</SOAP-ENV:Value>'
                    '<SOAP-ENV:Subcode><SOAP-ENV:Value>' + subcode + '</SOAP-ENV:Value>'
                    '</SOAP-ENV:Subcode></SOAP-ENV:Code><SOAP-ENV:Reason><SOAP-ENV:Text '
                    'xml:lang="en">' + reason + '</SOAP-ENV:Text></SOAP-ENV:Reason></SOAP-ENV:Fault>')
