"""F345 / CL-1576: a close is refused while a ruling recorded on its rows still owes an act.

THE GAP (research/R-CL1576-close-reads-ruled-acts.md). CL-1045 built `governance/ruled_acts`: per declared held
switch, UNAPPLIED once its ruling is on the ledger and the literal still reads its held value, MISSING once the
literal is gone. `tools/ruled_acts.py --cluster` exits 1 on either. Nothing at the close read it (addendum 1557
LEFTOVERS: "tools/handoff_check.py does not yet refuse a close while tools/ruled_acts.py --cluster exits 1"), so a
cluster could close with its ruled act undone and the census then listed the act under NO OPEN HAND. Check R now
reads the switches on the same rows it reads (the board's and the hand's) and fails on an owed act, naming it.

Plants are RED on the parent of the build (verify read no switch); twins are GREEN on both. Every world is planted
under tmp_path (the F91 world of tests/test_f91_session_accountability.py); none reads the live estate.
"""
from __future__ import annotations

from types import SimpleNamespace

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import ruled_acts as RA

KEY = "F99-PLANTED"
SWITCH = RA.HeldSwitch(path="adaptive_apex/x.py", name="FLIP", held=False, ruled=True,
                       ruling="R-CL901-1", row="CL-901", held_test="tests/test_x.py::test_held")


def _verify(root, *, rows=("901",), hand_rows=("CL-901",)):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=list(hand_rows), root=root)
    AS.record_handoff(KEY, "s1", on="2026-11-02", by="a", sections={s: "none" for s in AS.SECTIONS}, root=root)
    led = (f"## Addendum 9001 — {KEY} (2026-11-02)\n\nin a1b2c3d.\n\n**LEFTOVERS:**\n- CL-901: FAULT\n\n"
           "RULINGS: none.\nFILES: none.\n")
    clusters = {KEY: SimpleNamespace(key=KEY, rows=tuple(rows), files=("adaptive_apex/x.py",))}
    return HC.verify(KEY, state=AS.load(root), clusters=clusters, open_rows=set(), ledger=led,
                     handoff_rows=AS.handoffs(root), known_cl=lambda i: i == "CL-901",
                     is_commit_f=lambda t: t == "a1b2c3d", is_ancestor_f=lambda t: True,
                     at_head_f=lambda fs: (True, []), tests_f=lambda ts: (True, "x"),
                     select_f=lambda f, extra=(): ["tests/test_x.py"], head="h", exists_f=lambda t: True)


def _owed(state, seen=None):
    def owed_by_rows(rows, root, ledger_text, **k):
        if seen is not None:
            seen.append(sorted(rows))
        return [RA.Reading(SWITCH, state, False if state != RA.MISSING else RA._MISSING, 9000, "2026-11-01")]
    return owed_by_rows


def test_plant_an_unapplied_act_on_the_hands_row_refuses_the_close_and_names_the_act(tmp_path, monkeypatch):
    """RED on the parent: R read "every row folded" while the ruling on CL-901 still owed FLIP = True."""
    monkeypatch.setattr(RA, "owed_by_rows", _owed(RA.UNAPPLIED))
    v = _verify(tmp_path)
    ok, why = v["checks"]["R"]
    assert ok is False and not v["passed"]
    assert "adaptive_apex/x.py::FLIP" in why and "R-CL901-1" in why and "ACT OWED" in why


def test_plant_a_missing_switch_refuses_the_close(tmp_path, monkeypatch):
    """RED on the parent: a declared literal gone from its file is a stale registry, `--cluster` exits 1 on it."""
    monkeypatch.setattr(RA, "owed_by_rows", _owed(RA.MISSING))
    ok, why = _verify(tmp_path)["checks"]["R"]
    assert ok is False and "MISSING" in why


def test_plant_an_unreadable_census_is_said_never_read_as_none(tmp_path, monkeypatch):
    """RED on the parent (nothing said). The verdict is unchanged, as with R's other unread legs (CL-961): an
    attribution failure is named on the line, never read as "no act owed" and never a refusal by itself."""
    def boom(*a, **k):
        raise OSError("planted")
    monkeypatch.setattr(RA, "owed_by_rows", boom)
    ok, why = _verify(tmp_path)["checks"]["R"]
    assert ok is True and "ruled acts UNREAD" in why and "planted" in why


def test_twin_applied_held_and_on_condition_switches_pass(tmp_path, monkeypatch):
    """GREEN both ways: only UNAPPLIED and MISSING owe; a ruling not yet recorded (HELD), a condition still open
    (ON_CONDITION) and a flip made (APPLIED) are not acts the close owes."""
    for i, state in enumerate((RA.APPLIED, RA.HELD, RA.ON_CONDITION)):
        monkeypatch.setattr(RA, "owed_by_rows", _owed(state))
        ok, why = _verify(tmp_path / str(i))["checks"]["R"]
        assert ok is True, (state, why)


def test_plant_the_switches_read_are_the_rows_r_reads(tmp_path, monkeypatch):
    """RED on the parent (no switch was read at all): the rows asked are the board's AND the hand's (R's own set), so a row moved in
    by a hand is read and a board row the hand never listed is read too."""
    seen = []
    monkeypatch.setattr(RA, "owed_by_rows", _owed(RA.APPLIED, seen))
    _verify(tmp_path, rows=("901",), hand_rows=("CL-902",))
    assert seen and set(seen[-1]) == {"CL-901", "CL-902"}
