"""F174-SWING-OVERLAY-SIZING / CL-695 -- the step-4 gate.

Pre-registration: research/R-F174-swing-overlay-sizing.md section 4 (commit fc14dec3), committed before this file.
Every figure below is that section's; nothing is chosen here.

Tests, on simulated worlds with the truth planted:
  (a) a core-plus-overlay arm makes no excess over an exposure-matched holding unless the timer has an edge;
  (b) the G2 reading (capture spread, circular-shift null) holds its type I error and has power at three years.

Usage:
    py -3.14 scripts/mc_f174_swing_overlay.py [--seed N ...] [--worlds N] [--out-dir DIR]
Records go through gate_report.write_record, one JSON per seed, under artifacts/f174_swing_overlay/.
No wall clock is read; every draw comes from the seeded generator.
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

R24 = {
    "red": ["NO-EDGE TIMER (Markov exposure independent of the regime, time in market 0.45): C2 needs the 50% "
            "overlay's excess after costs above 0 in at most 0.55 of worlds at T 750; C3 needs G2's type I at "
            "most 0.072 at T 60 and T 750."],
    "green": ["EDGE TIMER (regime accuracy 0.70): C4 needs G2's power at least 0.80 at T 750; C5 needs the 50% "
              "overlay's mean excess over the standalone's between 0.40 and 0.60.",
              "C1: the overlay's gross return equals w x hold + (1 - w) x standalone within 1e-12."],
    "same_path": "Every arm in a world reads the same regime path, instrument returns and timer exposure.",
    "seeds": {"fixed": [6951, 69512], "fresh": "202611301, run once after both fixed seeds pass"},
}

P_STAY = 0.975
MU = 0.002
SD = 0.02
TIM = 0.45
SPELL = 10.0
NOISE_P = 0.30
COST = 0.0010
WEIGHTS = (0.25, 0.5, 0.75)
WINDOWS = (60, 250, 750)
WORLDS = 400
SHIFTS = 199
MIN_SHIFT = 20
ALPHA = 0.05


def markov01(rng, n, p1, spell):
    """A two-state 0/1 chain with stationary P(1) = p1 and a mean spell of `spell` days in state 1
    (state 0's leaving rate follows from the stationary share)."""
    leave1 = 1.0 / spell
    leave0 = leave1 * p1 / (1.0 - p1)
    x = np.empty(n, dtype=np.int8)
    x[0] = 1 if rng.random() < p1 else 0
    u = rng.random(n)
    for t in range(1, n):
        if x[t - 1] == 1:
            x[t] = 0 if u[t] < leave1 else 1
        else:
            x[t] = 1 if u[t] < leave0 else 0
    return x


def world(rng, n):
    reg = markov01(rng, n, 0.5, 1.0 / (1.0 - P_STAY))        # bull = 1, mean spell 40
    r = rng.normal(np.where(reg == 1, MU, -MU), SD)
    e_none = markov01(rng, n, TIM, SPELL).astype(float)
    noise = markov01(rng, n, NOISE_P, SPELL)
    e_edge = (reg ^ noise).astype(float)
    return r, e_none, e_edge


def arm_returns(e, r, cost=COST):
    """Exposure e[d] earns r[d] (the return from d to d+1); a change of exposure pays cost x |change|,
    the first day paying its entry from 0."""
    prev = np.concatenate(([0.0], e[:-1]))
    return e * r - cost * np.abs(e - prev)


def spread(ret, r):
    up, dn = r > 0, r < 0
    su, sd = r[up].sum(), r[dn].sum()
    if su == 0 or sd == 0:
        return float("nan")
    return float(ret[up].sum() / su - ret[dn].sum() / sd)


def g2_p(e, r, rng):
    """One-sided p of the observed spread against SHIFTS circular shifts of the exposure, each at least
    MIN_SHIFT days, drawn with replacement from the admissible shifts."""
    n = len(r)
    obs = spread(arm_returns(e, r), r)
    ks = rng.integers(MIN_SHIFT, n - MIN_SHIFT + 1, size=SHIFTS)
    null = np.array([spread(arm_returns(np.roll(e, k), r), r) for k in ks])
    return (1 + int(np.sum(null >= obs))) / (1 + SHIFTS), obs


def excess(ret, e, r):
    return float(np.mean(ret - e.mean() * r))


def sharpe(ret):
    s = ret.std(ddof=1)
    return float(ret.mean() / s * math.sqrt(252)) if s > 0 else float("nan")


def run(seed, worlds=WORLDS):
    rng = np.random.default_rng(seed)
    nmax = max(WINDOWS)
    out = {t: {"none": {"rej": [], "exc": {}, "sh": {}, "beats": []},
               "edge": {"rej": [], "exc": {}, "sh": {}, "beats": []}} for t in WINDOWS}
    c1 = 0.0
    for _ in range(worlds):
        r_all, en_all, ee_all = world(rng, nmax)
        for t in WINDOWS:
            r = r_all[:t]
            for name, e in (("none", en_all[:t]), ("edge", ee_all[:t])):
                cell = out[t][name]
                p, _ = g2_p(e, r, rng)
                cell["rej"].append(p <= ALPHA)
                rs = arm_returns(e, r)
                arms = {"standalone": (e, rs), "hold": (np.ones(t), arm_returns(np.ones(t), r))}
                for w in WEIGHTS:
                    eo = w + (1 - w) * e
                    gross = eo * r
                    c1 = max(c1, float(np.max(np.abs(gross - (w * r + (1 - w) * (e * r))))))
                    arms[f"overlay_{w}"] = (eo, arm_returns(eo, r))
                for k, (ea, ra) in arms.items():
                    cell["exc"].setdefault(k, []).append(excess(ra, ea, r))
                    cell["sh"].setdefault(k, []).append(sharpe(ra))
                so = cell["sh"]["overlay_0.5"][-1]
                cell["beats"].append(so > max(cell["sh"]["standalone"][-1], cell["sh"]["hold"][-1]))
    summ = {"c1_max_abs": c1}
    for t in WINDOWS:
        for name in ("none", "edge"):
            cell = out[t][name]
            summ[f"T{t}_{name}"] = {
                "g2_reject_rate": float(np.mean(cell["rej"])),
                "overlay0.5_excess_pos_share": float(np.mean(np.array(cell["exc"]["overlay_0.5"]) > 0)),
                "mean_excess": {k: float(np.mean(v)) for k, v in cell["exc"].items()},
                "mean_sharpe": {k: float(np.nanmean(v)) for k, v in cell["sh"].items()},
                "overlay0.5_sharpe_beats_both_share": float(np.mean(cell["beats"])),
            }
    e750 = summ["T750_edge"]["mean_excess"]
    ratio = e750["overlay_0.5"] / e750["standalone"] if e750["standalone"] else float("nan")
    crit = {
        "C1": {"value": c1, "pass": c1 <= 1e-12},
        "C2": {"value": summ["T750_none"]["overlay0.5_excess_pos_share"],
               "pass": summ["T750_none"]["overlay0.5_excess_pos_share"] <= 0.55},
        "C3": {"value": [summ["T60_none"]["g2_reject_rate"], summ["T750_none"]["g2_reject_rate"]],
               "pass": summ["T60_none"]["g2_reject_rate"] <= 0.072 and summ["T750_none"]["g2_reject_rate"] <= 0.072},
        "C4": {"value": summ["T750_edge"]["g2_reject_rate"], "pass": summ["T750_edge"]["g2_reject_rate"] >= 0.80},
        "C5": {"value": ratio, "pass": 0.40 <= ratio <= 0.60},
    }
    return {"seed": seed, "worlds": worlds, "criteria": crit,
            "all_pass": all(c["pass"] for c in crit.values()), "summary": summ}


def self_test():
    """Planted checks of the gate's own arithmetic before any seed is read."""
    r = np.array([0.01, -0.02, 0.03, -0.01])
    assert abs(spread(np.ones(4) * r, r) - 0.0) < 1e-12          # hold: capture 1 and 1
    assert abs(spread(np.zeros(4) * r, r) - 0.0) < 1e-12         # flat: capture 0 and 0
    e = np.array([1.0, 0.0, 1.0, 0.0])                            # perfect timer
    assert abs(spread(e * r, r) - 1.0) < 1e-12
    rr = arm_returns(np.array([1.0, 1.0, 0.0]), np.array([0.0, 0.0, 0.0]), cost=0.001)
    assert np.allclose(rr, [-0.001, 0.0, -0.001])
    x = markov01(np.random.default_rng(1), 200_000, 0.45, 10.0)
    assert abs(x.mean() - 0.45) < 0.01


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
        rec = {"gate": "scripts/mc_f174_swing_overlay.py", "preregistration": "fc14dec3", "r24": R24, "run": res}
        path = write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n",
                            pathlib.Path(a.out_dir) / f"gate_seed{s}.json")
        print(f"seed {s}: {'PASS' if res['all_pass'] else 'FAIL'} -> {path}")
        for k, c in res["criteria"].items():
            print(f"  {k}: {'pass' if c['pass'] else 'MISS'} {c['value']}")
        ok = ok and res["all_pass"]
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
