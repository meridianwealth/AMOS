"""F86 WORK-ORDER-RETIREMENT — CL-291, CL-293, CL-294, CL-296.

Every plant here was written BEFORE the fix and run on HEAD e49d264, where
each read RED for the reason its docstring names (FIX_DRILL step 12). Each
plant has a GREEN twin on the same path. Planted estates only: nothing here
reads the live stores, the live vault or the live register view — the view
is PLANTED through `checker_step(register=...)` (the F53 lesson: a test that
reads the estate breaks the day the estate improves).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.health import fix_loop as fl
from adaptive_apex.health import order_retirement as orr
from adaptive_apex.health import work_orders as wo


# ------------------------------------------------------------------ helpers

def _w(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


COND = "F-MECH-CORRECT-Q99.C1"
QID = "Q99.C1"


def _estate(tmp_path, *, orders=None, findings=None, cond=COND, qid=QID):
    h = tmp_path / "health"
    _w(h / "findings.jsonl", findings or [
        {"finding_id": cond, "question_ids": [qid], "fix_class": "C",
         "symptom": "planted", "run_on": "2026-11-01", "lens": "CORRECT"}])
    _w(h / "work_orders.jsonl", orders if orders is not None else [
        {"order_id": "WO-2026-11-01-0001", "finding_ids": [cond], "status": "OPEN",
         "money_path": False, "severity": 1.0, "lenses": ["CORRECT"]}])
    return h


def _night(h, day, outcome, cond=COND, qid=QID, detail="d"):
    from dataclasses import asdict
    _w(h / "harness_ledger.jsonl", [asdict(_receipt(day, outcome, qid, cond))])


def _orders(h):
    from adaptive_apex.health.closure_chain import latest_orders
    return latest_orders(str(h))


def _row(h, cond=COND):
    return fl.load(str(h)).get("FX-" + cond)


def _view(done: bool, *, done_on="2026-11-05", cl="CL-901", row="PLANT-ROW",
          status_open=False, cond=COND):
    """A planted register view: one condition keyed to one CL."""
    return orr.RegisterView(
        keys={cond: (cl,)},
        cl_done={cl: orr.ClDone(done=done and not status_open, done_on=done_on if done else None,
                                row=row, commit="abc1234" if done else None,
                                why="planted" + (" (CL status OPEN)" if status_open else ""))},
        source="planted")


def _days(h, start, n, outcome, cond=COND, qid=QID):
    for d in range(start, start + n):
        _night(h, f"2026-11-{d:02d}", outcome, cond, qid)


# ------------------------------------------------------------------ CL-294: ids

def test_cl294_plant_two_runs_minting_on_one_first_seen_date_do_not_collide():
    """RED on HEAD: `group_by_origin` minted WO-{run_on}-0001 in both calls,
    so a later run's different condition took an existing id."""
    from adaptive_apex.health.graphs import MeasuredDependencyGraph
    g = MeasuredDependencyGraph([])
    a = wo.group_by_origin([_finding("F-MECH-A", "2026-09-17")], g, {}, "h", filed_on="2026-10-01")
    b = wo.group_by_origin([_finding("F-MECH-B", "2026-09-17")], g, {}, "h", filed_on="2026-10-02")
    assert a[0].order_id != b[0].order_id
    assert a[0].order_id.startswith("WO-2026-10-01-")          # the FILING night, readable


def test_cl294_twin_one_night_one_condition_is_one_id():
    from adaptive_apex.health.graphs import MeasuredDependencyGraph
    g = MeasuredDependencyGraph([])
    a = wo.group_by_origin([_finding("F-MECH-A", "2026-09-17")], g, {}, "h", filed_on="2026-10-01")
    b = wo.group_by_origin([_finding("F-MECH-A", "2026-09-17")], g, {}, "h", filed_on="2026-10-01")
    assert a[0].order_id == b[0].order_id


def test_cl294_plant_a_reraise_after_a_close_is_not_the_closed_orders_id():
    """A1: a re-raised condition is cut from its OLD finding row (first seen
    long ago); the id must not reproduce the CLOSED order's."""
    closed = orr.order_id_for("2026-09-17", ["F-MECH-A"])
    again = orr.order_id_for("2026-11-20", ["F-MECH-A"])
    assert closed != again and closed.endswith(again[-8:])    # same condition hash, new night


def test_cl294_plant_the_row_close_resolves_the_order_by_condition_not_by_a_reminted_id(tmp_path):
    """RED on HEAD: the close pass took `meta.order_id`, which the re-minting
    had moved onto another condition, and closed THAT order (live instance:
    WO-2026-10-10-0003, 2026-10-18)."""
    other = "F-MECH-ALIVE-Q98.A1"
    h = _estate(tmp_path, orders=[
        {"order_id": "WO-2026-11-01-0001", "finding_ids": [COND], "status": "OPEN",
         "money_path": False, "severity": 1.0, "lenses": ["CORRECT"]},
        # the SAME id, re-minted later onto a different condition (CL-294)
        {"order_id": "WO-2026-11-01-0001", "finding_ids": [other], "status": "OPEN",
         "money_path": False, "severity": 1.0, "lenses": ["ALIVE"]},
        # and the planted condition's own live order under another id
        {"order_id": "WO-2026-11-02-0001", "finding_ids": [COND], "status": "OPEN",
         "money_path": False, "severity": 1.0, "lenses": ["CORRECT"]}],
        findings=[
            {"finding_id": COND, "question_ids": [QID], "fix_class": "C", "symptom": "p",
             "run_on": "2026-11-01", "lens": "CORRECT"},
            {"finding_id": other, "question_ids": ["Q98.A1"], "fix_class": "C", "symptom": "p",
             "run_on": "2026-11-01", "lens": "ALIVE"}])
    # the row for COND was opened from WO-2026-11-01-0001 before the re-mint
    _w(h / "fix_loop" / "checker_events.jsonl", [
        {"row": "FX-" + COND, "who": "checker", "verb": "opened", "inst": 1, "on": "2026-11-01",
         "order_id": "WO-2026-11-01-0001", "question_ids": [QID], "fix_class": "C",
         "role": "engineering", "money_path": False, "severity": 1.0, "symptom": "p",
         "since": "2026-11-01"}])
    _days(h, 2, 3, "GREEN")                                    # COND quiet
    _days(h, 2, 3, "AMBER", cond=other, qid="Q98.A1")          # the other still fires
    fl.checker_step("2026-11-04", str(h), register=orr.EMPTY_VIEW)
    o = _orders(h)
    assert o["WO-2026-11-02-0001"]["status"] == "CLOSED"       # COND's own live order
    assert o["WO-2026-11-01-0001"]["status"] == "OPEN"         # the other condition, untouched
    assert o["WO-2026-11-01-0001"]["finding_ids"] == [other]


def test_cl294_twin_one_order_one_row_closes_as_before(tmp_path):
    h = _estate(tmp_path)
    _night(h, "2026-11-01", "AMBER")
    fl.checker_step("2026-11-01", str(h), register=orr.EMPTY_VIEW)
    _days(h, 2, 3, "GREEN")
    fl.checker_step("2026-11-04", str(h), register=orr.EMPTY_VIEW)
    o = _orders(h)["WO-2026-11-01-0001"]
    assert o["status"] == "CLOSED" and o["closed_on"] == "2026-11-04"
    assert _row(h)["state"] == "CLOSED_WITHOUT_PROOF"


# ------------------------------------------------------------------ CL-293: the orphan

def test_cl293_plant_an_open_order_with_no_row_and_three_green_closes(tmp_path):
    """RED on HEAD: the close pass iterated rows only, so an order that went
    quiet before the loop opened a row for it stood open for ever (17 live)."""
    h = _estate(tmp_path)
    _days(h, 1, 3, "GREEN")
    rs, rec = fl.checker_step("2026-11-03", str(h), register=orr.EMPTY_VIEW)
    o = _orders(h)["WO-2026-11-01-0001"]
    assert o["status"] == "CLOSED" and "no fix-loop row" in o["closed_by"]
    assert rec["orphans_closed"] == ["WO-2026-11-01-0001"]


def test_cl293_twin_an_orphan_whose_last_day_is_unmeasured_stays_open(tmp_path):
    h = _estate(tmp_path)
    _days(h, 1, 2, "GREEN")
    _night(h, "2026-11-03", "SKIPPED")
    fl.checker_step("2026-11-03", str(h), register=orr.EMPTY_VIEW)
    assert _orders(h)["WO-2026-11-01-0001"]["status"] == "OPEN"


def test_cl293_twin_an_order_with_a_live_row_is_the_rows_to_close_not_the_orphan_passs(tmp_path):
    h = _estate(tmp_path)
    _night(h, "2026-11-01", "AMBER")
    fl.checker_step("2026-11-01", str(h), register=orr.EMPTY_VIEW)
    _days(h, 2, 2, "GREEN")
    rs, rec = fl.checker_step("2026-11-03", str(h), register=orr.EMPTY_VIEW)
    assert rec["orphans_closed"] == [] and _orders(h)["WO-2026-11-01-0001"]["status"] == "OPEN"


def test_cl293_plant_an_order_whose_only_row_is_closed_for_an_earlier_instance_is_an_orphan(tmp_path):
    """A3: a CLOSED row leaves the order exactly where no row would."""
    h = _estate(tmp_path)
    _w(h / "fix_loop" / "checker_events.jsonl", [
        {"row": "FX-" + COND, "who": "checker", "verb": "opened", "inst": 1, "on": "2026-10-01",
         "order_id": "WO-2026-10-01-0009", "question_ids": [QID]},
        {"row": "FX-" + COND, "who": "checker", "verb": "closed", "inst": 1, "on": "2026-10-04"}])
    _days(h, 1, 3, "GREEN")
    rs, rec = fl.checker_step("2026-11-03", str(h), register=orr.EMPTY_VIEW)
    assert rec["orphans_closed"] == ["WO-2026-11-01-0001"]


# ------------------------------------------------------------------ CL-291: the key

def test_cl291_plant_false_done_stays_open_and_is_named(tmp_path):
    """RED on HEAD: nothing read the register, so a DONE whose condition
    fired after done_on was closed as quiet without a word (P1 / P1c)."""
    h = _estate(tmp_path)
    _days(h, 1, 5, "AMBER")
    _night(h, "2026-11-06", "AMBER")                            # after done_on 11-05
    _days(h, 7, 3, "GREEN")
    rs, rec = fl.checker_step("2026-11-09", str(h), register=_view(True))
    assert _orders(h)["WO-2026-11-01-0001"]["status"] == "OPEN"
    r = {x.question_id: x for x in rs}["HC.fixloop.retirement"]
    assert r.outcome == "AMBER" and "CL-901" in r.detail and "2026-11-06" in r.detail
    assert rec["retirement"]["FALSE_DONE"] == 1


def test_cl291_twin_fired_only_up_to_done_on_then_quiet_retires_with_proof(tmp_path):
    """P1b / P1d: the day equal to done_on is before the fix (R-F86-4)."""
    h = _estate(tmp_path)
    _days(h, 1, 5, "AMBER")                                     # fires through 11-05 == done_on
    _days(h, 6, 3, "GREEN")
    rs, rec = fl.checker_step("2026-11-08", str(h), register=_view(True))
    o = _orders(h)["WO-2026-11-01-0001"]
    assert o["status"] == "CLOSED"
    assert "CL-901" in o["closed_by"] and "PLANT-ROW" in o["closed_by"] and "abc1234" in o["closed_by"]
    assert rec["retirement"]["RETIRE_WITH_PROOF"] == 1
    assert {x.question_id: x for x in rs}["HC.fixloop.retirement"].outcome == "GREEN"


def test_cl291_plant_a_retirement_with_proof_reads_closed_on_the_row_not_closed_without_proof(tmp_path):
    """The fold read every checker close without an agent `proved` as
    CLOSED_WITHOUT_PROOF; a register proof is a proof."""
    h = _estate(tmp_path)
    _days(h, 1, 5, "AMBER")
    fl.checker_step("2026-11-05", str(h), register=_view(True))   # opens the row
    _days(h, 6, 3, "GREEN")
    fl.checker_step("2026-11-08", str(h), register=_view(True))
    assert _row(h)["state"] == "CLOSED"


def test_cl291_plant_split_fold_a_verified_row_with_the_cl_still_open_never_retires(tmp_path):
    """P4 (R-F86-3): CL-29's shape — the row is BUILT, the CL stays OPEN."""
    h = _estate(tmp_path)
    _days(h, 6, 3, "GREEN")
    rs, rec = fl.checker_step("2026-11-08", str(h), register=_view(True, status_open=True))
    o = _orders(h)["WO-2026-11-01-0001"]
    assert rec["retirement"]["RETIRE_WITH_PROOF"] == 0
    assert o["status"] == "CLOSED" and "QUIET_UNMARKED" in o["closed_by"]   # I54's close, named


def test_cl291_plant_an_unmeasured_last_day_is_done_unconfirmed_not_retired(tmp_path):
    """P7: a missing measurement is not a fixed fault (R4 clause c)."""
    h = _estate(tmp_path)
    _night(h, "2026-11-06", "GREEN")
    _days(h, 7, 2, "SKIPPED")
    rs, rec = fl.checker_step("2026-11-08", str(h), register=_view(True))
    assert _orders(h)["WO-2026-11-01-0001"]["status"] == "OPEN"
    assert rec["retirement"]["DONE_UNCONFIRMED"] == 1


def test_cl291_twin_an_unkeyed_order_follows_i54_unchanged(tmp_path):
    """P5: a name match is never a key; with nothing declared the order
    closes under I54 without proof, exactly as before."""
    h = _estate(tmp_path)
    _days(h, 6, 3, "GREEN")
    rs, rec = fl.checker_step("2026-11-08", str(h), register=orr.EMPTY_VIEW)
    o = _orders(h)["WO-2026-11-01-0001"]
    assert o["status"] == "CLOSED" and "no proof on record" in o["closed_by"]
    assert rec["retirement"]["UNKEYED"] == 1


def test_cl291_classify_is_a_pure_read_and_idempotent():
    view = _view(True)
    days = {f"2026-11-{d:02d}": "AMBER" for d in range(1, 6)}
    days.update({f"2026-11-{d:02d}": "GREEN" for d in range(6, 9)})
    a = orr.classify(COND, days, view)
    b = orr.classify(COND, days, view)
    assert a == b and a[0] == orr.RETIRE_WITH_PROOF


# ------------------------------------------------------------------ CL-296: the re-raise

def _receipt(day, outcome, qid=QID, fid=COND, checker="CORRECT"):
    from adaptive_apex.health.ledger import CheckReceipt
    return CheckReceipt(run_on=day, checker=checker, component_no=17, component_label="c",
                        question_id=qid, outcome=outcome, seed=None, inputs_note="planted",
                        detail="planted", finding_id=fid)


def _closed_order(closed_on="2026-11-08"):
    return {"order_id": "WO-2026-11-01-0001", "finding_ids": [COND], "status": "CLOSED",
            "money_path": False, "severity": 1.0, "lenses": ["CORRECT"],
            "closed_by": f"fix loop {closed_on}: detector GREEN on the last 3 run days"}


def test_cl296_plant_a_red_after_the_close_is_re_raised_once():
    """RED on HEAD: the inlet cut orders only from findings whose id was not
    yet known, so a condition returning after a close never became work."""
    found = [_finding(COND, "2026-11-01", lens="CORRECT")]
    out = orr.reraise_candidates(found, known={COND}, orders={"WO-2026-11-01-0001": _closed_order()},
                                 history=[_receipt("2026-11-0%d" % d, "AMBER") for d in range(1, 6)],
                                 tonight=[_receipt("2026-11-10", "RED")], run_on="2026-11-10")
    assert [(f.finding_id, prev) for f, prev, _why in out] == [(COND, "WO-2026-11-01-0001")]


def test_cl296_twin_one_amber_after_the_close_is_withheld_three_re_raise():
    found = [_finding(COND, "2026-11-01", lens="CORRECT")]
    orders = {"WO-2026-11-01-0001": _closed_order()}
    pre = [_receipt("2026-11-0%d" % d, "AMBER") for d in range(1, 6)]   # pre-close days never count
    one = orr.reraise_candidates(found, {COND}, orders, history=pre, tonight=[_receipt("2026-11-10", "AMBER")],
                                 run_on="2026-11-10")
    assert one == []
    three = orr.reraise_candidates(found, {COND}, orders,
                                   history=pre + [_receipt("2026-11-10", "AMBER"), _receipt("2026-11-11", "AMBER")],
                                   tonight=[_receipt("2026-11-12", "AMBER")], run_on="2026-11-12")
    assert len(three) == 1


def test_cl296_twin_an_unchanged_green_condition_re_raises_nothing_and_a_live_order_absorbs():
    found = [_finding(COND, "2026-11-01", lens="CORRECT")]
    orders = {"WO-2026-11-01-0001": _closed_order()}
    assert orr.reraise_candidates(found, {COND}, orders, history=[], tonight=[_receipt("2026-11-10", "GREEN")],
                                  run_on="2026-11-10") == []
    live = dict(orders, **{"WO-2026-11-09-0001": dict(_closed_order(), order_id="WO-2026-11-09-0001", status="OPEN")})
    assert orr.reraise_candidates(found, {COND}, live, history=[], tonight=[_receipt("2026-11-10", "RED")],
                                  run_on="2026-11-10") == []


def test_cl296_plant_a_capability_finding_found_again_after_its_close_re_raises():
    cap = "F-CAP-adaptive_apex_health_x.py"
    found = [_finding(cap, "2026-11-10", lens="CAPABILITY")]
    orders = {"WO-2026-11-01-0001": dict(_closed_order(), finding_ids=[cap], lenses=["CAPABILITY"])}
    out = orr.reraise_candidates(found, {cap}, orders, history=[], tonight=[], run_on="2026-11-10")
    assert len(out) == 1 and out[0][1] == "WO-2026-11-01-0001"


def test_cl296_closed_on_is_read_from_the_field_then_closed_by_then_named_absent():
    assert orr.closed_on_of({"closed_on": "2026-11-08", "closed_by": "x"}) == "2026-11-08"
    assert orr.closed_on_of(_closed_order("2026-11-07")) == "2026-11-07"
    assert orr.closed_on_of({"closed_by": "c32f8e6"}) is None


def test_cl296_plant_the_inlet_cuts_a_re_raised_order_carrying_its_predecessor(tmp_path, monkeypatch):
    """Through the REAL inlet: a CLOSED condition, RED tonight, becomes a new
    order with `reraised_from`; the finding store gains no row."""
    from adaptive_apex.health import full_assurance as fa
    h = tmp_path / "health"
    from dataclasses import asdict
    _w(h / "findings.jsonl", [asdict(_finding(COND, "2026-11-01", lens="CORRECT"))])
    _w(h / "work_orders.jsonl", [_closed_order("2026-11-08")])
    for d in range(1, 6):
        _night(h, f"2026-11-{d:02d}", "AMBER")
    _night(h, "2026-11-10", "RED")
    f = _finding(COND, "2026-11-01", lens="CORRECT")
    outcome = fa.work_order_inlet([f], "2026-11-10", health_root=str(h), root=".",
                                  night=[_receipt("2026-11-10", "RED")])
    o = _orders(h)
    new = [x for x in o.values() if x["status"] == "OPEN"]
    assert len(new) == 1 and new[0]["reraised_from"] == "WO-2026-11-01-0001"
    assert new[0]["order_id"].startswith("WO-2026-11-10-")
    assert outcome["findings_persisted_new"] == 0 and outcome["work_orders"]["reraised"] == 1


# ------------------------------------------------------------------ a planted Finding

def _finding(fid, run_on, lens="CORRECT", qids=None):
    from adaptive_apex.health.finding import REQUIRED_VERIFICATION, Finding
    cap = ({"gap_class": "G8", "decision": {"choice": "connect", "what": "x", "why": "y",
                                             "how": "z", "next_test": "t"}}
           if lens == "CAPABILITY" else {})
    return Finding(finding_id=fid, run_on=run_on, seed=None, component_no=17, component_label="c",
                   loop="TESTING", lens=lens, symptom="planted", question_ids=qids or [QID],
                   evidence=["e"], likely_cause="x", fix_class="C", safe_change_envelope="x",
                   verification_required=sorted(REQUIRED_VERIFICATION), do_not=[], **cap)
