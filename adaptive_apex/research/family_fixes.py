"""WHEN WAS THIS FAMILY LAST FIXED? Read at run time, with no git.

F199 / CL-59, R1 (RULED by Hussain, "yes", ledger note 7b8a7f23, carried in addendum 1316):
*"ADMISSIBLE means only bars after the family's last fix, one clock"*. The last fix is the
latest of:
  * the family's last GRID fix, derived from git by `tools/family_fixes.py` into the committed
    register `config/family_fixes.json`. The loops run from a release export with no `.git`
    (CL-244), and `tests/test_f199_family_fixes.py` holds the register current;
  * the `effective` date of the convention version in force for the family
    (`config/family_conventions.yaml`, read by `family_convention.read_versions`);
  * the map version's fix (`shape_family_map.MAP_VERSION`, same register).

ONE CLOCK, AND ITS GRAIN. A window bar is UNSEEN only when its MARKET DATE is AFTER the fix's UTC
date. A bar dated the fix day is SEEN. That is conservative by up to one day, and it is stated,
never tuned. Intraday bars are compared on their date part.

WHAT IT CANNOT SEE (R1's limit (i), note Part 4 step 3): a design decision a session took before
any commit. The recorded fix is then too LATE, so bars are counted SEEN that were seen: this
errs toward fewer admissible bars, never more.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional, Sequence, Tuple

REGISTER_REL = "config/family_fixes.json"


@dataclass(frozen=True)
class LastFix:
    family: str
    fixed_on: str              # UTC date, YYYY-MM-DD
    basis: str                 # which part fixed it last: grid | convention | map_version
    parts: Tuple[Tuple[str, Optional[str]], ...]


def load(repo) -> dict:
    """The register as committed. A missing or unreadable register reads as EMPTY, and every
    family then has no fix on record. A replay states that; it never invents a date."""
    p = Path(repo) / REGISTER_REL
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def last_fix(family: str, *, register: Mapping, conventions: Optional[Mapping] = None,
             uses_map: bool = False) -> Optional[LastFix]:
    """The family's last fix, or None when the register does not carry the family (the replay
    then says FIX_UNKNOWN; it never treats the family as unfixed).

    `uses_map`: count the map version's fix too. True for a spawned strategy, whose family
    reached it through the shape map. False for a family cell judged directly."""
    fam = (register.get("families") or {}).get(family)
    if not fam or not fam.get("fixed_on"):
        return None
    parts = [("grid", str(fam["fixed_on"])[:10])]
    entries = (conventions or {}).get(family) or []
    if entries:
        parts.append(("convention", str(entries[-1].get("effective"))[:10]))
    if uses_map:
        mv = register.get("map_version") or {}
        parts.append(("map_version", (str(mv["fixed_on"])[:10] if mv.get("fixed_on") else None)))
    dated = [(d, k) for k, d in parts if d]
    d, k = max(dated)
    return LastFix(family, d, k, tuple(parts))


def split_seen(dates: Sequence[str], fixed_on: str) -> Tuple[int, int, Optional[str]]:
    """(seen, unseen, first unseen date) of window bar dates against the fix date."""
    seen = sum(1 for d in dates if str(d)[:10] <= fixed_on)
    first = next((d for d in dates if str(d)[:10] > fixed_on), None)
    return seen, len(dates) - seen, first
