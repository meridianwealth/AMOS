"""F91 / CL-826: a door to correct a recorded row move (research/R-CL818-826-843-dead-holders-and-move-correction.md).

`move_row` refuses a second move of a row already moved out ("does not hold ...: nothing to move"), so a
move recorded to a wrong or collided key could only be re-pointed by a raw `_append` (addendum 1294).
`correct_move` re-points it: refused unless the caller names the target the board records now, written as a
`row_moved` carrying `corrects`, and the fold drops the wrong target's credit.
"""
from __future__ import annotations

import pytest

from adaptive_apex.governance import assignments as AS

SRC, WRONG, RIGHT = "F202-SOURCE", "F208-WRONG", "F211-RIGHT"


def _moved_to_wrong(tmp_path, wrong_open=False):
    AS.hand(SRC, "s1", by="a", on="2026-11-17", rows=["CL-780", "CL-781"], root=tmp_path)
    if wrong_open:
        AS.hand(WRONG, "s2", by="a", on="2026-11-17", rows=[], root=tmp_path)
    AS.move_row(SRC, "CL-780", moved_to=WRONG, by="A4", on="2026-11-17", why="split", root=tmp_path)


def test_plant_a_row_moved_to_a_wrong_key_is_re_pointed_through_the_door(tmp_path):
    _moved_to_wrong(tmp_path)
    AS.hand(RIGHT, "s3", by="a", on="2026-11-17", rows=[], root=tmp_path)
    ev = AS.correct_move(SRC, "CL-780", recorded_to=WRONG, moved_to=RIGHT, by="A4", on="2026-11-17",
                         why="the split landed as F211 (f384c32c)", root=tmp_path, board_rows=["CL-780"])
    assert ev["event"] == "row_moved" and ev["corrects"]["moved_to"] == WRONG
    st = AS.load(tmp_path)
    assert st[SRC][-1].moved_out["780"]["moved_to"] == RIGHT
    assert "CL-780" in st[RIGHT][-1].all_rows


def test_twin_move_row_still_refuses_a_second_move_of_a_moved_row(tmp_path):
    _moved_to_wrong(tmp_path)
    with pytest.raises(AS.AssignmentRefused, match="nothing to move"):
        AS.move_row(SRC, "CL-780", moved_to=RIGHT, by="A4", on="2026-11-17", why="r", root=tmp_path)


def test_plant_the_wrong_target_loses_its_credit_when_corrected(tmp_path):
    _moved_to_wrong(tmp_path, wrong_open=True)
    assert "CL-780" in AS.current(WRONG, tmp_path).all_rows
    AS.hand(RIGHT, "s3", by="a", on="2026-11-17", rows=[], root=tmp_path)
    AS.correct_move(SRC, "CL-780", recorded_to=WRONG, moved_to=RIGHT, by="A4", on="2026-11-17",
                    why="collided key", root=tmp_path)
    assert "CL-780" not in AS.current(WRONG, tmp_path).all_rows
    assert "CL-780" in AS.current(RIGHT, tmp_path).all_rows


def test_twin_an_uncorrected_move_keeps_its_target_credited(tmp_path):
    _moved_to_wrong(tmp_path, wrong_open=True)
    assert "CL-780" in AS.current(WRONG, tmp_path).all_rows
    assert AS.current(SRC, tmp_path).moved_out["780"]["moved_to"] == WRONG


def test_the_correction_is_refused_where_it_would_misrecord(tmp_path):
    _moved_to_wrong(tmp_path)
    kw = dict(by="A4", on="2026-11-17", root=tmp_path)
    for bad in (dict(row="CL-780", recorded_to="F209-NOT-RECORDED", moved_to=RIGHT, why="r"),  # stale belief
                dict(row="CL-781", recorded_to=WRONG, moved_to=RIGHT, why="r"),     # never moved
                dict(row="CL-780", recorded_to=WRONG, moved_to=WRONG, why="r"),     # no change
                dict(row="CL-780", recorded_to=WRONG, moved_to=SRC, why="r"),       # back: log it back in
                dict(row="CL-780", recorded_to=WRONG, moved_to=RIGHT, why=" "),     # no reason
                dict(row="CL-780", recorded_to=WRONG, moved_to=RIGHT, why="r", board_rows=["CL-1"])):
        with pytest.raises(AS.AssignmentRefused):
            AS.correct_move(SRC, bad.pop("row"), **bad, **kw)
    moved = [e for e in AS._rows(AS.ledger_path(tmp_path)) if e["event"] == "row_moved"]
    assert len(moved) == 1 and "corrects" not in moved[0]
