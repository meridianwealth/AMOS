r"""Is §46.2's effective-N floor REDUNDANT with the cluster bootstrap beside it?

    python scripts/mc_effective_n_floor.py [--worlds 4000] [--seed 20261006]
    python scripts/mc_effective_n_floor.py --plant-bootstrap-subsumes
    python scripts/mc_effective_n_floor.py --plant-criterion-from-measured

`X07 GOV-Q1` asked whether the floor is reachable at all. Answering it
produced a proposal — **drop the floor, the bootstrap already covers it** —
which this gate exists to refuse, because it was refuted and the refusal is
the thing a future session will re-litigate. The proposal was registered
through `adaptive_apex/research/breaktest_record.py` as `X07-EFFN`, claim
type DEFECT, BEFORE it was tested (ARCH-06 §25), and the test killed it.

WHY A GATE AND NOT JUST A TEST
===============================
`tests/test_x07_effective_n_reachability.py` pins the counterexample in its
cleanest deterministic form: 44 scenarios in 11 families where EVERYTHING
passes has a bootstrap lower bound of 1.0000 and an effective N of 44. That
is sufficient to refute the proposal and it is one world. What a single world
cannot say is **how often** the two criteria disagree, or in which direction,
and "they rarely disagree" is the argument a future proposal to drop the
floor would actually make. So the rate is measured over randomised suites
rather than asserted.

THE FOUR INVARIANTS
====================
**I1 — THE TWO CRITERIA ARE NOT SUBSTITUTES.** Over the generated suites,
the count refused by the effective-N floor and NOT by the bootstrap must be
strictly positive. A zero here would mean the floor never adds anything and
the proposal was right.

**I2 — THE DISAGREEMENT RUNS BOTH WAYS.** The bootstrap must also refuse
suites the floor passes. If it did not, the bootstrap would be the redundant
one and the finding would be the mirror image of itself — worth refusing
because it would mean this gate had only measured that one criterion is
strictly stronger, which is not what it claims.

**I3 — THE CRITERION IS A PURE FUNCTION OF COVERAGE.** For every suite, the
planning-basis effective N must equal `nominal / (1 + (m-1) * PLANNING_ICC)`
exactly, and must be identical across every permutation of WHERE the
failures sit at constant coverage. This is #58's amendment (ratified
2026-08-07) as a property rather than as prose.

**I4 — THE MEASURED BASIS DOES MOVE, AND DISAGREES ON THE VERDICT.** Over
the permutations of I3, the measured basis must vary, and there must exist
suites where the two bases return OPPOSITE verdicts on the floor. Without
I4, I3 would be pinning a distinction that costs nothing; the live suite is
one such disagreement today (measured 97.75 clears, criterion 66.82 does
not), so a gate that could not find one would be measuring the wrong thing.

WHAT THIS GATE DOES NOT CLAIM
==============================
* **Not that the floor is at the right LEVEL.** 80 is §46.2's, set against
  the register's own sizing of 176 in 44 families of 4, and the two are one
  decision met with zero headroom. Whether 80 is the right amount of
  evidence is not a question a Monte Carlo can answer and is not asked here.
* **Not that effective N is a sound statistic.** It is not, on the measured
  basis: `estimate_icc` is a whole-family-failure detector with two reachable
  values, which is why the criterion does not use it. The gate measures what
  the two CRITERIA do, not whether either estimator is well-founded.
* **Not that the generated suites resemble Apex.** They are a sweep over
  family counts and sizes, deliberately wider than the register, because a
  claim about redundancy must hold across the shapes the register could take
  and not only the one it has.
"""

from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.scenarios.gate_review import (  # noqa: E402
    MIN_EFFECTIVE_N,
    PLANNING_ICC,
    effective_n_on_planning_basis,
)
from adaptive_apex.scenarios.gate_scorer import (  # noqa: E402
    LOWER_BOUND_FLOOR,
    cluster_bootstrap_lower_bound,
    effective_n,
    estimate_icc,
)

R24 = {
    "red": [
        "--plant-bootstrap-subsumes: makes the bootstrap refuse whenever the "
        "floor does, which is the proposal this gate refused; I1 reads the "
        "floor as adding nothing and the gate exits 1 on seed 20261006",
        "--plant-criterion-from-measured: prices the criterion at each "
        "world's own measured ICC instead of PLANNING_ICC; I3 loses purity "
        "and the gate exits 1 on seed 20261006",
    ],
    "green": [
        "the unplanted run over the same generated worlds: exit 0 on seed "
        "20261006",
    ],
    "same_path": (
        "the same generated suites scored through the same two criteria; the "
        "plants change only the rule applied to them, never the worlds"
    ),
    "seeds": {"fixed": [20261006, 20261007], "fresh": "the run day"},
}

#: §46.2 v1.3's registered family size. Primary source cited: the sizing
#: table quoted in `gate_review.PLANNING_ICC`.
REGISTER_FAMILY_SIZE = 4.0

#: The registered nominal size, the same source. Above it the planning
#: criterion clears the floor by construction (176 / 2.2 == 80.0 exactly).
REGISTERED_NOMINAL = 176

#: 'Approaching the registered size' for I1b. Chosen a priori at half the
#: registered nominal: the point is to exclude suites so small that a
#: shortfall is trivial, not to pick a threshold the result is sensitive to,
#: and the gate prints the count so a reader can see it is not marginal.
NEAR_TARGET = REGISTERED_NOMINAL // 2


#: A suite smaller than this cannot be scored meaningfully and a world floor
#: is printed rather than assumed — the `mc_cost_block_symbol_ns` lesson, where
#: a world-shape guard fired at five worlds and read as a finding.
WORLD_FLOOR = 400


def _suite(rng, *, families=None, size=None, n_failing_scenarios=None):
    """A suite as {family: [verdicts]}, with unequal family sizes by default."""
    k = families if families is not None else int(rng.integers(8, 61))
    if size is not None:
        sizes = [size] * k
    else:
        sizes = [int(x) for x in rng.integers(1, 6, size=k)]
    nominal = sum(sizes)
    nf = (n_failing_scenarios if n_failing_scenarios is not None
          else int(rng.integers(0, max(1, int(0.3 * nominal)) + 1)))
    fails = [0] * k
    for _ in range(nf):
        j = int(rng.integers(0, k))
        if fails[j] < sizes[j]:
            fails[j] += 1
    return {i: [0.0] * f + [1.0] * (s - f)
            for i, (s, f) in enumerate(zip(sizes, fails))}


def _score(suite, *, criterion_from_measured=False, bootstrap_subsumes=False,
           boot_seed=46):
    nominal = sum(len(v) for v in suite.values())
    m = nominal / len(suite)
    icc = estimate_icc(suite)
    measured, _ = effective_n(nominal, m, icc)

    if criterion_from_measured:
        crit, deff = measured, 1.0 + (m - 1.0) * icc
    else:
        crit, deff = effective_n_on_planning_basis(nominal, REGISTER_FAMILY_SIZE)

    lower = cluster_bootstrap_lower_bound(
        suite, rng=np.random.default_rng(boot_seed))
    if bootstrap_subsumes:
        # The planted rule: the bootstrap is held to refuse whenever the floor
        # would, which is precisely the claim "the bootstrap already covers
        # it". If that were true the floor would add nothing, and I1 fails.
        if crit < float(MIN_EFFECTIVE_N):
            lower = 0.0

    return {
        "nominal": nominal, "families": len(suite), "m": m, "icc": icc,
        "criterion": crit, "deff": deff, "measured": measured, "lower": lower,
        "floor_refuses": crit < float(MIN_EFFECTIVE_N),
        "boot_refuses": lower < LOWER_BOUND_FLOOR,
    }


def run(worlds, seed, *, criterion_from_measured=False,
        bootstrap_subsumes=False):
    rng = np.random.default_rng(seed)
    kw = dict(criterion_from_measured=criterion_from_measured,
              bootstrap_subsumes=bootstrap_subsumes)

    both = floor_only = boot_only = neither = 0
    floor_only_near = 0
    over_target_refused = []
    impure = []
    verdict_disagreements = 0
    for _ in range(worlds):
        s = _score(_suite(rng), **kw)

        # I3, on every world: the criterion is nominal / planning DEFF.
        if not criterion_from_measured:
            want = s["nominal"] / (1.0 + (REGISTER_FAMILY_SIZE - 1.0) * PLANNING_ICC)
            if round(s["criterion"], 9) != round(want, 9):
                impure.append((s["nominal"], s["criterion"], want))

        if s["floor_refuses"] and s["boot_refuses"]:
            both += 1
        elif s["floor_refuses"]:
            floor_only += 1
            # The regime that decides whether I1 means anything. A floor-only
            # refusal on a 20-scenario suite is not an interesting finding —
            # of course a tiny suite is short of 80. The claim worth refusing
            # is that the bootstrap covers the floor on suites APPROACHING
            # the registered size, where the shortfall is not obvious.
            if s["nominal"] >= NEAR_TARGET:
                floor_only_near += 1
        elif s["boot_refuses"]:
            boot_only += 1
        else:
            neither += 1

        # I1c: the floor's SCOPE. Above the registered size the planning
        # criterion clears 80 by construction, so a refusal there would mean
        # the floor, PLANNING_ICC or the registered family size had moved.
        if (s["nominal"] >= REGISTERED_NOMINAL and s["floor_refuses"]
                and not criterion_from_measured):
            over_target_refused.append((s["nominal"], s["criterion"]))

        # I4: do the two BASES disagree on the floor for this world?
        if ((s["measured"] >= float(MIN_EFFECTIVE_N))
                != (s["criterion"] >= float(MIN_EFFECTIVE_N))):
            verdict_disagreements += 1

    # I3/I4 permutation limb: hold coverage FIXED and move only placement.
    perm_rng = np.random.default_rng(seed + 1)
    crit_values, meas_values = set(), set()
    k, size, nf = 20, 4, 4
    for placement in itertools.islice(
            itertools.combinations_with_replacement(range(k), nf), 200):
        fails = [0] * k
        for j in placement:
            if fails[j] < size:
                fails[j] += 1
        suite = {i: [0.0] * f + [1.0] * (size - f)
                 for i, f in enumerate(fails)}
        s = _score(suite, **kw, boot_seed=int(perm_rng.integers(1, 10**6)))
        crit_values.add(round(s["criterion"], 9))
        meas_values.add(round(s["measured"], 9))

    # The world floor is NOT an invariant, and the first version of this gate
    # made it one. It then read RED at the 40 worlds `mc_meta_plants_fire`
    # sweeps every gate at, which is the gate's own sufficiency guard being
    # mistaken for a finding -- the `mc_cost_block_symbol_ns` lesson, where a
    # world-shape guard fired at five worlds and read the same way.
    #
    # So it governs what may be ASSERTED instead, on the estate's own rule:
    # INSUFFICIENT below a floor, never a zero. One invariant depends on the
    # sample size for its rate -- I2's bootstrap-only refusals are 66 in
    # 4,000, so at 40 worlds the expected count is under one and a zero says
    # nothing. Every other invariant here is either deterministic (I1c, I3) or
    # common enough to hold at 40 (I1, I1b, I4), and the plants drive their
    # targets to zero regardless of sample size, so a small sweep still proves
    # the plants fire.
    sufficient = worlds >= WORLD_FLOOR
    INSUFFICIENT = None

    checks = [
        ("I1  floor refuses suites the bootstrap does not (NOT substitutes)",
         floor_only > 0, f"floor_only={floor_only}"),
        ("I1b the floor's refusals are NOT all explained by tiny suites",
         floor_only_near > 0,
         f"floor_only at nominal>={NEAR_TARGET}: {floor_only_near}"),
        ("I1c above the registered size the floor NEVER refuses (its scope)",
         not over_target_refused,
         f"refused at nominal>={REGISTERED_NOMINAL}: {len(over_target_refused)}"),
        ("I2  the bootstrap refuses suites the floor does not (both ways)",
         (boot_only > 0) if sufficient else INSUFFICIENT,
         f"boot_only={boot_only}" + ("" if sufficient else
                                     f" at {worlds} worlds, under the floor of "
                                     f"{WORLD_FLOOR} -- 66 in 4,000 live, so "
                                     f"this count is not evidence either way")),
        ("I3  the criterion is a pure function of coverage",
         not impure and len(crit_values) == 1,
         f"off-formula={len(impure)} distinct-under-permutation={len(crit_values)}"),
        ("I4  the measured basis moves, and the bases disagree on verdicts",
         len(meas_values) > 1 and verdict_disagreements > 0,
         f"measured-distinct={len(meas_values)} verdict-disagreements="
         f"{verdict_disagreements}"),
        ("W   the run is large enough to be read as evidence",
         sufficient if sufficient else INSUFFICIENT,
         f"worlds={worlds}" + ("" if sufficient else
                               f", below the declared floor of {WORLD_FLOOR}: "
                               f"this run proves the plants fire and is NOT a "
                               f"measurement")),
    ]
    return checks, {
        "worlds": worlds, "seed": seed, "both": both,
        "floor_only": floor_only, "boot_only": boot_only, "neither": neither,
        "verdict_disagreements": verdict_disagreements,
        "floor_only_near": floor_only_near,
        "over_target_refused": len(over_target_refused),
        "criterion_distinct_under_permutation": len(crit_values),
        "measured_distinct_under_permutation": len(meas_values),
        "off_formula": len(impure),
    }


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=20261006)
    ap.add_argument("--plant-criterion-from-measured", action="store_true",
                    help="price the criterion at each world's measured ICC")
    ap.add_argument("--plant-bootstrap-subsumes", action="store_true",
                    help="hold the bootstrap to refuse whenever the floor does")
    ap.add_argument("--json", type=Path, default=None)
    a = ap.parse_args(argv)

    checks, stats = run(
        a.worlds, a.seed,
        criterion_from_measured=a.plant_criterion_from_measured,
        bootstrap_subsumes=a.plant_bootstrap_subsumes)

    print(f"worlds={stats['worlds']} seed={stats['seed']}  "
          f"floor={MIN_EFFECTIVE_N} bootstrap-floor={LOWER_BOUND_FLOOR}")
    print(f"  both refuse {stats['both']:5}   floor only {stats['floor_only']:5}"
          f"   bootstrap only {stats['boot_only']:5}   neither "
          f"{stats['neither']:5}")
    print(f"  of the floor-only refusals, {stats['floor_only_near']} are on "
          f"suites of {NEAR_TARGET}+ scenarios (the regime that matters; "
          f"below it a shortfall is trivial)")
    print()
    red = 0
    for label, ok, detail in checks:
        mark = "N/A" if ok is None else ("OK " if ok else "RED")
        print(f"  {mark}  {label}   [{detail}]")
        red += 1 if ok is False else 0

    if a.json:
        a.json.write_text(json.dumps(
            {"checks": [{"label": c[0], "ok": c[1], "detail": c[2]}
                        for c in checks], "stats": stats}, indent=2),
            encoding="utf-8")

    print()
    if red:
        print(f"RED on {red} invariant(s)")
        return 1
    print("GREEN on all invariants")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
