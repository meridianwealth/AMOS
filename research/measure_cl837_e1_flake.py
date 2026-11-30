r"""E1 for F234 / R-CL837-1: the run-to-run flake rate of the live-state tests on an UNCHANGED commit.

Owed by the ratification of R-CL837-1 (ledger note 618e2c53, 2026-11-20: "the run-to-run flake
rate E1 is owed"); the note research/R-CL837-1-live-leg-four-steps.md defines it (its E1): every
source's advice on reading a pre-landing red is conditioned on the test being reliable, and the
live leg's THIS-CHANGE label is a hint until this rate is known.

WHAT IT DOES. Runs the estate's own sealed live lane (`sealed_suite.run`, lanes=("live",)) over
EVERY file `tests/live_state_tests.json` declares, R times back to back, at ONE commit, and keeps
each declared node's outcome per run. A node is FLAKY in this window if its outcome is not the same
in every run where it ran. phi is the share of (node, consecutive run pair) where the outcome moved
between failed/error and passed. Read-only: the lane's store guard and write fence refuse every
store write; it moves no ref and records nothing a close or a promotion reads.

LIMITS, STATED. Run-to-run here means minutes apart: a store the loops write between two runs moves
a live-state outcome exactly as a flake would, and that is the noise the live leg's label sees too,
so it is counted, not removed. R runs bound phi only from above at R*nodes pairs: zero moves in
P pairs reads phi < 3/P at 95% (rule of three; Hanley & Lippman-Hand 1983, JAMA 249:1743).

    py -3.14 research/measure_cl837_e1_flake.py --runs 5 --out research/measure_cl837_e1_flake.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import gate_report as GR  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import live_lane_check as LLC  # noqa: E402
from adaptive_apex.governance import live_root as LR  # noqa: E402
from adaptive_apex.governance import sealed_suite as SS  # noqa: E402
from adaptive_apex.governance import suite_lanes as LN  # noqa: E402

REDS = ("failed", "error")


def one_run(live: Path, commit: str, files, workers: int) -> dict:
    t0 = time.monotonic()
    rec = SS.run(live, commit, lanes=(LN.LIVE,), workers=workers, select=files, timeout=3600)
    lane = (rec.get("lanes") or {}).get(LN.LIVE) or {}
    oc = LLC._outcomes(lane) if lane.get("status") == "RAN" else {}
    return {"status": lane.get("status"), "seconds": round(time.monotonic() - t0, 1),
            "outcomes": {n: v["outcome"] for n, v in sorted(oc.items())},
            "messages": {n: str(v.get("message") or "")[:300] for n, v in sorted(oc.items())
                         if v["outcome"] in REDS}}


def summarise(runs: list, nodes: list) -> dict:
    ran = [r for r in runs if r["status"] == "RAN"]
    flaky, pairs, moves = {}, 0, 0
    for n in nodes:
        seq = []
        for r in ran:
            hits = [o for k, o in r["outcomes"].items() if LLC._covered(n, [k]) or k == n]
            if hits:
                seq.append("red" if any(o in REDS for o in hits) else
                           ("skipped" if all(o == "skipped" for o in hits) else "passed"))
        for a, b in zip(seq, seq[1:]):
            if "skipped" in (a, b):
                continue
            pairs += 1
            if (a == "red") != (b == "red"):
                moves += 1
        if len(set(seq)) > 1:
            flaky[n] = seq
    always_red = [n for n in nodes if all(
        any(o in REDS for k, o in r["outcomes"].items() if LLC._covered(n, [k]) or k == n)
        for r in ran) and ran]
    return {"runs_ran": len(ran), "runs_total": len(runs), "declared_nodes": len(nodes),
            "pairs": pairs, "moves": moves, "phi": (moves / pairs) if pairs else None,
            "phi_upper95_if_zero": (3.0 / pairs) if pairs and not moves else None,
            "flaky_nodes": flaky, "red_every_run": always_red,
            "seconds": [r["seconds"] for r in runs]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--workers", type=int, default=LLC.POOL_WORKERS)
    ap.add_argument("--commit", default="HEAD")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    live = LR.live_root(ROOT)
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", a.commit], capture_output=True,
                            text=True, check=True, env=git_env.scrubbed()).stdout.strip()
    manifest = LN.load(ROOT)
    nodes = sorted(manifest)
    files = LLC.files_of(nodes)
    runs = []
    for i in range(a.runs):
        r = one_run(live, commit, files, a.workers)
        r["i"] = i
        runs.append(r)
        print(f"run {i}: {r['status']} {r['seconds']}s, {sum(1 for o in r['outcomes'].values() if o in REDS)} red "
              f"of {len(r['outcomes'])}", flush=True)
    out = {"commit": commit, "live": str(live), "files": len(files), "summary": summarise(runs, nodes),
           "runs": runs}
    GR.write_record(json.dumps(out, indent=1, sort_keys=True), a.out)
    s = out["summary"]
    print(json.dumps({k: v for k, v in s.items() if k != "flaky_nodes"}, indent=1))
    print("flaky:", json.dumps(s["flaky_nodes"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
