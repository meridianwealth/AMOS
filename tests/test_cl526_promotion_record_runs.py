"""CL-526 (F118, 2026-11-04): a promotion's record carries each non-GREEN
gate's OWN run (verdict kind, exit, seconds, budget, tail), the gates read
STATE with the files the copy lacked, and whether the export carried history.

Before: `promotion.gate_record` kept the failing gates by name only, so the
six attempts of 2026-10-29..11-03 read 62 to 68 failures each with no reason,
a TIMEOUT read the same as a RED, and attributing one attempt took a re-run of
every gate.
"""
from __future__ import annotations

from adaptive_apex.governance import promotion as P

LONG = "x" * 5000


def _mc():
    return {
        "status": "FAIL", "failing": ["scripts/mc_a.py", "scripts/mc_t.py"], "missing": [],
        "green": ["scripts/mc_g.py"], "ungated": [], "selected": 4, "base": "b", "head": "h",
        "accepted": [], "accepted_entries": {},
        "state": {"scripts/mc_s.py": ["data/x.json"]},
        "history": {"git_dir": "C:/tmp/.git", "commit": "h", "clean": True, "modified": []},
        "results": {
            "scripts/mc_a.py": {"verdict": "RED", "rc": 1, "seconds": 12.5, "budget_s": 900,
                                "tail": "I3 False" + LONG + "THE END"},
            "scripts/mc_t.py": {"verdict": "TIMEOUT", "rc": None, "seconds": 2700.4,
                                "budget_s": 2700, "slot_wait_s": 31.0, "tail": "TIMEOUT; ..."},
            "scripts/mc_s.py": {"verdict": "RED", "rc": 1, "seconds": 3.0, "budget_s": 900,
                                "tail": "no such file data/x.json"},
            "scripts/mc_g.py": {"verdict": "GREEN", "rc": 0, "seconds": 1.0, "budget_s": 900,
                                "tail": "ok"},
            "scripts/mc_n.py": {"verdict": "NEEDS_ARGS", "why": "--worlds is required"},
        }}


def _record(mc):
    return P.gate_record(commit="h", tree="t", base="b", sealed={"lanes": {}}, mc=mc,
                         replay={"status": "RUN"}, carried=[])


def test_plant_a_failed_gate_keeps_its_verdict_kind_exit_seconds_budget_and_tail():
    runs = _record(_mc())["mc"]["runs"]
    a, t = runs["scripts/mc_a.py"], runs["scripts/mc_t.py"]
    assert (a["verdict"], a["rc"], a["seconds"], a["budget_s"]) == ("RED", 1, 12.5, 900)
    assert (t["verdict"], t["rc"], t["budget_s"], t["slot_wait_s"]) == ("TIMEOUT", None, 2700, 31.0)
    assert a["tail"].endswith("THE END") and len(a["tail"]) == P.MESSAGE_CHARS   # the END kept
    assert runs["scripts/mc_n.py"] == {"verdict": "NEEDS_ARGS", "tail": "--worlds is required"}


def test_twin_a_green_gate_is_counted_and_not_kept():
    rec = _record(_mc())["mc"]
    assert "scripts/mc_g.py" not in rec["runs"] and rec["green"] == 1


def test_the_state_reading_and_the_history_carry_are_on_the_record():
    rec = _record(_mc())["mc"]
    assert rec["state"] == {"scripts/mc_s.py": ["data/x.json"]}
    assert rec["history"] == {"commit": "h", "clean": True}


def test_a_reading_with_no_results_records_empty_runs_not_an_error():
    rec = _record({"status": "NONE", "note": "no anchor"})["mc"]
    assert rec["runs"] == {} and rec["state"] == {} and rec["history"] is None


def test_the_verdict_reads_the_same_failures_as_before():
    """The record grew; what the verdict reads did not change."""
    assert P.failing_nodes(_record(_mc())) == [P.GATE_PREFIX + "scripts/mc_a.py",
                                               P.GATE_PREFIX + "scripts/mc_t.py"]
