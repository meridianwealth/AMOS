r"""F242 / CL-902 — the ratified order rule, R-CL902-2 option D.

Hussain, 2026-11-20, verbatim *"the ones which are ready are ratified"*
(ledger 6d451fde); the ask is `research/R-F242-order-rule-ask.md`.

  * A `Blocked on` cell that opens with a not-blocked literal declares NO
    blocker by its prose: a row it names is a mention.
  * A cell that does not is read as before: every row it names.
  * In EITHER kind of cell, the rows after `BLOCKED-BY:` (to the next `;` or
    `.`) are declared blockers.
  * A row is ready when every row it declares is settled.

Before, `ready` let a not-blocked row start while `blockers_of` declared the
rows its prose named, and the order test read those: one appended word in
such a cell reddened a shared test (CL-902). On the live register all five
such names were mentions, and they held Order positions 1 to 5.

The plants on LIVE BYTES run on a COPY of the vault register.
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


def _live(rows):
    return RO.analyse(rows)[2]


def _order_test_violations(rows):
    order, _u, live = RO.plan(rows)
    pos = {r.seq: i for i, r in enumerate(order)}
    return [(r.seq, b) for r in order for b in live[r.seq] if pos[b] > pos[r.seq]]


# ------------------------------------------------------------- the rule itself

def test_a_MENTION_in_a_not_blocked_cell_declares_nothing():
    rows = _rows(("X17", "OPEN", "nothing", "3"),
                 ("Y07", "OPEN", "nothing. The second-largest cost lever after `X17`."))
    assert _live(rows)["Y07"] == set()


def test_the_TOKEN_in_a_not_blocked_cell_declares_and_HOLDS():
    rows = _rows(("X17", "OPEN", "nothing", "3"),
                 ("Y07", "OPEN", "nothing blocks the research. BLOCKED-BY: X17.", "1"))
    live = _live(rows)
    assert live["Y07"] == {"X17"}
    y07 = next(r for r in rows if r.seq == "Y07")
    assert not RO.ready(y07, live)
    order, _u, _lb = RO.plan(rows)
    assert [r.seq for r in order] == ["X17", "Y07"]


def test_the_token_reads_only_up_to_the_next_full_stop_or_semicolon():
    rows = _rows(("A01", "OPEN", "nothing"), ("A02", "OPEN", "nothing"),
                 ("A03", "OPEN", "nothing. BLOCKED-BY: A01; compare A02."))
    assert _live(rows)["A03"] == {"A01"}


def test_the_token_names_several_rows_and_qualified_ids():
    rows = _rows(("A01", "OPEN", "nothing"), ("A02", "OPEN", "nothing"),
                 ("A03", "OPEN", "none. BLOCKED-BY: A01 and ID-A02."))
    assert _live(rows)["A03"] == {"A01", "A02"}


def test_a_BLOCKED_cell_is_read_as_before_every_row_it_names():
    rows = _rows(("A01", "OPEN", "nothing"), ("A02", "OPEN", "nothing"),
                 ("A03", "OPEN", "waits on A01, and see A02"))
    assert _live(rows)["A03"] == {"A01", "A02"}


def test_the_token_in_a_blocked_cell_adds_to_what_it_names():
    rows = _rows(("A01", "OPEN", "nothing"), ("A02", "OPEN", "nothing"),
                 ("A03", "OPEN", "waits on a vendor reply. BLOCKED-BY: A02."))
    assert _live(rows)["A03"] == {"A02"}


def test_a_SETTLED_token_blocker_holds_nothing():
    rows = _rows(("A01", "BUILT"), ("A02", "OPEN", "nothing. BLOCKED-BY: A01."))
    assert _live(rows)["A02"] == set()
    assert RO.ready(next(r for r in rows if r.seq == "A02"), _live(rows))


def test_a_row_held_by_something_it_never_names_is_READY_as_before():
    rows = _rows(("A01", "OPEN", "waits on a vendor reply"))
    assert RO.ready(rows[0], _live(rows))


def test_the_CL902_plant_one_appended_word_no_longer_reddens_the_order_test():
    """The row's own reproduction: append one live row id to the first
    row's not-blocked cell. Before D the order test failed."""
    rows = _rows(("L01", "OPEN", "nothing blocks it see X14", "1"),
                 ("X14", "OPEN", "nothing", "3"))
    assert _order_test_violations(rows) == []


def test_the_TOKEN_form_of_the_plant_holds_and_also_passes():
    rows = _rows(("L01", "OPEN", "nothing blocks it. BLOCKED-BY: X14.", "1"),
                 ("X14", "OPEN", "nothing", "3"))
    order, _u, _lb = RO.plan(rows)
    assert [r.seq for r in order] == ["X14", "L01"]
    assert _order_test_violations(rows) == []


def test_mentions_no_longer_set_the_head_of_the_order():
    """`unblock first` counts declared blockers only: five rows mentioned in
    prose no longer jump the queue."""
    rows = _rows(("X17", "OPEN", "nothing", "3"),
                 ("A01", "OPEN", "nothing", "1"),
                 ("Y07", "OPEN", "nothing. A lever after X17.", "2"))
    _by, _b, _live_b, unblocks = RO.analyse(rows)
    assert unblocks["X17"] == 0
    order, _u, _lb = RO.plan(rows)
    assert order[0].seq == "A01"


def test_the_docstring_carries_the_ruling_and_the_token():
    assert "R-CL902-2" in RO.blockers_of.__doc__
    assert RO.TOKEN == "BLOCKED-BY:"
    assert "6d451fde" in RO.blockers_of.__doc__


# ------------------------------------------------- plants on LIVE BYTES, a copy

live = pytest.mark.skipif(
    not REGISTER.exists(),
    reason="the vault is granted by --add-dir and is absent in this environment")


def _append(text, seq, extra):
    pairs = RO.split_lines(text)
    lines = [b for b, _e in pairs]
    _start, header, rows, idx = RO._parse_lines(lines)
    at = header.index("Blocked on")
    (i, row), = [(i, r) for i, r in zip(idx, rows) if r.seq == seq]
    lines[i] = RO._replace_cell(lines[i], at, row["Blocked on"] + extra)
    return "".join(b + e for b, (_o, e) in zip(lines, pairs))


def _first_and_last_free(rows):
    order, _u, live_b = RO.plan(rows)
    free = [r for r in order if not live_b[r.seq] and r.startable
            and RO._SEQ_RE.fullmatch(r.seq)]
    assert len(free) >= 2
    return free[0].seq, free[-1].seq


@live
def test_LIVE_BYTES_a_mention_appended_to_the_first_row_moves_nothing(tmp_path):
    """A2's plant of 2026-11-20 on a copy of the live register: before D,
    violations [('L01', 'G39')]. Now the mention declares nothing."""
    text = REGISTER.read_bytes().decode("utf-8")
    rows = RO.parse(REGISTER)[2]
    first, last = _first_and_last_free(rows)
    p = tmp_path / "open-items.md"
    p.write_bytes(_append(text, first, f" see {last}").encode("utf-8"))
    planted = RO.parse(p)[2]
    assert _order_test_violations(planted) == []
    assert RO._orders(planted) == RO._orders(rows)


@live
def test_LIVE_BYTES_the_token_appended_holds_the_row_behind_its_blocker(tmp_path):
    text = REGISTER.read_bytes().decode("utf-8")
    rows = RO.parse(REGISTER)[2]
    first, last = _first_and_last_free(rows)
    p = tmp_path / "open-items.md"
    p.write_bytes(_append(text, first, f" BLOCKED-BY: {last}.").encode("utf-8"))
    planted = RO.parse(p)[2]
    order, _u, live_b = RO.plan(planted)
    assert live_b[first] == {last}
    pos = {r.seq: i for i, r in enumerate(order)}
    assert pos[last] < pos[first]
    assert _order_test_violations(planted) == []
