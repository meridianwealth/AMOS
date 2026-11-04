r"""Which tests a change owes, and where the suite's time goes (F139 / CL-554).

    py -3.14 tools/suite_time.py select --base SHA [--head HEAD] [--run] [-n 8]
    py -3.14 tools/suite_time.py select --paths a.py b.py [--run] [-n 8]
    py -3.14 tools/suite_time.py slow [--top 25] [--by-file]

`select` prints the closure set of `adaptive_apex/governance/test_select.py`,
with its version; `--run` runs it in parallel and prints collected and passed.
This is what `FIX_DRILL.md` step 18 owes a build. `slow` reads the durations
store every controller session writes (`adaptive_apex/governance/test_durations.py`).
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import test_durations as TD  # noqa: E402
from adaptive_apex.governance import test_select as TS  # noqa: E402


def changed_since(base: str, head: str) -> list:
    r = subprocess.run(["git", "diff", "--name-only", base, head], cwd=str(REPO), capture_output=True,
                       text=True, env=git_env.scrubbed())
    if r.returncode != 0:
        raise SystemExit(f"git diff failed: {r.stderr.strip()}")
    return [x for x in r.stdout.splitlines() if x.strip()]


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("--base")
    s.add_argument("--head", default="HEAD")
    s.add_argument("--paths", nargs="*")
    s.add_argument("--run", action="store_true")
    s.add_argument("-n", type=int, default=8)
    w = sub.add_parser("slow")
    w.add_argument("--top", type=int, default=25)
    w.add_argument("--by-file", action="store_true")
    a = ap.parse_args()
    if a.cmd == "slow":
        rows = TD.read()
        print(f"{len(rows)} session row(s) in {TD.record_path()}")
        for x in TD.slowest(rows, a.top, by_file=a.by_file):
            print(f"  {x['s']:>9.1f} s  {x['id']}  (workers {x.get('workers')})")
        return 0
    paths = a.paths if a.paths else (changed_since(a.base, a.head) if a.base else None)
    if not paths:
        ap.error("give --base or --paths")
    r = TS.select(paths, REPO)
    print(f"{r['version']}: {len(r['tests'])} of {r['of']} test file(s) for {len(r['changed'])} changed path(s)")
    if r["whole_suite"]:
        print("  the whole suite, because of: " + ", ".join(r["whole_suite"]))
    if r["unreached"]:
        print("  no test reaches: " + ", ".join(r["unreached"]))
    if not a.run:
        for t in r["tests"]:
            print("  " + t)
        return 0
    if not r["tests"]:
        print("  nothing to run")
        return 0
    argv = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-n", str(a.n),
            "--dist", "worksteal", "-rfE", *r["tests"]]
    return subprocess.run(argv, cwd=str(REPO), env=git_env.scrubbed()).returncode


if __name__ == "__main__":
    raise SystemExit(main())
