"""CL-253, as ruled by Hussain 2026-10-15 ("E is accepted", ledger addendum 734): the nightly dated
universe snapshots are class E, out of git under ONE family ignore pattern, their history kept by the
evidence snapshots. Each mechanism has a PLANT (what W allowed) and a TWIN. Break test:
`artifacts/breaktest_cl253_2026-10-15/report.md`.
"""
from __future__ import annotations

import io
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import live_stores as LS  # noqa: E402

FAM = "data/prospecting/universe_u-2026-10-20.json"


def git(d, *a):
    return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True, env=git_env.scrubbed())


@pytest.fixture
def repo(tmp_path):
    d = tmp_path / "r"
    d.mkdir()
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false")):
        git(d, *a)
    (d / "data" / "prospecting").mkdir(parents=True)
    (d / "README").write_text("x\n")
    git(d, "add", "-A")
    git(d, "commit", "-qm", "base")
    return d


def test_the_family_is_class_e_and_snapshotted():
    for p in (FAM, "data/prospecting/universe_u-2026-09-01.json"):
        assert LS.classify(p) == LS.E and LS.snapshotted(p) and LS.leaves_git(p)
    # the census itself still says W: the ruling is a read AFTER the census, as R-CL237-1 was
    assert LS.census_class(FAM) == LS.W


def test_the_family_rule_takes_no_neighbour():
    # TWIN: the regex is the family alone, as the break test's zero collateral measured
    for p, cls in (("data/prospecting/targeting_table.json", LS.M),
                   ("data/prospecting/universe_u-2026-10-20.json.tmp", None),
                   ("data/prospecting/sub/universe_u-2026-10-20.json", None),
                   ("data/prospecting/universe_v-2026-10-20.json", LS.W)):
        if cls is not None:
            assert LS.classify(p) == cls, p
        assert LS.family_of(p) is None, p


def test_a_file_born_tonight_is_ignored_tonight(repo):
    import evidence_snapshot as tool
    with redirect_stdout(io.StringIO()):
        assert tool.main(["gitignore", "--write"], repo=str(repo)) == 0
    (repo / FAM).write_text("{}")
    # PLANT: under W, or an explicitly listed block, tonight's file sat untracked and unignored, so
    # `git clean -fd` deleted it; with the family line it is ignored the night it is born
    assert LS.not_ignored(str(repo), [FAM]) == []
    assert LS.drift(str(repo))["exposed"] == []
    git(repo, "clean", "-fdq")
    assert (repo / FAM).exists()


def test_the_block_carries_one_line_for_the_family_never_its_files(repo):
    import evidence_snapshot as tool
    for d in ("2026-10-20", "2026-10-21", "2026-10-22"):
        (repo / f"data/prospecting/universe_u-{d}.json").write_text("{}")
    buf = io.StringIO()
    with redirect_stdout(buf):
        assert tool.main(["gitignore"], repo=str(repo)) == 0
    block = buf.getvalue()
    assert block.count("universe_u") == 1 and "/data/prospecting/universe_u-*.json" in block
    # a regenerated block reads its own pattern back as the generator's, never as a listed path
    assert all("*" not in p for p in LS.ignored_block_paths(block))


def test_a_tracked_snapshot_is_on_the_untrack_worklist(repo):
    # the act: files committed while the family was W leave git through `safe_commit --untrack`
    (repo / FAM).write_text("{}")
    git(repo, "add", "-f", FAM)
    git(repo, "commit", "-qm", "W era")
    assert FAM in LS.drift(str(repo))["tracked_leaving"]


def test_the_evidence_snapshot_takes_the_family(repo):
    (repo / FAM).write_text('{"nodes": []}')
    assert FAM in LS.on_disk(str(repo), LS.SNAPSHOT)
