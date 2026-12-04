"""The run-of-record wrapper for F268 / CL-809 (session A11), pre-registered in
research/R-F268-live-order-path-four-steps.md section 7 (e91d586d), and named as the test's own
gate by its section 10 (0bc6bfed).

    py -3.14 scripts/mc_f268_record_run.py

It runs the gate under test, scripts/mc_f268_live_order_path.py, ONLY if that file's git blob at
HEAD and on disk is the pinned 4f1e57a1, and prints its output and verdict unchanged. A different
blob refuses (exit 2): the run would not be the pre-registered gate.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GATE = "scripts/mc_f268_live_order_path.py"
PINNED_BLOB = "4f1e57a1"

R24 = {
    "red": ["a gate blob other than the pinned 4f1e57a1 refuses with exit 2 (the plant: edit one byte)"],
    "green": ["the pinned gate runs and its verdict is passed through unchanged"],
    "same_path": "runs the pinned gate itself; changes nothing on its path",
    "seeds": {"fixed": [20261204, 20261205], "fresh": "the run day's ordinal (date.toordinal())"},
}


def _blob(args):
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True).stdout.strip()


def main() -> int:
    head = _blob(["rev-parse", f"HEAD:{GATE}"])
    disk = _blob(["hash-object", GATE])
    if not (head.startswith(PINNED_BLOB) and disk.startswith(PINNED_BLOB)):
        print(f"REFUSED: {GATE} is blob {disk[:8]} on disk, {head[:8]} at HEAD; pinned {PINNED_BLOB}")
        return 2
    r = subprocess.run([sys.executable, GATE], cwd=REPO)
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main())
