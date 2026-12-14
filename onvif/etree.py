# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""A minimal port of github.com/beevik/etree, the DOM the Go library builds envelopes with.

Only what this package uses is here, but what is here follows etree's rules exactly, since
they decide the bytes on the wire: names are kept as written (``Space`` is the *prefix*,
never a namespace URL), attributes keep their order, whitespace is kept, an element with no
child at all is written ``<tag/>``, and text is escaped with etree's "normal" mode
(``& < > ' "`` and nothing else).
"""

from __future__ import annotations

from typing import Iterator, Optional, Union
from xml.parsers import expat

__all__ = ["Document", "Element", "Attr", "CharData", "Comment", "ProcInst", "new_element",
           "ETreeError"]


class ETreeError(Exception):
    pass


def _space_decompose(s: str) -> tuple[str, str]:
    i = s.find(":")
    if i == -1:
        return "", s
    return s[:i], s[i + 1:]


def _in_char_range(c: int) -> bool:
    return (c in (0x09, 0x0A, 0x0D) or 0x20 <= c <= 0xD7FF or 0xE000 <= c <= 0xFFFD
            or 0x10000 <= c <= 0x10FFFF)


_ESC_NORMAL = {"&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&apos;", '"': "&quot;"}


def escape_string(s: str) -> str:
    """etree's escapeString in escapeNormal mode."""
    out = []
    for ch in s:
        e = _ESC_NORMAL.get(ch)
        if e is not None:
            out.append(e)
        elif not _in_char_range(ord(ch)):
            out.append("�")
        else:
            out.append(ch)
    return "".join(out)


class Attr:
    __slots__ = ("Space", "Key", "Value")

    def __init__(self, space: str, key: str, value: str):
        self.Space, self.Key, self.Value = space, key, value

    def full_key(self) -> str:
        return f"{self.Space}:{self.Key}" if self.Space else self.Key

    def write(self, out: list[str]) -> None:
        out.append(f'{self.full_key()}="{escape_string(self.Value)}"')


class Token:
    parent: Optional["Element"] = None

    def write(self, out: list[str]) -> None:  # pragma: no cover - abstract
        raise NotImplementedError

    def copy(self) -> "Token":  # pragma: no cover - abstract
        raise NotImplementedError


class CharData(Token):
    __slots__ = ("Data", "cdata", "parent")

    def __init__(self, data: str, cdata: bool = False):
        self.Data, self.cdata, self.parent = data, cdata, None

    def write(self, out: list[str]) -> None:
        if self.cdata:
            out.append("<![CDATA[" + self.Data.replace("]]>", "]]&gt;") + "]]>")
        else:
            out.append(escape_string(self.Data))

    def copy(self) -> "CharData":
        return CharData(self.Data, self.cdata)


class Comment(Token):
    __slots__ = ("Data", "parent")

    def __init__(self, data: str):
        self.Data, self.parent = data, None

    def write(self, out: list[str]) -> None:
        out.append("<!--" + self.Data.replace("--", "- -") + "-->")

    def copy(self) -> "Comment":
        return Comment(self.Data)


class ProcInst(Token):
    __slots__ = ("Target", "Inst", "parent")

    def __init__(self, target: str, inst: str):
        self.Target, self.Inst, self.parent = target, inst, None

    def write(self, out: list[str]) -> None:
        out.append("<?" + self.Target.replace("?>", "?&gt;"))
        if self.Inst:
            out.append(" " + self.Inst.replace("?>", "?&gt;"))
        out.append("?>")

    def copy(self) -> "ProcInst":
        return ProcInst(self.Target, self.Inst)


class Element(Token):
    """An element: ``Space`` is the prefix as written, ``Tag`` the local name."""

    def __init__(self, tag: str = ""):
        self.Space, self.Tag = _space_decompose(tag)
        self.Attr: list[Attr] = []
        self.Child: list[Token] = []
        self.parent: Optional[Element] = None

    # -- structure --------------------------------------------------------------------
    def full_tag(self) -> str:
        return f"{self.Space}:{self.Tag}" if self.Space else self.Tag

    def Parent(self) -> Optional["Element"]:
        return self.parent

    def add_child(self, t: Token) -> None:
        if t.parent is not None:
            t.parent.remove_child(t)
        t.parent = self
        self.Child.append(t)

    AddChild = add_child

    def remove_child(self, t: Token) -> None:
        for i, c in enumerate(self.Child):
            if c is t:
                del self.Child[i]
                t.parent = None
                return

    def create_element(self, tag: str) -> "Element":
        e = Element(tag)
        self.add_child(e)
        return e

    CreateElement = create_element

    def create_attr(self, key: str, value: str) -> Attr:
        space, skey = _space_decompose(key)
        for a in self.Attr:
            if a.Space == space and a.Key == skey:
                a.Value = value
                return a
        a = Attr(space, skey, value)
        self.Attr.append(a)
        return a

    CreateAttr = create_attr

    def select_attr_value(self, key: str, default: str = "") -> str:
        space, skey = _space_decompose(key)
        for a in self.Attr:
            if (space == "" or a.Space == space) and a.Key == skey:
                return a.Value
        return default

    def create_proc_inst(self, target: str, inst: str) -> ProcInst:
        p = ProcInst(target, inst)
        self.add_child(p)
        return p

    CreateProcInst = create_proc_inst

    def child_elements(self) -> list["Element"]:
        return [c for c in self.Child if isinstance(c, Element)]

    ChildElements = child_elements

    def select_element(self, tag: str) -> Optional["Element"]:
        space, stag = _space_decompose(tag)
        for c in self.Child:
            if isinstance(c, Element) and (space == "" or space == c.Space) and c.Tag == stag:
                return c
        return None

    SelectElement = select_element

    def select_elements(self, tag: str) -> list["Element"]:
        space, stag = _space_decompose(tag)
        return [c for c in self.Child if isinstance(c, Element)
                and (space == "" or space == c.Space) and c.Tag == stag]

    # -- text -------------------------------------------------------------------------
    def text(self) -> str:
        """The character data immediately following the opening tag."""
        parts = []
        for c in self.Child:
            if isinstance(c, CharData):
                parts.append(c.Data)
            else:
                break
        return "".join(parts)

    Text = text

    def set_text(self, text: str) -> None:
        i = 0
        while i < len(self.Child) and isinstance(self.Child[i], CharData):
            self.Child[i].parent = None
            i += 1
        del self.Child[:i]
        if text:
            cd = CharData(text)
            cd.parent = self
            self.Child.insert(0, cd)

    SetText = set_text

    # -- copy and write ---------------------------------------------------------------
    def copy(self) -> "Element":
        e = Element()
        e.Space, e.Tag = self.Space, self.Tag
        e.Attr = [Attr(a.Space, a.Key, a.Value) for a in self.Attr]
        for c in self.Child:
            cc = c.copy()
            cc.parent = e
            e.Child.append(cc)
        return e

    Copy = copy

    def write(self, out: list[str]) -> None:
        out.append("<" + self.full_tag())
        for a in self.Attr:
            out.append(" ")
            a.write(out)
        if self.Child:
            out.append(">")
            for c in self.Child:
                c.write(out)
            out.append("</" + self.full_tag() + ">")
        else:
            out.append("/>")

    def write_to_string(self) -> str:
        out: list[str] = []
        self.write(out)
        return "".join(out)

    # -- paths ------------------------------------------------------------------------
    def find_elements(self, path: str) -> list["Element"]:
        return _find(self, path)

    FindElements = find_elements

    def find_element(self, path: str) -> Optional["Element"]:
        found = _find(self, path)
        return found[0] if found else None

    FindElement = find_element

    def iter(self) -> Iterator["Element"]:
        for c in self.Child:
            if isinstance(c, Element):
                yield c
                yield from c.iter()


def new_element(tag: str) -> Element:
    return Element(tag)


def _find(start: Element, path: str) -> list[Element]:
    """The subset of etree paths used here: '.', '..', '*', 'tag', 'prefix:tag' and '//'."""
    if path.startswith("/"):
        root = start
        while root.parent is not None:
            root = root.parent
        current: list[Element] = [root]
        path = path[1:]
    else:
        current = [start]
    segments = path.split("/")
    descend = False
    for seg in segments:
        if seg == "":
            descend = True
            continue
        nxt: list[Element] = []
        for el in current:
            pool: list[Element]
            if seg == ".":
                pool = [el]
            elif seg == "..":
                pool = [el.parent] if el.parent is not None else []
            else:
                cands = list(el.iter()) if descend else el.child_elements()
                if seg == "*":
                    pool = cands
                else:
                    space, tag = _space_decompose(seg)
                    pool = [c for c in cands if c.Tag == tag and (space == "" or c.Space == space)]
            for p in pool:
                if not any(p is q for q in nxt):
                    nxt.append(p)
        current = nxt
        descend = False
    return current


class Document(Element):
    """An XML document: an element with no name whose children are the top-level tokens."""

    def __init__(self) -> None:
        super().__init__("")

    def root(self) -> Optional[Element]:
        for c in self.Child:
            if isinstance(c, Element):
                return c
        return None

    Root = root

    def set_root(self, e: Element) -> None:
        if e.parent is not None:
            e.parent.remove_child(e)
        for i, c in enumerate(self.Child):
            if isinstance(c, Element):
                c.parent = None
                e.parent = self
                self.Child[i] = e
                return
        self.add_child(e)

    SetRoot = set_root

    def copy(self) -> "Document":
        d = Document()
        for c in self.Child:
            cc = c.copy()
            cc.parent = d
            d.Child.append(cc)
        return d

    Copy = copy

    def write(self, out: list[str]) -> None:
        for c in self.Child:
            c.write(out)

    def write_to_string(self) -> str:
        out: list[str] = []
        self.write(out)
        return "".join(out)

    WriteToString = write_to_string

    def read_from_string(self, s: Union[str, bytes]) -> None:
        raw = s.encode("utf-8") if isinstance(s, str) else bytes(s)
        p = expat.ParserCreate()
        p.buffer_text = True
        p.ordered_attributes = True
        stack: list[Element] = [self]
        in_cdata = [False]

        def start(name: str, attrs: list[str]) -> None:
            e = Element(name)
            for k, v in zip(attrs[0::2], attrs[1::2]):
                sp, key = _space_decompose(k)
                e.Attr.append(Attr(sp, key, v))
            stack[-1].add_child(e)
            stack.append(e)

        def end(name: str) -> None:
            stack.pop()

        def chars(text: str) -> None:
            top = stack[-1]
            if top.Child and isinstance(top.Child[-1], CharData) and \
                    top.Child[-1].cdata == in_cdata[0]:
                top.Child[-1].Data += text
            else:
                cd = CharData(text, in_cdata[0])
                top.add_child(cd)

        def comment(data: str) -> None:
            stack[-1].add_child(Comment(data))

        def pi(target: str, data: str) -> None:
            stack[-1].add_child(ProcInst(target, data))

        def xmldecl(version: str, encoding: Optional[str], standalone: int) -> None:
            inst = f'version="{version}"'
            if encoding:
                inst += f' encoding="{encoding}"'
            if standalone != -1:
                inst += f' standalone="{"yes" if standalone else "no"}"'
            stack[-1].add_child(ProcInst("xml", inst))

        def start_cdata() -> None:
            in_cdata[0] = True

        def end_cdata() -> None:
            in_cdata[0] = False

        def refuse_entity(*_a: object) -> None:
            raise ETreeError("etree: entity declarations are not supported")

        p.StartElementHandler = start
        p.EndElementHandler = end
        p.CharacterDataHandler = chars
        p.CommentHandler = comment
        p.ProcessingInstructionHandler = pi
        p.XmlDeclHandler = xmldecl
        p.StartCdataSectionHandler = start_cdata
        p.EndCdataSectionHandler = end_cdata
        p.EntityDeclHandler = refuse_entity
        try:
            p.Parse(raw, True)
        except expat.ExpatError as e:
            raise ETreeError(f"XML syntax error: {e}") from None
        if self.root() is None:
            raise ETreeError("EOF")

    ReadFromString = read_from_string
    read_from_bytes = read_from_string
    ReadFromBytes = read_from_string
