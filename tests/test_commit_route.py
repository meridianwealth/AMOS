"""The commit route made VISIBLE (2026-10-09; ruling 3 under ledger addendum 665;
`research/R-SITTING-K4-AND-COMMIT-ROUTE.md`).

`tools/safe_commit.py` stamps every commit it lands with `Commit-Route: safe_commit`
at the start of the trailer block; `adaptive_apex/health/commit_route.py` reads
the branch and names every commit since the route's adoption that lacks it; and
`tools/safe_commit.py` runs the ledger stager's proof on the exact ledger bytes it
commits, so the ledger needs no other route. Every rule is planted both ways, in
THROWAWAY repositories only; nothing here reads the live branch.
"""
from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import safe_commit as SC  # noqa: E402
from adaptive_apex.health import commit_route as CR  # noqa: E402
from tools import safe_commit as TSC  # noqa: E402

CO = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"


def _rm(d):
    def onerr(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)
    shutil.rmtree(d, onerror=onerr)


@pytest.fixture
def repo(monkeypatch):
    d = tempfile.mkdtemp(prefix="commit_route_test_")
    monkeypatch.delenv("GIT_INDEX_FILE", raising=False)
    try:
        def g(*a, env=None):
            e = git_env.scrubbed()
            e.update(env or {})
            return subprocess.run(["git", *a], cwd=d, capture_output=True, text=True,
                                  check=True, env=e).stdout.strip()
        g("init", "-q", "-b", "main")
        g("config", "user.email", "t@t")
        g("config", "user.name", "t")
        g("config", "core.autocrlf", "false")
        g("config", "commit.gpgsign", "false")
        Path(d, "a.txt").write_text("a\n", encoding="utf-8", newline="\n")
        g("add", "a.txt")
        g("commit", "-q", "-m", "base", env=_at("2026-10-07"))
        yield d, g
    finally:
        _rm(d)


def _at(day):
    return {"GIT_COMMITTER_DATE": f"{day}T12:00:00", "GIT_AUTHOR_DATE": f"{day}T12:00:00"}


def _plain(d, g, name, text, day, msg="plain"):
    Path(d, name).write_text(text, encoding="utf-8", newline="\n")
    g("add", name)
    g("commit", "-q", "-m", msg, env=_at(day))


def _safe(d, name, text, day, monkeypatch, msg="safe\n\n" + CO):
    Path(d, name).write_text(text, encoding="utf-8", newline="\n")
    for k, v in _at(day).items():
        monkeypatch.setenv(k, v)
    SC.land(d, SC.plan(d, [name]), msg)
    SC.sync_index(d, [name])
    for k in _at(day):
        monkeypatch.delenv(k)


# ------------------------------------------------------------------ the trailer --

def test_the_trailer_opens_the_trailer_block_so_co_authored_by_stays_last():
    out = SC.with_route_trailer("subject\n\nbody line\n\n" + CO + "\n")
    assert out == f"subject\n\nbody line\n\n{SC.ROUTE_TRAILER}\n{CO}\n"
    assert out.rstrip("\n").splitlines()[-1] == CO
    assert SC.with_route_trailer(out) == out                          # idempotent


def test_a_message_without_trailers_gets_its_own_trailer_paragraph():
    assert SC.with_route_trailer("subject\n\nbody: not a trailer block\nsecond line") == \
        f"subject\n\nbody: not a trailer block\nsecond line\n\n{SC.ROUTE_TRAILER}\n"
    # a one-paragraph subject that looks like `Key: value` is a subject, not a trailer block
    assert SC.with_route_trailer("Fix: the thing") == f"Fix: the thing\n\n{SC.ROUTE_TRAILER}\n"


def test_a_landed_commit_carries_the_trailer_and_git_reads_it(repo, monkeypatch):
    d, g = repo
    _safe(d, "a.txt", "a\nb\n", "2026-10-09", monkeypatch)
    assert g("log", "-1", f"--format=%(trailers:key={SC.ROUTE_TRAILER_KEY},valueonly)") == SC.ROUTE_TRAILER_VALUE
    assert g("log", "-1", "--format=%B").rstrip().splitlines()[-1] == CO


# --------------------------------------------------------------- the classifier --

def test_every_route_is_named_and_only_the_untrailered_ones_after_adoption_are_bypasses(repo, monkeypatch):
    d, g = repo
    _plain(d, g, "b.txt", "b\n", "2026-10-08", "before the route existed")
    _safe(d, "a.txt", "a\n1\n", "2026-10-09", monkeypatch)                     # adoption
    _plain(d, g, "b.txt", "b\n2\n", "2026-10-09", "a plain git commit")          # BYPASS
    # a hand-built private-index commit: commit-tree + update-ref, no hook, no trailer
    tree = g("write-tree")
    head = g("rev-parse", "HEAD")
    new = g("commit-tree", tree, "-p", head, "-m", "update-ref by hand", env=_at("2026-10-09"))
    g("update-ref", "refs/heads/main", new, head)
    _safe(d, "a.txt", "a\n1\n3\n", "2026-10-09", monkeypatch)
    adoption, graded = CR.classify(CR.read_commits(d))
    routes = [(c.subject, c.route) for c in reversed(graded)]
    assert routes == [("base", CR.PRE), ("before the route existed", CR.PRE), ("safe", CR.SAFE),
                      ("a plain git commit", CR.BYPASS), ("update-ref by hand", CR.BYPASS),
                      ("safe", CR.SAFE)]
    assert adoption == graded[3].sha
    r = CR.receipt_from("2026-10-09", adoption, graded)
    assert r.outcome == "AMBER" and "2 commit(s) did not come through" in r.detail
    assert "a plain git commit" in r.detail and "update-ref by hand" in r.detail


def test_the_green_twin_and_the_shadow_cap(repo, monkeypatch):
    d, g = repo
    _safe(d, "a.txt", "a\n1\n", "2026-10-09", monkeypatch)
    _safe(d, "a.txt", "a\n1\n2\n", "2026-10-09", monkeypatch)
    adoption, graded = CR.classify(CR.read_commits(d))
    assert CR.receipt_from("2026-10-09", adoption, graded).outcome == "GREEN"
    _plain(d, g, "b.txt", "b\n", "2026-10-09")
    adoption, graded = CR.classify(CR.read_commits(d))
    r = CR.receipt_from("2026-10-09", adoption, graded, shadow=True)
    assert r.outcome == "SKIPPED" and r.detail.startswith("SHADOW") and "would read AMBER" in r.detail
    # another day's bypass is not tonight's: the day with no graded commit is SKIPPED, the total named
    r = CR.receipt_from("2026-10-10", adoption, graded)
    assert r.outcome == "SKIPPED" and "1 without the route" in r.detail


def test_nothing_is_graded_before_the_route_exists_and_merges_are_named_not_graded(repo, monkeypatch):
    d, g = repo
    _plain(d, g, "b.txt", "b\n", "2026-10-09")
    adoption, graded = CR.classify(CR.read_commits(d))
    assert adoption is None and {c.route for c in graded} == {CR.PRE}
    assert CR.receipt_from("2026-10-09", adoption, graded).outcome == "SKIPPED"
    _safe(d, "a.txt", "a\n1\n", "2026-10-09", monkeypatch)
    g("checkout", "-q", "-b", "side")
    _plain(d, g, "c.txt", "c\n", "2026-10-09", "side work")
    g("checkout", "-q", "main")
    g("merge", "-q", "--no-ff", "-m", "merge side", "side", env=_at("2026-10-09"))
    adoption, graded = CR.classify(CR.read_commits(d))
    assert graded[0].route == CR.MERGE
    assert all(c.subject != "side work" for c in graded)               # first parent only


# --------------------------------------------------------- the ledger on the route --

LEDGER_HEAD = ("# ledger\n\n## Addendum 900 — first (2026-10-09)\n\nbody one\n\n"
               "RULINGS: none.\nFILES: none.\n")
ADD2 = "\n## Addendum 901 — second (2026-10-09)\n\nbody two\n\nRULINGS: none.\nFILES: none.\n"


def _ledger_repo(d, g):
    Path(d, "MILESTONE_LEDGER.md").write_text(LEDGER_HEAD, encoding="utf-8", newline="\n")
    g("add", "MILESTONE_LEDGER.md")
    g("commit", "-q", "-m", "ledger", env=_at("2026-10-08"))


def _commit_ledger(d, text, *flags):
    Path(d, "MILESTONE_LEDGER.md").write_text(text, encoding="utf-8", newline="\n")
    return TSC.main(["-m", "ledger", "--claims", os.path.join(d, "claims.jsonl"), *flags,
                     "MILESTONE_LEDGER.md"], repo=d)


def test_the_ledger_commits_through_the_route_with_the_stagers_proof(repo, capsys):
    d, g = repo
    _ledger_repo(d, g)
    assert _commit_ledger(d, LEDGER_HEAD + ADD2, "--mine", "901") == 0
    assert "COMMITTED" in capsys.readouterr().out
    assert g("log", "-1", f"--format=%(trailers:key={SC.ROUTE_TRAILER_KEY},valueonly)") == SC.ROUTE_TRAILER_VALUE


def test_a_ledger_that_loses_a_head_line_is_refused_and_nothing_lands(repo, capsys):
    d, g = repo
    _ledger_repo(d, g)
    before = g("rev-parse", "HEAD")
    assert _commit_ledger(d, (LEDGER_HEAD + ADD2).replace("body one\n", ""), "--mine", "901") == 1
    out = capsys.readouterr().out
    assert "REFUSED: MILESTONE_LEDGER.md" in out and "Nothing committed." in out
    assert g("rev-parse", "HEAD") == before


def test_a_travelling_addendum_without_its_seams_is_refused_unless_named(repo, capsys):
    d, g = repo
    _ledger_repo(d, g)
    bare = "\n## Addendum 902 — a peer's, unfinished (2026-10-09)\n\nbody three\n"
    assert _commit_ledger(d, LEDGER_HEAD + ADD2 + bare, "--mine", "901") == 1
    assert "REFUSED: MILESTONE_LEDGER.md" in capsys.readouterr().out
    assert _commit_ledger(d, LEDGER_HEAD + ADD2 + bare, "--mine", "901", "--allow-incomplete", "902") == 0
