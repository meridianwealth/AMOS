"""Is §46.2's effective N measuring coverage, or measuring something else?

    python scripts/icc_sensitivity.py

Open item #58. Re-scores the SAME scenario set repeatedly, changing only which
verdicts are failures, and reports ICC and effective N for each arrangement.
**Nominal coverage is identical in every row**, so any movement in effective N
is not movement in coverage.

Uses the production scorer (`adaptive_apex/scenarios/gate_scorer.py`) and the
same seed as `scripts/m14_gate_score.py`, so the figures are the gate's own.

Forcing a verdict here is a COUNTERFACTUAL for measurement, not a claim about
Apex. Nothing written by this script feeds a gate run.

WHAT THIS SCRIPT MEASURES, AND WHAT THE GATE ACTUALLY APPLIES
--------------------------------------------------------------
**Every figure below is on the MEASURED-ICC basis, which the live gate does
not use as its criterion.** #58 was ruled on 2026-08-07 and the amendment
shipped: `adaptive_apex/scenarios/gate_review.py` runs the criterion on a
FIXED `PLANNING_ICC`, making effective N a pure function of coverage, and
keeps the measured figure beside it as `measured_icc` /
`measured_basis_effective_n`, governing nothing. So the swing this script
demonstrates is the REASON for that amendment, not a live defect in the gate.

Stated here because the script outlived its own investigation and was read as
current. Its printed conclusion was a hardcoded string asserting *"the floor
is not reached by any arrangement of these 76 scenarios"*; by 2026-10-06 the
set had grown to 147 and six of seven arrangements cleared the floor, so all
three clauses were false beside live numbers that contradicted them. **Every
figure in the conclusion is now DERIVED from the rows it just printed**, and
the two bounds are reported as `nominal / m` and `nominal` rather than as
literals, so no sentence here can go stale while the numbers move.
"""

from __future__ import annotations

import collections
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.scenarios.apex_impact import _scored_outcomes  # noqa: E402
from adaptive_apex.scenarios.gate_scorer import (  # noqa: E402
    evaluate_gate, score_scenario)

from adaptive_apex.scenarios.gate_review import (  # noqa: E402
    MIN_EFFECTIVE_N,
    PLANNING_ICC,
)

SEED = 46            # same as scripts/m14_gate_score.py
EFFECTIVE_N_FLOOR = MIN_EFFECTIVE_N      # §46.2's floor, from its one owner

#: §46.2 v1.3's registered family size, the `m` the planning DEFF is priced at.
#: Primary source cited: the sizing table quoted in `gate_review.PLANNING_ICC`
#: --- "176 nominal scenarios in 44 families of 4".
MEAN_FAMILY_SIZE = 4.0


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

    # Every figure here is DERIVED from the rows above. The previous version
    # printed a hardcoded conclusion ("every row above is below it", "these 76
    # scenarios", "44 vs 76") that had gone false in all three clauses while
    # the live numbers beside it moved. A conclusion that is a string cannot be
    # kept true, so this one is computed.
    nominal = rows[0][1]
    # The ICC-1 end is nominal/m, which is the FAMILY COUNT: at ICC 1 the
    # DEFF is exactly m and every family collapses to one unit. Computed
    # from the families, never backed out of the row minimum - the first
    # version of this line read `nominal / (nominal / min(effs))`, which
    # cancels to `min(effs)`, so it printed the observed minimum under the
    # label of a theoretical bound.
    fam_sizes = collections.Counter(r.family_id for r in _score(outcomes))
    m_measured = sum(fam_sizes.values()) / len(fam_sizes)
    icc1_end = nominal / m_measured
    cleared = [r for r in rows if r[4] >= EFFECTIVE_N_FLOOR]
    planning_deff = 1.0 + (MEAN_FAMILY_SIZE - 1.0) * PLANNING_ICC
    print()
    print(f"floor is {EFFECTIVE_N_FLOOR}; {len(cleared)} of {len(rows)} "
          f"arrangements clear it, so on this basis the")
    print(f"floor IS reachable at {nominal} scenarios - but which side of "
          f"{icc1_end:.0f} (= nominal/m = the")
    print(f"{len(fam_sizes)} families, the ICC-1 end) and {nominal} (the ICC-0 "
          f"end) it lands on is decided")
    print(f"by failure placement, not by coverage. The observed minimum over "
          f"these {len(rows)} rows is {min(effs):.2f}.")
    print("That is the MEASURED basis.")
    print()
    print(f"THE LIVE CRITERION IS NOT THIS. `gate_review.PLANNING_ICC` "
          f"fixes the ICC at {PLANNING_ICC},")
    print(f"so the criterion reads {nominal}/{planning_deff:.1f} = "
          f"{nominal / planning_deff:.2f} and cannot be moved by fixing an")
    print("oracle (open item #58, ratified 2026-08-07).")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
