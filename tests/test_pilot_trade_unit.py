"""L01 CR-PILOT-TRADE-UNIT (fault rows CL-37, CL-38): the pilot's trade is ONE
definition — the position sequence — for sizing and for verification.

Two-way, per R-24: each defect the fault log measured is reproduced here on a
planted sequence where the old arithmetic reads wrong and the new reads
right, and the approximation's remaining domain (the fallback) is pinned so
it cannot quietly become a second definition.
"""
from __future__ import annotations

import pytest

from adaptive_apex.research.pilot_test import (
    PilotRefused, _count_round_trips, round_trips, run_pilot,
    trips_per_bar_from_positions, window_bars_for)
from adaptive_apex.research.spawn import spawn

E_FIELDS = {
    "E9_entry": "close >= highest close of prior 20 bars [CONVENTION]",
    "E10_exit": "close <= lowest close of prior 10 bars [CONVENTION]",
    "E11_holding": "none (conditional exit)",
    "E12_lookback": "20 bars + 252 warm-up",
    "E13_sizing": "full",
    "E14_benchmark": "buy-and-hold of the same instrument",
}


@pytest.fixture
def strategy(tmp_path):
    return spawn(tmp_path / "spawn_pool.jsonl", strategy_id="U1",
                 spawned_on="2026-10-05", shape="breakout",
                 convention_cutoff="2026-08-25", instrument="SPY",
                 bar_size="1d", origin="mechanism-cited",
                 origin_reference="Dennis & Eckhardt (1983)",
                 mechanism_stated=True, e_fields=E_FIELDS, route="harness")


def _labels(n, every=50):
    """Two regimes alternating every `every` bars, so any window of 100+ bars
    spans both and the two-regime condition cannot decide the outcome here."""
    return {f"{i:06d}": ("A" if (i // every) % 2 else "B", "FILTERED") for i in range(n)}


# ------------------------------------------------------------ the definition

def test_a_round_trip_opens_leaving_flat_and_completes_returning_to_it():
    assert round_trips([0, 1, 1, 0, 1, 0]) == (2, 2)
    assert round_trips([1, 1, 0]) == (1, 1)          # opened on the first bar
    assert round_trips([0, 0, 1, 1]) == (1, 0)       # still open: opened, not completed


def test_a_reversal_completes_one_trip_and_opens_another():
    """The case the runs approximation never could count (its docstring said so)."""
    assert round_trips([1, -1, 0]) == (2, 2)
    assert round_trips([0, 1, 1, -1, -1, 1, 0]) == (3, 3)


def test_a_sizing_change_inside_a_position_is_not_a_trade():
    assert round_trips([0, 0.5, 1.0, 0.5, 0]) == (1, 1)


def test_prior_makes_a_trip_completing_on_the_windows_first_bar_visible():
    seq = [1, 1, 0, 1, 0]
    assert round_trips(seq[2:], prior=seq[1]) == (1, 2)
    assert round_trips(seq[2:], prior=0) == (1, 1)   # the off-by-one a careless slice makes


def test_trips_per_bar_is_half_the_flip_rate_for_a_long_only_rule():
    """CL-37's unit: flips/bar is (opened + completed)/n; the pilot wants completed/n."""
    seq = [0, 1, 0, 1, 0, 1, 0, 1, 0, 1] * 10
    flips = sum(1 for i in range(1, len(seq)) if seq[i] != seq[i - 1]) + (1 if seq[0] else 0)
    assert trips_per_bar_from_positions(seq) == pytest.approx((flips / 2) / len(seq), rel=0.05)
    assert trips_per_bar_from_positions([]) == 0.0


# ------------------------------------------------------ the two measured defects

def test_a_flat_close_inside_a_position_splits_the_runs_count_and_not_the_positions_count():
    """CL-38, direction one: AMD carried 387 such bars."""
    positions = [0, 1, 1, 1, 1, 0]
    net = [0.0, 0.0, 0.01, 0.0, 0.01, 0.01]          # bar 3 is an unchanged close
    assert _count_round_trips(net) == 2               # the approximation reads two trades
    assert round_trips(positions)[1] == 1             # there was one


def test_a_costed_exit_followed_by_a_reentry_merges_the_runs_count_and_not_the_positions_count():
    """CL-38, direction two: the half-cost on the change bar makes the flat bar non-zero."""
    positions = [0, 1, 1, 0, 1, 1, 0]
    cost = 0.002
    # loop convention: bar i earned by the position held at i-1; half cost on a change
    net = [-cost / 2, 0.01, 0.01 - cost / 2, 0.0 - cost / 2, 0.01, 0.01 - cost / 2, 0.0]
    assert _count_round_trips(net) == 1               # merged into one run
    assert round_trips(positions)[1] == 2             # there were two


def test_the_flips_sized_window_holds_half_the_trades_the_pilot_demands():
    """CL-37 end to end on a regular sequence: one trip every 10 bars, 30 trips wanted."""
    seq = ([1] * 5 + [0] * 5) * 200                   # 2,000 bars, 200 completed trips, 400 flips
    rate_true = trips_per_bar_from_positions(seq)
    rate_flips = 400 / len(seq)
    need_true = window_bars_for(minimum_trades=30, trips_per_bar=rate_true)
    need_flips = window_bars_for(minimum_trades=30, trips_per_bar=rate_flips)
    assert need_true == 2 * need_flips
    inside_true = round_trips(seq[len(seq) - need_true:], prior=seq[len(seq) - need_true - 1])[1]
    inside_flips = round_trips(seq[len(seq) - need_flips:], prior=seq[len(seq) - need_flips - 1])[1]
    assert inside_true == 30 and inside_flips == 15


# ---------------------------------------------------------- through run_pilot

def _regular(n, period=10, hold=5, cost=0.0):
    pos = [1 if (i % period) >= (period - hold) else 0 for i in range(n)]
    net, prev = [], 0
    for i in range(n):
        r = 0.01 if prev else 0.0
        if pos[i] != prev:
            r -= cost / 2
        net.append(r)
        prev = pos[i]
    return pos, net


def test_run_pilot_counts_from_positions_and_says_so(tmp_path, strategy):
    pos, net = _regular(2000)
    dev_n = 1500
    rate = trips_per_bar_from_positions(pos[:dev_n])
    v = run_pilot(tmp_path / "pool.jsonl", strategy=strategy, in_sample_returns=net[:dev_n],
                  holdout_start_index=dev_n, minimum_trades=30,
                  minimum_trades_provenance="test: a priori", trips_per_bar=rate,
                  regime_labels=_labels(dev_n), run_on="2026-10-05",
                  in_sample_positions=pos[:dev_n])
    lo = dev_n - v.window_bars
    assert v.completed_trades == round_trips(pos[lo:dev_n], prior=pos[lo - 1])[1]
    assert v.count_basis == "positions"
    assert "counted from positions" in v.reason
    assert v.outcome == "continue"


def test_run_pilot_without_positions_falls_back_and_declares_the_approximation(tmp_path, strategy):
    """A loop not yet wired is not halted — and is not allowed to look verified."""
    pos, net = _regular(2000)
    dev_n = 1500
    v = run_pilot(tmp_path / "pool.jsonl", strategy=strategy, in_sample_returns=net[:dev_n],
                  holdout_start_index=dev_n, minimum_trades=30,
                  minimum_trades_provenance="test: a priori",
                  trips_per_bar=trips_per_bar_from_positions(pos[:dev_n]),
                  regime_labels=_labels(dev_n), run_on="2026-10-05")
    assert v.count_basis == "return runs (approximation)"
    assert "approximation" in v.reason


def test_misaligned_positions_are_refused_not_counted(tmp_path, strategy):
    pos, net = _regular(2000)
    dev_n = 1500
    with pytest.raises(PilotRefused, match="bar for bar"):
        run_pilot(tmp_path / "pool.jsonl", strategy=strategy, in_sample_returns=net[:dev_n],
                  holdout_start_index=dev_n, minimum_trades=30,
                  minimum_trades_provenance="test: a priori", trips_per_bar=0.05,
                  regime_labels=_labels(dev_n), run_on="2026-10-05",
                  in_sample_positions=pos[:dev_n - 1])


def test_the_old_arithmetic_killed_a_strategy_the_corrected_one_continues(tmp_path, strategy):
    """The fault's whole claim, on one planted cell: same rule, same data, the
    verdict set by the unit and not by the strategy."""
    pos, net = _regular(2000, cost=0.002)
    dev_n = 1500
    flips_rate = sum(1 for i in range(1, dev_n) if pos[i] != pos[i - 1]) / dev_n
    old = run_pilot(tmp_path / "old.jsonl", strategy=strategy, in_sample_returns=net[:dev_n],
                    holdout_start_index=dev_n, minimum_trades=30,
                    minimum_trades_provenance="test: a priori", trips_per_bar=flips_rate,
                    regime_labels=_labels(dev_n), run_on="2026-10-05")
    new = run_pilot(tmp_path / "new.jsonl", strategy=strategy, in_sample_returns=net[:dev_n],
                    holdout_start_index=dev_n, minimum_trades=30,
                    minimum_trades_provenance="test: a priori",
                    trips_per_bar=trips_per_bar_from_positions(pos[:dev_n]),
                    regime_labels=_labels(dev_n), run_on="2026-10-05",
                    in_sample_positions=pos[:dev_n])
    assert old.outcome == "kill" and "completed trades" in old.reason
    assert new.outcome == "continue"
    # twice the window to within the rounding of ceil() and the one open trip
    assert abs(new.window_bars - 2 * old.window_bars) <= 3
