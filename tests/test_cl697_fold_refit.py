"""F176 / CL-697 (RULED f5c169cc): the sample-size door reads the walk-forward
WITH per-fold refit plus the holdout. Plants first: each `test_plant_*` is RED
on 1379b675 (the module and the wiring do not exist there)."""

from __future__ import annotations

import datetime as dt
import math
import pathlib
import random

import pytest

from adaptive_apex.research import fold_refit as fr
from adaptive_apex.research import spec_ensemble as se
from adaptive_apex.research import station_doors as sd

REPO = pathlib.Path(__file__).resolve().parents[1]
WARMUP = 5


def _rule(series, i, params, pos):
    n = params["N"]
    if i < n:
        return 0
    return 1 if series[i][1] > series[i - n][1] else 0


def _world(seed=7, n=1200, drift=0.0):
    rng = random.Random(seed)
    d0 = dt.date(2000, 1, 3)
    px, series = 100.0, []
    for k in range(n):
        px *= math.exp(drift + rng.gauss(0, 0.01))
        series.append(((d0 + dt.timedelta(days=k)).isoformat(), px))
    labels = {d: "calm" if k % 50 < 25 else "storm"
              for k, (d, _) in enumerate(series)}
    grid = [{"N": 3}, {"N": 10}, {"N": 20}, {"N": 40}]
    sb = sd.build(series, _rule, grid, cost=0.0005, labels=labels,
                  warmup=WARMUP)
    return series, sb


def test_plant_a_fold_selects_on_its_training_span_only():
    """The fault the refit exists to stop: a fold's selection that sees its
    own test span (the simulation's --plant-leak-fold). Every selector call
    must see only dates before its fold's test span, purge and embargo
    apart, and never a holdout date."""
    series, sb = _world()
    dates = [d for d, _ in sb.dated]
    seen = []

    def spy(train_dates):
        seen.append(list(train_dates))
        return True, ""

    purge = embargo = 7
    rr = fr.refit_reading(sb, spy, purge=purge, embargo=embargo)
    assert len(seen) == len(rr.folds) == fr.STEPS
    holdout = set(dates[sb.dev_n:])
    window = sb.dev_n // (fr.STEPS + 1)
    for i, train in enumerate(seen):
        split = window * (i + 1)
        assert not holdout & set(train)
        last_train = dates.index(train[-1])
        first_test = split + embargo
        assert last_train < first_test - purge - embargo
        assert len(train) == split - purge


def test_plant_the_merge_is_reread_on_each_training_span(monkeypatch):
    """The station's merge is fitted on the development span; a fold that
    reuses the development merge has read its own test span."""
    series, sb = _world()
    lengths = []
    real = se.merge_members

    def spy(gross, **kw):
        lengths.append({len(v) for v in gross.values()})
        return real(gross, **kw)

    monkeypatch.setattr(se, "merge_members", spy)
    rr = fr.refit_reading(sb, lambda t: (True, ""), purge=3, embargo=3)
    assert [ls for ls in lengths] == [{f.train_bars} for f in rr.folds]
    assert all(f.train_bars < sb.dev_n for f in rr.folds)


def test_plant_the_judge_door_reads_the_refit_reading():
    """The wiring: judge_survivor's g1 takes the refit reading's observations
    and MinTRL, and the pipeline hands the judge its selector."""
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    i = src.index("def judge_survivor(")
    body = src[i:src.index("\ndef ", i + 10)]
    call = body[body.index("g1 = assemble("):]
    call = call[:call.index(")\n")]
    assert "observations=_door_obs" in call
    assert "min_track_record=_door_mintrl" in call
    assert "fr.refit_reading(_sb, fold_select" in body
    assert "\"sample_reading\": _sample_reading" in body
    j = src.index("def run_cell_pipeline(")
    pipe = src[j:src.index("\ndef ", j + 10)]
    assert "fold_select=_fold_select" in pipe


def test_the_reading_is_the_refit_folds_then_the_holdout():
    series, sb = _world()
    rr = fr.refit_reading(sb, lambda t: (True, ""), purge=2, embargo=2)
    held = tuple(r for _, r in sb.dated[sb.dev_n:])
    assert rr.held == held
    oos = []
    for f in rr.folds:
        assert f.selected and len(f.returns) == f.test_bars
        oos.extend(f.returns)
    assert rr.returns == tuple(oos) + held
    assert rr.observations > len(held)
    rec = rr.record()
    assert rec["observations"] == rr.observations
    assert rec["purge"] == 2 and rec["embargo"] == 2
    assert "pilot" in rec["not_refit"]


def test_with_the_development_merge_a_fold_reproduces_the_judged_station():
    """Twin: rebuilding the station with the development span's own merge
    gives back the judge's net returns exactly, so a fold's returns differ
    from the judged station's only by the merge it re-read."""
    series, sb = _world()
    net = fr.station_net_on(sb, sb.station.bets)
    assert net == tuple(r for _, r in sb.dated)


def test_a_fold_its_training_span_does_not_select_reads_no_bars():
    series, sb = _world()
    calls = {"n": 0}

    def every_other(train):
        calls["n"] += 1
        return (calls["n"] % 2 == 0), "screen: absent on the training span"

    rr = fr.refit_reading(sb, every_other, purge=1, embargo=1)
    for f in rr.folds:
        if not f.selected:
            assert f.returns == () and "screen" in f.reason
    none = fr.refit_reading(sb, lambda t: (False, "toll gate"), purge=1,
                            embargo=1)
    assert none.returns == none.held
    assert any("holdout alone" in n for n in none.notes)


def test_max_hold_bars_is_the_longest_unchanged_nonzero_run():
    pos = {"a": [0, 1, 1, 1, 0, 1], "b": [1, 1, -1, -1, -1, -1, -1]}
    assert fr.max_hold_bars(pos, 6) == 4
    assert fr.max_hold_bars(pos, 3) == 2
    assert fr.max_hold_bars({"z": [0, 0]}, 2) == 0


def _old_capture(series, posmap, iidx, dated, dev_n, trips_bar, warmup):
    gross_dev = 0.0
    for d, _ in dated[:dev_n]:
        i = iidx[d]
        if i > warmup and posmap.get(i - 1):
            gross_dev += math.log(series[i][1] / series[i - 1][1])
    trips_dev = max(trips_bar * max(dev_n, 1) / 2, 1e-9)
    return gross_dev / trips_dev


def _old_screen(series, posmap, iidx, dated, dev_n, warmup):
    on_r, off_r = [], []
    for d, _ in dated[:dev_n]:
        i = iidx[d]
        if i <= warmup:
            continue
        r = math.log(series[i][1] / series[i - 1][1])
        (on_r if posmap.get(i - 1) else off_r).append(r)
    if len(on_r) < 2 or len(off_r) < 2:
        return False
    return sum(on_r) / len(on_r) > sum(off_r) / len(off_r)


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_the_moved_statistics_are_the_old_arithmetic(seed):
    """The toll gate's and the screen's statistics moved to one copy with
    the same arithmetic: equal to the struck inline code, bit for bit."""
    series, sb = _world(seed=seed)
    rng = random.Random(seed)
    posmap = {i: rng.random() < 0.5 for i in range(WARMUP, len(series))}
    iidx = {d: i for i, (d, _) in enumerate(series)}
    dated = list(sb.dated)
    dev_n = sb.dev_n
    tb = 0.07
    # F198 / CL-37 (2026-11-19, session A1): `capture_per_trip` now takes
    # COMPLETED round trips per bar, and the old inline code took FLIPS per bar
    # and halved them. The same arithmetic, one copy, is the old figure at
    # `tb` flips and the new one at `tb / 2` round trips (bit-exact: a halving).
    # ~~`trips_per_bar=tb) == _old_capture(`~~
    assert fr.capture_per_trip(series, posmap, iidx,
                               [d for d, _ in dated[:dev_n]], warmup=WARMUP,
                               trips_per_bar=tb / 2) == _old_capture(
        series, posmap, iidx, dated, dev_n, tb, WARMUP)
    assert fr.screen(series, posmap, iidx, [d for d, _ in dated[:dev_n]],
                     warmup=WARMUP).present == _old_screen(
        series, posmap, iidx, dated, dev_n, WARMUP)


def test_the_pipeline_keeps_one_copy_of_each_statistic():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    j = src.index("def run_cell_pipeline(")
    pipe = src[j:src.index("\ndef ", j + 10)]
    live = "\n".join(ln for ln in pipe.splitlines()
                     if not ln.strip().startswith("#"))
    assert "gross_dev +=" not in live
    assert "(on_r if posmap.get(i - 1) else off_r)" not in live
    assert live.count("_fr.capture_per_trip(") == 2
    assert live.count("_fr.screen(") == 2


def test_no_plan_reads_the_holdout_alone():
    series, sb = _world(n=200)
    rr = fr.refit_reading(sb, lambda t: (True, ""), purge=10_000,
                          embargo=10_000)
    assert rr.returns == rr.held
