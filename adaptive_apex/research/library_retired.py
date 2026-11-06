"""The retired 244-strategy library, and the one thing of it that stays live.

THE GAP, NAMED BEFORE THE BUILD (R3)
====================================
R-CL575-1 (ledger addendum 1089; Hussain: *"mark this file as legend and retire
it"*) retires the archive workbook and the Section E specification file: no
session starts anything from them. CL-11's ruled clause stands beside it:
*"every earlier look counts toward the multiple-testing bar"*. The creation
loop read that count from the specification file at run time, and read an
unreadable file as NO LOOKS: `family_scope.prior_library_looks` returned an
empty table on `OSError`, and `loop_background.f04_prior_looks` caught the rest.
So moving the file would have lowered the bar in silence.

WHAT THIS MODULE IS
===================
1. The frozen record of the looks, `data/specifications/library_looks_frozen_2026-11-06.json`,
   written once by `scripts/freeze_library_looks.py` from the specification file
   and each strategy's own last post-test row. It holds EVERY strategy of every
   family, not only today's F04 list, so a family admitted later still finds
   what the library already compared.
2. `read_rows`, which refuses a record that is absent, unparsable, empty or
   whose rows do not hash to its own digest. Losing it raises `LibraryLooksLost`.
   It never reads as no looks.
3. `refuse`, what a retired entry point calls, naming the ruling.

WHAT IT DOES THAT NO CHECK REQUIRES: a look count now fails closed everywhere it
is read, and a later admission keeps its count.

DETERMINISM: no clock and no randomness; `root` is a parameter.
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Dict, List

RULING = "R-CL575-1 (ledger addendum 1089)"
FROZEN_LOOKS = os.path.join("data", "specifications",
                            "library_looks_frozen_2026-11-06.json")
SCHEMA = "library-looks-1"


class LibraryLooksLost(RuntimeError):
    """The frozen record cannot be trusted. It is never read as zero looks."""


class LibraryRetired(RuntimeError):
    """A retired entry point was asked to start work from the library."""


def retired_message(what: str) -> str:
    return (f"{what}: the 244-strategy library is retired by {RULING}, so no "
            "work starts from it. Its earlier looks stay counted in "
            f"{FROZEN_LOOKS}, read by family_scope.prior_library_looks.")


def refuse(what: str) -> None:
    """A retired runner's first act."""
    raise SystemExit(retired_message(what))


def rows_digest(rows: List[dict]) -> str:
    text = json.dumps(rows, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def read_record(root: str = ".") -> Dict:
    path = os.path.join(str(root), FROZEN_LOOKS)
    try:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError) as exc:
        raise LibraryLooksLost(
            f"{path}: {type(exc).__name__}. CL-11 counts every earlier look, so "
            "a lost record stops the F04 families; it never reads as no looks."
        ) from exc
    rows = doc.get("rows") if isinstance(doc, dict) else None
    if doc.get("schema") != SCHEMA if isinstance(doc, dict) else True:
        raise LibraryLooksLost(f"{path}: not a {SCHEMA} record")
    if not isinstance(rows, list) or not rows:
        raise LibraryLooksLost(f"{path}: the record holds no rows")
    if rows_digest(rows) != doc.get("rows_sha256"):
        raise LibraryLooksLost(f"{path}: the rows do not hash to the record's digest")
    return doc


def read_rows(root: str = ".") -> List[dict]:
    return read_record(root)["rows"]
