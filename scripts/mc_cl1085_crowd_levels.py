"""Gate — F28 / CL-1085, R-CL1085-1 step 4 per class (fresh): are stop sweeps concentrated at crowd-computable levels,
does a stop just BEYOND a round number fare better than one AT it, and does gap-aware sizing hold the risk budget?
Session A9, 2026-12-22. Pre-registration: research/R-CL1085-1-four-steps.md section 15 (commit 1f99a51b), committed
before this file.

    py -3.14 scripts/mc_cl1085_crowd_levels.py                     # the record
    py -3.14 scripts/mc_cl1085_crowd_levels.py --plant-sweep       # must go RED (T1, crypto), exit 1
    py -3.14 scripts/mc_cl1085_crowd_levels.py --plant-no-gap-size # must go RED (T3 I2 breach), exit 1
    py -3.14 scripts/mc_cl1085_crowd_levels.py --plant-equality    # must go RED (T3 crypto I2), exit 1

*Dated correction, 2026-12-23 (F28 / CL-1085, A9; owed by ledger addendum 1911's LEFTOVERS, "the gate's
breach test counts a stop filled exactly at its level as a breach (float equality); its own plant at the
budget is owed").* ~~`np.mean(np.array(v) < -1.0)`~~: a stop filled EXACTLY at its level loses exactly the
1.0-unit budget, and float rounding made it -1.0000001, a breach. `breach_share` now reads a breach as a
loss beyond the budget by more than `BREACH_TOL`; `--plant-equality` restores the old test and must read
RED. No criterion moves (BREACH_MAX, the sizes, the data and the seed are section 15's). The record as
run on 1f99a51b (`artifacts/mc_cl1085_crowd_levels.json`, RED) is KEPT; the corrected gate writes
`artifacts/mc_cl1085_crowd_levels_v2.json` and its plants beside it.

Definitions are research/cl1085/crowd_levels_step1.py's (section 12), restated here so the gate stands alone; entries
do NOT overlap (one per horizon). Read-only; bootstrap seeded; no clock.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import math
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["--plant-equality: the breach test without its tolerance; a stop filled exactly at its level reads as a breach and crypto's I2 (g = 0) breach share rises over 0.05 -> RED (exit 1)",
            "--plant-sweep: every crypto swing-low pierce bar is made to close back above the level; T1's interval lies above 0 for crypto -> RED (exit 1)",
            "--plant-no-gap-size: I2 sizes with g = 0; its breach share rises over 0.05 in US equities -> RED (exit 1)"],
    "green": ["unplanted: no class has a structural crowd level whose wick-minus-control interval lies above 0 (T1), and I2's breach share < 0.05 in every class (T3); exit 0"],
    "same_path": "research/cl1085/crowd_levels_step1.py's definitions (section 12), restated; no shipped module decides here",
    "seeds": {"fixed": [20261226]},
}
LIVE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache"
OUT = os.path.join("artifacts", "mc_cl1085_crowd_levels_v2.json")   # 2026-12-23: the corrected gate's record
#: A loss counts as a breach only past the budget by more than this. Chosen a priori: nine orders above
#: double rounding on unit-scale P&L (about 1e-16), and far below any loss that matters (1e-9 of the budget).
BREACH_TOL = 1e-9
SEED, B = 20261226, 2000
SWING_N, ATR_N, CTRL, BEYOND = 20, 14, (0.75, 1.25), 0.001
STOP, I3_STOP, BREACH_MAX, I3_FLOOR = 0.02, 0.04, 0.05, -0.05
GAP_P95 = {"crypto": 0.0, "US equities": 0.0343, "EU/Asia equities": 0.0343, "FX": 0.0832}


def load(path, start, end="9999", crypto=False, adj=True):
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if not (start <= r["date"] < end):
                continue
            try:
                o, h, l, c = float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])
            except (ValueError, KeyError):
                continue
            if min(o, h, l, c) <= 0:
                continue
            ratio = float(r["adjusted_close"]) / c if (adj and not crypto and r.get("adjusted_close")) else 1.0
            rows.append((r["date"], o, h, l, c, ratio))
    if not rows:
        return None
    d = np.array([x[0] for x in rows])
    return d, *(np.array([x[k] for x in rows]) for k in range(1, 6))


def atr(h, l, c):
    prev = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum(h - l, np.maximum(abs(h - prev), abs(l - prev)))
    out = np.full(len(c), np.nan)
    cs = np.cumsum(tr)
    out[ATR_N:] = (cs[ATR_N:] - cs[:-ATR_N]) / ATR_N
    return out


def round_unit(cls, P, sym):
    if cls == "crypto":
        return 10 ** math.floor(math.log10(P))            # one significant figure: 0.1 for ADA, 100 for LTC
    if cls == "FX":
        return 0.5 if P > 20 else 0.005
    return 10 ** math.floor(math.log10(P)) / 2 if P >= 1 else 0.05    # half the leading decade


def first_pierce(l, i, L, H):
    hit = np.nonzero(l[i + 1:i + 1 + H] <= L)[0]
    return (i + 1 + hit[0]) if len(hit) else None


def wick_at(c, l, i, L, H, plant_close=None):
    j = first_pierce(l, i, L, H)
    if j is None:
        return None
    close = plant_close(j, L) if plant_close else c[j]
    return int(close > L)


def reclaim_at(h, l, i, L, H, M, P):
    j = first_pierce(l, i, L, H)
    if j is None:
        return None
    return int((h[j:j + M] >= L + 0.5 * (P - L)).any())


def breach_share(losses, tol=BREACH_TOL):
    """Share of trades whose P&L per unit of risk budget is below -1 by more than `tol`. A stop filled
    exactly at its level loses exactly the budget and is NOT a breach (the 2026-12-23 correction)."""
    if not losses:
        return None
    return float(np.mean(np.array(losses) < -1.0 - tol))


def boot(diff_pairs, rng):
    """95% interval of mean(a) - mean(b) over entries, resampling entries."""
    a = np.array([x for x, _ in diff_pairs if x is not None], dtype=float)
    b = np.array([y for _, y in diff_pairs if y is not None], dtype=float)
    if len(a) < 20 or len(b) < 20:
        return None
    ds = [a[rng.integers(0, len(a), len(a))].mean() - b[rng.integers(0, len(b), len(b))].mean() for _ in range(B)]
    return float(a.mean() - b.mean()), float(np.percentile(ds, 2.5)), float(np.percentile(ds, 97.5)), len(a), len(b)


def run_class(cls, series, *, H, M, intraday, plants, rng):
    crowd = {k: [] for k in ("swing20", "round", "prevday", "orange")}
    t2 = {"at": [], "beyond": []}
    t3 = {"I1": [], "I2": [], "I3": []}
    g = 0.0 if plants["no_gap_size"] else GAP_P95[cls]
    for sym, (d, o, h, l, c, ratio) in series:
        a = atr(h, l, c)
        day_low, or_low, prev_of = {}, {}, {}
        if intraday:
            for k, t in enumerate(d):
                day_low[t[:10]] = min(day_low.get(t[:10], 1e18), l[k])
                if t[11:13] == "00":
                    or_low[t[:10]] = min(or_low.get(t[:10], 1e18), l[k])
            days = sorted(day_low)
            prev_of = {days[k]: days[k - 1] for k in range(1, len(days))}
        i = SWING_N + ATR_N
        while i < len(c) - H - 1:
            if intraday and not d[i].endswith("23:45"):
                i += 1
                continue
            if abs(ratio[i + H] / ratio[i] - 1) > 0.02:
                i += H
                continue
            P = c[i]
            levels = {"swing20": l[i - SWING_N + 1:i + 1].min(),
                      "round": math.floor(P / round_unit(cls, P, sym)) * round_unit(cls, P, sym)}
            if intraday:
                dk = d[i][:10]
                if dk in prev_of:
                    levels["prevday"] = day_low[prev_of[dk]]
            else:
                levels["prevday"] = l[i - 1]
            for kind, L in levels.items():
                if not (0 < L < P) or (P - L) / P > 0.25 or (P - L) / P < 1e-4:
                    continue
                dist = (P - L) / P
                planter = ((lambda j, LL: LL * 1.0001) if (plants["sweep"] and cls == "crypto" and kind == "swing20")
                           else None)
                wc = wick_at(c, l, i, L, H, planter)
                ctl = [wick_at(c, l, i, P * (1 - dist * f), H) for f in CTRL]
                ctl = [x for x in ctl if x is not None]
                crowd[kind].append((wc, float(np.mean(ctl)) if ctl else None))
                if kind == "round":
                    t2["at"].append(reclaim_at(h, l, i, L, H, M, P))
                    t2["beyond"].append(reclaim_at(h, l, i, L * (1 - BEYOND), H, M, P))
            # T3: sizing
            for name, stop, size in (("I1", STOP, 1 / STOP), ("I2", STOP, 1 / (STOP + g)), ("I3", I3_STOP, 1 / I3_STOP)):
                L = P * (1 - stop)
                j = first_pierce(l, i, L, H)
                exit_px = (min(o[j], L) if j is not None else c[i + H])
                t3[name].append(size * (exit_px / P - 1))
            i += H
    res = {"T1": {}, "T2": None, "T3": {}}
    t1_holds = True
    for kind, pairs in crowd.items():
        a = [x for x, _ in pairs if x is not None]
        b = [y for _, y in pairs if y is not None]
        bt = boot([(x, None) for x in a] + [(None, y) for y in b], rng)
        res["T1"][kind] = bt and {"diff": bt[0], "lo": bt[1], "hi": bt[2], "n_crowd": bt[3], "n_control": bt[4]}
        if bt and bt[1] > 0:
            t1_holds = False
    bt2 = boot([(x, None) for x in t2["beyond"]] + [(None, y) for y in t2["at"]], rng)
    res["T2"] = bt2 and {"beyond_minus_at": bt2[0], "lo": bt2[1], "hi": bt2[2], "n_beyond": bt2[3], "n_at": bt2[4],
                         "provision_kept": bool(bt2[2] < 0)}
    breach = {k: breach_share(v, 0.0 if plants.get("equality") else BREACH_TOL) for k, v in t3.items()}
    mean = {k: float(np.mean(v)) if v else None for k, v in t3.items()}
    i3 = boot([(x, None) for x in t3["I3"]] + [(None, y) for y in t3["I1"]], rng)
    res["T3"] = {"entries": len(t3["I1"]), "breach_share": breach, "mean_pnl_per_risk": mean,
                 "I3_minus_I1": i3 and {"diff": i3[0], "lo": i3[1], "hi": i3[2]},
                 "I3_recommended": bool(i3 and i3[1] > I3_FLOOR), "gap_g": g}
    res["T1_holds"] = t1_holds
    res["I2_holds"] = bool(breach["I2"] is not None and breach["I2"] < BREACH_MAX)
    return res


def classes():
    out = {}
    out["crypto"] = ([(s, load(os.path.join(LIVE, "binance_ohlcv", f"{s}-USD_CC_15m.csv"), "2023-01-01", crypto=True))
                      for s in ("ADA", "LTC", "DOGE", "AVAX", "LINK")], 96, 16, True)
    out["US equities"] = ([(s, load(os.path.join(LIVE, f"{s}_US_ohlcv.csv"), "2015-01-01"))
                           for s in ("GOOGL", "META", "KO", "PG", "UNH", "HD", "JNJ")], 20, 5, False)
    eu_asia = []
    for sfx in ("XETRA", "LSE", "PA", "AS", "SW", "KO", "HK"):
        for p in sorted(glob.glob(os.path.join(LIVE, f"*_{sfx}_ohlcv.csv"))):
            eu_asia.append((os.path.basename(p)[:-10], load(p, "2015-01-01")))
    out["EU/Asia equities"] = (eu_asia, 20, 5, False)
    out["FX"] = ([(os.path.basename(p).split("_")[0], load(p, "2010-01-01", "2015-01-01", adj=False))
                  for p in sorted(glob.glob(os.path.join(LIVE, "fx_candles", "*_FOREX_daily.csv")))], 20, 5, False)
    return {k: ([(s, x) for s, x in v[0] if x is not None and len(x[0]) > 200], *v[1:]) for k, v in out.items()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--plant-sweep", action="store_true")
    ap.add_argument("--plant-no-gap-size", action="store_true")
    ap.add_argument("--plant-equality", action="store_true")
    a = ap.parse_args(argv)
    plants = {"sweep": a.plant_sweep, "no_gap_size": a.plant_no_gap_size, "equality": a.plant_equality}
    rng = np.random.default_rng(SEED)
    res = {"prereg": "research/R-CL1085-1-four-steps.md section 15, 1f99a51b", "plants": plants, "R24": R24, "classes": {}}
    ok = True
    for cls, (series, H, M, intraday) in classes().items():
        r = run_class(cls, series, H=H, M=M, intraday=intraday, plants=plants, rng=rng)
        r["assets"] = [s for s, _ in series]
        res["classes"][cls] = r
        ok = ok and r["T1_holds"] and r["I2_holds"]
    res["verdict"] = "GREEN" if ok else "RED"
    text = json.dumps(res, indent=2, sort_keys=True, default=str)
    print(text)
    tag = "_".join(k for k, v in plants.items() if v)
    write_record(text + "\n", os.path.join(REPO, OUT if not tag else OUT.replace(".json", f"_plant_{tag}.json")))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
