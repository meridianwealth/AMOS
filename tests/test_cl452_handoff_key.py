r"""CL-452 (F91) — a hand-off report is recorded only under a key the close can find.

The fault: `assignments.record_handoff` appended a five-section report under ANY
cluster string. Check H of the hand-off close matches the key exactly, so the
reports the assistant recorded on 2026-10-28 under `F75` and `F02` (and one
earlier under an assignment's `KEY#2`) were never found, and F75's close read
H FAIL with its report on file. Research: `research/R-CL452-handoff-key.md`.
Gate: `scripts/mc_cl452_handoff_key.py`.

Every test runs on a temporary ledger with an injected board.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import handoff_check as HC

BOARD = ("F75-WEEKLY-JOB-RERUNS-ON-RESTART", "F02-GATES-THAT-CANNOT-FAIL",
         "F91-SESSION-ACCOUNTABILITY", "F95-PAPER-FX-NOTIONAL-FREE")
NONE = {s: "none" for s in AS.SECTIONS}


def _report(root, key, board=BOARD):
    return AS.record_handoff(key, "s1", on="2026-10-29", by="a", sections=NONE,
                             root=root, board=board)


def test_a_short_key_is_refused_with_its_full_key_and_nothing_is_written(tmp_path):
    with pytest.raises(AS.AssignmentRefused) as e:
        _report(tmp_path, "F75")
    assert "F75-WEEKLY-JOB-RERUNS-ON-RESTART" in str(e.value) and "CL-452" in str(e.value)
    assert AS.handoffs(tmp_path) == []


def test_an_assignment_number_is_refused_with_the_cluster_key(tmp_path):
    """Its own cluster, even when another board key EXTENDS it: the prefix
    rule alone would name the longer key, which is the wrong cluster."""
    board = BOARD + ("F95-PAPER-FX-NOTIONAL-FREE-SECOND",)
    with pytest.raises(AS.AssignmentRefused) as e:
        _report(tmp_path, "F95-PAPER-FX-NOTIONAL-FREE#2", board=board)
    assert "the full key is F95-PAPER-FX-NOTIONAL-FREE " in str(e.value)


def test_a_mistyped_key_names_the_closest_spelling(tmp_path):
    with pytest.raises(AS.AssignmentRefused) as e:
        _report(tmp_path, "F75-WEEKLY-JOB-RERUN-ON-RESTART")
    assert "F75-WEEKLY-JOB-RERUNS-ON-RESTART" in str(e.value)


def test_a_key_near_nothing_says_to_use_the_full_key(tmp_path):
    with pytest.raises(AS.AssignmentRefused) as e:
        _report(tmp_path, "ZZZ-NOTHING-LIKE-IT")
    assert "record it under the cluster's full key" in str(e.value)


def test_the_twins_a_board_key_and_a_ledger_key_are_recorded(tmp_path):
    """A full board key is recorded; so is a key the ledger holds that the
    board does not (a planted cluster, or a key since withdrawn)."""
    _report(tmp_path, "F75-WEEKLY-JOB-RERUNS-ON-RESTART")
    AS.hand("F99-PLANTED", "s1", by="a", on="2026-10-28", rows=["CL-901"], root=tmp_path)
    _report(tmp_path, "F99-PLANTED")
    assert [r["cluster"] for r in AS.handoffs(tmp_path)] == [
        "F75-WEEKLY-JOB-RERUNS-ON-RESTART", "F99-PLANTED"]


def test_the_close_finds_a_report_recorded_under_an_accepted_key(tmp_path):
    _report(tmp_path, "F75-WEEKLY-JOB-RERUNS-ON-RESTART")
    ok, why, _ = HC.check_handoff(AS.handoffs(tmp_path), "F75-WEEKLY-JOB-RERUNS-ON-RESTART",
                                  "s1", "2026-10-28")
    assert ok, why


def test_the_section_check_still_comes_first(tmp_path):
    with pytest.raises(AS.AssignmentRefused) as e:
        AS.record_handoff("F75", "s1", on="2026-10-29", by="a", sections={"landed": "x"},
                          root=tmp_path, board=BOARD)
    assert "lacks section" in str(e.value)


def test_reports_written_before_the_refusal_are_listed_with_their_full_keys(tmp_path):
    """The record is append-only, so the old orphans stay; they are NAMED,
    each with the key to re-record it under. A recorded report under a known
    key is not listed."""
    p = AS.handoffs_path(tmp_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    rows = [{"cluster": k, "session": "s1", "on": "2026-10-28", "by": "a",
             "sections": NONE, "tests": []}
            for k in ("F75", "F02", "F95-PAPER-FX-NOTIONAL-FREE#2", "F91-SESSION-ACCOUNTABILITY")]
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    got = {o["cluster"]: o["nearest"] for o in AS.orphan_handoffs(tmp_path, board=BOARD)}
    assert got == {"F75": ["F75-WEEKLY-JOB-RERUNS-ON-RESTART"],
                   "F02": ["F02-GATES-THAT-CANNOT-FAIL"],
                   "F95-PAPER-FX-NOTIONAL-FREE#2": ["F95-PAPER-FX-NOTIONAL-FREE"]}


def test_two_keys_sharing_a_prefix_are_both_named(tmp_path):
    board = BOARD + ("F75-ANOTHER",)
    with pytest.raises(AS.AssignmentRefused) as e:
        _report(tmp_path, "F75", board=board)
    assert "F75-ANOTHER" in str(e.value) and "F75-WEEKLY-JOB-RERUNS-ON-RESTART" in str(e.value)
    assert "did you mean one of" in str(e.value)


def test_by_default_the_live_board_is_read():
    """The default reads `tools/fold_clusters.py` through the close's own
    reader, so the writer and the close agree on what a key is."""
    keys = AS._board_keys()
    assert "F91-SESSION-ACCOUNTABILITY" in keys
    assert keys == set(HC.cluster_table())
