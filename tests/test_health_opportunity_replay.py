"""Step 16 (H37) — known-opportunity replay.

DoD: a planted lost-opportunity world (synthetic move the pipeline
demonstrably drops at a known stage) has its first-lost stage named
correctly. Plus: the I-class block surfaces as a work order on day one;
gates that hold are G0, never findings; the list is never self-scraped.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.health.opportunity_replay import (
    STAGES, STAGE_GAP_CLASS, Opportunity, OpportunityReplay, StageState,
    Trace, coverage_table, trace_opportunity)


def _opp(oid="OPP-1", typ="breakout"):
    return Opportunity(opportunity_id=oid, date="2026-08-15",
                       asset="BTC-USD", move_type=typ, size_bps=250.0,
                       duration_days=3.0)


def _prober(lost_at=None):
    """A planted pipeline: passes every stage except ``lost_at``."""
    def probe(opp, stage):
        return StageState(
            stage=stage, passed=(stage != lost_at),
            quantity=f"planted: {stage} "
                     + ("dropped it" if stage == lost_at else "passed"),
            basis="planted world")
    return probe


# ---------------------------------------------------------------------------
# DoD: first-lost named correctly, at every possible stage.
# ---------------------------------------------------------------------------

def test_dod_planted_loss_names_the_first_lost_stage_exactly():
    for stage in STAGES:
        t = trace_opportunity(_opp(), _prober(lost_at=stage))
        assert t.first_lost == stage
        assert t.gap_class == STAGE_GAP_CLASS[stage]
        # Stages AFTER the loss were never probed: no blame downstream.
        assert [s.stage for s in t.states] == list(
            STAGES[:STAGES.index(stage) + 1])


def test_clean_run_carries_through_with_no_gap():
    t = trace_opportunity(_opp(), _prober(lost_at=None))
    assert t.first_lost is None and t.gap_class is None
    assert len(t.states) == 10


def test_misattributed_prober_answer_is_refused():
    def bad_probe(opp, stage):
        return StageState(stage="paper", passed=True, quantity="q",
                          basis="b")
    with pytest.raises(ValueError, match="misattributed"):
        trace_opportunity(_opp(), bad_probe)


# ---------------------------------------------------------------------------
# The gate-held posture: backtest/qualification losses are G0, not gaps.
# ---------------------------------------------------------------------------

def test_gate_held_losses_produce_no_finding_and_no_gate_pressure(tmp_path):
    replay = OpportunityReplay(root=str(tmp_path))
    with open(replay.list_path, "w", encoding="utf-8") as fh:
        json.dump({"opportunities": [
            {"opportunity_id": "OPP-Q", "date": "2026-08-15",
             "asset": "BTC-USD", "move_type": "carry", "size_bps": 100.0,
             "duration_days": 5.0}]}, fh)
    receipts, findings, traces = replay.run(
        "2026-09-09", _prober(lost_at="qualification"))
    assert traces[0].first_lost == "qualification"
    assert traces[0].gap_class == "G0"
    assert findings == []           # a gate doing its job is not a gap
    verdicts = [r for r in receipts if r.question_id == "REPLAY.OPP-Q"]
    assert verdicts[0].outcome == "GREEN"
    assert "gate held" in verdicts[0].detail
    assert "never weakened" in verdicts[0].detail


# ---------------------------------------------------------------------------
# Day-one block: no ruled list -> unmeasured + I-class work order.
# ---------------------------------------------------------------------------

def test_dod_missing_list_surfaces_the_block_as_an_I_class_work_order(tmp_path):
    replay = OpportunityReplay(root=str(tmp_path))
    receipts, findings, traces = replay.run("2026-09-09", _prober())
    assert traces == []
    assert len(findings) == 1
    f = findings[0]
    assert f.fix_class == "I"
    assert "opportunity list" in f.symptom
    assert any("self-scraped" in d or "I-class" in d for d in f.do_not)
    assert receipts[0].outcome == "AMBER"
    assert "unmeasured" in receipts[0].detail


def test_a_real_loss_yields_an_amber_finding_with_stage_evidence(tmp_path):
    replay = OpportunityReplay(root=str(tmp_path))
    with open(replay.list_path, "w", encoding="utf-8") as fh:
        json.dump({"opportunities": [
            {"opportunity_id": "OPP-D", "date": "2026-08-15",
             "asset": "SOL-USD", "move_type": "breakout",
             "size_bps": 400.0, "duration_days": 2.0}]}, fh)
    receipts, findings, traces = replay.run(
        "2026-09-09", _prober(lost_at="detection"))
    assert len(findings) == 1
    f = findings[0]
    assert f.gap_class == "G7"
    assert "detection" in f.symptom
    # Evidence carries one quantified line per probed stage (R1).
    assert len(f.evidence) == STAGES.index("detection") + 1
    assert any("do not lower a gate" in d for d in f.do_not)
    # Traces persist append-only for later coverage reads.
    with open(replay.trace_path, encoding="utf-8") as fh:
        assert len(fh.read().strip().splitlines()) == 1


def test_unmeasured_stage_stops_the_trace_and_never_reads_as_pass(tmp_path):
    """An unwired prober answers passed=None: the trace stops, the
    receipt is AMBER naming the waiting input, and the opportunity is
    NEVER reported as carried-through (the false-green shape caught on
    the first real list, 2026-09-09)."""
    def half_wired(opp, stage):
        if stage in ("universe", "data"):
            return StageState(stage=stage, passed=True,
                              quantity="measured pass", basis="planted")
        return StageState(stage=stage, passed=None,
                          quantity="prober unwired", basis="n/a")

    t = trace_opportunity(_opp(), half_wired)
    assert t.unmeasured_from == "detection"
    assert t.first_lost is None and t.gap_class is None
    assert len(t.states) == 3            # universe, data, detection(None)

    replay = OpportunityReplay(root=str(tmp_path))
    with open(replay.list_path, "w", encoding="utf-8") as fh:
        json.dump({"opportunities": [
            {"opportunity_id": "OPP-U", "date": "2026-09-05",
             "asset": "BTC-USD", "move_type": "daily_top_gainer",
             "size_bps": 300.0, "duration_days": 1.0}]}, fh)
    receipts, findings, traces = replay.run("2026-09-09", half_wired)
    verdicts = [r for r in receipts if r.question_id == "REPLAY.OPP-U"]
    assert verdicts[0].outcome == "AMBER"
    assert "UNMEASURED from detection" in verdicts[0].detail
    assert "carried through" not in verdicts[0].detail.replace(
        "never reported as carried-through", "")
    assert findings == []                # unmeasured is not a gap


def test_unmeasured_trace_does_not_count_as_survival_in_coverage():
    def universe_only(opp, stage):
        if stage == "universe":
            return StageState(stage=stage, passed=True, quantity="in",
                              basis="u-file")
        return StageState(stage=stage, passed=None, quantity="unwired",
                          basis="n/a")
    opp = _opp("A", "breakout")
    cov = coverage_table([trace_opportunity(opp, universe_only)], [opp])
    assert cov["types_known"] == 1
    assert cov["types_detected"] == 0    # detection never measured
    assert cov["types_qualifiable"] == 0


def test_coverage_table_counts_types_by_survival():
    opps = [_opp("A", "breakout"), _opp("B", "carry"), _opp("C", "carry")]
    traces = [
        trace_opportunity(opps[0], _prober(lost_at="data")),
        trace_opportunity(opps[1], _prober(lost_at=None)),
        trace_opportunity(opps[2], _prober(lost_at="family")),
    ]
    cov = coverage_table(traces, opps)
    assert cov["types_known"] == 2
    assert cov["types_detected"] == 1       # breakout died at data
    assert cov["types_qualifiable"] == 1    # carry B went all the way


# --------------------------------------------------------------------------
# F54 / CL-157 — THE RE-READ, NIGHTLY
# --------------------------------------------------------------------------

def _hist(stops_by_night):
    """{day: {oid: stop}} -> the replay's own one-row-a-night history."""
    out = {}
    for day, stops in stops_by_night.items():
        out[day] = [{"opportunity_id": o, "run_on": day,
                     "first_lost": s, "unmeasured_from": None}
                    for o, s in stops.items()]
    return out


def _receipt(receipts, qid):
    return [r for r in receipts if r.question_id == qid][0]


def test_moves_receipt_is_amber_only_on_the_night_lost_ground_settles(tmp_path):
    rep = OpportunityReplay(root=str(tmp_path))
    base = {f"D{i}": "detection" for i in range(5)}
    seq = ["regime", "detection", "detection", "detection", "detection"]
    outcomes = []
    for k in range(1, len(seq) + 1):
        h = _hist({f"2026-10-0{i + 1}": {**base, "X": seq[i]}
                   for i in range(k)})
        rec, _ = rep.moves_and_bottleneck(f"2026-10-0{k}", by_night=h)
        outcomes.append(_receipt(rec, "REPLAY.moves").outcome)
    assert outcomes == ["GREEN", "GREEN", "GREEN", "AMBER", "GREEN"]


def test_the_bottleneck_stands_green_and_names_the_stops(tmp_path):
    rep = OpportunityReplay(root=str(tmp_path))
    h = _hist({"2026-10-01": {"A": "detection", "B": "detection",
                              "C": "universe"}})
    rec, fnd = rep.moves_and_bottleneck("2026-10-01", by_night=h)
    r = _receipt(rec, "REPLAY.bottleneck")
    assert r.outcome == "GREEN" and "detection 2" in r.detail and fnd == []


def test_a_moved_bottleneck_files_one_order_only_once_it_has_settled(tmp_path):
    """Small N, one night: a lead change is churn until it has held."""
    rep = OpportunityReplay(root=str(tmp_path))
    nights = {"2026-10-01": {"A": "detection", "B": "detection",
                             "C": "universe"}}
    for d in ("2026-10-02", "2026-10-03", "2026-10-04"):
        nights[d] = {"A": "universe", "B": "universe", "C": "universe"}
    filed = []
    for k in range(2, 5):
        h = _hist({d: nights[d] for d in sorted(nights)[:k]})
        rec, fnd = rep.moves_and_bottleneck(sorted(h)[-1], by_night=h)
        assert _receipt(rec, "REPLAY.bottleneck").outcome == "AMBER"
        filed.append([f.finding_id for f in fnd])
    assert filed == [[], [], ["F-CAP-replay-bottleneck"]]


def test_a_night_with_no_measured_loss_cannot_re_read_and_files_nothing(tmp_path):
    """Unmeasured is not agreement — and not a contradiction either."""
    rep = OpportunityReplay(root=str(tmp_path))
    h = {"2026-10-01": [{"opportunity_id": "A", "run_on": "2026-10-01",
                         "first_lost": None, "unmeasured_from": "regime"}]}
    rec, fnd = rep.moves_and_bottleneck("2026-10-01", by_night=h)
    r = _receipt(rec, "REPLAY.bottleneck")
    assert r.outcome == "AMBER" and "cannot be re-read" in r.detail
    assert fnd == []


def test_the_unmeasured_receipt_carries_the_stages_own_reason(tmp_path):
    def blank_regime(opp, stage):
        if stage in ("universe", "data", "detection"):
            return StageState(stage=stage, passed=True, quantity="ok",
                              basis="planted")
        return StageState(stage=stage, passed=None,
                          quantity="`regime_label` is blank on all 9 rows",
                          basis="planted")
    replay = OpportunityReplay(root=str(tmp_path))
    with open(replay.list_path, "w", encoding="utf-8") as fh:
        json.dump({"opportunities": [
            {"opportunity_id": "OPP-B", "date": "2026-10-01",
             "asset": "BTC-USD", "move_type": "breakout",
             "size_bps": 300.0, "duration_days": 1.0}]}, fh)
    receipts, findings, _ = replay.run("2026-10-08", blank_regime)
    r = _receipt(receipts, "REPLAY.OPP-B")
    assert r.outcome == "AMBER" and "blank on all 9 rows" in r.detail
    assert not [f for f in findings if "OPP-B" in f.finding_id]
