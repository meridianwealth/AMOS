"""CL-515 (F118, 2026-11-04): a close waiting for a cross-session gate slot
SAYS so, naming who holds each slot.

Before: `gate_slot` polled every 2 s and printed nothing, so nine closes queued
behind one holder on 2026-11-03 read as hung for three and a half hours, and a
reader could find the holder only by its open file handles. The cap, the poll
and the lock are unchanged (ledger addendum 984); what is new is the holder's
record beside its lock file and a waiter's line every `line_every` seconds.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from adaptive_apex.governance import gate_slots as GS

REPO = Path(GS.__file__).resolve().parents[2]


def _holder(slot_dir, n, seconds, label="scripts/mc_held_gate.py"):
    """Another PROCESS (another session's close) holding `n` slots."""
    code = ("import sys, time\n"
            "from contextlib import ExitStack\n"
            "from adaptive_apex.governance import gate_slots as GS\n"
            "with ExitStack() as st:\n"
            f"    for _ in range({n}):\n"
            f"        st.enter_context(GS.gate_slot(sys.argv[1], cap={n}, poll=0.05, label={label!r}))\n"
            "    print('held', flush=True)\n"
            f"    time.sleep({seconds})\n")
    p = subprocess.Popen([sys.executable, "-c", code, str(slot_dir)], cwd=str(REPO),
                         stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "held"
    return p


def test_plant_a_waiting_gate_prints_who_holds_each_slot(tmp_path):
    slots = tmp_path / "slots"
    holder = _holder(slots, 2, 2.5)
    lines = []
    try:
        with GS.gate_slot(slots, cap=2, poll=0.05, label="scripts/mc_waiting.py",
                          say=lines.append, line_every=0.4) as i:
            assert i in (0, 1)
    finally:
        holder.wait(timeout=30)
    assert lines, "a waiting gate printed nothing (the CL-515 silence)"
    first = lines[0]
    assert "gate-slot WAIT scripts/mc_waiting.py" in first
    assert f"pid {holder.pid}" in first and "scripts/mc_held_gate.py" in first
    assert first.count("since ") == 2                     # both slots named
    assert " s waited" in first


def test_twin_a_free_slot_is_taken_without_a_line(tmp_path):
    lines = []
    with GS.gate_slot(tmp_path / "slots", cap=2, poll=0.05, say=lines.append, line_every=0.0):
        pass
    assert lines == []


def test_the_holder_record_lives_only_while_the_slot_is_held(tmp_path):
    slots = tmp_path / "slots"
    with GS.gate_slot(slots, cap=2, label="scripts/mc_x.py") as i:
        rows = GS.holders(slots, 2)
        assert rows[i]["state"] == "HELD" and rows[i]["label"] == "scripts/mc_x.py"
        assert rows[1 - i]["state"] == "NONE"
    assert [r["state"] for r in GS.holders(slots, 2)] == ["NONE", "NONE"]
    assert not list(Path(slots).glob("*.holder.json"))


def test_a_crashed_holders_record_reads_stale_and_never_holds_the_slot(tmp_path):
    """The OS frees a dead holder's lock; its record is left behind and reads
    STALE, and the slot is taken at once: the record never decides."""
    slots = tmp_path / "slots"
    holder = _holder(slots, 2, 600)
    pid = holder.pid
    holder.kill()
    holder.wait(timeout=30)
    rows = GS.holders(slots, 2)
    assert {r["state"] for r in rows} == {"STALE"} and all(r["pid"] == pid for r in rows)
    t0 = time.monotonic()
    with GS.gate_slot(slots, cap=2, poll=0.05, line_every=0.0, say=lambda _l: None) as i:
        assert i in (0, 1)
    assert time.monotonic() - t0 < 10


def test_a_line_that_cannot_be_written_never_stops_the_wait(tmp_path):
    slots = tmp_path / "slots"
    holder = _holder(slots, 2, 1.0)

    def broken(_line):
        raise OSError("closed console")
    try:
        with GS.gate_slot(slots, cap=2, poll=0.05, say=broken, line_every=0.1) as i:
            assert i in (0, 1)
    finally:
        holder.wait(timeout=30)


def test_the_default_line_interval_is_the_declared_constant():
    import inspect
    assert inspect.signature(GS.gate_slot).parameters["line_every"].default == GS.WAIT_LINE_S == 60.0
