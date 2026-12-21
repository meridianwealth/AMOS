"""F16 / CL-1116: a T1 state row says WHEN it was stepped and WHAT the forward tail guard read.

The gap (research/R-CL1116-step-time-and-reading.md section 3): a `data/tester/t1_state.jsonl` row carried
the bar's date (`last_date`) and the release, never when the step ran, so lateness (step day minus bar day)
was unreadable; and the guard's reading reached only the change-only period row, so a week of identical
non-OK readings collapsed to one row and could not be counted.

PLANTS (red before the build): the stamp on the row, the day count over a week, the averaged and delayed
paths, and the runner threading one instant read in `main`. TWINS (green before and after): a caller that
passes nothing gets the row exactly as before, and a no-bar cycle still writes nothing.
"""
from __future__ import annotations

import ast
import inspect
import json
from pathlib import Path

from adaptive_apex.testing import averaged_position as ap
from adaptive_apex.testing import per_bar_writes as pbw
from adaptive_apex.testing import t1_paper as tp

REPO = Path(__file__).resolve().parents[1]
SERIES = [(f"2026-01-{i:02d}", 100.0 + i) for i in range(1, 29)]
NEW_FIELDS = {"stepped_on", "stepped_at", "tail_reading", "tail_non_ok_days", "tail_non_ok_last",
              "tail_counted_since"}


def _rows(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def _tail(state="OK", trusted=20, excluded=0, enforced=True):
    # the shape `forward_series.ForwardSeries.record()` gives, with fields the step must NOT copy
    return {"policy": "enforce", "enforced": enforced, "bars_excluded": excluded, "bars_kept": 20,
            "state": state, "trusted": trusted, "basis": "b", "data_file": "f.csv", "note": "n",
            "last_kept": "2026-01-20", "rule": "R-TB-4 at the forward stage (CL-482)"}


def _rec(day, at, tail=None):
    return {"stepped_on": day, "stepped_at": at, "tail": tail if tail is not None else _tail()}


def _step(st, tel, n, monkeypatch, **kw):
    monkeypatch.setattr(tp, "_rule_signals", lambda f, p, s: {d: 1 for d, _ in SERIES})
    return tp.step_paper(st, tel, strategy_id="S", family="planted", instrument="X", params={},
                         series=SERIES[:n], cost_side=0.001, start_after=SERIES[9][0], **kw)


def _step_avg(st, tel, n, monkeypatch, **kw):
    # `step_paper_averaged` imports `position_path` at call time from its module
    monkeypatch.setattr(ap, "position_path", lambda f, p, s: {d: 1.0 for d, _ in s})
    return tp.step_paper_averaged(st, tel, strategy_id="S", family="planted", instrument="X",
                                  params={}, series=SERIES[:n], cost_side=0.001,
                                  start_after=SERIES[9][0], **kw)


# --------------------------------------------------------------------------- plants


def test_plant_a_bar_row_carries_its_step_day_and_instant(tmp_path, monkeypatch):
    st, tel = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    _step(st, tel, 20, monkeypatch, step_record=_rec("2026-01-21", "2026-01-21T09:30:00+00:00"))
    row = _rows(st)[-1]
    assert row["last_date"] == "2026-01-20"
    assert row["stepped_on"] == "2026-01-21" and row["stepped_at"] == "2026-01-21T09:30:00+00:00"
    # lateness is now readable from the row alone: step day minus bar day
    assert row["tail_reading"] == {"state": "OK", "trusted": 20, "bars_excluded": 0, "enforced": True}


def test_plant_a_week_of_identical_non_ok_readings_counts_seven_days_not_one(tmp_path, monkeypatch):
    st, tel = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    _step(st, tel, 20, monkeypatch, step_record=_rec("2026-01-21", "2026-01-21T09:00:00+00:00"))
    bad = _tail(state="STALE_TAIL", trusted=None, enforced=False)
    for day in range(22, 29):
        for hour in ("09", "15"):               # two cycles a day: a day counts once
            _step(st, tel, 20, monkeypatch,
                  step_record=_rec(f"2026-01-{day}", f"2026-01-{day}T{hour}:00:00+00:00", bad))
    last = _rows(st)[-1]
    assert last["tail_non_ok_days"] == 7
    assert last["tail_non_ok_last"] == "2026-01-28"
    assert last["tail_counted_since"] == "2026-01-21"
    assert last["tail_reading"]["state"] == "STALE_TAIL"


def test_plant_the_count_writes_at_most_one_row_a_day_while_the_reading_is_non_ok(tmp_path, monkeypatch):
    st, tel = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    _step(st, tel, 20, monkeypatch, step_record=_rec("2026-01-21", "2026-01-21T09:00:00+00:00"))
    n0 = len(_rows(st))
    bad = _tail(state="STALE_TAIL", trusted=None, enforced=False)
    for day in (22, 23, 24):
        for hour in ("08", "12", "16", "20"):
            _step(st, tel, 20, monkeypatch,
                  step_record=_rec(f"2026-01-{day}", f"2026-01-{day}T{hour}:00:00+00:00", bad))
    assert len(_rows(st)) - n0 == 3              # one a day, not one a cycle


def test_plant_an_ok_reading_after_a_non_ok_run_keeps_the_count(tmp_path, monkeypatch):
    st, tel = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    bad = _tail(state="STALE_TAIL", trusted=None, enforced=False)
    _step(st, tel, 20, monkeypatch, step_record=_rec("2026-01-21", "2026-01-21T09:00:00+00:00", bad))
    _step(st, tel, 20, monkeypatch, step_record=_rec("2026-01-22", "2026-01-22T09:00:00+00:00", bad))
    _step(st, tel, 21, monkeypatch, step_record=_rec("2026-01-23", "2026-01-23T09:00:00+00:00"))
    last = _rows(st)[-1]
    assert last["tail_reading"]["state"] == "OK" and last["tail_non_ok_days"] == 2


def test_plant_a_legacy_prior_row_starts_the_count_and_says_since_when(tmp_path, monkeypatch):
    st, tel = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    _step(st, tel, 20, monkeypatch)                        # a row from before the build
    assert not NEW_FIELDS & set(_rows(st)[-1])
    bad = _tail(state="STALE_TAIL", trusted=None, enforced=False)
    _step(st, tel, 20, monkeypatch, step_record=_rec("2026-01-25", "2026-01-25T09:00:00+00:00", bad))
    last = _rows(st)[-1]
    assert last["tail_counted_since"] == "2026-01-25"      # never back-filled
    assert last["tail_non_ok_days"] == 1


def test_plant_the_averaged_step_carries_the_same_record(tmp_path, monkeypatch):
    st, tel = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    _step_avg(st, tel, 20, monkeypatch, step_record=_rec("2026-01-21", "2026-01-21T09:30:00+00:00"))
    row = _rows(st)[-1]
    assert row["stepped_on"] == "2026-01-21" and row["tail_reading"]["state"] == "OK"


def test_plant_the_sub_day_paths_forward_the_record(tmp_path, monkeypatch):
    for outer, inner in ((tp.step_paper, "_step_paper_delayed"),
                         (tp.step_paper_averaged, "_step_averaged_delayed")):
        assert "step_record" in inspect.signature(getattr(tp, inner)).parameters
        seen = {}
        monkeypatch.setattr(tp, inner, lambda *a, **k: seen.update(k) or {})
        delay = tp.FillDelay(seconds=60, basis="planted")
        outer(tmp_path / "s.jsonl", tmp_path / "t.jsonl", strategy_id="S", family="planted",
              instrument="X", params={}, series=SERIES[:20], cost_side=0.001,
              start_after=SERIES[9][0], delay=delay, step_record=_rec("d", "t"))
        assert seen.get("step_record") == _rec("d", "t"), inner


def test_plant_the_runner_reads_one_instant_in_main_and_threads_it_to_every_step():
    src = (REPO / "scripts" / "t1_paper_run.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Name) and n.func.id == "_step"]
    assert calls, "the runner's step call moved"
    for c in calls:
        assert "step_record" in {k.arg for k in c.keywords}
    assert '"--stepped-at"' in src
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    nows = [n for n in ast.walk(main) if isinstance(n, ast.Attribute) and n.attr == "now"]
    assert len(nows) == 1, "S8: the instant is read once, in main"


# --------------------------------------------------------------------------- twins


def test_twin_a_caller_that_passes_nothing_gets_the_row_exactly_as_before(tmp_path, monkeypatch):
    st, tel = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    _step(st, tel, 20, monkeypatch)
    assert not NEW_FIELDS & set(_rows(st)[-1])


def test_twin_a_no_bar_cycle_still_writes_nothing(tmp_path, monkeypatch):
    st, tel = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    _step(st, tel, 20, monkeypatch)
    n = len(_rows(st))
    _step(st, tel, 20, monkeypatch)
    assert len(_rows(st)) == n


def test_twin_a_new_instant_alone_writes_nothing(tmp_path, monkeypatch):
    """The stamp is the row's own: IGNORED in the comparison, so R-CL521-1 (viii) holds."""
    st, tel = tmp_path / "s.jsonl", tmp_path / "t.jsonl"
    kw = {}
    if "step_record" in inspect.signature(tp.step_paper).parameters:
        kw = {"step_record": _rec("2026-01-21", "2026-01-21T09:00:00+00:00")}
    _step(st, tel, 20, monkeypatch, **kw)
    n = len(_rows(st))
    if kw:
        kw = {"step_record": _rec("2026-01-22", "2026-01-22T17:00:00+00:00")}
    _step(st, tel, 20, monkeypatch, **kw)
    assert len(_rows(st)) == n


def test_plant_the_stamp_is_ignored_by_the_state_comparison():
    assert {"stepped_on", "stepped_at"} <= pbw.IGNORED[pbw.STATE]
    assert not {"tail_reading", "tail_non_ok_days", "tail_non_ok_last"} & pbw.IGNORED[pbw.STATE]
