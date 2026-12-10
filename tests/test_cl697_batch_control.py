"""F176 / CL-697 (RULED f5c169cc): each weekly judged batch is controlled with
BHY at q 0.05. Plants first: each `test_plant_*` is RED on 5b815eb8 (no
batch control exists there; a final pass went straight to bg_passes.jsonl)."""

from __future__ import annotations

import importlib.util
import json
import pathlib

import pytest

from adaptive_apex.research import batch_control as bc
from adaptive_apex.research import look_ledger as ll

REPO = pathlib.Path(__file__).resolve().parents[1]
MON = "2026-11-09"     # ISO week 2026-W46
NEXT = "2026-11-16"    # 2026-W47


def _row(i, p, run_on=MON, final=True):
    return {"batch_id": f"BG-S-{i:04d}", "strategy_id": f"S-{i:04d}",
            "instrument": f"I{i}", "family": "trend", "interval": "1d",
            "run_on": run_on, "door_p": p, "final_pass": final}


def test_plant_a_week_of_per_cell_passes_is_controlled_not_admitted():
    """The fault: 30 cells each clearing their own 5% in a week of 600 are
    all admitted. Under BHY over the week only true discoveries survive."""
    nulls_that_passed = [_row(i, 0.01 + 0.001 * i) for i in range(30)]
    real = [_row(100 + i, 1e-7) for i in range(5)]
    fails = [_row(1000 + i, 0.5, final=False) for i in range(565)]
    due = bc.close_due(run_on=NEXT, pending=nulls_that_passed + real,
                       passes=[], failures=fails, controls=[])
    assert len(due.closes) == 1
    wc = due.closes[0]
    assert wc.control.m == 600
    assert {r["batch_id"] for r in wc.promoted} == {r["batch_id"] for r in real}
    assert len(wc.refused) == 30
    assert all(r["final_pass"] is False and r["final_pass_before_batch"]
               for r in wc.refused)


def test_plant_the_pipeline_writes_a_pass_pending_and_main_closes_weeks():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    j = src.index("def run_cell_pipeline(")
    pipe = src[j:src.index("\ndef ", j + 10)]
    live = "\n".join(ln for ln in pipe.splitlines()
                     if not ln.strip().startswith("#"))
    assert "open_append(PENDING, \"a\"" in live      # F176 / CL-1184: through the lock (F200 owed move)
    assert "PASSES.open(" not in live
    assert "_ccm.registration_need(" not in live
    m = src.index("def main()")
    body = src[m:src.index("\ndef ", m + 10)]
    close = body.index("_bc.close_due(")
    assert close < body.index("idx = {c: 0 for c in classes}")
    assert "_ccm.registration_need(" in body[close:]


def test_plant_the_judged_row_carries_its_door_p():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    i = src.index("def judge_survivor(")
    body = src[i:src.index("\ndef ", i + 10)]
    assert "\"door_p\": _door_p" in body
    assert "_bc.door_p(" in body


def test_no_week_closes_while_it_is_still_the_current_week():
    due = bc.close_due(run_on="2026-11-15", pending=[_row(1, 1e-9)],
                       passes=[], failures=[], controls=[])
    assert due.closes == ()


def test_a_row_without_a_p_counts_in_m_and_is_never_promoted():
    pend = [_row(1, None), _row(2, 1e-9)]
    wc = bc.close_due(run_on=NEXT, pending=pend, passes=[],
                      failures=[_row(3, None, final=False)],
                      controls=[]).closes[0]
    assert wc.control.m == 3 and wc.control.m_unscored == 2
    assert [r["batch_id"] for r in wc.promoted] == ["BG-S-0002"]


def test_the_bh_reading_is_recorded_beside_the_bhy_verdict():
    pend = [_row(i, 0.004) for i in range(10)]
    fails = [_row(100 + i, 0.9, final=False) for i in range(10)]
    wc = bc.close_due(run_on=NEXT, pending=pend, passes=[], failures=fails,
                      controls=[]).closes[0]
    rec = wc.record(closed_on=NEXT)
    assert rec["q"] == 0.05 and rec["ruling"] == "f5c169cc"
    assert len(rec["bh_reading"]) >= len(rec["promoted"])
    # the verdict is BHY's: identical to look_ledger's own control
    looks = [ll.Look(r["batch_id"], r["door_p"]) for r in pend + fails]
    assert set(rec["promoted"]) == set(ll.phase_end_control(
        looks, phase="x").discoveries)


def test_a_resolved_pending_row_is_never_closed_again():
    pend = [_row(1, 1e-9)]
    first = bc.close_due(run_on=NEXT, pending=pend, passes=[], failures=[],
                         controls=[])
    promoted = list(first.closes[0].promoted)
    again = bc.close_due(run_on=NEXT, pending=pend, passes=promoted,
                         failures=[], controls=[first.closes[0].record(
                             closed_on=NEXT)])
    assert again.closes == () and again.late == ()


def test_a_late_row_is_quarantined_not_joined_to_the_next_week():
    """Replaces `test_a_late_row_joins_the_next_week_to_close`, which pinned
    provisional (b) of addendum 1251 as built; Hussain sent (b) back and
    ruled QUARANTINE (ledger note 389323d5). Same planted world: the late row
    is refused at once, never promoted, and the next week's m holds only its
    own row (1, not 2)."""
    ctl = [{"week": bc.week_of(MON)}]
    late = _row(7, 1e-9, run_on=MON)
    wait = bc.close_due(run_on=NEXT, pending=[late], passes=[], failures=[],
                        controls=ctl)
    assert wait.closes == () and wait.late == ()
    assert [r["batch_control"]["decision"] for r in wait.quarantined] == [bc.REFUSED_LATE]
    ctl = ctl + [wait.quarantine_record]
    nxt = _row(8, 1e-9, run_on=NEXT)
    due = bc.close_due(run_on="2026-11-23", pending=[late, nxt], passes=[],
                       failures=list(wait.quarantined), controls=ctl)
    wc = due.closes[0]
    assert wc.week == bc.week_of(NEXT) and wc.control.m == 1
    assert not any(r.get("batch_late_from") for r in wc.promoted)


def test_week_of_is_iso():
    assert bc.week_of("2026-11-16") == "2026-W47"
    assert bc.week_of("2027-01-01") == "2026-W53"


def test_door_p_is_the_door_at_95():
    # p <= 0.05 exactly where MinTRL <= n (the door's identity)
    from adaptive_apex.research.deflated_sharpe import (
        minimum_track_record_length)
    for sr, n in ((0.05, 2000), (0.03, 2000), (0.04, 1500)):
        p = bc.door_p(sharpe=sr, observations=n, skewness=0.0, kurtosis=3.0)
        mt = minimum_track_record_length(sharpe=sr, threshold=0.0,
                                         skewness=0.0, kurtosis=3.0)
        assert (p <= 0.05) == (n >= mt)


def _lb(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "lb697", REPO / "scripts" / "loop_background.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for name in ("PASSES", "FAILURES", "PENDING"):
        monkeypatch.setattr(m, name, tmp_path / f"{name}.jsonl")
    monkeypatch.setattr(m, "_PRIOR_READS_AT", ())
    monkeypatch.setattr(m, "_PRIOR_ROWS_AT", ())
    return m


def _write(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows),
                    encoding="utf-8")


def test_the_prior_readers_count_an_open_pending_pass_and_a_resolved_one_once(
        tmp_path, monkeypatch):
    m = _lb(tmp_path, monkeypatch)
    open_ = _row(1, 1e-9)
    resolved = _row(2, 0.03)
    refused = dict(resolved, final_pass=False,
                   batch_control={"decision": "REFUSED"})
    _write(m.PENDING, [open_, resolved])
    _write(m.FAILURES, [refused])
    _write(m.PASSES, [])
    reads = m._prior_cell_reads()
    assert reads[("I1", "trend", "1d")] == 1
    assert reads[("I2", "trend", "1d")] == 1
    rows = m._prior_cell_rows()
    assert rows[("I1", "trend", "1d")][0]["final_pass"] is True
    assert rows[("I2", "trend", "1d")] == [{"run_on": MON,
                                            "final_pass": False}]


def test_plant_the_week_is_the_judgement_day_not_the_cells_data_date():
    """Measured on the stores: in continuous mode a row's `run_on` is the
    cell's DATA date, so 427 of 6,601 rows fell into earlier weeks. Two
    judgements made the same week on data dated years apart are ONE family."""
    a = dict(_row(1, 1e-9, run_on="2022-10-14 02:00"), judged_on=MON)
    b = dict(_row(2, 0.5, run_on="2025-04-23", final=False), judged_on=MON)
    wc = bc.close_due(run_on=NEXT, pending=[a], passes=[], failures=[b],
                      controls=[]).closes[0]
    assert wc.week == bc.week_of(MON) and wc.control.m == 2


def test_plant_the_pipeline_stamps_the_judgement_day():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    j = src.index("def run_cell_pipeline(")
    pipe = src[j:src.index("\ndef ", j + 10)]
    stamp = pipe.index('row["judged_on"] = run_on')
    assert stamp < pipe.index("if not final:")


def test_a_row_written_before_the_stamp_keys_on_its_run_on():
    assert bc.judged_week({"run_on": MON}) == bc.week_of(MON)
    assert bc.judged_week({"run_on": "2020-01-01", "judged_on": MON}) == \
        bc.week_of(MON)
