"""R-CL-30 — the spawner's consumption of P-R38 stamps and P-R34 labels:
they set what is TRIED, never what PASSES.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The stamps exist (P-R38) and
the labels exist (P-R34, self-resolved); nothing turns them into spawn
priors, so the daemon still walks family x bar cells uniformly and pays
the toll to learn what a label already says. The bucket Monte Carlo the
ruling cites measured the stake: +25% good spawns, -83% wrongly refused
spawns when priors consume labels.

THE ONE-WAY VALVE, STRUCTURAL: this module is imported by SPAWN-side
code only. The judge cannot read stamps three ways: (1) no judge module
imports this module or condition_stamps (mechanical test pin); (2) the
returned priors carry spawn-queue weights, not thresholds — there is no
pass/fail field to misuse; (3) an UNSUITABLE label lowers a cell's
TRY-priority, it never zeroes it — P-R37's coverage quota can still
reach an untried family, so "never gates" holds even inside the spawn
queue itself.

THE LABEL IS BAR SUITABILITY, NOT FAMILY (F07 / CL-24, 2026-11-02). P-R34
labels whether a BAR can pay its own toll; `family_bar_prior` takes a
`family` and does not read it, and `creation_feedback.prior_order` orders
instrument cells before any family is chosen. Measured on
data/prospecting/targeting_table.json: 79 rows against a queue of ~1,276
instruments, 76 of 79 `1d` labels UNMEASURED (no vetted volume), no label at
any other bar. The stamp link is therefore inert, and no literature
validates range/cost as a selector (grade E; Corwin & Schultz 2012, A: the
range contains the spread, so the ratio is optimistic where cost is worst).

THE FAMILY DIMENSION, IN SHADOW (D7 Section 3.2, ratified addendum 796).
`pooled_family_prior` is the evidenced form of "which family where": each
family's pass rate inside its arm, shrunk toward the arm's own rate
(hierarchical pooling — Hong, Kveton et al. 2022; Jensen, Kelly & Pedersen
2023, A). It is COMPUTED every sweep and acts on nothing until
`family_prior_reading`'s registered criterion is met: on the cells charged
after its registration, each scored by the prior as it stood BEFORE that cell
(prequential, so no cell's outcome informs its own score), the within-arm AUC's
one-sided 95% lower bound must exceed 0.5 once FAMILY_PRIOR_WINDOW passes have
accrued. Measured before registration (exploratory, said so):
AUC 0.51-0.60 on 11-16 later passes — indistinguishable from the inert order.
When it acts, it orders the families inside each instrument cell, so the tier
caps' slots go to the likelier families first; it never removes a family.

Priors, a priori (grade E, boundary-re-rulable): SUITABLE 1.0,
UNMEASURED 0.5 (half weight — unknown is not bad, and the coverage
quota tops it up), UNSUITABLE 0.2 (tried rarely, never never).
"""

from __future__ import annotations

import math
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

PRIOR_BY_LABEL = {"SUITABLE": 1.0, "UNMEASURED": 0.5, "UNSUITABLE": 0.2}

P_R34_REF = ("P-R34 self-resolved 2026-09-03, prospecting spec amendment "
             "(flagged for boundary review)")


class SpawnPriorMisuse(Exception):
    pass


def family_bar_prior(stamps: Mapping, *, family: str,
                     bar: str) -> Tuple[float, str]:
    """The spawn-queue prior for (family, bar) on one instrument's
    stamps. A weight for WHAT IS TRIED — no pass/fail exists here."""
    tl = (stamps or {}).get("timeframe_labels") or {}
    entry = tl.get(bar)
    label = (entry or {}).get("label", "UNMEASURED")
    weight = PRIOR_BY_LABEL.get(label)
    if weight is None:
        raise SpawnPriorMisuse(f"unknown label {label!r}")
    vol = (stamps or {}).get("vol_regime_label", "unmeasured")
    return weight, (f"R-CL-30: {bar} label {label} -> try-weight {weight} "
                    f"(vol regime {vol} rides as a hint); {P_R34_REF}; "
                    "sets what is TRIED, never what PASSES — the judge "
                    "has no access")


# ------------------------------------------- pooled family prior (F07 / CL-24)

#: R1 — chosen a priori: the shrinkage strength is ONE expected pass of
#: pseudo-looks at the arm's own rate (m = 1 / arm rate), so a family moves
#: away from its arm only on its own evidence of at least one pass.
PRIOR_STRENGTH_PASSES = 1.0
#: R1 — chosen a priori, power-sized: at 30 later passes the AUC's standard
#: error is ~0.087 at AUC 0.65, so a 0.65 prior clears a one-sided 95% bound.
FAMILY_PRIOR_WINDOW = 30
FAMILY_PRIOR_Z = 1.645


def _arm_family(cell: str) -> Optional[Tuple[str, str]]:
    from adaptive_apex.research.hunt_allocation import arm_of_cell_key
    parts = cell.split("|")
    if len(parts) < 2:
        return None
    arm = arm_of_cell_key(cell)
    return (arm, parts[1]) if arm else None


def _charged(r: Mapping) -> bool:
    # F10 / CL-802 (G23 CP-RELOOK, pins 7 and 8): a relook re-asks a parked
    # cell's SAME window at a new cost; it never counts toward the family's
    # prior, or one window would be read as two passes.
    from adaptive_apex.research.cost_relook import is_relook_row
    return ("|" in str(r.get("cell", ""))
            and not str(r.get("outcome", "")).startswith("seeded")
            and not is_relook_row(r))


class _Counts:
    def __init__(self) -> None:
        self.al: Dict[str, int] = {}
        self.af: Dict[str, int] = {}
        self.fl: Dict[Tuple[str, str], int] = {}
        self.ff: Dict[Tuple[str, str], int] = {}

    def add(self, arm: str, fam: str, passed: bool) -> None:
        self.al[arm] = self.al.get(arm, 0) + 1
        self.af[arm] = self.af.get(arm, 0) + int(passed)
        self.fl[(arm, fam)] = self.fl.get((arm, fam), 0) + 1
        self.ff[(arm, fam)] = self.ff.get((arm, fam), 0) + int(passed)

    def score(self, arm: str, fam: str) -> float:
        ra = (self.af.get(arm, 0) + 0.5) / (self.al.get(arm, 0) + 1.0)
        m = PRIOR_STRENGTH_PASSES / ra
        return ((self.ff.get((arm, fam), 0) + m * ra)
                / (self.fl.get((arm, fam), 0) + m))


def pooled_family_prior(progress_rows: Sequence[Mapping]) -> dict:
    """Each (arm, family)'s pass rate shrunk toward its arm's rate. A weight
    for what is TRIED first; never zero, never a pass/fail."""
    c = _Counts()
    for r in progress_rows:
        if not _charged(r):
            continue
        af = _arm_family(str(r.get("cell", "")))
        if af:
            c.add(af[0], af[1], "FINAL PASS" in str(r.get("outcome", "")))
    pri: Dict[str, Dict[str, float]] = {}
    for (arm, fam) in sorted(c.fl):
        pri.setdefault(arm, {})[fam] = c.score(arm, fam)
    return {"priors": pri,
            "basis": ("pass rate per (arm, family) shrunk toward the arm's own "
                      f"rate with {PRIOR_STRENGTH_PASSES} pass of pseudo-looks "
                      "(chosen a priori); charged family cells only")}


def family_prior_reading(progress_rows: Sequence[Mapping], *,
                         registered_after_row: int) -> dict:
    """The registered criterion, read prequentially: every charged cell after
    the registration row is scored by the prior fitted on the rows before it,
    and the within-arm AUC is read once FAMILY_PRIOR_WINDOW passes accrued.
    SHADOW until then; ADOPTED or REJECTED after. Only ADOPTED acts."""
    c = _Counts()
    scored: Dict[str, List[Tuple[float, bool]]] = {}
    for i, r in enumerate(progress_rows):
        if not _charged(r):
            continue
        af = _arm_family(str(r.get("cell", "")))
        if not af:
            continue
        passed = "FINAL PASS" in str(r.get("outcome", ""))
        if i >= registered_after_row:
            scored.setdefault(af[0], []).append((c.score(*af), passed))
        c.add(af[0], af[1], passed)
    pos = sum(1 for xs in scored.values() for _s, p in xs if p)
    auc, n_pos, n_neg = _within_arm_auc(scored)
    base = {"registered_after_row": registered_after_row, "passes": pos,
            "window": FAMILY_PRIOR_WINDOW, "auc": auc,
            "criterion": (f"within-arm AUC one-sided {FAMILY_PRIOR_Z} lower "
                          f"bound > 0.5 at >= {FAMILY_PRIOR_WINDOW} later "
                          "passes, prequential (D7 Section 3.2)")}
    if pos < FAMILY_PRIOR_WINDOW or auc is None:
        return dict(base, state="SHADOW", acts=False, lower=None)
    q1, q2 = auc / (2 - auc), 2 * auc * auc / (1 + auc)
    se = math.sqrt((auc * (1 - auc) + (n_pos - 1) * (q1 - auc * auc)
                    + (n_neg - 1) * (q2 - auc * auc)) / (n_pos * n_neg))
    lower = auc - FAMILY_PRIOR_Z * se
    state = "ADOPTED" if lower > 0.5 else "REJECTED"
    return dict(base, state=state, acts=state == "ADOPTED", lower=lower,
                se_basis="Hanley & McNeil 1982")


def _within_arm_auc(scored: Mapping[str, Sequence[Tuple[float, bool]]]):
    import bisect
    num = den = 0.0
    n_pos = n_neg = 0
    for xs in scored.values():
        pos = [s for s, p in xs if p]
        neg = sorted(s for s, p in xs if not p)
        n_pos += len(pos)
        n_neg += len(neg)
        for s in pos:
            lo = bisect.bisect_left(neg, s)
            hi = bisect.bisect_right(neg, s)
            num += lo + 0.5 * (hi - lo)
            den += len(neg)
    return ((num / den) if den else None), n_pos, n_neg


def order_effects(effects: Sequence[Tuple[str, str]], arm_priors: Mapping[str, float]
                  ) -> List[Tuple[str, str]]:
    """The families inside one instrument cell, likeliest first; a STABLE
    sort, never a filter. Unknown families keep their place behind known."""
    idx = {e: i for i, e in enumerate(effects)}
    return sorted(effects, key=lambda e: (-arm_priors.get(e[0], -1.0), idx[e]))
