r"""F242 / CL-902 — a DECLARED CYCLE in the register is NAMED, never broken silently.

Two live rows whose `Blocked on` cells name each other cannot both come after
their blocker. `tools/register_order.py` `plan` used to break such a pair with
no word: by its sort key when the cells open with a not-blocked literal (the
L28 and L32 pair of 2026-11-20), and by `Seq` order otherwise, under a comment
that said the rows were "held by something outside the declared graph". The
only signal was the order test failing with "L28 is ordered before its live
blocker L32", which names a symptom and sends the reader to the generator.

What is pinned here:

  * `declared_cycles` names every knot of live rows that wait on each other,
    whatever the cells' opening literal says;
  * `--check` PRINTS the cycle, and the plan prints it. Its EXIT answers only
    whether the column is current: 0 on a cycle with a current column, 1 on a
    stale one (R-CL902-1 option ii, PROVISIONAL 2026-11-20, built under
    Hussain's direction of ledger 0766b79b and awaiting his review;
    `research/R-CL902-1-check-on-cycle-ask.md`). Until then it read 1 on any
    cycle, which made the anti-drift pin prescribe a `--write` that cannot cure
    it. A cycle reads red in the order test and in
    `test_the_LIVE_register_declares_no_cycle`, rows named;
  * the ORDER ITSELF DOES NOT MOVE: this build names, it does not re-order.
    Which row a named blocker holds is CL-902's other half and is Hussain's.

The plants on LIVE BYTES run on a COPY of the vault register in `tmp_path`.
Nothing here writes the vault.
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


def _paths(rows):
    return [c.path for c in RO.declared_cycles(rows)]


# ------------------------------------------------------------ the mechanism

def test_a_two_row_cycle_is_NAMED():
    rows = _rows(("A01", "OPEN", "A02"), ("A02", "OPEN", "A01"),
                 ("A03", "OPEN", "A01"))
    assert _paths(rows) == [["A01", "A02"]]


def test_TWIN_one_direction_only_is_not_a_cycle():
    rows = _rows(("A01", "OPEN", "A02"), ("A02", "OPEN", "nothing"),
                 ("A03", "OPEN", "A01"))
    assert RO.declared_cycles(rows) == []


def test_a_cycle_between_cells_that_OPEN_with_a_not_blocked_literal_is_named():
    """The L28 and L32 shape of 2026-11-20: both cells said nothing blocks the
    row and then named the other. `ready` lets both into the frontier, so the
    fallback never fires and nothing was ever printed."""
    # Reworded 2026-11-20 (R-CL902-2 option D, ratified, ledger 6d451fde): a
    # not-blocked cell DECLARES a blocker only with the token, so the knot is
    # written with it. The prose pair of 2026-11-20 is now no knot at all:
    # `test_a_PROSE_mention_pair_in_not_blocked_cells_is_NO_cycle_under_D`.
    rows = _rows(("L28", "OPEN", "nothing blocks it. BLOCKED-BY: L32."),
                 ("L32", "OPEN", "nothing. BLOCKED-BY: L28."))
    assert all(r.startable for r in rows)
    assert _paths(rows) == [["L28", "L32"]]


def test_a_three_row_cycle_is_named_in_waits_on_order():
    rows = _rows(("A01", "OPEN", "A03"), ("A02", "OPEN", "A01"),
                 ("A03", "OPEN", "A02"))
    assert _paths(rows) == [["A01", "A03", "A02"]]


def test_a_SETTLED_row_in_the_loop_breaks_it():
    """A finished blocker holds nothing, so the loop is not a cycle."""
    rows = _rows(("A01", "OPEN", "A02"), ("A02", "BUILT", "A01"))
    assert rows[1].settled
    assert RO.declared_cycles(rows) == []


def test_a_row_naming_ITSELF_is_not_a_cycle():
    rows = _rows(("A01", "OPEN", "A01 part two"), ("A02", "OPEN", "nothing"))
    assert RO.declared_cycles(rows) == []


def test_two_separate_knots_are_both_named_in_Seq_order():
    rows = _rows(("B01", "OPEN", "B02"), ("B02", "OPEN", "B01"),
                 ("A01", "OPEN", "A02"), ("A02", "OPEN", "A01"))
    assert _paths(rows) == [["A01", "A02"], ["B01", "B02"]]


def test_a_knot_larger_than_its_shortest_cycle_lists_every_member():
    """A01 and A02 name each other and A03 sits on a longer loop through both:
    the path printed is the shortest one, and no member is dropped."""
    rows = _rows(("A01", "OPEN", "A02"), ("A02", "OPEN", "A01 and A03"),
                 ("A03", "OPEN", "A01"))
    (cycle,) = RO.declared_cycles(rows)
    assert cycle.path == ["A01", "A02"]
    assert cycle.members == ["A01", "A02", "A03"]


def test_the_cycle_is_named_from_a_qualified_id_as_well_as_a_Seq():
    rows = _rows(("A01", "OPEN", "ID-A02"), ("A02", "OPEN", "ID-A01"))
    assert _paths(rows) == [["A01", "A02"]]


def test_naming_a_cycle_does_NOT_move_the_order():
    """This build names. The order a cycle gets is what it got before: `Seq`
    order where the cells are blocked, the sort key where they are not."""
    blocked = _rows(("A02", "OPEN", "A01"), ("A01", "OPEN", "A02"),
                    ("A03", "OPEN", "nothing", "1"))
    order, _u, _lb = RO.plan(blocked)
    assert [r.seq for r in order] == ["A03", "A01", "A02"]


def test_an_EMPTY_frontier_is_always_a_declared_cycle():
    """`plan`'s fallback fires only when every remaining row waits on another
    remaining row, and a finite graph in that state has a cycle. So the old
    comment ("held by something outside the declared graph") was never true:
    a row held by something it does not name has no declared blocker at all
    and is ready."""
    rows = _rows(("A01", "OPEN", "A02"), ("A02", "OPEN", "A01"),
                 ("A03", "OPEN", "held by a vendor we never name"))
    _by, _b, live, _u = RO.analyse(rows)
    stuck = [r for r in rows if not RO.ready(r, live)]
    assert [r.seq for r in stuck] == ["A01", "A02"]
    assert {s for c in RO.declared_cycles(rows) for s in c.members} == {
        "A01", "A02"}


def test_the_message_says_who_waits_on_whom_and_what_to_do():
    rows = _rows(("L28", "OPEN", "nothing. BLOCKED-BY: L32."),
                 ("L32", "OPEN", "nothing. BLOCKED-BY: L28."))
    text = "\n".join(RO.cycle_lines(RO.declared_cycles(rows)))
    assert "L28 -> L32 -> L28" in text
    assert "Blocked on" in text


# ------------------------------------------- the surfaces, on a small register

def _file(tmp_path, *specs):
    text = "\n".join(["# Register", "", HEAD, RULE]
                     + [_row(*s) for s in specs] + ["", "tail"]) + "\n"
    new, _changed = RO.plan_write(text)
    p = tmp_path / "r.md"
    p.write_bytes(new.encode("utf-8"))
    return p


def test_check_reads_OK_on_a_cycle_with_a_current_column_and_prints_it(
        tmp_path, capsys):
    """R-CL902-1 option ii (PROVISIONAL 2026-11-20). The exit answers one
    question, is the column current; the cycle is SAID, and reads red in the
    order test and the live no-cycle test. Read 1 before: the anti-drift pin
    then told its reader to re-run `--write`, which cures nothing."""
    p = _file(tmp_path, ("A01", "OPEN", "A02"), ("A02", "OPEN", "A01"))
    assert RO.check_column(p) == 0
    out = capsys.readouterr().out
    assert "CYCLE" in out and "A01 -> A02 -> A01" in out
    assert "STALE" not in out, "the column is current; only the cycle is wrong"


def test_TWIN_check_reads_STALE_on_a_cycle_with_a_stale_column(
        tmp_path, capsys):
    """The twin: a cycle does not HIDE a stale column. Same knot, one Order
    cell wrong: the exit is 1 and both the stale row and the cycle are said."""
    p = _file(tmp_path, ("A01", "OPEN", "A02"), ("A02", "OPEN", "A01"),
              ("A03", "OPEN", "nothing"))
    text = p.read_bytes().decode("utf-8")
    pairs = RO.split_lines(text)
    lines = [b for b, _e in pairs]
    _s, header, rows, idx = RO._parse_lines(lines)
    (i,) = [i for i, r in zip(idx, rows) if r.seq == "A03"]
    lines[i] = RO._replace_cell(lines[i], header.index(RO.ORDER_COL), "99")
    p.write_bytes("".join(b + e for b, (_o, e) in zip(lines, pairs))
                  .encode("utf-8"))
    assert RO.check_column(p) == 1
    out = capsys.readouterr().out
    assert "STALE" in out and "A03" in out
    assert "A01 -> A02 -> A01" in out


def test_TWIN_check_reads_OK_with_no_cycle(tmp_path, capsys):
    p = _file(tmp_path, ("A01", "OPEN", "A02"), ("A02", "OPEN", "nothing"))
    assert RO.check_column(p) == 0
    assert "CYCLE" not in capsys.readouterr().out


def test_the_plan_prints_the_cycle(tmp_path, capsys):
    p = _file(tmp_path, ("A01", "OPEN", "A02"), ("A02", "OPEN", "A01"))
    assert RO.report_plan(p) == 0
    assert "A01 -> A02 -> A01" in capsys.readouterr().out


def test_a_write_still_writes_and_says_the_cycle(tmp_path, capsys):
    """`--write` is not refused: the column is still the computed order, and a
    refusal would leave it stale as well as knotted. It says the cycle."""
    p = _file(tmp_path, ("A01", "OPEN", "A02"), ("A02", "OPEN", "A01"))
    assert RO.write_column(p, lock=tmp_path / "door.md.lock") == 0
    assert "A01 -> A02 -> A01" in capsys.readouterr().out


# ------------------------------------------------- plants on LIVE BYTES, a copy

live = pytest.mark.skipif(
    not REGISTER.exists(),
    reason="the vault is granted by --add-dir and is absent in this environment")


def _append_to_blocked_cell(text, seq, extra):
    """The register text with `extra` appended to row `seq`'s `Blocked on`
    cell: that cell's bytes only, every other line and every ending kept."""
    pairs = RO.split_lines(text)
    lines = [b for b, _e in pairs]
    _start, header, rows, idx = RO._parse_lines(lines)
    at = header.index("Blocked on")
    (i, row), = [(i, r) for i, r in zip(idx, rows) if r.seq == seq]
    lines[i] = RO._replace_cell(lines[i], at, row["Blocked on"] + extra)
    return "".join(b + e for b, (_o, e) in zip(lines, pairs))


def _two_free_live_rows(text):
    """Two live rows that declare no live blocker, first by `Seq`. Neither
    reaches the other, so one appended name is a twin and two are a cycle."""
    rows = RO._parse_lines([b for b, _e in RO.split_lines(text)])[2]
    _by, _b, live_blockers, _u = RO.analyse(rows)
    # A handle the tool's own Seq pattern cannot read (D9, H2 and Z3 on
    # 2026-11-20) is never a declared blocker, so it cannot carry the plant.
    free = sorted(r.seq for r in rows
                  if not r.settled and not live_blockers[r.seq]
                  and RO._SEQ_RE.fullmatch(r.seq))
    assert len(free) >= 2, "the live register has fewer than two free rows"
    return free[0], free[1]


@live
def test_LIVE_BYTES_a_planted_two_row_cycle_is_named_and_check_reads_ok(
        tmp_path, capsys):
    """On live bytes: the planted knot is named, the order test's own reading
    is red on it, and `--check` (column regenerated, so current) reads 0 while
    printing it (R-CL902-1 option ii, PROVISIONAL)."""
    text = REGISTER.read_bytes().decode("utf-8")
    a, b = _two_free_live_rows(text)
    planted = _append_to_blocked_cell(
        _append_to_blocked_cell(text, a, f" BLOCKED-BY: {b}."), b,
        f" BLOCKED-BY: {a}.")   # the token: a mention declares nothing (D)
    p = tmp_path / "open-items.md"
    p.write_bytes(planted.encode("utf-8"))
    rows = RO.parse(p)[2]
    assert [a, b] in _paths(rows)
    assert RO.write_column(p, lock=tmp_path / "door.md.lock") == 0
    rows = RO.parse(p)[2]
    order, _u, live_blockers = RO.plan(rows)
    pos = {r.seq: i for i, r in enumerate(order)}
    assert any(not pos[x] < pos[r.seq] for r in order
               for x in live_blockers[r.seq] if x in pos), (
        "the order test must read red on the knot: that is where a cycle fails")
    capsys.readouterr()
    assert RO.check_column(p) == 0
    assert f"{a} -> {b} -> {a}" in capsys.readouterr().out


@live
def test_LIVE_BYTES_TWIN_one_planted_name_is_no_cycle_and_reads_ok(
        tmp_path, capsys):
    text = REGISTER.read_bytes().decode("utf-8")
    a, b = _two_free_live_rows(text)
    before = _paths(RO._parse_lines(
        [x for x, _e in RO.split_lines(text)])[2])
    p = tmp_path / "open-items.md"
    p.write_bytes(_append_to_blocked_cell(text, a, f" BLOCKED-BY: {b}.")
                  .encode("utf-8"))
    assert _paths(RO.parse(p)[2]) == before, "one name must add no cycle"
    assert RO.write_column(p, lock=tmp_path / "door.md.lock") == 0
    capsys.readouterr()
    assert RO.check_column(p) == 0   # a current column, cycle or not (R-CL902-1)
    assert f"{a} -> {b}" not in capsys.readouterr().out


@live
def test_the_LIVE_register_declares_no_cycle():
    """A LIVE-STATE check: red here is a register cell to reword, never a
    generator bug. The message names the rows."""
    cycles = RO.declared_cycles(RO.parse(REGISTER)[2])
    assert not cycles, "\n".join(RO.cycle_lines(cycles))


# ------------------------------------------- against an independent oracle

def _oracle_knots(rows):
    """The knots by plain reachability: two live rows share a knot when each
    reaches the other. Cubic, obviously right, and shares no code with the
    tool's Tarjan pass."""
    _by, _b, live_blockers, _u = RO.analyse(rows)
    live = [r.seq for r in rows if not r.settled]
    reach = {s: set(live_blockers[s]) for s in live}
    for k in live:
        for i in live:
            if k in reach[i]:
                reach[i] |= reach[k]
    knots = {frozenset(t for t in live if s in reach[t] and t in reach[s])
             for s in live if s in reach[s]}
    return sorted(sorted(k) for k in knots)


def random_register(rng, n=14, edges=12, settled=0.2, startable=0.5):
    """`n` rows with `edges` random named blockers, some rows settled and
    some cells opening with a not-blocked literal."""
    seqs = [f"R{i:02d}" for i in range(n)]
    named = {s: set() for s in seqs}
    for _ in range(edges):
        a, b = rng.sample(seqs, 2)
        named[a].add(b)
    specs = []
    for s in seqs:
        words = " and ".join(sorted(named[s]))
        if rng.random() < startable or not words:
            # a not-blocked cell declares with the token (R-CL902-2, D)
            cell = ("nothing. BLOCKED-BY: " + words + ".") if words else "nothing"
        else:
            cell = words
        specs.append((s, "BUILT" if rng.random() < settled else "OPEN", cell))
    return _rows(*specs)


@pytest.mark.parametrize("seed", [20261120, 902, 242])
def test_the_knots_match_plain_reachability_on_random_registers(seed):
    import random
    rng = random.Random(seed)
    seen_knot = seen_clean = 0
    for _ in range(300):
        rows = random_register(rng, edges=rng.randrange(0, 22))
        cycles = RO.declared_cycles(rows)
        assert [c.members for c in cycles] == _oracle_knots(rows)
        _by, _b, live_blockers, _u = RO.analyse(rows)
        for c in cycles:
            # The printed path is a real loop: each row names the next.
            for a, b in zip(c.path, c.path[1:] + c.path[:1]):
                assert b in live_blockers[a], (c.path, a, b)
            assert c.path[0] == c.members[0] and set(c.path) <= set(c.members)
        seen_knot += bool(cycles)
        seen_clean += not cycles
    assert seen_knot >= 30 and seen_clean >= 30, (seen_knot, seen_clean)


def test_a_PROSE_mention_pair_in_not_blocked_cells_is_NO_cycle_under_D():
    """The L28 and L32 bytes of 2026-11-20: both cells opened "nothing" and
    named the other in prose. Under the ratified rule (R-CL902-2 option D,
    ledger 6d451fde) a not-blocked cell's prose declares nothing, so there is
    no edge, no knot, and the order test has nothing to fail on."""
    rows = _rows(("L28", "OPEN", "nothing blocks it. Named and NOT done: L32"),
                 ("L32", "OPEN", "nothing. See L28"))
    assert RO.declared_cycles(rows) == []
    _by, _b, live, _u = RO.analyse(rows)
    assert live["L28"] == set() and live["L32"] == set()
