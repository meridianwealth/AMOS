"""F259 / CL-951: a pre-registration whose deciding input cannot hold its own decision rule.

RED plant: R-CL803-2's shape, a results record whose deciding R2 cell reads "NO DECISIONS", must read
NOT READY (F1), on synthetic history AND on the note's own committed bytes. GREEN twin: the same path
with every deciding input holding decisions reads READY. The gate-side half: `require` refuses to let a
gate score an input below its floor, before any outcome. Research note:
research/R-CL951-prereg-feasibility.md.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from adaptive_apex.governance import ask_readiness as AR
from adaptive_apex.governance import prereg_feasibility as PF

S1 = "## Step 1 — break every option alone\nO1 breaks at X; O2 breaks at Y.\n"
S2 = ('## Step 2 — sources, graded\n| A | Claesen 2021 (full text) | *"Vague preregistration plans allow '
      'for too much wiggle room"* |\n')
S3 = "## Step 3 — refine\nThe recommendation is O2, because O1 breaks at X.\n"
P = "## Step 4 — PRE-REGISTRATION\nGate: `scripts/mc_demo.py`. Leg 1 passes when T HOLDS on R1 and R2.\n"
GATE = "scripts/mc_demo.py"
PSHA, GSHA, RSHA = "5000000a", "6000000a", "7000000a"
REC = "artifacts/mc_demo/run1.json"

LEGACY_EMPTY = {"seeds": {"803": {"deciding": {"5": {"cells": {"R1|reversal": True,
                                                               "R2|reversal": "NO DECISIONS"}}}}}}
LEGACY_FULL = {"seeds": {"803": {"deciding": {"5": {"cells": {"R1|reversal": True, "R2|reversal": False}}}}}}


def _judge(record, pdate="2026-11-20T10:00:00+00:00", **kw):
    steps = [("1000000a", S1), ("2000000a", S2), ("3000000a", S3), (PSHA, P),
             (RSHA, f"## Step 4 — RESULTS (pre-registration {PSHA}; gate `scripts/mc_demo.py`)\nFAIL.\n")]
    commits, text = [], "# R-DEMO\n"
    for sha, add in steps:
        text += add
        commits.append(AR.Commit(sha=sha, message=f"commit {sha}", text=text,
                                 date=pdate if sha in ("1000000a", PSHA) else ""))
    order = ["1000000a", "2000000a", "3000000a", PSHA, GSHA, RSHA]
    pos = {s: i for i, s in enumerate(order)}

    def gates(path):
        return AR.GateCommit(path=path, commits=((GSHA, (GATE,)),) if path == GATE else ())

    recs = (lambda sha, text: {REC: record}) if record is not None else (lambda sha, text: {})
    return AR.judge("research/R-DEMO.md", commits, gates, lambda a, b: pos[a] < pos[b], records=recs, **kw)


# ------------------------------------------------------------------ ask_readiness, F1
def test_red_plant_a_deciding_input_with_no_decisions_is_not_ready_cl951():
    v = _judge(LEGACY_EMPTY)
    assert not v.ready
    f1 = [f for f in v.findings if f.startswith("F1:")]
    assert f1 and "R2|reversal" in f1[0] and REC in f1[0], v.findings


def test_green_twin_every_deciding_input_holds_decisions_is_ready():
    v = _judge(LEGACY_FULL)
    assert v.ready, v.findings


def test_red_an_infeasible_feasibility_block_is_not_ready():
    rec = {PF.BLOCK: PF.block(PF.preflight({"R1": 312, "R2": 0})), "verdict": {"5": "FAIL"}}
    v = _judge(rec)
    assert any(f.startswith("F1:") and "R2" in f for f in v.findings), v.findings


def test_red_plant_on_the_committed_bytes_of_r_cl803_2():
    """The instance that found the gap, read from its own commits: it read READY before this build."""
    root = Path(__file__).resolve().parents[1]
    v = AR.check(root, "research/R-CL803-2-kraken-tif-with-fees.md", rev="131a3e45")
    assert not v.ready
    assert any(f.startswith("F1:") and "R2|" in f for f in v.findings), v.findings
    assert [f for f in v.findings if not f.startswith("F1:")] == [], v.findings


# ------------------------------------------------------------------ ask_readiness, F2 (dated obligation)
F2_DAY = "2026-12-03"     # the date as built in da97856b; the module holds F2 off (None) until R-CL951-1


def test_f2_is_held_off_until_r_cl951_1_reads_ready():
    """amos-assistant, 2026-12-02: F2 enforces nothing until its four steps read READY."""
    assert AR.FEASIBILITY_FROM is None
    assert _judge(LEGACY_FULL, pdate=F2_DAY + "T09:00:00+00:00").ready


def test_f2_a_prereg_from_the_obligation_date_owes_a_feasibility_block(monkeypatch):
    monkeypatch.setattr(AR, "FEASIBILITY_FROM", F2_DAY)
    day = AR.FEASIBILITY_FROM + "T09:00:00+00:00"
    v = _judge(LEGACY_FULL, pdate=day)
    assert any(f.startswith("F2:") for f in v.findings), v.findings
    ok = {PF.BLOCK: PF.require({"R1": 312, "R2": 40}), "verdict": {"5": "PASS"}}
    assert _judge(ok, pdate=day).ready


def test_f2_does_not_reach_a_prereg_before_the_obligation_date(monkeypatch):
    monkeypatch.setattr(AR, "FEASIBILITY_FROM", F2_DAY)
    assert _judge(LEGACY_FULL, pdate="2026-11-20T09:00:00+00:00").ready


def test_f2_a_block_not_read_before_scoring_is_not_accepted(monkeypatch):
    monkeypatch.setattr(AR, "FEASIBILITY_FROM", F2_DAY)
    day = AR.FEASIBILITY_FROM + "T09:00:00+00:00"
    b = PF.require({"R1": 3})
    b["read_before_scoring"] = False
    v = _judge({PF.BLOCK: b}, pdate=day)
    assert any(f.startswith("F2:") for f in v.findings), v.findings


# ------------------------------------------------------------------ the gate's half
def test_require_refuses_before_scoring_and_names_the_input():
    with pytest.raises(PF.Infeasible) as e:
        PF.require({"R1": 312, "R2": 0})
    assert e.value.block["infeasible"] == ["R2"] and "R2 (0 < 1)" in str(e.value)


def test_a_declared_minimum_raises_the_floor_and_never_lowers_it():
    assert PF.preflight({"R1": 20}, {"R1": 30}).infeasible == ("R1",)
    with pytest.raises(ValueError):
        PF.preflight({"R1": 20}, {"R1": 0})
    with pytest.raises(ValueError):
        PF.preflight({"R1": 20}, {"R9": 5})
    with pytest.raises(ValueError):
        PF.preflight({})


def test_legacy_reading_ignores_an_empty_world_that_does_not_decide():
    assert PF.empty_deciding({"worlds": {"R2": {"reversal": {"NO_DECISIONS": True}}}}) == []
    assert PF.empty_deciding({"deciding": {"R2": {"n_decisions": 0}}}) == ["deciding/R2/n_decisions"]
    assert PF.empty_deciding({"deciding": {"R2": {"n": False}}}) == []
