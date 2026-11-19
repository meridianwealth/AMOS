"""F02 / CL-79, ruling R-CL79-1 (L05.a) RULED B-s by Hussain, "yes for cl79-1"
(ledger note 5a50f593): a KC1/KC2 record judged on a DIFFERENCE arm does not
read the ruled gate, so a +-1 step of the gate moves none of them. The
publisher reports those records as a DECLARED STRUCTURAL count instead of
"WITHHELD, no basis", and the declaration is owned by `kill_criteria` and
PROVEN here against the shipped expressions with the gate moved.

Evidence: research/R-CL79-L05a-step-basis-four-step.md (the four steps;
re-run on the gate pinned at cff8423f, results 464cf43a).
"""

from __future__ import annotations

import json
import time

import pytest

from adaptive_apex.reporting import l_emitter
from adaptive_apex.strategy_testing import kill_criteria as kc

STEP = 0.05
DOORS = {"kc1_risk_gate": ("KC1_GATE", "kc1_comparison"),
         "kc2_return_floor": ("KC2_FLOOR", "kc2_comparison")}


def _grid():
    """Deterministic legs: comparators of both signs, strategies near and far
    from the comparator, the gate's own bar and zero."""
    bs = [-2.0, -0.7, -0.31, -0.05, -0.001, 0.002, 0.04, 0.3, 0.9, 1.7]
    out = []
    for b in bs:
        for f in (-1.2, -0.06, -0.049, -0.01, 0.0, 0.01, 0.049, 0.06, 1.3):
            out.append((b + abs(b) * f, b))          # near/far the comparator
        for g in (0.44, 0.5, 0.56, 0.94, 1.0, 1.06):
            out.append((b * g, b))                   # near the ratio bars
        out.extend([(0.0, b), (-1e-4, b), (1e-4, b), (3.0, b), (-3.0, b)])
    return out


def _moves(door, fn=None):
    """(hits per declared gate-free branch, verdicts that moved on them) when
    the ruled gate is moved one step each way at the module attribute."""
    gname, fname = DOORS[door]
    shipped = fn or getattr(kc, fname)
    free = kc.GATE_FREE_BRANCHES[door]
    hits, moved = 0, 0
    base = getattr(kc, gname)
    for s, b in _grid():
        dc = shipped(s, b)
        if dc.branch not in free:
            continue
        hits += 1
        for delta in (-STEP, STEP):
            setattr(kc, gname, base + delta)
            try:
                if shipped(s, b).passed != dc.passed:
                    moved += 1
            finally:
                setattr(kc, gname, base)
    return hits, moved


# ---------------------------------------------------------------- the owner

def test_the_gate_free_set_is_declared_by_the_rules_owner():
    assert kc.GATE_FREE_BRANCHES == {
        "kc1_risk_gate": frozenset({kc.BRANCH_SIGN_CROSSED}),
        "kc2_return_floor": frozenset({kc.BRANCH_SIGN_CROSSED}),
    }
    # the floating-point fallback DOES read the floor: never declared free
    assert kc.BRANCH_RETURN_FLOOR not in kc.GATE_FREE_BRANCHES["kc2_return_floor"]


@pytest.mark.parametrize("door", sorted(DOORS))
def test_twin_a_step_of_the_gate_moves_no_verdict_on_a_declared_branch(door):
    hits, moved = _moves(door)
    assert hits >= 50, f"the grid reached the declared branch only {hits} times"
    assert moved == 0


def test_plant_an_arm_that_reads_the_gate_is_seen(monkeypatch):
    """A later ruling giving the difference arm a gate-tied margin must turn
    the declaration RED, not leave the publisher saying 'moves none'."""
    shipped = kc.kc1_comparison

    def margin(strategy_rmdd, bh_rmdd):
        if strategy_rmdd is not None and bh_rmdd is not None and bh_rmdd <= 0:
            bar = bh_rmdd + (kc.KC1_GATE - 1.0) * abs(bh_rmdd)
            return kc._decided(kc.BRANCH_SIGN_CROSSED, strategy_rmdd, bar,
                               ">", "return_over_maxdd", "planted margin")
        return shipped(strategy_rmdd, bh_rmdd)

    hits, moved = _moves("kc1_risk_gate", fn=margin)
    assert hits >= 50 and moved > 0


def test_the_guard_is_not_vacuous_a_step_does_move_the_ratio_arm():
    for door, (gname, fname) in DOORS.items():
        base = getattr(kc, gname)
        moved = 0
        for s, b in _grid():
            dc = getattr(kc, fname)(s, b)
            if dc.branch != kc.BRANCH_RATIO:
                continue
            setattr(kc, gname, base + STEP)
            try:
                moved += getattr(kc, fname)(s, b).passed != dc.passed
            finally:
                setattr(kc, gname, base)
        assert moved > 0, door


# ---------------------------------------------------------------- the publisher

def _row(door, dc, run_on="2026-11-19"):
    rec = dc.as_record()
    rec["state"] = "PASSED" if dc.passed else "FAILED"
    return {"run_on": run_on, "g1_doors": {door: rec["state"]},
            "g1_door_values": {door: rec}}


def _rows():
    kc1 = [kc.kc1_comparison(s, b) for s, b in
           ((0.5, -0.2), (-0.5, -0.2), (-0.19, -0.2),   # sign-crossed: 2 pass
            (1.2, 1.0), (0.9, 1.0))]                     # ratio: 1.2 and 0.9
    kc2 = [kc.kc2_comparison(s, b) for s, b in
           ((0.0, -0.3), (-0.01, -0.3),                  # sign-crossed: 1 pass
            (0.6, 1.0), (0.4, 1.0))]                     # ratio
    rows = [_row("kc1_risk_gate", d) for d in kc1]
    rows += [_row("kc2_return_floor", d) for d in kc2]
    # a return_floor record (the rule's own fallback; it reads the floor)
    rf = kc._decided(kc.BRANCH_RETURN_FLOOR, 0.5, 0.5, ">=", "return", "x")
    rows.append(_row("kc2_return_floor", rf))
    return rows


def test_plant_on_head_difference_arm_records_were_withheld_as_absent():
    """The defect as it stood: the publisher counts the sign-crossed records
    as `step_absent`. With the fix they are `structural` and never absent."""
    r = l_emitter.door_replay(_rows(), "kc1_risk_gate")["replay"]
    assert r["structural"] == 3 and r["step_absent"] == 0
    assert r["structural_pass"] == 2


def test_twin_ratio_records_are_stepped_exactly_as_before():
    r = l_emitter.door_replay(_rows(), "kc1_risk_gate")["replay"]
    assert (r["with_values"], r["pass_now"], r["pass_looser"],
            r["pass_tighter"]) == (2, 1, 1, 1)
    r2 = l_emitter.door_replay(_rows(), "kc2_return_floor")["replay"]
    assert (r2["with_values"], r2["pass_now"], r2["pass_looser"],
            r2["pass_tighter"]) == (2, 1, 1, 1)


def test_return_floor_and_undeclared_branches_stay_absent():
    r = l_emitter.door_replay(_rows(), "kc2_return_floor")["replay"]
    assert r["structural"] == 2 and r["structural_pass"] == 1
    assert r["step_absent"] == 1          # the return_floor record, ABSENT


def test_an_empty_declaration_falls_back_to_absent(monkeypatch):
    monkeypatch.setattr(kc, "GATE_FREE_BRANCHES", {})
    r = l_emitter.door_replay(_rows(), "kc1_risk_gate")["replay"]
    assert r["structural"] == 0 and r["step_absent"] == 3


def test_legacy_records_are_untouched():
    legacy = {"run_on": "2026-11-19", "g1_doors": {"kc1_risk_gate": "PASSED"},
              "g1_door_values": {"kc1_risk_gate": {
                  "value": -810.3, "threshold": 1.0, "state": "PASSED"}}}
    r = l_emitter.door_replay([legacy], "kc1_risk_gate")["replay"]
    assert r["legacy"] == 1 and r["structural"] == 0


def test_the_published_line_names_the_structural_count_and_its_limit(tmp_path):
    p = tmp_path / "data" / "loop_state"
    p.mkdir(parents=True)
    rows = _rows()
    for r in rows:
        r["run_on"] = time.strftime("%Y-%m-%d", time.localtime())
    (p / "bg_failures.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    out = l_emitter._door_rows(str(tmp_path), time.time())
    line = next(t for d, t in out if d == "Door kc1_risk_gate")
    assert "3 rows on a difference arm do not read the gate" in line
    assert "comparator's sign" in line
    assert "WITHHELD" not in line
    line2 = next(t for d, t in out if d == "Door kc2_return_floor")
    assert "2 rows on a difference arm do not read the gate" in line2
    assert "1 rows WITHHELD" in line2       # the return_floor record
