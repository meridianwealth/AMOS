"""F21 `GOVERNANCE-TOOLING`, second fold: the commit route's four new proofs.

`adaptive_apex/governance/commit_guard.py`, wired by
`adaptive_apex/governance/safe_commit.py` and `tools/safe_commit.py`. Each
mechanism has a plant that must be refused (or left) and a twin, on the same
path and differing only by being healthy, that must land. Every test runs real
git in a throwaway repository; nothing in this tree is written.

  CL-302  the dry-run pin
  CL-238  revert evidence (S1, S2) and the working-tree sync after a blob commit
  CL-275  the census before landing
  CL-241  another repository through the same route
"""
from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import commit_guard as CG
from adaptive_apex.governance import safe_commit as SC
from tools import safe_commit as TSC

REPO = Path(__file__).resolve().parents[1]


def git(d, *a, env=None):
    e = git_env.scrubbed()
    e.update(env or {})
    # F118 / CL-550: the test's OWN scratch git, retried on a held file ("Permission denied" writing
    # objects under close load); the guard under test (CG) runs its own git, never through here
    return git_env.run_scratch(["git", *a], cwd=d, text=True,
                               encoding="utf-8", env=e, check=True).stdout.strip()


def write(d, rel, text):
    p = Path(d, rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


def read(d, rel):
    return Path(d, rel).read_text(encoding="utf-8")


@pytest.fixture
def repo(tmp_path):
    d = str(tmp_path / "r")
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
              ("config", "commit.gpgsign", "false")):
        git(d, *a)
    write(d, "CLAUDE.md", "# orientation\n\nrule one\n")
    write(d, "m.py", "def f():\n    return 1\n")
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "base")
    return d


def tool(d, *args, session="s1"):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = TSC.main(["--claims", os.path.join(d, ".git", "claims.jsonl"),
                         "--session", session, *args], repo=d)
    return code, buf.getvalue()


def blob_commit(d, rel, text, msg="blob"):
    """Another session lands `text` as a HEAD-plus-mine blob through the route,
    without writing the working tree (the CL-238 shape)."""
    f = os.path.join(d, ".git", "blob_" + rel.replace("/", "_"))
    Path(f).write_text(text, encoding="utf-8", newline="\n")
    head = git(d, "rev-parse", "HEAD")
    p = SC.plan(d, [], blobs={rel: f}, base=head)
    assert p.reasons == [], p.reasons
    SC.land(d, p, msg)
    SC.sync_index(d, [rel])


def age(d, rel, seconds=60):
    t = time.time() - seconds
    os.utime(os.path.join(d, rel), (t, t))


# ------------------------------------------------------------- CL-302 --

def test_a_shared_file_from_the_working_tree_needs_a_dry_run_and_a_blob_does_not(repo):
    write(repo, "CLAUDE.md", read(repo, "CLAUDE.md") + "my pointer\n")
    code, out = tool(repo, "-m", "x", "CLAUDE.md")
    assert code == 1 and "needs a dry run first" in out                  # plant
    f = os.path.join(repo, ".git", "mine")
    Path(f).write_text(read(repo, "CLAUDE.md"), encoding="utf-8", newline="\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"CLAUDE.md={f}")
    assert code == 0, out                                                 # twin


def test_a_peer_append_after_the_dry_run_is_refused_and_an_unchanged_file_lands(repo):
    write(repo, "CLAUDE.md", read(repo, "CLAUDE.md") + "my pointer\n")
    code, out = tool(repo, "--dry-run", "CLAUDE.md")
    assert code == 0 and "+ my pointer" in out and "PINNED" in out
    write(repo, "CLAUDE.md", read(repo, "CLAUDE.md") + "a peer's {N} line\n")
    code, out = tool(repo, "-m", "x", "CLAUDE.md")
    assert code == 1 and "CHANGED since your dry run" in out and "{N}" in out   # plant
    assert git(repo, "log", "--format=%s", "-1") == "base"
    code, out = tool(repo, "--dry-run", "CLAUDE.md")
    code, out = tool(repo, "-m", "x", "CLAUDE.md")
    assert code == 0, out                                                 # twin
    assert not os.path.exists(CG.pin_file(repo, "s1")), "the pin is consumed"


def test_a_path_outside_the_dry_run_is_refused(repo):
    write(repo, "m.py", "def f():\n    return 2\n")
    write(repo, "n.txt", "n\n")
    tool(repo, "--dry-run", "m.py")
    code, out = tool(repo, "-m", "x", "m.py", "n.txt")
    assert code == 1 and "not in your dry run" in out


def test_another_sessions_pin_does_not_bind_mine(repo):
    write(repo, "m.py", "def f():\n    return 2\n")
    tool(repo, "--dry-run", "m.py", session="peer")
    write(repo, "m.py", "def f():\n    return 3\n")
    code, out = tool(repo, "-m", "x", "m.py", session="s1")
    assert code == 0, out


# ------------------------------------------------------- CL-238 revert --

def test_s1_a_working_copy_older_than_the_commit_cannot_revert_it(repo):
    write(repo, "m.py", "def f():\n    return 1\n\n\ndef g():\n    return 0\n")
    age(repo, "m.py", 120)                               # written two minutes ago
    blob_commit(repo, "m.py", "def f():\n    return 1\n\n\ndef k():\n    return 7\n")
    code, out = tool(repo, "-m", "x", "m.py")
    assert code == 1 and "would REVERT" in out and "never held it" in out   # plant
    write(repo, "m.py", "def f():\n    return 1\n\n\ndef k():\n    return 7\n"
                        "\n\ndef g():\n    return 0\n")      # merged forward, written now
    code, out = tool(repo, "-m", "x", "m.py")
    assert code == 0, out                                                 # twin


def test_s2_the_text_a_commit_replaced_is_a_revert_unless_named(repo):
    write(repo, "m.py", "def f():\n    return 2\n")
    git(repo, "commit", "-qam", "two")
    two = git(repo, "rev-parse", "HEAD")
    write(repo, "m.py", "def f():\n    return 1\n")         # back to the old text
    code, out = tool(repo, "-m", "x", "m.py")
    assert code == 1 and "the new text is the text that commit replaced" in out  # plant
    code, out = tool(repo, "-m", "x", "--allow-revert", two[:9], "m.py")
    assert code == 0, out                                                 # twin: named
    assert two[:9] in git(repo, "log", "-1", "--format=%B")


def test_a_new_edit_and_a_move_are_not_reverts(repo):
    write(repo, "m.py", "def f():\n    return 2\n")
    git(repo, "commit", "-qam", "two")
    write(repo, "m.py", "def f():\n    return 3\n")         # text no commit ever held
    assert tool(repo, "-m", "x", "m.py")[0] == 0
    write(repo, "CLAUDE.md", "rule one\n# orientation\n\n")   # lines moved, none dropped
    head = git(repo, "rev-parse", "HEAD")
    hits, _ = CG.revert_evidence(repo, head, "CLAUDE.md", read(repo, "CLAUDE.md").replace(
        "rule one\n# orientation\n\n", "# orientation\n\nrule one\n"), read(repo, "CLAUDE.md"))
    assert hits == []


# --------------------------------------------------- CL-238 the sync --

def test_after_a_blob_commit_the_working_tree_carries_it_and_keeps_a_peers_line(repo):
    write(repo, "m.py", "# a peer's uncommitted line\ndef f():\n    return 1\n")
    mine = os.path.join(repo, ".git", "mine")
    Path(mine).write_text("def f():\n    return 1\n\n\ndef h():\n    return 9\n",
                          encoding="utf-8", newline="\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"m.py={mine}")
    assert code == 0 and "working tree m.py: MERGED" in out, out
    wt = read(repo, "m.py")
    assert "def h():" in wt and "# a peer's uncommitted line" in wt       # both kept
    assert git(repo, "show", "HEAD:m.py").count("peer") == 0              # peer's never committed


def test_two_appends_at_the_end_merge_by_union_and_keep_both(repo):
    write(repo, "CLAUDE.md", read(repo, "CLAUDE.md") + "a peer's append\n")
    mine = os.path.join(repo, ".git", "mine")
    Path(mine).write_text(CG.show(repo, "HEAD", "CLAUDE.md") + "my append\n",
                          encoding="utf-8", newline="\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"CLAUDE.md={mine}")
    assert code == 0 and "MERGED_UNION" in out, out
    wt = read(repo, "CLAUDE.md")
    assert wt.count("a peer's append") == 1 and wt.count("my append") == 1


def test_a_modified_line_in_the_conflict_is_left_and_recorded(repo):
    write(repo, "CLAUDE.md", read(repo, "CLAUDE.md").replace("rule one", "rule one, peer"))
    before = read(repo, "CLAUDE.md")
    mine = os.path.join(repo, ".git", "mine")
    Path(mine).write_text(CG.show(repo, "HEAD", "CLAUDE.md").replace("rule one", "rule one, mine"),
                          encoding="utf-8", newline="\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"CLAUDE.md={mine}")
    assert code == 0 and "CONFLICT" in out and "recorded: 1" in out, out  # plant: left
    assert read(repo, "CLAUDE.md") == before
    # the record refuses a later working-tree commit that would drop it ...
    os.utime(os.path.join(repo, "CLAUDE.md"))
    tool(repo, "--dry-run", "CLAUDE.md")
    code, out = tool(repo, "-m", "y", "CLAUDE.md")
    assert code == 1 and "never reached the working tree" in out, out
    # ... and once the tree holds the committed line, the twin lands
    write(repo, "CLAUDE.md", read(repo, "CLAUDE.md").replace("rule one, peer", "rule one, mine\npeer note"))
    tool(repo, "--dry-run", "CLAUDE.md")
    code, out = tool(repo, "-m", "y", "CLAUDE.md")
    assert code == 0, out


def test_cl309_a_blob_striking_a_recorded_line_lands_and_the_record_follows_head(repo):
    """CL-309: the UNSYNCED record guards the WORKING TREE. A HEAD-plus-mine
    blob built on the current HEAD saw the line and may strike it; once HEAD no
    longer carries the line, the record forgets it."""
    write(repo, "CLAUDE.md", read(repo, "CLAUDE.md").replace("rule one", "rule one, peer"))
    mine = os.path.join(repo, ".git", "mine")
    Path(mine).write_text(CG.show(repo, "HEAD", "CLAUDE.md").replace("rule one", "rule one, mine"),
                          encoding="utf-8", newline="\n")
    assert "recorded: 1" in tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"CLAUDE.md={mine}")[1]
    struck = CG.show(repo, "HEAD", "CLAUDE.md").replace("rule one, mine", "~~rule one, mine~~ rule two")
    Path(mine).write_text(struck, encoding="utf-8", newline="\n")
    code, out = tool(repo, "-m", "strike", "--base", "HEAD", "--blob", f"CLAUDE.md={mine}")
    assert code == 0 and "--allow-revert" not in out, out          # on HEAD 7bf5f76: refused
    # the first recorded line is gone from HEAD, so a working-tree commit lacking it
    # is no revert of it (the strike's own conflicted sync records ITS line, rightly)
    hits = CG.unsynced_hits(repo, "CLAUDE.md", "x\n", head_txt=CG.show(repo, "HEAD", "CLAUDE.md"))
    assert [h.line for h in hits] == ["~~rule one, mine~~ rule two"]


def test_a_working_copy_that_changes_during_the_merge_is_left(repo, monkeypatch):
    # F119 / CL-737 D3 (2026-11-18): `sync_worktree` now REDOES a RACED sync from
    # the new bytes (at most SYNC_REDO times; tests/test_cl737_shared_copy_sync.py
    # pins that). This test pins the ONE attempt's guard underneath, so it runs
    # with redo=0: a file changed during the merge is never written over.
    write(repo, "m.py", "# peer\ndef f():\n    return 1\n")
    real = CG._git

    def racing(d, *a, **k):
        r = real(d, *a, **k)
        if a and a[0] == "merge-file":
            write(repo, "m.py", "# peer, again\ndef f():\n    return 1\n")
        return r
    monkeypatch.setattr(CG, "_git", racing)
    r = CG.sync_worktree(repo, "m.py", "def f():\n    return 1\n",
                         "def f():\n    return 1\n# mine\n", redo=0)
    assert r.state == "RACED" and read(repo, "m.py").startswith("# peer, again")


# ----------------------------------------------------------- CL-275 --

GATE_BAD = ('from pathlib import Path\nPath("artifacts/x.json").write_text("{}")\n')
GATE_OK = ('from adaptive_apex.governance import gate_report\n'
           'gate_report.write_record("{}", "artifacts/x.json")\n')


@pytest.fixture
def estate(repo):
    write(repo, CG.GATE_REPORT, (REPO / CG.GATE_REPORT).read_text(encoding="utf-8"))
    write(repo, "scripts/mc_old.py", 'open("artifacts/old.json", "w").write("1")\n')
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "estate with one inherited census red")
    return repo


def test_a_new_undeclared_writer_is_refused_before_it_lands(estate):
    write(estate, "scripts/mc_new.py", GATE_BAD)
    code, out = tool(estate, "-m", "x", "scripts/mc_new.py")
    assert code == 1 and "mc_new.py" in out and "NEW" in out              # plant
    write(estate, "scripts/mc_new.py", GATE_OK)
    code, out = tool(estate, "-m", "x", "scripts/mc_new.py")
    assert code == 0, out                                                 # twin


def test_an_inherited_census_red_never_refuses_an_unrelated_commit(estate):
    write(estate, "m.py", "def f():\n    return 5\n")
    code, out = tool(estate, "-m", "x", "m.py")
    assert code == 0, out


def test_a_declaration_in_the_same_commit_counts(estate):
    write(estate, "scripts/mc_new.py", GATE_BAD)
    gr = read(estate, CG.GATE_REPORT).replace(
        "NON_RECORD_SITES = {",
        "NON_RECORD_SITES = {\n    'mc_new.py': {'Path(\"artifacts/x.json\")"
        ".write_text(\"{}\")': 'a planted declaration'},", 1)
    write(estate, CG.GATE_REPORT, gr)
    code, out = tool(estate, "-m", "x", "scripts/mc_new.py", CG.GATE_REPORT)
    assert code == 0, out


def test_the_census_replays_the_two_landings_that_turned_it_red():
    """The live instances (110bc40, 81d65f1) — both through the route, both
    carrying its trailer. Refused here on their own trees."""
    cases = {"110bc40": "scripts/mc_creation_completeness.py",
             "81d65f1": "tools/fold_pending/F12_apply_registration.py"}
    for c, name in cases.items():
        r = subprocess.run(["git", "rev-parse", "--verify", c + "^{commit}"], cwd=REPO,
                           capture_output=True, text=True, env=git_env.scrubbed())
        if r.returncode:
            pytest.skip("history not present in this clone")
        lines = git(REPO, "diff-tree", "--no-commit-id", "-r", "--name-status", c).splitlines()
        planned = {}
        for ln in lines:
            st, path = ln.split("\t", 1)
            planned[path] = None if st == "D" else CG.show(str(REPO), c, path)
        reasons = CG.census_regressions(str(REPO), git(REPO, "rev-parse", c + "^"), planned)
        assert any(name in x for x in reasons), (c, reasons)


def test_gate_reports_sources_reproduce_its_tree():
    disk = __import__("adaptive_apex.governance.gate_report", fromlist=["x"])
    src = CG._tree_sources(str(REPO), "HEAD")
    # the sources path and the disk path agree on every gate whose working
    # copy equals HEAD's (a peer's uncommitted edit is the disk path's only)
    committed = dict(src)
    for rel in list(committed):
        p = REPO / rel
        if not p.exists() or p.read_text(encoding="utf-8", errors="replace").replace(
                "\r\n", "\n") != committed[rel]:
            committed.pop(rel)
    names = {k.rsplit("/", 1)[-1] for k in committed if k.startswith("scripts/mc_")}
    assert set(disk.in_place_writers(str(REPO), sources=committed)) == \
        {n for n in disk.in_place_writers(str(REPO)) if n in names}


# ----------------------------------------------------------- CL-241 --

def test_another_repository_commits_through_the_route(repo, tmp_path):
    vault = str(tmp_path / "vault")
    shutil.copytree(repo, vault)
    write(vault, "05-build/notes.md", "a row\n")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = TSC.main(["--repo", vault, "--claims", os.path.join(repo, ".git", "c.jsonl"),
                         "--session", "s1", "-m", "vault row", "05-build/notes.md"])
    assert code == 0, buf.getvalue()
    assert git(vault, "log", "-1", "--format=%(trailers:key=Commit-Route,valueonly)") == "safe_commit"
    assert git(vault, "diff", "--cached", "--name-only") == ""            # index re-synced
    assert git(repo, "log", "-1", "--format=%s") == "base"                # this repo untouched
