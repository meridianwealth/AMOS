"""F192 / CL-736: a raw control byte in a text record, and the one rewrite that removes it.

The gap (research/R-F192-ledger-nul-byte.md): addendum 1241 committed ONE raw
0x00 byte into `MILESTONE_LEDGER.md` (3077a2e2, where the text meant to quote
the four characters of its escape). Measured 2026-11-19: from that line on,
GNU grep 3.0 prints only "Binary file matches", and ripgrep searching a
directory - the session Grep tool - stops at the byte and returns NO MATCH for
every addendum after it. Nothing on the commit route refused the byte, and the
ruled remedy (Hussain, "yes", ledger note under addendum 1255: rewrite it to
its escape, every other byte kept) was refused by the stager, which read the
rewritten line as a HEAD line lost.

Each plant below is RED on the parent of the fix; each has a GREEN twin on the
same path.
"""
from __future__ import annotations

import contextlib
import io
import os
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import ledger_stage as LSG
from adaptive_apex.governance import safe_commit as SC
from adaptive_apex.health.checkers import architecture as ARCH
from tools import safe_commit as TSC

DOC = "notes.md"
BASE = b"# record\r\n\r\nfirst entry\r\n\r\nsecond entry\n"
NUL_LINE = b'strip("\x00") already handled it.\r\n'
ESC_LINE = b'strip("\\x00") already handled it.\r\n'

LEDGER = "MILESTONE_LEDGER.md"


def _addendum(n: int, body: bytes) -> bytes:
    return (f"## Addendum {n} - a block\r\n\r\n".encode() + body
            + b"\r\nRULINGS: none.\r\n\r\nFILES. none.\r\n\r\n")


LEDGER_HEAD = b"# Ledger\r\n\r\n" + _addendum(1240, b"a line\r\n") \
    + _addendum(1241, b"- A NUL run was not red: " + NUL_LINE)


def git(d, *a):
    return subprocess.run(["git", *a], cwd=d, capture_output=True, text=True,
                          encoding="utf-8", env=git_env.scrubbed(), check=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    d = str(tmp_path / "r")
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
              ("config", "commit.gpgsign", "false")):
        git(d, *a)
    Path(d, DOC).write_bytes(BASE)
    Path(d, LEDGER).write_bytes(LEDGER_HEAD)
    Path(d, "plot.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "base")
    return d


def tool(d, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = TSC.main(["--claims", os.path.join(d, ".git", "claims.jsonl"),
                         "--session", "s1", *args], repo=d)
    return code, buf.getvalue()


def blob(d, data: bytes, name: str = "mine") -> str:
    f = os.path.join(d, ".git", name)
    Path(f).write_bytes(data)
    return f


def head_count(d) -> str:
    return git(d, "rev-list", "--count", "HEAD")


# ------------------------------------------------- (1) the route's guard --

def test_plant_a_raw_nul_added_to_a_text_record_is_refused(repo):
    """The 3077a2e2 shape: a line meant to quote the escape carries the byte."""
    f = blob(repo, BASE + NUL_LINE)
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"{DOC}={f}")
    assert code == 1, out
    assert "adds 1 raw control byte(s) (0x00 x1)" in out, out
    assert "--allow-control-byte" in out, out
    assert head_count(repo) == "1"                                   # nothing landed


def test_twin_the_same_line_with_its_escape_lands(repo):
    f = blob(repo, BASE + ESC_LINE)
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"{DOC}={f}")
    assert code == 0, out
    assert head_count(repo) == "2"


def test_plant_a_raw_backspace_in_a_python_raw_string_is_refused(repo):
    r"""The tests/test_strategy_library.py shape: r"\bS\d{3}\b" written with the
    byte 0x08 where the two characters backslash-b were meant."""
    Path(repo, "m.py").write_bytes(b'import re\nIDS = re.compile(r"\x08S\\d{3}\x08")\n')
    code, out = tool(repo, "-m", "x", "m.py")
    assert code == 1 and "0x08 x2" in out, out


def test_twin_the_backslash_b_text_lands(repo):
    Path(repo, "m.py").write_bytes(b'import re\nIDS = re.compile(r"\\bS\\d{3}\\b")\n')
    code, out = tool(repo, "-m", "x", "m.py")
    assert code == 0, out


def test_twin_a_byte_head_already_carries_is_inherited_not_refused(repo):
    """An append to a record that ALREADY holds the byte: this commit does not
    add it, so it is named and never refused (the census rule)."""
    Path(repo, DOC).write_bytes(BASE + NUL_LINE)
    git(repo, "add", DOC)
    git(repo, "commit", "-q", "-m", "an older byte")
    f = blob(repo, BASE + NUL_LINE + b"my line\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"{DOC}={f}")
    assert code == 0, out
    assert "already carries 1 raw control byte(s)" in out, out


def test_plant_a_named_control_byte_lands_and_says_so(repo):
    f = blob(repo, BASE + NUL_LINE)
    code, out = tool(repo, "-m", "fixture", "--base", "HEAD", "--blob", f"{DOC}={f}",
                     "--allow-control-byte", DOC)
    assert code == 0, out
    assert ("Acknowledged control byte(s), named with --allow-control-byte: "
            f"{DOC}") in git(repo, "log", "-1", "--format=%B")


def test_twin_a_binary_path_is_not_a_text_record(repo):
    Path(repo, "plot.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x07\x80")
    code, out = tool(repo, "-m", "x", "plot.png")
    assert code == 0, out


def test_control_byte_change_reads_bytes_and_skips_tab_cr_lf():
    assert SC.control_byte_change(DOC, b"a\tb\r\n", b"a\tb\r\nc\td\r\n") is None
    assert SC.control_byte_change("x.md", None, b"\x1b[31mred\x1b[0m\n").added == {0x1B: 2}
    assert SC.control_byte_change("x.md", b"\x07", b"\x07\x07").added == {0x07: 1}
    assert SC.control_byte_change("x.bin", b"", b"\x00") is None      # not a text suffix
    assert SC.control_byte_change("x.md", b"\x00\n", b"") is None     # a removal is never refused


# --------------------------- (2) the stager's one narrow allowance, (3) --

def test_plant_the_ruled_rewrite_passes_the_append_only_classifier():
    """RED on the parent: the escaped line read as a HEAD line LOST."""
    old = BASE.decode() + NUL_LINE.decode()
    new = BASE.decode() + ESC_LINE.decode()
    verdict, lost, corrected = ARCH.classify_text_change(old, new)
    assert (verdict, lost, corrected) == ("GREEN", [], 1)


def test_twin_the_byte_deleted_not_escaped_is_still_lost():
    old = BASE.decode() + NUL_LINE.decode()
    new = BASE.decode() + 'strip("") already handled it.\r\n'
    verdict, lost, _ = ARCH.classify_text_change(old, new)
    assert verdict == "RED" and lost


def test_twin_the_escape_with_any_other_change_is_still_lost():
    old = BASE.decode() + NUL_LINE.decode()
    new = BASE.decode() + 'strip("\\x00") had handled it.\r\n'
    verdict, lost, _ = ARCH.classify_text_change(old, new)
    assert verdict == "RED" and lost


def test_twin_a_line_with_no_control_byte_is_not_an_escape_rewrite():
    """A HEAD line holding the four characters already is not a candidate:
    the allowance reads a gone line that HAS a control byte, and nothing else."""
    assert ARCH.escaped_controls(['a "\\x00" b'], ['a "\\x00" b', "x"]) == []
    assert ARCH.escape_controls("a\x00b\x1fc\x7fd\te") == "a\\x00b\\x1fc\\x7fd\te"


def test_plant_the_stager_counts_the_rewrite_as_a_correction_not_a_note():
    head = LEDGER_HEAD.decode()
    new = head.replace(NUL_LINE.decode(), ESC_LINE.decode())
    v = LSG.prove_stageable(head, new, notes_under=[1241])
    assert v.ok, v.reasons
    assert [(b.number, b.notes, b.corrections) for b in v.mine_notes] == [(1241, 0, 1)]


def test_plant_the_ruled_rewrite_lands_through_the_route(repo):
    """(3) applied on the route: RED on the parent, which refused it as one
    HEAD line "not in the working tree and no struck correction keeps their words"."""
    Path(repo, LEDGER).write_bytes(LEDGER_HEAD.replace(NUL_LINE, ESC_LINE))
    code, out = tool(repo, "-m", "x", LEDGER, "--note-under", "1241")
    assert code == 0, out
    landed = subprocess.run(["git", "cat-file", "blob", f"HEAD:{LEDGER}"], cwd=repo,
                            capture_output=True, env=git_env.scratch_env(repo)).stdout
    assert landed == LEDGER_HEAD.replace(NUL_LINE, ESC_LINE)
    assert landed.count(b"\x00") == 0 and len(landed) == len(LEDGER_HEAD) + 3


def test_twin_deleting_the_ledger_line_is_still_refused(repo):
    Path(repo, LEDGER).write_bytes(LEDGER_HEAD.replace(NUL_LINE, b""))
    code, out = tool(repo, "-m", "x", LEDGER)
    assert code == 1 and "HEAD line(s) are not in the working tree" in out, out
