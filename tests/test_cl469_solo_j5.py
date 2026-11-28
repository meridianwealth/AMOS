"""F118 / CL-469: mc_cl351 is READ SOLO by the release and promotion gates, and records its loaded J5
reading on every run without gating on it.

RULED by Hussain, "yes for 469" (ledger note ab0249f8 under addendum 1258): J5's 10x bar unchanged; the
gate is scheduled on its own, never in a batch beside other gates; every run records the loaded ratio with
the busy share, a reading that gates nothing; J1-J4, J6, J7 hold in any condition.

RED plant: a SOLO gate removed from SOLO_GATES runs beside the others (overlap observed).
GREEN twin: with it in SOLO_GATES, nothing else runs while it runs, and its result says SOLO.
"""
from __future__ import annotations

import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "scripts"))

from adaptive_apex.governance import release_gates as G  # noqa: E402

SOLO = "scripts/mc_cl351_cache_pair_journal.py"
OTHERS = ["scripts/mc_a.py", "scripts/mc_b.py", "scripts/mc_c.py"]


def _release(root, gates):
    for g in gates:
        p = root / g
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("R24 = {}\nprint('x')\n", encoding="utf-8")
    return {"gates": {g: ["test"] for g in gates}}


def _run(tmp_path, monkeypatch, solo_table):
    monkeypatch.setattr(G, "SOLO_GATES", solo_table)
    sel = _release(tmp_path, [SOLO, *OTHERS])
    lock, active, overlap = threading.Lock(), set(), {}

    def runner(argv, cwd, budget):
        g = argv[1]
        with lock:
            if g == SOLO or SOLO in active:
                overlap.setdefault(SOLO, set()).update(active - {g})
            active.add(g)
        time.sleep(0.15)
        with lock:
            active.discard(g)
        return {"rc": 0, "seconds": 0.15, "out": "GREEN"}

    monkeypatch.setattr(G, "signal_of", lambda src: {"kind": "RUN", "why": "", "date_flags": []})
    out = G.run_gates(tmp_path, sel, python="py", on="2026-11-16", runner=runner, workers=4)
    return out, overlap.get(SOLO, set())


def test_a_gate_not_declared_solo_runs_beside_the_others(tmp_path, monkeypatch):
    """RED plant: without the declaration the pool runs it in parallel."""
    _out, overlap = _run(tmp_path, monkeypatch, {})
    assert overlap


def test_a_solo_gate_runs_with_nothing_else_of_its_batch(tmp_path, monkeypatch):
    """GREEN twin."""
    out, overlap = _run(tmp_path, monkeypatch, {SOLO: "test"})
    assert overlap == set()
    assert out[SOLO]["scheduled"] == "SOLO"
    assert set(out) == {SOLO, *OTHERS}


def test_mc_cl351_is_declared_solo():
    assert SOLO in G.SOLO_GATES


def test_the_loaded_reading_is_recorded_and_gates_nothing():
    import mc_cl351_cache_pair_journal as gate
    r = gate.j5_reading({"publishes": 757, "deferred": 0}, {"publishes": 100}, 0.56)
    assert r["ratio"] == 7.57 and r["bar"] == 10 and r["busy_share"] == 0.56
    assert "nothing" in r["gates"]
