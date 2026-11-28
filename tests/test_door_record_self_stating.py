"""L05 `CR-DOOR-SELF-STATING` (faults CL-36 and CL-79, ledger addendum 589) —
a persisted G1 door record states the comparison that produced its verdict.

THE GAP THESE TESTS PIN. A door record carried (state, value, threshold,
reason) and not the COMPARISON, so where a door has more than one arm — KC1 and
KC2 have three each since addendum 130 — the recorded pair belonged to one arm
while the state came from another. Measured on 2026-10-05
(`scripts/measure_door_record.py`): 354 KC1 and 342 KC2 of the 2,192 judged
records carrying `g1_door_values` do not replay; 4,298 FAILED records carry a
reason saying "not evaluated"; 8,127 PASSED records carry no reason at all.

WHAT THE MECHANISM DOES THAT A CHECK DOES NOT REQUIRE. The nightly detector
(`adaptive_apex/health/door_records.py`, I17) INFERS each door's comparison
from the reading more of its rows satisfy, and names the door. These tests pin
the other half: the comparison is DECLARED by the owner at the moment it
decides, so (a) no consumer infers it, (b) two records of the same door from
different arms are distinguishable, which no majority-vote inference can do,
and (c) the record says whether it replays, by computing it.

NO VERDICT MOVES. `test_the_refactor_is_a_no_op_on_every_branch` holds the
decision against HEAD's own three `if` blocks, written out.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.research.robustness_gate import (
    COMPARISONS, DoorState, apply_comparison, assemble, door_records)
from adaptive_apex.strategy_testing import kill_criteria as kc


# ------------------------------------------------------- the record's grammar
def test_the_grammar_has_one_definition_and_refuses_an_undeclared_operator():
    for op, (v, t, want) in {">": (2, 1, True), ">=": (1, 1, True),
                             "<": (1, 2, True), "<=": (1, 1, True)}.items():
        assert op in COMPARISONS
        assert apply_comparison(op, v, t) is want
    assert apply_comparison(">", 1.0, 1.0) is False      # a tie fails a strict >
    with pytest.raises(ValueError) as e:
        apply_comparison("==", 1.0, 1.0)
    # a silent default would reintroduce the guess the grammar removes
    assert "undeclared comparison" in str(e.value)


# -------------------------------------------------- the KC doors' branch owner
def test_kc1_declares_its_three_arms_and_each_record_replays():
    ratio = kc.kc1_comparison(2.0, 1.0)
    assert (ratio.branch, ratio.comparison, ratio.value, ratio.threshold) == (
        kc.BRANCH_RATIO, ">", 2.0, kc.KC1_GATE)
    assert ratio.passed is True and ratio.scale == "ratio"

    # the arm addendum 130 added: a non-positive comparator is compared by
    # DIFFERENCE, and the recorded pair is the pair compared — not the ratio.
    crossed = kc.kc1_comparison(0.5, -2.0)
    assert crossed.branch == kc.BRANCH_SIGN_CROSSED
    assert (crossed.value, crossed.threshold, crossed.comparison) == (0.5, -2.0, ">")
    assert crossed.passed is True and crossed.scale == "return_over_maxdd"
    assert "DIFFERENCE" in crossed.reason and "addendum 130" in crossed.reason

    undefined = kc.kc1_comparison(None, 1.0)
    assert undefined.branch == kc.BRANCH_UNDEFINED
    assert undefined.comparison is None and undefined.passed is False
    assert "never defaulted to a pass" in undefined.reason

    for d in (ratio, crossed):
        assert (apply_comparison(d.comparison, d.value, d.threshold)
                is d.passed)


def test_the_sign_of_the_ratio_cannot_identify_the_arm():
    """THE 4% CASE, which is why the branch is declared and not inferred.

    Two negative legs give a POSITIVE ratio, so "a negative recorded value
    means the sign-crossed arm" is wrong — measured wrong on 14 of 354 KC1
    rows on 2026-10-05. Both rows below are sign-crossed; one reads positive.
    """
    both_negative = kc.kc1_comparison(-0.5, -2.0)
    one_negative = kc.kc1_comparison(0.5, -2.0)
    assert both_negative.branch == one_negative.branch == kc.BRANCH_SIGN_CROSSED
    assert (-0.5 / -2.0) > 0 and (0.5 / -2.0) < 0        # opposite ratio signs
    # and the naive marker would have put the first one in the ratio arm
    assert both_negative.passed is True                   # -0.5 > -2.0
    assert kc.kc1_comparison(-2.5, -2.0).passed is False  # -2.5 > -2.0


def test_kc2_keeps_the_ratio_scale_and_falls_back_to_the_exact_pair():
    pos = kc.kc2_comparison(0.30, 0.40)
    assert (pos.branch, pos.comparison, pos.scale) == (kc.BRANCH_RATIO, ">=",
                                                       "ratio")
    assert pos.threshold == kc.KC2_FLOOR and pos.passed is True

    # §6's ratified negative arm asks only that the strategy not lose money,
    # which the RATIO against 0.50 does not express at all.
    neg = kc.kc2_comparison(0.10, -0.40)
    assert neg.branch == kc.BRANCH_SIGN_CROSSED
    assert (neg.value, neg.threshold, neg.comparison) == (0.10, 0.0, ">=")
    assert neg.scale == "return" and neg.passed is True
    assert kc.kc2_comparison(-0.01, -0.40).passed is False

    flat = kc.kc2_comparison(0.10, 0.0)
    assert flat.branch == kc.BRANCH_COMPARATOR_FLAT
    assert flat.comparison is None and flat.passed is False


def test_kc3_records_the_pair_it_has_instead_of_two_nones():
    """2,169 of 2,192 records were uncomputable BY CONSTRUCTION while the pair
    sat on `KillCriteriaResult` unused."""
    d = kc.kc3_comparison(True, 0.40, 0.30)
    assert (d.branch, d.comparison, d.value, d.threshold) == (
        kc.BRANCH_RESTORED, ">=", 0.40, 0.30)
    assert d.passed is True
    assert kc.kc3_comparison(True, 0.20, 0.30).passed is False
    none = kc.kc3_comparison(False, None, 0.30)
    assert none.passed is None and none.comparison is None
    assert none.branch == kc.BRANCH_NO_EPISODE


# ------------------------------------------------- the refactor moves no verdict
def _world(drift: float, vol: float, n: int = 160, seed: int = 7):
    import random
    rng = random.Random(seed)
    closes = [100.0]
    for _ in range(n - 1):
        closes.append(max(0.01, closes[-1] * (1.0 + drift + rng.gauss(0, vol))))
    trades, bar = [], 1
    while bar < n - 2:
        ex = min(bar + rng.randrange(1, 10), n - 1)
        trades.append({"entry_bar_index": bar, "exit_bar_index": ex,
                       "entry_fill_price": closes[bar] * 1.001,
                       "exit_fill_price": closes[ex] * 0.999})
        bar = ex + rng.randrange(1, 12)
    return trades, closes


@pytest.mark.parametrize("drift,vol,seed", [
    (0.0020, 0.010, 1), (-0.0020, 0.010, 2), (0.0, 0.020, 3),
    (-0.0040, 0.025, 4), (0.0008, 0.004, 5), (0.0, 0.004, 6),
])
def test_the_refactor_is_a_no_op_on_every_branch(drift, vol, seed):
    """HEAD's own three `if` blocks, written out, against the branch owner.

    This is L03's shape: a consolidation PROVEN a no-op rather than asserted.
    The fuller proof over 200 random worlds is `scripts/mc_door_record.py`,
    whose `--plant-regrade-verdict` moves a verdict and is seen.
    """
    trades, closes = _world(drift, vol, seed=seed)
    r = kc.evaluate_kill_criteria(candidate="X", validator_asset="X.CC",
                                  trades=trades, closes=closes)
    s, b = r.strategy, r.buy_and_hold
    if s.return_over_max_dd is None or b.return_over_max_dd is None:
        want = (None, False, None)
    elif b.return_over_max_dd <= 0:
        ratio = s.return_over_max_dd / b.return_over_max_dd
        want = (ratio, s.return_over_max_dd > b.return_over_max_dd, None)
    else:
        ratio = s.return_over_max_dd / b.return_over_max_dd
        want = (ratio, ratio > kc.KC1_GATE, ratio >= kc.KC1_MULTIPLE)
    assert (r.kc1_ratio, r.kc1_pass, r.kc1_benchmark_met) == want

    if b.total_return == 0.0:
        want2 = (None, False)
    else:
        want2 = (s.total_return / b.total_return,
                 s.total_return >= kc.KC2_FLOOR * b.total_return
                 if b.total_return > 0 else s.total_return >= 0.0)
    assert (r.kc2_ratio, r.kc2_pass) == want2

    if not r.kc3_evaluated:
        assert r.kc3_pass is None
    else:
        assert r.kc3_pass == (
            r.kc3_stats is not None
            and r.kc3_stats.return_over_max_dd is not None
            and b.return_over_max_dd is not None
            and r.kc3_stats.return_over_max_dd >= b.return_over_max_dd)


# ------------------------------------------------------------- the serialisation
def _assembled(**kw):
    base = dict(observations=100, min_track_record=30.0, plateau_passed=True,
                median_lag_bars=1.0, median_hold_bars=5.0,
                resampled_p95_drawdown=0.10, drawdown_limit=0.12,
                cost_sr_per_year=0.2, family_cost_ceiling=0.5,
                kc1_pass=True, kc1_ratio=1.2, kc2_pass=True, kc2_ratio=0.8,
                kc3_pass=True)
    base.update(kw)
    return door_records(assemble(**base).doors)


def test_every_record_declares_a_comparison_a_branch_and_a_scale():
    rec = _assembled()
    for door, r in rec.items():
        assert set(r) >= {"state", "value", "threshold", "reason",
                          "comparison", "branch", "scale", "replays"}, door
        assert r["comparison"] is None or r["comparison"] in COMPARISONS, door
        assert str(r["branch"]).strip(), f"{door}: blank branch"
        assert str(r["reason"]).strip(), f"{door}: blank reason"


def test_replays_is_computed_and_distinguishes_cannot_from_disagrees():
    crossed = kc.kc1_comparison(0.5, -2.0)
    rec = _assembled(kc1_pass=crossed.passed, kc1_record=crossed.as_record())
    r = rec["kc1_risk_gate"]
    assert (r["value"], r["threshold"], r["comparison"]) == (0.5, -2.0, ">")
    assert r["replays"] is True and r["branch"] == kc.BRANCH_SIGN_CROSSED

    # HEAD's record for the SAME verdict: the ratio against 1.0. The verdict is
    # right and the record cannot show it, which is CL-79 exactly.
    head = {"branch": "ratio", "value": 0.5 / -2.0, "threshold": 1.0,
            "comparison": ">", "scale": "ratio", "reason": "planted"}
    bad = _assembled(kc1_pass=True, kc1_record=head)["kc1_risk_gate"]
    assert bad["state"] == "PASSED" and bad["replays"] is False

    # and "no pair by construction" is None, never False
    assert _assembled()["parameter_plateau"]["replays"] is None


def test_a_caller_that_declares_nothing_is_marked_never_read_as_verified():
    r = _assembled()["kc2_return_floor"]
    assert r["branch"] == "undeclared" and r["comparison"] is None
    assert r["replays"] is None       # not True: nothing was verified


def test_the_regime_lag_door_says_when_the_pair_is_not_what_decided():
    """A numeric pair with no comparison is HONEST here and nowhere else.

    The caller may supply the more-misses-than-catches outcome, which (lag,
    hold) does not express. The first version of the gate's I1 forbade a
    pair-without-comparison everywhere and would have filed a breach against
    this record — the same shape as L03's span check against a gapless series.
    """
    own = _assembled()["regime_lag"]
    assert (own["comparison"], own["branch"]) == ("<", "median_lag")
    supplied = _assembled(lag_door_passed=False)["regime_lag"]
    assert supplied["comparison"] is None
    assert supplied["branch"] == "caller_outcome"
    assert supplied["value"] == 1.0 and supplied["threshold"] == 5.0
    assert supplied["state"] == "FAILED"


def test_no_reason_contradicts_its_own_state():
    """CL-36: 4,298 FAILED records say "not evaluated" and were evaluated.

    `loop_background` passes `kc_reason=""` exactly when KC3 WAS evaluated, so
    the fallback fired on the rows where it is false.
    """
    for kw in ({}, {"kc1_pass": False, "kc2_pass": False, "kc3_pass": False},
               {"kc3_pass": None, "kc_reason": "no closed-trade ledger"}):
        rec = _assembled(**kw)
        for door, r in rec.items():
            if "not evaluated" in r["reason"].lower():
                assert r["state"] == "CANNOT_EVALUATE", (door, r)


def test_the_record_serialises_to_json_with_no_non_finite_figure():
    rec = _assembled(min_track_record=float("inf"))
    assert "Infinity" not in json.dumps(rec)
    assert rec["sample_sufficiency"]["threshold"] is None
    # and with no threshold there is nothing to replay, stated as None
    assert rec["sample_sufficiency"]["replays"] is None


# --------------------------------------------------- the publisher does not invent
def _rows(records):
    return [{"run_on": "2026-10-05", "g1_door_values": r} for r in records]


def test_the_publisher_reads_the_declared_comparison_not_a_table():
    from adaptive_apex.reporting.l_emitter import door_replay
    crossed = kc.kc1_comparison(0.5, -2.0)
    rows = _rows([_assembled(kc1_pass=crossed.passed,
                             kc1_record=crossed.as_record())])
    rp = door_replay(rows, "kc1_risk_gate")["replay"]
    # the record is on `return_over_maxdd`; the step is measured on `ratio`.
    # Never a figure on the wrong scale.
    # ~~assert rp["step_absent"] == 1 and rp["with_values"] == 0~~
    # Dated note 2026-11-19 (F02 / CL-79, ruling R-CL79-1 RULED B-s, ledger
    # note 5a50f593): the sign-crossed arm does not read the gate, so its
    # record is a declared STRUCTURAL count, not an absence. Still no digit on
    # the wrong scale: it stays out of with_values and the stepped counts.
    assert rp["structural"] == 1 and rp["step_absent"] == 0
    assert rp["with_values"] == 0 and rp["structural_pass"] == 1
    assert rp["pass_now"] == rp["pass_looser"] == rp["pass_tighter"] == 0
    assert rp["step_scale"] == "ratio"

    ratio = kc.kc1_comparison(2.0, 1.0)
    rows = _rows([_assembled(kc1_pass=ratio.passed,
                             kc1_record=ratio.as_record())])
    rp = door_replay(rows, "kc1_risk_gate")["replay"]
    assert rp["step_absent"] == 0 and rp["with_values"] == 1
    assert rp["pass_now"] == 1


def test_a_pre_declaration_record_is_counted_as_legacy_not_as_verified():
    """The 2,192 records already on disk have no `comparison` key. They fall
    back to the table that wrote them — and are REPORTED as legacy."""
    from adaptive_apex.reporting.l_emitter import door_replay
    legacy = {"state": "PASSED", "value": 50.0, "threshold": 30.0,
              "reason": "planted"}
    rp = door_replay(_rows([{"sample_sufficiency": legacy}]),
                     "sample_sufficiency")["replay"]
    assert rp["legacy"] == 1 and rp["with_values"] == 1 and rp["pass_now"] == 1
    assert rp["step_absent"] == 0


def test_the_publishers_counts_account_for_every_row():
    from adaptive_apex.reporting.l_emitter import door_replay
    crossed = kc.kc1_comparison(0.5, -2.0)
    ratio = kc.kc1_comparison(2.0, 1.0)
    undefined = kc.kc1_comparison(None, 1.0)
    records = [_assembled(kc1_pass=d.passed, kc1_record=d.as_record())
               for d in (crossed, ratio, undefined)]
    records.append({"kc1_risk_gate": {"state": "PASSED", "value": 2.0,
                                      "threshold": 1.0, "reason": "legacy"}})
    rp = door_replay(_rows(records), "kc1_risk_gate")["replay"]
    # ~~assert (rp["with_values"] + rp["step_absent"] + rp["no_values"]) == 4~~
    # ~~assert rp["no_values"] == 1 and rp["step_absent"] == 1~~
    # Dated note 2026-11-19 (F02 / CL-79, R-CL79-1 RULED B-s, 5a50f593): the
    # sign-crossed record moved from step_absent to structural; every row is
    # still accounted for, now across four counts.
    assert (rp["with_values"] + rp["step_absent"] + rp["no_values"]
            + rp["structural"]) == 4
    assert rp["no_values"] == 1 and rp["step_absent"] == 0
    assert rp["structural"] == 1
    assert rp["with_values"] == 2 and rp["legacy"] == 1


def test_every_door_steps_scale_is_declared():
    from adaptive_apex.reporting.l_emitter import DOOR_SCALE, DOOR_STEP
    # a step with no declared scale cannot be withheld on a foreign one
    assert set(DOOR_STEP) <= set(DOOR_SCALE)
    assert all(str(v).strip() for v in DOOR_SCALE.values())


# ------------------------------------------------------- the loop is WIRED to it
def test_the_creation_loop_passes_the_owners_records():
    """L01 and L02 built a mechanism the live loop did not call. This one is
    wired, and the wiring is pinned on the source because the row is built
    inline in the sweep function."""
    import os
    src = open(os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "scripts", "loop_background.py"),
        encoding="utf-8").read()
    for line in ("kc1_record=kc.kc1_door.as_record() if kc.kc1_door else None,",
                 "kc2_record=kc.kc2_door.as_record() if kc.kc2_door else None,",
                 "kc3_record=kc.kc3_door.as_record() if kc.kc3_door else None)"):
        assert line in src, line
    assert '"g1_door_values": door_records(g1.doors),' in src


def test_the_gate_state_still_comes_from_the_door_states_alone():
    """The record is a record. It may not become a ninth door."""
    v = assemble(observations=100, min_track_record=30.0, plateau_passed=True,
                 median_lag_bars=1.0, median_hold_bars=5.0,
                 resampled_p95_drawdown=0.10, drawdown_limit=0.12,
                 cost_sr_per_year=0.2, family_cost_ceiling=0.5,
                 kc1_pass=True, kc1_ratio=1.2, kc2_pass=True, kc2_ratio=0.8,
                 kc3_pass=True,
                 # a record whose comparison CONTRADICTS the verdict
                 kc1_record={"branch": "ratio", "value": 0.1,
                             "threshold": 1.0, "comparison": ">",
                             "scale": "ratio", "reason": "planted"})
    assert v.state is DoorState.PASSED            # the caller's verdict binds
    rec = door_records(v.doors)
    assert rec["kc1_risk_gate"]["replays"] is False   # and the record says so
