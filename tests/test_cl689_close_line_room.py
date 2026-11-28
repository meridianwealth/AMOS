"""CL-689 (F140-CLOSE-COST, session A9, 2026-11-13): the close queue's record keeps the reason a close failed.

`close_queue.read_outcome` cut every failing check's line at 900 characters, and check G names its
pre-existing reds before the gates that BLOCK the close, so the record, `status` and the relay dropped
exactly the gates that failed it. Measured on the live record: 9 of 166 stored lines were cut, and
7 of the 7 cut G lines hid the blocking clause (research/R-CL689-close-line-room.md).

The plant builds the G line with the REAL `read_fold_gates`, in the shape of F142-20261112T103508Z-73
(ten gates RED at base and head, two blocking), so a change of G's wording cannot leave this test
reading a line G no longer writes."""
from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import release_gates as RG


def _red(budget=8670):
    return {"verdict": RG.RED, "budget_s": budget, "seconds": 812.4, "rc": 1, "why": "planted"}


def _g_line(n_named: int, n_blocks: int) -> str:
    named = [f"scripts/mc_cl{600 + i}_a_gate_red_before_the_fold.py" for i in range(n_named)]
    blocks = [f"scripts/mc_f{100 + i}_the_fold_broke_this.py" for i in range(n_blocks)]
    green = [f"scripts/mc_green_{i}.py" for i in range(20)]
    head = {g: _red() for g in named + blocks}
    head.update({g: {"verdict": RG.GREEN} for g in green})
    base = {g: _red() for g in named}
    base.update({g: {"verdict": RG.GREEN} for g in green + blocks})
    att = {g: {"verdict": HC.FOLD, "pairs": [{"commit": "0e571f0d" * 5, "at_parent": RG.GREEN,
                                                 "at_commit": RG.RED}]} for g in blocks}
    ok, why, _d = HC.read_fold_gates(named + blocks + green, head, base, {}, attribution=att)
    assert not ok
    return "  BAD G  " + why


def _out(line: str) -> str:
    return f"HANDOFF CHECK F142-X: FAIL\n  ok R fine\n{line}\nNOT CLOSED: F142-X\n"


def test_plant_the_blocking_gates_survive_on_the_record():
    """RED on HEAD: the stored G line ended inside the named list."""
    line = _g_line(n_named=10, n_blocks=2)
    assert len(line) > 900                        # the shape that was cut
    _w, kept = CQ.read_outcome(_out(line))
    g = next(k for k in kept if k.startswith("BAD G"))
    assert "the FOLD'S OWN regression" in g
    assert "scripts/mc_f100_the_fold_broke_this.py" in g and "scripts/mc_f101_the_fold_broke_this.py" in g


def test_twin_a_short_line_is_stored_as_written():
    """GREEN on HEAD and after: a line inside the room is kept byte for byte."""
    line = _g_line(n_named=1, n_blocks=1)
    assert len(line) < 900
    _w, kept = CQ.read_outcome(_out(line))
    assert line.strip() in kept


def test_a_line_past_the_room_says_it_was_cut():
    """A cut is never silent: the stored line names how much the output file still holds."""
    line = "  BAD T  " + "x" * (CQ.LINE_ROOM + 500)
    _w, kept = CQ.read_outcome(_out(line))
    t = next(k for k in kept if k.startswith("BAD T"))
    assert len(t) < len(line.strip()) and "characters more in the output file" in t
    assert t.startswith("BAD T  xxx")


def test_the_rerun_reader_still_reads_the_check_letter():
    """`rerun_eligible` reads the second word of each BAD line; a longer line must not move it."""
    _w, kept = CQ.read_outcome(_out(_g_line(n_named=10, n_blocks=2)))
    assert sorted({k.split()[1] for k in kept if k.startswith("BAD ")}) == ["G"]


def test_plant_g_names_its_blocking_gates_before_its_named_reds():
    """CL-689 part 2 (2026-11-16): G puts its decisive clause first, after the count.
    RED on 4016f166: the blocks came last, so any reader that keeps a line's head
    (a terminal, a relay preview, a cut without a tail) lost exactly them."""
    line = _g_line(n_named=160, n_blocks=3)
    assert len(line) > CQ.LINE_ROOM                  # past the room: the tail alone cannot hold the case
    head = line[:CQ.LINE_ROOM]
    for i in range(3):
        assert f"scripts/mc_f{100 + i}_the_fold_broke_this.py" in head
    assert line.index("the FOLD'S OWN regression") < line.index("RED before the fold, named")


def test_twin_a_line_with_no_blocking_gate_reads_as_before():
    """GREEN before and after: with nothing blocking, G's line is unchanged in order and passes."""
    named = [f"scripts/mc_cl{600 + i}_a_gate_red_before_the_fold.py" for i in range(3)]
    head = {g: _red() for g in named}
    head["scripts/mc_green_0.py"] = {"verdict": RG.GREEN}
    base = {g: _red() for g in named}
    base["scripts/mc_green_0.py"] = {"verdict": RG.GREEN}
    ok, why, _d = HC.read_fold_gates(list(head), head, base, {})
    assert ok and why.startswith("1 of 4 selected gate(s) pass at the fold's head; RED before the fold, named: ")
    assert "FOLD'S OWN" not in why
