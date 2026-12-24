"""R-CL1559-2 gate: does a buy limit-on-open capped at the trade's own volatility, V4 =
d x (1 + min(4 x sigma_20, 0.20)), bound the opening fill at no measurable cost in missed trades?
(F268 / CL-1559; pre-registered in research/R-CL1559-2-risk-bounded-open-entry.md section 4,
committed at 94734dee before this file existed; its beyond-the-risk plants re-registered for run 2
in section 6, 11912215, after run 1 found the 0.19-capped plants mis-specified.)

Arms (pure functions of side, d, sigma_20, o, the h-session closes, tick t):
  V4 (recommended), O0 (market-on-open), O1' (flat 0.20 cap), V3, V5.
Hypotheses on V4: H1 net cost <= +0.5 bp/entry at h=5 and h=20 in W, H, D; H2 no BUY fills above
the cap on any real row or plant, the beyond-cap and +25% plants miss, 2-sigma twins fill, L in
(cap - t, cap]; H3 every SELL fills; H4 sigma 0 / NaN refuses. Competing arms: O0 reds H2, O1'
reds H2, V3 reds H1.

Usage: py -3.14 scripts/mc_cl1559_2_vol_cap.py --live-root PATH [--seed N ...] [--out PATH].
No clock (S8); the only draw is the seeded choice of plant rows. Nothing on the order path."""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import statistics
import sys
from decimal import ROUND_FLOOR, Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

R24 = {"plants": ["open 1/3 beyond V4's cap toward 0.20", "open 2/3 beyond V4's cap toward 0.20", "+25% open",
                  "-25% open (sell)", "sigma 0 (fail closed)", "sigma NaN (fail closed)"],
       "twin": "a 2-sigma open on the same rows, and the real opening gaps of T2's roster (W, H) "
               "and the declared auction listings (D), on three ticks",
       "red": ["O0 reds H2", "O1' reds H2", "V3 reds H1"],
       "green": ["V4 holds H1 (W, H, D at h=5 and h=20), H2 on every seed and tick, H3, H4"],
       "same_path": "the fill rule of a limit-on-open (NYSE Rule 13(c)(3); IBKR LOO) as a pure "
                    "function of the decision price, its trailing sigma_20 and the open; nothing built",
       "seeds": {"fixed": [1559, 20261224], "fresh": "passed as a third --seed and recorded"}}

OUTER = Decimal("0.20")
N_W, N_D, N_PLANT, N_SIG = 500, 1000, 3000, 20
H1_BAR_BP = 0.5
HS = (5, 20)
TICKS = (Decimal("0.01"), Decimal("0.005"), Decimal("0.0001"))
ROSTER = ("ISUS.LSE", "005930.KO", "1308.HK", "AAPL.US", "ADI.US", "AI.PA", "ASML.AS",
          "AVGO.US", "AZO.US", "BHP.AU", "CAH.US", "CAT.US", "COR.US",
          "COST.US", "CTAS.US", "DE.US", "DOL.TO", "DPLM.LSE", "EXPD.US", "FAST.US",
          "GWW.US", "IMO.TO", "LIN.US", "LRCX.US", "MSFT.US", "ORLY.US", "PME.AU",
          "RSG.US", "SCCO.US", "STN.TO", "TIH.TO", "TJX.US", "TT.US", "WM.US")
DECLARED = ("ISUS.LSE", "SGLN.LSE", "AMD.US", "CHRW.US", "SPY.US")
ARMS = {"V4": 4, "O0": None, "O1'": "flat", "V3": 3, "V5": 5}
OUT = os.path.join(os.path.dirname(HERE), "artifacts", "mc_cl1559_2_vol_cap.json")


def _d(x) -> Decimal:
    return x if isinstance(x, Decimal) else Decimal(repr(float(x)))


def cap(arm, sigma) -> Decimal | None:
    """The fraction above d a BUY may fill at; None = no cap (O0); raises ValueError = REFUSE."""
    k = ARMS[arm]
    if k is None:
        return None
    if k == "flat":
        return OUTER
    if sigma is None or not math.isfinite(sigma) or sigma <= 0:
        raise ValueError("sigma_20 unreadable: the send is refused")
    return min(_d(k) * _d(sigma), OUTER)


def buy_limit(d, c, t) -> Decimal:
    return (_d(d) * (1 + c) / t).to_integral_value(rounding=ROUND_FLOOR) * t


def buy_fills(arm, d, sigma, o, t):
    """'fill' | 'miss' | 'refused'."""
    try:
        c = cap(arm, sigma)
    except ValueError:
        return "refused"
    if c is None:
        return "fill"
    return "fill" if _d(o) <= buy_limit(d, c, t) else "miss"


def sell_fills(arm, d, o, t):
    """Every arm sends an exit as market-on-open (ruled, addendum 1995): it fills at the open."""
    return "fill"


def series(live, sym):
    p = os.path.join(live, "data", "cache", sym.replace(".", "_") + "_ohlcv.csv")
    if not os.path.exists(p):
        return None
    rows = []
    with open(p, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                o, c, a = float(row["open"]), float(row["close"]), float(row["adjusted_close"])
            except (ValueError, KeyError, TypeError):
                continue
            if o > 0 and c > 0 and a > 0:
                rows.append((row["date"][:10], o * a / c, a))
    return rows


def entries(rows):
    """(date, d, o, sigma_20, {h: close_h}) per day i with 21 closes up to the decision day."""
    lr = [math.log(rows[j][2] / rows[j - 1][2]) for j in range(1, len(rows))]
    out = []
    for i in range(N_SIG + 1, len(rows)):
        d, o = rows[i - 1][2], rows[i][1]
        sig = statistics.pstdev(lr[i - 1 - N_SIG:i - 1])
        cl = {h: rows[i + h - 1][2] if i + h - 1 < len(rows) else None for h in HS}
        out.append((rows[i][0], d, o, sig, cl))
    return out


def cost_leg(arm, seq, t=TICKS[0]):
    n = len(seq)
    miss, avoided, forgone, refused, above = 0, 0.0, {h: 0.0 for h in HS}, 0, 0
    for _, d, o, sig, cl in seq:
        r = buy_fills(arm, d, sig, o, t)
        if r == "refused":
            refused += 1
            continue
        c = cap(arm, sig)
        if r == "miss":
            miss += 1
            avoided += (o / d - 1.0 - float(c)) * 1e4
            for h in HS:
                if cl[h] is not None:
                    forgone[h] += (cl[h] / o - 1.0) * 1e4
        elif c is not None and _d(o) > _d(d) * (1 + c):
            above += 1
    net = {h: (forgone[h] - avoided) / n for h in HS}
    return {"entries": n, "misses": miss, "refused": refused, "filled_above_cap": above,
            "avoided_bp": avoided / n, "net_bp": net}


def run(live: str, seeds: list) -> dict:
    W, H = [], []
    used = []
    for s in ROSTER:
        rows = series(live, s)
        if not rows or len(rows) < N_W + N_SIG + 2:
            continue
        e = entries(rows)
        used.append(s)
        W += e[-N_W:]
        H += e[-2 * N_W:-N_W] if len(e) >= 2 * N_W else []
    D = []
    for s in DECLARED:
        rows = series(live, s)
        if rows:
            D += entries(rows)[-N_D:]
    out = {"legs": {"W": len(W), "H": len(H), "D": len(D), "roster_used": len(used)}, "arms": {}}
    for arm in ARMS:
        legs = {k: cost_leg(arm, v) for k, v in (("W", W), ("H", H), ("D", D))}
        h1 = all(legs[k]["net_bp"][h] <= H1_BAR_BP for k in legs for h in HS)
        real_above = sum(legs[k]["filled_above_cap"] for k in legs)
        plant = {"big_filled": 0, "big_skipped": 0, "outer_filled": 0, "twin_missed": 0, "sell_missed": 0,
                 "failclosed_filled": 0, "off_grid": 0, "rows": 0}
        for seed in seeds:
            rng = random.Random(seed)
            rows = [W[rng.randrange(len(W))] for _ in range(N_PLANT)]
            for _, d, _o, sig, _cl in rows:
                for t in TICKS:
                    plant["rows"] += 1
                    # Re-registered for run 2 (note section 6, 11912215): two opens strictly
                    # beyond V4's cap and inside the outer limit; rows with V4's cap >= 0.19 skipped.
                    c4 = min(4 * sig, 0.20)
                    if c4 >= 0.19:
                        plant["big_skipped"] += 1
                    else:
                        for g in (c4 + (0.20 - c4) / 3, c4 + 2 * (0.20 - c4) / 3):
                            plant["big_filled"] += buy_fills(arm, d, sig, d * (1 + g), t) == "fill"
                    plant["outer_filled"] += buy_fills(arm, d, sig, d * 1.25, t) == "fill"
                    plant["twin_missed"] += buy_fills(arm, d, sig, d * (1 + 2 * sig), t) != "fill"
                    plant["sell_missed"] += sell_fills(arm, d, d * 0.75, t) != "fill"
                    for bad in (0.0, float("nan")):
                        plant["failclosed_filled"] += buy_fills(arm, d, bad, d, t) == "fill"
                    try:
                        c = cap(arm, sig)
                    except ValueError:
                        c = None
                    if c is not None:
                        L, top = buy_limit(d, c, t), _d(d) * (1 + c)
                        plant["off_grid"] += not (top - t < L <= top)
        h2 = (real_above == 0 and plant["big_filled"] == 0 and plant["outer_filled"] == 0
              and plant["twin_missed"] == 0 and plant["off_grid"] == 0)
        h3 = plant["sell_missed"] == 0
        h4 = plant["failclosed_filled"] == 0
        out["arms"][arm] = {"legs": legs, "plants": plant, "real_filled_above_cap": real_above,
                            "holds": {"H1": h1, "H2": h2, "H3": h3, "H4": h4}}
    a = out["arms"]
    rec = dict(a["V4"]["holds"])
    reds = {"O0 reds H2": not a["O0"]["holds"]["H2"],
            "O1' reds H2": not a["O1'"]["holds"]["H2"],
            "V3 reds H1": not a["V3"]["holds"]["H1"]}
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
    rec["gate"] = "mc_cl1559_2_vol_cap"
    rec["seeds"] = seeds
    text = json.dumps(rec, indent=2, sort_keys=True, default=str) + "\n"
    from adaptive_apex.governance.gate_report import write_record
    print(text, end="")
    print(f"record: {write_record(text, a.out)}")
    return 0 if rec["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
