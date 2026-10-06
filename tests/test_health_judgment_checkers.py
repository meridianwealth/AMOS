"""Build steps 10-14 DoDs:
10. a channel's authority moves only on matured N >= 20, never early (M-R1/2/3).
11. the v21->v23 skew class and the R-EST-3 collision class caught on
    planted cases.
12. a planted desync freezes only its joint; races and waste both named.
13. a planted ambiguous goal raises the ambiguity flag and a desk question.
14. a learner updating off-boundary goes RED as chasing; a recurring class
    escalates with its process root named.
"""

import pytest

from adaptive_apex.health.tester_scoring import (
    MATURED_N_FLOOR, SlotDecision, Verdict, channel_authority, matured,
    maturation_tick, score_allocator, score_channels, synthetic_vindication)
from adaptive_apex.health.checkers.architecture import (
    ABSENT, AppendOnlyMonitor, CONVERGENT, DIVERGENT, SpecNode, classify,
    enforcement_gaps, orphan_citations, sync_receipts)
from adaptive_apex.health.checkers.harmony import (
    JointObservation, TaskSpan, check_joint, concurrency_findings,
    direction_receipt, reconcile)
from adaptive_apex.health.checkers.double_loop import (
    GoalContract, WorkItem, attribution_receipt, blocking_work_order_stub,
    compounding_check, owner_ask_triggers, provisional_v0)
from adaptive_apex.health.graphs import (
    LineageEvent, MeasuredDependencyGraph, TraceabilityMatrix)
from adaptive_apex.health.learning_health import (
    LEARNERS, LearnerObservation, escalate, learner_receipts, lesson_word)
from adaptive_apex.governance.ruling_register import RULINGS


# ---- step 10: tester scoring --------------------------------------------

def _verdict(i, decided=0, tp=10, mintrl=30, predicted="decay",
             realised="decay", channel="shortfall", unres=False):
    return Verdict(f"V{i}", f"S{i}", channel, decided, tp, mintrl,
                   predicted, realised, unres)


def test_dod_never_scored_early_and_maturation_is_the_max():
    v = _verdict(1, decided=100, tp=50, mintrl=200)
    assert maturation_tick(v) == 300
    assert matured([v], now_tick=299) == []
    assert matured([v], now_tick=300) == [v]


def test_channel_authority_needs_matured_n_20_and_precision_half():
    few = [_verdict(i) for i in range(5)]
    scores = score_channels(few, now_tick=1000)
    rung, why = channel_authority(scores["shortfall"])
    assert rung == "AMBER_ONLY" and "matured N" in why
    many = [_verdict(i) for i in range(MATURED_N_FLOOR)]
    rung2, _ = channel_authority(score_channels(many, 1000)["shortfall"])
    assert rung2 == "RED_TRIGGER"
    wrong = [_verdict(i, realised="hold") for i in range(MATURED_N_FLOOR)]
    rung3, why3 = channel_authority(score_channels(wrong, 1000)["shortfall"])
    assert rung3 == "AMBER_ONLY" and "precision" in why3


def test_unresolvable_excluded_and_counted():
    vs = [_verdict(i) for i in range(10)] + [
        _verdict(99, unres=True)]
    s = score_channels(vs, 1000)["shortfall"]
    assert s.unresolvable_n == 1 and s.matured_n == 10


def test_synthetic_vindication_never_moves_authority():
    fire = lambda case: case.get("breach", False)
    res = synthetic_vindication(fire, [({"breach": True}, True),
                                       ({"breach": False}, False)])
    assert res["synthetic_recall"] == 1.0
    # authority still needs matured evidence: nothing here touches rungs.


def test_allocator_scoring_boundary_only():
    d = SlotDecision("D1", "A", "B", 0.05, 0.02)
    with pytest.raises(ValueError):
        score_allocator([d], at_boundary=False)
    out = score_allocator([d], at_boundary=True)
    assert out["vindication_rate"] == 1.0


# ---- step 11: architecture ----------------------------------------------

def test_dod_v21_v23_skew_class_caught_on_planted_case():
    m = TraceabilityMatrix(at_commit="testhead")
    nodes = [
        SpecNode("health.ledger", ("health/ledger", "health_ledger"), True),
        SpecNode("spec.text.never.landed", ("zqxwv_never_built",), True),
    ]
    cls = classify(m, nodes)
    assert cls["health.ledger"] == CONVERGENT
    assert cls["spec.text.never.landed"] == ABSENT   # the skew class
    receipts = sync_receipts("2026-09-04", m, nodes)
    absent = [r for r in receipts if "never.landed" in r.question_id]
    assert absent[0].outcome == "RED"                # money/judge node


def test_dod_rest3_collision_class_caught(tmp_path):
    p = tmp_path / "mod.py"
    p.write_text("# cites R-GOV-1 and the phantom R-ZZZ-99\n",
                 encoding="utf-8")
    register_ids = {r.ruling_id for r in RULINGS}
    orphans = orphan_citations([str(p)], register_ids)
    assert orphans[str(p)] == ["R-ZZZ-99"]


def test_enforcement_gaps_reads_real_test_corpus():
    binding = [r.ruling_id for r in RULINGS if r.binds]
    gaps = enforcement_gaps(binding)
    # R-GOV-1 is enforced by the register conformance test; the check must
    # NOT report it as a gap. (Whatever else it finds is reporting.)
    assert "R-GOV-1" not in gaps


def test_append_only_monitor_catches_mutation(tmp_path):
    ledger = tmp_path / "led.jsonl"
    ledger.write_text("row1\n", encoding="utf-8")
    mon = AppendOnlyMonitor(root=str(tmp_path))
    assert mon.check_and_update(str(ledger)) == "SKIPPED"   # first sight
    with open(ledger, "a", encoding="utf-8") as fh:
        fh.write("row2\n")
    assert mon.check_and_update(str(ledger)) == "GREEN"     # append ok
    ledger.write_text("rewritten\n", encoding="utf-8")
    assert mon.check_and_update(str(ledger)) == "RED"       # mutation


# ---- step 12: harmony + S-R5 --------------------------------------------

def test_dod_planted_desync_reds_only_its_joint():
    bad = check_joint(JointObservation("2026-09-04", "make_to_prove",
                                       9.0, 2.0))
    good = check_joint(JointObservation("2026-09-04", "look_to_make",
                                        1.0, 2.0))
    assert bad.outcome == "RED" and "this joint" in bad.detail
    assert good.outcome == "GREEN"


def test_early_arrival_is_red_not_a_bonus():
    r = check_joint(JointObservation("2026-09-04", "prove_to_look",
                                     0.0, 5.0, early=True))
    assert r.outcome == "RED" and "chasing" in r.detail


def test_reconciliation_names_every_mismatch():
    r = reconcile("2026-09-04", spawns=10, registry_rows=9,
                  paper_strategies=6, rejections=3,
                  verdicts_issued=4, ledger_entries=4)
    assert r.outcome == "RED"
    assert "registry rows 9" in r.detail and "rejections 3" in r.detail


def test_sr5_race_and_waste_both_named():
    g = MeasuredDependencyGraph([
        LineageEvent(1, "a", "write", "f"),
        LineageEvent(2, "b", "read", "f")])
    spans = [TaskSpan("a", 0.0, 10.0),
             TaskSpan("b", 5.0, 12.0),        # b starts before a ends: race
             TaskSpan("c", 11.0, 15.0)]       # c waited on a with no edge
    out = concurrency_findings(spans, g)
    assert any("race: b" in r for r in out["races"])
    assert any("c waited for a" in w
               for w in out["serialised_without_dependency"])


def test_direction_flip_is_red():
    ok = direction_receipt("2026-09-04", matured_gain=0.18,
                           chasing_false_multiple=5.5,
                           coverage_with_quota=1.0,
                           coverage_without_quota=0.38)
    assert ok.outcome == "GREEN"
    flip = direction_receipt("2026-09-04", matured_gain=-0.02,
                             chasing_false_multiple=5.5,
                             coverage_with_quota=1.0,
                             coverage_without_quota=0.38)
    assert flip.outcome == "RED" and "no longer beats none" in flip.detail


# ---- step 13: double-loop -----------------------------------------------

def test_dod_ambiguous_goal_raises_flag_and_desk_question():
    triggers = owner_ask_triggers(ambiguity_score=0.2, vision_gap_share=0.0,
                                  ruled_gap_share=0.0,
                                  transition_stalled_full_phase=False)
    assert any("ambiguity" in t for t in triggers)
    ask = blocking_work_order_stub("2026-09-04")
    assert ask["fix_class"] == "I" and "ratify" in ask["ask"]


def test_v0_contract_is_provisional_with_blank_done_measures(tmp_path):
    c = provisional_v0("2026-09-04")
    assert c.provisional
    assert all(l.done_measure == "" and not l.ratified for l in c.lines)
    c.persist(root=str(tmp_path))
    c2 = provisional_v0("2026-09-05")
    c2.version = 1
    c2.persist(root=str(tmp_path))
    import json, os
    hist = json.load(open(os.path.join(str(tmp_path), "goal_contract.json")))
    assert len(hist) == 2       # versioned, never overwritten


def test_vision_gaps_flagged_counted_never_absorbed():
    c = provisional_v0("2026-09-04")
    items = [WorkItem("W1", "build checker", "M3"),
             WorkItem("W2", "mystery refactor", None)]
    r = attribution_receipt("2026-09-04", items, c)
    assert r.outcome == "AMBER" and "1 of 2" in r.detail


def test_compounding_check_blocks_regressions():
    ok, _ = compounding_check(1, 0)
    assert ok
    bad, why = compounding_check(2, 1)
    assert not bad and "backward" in why
    none_fwd, why2 = compounding_check(0, 0)
    assert not none_fwd


# ---- step 14: learning health + recurrence ------------------------------

def test_dod_off_boundary_update_is_red_chasing():
    obs = LearnerObservation(LEARNERS[0], "2026-09-04",
                             vindication_trend_up=True,
                             updates_off_boundary=2,
                             planted_live_gap_widening=False,
                             phases_unchanged_with_evidence=0,
                             forgetting_inside_band=True)
    rs = learner_receipts(obs)
    disciplined = [r for r in rs if "disciplined" in r.question_id][0]
    assert disciplined.outcome == "RED" and "chasing" in disciplined.detail
    assert lesson_word(rs) == "failing"


def test_unmeasured_learner_questions_skip_never_pass():
    # 2026-09-09 (v9 step 27, H58): the report cards gained a REVOCABLE
    # column, so a fully-unmeasured learner now carries FOUR honest
    # SKIPs, not three. Pin updated to follow the ruled spec, not
    # silently — the dated note is this comment (addendum-221 precedent).
    obs = LearnerObservation(LEARNERS[1], "2026-09-04", None, 0, None, 0, None)
    rs = learner_receipts(obs)
    assert sum(1 for r in rs if r.outcome == "SKIPPED") == 4
    assert lesson_word(rs) == "fine"  # disciplined+not_frozen graded green


def test_unknown_learner_is_refused():
    with pytest.raises(ValueError):
        learner_receipts(LearnerObservation(
            "mystery learner", "2026-09-04", None, 0, None, 0, None))


def test_dod_recurring_class_escalates_with_named_root():
    esc = escalate({"stale_locator": 3, "one_off": 1})
    assert len(esc) == 1
    assert esc[0].finding_class == "stale_locator"
    assert "commit hook" in esc[0].process_root


def test_unmapped_class_escalates_visibly_not_silently():
    esc = escalate({"novel_class": 5})
    assert esc and "unmapped" in esc[0].process_root


# ---- I58 / CL-110 (2026-10-06; research/R-I58-append-only-monitor.md): the
# append-only monitor tells lost history from a sanctioned correction and a
# line-ending change — two-way.

def _mon(tmp_path, name, text):
    led = tmp_path / name
    led.write_bytes(text.encode("utf-8"))
    mon = AppendOnlyMonitor(root=str(tmp_path / "h"))
    assert mon.check_and_update(str(led)) == "SKIPPED"
    return led, mon


def test_a_line_ending_change_alone_is_not_a_rewrite(tmp_path):
    led, mon = _mon(tmp_path, "L.md", "a line\nanother line\n")
    led.write_bytes(b"a line\r\nanother line\r\n")
    assert mon.check_and_update(str(led)) == "GREEN"


def test_a_struck_correction_keeps_history_and_reads_green_with_its_count(tmp_path):
    led, mon = _mon(tmp_path, "L.md", "## Addendum 1\n\nthe figure is 80 bps\n")
    led.write_text("## Addendum 1\n\nthe figure is ~~80 bps~~ 40 bps *(struck 2026-10-06)*\n", encoding="utf-8")
    assert mon.check_and_update(str(led)) == "GREEN"
    assert "1 sanctioned" in mon.last[str(led)]


def test_a_silent_rewrite_of_a_text_ledger_is_red_and_names_the_line(tmp_path):
    led, mon = _mon(tmp_path, "L.md", "## Addendum 1\n\nthe figure is 80 bps\n")
    led.write_text("## Addendum 1\n\nthe figure is 40 bps\n", encoding="utf-8")
    assert mon.check_and_update(str(led)) == "RED"
    assert "80 bps" in mon.last[str(led)]
    log = (tmp_path / "h" / "append_only_changes.jsonl").read_text(encoding="utf-8")
    assert '"verdict": "RED"' in log and "80 bps" in log


def test_a_machine_store_allows_no_correction_at_all(tmp_path):
    led, mon = _mon(tmp_path, "s.jsonl", '{"a": 1}\n')
    led.write_text('{"a": ~~1~~ 2}\n', encoding="utf-8")
    assert mon.check_and_update(str(led)) == "RED"


def test_a_snapshot_of_the_old_format_is_rebased_once_not_read_as_a_rewrite(tmp_path):
    import json as _json
    led = tmp_path / "L.md"
    led.write_text("x\n", encoding="utf-8")
    h = tmp_path / "h"
    h.mkdir()
    (h / "append_only_snapshots.json").write_text(
        _json.dumps({str(led): {"length": 1, "sha256": "0" * 64}}), encoding="utf-8")
    mon = AppendOnlyMonitor(root=str(h))
    assert mon.check_and_update(str(led)) == "SKIPPED"
    assert mon.check_and_update(str(led)) == "GREEN"
