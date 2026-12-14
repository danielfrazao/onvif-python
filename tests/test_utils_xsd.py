# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Ports of utils/errorz_test.go, xsd/iso8601/iso8601_duration_test.go, xsd/built_in_test.go."""

import datetime as dt
from types import SimpleNamespace

import pytest

from onvif import goxml, utils, xsd
from onvif.goerrors import errorf, errors_is
from onvif.goxml import struct, xf
from onvif.xsd import iso8601


@pytest.mark.parametrize("sentinel", [utils.ErrHTTP, utils.ErrNotOnvif])
def test_sentinel_survives_wrapping(sentinel):
    wrapped = errorf("%w: 401 Unauthorized", sentinel)
    assert errors_is(wrapped, sentinel)
    assert errors_is(errorf("outer: %w", wrapped), sentinel)


def test_sentinels_are_distinct():
    assert not errors_is(utils.ErrHTTP, utils.ErrNotOnvif)


@pytest.mark.parametrize("args,want", [
    (("", "", "", "", "", "10"), "PT10S"),
    (("", "", "", "1", "", ""), "PT1H"),
    (("", "", "", "", "5", ""), "PT5M"),
    (("", "", "", "", "1", "30"), "PT1M30S"),
    (("1", "2", "3", "", "", ""), "P1Y2M3D"),
    (("1", "2", "3", "4", "5", "6"), "P1Y2M3DT4H5M6S"),
    (("", "", "2", "", "", "30"), "P2DT30S"),
    (("", "", "", "", "", ""), "PT0S"),
])
def test_iso8601_duration(args, want):
    assert iso8601.new_duration(*args).iso8601_duration() == want


@pytest.mark.parametrize("bad", ["12abc", "abc12", "-5", " 5", "1.5", "+5", "12\n"])
def test_new_duration_rejects_partial_matches_years(bad):
    with pytest.raises(ValueError):
        iso8601.new_duration(bad, "", "", "", "", "")


@pytest.mark.parametrize("bad", ["1.2.3", "1.", ".5", "x1", "1x"])
def test_new_duration_rejects_partial_matches_seconds(bad):
    with pytest.raises(ValueError):
        iso8601.new_duration("", "", "", "", "", bad)


def test_new_duration_accepts_well_formed():
    iso8601.new_duration("", "", "", "", "", "1.5")
    iso8601.new_duration("1", "2", "3", "4", "5", "6")


@pytest.mark.parametrize("i,name", list(enumerate(["years", "months", "days", "hours", "minutes", "seconds"])))
def test_new_duration_names_the_component_it_rejected(i, name):
    args = [""] * 6
    args[i] = "x"
    with pytest.raises(ValueError) as e:
        iso8601.new_duration(*args)
    assert name in str(e.value)


REFERENCE = dt.datetime(2026, 8, 31, 14, 5, 6, tzinfo=dt.timezone.utc)


def test_new_duration_reports_a_malformed_component():
    with pytest.raises(ValueError):
        xsd.new_duration("x", "0", "0", "0", "0", "0")
    assert xsd.new_duration("1", "2", "3", "4", "5", "6").startswith("P")


def test_constructors_reflect_their_argument():
    assert xsd.new_date_time(REFERENCE) == "2026-08-31T14:05:06Z"
    assert xsd.new_date(REFERENCE) == "2026-08-31"
    assert xsd.new_time(REFERENCE) == "14:05:06"


def test_numeric_and_language_constructors_accept_their_own_range():
    for ok in (0, 7):
        xsd.new_non_negative_integer(ok)
    with pytest.raises(ValueError):
        xsd.new_non_negative_integer(-1)
    xsd.new_positive_integer(7)
    for bad in (0, -1):
        with pytest.raises(ValueError):
            xsd.new_positive_integer(bad)


def test_gregorian_constructors_emit_numeric_fields():
    padded = dt.date(500, 3, 5)
    assert xsd.new_g_year_month(REFERENCE) == "2026-08"
    assert xsd.new_g_month_day(REFERENCE) == "--08-31"
    assert xsd.new_g_month(REFERENCE) == "--08"
    assert xsd.new_g_day(REFERENCE) == "---31"
    assert xsd.new_g_year(REFERENCE) == "2026"
    assert xsd.new_g_year_month(padded) == "0500-03"
    assert xsd.new_g_month_day(padded) == "--03-05"
    assert xsd.new_g_month(padded) == "--03"
    assert xsd.new_g_day(padded) == "---05"
    assert xsd.new_g_year(padded) == "0500"


def test_gregorian_constructors_pad_a_negative_year():
    # datetime stops at year 1; the constructors take anything with year/month/day.
    bce = SimpleNamespace(year=-44, month=3, day=15)
    assert xsd.new_g_year(bce) == "-0044"
    assert xsd.new_g_year_month(bce) == "-0044-03"


def test_string_types_constrain_only_their_own_lexical_space():
    for ok in ("a<b", "a>b", "?a=1&b=2", "plain", "two  spaces", " padded "):
        xsd.new_normalized_string(ok)
    for bad in ("a\rb", "a\nb", "a\tb"):
        with pytest.raises(ValueError):
            xsd.new_normalized_string(bad)
    for ok in ("a<b", "?a=1&b=2", "one two", "a b"):
        xsd.new_token(ok)
    for bad in (" a", "a ", "a  b", "a\tb", "a\nb"):
        with pytest.raises(ValueError):
            xsd.new_token(bad)


def test_new_language_accepts_the_recommendations_tags():
    for ok in ("en", "en-GB", "x-klingon", "eng", "und", "de-1996", "en-US-x-1", "i-navajo"):
        xsd.new_language(ok)
    for bad in ("123", "1en2", "", "-en", "en-", "abcdefghi", "en\n"):
        with pytest.raises(ValueError):
            xsd.new_language(bad)


@struct
class _Doc:
    __xml_name__ = "doc"
    Tokens: xsd.NMTOKENS = xf("tokens", factory=xsd.NMTOKENS)
    Refs: xsd.IDREFS = xf("refs", factory=xsd.IDREFS)
    Entities: xsd.ENTITIES = xf("entities", factory=xsd.ENTITIES)


def test_list_types_marshal_as_one_space_separated_element():
    b = goxml.marshal(_Doc(Tokens=xsd.NMTOKENS(["alpha", "beta"]), Refs=xsd.IDREFS(["r1", "r2"]),
                           Entities=xsd.ENTITIES(["e1"])))
    assert b == "<doc><tokens>alpha beta</tokens><refs>r1 r2</refs><entities>e1</entities></doc>"
    out = goxml.unmarshal(b, _Doc)
    assert list(out.Tokens) == ["alpha", "beta"]
    assert list(out.Entities) == ["e1"]
    empty = goxml.unmarshal("<doc><tokens></tokens></doc>", _Doc)
    assert len(empty.Tokens) == 0
