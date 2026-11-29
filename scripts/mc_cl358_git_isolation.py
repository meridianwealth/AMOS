r"""CL-358 gate — can a harness still write the repository it measures, does a
copy keep its history without the live GIT_DIR, and does the watcher tell a
harness's write from a session's? Research note
`research/R-CL358-git-isolation.md`.

    py -3.14 scripts/mc_cl358_git_isolation.py               # fixed seeds
    py -3.14 scripts/mc_cl358_git_isolation.py --seed 99     # plus a fresh one
    py -3.14 scripts/mc_cl358_git_isolation.py --record      # the dated record

SEALED. Every arm runs against a FAKE live repository built in a temporary
directory; the real repository is only READ (the census, and a `git archive`
of the pre-fold commit). Writes only with --record, through
`gate_report.write_record`.

ARMS
  LAUNCH   the 2026-10-22 shape: an estate copy (files, no .git) and a child
           that builds a "scratch" repo exactly as `mc_f21_commit_route.py`'s
           `World` did (init, config user t, core.autocrlf false, commit
           "base", inheriting its environment). PLANT: the child gets the
           old launcher env (GIT_DIR = the live git dir, GIT_WORK_TREE = the
           copy). TWIN: the copy gets `git_env.private_clone` and the child
           `git_env.scrubbed()`.
  INHERIT  the same child under a parent that ALREADY carries GIT_DIR (a
           user's shell, a hook). PLANT: the builder as written; TWIN: the
           builder taking its env from `git_env.scratch_env`.
  FIDELITY what the twin copy's git reads: HEAD, every branch, the commit
           count, the porcelain status, no origin, and `is_live_tree` False.
  POINTED  `git_env.pointed` on the live git dir (must refuse) and on a
           scratch git dir (must pass).
  WATCH    `repo_watch` over seven acts on the fake live repo: a routed
           commit, an evidence snapshot, a notes ref moved forward and a live
           store written (each must read CLEAN), and an unrouted commit, a
           `core.worktree` written, a rewound ref and a deleted ref (each
           must read SUSPECT).
  CENSUS   synthetic files (an unscrubbed `git init` builder and a
           `GIT_DIR` setter must be found; their converted twins must not),
           the working tree (0 findings) and the pre-fold commit (at least
           90 findings, by `git archive` into the scratch).
  SCRUB    `scrubbed` on a fixture environment against git's harness rule.

INVARIANTS (fixed before the first run):
  G1 LAUNCH plant: the fake live repo reads SUSPECT with COMMIT_UNROUTED and
     CONFIG_CHANGED (the incident, reproduced).
  G2 LAUNCH twin: the fake live repo reads CLEAN, and the child's commit
     "base" exists in its own scratch repo.
  G3 INHERIT plant SUSPECT; twin CLEAN with the commit in its scratch.
  G4 FIDELITY: HEAD, branches and commit count equal the live repo's, the
     status is the live tree's, no origin remote, and is_live_tree False.
  G5 POINTED: refuses the live git dir, passes a scratch one.
  G6 WATCH: the four expected acts CLEAN, the four harmful acts SUSPECT,
     each by its own named kind.
  G7 CENSUS: both plants found, both twins clean, working tree 0, pre-fold
     at least 90.
  G8 SCRUB: every GIT_* gone but the keep-list; extras applied after.

DETERMINISM: no randomness in any verdict; the seed only reorders the WATCH
acts (a fresh seed must give the same verdicts in any order).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report, git_env, repo_watch  # noqa: E402

FIXED_SEEDS = (20261023, 7)
PRE_FOLD = "90f30fbb5b1db5788359840382ccbd53d74f148b"
RECORD = REPO / "artifacts" / "mc_cl358_git_isolation" / "run_2026-10-23.json"

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["the old launcher's live GIT_DIR lets a scratch builder commit to the live repo (G1)",
            "an inherited GIT_DIR lets an unconverted scratch builder write the live repo (G3)",
            "pointed() refuses the live git dir (G5)",
            "an unrouted commit, core.worktree, a rewound ref and a deleted ref read SUSPECT (G6)",
            "an unscrubbed scratch builder and a GIT_DIR setter are found by the census (G7)"],
    "green": ["a private clone keeps the live repo CLEAN and the builder's commit in its scratch (G2)",
              "a scratch_env builder under an inherited GIT_DIR keeps the live repo CLEAN (G3)",
              "the copy reads the live history, branches and status (G4)",
              "a routed commit, an evidence snapshot, a notes move and a store write read CLEAN (G6)",
              "the converted twins and the working tree have no census finding (G7)"],
    "same_path": "plant and twin run the same child script, the same copy and the same watcher; only the environment the child receives differs",
    "seeds": {"fixed": [20261023, 7], "fresh": "--seed N, any integer"},
}

#: The 2026-10-22 builder, as `mc_f21_commit_route.py`'s World wrote it: it
#: INHERITS its environment. Held as text so this file's own census reads clean.
BUILDER = r'''
import os, subprocess, sys, tempfile
d = tempfile.mkdtemp(prefix="scratch_", dir=sys.argv[1])
def g(*a):
    e = dict(os.environ); e.pop("GIT_INDEX_FILE", None)
    subprocess.run(["git", *a], cwd=d, check=True, capture_output=True, env=e)
for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"), ("config", "user.name", "t"),
          ("config", "core.autocrlf", "false")):
    g(*a)
open(os.path.join(d, "f.md"), "w").write("base\n")
g("add", "f.md"); g("commit", "-q", "-m", "base")
print(d)
'''
#: The same builder, converted: its environment comes from git_env.
BUILDER_FIXED = BUILDER.replace(
    "e = dict(os.environ); e.pop(\"GIT_INDEX_FILE\", None)",
    "sys.path.insert(0, sys.argv[2]); from adaptive_apex.governance import git_env; e = git_env.scratch_env(d)")


def _rm(p) -> None:
    def onerr(func, path, _exc):
        try:
            os.chmod(path, 0o700)
            func(path)
        except OSError:
            pass
    shutil.rmtree(p, onerror=onerr)


def _g(repo, *a, extra=None, check=True) -> str:
    env = git_env.scratch_env(repo, GIT_AUTHOR_NAME="s", GIT_AUTHOR_EMAIL="s@s", GIT_COMMITTER_NAME="s",
                              GIT_COMMITTER_EMAIL="s@s", **(extra or {}))
    r = subprocess.run(["git", *a], cwd=str(repo), capture_output=True, text=True, env=env)
    if check and r.returncode:
        raise RuntimeError(f"git {a}: {r.stderr}")
    return r.stdout.strip()


def fake_live(root: Path) -> Path:
    """A small repository standing in for the live one: two branches, an
    evidence branch, a committed tree and an ignored data/ folder."""
    L = root / "live"
    (L / "data").mkdir(parents=True)
    _g(L, "init", "-q", "-b", "work")
    (L / "a.py").write_text("x = 1\n", encoding="utf-8")
    (L / ".gitignore").write_text("data/\n", encoding="utf-8")
    (L / "data" / "store.jsonl").write_text("{}\n", encoding="utf-8")
    _g(L, "add", "a.py", ".gitignore")
    _g(L, "commit", "-q", "-m", "one\n\nCommit-Route: safe_commit")
    _g(L, "branch", "evidence/live-stores")
    (L / "a.py").write_text("x = 2\n", encoding="utf-8")
    _g(L, "commit", "-q", "-am", "two\n\nCommit-Route: safe_commit")
    _g(L, "notes", "add", "-m", "n1", "HEAD")
    return L


def copy_files(L: Path, dest: Path) -> Path:
    shutil.copytree(L, dest, ignore=shutil.ignore_patterns(".git"))
    return dest


def run_child(script: str, scratch: Path, env: dict, cwd: Path) -> subprocess.CompletedProcess:
    f = scratch / "child.py"
    f.write_text(script, encoding="utf-8")
    return subprocess.run([sys.executable, str(f), str(scratch), str(REPO)], cwd=str(cwd),
                          capture_output=True, text=True, env=env)


def scratch_has_base(stdout: str) -> bool:
    d = (stdout or "").strip().splitlines()[-1:] or [""]
    if not d[0] or not os.path.isdir(os.path.join(d[0], ".git")):
        return False
    return _g(d[0], "log", "-1", "--format=%s", check=False) == "base"


def kinds(res: dict, level: str) -> set:
    return {x["kind"] for x in res["findings"] if x["level"] == level}


def arm_launch(root: Path) -> dict:
    out = {}
    for mode in ("plant", "twin"):
        L = fake_live(root / mode)
        C = copy_files(L, root / mode / "copy")
        # the scratch sits INSIDE the copy, the harness's working directory:
        # found by running (first run), a scratch outside it cannot `add`
        # under the inherited work tree, and the incident's commit did land
        sc = C / "scratch"
        sc.mkdir()
        before = repo_watch.fingerprint(L)
        if mode == "plant":
            env = git_env.scrubbed(GIT_DIR=str(L / ".git"), GIT_WORK_TREE=str(C))   # the old launcher
        else:
            git_env.private_clone(L, C)
            env = git_env.scrubbed()
        r = run_child(BUILDER, sc, env, C)
        res = repo_watch.compare(before, repo_watch.fingerprint(L))
        out[mode] = {"verdict": res["verdict"], "suspect": sorted(kinds(res, "SUSPECT")),
                     "builder_rc": r.returncode, "base_in_scratch": scratch_has_base(r.stdout),
                     "stderr": r.stderr[-300:]}
    return out


def arm_inherit(root: Path) -> dict:
    out = {}
    for mode, script in (("plant", BUILDER), ("twin", BUILDER_FIXED)):
        L = fake_live(root / ("inh_" + mode))
        sc = root / ("inh_" + mode) / "scratch"
        sc.mkdir()
        before = repo_watch.fingerprint(L)
        env = git_env.scrubbed(GIT_DIR=str(L / ".git"))          # the parent's own GIT_DIR
        r = run_child(script, sc, env, sc)
        res = repo_watch.compare(before, repo_watch.fingerprint(L))
        out[mode] = {"verdict": res["verdict"], "suspect": sorted(kinds(res, "SUSPECT")),
                     "builder_rc": r.returncode, "base_in_scratch": scratch_has_base(r.stdout),
                     "stderr": r.stderr[-300:]}
    return out


def arm_fidelity(root: Path) -> dict:
    from adaptive_apex.governance import live_stores
    L = fake_live(root / "fid")
    C = copy_files(L, root / "fid" / "copy")
    git_env.private_clone(L, C)
    heads = lambda r: _g(r, "for-each-ref", "--format=%(refname)%00%(objectname)", "refs/heads").splitlines()  # noqa: E731
    return {"head": _g(C, "rev-parse", "HEAD") == _g(L, "rev-parse", "HEAD"),
            "branches": heads(C) == heads(L),
            "count": _g(C, "rev-list", "--count", "HEAD") == _g(L, "rev-list", "--count", "HEAD"),
            "status": _g(C, "status", "--porcelain") == _g(L, "status", "--porcelain"),
            "no_origin": _g(C, "remote") == "",
            "not_live": live_stores.is_live_tree(str(C)) is False,
            "live_is_live": live_stores.is_live_tree(str(L)) is True}


def arm_pointed(root: Path) -> dict:
    L = fake_live(root / "ptd")
    sc = root / "ptd" / "s"
    sc.mkdir()
    _g(sc, "init", "-q")
    try:
        git_env.pointed(L / ".git", root, live=L)
        refused = False
    except git_env.LiveRepoRefused:
        refused = True
    env = git_env.pointed(sc / ".git", sc, live=L)
    return {"refuses_live": refused, "passes_scratch": env.get("GIT_DIR") == str(sc / ".git")}


def arm_watch(root: Path, seed: int) -> dict:
    acts = {
        "routed_commit": ("CLEAN", None),
        "evidence_snapshot": ("CLEAN", None),
        "notes_forward": ("CLEAN", None),
        "store_written": ("CLEAN", None),
        "unrouted_commit": ("SUSPECT", "COMMIT_UNROUTED"),
        "core_worktree": ("SUSPECT", "WORKTREE_SET"),
        "ref_rewound": ("SUSPECT", "REF_REWOUND"),
        "ref_deleted": ("SUSPECT", "REF_DELETED"),
    }
    order = sorted(acts)
    random.Random(seed).shuffle(order)
    out = {}
    for name in order:
        L = fake_live(root / f"w_{seed}_{name}")
        before = repo_watch.fingerprint(L, stores=True)
        if name == "routed_commit":
            (L / "a.py").write_text("x = 3\n", encoding="utf-8")
            _g(L, "commit", "-q", "-am", "three\n\nCommit-Route: safe_commit")
        elif name == "unrouted_commit":
            (L / "a.py").write_text("x = 3\n", encoding="utf-8")
            _g(L, "commit", "-q", "-am", "base")
        elif name == "evidence_snapshot":
            tree = _g(L, "rev-parse", "HEAD^{tree}")
            c = _g(L, "commit-tree", tree, "-p", "evidence/live-stores", "-m", "evidence snapshot 2026-10-23: 1 store(s)")
            _g(L, "update-ref", "refs/heads/evidence/live-stores", c)
        elif name == "notes_forward":
            _g(L, "notes", "append", "-m", "n2", "HEAD")
        elif name == "store_written":
            (L / "data" / "store.jsonl").write_text("{}\n{}\n", encoding="utf-8")
        elif name == "core_worktree":
            _g(L, "config", "core.worktree", str(root))
        elif name == "ref_rewound":
            _g(L, "update-ref", "refs/heads/work", "HEAD~1")
        elif name == "ref_deleted":
            _g(L, "update-ref", "-d", "refs/heads/evidence/live-stores")
        res = repo_watch.compare(before, repo_watch.fingerprint(L, stores=True))
        want, kind = acts[name]
        out[name] = {"verdict": res["verdict"], "want": want, "kind_named": kind is None or kind in kinds(res, "SUSPECT"),
                     "ok": res["verdict"] == want and (kind is None or kind in kinds(res, "SUSPECT"))}
    return out


CENSUS_FIXTURES = {
    "scripts/plant_builder.py": ("import subprocess\n"
                                 "def g(d, *a):\n    subprocess.run(['git', *a], cwd=d)\n"
                                 "subprocess.run(['git', 'init', '-q'], cwd='x')\n", True),
    "scripts/twin_builder.py": ("import subprocess\nfrom adaptive_apex.governance import git_env\n"
                                "subprocess.run(['git', 'init', '-q'], cwd='x', env=git_env.scratch_env('x'))\n", False),
    "scripts/plant_setter.py": ("import os\nenv = dict(os.environ)\nenv.update(GIT_DIR='x/.git')\n", True),
    "scripts/twin_setter.py": ("from adaptive_apex.governance import git_env\n"
                               "env = git_env.pointed('x/.git', 'x')\n", False),
}


def arm_census(root: Path) -> dict:
    syn = root / "census"
    found = {}
    for rel, (src, _plant) in CENSUS_FIXTURES.items():
        found[rel] = len(git_env.census_source(rel, src))
    fixtures_ok = all((found[r] > 0) == plant for r, (_s, plant) in CENSUS_FIXTURES.items())
    live = git_env.census(REPO)
    pre = syn / "prefold"
    pre.mkdir(parents=True)
    tar = syn / "pre.tar"
    with open(tar, "wb") as fh:
        subprocess.run(["git", "archive", "--format=tar", PRE_FOLD, *git_env.CENSUS_ROOTS, *git_env.CENSUS_FILES],
                       cwd=str(REPO), stdout=fh, check=True, env=git_env.scrubbed())
    with tarfile.open(tar) as tf:
        tf.extractall(pre, filter="data")
    names = [p.relative_to(pre).as_posix() for p in pre.rglob("*.py")]
    prefold = git_env.census(pre, names)
    return {"fixtures": found, "fixtures_ok": fixtures_ok, "live_findings": len(live),
            "live_first": live[:5], "prefold_findings": len(prefold)}


def arm_scrub() -> dict:
    fx = {"GIT_DIR": "a", "GIT_WORK_TREE": "b", "GIT_INDEX_FILE": "c", "GIT_CONFIG_GLOBAL": "d",
          "GIT_CONFIG_COUNT": "1", "GIT_COMMITTER_DATE": "e", "GIT_TRACE": "1", "GIT_TRACE2_EVENT": "f",
          "GIT_TEST_X": "1", "GIT_FOO_TEST": "1", "PATH": "p"}
    out = git_env.scrubbed(fx, GIT_AUTHOR_NAME="z")
    want = {"GIT_TRACE": "1", "GIT_TRACE2_EVENT": "f", "GIT_TEST_X": "1", "GIT_FOO_TEST": "1", "PATH": "p",
            "GIT_AUTHOR_NAME": "z"}
    return {"got": out, "ok": out == want}


def run(seeds) -> dict:
    root = Path(tempfile.mkdtemp(prefix="mc_cl358_"))
    try:
        res = {"launch": arm_launch(root), "inherit": arm_inherit(root), "fidelity": arm_fidelity(root),
               "pointed": arm_pointed(root), "watch": {str(s): arm_watch(root, s) for s in seeds},
               "census": arm_census(root), "scrub": arm_scrub()}
    finally:
        _rm(root)
    la, ih, c = res["launch"], res["inherit"], res["census"]
    inv = {
        "G1": la["plant"]["verdict"] == "SUSPECT" and {"COMMIT_UNROUTED", "CONFIG_CHANGED"} <= set(la["plant"]["suspect"]),
        "G2": la["twin"]["verdict"] == "CLEAN" and la["twin"]["base_in_scratch"],
        "G3": ih["plant"]["verdict"] == "SUSPECT" and ih["twin"]["verdict"] == "CLEAN" and ih["twin"]["base_in_scratch"],
        "G4": all(res["fidelity"].values()),
        "G5": all(res["pointed"].values()),
        "G6": all(a["ok"] for w in res["watch"].values() for a in w.values()),
        "G7": c["fixtures_ok"] and c["live_findings"] == 0 and c["prefold_findings"] >= 90,
        "G8": res["scrub"]["ok"],
    }
    res["invariants"] = inv
    res["plants_run"] = 5
    res["verdict"] = ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"
    return res


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    res = run(seeds)
    res["seeds"] = seeds
    text = json.dumps(res, indent=1, sort_keys=True, default=str)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
