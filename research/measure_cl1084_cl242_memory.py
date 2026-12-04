"""F118 / CL-1084: separate (a) run_l3's whole-ledger re.split from (b) memory the gate process
accumulates across legs. Wraps the gate's _legs and run_l3 and prints, per call, the process RSS
and peak working set (psutil) and the seconds taken; also measures the split alone in a fresh
process. Read-only: the gate's record goes to --out (a scratch path), never the dated record.

    py -3.14 research/measure_cl1084_cl242_memory.py --out SCRATCH.json [--n 400] [--split-only]
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import psutil  # noqa: E402

P = psutil.Process()


def mem():
    mi = P.memory_info()
    return {"rss_mb": round(mi.rss / 2**20, 1), "peak_mb": round(getattr(mi, "peak_wset", 0) / 2**20, 1)}


def log(**kw):
    kw.update(mem())
    kw["t"] = round(time.time() - T0, 1)
    print(json.dumps(kw), flush=True)


def split_only():
    text = (ROOT / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
    log(step="read", chars=len(text))
    parts = re.split(r"^## Addendum (\d+)", text, flags=re.M)
    log(step="split", parts=len(parts))
    block = {int(parts[i]): parts[i + 1] for i in range(len(parts) - 2, 0, -2)}
    log(step="block", blocks=len(block))


def gate(n, out):
    import mc_cl242_sitting_reach as G
    legs, l3 = G._legs, G.run_l3
    calls = {"legs": 0, "l3": 0}

    def legs_w(*a, **k):
        calls["legs"] += 1
        log(step="legs_start", i=calls["legs"])
        r = legs(*a, **k)
        log(step="legs_end", i=calls["legs"], red=r["red"])
        return r

    def l3_w(*a, **k):
        calls["l3"] += 1
        log(step="l3_start", i=calls["l3"])
        r = l3(*a, **k)
        log(step="l3_end", i=calls["l3"])
        return r

    G._legs, G.run_l3 = legs_w, l3_w
    log(step="start", n=n)
    rc = G.main(["--run-on", "2026-12-04", "--n", str(n), "--out", out])
    log(step="end", rc=rc)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--split-only", action="store_true")
    a = ap.parse_args()
    T0 = time.time()
    split_only() if a.split_only else gate(a.n, a.out)
