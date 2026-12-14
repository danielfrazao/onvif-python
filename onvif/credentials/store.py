# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import errno
import json
import os
import stat
from typing import Optional, Protocol

from ..goerrors import GoError, errorf, go_quote
from ..networking import ClientAuth
from .errorz import ErrDuplicateEntry, ErrMalformedFile
from .resolver import canonical_id

# SUB_DIR is the directory, under a base directory, that holds the credential files.
SUB_DIR = "credentials"

# MAX_FILE_BYTES bounds one credentials file: hand-written files are a few hundred bytes.
MAX_FILE_BYTES = 1 << 20


class NotExistError(GoError, FileNotFoundError):
    """fs.ErrNotExist."""


class PermissionDeniedError(GoError, PermissionError):
    """fs.ErrPermission."""


class FS(Protocol):
    """The filesystem a Store is loaded from: a directory, as Go's fs.FS sees it."""

    def read_dir(self) -> list[str]: ...

    def stat(self, name: str) -> os.stat_result: ...

    def read_file(self, name: str) -> bytes: ...


class DirFS:
    """os.DirFS: a directory, followed through symbolic links."""

    def __init__(self, path: str):
        self.path = path

    def read_dir(self) -> list[str]:
        return sorted(os.listdir(self.path))

    def stat(self, name: str) -> os.stat_result:
        return os.stat(os.path.join(self.path, name))

    def read_file(self, name: str) -> bytes:
        with open(os.path.join(self.path, name), "rb") as f:
            return f.read()


class MapFS:
    """fstest.MapFS: an in-memory filesystem, name -> (data, mode). A name holding a slash
    lives in a sub-directory, which the root lists as a directory."""

    def __init__(self, files: dict[str, tuple[bytes, int]]):
        self.files = files

    def read_dir(self) -> list[str]:
        return sorted({name.split("/", 1)[0] for name in self.files})

    def stat(self, name: str) -> os.stat_result:
        if name not in self.files:
            if any(k.startswith(name + "/") for k in self.files):
                return os.stat_result((stat.S_IFDIR | 0o755, 0, 0, 1, 0, 0, 0, 0, 0, 0))
            raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), name)
        data, mode = self.files[name]
        if not stat.S_IFMT(mode):
            mode |= stat.S_IFREG
        return os.stat_result((mode, 0, 0, 1, 0, 0, len(data), 0, 0, 0))

    def read_file(self, name: str) -> bytes:
        return self.files[name][0]


class _Entry:
    __slots__ = ("auth", "file")

    def __init__(self, auth: ClientAuth, file: str):
        self.auth, self.file = auth, file


class Store:
    """A set of camera credentials read once from a directory of JSON files.

    Each *.json file is a JSON object mapping a camera identifier to {"user", "password"}.
    The file name is decoration: only the keys identify a camera. Immutable once loaded,
    which is its whole concurrency story. Its rendering reports a count, never an entry.
    """

    def __init__(self) -> None:
        self._by_id: dict[str, _Entry] = {}
        self._lax: list[str] = []

    def resolve(self, id: str) -> tuple[ClientAuth, str, bool]:
        e = self._by_id.get(canonical_id(id))
        if e is None:
            return ClientAuth(), "", False
        return e.auth, e.file, True

    def __len__(self) -> int:
        return len(self._by_id)

    def len(self) -> int:
        return len(self._by_id)

    def lax_permissions(self) -> list[str]:
        """The files whose mode grants any access to group or other, in directory order."""
        return list(self._lax)

    def __str__(self) -> str:
        return f"credentials.Store({len(self._by_id)} entries)"

    __repr__ = __str__

    def _load_file(self, fsys: FS, name: str) -> None:
        try:
            raw = fsys.read_file(name)
        except OSError as e:
            raise errorf("%s: %w", name, _os_error(e)) from None
        if not raw.strip():
            raise errorf("%w: %s: the file is empty", ErrMalformedFile, name)
        try:
            entries = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs)
        except (ValueError, UnicodeDecodeError) as e:
            raise errorf("%w: %s: %s", ErrMalformedFile, name, _json_fault(e, raw)) from None
        if entries is None:
            entries = []
        if not isinstance(entries, list):
            raise errorf("%w: %s: %s", ErrMalformedFile, name, _shape_fault(entries))
        # A JSON object decodes into a Go map, where a repeated key keeps its last value.
        last: dict[str, object] = {}
        for id, fe in entries:
            last[id] = fe
        for id, fe in last.items():
            if fe is None:
                fe = []
            if not isinstance(fe, list):
                raise errorf("%w: %s: %s", ErrMalformedFile, name,
                             f"a {_json_kind(fe)} was found where a object was expected")
            user, password = "", ""
            for k, v in fe:
                if k.lower() in ("user", "password"):
                    if not isinstance(v, str) and v is not None:
                        raise errorf("%w: %s: %s", ErrMalformedFile, name,
                                     f"field \"{k.lower()}\" is a {_json_kind(v)}, want string")
                    if k.lower() == "user":
                        user = v or ""
                    else:
                        password = v or ""
            key = canonical_id(id)
            if not key:
                raise errorf("%w: %s: an entry has an empty camera identifier", ErrMalformedFile, name)
            if not user:
                raise errorf("%w: %s: entry %q has no user", ErrMalformedFile, name, id)
            if key in self._by_id:
                raise errorf("%w: %q, in %s and %s", ErrDuplicateEntry, id, self._by_id[key].file, name)
            self._by_id[key] = _Entry(ClientAuth(user, password), name)


def _pairs(pairs: list) -> list:
    # Keeps every pair, in order, so that a duplicate key in one file is seen by the loader.
    return pairs


def _json_kind(v: object) -> str:
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, (int, float)):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, list):
        return "object"
    if v is None:
        return "null"
    return "array"


def _shape_fault(v: object) -> str:
    return "the file is not an object mapping a camera identifier to a user and a password"


def _json_fault(e: BaseException, raw: bytes) -> str:
    """A decoder failure rendered without quoting the document: the offending character may
    be a character of a password, so only positions cross this boundary."""
    pos = getattr(e, "pos", None)
    if pos is not None:
        return f"invalid JSON at byte {pos}"
    return "the file is not an object mapping a camera identifier to a user and a password"


def _os_error(e: OSError) -> BaseException:
    if e.errno == errno.ENOENT:
        return NotExistError(os.strerror(e.errno))
    if e.errno in (errno.EACCES, errno.EPERM):
        return PermissionDeniedError(os.strerror(e.errno))
    return GoError(e.strerror or str(e))


def insecure_mode(mode: int) -> bool:
    """A mode that lets another local account read the file. The decision of what to do
    about it belongs to the caller: this package may not log."""
    return stat.S_IMODE(mode) & 0o077 != 0


def _credential_files(fsys: FS) -> tuple[list[str], list[str]]:
    """The *.json regular files of fsys, in directory order, and those with lax modes.

    stat follows a symbolic link -- a credentials file kept as a link into /run/secrets is
    judged by the mode of the file holding the password. Anything that is not a regular
    file is skipped: reading a fifo named a.json would block before any context exists.
    """
    try:
        listing = fsys.read_dir()
    except OSError as e:
        raise _os_error(e) from None
    names, lax = [], []
    for name in listing:
        if not name.endswith(".json"):
            continue
        try:
            info = fsys.stat(name)
        except OSError as e:
            raise errorf("%s: %w", name, _os_error(e)) from None
        if not stat.S_ISREG(info.st_mode):
            continue
        if info.st_size > MAX_FILE_BYTES:
            raise errorf("%w: %s: %d bytes, more than the %d a credentials file may hold",
                         ErrMalformedFile, name, info.st_size, MAX_FILE_BYTES)
        names.append(name)
        if insecure_mode(info.st_mode):
            lax.append(name)
    return names, lax


def load_fs(fsys: FS) -> Store:
    """Load over an arbitrary filesystem, so the loader can be exercised without one."""
    names, lax = _credential_files(fsys)
    store = Store()
    store._lax = lax
    for name in names:
        store._load_file(fsys, name)
    return store


def load(directory: str) -> Store:
    """Read the *.json files of directory -- typically os.path.join(base, SUB_DIR).

    A missing directory is an error wrapping NotExistError: an operator who named a
    directory should hear about a typo. Use load_base_if_present for a default location.
    """
    try:
        store = load_fs(DirFS(directory))
    except BaseException as e:
        if isinstance(e, (KeyboardInterrupt, SystemExit)):
            raise
        raise errorf("%s: %w", directory, e) from None
    for e in store._by_id.values():
        e.file = os.path.join(directory, e.file)
    store._lax = [os.path.join(directory, n) for n in store._lax]
    return store


def load_base(base: str) -> Store:
    return load(os.path.join(base, SUB_DIR))


def load_base_if_present(base: str) -> Optional[Store]:
    """None when base/credentials does not exist; every other failure still raises."""
    from ..goerrors import errors_is
    try:
        return load_base(base)
    except GoError as e:
        if errors_is(e, NotExistError):
            return None
        raise


Load, LoadBase, LoadBaseIfPresent, LoadFS, InsecureMode = \
    load, load_base, load_base_if_present, load_fs, insecure_mode
