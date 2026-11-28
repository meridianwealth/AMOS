"""Whole-family fade — running scores grouped by family, so a convention
can be re-validated when the FAMILY fades rather than one strategy
(creation loop spec v21, `family_conventions.forward_feedback`: "running
scores grouped by family; whole-family fade -> re-validate convention").
Build-order item 14 S1, addendum 308.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The audit (addendum 302) found
no module that groups running scores by family; the forward-feedback
router carries the ROUTE for a family-convention re-validation and nothing
produces the SIGNAL that would fire it. What the estate does in its
absence: a family whose every member is fading at once reads as N separate
strategy problems, and the convention they share is never questioned.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE: it separates a WHOLE-family
fade (most members falling together — the convention is suspect) from a
member fade (one strategy falling while its siblings hold — the strategy
is suspect), because the two route differently and conflating them would
re-validate conventions on one bad strategy. It also refuses to read a
declared absence (13A's `{"not_applicable": ...}`) or a pre-13A 0.0 as a
score: both are EXCLUDED and COUNTED, never treated as a fall to zero.

R1 — BASES. The fade test per member is "latest score below the member's
own earlier score by more than `fall_pp`" — chosen a priori as a
DIRECTION with a stated margin, not a calibrated threshold: the threshold
for "whole-family" (`family_fraction`) and the margin are both UNRULED
and every report says so. Nothing here gates; it reports the fraction
and the margin so a ruling can set them on measured data. The same
family attribution the tester registry carries (`family` per strategy)
is the grouping key; running scores are the tester's period rows.

DETERMINISM: pure functions over the rows given; no clock (period_end
orders them); no randomness.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

#: A priori, UNRULED — stated on every report.
DEFAULT_FALL_PP = 0.10          #: a member "fell" if latest < earlier - 0.10
DEFAULT_FAMILY_FRACTION = 0.75  #: "whole family" = at least 3/4 of scored members fell
MIN_SCORED_MEMBERS = 2          #: a family of one cannot fade as a family


@dataclass(frozen=True)
class MemberTrend:
    strategy_id: str
    earlier: Optional[float]
    latest: Optional[float]
    fell: Optional[bool]        #: None = unscored (absence or ambiguous zero)
    excluded_reason: str = ""


@dataclass(frozen=True)
class FamilyFade:
    family: str
    members: Tuple[MemberTrend, ...]
    scored: int
    fell: int
    fraction_fell: Optional[float]
    whole_family_fade: Optional[bool]   #: None = too few scored members
    excluded_absent: int
    excluded_ambiguous_zero: int
    basis: str
    #: L12 (2026-10-07): members whose latest period is an engine fault.
    excluded_engine_fault: int = 0


def _score(v) -> Tuple[Optional[float], str]:
    """A period row's running_score -> (value, exclusion reason)."""
    if isinstance(v, Mapping):
        return None, "declared absence (13A)"
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None, "not a number"
    if v == 0.0:
        return None, "ambiguous zero (pre-13A silent zero; addendum 304)"
    return float(v), ""


def member_trends(period_rows: Sequence[Mapping], *, window: int = 5
                  ) -> Dict[str, MemberTrend]:
    """Per strategy: the mean of its earliest `window` scored periods vs
    the mean of its latest `window`. Fewer than 2*window scored periods ->
    unscored (a trend needs two ends).

    `L12 CR-FORWARD-EXPOSURE` (2026-10-07, fault CL-08 / CL-63). A PERIOD
    is a distinct `period_end`, not a row: T1 writes a period row every
    cycle (~46 a data day), so "the earliest 5 and the latest 5" over raw
    rows compared a few hours with a few hours, and 2*window was met in
    about five hours. The live store carried 15 `running_score_fell`
    flags into `forward_intake` that way. Rows are reduced to the last per
    (strategy, period_end) first — `g3_resolution.step`'s own reduction.
    And a period whose recorded exposure is an ENGINE FAULT (STALE,
    BLOCKED, STUCK) is not evidence about the strategy: it is dropped from
    the trend, and a member whose LATEST period is a fault is excluded
    with the status named, so a halted engine cannot read as a fade."""
    from adaptive_apex.testing.forward_exposure import (
        FAULTS, exposure_of, one_per_period)
    by: Dict[str, List[Tuple[str, float]]] = {}
    excl: Dict[str, str] = {}
    latest_fault: Dict[str, Tuple[str, Optional[str]]] = {}
    for r in one_per_period(period_rows):
        sid = r["strategy_id"]
        status = exposure_of(r)
        pe = str(r.get("period_end", ""))
        if sid not in latest_fault or pe >= latest_fault[sid][0]:
            latest_fault[sid] = (pe, status if status in FAULTS else None)
        if status in FAULTS:
            continue
        val, why = _score(r.get("running_score"))
        if val is None:
            excl.setdefault(sid, why)
            continue
        by.setdefault(sid, []).append((str(r.get("period_end", "")), val))
    out: Dict[str, MemberTrend] = {}
    for sid in set(by) | set(excl) | set(latest_fault):
        rows = sorted(by.get(sid, []))
        fault = latest_fault.get(sid, ("", None))[1]
        if fault is not None:
            out[sid] = MemberTrend(sid, None, None, None,
                                   f"engine fault now ({fault}): not evidence "
                                   "about the strategy, no trend is read")
            continue
        if len(rows) < 2 * window:
            out[sid] = MemberTrend(sid, None, None, None,
                                   excl.get(sid) or
                                   f"{len(rows)} scored periods < {2 * window}")
            continue
        early = sum(v for _, v in rows[:window]) / window
        late = sum(v for _, v in rows[-window:]) / window
        out[sid] = MemberTrend(sid, early, late, late < early - DEFAULT_FALL_PP)
    return out


def whole_family_fade(period_rows: Sequence[Mapping],
                      family_of: Mapping[str, str], *,
                      fall_pp: float = DEFAULT_FALL_PP,
                      family_fraction: float = DEFAULT_FAMILY_FRACTION,
                      window: int = 5) -> Dict[str, FamilyFade]:
    """Group the tester's period rows by family and ask, per family,
    whether MOST scored members fell together. Report only."""
    trends = member_trends(period_rows, window=window)
    # re-apply the caller's margin (member_trends used the default)
    fams: Dict[str, List[MemberTrend]] = {}
    for sid, t in trends.items():
        fam = family_of.get(sid)
        if fam is None:
            continue
        if t.earlier is not None and t.latest is not None:
            t = MemberTrend(sid, t.earlier, t.latest,
                            t.latest < t.earlier - fall_pp)
        fams.setdefault(fam, []).append(t)
    out: Dict[str, FamilyFade] = {}
    for fam, members in fams.items():
        scored = [m for m in members if m.fell is not None]
        fell = sum(1 for m in scored if m.fell)
        absent = sum(1 for m in members if "absence" in m.excluded_reason)
        amb = sum(1 for m in members if "ambiguous zero" in m.excluded_reason)
        eng = sum(1 for m in members if "engine fault" in m.excluded_reason)
        frac = (fell / len(scored)) if scored else None
        whole = (None if len(scored) < MIN_SCORED_MEMBERS
                 else frac >= family_fraction)
        out[fam] = FamilyFade(
            family=fam, members=tuple(sorted(members, key=lambda m: m.strategy_id)),
            scored=len(scored), fell=fell, fraction_fell=frac,
            whole_family_fade=whole, excluded_absent=absent,
            excluded_ambiguous_zero=amb, excluded_engine_fault=eng,
            basis=(f"member fell = latest {window}-period mean < earlier "
                   f"{window}-period mean - {fall_pp} (a priori, UNRULED); "
                   f"whole-family = fraction fell >= {family_fraction} of "
                   f">= {MIN_SCORED_MEMBERS} scored members (a priori, "
                   "UNRULED); declared absences and pre-13A zeros EXCLUDED "
                   "and counted; periods are distinct period_ends and a "
                   "member whose latest period is an engine fault is "
                   "excluded (L12); REPORT ONLY — routes to family_conventions "
                   "re-validation only through the forward-feedback router"))
    return out
