"""F257 / R-F257-V-1 plants (research/R-F257-vote-reference-four-steps.md section 4, pre-registered at 3150a3655).

The machine probe's vote must compare a gate and the probe on ONE reference (the probe's baseline window), from
GREEN runs only, and say STEADY or NO VOTE where it cannot attribute. Each plant runs the gate's own synthetic
record (scripts/mc_f257_vote_reference.py) through the build's `gate_budgets.window_vote_line`.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _gate():
    spec = importlib.util.spec_from_file_location("mc_f257_vote_reference", REPO / "scripts" / "mc_f257_vote_reference.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("name", ["P1", "P2", "P3", "P4", "P5", "P6", "P7"])
def test_plant_reads_as_pre_registered_and_today_reads_wrong(name):
    row = _gate().plant(257, name)
    assert row["right"], row
    assert row["naive_wrong"], row


def test_twin_no_breach_prints_no_line():
    row = _gate().plant(257, "T1")
    assert row["got"] == "" and row["right"], row


def test_twin_flat_with_breach_reads_steady():
    row = _gate().plant(257, "T2")
    assert row["right"], row


def test_a_red_never_enters_a_median():
    from adaptive_apex.health import gate_budgets as GB
    g = _gate()
    import random
    rng = random.Random(1)
    prs = g.probe_rows(rng, 1.0, 1.0, 0)
    base = g.verdict_rows(rng, 5, 1000, 5, 1000)
    with_reds = base + [{"gate": g.GATE, "verdict": "RED", "seconds": 1.0, "on": "2026-12-17"}] * 50
    a = GB.window_vote_line(g.GATE, base, prs, 1000.0, "2026-10-28", "2026-12-21")
    b = GB.window_vote_line(g.GATE, with_reds, prs, 1000.0, "2026-10-28", "2026-12-21")
    assert a == b


def test_the_october_figure_carries_no_vote_word():
    from adaptive_apex.health import gate_budgets as GB
    line = _gate().plant(257, "P6")["got"]
    tail = line.split("vs measured", 1)[1]
    assert "vs measured 2." in line
    assert not any(w in tail for w in ("MACHINE", "GATE", "STEADY")), line
    assert GB.vote_word(line) == "STEADY"
