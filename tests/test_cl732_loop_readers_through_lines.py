"""F98 / CL-732: two row readers the standing loops reach read through
`jsonl_rows.lines` (CL-544 / CL-672).

A hard stop can leave a store's tail as a torn fragment followed by a NUL run,
and the restarted writer appends its next row straight onto the run, so one
physical line holds `fragment NUL... row`. Before this build:

  * `dispatcher.read_rows` raised DispatchRefused on that line: the dispatcher
    stops on crash residue instead of reading the row the restart wrote;
  * `focus_allocator.pending_promotion` skipped the whole line in a bare
    `try`, losing the SHADOW_PROMOTION (or the FOCUS_DECISION) glued onto it.

Each PLANT is RED on the code before the build and GREEN after; each TWIN is
GREEN at both, and pins the policy each reader keeps for a line with no NUL.
"""
from __future__ import annotations

import json

import pytest

from adaptive_apex.governance import dispatcher as D
from adaptive_apex.prospecting import focus_allocator as FA

NUL_RUN = b"\x00" * 64


def _row(o) -> bytes:
    return (json.dumps(o) + "\n").encode()


# ------------------------------------------------------------- dispatcher
def _approved(bid):
    return {"event": "approved", "batch_id": bid, "on": "2026-11-16",
            "clusters": ["F1"], "quote": "yes", "by": "Hussain"}


def test_plant_dispatcher_reads_the_row_appended_onto_a_nul_run(tmp_path):
    p = tmp_path / "batches.jsonl"
    p.write_bytes(_row(_approved("B-1")) + b'{"event": "appr' + NUL_RUN + _row(_approved("B-2")))
    rows = D.read_rows(p)
    assert [r["batch_id"] for r in rows] == ["B-1", "B-2"]


def test_twin_dispatcher_still_refuses_garbage_with_no_nul(tmp_path):
    p = tmp_path / "batches.jsonl"
    p.write_bytes(_row(_approved("B-1")) + b"{torn\n")
    with pytest.raises(D.DispatchRefused, match="row 2 is not JSON"):
        D.read_rows(p)


def test_twin_dispatcher_undamaged_store_is_unchanged(tmp_path):
    p = tmp_path / "batches.jsonl"
    p.write_bytes(_row(_approved("B-1")) + _row(_approved("B-2")))
    assert [r["batch_id"] for r in D.read_rows(p)] == ["B-1", "B-2"]


# ------------------------------------------------------- focus_allocator
def _focus(tick):
    return {"event": "FOCUS_DECISION", "entry_id": f"{tick}-focus-0"}


def _promo(tick, patch="P2", displaced="P1"):
    return {"event": "SHADOW_PROMOTION", "entry_id": f"{tick}-promote-0",
            "patch_id": patch, "displaced_patch_id": displaced}


def test_plant_promotion_glued_onto_a_nul_run_is_read(tmp_path):
    """Line 154's site: the SHADOW_PROMOTION written after a hard stop."""
    p = tmp_path / "fabric.jsonl"
    p.write_bytes(_row(_focus("T1")) + b'{"event": "SHADOW_PRO' + NUL_RUN + _row(_promo("T1")))
    got = FA.pending_promotion(p)
    assert got is not None and (got.from_tick, got.promoted, got.displaced) == ("T1", "P2", "P1")


def test_plant_new_tick_glued_onto_a_nul_run_resets_the_promotion(tmp_path):
    """Line 144's site: a new tick's FOCUS_DECISION written after a hard stop
    supersedes the old tick's promotion; skipping the line kept the stale one."""
    p = tmp_path / "fabric.jsonl"
    p.write_bytes(_row(_focus("T1")) + _row(_promo("T1"))
                  + b'{"event": "FOCUS_DEC' + NUL_RUN + _row(_focus("T2")))
    assert FA.pending_promotion(p) is None


def test_twin_promotion_undamaged_ledger_is_unchanged(tmp_path):
    p = tmp_path / "fabric.jsonl"
    p.write_bytes(_row(_focus("T1")) + _row(_promo("T1")))
    got = FA.pending_promotion(p)
    assert got is not None and got.from_tick == "T1"
    p.write_bytes(_row(_focus("T1")) + _row(_promo("T1")) + _row(_focus("T2")))
    assert FA.pending_promotion(p) is None


def test_twin_promotion_garbage_with_no_nul_is_still_skipped(tmp_path):
    p = tmp_path / "fabric.jsonl"
    p.write_bytes(_row(_focus("T1")) + b'{"event": "SHADOW_PROMOTION", torn\n' + _row(_promo("T1")))
    got = FA.pending_promotion(p)
    assert got is not None and got.promoted == "P2"


# ------------------------------------------------------------ nightly_task
# Found after the sync to 266a429c: `nightly_task._rows` entered the loops'
# reach through `alerts/rules.py` `nightly_task_failing` (a993a441, CL-726).
# A run row dropped with a NUL fragment hides a FAILED night, or fakes a
# MISSING one, on the P1 page that reads it.
def test_plant_nightly_run_row_glued_onto_a_nul_run_is_read(tmp_path):
    from adaptive_apex.health import nightly_task as NT
    p = tmp_path / "task_results.jsonl"
    p.write_bytes(_row({"day": "2026-11-15", "result": 0}) + b'{"day": "2026-11-1'
                  + NUL_RUN + _row({"day": "2026-11-16", "result": 1}))
    assert [r["day"] for r in NT._rows(str(p))] == ["2026-11-15", "2026-11-16"]
    assert NT.last_completed(str(p))["result"] == 1


def test_twin_nightly_garbage_with_no_nul_is_still_skipped(tmp_path):
    from adaptive_apex.health import nightly_task as NT
    p = tmp_path / "task_results.jsonl"
    p.write_bytes(_row({"day": "2026-11-15", "result": 0}) + b"{torn\n")
    assert [r["day"] for r in NT._rows(str(p))] == ["2026-11-15"]
