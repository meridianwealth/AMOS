"""CL-1550 replication gate (F272 / R-CL1550-1, session A1). Pre-registration: research/R-CL1550-1-kept-kinds-over-
open-rows.md section 11 (8b9016e9), decided after the first gate's RED (7e8584d9) and said so there.

Imports the pinned gate `scripts/mc_cl1550_kept_rows.py` (blob cf0e5bff) unchanged: the SAME worlds and the SAME
readings on the shipped path. One change of scoring, pre-registered: C2's plant part is each plant's false-keep
rate over the worlds where its reading differs from SHIPPED's (its disagreement set), at the same bar.

    py -3.14 scripts/mc_cl1550_kept_rows_rep.py

Prints to stdout only; writes nothing.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import mc_cl1550_kept_rows as G  # noqa: E402

R24 = {"N": G.R24["N"], "SEEDS": G.R24["SEEDS"], "BAR": G.R24["BAR"], "MIN_SET": 20,
       "red": ["P1 and P2 false-keep on at least 5% of their disagreement sets with SHIPPED (R-C2)",
               "P3 misses on at least 5% of all worlds (R-C3, the first gate's C3)"],
       "green": ["SHIPPED: C1 1.0, no false keep, no miss, C4 every forced world kept, all worlds"],
       "same_path": "the pinned gate's worlds and readings, one rng per seed",
       "seeds": {"fixed": [1550], "fresh": [20261223]}}


def run(seed: int) -> dict:
    rng = random.Random(seed)
    worlds = []
    for i in range(R24["N"]):
        w = G.world(rng, i, rng.random() < G.R24["P_UNREAD"])
        if w["has_open"]:
            w["read"] = G.readings(w)
            worlds.append(w)
    n = len(worlds)
    out = {"seed": seed, "worlds": n}
    for name in ("SHIPPED", "SHIPPED_ADMIT", "P1", "P2", "P3"):
        r = [w["read"][name] for w in worlds]
        out[name] = {"C1_agree": round(sum(x == w["truth"] for x, w in zip(r, worlds)) / n, 4),
                     "C2_false_keep": round(sum(x and not w["truth"] for x, w in zip(r, worlds)) / n, 4),
                     "C3_miss": round(sum((not x) and w["truth"] for x, w in zip(r, worlds)) / n, 4)}
    for name in ("P1", "P2"):
        dis = [w for w in worlds if w["read"][name] != w["read"]["SHIPPED"]]
        fk = sum(w["read"][name] and not w["truth"] for w in dis)
        out[name]["disagreement_set"] = len(dis)
        out[name]["R_C2_false_keep_in_set"] = round(fk / len(dis), 4) if dis else None
    forced = [w for w in worlds if w["forced"]]
    out["C4"] = {"forced_unread_worlds": len(forced), "kept_by_shipped": sum(w["read"]["SHIPPED"] for w in forced)}
    s, sa, b = out["SHIPPED"], out["SHIPPED_ADMIT"], R24["BAR"]

    def _plant_ok(name):
        p = out[name]
        return p["disagreement_set"] > 0 and p["R_C2_false_keep_in_set"] >= b

    out["verdict"] = {
        "R-C1": s["C1_agree"] == 1.0 and sa["C1_agree"] == 1.0,
        "R-C2": s["C2_false_keep"] == 0 and sa["C2_false_keep"] == 0 and _plant_ok("P1") and _plant_ok("P2"),
        "R-C3": s["C3_miss"] == 0 and out["P3"]["C3_miss"] >= b,
        "R-C4": len(forced) > 0 and out["C4"]["kept_by_shipped"] == len(forced),
    }
    out["small_sets"] = [k for k in ("P1", "P2") if out[k]["disagreement_set"] < R24["MIN_SET"]]
    return out


def main() -> int:
    results = [run(s) for s in R24["SEEDS"]]
    for r in results:
        print(json.dumps(r, indent=1))
    ok = all(all(r["verdict"].values()) for r in results)
    shown = ok and not any(r["small_sets"] for r in results)
    print("GATE", "GREEN" if ok else "RED", "" if shown or not ok else "(NOT SHOWN: a disagreement set under 20)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
