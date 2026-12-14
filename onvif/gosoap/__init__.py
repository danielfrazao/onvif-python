# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The SOAP 1.2 envelope builder and the WS-Security UsernameToken.

A port of the ``gosoap`` package of github.com/ontavu/go-wsd, which the Go library imports.
The envelope is an :mod:`onvif.etree` document, so that its serialisation follows etree's
rules exactly: ``soap-env`` and ``soap-enc`` declared on the root, then every other prefix
in sorted order, an empty Header written ``<soap-env:Header/>``.
"""

from __future__ import annotations

import base64
import datetime as _dt
import hashlib
import os
from typing import Iterable, Optional

from .. import etree, goxml
from ..goxml import struct, xf

__all__ = ["SoapMessage", "new_empty_soap", "new_soap_message", "Security",
           "new_security", "new_security_at", "generate_token", "format_rfc3339_nano"]


class SoapMessage:
    """A SOAP envelope under construction."""

    def __init__(self, doc: Optional[etree.Document] = None):
        self.doc = doc

    def clone(self) -> "SoapMessage":
        if self.doc is None:
            return SoapMessage()
        return SoapMessage(self.doc.copy())

    def _document(self) -> etree.Document:
        if self.doc is None:
            self.doc = _build_soap_root()
        return self.doc

    def string(self) -> str:
        if self.doc is None:
            return ""
        return self.doc.write_to_string()

    __str__ = string

    def body(self) -> str:
        """The first child of Body, indented with tabs, as a standalone document."""
        if self.doc is None or self.doc.root() is None:
            return ""
        body = self.doc.root().select_element("Body")
        if body is None:
            return ""
        children = body.child_elements()
        if not children:
            return ""
        doc = etree.Document()
        doc.set_root(children[0].copy())
        return doc.write_to_string()

    def _section(self, name: str) -> Optional[etree.Element]:
        root = self._document().root()
        if root is None:
            return None
        return root.select_element(name)

    def add_string_body_content(self, data: str) -> None:
        self.add_body_content(_parse_fragment(data))

    def add_body_content(self, element: Optional[etree.Element]) -> None:
        body = self._section("Body")
        if body is not None and element is not None:
            body.add_child(element)

    def add_body_contents(self, elements: Iterable[Optional[etree.Element]]) -> None:
        body = self._section("Body")
        if body is None:
            return
        for e in elements:
            if e is not None:
                body.add_child(e)

    def add_string_header_content(self, data: str) -> None:
        self.add_header_content(_parse_fragment(data))

    def add_header_content(self, element: Optional[etree.Element]) -> None:
        header = self._section("Header")
        if header is not None and element is not None:
            header.add_child(element)

    def add_header_contents(self, elements: Iterable[Optional[etree.Element]]) -> None:
        header = self._section("Header")
        if header is None:
            return
        for e in elements:
            if e is not None:
                header.add_child(e)

    def add_root_namespace(self, key: str, value: str) -> None:
        root = self._document().root()
        if root is not None:
            root.create_attr("xmlns:" + key, value)

    def add_root_namespaces(self, namespaces: dict[str, str]) -> None:
        root = self._document().root()
        if root is None:
            return
        for key in sorted(namespaces):
            root.create_attr("xmlns:" + key, namespaces[key])

    def add_ws_security(self, username: str, password: str) -> None:
        self.add_ws_security_at(username, password, _dt.datetime.now(_dt.timezone.utc))

    def add_ws_security_at(self, username: str, password: str, created: _dt.datetime) -> None:
        """A UsernameToken stamped at ``created`` -- the device's clock, not ours."""
        auth = new_security_at(username, password, created)
        self.add_string_header_content(goxml.marshal_indent(auth, "", "  "))

    def add_action(self, action: str) -> None:
        """A wsa:Action header, deliberately not mustUnderstand."""
        if not action:
            return
        element = etree.Element("wsa:Action")
        element.set_text(action)
        self.add_header_content(element)


def new_empty_soap() -> SoapMessage:
    return SoapMessage(_build_soap_root())


def new_soap_message(payload: str) -> SoapMessage:
    doc = etree.Document()
    doc.read_from_string(payload)
    return SoapMessage(doc)


def _parse_fragment(data: str) -> Optional[etree.Element]:
    doc = etree.Document()
    doc.read_from_string(data)
    return doc.root()


def _build_soap_root() -> etree.Document:
    doc = etree.Document()
    doc.create_proc_inst("xml", 'version="1.0" encoding="UTF-8"')
    env = doc.create_element("soap-env:Envelope")
    env.create_element("soap-env:Header")
    env.create_element("soap-env:Body")
    env.create_attr("xmlns:soap-env", "http://www.w3.org/2003/05/soap-envelope")
    env.create_attr("xmlns:soap-enc", "http://www.w3.org/2003/05/soap-encoding")
    return doc


# -- WS-Security ---------------------------------------------------------------------------

PASSWORD_TYPE = ("http://docs.oasis-open.org/wss/2004/01/"
                 "oasis-200401-wss-username-token-profile-1.0#PasswordDigest")
ENCODING_TYPE = ("http://docs.oasis-open.org/wss/2004/01/"
                 "oasis-200401-wss-soap-message-security-1.0#Base64Binary")


@struct
class _Password:
    Type: str = xf("Type,attr")
    Password: str = xf(",chardata", repr=False)


@struct
class _Nonce:
    Type: str = xf("EncodingType,attr")
    Nonce: str = xf(",chardata")


@struct
class _WSAuth:
    __xml_name__ = "UsernameToken"
    Username: str = xf("Username")
    Password: _Password = xf("Password", factory=_Password)
    Nonce: _Nonce = xf("Nonce", factory=_Nonce)
    Created: str = xf("http://docs.oasis-open.org/wss/2004/01/"
                      "oasis-200401-wss-wssecurity-utility-1.0.xsd Created")


@struct
class Security:
    """<Security xmlns="...wssecurity-secext-1.0.xsd"><UsernameToken>...</UsernameToken>"""

    __xml_name__ = ("http://docs.oasis-open.org/wss/2004/01/"
                    "oasis-200401-wss-wssecurity-secext-1.0.xsd Security")
    Auth: _WSAuth = xf("", factory=_WSAuth)


_NONCE_BYTES = 24


def _new_nonce() -> str:
    return base64.b64encode(os.urandom(_NONCE_BYTES)).decode()


def format_rfc3339_nano(t: _dt.datetime) -> str:
    """time.RFC3339Nano: fractional seconds with trailing zeros trimmed, Z for UTC."""
    if t.tzinfo is None:
        t = t.replace(tzinfo=_dt.timezone.utc)
    s = t.strftime("%Y-%m-%dT%H:%M:%S")
    if t.microsecond:
        s += ("." + "%06d" % t.microsecond).rstrip("0")
    off = t.utcoffset()
    if not off:
        return s + "Z"
    total = int(off.total_seconds())
    sign = "+" if total >= 0 else "-"
    total = abs(total)
    return s + f"{sign}{total // 3600:02d}:{(total % 3600) // 60:02d}"


def new_security(username: str, password: str) -> Security:
    return _new_security_at(username, password, _new_nonce(), _dt.datetime.now(_dt.timezone.utc))


def new_security_at(username: str, password: str, created: _dt.datetime) -> Security:
    return _new_security_at(username, password, _new_nonce(), created)


def _new_security_at(username: str, password: str, nonce: str, created: _dt.datetime) -> Security:
    stamp = format_rfc3339_nano(created)
    return Security(Auth=_WSAuth(
        Username=username,
        Password=_Password(Type=PASSWORD_TYPE,
                           Password=generate_token(username, nonce, stamp, password)),
        Nonce=_Nonce(Type=ENCODING_TYPE, Nonce=nonce),
        Created=stamp))


def generate_token(username: str, nonce: str, created: str, password: str) -> str:
    """Base64(SHA1(nonce + created + password)), the nonce decoded from base64 first."""
    try:
        decoded = base64.b64decode(nonce, validate=True)
    except (ValueError, base64.binascii.Error):
        decoded = nonce.encode()
    h = hashlib.sha1()
    h.update(decoded)
    h.update(created.encode())
    h.update(password.encode())
    return base64.b64encode(h.digest()).decode()
