"""C5 / C6 (charter build order, 2026-09-19): the crews' probes fold the
nightly receipts per crew per lens with the health estate's own rule (a RED
anywhere turns the lens down; skips alone are not graded; only the newest
run day folds; the crews partition all 50 components), and the crew posts
carry each crew's newest ledger row with its OWN stamp, verbatim — never a
relative age. Research: charter research/R-C5C6-crew.md.
"""
from __future__ import annotations

import json
import os

from adaptive_apex.health.ledger import CheckReceipt
from adaptive_apex.health.question_bank import COMPONENTS
from adaptive_apex.reporting import crew_projection as cp
from adaptive_apex.reporting import l_emitter as e


def _r(no, checker, outcome, day="2026-09-19", detail="d", qid="Q"):
    return CheckReceipt(run_on=day, checker=checker, component_no=no,
                        component_label=COMPONENTS[no][0], question_id=qid,
                        outcome=outcome, seed=None, inputs_note="n",
                        detail=detail)


def test_the_crews_partition_all_fifty_components():
    comps = cp.crew_components()
    assert sorted(sum(comps.values(), [])) == sorted(COMPONENTS)
    assert {k: len(v) for k, v in comps.items()} == {"LO": 16, "MA": 16, "PR": 15, "HE": 3}
    assert 50 in comps["HE"] and 1 in comps["LO"]


def test_a_red_anywhere_in_a_crew_turns_that_lens_down_and_names_the_component():
    rs = [_r(no, "CORRECT", "GREEN") for no in cp.crew_components()["PR"]]
    rs.append(_r(34, "CORRECT", "RED", detail="6/65 parity rows not PARITY_OK"))
    p = cp.fold_probes(rs)
    row = [x for x in p["crews"]["PR"] if x[0] == "correct"][0]
    assert row[1] == "dn"
    assert "T0 parity runner" in row[2] and "RED: 6/65 parity rows" in row[2]
    assert p["day"] == "2026-09-19"
    # the other crews had no receipt: not graded, never fine
    assert p["crews"]["LO"] == [["all lenses", "ng", "no receipt for any of this crew's 16 components on 2026-09-19 — not graded"]]


def test_skips_alone_are_not_graded_and_amber_is_watch():
    rs = [_r(48, "ALIVE", "SKIPPED"), _r(49, "ALIVE", "SKIPPED"),
          _r(50, "PRODUCTIVE", "AMBER", detail="914 outside 3-sigma"),
          _r(48, "PRODUCTIVE", "GREEN")]
    he = {x[0]: x for x in cp.fold_probes(rs)["crews"]["HE"]}
    assert he["alive"][1] == "ng" and "every receipt SKIPPED" in he["alive"][2]
    assert he["productive"][1] == "wa" and "Harness itself" in he["productive"][2]
    assert "1 skipped" not in he["productive"][2]


def test_only_the_newest_run_day_folds():
    rs = [_r(1, "CORRECT", "RED", day="2026-09-10"),
          _r(1, "CORRECT", "GREEN", day="2026-09-19"),
          _r(2, "CORRECT", "GREEN", day="2026-09-19")]
    p = cp.fold_probes(rs)
    assert p["day"] == "2026-09-19"
    assert [x for x in p["crews"]["LO"] if x[0] == "correct"][0][1] == "ok"
    rs2 = [_r(1, "CORRECT", "GREEN", day="2026-09-10"), _r(2, "CORRECT", "RED", day="2026-09-19")]
    assert [x for x in cp.fold_probes(rs2)["crews"]["LO"] if x[0] == "correct"][0][1] == "dn"


def test_an_absent_harness_ledger_is_none_and_an_empty_one_too(tmp_path):
    assert cp.probes(str(tmp_path)) is None
    d = tmp_path / "data" / "health"
    d.mkdir(parents=True)
    (d / "harness_ledger.jsonl").write_text("", encoding="utf-8")
    assert cp.probes(str(tmp_path)) is None


def test_posts_carry_each_crews_newest_row_with_its_own_stamp_verbatim(tmp_path):
    root = tmp_path
    (root / "data/prospecting").mkdir(parents=True)
    (root / "data/loop_state").mkdir(parents=True)
    (root / "data/tester").mkdir(parents=True)
    (root / "data/health").mkdir(parents=True)
    w = lambda rel, rows: (root / rel).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    w("data/prospecting/fabric_ledger.jsonl", [
        {"event": "LOOK", "occurred_at": "2026-09-01 08:00", "entry_id": "old", "stage": "x", "findings": "old"},
        {"event": "LOOK", "occurred_at": "2026-09-18 11:00", "entry_id": "e2", "stage": "hand_off", "findings": "LDO-USD.CC 4h: spawned"}])
    w("data/loop_state/bg_passes.jsonl", [{"run_on": "2026-09-17", "strategy_id": "S-1", "family": "f", "instrument": "A", "interval": "1d", "g1_state": "PASSED", "g1_doors": {}, "final_pass": True, "batch_id": "B1"}])
    w("data/loop_state/bg_failures.jsonl", [{"run_on": "2026-09-18 19:50", "strategy_id": "S-2", "family": "rsi", "instrument": "SPRE.US", "interval": "15m", "g1_state": "FAILED", "g1_doors": {"sample_sufficiency": "FAILED", "drawdown_envelope": "CANNOT_EVALUATE"}, "final_pass": False, "batch_id": "B2"}])
    w("data/tester/loop_progress.jsonl", [{"cycle_on": "2026-09-19", "intake": {"admitted": ["a"], "halted": [], "duplicates_surfaced": []}, "t0_rc": 0, "t1_rc": 0, "t2_rc": 1}])
    (root / "data/health/full_assurance_report.json").write_text(json.dumps({"run_on": "2026-09-19", "checker_words": {"CORRECT": "failing", "ALIVE": "fine"}}), encoding="utf-8")
    w("data/health/harness_ledger.jsonl", [{"run_on": "2026-09-19", "checker": "CORRECT", "component_no": 34, "component_label": "T0 parity runner", "question_id": "Q", "outcome": "RED", "seed": None, "inputs_note": "n", "detail": "6/65 parity rows not PARITY_OK", "finding_id": None}])
    ps = cp.posts(str(root))
    by = {p["w"]: p for p in ps["posts"]}
    assert ps["absent"] == []
    assert by["LO"]["t"] == "2026-09-18 11:00" and "LDO-USD.CC 4h: spawned" in by["LO"]["tx"] and "entry e2" in by["LO"]["why"]
    assert by["MA"]["t"] == "2026-09-18 19:50" and "S-2 (rsi on SPRE.US 15m): G1 FAILED; doors failed: sample_sufficiency; cannot evaluate: drawdown_envelope; final pass no" == by["MA"]["tx"]
    assert by["PR"]["t"] == "2026-09-19" and "admitted 1" in by["PR"]["tx"] and "T2 rc 1" in by["PR"]["tx"]
    assert by["HE"]["t"] == "2026-09-19" and "correct failing" in by["HE"]["tx"] and "newest RED: T0 parity runner / CORRECT" in by["HE"]["tx"]
    for p in ps["posts"]:
        assert p["t"] not in ("2h", "5h", "yesterday", "now") and p["src"]


def test_a_crew_whose_ledger_is_absent_is_listed_never_filled_in(tmp_path):
    ps = cp.posts(str(tmp_path))
    assert ps["posts"] == [] and ps["absent"] == ["LO", "MA", "PR", "HE"]


def test_the_emitter_declares_the_keys_and_their_sources():
    assert "probes" in e.SLICE and "posts" in e.SLICE
    assert e.SECTION_SOURCES["probes"] == ["data/health/harness_ledger.jsonl"]
    assert "data/prospecting/fabric_ledger.jsonl" in e.SECTION_SOURCES["posts"]
    assert "data/health/full_assurance_report.json" in e.SECTION_SOURCES["posts"]


def test_the_report_cards_carry_each_components_own_word_and_failing_lens():
    """C2: one card per spec component of the crew — the estate's word on
    the graded day, the failing lens, the receipt count; no receipt reads
    not graded, never fine."""
    rs = [_r(34, "CORRECT", "RED", detail="6/65"), _r(34, "ALIVE", "GREEN"),
          _r(35, "ALIVE", "GREEN"), _r(36, "ALIVE", "SKIPPED")]
    p = cp.fold_probes(rs)
    cards = {c[0]: c for c in p["components"]["PR"]}
    assert len(cards) == 15 and cards[34][1] == "T0 parity runner"
    assert cards[34][2] == "failing" and cards[34][3] == "CORRECT" and cards[34][4] == 2
    assert cards[35][2] == "fine" and cards[35][3] is None
    assert cards[36][2] == "not graded" and cards[36][4] == 0
    assert cards[37][2] == "not graded"
    assert set(p["components"]) == {"LO", "MA", "PR", "HE"}
