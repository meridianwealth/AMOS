"""MC gate for F62 / CL-1269 (addendum 1717): which HOLDOUT DESIGN, on our own series, and does a DATE
locator keep a reserved boundary where an INDEX locator does not.

R24 = "research/R-CL1269-split-reliability-and-holdout-design.md sections 4 and 5"

Pre-registered in that note: section 4 (948febe3) and section 5 (df747bb4, which replaces CQ1 and P3).
Committed alone after both, and not edited before the results.

WORLD. Every reservation key at 1d or 4h with a cache file (read-only, live cache), 4h cut from 1h by
`clock_bars.cut_for`, the first 272 bars dropped, at least 2,000 bars left. Demeaned close-to-close log
returns. Grid: 8 momentum rules on a DONOR series of the same bar size (circular offset 25-75% of its
length): no causal link to the target. Scenarios NULL / E1 persistent / E2 dead (before 60%) / E3 new
(from 60%) at a per-bar Sharpe of 1/sqrt(bars per year). A design selects the best development mean and
PASSES at holdout one-sided t >= 1.645.

DESIGNS. D1 last 25%; D1m last max(25%, MinTRL) capped at 50%; D2 a 25% block ending a year before the
end plus 4 weeks; D3 five 5% blocks; D4 purged 5-fold CV; D5 walk-forward over the last 25% in 5 steps.
Embargo ceil(1% N) each side of every held-out block.

CRITERIA. C0: D1 FP <= 0.075 per bar size. CQ1: under INSERT and REMOVE of 400 bars before the boundary,
the DATE locator misplaces nothing on any daily series and the INDEX locator misplaces on every one.
GREEN (exit 0) = C0 and CQ1. The decision rule (D1m or D4 beats D1 iff FP <= +0.02, POW >= +0.05,
STALE <= +0.05 on every seed) is reported in the record and decides the recommendation, not the exit.

PLANTS (--plant): P1 look-ahead positions (must break C0), P2 split mining on D1 (must break C0),
P3 index locator in CQ1's place (must break CQ1).

FEASIBILITY (o4e): null_cells_1d, null_cells_4h, edge_cells_1d, edge_cells_4h counted from the world
BEFORE any cell is scored, handed to `prereg_feasibility.require_inputs`.

Usage:
    py -3.14 scripts/mc_cl1269_holdout_design.py --root <live repo> --run-on YYYY-MM-DD
        [--seed N] [--plant P1|P2|P3] [--out PATH]
Without --seed it runs the fixed seeds 1269 and 20261211 and the fresh seed (ordinal of --run-on).
DETERMINISM: no clock; every draw from numpy's PCG64 at the stated seed.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import prereg_feasibility as pf  # noqa: E402
from adaptive_apex.research.holdout_discipline import mintrl_at_target  # noqa: E402

FIXED_SEEDS = (1269, 20261211)
LOOKBACKS = (5, 10, 20, 40, 60, 120, 180, 250)
HEAD_DROP = 272
MIN_BARS = 2000
REPS = 2
T_PASS = 1.645
C0_MAX = 0.075
BEAT = {"fp": 0.02, "pow": 0.05, "stale": 0.05}
DESIGNS = ("D1", "D1m", "D2", "D3", "D4", "D5")
FITS = {"D1": 1, "D1m": 1, "D2": 1, "D3": 1, "D4": 5, "D5": 5}
SCEN = ("NULL", "E1", "E2", "E3")


def _read(p):
    out = []
    with open(p, encoding="utf-8", newline="") as fh:
        rd = csv.reader(fh)
        next(rd, None)
        for r in rd:
            if len(r) < 2 or not r[1]:
                continue
            try:
                v = float(r[1])
            except ValueError:
                continue
            if v > 0:
                out.append((r[0], v))
    return out


def load_world(root):
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.series import clock_bars as cb
    md.CACHE = pathlib.Path(root) / "data" / "cache"
    keys = sorted({(json.loads(l)["instrument"], json.loads(l)["bar_size"])
                   for l in open(pathlib.Path(root) / "data/trials/holdout_reservations.jsonl", encoding="utf-8")
                   if l.strip()})
    world = {"1d": [], "4h": []}
    for sym, iv in keys:
        if iv not in world:
            continue
        p = md.cache_path(sym, iv)
        if not p.exists():
            continue
        s = _read(p)
        if iv == "4h":
            s = [(d, v) for d, v in cb.cut_for(sym, s, span_minutes=240, step_minutes=60) if v > 0]
        s = s[HEAD_DROP:]
        if len(s) < MIN_BARS + 1:
            continue
        px = np.array([v for _, v in s])
        r = np.diff(np.log(px))
        dates = [d for d, _ in s[1:]]
        n = len(r)
        if iv == "1d":
            bpy = 365.0 if sym.endswith(".CC") else 252.0
        else:
            yrs = max((dt.date.fromisoformat(dates[-1][:10]) - dt.date.fromisoformat(dates[0][:10])).days / 365.25, 1e-9)
            bpy = n / yrs
        mu, sd = r.mean(), r.std()
        sk = float(np.mean(((r - mu) / sd) ** 3))
        ku = float(np.mean(((r - mu) / sd) ** 4))
        mt = mintrl_at_target(bpy, sk, ku)
        world[iv].append({"sym": sym, "r": r - mu, "sd": float(sd), "dates": dates, "bpy": bpy,
                          "mintrl": mt})
    return world


def positions(src, n, off=0):
    """8 x n momentum positions from `src` (circularly offset), each at t from src[t-L..t-1]."""
    m = len(src)
    d = src[(np.arange(n) + off) % m]
    cs = np.concatenate([[0.0], np.cumsum(d)])
    t = np.arange(n)
    out = np.empty((len(LOOKBACKS), n))
    for i, L in enumerate(LOOKBACKS):
        s = cs[t] - cs[np.maximum(0, t - L)]
        out[i] = np.where(s >= 0, 1.0, -1.0)
    return out


def positions_lookahead(r):
    """P1: rule L reads the TARGET's own returns t-L+1..t, bar t included."""
    n = len(r)
    cs = np.concatenate([[0.0], np.cumsum(r)])
    t = np.arange(n)
    out = np.empty((len(LOOKBACKS), n))
    for i, L in enumerate(LOOKBACKS):
        s = cs[t + 1] - cs[np.maximum(0, t + 1 - L)]
        out[i] = np.where(s >= 0, 1.0, -1.0)
    return out


def tstat(x):
    if len(x) < 3:
        return -np.inf
    s = x.std(ddof=1)
    return -np.inf if s == 0 else float(x.mean() / s * math.sqrt(len(x)))


def pick(S, dev):
    return int(np.argmax(S[:, dev].mean(axis=1)))


def _mask_out(n, blocks, e):
    keep = np.ones(n, dtype=bool)
    for a, b in blocks:
        keep[max(0, a - e):min(n, b + e)] = False
    return np.flatnonzero(keep)


def judge(S, design, cell, n, plant=None):
    e = math.ceil(0.01 * n)
    if design == "D1":
        b = int(0.75 * n)
        if plant == "P2":
            best = -np.inf
            for f in np.arange(0.55, 0.951, 0.05):
                bb = int(f * n)
                k = pick(S, np.arange(bb))
                best = max(best, tstat(S[k, bb:]))
            return best >= T_PASS
        k = pick(S, np.arange(b))
        return tstat(S[k, b:]) >= T_PASS
    if design == "D1m":
        mt = cell["mintrl"]
        h = math.ceil(0.25 * n) if mt is None else max(math.ceil(0.25 * n), math.ceil(mt))
        h = min(h, int(0.5 * n))
        b = n - h
        k = pick(S, np.arange(b))
        return tstat(S[k, b:]) >= T_PASS
    if design == "D2":
        last = dt.date.fromisoformat(cell["dates"][-1][:10])
        tgt = (last - dt.timedelta(days=365) + dt.timedelta(days=28)).isoformat()
        end = next((i for i, d in enumerate(cell["dates"]) if d[:10] > tgt), None)
        if end is None:
            return None
        a = end - int(0.25 * n)
        if a < 0:
            return None
        k = pick(S, _mask_out(n, [(a, end)], e))
        return tstat(S[k, a:end]) >= T_PASS
    if design == "D3":
        w = int(0.05 * n)
        bl = [(int(n * c) - w // 2, int(n * c) - w // 2 + w) for c in (0.1, 0.3, 0.5, 0.7, 0.9)]
        k = pick(S, _mask_out(n, bl, e))
        test = np.concatenate([np.arange(a, b) for a, b in bl])
        return tstat(S[k, test]) >= T_PASS
    if design == "D4":
        oof = []
        for i in range(5):
            a, b = i * n // 5, (i + 1) * n // 5
            k = pick(S, _mask_out(n, [(a, b)], e))
            oof.append(S[k, a:b])
        return tstat(np.concatenate(oof)) >= T_PASS
    if design == "D5":
        s0 = int(0.75 * n)
        edges = np.linspace(s0, n, 6).astype(int)
        oos = []
        for a, b in zip(edges[:-1], edges[1:]):
            k = pick(S, np.arange(a))
            oos.append(S[k, a:b])
        return tstat(np.concatenate(oos)) >= T_PASS
    raise ValueError(design)


def run_seed(world, seed, plant=None):
    rng = np.random.default_rng(seed)
    counts = {f"{s}_cells_{iv}": len(world[iv]) * REPS for iv in world for s in ("null", "edge")}
    feas = pf.require_inputs({k: pf.times_entry(v) for k, v in counts.items()})
    res = {}
    for iv, cells in world.items():
        tally = {d: {s: [0, 0] for s in SCEN} for d in DESIGNS}
        for ci, cell in enumerate(cells):
            r, n = cell["r"], len(cell["r"])
            for _rep in range(REPS):
                j = int(rng.integers(0, len(cells) - 1))
                j = j + 1 if j >= ci else j
                donor = cells[j]["r"]
                off = int(rng.integers(int(0.25 * len(donor)), int(0.75 * len(donor)) + 1))
                k_edge = int(rng.integers(0, len(LOOKBACKS)))
                P = positions_lookahead(r) if plant == "P1" else positions(donor, n, off)
                a = cell["sd"] / math.sqrt(cell["bpy"])
                t = np.arange(n)
                masks = {"NULL": None, "E1": np.ones(n), "E2": (t < 0.6 * n).astype(float),
                         "E3": (t >= 0.6 * n).astype(float)}
                for sc in SCEN:
                    rs = r if masks[sc] is None else r + a * P[k_edge] * masks[sc]
                    S = P * rs
                    for d in DESIGNS:
                        v = judge(S, d, cell, n, plant=plant)
                        if v is None:
                            continue
                        tally[d][sc][0] += int(v)
                        tally[d][sc][1] += 1
        rates = {d: {s: (tally[d][s][0] / tally[d][s][1] if tally[d][s][1] else None) for s in SCEN}
                 for d in DESIGNS}
        res[iv] = {"series": len(cells), "cells_per_scenario": {d: tally[d]["NULL"][1] for d in DESIGNS},
                   "rates": {d: {"FP": rates[d]["NULL"], "POW": rates[d]["E1"], "STALE": rates[d]["E2"],
                                 "NEW": rates[d]["E3"]} for d in DESIGNS},
                   "fits_per_cell": FITS,
                   "C0": rates["D1"]["NULL"] <= C0_MAX}
    return {"seed": seed, "plant": plant, "feasibility": feas, "by_bar_size": res}


def cq1(world, plant=None):
    """Section 5's CQ1 on every daily series."""
    out = {"series": 0, "date_ok": 0, "index_misplaces": 0}
    for cell in world["1d"]:
        dates = [d[:10] for d in cell["dates"]]
        n = len(dates)
        b = int(n * 0.75)
        bd = dates[b]
        p = n // 2
        ins = dates[:p] + [dates[p - 1]] * 400 + dates[p:]
        rem = dates[:p - 400] + dates[p:]
        out["series"] += 1
        date_ok, idx_bad = True, True
        for kind, ds in (("INSERT", ins), ("REMOVE", rem)):
            if plant == "P3":
                cut = b
            else:
                cut = next(i for i, d in enumerate(ds) if d >= bd)
            dev, hold = ds[:cut], ds[cut:]
            if any(d >= bd for d in dev) or any(d < bd for d in hold):
                date_ok = False
            dev_i, hold_i = ds[:b], ds[b:]
            if kind == "REMOVE" and not any(d >= bd for d in dev_i):
                idx_bad = False
            if kind == "INSERT" and not any(d < bd for d in hold_i):
                idx_bad = False
        out["date_ok"] += int(date_ok)
        out["index_misplaces"] += int(idx_bad)
    out["pass"] = out["series"] > 0 and out["date_ok"] == out["series"] and out["index_misplaces"] == out["series"]
    return out


def decide(records):
    """The pre-registered decision rule over the seeds' records (not the exit code)."""
    out = {}
    for iv in records[0]["by_bar_size"]:
        beats = {}
        for x in DESIGNS:
            if x == "D1":
                continue
            ok = True
            for rec in records:
                R = rec["by_bar_size"][iv]["rates"]
                if None in (R[x]["FP"], R[x]["POW"], R[x]["STALE"]):
                    ok = False
                    break
                if not (R[x]["FP"] <= R["D1"]["FP"] + BEAT["fp"]
                        and R[x]["POW"] >= R["D1"]["POW"] + BEAT["pow"]
                        and R[x]["STALE"] <= R["D1"]["STALE"] + BEAT["stale"]):
                    ok = False
            beats[x] = ok
        deciding = [x for x in ("D1m", "D4") if beats[x]]
        if not deciding:
            rec_d = "D1"
        else:
            rec_d = max(deciding, key=lambda x: sum(r["by_bar_size"][iv]["rates"][x]["POW"] for r in records))
        out[iv] = {"beats_D1": beats, "recommended": rec_d}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--plant", choices=("P1", "P2", "P3"))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    fresh = dt.date.fromisoformat(a.run_on).toordinal()
    if fresh in FIXED_SEEDS:
        print("fresh seed equals a fixed seed", file=sys.stderr)
        return 2
    world = load_world(a.root)
    seeds = [a.seed] if a.seed is not None else [*FIXED_SEEDS, fresh]
    recs = []
    for s in seeds:
        rec = run_seed(world, s, plant=a.plant) if a.plant in (None, "P1", "P2") else None
        q = cq1(world, plant=a.plant)
        green = q["pass"] and (rec is None or all(v["C0"] for v in rec["by_bar_size"].values()))
        recs.append({"seed": s, "plant": a.plant, "run_on": a.run_on, "R24": "research/R-CL1269-split-reliability-and-holdout-design.md sections 4 and 5",
                     "gate": rec, "CQ1": q, "verdict": "GREEN" if green else "RED"})
    full = [r["gate"] for r in recs if r["gate"] is not None]
    out = {"records": recs, "decision": decide(full) if full and a.plant is None else None,
           "verdict": "GREEN" if all(r["verdict"] == "GREEN" for r in recs) else "RED"}
    text = json.dumps(out, indent=1, default=float)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + chr(10), a.out)
    print(text)
    return 0 if out["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
