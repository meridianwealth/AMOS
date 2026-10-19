"""I38a/I38b HC-PROTOCOL-REF / HC-PROTOCOL-LENS — the external protocol
reference is well-formed and sourced, and the lens grades an item PRESENT
only on reach AND exercise; a name is never evidence. Two-way per R-24 (a):
every planted ABSENT/FAILING reads AMBER and its healthy twin GREEN on the
same path, with the shadow cap and the ruled-absent state pinned.
"""

from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import benchmark as bm  # noqa: E402
from adaptive_apex.health import protocol_lens as pl  # noqa: E402
from adaptive_apex.health import reach  # noqa: E402

RUN_ON = "2026-10-04"


# --------------------------------------------------------------------------
# a mini estate: three modules, a census, a ledger, a reference
# --------------------------------------------------------------------------

def _mini(tmp_path: Path, items: str, ledger_rows=()) -> Path:
    root = tmp_path
    for rel in ("adaptive_apex/research/reached_mod.py",
                "adaptive_apex/research/dead_mod.py",
                "adaptive_apex/research/other_reached.py"):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("X = 1\n", encoding="utf-8")
    (root / "data" / "health").mkdir(parents=True)
    # the census as the census writes it since F30 (CL-129): the POSITIVE
    # record and the tree digest it was taken on, so the lens verifies it
    # rather than reading "reached" off absence from the unreached list
    (root / "data" / "health" / "reach.json").write_text(json.dumps(
        {"run_on": RUN_ON, "unreached": ["adaptive_apex/research/dead_mod.py"],
         "uncalled": [], "modules": 3, "reached": 2, "defs": 0,
         "reached_files": ["adaptive_apex/research/other_reached.py",
                           "adaptive_apex/research/reached_mod.py"],
         "tree_digest": reach.tree_digest(str(root))}), encoding="utf-8")
    rows = list(ledger_rows) or [
        {"run_on": RUN_ON, "question_id": "EX.green", "outcome": "GREEN", "detail": "fine"},
        {"run_on": RUN_ON, "question_id": "EX.red", "outcome": "AMBER", "detail": "a planted truth passed"},
        {"run_on": "2026-09-01", "question_id": "EX.old", "outcome": "GREEN", "detail": "long ago"},
        {"run_on": RUN_ON, "question_id": "EX.skipped", "outcome": "SKIPPED", "detail": "did not run"},
    ]
    (root / "data" / "health" / "harness_ledger.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (root / "config").mkdir()
    (root / "config" / "protocol_reference.yaml").write_text(
        "version: 1\nrecorded_on: 2026-10-04\nsources: {T: {grade: A, citation: test}}\n"
        "items:\n" + items + "\nlimits:\n  - none\n", encoding="utf-8")
    return root


def _item(iid, modules, exercise="null", extra=""):
    mods = "[]" if not modules else "\n" + "".join(f"      - {m}\n" for m in modules)
    return (f"  - id: {iid}\n    category: T\n    item: \"{iid} item\"\n    source: T\n"
            f"    what_present_means: x\n    modules: {mods}\n    exercise: {exercise}\n"
            f"    faults: []\n{extra}")


def _states(root):
    why, grades, _ = pl.grade_all(str(root), RUN_ON)
    assert why is None, why
    return {g.item_id: g for g in grades}


def test_present_needs_reach_and_a_passed_exercise_never_a_name(tmp_path):
    root = _mini(tmp_path,
                 _item("A", ["adaptive_apex/research/reached_mod.py"],
                       "{receipt: EX.green, passed_when: [GREEN]}")
                 + _item("B", ["adaptive_apex/research/dead_mod.py"])            # on disk, unreached
                 + _item("C", ["adaptive_apex/research/no_such.py"])             # not on disk
                 + _item("D", [])                                                 # nothing named
                 + _item("E", ["adaptive_apex/research/reached_mod.py"],
                         "{receipt: EX.red, passed_when: [GREEN]}")
                 + _item("F", ["adaptive_apex/research/reached_mod.py"])
                 + _item("G", ["adaptive_apex/research/reached_mod.py"],
                         "{receipt: EX.old, passed_when: [GREEN]}")
                 + _item("H", ["adaptive_apex/research/reached_mod.py"],
                         "{receipt: EX.skipped, passed_when: [GREEN]}"))
    s = _states(root)
    assert s["A"].state == "PRESENT"
    # the teaching case: a module that EXISTS and is reached by nothing
    assert s["B"].state == "ABSENT" and "unreached" in s["B"].reason
    assert s["C"].state == "ABSENT" and "missing" in s["C"].reason
    assert s["D"].state == "ABSENT"
    assert s["E"].state == "FAILING"
    assert s["F"].state == "UNEXERCISED"
    assert s["G"].state == "UNEXERCISED" and "window" in s["G"].exercise
    assert s["H"].state == "UNEXERCISED" and "did not run" in s["H"].exercise


def test_ruled_absent_and_not_gradeable_never_alarm_and_say_why(tmp_path):
    root = _mini(tmp_path,
                 _item("R", [], extra="    ruled_absent: {addendum: 534, ruling: shut, "
                                      "ruled_on: 2026-10-03, reopens_when: forward evidence}\n")
                 + _item("N", [], extra="    not_gradeable: {reason: a process}\n"))
    s = _states(root)
    assert s["R"].state == "RULED-ABSENT" and "534" in s["R"].reason
    assert s["N"].state == "NOT-GRADEABLE"
    rs = {r.question_id: r for r in pl.protocol_receipts(RUN_ON, str(root), write_report=False)}
    assert rs["HC.protocol.R"].outcome == "SKIPPED"
    assert rs["HC.protocol.N"].outcome == "SKIPPED"
    assert rs["HC.protocol.summary"].outcome == "GREEN"


def test_receipts_two_way_and_the_shadow_cap(tmp_path):
    root = _mini(tmp_path,
                 _item("P", ["adaptive_apex/research/reached_mod.py"],
                       "{receipt: EX.green, passed_when: [GREEN]}")
                 + _item("Q", ["adaptive_apex/research/dead_mod.py"])
                 + _item("S", ["adaptive_apex/research/reached_mod.py"],
                         "{receipt: EX.red, passed_when: [GREEN]}"))
    live = {r.question_id: r for r in pl.protocol_receipts(RUN_ON, str(root), write_report=False)}
    assert live["HC.protocol.P"].outcome == "GREEN"
    assert live["HC.protocol.Q"].outcome == "AMBER" and "ABSENT" in live["HC.protocol.Q"].detail
    # FAILING is stated, never raised twice: the exercise's own receipt is the alarm
    assert live["HC.protocol.S"].outcome == "SKIPPED" and "FAILING" in live["HC.protocol.S"].detail
    assert "not raised twice" in live["HC.protocol.S"].detail
    assert live["HC.protocol.summary"].outcome == "AMBER"
    assert "DESIGN-GAP LIST (ABSENT): Q" in live["HC.protocol.summary"].detail
    assert "FAILING: S" in live["HC.protocol.summary"].detail
    shadow = {r.question_id: r for r in pl.protocol_receipts(RUN_ON, str(root), shadow=True,
                                                             write_report=False)}
    assert shadow["HC.protocol.P"].outcome == "GREEN"
    assert shadow["HC.protocol.Q"].outcome == "SKIPPED"
    assert shadow["HC.protocol.Q"].detail.startswith(bm.SHADOW_MARK.upper()[:6])
    assert "would read AMBER" in shadow["HC.protocol.Q"].detail


def test_unmeasured_when_the_census_is_absent_or_stale(tmp_path):
    root = _mini(tmp_path, _item("P", ["adaptive_apex/research/reached_mod.py"]))
    census = root / "data" / "health" / "reach.json"
    census.write_text(json.dumps({"run_on": "2026-09-20", "unreached": []}), encoding="utf-8")
    rs = pl.protocol_receipts(RUN_ON, str(root), write_report=False)
    assert len(rs) == 1 and rs[0].outcome == "SKIPPED" and "stale" in rs[0].detail
    census.unlink()
    rs = pl.protocol_receipts(RUN_ON, str(root), write_report=False)
    assert len(rs) == 1 and rs[0].outcome == "SKIPPED" and "absent" in rs[0].detail


def test_tonights_own_receipt_is_not_read_as_exercise(tmp_path):
    rows = [{"run_on": "2026-10-05", "question_id": "EX.green", "outcome": "GREEN", "detail": "tomorrow"}]
    root = _mini(tmp_path, _item("P", ["adaptive_apex/research/reached_mod.py"],
                                 "{receipt: EX.green, passed_when: [GREEN]}"), rows)
    assert _states(root)["P"].state == "UNEXERCISED"


# --------------------------------------------------------------------------
# the benchmark class K17: fault and twin on the same path
# --------------------------------------------------------------------------

def test_k17_planter_two_way_on_the_same_path(tmp_path):
    for seed in (1, 2, 3, 5, 8):
        for benign in (False, True):
            root = _mini(tmp_path / f"{seed}{int(benign)}",
                         _item("Z", ["adaptive_apex/research/other_reached.py"]))
            plant = bm.plant_k17(root, random.Random(f"K17:{seed}"), RUN_ON, 0.0, benign)
            ref = yaml.safe_load((root / "config" / "protocol_reference.yaml").read_text(encoding="utf-8"))
            assert [i["id"] for i in ref["items"]][0] == "Z" and len(ref["items"]) == 2
            assert ref["limits"] == ["none"]            # the item went INTO the list
            s = _states(root)
            new = [g for g in s.values() if g.item_id.lower() == plant.tokens[0][0]]
            assert len(new) == 1
            if benign:
                assert new[0].state == "PRESENT", (seed, plant.target, new[0].reason)
            else:
                assert new[0].state == "ABSENT", (seed, plant.target, new[0].reason)
            assert plant.files == (bm._K17_REFERENCE,)
            assert not any(tok in plant.target for tok in bm.LOGGED["K17"])


def test_k17_is_a_class_twinned_and_the_nine_reference_rows_moved_to_it():
    assert "K17" in bm.CLASSES and "K17" in bm.PLANTERS and "K17" in bm.TWINNED
    moved = sorted(k for k, v in bm.FAULT_CLASS.items() if v == "K17")
    # CL-97 (no outlier policy) joined 2026-10-05 when it was logged: it IS
    # reference items P3.4/P3.5, and the reference's mapping now says so
    # CL-191 joined 2026-10-19 (F74 / CL-318, R-F74-2, RULED in addendum 808):
    # it is CL-29's own residue on P3.1 — the timing-permutation leak reading
    # never run on real pairs — and the reference's P3.1 mapping now names it.
    # CL-305 LEFT the same day, reclassed K09: a ruled internal build, not an
    # item of the external reference.
    # ~~["CL-14", "CL-29", "CL-34", "CL-41", "CL-44", "CL-57", "CL-58", "CL-59", "CL-89", "CL-97"]~~
    assert moved == ["CL-14", "CL-191", "CL-29", "CL-34", "CL-41", "CL-44", "CL-57", "CL-58",
                     "CL-59", "CL-89", "CL-97"]
    ref = yaml.safe_load((REPO / "config" / "protocol_reference.yaml").read_text(encoding="utf-8"))
    claimed = {f for it in ref["items"] for f in (it.get("faults") or ())}
    # a row moved to K17 is one the reference's own mapping names
    assert set(moved) <= claimed


# --------------------------------------------------------------------------
# the reference itself
# --------------------------------------------------------------------------

def test_reference_is_well_formed_sourced_and_its_modules_exist():
    ref = yaml.safe_load((REPO / "config" / "protocol_reference.yaml").read_text(encoding="utf-8"))
    assert ref["version"] == 1
    sources = ref["sources"]
    assert all(s["grade"] in ("A", "B", "D") for s in sources.values())
    ids = [it["id"] for it in ref["items"]]
    assert len(ids) == len(set(ids))
    for it in ref["items"]:
        assert it["source"] in sources, it["id"]
        assert it["what_present_means"]
        for m in it["modules"]:
            assert (REPO / m).exists(), f"{it['id']} names {m}, which is not on disk"
        ex = it.get("exercise")
        if ex is not None:
            assert ex["receipt"] and ex["passed_when"]
        if it.get("ruled_absent"):
            assert it["ruled_absent"]["addendum"] and it["ruled_absent"]["reopens_when"]
    # the seven AHM categories are all represented, each by its own heading
    cats = {it["category"] for it in ref["items"] if it["source"] == "AHM2019"}
    assert len([c for c in cats if re.match(r"\d ", c)]) == 7


def test_ruled_absent_addenda_exist_in_the_ledger():
    ref = yaml.safe_load((REPO / "config" / "protocol_reference.yaml").read_text(encoding="utf-8"))
    ledger = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
    for it in ref["items"]:
        ra = it.get("ruled_absent")
        if ra:
            assert f"## Addendum {ra['addendum']} " in ledger, (it["id"], ra["addendum"])


def test_on_the_live_tree_the_teaching_example_is_not_present_by_name():
    """P4.1 (PIT replay) names a module that exists; while the census says
    it is reached by nothing, the lens may not read PRESENT. The day a
    replay path is built and reached, this pin is retired deliberately."""
    reach = pl.load_reach(str(REPO))
    if reach is None:
        return  # no census on this checkout: nothing to pin against
    why, grades, _ = pl.grade_all(str(REPO), str(reach.get("run_on")))
    if why:
        return
    p41 = {g.item_id: g for g in grades}["P4.1"]
    if "adaptive_apex/data_vendors/pit_reconstructor.py" in set(reach["unreached"]):
        assert p41.state == "ABSENT", p41.reason


def test_the_lens_is_claimed_by_the_detector_gate_and_can_shadow():
    from adaptive_apex.health.detector_changes import CHANGES, unclaimed_questions
    reg = [r for r in CHANGES if "HC.protocol" in r.questions]
    assert len(reg) == 1 and reg[0].can_shadow and "K17" in reg[0].classes
    assert unclaimed_questions(str(REPO)) == []
