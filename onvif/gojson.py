# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Go's ``encoding/json`` encoder, for the outputs of the CLI.

``onvif-cli dump`` encodes the sdk structs wholesale and ``subscribe`` prints designed
records, so their shape is Go's: fields in declaration order under their Go names (or their
``json`` tag), a field tagged ``json:"-"`` -- a secret -- never written, map keys sorted, a
nil slice written ``null``, floats spelled by strconv with the precision of their type, and
``<``, ``>``, ``&`` escaped as Go's HTML-safe default does.

The encoder is directed by the type annotations, not by the runtime values, because the
precision of a float (``xsd.Float`` is a float32) is a property of the declared type.
"""

from __future__ import annotations

import base64
import dataclasses
import functools
import math
import typing
from typing import Any, Optional

from . import goxml

__all__ = ["marshal", "marshal_indent", "encode_line", "UnsupportedValueError"]


class UnsupportedValueError(goxml.XMLError):
    pass


def _quote(s: str) -> str:
    out = ['"']
    for ch in s:
        o = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\b":
            out.append("\\b")
        elif ch == "\f":
            out.append("\\f")
        elif o < 0x20 or ch in "<>&":
            out.append("\\u%04x" % o)
        elif o in (0x2028, 0x2029):
            out.append("\\u%04x" % o)
        elif 0xD800 <= o <= 0xDFFF:
            out.append("\\ufffd")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _float(f: float, bits: int) -> str:
    if math.isnan(f) or math.isinf(f):
        raise UnsupportedValueError(f"json: unsupported value: {goxml.format_float(f, 'g', bits)}")
    a = abs(f)
    fmt = "f"
    if a != 0:
        if bits == 32:
            a32 = abs(float(goxml.format_float(a, "g", 32)))
            if a32 < 1e-6 or a32 >= 1e21:
                fmt = "e"
        elif a < 1e-6 or a >= 1e21:
            fmt = "e"
    s = goxml.format_float(f, fmt, bits)
    if fmt == "e":
        n = len(s)
        if n >= 4 and s[n - 4] == "e" and s[n - 3] == "-" and s[n - 2] == "0":
            s = s[: n - 2] + s[n - 1]
    return s


class _Desc:
    __slots__ = ("kind", "bits", "elem", "key", "cls")

    def __init__(self, kind: str, bits: int = 0, elem: Any = None, key: Any = None, cls: Any = None):
        self.kind, self.bits, self.elem, self.key, self.cls = kind, bits, elem, key, cls


@functools.lru_cache(maxsize=None)
def _describe(tp: Any) -> _Desc:
    origin = typing.get_origin(tp)
    if origin is dict:
        k, v = typing.get_args(tp)
        return _Desc("map", elem=v, key=k)
    if origin is list:
        (a,) = typing.get_args(tp)
        return _Desc("slice", elem=a)
    if origin in (typing.Union, getattr(__import__("types"), "UnionType", None)):
        args = [a for a in typing.get_args(tp) if a is not type(None)]
        if len(args) == 1:
            return _Desc("ptr", elem=args[0])
        return _Desc("any")
    if tp is Any or tp is object:
        return _Desc("any")
    try:
        d = goxml.describe(tp)
    except goxml.XMLError:
        if dataclasses.is_dataclass(tp):
            return _Desc("struct", cls=tp)
        return _Desc("any")
    k = d.kind
    if k == goxml.K_STRING:
        return _Desc("string")
    if k == goxml.K_BOOL:
        return _Desc("bool")
    if k in (goxml.K_INT, goxml.K_UINT):
        return _Desc("int")
    if k == goxml.K_FLOAT:
        return _Desc("float", d.bits)
    if k == goxml.K_BYTES:
        return _Desc("bytes")
    if k in (goxml.K_STRUCT,):
        return _Desc("struct", cls=d.cls)
    if k == goxml.K_SLICE:
        return _Desc("slice", elem=d.elem.py)  # type: ignore[union-attr]
    if k == goxml.K_PTR:
        return _Desc("ptr", elem=d.elem.py)  # type: ignore[union-attr]
    if k == goxml.K_CUSTOM:
        return _Desc("slice", elem=str)
    return _Desc("any")


@functools.lru_cache(maxsize=None)
def _struct_plan(cls: Any) -> list[tuple[str, str, Any, bool, bool]]:
    """(python name, json name, annotation, omitempty, as string) for each encoded field."""
    hints = typing.get_type_hints(cls)
    plan = []
    for f in goxml.struct_fields(cls):
        if f.name.startswith("_") or not f.name[:1].isupper():
            continue
        tag = f.metadata.get("json")
        name, omit, as_string = f.name, False, False
        if tag is not None:
            if tag == "-":
                continue
            parts = tag.split(",")
            if parts[0]:
                name = parts[0]
            omit = "omitempty" in parts[1:]
            as_string = "string" in parts[1:]
        plan.append((f.name, name, hints[f.name], omit, as_string))
    return plan


def _is_empty(d: _Desc, v: Any) -> bool:
    if v is None:
        return True
    if d.kind in ("string", "slice", "map", "bytes"):
        return len(v) == 0
    if d.kind in ("bool", "int", "float"):
        return not v
    return False


def _encode(v: Any, tp: Any, out: list[str]) -> None:
    d = _describe(tp) if tp is not None else _Desc("any")
    if d.kind == "any":
        if v is None:
            out.append("null")
            return
        if dataclasses.is_dataclass(v):
            _encode(v, type(v), out)
            return
        if isinstance(v, bool):
            out.append("true" if v else "false")
        elif isinstance(v, int):
            out.append(str(v))
        elif isinstance(v, float):
            out.append(_float(v, 64))
        elif isinstance(v, str):
            out.append(_quote(v))
        elif isinstance(v, (bytes, bytearray)):
            out.append(_quote(base64.b64encode(bytes(v)).decode()))
        elif isinstance(v, dict):
            _encode_map(v, None, out)
        elif isinstance(v, (list, tuple)):
            _encode_list(list(v), None, out)
        else:
            # A struct whose fields are all unexported, which is what every other value is
            # to encoding/json.
            out.append("{}")
        return
    k = d.kind
    if k == "ptr":
        if v is None:
            out.append("null")
        else:
            _encode(v, d.elem, out)
    elif v is None:
        out.append("null")
    elif k == "string":
        out.append(_quote(str(v)))
    elif k == "bool":
        out.append("true" if v else "false")
    elif k == "int":
        out.append(str(int(v)))
    elif k == "float":
        out.append(_float(float(v), d.bits))
    elif k == "bytes":
        out.append(_quote(base64.b64encode(bytes(v)).decode()))
    elif k == "slice":
        _encode_list(list(v), d.elem, out)
    elif k == "map":
        _encode_map(v, d.elem, out)
    elif k == "struct":
        out.append("{")
        first = True
        for py, name, ann, omit, _s in _struct_plan(type(v) if dataclasses.is_dataclass(v) else d.cls):
            fv = getattr(v, py)
            if omit and _is_empty(_describe(ann), fv):
                continue
            if not first:
                out.append(",")
            first = False
            out.append(_quote(name) + ":")
            _encode(fv, ann, out)
        out.append("}")


def _encode_list(v: list, elem: Any, out: list[str]) -> None:
    # A nil slice is null in Go. Python has no nil list, and an empty list here has always
    # been a nil slice on the Go side (nothing was appended), so it is written null too.
    if not v:
        out.append("null")
        return
    out.append("[")
    for i, item in enumerate(v):
        if i:
            out.append(",")
        _encode(item, elem, out)
    out.append("]")


def _encode_map(v: dict, elem: Any, out: list[str]) -> None:
    out.append("{")
    for i, key in enumerate(sorted(v, key=lambda k: str(k).encode("utf-8"))):
        if i:
            out.append(",")
        out.append(_quote(str(key)) + ":")
        _encode(v[key], elem, out)
    out.append("}")


def _indent(src: str, prefix: str, indent: str) -> str:
    """json.Indent."""
    out: list[str] = []
    depth = 0
    need_indent = False
    in_string = escaped = False
    for ch in src:
        if in_string:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch in " \t\r\n":
            continue
        if need_indent and ch not in "]}":
            need_indent = False
            depth += 1
            out.append("\n" + prefix + indent * depth)
        if need_indent:
            # an empty object or array stays compact
            need_indent = False
            out.append(ch)
            continue
        if ch == '"':
            in_string = True
            out.append(ch)
        elif ch in "{[":
            out.append(ch)
            need_indent = True
        elif ch == ",":
            out.append(",\n" + prefix + indent * depth)
        elif ch == ":":
            out.append(": ")
        elif ch in "}]":
            depth -= 1
            out.append("\n" + prefix + indent * depth + ch)
        else:
            out.append(ch)
    return "".join(out)


def marshal(v: Any, tp: Any = None) -> str:
    """json.Marshal; ``tp`` is the declared type when the value alone does not say it."""
    out: list[str] = []
    _encode(v, tp if tp is not None else (type(v) if dataclasses.is_dataclass(v) else None), out)
    return "".join(out)


def marshal_indent(v: Any, prefix: str = "", indent: str = "  ", tp: Any = None) -> str:
    return _indent(marshal(v, tp), prefix, indent)


def encode_line(v: Any, indent: Optional[str] = None, tp: Any = None) -> str:
    """json.Encoder.Encode: the document and a newline, indented when asked."""
    s = marshal(v, tp)
    if indent is not None:
        s = _indent(s, "", indent)
    return s + "\n"
