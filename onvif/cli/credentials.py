# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import os
from typing import Optional

from .. import credentials
from ..networking import ClientAuth
from . import state

# The base directories searched when neither --basedir nor ONVIF_BASEDIR names one, the
# per-user one first.
USER_BASE_DIR = ".onvif"
SYSTEM_BASE_DIR = "/etc/onvif"

# The labels a credential's origin is reported by: never a credential.
SOURCE_ENVIRONMENT = "environment"
SOURCE_BUILT_IN = "built-in default"


def credentials_search_path(flag_dir: str, env_base_dir: str, home: str) -> tuple[list[str], bool]:
    """The base directories, most significant first, and whether the first was named.

    A named directory REPLACES the chain: an operator who names one means that one. The
    home directory has to be absolute, or a unit started without HOME would read its
    credentials from wherever it happened to start.
    """
    if flag_dir:
        return [flag_dir], True
    if env_base_dir:
        return [env_base_dir], True
    bases: list[str] = []
    if os.path.isabs(home):
        bases.append(os.path.join(home, USER_BASE_DIR))
    bases.append(SYSTEM_BASE_DIR)
    return bases, False


def build_resolver(flag_dir: str) -> credentials.Resolver:
    """The file entry for the camera, then the ONVIF_USERNAME / ONVIF_PASSWORD blanket, then
    the compiled-in default. Every store is read eagerly, so a mistyped path or a malformed
    file is reported once, before any camera is contacted."""
    home = os.environ.get("HOME", "")
    if not home:
        state.Logger.debug().msg("no home directory, looking for credentials in "
                                 + SYSTEM_BASE_DIR + " only")
    bases, explicit = credentials_search_path(flag_dir, os.environ.get("ONVIF_BASEDIR", ""), home)
    chain = credentials.Chain()
    for base in bases:
        store = load_base(base, explicit)
        if store is not None:
            chain.append(store)
    source, auth = environment_credentials()
    chain.append(credentials.Static(source, auth))
    return chain


def load_base(base: str, explicit: bool) -> Optional[credentials.Store]:
    load = credentials.load_base if explicit else credentials.load_base_if_present
    store = load(base)
    report_store(base, store)
    return store


def report_store(base: str, store: Optional[credentials.Store]) -> None:
    """Say what was loaded, and warn -- never refuse -- about what any local account can
    read, in one line naming every offending file."""
    if store is None:
        state.Logger.debug().str("base", base).msg("no credentials directory there")
        return
    state.Logger.debug().str("base", base).int("entries", len(store)).msg("credentials loaded")
    lax = store.lax_permissions()
    if lax:
        state.Logger.warn().strs("files", lax).msg(
            "credentials files are readable by other local accounts, consider chmod 600")


def environment_credentials() -> tuple[str, ClientAuth]:
    user = os.environ.get("ONVIF_USERNAME", "")
    password = os.environ.get("ONVIF_PASSWORD")
    return blanket_credentials(user, password or "", password is not None)


def blanket_credentials(user: str, password: str, password_set: bool) -> tuple[str, ClientAuth]:
    """What ONVIF_USERNAME and ONVIF_PASSWORD mean. The label names the credential that is
    actually sent: an exported-but-empty ONVIF_USERNAME falls back to admin, in the label as
    well as in the value. An empty password is a legitimate account; an empty username sends
    no token at all, so it cannot be a credential."""
    source = SOURCE_BUILT_IN
    if user or password_set:
        source = SOURCE_ENVIRONMENT
    if not user:
        user = "admin"
    if not password_set:
        password = "admin"
    return source, ClientAuth(user, password)


def credentials_for(uuid: str) -> tuple[ClientAuth, str]:
    """The credentials for one camera, and where they came from. Nothing about the
    credential itself is ever logged, not even the username."""
    if state.resolver is None:
        return ClientAuth(), "none"
    auth, source, ok = state.resolver.resolve(uuid)
    if not ok:
        return ClientAuth(), "none"
    if not uuid:
        state.Logger.debug().str("credentials", source).msg("no camera identifier, using the blanket credentials")
    else:
        state.Logger.debug().str("uuid", uuid).str("credentials", source).msg("credentials resolved")
    return auth, source
