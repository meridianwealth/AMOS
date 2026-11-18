r"""CL-58 survivorship measurement (F199; research/R-F199-pit-replay-proofs.md Part 3, step 3a,
pre-registered in a9173084 BEFORE this file existed).

    py -3.14 research/measure_f199_cl58_survivorship.py --out artifacts/f199_cl58_survivorship/run1.json
    py -3.14 research/measure_f199_cl58_survivorship.py --i0-only        # the invariant alone

Read-only over the estate: reads artifacts/breadth_pit_cache through scripts/rebuild_breadth_pit.py
and writes only --out. On real point-in-time S&P data it asks whether conditioning on "still trading
today" (ALIVE) inflates six long/flat timing families' replay Sharpe against the roster as it stood
(PIT), and against today's roster applied backwards (NOW).

Implementation details the pre-registration did not fix, stated so a reader can check them:
  * a name with fewer than WARMUP bars before T starts trading once warm (the rule is flat before
    its own lookback anyway); the window still ends at T+5y;
  * the departure haircut multiplies the final equity point by (1 + delta) when the rule holds the
    name at its last bar, i.e. the last return becomes (1 + r)(1 + delta) - 1;
  * the bootstrap is PAIRED for ALIVE - PIT (ALIVE is the alive subset of each PIT resample) and
    independent for NOW (a different roster).
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
for p in (HERE, HERE / "scripts"):
    sys.path.insert(0, str(p))

import run_specifications as rs  # noqa: E402
from adaptive_apex.research import pit_replay as pr  # noqa: E402

FAMILIES = ("stretch_reversion", "breakout", "ma_cross", "rsi_reversion", "ma_crossover",
            "ts_momentum")
REVERSION = ("stretch_reversion", "rsi_reversion")
TREND = ("breakout", "ma_cross", "ma_crossover", "ts_momentum")
TS = ("2014-01-02", "2016-01-04", "2018-01-02", "2020-01-02")
YEARS = 5
ALIVE_FROM = "2026-08-01"
DELTAS = (0.0, -0.30, -1.0)
DECISION_DELTA = -0.30
COST_SIDE = 0.001
MIN_BARS = 20
BAR = 0.10
SEED = 20261118
BOOT = 5000
WARM = rs.WARMUP


def plus_years(d: str, n: int) -> str:
    y = dt.date.fromisoformat(d)
    try:
        return y.replace(year=y.year + n).isoformat()
    except ValueError:
        return y.replace(year=y.year + n, day=28).isoformat()


def load():
    sys.path.insert(0, str(LIVE / "scripts"))
    import rebuild_breadth_pit as rb
    prices = rb.load_prices()
    m = rb.membership()
    series = {s: sorted((d, float(v)) for d, v in px.items() if v is not None and float(v) > 0)
              for s, px in prices.items()}
    return {s: v for s, v in series.items() if len(v) > WARM + 2}, m


def positions(family, series):
    params = dict(rs.GRIDS[family][1])
    fn, pos, out = rs.SINGLE[family], 0, []
    for i in range(WARM, len(series)):
        pos = fn(series, i, dict(params), pos)
        out.append(pos)
    return out


def engine(series, pos, start_bar, end_bar, delta, departed):
    """`fast_sharpe`'s convention (mc_f199_cl59_admissibility.py), returning (sharpe, net, n_rets).
    The haircut applies when the name departs inside the window while held."""
    eq, held, pending, pts = 1.0, False, None, []
    for t in range(start_bar, end_bar):
        px, prev = series[t][1], series[t - 1][1]
        if pending == "enter" and not held:
            eq *= 1.0 / (1.0 + COST_SIDE)
            held = True
        elif pending == "exit" and held:
            eq *= px * (1.0 - COST_SIDE) / prev
            held = False
        elif held:
            eq *= px / prev
        pending = None
        sig = pos[t - WARM] if 0 <= t - WARM < len(pos) else None
        if sig is not None:
            if sig and not held:
                pending = "enter"
            elif not sig and held:
                pending = "exit"
        pts.append(eq)
    if departed and held and pts:
        pts[-1] = pts[-1] * (1.0 + delta)
    if not pts:
        return None, None, 0
    net = pts[-1] - 1.0
    rets = [pts[i] / pts[i - 1] - 1 for i in range(1, len(pts))]
    if len(rets) < MIN_BARS:
        return None, net, len(rets)
    mu = sum(rets) / len(rets)
    v = sum((x - mu) ** 2 for x in rets) / (len(rets) - 1)
    return (mu / math.sqrt(v) * math.sqrt(252) if v > 0 else None), net, len(rets)


def bounds(series, t, end):
    dates = [d for d, _ in series]
    start_bar = max(bisect.bisect_left(dates, t), WARM + 1)
    end_bar = bisect.bisect_right(dates, end)
    return start_bar, end_bar


def i0(series_by, roster):
    worst, n = 0.0, 0
    for s in sorted(roster)[:20]:
        ser = series_by[s]
        sb, eb = bounds(ser, TS[0], plus_years(TS[0], YEARS))
        if eb - sb < MIN_BARS + 2:
            continue
        cut = ser[:eb]
        pos = positions("ts_momentum", cut)
        mine, _, _ = engine(cut, pos, sb, eb, 0.0, False)
        adm = pr.admissibility(None, first_look_on=None)
        with tempfile.TemporaryDirectory(prefix="f199_cl58_") as td:
            r = pr.replay_window(strategy_id="I0", family="ts_momentum", instrument=s,
                                 candidate=dict(rs.GRIDS["ts_momentum"][1]),
                                 candidate_basis="dev-chosen", series=cut, dev_n=sb - WARM,
                                 cost_side=COST_SIDE, positions=pos, regime_labels={},
                                 admissibility=adm, replay_store_dir=td)
        if mine is None or r.paper_sharpe is None:
            continue
        worst, n = max(worst, abs(mine - r.paper_sharpe)), n + 1
    return {"status": "OK" if n >= 10 and worst < 1e-6 else "FAILED", "max_abs_diff": worst,
            "checked": n}


def measure(series_by, m):
    pos_cache = {}
    now = set(m._current)
    per_t = {}
    for t in TS:
        end = plus_years(t, YEARS)
        pit = sorted(s for s in m.members_on(t) if s in series_by)
        nowr = sorted(s for s in now if s in series_by and series_by[s][0][0] <= t)
        names = sorted(set(pit) | set(nowr))
        rec = {}
        for s in names:
            ser = series_by[s]
            sb, eb = bounds(ser, t, end)
            if eb - sb < 2:
                continue
            last = ser[-1][0]
            departed = last < end and last < ALIVE_FROM
            alive = last >= ALIVE_FROM
            row = {"alive": alive, "departed": departed, "S1": {}, "S2": {}}
            for f in FAMILIES:
                key = (s, f)
                if key not in pos_cache:
                    pos_cache[key] = positions(f, ser)
                for d in DELTAS:
                    sh, net, _ = engine(ser, pos_cache[key], sb, eb, d, departed)
                    row["S1"][f"{f}|{d}"] = sh
                    row["S2"][f"{f}|{d}"] = net
            rec[s] = row
        per_t[t] = {"end": end, "pit": [s for s in pit if s in rec],
                    "now": [s for s in nowr if s in rec], "rec": rec}
        print(t, "PIT", len(per_t[t]["pit"]), "NOW", len(per_t[t]["now"]),
              "departed in PIT", sum(rec[s]["departed"] for s in per_t[t]["pit"]), flush=True)
    return per_t


def matrix(per_t, t, names, stat, d):
    rec = per_t[t]["rec"]
    return np.array([[(rec[s][stat][f"{f}|{d}"] if rec[s][stat][f"{f}|{d}"] is not None
                       else np.nan) for f in FAMILIES] for s in names], dtype=float)


def analyse(per_t):
    rng = np.random.default_rng(SEED)
    out = {}
    for stat in ("S1", "S2"):
        for d in DELTAS:
            pt, alive_point, now_point, pit_point = [], [], [], []
            draws_alive, draws_now = np.zeros((BOOT, len(FAMILIES))), np.zeros((BOOT, len(FAMILIES)))
            excluded = {}
            for t in TS:
                pit, nowr = per_t[t]["pit"], per_t[t]["now"]
                P = matrix(per_t, t, pit, stat, d)
                N = matrix(per_t, t, nowr, stat, d)
                A = np.array([per_t[t]["rec"][s]["alive"] for s in pit])
                excluded[t] = {"PIT": int(np.isnan(P).sum()), "NOW": int(np.isnan(N).sum())}
                mp, ma, mn = np.nanmean(P, 0), np.nanmean(P[A], 0), np.nanmean(N, 0)
                pit_point.append(mp); alive_point.append(ma); now_point.append(mn)
                for b in range(BOOT):
                    ix = rng.integers(0, len(pit), len(pit))
                    Pb, Ab = P[ix], A[ix]
                    draws_alive[b] += (np.nanmean(Pb[Ab], 0) - np.nanmean(Pb, 0)) / len(TS)
                    jx = rng.integers(0, len(nowr), len(nowr))
                    draws_now[b] += (np.nanmean(N[jx], 0) - np.nanmean(Pb, 0)) / len(TS)
            pitm, alivem, nowm = (np.mean(x, 0) for x in (pit_point, alive_point, now_point))
            fam = {}
            for k, f in enumerate(FAMILIES):
                ia, inw = alivem[k] - pitm[k], nowm[k] - pitm[k]
                lo, hi = np.percentile(draws_alive[:, k], [2.5, 97.5])
                nlo, nhi = np.percentile(draws_now[:, k], [2.5, 97.5])
                fam[f] = {"PIT": pitm[k], "ALIVE": alivem[k], "NOW": nowm[k],
                          "ALIVE_minus_PIT": ia, "ci": [lo, hi],
                          "NOW_minus_PIT": inw, "ci_now": [nlo, nhi],
                          "per_t_ALIVE_minus_PIT": [float(a[k] - p[k]) for a, p in
                                                    zip(alive_point, pit_point)]}
                if stat == "S1":
                    fam[f]["H1"] = ("MATERIAL" if ia >= BAR and lo > 0 else
                                    "NOT MATERIAL" if hi < BAR else "NOT INFORMATIVE")
            rv = [FAMILIES.index(f) for f in REVERSION]
            tr = [FAMILIES.index(f) for f in TREND]
            diff = draws_alive[:, rv].mean(1) - draws_alive[:, tr].mean(1)
            point = (alivem - pitm)[rv].mean() - (alivem - pitm)[tr].mean()
            dlo, dhi = np.percentile(diff, [2.5, 97.5])
            h2 = "SUPPORTED" if dlo > 0 else "REVERSED" if dhi < 0 else "NOT SHOWN"
            out[f"{stat}|{d}"] = {"families": fam, "excluded_nan": excluded,
                                  "H2": {"reversion_minus_trend": point, "ci": [dlo, dhi],
                                         "reading": h2}}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--i0-only", action="store_true")
    a = ap.parse_args()
    series_by, m = load()
    inv = i0(series_by, set(m.members_on(TS[0])) & set(series_by))
    print("I0", inv, flush=True)
    if a.i0_only or inv["status"] != "OK":
        return 0 if inv["status"] == "OK" else 2
    per_t = measure(series_by, m)
    res = analyse(per_t)
    counts = {t: {"PIT": len(per_t[t]["pit"]), "NOW": len(per_t[t]["now"]),
                  "ALIVE": sum(per_t[t]["rec"][s]["alive"] for s in per_t[t]["pit"]),
                  "DEPARTED": sum(per_t[t]["rec"][s]["departed"] for s in per_t[t]["pit"])}
              for t in TS}
    out = {"prereg": "research/R-F199-pit-replay-proofs.md Part 3 step 3a (a9173084)",
           "families": FAMILIES, "ts": TS, "years": YEARS, "deltas": DELTAS,
           "decision_delta": DECISION_DELTA, "cost_side": COST_SIDE, "bar": BAR, "seed": SEED,
           "boot": BOOT, "I0": inv, "counts": counts, "results": res}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, default=float), a.out)
    d = f"S1|{DECISION_DELTA}"
    for f, r in res[d]["families"].items():
        print(f"{f:18s} PIT {r['PIT']:+.3f} ALIVE {r['ALIVE']:+.3f} NOW {r['NOW']:+.3f} "
              f"ALIVE-PIT {r['ALIVE_minus_PIT']:+.3f} [{r['ci'][0]:+.3f},{r['ci'][1]:+.3f}] "
              f"NOW-PIT {r['NOW_minus_PIT']:+.3f} H1 {r['H1']}")
    print("H2", res[d]["H2"])
    for dd in DELTAS:
        print("delta", dd, {f: r["H1"] for f, r in res[f"S1|{dd}"]["families"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
