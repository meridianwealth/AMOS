"""CL-931 measurement (F251, session A12, 2026-11-20): what an estate copy's own repository reads as deleted.

Makes the benchmark's estate copy of this tree and its private clone in a scratch folder, then reports:
  1. `git status` deletions in the copy, by top-level folder (what the copy's index claims and its disk lacks);
  2. `artifact_records.working_changes(copy)`: count and verdicts (the row's 2,524 claim);
  3. tracked paths INSIDE the copier's folders that the copy lacks (what `_ignore` drops of tracked files);
  4. with --scope-fix: the same after the fix under test, plus a planted rewrite and a planted deletion of a
     COPIED record (both must still read as losses) and a healthy append twin (must read kept).
Reads the source tree only; writes only under --scratch. No wall clock in any decision.

    py -3.14 research/measure_r_cl931_copy_scope.py --scratch DIR [--source PATH]
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.health import artifact_records as AR  # noqa: E402
from adaptive_apex.health import benchmark as bm  # noqa: E402


def git(work, *args):
    r = subprocess.run(["git", *args], cwd=work, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=git_env.scrubbed())
    return r.stdout


def report(work, label):
    st = git(work, "status", "--porcelain", "--untracked-files=no")
    dels = [l[3:] for l in st.splitlines() if l[:2].strip() == "D"]
    mods = [l[3:] for l in st.splitlines() if l[:2].strip() == "M"]
    by = collections.Counter(p.split("/")[0] if "/" in p else "(root)" for p in dels)
    wc = AR.working_changes(work)
    out = {"label": label, "status_deleted": len(dels), "status_modified": len(mods),
           "deleted_by_top": dict(by.most_common()),
           "working_changes": len(wc), "verdicts": dict(collections.Counter(c.verdict for c in wc)),
           "losses": len(AR.losses(wc))}
    print(json.dumps(out, indent=1), flush=True)
    return out, dels


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--scratch", required=True)
    a.add_argument("--source", default=ROOT)
    a.add_argument("--scope-fix", action="store_true")
    args = a.parse_args()
    work = os.path.join(args.scratch, "copy")
    t0 = time.monotonic()
    bm.make_estate_copy(args.source, work)
    t1 = time.monotonic()
    git_env.private_clone(args.source, work)
    print(f"copy {t1 - t0:.0f} s, clone {time.monotonic() - t1:.0f} s; HEAD "
          f"{git(work, 'rev-parse', '--short', 'HEAD').strip()}", flush=True)
    before, dels = report(work, "as copied")
    folders = bm.COPY_DIRS + bm.EXTRA_DIRS
    inside = [p for p in dels if any(p == f or p.startswith(f + "/") for f in folders)]
    print(f"tracked paths inside the copier's folders and absent: {len(inside)}: {inside[:20]}", flush=True)
    if not args.scope_fix:
        return 0
    # plants on COPIED records, after the clone, as every planter runs
    rec = sorted(p for p in git(work, "ls-files", *bm.EXTRA_DIRS).splitlines()
                 if p.endswith((".jsonl", ".json", ".md")) and os.path.getsize(os.path.join(work, p)) > 2)
    rewrite, delete, append = rec[0], rec[1], rec[2]
    # an uncopied record the copy never held, written after the clone (a planter's write): must be read
    marked = [l[2:] for l in git(work, "ls-files", "-v", "artifacts").splitlines() if l.startswith("S ")]
    print(f"marked skip-worktree under artifacts/: {len(marked)}", flush=True)
    out_scope = next(p for p in marked if p.endswith(".json"))
    os.makedirs(os.path.dirname(os.path.join(work, out_scope)), exist_ok=True)
    with open(os.path.join(work, out_scope), "wb") as fh:
        fh.write(b"{}\n")
    with open(os.path.join(work, rewrite), "rb") as fh:
        body = fh.read()
    with open(os.path.join(work, rewrite), "wb") as fh:
        fh.write(body[: len(body) // 2])
    os.remove(os.path.join(work, delete))
    with open(os.path.join(work, append), "ab") as fh:
        fh.write(b"\n")
    after, _ = report(work, "scope fix, planted rewrite + delete + benign append")
    wc = {c.path: c.verdict for c in AR.working_changes(work)}
    print(json.dumps({"rewrite": [rewrite, wc.get(rewrite)], "delete": [delete, wc.get(delete)],
                      "append": [append, wc.get(append)],
                      "uncopied_rewritten_after_clone": [out_scope, wc.get(out_scope)]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
