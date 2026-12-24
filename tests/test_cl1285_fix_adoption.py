"""F295 / CL-1285: a register row's FIXED says whether its build is in the code the loops run.

The plant (RED on HEAD 818a4124c, where `adaptive_apex/governance/fix_adoption.py` does not exist):
a FIXED row whose only cited build is a commit AFTER the adopted release reads NOT_ADOPTED and
names the built, unadopted release that carries it. The twin (same path, healthy): a FIXED row
whose build is an ancestor of the adopted release reads LIVE. Research note:
research/R-CL1285-fixed-not-adopted.md.
"""
from __future__ import annotations

import json
import subprocess

import pytest

from adaptive_apex.governance import fix_adoption as FA
from adaptive_apex.governance.git_env import scratch_env

A, B, C, D = "a" * 40, "b" * 40, "c" * 40, "d" * 40


def test_plant_fixed_row_whose_build_is_after_the_adopted_release_reads_not_adopted():
    r = FA.reach_of("CL-1", "FIXED", [B], adopted={A}, line={A, B}, built=[("r2", {A, B})])
    assert r.state == FA.NOT_ADOPTED
    assert r.outside == (B,)
    assert r.carried_by == "r2"


def test_twin_fixed_row_whose_build_is_in_the_adopted_release_reads_live():
    r = FA.reach_of("CL-1", "FIXED", [A], adopted={A}, line={A, B}, built=[("r2", {A, B})])
    assert r.state == FA.LIVE
    assert r.outside == () and r.carried_by is None


def test_some_builds_in_and_some_out_reads_partly_and_no_built_release_carries_it():
    r = FA.reach_of("CL-1", "FIXED", [A, C], adopted={A}, line={A, B, C}, built=[("r2", {A, B})])
    assert r.state == FA.PARTLY and r.outside == (C,) and r.carried_by is None


def test_a_build_not_on_the_line_reads_off_line_never_live():
    r = FA.reach_of("CL-1", "FIXED", [D], adopted={A}, line={A, B})
    assert r.state == FA.OFF_LINE and r.off_line == (D,)


def test_a_row_citing_no_resolvable_commit_reads_uncited_not_live():
    assert FA.reach_of("CL-1", "FIXED", [], adopted={A}, line={A}).state == FA.UNCITED


def test_the_newest_built_release_carrying_every_outside_commit_is_named():
    built = [("r3", {A, B, C}), ("r2", {A, B})]
    assert FA.reach_of("CL-1", "FIXED", [B], adopted={A}, line={A, B, C}, built=built).carried_by == "r3"
    assert FA.reach_of("CL-1", "FIXED", [C], adopted={A}, line={A, B, C}, built=built).carried_by == "r3"


def test_struck_text_cites_nothing_and_the_status_word_is_read_after_striking():
    cell = "~~OPEN~~ **FIXED** 2026-12-24 build 42f9c897 ~~was 1234abcd~~"
    assert FA.status_word(cell) == "FIXED"
    assert FA.cited_tokens(cell) == ["42f9c897"]


def test_open_rows_are_not_read_and_unresolvable_tokens_are_dropped():
    rows = [("CL-1", "OPEN, built a1b2c3d4"), ("CL-2", "FIXED a1b2c3d4 vault 99999999"), ("CL-3", "FIXED, no hash")]
    resolve = lambda toks: {t: (A if t == "a1b2c3d4" else None) for t in toks}
    got = {r.row: r for r in FA.reaches(rows, resolve, adopted=set(), line={A})}
    assert set(got) == {"CL-2", "CL-3"}
    assert got["CL-2"].state == FA.NOT_ADOPTED and got["CL-2"].cited == (A,)
    assert got["CL-3"].state == FA.UNCITED


def test_the_register_readers_still_read_a_fixed_row_as_not_open():
    """The build adds a reach; it does NOT reopen a built row for dispatch (a FIXED row read OPEN
    would be handed to a builder again for work that is done and waits only on adoption)."""
    from adaptive_apex.governance.red_routing import row_reads_open

    class Row:
        def cell(self, name):
            return "FIXED 2026-12-24 42f9c897"
    assert row_reads_open(Row()) is False


def test_describe_names_the_adopted_release_the_counts_and_the_carrying_release():
    c = FA.Census(adopted_release="r1", adopted_commit=A, line_commit=B, built=("r2",),
                  reaches=(FA.reach_of("CL-1", "FIXED", [B], adopted={A}, line={A, B}, built=[("r2", {A, B})]),
                           FA.reach_of("CL-2", "FIXED", [A], adopted={A}, line={A, B})))
    text = "\n".join(FA.describe(c))
    assert "r1" in text and "1 of 2 FIXED" in text and "r2" in text
    assert "CL-1" in text


def test_no_adopted_release_is_said_never_read_as_all_live(tmp_path):
    lines = FA.digest_lines(str(tmp_path))
    assert lines and "UNREAD" in lines[0]


def _git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True,
                          env=scratch_env(repo)).stdout.strip()


def test_read_census_on_a_scratch_repository_and_release_folder(tmp_path):
    live = tmp_path / "live"; live.mkdir()
    _git(live, "init", "-q"); _git(live, "config", "user.email", "t@t"); _git(live, "config", "user.name", "t")
    shas = []
    for n in range(3):
        (live / "f.txt").write_text(str(n)); _git(live, "add", "f.txt"); _git(live, "commit", "-q", "-m", str(n))
        shas.append(_git(live, "rev-parse", "HEAD"))
    rels = tmp_path / "releases"
    for rid, sha in (("r1", shas[0]), ("r2", shas[1])):
        (rels / rid).mkdir(parents=True)
        (rels / rid / "RELEASE.json").write_text(json.dumps({"commit": sha, "release_id": rid}))
    (live / "data" / "governance").mkdir(parents=True)
    (live / "data" / "governance" / "releases.json").write_text(
        json.dumps({"current": "r1", "releases_dir": str(rels), "history": []}))
    rows = [("CL-1", f"FIXED {shas[0][:8]}"), ("CL-2", f"FIXED {shas[1][:8]}"),
            ("CL-3", f"FIXED {shas[2][:9]}")]
    c = FA.read_census(live, rows=rows, env=scratch_env(live))
    got = {r.row: r for r in c.reaches}
    assert c.adopted_release == "r1" and c.built == ("r2",)
    assert got["CL-1"].state == FA.LIVE
    assert got["CL-2"].state == FA.NOT_ADOPTED and got["CL-2"].carried_by == "r2"
    assert got["CL-3"].state == FA.NOT_ADOPTED and got["CL-3"].carried_by is None


def test_a_record_only_commit_outside_the_release_is_set_aside_not_read_as_the_fix():
    """CL-990's shape: the build is in the release, a research-note commit cited beside it is not."""
    r = FA.reach_of("CL-1", "FIXED", [A, B], adopted={A}, line={A, B}, record={B})
    assert r.state == FA.LIVE and r.record_only == (B,) and r.outside == ()
    only = FA.reach_of("CL-1", "FIXED", [B], adopted={A}, line={A, B}, record={B})
    assert only.state == FA.UNCITED


def test_record_paths_are_notes_artifacts_tests_and_markdown_and_nothing_a_loop_runs():
    for p in ("research/R-x.md", "artifacts/R-x/gate.json", "tests/test_x.py", "MILESTONE_LEDGER.md"):
        assert FA.is_record_path(p)
    for p in ("adaptive_apex/governance/x.py", "scripts/x.py", "tools/x.py", "config/system.yaml"):
        assert not FA.is_record_path(p)


def test_read_census_sets_aside_a_record_commit_on_a_scratch_repository(tmp_path):
    live = tmp_path / "live"; live.mkdir()
    _git(live, "init", "-q"); _git(live, "config", "user.email", "t@t"); _git(live, "config", "user.name", "t")
    (live / "code.py").write_text("x = 1\n"); _git(live, "add", "code.py"); _git(live, "commit", "-q", "-m", "build")
    build = _git(live, "rev-parse", "HEAD")
    (live / "research").mkdir(); (live / "research" / "n.md").write_text("n\n")
    _git(live, "add", "research/n.md"); _git(live, "commit", "-q", "-m", "note")
    note = _git(live, "rev-parse", "HEAD")
    rels = tmp_path / "releases"; (rels / "r1").mkdir(parents=True)
    (rels / "r1" / "RELEASE.json").write_text(json.dumps({"commit": build}))
    (live / "data" / "governance").mkdir(parents=True)
    (live / "data" / "governance" / "releases.json").write_text(json.dumps({"current": "r1", "releases_dir": str(rels)}))
    c = FA.read_census(live, rows=[("CL-1", f"FIXED {build[:8]} note {note[:8]}")], env=scratch_env(live))
    assert c.reaches[0].state == FA.LIVE and c.reaches[0].record_only == (note,)
