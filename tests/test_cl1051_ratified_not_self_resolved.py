"""F272 / CL-1051 (session A15, 2026-12-03): an id Hussain RATIFIED after it was self-resolved is not
self-resolved.

Plant: addendum 1180 as the ledger carried it at 832dbb53. Its RULINGS self-resolve R-CL483-1 PROVISIONAL; the
dated note under it records Hussain's "yes" (R-CL483-1 RATIFIED). Before CL-1051 `self_resolved_ids` read only the
self-resolving clause and returned R-CL483-1, so a close asked a four-step note of a ruling that was his.
Twin: the same block with a truly self-resolved id added (R-CL99991-1, which no ruling names) still returns it.
"""
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import adopt_authority as AA
from adaptive_apex.governance import git_env
from adaptive_apex.governance import provisional_build as PB
from adaptive_apex.governance.citation_check import live_text

REPO = Path(__file__).resolve().parents[1]
PINNED = "832dbb53"                 # the live head CL-1051 was measured on


@pytest.fixture(scope="module")
def ledger():
    r = subprocess.run(["git", "-C", str(REPO), "show", f"{PINNED}:MILESTONE_LEDGER.md"],
                       capture_output=True, env=git_env.scrubbed())
    if r.returncode != 0:
        pytest.skip(f"{PINNED} not in this clone")
    return r.stdout.decode("utf-8", errors="replace")


@pytest.fixture(scope="module")
def block_1180(ledger):
    return live_text(AA.addendum_blocks(ledger)[1180])


def test_plant_1180_ratified_id_is_not_self_resolved(ledger, block_1180):
    assert "R-CL483-1" in PB.self_resolved_ids(block_1180)          # the clause alone reads it self-resolved
    his = PB.his_ruled_ids(ledger)
    assert "R-CL483-1" in his
    assert "R-CL483-1" not in PB.self_resolved_ids(block_1180, his=his)


def test_twin_truly_self_resolved_id_is_kept(ledger, block_1180):
    twin = block_1180 + "\n\nRULINGS: one self-resolved and PROVISIONAL, R-CL99991-1, sent to amos-assistant.\n"
    his = PB.his_ruled_ids(ledger)
    assert "R-CL99991-1" not in his
    got = PB.self_resolved_ids(twin, his=his)
    assert "R-CL99991-1" in got and "R-CL483-1" not in got


def test_provisionals_section_id_he_ruled_is_dropped_too(ledger):
    his = PB.his_ruled_ids(ledger)
    assert PB.self_resolved_ids("", "R-CL483-1 self-resolved; R-CL99991-1 self-resolved", his=his) == ["R-CL99991-1"]


def test_his_ruled_ids_holds_only_ruling_ask_ids(ledger):
    his = PB.his_ruled_ids(ledger)
    assert his and all(PB.SELF_ID.fullmatch(i) for i in his)
    assert PB.his_ruled_ids("") == frozenset()


def test_empty_his_keeps_the_old_reading_fail_closed(block_1180):
    assert PB.self_resolved_ids(block_1180) == PB.self_resolved_ids(block_1180, his=())


def _close(monkeypatch, ledger, text):
    from adaptive_apex.governance import handoff_check as HC
    monkeypatch.setattr(HC, "ledger_at_head", lambda repo=None: ledger)
    monkeypatch.setattr(HC, "_claim_provisional_notes", lambda *a, **k: [])
    return HC.provisional_readiness((1180, "2026-11-12", text), [], "F96-X", "A0", "", repo=REPO)


def test_plant_close_owes_no_note_for_a_ruling_he_ratified(monkeypatch, ledger, block_1180):
    assert _close(monkeypatch, ledger, block_1180) is None


def test_twin_close_still_owes_a_note_for_a_truly_self_resolved_id(monkeypatch, ledger, block_1180):
    twin = block_1180 + "\n\nRULINGS: one self-resolved and PROVISIONAL, R-CL99991-1, sent to amos-assistant.\n"
    got = _close(monkeypatch, ledger, twin)
    assert got is not None and got[0] is False
    assert "R-CL99991-1: self-resolved, and no note" in got[1]


def test_unreadable_ledger_fails_closed(monkeypatch, block_1180):
    got = _close(monkeypatch, "", block_1180)
    assert got is not None and got[0] is False and "R-CL483-1" in got[1]
