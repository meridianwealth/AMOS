"""F179 / CL-709: a dated read of a judgement ledger reaches every row its
window asks for, however large the ledger and in whatever order its rows were
written (research/R-F179-funnel-tail-window.md).

The funnel read the last 4 MB of each ledger and then filtered by date. On
2026-11-13 `bg_failures.jsonl` was 28 MB, the 7-day window began 10.3 MB from
the end, and the funnel counted 159 judged where the file held 411. `run_on`
is NOT monotone in file order on the live ledger (303 inversions, lags up to
1,696 days), so reading backwards until the date leaves the window is the same
defect in a new form; plant 3 pins that.

Plants were written before the fix and run RED on HEAD 874d59da; the twin is
GREEN on both.
"""

from __future__ import annotations

import json
import os
from datetime import date, timedelta

from adaptive_apex.alerts import activity
from adaptive_apex.health import watcher
from adaptive_apex.health.creation_funnel import measure_creation_funnel

TODAY = "2026-11-13"
#: Larger than the old 4,000,000-byte tail with room to spare: 1,000 rows of
#: about 5 KB each, the live ledger's own row size (4,479 bytes measured).
N_PAD = 1000
PAD = "x" * 5000

PASSES = "data/loop_state/bg_passes.jsonl"
FAILS = "data/loop_state/bg_failures.jsonl"


def _ago(n: int) -> str:
    return (date.fromisoformat(TODAY) - timedelta(days=n)).isoformat()


def _w(root, rel, rows):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _row(sid, day, state="FAILED", *, pad=False, route=None):
    r = {"batch_id": f"BG-{sid}", "strategy_id": sid, "family": "f",
         "instrument": "X-USD.CC", "run_on": f"{day} 01:00",
         "g1_state": state, "g1_doors": {"sample_sufficiency": "FAILED"}}
    if pad:
        r["screening_note"] = PAD
    if route is not None:
        r["route"] = route
    return r


def _size(root, rel):
    return os.path.getsize(os.path.join(str(root), rel))


def test_plant_1_window_rows_beyond_four_mb_are_counted(tmp_path):
    """RED on HEAD: 30 hunt failures five days ago, then 1,000 padded hunt
    failures today. All 1,030 lie in the 7-day window; the old tail reached
    only the newest ~800."""
    fails = [_row(f"S-O{i}", _ago(5)) for i in range(30)]
    fails += [_row(f"S-N{i}", TODAY, pad=True) for i in range(N_PAD)]
    _w(tmp_path, FAILS, fails)
    _w(tmp_path, PASSES, [])
    assert _size(tmp_path, FAILS) > 4_000_000 + 30 * 400
    m = measure_creation_funnel(str(tmp_path), TODAY)
    assert m["failures_in_window"] == 30 + N_PAD
    assert m["judged_in_window"] == 30 + N_PAD


def test_plant_2_last_pass_beyond_four_mb_is_found(tmp_path):
    """RED on HEAD: the one hunt pass, three days ago, sits behind 1,000
    padded hold-premium nominations written today. HEAD's tail never reached
    it and said no pass was on record."""
    passes = [_row("S-P1", _ago(3), "PASSED")]
    passes += [_row(f"H-{i}", TODAY, "PASSED", pad=True, route="hold-premium")
               for i in range(N_PAD)]
    _w(tmp_path, PASSES, passes)
    _w(tmp_path, FAILS, [_row(f"S-F{i}", TODAY) for i in range(25)])
    m = measure_creation_funnel(str(tmp_path), TODAY)
    assert m["last_pass_on"] == _ago(3)
    assert m["days_since_last_pass"] == 3
    assert m["passes_in_window"] == 1
    assert m["nomination_passes_in_window"] == N_PAD


def test_plant_3_out_of_order_rows_do_not_stop_the_read(tmp_path):
    """RED on HEAD, and RED on a reader that reads backwards and stops at the
    first row older than the window: 30 in-window rows, then 1,000 padded
    replay rows dated 2022-01-16 (the live ledger's own worst lag), then 5
    rows today. Every one of the 35 in-window rows counts."""
    fails = [_row(f"S-A{i}", _ago(2)) for i in range(30)]
    fails += [_row(f"S-R{i}", "2022-01-16", pad=True) for i in range(N_PAD)]
    fails += [_row(f"S-B{i}", TODAY) for i in range(5)]
    _w(tmp_path, FAILS, fails)
    _w(tmp_path, PASSES, [])
    m = measure_creation_funnel(str(tmp_path), TODAY)
    assert m["failures_in_window"] == 35


def test_plant_4_activity_feed_reaches_the_newest_judged_day(tmp_path):
    """RED on HEAD: 30 failures today, then 1,000 padded replay rows dated
    2022-01-16. HEAD's tail saw only the replay rows, so the activity feed
    named 2022-01-16 the newest judged day."""
    fails = [_row(f"S-T{i}", TODAY) for i in range(30)]
    fails += [_row(f"S-R{i}", "2022-01-16", pad=True) for i in range(N_PAD)]
    _w(tmp_path, FAILS, fails)
    _w(tmp_path, PASSES, [])
    line, day = activity._created(str(tmp_path))
    assert day == TODAY
    assert "0 new strategies passed, 30 failed" in line
    fline, fday = activity._funnel(str(tmp_path))
    assert fday == TODAY
    assert "30 hunt failures in the 7 days" in fline


def test_plant_5_watcher_snapshot_reaches_the_newest_judged_day(tmp_path):
    """RED on HEAD: the same estate as plant 4; the watcher's day is the
    data's newest judged day, and the byte tail named 2022-01-16."""
    fails = [_row(f"S-T{i}", TODAY) for i in range(30)]
    fails += [_row(f"S-R{i}", "2022-01-16", pad=True) for i in range(N_PAD)]
    _w(tmp_path, FAILS, fails)
    _w(tmp_path, PASSES, [])
    snap = watcher._creation_snapshot(str(tmp_path))
    assert snap["today"] == TODAY
    assert snap["judged_in_window"] == 30


def test_twin_small_ledger_reads_the_same(tmp_path):
    """GREEN on HEAD and fixed: a ledger well under 4 MB is read whole either
    way, so nothing a small estate reports moves."""
    _w(tmp_path, PASSES, [_row("S-P1", _ago(9), "PASSED")])
    _w(tmp_path, FAILS, [_row(f"S-F{i}", _ago(i % 7)) for i in range(25)]
       + [_row("S-OLD", _ago(30))])
    m = measure_creation_funnel(str(tmp_path), TODAY)
    assert m["state"] == "STARVING"
    assert m["failures_in_window"] == 25
    assert m["last_pass_on"] == _ago(9)


def test_absent_ledger_still_reads_absent_not_zero(tmp_path):
    """GREEN on both: the full reader keeps the tail's contract, an
    unreadable ledger is None, never an empty window."""
    _w(tmp_path, PASSES, [])
    assert measure_creation_funnel(str(tmp_path), TODAY) is None
