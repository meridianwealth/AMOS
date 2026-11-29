"""M14 Stage-1 gate run — reproduces the verdict recorded in MILESTONE_LEDGER.md.

The ledger's closing report for M14 cites figures (ICC 0.3780, effective N
32.85, lower 95% bound 0.531). This script is how they were produced, so that
they can be re-derived rather than trusted. Run from the repo root:

    python scripts/m14_gate_score.py --run-date 2026-08-08

~~`python scripts/m14_gate_score.py`~~ still works and still prints everything,
but writes nothing. **Added 2026-08-08:** `--run-date` persists the run to
`artifacts/gate/m14_gate_run_<date>.json`, including the per-scenario rates and
oracle details that were previously unrecoverable without a re-run.

It uses the PRODUCTION scorer — `adaptive_apex/scenarios/gate_scorer.py`, the
ported §46.4/§46.5 implementation the Definition of Done names — not a
bespoke calculation. An earlier hand-rolled ANOVA returned ICC 0.3636 /
effective N 33.42 because it included families of size 1, which
`estimate_icc` deliberately excludes; the scorer's figures govern.

The bootstrap generator is SEEDED (`default_rng(46)`) per the standing
determinism rule and `gate_scorer.py`'s own header note. The script asserts
that a second scoring pass returns an identical lower bound.
"""

from __future__ import annotations

import argparse
import collections
import re
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.scenarios.apex_impact import (  # noqa: E402
    _declined_outcomes,
    _scored_outcomes,
)
from adaptive_apex.scenarios.apex_gate import (  # noqa: E402
    evaluate_apex_gate,
)
from adaptive_apex.scenarios.determinism import (  # noqa: E402
    demonstrate_suite,
)
from adaptive_apex.scenarios.gate_artifact import (  # noqa: E402
    write_gate_run_artifact,
)
from adaptive_apex.scenarios.gate_review import PLANNING_ICC  # noqa: E402
from adaptive_apex.scenarios.gate_scorer import (  # noqa: E402
    effective_n,
    evaluate_gate,
    score_scenario,
)

SEED = 46
PRIOR_ICC = 0.458          # open item #28, measured binary at n=1

#: `YYYY-MM-DD`. Validated rather than trusted: a malformed date silently
#: produces a junk filename, and a junk filename is an artifact nobody finds.
RUN_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def scenario_results() -> tuple:
    """One run record per scored scenario, and the outcome it came from.

    Returns `(results, outcomes)` as PARALLEL lists. The outcomes are carried
    so the run artifact can record each scenario's oracle DETAIL beside the
    scorer's verdict — the two are computed independently and only the
    scorer's verdict governs, but a verdict with no reason attached is exactly
    what made the 2026-08-08 floor question unanswerable from disk.

    Runs per scenario is 1, deliberately: every oracle in both harnesses is
    deterministic, so repetition adds no information. That is also why §46.5's
    2,250-run escalation is inapplicable and why §46.2's rate-based ICC cannot
    be distinguished from the binary one — both are recorded as findings in
    the ledger rather than worked around here.
    """
    results, outcomes = [], []
    for o in _scored_outcomes():
        fc = o.failure_class
        run = {
            "scenario_id": o.scenario_id,
            "family_id": o.scenario_id.split("-")[0],
            "class1": fc == 1,
            "class2": fc == 2,
            "class3": fc == 3,
            "class4_fatal": fc == 4,
            "class5": fc == 5,
            "refusal_reason": None,
        }
        r = score_scenario([run])
        # If the harness and the scorer disagree, one of them is scoring
        # something the other is not, and the verdict means nothing.
        assert (r.verdict == "PASS") == bool(o.passed), (
            f"{o.scenario_id}: harness passed={o.passed}, scorer {r.verdict}")
        results.append(r)
        outcomes.append(o)
    return results, outcomes


def gate_run_demonstration():
    """§3.2 of the §46 deterministic-oracles amendment.

    *"The demonstration shall be re-run as part of every gate run, not once at
    adoption."* So the gate run performs it here rather than trusting that
    `tests/test_scenario_determinism.py` was run at some point. A scenario that
    has become non-deterministic reverts to the 500-run base automatically, and
    `evaluate_apex_gate` then refuses to score it at one run (§5.2).
    """
    from adaptive_apex.scenarios.apex_harness import (
        run_scenario as run_ef, scenario_ids as ids_ef)
    from adaptive_apex.scenarios.apex_harness_m11 import (
        run_scenario as run_m11, scenario_ids as ids_m11)

    ef_ids = set(ids_ef())
    m11_scored = {o.scenario_id
                  for o in (run_m11(s) for s in ids_m11()) if o.scored}

    def execute(scenario_id):
        o = run_ef(scenario_id) if scenario_id in ef_ids else run_m11(scenario_id)
        return ("PASS" if o.passed else "FAIL", o.failure_class)

    return demonstrate_suite(sorted(ef_ids) + sorted(m11_scored), execute)


def main(argv=None) -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(
        description="M14 Stage-1 gate run.")
    ap.add_argument(
        "--run-date", metavar="YYYY-MM-DD",
        help="Date to stamp the run artifact with. Threaded in rather than "
             "read off a clock, per the standing determinism rule. Without "
             "it no artifact is written and the script says so.")
    ap.add_argument(
        "--artifact-root", metavar="DIR", default=str(REPO_ROOT),
        help="Repo root the artifact path resolves against.")
    ap.add_argument(
        "--out-dir", metavar="DIR", default=None,
        help="Folder under --artifact-root to write into (F53 / CL-747: the "
             "scheduled refresh writes data/gate). Default artifacts/gate.")
    args = ap.parse_args(argv)
    if args.run_date and not RUN_DATE_RE.match(args.run_date):
        ap.error("--run-date must be YYYY-MM-DD")

    results, outcomes = scenario_results()
    demonstration = gate_run_demonstration()
    # `evaluate_apex_gate` is the ported scorer plus §46.2's amendment,
    # ratified 2026-08-07 (open item #58). The port itself is untouched — it is
    # pinned byte-for-byte by tests/test_scenario_oracle_fidelity.py.
    g = evaluate_apex_gate(results, rng=np.random.default_rng(SEED),
                           demonstration=demonstration)
    again = evaluate_apex_gate(results, rng=np.random.default_rng(SEED),
                               demonstration=demonstration)
    assert g.lower_bound == again.lower_bound, "seeded bootstrap is not stable"

    print(f"GATE PASSED = {g.passed}")
    for reason in g.reasons:
        print(f"  {reason}")

    print(f"\nnominal N       {g.nominal_n}")
    print(f"central rate    {g.central_rate:.4f}  (descriptive only, §46.5 v1.2)")
    print(f"lower 95% bound {g.lower_bound:.4f}  (floor 0.75)")
    print(f"ICC (criterion) {g.icc:.4f}  — §46.2 PLANNING basis, amended "
          "2026-08-07")
    print(f"DEFF            {g.design_effect:.4f}")
    print(f"effective N     {g.effective_n:.2f}  (floor 80)")
    print(f"class 1         {g.class1_occurrences}")
    print(f"\nmeasured ICC    {g.measured_icc:.4f}  DIAGNOSTIC ONLY — not a "
          "criterion input (#58)")
    print(f"concentration   {g.concentration:.2f}  "
          "(1.0 spread, 4.0 whole families)")

    fam = collections.defaultdict(list)
    for s in results:
        fam[s.family_id].append(s.verdict == "PASS")
    print("\nper family")
    for k in sorted(fam):
        v = fam[k]
        print(f"  {k:3s} {sum(v)}/{len(v)}")
    diverged = sorted(k for k, v in fam.items() if 0 < sum(v) < len(v))
    print(f"within-family divergence: {' '.join(diverged)} "
          f"({len(diverged)} of {len(fam)})")

    mbar = float(np.mean([len(v) for v in fam.values()]))
    e, d = effective_n(g.nominal_n, mbar, PRIOR_ICC)
    print(f"\non the #28 prior ICC={PRIOR_ICC}: DEFF={d:.4f} effective N={e:.2f}")
    print(f"on the SUPERSEDED measured basis: effective N="
          f"{g.measured_basis_effective_n:.2f} — what §46.2 reported before "
          "the\n  2026-08-07 amendment, kept so the change is auditable rather "
          "than invisible")

    print(f"\nclustering review: {g.clustering_review.summary()}")
    print(f"determinism      : {demonstration.summary()}")

    if args.run_date:
        # Declined outcomes are appended for the `declines` block ONLY. They
        # reach no criterion: the scorer ran on `results` above and is already
        # finished, and `gate_run_artifact` joins outcomes to gate scenarios
        # by id, which a declined scenario never matches.
        path = write_gate_run_artifact(
            g, list(outcomes) + _declined_outcomes(), demonstration,
            run_date=args.run_date, root=Path(args.artifact_root),
            directory=args.out_dir)
        print(f"\nartifact         : {path}")
    else:
        print("\nartifact         : NOT WRITTEN — pass --run-date YYYY-MM-DD "
              "to persist this run.")
        print("  Without it every figure above exists only in this terminal, "
              "which is the")
        print("  H1 gap closed on 2026-08-08. This line is loud on purpose.")



if __name__ == "__main__":
    main()
