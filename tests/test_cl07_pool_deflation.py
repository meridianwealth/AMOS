"""F17 / CL-07: the creation score's count and variance are the programme's, read
from the KC4 pool at the holdout's own length (`research/pool_deflation.py`)."""
import json
import math
import pathlib
import subprocess
import sys

import pytest

from adaptive_apex.research.deflated_sharpe import expected_max_sharpe
from adaptive_apex.research.pool_deflation import (
    MIN_TRIALS_FOR_DISPERSION, UNMEASURED_CELL_K, PoolDeflationMisuse, read_pool)
from adaptive_apex.research.trial_registry import Trial, TrialType

REPO = pathlib.Path(__file__).resolve().parents[1]
GATE = REPO / "scripts" / "mc_cl07_pool_deflation.py"


def sweep(cell, date, *, k=2, members=4, interval="1d", sharpe=0.01, bars=1000, ids=True):
    return [Trial(trial_id=f"S-{cell}-{interval}-{m}-{date}", date=date,
                  trial_type=TrialType.SWEEP_VARIANT, basis="t", family="f",
                  instrument_bar_size=f"{cell}.US {interval}",
                  result_summary=f"dev Sharpe {sharpe + m / 1000:.4f} over {bars} bars",
                  cluster_id=f"ONC:B{cell}{date}:{m % k + 1}/{k}" if ids else None)
            for m in range(members)]


def episode(tid, date="2026-01-01"):
    return Trial(trial_id=tid, date=date, trial_type=TrialType.EPISODE, basis="t")


def test_the_count_sums_each_cells_measured_clusters():
    trials = sweep("A", "2026-01-01", k=2) + sweep("B", "2026-01-01", k=3)
    r = read_pool(trials, as_of="2026-01-01", interval="1d")
    assert r.effective_trials == 5
    assert (r.sweep_cells, r.cells_measured, r.cells_unmeasured) == (2, 2, 0)


def test_a_cell_with_no_measured_cluster_counts_the_floor_and_is_named():
    r = read_pool(sweep("A", "2026-01-01", ids=False), as_of="2026-01-01", interval="1d")
    assert r.effective_trials == UNMEASURED_CELL_K
    assert r.cells_unmeasured == 1


def test_every_bar_size_counts_one_programme():
    trials = sweep("A", "2026-01-01", k=2) + sweep("A", "2026-01-01", k=3, interval="1h")
    assert read_pool(trials, as_of="2026-01-01", interval="1d").effective_trials == 5
    assert read_pool(trials, as_of="2026-01-01", interval="1h").effective_trials == 5


def test_a_rejudgement_leaves_the_count_where_it_was():
    """Addendum 642: *"re-reads are not added"*."""
    once = sweep("A", "2026-01-01", k=2)
    twice = once + sweep("A", "2026-02-01", k=2)
    assert (read_pool(once, as_of="2026-03-01", interval="1d").effective_trials
            == read_pool(twice, as_of="2026-03-01", interval="1d").effective_trials)


def test_the_count_never_falls_when_a_cell_later_reads_fewer_clusters():
    """s18: *"monotonic across the programme"*."""
    trials = sweep("A", "2026-01-01", k=3) + sweep("A", "2026-02-01", k=2)
    days = ("2026-01-15", "2026-02-15")
    assert [read_pool(trials, as_of=d, interval="1d").effective_trials for d in days] == [3, 3]


def test_a_trial_dated_after_the_reading_does_not_exist_yet():
    trials = sweep("A", "2026-01-01") + sweep("B", "2026-06-01")
    assert read_pool(trials, as_of="2026-03-01", interval="1d").sweep_cells == 1


def test_hold_screens_and_screens_beyond_the_sweep_each_count_one():
    trials = (sweep("A", "2026-01-01", k=2)
              + [episode("HOLD-SCREEN-X-1d"), episode("HOLD-SCREEN-Y-1d")]
              + [episode(f"SCREEN-K{i} 1D-E-2026-01-01-01") for i in range(3)])
    r = read_pool(trials, as_of="2026-01-01", interval="1d")
    assert (r.hold_screens, r.screens_beyond_sweep) == (2, 2)
    assert r.effective_trials == 2 + 2 + 2


def test_a_screen_read_twice_counts_once():
    trials = [episode("SCREEN-K 1D-E-2026-01-01-01"), episode("SCREEN-K 1D-E-2026-02-01-01")]
    assert read_pool(trials, as_of="2026-03-01", interval="1d").screens_beyond_sweep == 1


def test_dispersion_below_its_floor_reads_zero_and_says_so():
    r = read_pool(sweep("A", "2026-01-01"), as_of="2026-01-01", interval="1d")
    assert r.dispersion == 0.0
    assert "below" in r.dispersion_basis
    assert r.dispersion_trials < MIN_TRIALS_FOR_DISPERSION


def test_dispersion_takes_sampling_noise_out_and_is_read_per_bar_size():
    wide = [t for c in range(10) for t in sweep(f"C{c}", "2026-01-01", members=4,
                                                sharpe=0.2 * (c % 2), bars=1000)]
    r = read_pool(wide + sweep("Z", "2026-01-01", interval="1h"),
                  as_of="2026-01-01", interval="1d")
    assert r.dispersion_trials == 40
    assert 0.009 < r.dispersion < 0.0115      # the (0, 0.2) spread's 0.01 less 0.001


def test_the_dispersion_reads_a_cells_newest_batch_only():
    """A re-judgement must not weight the dispersion by how often a cell was visited."""
    trials = sweep("A", "2026-01-01") + sweep("A", "2026-02-01")
    assert read_pool(trials, as_of="2026-03-01", interval="1d").dispersion_trials == 4


def test_the_variance_is_set_at_the_holdouts_own_length():
    r = read_pool([], as_of="2026-01-01", interval="1d")
    assert r.variance_at(250) == pytest.approx(1 / 250)
    assert r.variance_at(1000) == pytest.approx(1 / 1000)


def test_with_zero_dispersion_the_bar_in_t_units_does_not_move_with_length():
    """The point of `variance_at`: on pure noise, a lucky short holdout and a long
    one face the same t bar, so length alone cannot reorder them."""
    r = read_pool([], as_of="2026-01-01", interval="1d")
    bars = [expected_max_sharpe(trials=10_000, trial_sr_variance=r.variance_at(t)) * math.sqrt(t)
            for t in (250, 500, 1000)]
    assert max(bars) - min(bars) < 1e-9


@pytest.mark.parametrize("kw", [{"as_of": "", "interval": "1d"}, {"as_of": "2026-01-01", "interval": ""}])
def test_a_reading_without_its_date_or_bar_size_is_refused(kw):
    with pytest.raises(PoolDeflationMisuse):
        read_pool([], **kw)


def test_a_malformed_cluster_id_reads_as_unmeasured_never_as_a_count():
    t = sweep("A", "2026-01-01", ids=False)
    bad = [Trial(trial_id=x.trial_id, date=x.date, trial_type=x.trial_type, basis="t",
                 family=x.family, instrument_bar_size=x.instrument_bar_size,
                 result_summary=x.result_summary, cluster_id="not-an-id") for x in t]
    r = read_pool(bad, as_of="2026-01-01", interval="1d")
    assert (r.cells_unmeasured, r.effective_trials) == (1, UNMEASURED_CELL_K)


def test_the_record_names_its_scope_and_the_variance_it_used():
    r = read_pool(sweep("A", "2026-01-01"), as_of="2026-01-01", interval="1d")
    rec = r.as_record(500)
    assert rec["scope"] == "programme"
    assert rec["variance_used"] == pytest.approx(r.variance_at(500))
    json.dumps(rec)


def _judge(mode):
    p = subprocess.run([sys.executable, str(GATE), "--judge", mode], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", cwd=str(REPO))
    assert p.returncode == 0, p.stderr[-800:]
    return json.loads([ln for ln in p.stdout.splitlines() if ln.strip()][-1])


def test_the_real_judge_reads_the_programme_and_moves_no_verdict():
    prog, cell = _judge("programme"), _judge("cell")
    assert prog["g2_scope"] == "programme"
    assert prog["g2_pool"]["dispersion_trials"] > 0, "the reader must read the loop's own text"
    assert prog["g2_pool"]["cells_measured"] == 1
    assert prog["g2_pool"]["holdout_bars"] == prog["g2_inputs"]["observations"]
    assert prog["g2_creation_score"] < prog["g2_cell_score"]
    assert cell["g2_scope"] == "cell"
    assert cell["effective_trials"] == cell["cell_effective_trials"]
    for k in ("g1_state", "judgement", "final_pass"):
        assert prog[k] == cell[k]
