"""Gate — F28 / CL-1085, R-CL1085-1 step 4 (fresh): does stop-hunting show on assets step 1 never read, and what
would an index trigger spare on Kraken's own prices? Session A9, 2026-12-22. Pre-registration:
research/R-CL1085-1-four-steps.md section 10 (commit ad6033fa), committed before this file.

    py -3.14 scripts/mc_cl1085_stop_hunt.py                    # the record (null seeds 20261222 and 20261223)
    py -3.14 scripts/mc_cl1085_stop_hunt.py --plant-reversal   # must go RED (R1), exit 1
    py -3.14 scripts/mc_cl1085_stop_hunt.py --plant-round      # must go RED (R2), exit 1
    py -3.14 scripts/mc_cl1085_stop_hunt.py --plant-local      # must go RED (R3), exit 1

Data: Binance 15m OHLC for ETH-USD and SOL-USD from 2023-01-01 (fresh), BTC-USD 15m as the market-wide reference;
Kraken's public hourly OHLC for XBTUSD and XRPUSD (latest 720 bars) fetched ONCE and saved under research/cl1085/,
then read from the saved file. Entries, horizon, the "hunted" definition, the 113 bps level and the shuffled-bar
null are step 1's (research/cl1085/stop_hunt_step1.py), restated here so the gate stands alone.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["--plant-reversal: every first pierce is made to trade back to the entry within 4 h, so hunted exceeds the null and R1 fails -> RED (exit 1)",
            "--plant-round: every in-band pierce is made to reverse, so the in-band hunted rate exceeds out-of-band + 0.05 and R2 fails -> RED (exit 1)",
            "--plant-local: each hunted pierce is paired with a random BTC bar, so the market-wide share falls under 0.70 and R3 fails -> RED (exit 1)"],
    "green": ["unplanted: on ETH and SOL, hunted below the shuffled null at both seeds (R1), in-band not above out-of-band + 0.05 (R2), >= 0.70 market-wide (R3); exit 0"],
    "same_path": "the step-1 measurement's definitions (research/cl1085/stop_hunt_step1.py), restated; no shipped module decides here",
    "seeds": {"fixed": [20261222], "fresh": [20261223]},
}
LIVE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
SRC = os.path.join(LIVE, "data", "cache", "binance_ohlcv")
OUT = os.path.join("artifacts", "mc_cl1085_stop_hunt.json")
START = "2023-01-01"
DIST = 113 / 1e4
HORIZON, HUNT_N = 960, 16
ROUND = {"ETH-USD": 100.0, "SOL-USD": 10.0}
BAND, TOL, MW = 0.003, 0.05, 0.70
SEEDS = (20261222, 20261223)
KRAKEN = {"XBTUSD": "BTC-USD", "XRPUSD": "XRP-USD"}
G_LEVELS, G_HORIZON = (75, 113), 24


def load(sym, interval="15m"):
    d, h, l, c = [], [], [], []
    with open(os.path.join(SRC, f"{sym}_CC_{interval}.csv"), newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d.append(r["date"]); h.append(float(r["high"])); l.append(float(r["low"])); c.append(float(r["close"]))
    return np.array(d), np.array(h), np.array(l), np.array(c)


def shuffled(h, l, c, seed):
    rng = np.random.default_rng(seed)
    o = np.concatenate([[c[0]], c[:-1]])
    idx = rng.permutation(len(c))
    rh, rl, rc = (h / o)[idx], (l / o)[idx], (c / o)[idx]
    cc = c[0] * np.cumprod(rc)
    oo = np.concatenate([[c[0]], cc[:-1]])
    return oo * rh, oo * rl, cc


def hunts(d, h, l, c, sym, plant_rev=False, plant_round=False):
    """Per daily entry: (pierced, hunted, in_band, pierce bar date)."""
    out = []
    for i in range(len(d) - HORIZON - 1):
        if d[i] < START or not d[i].endswith("23:45"):
            continue
        P = c[i]; S = P * (1 - DIST)
        R = ROUND.get(sym)
        inb = bool(R) and (np.ceil(S / R) * R - S) / (np.ceil(S / R) * R) <= BAND
        hit = np.nonzero(l[i + 1:i + 1 + HORIZON] <= S)[0]
        if not len(hit):
            out.append((False, False, inb, None)); continue
        j = i + 1 + hit[0]
        hunted = bool((h[j:j + HUNT_N] >= P).any())
        if plant_rev or (plant_round and inb):
            hunted = True
        out.append((True, hunted, inb, d[j]))
    return out


def rate(xs):
    n = sum(1 for x in xs if x[0])
    return (sum(1 for x in xs if x[1]) / n if n else float("nan")), n


def kraken_series(pair):
    path = os.path.join(REPO, "research", "cl1085", f"kraken_ohlc_60_{pair}.json")
    if not os.path.exists(path):
        url = f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval=60"
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}),
                                     timeout=40).read()
        body = json.loads(raw)
        rec = {"url": url, "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "sha256": hashlib.sha256(raw).hexdigest(), "body": body}
        write_record(json.dumps(rec) + "\n", path)
    with open(path, encoding="utf-8") as fh:
        rec = json.load(fh)
    rows = next(v for k, v in rec["body"]["result"].items() if k != "last")
    rows = rows[:-1]          # the newest bar is still forming
    return rec, [(datetime.fromtimestamp(int(r[0]), timezone.utc).strftime("%Y-%m-%d %H:%M"),
                  float(r[2]), float(r[3]), float(r[4])) for r in rows]


def g_arm():
    res = {}
    for pair, sym in KRAKEN.items():
        rec, kr = kraken_series(pair)
        bd, bh, bl, bc = load(sym, "1h")
        bidx = {t: k for k, t in enumerate(bd)}
        kr = [r for r in kr if r[0] in bidx]
        out = {"fetched_utc": rec["fetched_utc"], "sha256": rec["sha256"][:16], "hours_overlapping": len(kr)}
        for lv in G_LEVELS:
            kp = only_k = 0
            for i in range(len(kr) - G_HORIZON):
                P = kr[i][3]; S = P * (1 - lv / 1e4)
                seg = kr[i + 1:i + 1 + G_HORIZON]
                kh = [k for k, r in enumerate(seg) if r[2] <= S]
                if not kh:
                    continue
                kp += 1
                k = kh[0]
                bS = bc[bidx[kr[i][0]]] * (1 - lv / 1e4)      # Binance's own entry, same hour
                b_lows = [bl[bidx[r[0]]] for r in seg[:k + 1]]
                only_k += min(b_lows) > bS
            out[f"{lv}bps"] = {"pierced_on_kraken": kp, "not_pierced_on_binance": only_k,
                               "share": (only_k / kp) if kp else None}
        res[pair] = out
    return res


def run(plants):
    res = {"assets": {}, "prereg": "research/R-CL1085-1-four-steps.md section 10, ad6033fa"}
    db, hb, lb, cb = load("BTC-USD")
    bi = {t: k for k, t in enumerate(db)}
    rng = np.random.default_rng(20261222)
    ok = True
    for sym in ("ETH-USD", "SOL-USD"):
        d, h, l, c = load(sym)
        xs = hunts(d, h, l, c, sym, plant_rev=plants["reversal"], plant_round=plants["round"])
        hr, n = rate(xs)
        nulls = {}
        for s in SEEDS:
            nh, nl, nc = shuffled(h, l, c, s)
            nulls[str(s)] = rate(hunts(d, nh, nl, nc, sym))[0]
        r1 = all(hr < v for v in nulls.values())
        inb = [x for x in xs if x[2]]; outb = [x for x in xs if not x[2]]
        ri, ni = rate(inb); ro, no = rate(outb)
        r2 = not (ri > ro + TOL)
        pierce_dates = [x[3] for x in xs if x[1]]
        both = tot = 0
        for t in pierce_dates:
            k = bi.get(t)
            if plants["local"]:
                k = int(rng.integers(1, len(db)))
            if k is None or k == 0:
                continue
            tot += 1
            both += lb[k] / cb[k - 1] - 1 <= -0.5 * DIST
        mw = both / tot if tot else float("nan")
        r3 = mw >= MW
        res["assets"][sym] = {"entries": len(xs), "pierced": n, "hunted_rate": hr, "null_hunted": nulls,
                              "R1": r1, "in_band": {"rate": ri, "pierced": ni}, "out_band": {"rate": ro, "pierced": no},
                              "R2": r2, "market_wide": {"share": mw, "hunted_paired": tot}, "R3": r3}
        ok = ok and r1 and r2 and r3
    res["G"] = g_arm()
    res["verdict"] = "GREEN" if ok else "RED"
    return res, ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--plant-reversal", action="store_true")
    ap.add_argument("--plant-round", action="store_true")
    ap.add_argument("--plant-local", action="store_true")
    a = ap.parse_args(argv)
    plants = {"reversal": a.plant_reversal, "round": a.plant_round, "local": a.plant_local}
    res, ok = run(plants)
    res.update({"plants": plants, "R24": R24})
    text = json.dumps(res, indent=2, sort_keys=True, default=str)
    print(text)
    tag = "_".join(k for k, v in plants.items() if v)
    out = OUT if not tag else OUT.replace(".json", f"_plant_{tag}.json")
    write_record(text + "\n", os.path.join(REPO, out))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
