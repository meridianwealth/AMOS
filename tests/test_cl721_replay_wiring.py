"""CL-721 (F01): the point-in-time replay and the holdout reservation, wired RECORD-ONLY.

RULED by Hussain:
- CL-721 "a" (ledger 98402954): record beside every judgement first, then decide once the owed
  simulations show it should.
- R-L02-1 (1f14895b): the replay runs INSIDE the creation judge, in the same act as the holdout read,
  recording only; the reservation is written at a cell's first visit, recording only.
- R-L02-2 (2e7ed7a7): a replay of the window a strategy was selected on NEVER counts as forward
  evidence for sizing, even when ADMISSIBLE.

THE GAP: `pit_replay.py` and `holdout.reserve_dated` were built and called by no judgement.

Plants are RED on HEAD; twins are GREEN. Nothing here reads a live store: every ledger is a temp file.
"""
from __future__ import annotations

import ast
import json
import math
import random
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import pit_replay as pr  # noqa: E402

LOOP = REPO / "scripts" / "loop_background.py"
FAMILY = "ma_cross"


def _series(n=900, seed=7):
    rng, px, out, d = random.Random(seed), 100.0, [], date(2020, 1, 1)
    for i in range(n):
        px *= math.exp(rng.gauss(0.0003, 0.01))
        out.append(((d + timedelta(days=i)).isoformat(), px))
    return out


def _labels(series):
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    return filtered_labels([{"ts": d, "close": p} for d, p in series])


def _point():
    import scripts.run_specifications as rs
    return dict(rs.GRIDS[FAMILY][1])


def _kw(tmp_path, series, **over):
    import scripts.run_specifications as rs
    kw = dict(sid="S1", family=FAMILY, instrument="X.US", bar_size="1d", series=series,
              dev_end_i=int(0.75 * (len(series) - rs.WARMUP)) + rs.WARMUP, params=_point(),
              candidate_basis="pre-registered", cost_side=0.0005, labels=_labels(series),
              pool_path=tmp_path / "pool.jsonl", reservation_path=tmp_path / "res.jsonl",
              ledger_path=tmp_path / "pit_replays.jsonl", run_on="2026-11-16")
    kw.update(over)
    return kw


# ------------------------------------------------------------------ the helper --

def test_plant_a_judged_cell_is_replayed_and_recorded_once(tmp_path):
    """RED on HEAD: there is no judge-side replay at all."""
    s = _series()
    b = pr.replay_judged(**_kw(tmp_path, s))
    assert b["state"] == "replayed", b
    assert b["engine"] == "point" and b["decides"] is False
    assert isinstance(b["paper_sharpe"], float)
    rows = [json.loads(l) for l in (tmp_path / "pit_replays.jsonl").read_text().splitlines()]
    assert len(rows) == 1 and rows[0]["strategy_id"] == "S1" and rows[0]["look_number"] == 1


def test_plant_a_second_call_on_the_same_window_is_not_a_second_look(tmp_path):
    s = _series()
    pr.replay_judged(**_kw(tmp_path, s))
    b = pr.replay_judged(**_kw(tmp_path, s))
    assert b["state"] == "already_replayed"
    assert len((tmp_path / "pit_replays.jsonl").read_text().splitlines()) == 1


def test_plant_a_replay_is_never_forward_evidence_even_when_admissible(tmp_path):
    """R-L02-2: the window the strategy was selected on is never sizing evidence."""
    s = _series()
    from adaptive_apex.research.holdout_reservation import reserve
    import scripts.run_specifications as rs
    # F199 / CL-59 R1 (RULED, addendum 1316): ADMISSIBLE now means the window's bars are after the
    # family's last fix. This synthetic series starts in 2020, before the real family was fixed,
    # so the plant supplies a fix register under which its window is unseen; the assertions are
    # unchanged.
    kw = _kw(tmp_path, s, fix_register={"families": {FAMILY: {"fixed_on": "2019-12-31T00:00:00Z"}}})
    n_ret = len(s) - rs.WARMUP
    reserve(kw["reservation_path"], instrument="X.US", bar_size="1d", series_end=s[-1][0],
            total_bars=n_ret, boundary_index=kw["dev_end_i"] - rs.WARMUP,
            boundary_date=s[kw["dev_end_i"]][0], reserved_on="2026-01-01")
    b = pr.replay_judged(**kw)
    assert b["admissibility"] == pr.ADMISSIBLE
    assert b["forward_evidence"] is False and "R-L02-2" in b["forward_evidence_reason"]


def test_plant_a_station_is_replayed_on_the_averaged_engine(tmp_path):
    """The loop judges the station (F12): the replay must replay the judged object."""
    import scripts.run_specifications as rs
    from adaptive_apex.testing import averaged_position as ap
    from adaptive_apex.research import spec_ensemble as se
    from adaptive_apex.research.station_doors import member_key
    grid = [dict(g) for g in rs.GRIDS[FAMILY][0][:3]]
    keys = sorted(member_key(p) for p in grid)
    by = {member_key(p): p for p in grid}
    # F199 Part 2: a station carries the span its merge read, from which the basis is derived
    station = {ap.STATION_KEY: {"members": keys, "member_params": [by[k] for k in keys],
                                "bets": sorted([[k] for k in keys]),
                                "weighting": sorted(se.WEIGHTINGS)[0],
                                "merge_window": "development"}}
    b = pr.replay_judged(**_kw(tmp_path, _series(), params=station))
    assert b["state"] == "replayed", b
    assert b["engine"] == "averaged"


def test_plant_a_failure_inside_the_replay_is_recorded_never_raised(tmp_path):
    b = pr.replay_judged(**_kw(tmp_path, _series(), family="no_such_family"))
    assert b["state"] == "error" and b["reason"]
    b2 = pr.replay_judged(**_kw(tmp_path, _series(), dev_end_i=3))
    assert b2["state"] == "refused"         # the replay's own refusal, by name


def test_twin_the_full_series_candidate_is_still_refused_by_name(tmp_path):
    # F199 Part 2: a caller's literal no longer sets the basis; a station whose merge read the
    # full series DERIVES "full-series", and the refusal by name is unchanged
    import scripts.run_specifications as rs
    from adaptive_apex.testing import averaged_position as ap
    from adaptive_apex.research import spec_ensemble as se
    from adaptive_apex.research.station_doors import member_key
    grid = [dict(g) for g in rs.GRIDS[FAMILY][0][:3]]
    keys = sorted(member_key(p) for p in grid)
    by = {member_key(p): p for p in grid}
    station = {ap.STATION_KEY: {"members": keys, "member_params": [by[k] for k in keys],
                                "bets": sorted([[k] for k in keys]),
                                "weighting": sorted(se.WEIGHTINGS)[0], "merge_window": "full"}}
    b = pr.replay_judged(**_kw(tmp_path, _series(), params=station))
    assert b["state"] == "refused" and "full series" in b["reason"].lower().replace("-", " ")


def test_plant_the_first_look_index_reads_only_what_was_appended(tmp_path):
    p = tmp_path / "pool.jsonl"
    p.write_text(json.dumps({"event": "REGISTERED", "family": "f", "instrument_bar_size": "A 1d",
                             "date": "2026-02-01", "trial_id": "T1"}) + "\n")
    idx = pr.FirstLookIndex()
    assert idx.first_look(p, instrument="A", family="f") == ("2026-02-01", "T1")
    off = idx.offset
    with p.open("a") as fh:
        fh.write(json.dumps({"event": "REGISTERED", "family": "f", "instrument_bar_size": "A 1d",
                             "date": "2026-01-01", "trial_id": "T0"}) + "\n")
    assert idx.first_look(p, instrument="A", family="f") == ("2026-01-01", "T0")
    assert idx.offset > off
    assert pr.first_look([json.loads(l) for l in p.read_text().splitlines()],
                         instrument="A", family="f") == ("2026-01-01", "T0")


# ------------------------------------------------------------------ the loop --

def _func(name):
    tree = ast.parse(LOOP.read_text(encoding="utf-8"))
    return next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)


def _calls(fn, name):
    return [c for c in ast.walk(fn) if isinstance(c, ast.Call)
            and (getattr(c.func, "id", None) == name or getattr(c.func, "attr", None) == name)]


def test_plant_the_judge_replays_in_its_own_act_and_records_the_block():
    fn = _func("judge_survivor")
    assert len(_calls(fn, "replay_judged")) == 1
    src = ast.unparse(fn)
    assert "'paper_replay':" in src or '"paper_replay":' in src


def test_twin_the_replay_block_decides_nothing():
    """Record only (R-L02-1): the block's name is read nowhere in the judge but the row."""
    fn = _func("judge_survivor")
    uses = [n for n in ast.walk(fn) if isinstance(n, ast.Name) and n.id == "_paper_replay"]
    assert len(uses) == 2           # assigned once, written onto the row once


def test_plant_the_cell_reserves_its_holdout_at_its_first_visit():
    fn = _func("run_cell_pipeline")
    assert _calls(fn, "reserve_dated"), "the reservation is written at the cell's first visit"
