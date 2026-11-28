"""L02 CR-PIT-REPLAY (fault rows CL-57, CL-58, CL-59): the replay through the
paper engine, its admissibility label, and its two double-checks.

Two-way, per R-24: each rule is shown refusing the planted violation and
admitting its honest twin on the same path.
"""
from __future__ import annotations

import random

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research.holdout_reservation import Reservation
from adaptive_apex.research.pit_replay import (
    ADMISSIBLE, CONTAMINATED, UNRESERVED, ReplayRefused, admissibility, first_look,
    record_replay, replay_window, timing_skill)


def _series(n=900, seed=1, drift=0.0008):
    rng = random.Random(seed)
    px, out = 100.0, []
    for i in range(n):
        px *= 1 + rng.gauss(drift, 0.01)
        out.append((f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}" if i < 28 * 12 else f"{2021 + (i - 336) // 336:04d}-{1 + ((i - 336) % 336) // 28:02d}-{1 + (i - 336) % 28:02d}", px))
    # strictly increasing ISO-like dates are all that matters to the engine
    out = [(f"D{i:05d}", p) for i, (_, p) in enumerate(out)]
    return out


def _positions(series, family, candidate):
    fn = rs.SINGLE[family]
    pos, out = 0, []
    for i in range(rs.WARMUP, len(series)):
        pos = fn(series, i, candidate, pos)
        out.append(pos)
    return out


def _labels(series):
    return {d: ("A" if (i // 60) % 2 else "B", "FILTERED") for i, (d, _) in enumerate(series)}


def _reservation(reserved_on):
    return Reservation(instrument="X", bar_size="1d", series_end="D00899", total_bars=900,
                       boundary_index=675, boundary_date="D00675", reserved_on=reserved_on,
                       basis="test")


# ------------------------------------------------------------- admissibility

def test_reserved_before_the_first_look_is_admissible():
    a = admissibility(_reservation("2026-09-01"), first_look_on="2026-09-10", first_look_id="T1")
    assert a.state == ADMISSIBLE and a.admissible


def test_reserved_after_the_first_look_is_contaminated_and_names_the_look():
    a = admissibility(_reservation("2026-10-05"), first_look_on="2026-08-28", first_look_id="S-CL-003")
    assert a.state == CONTAMINATED and not a.admissible
    assert "2026-08-28" in a.reason and "S-CL-003" in a.reason


def test_no_reservation_is_unreserved_never_admissible():
    a = admissibility(None, first_look_on=None)
    assert a.state == UNRESERVED and not a.admissible


def test_a_reservation_with_no_look_on_record_is_admissible():
    assert admissibility(_reservation("2026-10-05"), first_look_on=None).admissible


def test_first_look_reads_the_earliest_registered_trial_for_the_cell():
    pool = [
        {"event": "REGISTERED", "family": "breakout", "instrument_bar_size": "AMD.US 1d", "date": "2026-09-02", "trial_id": "b"},
        {"event": "REGISTERED", "family": "breakout", "instrument_bar_size": "AMD.US 1d", "date": "2026-08-28", "trial_id": "a"},
        {"event": "RESOLVED", "family": "breakout", "instrument_bar_size": "AMD.US 1d", "date": "2026-08-01", "trial_id": "z"},
        {"event": "REGISTERED", "family": "ma_cross", "instrument_bar_size": "AMD.US 1d", "date": "2026-08-01", "trial_id": "y"},
    ]
    assert first_look(pool, instrument="AMD.US", family="breakout") == ("2026-08-28", "a")
    assert first_look(pool, instrument="SPY.US", family="breakout") == (None, None)


# ------------------------------------------------------------------ the path

def test_the_replay_runs_the_shipped_engine_over_the_window_only(tmp_path):
    series = _series()
    cand = rs.GRIDS["breakout"][1]
    pos = _positions(series, "breakout", cand)
    dev_n = int(len(pos) * 0.75)
    res = replay_window(strategy_id="S1", family="breakout", instrument="X", candidate=cand,
                        candidate_basis="pre-registered", series=series, dev_n=dev_n,
                        cost_side=0.0005, positions=pos, regime_labels=_labels(series),
                        admissibility=admissibility(_reservation("2026-09-01"), first_look_on=None),
                        replay_store_dir=tmp_path / "replay")
    assert res.window_bars == len(pos) - dev_n
    assert res.window_start == series[rs.WARMUP + dev_n][0]
    assert len(res.equity_points) == res.window_bars
    assert res.regimes_spanned == 2
    assert (tmp_path / "replay").exists()


def test_a_full_series_candidate_is_refused(tmp_path):
    series = _series()
    cand = rs.GRIDS["breakout"][1]
    pos = _positions(series, "breakout", cand)
    with pytest.raises(ReplayRefused, match="full series"):
        replay_window(strategy_id="S1", family="breakout", instrument="X", candidate=cand,
                      candidate_basis="full-series", series=series, dev_n=600, cost_side=0.0005,
                      positions=pos, regime_labels=_labels(series),
                      admissibility=admissibility(None, first_look_on=None),
                      replay_store_dir=tmp_path / "replay")


def test_a_decision_time_store_is_refused(tmp_path):
    series = _series()
    cand = rs.GRIDS["breakout"][1]
    pos = _positions(series, "breakout", cand)
    with pytest.raises(ReplayRefused, match="decision-time"):
        replay_window(strategy_id="S1", family="breakout", instrument="X", candidate=cand,
                      candidate_basis="pre-registered", series=series, dev_n=600, cost_side=0.0005,
                      positions=pos, regime_labels=_labels(series),
                      admissibility=admissibility(None, first_look_on=None),
                      replay_store_dir=tmp_path / "data" / "tester")


def test_hindsight_labels_are_refused(tmp_path):
    series = _series()
    cand = rs.GRIDS["breakout"][1]
    pos = _positions(series, "breakout", cand)
    labels = {d: ("A", "HINDSIGHT") for d, _ in series}
    with pytest.raises(ReplayRefused, match="FILTERED"):
        replay_window(strategy_id="S1", family="breakout", instrument="X", candidate=cand,
                      candidate_basis="pre-registered", series=series, dev_n=600, cost_side=0.0005,
                      positions=pos, regime_labels=labels,
                      admissibility=admissibility(None, first_look_on=None),
                      replay_store_dir=tmp_path / "replay")


def test_misaligned_positions_are_refused(tmp_path):
    series = _series()
    cand = rs.GRIDS["breakout"][1]
    pos = _positions(series, "breakout", cand)[:-1]
    with pytest.raises(ReplayRefused, match="bar for bar"):
        replay_window(strategy_id="S1", family="breakout", instrument="X", candidate=cand,
                      candidate_basis="pre-registered", series=series, dev_n=600, cost_side=0.0005,
                      positions=pos, regime_labels=_labels(series),
                      admissibility=admissibility(None, first_look_on=None),
                      replay_store_dir=tmp_path / "replay")


# -------------------------------------------------------------- the look

def test_one_look_per_window_and_a_relook_is_counted(tmp_path):
    series = _series()
    cand = rs.GRIDS["breakout"][1]
    pos = _positions(series, "breakout", cand)
    dev_n = int(len(pos) * 0.75)
    res = replay_window(strategy_id="S1", family="breakout", instrument="X", candidate=cand,
                        candidate_basis="pre-registered", series=series, dev_n=dev_n,
                        cost_side=0.0005, positions=pos, regime_labels=_labels(series),
                        admissibility=admissibility(None, first_look_on=None),
                        replay_store_dir=tmp_path / "replay")
    ledger = tmp_path / "pit_replays.jsonl"
    first = record_replay(ledger, res, replay_on="2026-10-05")
    assert first["look_number"] == 1 and first["admissibility"]["state"] == UNRESERVED
    with pytest.raises(ReplayRefused, match="already been replayed"):
        record_replay(ledger, res, replay_on="2026-10-06")
    second = record_replay(ledger, res, replay_on="2026-10-06", relook=True)
    assert second["look_number"] == 2 and second["relook"] is True


def test_timing_skill_reports_at_the_ruled_level_and_a_drift_only_signal_shows_none():
    rng = random.Random(3)
    rets = [rng.gauss(0.001, 0.01) for _ in range(600)]
    always_long = [1] * 600
    t = timing_skill(positions=always_long, asset_returns=rets, seed=7, permutations=300)
    assert t["level"] == 0.05
    assert not t["timing_beats_chance"]            # exposure, not timing
