"""R-CL1082-1 (F35 / CL-1082, session A2): the F2-repair replication of run 2.

    py -3.14 scripts/mc_r_cl1082_1_run2_rep.py

PRE-REGISTERED in `research/R-CL1082-1-answered-later.md` section 9, committed in 8bc03fe1 before this file
existed. It checks the gate under test, `scripts/mc_r_cl1082_1_run2.py`, against its pinned blob, runs it
UNCHANGED with its output captured, and compares that output line by line with section 8's record
(`research/f35_runs/mc_r_cl1082_1_run2.txt`). Prints to stdout; writes nothing outside temporary directories.
"""
from __future__ import annotations

import contextlib
import io
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import scripts.mc_r_cl1082_1_run2 as GATE  # noqa: E402

PIN = "649e57451459533df3888f04a66cf584863ec369"
RECORD = REPO / "research" / "f35_runs" / "mc_r_cl1082_1_run2.txt"
R24 = {"red": GATE.R24["red"], "green": GATE.R24["green"],
       "same_path": "the gate under test, unchanged", "seeds": GATE.R24["seeds"]}


def main() -> int:
    blob = subprocess.run(["git", "hash-object", str(REPO / "scripts" / "mc_r_cl1082_1_run2.py")],
                          capture_output=True, text=True, cwd=REPO).stdout.strip()
    pinned = blob == PIN
    print(f"gate under test blob {blob} pinned {PIN}: match {pinned}")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = GATE.main()
    got = buf.getvalue().splitlines()
    want = [ln for ln in RECORD.read_text(encoding="utf-8").splitlines() if not ln.startswith("rc ")]
    diffs = [(i, w, g) for i, (w, g) in enumerate(zip(want, got)) if w != g]
    if len(want) != len(got):
        diffs.append((min(len(want), len(got)), f"<{len(want)} lines>", f"<{len(got)} lines>"))
    print(f"gate rc {rc}; replication against section 8's record: {len(diffs)} differing line(s)")
    for i, w, g in diffs[:40]:
        print(f"  line {i}: recorded {w!r}")
        print(f"  line {i}: now      {g!r}")
    live_only = all(("live reported" in w or w.startswith("  ADD-")) for _, w, _ in diffs if not w.startswith("<"))
    exact = not diffs
    ok = pinned and rc == 0 and (exact or live_only)
    print(f"exact {exact}; differences confined to live report lines {live_only if diffs else 'n/a'}")
    print("GREEN: replication reproduces run 2" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
