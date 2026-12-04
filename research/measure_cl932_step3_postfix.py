"""R-CL932 step 3: the POST-FIX rows of the nightly smoke test, read-only from the live durations store.

A row is post-fix when its commit contains 27ace47f (CL-909's build); time is not used. A row's seconds are the
WHOLE test (copy + clone + nightly), as in step 1. Also counts the rows where this test FAILED (a TIMEOUT under
NIGHTLY_BUDGET_S is a failure of the test), split pre-fix / post-fix.

    py -3.14 research/measure_cl932_step3_postfix.py [STORE]
"""
from __future__ import annotations

import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

KEY = "tests/test_health_nightly_smoke.py"
NODE = KEY + "::test_the_real_nightly_runs_clean_in_an_estate_copy"
FIX = "27ace47f"
BUDGET = 1105
DEFAULT = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\governance\test_durations.jsonl"
REPO = Path(__file__).resolve().parents[1]


def contains_fix(commit: str, cache: dict) -> bool:
    if not commit:
        return False
    if commit not in cache:
        r = subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", FIX, commit],
                           capture_output=True)
        cache[commit] = r.returncode == 0
    return cache[commit]


def main(path: str) -> int:
    cache: dict = {}
    pre, post, fails = [], [], {"pre": 0, "post": 0}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if KEY not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            f = (r.get("files") or {}).get(KEY)
            if not f or f.get("s") is None:
                continue
            s = float(f["s"])
            if s < 120:                          # skips, as step 1 (38-40 s)
                continue
            row = {"t": float(r["t"]), "s": s, "commit": (r.get("commit") or "")[:8], "lane": r.get("lane"),
                   "failed": NODE in (r.get("failed") or [])}
            side = "post" if contains_fix(r.get("commit") or "", cache) else "pre"
            (post if side == "post" else pre).append(row)
            fails[side] += row["failed"]
    print(f"store {path}")
    print(f"rows: pre-fix {len(pre)}, post-fix {len(post)}; failed: pre {fails['pre']}, post {fails['post']}")
    by: dict = {}
    for r in post:
        by.setdefault(time.strftime("%Y-%m-%d", time.gmtime(r["t"])), []).append(r)
    print("post-fix, whole test, by day: n, min / median / max, over the budget, failed")
    for d in sorted(by):
        xs = sorted(r["s"] for r in by[d])
        print(f"  {d}: n {len(xs)}, {xs[0]:.0f} / {statistics.median(xs):.0f} / {xs[-1]:.0f}, "
              f"over {sum(x > BUDGET for x in xs)}, failed {sum(r['failed'] for r in by[d])}")
    if post:
        xs = sorted(r["s"] for r in post)
        print(f"post-fix all: n {len(xs)}, min {xs[0]:.0f}, median {statistics.median(xs):.0f}, "
              f"p90 {xs[int(0.9 * (len(xs) - 1))]:.0f}, max {xs[-1]:.0f}; over {BUDGET}: "
              f"{sum(x > BUDGET for x in xs)}; nightly part (minus 90 s) max {xs[-1] - 90:.0f}")
        lanes: dict = {}
        for r in post:
            lanes.setdefault(r["lane"], []).append(r["s"])
        for k, v in sorted(lanes.items(), key=lambda kv: str(kv[0])):
            print(f"  lane {k}: n {len(v)}, median {statistics.median(v):.0f}, max {max(v):.0f}")
        fl = [r for r in post if r["failed"]]
        for r in fl[:10]:
            print(f"  FAILED post-fix: {time.strftime('%Y-%m-%d %H:%MZ', time.gmtime(r['t']))} {r['s']:.0f} s "
                  f"at {r['commit']} lane {r['lane']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT))
