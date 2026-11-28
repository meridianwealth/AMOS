r"""CL-837 (F234): how often does a builder's selection hold a LIVE-LANE test, and would
it have held the two that landed red? Read-only; prints, writes nothing.

    py -3.14 research/measure_cl837_live_lane_reach.py [--commits 300]

For each of the last N non-merge commits on HEAD's history it takes the commit's changed
paths and asks today's index (`test_select`, the tree this runs in) for the builder's
focused set (`test_select.direct` plus the changed tests) and for the closure set, then
counts the node ids `tests/live_state_tests.json` declares in each set's files.

LIMIT, STATED: the index and the manifest are TODAY's, applied to past changes, so a test
or an edge added since reads as if it had been there. The two named cases are checked by
name for that reason.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env, suite_lanes as LN, test_select as TS  # noqa: E402

CASES = {
    "d6118f40": "tests/test_cost_coverage.py::test_the_targeted_and_registered_universes_are_DISJOINT",
    "243d1fb3": "tests/test_claude_md_makes_no_stale_claims.py",
}


def git(*a: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=git_env.scrubbed()).stdout


def changed(commit: str) -> list:
    return [x for x in git("diff-tree", "--no-commit-id", "--name-only", "-r", commit).splitlines() if x.strip()]


def live_in(files, manifest) -> list:
    fs = set(files)
    return sorted(k for k in manifest if k.split("::", 1)[0] in fs)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--commits", type=int, default=300)
    a = ap.parse_args()
    idx = TS.index_for(str(REPO))
    man = LN.load(REPO)
    live_files = sorted({k.split("::", 1)[0] for k in man})
    print(f"manifest: {len(man)} live-state node(s) in {len(live_files)} file(s); index {TS.VERSION}, "
          f"{len(idx.tests)} test file(s)")

    print("\nTHE TWO NAMED CASES")
    for c, want in CASES.items():
        paths = changed(c)
        foc = set(TS.direct(paths, idx)) | {p for p in paths if p in idx.closures}
        clo = set(TS.select(paths, index=idx)["tests"])
        f_live, c_live = live_in(foc, man), live_in(clo, man)
        hit_f = [n for n in f_live if n.startswith(want)]
        hit_c = [n for n in c_live if n.startswith(want)]
        print(f"  {c}: {len(paths)} path(s); focused {len(foc)} file(s) holding {len(f_live)} live node(s); "
              f"closure {len(clo)} file(s) holding {len(c_live)}")
        print(f"     the node that landed red is in focused: {bool(hit_f)}; in closure: {bool(hit_c)}")

    commits = git("log", "--no-merges", f"-{a.commits}", "--format=%H").split()
    n = with_f = with_c = 0
    f_sizes, c_sizes = [], []
    for c in commits:
        paths = changed(c)
        if not paths:
            continue
        n += 1
        foc = set(TS.direct(paths, idx)) | {p for p in paths if p in idx.closures}
        sel = TS.select(paths, index=idx)
        f_live, c_live = live_in(foc, man), live_in(sel["tests"], man)
        with_f += bool(f_live)
        with_c += bool(c_live)
        if f_live:
            f_sizes.append(len(f_live))
        if c_live:
            c_sizes.append(len(c_live))

    def med(xs):
        xs = sorted(xs)
        return xs[len(xs) // 2] if xs else 0

    print(f"\nTHE LAST {n} COMMITS WITH A CHANGED PATH")
    print(f"  focused set holds a live-lane node: {with_f} of {n} ({100 * with_f / max(n, 1):.0f}%); "
          f"median {med(f_sizes)}, max {max(f_sizes or [0])} node(s) where it does")
    print(f"  closure set holds a live-lane node: {with_c} of {n} ({100 * with_c / max(n, 1):.0f}%); "
          f"median {med(c_sizes)}, max {max(c_sizes or [0])} node(s) where it does")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
