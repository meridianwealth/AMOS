"""F174 / CL-695, second note -- the step-4 gate for the excess-over-exposure-matched reading.

Pre-registration: research/R-F174-2-excess-measure.md section 4 (commit 96aefe6a), committed before this file.
Every figure below is that section's; nothing is chosen here. The world, the Markov chain and the cost rule are
imported from the first note's gate (scripts/mc_f174_swing_overlay.py, 4afc9215), unchanged.

    py -3.14 scripts/mc_f174_excess_null.py [--seed N ...] [--worlds N] [--out-dir DIR]
Records go through gate_report.write_record. No wall clock; every draw comes from the seeded generator.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.research.screen_core import (HAC_BANDWIDTH_RULE,  # noqa: E402
                                                HAC_BANDWIDTH_RULE_LLSW, hac_t_mean)
import mc_f174_swing_overlay as g1  # noqa: E402

R24 = {
    "red": ["NO-EDGE TIMERS N1 (Markov 0.45, spell 10), N2 (fixed 20-day holds), N3 (fixed 4-day holds at 0.10): "
            "C1 needs E3's type I at most 0.072 on N1 at T 60/250/750; C2 the same on N2 and N3 at T 60 and 750; "
            "C4 needs E2's type I at most 0.072 on all three at T 60 and 750."],
    "green": ["EDGE TIMER (regime accuracy 0.70): C3 needs E3's power at least 0.80 at T 750."],
    "same_path": "Every option in a world reads the same regime path, instrument returns and timer exposure.",
    "seeds": {"fixed": [17421, 174212], "fresh": "202611302, run once after both fixed seeds pass"},
}

K = 999
WINDOWS = (60, 250, 750)
WORLDS = 400
ALPHA = 0.05
TIMERS = ("N1", "N2", "N3", "EDGE", "EDGE_WEAK")


def norm_sf(t):
    return 0.5 * math.erfc(t / math.sqrt(2))


def fixed_holds(rng, n, hold, gap_mean):
    e = np.zeros(n)
    t = int(rng.integers(0, hold + int(gap_mean)))        # a random phase at the start
    while t < n:
        t += int(rng.geometric(1.0 / gap_mean))
        e[t:t + hold] = 1.0
        t += hold
    return e


def timers(rng, n):
    reg = g1.markov01(rng, n, 0.5, 1.0 / (1.0 - g1.P_STAY))
    r = rng.normal(np.where(reg == 1, g1.MU, -g1.MU), g1.SD)
    out = {
        "N1": g1.markov01(rng, n, 0.45, 10.0).astype(float),
        "N2": fixed_holds(rng, n, 20, 24.0),
        "N3": fixed_holds(rng, n, 4, 36.0),
        "EDGE": (reg ^ g1.markov01(rng, n, 0.30, 10.0)).astype(float),
        "EDGE_WEAK": (reg ^ g1.markov01(rng, n, 0.40, 10.0)).astype(float),
    }
    return r, out


def mean_spell(e):
    d = np.diff(np.concatenate(([0.0], e, [0.0])))
    starts, ends = np.where(d == 1)[0], np.where(d == -1)[0]
    return float(np.mean(ends - starts)) if len(starts) else 0.0


def markov_batch(rng, k, n, p1, spell):
    """k independent Markov 0/1 chains of length n, vectorised over k."""
    leave1 = 1.0 / max(spell, 1.0)
    leave0 = min(1.0, leave1 * p1 / (1.0 - p1))
    x = np.empty((k, n))
    x[:, 0] = rng.random(k) < p1
    u = rng.random((k, n))
    for t in range(1, n):
        prev = x[:, t - 1]
        x[:, t] = np.where(prev == 1, u[:, t] >= leave1, u[:, t] < leave0)
    return x


def tests(e, r, rng):
    """(E1 p, E2 p, E3 p) for one window, or None where no day is held (untestable)."""
    p1 = float(e.mean())
    if p1 == 0.0 or p1 == 1.0:
        return None
    net = g1.arm_returns(e, r)
    x = net - p1 * r
    e1 = norm_sf(hac_t_mean(x, rule=HAC_BANDWIDTH_RULE).t)
    e2 = norm_sf(hac_t_mean(x, rule=HAC_BANDWIDTH_RULE_LLSW).t)
    nulls = markov_batch(rng, K, len(r), p1, mean_spell(e))
    null_stat = (nulls * r).mean(axis=1) - nulls.mean(axis=1) * r.mean()
    e3 = (1 + int(np.sum(null_stat >= x.mean()))) / (1 + K)
    return e1, e2, e3


def run(seed, worlds=WORLDS):
    rng = np.random.default_rng(seed)
    nmax = max(WINDOWS)
    rej = {(tm, t, o): [] for tm in TIMERS for t in WINDOWS for o in ("E1", "E2", "E3")}
    untestable = {(tm, t): 0 for tm in TIMERS for t in WINDOWS}
    for _ in range(worlds):
        r_all, tms = timers(rng, nmax)
        for t in WINDOWS:
            r = r_all[:t]
            for tm in TIMERS:
                res = tests(tms[tm][:t], r, rng)
                if res is None:
                    untestable[(tm, t)] += 1
                    res = (1.0, 1.0, 1.0)
                for o, p in zip(("E1", "E2", "E3"), res):
                    rej[(tm, t, o)].append(p <= ALPHA)
    rate = {f"{tm}|T{t}|{o}": float(np.mean(v)) for (tm, t, o), v in rej.items()}
    R = lambda tm, t, o: rate[f"{tm}|T{t}|{o}"]  # noqa: E731
    crit = {
        "C1": {"value": [R("N1", t, "E3") for t in WINDOWS],
               "pass": all(R("N1", t, "E3") <= 0.072 for t in WINDOWS)},
        "C2": {"value": {f"{tm}|T{t}": R(tm, t, "E3") for tm in ("N2", "N3") for t in (60, 750)},
               "pass": all(R(tm, t, "E3") <= 0.072 for tm in ("N2", "N3") for t in (60, 750))},
        "C3": {"value": R("EDGE", 750, "E3"), "pass": R("EDGE", 750, "E3") >= 0.80},
        "C4": {"value": {f"{tm}|T{t}": R(tm, t, "E2") for tm in ("N1", "N2", "N3") for t in (60, 750)},
               "pass": all(R(tm, t, "E2") <= 0.072 for tm in ("N1", "N2", "N3") for t in (60, 750)),
               "e2_power_T750": R("EDGE", 750, "E2")},
    }
    c = {k: v["pass"] for k, v in crit.items()}
    if c["C1"] and c["C2"] and c["C3"]:
        stands = "E3"
    elif c["C1"] and c["C3"] and not c["C2"] and c["C4"] and R("EDGE", 750, "E2") >= 0.80:
        stands = "E2"
    else:
        stands = "nothing"
    return {"seed": seed, "worlds": worlds, "criteria": crit, "stands": stands, "rates": rate,
            "untestable": {f"{tm}|T{t}": v for (tm, t), v in untestable.items()}}


def self_test():
    rng = np.random.default_rng(3)
    e = fixed_holds(rng, 200_000, 20, 24.0)
    assert abs(e.mean() - 20 / 44) < 0.02, e.mean()
    assert abs(mean_spell(e) - 20) < 0.5
    x = markov_batch(rng, 200, 5_000, 0.3, 8.0)
    assert abs(x.mean() - 0.3) < 0.02
    assert abs(mean_spell(np.array([0, 1, 1, 0, 1, 0], dtype=float)) - 1.5) < 1e-12


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, nargs="*")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--out-dir", default="artifacts/f174_swing_overlay")
    a = ap.parse_args(argv)
    self_test()
    from adaptive_apex.governance.gate_report import write_record
    ok = True
    for s in (a.seed or R24["seeds"]["fixed"]):
        res = run(s, a.worlds)
        rec = {"gate": "scripts/mc_f174_excess_null.py", "preregistration": "96aefe6a", "r24": R24, "run": res}
        path = write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n",
                            pathlib.Path(a.out_dir) / f"excess_gate_seed{s}.json")
        print(f"seed {s}: STANDS {res['stands']} -> {path}")
        for k, cv in res["criteria"].items():
            print(f"  {k}: {'pass' if cv['pass'] else 'MISS'} {cv['value']}")
        ok = ok and res["stands"] != "nothing"
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
