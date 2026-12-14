# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""A port of the parts of Go's ``encoding/xml`` this library relies on.

The Go library this package was translated from describes every ONVIF message as a Go
struct whose field tags (``xml:"tptz:GetNode"``, ``xml:"token,attr"``, ...) drive
``encoding/xml``. The bytes that reach a camera are therefore defined by the exact rules of
that package -- element-name precedence, ``omitempty``, how a namespace in a tag becomes an
``xmlns`` attribute, how floats are spelled, how ``MarshalIndent`` lays out whitespace -- and
the replies are bound by its matching rules (local name, then namespace when the tag names
one; unknown elements skipped; repeated elements appended to a list).

So the Python port keeps the tags verbatim, on dataclass fields, and this module applies the
same rules to them. A struct is a ``@struct`` dataclass; a field carries its Go tag in its
metadata (see :func:`xf`); a Go named type is a :class:`typing.NewType`, which keeps the
distinction a type checker -- and :mod:`onvif.sdk.redact` -- needs at zero runtime cost.

Type mapping, Go to Python:

==================  ===========================================
``string``          ``str``
``bool``            ``bool``
``int``/``int64``   ``int`` (``Int32`` etc. below for the others)
``float64``         ``float`` (``Float32`` for ``float32``)
``[]byte``          ``bytes``
``[]T``             ``list[T]``
``*T``              ``Optional[T]``
``struct``          a ``@struct`` dataclass
embedded struct     a base class
``XMLName`` field   the class attribute ``__xml_name__``
==================  ===========================================
"""

from __future__ import annotations

import dataclasses
import functools
import math
import struct as _struct
import types
import typing
import unicodedata
from typing import Any, Callable, NewType, Optional
from xml.parsers import expat

__all__ = [
    "Name", "struct", "xf", "marshal", "marshal_indent", "unmarshal", "XMLError",
    "UnmarshalError", "Int8", "Int16", "Int32", "Int64", "Uint8", "Uint16", "Uint32",
    "Uint64", "Float32", "Float64", "escape_text", "format_float", "parse_document",
    "Node", "register_kind",
]


class XMLError(Exception):
    """A marshalling or parsing failure, the counterpart of the errors encoding/xml returns."""


class UnmarshalError(XMLError):
    """encoding/xml's UnmarshalError: the document is well formed but does not fit."""


# ---------------------------------------------------------------------------------------
# Kinds
# ---------------------------------------------------------------------------------------

K_STRING, K_BOOL, K_INT, K_UINT, K_FLOAT, K_BYTES, K_STRUCT, K_SLICE, K_PTR, K_NAME, \
    K_ANY, K_CUSTOM = range(12)

Int8 = NewType("Int8", int)
Int16 = NewType("Int16", int)
Int32 = NewType("Int32", int)
Int64 = NewType("Int64", int)
Uint8 = NewType("Uint8", int)
Uint16 = NewType("Uint16", int)
Uint32 = NewType("Uint32", int)
Uint64 = NewType("Uint64", int)
Float32 = NewType("Float32", float)
Float64 = NewType("Float64", float)

# Base kinds of the Python builtins, as Go spells them on amd64.
_KINDS: dict[Any, tuple[int, int]] = {
    str: (K_STRING, 0),
    bool: (K_BOOL, 0),
    int: (K_INT, 64),
    float: (K_FLOAT, 64),
    bytes: (K_BYTES, 0),
    Int8: (K_INT, 8), Int16: (K_INT, 16), Int32: (K_INT, 32), Int64: (K_INT, 64),
    Uint8: (K_UINT, 8), Uint16: (K_UINT, 16), Uint32: (K_UINT, 32), Uint64: (K_UINT, 64),
    Float32: (K_FLOAT, 32), Float64: (K_FLOAT, 64),
}


def register_kind(tp: Any, kind: int, bits: int = 0) -> None:
    """Declare the Go kind of a NewType that is not derived from one of the markers above."""
    _KINDS[tp] = (kind, bits)


@dataclasses.dataclass(frozen=True)
class Name:
    """encoding/xml's Name: a namespace URL and a local name."""

    Space: str = ""
    Local: str = ""


class TypeDesc:
    """What the codec needs to know about one Go type."""

    __slots__ = ("kind", "bits", "elem", "cls", "name", "py")

    def __init__(self, kind: int, py: Any, name: str = "", bits: int = 0,
                 elem: "TypeDesc | None" = None, cls: Any = None):
        self.kind, self.py, self.name, self.bits, self.elem, self.cls = \
            kind, py, name, bits, elem, cls

    def zero(self) -> Any:
        k = self.kind
        if k == K_STRING:
            return ""
        if k == K_BOOL:
            return False
        if k in (K_INT, K_UINT):
            return 0
        if k == K_FLOAT:
            return 0.0
        if k == K_BYTES:
            return b""
        if k in (K_STRUCT, K_CUSTOM):
            return self.cls()
        if k == K_SLICE:
            return []
        if k == K_NAME:
            return Name()
        return None


@functools.lru_cache(maxsize=None)
def describe(tp: Any) -> TypeDesc:
    """Resolve a Python annotation into its Go type description."""
    name = ""
    t = tp
    # NewType chains: the first NewType names the type, and the closest registered marker
    # decides the kind -- so `type X xsd.Float` is a float32, as it is in Go.
    while True:
        if t in _KINDS:
            kind, bits = _KINDS[t]
            return TypeDesc(kind, tp, name or getattr(t, "__name__", ""), bits)
        sup = getattr(t, "__supertype__", None)
        if sup is None:
            break
        if not name:
            name = t.__name__
        t = sup
    if t is Name:
        return TypeDesc(K_NAME, tp, "Name")
    if t is Any or t is object:
        return TypeDesc(K_ANY, tp, "")
    origin = typing.get_origin(t)
    if origin is list:
        (arg,) = typing.get_args(t) or (Any,)
        elem = describe(arg)
        if elem.kind == K_UINT and elem.bits == 8:
            return TypeDesc(K_BYTES, tp, name)
        return TypeDesc(K_SLICE, tp, name, elem=elem)
    if origin in (typing.Union, types.UnionType):
        args = [a for a in typing.get_args(t) if a is not type(None)]
        if len(args) == 1 and len(typing.get_args(t)) == 2:
            return TypeDesc(K_PTR, tp, name, elem=describe(args[0]))
        raise XMLError(f"xml: unsupported union type {tp!r}")
    if isinstance(t, type):
        if hasattr(t, "__xml_marshal__"):
            return TypeDesc(K_CUSTOM, tp, name or t.__name__, cls=t)
        if dataclasses.is_dataclass(t):
            return TypeDesc(K_STRUCT, tp, name or t.__name__, cls=t)
    raise XMLError(f"xml: unsupported type: {tp!r}")


# ---------------------------------------------------------------------------------------
# Struct declarations
# ---------------------------------------------------------------------------------------

_MISSING = dataclasses.MISSING


def xf(tag: str = "", default: Any = _MISSING, *, factory: Callable[[], Any] | None = None,
       json: str | None = None, repr: bool = True, doc: str | None = None) -> Any:
    """A dataclass field carrying a Go struct tag.

    ``tag`` is the content of the ``xml:"..."`` tag, verbatim; ``json`` the content of the
    ``json:"..."`` tag when there is one. A field whose json tag is ``-`` is also kept out
    of the dataclass ``repr``: it is the marker the Go code uses for a secret.
    """
    md: dict[str, Any] = {"xml": tag}
    if json is not None:
        md["json"] = json
        if json == "-":
            repr = False
    if doc:
        md["doc"] = doc
    if factory is not None:
        return dataclasses.field(default_factory=factory, metadata=md, repr=repr)
    if default is _MISSING:
        default = ""
    return dataclasses.field(default=default, metadata=md, repr=repr)


def struct(cls: Any = None, /, **kw: Any) -> Any:
    """Declare a Go struct: a keyword-only dataclass."""
    def wrap(c: Any) -> Any:
        return dataclasses.dataclass(kw_only=True, **kw)(c)
    return wrap if cls is None else wrap(cls)


F_ELEMENT, F_ATTR, F_CDATA, F_CHARDATA, F_INNERXML, F_COMMENT, F_ANY, F_OMITEMPTY = \
    1, 2, 4, 8, 16, 32, 64, 128
F_MODE = F_ELEMENT | F_ATTR | F_CDATA | F_CHARDATA | F_INNERXML | F_COMMENT | F_ANY


class FieldInfo:
    __slots__ = ("py", "name", "xmlns", "flags", "parents", "hint", "depth", "_desc")

    def __init__(self, py: str, hint: Any, depth: int):
        self.py, self.hint, self.depth = py, hint, depth
        self.name, self.xmlns, self.flags, self.parents = "", "", 0, []
        self._desc: TypeDesc | None = None

    @property
    def desc(self) -> TypeDesc:
        if self._desc is None:
            self._desc = describe(self.hint)
        return self._desc


class TypeInfo:
    __slots__ = ("xmlname", "fields")

    def __init__(self) -> None:
        self.xmlname: FieldInfo | None = None
        self.fields: list[FieldInfo] = []


def _parse_tag(py: str, hint: Any, depth: int, tag: str, cls_name: str,
               is_xmlname: bool = False) -> FieldInfo:
    """structFieldInfo."""
    f = FieldInfo(py, hint, depth)
    if " " in tag:
        f.xmlns, tag = tag.split(" ", 1)
    tokens = tag.split(",")
    if len(tokens) == 1:
        f.flags = F_ELEMENT
    else:
        tag = tokens[0]
        for flag in tokens[1:]:
            f.flags |= {"attr": F_ATTR, "cdata": F_CDATA, "chardata": F_CHARDATA,
                        "innerxml": F_INNERXML, "comment": F_COMMENT, "any": F_ANY,
                        "omitempty": F_OMITEMPTY}.get(flag, 0)
        valid = True
        mode = f.flags & F_MODE
        if mode == 0:
            f.flags |= F_ELEMENT
        elif mode in (F_ATTR, F_CDATA, F_CHARDATA, F_INNERXML, F_COMMENT, F_ANY,
                      F_ANY | F_ATTR):
            if is_xmlname or (tag != "" and mode != F_ATTR):
                valid = False
        else:
            valid = False
        if f.flags & F_MODE == F_ANY:
            f.flags |= F_ELEMENT
        if f.flags & F_OMITEMPTY and not f.flags & (F_ELEMENT | F_ATTR):
            valid = False
        if not valid:
            raise XMLError(f'xml: invalid tag in field {py} of type {cls_name}: "{tag}"')
    if f.xmlns and tag == "":
        raise XMLError(f"xml: namespace without name in field {py} of type {cls_name}")
    if is_xmlname:
        f.name = tag
        return f
    if tag == "":
        xn = _lookup_xmlname(hint)
        if xn is not None:
            f.xmlns, f.name = xn.xmlns, xn.name
        else:
            f.name = py
        return f
    parents = tag.split(">")
    if parents[0] == "":
        parents[0] = py
    if parents[-1] == "":
        raise XMLError(f"xml: trailing '>' in field {py} of type {cls_name}")
    f.name = parents[-1]
    if len(parents) > 1:
        if f.flags & F_ELEMENT == 0:
            raise XMLError(f"xml: {tag} chain not valid with {tokens[1:]} flag")
        f.parents = parents[:-1]
    return f


def _lookup_xmlname(hint: Any) -> FieldInfo | None:
    try:
        d = describe(hint)
    except XMLError:
        return None
    while d.kind == K_PTR:
        d = d.elem  # type: ignore[assignment]
    if d.kind != K_STRUCT:
        return None
    raw = d.cls.__dict__.get("__xml_name__")
    if raw is None:
        return None
    f = _parse_tag("XMLName", str, 0, raw, d.cls.__name__, is_xmlname=True)
    return f if f.name else None


def _field_depth(cls: Any, fname: str) -> int:
    """How deep the embedding that declared a field is: 0 for the class itself."""
    return len(_embedding_chain(cls, fname)) - 1


def _embedding_chain(cls: Any, fname: str) -> list[Any]:
    if fname in cls.__dict__.get("__annotations__", {}):
        return [cls]
    for base in cls.__bases__:
        if dataclasses.is_dataclass(base) and any(f.name == fname for f in dataclasses.fields(base)):
            return [cls] + _embedding_chain(base, fname)
    return [cls]


def _add_field(tinfo: TypeInfo, newf: FieldInfo, cls_name: str) -> None:
    """addFieldInfo: shallower fields hide deeper ones of the same XML name."""
    conflicts: list[int] = []
    for i, oldf in enumerate(tinfo.fields):
        if oldf.flags & F_MODE != newf.flags & F_MODE:
            continue
        if oldf.xmlns and newf.xmlns and oldf.xmlns != newf.xmlns:
            continue
        minl = min(len(newf.parents), len(oldf.parents))
        if any(oldf.parents[p] != newf.parents[p] for p in range(minl)):
            continue
        if len(oldf.parents) > len(newf.parents):
            if oldf.parents[len(newf.parents)] == newf.name:
                conflicts.append(i)
        elif len(oldf.parents) < len(newf.parents):
            if newf.parents[len(oldf.parents)] == oldf.name:
                conflicts.append(i)
        elif newf.name == oldf.name and newf.xmlns == oldf.xmlns:
            conflicts.append(i)
    if not conflicts:
        tinfo.fields.append(newf)
        return
    if any(tinfo.fields[i].depth < newf.depth for i in conflicts):
        return
    for i in conflicts:
        if tinfo.fields[i].depth == newf.depth:
            raise XMLError(f"{cls_name} field {tinfo.fields[i].py!r} with tag "
                           f"{tinfo.fields[i].name!r} conflicts with field {newf.py!r}")
    for i in reversed(conflicts):
        del tinfo.fields[i]
    tinfo.fields.append(newf)


def struct_fields(cls: Any) -> list[dataclasses.Field]:
    """The dataclass fields of cls in Go declaration order (see __xml_order__)."""
    fields = list(dataclasses.fields(cls))
    order = getattr(cls, "__xml_order__", None)
    if order:
        pos = {n: i for i, n in enumerate(order)}
        fields.sort(key=lambda f: pos.get(f.name, len(pos)))
    return fields


@functools.lru_cache(maxsize=None)
def type_info(cls: Any) -> TypeInfo:
    """getTypeInfo for a struct class."""
    tinfo = TypeInfo()
    hints = typing.get_type_hints(cls)
    raw = getattr(cls, "__xml_name__", None)
    if raw is not None:
        tinfo.xmlname = _parse_tag("XMLName", str, 0, raw, cls.__name__, is_xmlname=True)
    for f in struct_fields(cls):
        tag = f.metadata.get("xml", "")
        if tag == "-" or f.name.startswith("_"):
            continue
        fi = _parse_tag(f.name, hints[f.name], _field_depth(cls, f.name), tag, cls.__name__)
        _add_field(tinfo, fi, cls.__name__)
    return tinfo


# ---------------------------------------------------------------------------------------
# Number and text spelling
# ---------------------------------------------------------------------------------------

def _shortest_digits(f: float, bits: int) -> str:
    """repr-style shortest digits that round-trip at the given precision."""
    if bits == 64:
        return repr(f)
    target = _struct.unpack("f", _struct.pack("f", f))[0]
    for prec in range(1, 18):
        s = "%.*g" % (prec, target)
        if _struct.unpack("f", _struct.pack("f", float(s)))[0] == target:
            return s
    return repr(target)


def _decompose(f: float, bits: int) -> tuple[str, int]:
    """Digits (no leading/trailing zeros) and decimal-point position, like strconv."""
    s = _shortest_digits(abs(f), bits)
    mant, _, exp = s.lower().partition("e")
    e = int(exp) if exp else 0
    if "." in mant:
        ip, fp = mant.split(".")
    else:
        ip, fp = mant, ""
    digits = (ip + fp).lstrip("0")
    lead = len(ip + fp) - len((ip + fp).lstrip("0"))
    dp = len(ip) + e - lead
    digits = digits.rstrip("0")
    if not digits:
        return "0", 1
    return digits, dp


def format_float(f: float, fmt: str = "g", bits: int = 64) -> str:
    """strconv.FormatFloat(f, fmt, -1, bits) for fmt in 'g', 'e', 'f'."""
    if bits == 32:
        f = _struct.unpack("f", _struct.pack("f", f))[0]
    if math.isnan(f):
        return "NaN"
    if math.isinf(f):
        return "+Inf" if f > 0 else "-Inf"
    neg = math.copysign(1.0, f) < 0
    sign = "-" if neg else ""
    if f == 0:
        digits, dp = "0", 1
    else:
        digits, dp = _decompose(f, bits)
    nd = len(digits)

    def fmt_e(prec: int) -> str:
        out = digits[0]
        if prec > 0:
            out += "." + (digits[1:] + "0" * prec)[:prec]
        exp = dp - 1 if f != 0 else 0
        es = "-" if exp < 0 else "+"
        exp = abs(exp)
        return out + "e" + es + ("%02d" % exp)

    def fmt_f(prec: int) -> str:
        if dp > 0:
            ip = digits[:dp] + "0" * max(0, dp - nd)
        else:
            ip = "0"
        if prec > 0:
            frac = ""
            for i in range(prec):
                j = dp + i
                frac += digits[j] if 0 <= j < nd else "0"
            return ip + "." + frac
        return ip

    if fmt == "e":
        return sign + fmt_e(nd - 1)
    if fmt == "f":
        return sign + fmt_f(max(nd - dp, 0))
    # 'g' with the shortest precision: strconv uses %e when the exponent is below -4 or at
    # least 6 -- "if precision was the shortest possible, use precision 6 for this decision".
    eprec = 6
    exp = dp - 1
    if f != 0 and (exp < -4 or exp >= eprec):
        return sign + fmt_e(nd - 1)
    return sign + fmt_f(max(nd - dp, 0))


def _in_char_range(c: int) -> bool:
    return (c == 0x09 or c == 0x0A or c == 0x0D or 0x20 <= c <= 0xD7FF
            or 0xE000 <= c <= 0xFFFD or 0x10000 <= c <= 0x10FFFF)


_ESC = {'"': "&#34;", "'": "&#39;", "&": "&amp;", "<": "&lt;", ">": "&gt;",
        "\t": "&#x9;", "\n": "&#xA;", "\r": "&#xD;"}


def escape_text(s: str, escape_newline: bool = True) -> str:
    """encoding/xml's escapeText / EscapeString."""
    out = []
    for ch in s:
        e = _ESC.get(ch)
        if e is not None:
            if ch == "\n" and not escape_newline:
                out.append(ch)
            else:
                out.append(e)
        elif not _in_char_range(ord(ch)):
            out.append("�")
        else:
            out.append(ch)
    return "".join(out)


def _format_simple(d: TypeDesc, v: Any) -> str:
    k = d.kind
    if k == K_STRING:
        return v
    if k == K_BOOL:
        return "true" if v else "false"
    if k in (K_INT, K_UINT):
        return str(int(v))
    if k == K_FLOAT:
        return format_float(float(v), "g", d.bits)
    if k == K_BYTES:
        return bytes(v).decode("utf-8", "replace")
    raise XMLError(f"xml: unsupported type: {d.name or d.py!r}")


def _is_empty(d: TypeDesc, v: Any) -> bool:
    k = d.kind
    if k in (K_STRING, K_SLICE, K_BYTES):
        return v is None or len(v) == 0
    if k in (K_BOOL, K_INT, K_UINT, K_FLOAT):
        return not v
    if k in (K_PTR, K_ANY):
        return v is None
    return False


# ---------------------------------------------------------------------------------------
# Marshal
# ---------------------------------------------------------------------------------------

class Printer:
    """encoding/xml's printer, with the indentation state of an Encoder."""

    def __init__(self, prefix: str = "", indent: str = ""):
        self.out: list[str] = []
        self.prefix, self.indent = prefix, indent
        self.depth = 0
        self.indented_in = False
        self.put_newline = False
        self.tags: list[Name] = []
        self.attr_ns: dict[str, str] = {}
        self.attr_prefix: dict[str, str] = {}
        self.prefixes: list[str] = []
        self.seq = 0

    def write(self, s: str) -> None:
        self.out.append(s)

    def getvalue(self) -> str:
        return "".join(self.out)

    def write_indent(self, delta: int) -> None:
        if not self.prefix and not self.indent:
            return
        if delta < 0:
            self.depth -= 1
            if self.indented_in:
                self.indented_in = False
                return
            self.indented_in = False
        if self.put_newline:
            self.write("\n")
        else:
            self.put_newline = True
        if self.prefix:
            self.write(self.prefix)
        if self.indent:
            self.write(self.indent * self.depth)
        if delta > 0:
            self.depth += 1
            self.indented_in = True

    def create_attr_prefix(self, url: str) -> str:
        p = self.attr_prefix.get(url)
        if p:
            return p
        if url == "http://www.w3.org/XML/1998/namespace":
            return "xml"
        prefix = url.rstrip("/")
        i = prefix.rfind("/")
        if i >= 0:
            prefix = prefix[i + 1:]
        if prefix == "" or not _is_name(prefix) or ":" in prefix:
            prefix = "_"
        if len(prefix) >= 3 and prefix[:3].lower() == "xml":
            prefix = "_" + prefix
        if self.attr_ns.get(prefix):
            while True:
                self.seq += 1
                cand = f"{prefix}_{self.seq}"
                if not self.attr_ns.get(cand):
                    prefix = cand
                    break
        self.attr_prefix[url] = prefix
        self.attr_ns[prefix] = url
        self.write(f'xmlns:{prefix}="{escape_text(url)}" ')
        self.prefixes.append(prefix)
        return prefix

    def mark_prefix(self) -> None:
        self.prefixes.append("")

    def pop_prefix(self) -> None:
        while self.prefixes:
            p = self.prefixes.pop()
            if p == "":
                break
            url = self.attr_ns.pop(p, None)
            if url is not None:
                self.attr_prefix.pop(url, None)

    def write_start(self, name: Name, attrs: list[tuple[Name, str]]) -> None:
        if not name.Local:
            raise XMLError("xml: start tag with no name")
        self.tags.append(name)
        self.mark_prefix()
        self.write_indent(1)
        self.write("<" + name.Local)
        if name.Space:
            self.write(f' xmlns="{escape_text(name.Space)}"')
        for an, av in attrs:
            if not an.Local:
                continue
            self.write(" ")
            if an.Space:
                self.write(self.create_attr_prefix(an.Space))
                self.write(":")
            self.write(f'{an.Local}="{escape_text(av)}"')
        self.write(">")

    def write_end(self, name: Name) -> None:
        if not name.Local:
            raise XMLError("xml: end tag with no name")
        if not self.tags or not self.tags[-1].Local:
            raise XMLError(f"xml: end tag </{name.Local}> without start tag")
        top = self.tags[-1]
        if top != name:
            raise XMLError(f"xml: end tag </{name.Local}> does not match start tag <{top.Local}>")
        self.tags.pop()
        self.write_indent(-1)
        self.write(f"</{name.Local}>")
        self.pop_prefix()

    # marshalValue
    def marshal_value(self, val: Any, d: TypeDesc, finfo: FieldInfo | None,
                      start_template: Name | None = None) -> None:
        if finfo is not None and finfo.flags & F_OMITEMPTY and _is_empty(d, val):
            return
        while d.kind == K_PTR:
            if val is None:
                return
            d = d.elem  # type: ignore[assignment]
        if d.kind == K_ANY:
            if val is None:
                return
            d = describe(type(val))
        if d.kind == K_CUSTOM:
            start = _default_start(d, finfo, start_template)
            val.__xml_marshal__(self, start)
            return
        if d.kind == K_SLICE:
            for item in val or ():
                self.marshal_value(item, d.elem, finfo, start_template)  # type: ignore[arg-type]
            return

        tinfo = type_info(d.cls) if d.kind == K_STRUCT else None
        start = Name()
        if start_template is not None:
            start = start_template
        elif tinfo is not None and tinfo.xmlname is not None:
            xn = tinfo.xmlname
            if xn.name:
                start = Name(xn.xmlns, xn.name)
            else:
                dyn = getattr(val, "XMLName", None)
                if isinstance(dyn, Name) and dyn.Local:
                    start = dyn
        if not start.Local and finfo is not None:
            start = Name(finfo.xmlns, finfo.name)
        if not start.Local:
            nm = d.name
            if not nm:
                raise XMLError(f"xml: unsupported type: {d.py!r}")
            start = Name("", nm)

        attrs: list[tuple[Name, str]] = []
        if tinfo is not None:
            for fi in tinfo.fields:
                if not fi.flags & F_ATTR:
                    continue
                fv = getattr(val, fi.py)
                if fi.flags & F_OMITEMPTY and _is_empty(fi.desc, fv):
                    continue
                self._marshal_attr(attrs, Name(fi.xmlns, fi.name), fv, fi.desc)
            if (tinfo.xmlname is not None and not start.Space and not tinfo.xmlname.xmlns
                    and not tinfo.xmlname.name and self.tags and self.tags[-1].Space):
                attrs.append((Name("", "xmlns"), ""))

        self.write_start(start, attrs)
        if tinfo is not None:
            self.marshal_struct(tinfo, val)
        else:
            self.write(escape_text(_format_simple(d, val)))
        self.write_end(start)

    def _marshal_attr(self, attrs: list, name: Name, v: Any, d: TypeDesc) -> None:
        if d.kind in (K_PTR, K_ANY):
            if v is None:
                return
            d = d.elem if d.kind == K_PTR else describe(type(v))  # type: ignore[assignment]
        if d.kind == K_CUSTOM and hasattr(v, "__xml_marshal_attr__"):
            a = v.__xml_marshal_attr__(name)
            if a and a[0].Local:
                attrs.append(a)
            return
        if d.kind == K_SLICE:
            for item in v or ():
                self._marshal_attr(attrs, name, item, d.elem)  # type: ignore[arg-type]
            return
        attrs.append((name, _format_simple(d, v)))

    def marshal_struct(self, tinfo: TypeInfo, val: Any) -> None:
        stack: list[str] = []

        def trim(parents: list[str]) -> None:
            split = 0
            while split < len(parents) and split < len(stack) and parents[split] == stack[split]:
                split += 1
            for i in range(len(stack) - 1, split - 1, -1):
                self.write_end(Name("", stack[i]))
            del stack[split:]

        def push(parents: list[str]) -> None:
            for p in parents:
                self.write_start(Name("", p), [])
            stack.extend(parents)

        for fi in tinfo.fields:
            if fi.flags & F_ATTR:
                continue
            vf = getattr(val, fi.py)
            mode = fi.flags & F_MODE
            if mode in (F_CDATA, F_CHARDATA):
                trim(fi.parents)
                d = fi.desc
                while d.kind == K_PTR:
                    if vf is None:
                        break
                    d = d.elem  # type: ignore[assignment]
                if vf is None:
                    continue
                if d.kind in (K_STRING, K_BOOL, K_INT, K_UINT, K_FLOAT, K_BYTES):
                    text = _format_simple(d, vf)
                    if mode == F_CDATA:
                        self.write(_emit_cdata(text))
                    else:
                        self.write(escape_text(text))
                continue
            if mode == F_COMMENT:
                trim(fi.parents)
                if vf:
                    s = vf if isinstance(vf, str) else bytes(vf).decode()
                    if "--" in s:
                        raise XMLError('xml: comments must not contain "--"')
                    self.write_indent(0)
                    self.write("<!--" + s + (" " if s.endswith("-") else "") + "-->")
                continue
            if mode == F_INNERXML:
                if vf is not None:
                    self.write(vf if isinstance(vf, str) else bytes(vf).decode("utf-8", "replace"))
                continue
            if mode & F_ELEMENT:
                trim(fi.parents)
                if len(fi.parents) > len(stack):
                    if not (fi.desc.kind == K_PTR and vf is None):
                        push(fi.parents[len(stack):])
            self.marshal_value(vf, fi.desc, fi)
        trim([])


def _emit_cdata(s: str) -> str:
    if not s:
        return ""
    return "<![CDATA[" + s.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def _default_start(d: TypeDesc, finfo: FieldInfo | None, start_template: Name | None) -> Name:
    if start_template is not None:
        return start_template
    if finfo is not None and finfo.name:
        return Name(finfo.xmlns, finfo.name)
    return Name("", d.name)


def _is_name(s: str) -> bool:
    if not s:
        return False
    first = s[0]
    if not (first.isalpha() or first in "_:" or unicodedata.category(first) in ("Nl",)):
        return False
    for c in s[1:]:
        if not (c.isalnum() or c in "_:.-" or unicodedata.category(c) in ("Mn", "Mc", "Nl", "Lm")):
            return False
    return True


def _desc_of_value(v: Any) -> TypeDesc:
    return describe(type(v))


def marshal(v: Any, tp: Any = None) -> str:
    """xml.Marshal."""
    return marshal_indent(v, "", "", tp)


def marshal_indent(v: Any, prefix: str, indent: str, tp: Any = None) -> str:
    """xml.MarshalIndent. ``tp`` overrides the type taken from the value."""
    p = Printer(prefix, indent)
    p.marshal_value(v, describe(tp) if tp is not None else _desc_of_value(v), None)
    return p.getvalue()


# ---------------------------------------------------------------------------------------
# Parse
# ---------------------------------------------------------------------------------------

class Node:
    """One element of a parsed document.

    ``qname`` is the name as written (prefix included); ``space``/``local`` are the name
    after namespace translation, the way Go's Decoder reports them. ``children`` holds
    Nodes and strings (character data, CDATA included); comments and processing
    instructions are dropped, except that ``pis`` on the document root keeps the latter.
    """

    __slots__ = ("qname", "prefix", "local", "space", "attrs", "raw_attrs", "children",
                 "parent", "_raw", "_s", "_e")

    def __init__(self, qname: str, raw_attrs: list[tuple[str, str]], parent: "Node | None"):
        self.qname = qname
        self.prefix, _, local = qname.rpartition(":")
        self.local = local
        self.space = ""
        self.raw_attrs = raw_attrs
        self.attrs: list[tuple[Name, str]] = []
        self.children: list[Any] = []
        self.parent = parent
        self._raw = b""
        self._s = 0
        self._e = 0

    def inner_xml(self) -> str:
        return self._raw[self._s:self._e].decode("utf-8", "replace")

    def text(self) -> str:
        return "".join(c for c in self.children if isinstance(c, str))


def _translate(name: str, ns: dict[str, str], is_elem: bool) -> Name:
    prefix, sep, local = name.rpartition(":")
    if not sep:
        prefix = ""
        local = name
    if prefix == "xmlns":
        return Name("xmlns", local)
    if prefix == "" and not is_elem:
        return Name("", local)
    if prefix == "xml":
        return Name("http://www.w3.org/XML/1998/namespace", local)
    if prefix == "" and local == "xmlns":
        return Name("", local)
    if prefix in ns:
        return Name(ns[prefix], local)
    if prefix == "":
        return Name("", local)
    return Name(prefix, local)


def _end_of_start_tag(raw: bytes, i: int) -> int:
    quote = 0
    n = len(raw)
    while i < n:
        c = raw[i]
        if quote:
            if c == quote:
                quote = 0
        elif c in (0x22, 0x27):
            quote = c
        elif c == 0x3E:
            return i + 1
        i += 1
    return n


def parse_document(data: bytes | str) -> Node:
    """Parse a document and return its root element.

    Entity declarations are refused: encoding/xml never expands a custom entity, and this
    keeps a hostile reply from turning a few bytes into gigabytes.
    """
    raw = data.encode("utf-8") if isinstance(data, str) else bytes(data)
    p = expat.ParserCreate()
    p.buffer_text = True
    p.ordered_attributes = True
    root: list[Node] = []
    stack: list[Node] = []
    ns_stack: list[dict[str, str]] = [{}]

    def start(name: str, attrs: list[str]) -> None:
        parent = stack[-1] if stack else None
        pairs = list(zip(attrs[0::2], attrs[1::2]))
        node = Node(name, pairs, parent)
        ns = ns_stack[-1]
        for k, v in pairs:
            if k == "xmlns" or k.startswith("xmlns:"):
                if ns is ns_stack[-1]:
                    ns = dict(ns)
                ns["" if k == "xmlns" else k[6:]] = v
        ns_stack.append(ns)
        n = _translate(name, ns, True)
        node.space = n.Space
        node.local = n.Local
        node.attrs = [(_translate(k, ns, False), v) for k, v in pairs]
        node._raw = raw
        idx = p.CurrentByteIndex
        node._s = _end_of_start_tag(raw, idx)
        node._e = node._s
        if raw[node._s - 2:node._s] == b"/>":
            node._e = -1
        if parent is not None:
            parent.children.append(node)
        else:
            root.append(node)
        stack.append(node)

    def end(name: str) -> None:
        node = stack.pop()
        ns_stack.pop()
        if node._e == -1:
            node._e = node._s
        else:
            node._e = p.CurrentByteIndex
        node._raw = raw

    def chars(text: str) -> None:
        if stack:
            stack[-1].children.append(text)

    def refuse_entity(*_a: Any) -> None:
        raise XMLError("xml: entity declarations are not supported")

    p.StartElementHandler = start
    p.EndElementHandler = end
    p.CharacterDataHandler = chars
    p.EntityDeclHandler = refuse_entity
    try:
        p.Parse(raw, True)
    except expat.ExpatError as e:
        if root and not stack and "junk after document element" in str(e):
            return root[0]
        raise XMLError(f"XML syntax error: {e}") from None
    if not root:
        raise XMLError("EOF")
    return root[0]


# ---------------------------------------------------------------------------------------
# Unmarshal
# ---------------------------------------------------------------------------------------

def _parse_int(s: str, bits: int, unsigned: bool) -> int:
    t = s.strip()
    func = "ParseUint" if unsigned else "ParseInt"
    ok = bool(t) and "_" not in t
    body = t[1:] if t[:1] in ("+", "-") else t
    if unsigned and t[:1] in ("+", "-"):
        ok = False
    if not body.isdigit() or not body.isascii():
        ok = False
    if not ok:
        raise XMLError(f'strconv.{func}: parsing "{t}": invalid syntax')
    v = int(t)
    lo, hi = (0, (1 << bits) - 1) if unsigned else (-(1 << (bits - 1)), (1 << (bits - 1)) - 1)
    if not lo <= v <= hi:
        raise XMLError(f'strconv.{func}: parsing "{t}": value out of range')
    return v


def _parse_bool(s: str) -> bool:
    t = s.strip()
    if t in ("1", "t", "T", "TRUE", "true", "True"):
        return True
    if t in ("0", "f", "F", "FALSE", "false", "False"):
        return False
    raise XMLError(f'strconv.ParseBool: parsing "{t}": invalid syntax')


def _parse_float(s: str, bits: int) -> float:
    t = s.strip()
    low = t.lower().lstrip("+-")
    if "_" in t or not t:
        raise XMLError(f'strconv.ParseFloat: parsing "{t}": invalid syntax')
    try:
        if low.startswith("0x"):
            v = float.fromhex(t)
        else:
            v = float(t)
    except ValueError:
        raise XMLError(f'strconv.ParseFloat: parsing "{t}": invalid syntax') from None
    if bits == 32:
        try:
            v = _struct.unpack("f", _struct.pack("f", v))[0]
        except OverflowError:
            raise XMLError(f'strconv.ParseFloat: parsing "{t}": value out of range') from None
    return v


def _copy_value(d: TypeDesc, src: str) -> Any:
    """copyValue."""
    k = d.kind
    if k == K_STRING:
        return src
    if k in (K_INT, K_UINT):
        return 0 if src == "" else _parse_int(src, d.bits, k == K_UINT)
    if k == K_FLOAT:
        return 0.0 if src == "" else _parse_float(src, d.bits)
    if k == K_BOOL:
        return False if src == "" else _parse_bool(src)
    if k == K_BYTES:
        return src.encode("utf-8")
    raise XMLError(f"cannot unmarshal into {d.name or d.py!r}")


def _unmarshal_attr(d: TypeDesc, cur: Any, value: str) -> Any:
    if d.kind == K_PTR:
        return _unmarshal_attr(d.elem, cur if cur is not None else d.elem.zero(), value)  # type: ignore[union-attr]
    if d.kind == K_CUSTOM and hasattr(d.cls, "__xml_unmarshal_attr__"):
        return d.cls.__xml_unmarshal_attr__(value)
    if d.kind == K_SLICE:
        lst = cur if cur is not None else []
        lst.append(_unmarshal_attr(d.elem, d.elem.zero(), value))  # type: ignore[union-attr]
        return lst
    if d.kind == K_NAME:
        return cur
    return _copy_value(d, value)


def unmarshal_node(node: Node, d: TypeDesc, cur: Any, depth: int = 0) -> Any:
    """Decoder.unmarshal: bind one element into a value of type d and return it."""
    if depth >= 10000:
        raise XMLError("exceeded max depth")
    if d.kind == K_PTR:
        inner = cur if cur is not None else d.elem.zero()  # type: ignore[union-attr]
        return unmarshal_node(node, d.elem, inner, depth)  # type: ignore[arg-type]
    if d.kind == K_CUSTOM:
        return d.cls.__xml_unmarshal__(node)
    if d.kind == K_ANY:
        return cur
    if d.kind == K_SLICE:
        lst = cur if cur is not None else []
        lst.append(unmarshal_node(node, d.elem, d.elem.zero(), depth + 1))  # type: ignore[union-attr]
        return lst
    if d.kind == K_NAME:
        return Name(node.space, node.local)
    if d.kind != K_STRUCT:
        return _copy_value(d, "".join(c for c in node.children if isinstance(c, str)))

    obj = cur if cur is not None else d.cls()
    tinfo = type_info(d.cls)
    if tinfo.xmlname is not None:
        xn = tinfo.xmlname
        if xn.name and xn.name != node.local:
            raise UnmarshalError(f"expected element type <{xn.name}> but have <{node.local}>")
        if xn.xmlns and xn.xmlns != node.space:
            have = node.space or "no name space"
            raise UnmarshalError(
                f"expected element <{xn.name}> in name space {xn.xmlns} but have {have}")
        if isinstance(getattr(obj, "XMLName", None), Name):
            object.__setattr__(obj, "XMLName", Name(node.space, node.local))

    for an, av in node.attrs:
        handled = False
        any_attr: FieldInfo | None = None
        for fi in tinfo.fields:
            mode = fi.flags & F_MODE
            if mode == F_ATTR:
                if an.Local == fi.name and (not fi.xmlns or fi.xmlns == an.Space):
                    setattr(obj, fi.py, _unmarshal_attr(fi.desc, getattr(obj, fi.py), av))
                    handled = True
            elif mode == F_ANY | F_ATTR and any_attr is None:
                any_attr = fi
        if not handled and any_attr is not None:
            setattr(obj, any_attr.py, _unmarshal_attr(any_attr.desc, getattr(obj, any_attr.py), av))

    save_data = save_xml = save_any = None
    for fi in tinfo.fields:
        mode = fi.flags & F_MODE
        if mode in (F_CDATA, F_CHARDATA) and save_data is None:
            save_data = fi
        elif mode in (F_ANY, F_ANY | F_ELEMENT) and save_any is None:
            save_any = fi
        elif mode == F_INNERXML and save_xml is None:
            save_xml = fi

    data: list[str] = []
    for child in node.children:
        if isinstance(child, str):
            if save_data is not None:
                data.append(child)
            continue
        consumed = _unmarshal_path(tinfo, obj, [], child, depth)
        if not consumed and save_any is not None:
            setattr(obj, save_any.py, unmarshal_node(child, save_any.desc,
                                                     getattr(obj, save_any.py), depth + 1))

    if save_data is not None:
        sd = save_data.desc
        while sd.kind == K_PTR:
            sd = sd.elem  # type: ignore[assignment]
        setattr(obj, save_data.py, _copy_value(sd, "".join(data)))
    if save_xml is not None:
        inner = node.inner_xml()
        setattr(obj, save_xml.py, inner.encode() if save_xml.desc.kind == K_BYTES else inner)
    return obj


def _unmarshal_path(tinfo: TypeInfo, obj: Any, parents: list[str], node: Node,
                    depth: int) -> bool:
    recurse = False
    for fi in tinfo.fields:
        if (not fi.flags & F_ELEMENT or len(fi.parents) < len(parents)
                or (fi.xmlns and fi.xmlns != node.space)):
            continue
        if any(parents[j] != fi.parents[j] for j in range(len(parents))):
            continue
        if len(fi.parents) == len(parents) and fi.name == node.local:
            setattr(obj, fi.py, unmarshal_node(node, fi.desc, getattr(obj, fi.py), depth + 1))
            return True
        if len(fi.parents) > len(parents) and fi.parents[len(parents)] == node.local:
            recurse = True
            parents = fi.parents[:len(parents) + 1]
            break
    if not recurse:
        return False
    for child in node.children:
        if isinstance(child, Node):
            _unmarshal_path(tinfo, obj, parents, child, depth)
    return True


def unmarshal(data: bytes | str, target: Any) -> Any:
    """xml.Unmarshal. ``target`` is a struct class (a fresh value is built) or an instance
    (bound in place, as Go does with a pointer). Returns the value."""
    root = parse_document(data)
    if isinstance(target, type):
        return unmarshal_node(root, describe(target), None)
    return unmarshal_node(root, describe(type(target)), target)
