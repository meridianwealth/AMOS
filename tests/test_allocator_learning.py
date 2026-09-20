"""H32 for the allocator's learner (charter build order addendum 21 row F4,
2026-09-20): disciplined from envelope versions against allocation batches;
not_frozen gradable only with evidence pending (never a vacuous GREEN);
the unmeasured questions named; revocable from the git history; and the
learner folded onto its own card."""

import json
import os

from adaptive_apex.health import allocator_learning as al
from adaptive_apex.reporting import learner_projection as lp


def test_off_boundary_updates_are_versions_between_batches_off_any_boundary():
    batches = ["2026-08-01", "2026-09-15"]
    assert al.off_boundary_updates(["2026-07-20", "2026-08-01", "2026-09-20"], batches) == []
    assert al.off_boundary_updates(["2026-08-20"], batches) == ["2026-08-20"]
    assert al.off_boundary_updates(["2026-10-01"], ["2026-09-01", "2026-12-01"]) == []   # a phase start
    assert al.off_boundary_updates(["2026-08-20"], ["2026-09-15"]) == []                 # one batch: nothing between


def test_allocation_batches_are_the_alloc_batch_rows_only():
    rows = [{"shape": "batch", "batch_id": "ALLOC-2026-09-01-pin", "decided_on": "2026-09-01"},
            {"shape": "batch", "batch_id": "T2-x", "decided_on": "2026-09-02"},
            {"shape": "period", "batch_id": "ALLOC-x", "decided_on": "2026-09-03"}]
    assert al.allocation_batches(rows) == ["2026-09-01"]


def test_evidence_pending_reads_the_paper_books_states_and_n():
    assert al.evidence_pending({"status": {"a": {"state": "REFUSED", "why": "n=3"}}})[0] is False
    assert al.evidence_pending({"status": {"a": {"state": "HOLDING_AT_T1", "why": "n=25"}}})[0] is True
    assert al.evidence_pending({"status": {"a": {"state": "PROMOTED", "why": ""}}})[0] is True
    assert al.evidence_pending(None) == (False, {"states": {}, "max_n": 0})


def test_analyzer_never_ticks_not_frozen_without_evidence(tmp_path, monkeypatch):
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "data", "tester"))
    with open(os.path.join(root, al.T2_STATUS), "w") as fh:
        json.dump({"status": {"a": {"state": "REFUSED", "why": "n=1"}}}, fh)
    monkeypatch.setattr(al, "envelope_versions", lambda r: ["2026-08-30", "2026-09-01"])
    rs, st = al.analyze_allocator_learning("2026-09-20", root)
    by = {r.question_id.split(".")[-1]: r for r in rs}
    assert st["allocation_batches"] == 0 and st["evidence_pending"] is False
    assert by["disciplined"].outcome == "GREEN" and "0 allocation batch" in by["disciplined"].detail
    assert by["not_frozen"].outcome == "SKIPPED" and "nothing to move on" in by["not_frozen"].detail
    assert all(by[q].outcome == "SKIPPED" and by[q].detail.startswith("UNMEASURED")
               for q in ("improving", "not_overfitting", "forgets_correctly"))
    assert by["revocable"].outcome == "GREEN"
    assert all(r.component_no == 43 and r.checker == "DOUBLE_LOOP" for r in rs)


def test_analyzer_reads_frozen_only_with_evidence_and_chasing_between_batches(tmp_path, monkeypatch):
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "data", "tester"))
    with open(os.path.join(root, al.T2_STATUS), "w") as fh:
        json.dump({"status": {"a": {"state": "PROMOTED", "why": "n=40"}}}, fh)
    with open(os.path.join(root, al.TELEMETRY), "w") as fh:
        for d in ("2026-01-10", "2026-09-15"):
            fh.write(json.dumps({"shape": "batch", "batch_id": "ALLOC-%s-pin" % d, "decided_on": d,
                                 "candidate_table": [{"x": 1}]}) + "\n")
    monkeypatch.setattr(al, "envelope_versions", lambda r: ["2026-01-05", "2026-02-20"])
    rs, st = al.analyze_allocator_learning("2026-09-20", root)
    by = {r.question_id.split(".")[-1]: r for r in rs}
    assert by["disciplined"].outcome == "RED" and "2026-02-20" in by["disciplined"].detail
    assert by["not_frozen"].outcome == "AMBER" and "frozen" in by["not_frozen"].detail


def test_unreadable_history_is_skipped_never_graded(tmp_path, monkeypatch):
    monkeypatch.setattr(al, "envelope_versions", lambda r: None)
    rs, _ = al.analyze_allocator_learning("2026-09-20", str(tmp_path))
    by = {r.question_id.split(".")[-1]: r for r in rs}
    assert by["disciplined"].outcome == "SKIPPED" and by["revocable"].outcome == "SKIPPED"


def test_the_allocator_has_its_own_card_and_leaves_the_unmeasured_list():
    keys = [g[0] for g in lp.GROUPS]
    assert "allocator" in keys
    spec = [s for g in lp.GROUPS for s in g[3]]
    assert al.LEARNER in spec
    cards = lp.fold([{"question_id": "H32.allocator.disciplined", "run_on": "2026-09-20",
                      "outcome": "GREEN", "detail": "d", "component_label": "Deployment scheduler",
                      "inputs_note": "x"}])
    card = [c for c in cards["cards"] if c["key"] == "allocator"][0]
    assert card["crew"] == "PR" and card["answers"]["disciplined"]["st"] == "fine"
    assert al.LEARNER not in [u["name"] for u in cards["unmeasured_learners"]]
