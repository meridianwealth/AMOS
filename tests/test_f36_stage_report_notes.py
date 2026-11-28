"""F36-STAGE-REPORT-NOTES, CL-133: the ledger stager names work that travels
INSIDE existing addenda, not only under new headings.

research/R-F36-stage-report-notes.md; gate `scripts/mc_f36_stage_report_notes.py`.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance.ledger_stage import (PREAMBLE,
                                                   notes_in_existing_blocks,
                                                   prove_stageable)

REPO = Path(__file__).resolve().parents[1]


def _add(n, body="text", title=None):
    head = title or f"## Addendum {n} — title {n}"
    return f"{head}\n\n{body} {n}\n\nRULINGS: none\nFILES: `x.py`\n\n"


PRE = "# LEDGER\n\npreamble\n\n"
HEAD = PRE + "".join(_add(n) for n in range(500, 510))


def _under(text, n, note):
    """`text` with `note` inserted after addendum n's body line."""
    return text.replace(f"text {n}\n", f"text {n}\n{note}\n", 1)


def _counts(notes):
    return {b.number: (b.notes, b.corrections) for b in notes}


def test_a_peers_note_inside_a_closed_block_travels_and_is_named():
    """The defect: the heading report reads 0 while a peer's note rides along."""
    wt = _under(HEAD, 505, "*Dated note 2026-10-07:* a peer's words") + _add(510)
    v = prove_stageable(HEAD, wt, mine=(510,))
    assert v.ok, v.reasons
    assert v.travelling == ()                       # what the old report said
    assert _counts(v.travelling_notes) == {505: (1, 0)}


def test_the_logged_instance_1bf1784_reads_exactly():
    """CL-133's own commit: the committer's note under 626 and peers' work
    under 627 and 630 (two notes and the struck span they correct)."""
    show = lambda r: subprocess.run(["git", "show", f"{r}:MILESTONE_LEDGER.md"],
                                    cwd=REPO, capture_output=True).stdout.decode("utf-8")
    v = prove_stageable(show("1bf1784^"), show("1bf1784"), notes_under=(626,))
    assert v.ok and v.travelling == ()
    assert _counts(v.mine_notes) == {626: (19, 0)}
    assert _counts(v.travelling_notes) == {627: (1, 0), 630: (2, 1)}


def test_a_struck_correction_is_a_correction_and_a_dated_note_is_a_note():
    wt = HEAD.replace("text 503\n", "~~text 503~~ *(struck 2026-10-07: wrong)* "
                                    "right\n")
    wt = _under(wt, 504, "*Dated note 2026-10-07:* only new words")
    assert _counts(notes_in_existing_blocks(HEAD, wt)) == {503: (0, 1), 504: (1, 0)}


def test_a_block_the_caller_names_is_theirs_and_an_empty_claim_refuses():
    wt = _under(_under(HEAD, 502, "my note"), 507, "a peer's note")
    v = prove_stageable(HEAD, wt, notes_under=(502,))
    assert v.ok, v.reasons
    assert _counts(v.mine_notes) == {502: (1, 0)}
    assert _counts(v.travelling_notes) == {507: (1, 0)}
    v = prove_stageable(HEAD, wt, notes_under=(503,))
    assert not v.ok and v.missing_notes == (503,)


def test_moved_blocks_read_as_nothing_added():
    """The 05a29b9 shape: a histogram alignment reads moved text as added."""
    blocks = [_add(n) for n in range(500, 510)]
    blocks[2], blocks[7] = blocks[7], blocks[2]
    assert notes_in_existing_blocks(HEAD, PRE + "".join(blocks)) == ()


def test_a_heading_corrected_in_place_is_one_correction_under_its_new_number():
    """Line 34139's shape. `^## Addendum (\\d+)\\b` cannot see a struck heading,
    so without the split its block reads as lines under its neighbour."""
    wt = HEAD.replace("## Addendum 506 — title 506",
                      "## Addendum ~~506~~ 516 — title 506", 1)
    wt = _under(wt, 506, "a note under the renumbered block")
    assert _counts(notes_in_existing_blocks(HEAD, wt)) == {516: (1, 1)}


def test_the_real_renumbering_70ccc83_is_not_read_as_200_lines():
    show = lambda r: subprocess.run(["git", "show", f"{r}:MILESTONE_LEDGER.md"],
                                    cwd=REPO, capture_output=True).stdout.decode("utf-8")
    got = _counts(notes_in_existing_blocks(show("70ccc83^"), show("70ccc83")))
    assert got == {316: (8, 1)}


def test_alike_duplicate_copies_pair_with_their_own_originals():
    """Two blocks with the same number AND heading and near-identical bodies:
    file order paired a note's copy with the wrong original and invented the
    difference as notes (found by the gate's fresh seed, 3 of 3,000)."""
    a, b = _add(520, body="alpha"), _add(520, body="beta")
    head = HEAD + a + _add(521) + b
    wt = HEAD + b + _add(521) + a.replace("alpha 520\n", "alpha 520\na note\n")
    assert [(x.number, x.notes, x.corrections)
            for x in notes_in_existing_blocks(head, wt)] == [(520, 1, 0)]


def test_the_preamble_counts_as_a_block():
    wt = HEAD.replace("preamble\n", "preamble\na new preamble line\n", 1)
    assert _counts(notes_in_existing_blocks(HEAD, wt)) == {PREAMBLE: (1, 0)}


def test_a_new_addendum_is_never_reported_inside_a_block():
    wt = HEAD + _add(510) + _add(511)
    v = prove_stageable(HEAD, wt, mine=(511,))
    assert v.travelling_notes == () and [n for n, _ in v.travelling] == [510]


@pytest.mark.parametrize("crlf", [False, True])
def test_blank_lines_and_line_endings_are_not_notes(crlf):
    wt = _under(HEAD, 505, "\n\n")
    if crlf:
        wt = wt.replace("\n", "\r\n")
    assert notes_in_existing_blocks(HEAD, wt) == ()


def test_the_stager_prints_the_blocks_and_a_line_for_the_commit_message(capsys):
    import importlib.util
    spec = importlib.util.spec_from_file_location("stage_ledger",
                                                  REPO / "tools" / "stage_ledger.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    wt = _under(_under(HEAD, 502, "mine"), 507, "a peer's note")
    mod._report(prove_stageable(HEAD, wt, notes_under=(502,)))
    out = capsys.readouterr().out
    assert "TRAVELLING INSIDE EXISTING BLOCKS: 1 block — NAME THESE" in out
    assert "yours, inside a block: under addendum 502: 1 line" in out
    assert ("paste: Other sessions' text travels inside existing blocks: "
            "under addendum 507: 1 line.") in out
