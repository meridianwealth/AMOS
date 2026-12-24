"""The gate run, written down — closing the H1 evidence gap.

WHY THIS MODULE EXISTS
----------------------
Before 2026-08-08 the M14 gate produced its verdict entirely on stdout.
`scripts/m14_gate_score.py` carried no file write of any kind, and
`gate_scorer.evaluate_gate` builds the list of scenarios below §46.5's
per-scenario floor and then formats only its LENGTH into the reason string —
`PER-SCENARIO FLOOR: 2 scenario(s) below 60% — §46.5`. The IDs were computed
and discarded.

The consequence was found by being asked a plain question — *which* two? — and
being unable to answer it from anything on disk. The only durable record naming
E2-3 and E2-4 was hand-written prose in `MILESTONE_LEDGER.md`, and a
hand-transcribed figure is exactly the copy that drifts. That is R-002's shape
applied to gate evidence.

WHAT IS WRITTEN, AND THE ONE FIELD THAT MATTERS MOST
-----------------------------------------------------
Everything the verdict rests on, per scenario, INCLUDING THE ORACLE DETAIL.
That field is not decoration. E2-3 failed across a dozen addenda with the
detail *"scenario did not span time buckets"* — its oracle's guard rail — while
the ledger described the substantive branch, which had never executed. A count
and a verdict cannot distinguish those two failures. The detail can.

NO WALL CLOCK
-------------
The run date is threaded in as a parameter with no default, per the standing
determinism rule. A run with no stated date writes no artifact rather than
inventing one.
"""

from __future__ import annotations

import json
from pathlib import Path

from adaptive_apex.scenarios.gate_scorer import PER_SCENARIO_FLOOR
from adaptive_apex.governance.effective_sample import require_effective_sample

#: Where a gate run lands, relative to the repo root.
GATE_ARTIFACT_DIR = Path("artifacts") / "gate"

#: F53 / CL-747 (2026-11-17): where a SCHEDULED gate run lands, a live store
#: out of git like every other one, so a weekly run never leaves an untracked
#: file in the committed evidence folder. A hand run still writes
#: `GATE_ARTIFACT_DIR`; `milestone_score.read_stage1_gate` reads both.
GATE_REFRESH_DIR = Path("data") / "gate"

#: Bump when a field's MEANING changes, never on an addition. A reader that
#: meets an unknown field can ignore it; one that meets a familiar field
#: meaning something new cannot.
ARTIFACT_SCHEMA = 1

#: F311 / CL-1360: the deflation a gate run's `effective_n` rests on, required beside it at both
#: boundaries (this writer and `health/milestone_score.read_stage1_gate`). The planning-basis
#: design effect and the ICC the criterion used (Fix 4 section 4.1: recorded "so that it can be
#: challenged"). The measured ICC is diagnostic and not required.
GATE_BASIS_KEYS = ("design_effect", "icc_criterion")


def artifact_path(run_date: str, root=None, directory=None) -> Path:
    """Dated filename. A new run gets a new file, never an overwrite.

    Gate runs are evidence and `artifacts/` is append-only under the standing
    rules. Overwriting yesterday's verdict would destroy the comparison that
    makes a CHANGE in the verdict visible, which is the whole point of keeping
    it.
    """
    root = Path(root) if root is not None else Path.cwd()
    where = Path(directory) if directory is not None else GATE_ARTIFACT_DIR
    return root / where / f"m14_gate_run_{run_date}.json"


def declines_block(outcomes=()) -> dict:
    """What was NOT scored, and on whose authority.

    The gate artifact has always carried the 77 scored scenarios and nothing
    about the 99 declined, so a reader could see the rate but not the size of
    what the rate was computed over. That is the same shape as reporting a
    pass count without a collected count.

    **This block is reported, never scored.** No gate criterion reads it;
    declines are filtered out at `apex_impact.py` (`if o.scored`) and never
    reach the scorer. It exists so the backlog is visible in the evidence
    rather than only in the code.

    `unclassified` is the honest size of the debt: declines where no route has
    been chosen, as distinct from declines that were classified and evidenced.
    A reader who sees only `by_kind` would read 99 settled findings.
    """
    # F53 / CL-1172 (2026-12-22, A1): an E/F decline is an `apex_impact.ScenarioDecline`, which carries
    # `scored=False` and no `kind`, so the old `getattr(o, "kind", "RUN")` read every one as RUN and the six
    # (E1-4, F5-4, F7-1..F7-4) dropped out silently. And an id the register REMOVED (§46.3, "Removals are
    # counted") is not a register scenario left unscored: it is named under `removed`, not in `total`.
    from adaptive_apex.scenarios.register_ceremony import register_ids

    def _kind(o):
        k = getattr(o, "kind", None)
        if k is None:
            return "RUN" if getattr(o, "scored", True) else "EF_DECLINE"
        return k

    candidates = [o for o in outcomes if _kind(o) != "RUN"]
    in_reg = set(register_ids([o.scenario_id for o in candidates]))
    declined = [o for o in candidates if o.scenario_id in in_reg]
    removed = sorted(o.scenario_id for o in candidates if o.scenario_id not in in_reg)

    by_kind: dict = {}
    by_route: dict = {}
    unclassified = []
    for o in declined:
        by_kind[_kind(o)] = by_kind.get(_kind(o), 0) + 1
        ev = getattr(o, "evidence", None)
        # `None` is recorded as its own bucket rather than skipped. An outcome
        # that reached here with no evidence would be a finding, and silently
        # dropping it would hide exactly what this block is for.
        route = "NO_EVIDENCE" if ev is None else ev.route.value
        by_route[route] = by_route.get(route, 0) + 1
        if route in ("UNCLASSIFIED", "NO_EVIDENCE"):
            unclassified.append(o.scenario_id)

    return {
        "total": len(declined),
        "by_kind": dict(sorted(by_kind.items())),
        "by_route": dict(sorted(by_route.items())),
        "unclassified": sorted(unclassified),
        "removed": removed,
    }


def gate_run_artifact(gate, outcomes=(), demonstration=None, *,
                      run_date: str) -> dict:
    """The whole run as a plain dict, ready to serialise.

    `gate` is an `AmendedGateResult`. `outcomes` are the harness outcomes the
    scored results were derived from; they are joined on scenario id purely to
    carry each oracle's DETAIL alongside the scorer's verdict. The two are
    computed independently and **only the scorer's verdict governs** — the
    detail travels as the reason, never as a second source for the answer.
    """
    by_id = {o.scenario_id: o for o in outcomes}

    scenarios = []
    for s in gate.scenarios:
        o = by_id.get(s.scenario_id)
        oracle = getattr(o, "oracle", None)
        scenarios.append({
            "scenario_id": s.scenario_id,
            "family_id": s.family_id,
            "n_runs": s.n_runs,
            "rate": s.rate,
            "verdict": s.verdict,
            "escalated": s.escalated,
            # JSON has no integer keys; stringified so a round trip is stable.
            "failing_classes": {str(k): v
                                for k, v in s.failing_classes.items()},
            "below_floor": s.below_floor,
            # The oracle's own words. None only where a scored result arrived
            # with no matching harness outcome — which would itself be a
            # finding, so it is recorded rather than defaulted away.
            "oracle_detail": getattr(oracle, "detail", None),
            "oracle_failure_class": getattr(oracle, "failure_class", None),
            "substantive": getattr(o, "substantive", None),
            "mechanism": getattr(o, "mechanism", None),
        })

    review = gate.clustering_review

    gate_block = {
        "passed": gate.passed,
        "reasons": list(gate.reasons),
        "nominal_n": gate.nominal_n,
        "effective_n": gate.effective_n,
        "design_effect": gate.design_effect,
        "icc_criterion": gate.icc,
        "icc_measured": gate.measured_icc,
        "central_rate": gate.central_rate,
        "lower_bound": gate.lower_bound,
        "class1_occurrences": gate.class1_occurrences,
        "concentration": gate.concentration,
        "measured_basis_effective_n": gate.measured_basis_effective_n,
    }
    # F311 / CL-1360 (2026-12-24, A1): ARCH-06 section 39 T10 and Fix 4 section 4.2 - a raw count
    # is never written without its effective count and the deflation it rests on. Raised BEFORE
    # anything is serialised, so a refused run writes no file (`write_gate_run_artifact`).
    require_effective_sample(gate_block, where=f"gate run {run_date}",
                             basis_keys=GATE_BASIS_KEYS)

    return {
        "schema": ARTIFACT_SCHEMA,
        # ADDITIVE, and the schema is deliberately NOT bumped — see
        # ARTIFACT_SCHEMA above: bump when a field's MEANING changes, never on
        # an addition. Nothing in `scenarios`, `gate` or `floor` is touched,
        # and no criterion reads this block.
        "declines": declines_block(outcomes),
        "run_date": run_date,
        "gate": gate_block,
        # Hoisted out of `scenarios` deliberately. This is the list the port
        # reduced to a count, and burying it inside a 77-element array would
        # reproduce the defect one level down.
        "floor": {
            "threshold": PER_SCENARIO_FLOOR,
            "below": sorted(s.scenario_id for s in gate.scenarios
                            if s.below_floor),
        },
        "determinism": None if demonstration is None else {
            "all_deterministic": demonstration.all_deterministic,
            "non_deterministic": list(demonstration.non_deterministic),
            "run_counts": dict(demonstration.run_counts),
            "summary": demonstration.summary(),
        },
        "clustering_review": None if review is None else {
            "triggered": review.triggered,
            "status": review.status,
            "concentration": review.concentration,
            "affected_families": list(review.affected_families),
            "blocking_families": list(review.blocking_families),
            "dependencies_known": review.dependencies_known,
            "summary": review.summary(),
        },
        "scenarios": scenarios,
    }


def write_gate_run_artifact(gate, outcomes=(), demonstration=None, *,
                            run_date: str, root=None, directory=None) -> Path:
    """Serialise the run and return where it landed. Written whole through
    `durable_replace.write_text` (F53 / CL-747: a scheduled run can be killed
    mid-write, and a torn run would read as a reader error)."""
    from adaptive_apex.runtime.durable_replace import write_text
    path = artifact_path(run_date, root=root, directory=directory)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = gate_run_artifact(gate, outcomes, demonstration,
                                run_date=run_date)
    write_text(str(path), json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
               encoding="utf-8")
    return path
