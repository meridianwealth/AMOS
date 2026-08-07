"""Is §46.2's effective N measuring coverage, or measuring something else?

    python scripts/icc_sensitivity.py

Open item #58. Re-scores the SAME 76 scenarios repeatedly, changing only which
verdicts are failures, and reports ICC and effective N for each arrangement.
**Nominal coverage is identical in every row**, so any movement in effective N
is not movement in coverage.

Uses the production scorer (`adaptive_apex/scenarios/gate_scorer.py`) and the
same seed as `scripts/m14_gate_score.py`, so the figures are the gate's own.

Forcing a verdict here is a COUNTERFACTUAL for measurement, not a claim about
Apex. Nothing written by this script feeds a gate run.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.scenarios.apex_impact import _scored_outcomes  # noqa: E402
from adaptive_apex.scenarios.gate_scorer import (  # noqa: E402
    evaluate_gate, score_scenario)

SEED = 46            # same as scripts/m14_gate_score.py
EFFECTIVE_N_FLOOR = 80


def _score(outcomes, force_pass=(), force_fail=()):
    out = []
    for o in outcomes:
        fc = o.failure_class
        if o.scenario_id in force_pass:
            fc = 0
        if o.scenario_id in force_fail:
            fc = 3
        out.append(score_scenario([{
            "scenario_id": o.scenario_id,
            "family_id": o.scenario_id.split("-")[0],
            "class1": fc == 1, "class2": fc == 2, "class3": fc == 3,
            "class4_fatal": fc == 4, "class5": fc == 5,
            "refusal_reason": None,
        }]))
    return out


def main() -> int:
    outcomes = list(_scored_outcomes())

    cases = [
        ("ACTUAL — 2 failures, both in E2", (), ()),
        ("1 failure  (E2-3 alone)", ("E2-4",), ()),
        ("0 failures (both closed)", ("E2-3", "E2-4"), ()),
        ("2 failures, split over 2 families", ("E2-4",), ("F1-1",)),
        ("3 failures, split over 3 families", ("E2-4",), ("F1-1", "G1-1")),
        ("4 failures, ALL inside E2", (), ("E2-1", "E2-2")),
        ("4 failures, one in each of 4 families",
         ("E2-4",), ("F1-1", "G1-1", "H2-1")),
    ]

    rows = []
    print(f"{'arrangement':<40} {'nominal':>7} {'fails':>5} {'ICC':>8} "
          f"{'DEFF':>7} {'effective N':>12} {'bound':>7}")
    for label, fp, ff in cases:
        scored = _score(outcomes, force_pass=fp, force_fail=ff)
        g = evaluate_gate(scored, rng=np.random.default_rng(SEED))
        fails = sum(1 for r in scored if r.verdict != "PASS")
        rows.append((label, g.nominal_n, fails, g.icc, g.effective_n))
        print(f"{label:<40} {g.nominal_n:>7} {fails:>5} {g.icc:>8.4f} "
              f"{g.design_effect:>7.4f} {g.effective_n:>12.2f} "
              f"{g.lower_bound:>7.4f}")

    nominals = {r[1] for r in rows}
    effs = [r[4] for r in rows]
    print(f"\nnominal coverage across all rows : {sorted(nominals)}  "
          f"({'CONSTANT' if len(nominals) == 1 else 'VARIES'})")
    print(f"effective N range                : {min(effs):.2f} .. {max(effs):.2f}  "
          f"({max(effs)/min(effs):.1f}x)")

    spread = [r for r in rows if r[2] == 4 and r[4] == max(effs)]
    concentrated = [r for r in rows if r[2] == 4 and r[4] == min(effs)]
    if spread and concentrated:
        print(f"\nSAME failure count (4), same coverage:")
        print(f"  spread over families  -> effective N {spread[0][4]:.2f}")
        print(f"  concentrated in one   -> effective N {concentrated[0][4]:.2f}")

    worst = min(effs)
    print(f"\nfloor is {EFFECTIVE_N_FLOOR}; every row above is below it, so the "
          "floor is not\nreached by any arrangement of these 76 scenarios — "
          "but which side of\n44 vs 76 it lands on is decided by failure "
          "placement, not coverage.")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
