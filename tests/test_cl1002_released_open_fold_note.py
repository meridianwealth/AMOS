"""CL-1002 (F91-SESSION-ACCOUNTABILITY): the nightly's assignments question
reads "is this row open" as the close's check R does.

Check R subtracts the rows a cluster's committed fold note disposes (CL-676,
`handoff_check.noted_rows`); the nightly read `live_open_rows()` whole, so
F235-EXECUTION-DELAY-REFRESH read RELEASED_OPEN on CL-869 every night from
2026-11-21 to 2026-11-30 while its fold note carried "869": "DONE" and its
Status read FIXED (A11, addendum 1450). `assess` now takes the close's own
reader as `noted_f` and subtracts what it disposes from every cluster's open
rows (RELEASED_OPEN and ORPHAN read that set; STALL reads the hand, not its
rows, and is unchanged), and the nightly passes `handoff_check.noted_rows`.

Each plant has a GREEN twin on the same path. research/R-CL1000-close-verifier-five-rows.md.
"""
from __future__ import annotations

import inspect
from types import SimpleNamespace

from adaptive_apex.governance import assignments as AS
from adaptive_apex.health import assignment_health as AH

KEY = "F99-PLANTED"


def _cluster():
    return {KEY: SimpleNamespace(key=KEY, rows=("901",), files=("adaptive_apex/x.py",))}


def _released(tmp_path, **extra):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    claims = [{"cluster": KEY, "session": "s1", "verb": "release", "on": "2026-11-02"}]
    return AH.assess("2026-11-03", state=AS.load(tmp_path), clusters=_cluster(), open_rows={"901"},
                     verify_f=lambda c: {"passed": True}, progress_f=lambda *a: ["2026-11-02"],
                     claims=claims, **extra)


def _takes_noted():
    return "noted_f" in inspect.signature(AH.assess).parameters


def test_plant_a_row_the_fold_note_disposes_is_not_released_open(tmp_path):
    assert _takes_noted(), "assess has no reader for the fold note's rows (CL-1002)"
    res = _released(tmp_path, noted_f=lambda c, live: {"901"} if c == KEY else set())
    assert res["findings"] == [] and res["half_finished"] == [], res


def test_twin_a_released_cluster_with_a_row_no_note_disposes_is_released_open(tmp_path):
    extra = {"noted_f": lambda c, live: set()} if _takes_noted() else {}
    res = _released(tmp_path, **extra)
    assert [f["kind"] for f in res["findings"]] == ["RELEASED_OPEN"], res


def test_twin_without_the_reader_nothing_is_subtracted(tmp_path):
    res = _released(tmp_path)
    assert [f["kind"] for f in res["findings"]] == ["RELEASED_OPEN"], res


def _closed(tmp_path, **extra):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    AS.close(KEY, by="s1", on="2026-11-02", verdict={"passed": True}, root=tmp_path)
    return AH.assess("2026-11-03", state=AS.load(tmp_path), clusters=_cluster(), open_rows={"901"},
                     verify_f=lambda c: {"passed": True}, progress_f=lambda *a: [], claims=[], **extra)


def test_plant_a_closed_cluster_whose_note_disposes_its_row_is_not_an_orphan(tmp_path):
    assert _takes_noted(), "assess has no reader for the fold note's rows (CL-1002)"
    res = _closed(tmp_path, noted_f=lambda c, live: set(live))
    assert [f["kind"] for f in res["findings"]] == [], res


def test_twin_a_closed_cluster_with_a_row_no_note_disposes_is_an_orphan(tmp_path):
    res = _closed(tmp_path)
    assert [f["kind"] for f in res["findings"]] == ["ORPHAN"], res


def test_a_stall_is_about_the_hand_and_the_note_does_not_silence_it(tmp_path):
    """STALL reads an OPEN hand with no progress, whatever its rows read (existing design): a hand
    whose rows are all disposed still owes its close. CL-1002 does not touch it."""
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    extra = {"noted_f": lambda c, live: set(live)} if _takes_noted() else {}
    res = AH.assess("2026-11-20", state=AS.load(tmp_path), clusters=_cluster(), open_rows={"901"},
                    verify_f=lambda c: {"passed": True}, progress_f=lambda *a: [], claims=[], **extra)
    assert [f["kind"] for f in res["findings"]] == ["STALL"], res


def test_plant_the_nightly_passes_the_close_s_own_reader():
    src = inspect.getsource(AH.assignments_receipts)
    assert "noted_f=" in src and "noted_rows" in src
