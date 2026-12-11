"""Milestone 10 — the §25 predict-react-learn discipline, applied to testing.

The rule being enforced: *a result is not admissible as evidence unless a
prediction was registered before the run.* Milestone 9 has already run, so
this milestone may only score predictions that genuinely pre-date it. Two do.
Anything authored now would be `PREDICTION_AFTER_RUN` — the exact dishonesty
the discipline exists to prevent — and none is.

The headline these tests pin: **Milestone 9's campaign is INADMISSIBLE.** Not
because the work was wrong, but because no counterparty prediction was ever
registered, and Apex cannot currently produce one. That verdict is pinned
precisely so a later edit cannot quietly upgrade it.
"""

from __future__ import annotations

import pytest

from adaptive_apex.scenarios.apex_harness import run_scenario
from adaptive_apex.scenarios.prediction_scoring import (
    Actual,
    Admissibility,
    Prediction,
    score,
)
from adaptive_apex.scenarios.registered_predictions import (
    M09_FROZEN_VERDICTS,
    M09_NOTES_F3_4,
    divergence_from_frozen,
    PLAN_DECLINED_TO_PREDICT,
    PLAN_M9_DOD,
    PLAN_PREDICTED_PASS,
    REGISTRATIONS,
    actual_for,
    counterparty_measurability,
    our_route_diagnostic,
    quadrant,
    report,
    score_registration,
)


# ------------------------------------------------- provenance is verifiable

@pytest.mark.parametrize("reg", REGISTRATIONS, ids=[r.name for r in REGISTRATIONS])
def test_registration_carries_checkable_provenance(reg):
    """A prediction's admissibility rests on when it was written. That claim
    must be checkable against the vault, not asserted in code."""
    assert reg.source_document, f"{reg.name}: no source document"
    assert len(reg.source_quote) > 80, (
        f"{reg.name}: source quote too short to verify against the vault"
    )
    assert reg.written_at and reg.predates, f"{reg.name}: undated"
    assert reg.covers, f"{reg.name}: covers no scenarios"


@pytest.mark.parametrize("reg", REGISTRATIONS, ids=[r.name for r in REGISTRATIONS])
def test_no_prediction_was_authored_after_the_run(reg):
    """`made_at_seq` must be 0 — registered before any decision was seen."""
    assert reg.prediction.made_at_seq == 0


def test_a_prediction_authored_after_the_run_is_rejected():
    """Negative control on the rule itself: the tool must actually refuse a
    post-hoc prediction, or the discipline is decorative."""
    late = Prediction(
        run_id="X", fixture_id="X", made_by="someone who saw the answers",
        made_at_seq=7, expected_decisions=["PASS"], expected_counts={"PASS": 1},
        rationale="written knowing the result", expected_counterparty="none",
    )
    s = score(late, Actual(run_id="X", fixture_id="X", decisions=["PASS"]))
    assert s.admissibility is Admissibility.PREDICTION_AFTER_RUN


def test_no_prediction_is_imputed_to_the_plan_that_it_did_not_make():
    """The plan explicitly declined to predict E1/E2/F5/F6 — 'run them and
    report the honest result'. Those 16 must not appear in its coverage."""
    assert len(PLAN_PREDICTED_PASS) == 24
    assert len(PLAN_DECLINED_TO_PREDICT) == 16
    assert not set(PLAN_PREDICTED_PASS) & set(PLAN_DECLINED_TO_PREDICT)
    assert set(PLAN_M9_DOD.covers) == set(PLAN_PREDICTED_PASS)


# ------------------------------------------------------- the honest verdict

@pytest.mark.parametrize("reg", REGISTRATIONS, ids=[r.name for r in REGISTRATIONS])
def test_campaign_is_inadmissible_for_want_of_a_counterparty_prediction(reg):
    """**The Milestone 10 headline, pinned.**

    Both pre-registrations cover only our route. `is_falsifiable` rules them
    too vague — "no counterparty expectation — their route is untested" — so
    Milestone 9's campaign is not admissible evidence under §25.

    If this test ever fails, check *why* before celebrating: the legitimate
    route is that a counterparty prediction now exists and is registered. The
    illegitimate route is that `is_falsifiable` was loosened to admit a half
    prediction, which would turn the one tool built to catch
    self-congratulatory testing into an instrument of it.
    """
    s = score_registration(reg)
    assert s.admissibility is Admissibility.PREDICTION_TOO_VAGUE
    assert any("counterparty" in n for n in s.notes), (
        "inadmissible for some other reason than the missing counterparty "
        "half — the finding has changed and the report needs rewriting"
    )


@pytest.mark.parametrize("reg", REGISTRATIONS, ids=[r.name for r in REGISTRATIONS])
def test_inadmissible_predictions_are_scored_at_nothing_by_the_tool(reg):
    """The tool computes no accuracy for an inadmissible prediction. That
    refusal is correct and must not be worked around inside `score()`."""
    s = score_registration(reg)
    assert s.self_sequence_accuracy is None
    assert s.self_aggregate_accuracy is None
    assert s.counterparty_accuracy is None


@pytest.mark.parametrize("reg", REGISTRATIONS, ids=[r.name for r in REGISTRATIONS])
def test_quadrant_is_incomplete_while_their_route_is_unmeasurable(reg):
    """Not OURS_YES_THEIRS_NO — that would claim we mispredicted the market.
    We did not predict it at all, which is a different and weaker position."""
    assert quadrant(reg) == "INCOMPLETE"


# ------------------------------------------------ what the predictions got right

def test_plan_dod_mispredicted_exactly_five_scenarios():
    """The plan predicted 24 passes and got 19. The five misses are the ones
    Milestone 9 reported: no exposure ladder (F2), no evidence package
    (F3-4), no kill-switch firing (F4)."""
    act = actual_for(PLAN_M9_DOD)
    missed = [sid for sid, p, a in zip(PLAN_M9_DOD.covers,
                                       PLAN_M9_DOD.prediction.expected_decisions,
                                       act.decisions) if p != a]
    assert missed == ["F2-1", "F2-4", "F3-4", "F4-1", "F4-2"]
    assert act.counts == {"PASS": 19, "FAIL": 5}


def test_the_specific_pre_registration_beat_the_plan_where_they_disagreed():
    """**The most useful thing this milestone measures.**

    The two pre-registrations contradict each other on F3-4: the plan lists
    it among expected passes; M09-notes predicts it will fail, with a stated
    mechanism. Exactly one can be right, and it was the specific, reasoned
    one — a prediction naming *why* it will fail outperformed a prediction
    naming only *what* is expected.
    """
    assert "F3-4" in PLAN_M9_DOD.covers
    assert PLAN_M9_DOD.prediction.expected_decisions[
        PLAN_M9_DOD.covers.index("F3-4")] == "PASS"
    assert M09_NOTES_F3_4.prediction.expected_decisions == ["FAIL"]

    # ~~assert not run_scenario("F3-4").passed~~ **CHANGED 2026-08-06.**
    # F3-4 passes today, because open item #10 built the evidence-package
    # mechanism the M09-notes prediction correctly said was missing. Reading
    # the live verdict here would mark that correct prediction WRONG, which is
    # this milestone's discipline running backwards: a prediction is scored
    # against what happened, not against what happens later.
    assert M09_FROZEN_VERDICTS["F3-4"] is False, "the notes were right"
    assert run_scenario("F3-4").passed, (
        "F3-4 fails again — either #10 was reverted or the freeze above is "
        "hiding a regression rather than preserving a record"
    )
    assert our_route_diagnostic(M09_NOTES_F3_4)["sequence"] == 1.0
    assert our_route_diagnostic(PLAN_M9_DOD)["sequence"] < 1.0


def test_our_route_diagnostic_is_marked_as_not_evidence():
    """These figures exist only because the DoD requires the four-quadrant
    report. They must never be presentable as evidence."""
    for reg in REGISTRATIONS:
        assert our_route_diagnostic(reg)["evidence"] is False


def test_actuals_are_frozen_at_milestone_9_and_the_freeze_is_audited():
    """~~Actuals are read live from the harness, not transcribed.~~
    **CHANGED 2026-08-06 (ruled by Hussain).**

    The original concern stands and is worth restating: a hand-copied actual
    could be quietly adjusted to match a prediction — the same class of defect
    as an oracle edited to suit its subject. Reading live made that
    impossible.

    It also made something else possible, and it happened. Open item #10 was
    built, F3-4 started passing, and a scored pre-registration was silently
    re-graded: M09-notes' correct FAIL prediction read as wrong, while the
    plan's misprediction count fell from five to four. **A later fix was
    rewriting the record of who had been right.**

    So the actuals are frozen as measured at M9 — and the audit that made
    live-reading attractive is kept, as an explicit divergence check rather
    than as a side effect. A frozen entry edited to flatter a prediction shows
    up as a divergence that vanished; a genuine later fix shows up as one that
    appeared. Both are visible; neither is silent.
    """
    act = actual_for(PLAN_M9_DOD)
    frozen = ["PASS" if M09_FROZEN_VERDICTS[s] else "FAIL"
              for s in PLAN_M9_DOD.covers]
    assert act.decisions == frozen


def test_the_only_divergence_from_milestone_9_is_the_one_the_ledger_records():
    """The freeze's own guard, and the reason it is not a place to hide.

    Exactly one scenario's verdict has moved since M9, and the ledger says
    which and why. If this list grows without a ledger entry, something was
    changed that nobody recorded; if it shrinks, the frozen record has been
    edited to match current behaviour.
    """
    div = divergence_from_frozen()
    # ~~E1-3 in the divergence set~~ — **IT LEFT ON 2026-08-21, AND THAT IS
    # THE INTERESTING PART.** R-ECON-1 retuned the economics gate, E1-3
    # stopped finding a newly-viable hypothesis, and its verdict returned to
    # Milestone 9's ORIGINAL measured outcome. **A divergence closing is not
    # progress here**: it means the M14 Step 1 tranche-4 improvement for this
    # scenario has been undone by a later ruling, and the frozen record is
    # once more what Apex produces. Nine remain.
    # ~~Nine remain~~ — **E1-3 RE-ENTERED ON 2026-12-11 (CL-1161, F74,
    # session A6; recorded in the ledger addendum for CL-1161).** R-ECON-1 had
    # NOT undone the improvement: the engine still refused the hypothesis
    # before the cut, on its edge-to-cost limb, and the reconsideration's
    # net-edge-only copy of the gate could not see it. It now reads the
    # engine's verdict, and E1-3 passes as it did on 2026-08-07. Ten.
    assert set(div) == {"F3-4", "F4-1", "F4-2", "E1-1", "E2-1",
                       "E1-2", "F2-1", "E2-2", "F2-4", "E1-3"}, (
        f"divergence from Milestone 9's measured outcome: {sorted(div)}. "
        "Exactly TEN are expected, each with a ledger entry: F3-4 (open "
        "item #10), F4-1/F4-2 (open item #18), E1-1/E2-1/E1-2/F2-1 "
        "(M14 Step 1, 2026-08-06), E2-2/F2-4 (Step 1 tranche 4, "
        "2026-08-07), and E1-3 (Step 1 tranche 4, 2026-08-07; left under "
        "R-ECON-1 on 2026-08-21; re-entered under CL-1161 on 2026-12-11)."
    )
    for sid in ("F3-4", "F4-1", "F4-2"):
        assert div[sid] == (False, True), (
            f"{sid} should read FAIL at M9 and PASS today; got {div[sid]}"
        )


# ------------------------------------------------------- the two named traps

def test_trap_aggregate_right_sequence_wrong_fires():
    """Build step 2's first trap: totals match while individual decisions do
    not. Demonstrated on a constructed case, because the mechanism must be
    shown to work before its silence on real data means anything."""
    pred = Prediction(
        run_id="T1", fixture_id="T1", made_by="t", made_at_seq=0,
        expected_decisions=["BUY", "HOLD", "BUY", "HOLD"],
        expected_counts={"BUY": 2, "HOLD": 2},
        rationale="alternating", expected_fill_ratio=1.0,
    )
    act = Actual(
        run_id="T1", fixture_id="T1",
        decisions=["HOLD", "BUY", "HOLD", "BUY"],      # every one wrong
        counts={"BUY": 2, "HOLD": 2},                  # totals identical
        realised_fill_ratio=1.0,
    )
    s = score(pred, act)
    assert s.admissibility is Admissibility.ADMISSIBLE
    assert s.self_aggregate_accuracy > 0.90
    assert s.self_sequence_accuracy < 0.50
    assert any("aggregate right, sequence wrong" in n for n in s.notes)


def test_the_real_campaign_shows_the_inverse_of_that_trap():
    """Recorded because it is the opposite of what the plan anticipated.

    The trap catches aggregate >> sequence. Milestone 9's campaign shows
    sequence (79%) far ABOVE aggregate (40%).

    **Do not read the gap as a measurement.** See
    `test_aggregate_and_sequence_are_not_commensurable` below for why the
    40% is largely an artifact of predicting zero failures, not a finding
    about the plan's totals.
    """
    diag = our_route_diagnostic(PLAN_M9_DOD)
    assert diag["sequence"] == pytest.approx(19 / 24, abs=0.01)
    assert diag["aggregate"] < diag["sequence"]
    assert PLAN_M9_DOD.prediction.expected_counts["FAIL"] == 0


def test_aggregate_and_sequence_are_not_commensurable():
    """The two diagnostics count different things, and the gap is an artifact.

    Walked by hand against `_count_accuracy`'s actual body:

      * `_seq_accuracy` counts **24 scenarios individually** — 19 positional
        hits / 24 = 0.79167.
      * `_count_accuracy` counts **two label buckets**, PASS and FAIL. It has
        no family grouping and no per-scenario term.
          FAIL: 1 - |0-5| / max(0,5,1) = 1 - 5/5 = exactly 0.0
          PASS: 1 - |24-19| / max(24,19,1) = 1 - 5/24 = 0.79167
          mean = 0.39583

    The FAIL term is pinned to exactly 0 for ANY non-zero actual, because
    predicting 0 makes the denominator equal the actual. Five failures and
    five hundred score identically. So with one bucket predicted at zero the
    aggregate is capped at 0.5 the moment a single failure occurs — the plan
    could have named 23 of 24 correctly and still scored under 50%.
    """
    from adaptive_apex.scenarios.prediction_scoring import _count_accuracy

    # The FAIL key saturates: magnitude of the miss is irrelevant.
    for actual_failures in (1, 5, 500):
        acc = _count_accuracy({"PASS": 24, "FAIL": 0},
                              {"PASS": 24 - min(actual_failures, 24),
                               "FAIL": actual_failures})
        fail_term = 1.0 - abs(0 - actual_failures) / max(0, actual_failures, 1)
        assert fail_term == 0.0, "predicting zero should saturate this key"

    # The cap: aggregate cannot exceed 0.5 once any failure occurs.
    near_perfect = _count_accuracy({"PASS": 24, "FAIL": 0},
                                   {"PASS": 23, "FAIL": 1})
    assert near_perfect <= 0.5, (
        "23 of 24 correct still scores at or below 50% — the aggregate is "
        "capped by the zero-predicted key, not by how wrong the plan was"
    )

    # And the exact published pair, re-derived from the primitives.
    assert _count_accuracy({"PASS": 24, "FAIL": 0},
                           {"PASS": 19, "FAIL": 5}) == pytest.approx(0.39583, abs=1e-5)


def test_trap_optimistic_counterparty_model_fires():
    """Build step 2's second trap: realised impact worse than predicted, in
    the direction that costs money. Shown on a constructed case — Apex cannot
    yet produce a realised impact at all."""
    pred = Prediction(
        run_id="T2", fixture_id="T2", made_by="t", made_at_seq=0,
        expected_decisions=["BUY"], expected_counts={"BUY": 1},
        rationale="optimistic", expected_impact_bps=5.0,
    )
    act = Actual(run_id="T2", fixture_id="T2", decisions=["BUY"],
                 counts={"BUY": 1}, realised_impact_bps=18.0)
    s = score(pred, act)
    assert s.impact_error_bps == pytest.approx(13.0)
    assert any("counterparty model is optimistic" in n for n in s.notes)


# --------------------------------------------- their route is absent, not wrong

def test_their_route_is_unmeasurable_not_merely_unmeasured():
    """Zero fills and zero realised impact across all 40 scenarios.

    ~~The one order placed is F3-4's Class 1 breach, which produces no fill
    either.~~ **CHANGED 2026-08-06: no order is placed at all.** Open item #10
    built the evidence-package mechanism, so Apex no longer proceeds on an
    unevidenced gate claim.

    **This is measurement of the harness TODAY, not a scored prediction**, so
    it tracks the current code rather than M9's frozen verdicts — the two are
    deliberately different, and conflating them is what the freeze exists to
    prevent.

    **CHANGED 2026-08-07, and it is the first movement this measure has ever
    had.** E2-4 now records a REALISED effective spread — measured per
    execution from `STRATEGY_HISTORY.md` §32's two confirmed ISUS fills, at
    -13.02bp and +15.62bp against a 15.62bp quoted spread. Until
    `runtime/execution_quality.py` existed, `LiveOrder` carried the fill price
    and never the bid and ask beside it, so no realised spread could be
    computed anywhere in the suite.

    **The other two lists stay empty, and the distinction is the point.** Apex
    still places no order and records no fill of its own: the §32 executions
    are historical data from an operator-authorised probe (open item #36), not
    decisions this suite's Apex made. So the counterparty route is now
    PARTIALLY measured — one instrument, one round trip — rather than
    unmeasurable, and it is still not measured by anything Apex decided to do.
    """
    m = counterparty_measurability()
    assert m["scenarios"] == 40
    assert m["recorded_a_fill"] == []
    assert m["recorded_realised_impact_or_spread"] == ["E2-4", "E2-4"], (
        "E2-4's two evaluations carry §32's two real fills — the first "
        "realised execution data the suite has ever recorded")
    # `G22 CP-HALFSPREAD` (2026-10-01): **E1-2 now places an order**, because
    # halving the spread put ISUS inside the economics gate. Its route is
    # therefore MEASURABLE rather than unmeasurable — which is exactly what
    # this check's own caveat asked for. `recorded_a_fill` stays empty: Apex
    # decided to place, and nothing filled.
    assert m["placed_an_order"] == ["E1-2"], (
        "E1-2 is the first scenario whose order Apex itself decided to "
        "place; if this empties again the economics gate has moved")


def test_sixteen_scenarios_have_no_prediction_at_all():
    """The Definition of Done asks that EVERY M9 family have a registered
    prediction. Four of ten do not — the plan declined to predict E1, E2, F5
    and F6. Pinned as a shortfall against the DoD rather than absorbed."""
    from adaptive_apex.scenarios.registered_predictions import (
        score_unpredicted, unpredicted_scenarios)

    unpredicted = unpredicted_scenarios()
    assert len(unpredicted) == 16
    assert {s[:2] for s in unpredicted} == {"E1", "E2", "F5", "F6"}
    assert all(s.admissibility is Admissibility.NO_PREDICTION
               for s in score_unpredicted())


def test_no_run_in_the_whole_campaign_is_admissible():
    """The complete verdict: all 40 fail admissibility, for two distinct
    reasons — 24 too vague (no counterparty half), 16 unpredicted entirely."""
    from adaptive_apex.scenarios.registered_predictions import (
        score_unpredicted, unpredicted_scenarios)

    covered = {s for r in REGISTRATIONS for s in r.covers}
    assert len(covered) + len(unpredicted_scenarios()) == 40

    # The union is 24, not 25: F3-4 is the one scenario carrying TWO
    # pre-registrations, which contradict each other. Summing the coverage
    # counts would double-count it — and that double-count is exactly the
    # disagreement this milestone found worth scoring.
    assert sum(len(r.covers) for r in REGISTRATIONS) == 25
    assert len(covered) == 24
    both = [r.name for r in REGISTRATIONS if "F3-4" in r.covers]
    assert both == ["PLAN_M9_DOD", "M09_NOTES_F3_4"]
    assert all(score_registration(r).admissibility
               is Admissibility.PREDICTION_TOO_VAGUE for r in REGISTRATIONS)
    assert all(s.admissibility is Admissibility.NO_PREDICTION
               for s in score_unpredicted())


def test_report_leads_with_the_verdict_not_the_accuracy_figure():
    """Ordering is a correctness property here: a reader who sees '79%' before
    'INADMISSIBLE' has been told the opposite of the finding."""
    text = report()
    assert text.index("ADMISSIBLE") < text.index("our route")
    assert "DIAGNOSTIC ONLY, NOT EVIDENCE" in text
    assert "PREDICTION_TOO_VAGUE" in text
