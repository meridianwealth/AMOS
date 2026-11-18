"""CL-852 (F21): `tools/fold_pending/note_under_addendum.py` ended every inserted
line with the WHOLE FILE's majority ending. The ledger at 40c5067e is 1,200
all-CRLF blocks, 38 all-LF and 12 mixed, and every block from 1304 to 1315 is LF
(the appenders write LF), so a note under any recent addendum landed as CRLF
lines in an LF block, and the commit route's own guard (`safe_commit.byte_change`,
CL-755) refused it as re-terminating kept lines.

The plants build the defect's shape on a small ledger and read the result with
the ROUTE's guard, not with a check of this module's own: the inserted note
must land with 0 re-terminated lines. The twins are the shapes that worked
before (a CRLF block in a CRLF ledger, an LF block in an LF ledger).
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from adaptive_apex.governance.safe_commit import byte_change

TOOL = Path(__file__).resolve().parents[1] / "tools" / "fold_pending" / "note_under_addendum.py"


def _tool():
    spec = importlib.util.spec_from_file_location("note_under_addendum_cl852", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T = _tool()

NOTE = "*Dated note, 2026-11-18:* the note.\n\nsecond paragraph\nRULINGS: none"


def _blocks(*ends):
    """A ledger of len(ends) addenda, block k written with line ending ends[k]."""
    out = ["# Ledger\r\n", "\r\n"]
    for k, e in enumerate(ends, start=1):
        out += [f"## Addendum {k} — block {k}{e}", e, f"body {k}{e}",
                f"RULINGS: none{e}", e]
    return "".join(out)


def _route(before: str, after: str):
    return byte_change(before.encode("utf-8"), after.encode("utf-8"))


def _inserted_ends(before: str, after: str, at: int, n: int):
    lines = after.split("\n")
    return {("\r\n" if l.endswith("\r") else "\n") for l in lines[at:at + n]}


# ---- plants: RED on the majority-ending build --------------------------------

def test_plant_note_under_an_LF_block_of_a_CRLF_ledger_lands_with_no_reterminated_line():
    before = _blocks("\r\n", "\r\n", "\r\n", "\n")       # the estate's shape: old CRLF, new LF
    after, at, n = T.build(before, NOTE, 4)
    ch = _route(before, after)
    assert ch.eol_lines == 0, ch.example
    assert _inserted_ends(before, after, at, n) == {"\n"}


def test_plant_note_under_a_CRLF_block_of_an_LF_ledger_lands_with_no_reterminated_line():
    before = _blocks("\n", "\n", "\n", "\r\n", "\n").replace("# Ledger\r\n\r\n", "# Ledger\n\n")
    after, at, n = T.build(before, NOTE, 4)
    assert _route(before, after).eol_lines == 0
    assert _inserted_ends(before, after, at, n) == {"\r\n"}


def test_guard_mixed_block_LF_body_CRLF_trailing_blanks_lands_clean():
    """One of the ledger's 12 mixed blocks: the body ends LF, the blank lines
    after it CRLF. The separating blank the tool inserts sits next to those."""
    before = ("# L\r\n\r\n## Addendum 1 — a\r\n\r\nbody\r\n\r\n"
              "## Addendum 2 — b\n\nbody two\nRULINGS: none\n\r\n\r\n"
              "## Addendum 3 — c\r\n\r\nbody\r\n")
    after, _at, _n = T.build(before, NOTE, 2)
    assert _route(before, after).eol_lines == 0


def test_plant_the_tool_refuses_a_result_the_route_would_refuse(monkeypatch):
    """Beyond the check: whatever the ending rule, the tool runs the route's
    own guard on what it built and writes nothing the route would refuse."""
    before = _blocks("\r\n", "\n")
    monkeypatch.setattr(T, "_eol_after", lambda lines, at: "\r\n")   # force the old wrong ending
    with pytest.raises(T.NoteRefused, match="re-terminat"):
        T.build(before, NOTE, 2)


# ---- twins: the shapes that worked before ----------------------------------------

def test_twin_CRLF_block_in_CRLF_ledger():
    before = _blocks("\r\n", "\r\n", "\r\n")
    after, at, n = T.build(before, NOTE, 2)
    assert _route(before, after).eol_lines == 0
    assert _inserted_ends(before, after, at, n) == {"\r\n"}


def test_twin_LF_block_in_LF_ledger_and_every_old_line_kept():
    before = _blocks("\n", "\n").replace("\r\n", "\n")
    after, at, n = T.build(before, NOTE, 1)
    assert _route(before, after).eol_lines == 0
    rest = [l for k, l in enumerate(after.split("\n")) if not at <= k < at + n]
    assert "\n".join(rest) == before
