# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# Portions of this file derive from the goonvif project, now use-go/onvif,
# originally distributed under the MIT License, see LICENSE.MIT,
# Copyright (c) 2018 Yakovlev Dmitry, Zhorzh Palanjyan, Crazybber.
#
# SPDX-License-Identifier: MIT

"""XML Schema built-in datatypes (https://www.w3.org/TR/xmlschema-2/).

Every type is a :class:`typing.NewType` over the Python value that carries it, which keeps
the Go named-type distinctions (an ``AnyURI`` is not a ``String``) for type checkers and for
the codec in :mod:`onvif.goxml`, at no runtime cost. The constructors that validate live
beside them as functions -- ``new_token``, ``new_language`` and so on -- because a NewType
cannot carry methods.
"""

from __future__ import annotations

import base64
import binascii
import datetime as _dt
import re
from typing import Any, Iterable, NewType
from urllib.parse import urlunsplit

from .. import goxml
from . import iso8601

AnyType = NewType("AnyType", str)
AnySimpleType = NewType("AnySimpleType", str)

# -- Non-derived types ----------------------------------------------------------------

String = NewType("String", str)
Boolean = NewType("Boolean", bool)
# float32, as in Go: the codec spells it with float32 precision.
Float = NewType("Float", goxml.Float32)
Double = NewType("Double", goxml.Float64)
Decimal = NewType("Decimal", str)
Duration = NewType("Duration", AnySimpleType)
DateTime = NewType("DateTime", AnySimpleType)
Time = NewType("Time", AnySimpleType)
Date = NewType("Date", AnySimpleType)
GYearMonth = NewType("GYearMonth", AnySimpleType)
GYear = NewType("GYear", AnySimpleType)
GMonthDay = NewType("GMonthDay", AnySimpleType)
GDay = NewType("GDay", AnySimpleType)
GMonth = NewType("GMonth", AnySimpleType)
HexBinary = NewType("HexBinary", AnySimpleType)
Base64Binary = NewType("Base64Binary", AnySimpleType)
AnyURI = NewType("AnyURI", AnySimpleType)
QName = NewType("QName", AnySimpleType)

# -- Derived types --------------------------------------------------------------------

NormalizedString = NewType("NormalizedString", String)
Token = NewType("Token", NormalizedString)
Language = NewType("Language", Token)
NMTOKEN = NewType("NMTOKEN", Token)
Name = NewType("Name", Token)
NCName = NewType("NCName", Name)
ID = NewType("ID", NCName)
IDREF = NewType("IDREF", NCName)
ENTITY = NewType("ENTITY", NCName)

Integer = NewType("Integer", goxml.Int64)
NonPositiveInteger = NewType("NonPositiveInteger", goxml.Int64)
NegativeInteger = NewType("NegativeInteger", goxml.Int64)
Long = NewType("Long", goxml.Int64)
Int = NewType("Int", goxml.Int32)
Short = NewType("Short", goxml.Int16)
Byte = NewType("Byte", goxml.Int8)
NonNegativeInteger = NewType("NonNegativeInteger", goxml.Int64)
UnsignedLong = NewType("UnsignedLong", goxml.Uint64)
UnsignedInt = NewType("UnsignedInt", goxml.Uint32)
UnsignedShort = NewType("UnsignedShort", goxml.Uint16)
UnsignedByte = NewType("UnsignedByte", goxml.Uint8)
PositiveInteger = NewType("PositiveInteger", goxml.Int64)


def new_string(data: str) -> String:
    return String(data)


def new_bool(data: bool) -> Boolean:
    return Boolean(data)


def new_float(data: float) -> Float:
    return Float(data)


def new_double(data: float) -> Double:
    return Double(data)


def new_decimal(data: str) -> Decimal:
    return Decimal(data)


def new_duration(years: str, months: str, days: str, hours: str, minutes: str,
                 seconds: str) -> Duration:
    """Construct an xsd:duration, raising ValueError on a malformed component.

    Named new_duration, not new_date_time: it builds an xsd:duration.
    """
    return Duration(iso8601.new_duration(years, months, days, hours, minutes,
                                         seconds).iso8601_duration())


def _offset(t: _dt.datetime) -> str:
    off = t.utcoffset()
    if off is None or off == _dt.timedelta(0):
        return "Z"
    total = int(off.total_seconds())
    sign = "+" if total >= 0 else "-"
    total = abs(total)
    return f"{sign}{total // 3600:02d}:{(total % 3600) // 60:02d}"


def new_date_time(t: _dt.datetime) -> DateTime:
    """RFC 3339 without fractional seconds -- Go's "2006-01-02T15:04:05Z07:00" layout.

    A naive datetime is taken to be UTC.
    """
    return DateTime(f"{_padded_year(t.year)}-{t.month:02d}-{t.day:02d}T"
                    f"{t.hour:02d}:{t.minute:02d}:{t.second:02d}{_offset(t)}")


def new_time(t: _dt.datetime | _dt.time) -> Time:
    return Time(f"{t.hour:02d}:{t.minute:02d}:{t.second:02d}")


def new_date(t: _dt.date) -> Date:
    """xsd:date is CCYY-MM-DD, https://www.w3.org/TR/xmlschema-2/#date"""
    return Date(f"{_padded_year(t.year)}-{t.month:02d}-{t.day:02d}")


def _padded_year(y: int) -> str:
    """CCYY with no left truncation; the sign is handled apart from the padding."""
    if y < 0:
        return "-%04d" % -y
    return "%04d" % y


def new_g_year_month(t: _dt.date) -> GYearMonth:
    return GYearMonth(f"{_padded_year(t.year)}-{t.month:02d}")


def new_g_year(t: _dt.date) -> GYear:
    # TODO(jfsmig): the year numbering is not adjusted for BCE dates; see the Go source.
    return GYear(_padded_year(t.year))


def new_g_month_day(t: _dt.date) -> GMonthDay:
    return GMonthDay(f"--{t.month:02d}-{t.day:02d}")


def new_g_day(t: _dt.date) -> GDay:
    return GDay(f"---{t.day:02d}")


def new_g_month(t: _dt.date) -> GMonth:
    return GMonth(f"--{t.month:02d}")


def new_hex_binary(data: bytes) -> HexBinary:
    return HexBinary(binascii.hexlify(data).decode())


def new_base64_binary(data: bytes) -> Base64Binary:
    return Base64Binary(base64.b64encode(data).decode())


def new_any_uri(data: str | tuple) -> AnyURI:
    if isinstance(data, tuple):
        return AnyURI(urlunsplit(data))
    return AnyURI(data)


def new_qname(prefix: str, local: str) -> QName:
    # TODO(jfsmig): this validates nothing; XML Schema Part 2 section 3.2.18 gives the
    # lexical space as NCName (':' NCName)?.
    if not prefix:
        return QName(local)
    return QName(prefix + ":" + local)


def new_normalized_string(data: str) -> NormalizedString:
    """Reject only what the lexical space excludes: CR, LF and tab (section 3.3.1).

    '<', '>' and '&' are ordinary characters in the value space -- escaping them is the XML
    writer's job.
    """
    if any(c in data for c in "\r\n\t"):
        raise ValueError("String " + data + " contains a line break or a tab")
    return NormalizedString(data)


_LEADING_OR_TRAILING_SPACE = re.compile(r"^ | $")
_DOUBLED_SPACE = re.compile(r"  ")


def new_token(data: str) -> Token:
    """normalizedString plus: no leading, trailing or doubled #x20 (section 3.3.2)."""
    if any(c in data for c in "\r\n\t"):
        raise ValueError("String " + data + " contains a line break or a tab")
    if _LEADING_OR_TRAILING_SPACE.search(data) or _DOUBLED_SPACE.search(data):
        raise ValueError("String " + data + " has a leading, trailing or doubled space")
    return Token(data)


# The pattern XML Schema Part 2 section 3.3.3 gives for xs:language, anchored.
_LANGUAGE_TAG_SPELLED = r"^[a-zA-Z]{1,8}(-[a-zA-Z0-9]{1,8})*$"
_LANGUAGE_TAG = re.compile(r"^[a-zA-Z]{1,8}(-[a-zA-Z0-9]{1,8})*\Z")


def new_language(data: str) -> Language:
    if not _LANGUAGE_TAG.match(data):
        raise ValueError("String " + data + " does not match pattern " + _LANGUAGE_TAG_SPELLED)
    return Language(data)


def new_nmtoken(data: str) -> NMTOKEN:
    return NMTOKEN(data)


def new_name(data: str) -> Name:
    return Name(data)


def new_ncname(data: str) -> NCName:
    return NCName(data)


def new_id(data: str) -> ID:
    return ID(data)


def new_idref(data: str) -> IDREF:
    return IDREF(data)


def new_entity(data: str) -> ENTITY:
    return ENTITY(data)


class _TokenList(list):
    """NMTOKENS, IDREFS and ENTITIES are list datatypes: XML Schema Part 2 makes the
    lexical space of each a set of white-space separated tokens inside ONE element, so
    each marshals as one space-separated element and reads back with str.split()."""

    def __xml_marshal__(self, printer: Any, start: goxml.Name) -> None:
        printer.write_start(start, [])
        printer.write(goxml.escape_text(" ".join(str(i) for i in self)))
        printer.write_end(start)

    @classmethod
    def __xml_unmarshal__(cls, node: goxml.Node) -> "_TokenList":
        # split(), not split(" "): the lexical space says white space, and an empty element
        # must be an empty list rather than a list of one empty token.
        return cls(node.text().split())


class NMTOKENS(_TokenList):
    pass


class IDREFS(_TokenList):
    pass


class ENTITIES(_TokenList):
    pass


def new_nmtokens(data: Iterable[str]) -> NMTOKENS:
    return NMTOKENS(data)


def new_idrefs(data: Iterable[str]) -> IDREFS:
    return IDREFS(data)


def new_entities(data: Iterable[str]) -> ENTITIES:
    return ENTITIES(data)


def new_integer(data: int) -> Integer:
    return Integer(data)


def new_non_positive_integer(data: int) -> NonPositiveInteger:
    if data > 0:
        raise ValueError("Value must be less or equal to 0")
    return NonPositiveInteger(data)


def new_negative_integer(data: int) -> NegativeInteger:
    if data >= 0:
        raise ValueError("Value must be less than 0")
    return NegativeInteger(data)


def new_long(data: int) -> Long:
    return Long(data)


def new_int(data: int) -> Int:
    return Int(data)


def new_short(data: int) -> Short:
    return Short(data)


def new_byte(data: int) -> Byte:
    return Byte(data)


def new_non_negative_integer(data: int) -> NonNegativeInteger:
    # data < 0, not data > 0: the test used to be the complement of the rule.
    if data < 0:
        raise ValueError("Value must be more or equal to 0")
    return NonNegativeInteger(data)


def new_unsigned_long(data: int) -> UnsignedLong:
    return UnsignedLong(data)


def new_unsigned_int(data: int) -> UnsignedInt:
    return UnsignedInt(data)


def new_unsigned_short(data: int) -> UnsignedShort:
    return UnsignedShort(data)


def new_unsigned_byte(data: int) -> UnsignedByte:
    return UnsignedByte(data)


def new_positive_integer(data: int) -> PositiveInteger:
    # data <= 0, not data >= 0, which rejected every value including the positive ones.
    if data <= 0:
        raise ValueError("Value must be more than 0")
    return PositiveInteger(data)
