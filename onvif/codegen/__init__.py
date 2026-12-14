# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""onvif-codegen: generate the ONVIF SOAP call wrappers and the Profile clients.

``python -m onvif.codegen sdk PACKAGE CALLS_FILE`` writes one ``<Method>_auto.py`` per method
listed in CALLS_FILE, in the directory holding it, plus the ``calls.py`` index that the
package re-exports. That directory must be named PACKAGE.

``python -m onvif.codegen profile PACKAGE MANIFEST_DIR`` writes one ``profile_<Letter>_auto.py``
per ``*.profile`` manifest found in MANIFEST_DIR, to its parent directory, which must be named
PACKAGE. All the manifests are read together: the whole set decides how an ambiguous
operation name is spelled.

Never hand-edit a generated file; tests/test_codegen.py regenerates them and compares.
"""

from __future__ import annotations

import glob
import importlib
import keyword
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Optional

from .. import zlog

__all__ = ["main", "codegen_sdk", "codegen_profile", "get_methods", "CodegenError",
           "render_method", "render_index", "render_profile", "GENERATED_SUFFIX"]

Logger = zlog.new_console_logger()

GENERATED_SUFFIX = "_auto.py"

HEADER = """# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT
"""


class CodegenError(Exception):
    pass


ErrMissingSubcommand = CodegenError("missing sub-command")


@dataclass
class Method:
    name: str


def _is_exported_identifier(s: str) -> bool:
    return s.isidentifier() and not keyword.iskeyword(s) and s[:1].isupper()


def get_methods(source_file: str) -> list[Method]:
    """The ONVIF method names in source_file, one per line.

    '#' introduces a comment line and anything after the first blank on a line is ignored.
    Every failure is reported rather than skipped: an unreadable or empty source must not
    look like success. A name becomes both a type reference and a file name, so anything
    that is not an exported identifier is refused -- a '/' or '..' would write outside the
    target directory.
    """
    try:
        fin = open(source_file, encoding="utf-8")
    except OSError as e:
        raise CodegenError(f"opening {source_file}: {e}") from None
    out: list[Method] = []
    with fin:
        try:
            lines = fin.read().splitlines()
        except (OSError, UnicodeDecodeError) as e:
            raise CodegenError(f"reading {source_file}: {e}") from None
    for lineno, raw in enumerate(lines, 1):
        line = raw.strip()
        method = line.split(" ", 1)[0]
        if not method or method.startswith("#"):
            continue
        if not _is_exported_identifier(method):
            raise CodegenError(f"{source_file}:{lineno}: \"{method}\" is not an exported identifier")
        out.append(Method(method))
    if not out:
        raise CodegenError(f"{source_file}: no method listed")
    return out


# -- sdk -----------------------------------------------------------------------------------

METHOD_TEMPLATE = HEADER + '''
# Code generated : DO NOT EDIT.

from __future__ import annotations

from ..context import Context
from ..goxml import struct, xf
from ..networking import Client, read_and_parse
from .{module} import {request}, {reply}


@struct
class _Body:
    {reply}: {reply} = xf(factory={reply})


@struct
class _Envelope:
    Header: _Empty = xf(factory=lambda: _Empty())
    Body: _Body = xf(factory=_Body)


@struct
class _Empty:
    pass


def call_{request}(ctx: Context, dev: Client, request: {request}) -> {reply}:
    """Forward the call to dev.call_method(), then parse the payload of the reply as a
    {reply}."""
    reply = _Envelope()
    http_reply = dev.call_method(ctx, request)
    read_and_parse(http_reply, reply, "{request}")
    return reply.Body.{reply}
'''

INDEX_TEMPLATE = HEADER + '''
# Code generated from calls.txt : DO NOT EDIT.

"""Every call_<Method> wrapper of this package, one module per method."""

{imports}

__all__ = [
{names}
]
'''


def render_method(module: str, request: str) -> str:
    return METHOD_TEMPLATE.format(module=module, request=request, reply=request + "Response")


def render_index(methods: list[Method]) -> str:
    imports = "\n".join(f"from .{m.name}_auto import call_{m.name}" for m in methods)
    names = "\n".join(f'    "call_{m.name}",' for m in methods)
    return INDEX_TEMPLATE.format(imports=imports, names=names)


def _output_dir(pkg: str, source: str) -> str:
    """The directory holding the source, which must be named after the package."""
    d = os.path.dirname(source) or "."
    base = os.path.basename(os.path.abspath(d))
    if base != pkg:
        raise CodegenError(f'package "{pkg}" does not match the directory holding {source} ("{base}")')
    return d


def _type_modules(directory: str) -> list[str]:
    mods = []
    for path in sorted(glob.glob(os.path.join(directory, "*.py"))):
        name = os.path.basename(path)[:-3]
        if name.endswith("_auto") or name in ("__init__", "calls"):
            continue
        mods.append(name)
    return mods


def _defining_module(directory: str, mods: list[str], name: str) -> Optional[str]:
    """The module of the package that declares the class ``name`` (a type module first)."""
    pat = re.compile(rf"^(class {re.escape(name)}\b|{re.escape(name)} = )", re.M)
    for m in sorted(mods, key=lambda x: (x != "types", x)):
        with open(os.path.join(directory, m + ".py"), encoding="utf-8") as f:
            if pat.search(f.read()):
                return m
    return None


def _write(path: str, content: str) -> None:
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
    except OSError as e:
        raise CodegenError(f"creating {path}: {e}") from None


def codegen_sdk(pkg: str, source: str) -> None:
    out_dir = _output_dir(pkg, source)
    methods = get_methods(source)
    mods = _type_modules(out_dir)
    for m in methods:
        for name in (m.name, m.name + "Response"):
            if _defining_module(out_dir, mods, name) is None:
                raise CodegenError(f"{source}: no type {name} in package {pkg}")
        module = _defining_module(out_dir, mods, m.name)
        _write(os.path.join(out_dir, m.name + GENERATED_SUFFIX), render_method(module, m.name))
    _write(os.path.join(out_dir, "calls.py"), render_index(methods))
    Logger.info().str("pkg", pkg).int("methods", len(methods)).str("dir", out_dir).msg("Generated")
    _report_orphans(out_dir, methods)


def _report_orphans(out_dir: str, methods: list[Method]) -> None:
    """Fail on a generated file whose method is no longer listed: it is stale but still
    imports. Reported rather than deleted -- the message says exactly what to remove."""
    expected = {m.name + GENERATED_SUFFIX for m in methods}
    found = sorted(os.path.basename(p) for p in glob.glob(os.path.join(out_dir, "*" + GENERATED_SUFFIX)))
    orphans = [n for n in found if n not in expected]
    if orphans:
        raise CodegenError(f"{out_dir} holds {len(orphans)} generated file(s) with no entry in "
                           f"the source, remove them: {' '.join(orphans)}")


# -- profile -------------------------------------------------------------------------------

# The suffix used when an operation name is ambiguous. A fixed table rather than a
# derivation, because it appears in public method names.
SERVICE_SUFFIX = {"device": "Device", "media": "Media", "ptz": "PTZ", "event": "Event"}

REQUIREMENT_TEXT = {
    "M": "mandatory for clients",
    "C": "conditional",
    "O": "optional",
    "M*": "mandatory for clients, subject to the footnote of that section",
}


@dataclass
class ProfileOperation:
    service: str
    operation: str
    method: str
    require: str
    section: str
    feature: str = ""


@dataclass
class ProfileManifest:
    letter: str
    type: str
    source: str
    mandatory: list[str] = field(default_factory=list)
    contingent: list[str] = field(default_factory=list)
    services: list[str] = field(default_factory=list)
    operations: list[ProfileOperation] = field(default_factory=list)


def _profile_output_dir(pkg: str, manifest_dir: str) -> tuple[str, str]:
    out_dir = os.path.dirname(os.path.normpath(manifest_dir)) or "."
    absd = os.path.abspath(out_dir)
    base = os.path.basename(absd)
    if base != pkg:
        raise CodegenError(f'package "{pkg}" does not match the directory holding {manifest_dir} ("{base}")')
    return out_dir, os.path.dirname(absd)


def load_service_operations(root: str) -> dict[str, set[str]]:
    return {s: {m.name for m in get_methods(os.path.join(root, s, "calls.txt"))}
            for s in SERVICE_SUFFIX}


def ambiguous_operations(known: dict[str, set[str]]) -> set[str]:
    """Operation names exported by more than one service, counted over every calls.txt so
    that adding a Profile can never rename a method on another one."""
    count: dict[str, int] = {}
    for ops in known.values():
        for op in ops:
            count[op] = count.get(op, 0) + 1
    return {op for op, n in count.items() if n > 1}


def parse_profile_manifest(path: str, known: dict[str, set[str]],
                           collisions: set[str]) -> ProfileManifest:
    letter = os.path.basename(path)[: -len(".profile")]
    if not ("P" + letter).isidentifier() or not letter[:1].isupper():
        raise CodegenError(f'{path}: "{letter}" is not usable as a Profile name')
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError as e:
        raise CodegenError(f"opening {path}: {e}") from None

    manifest = ProfileManifest(letter, "Profile" + letter, path)
    requirement: dict[str, str] = {}
    features: dict[str, str] = {}
    seen: set[str] = set()
    for lineno, raw in enumerate(lines, 1):
        line = raw.strip()
        if "#" in line:
            line = line[: line.index("#")].strip()
        if not line:
            continue
        fields = line.split()
        where = f"{path}:{lineno}"
        if fields[0] == "service":
            if len(fields) != 3:
                raise CodegenError(f"{where}: expected `service <package> <M|C>`")
            if fields[1] not in SERVICE_SUFFIX:
                raise CodegenError(f'{where}: unknown service "{fields[1]}"')
            if fields[2] not in ("M", "C"):
                raise CodegenError(f'{where}: service requirement must be M or C, got "{fields[2]}"')
            if fields[1] in requirement:
                raise CodegenError(f'{where}: service "{fields[1]}" declared twice')
            requirement[fields[1]] = fields[2]
        elif fields[0] == "feature":
            if len(fields) < 3:
                raise CodegenError(f"{where}: expected `feature <section> <title>`")
            features[fields[1]] = " ".join(fields[2:])
        else:
            if len(fields) != 4:
                raise CodegenError(f"{where}: expected `<service> <Operation> <M|C|O|M*> <section>`")
            service, operation, require, section = fields
            if service not in SERVICE_SUFFIX:
                raise CodegenError(f'{where}: unknown service "{service}"')
            if require not in REQUIREMENT_TEXT:
                raise CodegenError(f'{where}: requirement must be M, C, O or M*, got "{require}"')
            if not _is_exported_identifier(operation):
                raise CodegenError(f'{where}: "{operation}" is not an exported identifier')
            # The check that makes a curation slip fail the build rather than ship: the
            # specification's tables use informal names (7.5 says "Reboot").
            if operation not in known[service]:
                raise CodegenError(f'{where}: {service} has no operation "{operation}" -- see {service}/calls.txt')
            key = service + "." + operation
            if key in seen:
                raise CodegenError(f"{where}: {key} listed twice")
            seen.add(key)
            method = operation + SERVICE_SUFFIX[service] if operation in collisions else operation
            manifest.operations.append(ProfileOperation(service, operation, method, require, section))
    if not manifest.operations:
        raise CodegenError(f"{path}: no operation listed")
    for op in manifest.operations:
        if op.section not in features:
            raise CodegenError(f"{path}: {op.operation} cites section {op.section}, which no "
                               "`feature` line declares")
        op.feature = features[op.section]
    used = {op.service for op in manifest.operations}
    for op in manifest.operations:
        if op.service not in requirement:
            raise CodegenError(f"{path}: {op.service} is used but has no `service` line")
    for service, level in requirement.items():
        if service not in used:
            raise CodegenError(f"{path}: service {service} is declared but never used")
        (manifest.mandatory if level == "M" else manifest.contingent).append(service)
        manifest.services.append(service)
    manifest.mandatory.sort()
    manifest.contingent.sort()
    manifest.services.sort()
    manifest.operations.sort(key=lambda o: o.method)
    return manifest


def render_profile(pkg: str, m: ProfileManifest) -> str:
    out = [HEADER, f"# Code generated from {m.source} : DO NOT EDIT.", "",
           "from __future__ import annotations", "",
           "from typing import Optional", "",
           "from .. import " + ", ".join(m.services), "from ..context import Context",
           "from ..networking import Client",
           f"from .profile_ext import {m.type}Ext", "", ""]
    out.append(f"class {m.type}({m.type}Ext):")
    out.append(f'    """The operations that the ONVIF Profile {m.letter} specification lists for a')
    out.append("    client, over one connection to one appliance.")
    out.append("")
    out.append("    It is not a conformance statement. This library is not certified, the ONVIF")
    out.append("    conformance test tool is not run against it, and an appliance advertising the")
    out.append("    required services may still reject any of these operations. Membership is")
    out.append("    curated by hand from the specification, one cited section per line, in")
    out.append(f"    {m.source}.")
    out.append("")
    out.append("    Not to be confused with an ONVIF *media* profile, which is a per-stream")
    out.append("    configuration on the appliance and is reached through the media service.")
    out.append('    """')
    out.append("")
    out.append("    def __init__(self, client: Client):")
    out.append("        self._client = client")
    for s in m.contingent:
        out.append("")
        out.append(f"    def has_{s}(self) -> bool:")
        out.append(f'        """Whether the appliance advertises the {s} service, which Profile')
        out.append(f'        {m.letter} treats as conditional."""')
        out.append(f'        _, ok = self._client.has_endpoint("{s}")')
        out.append("        return ok")
    for op in m.operations:
        req = f"{op.service}.{op.operation}"
        out.append("")
        out.append(f"    def {op.method}(self, ctx: Context, request: {req}) -> {req}Response:")
        out.append(f'        """Perform the ONVIF {op.service} operation {op.operation}.')
        out.append("")
        out.append(f"        Profile {m.letter} {op.section} {op.feature}, {REQUIREMENT_TEXT[op.require]}.")
        out.append('        """')
        out.append(f"        return {op.service}.call_{op.operation}(ctx, self._client, request)")
    out.append("")
    out.append("")
    mand = ", ".join(m.mandatory)
    out.append(f"def new_profile_{m.letter.lower()}(client: Client) -> tuple[Optional[{m.type}], bool]:")
    out.append(f'    """Build the client and report whether the appliance advertises the services')
    out.append(f'    that Profile {m.letter} requires unconditionally ({mand}).')
    out.append("")
    out.append("    It reports on the endpoints already learnt when the appliance was loaded, so it")
    out.append('    sends nothing and a true result means "worth trying", not "will succeed".')
    if m.contingent:
        cont = ", ".join(m.contingent)
        out.append("")
        out.append(f"    The remaining services are conditional in this Profile ({cont}), so their")
        out.append("    absence does not make the client unusable: their operations raise")
        out.append("    utils.ErrNoService, and the has_* predicates let a caller check first.")
    out.append('    """')
    for s in m.mandatory:
        out.append(f'    if not client.has_endpoint("{s}")[1]:')
        out.append("        return None, False")
    out.append(f"    return {m.type}(client), True")
    out.append("")
    return "\n".join(out)


def codegen_profile(pkg: str, manifest_dir: str) -> None:
    out_dir, root = _profile_output_dir(pkg, manifest_dir)
    paths = sorted(glob.glob(os.path.join(manifest_dir, "*.profile")))
    if not paths:
        raise CodegenError(f"{manifest_dir}: no *.profile manifest")
    known = load_service_operations(root)
    collisions = ambiguous_operations(known)
    manifests = [parse_profile_manifest(p, known, collisions) for p in paths]
    expected = set()
    for m in manifests:
        name = f"profile_{m.letter}{GENERATED_SUFFIX}"
        expected.add(name)
        rel = ProfileManifest(m.letter, m.type, os.path.relpath(m.source, out_dir),
                              m.mandatory, m.contingent, m.services, m.operations)
        _write(os.path.join(out_dir, name), render_profile(pkg, rel))
        Logger.info().str("profile", m.letter).int("operations", len(m.operations)) \
            .str("file", name).msg("Generated")
    found = sorted(os.path.basename(p) for p in glob.glob(os.path.join(out_dir, "profile_*" + GENERATED_SUFFIX)))
    orphans = [n for n in found if n not in expected]
    if orphans:
        raise CodegenError(f"{out_dir} holds {len(orphans)} generated Profile file(s) with no "
                           f"manifest, remove them: {' '.join(orphans)}")


USAGE = """usage: onvif-codegen sdk PACKAGE CALLS_FILE
       onvif-codegen profile PACKAGE MANIFEST_DIR
"""


def main(argv: Optional[list[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        if not args:
            raise ErrMissingSubcommand
        cmd, rest = args[0], args[1:]
        if cmd in ("-h", "--help", "help"):
            sys.stdout.write(USAGE)
            return 0
        if cmd not in ("sdk", "profile"):
            raise CodegenError(f'unknown command "{cmd}" for "onvif-codegen"')
        if len(rest) != 2:
            raise CodegenError(f"accepts 2 arg(s), received {len(rest)}")
        (codegen_sdk if cmd == "sdk" else codegen_profile)(rest[0], rest[1])
    except CodegenError as e:
        Logger.error().err(e).msg("Aborting")
        return 1
    Logger.info().msg("Exiting")
    return 0
