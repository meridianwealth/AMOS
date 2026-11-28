"""I53 HC-APPEND-ATOMIC / CL-100 — one locked row per call. Two-way on the
same path (R-24 (a)): four processes appending through the lock lose and
tear nothing; a held lock times out with NOTHING written; a row with a
newline in it is refused. The bare shared append's loss is measured by
`scripts/mc_two_log_register.py` A1 (the RED side), not re-run here."""

from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import locked_append as la  # noqa: E402


def _worker(path, who, n):
    sys.path.insert(0, str(REPO))
    from adaptive_apex.governance.locked_append import append_line
    for i in range(n):
        append_line(path, json.dumps({"who": who, "i": i, "pad": "x" * 500}))


def test_four_processes_through_the_lock_lose_and_tear_nothing(tmp_path):
    p = str(tmp_path / "shared.jsonl")
    ws = [mp.Process(target=_worker, args=(p, k, 150)) for k in range(4)]
    [w.start() for w in ws]
    [w.join() for w in ws]
    rows = [json.loads(l) for l in open(p, encoding="utf-8")]
    assert len(rows) == 600
    assert {(r["who"], r["i"]) for r in rows} == {(k, i) for k in range(4) for i in range(150)}


def test_a_held_lock_times_out_and_nothing_is_written(tmp_path):
    p = str(tmp_path / "held.jsonl")
    with open(p + ".lock", "a+b") as lk:
        la._lock(lk)
        try:
            with pytest.raises(la.AppendLockTimeout, match="nothing written"):
                la.append_line(p, "{}", timeout=0.05)
        finally:
            la._unlock(lk)
    assert not os.path.exists(p) or os.path.getsize(p) == 0
    la.append_line(p, '{"after": 1}')                       # the twin: free lock, written
    assert open(p, encoding="utf-8").read() == '{"after": 1}\n'


def test_a_row_with_a_newline_is_refused():
    with pytest.raises(ValueError, match="one row"):
        la.append_line("unused.jsonl", '{"a": 1}\n{"b": 2}')


def test_the_loop_stores_write_through_the_lock():
    """The four stores the fault-to-fix loop reads route through it; the
    remaining bare appenders are CL-100's to list, not silently assumed safe."""
    for rel in ("adaptive_apex/health/ledger.py", "adaptive_apex/health/finding.py",
                "adaptive_apex/health/work_orders.py", "adaptive_apex/health/closure_chain.py"):
        src = (REPO / rel).read_text(encoding="utf-8")
        assert "append_line(" in src, rel
