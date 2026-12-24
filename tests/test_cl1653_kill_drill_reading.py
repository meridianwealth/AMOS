"""F20 / CL-1653 (session A11, 2026-12-24): HC.drill.kill_quarterly grades
MX-08's quarterly kill drill from its store, so a drill that stops firing or
fails a leg reaches a receipt (freeze board, alerts, fix loop), not only a
printed line. Before this, nothing produced a receipt: on HEAD the module is
absent and every test here fails at import.

Plants (RED/AMBER): a drill with a failed leg; a drill at its 90th day with no
newer row (the 99-day lapse CL-1301 closed); no drill on record; the store
absent. Twin (GREEN): the same store with a current passing drill. Hermetic:
tmp_path stores only.
"""
import json
import os

import pytest

from adaptive_apex.health import kill_drill_reading as K
from adaptive_apex.health import scheduled_drills as SD

LEGS = {"fire": True, "latch": True, "refuse": True, "release_record": True}


def _row(run_on, outcome="PASS", legs=None, **kw):
    r = {"clazz": "kill_drill", "run_id": f"KD-{run_on}-SHADOW", "mode": "SHADOW",
         "run_on": run_on, "outcome": outcome, "legs": dict(LEGS if legs is None else legs),
         "rcp": "rcp:test"}
    r.update(kw)
    return r


def _store(root, rows):
    p = os.path.join(str(root), SD.DRILL_STORE)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return str(root)


def test_cl1653_plant_failed_leg_reads_red_naming_the_leg(tmp_path):
    root = _store(tmp_path, [_row("2026-12-24", "FAIL", legs=dict(LEGS, latch=False))])
    r = K.kill_drill_receipt("2026-12-25", root)
    assert r.outcome == "RED", r.detail
    assert "latch" in r.detail and "FAIL" in r.detail


def test_cl1653_plant_overdue_drill_reads_amber_with_days(tmp_path):
    # the CL-1301 shape: one drill 2026-09-16, nothing since, read on 2026-12-24
    root = _store(tmp_path, [_row("2026-09-16")])
    r = K.kill_drill_receipt("2026-12-24", root)
    assert r.outcome == "AMBER", r.detail
    assert "overdue" in r.detail and "2026-12-15" in r.detail and "9 day" in r.detail


def test_cl1653_plant_no_drill_on_record_is_owed_not_skipped(tmp_path):
    root = _store(tmp_path, [{"clazz": "other", "run_on": "2026-12-24"}])
    assert K.kill_drill_receipt("2026-12-24", root).outcome == "AMBER"


def test_cl1653_plant_store_absent_is_owed_not_skipped(tmp_path):
    r = K.kill_drill_receipt("2026-12-24", str(tmp_path))
    assert r.outcome == "AMBER" and "owed" in r.detail


def test_cl1653_twin_current_passing_drill_reads_green(tmp_path):
    root = _store(tmp_path, [_row("2026-09-16"), _row("2026-12-24")])
    r = K.kill_drill_receipt("2026-12-25", root)
    assert r.outcome == "GREEN", r.detail
    assert "2027-03-24" in r.detail          # 2026-12-24 + 90 days, the one rule
    assert r.component_no == 46 and r.question_id == "HC.drill.kill_quarterly"


def test_cl1653_due_day_itself_is_due_by_the_one_rule(tmp_path):
    # drill_due's own boundary: due ON the 90th day; the receipt uses the same rule
    root = _store(tmp_path, [_row("2026-09-16")])
    assert SD.drill_due(root, "2026-12-15")["due"] is True
    assert SD.drill_due(root, "2026-12-14")["due"] is False
    assert K.kill_drill_receipt("2026-12-14", root).outcome == "GREEN"
    assert K.kill_drill_receipt("2026-12-15", root).outcome == "AMBER"


def test_cl1653_missing_leg_or_unreadable_date(tmp_path):
    legs = dict(LEGS)
    legs.pop("refuse")
    r = K.kill_drill_receipt("2026-12-25", _store(tmp_path / "a", [_row("2026-12-24", legs=legs)]))
    assert r.outcome == "RED" and "refuse" in r.detail
    r = K.kill_drill_receipt("2026-12-25", _store(tmp_path / "b", [_row("not-a-date")]))
    assert r.outcome == "AMBER" and "no readable date" in r.detail


@pytest.mark.parametrize("rows,want", [([_row("2026-09-16")], "AMBER"),
                                       ([_row("2026-12-24", "FAIL", legs=dict(LEGS, fire=False))], "RED")])
def test_cl1653_shadow_caps_and_names_the_would_be_alarm(tmp_path, rows, want):
    r = K.kill_drill_receipt("2026-12-25", _store(tmp_path, rows), shadow=True)
    assert r.outcome == "SKIPPED"
    assert f"it would read {want}:" in r.detail      # the shape shadow_exit counts


def test_cl1653_nightly_appends_the_receipt_after_the_hooks():
    src = open(os.path.join(os.path.dirname(__file__), os.pardir, "scripts",
                            "run_health_checker.py"), encoding="utf-8").read()
    hook = src.index("run_nightly_hooks(run_on")
    ask = src.index("kill_drill_receipt(")
    persist = src.index("for rec in receipts:\n        ledger.append(rec)")
    assert hook < ask < persist
