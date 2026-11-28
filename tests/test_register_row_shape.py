r"""L08 `CR-ROW-SHAPE` (fault CL-107, ledger addendum 597) — a register row that
cannot be read correctly says so instead of serving a shifted value.

THE GAP THESE TESTS PIN, and how it was found. At L08's own station 2 the fold's
clustering listing printed two fault rows' **Register-row** cell as `δ̂` and
`window mean − p0`. Those rows (CL-76, CL-77) each read `**YES**` in
Needs-a-ruling, and the listing showed them as needing none, because every
column after a bare `|` was read from the wrong place. **The fault log's own
shape defeated the fold's station 4, in the direction of treating a required
ruling as not required.**

TWO DEFECTS, and the fix differs for each (measured:
`scripts/measure_register_row_shape.py`). Of nine mis-shaped rows, ONE (`CL-28`)
was correctly escaped as `\|` and still mis-parsed because `_cells` split on
every pipe — a PARSER defect, now fixed, 5 of its 10 columns were wrong. The
other eight carry a BARE `|`, which no reader can disambiguate — a ROW defect,
DECLARED rather than repaired, because the fold's line is *"You never write: a
fault row's existing words"*.

WHY REFUSE RATHER THAN REPAIR: RFC 9413 §4.1 — tolerating the variation is a
*"pathological feedback cycle"* whose errors *"become entrenched"*; §5.1,
"Virtuous Intolerance". The estate reached the same conclusion one level up, in
this module: `RegisterShapeChanged` exists because *"A parser that silently
finds nothing would report zero collisions and read as a pass."*
"""

from __future__ import annotations

from pathlib import Path

import pytest

from adaptive_apex.governance.id_registry import (
    MISSHAPED_ROWS, RowShapeUnknown, SITE_BY_KEY, build_index, _cells)


@pytest.fixture(scope="module")
def index():
    return build_index()


# --------------------------------------------------------- the escape is honoured
def test_an_escaped_pipe_is_one_cell():
    r"""`\|` is a literal pipe in a markdown table, not a separator."""
    assert _cells(r"| a | b\|c | d |") == ["a", "b|c", "d"]
    assert _cells("| a | b | c |") == ["a", "b", "c"]
    # a trailing escape at the very end of a cell
    assert _cells(r"| x | y\| | z |") == ["x", "y|", "z"]
    # the struck behaviour: a BARE pipe still splits, and must
    assert _cells("| a | b|c | d |") == ["a", "b", "c", "d"]


def test_the_row_that_was_correctly_escaped_now_reads(index):
    """CL-28 was right all along; the parser was wrong. 5 of its 10 columns
    read from the wrong place before this.

    ~~`assert cl28.cell("Status") == "OPEN"`~~ — struck 2026-10-08 by the
    F01 / L28 fold (ledger addendum 639 and the dated note under it; the
    failure was found by the `-86` session and reported across before this
    session's own final suite reached it). The CLAIM here is *"CL-28's columns
    are read from the right place"* and that claim is untouched; `"OPEN"` was
    a fixture value, and `Status` is the one cell in this table that **every
    fold of this row is supposed to rewrite** — so pinning it to a constant
    made this test break on the register's own lifecycle rather than on the
    parser. Not R3's forbidden act of moving a check to suit a build: the
    criterion is preserved and the replacement asserts it more directly. The
    two cells a fold does not touch stay pinned to their literals.

    **THE REPLACEMENT WAS PLANTED AGAINST, because a stricter-LOOKING
    assertion that cannot fail is the trap** (`-86`'s ask, and the right one).
    Planting the struck `_cells` — `line.strip().strip("|").split("|")`,
    honouring no escape — makes `shape_ok` read **False** and makes
    `cell("Status")` RAISE `RowShapeUnknown` (*"the row has 11 cells and its
    header declares 10"*), so both replacement assertions go red. And the
    symptom `_cells`' own docstring records — *"its `Status` read `—` where
    the row says `OPEN`"* — is caught by the first assertion directly: the
    `Register row` cell reads `—`, which starts with neither `OPEN` nor
    `~~OPEN~~`.

    **THE HONEST LIMIT, carried here rather than in a summary.** The plant
    catches these assertions through the PARSER'S REFUSAL, not through the
    inequality, because CL-107's fix made a torn row raise rather than
    mis-map. So what the inequality actually guards — a SILENT shift, where
    `shape_ok` is True and the column mapping is off by one — is not reachable
    by that plant and is unproven by it. It is checked at the value level
    instead: all five neighbouring cells are DISTINCT from `Status` today, so
    an off-by-one would be visible. **The case it would miss:** a neighbour
    whose own cell came to read `OPEN…`, which would let a shifted read pass
    the inequality. None does today (`Owner` 'eng', `Needs a ruling` 'no',
    `Register row` '—'), and if one ever did, the first assertion is what
    still holds.
    """
    cl28 = next(i for i in index.issuances if i.qualified == "CL-28")
    assert cl28.shape_ok, "CL-28 is correctly escaped and must read as shaped"
    assert cl28.cell("Owner") == "eng"
    assert cl28.cell("Needs a ruling") == "no"

    status = cl28.cell("Status")
    # it reads as a STATUS — either open, or struck and folded
    assert status.startswith("OPEN") or status.startswith("~~OPEN~~"), status
    # and it is NOT any neighbouring column's value, which is exactly what the
    # pre-CL-107 shifted read produced
    for other in ("Owner", "Needs a ruling", "Register row", "Why it matters",
                  "Evidence (measured / quoted)"):
        assert status != cl28.cell(other), (
            f"Status is reading {other}'s value — the columns are shifted")
    assert "CL-28" not in MISSHAPED_ROWS, "it needs no excuse"


# ----------------------------------------------------- a bare pipe is refused
def test_a_misshaped_row_refuses_every_cell(index):
    mis = [i for i in index.issuances if not i.shape_ok]
    assert mis, "the probe must fire before its zero is worth anything"
    for i in mis:
        site = SITE_BY_KEY[i.site_key]
        with pytest.raises(RowShapeUnknown) as e:
            i.cell(str(site.header[-1]))
        # the refusal names the row, both counts, and the remedy
        msg = str(e.value)
        assert i.qualified in msg and str(i.line) in msg
        assert str(len(site.header)) in msg and r"\|" in msg


def test_a_misshaped_row_is_still_IN_the_index_with_its_id(index):
    """Refusing to read a cell is not refusing to see the row. Dropping it
    would be worse: nothing would report it."""
    ids = {i.qualified for i in index.issuances}
    for q in MISSHAPED_ROWS:
        assert q in ids, f"{q} vanished from the index"


def test_a_well_formed_row_is_untouched(index):
    """The fix may not move a value in the rows that were already right."""
    ok = [i for i in index.issuances if i.shape_ok]
    assert len(ok) > 380, len(ok)
    for i in ok:
        site = SITE_BY_KEY.get(i.site_key)
        if site and site.header:
            i.cell(str(site.header[-1]))        # must not raise


# ------------------------------------------------------------- the ratchet
def test_the_declared_set_equals_what_the_registers_hold(index):
    """BOTH directions. A tenth mis-shaped row fails; so does an excuse for a
    row that is no longer mis-shaped — an excuse list that outlives its rows is
    how a real new fault gets absorbed."""
    live = {i.qualified for i in index.issuances if not i.shape_ok}
    declared = set(MISSHAPED_ROWS)
    assert live - declared == set(), (
        f"NEW mis-shaped row(s) {sorted(live - declared)}: a literal pipe "
        f"inside a cell must be written `\\|`. Fix the row rather than adding "
        f"it here.")
    assert declared - live == set(), (
        f"{sorted(declared - live)} are excused and are no longer mis-shaped — "
        f"remove them from MISSHAPED_ROWS; the set may only shrink.")


def test_the_live_register_has_no_misshaped_row(index):
    """The Seq table is what decides what to build; it must be readable."""
    live_site = next(s for s in SITE_BY_KEY.values()
                     if "the live register" in s.what)
    bad = [i.qualified for i in index.issuances
           if i.site_key == live_site.key and not i.shape_ok]
    assert bad == [], bad


def test_the_count_only_falls():
    """The ratchet, stated as a number so a session cannot quietly grow it.

    MEASURED 2026-10-06 from the registers: nine rows were mis-shaped, one of
    which (CL-28) the escape-aware parser repaired, leaving eight.
    """
    assert len(MISSHAPED_ROWS) <= 8, (
        f"{len(MISSHAPED_ROWS)} rows excused against a baseline of 8")


def test_the_fold_cannot_read_a_ruling_off_a_misshaped_row(index):
    """The demonstrated harm, held as a test.

    ~~CL-76 and CL-77 each read `**YES**` in Needs-a-ruling.~~ Station 4's rule
    is that no cluster is researched around an un-ruled premise; a tool that
    returned a SHIFTED value off a mis-shaped row would make that rule
    unenforceable. It must raise.

    *Re-pointed 2026-10-09 by F46 (CL-161, addendum 669), by function
    identity, and stated in that addendum because this is a check.* Its premise
    was that CL-76 and CL-77 are mis-shaped; their content pipes are now
    escaped (R-F46-2), and `test_the_declared_set_equals_what_the_registers_hold`
    below says in its own words *"remove them from MISSHAPED_ROWS; the set may
    only shrink"*. The refusal is kept, on a PLANTED bare-pipe row read through
    the real parser; and the two rows are asserted to read their TRUE ruling
    cells — CL-77's `no — BOTH RULED`, the value its bare pipes hid from every
    tool (the struck sentence above was itself a misreading of it).
    """
    site = next(s for s in SITE_BY_KEY.values() if "the fault log" in s.what)
    header = "| " + " | ".join(site.header) + " |"
    rule = "|" + "---|" * len(site.header)
    planted = ("| **CL-900** | a fault | `x.py` | today, |ρ₁| > 0.2 | measured | why | eng "
               "| **YES** | — | OPEN |")
    from adaptive_apex.governance.id_registry import _parse_table_site
    row = _parse_table_site("\n".join([header, rule, planted]), site)[0]
    assert not row.shape_ok
    with pytest.raises(RowShapeUnknown):
        row.cell("Needs a ruling")
    got = {q: next(i for i in index.issuances if i.qualified == q).cell("Needs a ruling")
           for q in ("CL-76", "CL-77")}
    assert got["CL-76"].startswith("**YES**"), got["CL-76"][:60]
    assert got["CL-77"].startswith("no — BOTH RULED"), got["CL-77"][:60]


def test_the_raw_rows_really_do_say_yes():
    """And the value a human can read is what the test above protects.

    Read from the file, not through the parser — the parser is the thing that
    cannot read it.
    """
    site = next(s for s in SITE_BY_KEY.values() if "the fault log" in s.what)
    from adaptive_apex.governance.vault_path import vault_file
    path = vault_file("05-build", site.register)
    if not path.is_file():                      # pragma: no cover
        pytest.skip("the vault is not mounted in this environment")
    text = path.read_text(encoding="utf-8")
    for q in ("CL-76", "CL-77"):
        line = next(l for l in text.split("\n")
                    if l.startswith(f"| **{q}** |"))
        assert "**YES**" in line, q

# ------------------------------------------- the blast radius, found by the suite
# L08's own measurement said 28 call sites read a cell BY NAME and would inherit
# the shift. The build shipped the refusal WITHOUT auditing them, and the
# full-suite run turned `tests/test_done_index.py` from 4 known failures into 5
# ERRORS: `done_index` reads `cell("Status")` over every issuance, so the five
# mis-shaped rows in `retired-items.md` made the tool that answers "what is
# BUILT" raise instead of answer. These two pin the repair.


@pytest.fixture(scope="module")
def done_verdicts():
    from adaptive_apex.governance.done_index import build_done_index
    return build_done_index()


def test_the_done_index_grades_every_row_it_can_and_names_the_rest(done_verdicts):
    """The refusal must reach the READER as a verdict, not as an exception.

    A tool that answers "what is BUILT" is useless if one mis-shaped row three
    registers away makes it raise. The row is reported, by name, as one this
    tool cannot grade.
    """
    from adaptive_apex.governance.done_index import ROW_UNREADABLE, unreadable

    named = {v.item for v in unreadable(done_verdicts)}
    assert named, "the probe must fire before its zero is worth anything"
    # exactly the declared set, restricted to rows this index actually walks
    walked = {v.item for v in done_verdicts}
    assert named == set(MISSHAPED_ROWS) & walked, named
    for v in unreadable(done_verdicts):
        assert v.state == ROW_UNREADABLE
        assert "NOTHING was read" in v.why
        assert v.register and v.line, v.item


def test_an_unreadable_row_is_not_reported_as_unclaimed(done_verdicts):
    """The distinction that is the whole point of a fifth state.

    `NOT-CLAIMED` asserts the row's status carries no BUILT token. On a
    mis-shaped row nothing was read, so saying that would be the shifted value
    in a different costume: a verdict presented as a reading when there was no
    reading. It must be neither NOT-CLAIMED nor counted among the claims.
    """
    from adaptive_apex.governance.done_index import (
        NOT_CLAIMED, ROW_UNREADABLE, claimed, false_dones, unreadable)

    for v in unreadable(done_verdicts):
        assert v.state != NOT_CLAIMED
        assert v.claimed_on is None and v.files == () and v.commit is None

    graded = {v.item for v in claimed(done_verdicts)}
    assert graded.isdisjoint({v.item for v in unreadable(done_verdicts)})
    # and it may never be smuggled into the one state that causes damage
    assert all(v.state != ROW_UNREADABLE for v in false_dones(done_verdicts))
