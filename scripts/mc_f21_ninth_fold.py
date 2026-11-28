"""The F21 ninth fold's gate (2026-11-12, session A5): CL-360, CL-453, CL-533.

Pre-registered in research/R-F21-governance-tooling-ninth.md §10 before its
first run:
  I1  every planted landed-tree import regression is refused; every healthy twin lands
  I2  a module that fails at HEAD too is never refused
  I3  an append made under `.lock` during a merge-forward is present afterwards,
      at every interleaving driven (before the re-read, in the window, after)
  I4  a cited prefix a blob also matches resolves to its commit; one two commits
      share reads AMBIGUOUS naming both; one the repository never held reads ABSENT
  I5  per world, the targeted check refuses exactly when the FULL import (every
      library module of both trees) finds a module newly failing

Every planted repository is built by git plumbing (hash-object, a private
index, write-tree, commit-tree) under its own tempfile.mkdtemp root removed in
a finally: this gate opens no file for writing. The record goes through
`gate_report.write_record` when --record is passed.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from adaptive_apex.governance import commit_guard as CG  # noqa: E402
from adaptive_apex.governance import done_index as DI  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import landed_imports as LI  # noqa: E402
from adaptive_apex.governance import locked_append as LA  # noqa: E402
from adaptive_apex.runtime import durable_replace as DR  # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests.
R24 = {
    "red": ["--plant-no-hint: resolve a cited prefix with `git show`'s untyped lookup; must break I4",
            "--plant-no-lock: the merge-forward takes no sidecar lock; must break I3",
            "--plant-landed-only: the import check drops the reverse importers; must break I1 and I5"],
    "green": ["I1, I2, I5 healthy: every random world's refusal agrees with the full-import oracle",
              "I3 healthy: the window append survives at every interleaving",
              "I4 healthy: the planted collisions resolve, read AMBIGUOUS and ABSENT as stated"],
    "same_path": "done_index.resolve_ref, commit_guard.sync_worktree and landed_imports.check over planted repositories",
    "seeds": {"fixed": [360, 453, 533], "fresh": "--seed <an unseen integer>, recorded in the record when run"},
}

STAMP_ENV = dict(GIT_AUTHOR_NAME="A U Thor", GIT_AUTHOR_EMAIL="a@example.invalid",
                 GIT_COMMITTER_NAME="A U Thor", GIT_COMMITTER_EMAIL="a@example.invalid",
                 GIT_AUTHOR_DATE="1700000000 +0000", GIT_COMMITTER_DATE="1700000000 +0000")
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
#: found offline by pure hashing (research §12)
PAIR = ("cl360 plant commit 10721", "cl360 plant commit 11463", "21a6f40")
TARGET = ("cl360 plant target", "cl360 blob 287769890\n", "22afc45")


def git(repo, *args, data=None, env=None):
    e = git_env.scratch_env(repo, **STAMP_ENV, **(env or {}))
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, env=e,
                       input=None if data is None else data.encode("utf-8"))
    if r.returncode != 0:
        raise RuntimeError(f"git {args[:2]}: {r.stderr.decode('utf-8', 'replace')[:200]}")
    return r.stdout.decode("utf-8", "replace").strip()


def new_repo(root):
    repo = os.path.join(root, "repo")
    os.makedirs(repo)
    git(repo, "init", "-q")
    return repo


def commit_files(repo, files, parent=None, msg="world"):
    """A commit whose tree is `files` ({path: text}), built in a private index."""
    # F21 / CL-134: a fixed digest, never the salted builtin hash(), so the
    # index file is named the same in every process (PYTHONHASHSEED)
    idx = os.path.join(os.path.dirname(repo),
                       "idx-" + hashlib.sha256(msg.encode("utf-8")).hexdigest()[:12])
    env = {"GIT_INDEX_FILE": idx}
    git(repo, "read-tree", "--empty", env=env)
    for path, text in sorted(files.items()):
        blob = git(repo, "hash-object", "-w", "--stdin", data=text)
        git(repo, "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}", env=env)
    tree = git(repo, "write-tree", env=env)
    args = ["commit-tree", tree, "-m", msg] + (["-p", parent] if parent else [])
    return git(repo, *args)


# ----------------------------------------------------------------- I4 (CL-360)
def arm_360(seed, plant_no_hint):
    rng = random.Random(seed)
    root = tempfile.mkdtemp(prefix="mc-f21n-360-")
    bad = []
    try:
        repo = new_repo(root)
        resolve = DI.resolve_ref
        if plant_no_hint:
            def resolve(ref, repo=None):
                r = subprocess.run(["git", "-C", str(repo), "show", "-s", "--format=%H", ref],
                                   capture_output=True, text=True, env=git_env.scratch_env(repo))
                return ((DI.REF_RESOLVED, r.stdout.strip(), (r.stdout.strip(),))
                        if r.returncode == 0 else (DI.REF_ABSENT, None, ()))
        target = git(repo, "commit-tree", EMPTY_TREE, "-m", TARGET[0])
        git(repo, "hash-object", "-w", "--stdin", data=TARGET[1])
        if resolve(TARGET[2], repo=repo)[:2] != (DI.REF_RESOLVED, target):
            bad.append("blob-shared prefix did not resolve to its commit")
        a = git(repo, "commit-tree", EMPTY_TREE, "-m", PAIR[0])
        b = git(repo, "commit-tree", EMPTY_TREE, "-m", PAIR[1])
        st, full, cands = resolve(PAIR[2], repo=repo)
        if st != DI.REF_AMBIGUOUS or set(cands) != {a, b}:
            bad.append(f"commit-pair prefix read {st}")
        for i in range(20):
            c = git(repo, "commit-tree", EMPTY_TREE, "-m", f"random {seed} {i} {rng.random()}")
            n = rng.randint(7, 12)
            if resolve(c[:n], repo=repo)[:2] != (DI.REF_RESOLVED, c):
                bad.append(f"random commit {c[:12]} at {n} chars")
        if resolve("6f0f063", repo=repo)[0] != DI.REF_ABSENT:
            bad.append("an unknown prefix did not read ABSENT")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return {"bad": len(bad), "examples": bad[:3]}


# ----------------------------------------------------------------- I3 (CL-453)
def arm_453(seed, plant_no_lock):
    rng = random.Random(seed)
    out = {}
    for when in ("before_reread", "in_window", "after_rename"):
        lost = 0
        for k in range(4):
            root = tempfile.mkdtemp(prefix="mc-f21n-453-")
            try:
                repo = new_repo(root)
                n = rng.randint(200, 3000)
                base = "".join(f"line {i}\n" for i in range(n))
                committed = base + "## Addendum 1 committed\n"
                full = os.path.join(repo, "MILESTONE_LEDGER.md")
                DR.write_text(full, base + "## Addendum 2 peer\n")   # the working copy
                line = f"## Addendum 3 appended {when} {k}"
                r, txt = drive(repo, full, base, committed, line, when, plant_no_lock)
                if line not in txt:
                    lost += 1
            finally:
                shutil.rmtree(root, ignore_errors=True)
        out[when] = lost
    return {"bad": sum(out.values()), "lost_by_interleaving": out}


def drive(repo, full, base, committed, line, when, plant_no_lock):
    th = []

    def app():
        t = threading.Thread(target=LA.append_line, args=(full, line), kwargs={"timeout": 30})
        t.start()
        th.append(t)
        t.join(timeout=0.3)
    patches = []
    if when == "before_reread":
        # during the merge itself: the first `git merge-file` call
        real_git = CG._git
        fired = []

        def git_then_append(*a, **k):
            r = real_git(*a, **k)
            if "merge-file" in a and not fired:
                fired.append(1)
                app()
            return r
        patches.append(("_git", real_git, git_then_append))
    elif when == "in_window":
        real = CG.tempfile.mkstemp
        patches.append(("mkstemp", real, lambda *a, **k: (app(), real(*a, **k))[1]))
    if plant_no_lock:
        patches.append(("sidecar_lock", CG.sidecar_lock, lambda *a, **k: contextlib.nullcontext()))
    try:
        for name, _real, fake in patches:
            if name == "mkstemp":
                CG.tempfile.mkstemp = fake
            else:
                setattr(CG, name, fake)
        r = CG.sync_worktree(repo, "MILESTONE_LEDGER.md", base, committed)
    finally:
        for name, real_, _fake in patches:
            if name == "mkstemp":
                CG.tempfile.mkstemp = real_
            else:
                setattr(CG, name, real_)
    if when == "after_rename":
        app()
    for t in th:
        t.join(timeout=30)
    with open(full, encoding="utf-8") as fh:
        return r, fh.read()


# ----------------------------------------------------------- I1, I2, I5 (CL-533)
def world(rng):
    """A random package: modules m0..mk with import-time chains, a definition
    module, a guarded tool, and an unguarded script; and one mutation."""
    k = rng.randint(3, 7)
    files = {"adaptive_apex/__init__.py": "", "tools/__init__.py": "",
             "adaptive_apex/defs.py": "class C:\n    def __init__(self, a):\n        self.a = a\n",
             "scripts/run.py": "print('runs')\n"}
    for i in range(k):
        dep = rng.randrange(i) if i and rng.random() < 0.6 else None
        body = "from adaptive_apex.defs import C\n"
        if dep is not None:
            body += f"from adaptive_apex import m{dep}\n"
        body += f"X{i} = C(a={i})\n" if rng.random() < 0.7 else f"def f{i}():\n    return C(a={i})\n"
        files[f"adaptive_apex/m{i}.py"] = body
    files["tools/gen.py"] = ("from adaptive_apex.defs import C\nG = [C(a=0)]\n\n"
                             "if __name__ == '__main__':\n    print(G)\n")
    kind = rng.choice(["keyword", "signature", "syntax", "inherited", "healthy", "both_halves"])
    head = dict(files)
    change = {}
    if kind == "keyword":
        change["tools/gen.py"] = files["tools/gen.py"].replace("C(a=0)", "C(a=0, founded_on=1)")
    elif kind == "signature":
        change["adaptive_apex/defs.py"] = "class C:\n    def __init__(self, b):\n        self.b = b\n"
    elif kind == "syntax":
        change["scripts/run.py"] = "print('broken'\n"
    elif kind == "inherited":
        head["adaptive_apex/m0.py"] = "from adaptive_apex.defs import Nope\n"
        change["adaptive_apex/defs.py"] = files["adaptive_apex/defs.py"] + "V = 2\n"
    elif kind == "healthy":
        change["adaptive_apex/defs.py"] = files["adaptive_apex/defs.py"] + "V = 2\n"
    else:
        change["tools/gen.py"] = files["tools/gen.py"].replace("C(a=0)", "C(a=0, founded_on=1)")
        change["adaptive_apex/defs.py"] = ("class C:\n    def __init__(self, a, founded_on=None):\n"
                                           "        self.a = a\n")
    return kind, head, change


def full_import_oracle(repo, commit):
    root = tempfile.mkdtemp(prefix="mc-f21n-oracle-")
    try:
        tree = LI.export(repo, commit, Path(root) / "t")
        texts = LI._library_texts(tree)
        libs = sorted(r for r, s in texts.items() if LI.is_library(r, s))
        st = LI.import_status(tree, libs, 120) or {}
        st.update(LI.compile_status(tree, sorted(r for r in texts if r not in libs)))
        return st
    finally:
        shutil.rmtree(root, ignore_errors=True)


def arm_533(seed, plant_landed_only, n=30):
    rng = random.Random(seed)
    bad, kinds = [], {}
    real_targets = LI.targets
    if plant_landed_only:
        def landed_only(root, landed):
            libs, comp = real_targets(root, landed)
            return [r for r in libs if r in set(landed)], comp
        LI.targets = landed_only
    try:
        for w in range(n):
            kind, head_files, change = world(rng)
            kinds[kind] = kinds.get(kind, 0) + 1
            root = tempfile.mkdtemp(prefix="mc-f21n-533-")
            try:
                repo = new_repo(root)
                head = commit_files(repo, head_files, msg=f"head {seed} {w}")
                planned = {p: ("100644", git(repo, "hash-object", "-w", "--stdin", data=t))
                           for p, t in change.items()}
                new = commit_files(repo, dict(head_files, **change), parent=head, msg=f"new {seed} {w}")
                rd = LI.check(repo, head, planned)
                before, after = full_import_oracle(repo, head), full_import_oracle(repo, new)
                newly = sorted(m for m, v in after.items() if v != "OK" and before.get(m, "OK") == "OK")
                refused = bool(rd.refused)
                if refused != bool(newly):
                    bad.append(f"{kind}: refused={refused} oracle newly failing={newly}")
                if kind == "inherited" and any(r == "adaptive_apex/m0.py" for r, _ in rd.refused):
                    bad.append("inherited module refused (I2)")
                if kind in ("healthy", "both_halves", "inherited") and rd.state != LI.CLEAN:
                    bad.append(f"{kind}: read {rd.state}")
            finally:
                shutil.rmtree(root, ignore_errors=True)
    finally:
        LI.targets = real_targets
    return {"bad": len(bad), "worlds": n, "kinds": kinds, "examples": bad[:4]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--on", default=datetime.date.today().isoformat())
    ap.add_argument("--record")
    ap.add_argument("--plant-no-hint", action="store_true")
    ap.add_argument("--plant-no-lock", action="store_true")
    ap.add_argument("--plant-landed-only", action="store_true")
    ap.add_argument("--worlds", type=int, default=30)
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + (a.seed or [])
    planted = [n for n, on in (("no-hint", a.plant_no_hint), ("no-lock", a.plant_no_lock),
                               ("landed-only", a.plant_landed_only)) if on]
    report = {"on": a.on, "seeds": seeds, "plants": planted}
    report["I4"] = {s: arm_360(s, a.plant_no_hint) for s in seeds}
    report["I3"] = {s: arm_453(s, a.plant_no_lock) for s in seeds}
    report["I1_I2_I5"] = {s: arm_533(s, a.plant_landed_only, a.worlds) for s in seeds}
    checks = {
        "I4_refs": all(v["bad"] == 0 for v in report["I4"].values()),
        "I3_window_append_survives": all(v["bad"] == 0 for v in report["I3"].values()),
        "I1_I2_I5_agrees_with_full_import": all(v["bad"] == 0 for v in report["I1_I2_I5"].values()),
    }
    report["checks"] = checks
    failed = [k for k, v in checks.items() if not v]
    report["verdict"] = (("GREEN" if not failed else "RED") + f" - {len(checks) - len(failed)} of "
                         f"{len(checks)}" + (f"; FAILED {failed}" if failed else ""))
    print(json.dumps(report, indent=1, sort_keys=True, default=str)[:6000])
    print("VERDICT:", report["verdict"])
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(report, indent=1, sort_keys=True, default=str), a.record)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
