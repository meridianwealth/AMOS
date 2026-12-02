r"""F242 / CL-928 — a ONE-DIGIT `Seq` handle is a row like any other.

`tools/register_order.py` found a named row through `_SEQ_RE`, which read two
or three digits. The live register carries three rows with one digit, D9, H2
and Z3 (measured 2026-11-20, vault cc96dae), so a `Blocked on` cell that waits
on one of them by its handle declared nothing: the row was ordered as if free,
`--freed` could not report it, and a cycle through it was not named.

The fix reads one to three digits. A token still counts only when it IS a
row's `Seq` (`blockers_of` checks `by_seq`), so a one-digit word that names no
row (R1, S6, G1) declares nothing, exactly as a two-digit one did.

The plants on LIVE BYTES run on a COPY of the vault register. Nothing here
writes the vault.
"""
from __future__ import annotations

import pytest

from tools import register_order as RO

from adaptive_apex.governance.vault_path import vault_file  # noqa: E402

REGISTER = vault_file("05-build", "open-items.md")   # F100: the one resolver

HEAD = "| Seq | Order | id | Item | Status | Blocked on | Owner | Tier | Workstream |"
RULE = "|---|---|---|---|---|---|---|---|---|"


def _row(seq, status="OPEN", blocked="nothing", tier="2", ws="w"):
    return (f"| {seq} | x | ID-{seq} | item {seq} | {status} | {blocked} "
            f"| engineering | {tier} | {ws} |")


def _rows(*specs):
    lines = ["# Register", "", HEAD, RULE] + [_row(*s) for s in specs] + [""]
    return RO._parse_lines(lines)[2]


def _declared(rows, seq):
    _by, blockers, _live, _u = RO.analyse(rows)
    return blockers[seq]


def test_a_cell_waiting_on_a_ONE_DIGIT_handle_declares_it():
    rows = _rows(("D9", "OPEN", "nothing"), ("G04", "OPEN", "waits on D9"))
    assert _declared(rows, "G04") == {"D9"}


def test_the_row_is_HELD_and_ordered_after_its_one_digit_blocker():
    rows = _rows(("G04", "OPEN", "waits on H2", "1"), ("H2", "OPEN", "nothing", "3"))
    order, _u, live = RO.plan(rows)
    assert live["G04"] == {"H2"}
    assert not RO.ready(next(r for r in rows if r.seq == "G04"), live)
    assert [r.seq for r in order] == ["H2", "G04"]


def test_TWIN_a_one_digit_word_that_is_NO_row_declares_nothing():
    """R1, S6, G1 are rules, not rows: only a token that IS a Seq counts."""
    rows = _rows(("D9", "OPEN", "nothing"),
                 ("G04", "OPEN", "waits on the R1 rule and S6, see G1"))
    assert _declared(rows, "G04") == set()


def test_a_one_digit_handle_inside_a_longer_word_is_not_read():
    rows = _rows(("D9", "OPEN", "nothing"), ("G04", "OPEN", "waits on AD9X and D99"))
    assert _declared(rows, "G04") == set()


def test_two_and_three_digit_handles_read_as_before():
    rows = _rows(("G09", "OPEN", "nothing"), ("X118", "OPEN", "nothing"),
                 ("G04", "OPEN", "waits on G09 and X118"))
    assert _declared(rows, "G04") == {"G09", "X118"}


def test_a_cycle_through_a_one_digit_handle_is_NAMED():
    rows = _rows(("D9", "OPEN", "waits on G04"), ("G04", "OPEN", "waits on D9"))
    assert [c.path for c in RO.declared_cycles(rows)] == [["D9", "G04"]]


def test_freed_reports_a_row_whose_one_digit_blocker_is_settled(tmp_path, capsys):
    text = "\n".join(["# Register", "", HEAD, RULE,
                      _row("Z3", "BUILT"), _row("G04", "OPEN", "waits on Z3"),
                      "", "tail"]) + "\n"
    p = tmp_path / "r.md"
    p.write_bytes(RO.plan_write(text)[0].encode("utf-8"))
    assert RO.report_freed(p) == 0
    out = capsys.readouterr().out
    assert "G04" in out and "Z3 (BUILT)" in out


# ------------------------------------------------- plants on LIVE BYTES, a copy

live = pytest.mark.skipif(
    not REGISTER.exists(),
    reason="the vault is granted by --add-dir and is absent in this environment")


def _set_blocked_cell(text, seq, value):
    pairs = RO.split_lines(text)
    lines = [b for b, _e in pairs]
    _start, header, rows, idx = RO._parse_lines(lines)
    at = header.index("Blocked on")
    (i,) = [i for i, r in zip(idx, rows) if r.seq == seq]
    lines[i] = RO._replace_cell(lines[i], at, value)
    return "".join(b + e for b, (_o, e) in zip(lines, pairs))


def _set_status_cell(text, seq, value):
    pairs = RO.split_lines(text)
    lines = [b for b, _e in pairs]
    _start, header, rows, idx = RO._parse_lines(lines)
    at = header.index("Status")
    (i,) = [i for i, r in zip(idx, rows) if r.seq == seq]
    lines[i] = RO._replace_cell(lines[i], at, value)
    return "".join(b + e for b, (_o, e) in zip(lines, pairs))


def _copy_with_a_live_one_digit_row(text, tmp_path):
    """(text, handle, free row) on a COPY of the live register's bytes.

    *(F22 / CL-1037, session A5, 2026-12-02; origin A1's F242 / CL-928, 90966f23:)* the plants needed the LIVE
    register to hold an unsettled one-digit row, and red when it rightly settled its last one (D9, vault 97f79b2).
    When the copy holds none, a settled one-digit row of the copy is reopened (its Status set to OPEN), so the plant
    tests the handle reader on live bytes whatever the register's state. The vault is never written."""
    def pick(t):
        p = tmp_path / "pick.md"
        p.write_bytes(t.encode("utf-8"))
        rows = RO.parse(p)[2]
        _by, _b, live_blockers, _u = RO.analyse(rows)
        one = sorted(r.seq for r in rows if not r.settled and len(r.seq) == 2 and r.seq[1].isdigit())
        free = sorted(r.seq for r in rows if not r.settled and r.seq not in one and not live_blockers[r.seq])
        return rows, one, free
    rows, one, free = pick(text)
    if not one:
        settled = sorted(r.seq for r in rows if r.settled and len(r.seq) == 2 and r.seq[1].isdigit())
        assert settled, "the register holds no one-digit row at all"
        text = _set_status_cell(text, settled[0], "OPEN")
        rows, one, free = pick(text)
    assert one and free, "no one-digit row could be made live in the copy"
    return text, one[0], free[0]


@live
def test_LIVE_BYTES_a_row_planted_to_wait_on_a_live_one_digit_handle_is_held(
        tmp_path):
    text, handle, row = _copy_with_a_live_one_digit_row(REGISTER.read_bytes().decode("utf-8"), tmp_path)
    p = tmp_path / "open-items.md"
    p.write_bytes(_set_blocked_cell(text, row, f"waits on {handle}.")
                  .encode("utf-8"))
    rows = RO.parse(p)[2]
    order, _u, live = RO.plan(rows)
    assert live[row] == {handle}
    pos = {r.seq: i for i, r in enumerate(order)}
    assert pos[handle] < pos[row]


@live
def test_LIVE_BYTES_TWIN_the_same_cell_naming_no_row_holds_nothing(tmp_path):
    text, handle, row = _copy_with_a_live_one_digit_row(REGISTER.read_bytes().decode("utf-8"), tmp_path)
    ghost = next(f"{c}{d}" for c in "QVW" for d in "123456789"
                 if f"{c}{d}" not in {r.seq for r in RO.parse(REGISTER)[2]})
    p = tmp_path / "open-items.md"
    p.write_bytes(_set_blocked_cell(text, row, f"waits on {ghost}.")
                  .encode("utf-8"))
    rows = RO.parse(p)[2]
    _by, blockers, _live, _u = RO.analyse(rows)
    assert blockers[row] == set()
