"""F257 / CL-1087 -- the gate for R-CL1087-1's machine probe vote (research/R-CL1087-machine-speed-baseline.md
section 4, the pre-registration committed at 2590bb04 before this file).

It runs the vote's own functions (`adaptive_apex/health/machine_probe.py`: `baseline`, `latest_ratios`, `vote`,
`summary_line`) on synthetic nights. Each seed draws every factor around its plant's value (jitter +-5%) and the
baseline nights around 1.0.

Plants, each RED on a naive reader that calls every breach the gate's own growth:
  P1 machine slowed: CPU and FILE 2x, overrun 2x -> MACHINE
  P2 I/O only: FILE 2x, CPU 1x, overrun 2x -> MACHINE (never cleared by CPU)
  P3 the gate grew: probe 1x, overrun 2x -> GATE (the naive reader is right here; P3 checks the vote does not
     over-call MACHINE, so it reads RED on an "always MACHINE" reader instead)
  P4 baseline forming: 6 nights -> no vote
  TWIN: probe 1x, no breach -> the summary prints no vote
VOID (exit 1) if a plant reads wrong or the twin votes; repaired under a new pre-registration, never in place.

Synthetic only: reads no store, writes only the record named by --out, never the wall clock. Run after this file's
own commit.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.health import machine_probe as MP           # noqa: E402

R24 = {
    "red": ["P1 machine slowed (naive reads GATE)", "P2 I/O only (naive reads GATE)",
            "P3 gate grew (an always-MACHINE reader is wrong)", "P4 baseline forming (no vote owed)"],
    "green": ["TWIN: steady machine, no breach, no vote"],
    "same_path": "every plant and the twin run machine_probe.baseline / latest_ratios / vote on synthetic nights "
                 "drawn the same way; only the planted factors differ",
    "seeds": {"fixed": [1087, 20261207], "fresh": "the run day as YYYYMMDD, passed with --run-on, reported and judged"},
    "PREREG": "2590bb04", "JITTER": 0.05, "OVERRUN": 2.0, "BASE_N": MP.BASELINE_N,
}


def nights(rng, n, cpu, file):
    j = R24["JITTER"]
    return [{"cpu_s": cpu * rng.uniform(1 - j, 1 + j), "file_s": file * rng.uniform(1 - j, 1 + j),
             "work": MP.WORK_VERSION, "run_on": f"night-{i}"} for i in range(n)]


def plant(seed: int, name: str) -> dict:
    rng = random.Random(f"{seed}:{name}")
    base = nights(rng, R24["BASE_N"], 1.0, 1.0)
    over = R24["OVERRUN"] * rng.uniform(1 - R24["JITTER"], 1 + R24["JITTER"])
    if name == "P1":
        rs, want = base + nights(rng, 1, 2.2, 2.2), MP.MACHINE
    elif name == "P2":
        rs, want = base + nights(rng, 1, 1.0, 2.2), MP.MACHINE
    elif name == "P3":
        rs, want = base + nights(rng, 1, 1.0, 1.0), MP.GATE
    elif name == "P4":
        rs, want = base[:R24["BASE_N"] - 1], MP.FORMING
    else:
        rs = base + nights(rng, 1, 1.0, 1.0)
        line = MP.summary_line(rs)
        return {"plant": name, "got": line, "right": MP.MACHINE not in line and MP.GATE not in line}
    got = MP.vote(MP.latest_ratios(rs), over)
    naive = MP.GATE if name != "P3" else MP.MACHINE
    return {"plant": name, "got": got, "want": want, "right": got == want, "naive_wrong": naive != want}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-on", help="YYYY-MM-DD: the fresh seed is this day as YYYYMMDD")
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = a.seed or list(R24["seeds"]["fixed"]) + ([int(a.run_on.replace("-", ""))] if a.run_on else [])
    res = {"R24": {k: R24[k] for k in ("PREREG", "JITTER", "OVERRUN", "BASE_N")}, "seeds": []}
    for s in seeds:
        rows = [plant(s, p) for p in ("P1", "P2", "P3", "P4", "TWIN")]
        ok = all(r["right"] and r.get("naive_wrong", True) for r in rows)
        res["seeds"].append({"seed": s, "rows": rows, "verdict": "PASS" if ok else "VOID"})
        print(f"seed {s}: {'PASS' if ok else 'VOID'}")
        for r in rows:
            print(f"  {r['plant']}: {r['got']} right={r['right']} naive_wrong={r.get('naive_wrong', '-')}")
    res["verdict"] = "GREEN" if all(x["verdict"] == "PASS" for x in res["seeds"]) else "RED"
    print(f"VERDICT {res['verdict']}")
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(res, indent=1), a.out)
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
