"""F58 / CL-1203 — the WEEKLY evidence snapshot is due from the newest WHOLE
take, never from the newest snapshot of any kind.

The ruling (addendum 665, CL-167): a live store's history is kept "weekly and
at each addendum". The weekly half is the one that covers stores no addendum
cites. Before this build `weekly_due` read `taken_on` of the newest snapshot
whatever it captured, so a one-store addendum take every few days postponed
the weekly forever (audit R12 W02.01: 123 snapshots, 0 weekly; 53 nightly
receipts, all GREEN "not due").

A take is WHOLE when it looked at every D/E store on disk (Bacula's Full:
"all files in the FileSet whether or not they have changed"). Each snapshot's
manifest carries `whole_on`, the date of the newest whole take, so a partial
take carries it unchanged and a whole take that found nothing new still
records its date.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import evidence_snapshot as ES  # noqa: E402
from adaptive_apex.governance import live_stores as LS  # noqa: E402

A = "data/trials/kc4_pool.jsonl"
B = "data/trials/holdout_reservations.jsonl"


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
    for rel in (A, B):
        (d / rel).write_bytes(b"".join(b'{"i":%d}\n' % i for i in range(5)))
    (d / "code.py").write_text("x = 1\n")
    git(d, "add", "code.py")
    git(d, "commit", "-qm", "code")
    assert LS.snapshotted(A) and LS.snapshotted(B)
    assert set(LS.on_disk(str(d), LS.SNAPSHOT)) == {A, B}
    return d


def grow(d, rel, n=3):
    with open(d / rel, "ab") as fh:
        fh.write(b"".join(b'{"g":%d}\n' % i for i in range(n)))


# ------------------------------------------------------------------ plants (RED on 52c98704)
def test_partial_addendum_takes_never_postpone_the_weekly(repo):
    """The defect itself: one-store takes every few days kept the newest
    snapshot under seven days old, so the whole capture was never due."""
    ES.take(str(repo), "2026-10-12", reason="weekly (nightly)")
    for day in ("2026-10-15", "2026-10-18"):
        grow(repo, A)
        assert ES.take(str(repo), day, paths=[A], reason="addendum 1").commit
    assert ES.weekly_due(str(repo), "2026-10-19")
    assert ES.last_whole(str(repo)) == "2026-10-12"


def test_a_whole_take_that_found_nothing_new_still_records_its_date(repo):
    """Otherwise the nightly would re-read every store every night once the
    week ran out, and never be able to say it had looked."""
    ES.take(str(repo), "2026-10-12")
    s = ES.take(str(repo), "2026-10-19")
    assert s.commit and not s.captured and s.whole
    assert ES.manifest_meta(str(repo), s.commit)["whole_on"] == "2026-10-19"
    assert not ES.weekly_due(str(repo), "2026-10-25")
    assert ES.weekly_due(str(repo), "2026-10-26")


def test_a_partial_take_carries_the_whole_date_it_did_not_earn(repo):
    ES.take(str(repo), "2026-10-12")
    grow(repo, A)
    s = ES.take(str(repo), "2026-10-14", paths=[A])
    meta = ES.manifest_meta(str(repo), s.commit)
    assert not s.whole and meta["whole_on"] == "2026-10-12" and meta["taken_on"] == "2026-10-14"


def test_a_tip_from_before_the_build_with_no_whole_date_is_due(repo):
    """The live branch's tip carries no `whole_on`: the first nightly after
    the build takes the whole snapshot rather than trusting an unknown."""
    ES.take(str(repo), "2026-10-12", paths=[A])        # partial: B never read
    meta = ES.manifest_meta(str(repo), ES.newest(str(repo)))
    assert "whole_on" not in meta
    assert ES.weekly_due(str(repo), "2026-10-13")
    assert ES.last_whole(str(repo)) is None


# ------------------------------------------------------------------ twins (GREEN on 52c98704 and after)
def test_twin_whole_takes_keep_the_seven_day_cadence(repo):
    assert ES.weekly_due(str(repo), "2026-10-12")
    s = ES.take(str(repo), "2026-10-12")
    assert s.commit and sorted(s.captured) == sorted([A, B])
    assert not ES.weekly_due(str(repo), "2026-10-18")
    assert ES.weekly_due(str(repo), "2026-10-19")


def test_twin_naming_every_store_on_disk_is_a_whole_take(repo):
    """Whole is what the take LOOKED AT, not how it was asked: an addendum
    take naming every store counts, as a Full is defined by its file set."""
    s = ES.take(str(repo), "2026-10-12", paths=[A, B], reason="addendum 2")
    assert s.whole
    assert not ES.weekly_due(str(repo), "2026-10-18")


def test_twin_the_same_day_whole_take_with_nothing_new_writes_nothing(repo):
    s1 = ES.take(str(repo), "2026-10-12")
    s2 = ES.take(str(repo), "2026-10-12")
    assert s2.commit is None and ES.newest(str(repo)) == s1.commit
