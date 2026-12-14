# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from ..goerrors import ConstError

# ErrMalformedFile reports a credentials file that could not be turned into entries:
# invalid JSON, an empty file, an empty camera identifier, or an entry with no user. It is
# wrapped with the file name and never with any of the file's content -- see _json_fault.
ErrMalformedFile = ConstError("malformed credentials file")

# ErrDuplicateEntry reports one camera claimed twice in the same directory. An error rather
# than a first-wins rule, because the effective password must not depend on file names.
ErrDuplicateEntry = ConstError("duplicate camera identifier")
