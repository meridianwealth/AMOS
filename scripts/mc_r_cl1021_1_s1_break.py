"""R-CL1021-1's step-4 break-test: f12's S1, restated (option (a)), read GREEN on the ruled station and RED on the
reverted one, on the real cells.

Pre-registration: research/R-CL1021-1-f12-s1-four-steps.md section 4, committed (ee11e772) before this script
existed. This wrapper edits nothing in the gate it runs. It runs `scripts/mc_f12_station.py`, at the pinned blob
only, as subprocesses: clean and under each of its six plants at the fixed seed, and clean plus
`--plant-linear-mix` at the fresh seed. It judges K1-K4 exactly as registered.

    py -3.14 scripts/mc_r_cl1021_1_s1_break.py --run-on 2026-12-03 --cache-dir <live cache> [--workers 4]
    py -3.14 scripts/mc_r_cl1021_1_s1_break.py ... --seed 20261203        # the fresh seed only
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

GATE = "scripts/mc_f12_station.py"
PINNED_BLOB = "16ec6346f2b85645970f3ad6acd7f2cbd3005774"
PLANTS = ("--plant-overcharged", "--plant-merge-on-holdout", "--plant-single-linkage",
          "--plant-ledger-drops-exit-cost", "--plant-intake-blind", "--plant-linear-mix")

R24 = {
    "red": [
        "--plant-linear-mix (the station earns p * r, the arithmetic CL-362 superseded): the gate under test must "
        "exit non-zero with S1 in its failed list (K2). Read at the fixed and the fresh seed.",
        "each other plant of the gate under test must exit non-zero (K3): its own R24 red list.",
        "a gate file whose blob is not the pinned one: REFUSED before any run (K4).",
    ],
    "green": ["the clean run of the gate under test, at the fixed and the fresh seed: exit 0, GREEN, S1 0 (K1)."],
    "same_path": (
        "every run is `scripts/mc_f12_station.py` itself, at the pinned blob, on the identical real cells, run-on "
        "and cache; plant and twin differ only by the one plant flag the gate itself defines."
    ),
    "seeds": {"fixed": [20261020], "fresh": "--seed, run on the day (registered: 20261203)"},
}

_VERDICT = re.compile(r"^(GREEN|RED): (.*?)(?:\s+\[planted: .*\])?$", re.M)
_COUNTS = re.compile(r"^cells (\d+) \(skipped \d+\); (.*)$", re.M)


def blob_of(path: str) -> str:
    return subprocess.run(["git", "-C", REPO, "hash-object", path], capture_output=True, text=True,
                          check=True).stdout.strip()


def parse(stdout: str) -> dict:
    out = {"verdict": None, "failed": [], "cells": None, "counts": {}}
    v = _VERDICT.findall(stdout)
    if v:
        out["verdict"], rest = v[-1]
        if out["verdict"] == "RED":
            out["failed"] = [x.strip() for x in rest.split(",") if x.strip()]
    c = _COUNTS.findall(stdout)
    if c:
        out["cells"] = int(c[-1][0])
        for part in c[-1][1].split(", "):
            k, _, val = part.rpartition(" ")
            out["counts"][k] = val
    return out


def run_one(run_on: str, cache: str, seed: int, plant, art_dir: str) -> dict:
    tag = f"seed{seed}-" + (plant.lstrip("-") if plant else "clean")
    cmd = [sys.executable, os.path.join(REPO, GATE), "--run-on", run_on, "--seed", str(seed),
           "--cache-dir", cache, "--artifact", f"{art_dir}/mc_f12_station_{tag}.json"]
    if plant:
        cmd.append(plant)
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    row = {"tag": tag, "seed": seed, "plant": plant, "rc": p.returncode, **parse(p.stdout)}
    row["tail"] = p.stdout[-1500:]
    return row


def judge(rows) -> dict:
    clean = [r for r in rows if r["plant"] is None]
    linear = [r for r in rows if r["plant"] == "--plant-linear-mix"]
    others = [r for r in rows if r["plant"] not in (None, "--plant-linear-mix")]
    k1 = bool(clean) and all(r["rc"] == 0 and r["verdict"] == "GREEN" and r["counts"].get("S1") == "0"
                             for r in clean)
    k2 = bool(linear) and all(r["rc"] != 0 and "S1" in r["failed"] for r in linear)
    k3 = all(r["rc"] != 0 for r in others)
    return {"K1": k1, "K2": k2, "K3": k3}


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--cache-dir", default=os.path.join(REPO, "data", "cache"))
    ap.add_argument("--seed", type=int, default=None, help="the fresh seed only (clean + linear-mix)")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()

    blob = blob_of(os.path.join(REPO, GATE))
    if blob != PINNED_BLOB:
        print(f"REFUSED (K4): {GATE} is blob {blob}, not the pinned {PINNED_BLOB}")
        return 2
    fixed = R24["seeds"]["fixed"][0]
    jobs = ([(fixed, None)] + [(fixed, p) for p in PLANTS]) if a.seed is None else \
        [(a.seed, None), (a.seed, "--plant-linear-mix")]
    art_dir = f"artifacts/mc_r_cl1021_1_s1_break_{a.run_on}"
    with ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
        rows = list(ex.map(lambda j: run_one(a.run_on, a.cache_dir, j[0], j[1], art_dir), jobs))
    k = judge(rows)
    if a.seed is not None:
        k["K3"] = None  # the fresh seed runs no other plant (registered)
    k["K4"] = True
    ok = all(v for v in k.values() if v is not None)
    head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    for r in rows:
        print(f"{r['tag']:44s} rc {r['rc']}  {r['verdict']}  failed {r['failed']}  S1 {r['counts'].get('S1')}")
    print(f"criteria {k}")
    print(f"\n{'GREEN' if ok else 'RED'}: R-CL1021-1 break-test "
          + ("PASSES" if ok else "FAILS") + f" (gate blob {blob[:12]}, head {head[:12]})")
    payload = {"run_on": a.run_on, "head": head, "gate": GATE, "gate_blob": blob, "cache_dir": a.cache_dir,
               "seed_mode": "fresh" if a.seed is not None else "fixed", "rows": rows, "criteria": k,
               "verdict": "GREEN" if ok else "RED", "R24": R24}
    from adaptive_apex.governance import gate_report
    name = f"{art_dir}/summary_{'fresh' if a.seed is not None else 'fixed'}.json"
    gate_report.write_record(json.dumps(payload, indent=1, sort_keys=True, default=str), name)
    print(f"record {name}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
