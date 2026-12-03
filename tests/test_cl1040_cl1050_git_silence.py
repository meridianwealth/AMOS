"""F22 / CL-1040 and CL-1050 (session A5): the done index reads git's SILENCE as
git's silence, and a Status cell's BUILT date with a status word between.

CL-1040: under load a git call that timed out or failed returned "", and an
empty answer read as "no commit ever held this file": a tracked, clean file
graded CLAIMED-UNCOMMITTED (`test_a_misdated_claim_is_refused_with_the_surviving_commit_named`
red at random). The failed answer was also CACHED (`_TREE_CACHE`, the blame
cache), so every later row of the same index read it too. Now a row whose
grading met a git call that did not answer reads GIT-UNANSWERED, never a
refusal, and a failed answer is never cached.

CL-1050: `BUILT_DATE` read a date only directly after BUILT, so
"BUILT PROVISIONAL 2026-12-03" read as an undated claim (three shared reds,
CL-729, L10, CL-813).

Plants are RED on the code before this build; twins hold on both.
research/R-CL1040-CL1050-git-silence.md.
"""
from __future__ import annotations

import subprocess

import pytest

from adaptive_apex.governance import done_index as DI
from adaptive_apex.governance.citation_check import ledger_text
from tests.test_done_index import _CL101_FILE, _plant

pytestmark = pytest.mark.skipif(
    not DI.REPO_ROOT.joinpath(".git").exists(), reason="needs this repository's git")

_REAL_RUN = subprocess.run


def _silence(monkeypatch, when):
    """Every git call for which `when(args)` holds raises a timeout, as a loaded
    machine's 30 s limit does; every other call runs for real."""
    def fake(cmd, *a, **kw):
        if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "git" and when(list(cmd)):
            raise subprocess.TimeoutExpired(cmd, kw.get("timeout", 30))
        return _REAL_RUN(cmd, *a, **kw)
    monkeypatch.setattr(subprocess, "run", fake)


@pytest.fixture()
def ledger():
    return ledger_text()


@pytest.fixture()
def clean(monkeypatch):
    """Fresh in-memory caches, and the disk blame cache off (CL-1024's cache
    would serve a clean answer and hide what the in-memory one kept)."""
    monkeypatch.setenv(DI.BLAME_CACHE_ENV, "off")
    DI._clear_caches()
    yield
    DI._clear_caches()


def _row(status="BUILT 2026-10-03", local="981"):
    return _plant(status, _CL101_FILE, local)


# ---------------------------------------------------------------- CL-1040 plants

def test_plant_git_silent_everywhere_never_reads_held_by_no_commit(monkeypatch, ledger, clean):
    """RED plant, the logged red: every git call times out. Before, the tracked
    file read "held by NO commit" (CLAIMED-UNCOMMITTED)."""
    _silence(monkeypatch, lambda c: True)
    v = DI.verify_item(_row(), ledger)
    assert "held by NO commit" not in v.why, v.why
    assert v.state == DI.GIT_UNANSWERED, (v.state, v.why)


def test_plant_only_the_tree_and_history_reads_fail(monkeypatch, ledger, clean):
    """RED plant: ls-tree and the one history read fail, the rest answers. The
    never-held question had no answer, so no refusal may rest on it."""
    _silence(monkeypatch, lambda c: c[1:2] == ["ls-tree"] or (c[1:2] == ["log"] and "--name-only" in c))
    v = DI.verify_item(_row(), ledger)
    assert v.state == DI.GIT_UNANSWERED, (v.state, v.why)
    assert "did not answer" in v.why


def test_plant_a_silent_blame_is_not_read_as_no_surviving_line(monkeypatch, ledger, clean):
    """RED plant: only `git blame` times out. Before, every commit read as
    leaving no line (CL-101's refusal) on a file whose lines are all there."""
    _silence(monkeypatch, lambda c: c[1:2] == ["blame"])
    v = DI.verify_item(_row(), ledger)
    assert v.state == DI.GIT_UNANSWERED, (v.state, v.why)


def test_plant_a_failed_answer_is_not_cached_for_the_next_row(monkeypatch, ledger, clean):
    """RED plant: git is silent for the first row only. The second row, graded
    in the same index once git answers, must read exactly as a clean index
    reads it. Before, the empty blame and the empty commit id were cached."""
    row = _row("BUILT 2026-10-05", "980")
    expected = DI.verify_item(row, ledger)
    assert expected.state == DI.BUILT_AND_VERIFIED, expected.why   # the clean reading this plant needs
    DI._clear_caches()
    _silence(monkeypatch, lambda c: c[1:2] in (["blame"], ["rev-parse"]))
    DI.verify_item(row, ledger)
    monkeypatch.setattr(subprocess, "run", _REAL_RUN)
    again = DI.verify_item(row, ledger)
    assert (again.state, again.commit) == (expected.state, expected.commit), (again.why, expected.why)


def test_plant_the_tool_prints_the_unanswered_count(monkeypatch, capsys):
    """RED plant: the tally names the new state, never omits it (CL-107's rule)."""
    import tools.done_index as T
    v = DI.DoneVerdict("REG-1", DI.GIT_UNANSWERED, None, (), (), None, "git did not answer", "open-items.md", 1)
    monkeypatch.setattr(T, "build_done_index", lambda: (v,))
    T.main([])
    out = capsys.readouterr().out
    assert DI.GIT_UNANSWERED in out and "REG-1" in out


# ---------------------------------------------------------------- CL-1040 twins

def test_twin_the_same_row_with_git_answering_keeps_its_verdict(ledger, clean):
    """GREEN twin: git answers, so the misdated claim is refused, the surviving
    commit named, exactly as test_done_index pins it."""
    v = DI.verify_item(_row(), ledger)
    assert v.state == DI.CLAIMED_NOT_VERIFIED, v.why
    assert "948fce9" in v.why and "mis-dated" in v.why


def test_twin_a_file_no_commit_ever_held_still_reads_never_held(ledger, clean):
    """GREEN twin: when git ANSWERS that no commit holds a file, the refusal
    stands (CL-160's replay at b457bcc)."""
    row = _plant("BUILT 2026-10-08", "`adaptive_apex/series/trusted_series.py`", "982")
    v = DI.verify_item(row, ledger, rev="b457bcc")
    assert v.state == DI.CLAIMED_NOT_VERIFIED, v.why
    assert "held by NO commit" in v.why


def test_twin_an_unanswered_row_is_listed_and_is_not_a_false_done():
    """GREEN twin of the accessors: the state is excluded from claimed() and
    false_dones() as ROW-UNREADABLE is, and listed by unanswered()."""
    v = DI.DoneVerdict("REG-1", DI.GIT_UNANSWERED, None, (), (), None, "", "open-items.md", 1)
    assert DI.unanswered((v,)) == (v,)
    assert DI.claimed((v,)) == () and DI.false_dones((v,)) == ()


# ---------------------------------------------------------------- CL-1050

@pytest.mark.parametrize("status,date", [
    ("BUILT PROVISIONAL 2026-12-03", "2026-12-03"),
    ("**BUILT PROVISIONAL 2026-12-03** (R-CL1015-1)", "2026-12-03"),
    ("BUILT PROVISIONAL, 2026-12-03", "2026-12-03"),
])
def test_plant_a_status_word_between_built_and_its_date_is_read(status, date):
    """RED plant: the form three builders wrote on 2026-12-02/03."""
    m = DI.BUILT_DATE.search(status)
    assert m and m.group(1) == date, status


@pytest.mark.parametrize("status,date", [
    ("BUILT 2026-12-03", "2026-12-03"),
    ("✅ **BUILT 2026-09-24**", "2026-09-24"),
    ("BUILT 2026-12-03, PROVISIONAL", "2026-12-03"),
    ("BUILT, PROVISIONAL", None),
    ("BUILT by A5 on 2026-12-03", None),
])
def test_twin_the_old_forms_read_as_before(status, date):
    """GREEN twin: the forms read before read the same; a prose word between is
    still not a date's status word."""
    m = DI.BUILT_DATE.search(status)
    assert (m.group(1) if m else None) == date, status
