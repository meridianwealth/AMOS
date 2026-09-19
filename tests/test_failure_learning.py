"""C9 (charter build order, 2026-09-19; B-060 item 2): what each loop did
with its failures, from the loops' own records - learned only where the
effect is measured; a recorded failure with no closure is recorded_only;
an absent store is listed, never drawn as a line."""

import json
import os

from adaptive_apex.reporting import failure_learning as fl
from adaptive_apex.reporting import l_emitter as e


def _w(root, rel, rows):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        if rel.endswith(".jsonl"):
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        else:
            json.dump(rows, fh)


def _plan(finds_focus=16, finds_shadow=0):
    return {"kind": "plan", "run_on": "2026-09-19", "phase": "2026-Q3",
            "tier_split": {"KK": .5}, "focus": ["equity@1d"],
            "shadow": {"slice": 0.1, "arms": ["crypto@15m"]},
            "arms": {"equity@1d": {"looks": 8912, "finds": finds_focus, "index": 0.03},
                     "crypto@15m": {"looks": 31732, "finds": finds_shadow, "index": 0.0096}}}


def test_allocator_learned_only_when_a_find_scores_the_redirection():
    ln = fl.allocator_line([_plan()])
    assert ln["status"] == "learned" and "crypto@15m" in ln["failed"]
    assert "none of them sit in focus" in ln["response"]
    assert fl.allocator_line([_plan(0, 0)])["status"] == "waiting"


def test_lessons_with_nothing_resolved_are_recorded_only_never_learned():
    rows = [{"kind": "REAL", "cause": "intake_mismatch", "date": "2026-09-18", "resolved": False}] * 3
    ln = fl.lessons_line(rows)
    assert ln["status"] == "recorded_only" and "nothing closes" in ln["effect"]
    rows[0] = dict(rows[0], resolved=True, resolution="re-ingested")
    assert fl.lessons_line(rows)["status"] == "learned"


def test_shadow_line_names_the_promotion_and_measures_the_win_share():
    fab = [{"event": "SHADOW_CHALLENGE", "occurred_at": "2026-09-0%d" % d} for d in range(1, 6)]
    fab.append({"event": "SHADOW_PROMOTION", "occurred_at": "2026-09-09",
                "patch_id": "P1", "displaced_patch_id": "P0"})
    ln = fl.shadow_line(fab)
    assert ln["status"] == "learned" and "P1 over P0" in ln["response"] and "80%" in ln["effect"]
    assert fl.shadow_line([{"event": "LOOK"}])["status"] == "waiting"


def test_health_line_is_recorded_only_while_no_order_closes():
    f = [{"gap_class": "G7", "run_on": "2026-09-19"}] * 4
    o = [{"status": "OPEN"}] * 3
    ln = fl.health_line(f, o)
    assert ln["status"] == "recorded_only" and "OPEN 3" in ln["response"]
    assert fl.health_line(f, o + [{"status": "VERIFIED_CLOSED"}])["status"] == "learned"


def test_absent_stores_are_listed_never_drawn(tmp_path):
    obj = fl.project(str(tmp_path))
    assert obj["lines"] == [] and len(obj["absent"]) == 8 and "absent" in obj["note"]
    _w(tmp_path, "data/loop_state/bg_hunt_allocation.jsonl", [_plan()])
    obj = fl.lines(str(tmp_path))
    assert {ln["key"] for ln in obj["lines"]} == {"allocator", "tier_budget"}
    assert "lessons" in obj["absent"]
    assert sum(obj["counts"].values()) == len(obj["lines"])
    tb = [ln for ln in obj["lines"] if ln["key"] == "tier_budget"][0]
    assert tb["status"] == "waiting" and "2026-10-01" in tb["effect"]


def test_emitter_declares_the_key_and_the_live_estate_folds():
    assert "failureLearning" in e.SLICE
    assert "data/forward/lessons.jsonl" in e.SECTION_SOURCES["failureLearning"]
    obj = fl.project(".")
    for ln in obj["lines"]:
        assert ln["status"] in fl.STATUSES and ln["src"] and ln["failed"] and ln["response"]
    assert json.dumps(obj)
