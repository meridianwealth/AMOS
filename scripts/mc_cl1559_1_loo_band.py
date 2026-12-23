"""R-CL1559-1's gate (F268 / CL-1559, session A3), pre-registered in
research/R-CL1559-1-open-auction-fill-bound.md section 4 (committed at d772b46d, before this file).
Should a T2 BUY entry sent to the opening auction go as a limit-on-open at the ruled 20% band?

Arms, each a pure function of (side, decision price d, opening price o, tick t):
  O1'    a BUY fills at o iff o <= L, L = floor(d x 1.20 / t) x t; a SELL always fills (MOO)
  O0     every order fills at o (market-on-open both sides)
  O2-5   as O1' at 5%
  O3-20  as O1' for buys; a SELL fills iff o >= ceil(d x 0.80 / t) x t

Store: the cached daily OHLCV (data/cache/<n>_ohlcv.csv) of T2's equity roster (as
data/tester/t2_status.json names it, less the crypto series) and of the five declared auction
listings, on the adjusted basis: d = adjusted close of day i-1, o = open_i x adjusted_i / close_i.
W = the last 500 gaps per roster series, H = the 500 before W, D = the declared set's last 1,000.

H1  O1' misses at most 0.05% of real BUYs in W, H and D, each (on every tick)
H2  no O1' BUY fills above d x 1.20, every +25/+50/+100% plant is a miss, and L lies in
    (d x 1.20 - t, d x 1.20] on every tick (plants: 3,000 W rows per seed)
H3  O1' fills 100% of SELLs, real and planted (-25%, -50% included)
H4  O1' and O0 fill the same real BUY rows at the same price on at least 99.95% of rows
Each competing arm must red its own: O0 reds H2, O2-5 reds H1, O3-20 reds H3.
Usage: py -3.14 scripts/mc_cl1559_1_loo_band.py --live-root PATH [--seed N ...] [--out PATH].
No clock (S8); the only draw is the seeded choice of plant rows."""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import sys
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

R24 = {"plants": ["+25% open", "+50% open", "+100% open", "-25% open (sell)", "-50% open (sell)"],
       "twin": "the real opening gaps of T2's equity roster (W, H) and the declared auction "
               "listings (D), on three ticks",
       "red": ["O0 reds H2", "O2-5 reds H1", "O3-20 reds H3"],
       "green": ["O1' holds H1 (W, H, D), H2 on every seed and tick, H3, H4"],
       "same_path": "the fill rule of a limit-on-open (NYSE Rule 13(c)(3); IBKR LOO) as a pure "
                    "function of the decision price the T2 record holds and the open; nothing built",
       "seeds": {"fixed": [1559, 20261223], "fresh": "passed as a third --seed and recorded"}}

BAND = Decimal("0.20")
N_W, N_D, N_PLANT = 500, 1000, 3000
H1_BAR, H4_BAR = 0.0005, 0.9995
TICKS = (Decimal("0.01"), Decimal("0.005"), Decimal("0.0001"))
UP_PLANTS = (Decimal("0.25"), Decimal("0.50"), Decimal("1.00"))
DOWN_PLANTS = (Decimal("-0.25"), Decimal("-0.50"))
DECLARED = ("ISUS.LSE", "SGLN.LSE", "AMD.US", "CHRW.US", "SPY.US")
OUT = os.path.join(os.path.dirname(HERE), "artifacts", "mc_cl1559_1_loo_band.json")


def _d(x) -> Decimal:
    return x if isinstance(x, Decimal) else Decimal(repr(float(x)))


def buy_limit(d, t, k=BAND) -> Decimal:
    return (_d(d) * (1 + k) / t).to_integral_value(ROUND_FLOOR) * t


def sell_limit(d, t, k=BAND) -> Decimal:
    return (_d(d) * (1 - k) / t).to_integral_value(ROUND_CEILING) * t


def arm(buy_k, sell_k):
    """A fill rule: (side, d, o, t) -> filled. None for a side means market-on-open."""
    def fills(side, d, o, t):
        o = _d(o)
        if side == "BUY":
            return buy_k is None or o <= buy_limit(d, t, buy_k)
        return sell_k is None or o >= sell_limit(d, t, sell_k)
    return fills


ARMS = {"O1'": arm(BAND, None), "O0": arm(None, None),
        "O2-5": arm(Decimal("0.05"), None), "O3-20": arm(BAND, BAND)}


def roster(live: str) -> list:
    with open(os.path.join(live, "data", "tester", "t2_status.json"), encoding="utf-8") as fh:
        ids = list(json.load(fh)["status"])
    out = []
    for sid in ids:
        if sid.startswith("HOLD-") and sid.endswith("-1d"):
            out.append(sid[len("HOLD-"):-len("-1d")])
        elif sid == "BH-ISUS-001":
            out.append("ISUS.LSE")
    return sorted(n for n in set(out) if not n.endswith(".CC"))


def gaps(live: str, name: str) -> list:
    """(decision, open) pairs on the adjusted basis, oldest first."""
    p = os.path.join(live, "data", "cache", name.replace(".", "_") + "_ohlcv.csv")
    if not os.path.exists(p):
        return []
    rows = []
    with open(p, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                o, c, a = float(row["open"]), float(row["close"]), float(row["adjusted_close"])
            except (ValueError, KeyError, TypeError):
                continue
            if o > 0 and c > 0 and a > 0:
                rows.append((o, c, a))
    return [(rows[i - 1][2], rows[i][0] * rows[i][2] / rows[i][1]) for i in range(1, len(rows))]


def run(live: str, seeds: list) -> dict:
    names = roster(live)
    data = {n: gaps(live, n) for n in names}
    used = [n for n in names if len(data[n]) >= N_W]
    legs = {"W": [g for n in used for g in data[n][-N_W:]],
            "H": [g for n in used for g in data[n][-2 * N_W:-N_W]],
            "D": [g for n in DECLARED for g in gaps(live, n)[-N_D:]]}
    out = {"roster": names, "used": used, "absent_or_short": [n for n in names if n not in used],
           "legs_n": {k: len(v) for k, v in legs.items()}, "arms": {}}
    plant_rows = {}
    for s in seeds:
        rnd = random.Random(s)
        plant_rows[str(s)] = [rnd.choice(legs["W"]) for _ in range(N_PLANT)]
    for name, fills in ARMS.items():
        r = {"H1": {}, "H4": {}}
        for leg, rows in legs.items():
            for t in TICKS:
                miss = sum(not fills("BUY", d, o, t) for d, o in rows)
                key = f"{leg}@{t}"
                r["H1"][key] = {"n": len(rows), "missed": miss, "rate": miss / len(rows),
                                "holds": miss / len(rows) <= H1_BAR}
                r["H4"][key] = {"same": len(rows) - miss, "share": (len(rows) - miss) / len(rows),
                                "holds": (len(rows) - miss) / len(rows) >= H4_BAR}
        h2_bad_fill = h2_plant_filled = h2_limit_bad = 0
        h3_missed = h3_n = 0
        for leg, rows in legs.items():
            for t in TICKS:
                for d, o in rows:
                    if fills("BUY", d, o, t) and _d(o) > _d(d) * (1 + BAND):
                        h2_bad_fill += 1
                    h3_n += 1
                    h3_missed += not fills("SELL", d, o, t)
        for s, rows in plant_rows.items():
            for t in TICKS:
                for d, _o in rows:
                    lim, top = buy_limit(d, t), _d(d) * (1 + BAND)
                    if not (top - t < lim <= top):
                        h2_limit_bad += 1
                    for p in UP_PLANTS:
                        h2_plant_filled += fills("BUY", d, _d(d) * (1 + p), t)
                    for p in DOWN_PLANTS:
                        h3_n += 1
                        h3_missed += not fills("SELL", d, _d(d) * (1 + p), t)
        r["H2"] = {"real_buys_filled_above_band": h2_bad_fill, "up_plants_filled": h2_plant_filled,
                   "up_plants": len(seeds) * N_PLANT * len(TICKS) * len(UP_PLANTS),
                   "limits_off_grid": h2_limit_bad,
                   "holds": h2_bad_fill == 0 and h2_plant_filled == 0 and h2_limit_bad == 0}
        r["H3"] = {"n": h3_n, "sells_missed": h3_missed, "holds": h3_missed == 0}
        r["holds"] = {"H1": all(v["holds"] for v in r["H1"].values()), "H2": r["H2"]["holds"],
                      "H3": r["H3"]["holds"], "H4": all(v["holds"] for v in r["H4"].values())}
        out["arms"][name] = r
    rec = out["arms"]["O1'"]["holds"]
    reds = {"O0 reds H2": not out["arms"]["O0"]["holds"]["H2"],
            "O2-5 reds H1": not out["arms"]["O2-5"]["holds"]["H1"],
            "O3-20 reds H3": not out["arms"]["O3-20"]["holds"]["H3"]}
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
    rec["gate"] = "mc_cl1559_1_loo_band"
    rec["seeds"] = seeds
    text = json.dumps(rec, indent=2, sort_keys=True, default=str) + "\n"
    from adaptive_apex.governance.gate_report import write_record
    print(text, end="")
    print(f"record: {write_record(text, a.out)}")
    return 0 if rec["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
