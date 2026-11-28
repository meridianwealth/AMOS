r"""CL-837 (F234): REPLAY the live-lane leg on the commits that landed a live-state pin red.

    py -3.14 research/replay_cl837_live_lane.py [--work C:/t/x]

Each case is a real commit, read as the builder's tree would have been read just before it
landed: the snapshot is the commit, the unchanged commit is its first parent, and the
selection is the builder's focused set for the commit's changed paths (today's index).
`live_lane_check.run` then does exactly what `tools/suite_time.py focused --run` does.
It reads the live stores read-only through the sealed live lane and writes nothing but
its work folder, which it removes.

    d6118f40  CL-694 registered 32 instruments; the count pin of test_cost_coverage went red (CL-823)
    c4767934  the fix of that pin: the same node must read green

EXPECTED, written before the first run: d6118f40 reads RED with the pin labelled as this
change's (it passed at the parent); c4767934 reads the pin passed.

LIMIT, STATED: the live stores are TODAY's, not those of the day each commit landed, so any
other node's outcome is today's reading of old code; only the named pin is the claim.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env, live_lane_check as LLC  # noqa: E402
from adaptive_apex.governance import test_select as TS  # noqa: E402

PIN = "tests/test_cost_coverage.py::test_the_targeted_and_registered_universes_are_DISJOINT"
CASES = (("d6118f40", "failed", LLC.NEW), ("c4767934", "passed", None))


def git(*a: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=git_env.scrubbed()).stdout.strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=None)
    a = ap.parse_args()
    idx = TS.index_for(str(REPO))
    ok = True
    for i, (c, want, label) in enumerate(CASES):
        full, parent = git("rev-parse", c), git("rev-parse", c + "^")
        paths = [x for x in git("diff-tree", "--no-commit-id", "--name-only", "-r", full).splitlines() if x.strip()]
        foc = sorted(set(TS.direct(paths, idx)) | {p for p in paths if p in idx.closures})
        # the manifest as that commit declared it is read by the lane itself; the selection is by file
        t0 = time.monotonic()
        r = LLC.run(REPO, foc, snapshot=lambda t, full=full: full, head=lambda t, parent=parent: parent,
                    work=(Path(a.work) / f"case{i}") if a.work else None)
        got = (r["outcomes"].get(PIN) or {}).get("outcome")
        red = r["red"].get(PIN) or {}
        good = got == want and (label is None or red.get("label") == label)
        ok &= good
        print(f"{c}: focused {len(foc)} file(s), {len(r['nodes'])} live-state node(s) declared today; "
              f"verdict {r['verdict']}; counts {r['counts']}; {round(time.monotonic() - t0, 1)} s in all")
        print(f"   the pin: {got}{' / ' + red['label'] + ' (before: ' + str(red.get('before')) + ')' if red else ''}"
              f"{' : ' + red['message'][:160] if red else ''}   -> {'AS EXPECTED' if good else 'NOT AS EXPECTED'}")
        for n, v in r["red"].items():
            if n != PIN:
                print(f"   other red (today's stores on old code): {v['label']}: {n}: {v['message'][:120]}")
        if r["not_run"]:
            print(f"   declared today, not run at that commit: {len(r['not_run'])}")
        if r.get("left"):
            print(f"   work folder NOT removed: {r['left']}")
    print("REPLAY " + ("AS EXPECTED" if ok else "NOT AS EXPECTED"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
