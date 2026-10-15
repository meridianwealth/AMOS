"""R-F77-1 break-test: anchored vs chained, outcome metrics (see prereg.md)."""
import datetime as dt, json, random, statistics, sys, os
REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
sys.path.insert(0, REPO)
from adaptive_apex.health import breadth_schedule as bs

OUT = os.path.dirname(os.path.abspath(__file__))
ANCHOR = dt.date(2026, 10, 13)
YEARS = 30
MODELS = {
    "measured": dict(p_miss=1/40, outage_rate=0.0, outage_mean=1, p_fail=0.0),
    "stressed": dict(p_miss=0.10, outage_rate=2.0, outage_mean=10, p_fail=0.05),
}
SD = 0.0807
CHECK = 0.002
THR = max(1.645 * SD, 0.10)


_PCACHE = {}
def _period(day):
    v = _PCACHE.get(day)
    if v is None:
        v = _PCACHE[day] = bs.period_of(ANCHOR, day)
    return v

def due_anchored(dates, day, check=False):
    covered = {_period(d) for d in dates[-2:]} | {0}
    fast = _period(day) not in covered
    if check:
        st = bs.status([d.isoformat() for d in dates], day.isoformat())
        assert fast == (st.state == bs.DUE), (dates, day)
    return fast


def due_chained(dates, day):
    return day >= max(dates) + dt.timedelta(365)


def simulate(model, rng, rule, forced_outage=None):
    m = MODELS[model]
    recs = [ANCHOR]
    end = bs.add_years(ANCHOR, YEARS) + dt.timedelta(400)
    d = ANCHOR + dt.timedelta(1)
    out_left = 0
    while d < end:
        if forced_outage and forced_outage[0] <= d < forced_outage[1]:
            ran = False
        elif out_left > 0:
            out_left -= 1; ran = False
        elif m["outage_rate"] and rng.random() < m["outage_rate"] / 365:
            n = 1
            while rng.random() > 1 / m["outage_mean"]:
                n += 1
            out_left, ran = n - 1, False
        else:
            ran = rng.random() >= m["p_miss"]
        if ran:
            due = due_anchored(recs, d, check=(rng.random() < CHECK)) if rule == "anchored" else due_chained(recs, d)
            if due and rng.random() >= m["p_fail"]:
                recs.append(d)
        d += dt.timedelta(1)
    return recs


def metrics(recs):
    out = {}
    for k in (10, 30):
        if len(recs) > k:
            out[f"drift_{k}"] = (recs[k] - bs.add_years(ANCHOR, k)).days
        out[f"count_{k}"] = sum(1 for r in recs if r < bs.add_years(ANCHOR, k))  # anchor + k-1 more expected = k
    lim = bs.add_years(ANCHOR, YEARS)
    gaps = [(b - a).days for a, b in zip(recs, recs[1:]) if b < lim]
    out["gaps"] = gaps
    return out


def decision(gaps, rng):
    res = {}
    for r in (0.0, 0.05, 0.10, 0.13, 0.20, 0.30):
        f = sum(1 for g in gaps if (-r * g / 365.25 + rng.gauss(0, SD)) < -THR)
        res[r] = (f, len(gaps))
    return res


def delay(recs, rng, r=0.30, n=20):
    """decline at r/yr beginning on a random day in years 1..25; days to first FALL.
    The comparison over a gap reads only the part of the decline inside the gap."""
    lim = bs.add_years(ANCHOR, 26)
    out = []
    for _ in range(n):
        start = ANCHOR + dt.timedelta(rng.randrange(365, (lim - ANCHOR).days))
        for a, b in zip(recs, recs[1:]):
            if b <= start:
                continue
            inside = (b - max(a, start)).days
            if (-r * inside / 365.25 + rng.gauss(0, SD)) < -THR:
                out.append((b - start).days); break
    return out


def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * (len(xs) - 1)))]


def run(seeds=(11, 7, 20261014), worlds=200):
    report = {}
    for model in MODELS:
        for rule in ("anchored", "chained"):
            agg = {"drift_10": [], "drift_30": [], "count_10": [], "count_30": [], "gaps": [],
                   "dec": {}, "delay": []}
            for seed in seeds:
                for w in range(worlds):
                    rng = random.Random(seed * 100003 + w)
                    recs = simulate(model, rng, rule)
                    mt = metrics(recs)
                    for k in ("drift_10", "drift_30", "count_10", "count_30"):
                        if k in mt: agg[k].append(mt[k])
                    agg["gaps"] += mt["gaps"]
                    drng = random.Random(seed * 7 + w)
                    for r, (f, n) in decision(mt["gaps"], drng).items():
                        a = agg["dec"].setdefault(r, [0, 0]); a[0] += f; a[1] += n
                    agg["delay"] += delay(recs, random.Random(seed * 13 + w))
            g = agg["gaps"]
            report[f"{model}/{rule}"] = {
                "worlds": len(seeds) * worlds,
                "drift_10": {"median": statistics.median(agg["drift_10"]), "p99": q(agg["drift_10"], .99), "max": max(agg["drift_10"])},
                "drift_30": {"median": statistics.median(agg["drift_30"]), "p99": q(agg["drift_30"], .99), "max": max(agg["drift_30"])},
                "count_10": {"min": min(agg["count_10"]), "share_below_10": sum(c < 10 for c in agg["count_10"]) / len(agg["count_10"])},
                "count_30": {"min": min(agg["count_30"]), "share_below_30": sum(c < 30 for c in agg["count_30"]) / len(agg["count_30"])},
                "gap": {"n": len(g), "min": min(g), "p1": q(g, .01), "median": statistics.median(g), "p99": q(g, .99), "max": max(g),
                         "share_lt_335": round(sum(x < 335 for x in g) / len(g), 5),
                         "share_gt_395": round(sum(x > 395 for x in g) / len(g), 5)},
                "fall_rate_by_r": {str(r): round(f / n, 4) for r, (f, n) in agg["dec"].items()},
                "delay_r030": {"n": len(agg["delay"]), "median": statistics.median(agg["delay"]), "p90": q(agg["delay"], .9)},
            }
    # late-take world
    late = {}
    for L in (10, 30, 60, 120):
        for rule in ("anchored", "chained"):
            rows = []
            for seed in seeds:
                for w in range(worlds):
                    rng = random.Random(seed * 100003 + w + 7777)
                    a1 = bs.add_years(ANCHOR, 1)
                    recs = simulate("measured", rng, rule, forced_outage=(a1, a1 + dt.timedelta(L)))
                    mt = metrics(recs)
                    rows.append((mt.get("drift_10"), mt.get("drift_30"), (recs[2] - recs[1]).days, mt["count_30"]))
            late[f"L{L}/{rule}"] = {
                "drift_10_median": statistics.median(r[0] for r in rows),
                "drift_30_median": statistics.median(r[1] for r in rows),
                "gap_after_late_take_median": statistics.median(r[2] for r in rows),
                "count_30_min": min(r[3] for r in rows)}
    report["late_take"] = late
    report["threshold"] = THR
    return report


if __name__ == "__main__":
    rep = run()
    with open(os.path.join(OUT, "r1_results.json"), "w") as fh:
        json.dump(rep, fh, indent=1)
    print(json.dumps(rep, indent=1))
