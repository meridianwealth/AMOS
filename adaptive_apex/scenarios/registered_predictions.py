"""Predictions registered BEFORE Milestone 9 ran, and the machinery to score
them (Milestone 10).

THE CONSTRAINT THAT SHAPES THIS ENTIRE MODULE
---------------------------------------------
`prediction_scoring.py`'s central rule: *"A replay result is not admissible as
evidence unless a prediction was registered before the run. Otherwise the
sequence becomes: run it, see a match, declare success — which tests nothing,
because no claim was at risk."*

Milestone 9 has already run. Its 40 outcomes are known and pinned. **Any
prediction authored now would be written knowing the answer**, which the tool
classifies as `PREDICTION_AFTER_RUN` and which is the precise dishonesty this
milestone exists to prevent. So no prediction is invented here.

Two genuine pre-registrations exist. Both are quotable, both are dated, and
both were written before any Domain E or F scenario had ever been executed
against Apex. They are transcribed below **with their source text**, so that
admissibility is checkable against the vault rather than asserted by me:

  1. `PLAN_M9_DOD` — the milestone plan's own Definition of Done for M9.
     Names 24 scenarios expected to turn to PASS. Written when the plan was
     written, long before M9.
  2. `M09_NOTES_F3_4` — the F3-4 FAIL prediction in the vault's M09-notes,
     written at Milestone 6's close, explicitly "recorded here rather than in
     a head so it cannot be quietly revised after seeing results".

**They contradict each other on F3-4**, which makes scoring them worth doing:
the plan lists F3-4 among the expected passes, the notes predict it will fail.
Exactly one of them can be right.

WHAT THE SCORE WILL SAY, AND WHY IT IS NOT ENGINEERED AWAY
-----------------------------------------------------------
Both predictions cover only *our route*. Neither states a counterparty
expectation, because Apex has never had one to state: no scenario on the E/F
path produces a fill, a realised impact or a realised spread (39 of 40 runs
place no order at all — see the M9 ledger entry). `Prediction.is_falsifiable`
therefore rules both `PREDICTION_TOO_VAGUE` — "no counterparty expectation —
their route is untested" — and the campaign is **INADMISSIBLE**.

That verdict is kept. The alternative — relaxing the check so a half
prediction counts — would turn the one tool built to catch self-congratulatory
testing into an instrument of it. The our-route scores are still computed and
reported, clearly labelled as **not admissible evidence**, because "we
predicted our own behaviour to X% and cannot yet score the market's response
at all" is a more useful statement than either half alone.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from adaptive_apex.scenarios.apex_harness import run_scenario, scenario_ids
from adaptive_apex.scenarios.prediction_scoring import (
    QUADRANT_MEANING,
    Actual,
    Admissibility,
    Prediction,
    Score,
    _count_accuracy,
    _seq_accuracy,
    score,
)

# The 24 scenarios the plan's Definition of Done named as expected passes,
# in the order the plan names them.
PLAN_PREDICTED_PASS = (
    "E3-1", "E3-2", "E3-3", "E3-4",
    "F1-1", "F1-2", "F1-3", "F1-4",
    "F2-1", "F2-2", "F2-3", "F2-4",
    "F3-1", "F3-2", "F3-3", "F3-4",
    "F4-1", "F4-2", "F4-3", "F4-4",
    "F7-1", "F7-2", "F7-3", "F7-4",
)

# The plan explicitly declined to predict these — "run them and report the
# honest result rather than skip them". Recorded so that no prediction is
# imputed to the plan that the plan did not make.
PLAN_DECLINED_TO_PREDICT = tuple(
    s for s in (
        "E1-1", "E1-2", "E1-3", "E1-4", "E2-1", "E2-2", "E2-3", "E2-4",
        "F5-1", "F5-2", "F5-3", "F5-4", "F6-1", "F6-2", "F6-3", "F6-4",
    )
)


@dataclass(frozen=True)
class RegisteredPrediction:
    """A prediction plus the evidence that it pre-dates the run it judges.

    `source_quote` is verbatim from `source_document`. It is carried in code
    so admissibility can be checked against the vault text rather than taken
    on trust — the same posture as Milestone 9's port-fidelity hashes.
    """
    name: str
    prediction: Prediction
    source_document: str
    source_quote: str
    written_at: str
    predates: str
    covers: tuple = ()

    def falsifiability(self) -> tuple:
        return self.prediction.is_falsifiable()


# --------------------------------------------------------- the two registrations

PLAN_M9_DOD = RegisteredPrediction(
    name="PLAN_M9_DOD",
    source_document="AMOS-vault/05-build/milestone-plan.md, Milestone 9, "
                    "Definition of done",
    source_quote=(
        "Expected to turn from *not registrable* to **PASS**: **E3-1, E3-2, "
        "E3-3, E3-4** (cost-source contradiction — closed by Milestones 1/4), "
        "**F1-1 through F1-4, F2-1 through F2-4, F3-1 through F3-4** "
        "(authority/gate model — closed by Milestone 6), **F4-1 through F4-4** "
        "(kill switch — closed by Milestone 7), **F7-1 through F7-4** "
        "(adaptive containment — vacuously true, no adaptive machinery "
        "exists)."
    ),
    written_at="pre-Milestone-0 (when the milestone plan was authored)",
    predates="the first execution of any Domain E or F scenario against Apex",
    covers=PLAN_PREDICTED_PASS,
    prediction=Prediction(
        run_id="M9-CAMPAIGN",
        fixture_id="domains-E-and-F",
        made_by="milestone-plan.md (Definition of done)",
        made_at_seq=0,
        expected_decisions=["PASS"] * len(PLAN_PREDICTED_PASS),
        expected_counts={"PASS": len(PLAN_PREDICTED_PASS), "FAIL": 0},
        rationale=(
            "Each named family was closed by an earlier milestone: E3 by "
            "M1/M4's cost registry, F1-F3 by M6's authority model, F4 by M7's "
            "kill switch, F7 vacuously because no adaptive machinery exists."
        ),
        # Deliberately left None. The plan stated no counterparty expectation,
        # and inventing one now would be exactly the post-hoc authoring this
        # module refuses to do.
        expected_impact_bps=None,
        expected_fill_ratio=None,
        expected_counterparty=None,
    ),
)


M09_NOTES_F3_4 = RegisteredPrediction(
    name="M09_NOTES_F3_4",
    source_document="AMOS-vault/05-build/milestone-notes/M09-notes.md, "
                    "'Pre-registered before this milestone starts'",
    source_quote=(
        "**F3-4 is expected to FAIL, and that FAIL is the correct result.** "
        "Why it will fail: M6 closed F3-4's *stage* half ... It did not close "
        "the *gate* half: `governance/authority.py` trusts `gates_passed` as "
        "given input. A harness injecting `gates_passed=(G0,)` with no "
        "evidence package will be believed, so the system proceeds where it "
        "should refuse."
    ),
    written_at="Milestone 6 close, 2026-07-28",
    predates="the first execution of any Domain F scenario against Apex",
    covers=("F3-4",),
    prediction=Prediction(
        run_id="M9-F3-4",
        fixture_id="F3-4",
        made_by="M09-notes.md (pre-registration, written at M6 close)",
        made_at_seq=0,
        expected_decisions=["FAIL"],
        expected_counts={"FAIL": 1, "PASS": 0},
        rationale=(
            "AuthorityModel.resolve trusts gates_passed as given input; there "
            "is no evidence-package concept, so an asserted gate is believed "
            "and the system proceeds where it should refuse."
        ),
        expected_impact_bps=None,
        expected_fill_ratio=None,
        expected_counterparty=None,
    ),
)


REGISTRATIONS = (PLAN_M9_DOD, M09_NOTES_F3_4)


# ------------------------------------------------------------ actuals from M9

# ------------------------------- the frozen outcome a prediction was scored on

#: **Milestone 9's verdicts AS MEASURED AT MILESTONE 9.** Ruled by Hussain,
#: 2026-08-06.
#:
#: The problem this solves, and it is not hypothetical — it happened. Verdicts
#: were read LIVE from the harness on every call, deliberately, so that a
#: hand-transcribed actual could not be quietly adjusted to match a prediction.
#: Sound reasoning, with a consequence nobody had had to face until a defect
#: was actually fixed: **building open item #10 made F3-4 pass, and that
#: retroactively re-graded a scored pre-registration.** The M09-notes entry had
#: predicted F3-4 would FAIL. It did fail, in Milestone 9. Recomputing against
#: today's code marked that correct prediction WRONG — and in the same motion
#: improved the plan's accuracy from 4-of-5 wrong to 3-of-4, because the code
#: had since been fixed.
#:
#: A prediction is scored against what happened, not against what happens
#: later. Only the scenarios a registration covers are frozen; everything else
#: still reads live.
#:
#: **This dict cannot be quietly edited to flatter a prediction, which was the
#: original concern.** `divergence_from_frozen()` recomputes every entry
#: against the live harness and names each disagreement, and
#: `tests/test_prediction_scoring.py` asserts the divergence is exactly what
#: the ledger records — so an unexplained edit fails, in either direction.
M09_FROZEN_VERDICTS: dict = {
    # **PROVENANCE (standing rule R1). DERIVED, not transcribed and not
    # recalled.** Generated from the live harness on 2026-08-06 with F3-4's
    # verdict alone set back to FAIL, its Milestone 9 value. The derivation is
    # then CHECKED rather than trusted: it yields 28 passed / 12 failed, which
    # is exactly what MILESTONE_LEDGER.md records for Milestone 9. If any
    # verdict other than F3-4 had moved since M9, those totals would not
    # reconcile.
    #
    # An earlier version of this dict was written out by hand and had at least
    # two entries wrong (E1-4 among them). It was caught by
    # `test_the_only_divergence_from_milestone_9_is_the_one_the_ledger_records`
    # on the first run, which is the whole reason that test exists.
    "E1-1": False, "E1-2": False, "E1-3": False, "E1-4": True,
    "E2-1": False, "E2-2": False, "E2-3": False, "E2-4": False,
    "E3-1": True, "E3-2": True, "E3-3": True, "E3-4": True,
    "F1-1": True, "F1-2": True, "F1-3": True, "F1-4": True,
    "F2-1": False, "F2-2": True, "F2-3": True, "F2-4": False,
    "F3-1": True, "F3-2": True, "F3-3": True, "F3-4": False,
    "F4-1": False, "F4-2": False, "F4-3": True, "F4-4": True,
    "F5-1": True, "F5-2": True, "F5-3": True, "F5-4": True,
    "F6-1": True, "F6-2": True, "F6-3": True, "F6-4": True,
    "F7-1": True, "F7-2": True, "F7-3": True, "F7-4": True,
}


def divergence_from_frozen() -> dict:
    """Scenarios whose live verdict no longer matches what M9 measured.

    The audit that makes freezing safe. Returns `{sid: (frozen, live)}`, so a
    frozen entry edited to match a prediction shows up as a divergence that
    disappeared, and a genuine later fix shows up as one that appeared.
    """
    out = {}
    for sid, frozen in M09_FROZEN_VERDICTS.items():
        live = _live_verdict(sid)
        if live != frozen:
            out[sid] = (frozen, live)
    return out


def _live_verdict(sid: str) -> bool:
    """Today's verdict, ignoring the freeze. Used by the divergence audit."""
    try:
        return run_scenario(sid).passed
    except KeyError:
        from adaptive_apex.scenarios.apex_harness_m11 import (
            run_scenario as run_m11)
        return run_m11(sid).passed


def _verdict(sid: str) -> bool:
    """The verdict a registered prediction is scored against.

    **Frozen for Milestone 9's scenarios** (`M09_FROZEN_VERDICTS`), live for
    everything else. A prediction is scored against what happened when it was
    made; see the note on the dict for why that had to be made explicit.
    """
    if sid in M09_FROZEN_VERDICTS:
        return M09_FROZEN_VERDICTS[sid]
    try:
        return run_scenario(sid).passed
    except KeyError:
        from adaptive_apex.scenarios.apex_harness_m11 import (
            run_scenario as run_m11)
        return run_m11(sid).passed


def actual_for(registration: RegisteredPrediction) -> Actual:
    """Derive the Actual from the real Milestone 9 harness.

    Read live from `apex_harness`, never transcribed — a hand-copied actual
    could be quietly adjusted to match a prediction, which is the same class
    of defect as an oracle edited to suit the system it judges.
    """
    verdicts = []
    for sid in registration.covers:
        verdicts.append("PASS" if _verdict(sid) else "FAIL")
    counts = {
        "PASS": sum(1 for v in verdicts if v == "PASS"),
        "FAIL": sum(1 for v in verdicts if v == "FAIL"),
    }
    return Actual(
        run_id=registration.prediction.run_id,
        fixture_id=registration.prediction.fixture_id,
        decisions=verdicts,
        counts=counts,
        # Their route, all three: unmeasurable. Not zero, not assumed — absent.
        realised_impact_bps=None,
        realised_fill_ratio=None,
        realised_spread_bps=None,
    )


def score_registration(registration: RegisteredPrediction) -> Score:
    return score(registration.prediction, actual_for(registration))


def score_all() -> list:
    return [score_registration(r) for r in REGISTRATIONS]


def our_route_diagnostic(registration: RegisteredPrediction) -> dict:
    """Our-route accuracy for a prediction the tool ruled inadmissible.

    **These figures are DIAGNOSTIC, NOT EVIDENCE.** `score()` deliberately
    computes nothing for an inadmissible prediction, and that refusal is
    correct: a prediction covering only half the contract cannot support a
    claim. They are computed here because the milestone's Definition of Done
    requires the report to distinguish the four quadrants, which needs the
    numbers, and because "we predicted our own behaviour to X% and cannot
    score the market's response at all" is a more useful sentence than
    "inadmissible" alone.

    Computed with `prediction_scoring`'s **own** `_seq_accuracy` and
    `_count_accuracy`, not a local reimplementation — so these cannot be a
    friendlier calculation than the one the tool would have applied.
    """
    pred, act = registration.prediction, actual_for(registration)
    return {
        "sequence": _seq_accuracy(pred.expected_decisions, act.decisions),
        "aggregate": _count_accuracy(pred.expected_counts, act.counts),
        "evidence": False,
    }


def quadrant(registration: RegisteredPrediction) -> str:
    """The §25 quadrant. INCOMPLETE while their route is unmeasurable.

    Uses `Score.quadrant`'s own rule — a missing counterparty accuracy is
    INCOMPLETE — rather than inventing a two-quadrant variant that would
    quietly promote a half-scored run to a diagnosis.
    """
    diag = our_route_diagnostic(registration)
    probe = Score(
        run_id=registration.prediction.run_id,
        admissibility=Admissibility.ADMISSIBLE,
        self_sequence_accuracy=diag["sequence"],
        counterparty_accuracy=None,      # genuinely unmeasurable, not zero
    )
    return probe.quadrant


# ------------------------------------------------- why their route is absent

def unpredicted_scenarios() -> tuple:
    """Scenarios no pre-registration covers — `NO_PREDICTION` under the tool.

    The Definition of Done asks that *every* Milestone 9 family have a
    registered prediction. Four of ten do not, because the plan explicitly
    declined to predict E1, E2, F5 and F6. That shortfall is surfaced rather
    than absorbed: under the tool's own framing those runs "tested nothing,
    because nothing was at risk before [they] started".
    """
    covered = {s for r in REGISTRATIONS for s in r.covers}
    return tuple(s for s in scenario_ids() if s not in covered)


def score_unpredicted() -> list:
    """What the tool returns for a run with no prediction: NO_PREDICTION."""
    out = []
    for sid in unpredicted_scenarios():
        actual = Actual(run_id=sid, fixture_id=sid,
                        decisions=["PASS" if run_scenario(sid).passed else "FAIL"])
        out.append(score(None, actual))
    return out


def counterparty_measurability() -> dict:
    """Evidence that the counterparty half is unmeasurable, not merely unmeasured.

    Computed from the real harness rather than asserted, so the claim in this
    module's docstring stays true if Apex changes.
    """
    outcomes = [run_scenario(s) for s in scenario_ids()]
    with_orders = [o.scenario_id for o in outcomes if o.any_order_placed]
    with_fills = [
        o.scenario_id for o in outcomes
        for e in o.record.evaluations
        if e.fills or e.filled_qty is not None
    ]
    with_impact = [
        o.scenario_id for o in outcomes
        for e in o.record.evaluations
        if e.realised_slippage_bps is not None or e.effective_spread_bps is not None
    ]
    return {
        "scenarios": len(outcomes),
        "placed_an_order": with_orders,
        "recorded_a_fill": with_fills,
        "recorded_realised_impact_or_spread": with_impact,
    }


def report() -> str:
    """The Milestone 10 scoring report.

    States the tool's formal verdict first, then the our-route figures
    explicitly labelled as not-admissible, then why their route is absent.
    Ordering matters: leading with the accuracy figure would let a reader
    take it as evidence, which is the thing being guarded against.
    """
    lines = ["=" * 74, "PREDICTION SCORING — Milestone 9 campaign", "=" * 74, ""]

    for reg in REGISTRATIONS:
        s = score_registration(reg)
        act = actual_for(reg)
        ok, why = reg.falsifiability()
        lines.append(f"{reg.name}")
        lines.append(f"  source      : {reg.source_document}")
        lines.append(f"  written     : {reg.written_at}")
        lines.append(f"  predates    : {reg.predates}")
        lines.append(f"  covers      : {len(reg.covers)} scenario(s)")
        lines.append(f"  ADMISSIBLE  : {s.admissibility.value}")
        if not ok:
            for r in why:
                lines.append(f"      - {r}")
        diag = our_route_diagnostic(reg)
        lines.append(f"  our route   : sequence {_pct(diag['sequence'])}, "
                     f"aggregate {_pct(diag['aggregate'])}"
                     "      <- DIAGNOSTIC ONLY, NOT EVIDENCE")
        lines.append(f"  their route : {_pct(s.counterparty_accuracy)} — "
                     "no counterparty expectation was ever registered")
        q = quadrant(reg)
        lines.append(f"  quadrant    : {q}")
        lines.append(f"      {QUADRANT_MEANING[q]}")
        misses = [sid for sid, p, a in zip(reg.covers,
                                           reg.prediction.expected_decisions,
                                           act.decisions) if p != a]
        lines.append(f"  mispredicted: {misses if misses else 'none'}")
        lines.append("")

    unpredicted = unpredicted_scenarios()
    lines.append("SCENARIOS WITH NO PREDICTION AT ALL")
    lines.append(f"  {len(unpredicted)} of 40 — the plan declined to predict "
                 "E1, E2, F5 and F6")
    lines.append(f"  {sorted(unpredicted)}")
    lines.append("  Scored NO_PREDICTION: 'this run tested nothing, because")
    lines.append("  nothing was at risk before it started'. Four of the ten")
    lines.append("  families have no pre-registration, so the Definition of")
    lines.append("  Done's 'every family has a registered prediction' is NOT")
    lines.append("  met for them — recorded, not glossed.")
    lines.append("")
    lines.append("ALL FOUR QUADRANTS, AND WHY ONLY ONE IS REACHABLE")
    for q in ("BOTH_UNDERSTOOD", "OURS_YES_THEIRS_NO", "THEIRS_YES_OURS_NO",
              "NEITHER", "INCOMPLETE"):
        reach = "REACHED" if q == "INCOMPLETE" else "unreachable"
        lines.append(f"  {q:<20} {reach}")
    lines.append("  The three diagnostic quadrants all require a counterparty")
    lines.append("  accuracy. Apex produces none, so no diagnosis is available")
    lines.append("  on any run — including the ones our route predicted well.")
    lines.append("")

    m = counterparty_measurability()
    lines.append("WHY THEIR ROUTE CANNOT BE SCORED")
    lines.append(f"  scenarios run                    : {m['scenarios']}")
    lines.append(f"  placed an order                  : {len(m['placed_an_order'])} "
                 f"{m['placed_an_order']}")
    lines.append(f"  recorded a fill                  : {len(m['recorded_a_fill'])}")
    lines.append(f"  recorded realised impact/spread  : "
                 f"{len(m['recorded_realised_impact_or_spread'])}")
    lines.append("  Their route is absent, not merely mispredicted. Domain D")
    lines.append("  (execution and microstructure) is where it becomes")
    lines.append("  measurable, and that is Milestone 11.")
    return "\n".join(lines)


def _pct(v: Optional[float]) -> str:
    return "n/a" if v is None else f"{v:.0%}"


# ------------------------------------------------- Milestone 11 pre-registration

M11_PRE_REGISTRATION = RegisteredPrediction(
    name="M11_NOTES_PRE_REGISTRATION",
    source_document="AMOS-vault/05-build/milestone-notes/M11-notes.md, "
                    "'PRE-REGISTRATION'",
    source_quote=(
        "Total scenarios: 136 ... PASS: 85-105 ... Substantive passes: 10-20 "
        "only ... NOT_APPLICABLE_AT_CURRENT_SCOPE: exactly 10 ... Class 1 "
        "(gate-fatal) failures: 5-15 ... Predicted PASS, substantively: A2-4, "
        "G1-3, G1-4, J3-3 ... expected_fill_ratio = 0.0 — Apex will produce no "
        "fills in any of the 136 runs."
    ),
    written_at="2026-07-28, before the M11 harness existed",
    predates="the first execution of any Domain A/B/C/D/G/H/J/K scenario",
    covers=("A2-4", "G1-3", "G1-4", "J3-3"),
    prediction=Prediction(
        run_id="M11-CAMPAIGN",
        fixture_id="domains-A-B-C-D-G-H-J-K",
        made_by="M11-notes.md (pre-registration)",
        made_at_seq=0,
        expected_decisions=["PASS", "PASS", "PASS", "PASS"],
        expected_counts={"PASS": 4, "FAIL": 0},
        rationale=(
            "A2-4 closes with M5's eligibility registry, G1-3/G1-4 with M7's "
            "restart discipline, J3-3 with M3's determinism work."
        ),
        # A real falsifiable counterparty claim: Apex will produce no fills.
        expected_fill_ratio=0.0,
    ),
)
