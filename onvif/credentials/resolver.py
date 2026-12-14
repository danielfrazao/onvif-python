# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import re
from typing import Optional, Protocol

from ..networking import ClientAuth


class Resolver(Protocol):
    """Yields the credentials to present to one camera.

    The identifier is the device's WS-Discovery endpoint reference. ``source`` names where
    the answer came from -- a file, or the label a Static was built with -- and never holds
    a secret: "401" and "401 with the compiled-in admin/admin" call for different actions.
    A miss is reported by ``ok``, not by an error. resolve must be safe for concurrent use.
    """

    def resolve(self, id: str) -> tuple[ClientAuth, str, bool]: ...


class _StaticResolver:
    __slots__ = ("_source", "_auth")

    def __init__(self, source: str, auth: ClientAuth):
        self._source, self._auth = source, auth

    def resolve(self, id: str) -> tuple[ClientAuth, str, bool]:
        return self._auth, self._source, True

    # The rendering hides the credentials, at every nesting depth.
    def __str__(self) -> str:
        return "credentials.Static(" + self._source + ")"

    __repr__ = __str__


def Static(source: str, auth: ClientAuth) -> Resolver:
    """The same credentials for every camera, labelled with source.

    The tail of a Chain: it always matches, so any member placed after it is unreachable.
    """
    return _StaticResolver(source, auth)


class Chain(list):
    """Resolves through its members in order, the first match winning.

    It is where the whole precedence of the tool is written down. A None member is skipped,
    as is a None Store. Assembled before use and never mutated afterwards.
    """

    def resolve(self, id: str) -> tuple[ClientAuth, str, bool]:
        for r in self:
            if r is None:
                continue
            auth, source, ok = r.resolve(id)
            if ok:
                return auth, source, True
        return ClientAuth(), "", False

    def __repr__(self) -> str:
        return "credentials.Chain[" + ", ".join(repr(r) for r in self) + "]"


_URN_PREFIX = "urn:uuid:"
_UUID_PREFIX = "uuid:"
_UUID_SHAPE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\Z")


def canonical_id(id: str) -> str:
    """Reduce a camera identifier to the form a Store is keyed by.

    Both prefixes are stripped, case-insensitively, because both occur: ONVIF Core section
    7.1 prefers URN:UUID over WS-Discovery's "uuid:" but forwards to a "should". What
    follows is lowered only when it is a UUID (RFC 4122 section 3); anything else is compared
    case-sensitively (RFC 8141 section 3.1). It normalises and never rejects.
    """
    id = id.strip()
    if id[:len(_URN_PREFIX)].lower() == _URN_PREFIX:
        id = id[len(_URN_PREFIX):]
    elif id[:len(_UUID_PREFIX)].lower() == _UUID_PREFIX:
        id = id[len(_UUID_PREFIX):]
    if is_uuid(id):
        return id.lower()
    return id


def is_uuid(s: str) -> bool:
    """Whether s is a UUID in the textual form of RFC 4122 section 3, with no prefix."""
    return _UUID_SHAPE.match(s) is not None


CanonicalID = canonical_id
IsUUID = is_uuid
