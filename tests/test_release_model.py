"""CL-244's full fix — the RELEASE MODEL (ledger addenda 717 and 783).

A release is a frozen, non-git export of ONE commit beside the repo, sharing
the live `data/` through a junction, carrying a stamp. These tests build a
tiny git repository per test and exercise the real modules on it:

* the export IS the commit (every blob id), byte-exact under autocrlf, with
  the excluded trees absent and the junctions reaching the live tree;
* PLANT: a working-tree file copied over an exported one is REFUSED by
  `verify` (manifest and commit) and by `adopt`; TWIN: the restored bytes
  verify again;
* adopt / rollback move the live tree's state and the `current` junction;
* `live_root`: a release answers for its live tree (`.env`, the ledger, the
  CL-167 store home), and its code identity is the stamp, never git;
* the path inventory: PLANT a loop that writes into the frozen copy — caught,
  the condition does not hold; TWIN a loop that writes only through the
  junction — holds; the budget terminates a loop that never ends;
* the manager: a root that is not the current release STANDS DOWN for start,
  restart and ensure; inside a release, a loop running other code is
  replaced and a loop whose release files changed on disk is refused.

Windows-only where a junction is made (`mklink /J`); the modules themselves
symlink elsewhere.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import live_root as LR          # noqa: E402
from adaptive_apex.governance import path_inventory as PI     # noqa: E402
from adaptive_apex.governance import release as R             # noqa: E402

NL = chr(10)
ON = dt.date(2026, 10, 17)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                          text=True, check=True, env=git_env.scrubbed()).stdout


@pytest.fixture
def tree(tmp_path):
    """A live tree with a commit: a loop script, tracked data, legend, artifacts."""
    live = tmp_path / "Live_Tree"
    live.mkdir()
    _git(live, "init", "-q")
    _git(live, "config", "user.email", "t@t")
    _git(live, "config", "user.name", "t")
    _git(live, "config", "core.autocrlf", "true")      # the estate's setting
    (live / "scripts").mkdir()
    (live / "scripts" / "loop_x.py").write_bytes(
        b"import pathlib" + b"\n" + b"REPO = pathlib.Path(__file__).resolve().parents[1]" + b"\n")
    (live / "data").mkdir()
    (live / "data" / "fixture.csv").write_bytes(b"a,b\n")
    (live / "legend").mkdir()
    (live / "legend" / "dead.py").write_bytes(b"x = 1\n")
    (live / "artifacts").mkdir()
    (live / "artifacts" / "record.json").write_bytes(b"{}\n")
    (live / "config.yaml").write_bytes(b"k: 1\n")
    _git(live, "add", "-A")
    _git(live, "commit", "-q", "-m", "one")
    sha = _git(live, "rev-parse", "HEAD").strip()
    (live / "data" / "live_store.jsonl").write_bytes(b'{"row": 1}\n')     # untracked live store
    (live / ".env").write_bytes(b"K=secret\n")
    (live / "MILESTONE_LEDGER.md").write_bytes(b"# ledger\n")
    return live, sha


def _export(live, sha, on=ON):
    rid = R.release_id_for(sha, on)
    dest = live.parent / "releases" / rid
    return dest, R.export(live, sha, dest, on=on)


# ──────────────────────────────────────────────────────────── the export

def test_the_export_is_the_commit_byte_exact_with_junctions_to_the_live_tree(tree):
    live, sha = tree
    (live / "scripts" / "loop_x.py").write_bytes(b"UNCOMMITTED EDIT\n")    # a dirty tree
    dest, st = _export(live, sha)
    assert st["tree_check"] == "the folder is the commit"
    assert st["release_id"] == f"r20261017-{sha[:7]}"
    # the COMMIT's bytes, LF, not the dirty working copy and not CRLF
    assert (dest / "scripts" / "loop_x.py").read_bytes().startswith(b"import pathlib\nREPO")
    assert not (dest / "legend").exists()
    assert (dest / "data").is_junction() and (dest / "artifacts").is_junction()
    assert (dest / "data" / "live_store.jsonl").exists()          # the live store, through the junction
    assert (dest / "data" / "fixture.csv").exists()               # tracked data reached live, never exported
    assert not (dest / ".env").exists()                            # a secret is never exported
    assert R.verify(dest).ok
    assert LR.stamp(dest)["live_root"] == str(live)


def test_a_release_is_written_once_and_never_inside_the_live_tree(tree):
    live, sha = tree
    dest, _ = _export(live, sha)
    with pytest.raises(R.ReleaseRefused):
        R.export(live, sha, dest, on=ON)
    with pytest.raises(R.ReleaseRefused):
        R.export(live, sha, live / "releases" / "x", on=ON)


def test_plant_a_working_tree_file_copied_into_a_release_is_refused_and_the_twin_verifies(tree):
    live, sha = tree
    dest, _ = _export(live, sha)
    good = (dest / "scripts" / "loop_x.py").read_bytes()
    (dest / "scripts" / "loop_x.py").write_bytes(b"UNCOMMITTED EDIT\n")     # the plant
    v = R.verify(dest)
    assert not v.ok
    assert any("manifest digest" in r for r in v.reasons)
    assert any("against commit" in r and "scripts/loop_x.py" in r for r in v.reasons)
    with pytest.raises(R.ReleaseRefused):
        R.adopt(live, dest, on=ON, by="test")
    (dest / "scripts" / "loop_x.py").write_bytes(good)                       # the twin
    assert R.verify(dest).ok


def test_a_removed_junction_is_a_verify_finding_and_removing_it_never_touches_the_live_store(tree):
    live, sha = tree
    dest, _ = _export(live, sha)
    R.remove_junction(dest / "data")
    assert (live / "data" / "live_store.jsonl").exists()
    v = R.verify(dest)
    assert not v.ok and any("data: not a junction" in r for r in v.reasons)
    with pytest.raises(R.ReleaseRefused):
        R.remove_junction(dest / "scripts")           # a real folder is never removed by this


# ──────────────────────────────────────────────────────────── adopt / rollback

def test_adopt_and_rollback_move_the_live_state_and_the_current_junction(tree):
    live, sha = tree
    r1, _ = _export(live, sha, ON)
    r2, _ = _export(live, sha, ON + dt.timedelta(days=1))
    assert LR.current_release(live) is None
    st = R.adopt(live, r1, on=ON, by="test")
    assert st["current"] == r1.name and st["previous"] is None
    assert os.path.realpath(r1.parent / "current") == os.path.realpath(r1)
    st = R.adopt(live, r2, on=ON, by="test")
    assert (st["current"], st["previous"]) == (r2.name, r1.name)
    st = R.rollback(live, on=ON, by="test", why="the twin")
    assert (st["current"], st["previous"]) == (r1.name, r2.name)
    assert os.path.realpath(r1.parent / "current") == os.path.realpath(r1)
    assert LR.current_release(live) == r1.parent / r1.name
    assert (live / LR.STATE_REL).is_file()                    # the state is a LIVE store, in data/
    assert [h["act"] for h in LR.release_state(live)["history"]] == ["adopt", "adopt", "rollback"]


def test_adopt_refuses_a_folder_not_named_by_its_release_id(tree):
    live, sha = tree
    rid = R.release_id_for(sha, ON)
    dest = live.parent / "releases" / "wrong-name"
    R.export(live, sha, dest, on=ON)
    with pytest.raises(R.ReleaseRefused, match="folder name"):
        R.adopt(live, dest, on=ON, by="test")
    assert rid  # the id the folder should have carried


# ──────────────────────────────────────────────────────────── live_root

def test_a_release_answers_for_its_live_tree_and_its_identity_is_the_stamp(tree):
    live, sha = tree
    dest, st = _export(live, sha)
    assert LR.root_of(dest / "scripts" / "loop_x.py") == dest
    assert LR.live_root(dest) == live and LR.live_root(live) == live
    assert LR.env_file(dest) == live / ".env"
    assert LR.ledger_path(dest) == live / "MILESTONE_LEDGER.md"
    ident = LR.code_identity(dest)
    assert ident == {"kind": "release", "release_id": st["release_id"], "commit": sha, "root": str(dest)}
    assert LR.code_hash(dest) == st["release_id"]
    assert LR.code_identity(live)["kind"] == "tree" and LR.code_identity(live)["commit"] == sha
    assert LR.code_hash(live) == sha


def test_code_hash_reads_unknown_where_neither_git_nor_a_stamp_answers(tmp_path):
    bare = tmp_path / "bare"
    bare.mkdir()
    assert LR.code_hash(bare) == "unknown"
    with pytest.raises(LookupError):
        LR.root_of(bare / "x.py")


def test_the_cl167_store_home_of_a_release_is_its_live_trees(tree):
    """The 2026-10-15 inventory's finding: from a release root the guard raised
    "not a git working tree" and failed OPEN. PLANT: a folder that is neither
    a release nor a tree still raises (the twin of the fix, not a blanket)."""
    from adaptive_apex.governance import live_stores as LS
    live, sha = tree
    dest, _ = _export(live, sha)
    assert LS.home(str(dest)) == LS.home(str(live))
    assert LS.is_live_tree(str(dest)) == LS.is_live_tree(str(live)) is True
    bare = live.parent / "neither"
    bare.mkdir()
    with pytest.raises(RuntimeError):
        LS.home(str(bare))


def test_secret_env_reads_the_live_trees_env_from_a_release(tree, monkeypatch):
    from adaptive_apex import secret_env as SE
    live, sha = tree
    dest, _ = _export(live, sha)
    assert SE.env_file_path(dest) == live / ".env"
    assert SE.from_env_file(SE.env_file_path(dest)) == {"K": "secret"}


# ──────────────────────────────────────────────────────────── the inventory

def _release_with_script(tmp_path, body_lines):
    live = tmp_path / "live"
    (live / "data" / "sub").mkdir(parents=True)
    (live / ".env").write_bytes(b"K=1\n")
    rel = tmp_path / "rel"
    (rel / "scripts").mkdir(parents=True)
    (rel / "config").mkdir()
    (rel / "config" / "c.yaml").write_bytes(b"a: 1\n")
    R.make_junction(rel / "data", live / "data")
    (rel / "scripts" / "loop.py").write_text(NL.join(body_lines) + NL, encoding="utf-8")
    return live, rel


def _run(tmp_path, live, rel, budget=60):
    return PI.run_loop_inventory("loop", "scripts/loop.py", [], release_root=str(rel),
                                 live_root=str(live), junctions=("data",),
                                 out_dir=str(tmp_path / "inv"), budget_seconds=budget)


def test_plant_a_loop_writing_into_the_frozen_copy_is_caught_by_the_inventory(tmp_path):
    live = tmp_path / "live"                      # named before the script that reads its .env
    live, rel = _release_with_script(tmp_path, [
        "import pathlib, os, subprocess",
        "REPO = pathlib.Path(__file__).resolve().parents[1]",
        "open(REPO/'config'/'c.yaml').read()",
        "open(REPO/'data'/'sub'/'store.jsonl','a').write('x')",
        "open(REPO/'scripts'/'scratch.txt','w').write('bad')",
        "open(os.path.join(" + repr(str(live)) + ", '.env')).read()",
        "subprocess.run(['git','rev-parse','HEAD'],cwd=str(REPO),capture_output=True)",
    ])
    r = _run(tmp_path, live, rel)
    assert r.ended == "exit 0", r.tail
    f = r.findings()
    assert [os.path.basename(p) for p in f[PI.INSIDE_WRITE]] == ["scratch.txt"]
    assert any("rev-parse" in g for g in f[PI.GIT])
    assert [os.path.basename(p) for p in f[PI.LIVE_DIRECT]] == [".env"]
    assert any(p.endswith("store.jsonl") for p in r.distinct(PI.JUNCTION))
    assert any(p.endswith("c.yaml") for p in r.distinct(PI.INSIDE_RELEASE))
    assert PI.condition_holds([r])["holds"] is False


def test_twin_a_loop_writing_only_through_the_junction_holds_the_condition(tmp_path):
    live, rel = _release_with_script(tmp_path, [
        "import pathlib",
        "REPO = pathlib.Path(__file__).resolve().parents[1]",
        "open(REPO/'config'/'c.yaml').read()",
        "open(REPO/'data'/'sub'/'ok.jsonl','a').write('x')",
    ])
    r = _run(tmp_path, live, rel)
    assert r.ended == "exit 0", r.tail
    v = PI.condition_holds([r])
    assert v["holds"] is True and v["inside_writes"] == {} and v["git_subprocesses"] == {}
    assert r.distinct(PI.PYCACHE) == []          # nothing of the interpreter's lands in the copy
    assert (live / "data" / "sub" / "ok.jsonl").read_text() == "x"


def test_the_budget_terminates_a_loop_that_never_ends_and_keeps_what_it_saw(tmp_path):
    live, rel = _release_with_script(tmp_path, [
        "import pathlib, time",
        "REPO = pathlib.Path(__file__).resolve().parents[1]",
        "open(REPO/'config'/'c.yaml').read()",
        "time.sleep(60)",
    ])
    r = _run(tmp_path, live, rel, budget=3)
    assert r.ended == "terminated at budget" and r.seconds < 30
    assert any(p.endswith("c.yaml") for p in r.distinct(PI.INSIDE_RELEASE))


def test_classify_separates_the_interpreters_files_and_pycache_from_outside(tmp_path):
    rel, live = str(tmp_path / "rel"), str(tmp_path / "live")
    kw = dict(release_root=rel, live_root=live, junctions=("data",))
    assert PI.classify(os.path.join(sys.prefix, "Lib", "os.py"), "READ", **kw) == PI.PYTHON
    assert PI.classify(os.path.join(rel, "adaptive_apex", "__pycache__", "x.pyc"), "WRITE", **kw) == PI.PYCACHE
    assert PI.classify(os.path.join(rel, "data", "x.jsonl"), "WRITE", **kw) == PI.JUNCTION
    assert PI.classify(os.path.join(rel, "scripts", "x.py"), "WRITE", **kw) == PI.INSIDE_WRITE
    assert PI.classify(os.path.join(rel, "scripts", "x.py"), "READ", **kw) == PI.INSIDE_RELEASE
    assert PI.classify(os.path.join(live, ".env"), "READ", **kw) == PI.LIVE_DIRECT
    assert PI.classify(os.path.join(str(tmp_path), "elsewhere.txt"), "READ", **kw) == PI.OUTSIDE


# ──────────────────────────────────────────────────────────── the manager

def _manager(tmp_root: Path, monkeypatch):
    spec = importlib.util.spec_from_file_location("daemon_manager_rm", HERE / "scripts" / "daemon_manager.py")
    dm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dm)
    monkeypatch.setattr(dm, "ROOT", str(tmp_root))
    monkeypatch.setattr(dm, "PID_DIR", str(tmp_root / "data" / "daemon"))
    (tmp_root / "scripts").mkdir(parents=True, exist_ok=True)
    (tmp_root / "scripts" / "dummy_loop.py").write_text("import time\nwhile True: time.sleep(0.2)\n", encoding="utf-8")
    (tmp_root / "logs").mkdir(exist_ok=True)
    dm.LOOPS = {"dummy": (["scripts/dummy_loop.py"], "logs/dummy.log")}
    monkeypatch.setattr(dm, "_watched", lambda name: ["scripts/dummy_loop.py"])
    monkeypatch.setattr(dm, "_store_guard", lambda name, action: None)
    return dm


def _stop_all(dm):
    for n in list(dm.LOOPS):
        dm.stop(n)


def test_a_root_that_is_not_the_current_release_stands_down(tmp_path, monkeypatch, capsys):
    """The tree's manager after cutover: start / restart / ensure refused,
    status and stop still answer."""
    tree_root = tmp_path / "tree"
    (tree_root / "data" / "governance").mkdir(parents=True)
    (tree_root / ".git").mkdir()
    dm = _manager(tree_root, monkeypatch)
    # no current release: the tree may act, as before
    assert dm._stand_down("ensure") is None
    # the live tree names a current release elsewhere
    cur = tmp_path / "releases" / "r20261017-0000000"
    cur.mkdir(parents=True)
    LR.write_release_state(tree_root, {"releases_dir": str(cur.parent), "current": cur.name,
                                       "previous": None, "history": []})
    assert "STAND DOWN" in dm.start("dummy")
    assert dm._read_pid("dummy") is None                       # nothing launched
    assert dm.ensure() == 0
    assert "STAND DOWN" in capsys.readouterr().out
    assert dm.main(["restart", "dummy"]) == 1
    assert dm.status() in (0, 1)                               # reading is never refused
    assert "stop" in dm.stop("dummy")                          # nor stopping


def test_inside_a_release_a_loop_on_other_code_is_replaced_and_a_tampered_release_is_refused(tmp_path, monkeypatch, capsys):
    live = tmp_path / "live"
    (live / "data" / "daemon").mkdir(parents=True)
    rel = tmp_path / "releases" / "r20261017-abcdef0"
    rel.mkdir(parents=True)
    (rel / "RELEASE.json").write_text(json.dumps({"release_id": rel.name, "commit": "abcdef0" * 5,
                                                   "live_root": str(live)}), encoding="utf-8")
    dm = _manager(rel, monkeypatch)
    monkeypatch.setattr(dm, "PID_DIR", str(live / "data" / "daemon"))   # shared through the junction in life
    LR.write_release_state(live, {"releases_dir": str(rel.parent), "current": rel.name,
                                  "previous": None, "history": []})
    assert dm._release_id() == rel.name and dm._stand_down("ensure") is None
    try:
        out = dm.start("dummy")
        assert "STARTED" in out
        rec = dm._read_pid("dummy")
        assert rec["release"] == rel.name and rec["root"] == str(rel) and rec["git_commit"] == "abcdef0" * 5
        # a loop recorded as running the working tree (release None): replaced
        rec["release"] = None
        with open(dm._pid_path("dummy"), "w", encoding="utf-8") as fh:
            json.dump(rec, fh)
        dm.ensure()
        text = capsys.readouterr().out
        assert "replacing with " + rel.name in text
        new = dm._read_pid("dummy")
        assert new["pid"] != rec["pid"] and new["release"] == rel.name
        # the same release but the frozen file changed on disk: REFUSED, kept running
        (rel / "scripts" / "dummy_loop.py").write_text("import time\nwhile True: time.sleep(0.3)\n", encoding="utf-8")
        dm.ensure()
        text = capsys.readouterr().out
        assert "CHANGED ON DISK" in text and "refused" in text
        assert dm._read_pid("dummy")["pid"] == new["pid"]
        # the record is written under ROOT's `data/` — the junction in life,
        # a plain folder in this test
        rows = [json.loads(l) for l in open(rel / "data" / "daemon" / "deploy_decisions.jsonl", encoding="utf-8")]
        actions = [r["action"] for r in rows if r["loop"] == "dummy"]
        assert "RESTART_RELEASE" in actions and actions[-1] == "REFUSE_TAMPERED", actions
        assert all(r.get("release") == rel.name for r in rows if r["action"] != "START" or r.get("release"))
    finally:
        _stop_all(dm)
