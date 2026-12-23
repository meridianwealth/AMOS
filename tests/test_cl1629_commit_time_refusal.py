"""F280 / CL-1629 (R-CL1629-1, RULED 2026-12-23, ledger addendum 1980): the commit route refuses a commit that
ADDS a line carrying the live account id, or carries it in its message, instead of G4 finding it at the
night's push. Synthetic values only (S11)."""
from __future__ import annotations

from adaptive_apex.governance import backup as B

V = ("U0000017",)
ROW = "| X03 | DONE | Account U0000017, ISUS conid 1 |"


def test_plant_an_added_line_is_refused_and_named_without_the_value():
    r = B.private_landing_reasons({"a.md": "x\n"}, {"a.md": "x\n" + ROW + "\n"}, "", V)
    assert len(r) == 1 and "a.md" in r[0] and "[2]" in r[0] and "U0000017" not in r[0]


def test_plant_a_row_rewritten_in_place_is_refused():
    new = ROW.replace("DONE", "DONE (residual: none)")
    r = B.private_landing_reasons({"o.md": ROW + "\n"}, {"o.md": new + "\n"}, "", V)
    assert len(r) == 1


def test_plant_a_whole_copy_of_a_file_is_refused():
    r = B.private_landing_reasons({}, {"blob.md": "a\n" + ROW + "\n"}, "", V)
    assert len(r) == 1


def test_plant_a_message_carrying_it_is_refused_without_the_value():
    r = B.private_landing_reasons({}, {}, "fix for U0000017", V)
    assert len(r) == 1 and "U0000017" not in r[0]


def test_twin_a_kept_line_and_an_append_to_a_record_that_holds_it_pass():
    r = B.private_landing_reasons({"L.md": ROW + "\n"}, {"L.md": ROW + "\nnew addendum line\n"}, "msg", V)
    assert r == []


def test_twin_a_masked_line_passes_and_nothing_armed_refuses_nothing():
    assert B.private_landing_reasons({}, {"a.md": "Account U****0017\n"}, "", V) == []
    assert B.private_landing_reasons({}, {"a.md": ROW + "\n"}, "U0000017", ()) == []


def test_twin_a_removed_file_is_not_read():
    assert B.private_landing_reasons({"a.md": ROW}, {"a.md": None}, "", V) == []
