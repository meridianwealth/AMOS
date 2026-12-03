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


def _judge(record, pdate="2026-11-20T10:00:00+00:00", pre=P, **kw):
    steps = [("1000000a", S1), ("2000000a", S2), ("3000000a", S3), (PSHA, pre),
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


def test_f2_is_live_from_the_ratified_day():
    """R-CL951-1 RATIFIED, ledger addendum 1542 item 11: FEASIBILITY_FROM is the day after the o4e build
    (e0ffbe10) landed on the live head, 2026-12-02. Replaces the held-off pin of amos-assistant's 12-02 word.
    A legacy record from that day now owes the block; one from the day before is not reached."""
    assert AR.FEASIBILITY_FROM == F2_DAY
    v = _judge(LEGACY_FULL, pdate=F2_DAY + "T09:00:00+00:00")
    assert any(f.startswith("F2:") for f in v.findings), v.findings
    assert _judge(LEGACY_FULL, pdate="2026-12-02T23:59:59+00:00").ready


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
    b = PF.require_inputs({"R1": PF.extent_entry(400, 1, 75)})
    b["read_before_scoring"] = False
    v = _judge({PF.BLOCK: b}, pdate=day, pre=P_DECL1)
    assert any(f.startswith("F2:") for f in v.findings), v.findings


# ------------------------------------------------------------------ o4e (R-CL951-1, PROVISIONAL)
P_DECL1 = P + "Deciding inputs: R1\n"
P_DECL2 = P + "Deciding inputs: R1, R2\n"
NEED = 75.0                                   # mc_cl521_tif: a 15-minute look-back plus 4 bars of 15


def _on(monkeypatch):
    monkeypatch.setattr(AR, "FEASIBILITY_FROM", F2_DAY)
    return F2_DAY + "T09:00:00+00:00"


def test_o4e_green_declared_inputs_counted_from_their_extent_read_ready(monkeypatch):
    day = _on(monkeypatch)
    b = PF.require_inputs({"R1": PF.extent_entry(7200, 1, NEED), "R2": PF.times_entry(474)})
    v = _judge({PF.BLOCK: b}, pdate=day, pre=P_DECL2)
    assert v.ready, v.findings
    assert v.facts["deciding inputs"] == "R1, R2"


def test_o4e_red_r2_empty_by_its_extent_is_refused_before_scoring(monkeypatch):
    """R-CL803-2's R2: 720.98 s against a 75-minute need holds 0 decisions, read from the extent alone."""
    with pytest.raises(PF.Infeasible) as e:
        PF.require_inputs({"R1": PF.extent_entry(7200, 1, NEED), "R2": PF.extent_entry(720.98 / 60, 1, NEED)})
    assert e.value.block["infeasible"] == ["R2"]
    day = _on(monkeypatch)
    rec = {PF.BLOCK: dict(e.value.block, read_before_scoring=True)}
    v = _judge(rec, pdate=day, pre=P_DECL2)
    assert any(f.startswith("F2:") and "R2 holds 0" in f for f in v.findings), v.findings


def test_o4e_red_a_count_its_own_extent_does_not_give_is_refused(monkeypatch):
    day = _on(monkeypatch)
    b = PF.require_inputs({"R1": PF.extent_entry(7200, 1, NEED)})
    b["inputs"]["R1"]["count"] += 100
    v = _judge({PF.BLOCK: b}, pdate=day, pre=P_DECL1)
    assert any("extent arithmetic" in f for f in v.findings), v.findings
    with pytest.raises(ValueError):
        PF.require_inputs({"R1": dict(PF.extent_entry(7200, 1, NEED), count=1)})


def test_o4e_red_the_block_names_other_inputs_than_declared(monkeypatch):
    day = _on(monkeypatch)
    b = PF.require_inputs({"R1": PF.extent_entry(7200, 1, NEED)})
    v = _judge({PF.BLOCK: b}, pdate=day, pre=P_DECL2)
    assert any("declares ['R1', 'R2']" in f for f in v.findings), v.findings


def test_o4e_reach_a_plant_only_gate_declaring_nothing_owes_nothing(monkeypatch):
    """o1 (F2 as built in da97856b) flagged every plant-only gate; o4e asks nothing of one (K1)."""
    day = _on(monkeypatch)
    assert _judge({"plants": {"G1": True}}, pdate=day).ready


def test_o4e_extent_count_arithmetic():
    assert PF.extent_count(720.98 / 60, 1, NEED) == 0
    assert PF.extent_count(43200, 1, NEED) == 43126
    assert PF.extent_count(75, 1, NEED) == 1
    assert PF.declared_inputs("x\n**Deciding inputs:** `R1`, R2\n") == ["R1", "R2"]
    with pytest.raises(ValueError):
        PF.extent_count(100, 0, NEED)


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
