"""CL-481 FORWARD measurement — pre-registered in prereg_cl481_forward.md (same folder).

Read-only over the estate: reads artifacts/breadth_pit_cache, writes only --out.
"""
import argparse
import bisect
import datetime as dt
import json
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.research import hold_route as hr  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated  # noqa: E402
import rebuild_breadth_pit as rb  # noqa: E402

START = "2011-01-03"
TS = ("2014-01-02", "2016-01-04", "2018-01-02", "2020-01-02")
YEARS = 5
COST = 0.002
SEED = 20261102
BOOT = 5000
DELTAS = (0.0, -0.30, -1.0)
DECISION_DELTA = -0.30
FLOOR = 0.10


def plus_years(d, n):
    x = dt.date.fromisoformat(d)
    return x.replace(year=x.year + n).isoformat()


def rows_of(prices, sym):
    p = prices.get(sym) or {}
    return sorted((d, float(v)) for d, v in p.items() if v and float(v) > 0)


def price_at(rows, d):
    """Last price on or before d, and its date."""
    ds = [r[0] for r in rows]
    i = bisect.bisect_right(ds, d) - 1
    return (rows[i][1], rows[i][0]) if i >= 0 else (None, None)


def forward(rows, t, end, delta):
    p0, d0 = price_at(rows, t)
    if p0 is None:
        return None
    last_d, last_p = rows[-1]
    if last_d < end:      # departed inside the window
        return last_p * (1 + delta) / p0 - 1, True
    pe, _ = price_at(rows, end)
    return pe / p0 - 1, False


def screen_arm(syms, prices, t):
    recs = []
    for s in sorted(syms):
        rows = rows_of(prices, s)
        hist = [r for r in rows if START <= r[0] <= t]
        if len(hist) < 62 or rows[0][0] > t:
            continue
        dated = hr.hold_returns(hist, round_trip_cost=COST)
        if len(dated) < 60:
            continue
        n = boundary_for_dated(dated).index
        dev = [r for _, r in dated[:n]]
        held = [r for _, r in dated[n:]]
        ok, psr, _ = hr.nominate_hold(dev)
        d = np.asarray(dev)
        sd = d.std(ddof=1)
        recs.append({"sym": s, "nominate": bool(ok), "psr": psr,
                     "dev_sr": float(d.mean() / sd) if sd > 0 else 0.0,
                     "dev": dev, "held": held, "rows": rows})
    var = float(np.var([r["dev_sr"] for r in recs], ddof=1)) if len(recs) > 1 else 0.0
    for r in recs:
        r["pass"] = False
        if r["nominate"] and len(r["dev"]) >= 30 and len(r["held"]) >= 30:
            j = hr.judge_hold(r["dev"], r["held"], effective_trials=max(len(recs), 2),
                              trial_sr_variance=var, seed=SEED, round_trip_cost=COST)
            r["pass"] = bool(j["final_pass"])
    return recs


def strat_boot(groups, rng):
    """groups: list of arrays (one per T); resample within each, pooled mean."""
    groups = [g for g in groups if len(g)]
    if not groups:
        return float("nan"), [float("nan")] * 2
    pooled = np.concatenate(groups)
    bs = []
    for _ in range(BOOT):
        bs.append(np.concatenate([rng.choice(g, len(g)) for g in groups]).mean())
    return float(pooled.mean()), [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    prices = rb.load_prices()
    m = rb.membership()
    now = set(m._current)
    per_t = {}
    for t in TS:
        end = plus_years(t, YEARS)
        arms = {"PIT": screen_arm(set(m.members_on(t)), prices, t),
                "NOW": screen_arm(now, prices, t)}
        out = {"end": end}
        for arm, recs in arms.items():
            for r in recs:
                r["fwd"] = {}
                for dl in DELTAS:
                    f = forward(r["rows"], t, end, dl)
                    r["fwd"][dl] = f
            out[arm] = recs
        per_t[t] = out
    rng = np.random.default_rng(SEED)
    res = {"ts": TS, "years": YEARS, "cost": COST, "seed": SEED, "deltas": DELTAS,
           "decision_delta": DECISION_DELTA, "floor": FLOOR, "per_t": {}, "H1": {}, "H2": {}}
    for dl in DELTAS:
        pit_groups, now_groups = [], []
        for t, out in per_t.items():
            pit = [r for r in out["PIT"] if r["fwd"][dl] is not None]
            bench = float(np.mean([r["fwd"][dl][0] for r in pit]))
            pp = np.array([r["fwd"][dl][0] - bench for r in pit if r["pass"]])
            npass = np.array([r["fwd"][dl][0] - bench for r in out["NOW"]
                              if r["pass"] and r["fwd"][dl] is not None])
            pit_groups.append(pp)
            now_groups.append(npass)
            if dl == DECISION_DELTA:
                nowr = [r for r in out["NOW"] if r["fwd"][dl] is not None]
                res["per_t"][t] = {
                    "end": out["end"],
                    "pit_universe": len(pit), "pit_passes": int(sum(r["pass"] for r in pit)),
                    "pit_nominated": int(sum(r["nominate"] for r in pit)),
                    "now_universe": len(nowr), "now_passes": int(sum(r["pass"] for r in nowr)),
                    "pit_bench_R": bench,
                    "pit_pass_mean_excess": float(pp.mean()) if len(pp) else None,
                    "now_pass_mean_excess_vs_pit_bench": float(npass.mean()) if len(npass) else None,
                    "pit_universe_share_negative": float(np.mean([r["fwd"][dl][0] < 0 for r in pit])),
                    "pit_pass_share_negative": (float(np.mean([r["fwd"][dl][0] < 0 for r in pit if r["pass"]]))
                                                if len(pp) else None),
                    "pit_universe_share_departed": float(np.mean([r["fwd"][dl][1] for r in pit])),
                    "pit_pass_share_departed": (float(np.mean([r["fwd"][dl][1] for r in pit if r["pass"]]))
                                                if len(pp) else None),
                    "pit_pass_syms": sorted(r["sym"] for r in pit if r["pass"]),
                }
        h1m, h1ci = strat_boot(pit_groups, rng)
        h2now, h2ci_now = strat_boot(now_groups, rng)
        # H2: the NOW passes' excess minus the PIT passes' excess, both against the PIT benchmark, resampled jointly
        bs = []
        for _ in range(BOOT):
            a_ = np.concatenate([rng.choice(g, len(g)) for g in now_groups if len(g)])
            b_ = np.concatenate([rng.choice(g, len(g)) for g in pit_groups if len(g)])
            bs.append(a_.mean() - b_.mean())
        res["H1"][str(dl)] = {"mean_excess": h1m, "ci95": h1ci,
                              "n": int(sum(len(g) for g in pit_groups)),
                              "verdict": ("INFORMATIVE" if h1ci[0] > 0 and h1m >= FLOOR
                                          else "NOT INFORMATIVE")}
        res["H2"][str(dl)] = {"now_pass_excess": h2now, "now_ci95": h2ci_now,
                              "inflation": h2now - h1m,
                              "inflation_ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}
    res["decision"] = res["H1"][str(DECISION_DELTA)]["verdict"]
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
