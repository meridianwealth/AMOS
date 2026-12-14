"""Which bar sizes the hunt steps for a class, and which it refuses with their evidence (F131 / CL-1179).

THE GAP, NAMED (R3). `config/hunt_config.yaml` listed five bar sizes per class, none longer than a
day. The creation loop read `hunt_ivs.get(c, ["1d"])` and nothing else. The longer sizes were left
out by a list, not by any evidence (CL-1179: *"excluded by a config list rather than by any
evidence"*), and nothing said that they had ever been considered. A size the data layer does not
serve (`market_data.INTERVALS`) was not refused here either. It failed later, cell by cell, as a
vendor block.

WHAT THIS DOES. `class_intervals` returns the bar sizes a class hunts, and refuses three kinds of
size BY NAME:
  * a size the config EXCLUDES (`excluded_intervals`), carrying the exclusion's basis;
  * a size `get_bars` does not serve;
  * an exclusion entry that has no `basis` or no `evidence`. The `evidence` must be a research note
    path, and the exclusion itself is then refused as malformed, because an exclusion without its
    evidence is the defect CL-1179 names.
The loop logs every refusal and steps the rest. A refused size is never silently dropped and never
silently substituted.

R-CL1179-1 (PROVISIONAL, research/R-CL1179-weekly-monthly-arms.md, READY): the recommendation O1'
adds no weekly or monthly arm. The config records 1w and 1mo as excluded, with that note as
their evidence.
"""
from __future__ import annotations

from typing import Dict, List, Mapping, Tuple

EXCLUDED_KEY = "excluded_intervals"


def exclusions(hunt: Mapping) -> Tuple[Dict[str, dict], List[str]]:
    """({interval: entry}, [why each malformed entry is refused]) from the hunt config."""
    raw = hunt.get(EXCLUDED_KEY) or {}
    good: Dict[str, dict] = {}
    bad: List[str] = []
    if not isinstance(raw, Mapping):
        return {}, [f"{EXCLUDED_KEY} is not a mapping ({type(raw).__name__})"]
    for iv, entry in raw.items():
        e = entry if isinstance(entry, Mapping) else {}
        basis = str(e.get("basis") or "").strip()
        evidence = str(e.get("evidence") or "").strip()
        if not basis or not evidence.startswith("research/"):
            bad.append(f"exclusion of {iv} carries no basis and research/ evidence "
                       f"(basis={basis!r}, evidence={evidence!r}); an exclusion without its "
                       "evidence is CL-1179's defect")
            continue
        good[str(iv)] = dict(e)
    return good, bad


def class_intervals(hunt: Mapping, klass: str) -> Tuple[List[str], List[str]]:
    """(bar sizes `klass` hunts, [refusals by name]). A class the config does not list hunts 1d,
    as the loop always did."""
    from adaptive_apex.data_vendors.market_data import INTERVALS
    excl, bad = exclusions(hunt)
    listed = list((hunt.get("intervals") or {}).get(klass, ["1d"]))
    kept: List[str] = []
    refused: List[str] = list(bad)
    for iv in listed:
        if iv in excl:
            refused.append(f"{klass}@{iv} refused: excluded ({excl[iv]['basis']}; "
                           f"evidence {excl[iv]['evidence']})")
        elif iv not in INTERVALS:
            refused.append(f"{klass}@{iv} refused: get_bars serves {list(INTERVALS)}, not {iv}")
        elif iv not in kept:
            kept.append(iv)
    return kept, refused
