"""The telemetry store: decision-time or refused, four shapes, and the
verdict ledger the calibration loop eats.

The traps these tests pin (spec v3 post_test_outcomes + correction 2):

* **A missing Perold part is refused, not zeroed** — an absent
  decomposition becomes "zero cost" the first time anyone sums columns.
* **not_applicable needs its reason** — a stated gap, never a silent one.
* **A triggered verdict names its trigger** — demote/retire without a
  fired channel is a verdict nobody can audit.
* **Thresholds ride on every verdict** — otherwise a threshold change
  silently rewrites history.
* **The candidate table includes the losers** — an allocator recording
  only its picks hides its own counterfactual.
"""

import pytest

from adaptive_apex.testing.telemetry_store import (
    SHORTFALL_PARTS, StoreRefused, read_shape, write_batch, write_period,
    write_trade, write_verdict,
)

SF = {"delay": 1.2, "explicit": 5.5, "implicit": 2.1, "opportunity": 0.4}


def _trade(path, **over):
    kw = dict(strategy_id="S-T-1", decided_on="2026-08-30", stage="T1",
              decision_price=100.0, order_route="paper-pessimistic",
              fills=[{"px": 100.06, "qty": 1.0}], shortfall=SF,
              execution_delay_bars=1.0, regime_at_decision="calm",
              regime_realised="calm", venue_fees_bps=5.51)
    kw.update(over)
    return write_trade(path, **kw)


class TestTrades:
    def test_a_full_trade_writes_all_four_parts(self, tmp_path):
        p = tmp_path / "store.jsonl"
        row = _trade(p)
        assert set(row["shortfall"]) == set(SHORTFALL_PARTS)
        assert read_shape(p, "trade")[0]["strategy_id"] == "S-T-1"

    def test_a_missing_part_is_refused_not_zeroed(self, tmp_path):
        with pytest.raises(StoreRefused, match="read as zero"):
            _trade(tmp_path / "s.jsonl",
                   shortfall={k: v for k, v in SF.items()
                              if k != "opportunity"})

    def test_not_applicable_needs_its_reason(self, tmp_path):
        with pytest.raises(StoreRefused, match="without a reason"):
            _trade(tmp_path / "s.jsonl",
                   shortfall={**SF, "opportunity": {"not_applicable": ""}})
        row = _trade(tmp_path / "ok.jsonl",
                     shortfall={**SF, "opportunity": {
                         "not_applicable": "order filled whole; no "
                                           "unfilled remainder exists"}})
        assert "not_applicable" in row["shortfall"]["opportunity"]

    def test_an_unknown_part_is_refused(self, tmp_path):
        with pytest.raises(StoreRefused, match="unknown"):
            _trade(tmp_path / "s.jsonl", shortfall={**SF, "vibes": 1.0})

    def test_stage_vocabulary_is_closed(self, tmp_path):
        with pytest.raises(StoreRefused, match="stage"):
            _trade(tmp_path / "s.jsonl", stage="T9")


class TestPeriods:
    def test_an_empty_cusum_state_is_unmonitored_not_in_control(self, tmp_path):
        with pytest.raises(StoreRefused, match="unmonitored"):
            write_period(tmp_path / "s.jsonl", strategy_id="S-T-1",
                         period_end="2026-08-30", stage="T1",
                         running_score=0.1, cusum_state={},
                         dials_vs_f28={"cost": "inside"},
                         capacity_signal="none")

    def test_a_full_period_row_writes(self, tmp_path):
        p = tmp_path / "s.jsonl"
        write_period(p, strategy_id="S-T-1", period_end="2026-08-30",
                     stage="T1", running_score=0.12,
                     cusum_state={"shortfall_vs_dial": 0.3,
                                  "execution_delay": 0.0,
                                  "regime_lag": 0.1},
                     dials_vs_f28={"cost": "inside", "delay": "inside"},
                     capacity_signal="no impact signal at paper size")
        assert read_shape(p, "period")[0]["running_score"] == 0.12


class TestBatches:
    def test_losers_belong_in_the_candidate_table(self, tmp_path):
        with pytest.raises(StoreRefused, match="considered nobody"):
            write_batch(tmp_path / "s.jsonl", batch_id="B1",
                        decided_on="2026-08-30", candidate_table=[],
                        pins=[], parks=[], counterfactual_allocation="-",
                        hysteresis_holds=[], near_miss_dials=[],
                        channel_silence=[], envelope_version="e1",
                        thresholds_version="t1")

    def test_a_full_batch_row_writes_with_empty_lists_as_statements(self, tmp_path):
        p = tmp_path / "s.jsonl"
        write_batch(p, batch_id="B1", decided_on="2026-08-30",
                    candidate_table=[
                        {"id": "A", "score": 0.108, "slotted": False},
                        {"id": "B", "score": 0.216, "slotted": True}],
                    pins=[], parks=[],
                    counterfactual_allocation="without pins: identical",
                    hysteresis_holds=[], near_miss_dials=[],
                    channel_silence=[], envelope_version="envelope-v1",
                    thresholds_version="thresholds-v1")
        row = read_shape(p, "batch")[0]
        assert len(row["candidate_table"]) == 2
        assert row["pins"] == []           # an empty list is a statement


class TestVerdictLedger:
    def test_a_demotion_names_its_trigger(self, tmp_path):
        with pytest.raises(StoreRefused, match="trigger nobody can name"):
            write_verdict(tmp_path / "s.jsonl", strategy_id="S-T-1",
                          decided_on="2026-08-30", stage="T2",
                          verdict="demote", channels_fired=[],
                          evidence={"shortfall_bps": 9.0},
                          thresholds_in_force={"cost_dial_bps": 8.0},
                          batch_id="B1", reason="dial crossed")

    def test_evidence_and_thresholds_are_mandatory(self, tmp_path):
        with pytest.raises(StoreRefused, match="premises"):
            write_verdict(tmp_path / "s.jsonl", strategy_id="S-T-1",
                          decided_on="2026-08-30", stage="T1",
                          verdict="hold", channels_fired=[],
                          evidence={}, thresholds_in_force={"n": 30},
                          batch_id="B1", reason="n below floor")
        with pytest.raises(StoreRefused, match="rewrites history"):
            write_verdict(tmp_path / "s.jsonl", strategy_id="S-T-1",
                          decided_on="2026-08-30", stage="T1",
                          verdict="hold", channels_fired=[],
                          evidence={"n": 12}, thresholds_in_force={},
                          batch_id="B1", reason="n below floor")

    def test_a_full_verdict_row_is_what_the_calibration_loop_eats(self, tmp_path):
        p = tmp_path / "s.jsonl"
        row = write_verdict(
            p, strategy_id="S-T-1", decided_on="2026-08-30", stage="T2",
            verdict="demote", channels_fired=["shortfall_vs_dial"],
            evidence={"shortfall_bps": 9.4, "ci_half_width": 1.1,
                      "n": 41},
            thresholds_in_force={"cost_dial_bps": 8.0,
                                 "precision_frac": 0.25},
            batch_id="B1",
            reason="one alarm, immediate (T-R7 demote-fast)")
        assert row["channels_fired"] == ["shortfall_vs_dial"]
        assert read_shape(p, "verdict")[0]["thresholds_in_force"][
            "cost_dial_bps"] == 8.0

    def test_the_verdict_vocabulary_is_closed(self, tmp_path):
        with pytest.raises(StoreRefused, match="not in"):
            write_verdict(tmp_path / "s.jsonl", strategy_id="S-T-1",
                          decided_on="2026-08-30", stage="T1",
                          verdict="maybe", channels_fired=[],
                          evidence={"x": 1}, thresholds_in_force={"y": 2},
                          batch_id="B1", reason="r")



# ---- item 13A (addendum 304): a refused score is DECLARED, never blank, never 0.0

def test_13a_a_none_running_score_is_refused(tmp_path):
    with pytest.raises(StoreRefused, match="running_score is None"):
        write_period(tmp_path / "s.jsonl", strategy_id="S-T-1",
                     period_end="2026-09-18", stage="T1",
                     running_score=None,
                     cusum_state={"x": {"not_applicable": "T1"}},
                     dials_vs_f28={"cost": "n/a"}, capacity_signal="none")


def test_13a_a_declared_absence_writes_and_reads_back_as_an_absence(tmp_path):
    p = tmp_path / "s.jsonl"
    write_period(p, strategy_id="S-T-1", period_end="2026-09-18", stage="T1",
                 running_score={"not_applicable": "fewer than 20 points"},
                 cusum_state={"x": {"not_applicable": "T1"}},
                 dials_vs_f28={"cost": "n/a"}, capacity_signal="none")
    row = read_shape(p, "period")[0]
    assert row["running_score"] == {"not_applicable": "fewer than 20 points"}
    assert not isinstance(row["running_score"], (int, float))


def test_13a_a_declared_absence_without_a_reason_is_refused(tmp_path):
    with pytest.raises(StoreRefused, match="without a reason"):
        write_period(tmp_path / "s.jsonl", strategy_id="S-T-1",
                     period_end="2026-09-18", stage="T1",
                     running_score={"not_applicable": ""},
                     cusum_state={"x": {"not_applicable": "T1"}},
                     dials_vs_f28={"cost": "n/a"}, capacity_signal="none")


def test_13a_a_measured_zero_is_still_a_number(tmp_path):
    p = tmp_path / "s.jsonl"
    write_period(p, strategy_id="S-T-1", period_end="2026-09-18", stage="T1",
                 running_score=0.0,
                 cusum_state={"x": {"not_applicable": "T1"}},
                 dials_vs_f28={"cost": "n/a"}, capacity_signal="none")
    assert read_shape(p, "period")[0]["running_score"] == 0.0
