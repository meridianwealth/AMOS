"""C8 (ruled 2026-09-19): read-only replay per door, first shape - per G1
door the verdict counts over the window, the threshold's basis, and the
honest statement that a +-1 step replay is not computable from verdicts.
"""
from __future__ import annotations

import json
import time

from adaptive_apex.reporting import l_emitter


def test_door_rows_count_verdicts_in_the_window_and_state_the_limit(tmp_path):
    ls = tmp_path / "data" / "loop_state"
    ls.mkdir(parents=True)
    now = time.time()
    today = time.strftime("%Y-%m-%d", time.localtime(now))
    old = time.strftime("%Y-%m-%d", time.localtime(now - 30 * 86400))
    rows = [
        {"run_on": f"{today} 10:00", "g1_doors": {"cost_speed_limit": "FAILED", "sample_sufficiency": "PASSED"}},
        {"run_on": f"{today} 11:00", "g1_doors": {"cost_speed_limit": "CANNOT_EVALUATE", "sample_sufficiency": "FAILED"}},
        {"run_on": f"{old} 10:00", "g1_doors": {"cost_speed_limit": "FAILED"}},   # outside the window
    ]
    (ls / "bg_failures.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    out = l_emitter._door_rows(str(tmp_path), now)
    by = {r[0]: r[1] for r in out}
    assert "Door cost_speed_limit" in by and "Door sample_sufficiency" in by
    assert "2 judged" in by["Door cost_speed_limit"]
    assert "FAILED 1 · PASSED 0 · CANNOT_EVALUATE 1" in by["Door cost_speed_limit"]
    assert "open item #36" in by["Door cost_speed_limit"]
    assert "not computable" in by["Door cost_speed_limit"]
    assert "MinTRL" in by["Door sample_sufficiency"]


def test_door_rows_unreadable_store_is_not_reporting(tmp_path):
    out = l_emitter._door_rows(str(tmp_path), time.time())
    assert out == [["Doors", "judged rows unreadable - not reporting"]]
