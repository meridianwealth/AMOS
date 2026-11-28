"""R-F77-2 break test: nightly attempt (N) vs weekly heavy (W) vs 1/7 rotation (R).
Real breadth_schedule.status / judge; see prereg.md (written before this ran)."""
import datetime as dt, json, random, statistics, sys
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.health import breadth_schedule as bs

ANCHOR, YEARS, WORLDS = dt.date(2026, 10, 13), 30, 200
SEEDS = (11, 7, 20261015)
GRACES = (1, 3, 7, 14, 30)
WORLD = {
    "real": dict(p_miss=2 / 42, outage_rate=0.0, outage_mean=1, p_fail=0.0, hang=False),
    "stressed": dict(p_miss=0.10, outage_rate=2.0, outage_mean=10, p_fail=0.05, hang=False),
    "broken": dict(p_miss=2 / 42, outage_rate=0.0, outage_mean=1, p_fail=1.0, hang=False),
    "hang": dict(p_miss=2 / 42, outage_rate=0.0, outage_mean=1, p_fail=0.5, hang=True),
}


def attempts(policy, d, rng):
    if policy == "N":
        return True
    if policy == "W":
        return d.weekday() == 6
    return rng.random() < 1 / 7


def world(policy, wname, seed, grace):
    m, rng, prng = WORLD[wname], random.Random(seed), random.Random(seed ^ 0x5EED)
    sched, end = [ANCHOR.isoformat()], bs.add_years(ANCHOR, YEARS)
    out_left, reds, first_red, hang_s = 0, 0, {}, {}
    old, bs.GRACE_DAYS = bs.GRACE_DAYS, grace
    try:
        d = ANCHOR + dt.timedelta(1)
        while d < end:
            iso = d.isoformat()
            if out_left > 0:
                out_left, ran = out_left - 1, False
            elif m["outage_rate"] and rng.random() < m["outage_rate"] / 365:
                n = 1
                while rng.random() > 1 / m["outage_mean"]:
                    n += 1
                out_left, ran = n - 1, False
            else:
                ran = rng.random() >= m["p_miss"]
            go = attempts(policy, d, prng)          # drawn every night: same stream across worlds
            if ran:
                st = bs.status(sched, iso)
                took = None
                if st.state == bs.DUE and go:
                    ok = rng.random() >= m["p_fail"]
                    if ok:
                        sched.append(iso)
                    elif m["hang"]:
                        hang_s[st.period_opens] = hang_s.get(st.period_opens, 0) + bs.TAKE_TIMEOUT_S
                    took = (ok, "x")
                out, _ = bs.judge(st, live=True, newest_record={}, took=took, tracked=True)
                if st.state == bs.DUE and out == "RED":
                    reds += 1
                    first_red.setdefault(st.period_opens, st.days_open)
            d += dt.timedelta(1)
    finally:
        bs.GRACE_DAYS = old
    per = {}
    for s in sched[1:]:
        per.setdefault(bs.period_of(ANCHOR, dt.date.fromisoformat(s)), []).append(s)
    late = [(dt.date.fromisoformat(min(v)) - bs.add_years(ANCHOR, k)).days for k, v in per.items()]
    return dict(periods=YEARS - 1, missed=YEARS - 1 - len(per), late=late, reds=reds,
                first_red=list(first_red.values()), hang=list(hang_s.values()))


def summ(policy, wname, seed, grace):
    rs = [world(policy, wname, seed * 1000 + i, grace) for i in range(WORLDS)]
    late = sorted(x for r in rs for x in r["late"])
    fr = sorted(x for r in rs for x in r["first_red"])
    hang = [x for r in rs for x in r["hang"]]
    P = sum(r["periods"] for r in rs)
    q = lambda xs, p: xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None
    return dict(late_p50=q(late, .5), late_p99=q(late, .99), late_max=max(late) if late else None,
                missed=sum(r["missed"] for r in rs), red_per100=round(100 * sum(r["reds"] for r in rs) / P, 3),
                detect_p50=q(fr, .5), detect_max=max(fr) if fr else None,
                hang_mean_s=round(sum(hang) / P, 1), hang_max_s=max(hang) if hang else 0)


SWEEP = {}


def pick_grace(policy, seed):
    """The prereg rule. DEVIATION (recorded in DEVIATION.md, not foreseen by the
    prereg): when no grace qualifies, the policy is judged at the most lenient, 30."""
    pick = None
    for g in GRACES:
        a, b = summ(policy, "real", seed, g)["red_per100"], summ(policy, "stressed", seed, g)["red_per100"]
        SWEEP[f"{seed}/{policy}/{g}"] = {"real": a, "stressed": b}
        if pick is None and a == 0 and b <= 1:
            pick = g
    return pick


res = {}
for seed in SEEDS:
    for pol in ("N", "W", "R"):
        g = pick_grace(pol, seed)
        gj = g if g is not None else GRACES[-1]
        res[f"{seed}/{pol}"] = {"grace": g, "judged_at": gj, **{w: summ(pol, w, seed, gj) for w in WORLD}}
        print(seed, pol, "grace", g, json.dumps({w: res[f"{seed}/{pol}"][w] for w in WORLD}), flush=True)
json.dump({"results": res, "grace_sweep": SWEEP}, open(sys.argv[1], "w"), indent=1)
