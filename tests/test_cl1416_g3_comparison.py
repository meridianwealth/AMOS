"""F336 / CL-1416 G3: the boundary comparison that writes (or withholds) the
targeting table's cutover, and the two per-tick recorders it reads.
Note: research/R-CL1416-g3-comparison.md. Plants are RED on HEAD 6132badf
(the module is absent there); twins pin the healthy path."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from adaptive_apex.prospecting import cutover_comparison as cc
from adaptive_apex.prospecting import targeting_table as tt
from adaptive_apex.prospecting.cutover_yield import read_yield
from adaptive_apex.prospecting.emission import carried_mode

REPO = Path(__file__).resolve().parents[1]
ON_TABLE = "AAA.US"     # on the table from 2026-11-15 only (world below)
OFF = "BBB.US"


def _jl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _world(tmp_path, *, table_ready=1, inc_ready_off=1, b_table_hits=1,
           record_first_tick=True):
    """Phase 2026-Q4 with two fabric ticks (10-01, 11-15) and two creation
    days. The table holds CCC.US on 10-01 and AAA.US from 11-15."""
    repo = tmp_path
    pros = repo / "data" / "prospecting"
    table_path = pros / "targeting_table.json"
    tt.save(tt.TargetingTable(generated_on="2026-12-31", ledger_ref="x"), table_path)
    _jl(pros / "loop_progress.jsonl", [
        {"cycle_on": "2026-10-01", "full_tick": True},
        {"cycle_on": "2026-11-15", "full_tick": True}])
    mem = cc.membership_store(table_path)
    if record_first_tick:
        cc.record_membership(mem, on="2026-10-01", mode="shadow", cutover_ref=None,
                             rows=[("CCC.US", None)])
    cc.record_membership(mem, on="2026-11-15", mode="shadow", cutover_ref=None,
                         rows=[(ON_TABLE, None)])
    _jl(repo / cc.CREATION_PROGRESS_REL, [
        {"cell": "x", "outcome": "y", "t": "2026-10-01T01:00:00Z"},
        {"cell": "x", "outcome": "y", "t": "2026-11-15T01:00:00Z"},
        # S1' (R-CL1416-3): the creation loop runs after the boundary
        {"cell": "x", "outcome": "y", "t": "2027-01-01T03:00:00Z"},
        {"cell": "x", "outcome": "y", "t": "2027-01-02T03:00:00Z"}])
    g = repo / cc.GATE_HISTORY_REL
    # AAA.US examined before it joined the table: incumbent only.
    cc.record_gate(g, on="2026-10-01", key=f"{ON_TABLE}@1d@eodhd", ready=False)
    cc.record_gate(g, on="2026-11-15", key=f"{ON_TABLE}@1d@eodhd", ready=bool(table_ready))
    cc.record_gate(g, on="2026-11-15", key=f"{OFF}@1d@eodhd", ready=bool(inc_ready_off))
    pool = []
    for i, (inst, d, hit) in enumerate([
            (ON_TABLE, "2026-10-02", 0),            # before it joined: incumbent only
            (ON_TABLE, "2026-11-16", b_table_hits),
            (OFF, "2026-11-16", 0)]):
        pool.append({"event": "RESOLVED", "trial_id": f"SCREEN-{i}", "date": d,
                     "instrument_bar_size": f"{inst} 1d",
                     "result_summary": "edge present" if hit else "edge absent"})
    _jl(repo / cc.POOL_REL, pool)
    return repo, table_path


# ------------------------------------------------------------- plants (RED on HEAD)

def test_plant_a_phase_with_a_tick_missing_its_membership_is_unread(tmp_path):
    repo, tp = _world(tmp_path, record_first_tick=False)
    rec = cc.compare(repo, table_path=tp, phase="2026-Q4", start="2026-10-01",
                     end="2026-12-31")
    assert rec["coverage"]["ok"] is False
    assert rec["verdict"] == cc.UNREAD


def test_plant_criterion_a_attributes_by_the_table_in_force_that_day(tmp_path):
    repo, tp = _world(tmp_path)
    rec = cc.compare(repo, table_path=tp, phase="2026-Q4", start="2026-10-01",
                     end="2026-12-31")
    # three examinations are the incumbent's; only the 11-15 AAA.US one is the table's
    assert rec["a"]["incumbent"] == [2, 3]
    assert rec["a"]["table"] == [1, 1]


def test_plant_criterion_b_attributes_by_the_table_in_force_that_day(tmp_path):
    repo, tp = _world(tmp_path)
    rec = cc.compare(repo, table_path=tp, phase="2026-Q4", start="2026-10-01",
                     end="2026-12-31")
    assert rec["b"]["table"]["sign"] == [1, 1]
    assert rec["b"]["incumbent"]["sign"] == [1, 3]


def test_plant_a_passing_phase_is_final_only_once_two_reads_agree(tmp_path):
    repo, tp = _world(tmp_path)
    first = cc.tick(repo, on="2027-01-01", table_path=tp)
    assert first["act"] == "read" and first["verdict"] == cc.CUTOVER
    assert tt.load(tp).mode == "shadow"          # one read flips nothing
    second = cc.tick(repo, on="2027-01-02", table_path=tp)
    assert second["act"] == "final" and second["verdict"] == cc.CUTOVER
    table = tt.load(tp)
    assert table.mode == "sole_source"
    assert table.cutover_ref == f"{cc.PREREG_REL}#cutover-2026-Q4-final"
    assert carried_mode(tp) == ("sole_source", table.cutover_ref, "carried")


def test_plant_a_rollback_is_never_undone_and_late_data_never_reflips(tmp_path):
    repo, tp = _world(tmp_path)
    cc.tick(repo, on="2027-01-01", table_path=tp)
    cc.tick(repo, on="2027-01-02", table_path=tp)
    t = tt.load(tp)
    import dataclasses
    tt.save(dataclasses.replace(t, mode="shadow", cutover_ref=None), tp)  # rollback
    # a late incumbent ready examination dated inside the phase arrives
    cc.record_gate(repo / cc.GATE_HISTORY_REL, on="2026-11-15",
                   key="ZZZ.US@1d@eodhd", ready=True)
    out = cc.tick(repo, on="2027-01-03", table_path=tp)
    assert out["act"] == "refine"
    assert tt.load(tp).mode == "shadow"
    rows = [json.loads(x) for x in cc.record_store(tp).read_text(encoding="utf-8").splitlines()]
    assert [r["kind"] for r in rows] == ["READ", "FINAL", "APPLIED", "REFINE"]


def test_plant_an_unread_phase_is_not_a_miss(tmp_path):
    repo, tp = _world(tmp_path, record_first_tick=False)
    cc.tick(repo, on="2027-01-01", table_path=tp)
    out = cc.tick(repo, on="2027-01-02", table_path=tp)
    assert out["verdict"] == cc.UNREAD and out["flip"].startswith("none")
    final = [json.loads(x) for x in cc.record_store(tp).read_text(encoding="utf-8").splitlines()][-1]
    assert final["second_consecutive_miss"] is False


def test_plant_the_recorders_are_wired_into_the_tick_and_the_loop():
    def calls(path, fn):
        tree = ast.parse((REPO / path).read_text(encoding="utf-8"))
        f = next(n for n in ast.walk(tree)
                 if isinstance(n, ast.FunctionDef) and n.name == fn)
        return [n.func.attr for n in ast.walk(f)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
    assert "record_membership" in calls("adaptive_apex/prospecting/emission.py", "run_tick")
    assert calls("scripts/loop_background.py", "prepare_instrument").count("gate_history") == 2
    assert "tick" in calls("adaptive_apex/prospecting/boundary_learning.py", "run")


# ------------------------------------------------------------- twins (GREEN)

def test_twin_a_table_below_the_incumbent_holds_and_flips_nothing(tmp_path):
    repo, tp = _world(tmp_path, table_ready=0)
    cc.tick(repo, on="2027-01-01", table_path=tp)
    out = cc.tick(repo, on="2027-01-02", table_path=tp)
    assert out["verdict"] == cc.HOLD
    assert tt.load(tp).mode == "shadow"


def test_twin_a_second_consecutive_hold_is_recorded_as_a_finding(tmp_path):
    repo, tp = _world(tmp_path, table_ready=0)
    _jl(cc.record_store(tp), [{"phase": "2026-Q3", "kind": "FINAL", "verdict": cc.HOLD,
                               "id": "cutover-2026-Q3-final"}])
    cc.tick(repo, on="2027-01-01", table_path=tp)
    cc.tick(repo, on="2027-01-02", table_path=tp)
    final = [json.loads(x) for x in cc.record_store(tp).read_text(encoding="utf-8").splitlines()][-1]
    assert final["second_consecutive_miss"] is True and "finding" in final


def test_twin_an_unreadable_history_row_refuses_coverage(tmp_path):
    repo, tp = _world(tmp_path)
    with open(repo / cc.GATE_HISTORY_REL, "a", encoding="utf-8") as fh:
        fh.write("{not json\n")
    rec = cc.compare(repo, table_path=tp, phase="2026-Q4", start="2026-10-01",
                     end="2026-12-31")
    assert rec["coverage"]["ok"] is False and rec["verdict"] == cc.UNREAD


def test_twin_a_settled_final_with_no_late_movement_writes_nothing(tmp_path):
    repo, tp = _world(tmp_path, table_ready=0)
    cc.tick(repo, on="2027-01-01", table_path=tp)
    cc.tick(repo, on="2027-01-02", table_path=tp)
    before = cc.record_store(tp).read_bytes()
    assert cc.tick(repo, on="2027-01-03", table_path=tp)["act"] == "none"
    assert cc.record_store(tp).read_bytes() == before


def test_twin_read_yield_without_table_by_day_is_unchanged():
    rows = [{"event": "RESOLVED", "trial_id": "SCREEN-1", "date": "2026-10-05",
             "instrument_bar_size": "AAA.US 1d", "result_summary": "edge present"}]
    r = read_yield(rows, start="2026-10-01", end="2026-12-31", on_table=lambda i: i == "AAA.US")
    assert r.b_passes is True and r.table["sign"].n == 1


def test_twin_closed_phase_is_the_quarter_before():
    assert cc.closed_phase("2027-01-01") == ("2026-Q4", "2026-10-01", "2026-12-31")
    assert cc.closed_phase("2026-12-22") == ("2026-Q3", "2026-07-01", "2026-09-30")


def test_twin_recorders_refuse_a_row_they_cannot_date(tmp_path):
    with pytest.raises(cc.CutoverMisuse):
        cc.record_gate(tmp_path / "g.jsonl", on="", key="A@1d", ready=True)
    assert cc.gate_history(tmp_path, "bad", "A@1d", True) is not None


def test_plant_s1_prime_a_quiet_tick_never_settles_a_phase(tmp_path):
    """R-CL1416-3 P2: two identical reads with the creation loop down between
    them stay READ; the loop running between the next pair settles it."""
    repo, tp = _world(tmp_path)
    cc.tick(repo, on="2027-01-03", table_path=tp)
    # no creation progress on 2027-01-03: the next identical read does not settle
    assert cc.tick(repo, on="2027-01-04", table_path=tp)["act"] == "read"
    _jl(repo / cc.CREATION_PROGRESS_REL,
        [{"cell": "x", "outcome": "y", "t": "2027-01-04T03:00:00Z"}])
    assert cc.tick(repo, on="2027-01-05", table_path=tp)["act"] == "final"
