"""F153 gate: the fine fill carried onto the judged level (CL-541) and the bound
derived from the live bar loop's own decisions (CL-629 (iii)).

    py -3.14 scripts/mc_f153_broker_bars.py [--seeds 153 541 629 20261111] [--out PATH]

R24 — PRE-REGISTERED 2026-11-11, before the first run (session A6). Each
world is seeded; every invariant must hold on every seed, fixed and fresh.

I1  CONSTANT GAP. A random-walk bar series with the minute feed sitting a
    constant g ~ U(0.5, 5) bps below it: under FINE_ANCHOR_POLICY "ratio" the
    judged round-trip returns equal the zero-gap world's to 1e-9 on every
    world. PLANT P1: under "level" the entry leg's error is within 0.05 bps of
    g on every world (the defect CL-541 measured).
I2  MOVING BASIS (the case Putnins 2013, grade A, raises against any splice:
    feeds whose noise differs). The gap random-walks inside the delay window
    with step sd 0.3 bps: the ratio policy's per-leg error never exceeds the
    gap's CHANGE over that leg's window plus 1e-9, i.e. it never carries the
    gap's LEVEL; the level policy's error does carry it (median |error| at
    least 4x the ratio policy's).
I3  DERIVED BOUND COVERAGE. Close-to-decision delays lognormal (median 2 to
    20 s, sigma 0.3 to 1.0), n ~ U(29, 400): the derived bound is at or above
    the true p90 on at least 90% of worlds (its nominal 95%), and below 29
    decisions it is None, never 0. PLANT P2: the plain sample p90 at n = 29..40
    covers fewer than 80% of worlds, so the upper bound is what earns I3.
    AMENDMENT 1 (gate, after trial 1 RED on I2 alone, every seed): the bound
    was written as |gap change| * 1.0001, but the exact error of a carried
    fill is |ln((1 - g1)/(1 - g0))|, larger than |g1 - g0| by 1/(1 - g); a gap
    drifting past ~1 bp broke the slack. The bound is now that exact log
    change. The mechanism did not change. Trial 1's record is kept beside the
    gate's record (the _trial1_RED file).
    AMENDMENT 2 (design, after trial 2 GREEN): the shipped instantaneous
    anchor turned `scripts/mc_cl476_fill_convention.py` RED (I8/I9) at commit
    86775ac6, a scenario this gate did not cover: closes carrying TRANSIENT
    observation noise over an exact fine price, where a one-instant ratio
    imports the close's noise into the fill. The level is now the median of
    close/fine over the last ANCHOR_WINDOW anchors. I2's per-leg bound held
    only for the one-instant design and is replaced by its median clause
    alone; I5 and plant P3 are added. Trials 1 and 2 are counted; trial 2's
    record is kept as _trial2.
I5  TRANSIENT CLOSE NOISE (the cl476 world). Bar closes = latent price times
    exp(e), e iid N(0, 3 bps); fine = latent: the shipped fill's median
    absolute error against the latent executable price is at most half the
    noise sd. PLANT P3: ANCHOR_WINDOW = 1 (the one-instant anchor) has a
    median error at least twice the shipped one.
I4  NO VENUE BLEED. A store holding only kraken rows derives nothing for ibkr.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import random
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.research import fill_convention as fc  # noqa: E402
from adaptive_apex.runtime import bar_scheduler as bs  # noqa: E402

UTC = dt.timezone.utc
WORLDS = 200


def _world(rng, gap_path):
    """8 bars of 15m; minute feed = bar-feed path * (1 - gap(t)/1e4)."""
    t0 = dt.datetime(2026, 10, 27, 10, 0, tzinfo=UTC)
    n = 8
    px = [1.1]
    for _ in range(n * 15):
        px.append(px[-1] * math.exp(rng.gauss(0, 2e-4)))
    closes = [px[15 * i] for i in range(n)]
    stamps = [f"b{i}" for i in range(n)]
    cu = {s: t0 + dt.timedelta(minutes=15 * i) for i, s in enumerate(stamps)}
    fine = [(t0 + dt.timedelta(minutes=m), px[m] * (1 - gap_path[m] / 1e4))
            for m in range(len(px))]
    return list(zip(stamps, closes)), cu, fine


def _legs(series, cu, fine, lat=300.0):
    plan = fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval="15m",
                         close_utc=cu, fine=fine, latency_s=lat, latency_basis="gate")
    c = [x for _, x in series]
    out = []
    for j in range(1, len(c) - 1, 2):     # long decided on j-1, flat on j
        out.append(fc.earned(0, 1, plan.inner[j], c[j - 1], c[j]))
        out.append(fc.earned(1, 0, plan.inner[j + 1], c[j], c[j + 1]))
    return out


def _with(policy, f):
    old = fc.FINE_ANCHOR_POLICY
    fc.FINE_ANCHOR_POLICY = policy
    try:
        return f()
    finally:
        fc.FINE_ANCHOR_POLICY = old


def run(seed):
    rng = random.Random(seed)
    res = {"seed": seed}
    # I1 / P1
    i1 = p1 = True
    for _ in range(WORLDS):
        g = rng.uniform(0.5, 5.0)
        r2 = random.Random(rng.random())
        s, cu, fine = _world(r2, [g] * 200)
        s0, cu0, fine0 = s, cu, [(t, v / (1 - g / 1e4)) for t, v in fine]
        truth = _legs(s0, cu0, fine0)
        anch = _with("ratio", lambda: _legs(s, cu, fine))
        lvl = _with("level", lambda: _legs(s, cu, fine))
        i1 &= all(abs(a - b) < 1e-9 for a, b in zip(anch, truth))
        p1 &= abs((lvl[0] - truth[0]) * 1e4 - g) < 0.05
    res["I1"], res["P1_red"] = i1, p1
    # I2
    i2 = True
    errs_r, errs_l = [], []
    for _ in range(WORLDS):
        gap = [rng.uniform(0.5, 5.0)]
        for _m in range(200):
            gap.append(gap[-1] + rng.gauss(0, 0.3))
        r2 = random.Random(rng.random())
        s, cu, fine = _world(r2, gap)
        clean = [(t, v / (1 - gap[k] / 1e4)) for k, (t, v) in enumerate(fine)]
        truth = _legs(s, cu, clean)
        anch = _with("ratio", lambda: _legs(s, cu, fine))
        lvl = _with("level", lambda: _legs(s, cu, fine))
        # entry legs only: the leg priced inside the window [close j-1, +5m]
        for k, (a, t, l) in enumerate(zip(anch[0::2], truth[0::2], lvl[0::2])):
            j = 2 * k + 1
            m0 = 15 * (j - 1)
            errs_r.append(abs(a - t))
            errs_l.append(abs(l - t))
    med = lambda xs: sorted(xs)[len(xs) // 2]
    res["I2"] = i2 and med(errs_l) >= 4 * med(errs_r)
    res["I2_median_bps"] = {"ratio": med(errs_r) * 1e4, "level": med(errs_l) * 1e4}
    # I5 / P3: transient close noise over an exact fine price
    def noisy_fill_errs(window):
        old = fc.ANCHOR_WINDOW
        fc.ANCHOR_WINDOW = window
        errs = []
        try:
            r3 = random.Random(seed * 7 + 5)
            for _ in range(WORLDS // 4):
                t0 = dt.datetime(2026, 10, 27, 0, 0, tzinfo=UTC)
                n = 40
                px = [1.1]
                for _m in range(n * 15):
                    px.append(px[-1] * math.exp(r3.gauss(0, 2e-4)))
                stamps = [f"b{i}" for i in range(n)]
                cu = {st: t0 + dt.timedelta(minutes=15 * i) for i, st in enumerate(stamps)}
                closes = [px[15 * i] * math.exp(r3.gauss(0, 3e-4)) for i in range(n)]
                fine = [(t0 + dt.timedelta(minutes=m), px[m]) for m in range(len(px))]
                plan = fc.plan_fills(list(zip(stamps, closes)), venue_class=fc.CONTINUOUS,
                                     interval="15m", close_utc=cu, fine=fine,
                                     latency_s=300.0, latency_basis="gate")
                for j in range(fc.ANCHOR_WINDOW + 1, n):
                    if plan.executable[j]:
                        errs.append(abs(math.log(plan.inner[j] / px[15 * (j - 1) + 5])))
        finally:
            fc.ANCHOR_WINDOW = old
        return sorted(errs)[len(errs) // 2]
    e_ship = noisy_fill_errs(fc.ANCHOR_WINDOW)
    e_one = noisy_fill_errs(1)
    res["I5_median_bps"] = {"shipped": e_ship * 1e4, "one_instant": e_one * 1e4}
    res["I5"] = e_ship * 1e4 <= 1.5
    res["P3_red"] = e_one >= 2 * e_ship
    # I3 / P2
    cover = cover_plain = small_ok = 0
    nw = 0
    for _ in range(WORLDS):
        mu = math.log(rng.uniform(2, 20))
        sg = rng.uniform(0.3, 1.0)
        true_p90 = math.exp(mu + 1.2815515655 * sg)
        n = rng.randint(29, 400)
        xs = [math.exp(rng.gauss(mu, sg)) for _ in range(n)]
        up = bs.quantile_upper_bound(xs, 0.9)
        cover += up is not None and up >= true_p90
        n2 = rng.randint(29, 40)
        ys = sorted(math.exp(rng.gauss(mu, sg)) for _ in range(n2))
        cover_plain += ys[int(0.9 * (n2 - 1))] >= true_p90
        few = [math.exp(rng.gauss(mu, sg)) for _ in range(rng.randint(1, 28))]
        small_ok += bs.quantile_upper_bound(few, 0.9) is None
        nw += 1
    res["I3_coverage"] = cover / nw
    res["P2_plain_coverage"] = cover_plain / nw
    res["I3"] = cover / nw >= 0.90 and small_ok == nw
    res["P2_red"] = cover_plain / nw < 0.80
    # I4
    with tempfile.TemporaryDirectory() as d:
        p = Path(d).joinpath(*bs.TICK_STORE)
        p.parent.mkdir(parents=True)
        c0 = dt.datetime(2026, 11, 11, tzinfo=UTC)
        p.write_text("\n".join(json.dumps({
            "module": "decision", "strategy_id": "S", "venue": "kraken",
            "scheduled": (c0 + dt.timedelta(minutes=i)).isoformat(),
            "started": (c0 + dt.timedelta(minutes=i)).isoformat(),
            "ended": (c0 + dt.timedelta(minutes=i)).isoformat(),
            "bar_close": (c0 + dt.timedelta(minutes=i)).isoformat(),
            "decided": (c0 + dt.timedelta(minutes=i, seconds=3)).isoformat()})
            for i in range(80)) + "\n", encoding="utf-8")
        res["I4"] = (bs.scheduler_bound("kraken", d).seconds is not None
                     and bs.scheduler_bound("ibkr", d).seconds is None)
    res["GREEN"] = all(res[k] for k in ("I1", "I2", "I3", "I4", "I5", "P1_red", "P2_red", "P3_red"))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="*", default=[153, 541, 629, 20261111])
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rows = [run(s) for s in a.seeds]
    ok = all(r["GREEN"] for r in rows)
    text = json.dumps({"gate": "mc_f153_broker_bars", "verdict": "GREEN" if ok else "RED",
                       "seeds": rows}, indent=1)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    print(text)
    print("GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
