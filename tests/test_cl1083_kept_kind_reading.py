"""F272 / CL-1083 — the kept-kind reading: a row that only NAMES a kept kind can be cleared by another session's
recorded reading; structure (a tag component, kept code in the Where cell) keeps and is never cleared.
Research and gate: research/R-CL1083-1-kept-kind-reading.md (R-CL1083-1, PROVISIONAL; gate GREEN dd1026e8).

Each PLANT fails on the code as it stood at 200345c1 (no clears, exact-match tags, no locus); measured 2026-12-10
by loading that commit's provisional_build.py and fold_claim.py in place of these: 20 of 22 nodes fail, and the two
that pass are the ordinary-tag twin and the compliance/ locus, which the old words already kept. Each TWIN is the
same path, healthy; a twin that passes the new `clears` argument cannot run on the old code.
"""
from __future__ import annotations

import glob
import json
import os
import re

import pytest

from adaptive_apex.governance import fold_claims as FCL
from adaptive_apex.governance import provisional_build as PB

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cells(rid, fault, where="`adaptive_apex/governance/ruling_record.py`", why="why", needs="no"):
    return [f"| **{rid}** ", fault, where, "today", "evidence", why, "eng", needs, "—", "OPEN"]


#: CL-876's shape: a governance row whose fault cell lists FIX_DRILL step 6's park reasons
MENTION = _cells("CL-876", "**[GOVERNANCE]** a row parked at FIX_DRILL step 6 (compliance, money, an amendment) "
                           "has no record route")


def _clear(cells, by="A3", sha=None):
    return {"CL-876": [{"row": "CL-876", "sha": sha or PB.cells_sha(cells), "by": by, "on": "2026-12-10"}]}


# ------------------------------------------------------------------------------------------- the reading --

def test_plant_a_word_only_keep_is_lifted_by_another_sessions_clear():
    assert PB.kept_kinds("F35-X", {"CL-876": MENTION})                      # the wide reading is unchanged
    assert PB.kept_kinds("F35-X", {"CL-876": MENTION}, clears=_clear(MENTION), claimant="A2") == []


def test_twin_the_claimants_own_clear_lifts_nothing():
    kinds = PB.kept_kinds("F35-X", {"CL-876": MENTION}, clears=_clear(MENTION, by="A2"), claimant="A2")
    assert kinds and "compliance" in " ".join(kinds)


def test_twin_an_edit_after_the_clear_keeps_the_row_again():
    edited = list(MENTION)
    edited[5] = "why: it now changes the Sharia screen"
    assert PB.kept_kinds("F35-X", {"CL-876": edited}, clears=_clear(MENTION), claimant="A2")


def test_twin_a_structural_keep_is_never_cleared():
    row = _cells("CL-876", "**[SIZER]** the fixed-fee netting is additive")
    kinds = PB.kept_kinds("F35-X", {"CL-876": row}, clears=_clear(row), claimant="A2")
    assert kinds and "tagged [SIZER]" in kinds[0]
    with pytest.raises(ValueError, match="structural keep is never cleared"):
        PB.record_clear("unused.jsonl", "CL-876", row, by="A3", on="2026-12-10", why="not money")


@pytest.mark.parametrize("tag", ["SIZER", "EXECUTION", "CAPITAL / ALLOCATION", "DATA / MONEY PATH", "RISK LIMIT"])
def test_plant_a_compound_or_unlisted_kept_tag_keeps_by_structure(tag):
    row = _cells("CL-9", f"**[{tag}]** a reader drops a field", where="`adaptive_apex/foo.py`")
    assert PB.structure_of("CL-9", row), tag
    assert PB.kept_kinds("F1", {"CL-9": row}), tag


def test_twin_an_ordinary_tag_with_no_kept_word_or_locus_is_not_kept():
    row = _cells("CL-9", "**[GOVERNANCE]** the claims board reads stale", where="`tools/fold_claim.py`")
    assert PB.kept_kinds("F1", {"CL-9": row}) == []


@pytest.mark.parametrize("where", ["`adaptive_apex/runtime/kill_switch.py`", "`adaptive_apex/compliance/g1_cert.py`",
                                   "`adaptive_apex/execution/live_order_router.py`",
                                   "`adaptive_apex/testing/evidence_sizing.py`", "`adaptive_apex/run_live_bot.py`"])
def test_plant_kept_code_in_the_where_cell_keeps_by_structure(where):
    row = _cells("CL-9", "**[HEALTH]** a reader drops a field", where=where)
    assert PB.kept_kinds("F1", {"CL-9": row}), where


def test_every_kept_locus_names_code_that_exists():
    files = [p.replace(os.sep, "/") for p in glob.glob(os.path.join(REPO, "adaptive_apex", "**", "*.py"),
                                                       recursive=True)]
    for pat in PB.KEPT_LOCI:
        assert any(re.search(pat, f) for f in files), f"{pat} matches no file: a kept module moved"


def test_an_unreadable_row_still_keeps_whatever_the_clears():
    assert PB.kept_kinds("F2-X", {"CL-5": None}, clears={"CL-5": [{"by": "A3", "sha": "x"}]}, claimant="A2")


# ------------------------------------------------------------------------------------------- the store --

def test_record_clear_round_trips_and_refuses_the_empty_cases(tmp_path):
    p = str(tmp_path / "clears.jsonl")
    rec = PB.record_clear(p, "CL-876", MENTION, by="A3", on="2026-12-10", why="lists step 6's reasons only")
    assert rec["sha"] == PB.cells_sha(MENTION) and rec["by"] == "A3"
    got = PB.load_clears(p)
    assert got["CL-876"][0]["sha"] == rec["sha"]
    assert PB.kept_kinds("F35-X", {"CL-876": MENTION}, clears=got, claimant="A2") == []
    with pytest.raises(ValueError):
        PB.record_clear(p, "CL-876", MENTION, by="A3", on="2026-12-10", why="  ")
    plain = _cells("CL-7", "**[GOVERNANCE]** the claims board reads stale", where="`tools/x.py`")
    with pytest.raises(ValueError, match="nothing to clear"):
        PB.record_clear(p, "CL-7", plain, by="A3", on="2026-12-10", why="x")


def test_a_torn_line_in_the_store_lifts_nothing(tmp_path):
    p = tmp_path / "clears.jsonl"
    p.write_text('{"row": "CL-876", "sha"\n', encoding="utf-8")
    assert PB.kept_kinds("F35-X", {"CL-876": MENTION}, clears=PB.load_clears(str(p)), claimant="A2")


def test_the_admission_record_lists_every_clear_it_stood_on():
    adm = PB.admit("F35-X", ["CL-876"], {"CL-876": MENTION}, ["research/R-CL876.md"],
                   text_of=lambda n: "four steps for CL-876", ready=lambda n: (True, []),
                   clears=_clear(MENTION), claimant="A2")
    assert adm.admitted, adm.refusals
    rec = adm.record()
    assert rec["cleared"] == [{"row": "CL-876", "by": "A3", "on": "2026-12-10", "sha": PB.cells_sha(MENTION)}]


# ------------------------------------------------------------------------------------------- the tool --

def _tool(tmp_path, monkeypatch, cells, open_rows, cluster):
    from tools import fold_claim as TOOL
    from tools import fold_clusters as FC
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.governance import sanction_ladder as LAD
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(LAD, "live_standing", lambda *a, **k: None)
    monkeypatch.setattr(TOOL, "_cluster", lambda key: cluster)
    monkeypatch.setattr(TOOL, "_behind_note", lambda *a, **k: None)
    monkeypatch.setattr(TOOL.SC, "rev", lambda *a, **k: "f" * 40)
    monkeypatch.setattr(FC, "ruling_blocked", lambda q, live=None: {})
    monkeypatch.setattr(TOOL, "_row_cells", lambda ids: {i: cells.get(i) for i in ids}, raising=False)
    monkeypatch.setattr(TOOL, "_open_of", lambda c: list(open_rows), raising=False)
    monkeypatch.setattr(PB, "readiness_of", lambda repo, rev="HEAD": (lambda n: (True, [])))
    led = tmp_path / "claims.jsonl"
    led.write_text("", encoding="utf-8")
    note = tmp_path / "research" / "R-CL876-x.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text("Four steps for CL-876.\n", encoding="utf-8")
    return TOOL, str(led), "research/R-CL876-x.md", str(tmp_path / "clears.jsonl")


class _C:
    def __init__(self, key, rows):
        self.key, self.rows, self.alone = key, rows, False


def test_plant_the_tool_clears_and_another_session_then_claims_provisionally(tmp_path, monkeypatch, capsys):
    TOOL, led, note, clears = _tool(tmp_path, monkeypatch, {"CL-876": MENTION}, ["CL-876"], _C("F35-X", ("876",)))
    args = dict(repo=str(tmp_path), ledger=led, queue_ids=set(), clears_path=clears)
    assert TOOL.main(["claim", "F35-X", "--session", "A2", "--file", "a.py", "--provisional", note], **args) == 1
    assert "three kinds Hussain kept" in capsys.readouterr().out
    assert TOOL.main(["clear-kind", "CL-876", "--session", "A3", "--why", "lists step 6's park reasons"], **args) == 0
    assert "CLEARED CL-876 by A3" in capsys.readouterr().out
    assert TOOL.main(["claim", "F35-X", "--session", "A2", "--file", "a.py", "--provisional", note], **args) == 0
    row = FCL.load(led)[-1]
    assert row["provisional"]["cleared"][0]["by"] == "A3" and row["provisional"]["kind"] == "self-resolved"


def test_twin_a_session_cannot_clear_and_then_claim_on_its_own_clear(tmp_path, monkeypatch, capsys):
    TOOL, led, note, clears = _tool(tmp_path, monkeypatch, {"CL-876": MENTION}, ["CL-876"], _C("F35-X", ("876",)))
    args = dict(repo=str(tmp_path), ledger=led, queue_ids=set(), clears_path=clears)
    assert TOOL.main(["clear-kind", "CL-876", "--session", "A2", "--why", "mine"], **args) == 0
    capsys.readouterr()
    assert TOOL.main(["claim", "F35-X", "--session", "A2", "--file", "a.py", "--provisional", note], **args) == 1
    assert "three kinds Hussain kept" in capsys.readouterr().out
