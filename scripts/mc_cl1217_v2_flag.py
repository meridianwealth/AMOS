"""R-CL1217-1 V2's gate, round 2 (F14 / CL-1217). Pre-registered in research/R-CL1217-V2-broker-witness.md
section 6 ("Step 4 — pre-registration, round 2"), committed before this file.

    py -3.14 scripts/mc_cl1217_v2_flag.py --root <live root> --seed 1217 --seed 91217 [--out PATH]
    py -3.14 scripts/mc_cl1217_v2_flag.py --inputs <record.json> --seed ...      # re-run from a record

Does any flag arm separate a planted vendor fault from a legitimate composite-against-venue gap on our own
crossed history? Arms: C record only (as built), A25/A50/A100 a flat |diff| bound, B the leg's own trailing
365-day max. Crossed by the SHIPPED path (`witness_cross.kraken_settled`, `witness_cross.cross`); the vendor
caches are read only; one public Kraken read per pair; seeded; nothing written but the record. The clock is
read once, outside any decision path, to settle Kraken's candles, and is stored in the record.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import random
import sys
from typing import Dict, List

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.data_vendors import witness_cross as W  # noqa: E402

R24 = {"plants": ["P-FAULT-50", "P-FAULT-100", "P-FAULT-200", "P-FAULT-500"],
       "twin": "T-LEGIT",
       "red": ["P-FAULT-e: a vendor close moved by +/- e bp on a drawn (leg, evaluation day); C flags none by construction"],
       "green": ["T-LEGIT: the unplanted evaluation leg-days; any flag on one is a false flag"],
       "same_path": "every arm reads the rows witness_cross.cross made from the same vendor cache and Kraken pull",
       "rule": "KEEP V2c unless an arm has 0 false flags and >= 0.95 detection at 200 bp in both seeds; "
               "such an arm is REPORTED for a ruling, never built; seeds disagreeing reads INCONCLUSIVE"}

LEGS = ("BTC-USD.CC", "ETH-USD.CC", "SOL-USD.CC", "XRP-USD.CC", "LTC-USD.CC")
DAYS, HISTORY = 720, 365
SIZES_BP = (50, 100, 200, 500)
PER_SIZE = 100
FLAT_BP = (25, 50, 100)


def _cache(root: str, sym: str) -> str:
    return os.path.join(root, "data", "cache", sym.replace(".", "_") + "_daily.csv")


def read_vendor(path: str) -> Dict[str, float]:
    out = {}
    with open(path, encoding="utf-8") as f:
        next(f)
        for line in f:
            d, v = line.strip().split(",")[:2]
            out[d] = float(v)
    return out


def gather(root: str) -> dict:
    now = _dt.datetime.now(W.UTC)
    inputs = {"now": now.isoformat(), "legs": {}}
    for sym in LEGS:
        p = _cache(root, sym)
        raw = open(p, "rb").read()
        kraken = W.kraken_settled(sym, now, W._http_fetch)
        inputs["legs"][sym] = {"cache": os.path.relpath(p, root), "sha256": hashlib.sha256(raw).hexdigest(),
                               "vendor": read_vendor(p), "kraken": kraken}
    return inputs


def crossed(inputs: dict) -> Dict[str, List[dict]]:
    out = {}
    for sym, leg in inputs["legs"].items():
        out[sym] = W.cross(sym, leg["vendor"], leg["kraken"], W.KRAKEN)[-DAYS:]
    return out


def arms(hist: List[float], x: float) -> Dict[str, bool]:
    a = {"C": False}
    for t in FLAT_BP:
        a[f"A{t}"] = abs(x) > t
    a["B"] = abs(x) > max(abs(h) for h in hist)
    return a


def run(inputs: dict, seed: int) -> dict:
    rows = crossed(inputs)
    rng = random.Random(seed)
    names = ["C"] + [f"A{t}" for t in FLAT_BP] + ["B"]
    false = {n: 0 for n in names}
    legit = 0
    eval_cells = []
    for sym, rs in rows.items():
        diffs = [r["diff_bp"] for r in rs]
        for i in range(HISTORY, len(rs)):
            legit += 1
            eval_cells.append((sym, i))
            for n, f in arms(diffs[i - HISTORY:i], diffs[i]).items():
                false[n] += f
    det = {n: {str(e): 0 for e in SIZES_BP} for n in names}
    for e in SIZES_BP:
        for _ in range(PER_SIZE):
            sym, i = rng.choice(eval_cells)
            r = rows[sym][i]
            s = rng.choice((-1, 1))
            v = r["vendor_close"] * (1 + s * e / 1e4)
            x = (v / r["broker_close"] - 1.0) * 1e4
            diffs = [q["diff_bp"] for q in rows[sym]]
            for n, f in arms(diffs[i - HISTORY:i], x).items():
                det[n][str(e)] += f
    rate = {n: {e: c / PER_SIZE for e, c in d.items()} for n, d in det.items()}
    passing = [n for n in names if false[n] == 0 and rate[n]["200"] >= 0.95]
    return {"seed": seed, "legit_leg_days": legit, "eval_days_per_leg": {s: len(r) - HISTORY for s, r in rows.items()},
            "false_flags": false, "detection": rate, "arms_passing": passing}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root")
    ap.add_argument("--inputs")
    ap.add_argument("--seed", type=int, action="append", required=True)
    ap.add_argument("--out", default=os.path.join(REPO, "artifacts", "gate", "mc_cl1217_v2_flag", "run1.json"))
    a = ap.parse_args(argv)
    if a.inputs:
        inputs = json.load(open(a.inputs, encoding="utf-8"))["inputs"]
    else:
        inputs = gather(a.root)
    results = [run(inputs, s) for s in a.seed]
    sets = [set(r["arms_passing"]) for r in results]
    if any(s != sets[0] for s in sets):
        verdict = "INCONCLUSIVE: seeds disagree; V2c stands"
    elif sets[0]:
        verdict = f"KEEP V2c; CANDIDATE for a ruling: {sorted(sets[0])}"
    else:
        verdict = "KEEP V2c: no flag arm separates faults from legitimate gaps"
    rec = {"gate": "scripts/mc_cl1217_v2_flag.py", "R24": R24, "verdict": verdict, "results": results,
           "inputs": inputs}
    from adaptive_apex.governance import gate_report
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    held = gate_report.write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", a.out)
    print(f"record: {held}")
    print(verdict)
    for r in results:
        print(json.dumps({k: r[k] for k in ("seed", "legit_leg_days", "false_flags", "detection")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
