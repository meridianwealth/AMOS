"""R-CL1179 step 1: each option broken alone on our stores (read-only).

Question (CL-1179): the hunt steps no bar size longer than daily. What would a
WEEKLY or MONTHLY arm, resampled from the daily cache, actually add?

Arms, per (series, family), on the DEVELOPMENT span only (the daily series cut
at `holdout.boundary_for_dated`, so no held-out bar is read):
  D    daily bars, the family's pre-registered candidate (today's 1d arm)
  W    weekly bars (last close of each ISO week), SAME params in bars (the row's
       literal proposal: a new arm on the existing grid)
  M    monthly bars, same params in bars
  Wt   weekly bars, params rescaled to the SAME TIME span (N/5, floor 2)
  Dw   daily bars, daily params, but the position may change only on the last
       trading day of each ISO week (decision frequency, no new bar size)

Per arm: evaluable (enough bars after the lookback), trips a year, gross
capture per round trip (bps, the toll gate's own measure), gross and net
annualised Sharpe, and position agreement with D (does the arm find something
D does not?).

Families are the five price families the hunt finds on, mirrored from
scripts/run_specifications.py (r_breakout, r_ma_cross, r_ts_momentum,
r_stretch, r_rsi) and checked against them bar for bar by `--check`.

Costs (net only; capture per trip needs none): crypto 160 bps and forex 4 bps
round trip are loop_background.CLASS_COST (registry-derived); every other
class 20 bps round trip, CHOSEN A PRIORI as an order of magnitude for a liquid
listed equity, and stated as such in the note.

Usage: py -3.14 research/data/R-CL1179/step1_measure.py [--check] [--per-class N]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
LIVE = Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
CACHE = LIVE / "data" / "cache"
OUT = Path(__file__).resolve().parent / "step1_out.json"

CAND = {"breakout": {"N": 20, "M": 10}, "ma_cross": {"N": 200},
        "ts_momentum": {"N": 252}, "stretch_reversion": {"N": 20, "k": 2.0},
        "rsi_reversion": {"n": 14, "lower": 30, "upper": 70}}
COST_RT = {"crypto": 0.0160, "forex": 0.0004}
COST_OTHER = 0.0020
YEAR_BARS = {"D": 252.0, "Dw": 252.0, "W": 52.0, "Wt": 52.0, "M": 12.0}


def klass(name: str) -> str:
    suf = name.rsplit("_daily.csv", 1)[0].rsplit("_", 1)[-1]
    return {"CC": "crypto", "FOREX": "forex", "US": "us_equity"}.get(suf, "other_equity")


def read(path: Path):
    d, v = [], []
    with open(path, encoding="utf-8") as fh:
        next(fh, None)
        for line in fh:
            p = line.strip().split(",")
            if len(p) < 2:
                continue
            try:
                x = float(p[1])
            except ValueError:
                continue
            if x > 0 and math.isfinite(x):
                d.append(p[0][:10]); v.append(x)
    return d, np.asarray(v)


def positions(fam: str, px: np.ndarray, p: dict, allow=None) -> np.ndarray:
    """pos[i] = the rule's position decided at bar i's close (rs semantics).
    `allow[i]` False holds the previous position (Dw)."""
    n_ = len(px)
    pos = np.zeros(n_, dtype=np.int8)
    cur = 0
    if fam == "ma_cross":
        n = p["N"]; cs = np.concatenate([[0.0], np.cumsum(px)])
    elif fam == "rsi_reversion":
        n = p["n"]; d = np.diff(px, prepend=px[0])
        g = np.concatenate([[0.0], np.cumsum(np.maximum(d, 0))])
        l_ = np.concatenate([[0.0], np.cumsum(np.maximum(-d, 0))])
    elif fam == "stretch_reversion":
        n = p["N"]; cs = np.concatenate([[0.0], np.cumsum(px)])
        cs2 = np.concatenate([[0.0], np.cumsum(px * px)])
    for i in range(n_):
        if fam == "ts_momentum":
            n = p["N"]; want = 0 if i < n else int(px[i] > px[i - n])
        elif fam == "ma_cross":
            want = 0 if i < n else int(px[i] > (cs[i] - cs[i - n]) / n)
        elif fam == "breakout":
            N, M = p["N"], p["M"]
            if i < max(N, M):
                want = 0
            elif not cur and px[i] >= px[i - N:i].max():
                want = 1
            elif cur and px[i] <= px[i - M:i].min():
                want = 0
            else:
                want = cur
        elif fam == "stretch_reversion":
            k = p["k"]
            if i < n:
                want = 0
            else:
                s1 = cs[i] - cs[i - n]; s2 = cs2[i] - cs2[i - n]; ma = s1 / n
                var = max((s2 - n * ma * ma) / (n - 1), 0.0); sd = var ** 0.5
                if not cur and sd > 0 and px[i] < ma - k * sd:
                    want = 1
                elif cur and px[i] >= ma:
                    want = 0
                else:
                    want = cur
        elif fam == "rsi_reversion":
            lo, hi = p["lower"], p["upper"]
            if i < n + 1:
                want = 0
            else:
                ag = (g[i + 1] - g[i - n + 1]) / n; al = (l_[i + 1] - l_[i - n + 1]) / n
                rsi = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
                if not cur and rsi < lo:
                    want = 1
                elif cur and rsi > hi:
                    want = 0
                else:
                    want = cur
        else:
            raise KeyError(fam)
        if allow is not None and not allow[i]:
            want = cur
        cur = want
        pos[i] = cur
    return pos


def check_against_rs(px_d, dates):
    import scripts.run_specifications as rs
    s = list(zip(dates, px_d.tolist()))
    bad = {}
    for fam, p in CAND.items():
        mine = positions(fam, px_d, p)
        pos, theirs = 0, []
        for i in range(len(s)):
            pos = rs.SINGLE[fam](s, i, p, pos); theirs.append(pos)
        bad[fam] = int(np.sum(mine != np.asarray(theirs)))
    return bad


def resample(dates, px, how):
    keys = []
    for d in dates:
        y, m, dd = int(d[:4]), int(d[5:7]), int(d[8:10])
        keys.append(date(y, m, dd).isocalendar()[:2] if how == "W" else (y, m))
    idx = [i for i in range(len(keys)) if i == len(keys) - 1 or keys[i + 1] != keys[i]]
    return idx


def stats(px, pos, cost_rt, ybars, min_bars):
    r = np.diff(np.log(px))
    held = pos[:-1].astype(float)
    sr = held * r
    flips = np.abs(np.diff(pos.astype(int)))
    trips = flips.sum() / 2.0
    years = len(r) / ybars
    if len(px) < min_bars or years <= 0:
        return None
    gross = sr.sum()
    net_r = sr - np.concatenate([flips, [0]])[: len(sr)] * (cost_rt / 2.0)
    def shp(x):
        sd = x.std(ddof=1)
        return float(x.mean() / sd * math.sqrt(ybars)) if sd > 0 else 0.0
    return {"trips_yr": trips / years,
            "capture_bps": (gross / trips * 1e4) if trips > 0 else None,
            "sharpe_g": shp(sr), "sharpe_n": shp(net_r),
            "exposure": float(held.mean()), "years": years}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-class", type=int, default=60)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    from adaptive_apex.research.holdout import boundary_for_dated
    files = sorted(p for p in CACHE.glob("*_daily.csv"))
    by = defaultdict(list)
    for f in files:
        by[klass(f.name)].append(f)
    picked = []
    for k, fs in sorted(by.items()):
        step = max(1, len(fs) // a.per_class)
        picked += [(k, f) for f in fs[::step][: a.per_class]]
    rows = []
    checked = None
    for k, f in picked:
        dates, px = read(f)
        if len(px) < 300:
            continue
        dev = boundary_for_dated(list(zip(dates, px.tolist()))).index
        dates, px = dates[:dev], px[:dev]
        if a.check and checked is None and len(px) > 600:
            checked = {"series": f.name, "mismatched_bars": check_against_rs(px[:1500], dates[:1500])}
        cost = COST_RT.get(k, COST_OTHER)
        wi = resample(dates, px, "W"); mi = resample(dates, px, "M")
        allow = np.zeros(len(px), dtype=bool); allow[wi] = True
        rec = {"series": f.name, "class": k, "daily_bars": len(px),
               "weekly_bars": len(wi), "monthly_bars": len(mi), "arms": {}}
        for fam, p in CAND.items():
            lb = max(v for kk, v in p.items() if kk in ("N", "M", "n"))
            pt = {kk: (max(2, round(v / 5)) if kk in ("N", "M", "n") else v) for kk, v in p.items()}
            arms = {
                "D": (px, positions(fam, px, p), lb + 104),
                "Dw": (px, positions(fam, px, p, allow), lb + 104),
                "W": (px[wi], positions(fam, px[wi], p), lb + 104),
                "Wt": (px[wi], positions(fam, px[wi], pt), max(pt.get("N", 0), pt.get("M", 0), pt.get("n", 0)) + 104),
                "M": (px[mi], positions(fam, px[mi], p), lb + 24),
            }
            out = {}
            dpos_w = arms["D"][1][wi]
            for name, (x, ps, need) in arms.items():
                st = stats(x, ps, cost, YEAR_BARS[name], need)
                if st and name in ("W", "Wt"):
                    st["agree_with_D_at_week_end"] = float(np.mean(ps == dpos_w))
                out[name] = st
            rec["arms"][fam] = out
        rows.append(rec)
    OUT.write_text(json.dumps({"check": checked, "rows": rows}, indent=1), encoding="utf-8")
    summarise(rows, checked)


def summarise(rows, checked):
    print("rs mirror check:", checked)
    print("series:", len(rows), {k: sum(1 for r in rows if r["class"] == k) for k in sorted({r["class"] for r in rows})})
    for k in sorted({r["class"] for r in rows}):
        rr = [r for r in rows if r["class"] == k]
        wb = np.median([r["weekly_bars"] for r in rr]); mb = np.median([r["monthly_bars"] for r in rr])
        print(f"\n== {k}: n={len(rr)} median dev bars daily {np.median([r['daily_bars'] for r in rr]):.0f} weekly {wb:.0f} monthly {mb:.0f}")
        print("  fam                arm  eval  trips/yr  capture_bps  SR_gross  SR_net  share_net>D  agreeD")
        for fam in CAND:
            for arm in ("D", "Dw", "W", "Wt", "M"):
                xs = [r["arms"][fam][arm] for r in rr if r["arms"][fam][arm]]
                ds = [(r["arms"][fam][arm], r["arms"][fam]["D"]) for r in rr
                      if r["arms"][fam][arm] and r["arms"][fam]["D"]]
                if not xs:
                    print(f"  {fam:18s} {arm:3s} {0:5d}"); continue
                cap = [x["capture_bps"] for x in xs if x["capture_bps"] is not None]
                beat = (np.mean([a["sharpe_n"] > d["sharpe_n"] for a, d in ds]) if ds and arm != "D" else float("nan"))
                ag = [x.get("agree_with_D_at_week_end") for x in xs if x.get("agree_with_D_at_week_end") is not None]
                print(f"  {fam:18s} {arm:3s} {len(xs):5d} {np.median([x['trips_yr'] for x in xs]):9.2f} "
                      f"{(np.median(cap) if cap else float('nan')):12.1f} {np.median([x['sharpe_g'] for x in xs]):9.3f} "
                      f"{np.median([x['sharpe_n'] for x in xs]):7.3f} {beat:11.2f} {(np.median(ag) if ag else float('nan')):7.2f}")


if __name__ == "__main__":
    main()
