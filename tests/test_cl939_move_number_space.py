"""F27 / CL-939: a cluster KEY made by a row move, a withdrawal, a move correction or a hand takes its number
through the one check the fault door runs (CL-657), so two keys never share one number.

Measured 2026-11-20 on the live board: five numbers are held by two keys (F156, F158, F165, F208, F253); three
second keys were made by `row_moved` (F165, F208, F253), two by door hands on one day before CL-657 (F156, F158).
Research: research/R-CL939-move-number-space.md.

PLANTS (RED on the base): a NEW key whose number another key holds is refused by move_row, correct_move, withdraw
and hand, naming the holder and the next free number; a number held only in the live tree's fold_clusters.py is
refused too. TWINS (GREEN before and after): an existing key (already on the board), a free number, a rename by
withdrawal onto the withdrawn key's own number, and a key already collided on the board are all accepted.
"""
from __future__ import annotations

import pytest

from adaptive_apex.governance import assignments as AS

SRC = "F202-SOURCE"
HELD = "F208-REGIME-STALL-UNGRADED"
TWIN_OF_HELD = "F208-ATTENTION-INDEX-SURROGATE"
FREE = "F211-RIGHT"


def _board(tmp_path):
    AS.hand(SRC, "s1", by="a", on="2026-11-17", rows=["CL-780", "CL-781", "CL-782"], root=tmp_path)
    AS.hand(HELD, "s2", by="a", on="2026-11-17", rows=["CL-790"], root=tmp_path)


# ------------------------------------------------------------------ plants --

def test_cl939_plant_a_move_to_a_new_key_on_a_taken_number_is_refused(tmp_path):
    _board(tmp_path)
    with pytest.raises(AS.AssignmentRefused, match=r"F208 is taken.*F208-REGIME-STALL-UNGRADED.*F209"):
        AS.move_row(SRC, "CL-780", moved_to=TWIN_OF_HELD, by="A4", on="2026-11-17", why="split", root=tmp_path)
    assert not any(e.get("moved_to") == TWIN_OF_HELD for e in AS._rows(AS.ledger_path(tmp_path)))


def test_cl939_plant_a_hand_of_a_new_key_on_a_taken_number_is_refused(tmp_path):
    _board(tmp_path)
    with pytest.raises(AS.AssignmentRefused, match="F208 is taken"):
        AS.hand(TWIN_OF_HELD, "s3", by="a", on="2026-11-17", rows=[], root=tmp_path)


def test_cl939_plant_a_correction_onto_a_new_key_on_a_taken_number_is_refused(tmp_path):
    _board(tmp_path)
    AS.move_row(SRC, "CL-780", moved_to=FREE, by="A4", on="2026-11-17", why="split", root=tmp_path)
    with pytest.raises(AS.AssignmentRefused, match="F208 is taken"):
        AS.correct_move(SRC, "CL-780", recorded_to=FREE, moved_to=TWIN_OF_HELD, by="A4", on="2026-11-17",
                        why="r", root=tmp_path)


def test_cl939_plant_a_withdrawal_onto_another_keys_number_is_refused(tmp_path):
    _board(tmp_path)
    with pytest.raises(AS.AssignmentRefused, match="F208 is taken"):
        AS.withdraw(SRC, moved_to=TWIN_OF_HELD, by="A4", on="2026-11-17", why="renumber", root=tmp_path)


def test_cl939_plant_a_number_held_only_in_the_live_cluster_table_is_refused(tmp_path):
    AS.hand(SRC, "s1", by="a", on="2026-11-17", rows=["CL-780"], root=tmp_path)
    live = tmp_path / "fold_clusters.py"
    live.write_text('CLUSTERS = (\n    Cluster(key="F230-REJECTED-CELL-OUTCOMES", rows=("880",)),\n)\n',
                    encoding="utf-8")
    with pytest.raises(AS.AssignmentRefused, match="F230 is taken.*F230-REJECTED-CELL-OUTCOMES"):
        AS.move_row(SRC, "CL-780", moved_to="F230-SOMETHING-ELSE", by="A4", on="2026-11-17", why="split",
                    root=tmp_path, live_clusters=live)


def test_cl939_the_check_names_every_holder_and_the_next_free_number():
    events = [{"event": "handed", "cluster": "F208-A"}, {"event": "row_moved", "cluster": "F9-X",
                                                         "moved_to": "F208-B"}]
    why = AS.number_taken(events, "F208-C", clusters_text=None)
    assert "F208-A" in why and "F208-B" in why and "F209" in why
    assert AS.number_taken(events, "F208-A", clusters_text=None) is None      # already issued: not a new key
    assert AS.number_taken(events, "F300-NEW", clusters_text=None) is None
    assert AS.number_taken(events, "not-a-cluster-key", clusters_text=None) is None


# ------------------------------------------------------------------ twins --

def test_cl939_twin_a_move_to_a_key_already_on_the_board_is_accepted(tmp_path):
    _board(tmp_path)
    AS.move_row(SRC, "CL-780", moved_to=HELD, by="A4", on="2026-11-17", why="joins", root=tmp_path)


def test_cl939_twin_a_move_to_a_new_key_on_a_free_number_is_accepted(tmp_path):
    _board(tmp_path)
    AS.move_row(SRC, "CL-780", moved_to=FREE, by="A4", on="2026-11-17", why="split", root=tmp_path)
    AS.hand(FREE, "s3", by="a", on="2026-11-17", rows=["CL-780"], root=tmp_path)    # its successor's hand


def test_cl939_twin_a_withdrawal_that_keeps_the_withdrawn_keys_own_number_is_accepted(tmp_path):
    _board(tmp_path)
    AS.withdraw(SRC, moved_to="F202-SOURCE-RENAMED", by="A4", on="2026-11-17", why="rename", root=tmp_path)


def test_cl939_twin_keys_already_collided_on_the_board_are_still_handed(tmp_path):
    """Grandfathered: the check guards the ISSUE of a number; F253's two keys exist and stay workable."""
    p = AS.ledger_path(tmp_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    AS._append(tmp_path, {"event": "handed", "cluster": "F253-A", "session": "s1", "by": "a",
                          "rows": [], "on": "2026-11-20"})
    AS._append(tmp_path, {"event": "handed", "cluster": "F253-B", "session": "s2", "by": "a",
                          "rows": [], "on": "2026-11-20"})
    AS._append(tmp_path, {"event": "closed", "cluster": "F253-B", "session": "s2", "by": "a",
                          "on": "2026-11-20", "release": True, "verdict": {"passed": False}})
    AS.hand("F253-B", "s4", by="a", on="2026-11-20", rows=[], root=tmp_path)


def test_cl939_the_shared_readers_are_the_doors_own():
    """One reader of the number space: the door re-exports `cluster_numbers`, and its key reader agrees with
    the door's own parse of this tree's cluster table."""
    from pathlib import Path
    from adaptive_apex.governance import cluster_numbers as CN
    from adaptive_apex.governance import fault_intake as FI
    assert FI.cluster_number is CN.cluster_number and FI.next_cluster_number is CN.next_cluster_number
    src = (Path(__file__).resolve().parents[1] / "tools" / "fold_clusters.py").read_text(encoding="utf-8")
    assert CN.cluster_keys(src) == list(FI._cluster_rows(src))


def test_cl939_the_board_never_imports_the_door():
    import re
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "adaptive_apex" / "governance" / "assignments.py").read_text(
        encoding="utf-8")
    assert not re.search(r"^\s*(from|import)\s.*\b(fault_intake|log_fault)\b", src, re.M)
