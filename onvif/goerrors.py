# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Go's error model, carried over to Python exceptions.

The Go library reports failures as wrapped error chains -- ``fmt.Errorf("%w: %w: %s", ...)``
-- and its callers test them with ``errors.Is``. The distinctions those tests draw are the
library's API (a rejected credential is not an unimplemented operation, see
:mod:`onvif.utils`), so they are kept: every error raised here is a :class:`GoError` that
remembers what it wraps, :func:`errorf` builds one the way ``fmt.Errorf`` does, and
:func:`errors_is` walks the chain the way ``errors.Is`` does.
"""

from __future__ import annotations

from typing import Any, Iterator, Optional, Type, TypeVar

__all__ = ["GoError", "ConstError", "errorf", "errors_is", "errors_as", "unwrap_all",
           "go_quote", "new"]


class GoError(Exception):
    """An error with a message and the errors it wraps (``%w``)."""

    def __init__(self, message: str, *wrapped: BaseException):
        super().__init__(message)
        self.message = message
        self.wrapped: tuple[BaseException, ...] = tuple(wrapped)

    def __str__(self) -> str:
        return self.message

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.message!r})"


class ConstError(GoError):
    """A sentinel, compared by identity -- the ``constError`` idiom of utils/errorz.go."""

    def __init__(self, message: str):
        super().__init__(message)

    def __eq__(self, other: object) -> bool:
        return self is other

    def __hash__(self) -> int:
        return id(self)


def new(message: str) -> GoError:
    """errors.New."""
    return GoError(message)


def go_quote(s: str) -> str:
    """strconv.Quote, as %q renders a string."""
    out = ['"']
    for ch in s:
        o = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\a":
            out.append("\\a")
        elif ch == "\b":
            out.append("\\b")
        elif ch == "\f":
            out.append("\\f")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\v":
            out.append("\\v")
        elif o < 0x20 or o == 0x7F:
            out.append("\\x%02x" % o)
        elif 0xD800 <= o <= 0xDFFF:
            out.append("\\ufffd")
        elif not ch.isprintable() and o > 0x7F:
            out.append("\\u%04x" % o if o <= 0xFFFF else "\\U%08x" % o)
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def errorf(fmt: str, *args: Any) -> GoError:
    """fmt.Errorf for the verbs this library uses: %w %s %v %d %q %%.

    Every %w argument is wrapped, as Go 1.20 does with several of them.
    """
    out: list[str] = []
    wrapped: list[BaseException] = []
    it = iter(args)
    i = 0
    n = len(fmt)
    while i < n:
        c = fmt[i]
        if c != "%" or i + 1 >= n:
            out.append(c)
            i += 1
            continue
        verb = fmt[i + 1]
        i += 2
        if verb == "%":
            out.append("%")
            continue
        arg = next(it)
        if verb == "w":
            if isinstance(arg, BaseException):
                wrapped.append(arg)
            out.append(str(arg))
        elif verb in ("s", "v"):
            out.append(str(arg))
        elif verb == "d":
            out.append(str(int(arg)))
        elif verb == "q":
            out.append(go_quote(str(arg)))
        else:
            out.append(f"%!{verb}({arg})")
    return GoError("".join(out), *wrapped)


def unwrap_all(err: BaseException) -> Iterator[BaseException]:
    """Every error in the chain, depth first, the error itself included."""
    seen: set[int] = set()
    stack: list[BaseException] = [err]
    while stack:
        e = stack.pop()
        if id(e) in seen:
            continue
        seen.add(id(e))
        yield e
        nxt: list[BaseException] = []
        nxt.extend(getattr(e, "wrapped", ()) or ())
        if e.__cause__ is not None:
            nxt.append(e.__cause__)
        stack.extend(reversed(nxt))


def errors_is(err: Optional[BaseException], target: Any) -> bool:
    """errors.Is. ``target`` is a sentinel instance, or an exception class."""
    if err is None:
        return False
    for e in unwrap_all(err):
        if e is target:
            return True
        if isinstance(target, type) and isinstance(e, target):
            return True
        is_ = getattr(e, "is_", None)
        if is_ is not None and is_(target):
            return True
    return False


E = TypeVar("E", bound=BaseException)


def errors_as(err: Optional[BaseException], cls: Type[E]) -> Optional[E]:
    """errors.As: the first error in the chain that is an instance of cls."""
    if err is None:
        return None
    for e in unwrap_all(err):
        if isinstance(e, cls):
            return e
    return None
