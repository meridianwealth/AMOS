"""F58 / CL-1423 — the whole evidence snapshot walks `data/cache/` for its D/E
stores (R-CL1423-1, PROVISIONAL; research/R-CL1423-cache-evidence-walk.md).

`live_stores.on_disk` prunes every `cache` directory. That prune stays: the
nightly append-only monitor and the ignore block read `on_disk(SNAPSHOT)`. But
`classify` names the vintage ledgers under `data/cache/vintages/` E-EVIDENCE-LEDGER
(one row per vendor publication seen, which cannot be fetched again), and before this
build no whole take ever captured 4,035 of the 4,038 such files.
`live_stores.snapshot_paths` is the snapshot's own list: `on_disk` plus the D/E files
under `data/cache/`. It is both the whole take's default and the set that makes a take
WHOLE (CL-1203).

Plants (a) and (b) are RED on e4822f50. Twins (c) and (d) are GREEN before and after.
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
V = "data/cache/vintages/BDX_US_daily.jsonl"
U = "data/cache/BDX_US_daily.csv"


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
    for rel in (A, V):
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_bytes(b"".join(b'{"i":%d}\n' % i for i in range(4)))
    (d / U).write_text("date,close\n2026-12-10,1\n")
    (d / "code.py").write_text("x = 1\n")
    git(d, "add", "code.py")
    git(d, "commit", "-qm", "code")
    assert LS.snapshotted(V) and not LS.snapshotted(U)
    return d


# ------------------------------------------------------------------ plants (RED on e4822f50)
def test_a_whole_take_captures_an_evidence_ledger_under_the_cache(repo):
    s = ES.take(str(repo), "2026-12-11")
    assert V in s.captured
    assert ES.holds(str(repo), s.commit, V)


def test_b_a_take_that_skips_the_cache_ledger_is_not_whole(repo):
    s = ES.take(str(repo), "2026-12-11", paths=[A])
    assert not s.whole
    assert ES.weekly_due(str(repo), "2026-12-12")


# ------------------------------------------------------------------ twins (GREEN before and after)
def test_c_on_disk_keeps_its_prune_so_the_monitor_and_ignore_block_do_not_grow(repo):
    assert LS.on_disk(str(repo), LS.SNAPSHOT) == [A]


def test_d_a_cache_file_no_rule_snapshots_is_never_captured(repo):
    s = ES.take(str(repo), "2026-12-11")
    assert U not in s.captured and U not in ES.manifest(str(repo), s.commit)
