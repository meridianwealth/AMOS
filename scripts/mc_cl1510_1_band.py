"""R-CL1510-1's gate (F268 / CL-1510, session A3), pre-registered in
research/R-CL1510-1-order-edge-refusal.md section 4 (committed at 9c1eb70f, before this file).
Should T2's live order edge refuse a quote that lies too far from the decision price?

Arms, each a pure function of (quote q, decision price d):
  O1'   refuse iff d is absent or abs(q/d - 1) > 0.20   (the recommendation)
  O0    never refuse
  O1-10 the same rule at 0.10
  O1-50 the same rule at 0.50

Store: T2's roster as data/tester/t2_status.json names it (BH-ISUS-001 -> ISUS.LSE, HOLD-<n>-1d
-> <n>), each series' data/cache/<n>_daily.csv in the live tree. A real move is decision = close
i-1, quote = close i. W = the last 500 moves per series; H = the 500 moves before W.

H1  O1' refuses at most 0.05% of real moves, in W and separately in H
H2  O1' refuses 100% of the x100, /100 and 82%-low plants (in W)
H3  O1' refuses at least 85% of wrong-instrument plants on EACH seed (a quote drawn from another
    roster series, same row counted from the end)
H4  O1' refuses an absent decision price and admits q == d
Each competing arm must red its own: O0 reds H2, O1-10 reds H1, O1-50 reds H3.
Usage: py -3.14 scripts/mc_cl1510_1_band.py --live-root PATH [--seed N ...] [--out PATH].
No clock (S8); the only draw is the seeded wrong-instrument choice."""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

R24 = {"plants": ["x100 quote", "/100 quote", "82%-low quote", "wrong-instrument quote",
                  "absent decision price"],
       "twin": "the real one-session moves of T2's roster (W and holdout H), and q == d",
       "red": ["O0 reds H2", "O1-10 reds H1", "O1-50 reds H3"],
       "green": ["O1' holds H1 (W and H), H2, H3 on every seed, H4"],
       "same_path": "the refusal rule as a pure function of the two prices "
                    "_live_order_held already holds (quote_px, decision_px); nothing built",
       "seeds": {"fixed": [1510, 20261222], "fresh": "passed as a third --seed and recorded"}}

N_W = 500
H1_BAR, H3_BAR = 0.0005, 0.85
OUT = os.path.join(os.path.dirname(HERE), "artifacts", "mc_cl1510_1_band.json")


def band(k):
    def refuse(q, d):
        if d is None or d <= 0:
            return True
        return abs(q / d - 1.0) > k
    return refuse


ARMS = {"O1'": band(0.20), "O0": lambda q, d: False, "O1-10": band(0.10), "O1-50": band(0.50)}


def roster(live: str) -> list:
    with open(os.path.join(live, "data", "tester", "t2_status.json"), encoding="utf-8") as fh:
        ids = list(json.load(fh)["status"])
    out = []
    for sid in ids:
        if sid.startswith("HOLD-") and sid.endswith("-1d"):
            out.append(sid[len("HOLD-"):-len("-1d")])
        elif sid == "BH-ISUS-001":
            out.append("ISUS.LSE")
    return sorted(set(out))


def series(live: str, name: str) -> list:
    p = os.path.join(live, "data", "cache", name.replace("/", "-").replace(".", "_") + "_daily.csv")
    rows = []
    if not os.path.exists(p):
        return rows
    with open(p, encoding="utf-8") as fh:
        r = csv.reader(fh)
        next(r, None)
        for row in r:
            try:
                v = float(row[1])
            except (ValueError, IndexError):
                continue
            if v > 0:
                rows.append((row[0][:10], v))
    return rows


def windows(rows: list) -> tuple:
    """(W, H): lists of (decision, quote) real moves, W the last N_W, H the N_W before."""
    moves = [(rows[i - 1][1], rows[i][1]) for i in range(1, len(rows))]
    w = moves[-N_W:]
    h = moves[-2 * N_W:-N_W] if len(moves) > N_W else []
    return w, h


def run(live: str, seeds: list) -> dict:
    names = roster(live)
    data = {n: series(live, n) for n in names}
    used = [n for n in names if len(data[n]) > N_W + 1]
    wh = {n: windows(data[n]) for n in used}
    out = {"roster": names, "used": used, "newest": {n: data[n][-1][0] for n in used},
           "arms": {}}
    for arm, fn in ARMS.items():
        r = {}
        for leg in ("W", "H"):
            moves = [m for n in used for m in wh[n][0 if leg == "W" else 1]]
            ref = sum(fn(q, d) for d, q in moves)
            r[f"H1_{leg}"] = {"n": len(moves), "refused": ref,
                              "rate": ref / len(moves) if moves else None,
                              "holds": bool(moves) and ref / len(moves) <= H1_BAR}
        gross = [(d, q) for n in used for d, _ in wh[n][0]
                 for q in (d * 100.0, d / 100.0, d * 0.18)]
        caught = sum(fn(q, d) for d, q in gross)
        r["H2"] = {"n": len(gross), "refused": caught, "holds": caught == len(gross)}
        r["H3"] = {}
        for s in seeds:
            rnd = random.Random(s)
            n_all = caught3 = 0
            for n in used:
                w = wh[n][0]
                others = [o for o in used if o != n]
                for j, (d, _q) in enumerate(w):
                    o = wh[rnd.choice(others)][0]
                    q = o[j - len(w)][1] if len(o) >= len(w) - j else o[-1][1]
                    n_all += 1
                    caught3 += fn(q, d)
            r["H3"][str(s)] = {"n": n_all, "refused": caught3, "rate": caught3 / n_all,
                               "holds": caught3 / n_all >= H3_BAR}
        r["H4"] = {"absent_refused": bool(fn(100.0, None)), "equal_admitted": not fn(100.0, 100.0),
                   "holds": bool(fn(100.0, None)) and not fn(100.0, 100.0)}
        r["holds"] = {"H1": r["H1_W"]["holds"] and r["H1_H"]["holds"], "H2": r["H2"]["holds"],
                      "H3": all(v["holds"] for v in r["H3"].values()), "H4": r["H4"]["holds"]}
        out["arms"][arm] = r
    rec = out["arms"]["O1'"]["holds"]
    reds = {"O0 reds H2": not out["arms"]["O0"]["holds"]["H2"],
            "O1-10 reds H1": not out["arms"]["O1-10"]["holds"]["H1"],
            "O1-50 reds H3": not out["arms"]["O1-50"]["holds"]["H3"]}
    out["recommended_holds"] = rec
    out["competing_arms_red"] = reds
    out["verdict"] = "GREEN" if all(rec.values()) and all(reds.values()) else "RED"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", required=True)
    ap.add_argument("--seed", type=int, action="append", default=None)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    rec = run(a.live_root, seeds)
    rec["gate"] = "mc_cl1510_1_band"
    rec["seeds"] = seeds
    text = json.dumps(rec, indent=2, sort_keys=True) + "\n"
    from adaptive_apex.governance.gate_report import write_record
    print(text, end="")
    print(f"record: {write_record(text, a.out)}")
    return 0 if rec["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
