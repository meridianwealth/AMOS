"""The long-leg share of a patch's effects (F321 / CL-1402, PROVISIONAL R-CL1402-1).

**THE GAP, NAMED BEFORE THE BUILD (R3).** The attention index multiplies by a
long-leg share (P-R22) and nothing produced one: every patch entered at a 1.0
neutral prior, so an effect resting on the short leg alone scored in full,
against the RULED contract clause C-O8 (Hussain 2026-12-10, Q10: *"an effect
that rests on the short leg alone scores EXACTLY ZERO; a mixed effect credits
only the long leg. This is a hard Sharia rule with no number."*). Upstream, the
calibrated screen's result line kept only the on-off contrast, so the leg it had
computed was lost from every new screen record.

THE DECOMPOSITION (chosen a priori, research/R-CL1402-1-long-leg-four-steps.md
sections 1-3). A screen compares the mean log return on bars HELD (``on``)
against bars FLAT (``off``). A long/flat holder earns ``on`` over flat and never
earns ``-off``, which only a short collects:

    on - off = (on - 0) + (0 - off)        long leg + short leg, against FLAT

so the long-leg share is 0 when ``on <= 0`` (short-leg-only: C-O8's exact
zero), 1 when ``off >= 0`` (no short side), else ``on / (on - off)``. The cross-sectional
practice (a leg against the average: Israel-Moskowitz 2013; Blitz-Baltussen-van
Vliet 2020, grade A) transplanted to one asset's own mean gives ``1 - f`` (the
fraction of bars flat) whatever the returns, which is why flat, not the mean,
is the benchmark. The asset's drift on held bars is credited to the long leg on
purpose: the question is what a long-only holder can EXTRACT (P-R22), not alpha,
which is the judge's (MOP 2012 Eq. 7 names the drift piece).

A patch's share is POOLED: ``leg_share(mean on, mean off)`` over its present
screens that carry both legs, with coverage (measured / present) in the basis.
Pooling averages the noise out before the clip; a mean of per-screen shares
carries each clipped share's upward bias (research note sections 5-7: credited to
short-only patches ~1.4% pooled against ~6% averaged). DISCLOSED with the
PROVISIONAL: a short-only effect whose long leg sits within sampling noise of
zero is credited a small share, not exactly zero; exact zero holds wherever the
pooled long leg is <= 0. No measured screen -> None: the
index's neutral prior stays and its basis says C-O8 is unenforced for that
patch. An unmeasured screen is never read as 0 or as 1 (R4 clause (c)).

P-R35 (no performance number in a PRESENCE record) is untouched: this reads the
KC4 pool's trial lines, which carried the on-off figure already, and writes no
presence record.

DETERMINISM: pure functions of the rows supplied; no clock, no randomness.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Mapping, Optional, Tuple

#: The coin-era line (`loop_background` before the calibrated screen).
_COIN = re.compile(r"^edge present: on (-?[\d.]+) vs off (-?[\d.]+) bps/day")
#: The calibrated line's legs clause (`screen_core.ScreenOutcome.result_summary`).
_LEGS = re.compile(r"legs: on (-?[\d.]+) vs off (-?[\d.]+) bps/day")
_CAL_PRESENT = "edge present at level"


class LongLegMisuse(Exception):
    pass


def leg_share(on: float, off: float) -> float:
    """The long leg's share of one screen's contrast, against flat. Any unit,
    the same for both legs (the pool records bps/day)."""
    if on <= 0:
        return 0.0
    if off >= 0:
        return 1.0  # nothing on the short side: the whole contrast is long
    return on / (on - off)  # on > 0 > off, so this lies in (0, 1)


def pooled_share(legs: Iterable[Tuple[float, float]]) -> float:
    """One patch's share from its screens' (on, off) legs, POOLED: the
    share of the mean legs, not the mean of the shares."""
    legs = list(legs)
    if not legs:
        raise LongLegMisuse("pooled_share of no legs: UNMEASURED is None, "
                            "never a number")
    on = sum(a for a, _ in legs) / len(legs)
    off = sum(b for _, b in legs) / len(legs)
    return leg_share(on, off)


def screen_legs(summary: str) -> Tuple[bool, Optional[Tuple[float, float]]]:
    """(present, legs or None) from one screen trial's result line."""
    s = summary or ""
    m = _COIN.match(s)
    if m:
        return True, (float(m.group(1)), float(m.group(2)))
    if _CAL_PRESENT not in s:
        return False, None
    m = _LEGS.search(s)
    return True, ((float(m.group(1)), float(m.group(2))) if m else None)


@dataclass(frozen=True)
class PatchLongLeg:
    patch_id: str
    #: None = no present screen carries its legs: UNMEASURED, never 0 or 1.
    share: Optional[float]
    measured: int
    present: int
    #: measured screens whose own on-leg is <= 0 (reported; the share is pooled)
    short_only: int
    basis: str


def _instrument(row: Mapping) -> Optional[str]:
    ibs = row.get("instrument_bar_size")
    return str(ibs).split()[0] if ibs else None


def patch_long_leg(pool_rows: Iterable[Mapping],
                   patch_of: Callable[[str], Optional[str]]
                   ) -> Mapping[str, PatchLongLeg]:
    """Fold the KC4 pool's RESOLVED screen trials into each patch's long-leg
    share. `patch_of(instrument)` -> patch or None (left out). The newest
    RESOLVED row of a trial id wins, as the pool is append-only."""
    last: dict = {}
    for r in pool_rows:
        if r.get("event") != "RESOLVED":
            continue
        tid = str(r.get("trial_id") or "")
        if not tid.startswith("SCREEN-"):
            continue
        last[tid] = r
    acc: dict = {}
    for tid in sorted(last):
        r = last[tid]
        present, legs = screen_legs(r.get("result_summary") or "")
        if not present:
            continue
        inst = _instrument(r)
        patch = patch_of(inst) if inst else None
        if patch is None:
            continue
        legs_seen, n_present, n_short = acc.get(patch, ([], 0, 0))
        n_present += 1
        if legs is not None:
            legs_seen.append(legs)
            n_short += 1 if legs[0] <= 0 else 0
        acc[patch] = (legs_seen, n_present, n_short)
    out = {}
    for patch, (legs_seen, n_present, n_short) in sorted(acc.items()):
        if legs_seen:
            share = pooled_share(legs_seen)
            basis = (f"long_leg_share {share:.3f} measured: pooled legs of "
                     f"{len(legs_seen)} of {n_present} present screens "
                     f"({n_short} with on <= 0); against flat, C-O8 exact zero "
                     "where the pooled long leg <= 0, PROVISIONAL R-CL1402-1")
        else:
            share = None
            basis = (f"long_leg_share UNMEASURED: 0 of {n_present} present "
                     "screens carry both legs")
        out[patch] = PatchLongLeg(patch, share, len(legs_seen), n_present,
                                  n_short, basis)
    return out


def read_pool(path) -> list:
    """The pool's rows, tolerant of a hard stop's NUL residue (F98)."""
    from adaptive_apex.governance import jsonl_rows as _jr
    p = Path(path)
    if not p.exists():
        return []
    return _jr.rows(p, strict=False)
