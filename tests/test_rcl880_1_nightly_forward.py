"""R-CL880-1, built PROVISIONAL (F230, session A9, 2026-12-02): A5 (the minimum detectable separation on
every MEASURED reading) and B7 (the forward record written by the nightly, a budgeted slice a night, on the
500-bar window for census-adopted families, with a rotating re-check that demotes a family on its first
difference). research/R-CL880-1-forward-reading-ask.md, sections 3.8, 7.1 and 14.

Plants are RED on HEAD 347b573d (no `mds_per_bar`, no `build_record_nightly`, no `nightly_budget`); each
twin is the same path, healthy. The engine is replaced by a fake `follow` where the test is about the
ORCHESTRATION (which cells, which window, when to stop); the window's equality on the real engine is the
census's (`scripts/mc_rcl880_1_reading_and_walk.py`, K1b and K3/K5), not re-proved here.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import random

import pytest

from adaptive_apex.health import forward_separation as FS  # noqa: E402  (a plain import)


# ------------------------------------------------------------------ A5

def _sep_record(delta, seed=7, dates=30, a_side=25, sigma=0.02):
    rng = random.Random(seed)
    ds = [f"2026-01-{i + 1:02d}" for i in range(dates)]
    cells = []
    for passed, mu in ((False, delta), (True, 0.0)):
        for _ in range(a_side):
            cells.append({"passed": {"g": passed}, "forward": [[d, rng.gauss(mu, sigma)] for d in ds]})
    return cells


def test_plant_a_measured_reading_states_its_minimum_detectable_separation():
    s = FS.separation(_sep_record(0.0), "g", floor=20)
    assert s["state"] == "MEASURED"
    assert s["mds_per_bar"] == pytest.approx(2.80 * s["se_per_bar"])
    assert s["se_per_bar"] == pytest.approx(abs(s["mean_diff_per_bar"]) / abs(s["t"]))
    r = FS.live_receipt("2026-12-02", s, record="run_x.json", depth={})
    assert "smallest separation these 30 dates could detect at 80% power" in r.detail
    assert "a bound on this reading, not a claim about the door" in r.detail
    assert r.outcome == "GREEN"                                    # information, never an alarm


def test_twin_an_unmeasured_reading_states_no_bound():
    s = FS.separation(_sep_record(0.0, dates=5), "g", floor=20)
    assert s["state"] == "UNMEASURED" and "mds_per_bar" not in s
    assert "could detect" not in FS.live_receipt("2026-12-02", s, record="r", depth={}).detail


# ------------------------------------------------------------------ the nightly budget

def test_the_budget_is_capped_by_what_the_nightly_has_left():
    assert FS.nightly_budget(elapsed_s=100.0, limit_s=10800.0) == FS.NIGHTLY_BUDGET_S
    # 2026-12-01's shape: the run is near its limit, so the step walks only what is left less the reserve
    assert FS.nightly_budget(elapsed_s=9800.0, limit_s=10800.0) == pytest.approx(400.0)
    assert FS.nightly_budget(elapsed_s=10500.0, limit_s=10800.0) == 0.0
    assert FS.nightly_budget(elapsed_s=99999.0, limit_s=None) == FS.NIGHTLY_BUDGET_S


def test_no_time_left_writes_nothing_and_says_so(tmp_path):
    line = FS.nightly_step(tmp_path, run_on="2026-12-02", budget_s=0.0, clock=lambda: 0.0)
    assert "not walked tonight" in line
    assert not (tmp_path / FS.RECORD_DIR).exists()


def test_the_live_act_is_held_until_the_ruling():
    """PROVISIONAL pin: retire deliberately when Hussain rules R-CL880-1 and NIGHTLY_WRITES is set."""
    assert FS.NIGHTLY_WRITES is False


# ------------------------------------------------------------------ B7, on a fake engine

BARS = 900


def _world(tmp_path, cells):
    """`cells`: [(strategy_id, family, instrument)]. One daily series per instrument, 900 weekdays,
    every verdict 40 bars before the end."""
    (tmp_path / "data" / "loop_state").mkdir(parents=True)
    (tmp_path / "data" / "cache").mkdir(parents=True)
    rng = random.Random(11)
    dates, d = [], dt.date(2020, 1, 1)
    while len(dates) < BARS:
        if d.weekday() < 5:
            dates.append(d.isoformat())
        d += dt.timedelta(days=1)
    for sym in sorted({c[2] for c in cells}):
        px, lines = 100.0, ["date,close"]
        for day in dates:
            px *= math.exp(rng.gauss(0, 0.01))
            lines.append(f"{day},{px:.6f}")
        (tmp_path / "data" / "cache" / f"{sym}_daily.csv").write_text("\n".join(lines) + "\n")
    verdict = dates[BARS - 40]
    rows = [{"strategy_id": sid, "family": fam, "instrument": sym, "interval": "1d", "run_on": verdict,
             "data": {"consumed": {"last": verdict}}, "g1_state": "FAILED", "g1_doors": {}}
            for sid, fam, sym in cells]
    (tmp_path / "data" / "loop_state" / "bg_failures.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows))
    return dates[-1]


def _engine(monkeypatch, *, path_dependent=frozenset()):
    """A fake `follow`: the last five bars' returns, plus, for a PATH-DEPENDENT family, the first close
    of the series it is handed (so the 500-bar window changes it). Records each call's series length."""
    calls = []

    def fake(row, series):
        calls.append((row.get("strategy_id"), len(series)))
        fwd = [[series[i][0], series[i][1] / series[i - 1][1] - 1.0] for i in range(len(series) - 5,
                                                                                    len(series))]
        if row.get("family") in path_dependent:
            fwd = [[d, x + series[0][1] * 1e-6] for d, x in fwd]
        return {"strategy_id": row.get("strategy_id"), "family": row.get("family"),
                "instrument": row.get("instrument"), "decides": False,
                "passed": {g: FS.gate_passed(row, g) for g in FS.LIVE_GATES}, "forward": fwd}
    monkeypatch.setattr(FS, "follow", fake)
    return calls


class Tick:
    """A seconds counter the test owns: each read advances `step` (no wall clock)."""
    def __init__(self, step=1.0):
        self.t, self.step = 0.0, step

    def __call__(self):
        self.t += self.step
        return self.t


def test_twin_a_window_family_walks_the_window_and_another_family_walks_full(tmp_path, monkeypatch):
    as_of = _world(tmp_path, [("S1", "rsi2_trend", "AAA"), ("S2", "ma_crossover", "AAA")])
    calls = _engine(monkeypatch)
    rec = FS.build_record_nightly(tmp_path, as_of=as_of, run_on=as_of, budget_s=1e9, clock=Tick())
    by = {c["strategy_id"]: c for c in rec["cells"]}
    assert by["S2"]["walk"] == "full"                       # not census-adopted: never on the window
    assert rec["walk"]["rechecked"] == 1                    # rsi2_trend's one re-check, both walks
    assert rec["walk"]["window_demoted"] == {}
    assert rec["walk"]["complete"] is True and rec["walk"]["never_walked"] == 0
    lens = sorted(n for _, n in calls)
    # the window slice (500 bars before the verdict's bar, through the end: 540) and the full series
    assert FS.WINDOW_BARS + 40 in lens and BARS in lens
    assert all(c["decides"] is False for c in rec["cells"])


def test_plant_a_path_dependent_family_is_demoted_by_the_re_check(tmp_path, monkeypatch):
    as_of = _world(tmp_path, [("S1", "rsi2_trend", "AAA"), ("S2", "rsi2_trend", "BBB")])
    _engine(monkeypatch, path_dependent={"rsi2_trend"})
    rec = FS.build_record_nightly(tmp_path, as_of=as_of, run_on=as_of, budget_s=1e9, clock=Tick())
    assert "rsi2_trend" in rec["walk"]["window_demoted"]
    assert all(c["walk"].startswith("full") for c in rec["cells"])   # demoted from tonight on
    # and the demotion is carried: the next night walks it full without re-checking it
    rec2 = FS.build_record_nightly(tmp_path, as_of=as_of, run_on=as_of, budget_s=1e9, clock=Tick(),
                                   prior=rec)
    assert "rsi2_trend" in rec2["walk"]["window_demoted"] and rec2["walk"]["rechecked"] == 0


def test_plant_the_budget_stops_the_walk_and_the_next_night_resumes(tmp_path, monkeypatch):
    cells = [(f"S{i:02d}", "opex_week", f"I{i:02d}") for i in range(10)]
    as_of = _world(tmp_path, cells)
    _engine(monkeypatch)
    # each clock read advances 1 s; the budget admits a few cells only
    rec = FS.build_record_nightly(tmp_path, as_of=as_of, run_on=as_of, budget_s=5.0, clock=Tick())
    w = rec["walk"]
    assert w["complete"] is False and 0 < w["walked"] < 10
    assert w["never_walked"] == 10 - w["walked"] and rec["cells_total"] == 10
    assert rec["excluded_and_counted"].get("not walked yet: the nightly's budget ran out first")
    walked1 = {c["strategy_id"] for c in rec["cells"] if c.get("forward")}
    rec2 = FS.build_record_nightly(tmp_path, as_of=as_of, run_on=as_of, budget_s=5.0, clock=Tick(),
                                   prior=rec)
    fresh2 = {c["strategy_id"] for c in rec2["cells"] if c.get("walked_as_of") and c.get("walk")
              and c["strategy_id"] not in walked1}
    assert fresh2, "the second night walks cells the first never reached, before re-walking any"
    assert rec2["walk"]["carried"] >= len(walked1) - rec2["walk"]["walked"]
    # carried cells keep their forward
    assert {c["strategy_id"] for c in rec2["cells"] if c.get("forward")} >= walked1


def test_twin_an_ample_budget_walks_every_cell_in_one_night(tmp_path, monkeypatch):
    cells = [(f"S{i:02d}", "opex_week", f"I{i:02d}") for i in range(10)]
    as_of = _world(tmp_path, cells)
    _engine(monkeypatch)
    rec = FS.build_record_nightly(tmp_path, as_of=as_of, run_on=as_of, budget_s=1e9, clock=Tick())
    assert rec["walk"]["complete"] is True and rec["walk"]["walked"] == 10


def test_the_record_is_written_whole_and_its_walk_rides_on_the_receipts(tmp_path, monkeypatch):
    as_of = _world(tmp_path, [("S1", "rsi2_trend", "AAA")])
    _engine(monkeypatch)
    line = FS.nightly_step(tmp_path, run_on=as_of, budget_s=1e9, clock=Tick())
    assert line.startswith(f"FORWARD RECORD ({as_of}): run_{as_of}.json"), line
    d = tmp_path / FS.RECORD_DIR
    assert [p.name for p in d.iterdir()] == [f"run_{as_of}.json"]   # no temporary file left
    rs = FS.live_receipts("2026-12-03", str(tmp_path))
    assert rs and all("record written by the nightly on" in r.inputs_note for r in rs)


def test_plant_a_torn_newest_record_is_passed_over_not_trusted(tmp_path):
    d = tmp_path / FS.RECORD_DIR
    d.mkdir(parents=True)
    (d / "run_2026-12-01.json").write_text(json.dumps({"as_of": "2026-12-01", "cells": [{"x": 1}]}) + "\n")
    (d / "run_2026-12-02.json").write_text('{"as_of": "2026-12-02", "cells": [')      # cut mid-write
    prior = FS.readable_prior(tmp_path)
    assert prior is not None and prior["as_of"] == "2026-12-01"
    assert FS.readable_prior(tmp_path / "nowhere") is None
