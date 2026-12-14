# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""The Envelope{Header; Body{<X>Response}} the generated wrappers unmarshal into."""

from onvif import goxml
from onvif.goxml import struct, xf


def envelope_of(cls):
    body = struct(type("Body", (), {"__annotations__": {cls.__name__: cls},
                                    cls.__name__: xf(factory=cls)}))
    return struct(type("Env", (), {"__annotations__": {"Body": body}, "Body": xf(factory=body)}))


def body_of(doc, cls):
    return getattr(goxml.unmarshal(doc, envelope_of(cls)).Body, cls.__name__)
