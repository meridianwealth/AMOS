"""F58 / CL-1071 — an evidence snapshot can record a live store's ABSENCE.

The fault (vault `05-build/open-items.md`, CL-1071): a snapshot cannot hold a
file that does not exist, so a ledger addendum whose evidence IS the absence
("the live-order store does not exist") was refused by the CL-167 citation
check whatever token it carried, and the only way to land was to drop the path
from the ledger line (addendum 744 and addendum 1622 both did exactly that).

The plant is the fault on its own path; the twin is the same path, healthy.
Unit pins on throwaway repos, built the way `tests/test_f58_live_stores.py`
builds its own.
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import evidence_snapshot as ES  # noqa: E402
from adaptive_apex.governance import ledger_stage  # noqa: E402
from adaptive_apex.governance import live_stores as LS  # noqa: E402

PRESENT = "data/trials/kc4_pool.jsonl"
ABSENT = "data/tester/live_orders.jsonl"        # the store CL-1071 was found on


def git(d, *a):
    return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True,
                          env=git_env.scrubbed())


@pytest.fixture
def repo(tmp_path):
    d = tmp_path / "r"
    d.mkdir()
    git(d, "init", "-q", "-b", "main")
    git(d, "config", "user.email", "t@t")
    git(d, "config", "user.name", "t")
    git(d, "config", "core.autocrlf", "false")
    (d / "data" / "trials").mkdir(parents=True)
    (d / PRESENT).write_bytes(b"".join(b'{"i":%d}\n' % i for i in range(10)))
    (d / "code.py").write_text("x = 1\n")
    git(d, "add", "code.py")
    git(d, "commit", "-qm", "base")
    return d


HEAD_TEXT = "# L\n\n## Addendum 1 — a\nx\n"


def _wt(n, rel, extra=""):
    return HEAD_TEXT + f"\n## Addendum {n} — b\ncites `{rel}`{extra}\n"


def test_both_paths_are_snapshot_class():
    # the plant and the twin stand on the same check only if both stores are D/E
    assert LS.snapshotted(PRESENT) and LS.snapshotted(ABSENT)


# ------------------------------------------------------------------ the plant and the twin
def test_cl1071_plant_an_absent_store_cited_with_its_snapshot_is_admitted(repo):
    """RED on the unfixed code: take records nothing for an absent store, so
    the token printed is a snapshot that cannot speak for it (UNHELD)."""
    ES.take(str(repo), "2026-12-04", paths=[PRESENT])
    s = ES.take(str(repo), "2026-12-04", paths=[ABSENT])
    assert s.commit, "an absence never recorded before is a new fact: a snapshot is written"
    reasons, cites = ledger_stage.snapshot_citations(
        HEAD_TEXT, _wt(2, ABSENT, f" evidence@{s.commit[:12]}"), repo, mine=[2])
    assert not reasons, reasons
    (c,) = cites
    assert c.state == "ABSENT" and "2026-12-04" in c.detail


def test_cl1071_twin_a_present_store_cited_with_its_snapshot_is_held(repo):
    s = ES.take(str(repo), "2026-12-04", paths=[PRESENT])
    reasons, cites = ledger_stage.snapshot_citations(
        HEAD_TEXT, _wt(2, PRESENT, f" evidence@{s.commit[:12]}"), repo, mine=[2])
    assert not reasons and cites[0].state == "HELD"


# ------------------------------------------------------------------ what must not loosen
def test_an_absent_store_cited_without_a_token_is_still_refused(repo):
    ES.take(str(repo), "2026-12-04", paths=[ABSENT])
    reasons, cites = ledger_stage.snapshot_citations(HEAD_TEXT, _wt(2, ABSENT), repo, mine=[2])
    assert reasons and cites[0].state == "NO_TOKEN"


def test_a_snapshot_that_never_checked_the_path_still_reads_unheld(repo):
    """The absence must have been LOOKED FOR: a snapshot of other stores says
    nothing about this one."""
    s = ES.take(str(repo), "2026-12-04", paths=[PRESENT])
    reasons, cites = ledger_stage.snapshot_citations(
        HEAD_TEXT, _wt(2, ABSENT, f" evidence@{s.commit[:12]}"), repo, mine=[2])
    assert reasons and cites[0].state == "UNHELD"


def test_a_foreign_commit_recording_nothing_is_not_evidence_of_absence(repo):
    head = git(repo, "rev-parse", "HEAD").stdout.strip()
    assert ES.absence(str(repo), head, ABSENT) is None


def test_the_absence_is_kept_apart_from_the_stores_the_floor_reads(repo):
    """`manifest()` feeds store_floor and the drift receipt: an absent path
    is not a store with rows, so it never appears there."""
    s = ES.take(str(repo), "2026-12-04", paths=[ABSENT])
    assert ABSENT not in ES.manifest(str(repo), s.commit)
    assert ES.holds(str(repo), s.commit, ABSENT) is None
    meta = ES.manifest_meta(str(repo), s.commit)
    assert meta["absent"][ABSENT]["checked_on"] == "2026-12-04"
    assert ABSENT not in meta["not_captured"]


# ------------------------------------------------------------------ its life on the branch
def test_the_same_absence_on_the_same_day_writes_nothing_new(repo):
    s1 = ES.take(str(repo), "2026-12-04", paths=[ABSENT])
    s2 = ES.take(str(repo), "2026-12-04", paths=[ABSENT])
    assert s2.commit is None and ES.newest(str(repo)) == s1.commit
    assert s2.absent == [ABSENT]


def test_a_later_recheck_dates_the_absence_anew_and_keeps_when_it_was_first_seen(repo):
    s1 = ES.take(str(repo), "2026-12-04", paths=[ABSENT])
    s2 = ES.take(str(repo), "2026-12-06", paths=[ABSENT])
    assert s2.commit and s2.parent == s1.commit
    e = ES.absence(str(repo), s2.commit, ABSENT)
    assert e["checked_on"] == "2026-12-06" and e["first_checked_on"] == "2026-12-04"
    assert ES.absence(str(repo), s1.commit, ABSENT)["checked_on"] == "2026-12-04"


def test_a_store_born_later_leaves_the_absence_record_and_the_old_citation_stays_true(repo):
    s1 = ES.take(str(repo), "2026-12-04", paths=[ABSENT])
    (repo / "data" / "tester").mkdir(parents=True, exist_ok=True)
    (repo / ABSENT).write_bytes(b'{"order":1}\n')
    s2 = ES.take(str(repo), "2026-12-05")                       # the nightly's default walk
    assert ABSENT in s2.captured
    assert ES.absence(str(repo), s2.commit, ABSENT) is None
    assert ES.holds(str(repo), s2.commit, ABSENT)["rows"] == 1
    # the absence was true of the day it was checked, and stays recorded there
    _, cites = ledger_stage.snapshot_citations(
        HEAD_TEXT, _wt(2, ABSENT, f" evidence@{s1.commit[:12]}"), repo, mine=[2])
    assert cites[0].state == "ABSENT"
    _, cites = ledger_stage.snapshot_citations(
        HEAD_TEXT, _wt(2, ABSENT, f" evidence@{s2.commit[:12]}"), repo, mine=[2])
    assert cites[0].state == "HELD"


def test_a_held_store_that_vanishes_is_still_named_not_captured(repo):
    """The nightly's AMBER on a store that disappears must not go quiet
    because absences are now recorded."""
    ES.take(str(repo), "2026-12-04", paths=[PRESENT])
    (repo / PRESENT).unlink()
    s = ES.take(str(repo), "2026-12-05", paths=[PRESENT])
    assert s.not_captured == {PRESENT: "absent"}
    assert ES.holds(str(repo), s.commit, PRESENT)["rows"] == 10      # carried, never dropped
    assert ES.absence(str(repo), s.commit, PRESENT)["checked_on"] == "2026-12-05"


def test_the_cli_prints_the_absence_and_a_token_that_records_it(repo):
    sys.path.insert(0, str(REPO / "tools"))
    import evidence_snapshot as tool
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = tool.main(["take", "--path", ABSENT, "--on", "2026-12-05", "--addendum", "9"],
                       repo=str(repo))
    out = buf.getvalue()
    assert rc == 0
    assert f"ABSENT {ABSENT}" in out and "NOT captured" not in out
    tip = ES.newest(str(repo))
    assert f"evidence@{tip[:12]}" in out
    assert ES.absence(str(repo), tip, ABSENT)
