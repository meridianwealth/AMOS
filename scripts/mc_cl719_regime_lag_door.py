r"""MC gate for CL-719 (the CL-03 re-open, CL-715 folded in): which regime-lag door, if any, can fail on harm?

    py -3.14 scripts/mc_cl719_regime_lag_door.py [--worlds 200] [--seed N]

PRE-REGISTERED (fixed before the first run; research/R-CL719-regime-lag-door.md, step 4).

WORLDS. Each world is a 1,500-bar series:
  * 40% are regime-free (iid Gaussian returns);
  * 60% follow a two-state volatility regime with persistence p in {0.98, 0.99, 0.995, 0.998} and volatility
    ratio r in {1.5, 2, 3}.
  Half of the worlds' strategies CONSUME the regime label (exposed). The other half consume none.
  ORACLE, which no candidate sees: the TRUE stale share, `measure_lag(filtered, true path)`, with a true
  high-volatility bar taking the smoothed direction.
  HARMED = exposed AND true stale share >= 0.25. The 0.25 is R-I50's a-priori harm level (research/
  R-I50-door-rulings.md section 4), the same figure addendum 623 ruled as the bound.
  An unexposed or regime-free strategy is never harmed.

CANDIDATES, each a REJECT rule on what the door could see. All are measured on the series a cell would hand
over; the dev window is the whole synthetic series here.
  O0     status quo: the median door fails (`door_passes` at hold 10) OR the proxy stale share > 0.25.
         Only the median gates today; the shadow is ORed in so O0 is given its best reading.
  O1     proxy stale share (vs `smoothed_labels`) > the max of K=19 shuffled-return surrogates' proxy stale
         share (about the p95 of a regime-free null of the same series).
  O2c    stale share vs CENTRED labels (`measure_cl719_stale_share.centred_labels`) > the max of the same 19
         surrogates' centred stale share.
  O2cal  proxy stale share x c > 0.25, with c = median(true / proxy), measured on a SEPARATE calibration set
         (seed 9999, 100 regime worlds) before the gate run, so no world is reused.
  Each also runs SCOPED (O3): it never rejects a strategy that consumes no label.

CLAUSES:
  M1  O0 hits 0 of the harmed worlds. This is the defect reproduced; O0 is the RED plant.
  M2  an option is ADMISSIBLE when it reaches R-I50's bar: hit >= 0.80 on harmed AND false-fail <= 0.20
      on the not-harmed. Reported for every option, scoped and unscoped.
  M3  the scoping is material: each unscoped option false-fails > 0.05 of UNEXPOSED strategies, and each
      scoped one 0. The PLANT is the scoping removed.
  M4  fixed seeds 7191 and 7192, and a fresh seed, agree on which options are admissible.

No winner is declared beyond M2. A world is determined by (seed, index); no clock and no live store is read.
Exit 0 when M1 and M3 hold and M2 is reported; 1 when a clause fails (named); 2 on misuse.
"""
from __future__ import annotations

import argparse
import math
import random
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.research.regime_lag import measure_lag, RegimeLagMisuse   # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels, smoothed_labels  # noqa: E402
from scripts.measure_cl719_stale_share import centred_labels                 # noqa: E402

R24 = {
    "red": ["O0 status quo (M1: hits 0 harmed)", "scoping removed (M3)"],
    "green": ["O1, O2c, O2cal scoped, as shipped in this script"],
    "same_path": "regime_estimator.filtered_labels / smoothed_labels, regime_lag.measure_lag",
    "seeds": {"fixed": [7191, 7192], "fresh": "--seed", "calibration": 9999},
}
BARS, K, HOLD = 1500, 19, 10


def _world(rng, regimes, p, r):
    px, w, states, s = 100.0, [], [], 0
    for i in range(BARS):
        if regimes and rng.random() > p:
            s = 1 - s
        px *= math.exp(rng.gauss(0.0, 0.01 * (r if (regimes and s) else 1.0)))
        w.append({"ts": f"t{i:06d}", "close": px})
        states.append(s if regimes else 0)
    return w, states


def _share(f, truth):
    try:
        m = measure_lag(f, truth)
    except RegimeLagMisuse:
        return 0.0, None
    return ((m.stale_bars / m.regime_bars) if m.regime_bars else 0.0), m


def _true_labels(w, states, sm):
    out = {}
    for row, st in zip(w, states):
        ts = row["ts"]
        if ts in sm:
            lab = sm[ts][0]
            out[ts] = ("LOW_VOLATILITY_RANGE", "SMOOTHED") if st == 0 else (
                (lab if lab != "LOW_VOLATILITY_RANGE" else "VOLATILE_ADVANCE"), "SMOOTHED")
    return out


def _shuffled(w, rng):
    rets = [math.log(w[i]["close"] / w[i - 1]["close"]) for i in range(1, len(w))]
    rng.shuffle(rets)
    px, out = w[0]["close"], [dict(w[0])]
    for i, x in enumerate(rets, start=1):
        px *= math.exp(x)
        out.append({"ts": w[i]["ts"], "close": px})
    return out


def measure(w, states, rng):
    f, sm = filtered_labels(w), smoothed_labels(w)
    proxy, mp = _share(f, sm)
    true = _share(f, _true_labels(w, states, sm))[0] if any(states) else 0.0
    centred = _share(f, centred_labels(w))[0]
    null_p, null_c = [], []
    for _ in range(K):
        s = _shuffled(w, rng)
        fs, sms = filtered_labels(s), smoothed_labels(s)
        null_p.append(_share(fs, sms)[0])
        null_c.append(_share(fs, centred_labels(s))[0])
    median_fails = (mp is None) or (not mp.door_passes(median_holding_period_bars=HOLD))
    return {"proxy": proxy, "true": true, "centred": centred, "null_p": max(null_p),
            "null_c": max(null_c), "median_fails": median_fails}


def calibrate(n=100, seed=9999):
    rng, ratios = random.Random(seed), []
    for i in range(n):
        p = rng.choice([0.98, 0.99, 0.995, 0.998]); r = rng.choice([1.5, 2.0, 3.0])
        w, st = _world(rng, True, p, r)
        f, sm = filtered_labels(w), smoothed_labels(w)
        pr, tr = _share(f, sm)[0], _share(f, _true_labels(w, st, sm))[0]
        if pr > 0:
            ratios.append(tr / pr)
    return statistics.median(ratios)


def run(worlds, seed, c):
    rng = random.Random(seed)
    rows = []
    for i in range(worlds):
        regimes = rng.random() < 0.6
        p = rng.choice([0.98, 0.99, 0.995, 0.998]); r = rng.choice([1.5, 2.0, 3.0])
        exposed = rng.random() < 0.5
        w, st = _world(rng, regimes, p, r)
        m = measure(w, st, rng)
        m.update(exposed=exposed, regimes=regimes,
                 harmed=exposed and m["true"] >= 0.25)
        rows.append(m)
    rules = {
        "O0": lambda m: m["median_fails"] or m["proxy"] > 0.25,
        "O1": lambda m: m["proxy"] > m["null_p"],
        "O2c": lambda m: m["centred"] > m["null_c"],
        "O2cal": lambda m: m["proxy"] * c > 0.25,
    }
    out = {}
    for name, rule in rules.items():
        for scoped in (False, True):
            rej = [rule(m) and (m["exposed"] or not scoped) for m in rows]
            h = [x for x, m in zip(rej, rows) if m["harmed"]]
            nh = [x for x, m in zip(rej, rows) if not m["harmed"]]
            ux = [x for x, m in zip(rej, rows) if not m["exposed"]]
            out[(name, scoped)] = dict(
                hit=(sum(h) / len(h)) if h else float("nan"), n_h=len(h),
                ff=sum(nh) / len(nh), n_nh=len(nh),
                ff_unexposed=sum(ux) / len(ux) if ux else float("nan"))
    return out, rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--seed", type=int)
    a = ap.parse_args(argv)
    c = calibrate()
    print(f"calibration (seed 9999, 100 regime worlds): c = median(true/proxy) = {c:.3f}")
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    fails, admissible_by_seed = [], {}
    for seed in seeds:
        out, rows = run(a.worlds, seed, c)
        nh = sum(m["harmed"] for m in rows)
        print(f"SEED {seed}: {len(rows)} worlds, {nh} harmed, "
              f"{sum(m['regimes'] for m in rows)} with regimes, {sum(m['exposed'] for m in rows)} exposed")
        adm = []
        for (name, scoped), v in out.items():
            ok = v["hit"] >= 0.80 and v["ff"] <= 0.20
            if ok:
                adm.append(f"{name}{'+O3' if scoped else ''}")
            se = math.sqrt(v["hit"] * (1 - v["hit"]) / v["n_h"]) if v["n_h"] else float("nan")
            print(f"  {name:6s}{' +O3' if scoped else '    '} hit {v['hit']:.3f} (se {se:.3f}, n {v['n_h']})  "
                  f"false-fail {v['ff']:.3f} (n {v['n_nh']})  on unexposed {v['ff_unexposed']:.3f}"
                  f"{'  ADMISSIBLE' if ok else ''}")
        admissible_by_seed[seed] = sorted(adm)
        if out[("O0", False)]["hit"] != 0.0:
            fails.append(f"M1 seed {seed}: O0 hit {out[('O0', False)]['hit']:.3f}")
        for name in ("O1", "O2c", "O2cal"):
            if not out[(name, False)]["ff_unexposed"] > 0.05:
                fails.append(f"M3 seed {seed}: unscoped {name} false-fails only "
                             f"{out[(name, False)]['ff_unexposed']:.3f} of unexposed")
            if out[(name, True)]["ff_unexposed"] != 0.0:
                fails.append(f"M3 seed {seed}: scoped {name} rejects an unexposed strategy")
    print("ADMISSIBLE by seed:", admissible_by_seed)
    if len({tuple(v) for v in admissible_by_seed.values()}) > 1:
        print("M4: the seeds DISAGREE on admissibility (reported, a finding)")
    print("PASS" if not fails else "FAIL: " + "; ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":                                       # pragma: no cover
    sys.exit(main())
