"""I45 / I46 / I47 — the three stage contracts the drill found missing
(addendum 566), each two-way on the same path (R-24 (a)): the planted truth
refused, the honest twin admitted; the record's own rules pinned.
research/R-I45-47-stage-contracts.md is the basis.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import holdout_reservation as hr  # noqa: E402
from adaptive_apex.research.edge_screen import ScreenMisuse, ScreenRecord, open_screen  # noqa: E402
from adaptive_apex.research.pilot_test import PilotRefused, run_pilot  # noqa: E402
from adaptive_apex.research.spawn import spawn  # noqa: E402
from adaptive_apex.research.trial_registry import Trial, TrialType, read, register  # noqa: E402
from adaptive_apex.testing.intake import IntakeHalted, ledger_status, ledger_status_and_row, verify  # noqa: E402


# ------------------------------------------------------------------ I45 screen

def _rec(**over):
    base = dict(instrument="SPY_d", position="hold while 12m return positive",
                window_bars=252, direction="positive", shape="trend",
                tier="known_known", effect="trend")
    base.update(over)
    return ScreenRecord(**base)


def test_i45_a_window_at_or_beyond_the_span_is_refused_a_shorter_one_admitted(tmp_path):
    with pytest.raises(ScreenMisuse, match="into the holdout"):
        _rec(window_bars=4000, development_bars=3300)
    with pytest.raises(ScreenMisuse, match="into the holdout"):
        _rec(window_bars=3300, development_bars=3300)          # L == N leaves no bar
    with pytest.raises(ScreenMisuse, match="non-positive development span"):
        _rec(window_bars=10, development_bars=0)
    ok = _rec(window_bars=3299, development_bars=3300)       # the bound, not a cap
    t = open_screen(tmp_path / "pool.jsonl", ok, date="2026-10-05")
    assert "of a 3300-bar development span" in t.basis
    # the span not stated: the bound is not applied, and the record says so
    t2 = open_screen(tmp_path / "pool2.jsonl", _rec(window_bars=4000), date="2026-10-05")
    assert "(span not stated)" in t2.basis


# ------------------------------------------------------------------ I46 reservation + pilot

def test_i46_reserve_once_idempotent_and_a_moved_boundary_is_refused(tmp_path):
    p = tmp_path / "holdout_reservations.jsonl"
    r = hr.reserve(p, instrument="SPY", bar_size="1d", series_end="2026-10-01", total_bars=100,
                   boundary_index=75, boundary_date="2026-05-01", reserved_on="2026-09-01")
    again = hr.reserve(p, instrument="SPY", bar_size="1d", series_end="2026-10-01", total_bars=100,
                       boundary_index=75, boundary_date="2026-05-01", reserved_on="2026-09-02")
    assert again == r and len(p.read_text(encoding="utf-8").splitlines()) == 1
    with pytest.raises(hr.ReservationRefused, match="resizing the split"):
        hr.reserve(p, instrument="SPY", bar_size="1d", series_end="2026-10-01", total_bars=100,
                   boundary_index=90, boundary_date="2026-08-01", reserved_on="2026-09-03")
    with pytest.raises(hr.ReservationRefused, match="must leave both"):
        hr.reserve(p, instrument="QQQ", bar_size="1d", series_end="2026-10-01", total_bars=100,
                   boundary_index=100, boundary_date="2026-10-01", reserved_on="2026-09-03")
    assert hr.lookup(p, "SPY", "1d") == r and hr.lookup(p, "SPY", "1h") is None


def test_i46_check_states_verified_mismatch_unverified():
    r = hr.Reservation("SPY", "1d", "2026-10-01", 100, 75, "2026-05-01", "2026-09-01", "§46.9")
    assert hr.check(r, holdout_start_index=75, n_in_sample=75)[0] == "VERIFIED"
    s, why = hr.check(r, holdout_start_index=100, n_in_sample=100)
    assert s == "MISMATCH" and "bar 75" in why
    s, why = hr.check(r, holdout_start_index=75, n_in_sample=90)
    assert s == "MISMATCH" and "into the holdout" in why
    s, why = hr.check(None, holdout_start_index=75, n_in_sample=75)
    assert s == "UNVERIFIED" and "CL-59" in why


E_FIELDS = {
    "E9_entry": "close >= highest close of prior 20 bars [CONVENTION]",
    "E10_exit": "close <= lowest close of prior 10 bars [CONVENTION]",
    "E11_holding": "none (conditional exit)", "E12_lookback": "20 bars + 252 warm-up",
    "E13_sizing": "full", "E14_benchmark": "buy-and-hold of the same instrument",
}


def _pilot(tmp_path, n_bars, holdout_at, reservation):
    pool = tmp_path / "spawn_pool.jsonl"
    strategy = spawn(pool, strategy_id="P46", spawned_on="2026-10-04", shape="breakout",
                     convention_cutoff="2026-10-01", instrument="SPY", bar_size="1d",
                     origin="mechanism-cited", origin_reference="Dennis & Eckhardt (1983)",
                     mechanism_stated=True, e_fields=E_FIELDS, route="harness")
    returns = [0.01 if i % 5 == 0 else 0.0 for i in range(n_bars)]
    labels = {f"{i:06d}": (("bull" if (i // 25) % 2 else "bear"), "FILTERED") for i in range(n_bars)}
    return run_pilot(pool, strategy=strategy, in_sample_returns=returns, holdout_start_index=holdout_at,
                     minimum_trades=10, minimum_trades_provenance="measured: phase1 turnover table",
                     trips_per_bar=0.2, regime_labels=labels, run_on="2026-10-05",
                     reservation=reservation)


def test_i46_the_pilot_refuses_a_leaked_boundary_admits_the_reserved_one_and_names_an_absent_record(tmp_path):
    r = hr.Reservation("SPY", "1d", "2026-10-01", 100, 75, "2026-05-01", "2026-09-01", "§46.9")
    with pytest.raises(PilotRefused, match="not the reserved one"):
        _pilot(tmp_path / "a", 100, 100, r)                   # the whole series, holdout "at its end"
    v = _pilot(tmp_path / "b", 75, 75, r)
    assert v.outcome == "continue" and "holdout boundary VERIFIED" in v.reason
    v = _pilot(tmp_path / "c", 75, 75, None)                 # a loop not yet wired to reserve
    assert v.outcome == "continue" and "holdout boundary UNVERIFIED" in v.reason


# ------------------------------------------------------------------ I47 intake

def _ledger(tmp_path, rows):
    p = tmp_path / "bg_passes.jsonl"
    with p.open("w", encoding="utf-8") as fh:
        for sid, fam, inst, final in rows:
            fh.write(json.dumps({"strategy_id": sid, "family": fam, "instrument": inst,
                                 "final_pass": final, "batch_id": f"BG-{sid}"}) + "\n")
    return p


def _pool(tmp_path, sid="S-47"):
    p = tmp_path / "pool.jsonl"
    register(p, Trial(trial_id=sid, date="2026-10-01", trial_type=TrialType.EPISODE, strategy_id=sid,
                      family="breakout", instrument_bar_size="AMD.US 1d",
                      basis="spawned from shape breakout; origin mechanism-cited; E-fields frozen at spawn"))
    return p


def test_i47_a_feed_row_whose_identity_disagrees_with_the_ledger_row_halts_and_files(tmp_path):
    pool, led = _pool(tmp_path), _ledger(tmp_path, [("S-47", "breakout", "AMD.US", True)])
    lessons = tmp_path / "lessons.jsonl"
    feed = {"strategy_id": "S-47", "family": "ma_cross", "instrument": "AMD.US", "final_pass": True}
    with pytest.raises(IntakeHalted, match="family is 'ma_cross' but the ledger row"):
        verify(feed, pool_path=pool, passes_path=led, verified_on="2026-10-05", lessons_path=lessons)
    assert "intake_mismatch" in lessons.read_text(encoding="utf-8")
    feed = {"strategy_id": "S-47", "family": "breakout", "instrument": "NVDA.US", "final_pass": True}
    with pytest.raises(IntakeHalted, match="instrument is 'NVDA.US'"):
        verify(feed, pool_path=pool, passes_path=led, verified_on="2026-10-05")
    # the twin, and the two readings that are NOT a mismatch: case/space, and an absent field
    ok = verify({"strategy_id": "S-47", "family": " Breakout ", "instrument": "amd.us", "final_pass": True},
                pool_path=pool, passes_path=led, verified_on="2026-10-05")
    assert ok.scorecard_status == "passed"
    ok = verify({"strategy_id": "S-47", "final_pass": True}, pool_path=pool, passes_path=led,
                verified_on="2026-10-05")
    assert ok.strategy_id == "S-47"


def test_i47_the_compare_reads_the_row_that_decided_the_status(tmp_path):
    """The duplicate rule keys on the FIRST sighting; so does the compare."""
    led = _ledger(tmp_path, [("S-47", "breakout", "AMD.US", True), ("S-47", "ma_cross", "NVDA.US", True)])
    status, row = ledger_status_and_row(led, "S-47")
    assert status == "passed" == ledger_status(led, "S-47") and row["family"] == "breakout"
    assert ledger_status_and_row(led, "nobody") == (None, None)
