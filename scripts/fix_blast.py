"""I41 HC-FIX-BLAST — what ELSE did this change move? (ruling R-24 (b))

THE GAP, NAMED (R3). A fix lands on its own test and the full suite. Neither
says which OTHER questions the nightly answers differently because of it: a
fix to one lens that shifts a second lens's reading ships green, and the
first anyone hears of it is a receipt the next morning. "The fixes are
precise and they don't break anything else" (Hussain, addendum 549) needs a
reading, not a belief.

WHAT THIS DOES. Two copies of the estate, both with tonight's live stores:
  BEFORE   the tracked files as they are at a git revision (HEAD by default),
           taken with `git archive` — never a stash, never a checkout;
  AFTER    the working tree as it is now.
The real nightly runs in each (same run day, same seed) and the receipts are
diffed per question: outcome moved, question appeared, question vanished.
The tool LISTS; it does not grade — a moved question is intended or it is a
finding, and the commit's addendum must say which (the pin in
tests/test_fix_blast.py reads the artifact against the newest addendum).

A fix with an empty blast beyond the questions it claims has not broken
anything else, as far as the nightly can tell. A fix that moves an
unclaimed question has, by definition.

Usage:
    python scripts/fix_blast.py [--base HEAD] [--run-on YYYY-MM-DD] [--seed 7]
                                [--out artifacts/fix_blast/<run_on>.json]
Writes the diff; prints the moved questions.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from typing import Dict, List, Optional

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import git_env, repo_watch  # noqa: E402
from adaptive_apex.health import benchmark as bm              # noqa: E402

NIGHTLY = os.path.join("scripts", "run_health_checker.py")


def _remove(path: str) -> None:
    def retry(func, target, _exc):
        try:
            os.chmod(target, 0o700)
            func(target)
        except OSError:
            pass
    shutil.rmtree(path, onerror=retry)


def _env(work: str) -> dict:
    """CL-358 (2026-10-23): the copy carries its OWN repository
    (`git_env.private_clone`, made before the nightly runs), so the child
    gets NO GIT_DIR. Before this, GIT_DIR named the LIVE .git and a harness's
    scratch commit landed on the live branch (fb81af0)."""
    return git_env.scrubbed(GIT_OPTIONAL_LOCKS="0", PYTHONIOENCODING="utf-8",
                            PYTHONDONTWRITEBYTECODE="1")


#: What the revision supplies: CODE. Everything else — the stores under
#: data/, and config/, which holds files the daemons rewrite
#: (instrument_universe_discovered.yaml grew 4,394 uncommitted lines on
#: 2026-10-03) — comes from the live tree in BOTH copies, so the diff is the
#: code's. A fix to config is the operator's to blast with --include-config.
CODE_DIRS = ("adaptive_apex", "scripts", "tools", "tests")


def tracked_at(rev: str, dest: str, include_config: bool) -> List[str]:
    """The tracked CODE at ``rev`` under ``dest`` via `git archive` (never a
    stash, never a checkout). Returns the extracted paths. `git archive`
    stamps every file with the commit time; the caller restores the live
    tree's mtimes so age-based readings do not differ by construction."""
    roots = list(CODE_DIRS) + (["config"] if include_config else [])
    tracked_root = subprocess.run(["git", "ls-files", "-z", "--", "*.py", "*.yaml", "*.yml", "*.md", "*.txt"],
                                  cwd=REPO, capture_output=True, text=True).stdout.split(chr(0))
    roots += [n for n in tracked_root if n and "/" not in n and not n.startswith(("~$", ".env"))]
    tar = os.path.join(dest, "_rev.tar")
    with open(tar, "wb") as fh:
        subprocess.run(["git", "archive", "--format=tar", rev, *roots],
                       cwd=REPO, stdout=fh, check=True)
    names = []
    with tarfile.open(tar) as tf:
        names = [m.name for m in tf.getmembers() if m.isfile()]
        tf.extractall(dest)
    os.remove(tar)
    return names


def make_before(live: str, dest: str, rev: str, include_config: bool = False,
                stores: str = None) -> None:
    """A copy whose code is the revision's and whose stores — and config,
    unless asked — are tonight's, with the live tree's file times.

    F20 / CL-993 (2026-11-30): ``data/`` comes from ``stores`` (default
    `benchmark.stores_root(live)`, the §28.F live tree), the same root the
    after-copy's `make_estate_copy` takes it from, so a blast run from a
    session's worktree compares two copies of the LIVE stores, not two copies
    of the worktree's store-less residue."""
    stores = stores or bm.stores_root(live)
    os.makedirs(dest)
    names = tracked_at(rev, dest, include_config)
    for rel in names:
        src = os.path.join(live, rel)
        if os.path.exists(src):
            st = os.stat(src)
            os.utime(os.path.join(dest, rel), (st.st_atime, st.st_mtime))
    for d in ("data",) + (() if include_config else ("config",)) + bm.EXTRA_DIRS:
        src = os.path.join(stores if d in bm.STORE_DIRS else live, d)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(dest, d), ignore=bm._ignore, dirs_exist_ok=True)
    # data-like root files (the scorecard workbook, pages) are the live tree's
    for n in os.listdir(live):
        p = os.path.join(live, n)
        if (os.path.isfile(p) and n.lower().endswith((".xlsx", ".html", ".js"))
                and not n.startswith(("~$", ".env"))):
            shutil.copy2(p, os.path.join(dest, n))
    # F105 (CL-375): the before-copy carries tonight's stores but never their
    # authority: arm files and lock-holder records are removed.
    from adaptive_apex.runtime.money_path import scrub_copy
    scrub_copy(dest)


def changed_files(rev: str) -> List[str]:
    """Tracked files that differ between the revision and the working tree —
    in a shared tree, not all of them are this change's; the reader attributes."""
    out = subprocess.run(["git", "diff", "--name-only", rev, "--"] + list(CODE_DIRS),
                         cwd=REPO, capture_output=True, text=True).stdout.split()
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "--"] + list(CODE_DIRS),
                               cwd=REPO, capture_output=True, text=True).stdout.split()
    return sorted(set(out) | {u + " (untracked)" for u in untracked})


def run_nightly(work: str, run_on: str, seed: str) -> dict:
    if not os.path.isdir(os.path.join(work, ".git")):
        git_env.private_clone(REPO, work)        # CL-358: the copy's own history
    t0 = time.time()
    r = subprocess.run([sys.executable, NIGHTLY, "--run-on", run_on, "--seed", seed],
                       cwd=work, env=_env(work), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return {"rc": r.returncode, "seconds": round(time.time() - t0, 1),
            "stderr_tail": r.stderr[-600:]}


def receipts_for(work: str, run_on: str) -> Dict[str, str]:
    """question_id -> outcome for the run day, last receipt per question."""
    out: Dict[str, str] = {}
    path = os.path.join(work, "data", "health", "harness_ledger.jsonl")
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get("run_on") == run_on and r.get("checker") != "CAPABILITY":
                out[str(r.get("question_id"))] = str(r.get("outcome"))
    return out


#: Questions coupled to LIVE state or to the clock rather than to the code:
#: they move between any two runs and say nothing about the change. Found
#: on the first reading (2026-10-03): the daemon fingerprint compares the
#: copy's code with the daemons actually running, so a copy at an older
#: revision always differs; a liveness age crosses a day boundary between
#: runs a minute apart. Listed apart, never counted as the change's.
STATE_COUPLED = ("HC.daemon_code",)


def blast(before: Dict[str, str], after: Dict[str, str],
          after2: Optional[Dict[str, str]] = None) -> dict:
    """The diff before -> after, less the NOISE: questions that differ between
    two runs of the SAME code (after vs after2) move on their own and are
    listed apart; state-coupled questions likewise."""
    noise = set()
    if after2 is not None:
        noise = {q for q in set(after) | set(after2) if after.get(q) != after2.get(q)}
    moved_all = {q: {"before": before[q], "after": after[q]}
                 for q in sorted(set(before) & set(after)) if before[q] != after[q]}
    moved = {q: v for q, v in moved_all.items() if q not in noise and q not in STATE_COUPLED}
    set_aside = {q: dict(v, why=("flaps between two runs of the same code" if q in noise
                                 else "coupled to live state, not to the code"))
                 for q, v in moved_all.items() if q in noise or q in STATE_COUPLED}
    appeared = sorted(q for q in set(after) - set(before) if q not in noise)
    vanished = sorted(q for q in set(before) - set(after) if q not in noise)
    return {"moved": moved, "set_aside": set_aside, "noise": sorted(noise),
            "appeared": appeared, "vanished": vanished,
            "questions_before": len(before), "questions_after": len(after)}


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="HEAD")
    ap.add_argument("--run-on", default=_dt.date.today().isoformat())
    ap.add_argument("--seed", default="7")
    ap.add_argument("--out", default=None)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--include-config", action="store_true",
                    help="take config/ from the revision too (a config fix's blast)")
    args = ap.parse_args()
    scratch = tempfile.mkdtemp(prefix="fix_blast_")
    before_dir, after_dir = os.path.join(scratch, "before"), os.path.join(scratch, "after")
    try:
        make_before(REPO, before_dir, args.base, args.include_config)
        bm.make_estate_copy(REPO, after_dir)
        rb = run_nightly(before_dir, args.run_on, args.seed)
        ra = run_nightly(after_dir, args.run_on, args.seed)
        b = receipts_for(before_dir, args.run_on)
        a = receipts_for(after_dir, args.run_on)
        # the noise pair: the after-copy run again, same code, same inputs
        ra2 = run_nightly(after_dir, args.run_on, args.seed)
        a2 = receipts_for(after_dir, args.run_on)
        base_sha = subprocess.run(["git", "rev-parse", "--short", args.base], cwd=REPO,
                                  capture_output=True, text=True).stdout.strip()
        result = {"run_on": args.run_on, "seed": args.seed, "base": args.base, "base_sha": base_sha,
                  "code_files_differing": changed_files(args.base),
                  "before_run": rb, "after_run": ra, "after_run_2": ra2, **blast(b, a, a2),
                  "basis": "the real nightly on two estate copies with tonight's stores: "
                           "code at the base revision vs the working tree"}
        out = args.out or os.path.join(REPO, "artifacts", "fix_blast", f"{args.run_on}.json")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=1, sort_keys=True)
        print(f"FIX BLAST {base_sha} -> working tree, run day {args.run_on}: "
              f"{len(result['moved'])} moved beyond noise, {len(result['appeared'])} appeared, "
              f"{len(result['vanished'])} vanished, {len(result['set_aside'])} set aside "
              f"(before rc={rb['rc']} {rb['seconds']}s, after rc={ra['rc']} {ra['seconds']}s)")
        for q, v in result["moved"].items():
            print(f"  MOVED     {q}: {v['before']} -> {v['after']}")
        for q in result["appeared"]:
            print(f"  APPEARED  {q}: {a[q]}")
        for q in result["vanished"]:
            print(f"  VANISHED  {q}: was {b[q]}")
        for q, v in result["set_aside"].items():
            print(f"  set aside {q}: {v['before']} -> {v['after']} ({v['why']})")
        if result["noise"]:
            print(f"  noise (flaps run to run): {', '.join(result['noise'])}")
        print(f"  code differing from {base_sha}: {', '.join(result['code_files_differing'][:12])}"
              + (" …" if len(result["code_files_differing"]) > 12 else ""))
        print("written:", out)
        return 0 if rb["rc"] == 0 and ra["rc"] == 0 else 1
    finally:
        if not args.keep:
            _remove(scratch)


if __name__ == "__main__":
    with repo_watch.watched("fix_blast", REPO):      # CL-358: report mode
        rc = main()
    raise SystemExit(rc)
