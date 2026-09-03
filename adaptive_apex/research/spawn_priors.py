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

Priors, a priori (grade E, boundary-re-rulable): SUITABLE 1.0,
UNMEASURED 0.5 (half weight — unknown is not bad, and the coverage
quota tops it up), UNSUITABLE 0.2 (tried rarely, never never).
"""

from __future__ import annotations

from typing import Mapping, Tuple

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
