"""F21 (charter build order addendum 38, 2026-09-22): `L.lessons` joins the
resolution store, and counts LESSONS rather than filings.

Two defects, both measured on the live stores before this was written:

1. `_lessons` read `r.get("resolved")` from the lessons ledger. That ledger by
   design carries no resolution field - F5 put resolutions in their own
   append-only store for exactly that reason - so every emitted row read
   `resolved: false` and every strategy read `unresolved == n`, while 13
   lessons had been resolved with dated evidence.

2. The ledger RE-FILES the same lesson every cycle: 1,023 REAL rows carrying 53
   distinct lesson ids, one of them filed 88 times. `count` and `n` were row
   counts rendered as lesson counts, and `recent` could show one lesson five
   times over.

Each test here fails if the corresponding half is removed, which is the only
reason to write it.
"""

import json
import os

from adaptive_apex.reporting import l_emitter


def _write(root, lessons, resolutions):
    d = os.path.join(root, "data", "forward")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "lessons.jsonl"), "w", encoding="utf-8") as fh:
        for r in lessons:
            fh.write(json.dumps(r) + "\n")
    with open(os.path.join(d, "lesson_resolutions.jsonl"), "w", encoding="utf-8") as fh:
        for r in resolutions:
            fh.write(json.dumps(r) + "\n")


def _lesson(lid, sid, date="2026-09-09", cause="intake_mismatch"):
    return {"lesson_id": lid, "kind": "REAL", "date": date, "cause": cause,
            "strategy_id": sid, "statement": "s"}


def test_resolution_comes_from_the_store_and_never_from_the_lessons_ledger(tmp_path):
    root = str(tmp_path)
    # The ledger says nothing about resolution - and is even allowed to say the
    # WRONG thing: a stray `resolved` on a ledger row must not be believed,
    # because the ledger is not the record of resolution.
    lessons = [_lesson("L1", "S1"), dict(_lesson("L2", "S1"), resolved=True)]
    resolutions = [{"lesson_id": "L1", "strategy_id": "S1", "cause": "intake_mismatch",
                    "filed": "2026-09-09", "resolved_on": "2026-09-11",
                    "rule": "r", "evidence": "registry: S1 verified_on 2026-09-11",
                    "recorded_on": "2026-09-20"}]
    _write(root, lessons, resolutions)
    out = l_emitter._lessons(root)
    rows = {r["id"]: r for r in out["strategies"]["S1"]["recent"]}
    assert rows["L1"]["resolved"] is True
    assert rows["L1"]["resolved_on"] == "2026-09-11"
    assert "verified_on 2026-09-11" in rows["L1"]["evidence"]
    # L2 claims resolution on the ledger and has no row in the store
    assert rows["L2"]["resolved"] is False and rows["L2"]["resolved_on"] is None
    assert out["strategies"]["S1"]["unresolved"] == 1
    assert out["resolved"] == 1


def test_an_absent_resolution_store_resolves_nothing_and_does_not_fail(tmp_path):
    root = str(tmp_path)
    d = os.path.join(root, "data", "forward")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "lessons.jsonl"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(_lesson("L1", "S1")) + "\n")
    out = l_emitter._lessons(root)
    assert out["resolved"] == 0
    assert out["strategies"]["S1"]["unresolved"] == 1
    assert out["strategies"]["S1"]["recent"][0]["resolved"] is False


def test_a_lesson_is_an_id_not_a_filing(tmp_path):
    root = str(tmp_path)
    # one lesson filed four times, plus two others filed once each
    lessons = ([_lesson("L1", "S1")] * 4) + [_lesson("L2", "S1"), _lesson("L3", "S1")]
    _write(root, lessons, [])
    out = l_emitter._lessons(root)
    assert out["count"] == 3, "three lessons, six filings"
    assert out["rows"] == 6
    s1 = out["strategies"]["S1"]
    assert s1["n"] == 3 and s1["rows"] == 6 and s1["unresolved"] == 3
    # and one lesson may not fill the recent list
    assert [r["id"] for r in s1["recent"]] == ["L3", "L2", "L1"]


def test_the_cause_mix_counts_lessons_not_filings(tmp_path):
    root = str(tmp_path)
    lessons = ([_lesson("L1", "S1", cause="intake_mismatch")] * 9) + \
              [_lesson("L2", "S1", cause="data_revision")]
    _write(root, lessons, [])
    out = l_emitter._lessons(root)
    # by filings this would read 9 to 1; by lessons it is one and one
    assert out["causes"] == {"intake_mismatch": 1, "data_revision": 1}


def test_the_note_states_both_corrections_so_a_reader_of_the_key_alone_knows(tmp_path):
    root = str(tmp_path)
    _write(root, [_lesson("L1", "S1")], [])
    note = l_emitter._lessons(root)["note"]
    assert "lesson_resolutions" in note
    assert "DISTINCT" in note and "rows" in note
