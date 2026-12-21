"""F266 / CL-994 (R-CL994-1, PROVISIONAL): the nested regime-weight look and g2's
programme count.

The plants were written BEFORE the build and run on cfc55ab7, where each fails:
`read_pool` skipped every `<sid>-NESTED` EPISODE without a word (no count of looks
on the reading, a cell present only through looks counted nowhere, a non-flat look
uncounted), and `run_nested_test` left the registry's `w_form` field None on the
look. The twins hold what must not move: a flat look in a counted cell adds
nothing, a look dated after `as_of` is not read, and the station gates nothing.

Research and the four steps: `research/R-CL994-1-nested-trial-count-ask.md`
(pre-registration section 8 at dd40d5e9; gate `scripts/mc_cl994_nested_count.py`).
"""

from __future__ import annotations

import random

from adaptive_apex.research import pool_deflation as pd
from adaptive_apex.research import regime_weight_test as rw
from adaptive_apex.research.regime_lag import measure_lag
from adaptive_apex.research.spawn import spawn
from adaptive_apex.research.trial_registry import Trial, TrialType, read

AS_OF = "2026-11-20"
E_FIELDS = {
    "E9_entry": "close >= highest close of prior 20 bars [CONVENTION]",
    "E10_exit": "close <= lowest close of prior 10 bars [CONVENTION]",
    "E11_holding": "none (conditional exit)",
    "E12_lookback": "20 bars + 252 warm-up",
    "E13_sizing": "full",
    "E14_benchmark": "buy-and-hold of the same instrument",
}


def _t(tid, date, kind, *, family="macd", ibs="AAA.US 1d", w_form=None,
       cluster=None):
    return Trial(trial_id=tid, date=date, trial_type=kind, basis="planted",
                 family=family, instrument_bar_size=ibs, w_form=w_form,
                 cluster_id=cluster)


def _pool():
    """Two counted cells; the parent EPISODE of a judged strategy in the first."""
    return [
        _t("SV-1", "2026-10-01", TrialType.SWEEP_VARIANT, cluster="ONC:p:1/3"),
        _t("SV-2", "2026-10-01", TrialType.SWEEP_VARIANT, ibs="BBB.US 1d"),
        _t("S-1", "2026-10-05", TrialType.EPISODE, w_form="flat"),
    ]


def _look(sid, *, ibs="AAA.US 1d", w_form="flat", date="2026-11-10"):
    return _t(f"{sid}-NESTED", date, TrialType.EPISODE, ibs=ibs, w_form=w_form)


def _n(trials, as_of=AS_OF):
    return pd.read_pool(trials, as_of=as_of, interval="1d")


# ---- plants: each failed on cfc55ab7 ---------------------------------------

def test_the_reading_names_every_look_it_read():
    """PLANT: the reading carried no count of nested looks, so 'seen and
    absorbed' could not be told from 'never seen' (R4 (b), silence)."""
    r = _n(_pool() + [_look("S-1"), _look("S-9", date="2026-11-25")])
    assert r.nested_looks == 1
    rec = r.as_record()
    assert rec["nested_looks"] == 1
    assert rec["nested_cells_added"] == 0 and rec["nested_non_flat"] == 0


def test_a_cell_present_only_through_looks_counts_unmeasured_k_once():
    """PLANT: a look in a cell with no sweep rows was counted nowhere (2 such
    cells among the live November looks)."""
    base = _n(_pool()).effective_trials
    looks = [_look("S-2", ibs="NEW.US 1d"), _look("S-3", ibs="NEW.US 1d")]
    r = _n(_pool() + looks)
    assert r.nested_cells_added == 1
    assert r.effective_trials == base + pd.UNMEASURED_CELL_K


def test_a_look_whose_w_is_not_flat_or_unknown_adds_one_each():
    """PLANT: a scaled look (lower-tail correlation to its parent as low as 0.53
    on live series) entered uncounted; a look with no w is counted, never
    assumed flat."""
    base = _n(_pool()).effective_trials
    r = _n(_pool() + [_look("S-1", w_form="volatility-scaled"),
                      _look("S-4", w_form=None)])
    assert r.nested_non_flat == 2
    assert r.effective_trials == base + 2


def test_the_writer_records_the_strategys_own_w_form_on_the_look(tmp_path):
    """PLANT (the gate's I6): `run_nested_test` left the registry's `w_form` None
    on the `-NESTED` trial, so the reader could not tell a flat look from an
    unknown one and would count every look."""
    for w in ("flat", "volatility-scaled"):
        sid = f"N994{w[0].upper()}"
        s = spawn(tmp_path / f"spawn-{sid}.jsonl", strategy_id=sid,
                  spawned_on="2026-08-28", shape="breakout",
                  convention_cutoff="2026-08-25", instrument="SPY", bar_size="1d",
                  origin="mechanism-cited",
                  origin_reference="Dennis & Eckhardt (1983)",
                  mechanism_stated=True, e_fields=E_FIELDS, w_form=w,
                  route="harness")
        pool = tmp_path / f"pool-{sid}.jsonl"
        rec = _station(pool, s)
        assert rec.status == "RAN"
        looks = [t for t in read(pool) if t.trial_id.endswith("-NESTED")]
        assert [t.w_form for t in looks] == [w]
        reading = pd.read_pool(read(pool), as_of="2026-08-28", interval="1d")
        assert reading.nested_looks == 1
        assert reading.nested_non_flat == (0 if w == "flat" else 1)


# ---- twins: what must not move ----------------------------------------------

def test_a_flat_look_in_a_counted_cell_adds_nothing():
    """TWIN: the look tests the development stream KC4 already tested; under
    R-CL-23's clustered count it is in its parent's cell (Bailey & Lopez de
    Prado: 'using M instead of N will overstate E[max{SR_n}]')."""
    assert (_n(_pool() + [_look("S-1")]).effective_trials
            == _n(_pool()).effective_trials)


def test_a_look_dated_after_as_of_is_not_read_and_the_count_is_order_free():
    """TWIN: point in time, monotonic, and independent of row order."""
    looks = [_look("S-2", ibs="NEW.US 1d", date="2026-11-25"),
             _look("S-5", w_form=None, date="2026-11-12")]
    trials = _pool() + looks
    early, late = _n(trials, "2026-11-11"), _n(trials, "2026-11-30")
    assert early.effective_trials == _n(_pool(), "2026-11-11").effective_trials
    assert early.effective_trials <= _n(trials).effective_trials <= late.effective_trials
    shuffled = list(trials)
    random.Random(994).shuffle(shuffled)
    assert _n(shuffled).effective_trials == _n(trials).effective_trials


def test_the_station_gates_nothing_which_the_count_rule_stands_on(tmp_path):
    """GUARD (R-CL994-1, G): the cell-level count of a look rests on the station
    gating nothing. If `gates` ever reads True the look shapes acceptance and
    Hansen (2005) counts it as exploration: this test then fails BY NAME, and the
    count rule must be re-ruled, not left to drift."""
    s = spawn(tmp_path / "spawn.jsonl", strategy_id="G994", spawned_on="2026-08-28",
              shape="breakout", convention_cutoff="2026-08-25", instrument="SPY",
              bar_size="1d", origin="mechanism-cited",
              origin_reference="Dennis & Eckhardt (1983)", mechanism_stated=True,
              e_fields=E_FIELDS, w_form="flat", route="harness")
    assert _station(tmp_path / "pool.jsonl", s).as_record()["gates"] is False


def _station(pool, strategy):
    truth = {f"t{i:03d}": ("A" if i < 10 else "B", "SMOOTHED") for i in range(20)}
    calls = {f"t{i:03d}": ("A" if i < 10 else "B", "FILTERED") for i in range(20)}
    r = random.Random(4)
    rets = {f"d{i:04d}": r.gauss(0.0005, 0.01) for i in range(300)}
    return rw.run_station(pool, strategy=strategy, dated_returns=rets,
                          benchmark_returns={d: 0.0003 for d in rets},
                          lag=measure_lag(calls, truth), median_hold_bars=10.0,
                          pool_returns={"other": [0.0001] * len(rets)},
                          run_on="2026-08-28", seed=7,
                          cost_basis="net of registry cost",
                          # F06 / CL-1469: no look without its composition
                          regime_labels={d: ("LOW_VOLATILITY_RANGE", "FILTERED") for d in rets})
