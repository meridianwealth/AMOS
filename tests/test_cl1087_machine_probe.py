"""F257 / CL-1087, PROVISIONAL R-CL1087-1: the machine probe and its vote (research/R-CL1087-machine-speed-baseline.md
section 4). Plants P1-P4 each read RED on a naive reader that calls every breach the gate's own growth; the twin
votes nothing."""
from __future__ import annotations

import itertools
import json

from adaptive_apex.health import gate_budgets as GB
from adaptive_apex.health import machine_probe as MP


def _nights(n, cpu=1.0, file=1.0):
    return [{"cpu_s": cpu, "file_s": file, "work": MP.WORK_VERSION, "run_on": f"2026-12-{8 + i:02d}"} for i in range(n)]


def _naive(_r, _overrun):
    return MP.GATE


def test_p1_machine_slowed_on_both_parts_votes_machine():
    readings = _nights(7) + _nights(1, cpu=2.0, file=2.0)
    r = MP.latest_ratios(readings)
    assert MP.vote(r, 2.0) == MP.MACHINE and _naive(r, 2.0) != MP.MACHINE


def test_p2_a_slow_disk_votes_machine_whatever_the_cpu():
    readings = _nights(7) + _nights(1, cpu=1.0, file=2.0)
    assert MP.vote(MP.latest_ratios(readings), 2.0) == MP.MACHINE


def test_p3_a_gate_that_grew_on_a_steady_machine_votes_gate():
    readings = _nights(7) + _nights(1)
    assert MP.vote(MP.latest_ratios(readings), 2.0) == MP.GATE


def test_p4_no_vote_while_the_baseline_forms():
    readings = _nights(6, cpu=3.0, file=3.0)
    assert MP.latest_ratios(readings) is None and MP.vote(None, 2.0) == MP.FORMING
    assert "more night(s) to a baseline" in MP.summary_line(readings)


def test_a_changed_work_version_never_mixes_into_the_baseline():
    old = [dict(r, work=MP.WORK_VERSION - 1, cpu_s=0.1) for r in _nights(7)]
    assert MP.baseline(old + _nights(6)) is None


def test_twin_no_breach_no_vote(tmp_path):
    (tmp_path / "data" / "health").mkdir(parents=True)
    (tmp_path / MP.RECORD_REL).write_text("\n".join(json.dumps(r) for r in _nights(8)), encoding="utf-8")
    tail = GB.machine_vote_tail([], str(tmp_path))
    assert "CPU 1.00x, FILE 1.00x" in tail and ": MACHINE" not in tail and ": GATE" not in tail


def test_the_probe_does_its_fixed_work_and_leaves_no_file(tmp_path):
    ticks = itertools.count()
    r = MP.run(str(tmp_path / "p"), lambda: float(next(ticks)))
    assert r == {"cpu_s": 1.0, "file_s": 1.0, "work": MP.WORK_VERSION}
    assert list((tmp_path / "p").iterdir()) == []


def test_a_probe_that_cannot_be_read_never_breaks_the_question(tmp_path):
    (tmp_path / "data" / "health").mkdir(parents=True)
    (tmp_path / MP.RECORD_REL).write_text("not json\n", encoding="utf-8")
    assert "no reading yet" in GB.machine_vote_tail([], str(tmp_path))
