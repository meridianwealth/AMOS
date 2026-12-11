"""What C-O9's life-remaining term can measure today, and what it cannot
(F321 / CL-1433, PROVISIONAL R-CL1433-1).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Contract clause C-O9 (P-R23, ruled):
*"multiply the index by the fraction of edge life left after the measured
pipeline latency for the family"*. The index ran it on a bare 1.0 prior whose
basis said only "unenforced". Two things are needed, latency L and edge life
H, and research/R-CL1433-1-life-and-diversification-four-steps.md sections 1-2
found:

* L, creation half: measurable. Spawn (the KC4 pool's REGISTERED row) to
  passed (the tester registry's ``verified_on``) was 0-10 days for all 49
  admitted strategies on 2026-12-11. The fabric half (first look to hand-off)
  is NOT: hand-off rows are dated by bar dates (CL-1415).
* H: unmeasurable. No A source gives an edge half-life in days for a daily
  single-asset rule (every decay figure is cross-market, over years, from
  publication), and our repeat screens read overlapping development spans, so
  their 96% persistence measures the overlap, not the edge.

So this module does NOT produce the factor. It measures L per patch and says,
in the words the index basis carries, that H is unmeasured. ``life_remaining``
stays None and the index keeps its prior; a factor built on an a-priori H would
move every patch on no measurement (R4 clause (c), read in reverse).

~~The spawn date is the pool row's ``date``, which for some strategies is a bar
date (CL-1415); a spawn after ``verified_on`` is excluded and counted, never
read as a negative latency.~~ *(Dated note, 2026-12-11, same day, relayed from
A12's F335 / CL-1415 build 043a5ff3: the spawn day is now read ONLY through
``research.trial_registry.registered_day``, the one reader of "when was this
registered", which never falls back to ``date`` (a bar date in continuous
mode). Measured on the live pool the same evening: 0 of 133,226 REGISTERED rows
carry ``registered_on`` yet, so every strategy is excluded and counted and the
basis says the latency is unmeasured, until rows written after 043a5ff3 carry
it. The 0-10 days the note's section 1 reported stood on the bar-date field.
A spawn after ``verified_on`` is still excluded and counted.)*

DETERMINISM: pure functions of the rows supplied; no clock, no randomness.
"""
from __future__ import annotations

from datetime import date
from typing import Callable, Iterable, Mapping, Optional, Tuple

#: Said wherever the factor stays on its prior (section 2.1 of the note).
H_UNMEASURED = ("edge half-life UNMEASURED: no source gives one in days for "
                "a daily single-asset rule and no store can yet (repeat screens "
                "overlap); fabric-half latency waits on CL-1415")


def creation_latency(pool_rows: Iterable[Mapping],
                     registry_rows: Iterable[Mapping],
                     patch_of: Callable[[str], Optional[str]]
                     ) -> Mapping[str, Tuple[Optional[float], int, int]]:
    """Per patch: (median spawn->passed days, strategies measured, excluded).

    spawn = the earliest ``trial_registry.registered_day`` of a strategy id's
    REGISTERED pool rows (never the row's ``date``: CL-1415);
    passed = the registry row's ``verified_on``; the patch is
    ``patch_of(registry instrument)``. A strategy with no spawn row, no patch
    or a spawn after its pass is excluded and counted."""
    from adaptive_apex.research.trial_registry import registered_day
    spawn: dict = {}
    for r in pool_rows:
        sid = r.get("strategy_id")
        d = registered_day(r) if r.get("event") == "REGISTERED" else None
        if sid and d:
            if sid not in spawn or d < spawn[sid]:
                spawn[sid] = d
    days: dict = {}
    excluded: dict = {}
    for r in registry_rows:
        sid, v = r.get("strategy_id"), str(r.get("verified_on") or "")[:10]
        if not sid or not v:
            continue
        patch = patch_of(str(r.get("instrument") or ""))
        if patch is None:
            continue
        s = spawn.get(sid)
        try:
            lag = (date.fromisoformat(v) - date.fromisoformat(s)).days if s else None
        except ValueError:
            lag = None
        if lag is None or lag < 0:
            excluded[patch] = excluded.get(patch, 0) + 1
            continue
        days.setdefault(patch, []).append(lag)
    out = {}
    for p in sorted(set(days) | set(excluded)):
        v = sorted(days.get(p, []))
        med = None
        if v:
            k = len(v)
            med = float(v[k // 2]) if k % 2 else (v[k // 2 - 1] + v[k // 2]) / 2.0
        out[p] = (med, len(v), excluded.get(p, 0))
    return out


def life_basis(patch_id: str,
               latency: Mapping[str, Tuple[Optional[float], int, int]]) -> str:
    """The C-O9 text the index basis carries for one patch."""
    med, n, ex = latency.get(patch_id, (None, 0, 0))
    if n:
        lat = (f"creation-half latency measured: median {med:g} day(s) spawn "
               f"-> passed over {n} admitted strateg{'y' if n == 1 else 'ies'}"
               + (f" ({ex} excluded)" if ex else ""))
    else:
        lat = ("creation-half latency: no admitted strategy on this patch"
               + (f" ({ex} excluded)" if ex else ""))
    return f"{lat}; {H_UNMEASURED}"
