"""F6 (ruled 2026-09-22): a recurring GAP CLASS escalates, with its process
root stated - mapped where one is ruled, `unmapped` otherwise, never skipped;
the window is the estate's own and no clock is read; an absent store files
nothing rather than reporting calm."""

import json
import os

from adaptive_apex.health import gap_escalation as ge
from adaptive_apex.health.learning_health import PROCESS_ROOTS


def _f(cls, day, n=1):
    return [{"gap_class": cls, "run_on": day, "finding_id": "F-%s-%d" % (cls, i)} for i in range(n)]


def test_only_findings_inside_the_window_count_and_the_day_is_threaded():
    rows = _f("G7", "2026-09-20", 3) + _f("G7", "2026-07-01", 9)
    assert ge.gap_class_counts(rows, "2026-09-22") == {"G7": 3}
    # the same store read on a later day sees the window move, with no clock
    assert ge.gap_class_counts(rows, "2026-12-31") == {}
    # a finding with no gap class is not given one
    assert ge.gap_class_counts([{"run_on": "2026-09-20"}], "2026-09-22") == {}


def test_a_class_past_the_limit_escalates_and_a_class_below_it_does_not():
    below = ge.escalations(_f("G5", "2026-09-21", 2), [], "2026-09-22")
    assert below == []
    at = ge.escalations(_f("G5", "2026-09-21", 3), [], "2026-09-22")
    assert [(e.finding_class, e.level) for e in at] == [("G5", 2)]


def test_the_ruled_mapping_names_a_root_and_every_other_class_says_unmapped():
    root, fix = ge.root_for("G8")
    assert root == PROCESS_ROOTS["code_ahead_of_spec"][0]
    assert "unmapped" not in root
    for cls in ("G7", "G5", "G12", "G2", "G11", "G99"):
        r, _f2 = ge.root_for(cls)
        assert r.startswith("unmapped process root"), cls
        assert cls in r


def test_every_receipt_states_its_root_at_every_level(tmp_path):
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "data", "health"))
    with open(os.path.join(root, ge.FINDINGS), "w", encoding="utf-8") as fh:
        for r in _f("G8", "2026-09-21", 3) + _f("G7", "2026-09-21", 20):
            fh.write(json.dumps(r) + "\n")
    rs = ge.receipts("2026-09-22", root)
    by = {r.question_id: r for r in rs}
    l2 = [r for k, r in by.items() if k.endswith("G8")][0]
    l4 = [r for k, r in by.items() if k.endswith("G7")][0]
    assert "L2" in l2.question_id and "code_ahead_of_spec" not in l2.detail
    assert PROCESS_ROOTS["code_ahead_of_spec"][0] in l2.detail       # the ruled root, in words
    assert "L4" in l4.question_id and "unmapped process root" in l4.detail
    assert all(r.component_no == 50 and r.outcome == "AMBER" for r in rs)


def test_the_remediation_load_trigger_names_the_component_not_a_class():
    orders = [{"status": "OPEN", "origin_component_no": 50}] * 9
    escs = ge.escalations([], orders, "2026-09-22")
    assert [(e.finding_class, e.level) for e in escs] == [("component:50", 3)]
    assert ge.component_open_orders([{"status": "CLOSED", "origin_component_no": 50}]) == {}


def test_an_absent_findings_store_files_nothing(tmp_path):
    assert ge.receipts("2026-09-22", str(tmp_path)) == []
