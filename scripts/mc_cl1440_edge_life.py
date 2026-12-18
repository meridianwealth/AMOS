"""CL-1440 / F321 gate: does the shipped C-O9 edge-life estimator recover the
fraction of edge left after a short latency, with an interval that covers,
where the carried 1.0 and the forward/dev level ratio do not?

R24 = {
    "red": [
        "plant C: the carried 1.0 prior (today's index); J3 must fail",
        "plant P: the pooled forward/dev LEVEL ratio read as life; J2 must fail",
    ],
    "green": ["no plant: arm A (the shipped edge_life.fit + edge_life.life) holds J1, "
              "J2, J3 and J4 on every seed; measured share by G and L and mean abs "
              "errors are reported, not bars"],
    "same_path": "the shipped edge_life.normalise, fit and life over the same drawn "
                 "worlds for every arm (common random numbers)",
    "seeds": {"fixed": [1440, 20261218], "fresh": "--seed"},
}

Pre-registered in research/R-CL1440-1-edge-life-four-steps.md, section
"4. Step 4a" (commit 1ab30a23). Worlds, arms and criteria are that section's,
verbatim in code; nothing here is tuned.

Usage: py -3.14 scripts/mc_cl1440_edge_life.py --seed 1440 --prereg SHA [--out PATH]
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.prospecting import edge_life as EL  # noqa: E402

R24 = {
    "red": [
        "plant C: the carried 1.0 prior (today's index); J3 must fail",
        "plant P: the pooled forward/dev LEVEL ratio read as life; J2 must fail",
    ],
    "green": ["no plant: arm A (the shipped edge_life.fit + edge_life.life) holds J1, "
              "J2, J3 and J4 on every seed; measured share by G and L and mean abs "
              "errors are reported, not bars"],
    "same_path": "the shipped edge_life.normalise, fit and life over the same drawn "
                 "worlds for every arm (common random numbers)",
    "seeds": {"fixed": [1440, 20261218], "fresh": "--seed"},
}

GS = (8, 12, 30)
BETAS = (0.0, -0.002, -0.01, -0.03)
KS = (1.0, 0.74)
RHOS = (0.0, 0.3)
LS = (1, 2, 5)
REPS = 2
WORLDS = len(GS) * len(BETAS) * len(KS) * len(RHOS) * len(LS) * REPS   # 288


def _ar_t4(rng, n, rho):
    """Unit-variance AR(1) Student-t(4) series of length n."""
    e = rng.standard_t(4, size=n) / np.sqrt(2.0)       # t4 variance is 2
    x = np.empty(n)
    prev = 0.0
    for i in range(n):
        prev = rho * prev + np.sqrt(1 - rho * rho) * e[i]
        x[i] = prev
    return x


def draw_world(rng, g, beta, k, rho):
    """Per strategy: (dev in-market mean, dev in-market n, [(age, ret)])."""
    out = []
    for s in range(g):
        mu = rng.uniform(0.5, 2.0) * 1e-3
        cv = rng.uniform(17.0, 25.0)
        sd = cv * mu
        span = int(rng.integers(50, 121))
        ages = [a for a in range(span + 1) if rng.random() < 0.35]
        dev = mu + sd * _ar_t4(rng, 400, rho)
        e = _ar_t4(rng, len(ages), rho) if ages else np.array([])
        fresh = [(a, float(k * mu * (1 + beta * a) + sd * e[i]))
                 for i, a in enumerate(ages)]
        out.append((f"S{s}", float(np.mean(dev)), 400, fresh))
    return out


def arm_a(strats, L):
    pts, excl = EL.normalise(strats)
    f = EL.fit(pts, excluded=excl)
    return EL.life(f, L)


def arm_p(strats):
    num = [r for _, _, _, fr in strats for _, r in fr]
    den = [m for m, _, _, fr in strats for _ in fr]
    if not num or sum(den) <= 0:
        return None
    return float(min(1.0, max(0.0, sum(num) / sum(den))))


def run(seed):
    rng = np.random.default_rng(seed)
    rows = []
    cells = list(itertools.product(GS, BETAS, KS, RHOS, LS)) * REPS
    for (g, beta, k, rho, L) in cells:
        strats = draw_world(rng, g, beta, k, rho)
        truth = min(1.0, max(0.0, 1 + beta * L))
        a = arm_a(strats, L)
        rows.append({"G": g, "beta": beta, "k": k, "rho": rho, "L": L,
                     "truth": truth, "A": a.value, "A_lo": a.lo, "A_hi": a.hi,
                     "A_hw": a.half_width, "A_why": None if a.value is not None else a.basis[:80],
                     "C": 1.0, "P": arm_p(strats)})
    meas = [r for r in rows if r["A"] is not None]

    def crit(arm):
        if not meas:
            return {"J1": False, "J2": False, "J3": False, "n": 0}
        vals = [(r[arm], r["truth"]) for r in meas if r[arm] is not None]
        bias = float(np.mean([v - t for v, t in vals])) if vals else None
        cover = (float(np.mean([r["A_lo"] <= r["truth"] <= r["A_hi"] for r in meas]))
                 if arm == "A" else None)
        dec = [r for r in meas if r["truth"] <= 0.95 and r[arm] is not None]
        err = float(np.mean([abs(r[arm] - r["truth"]) for r in dec])) if dec else None
        err_c = float(np.mean([abs(1.0 - r["truth"]) for r in dec])) if dec else None
        return {"n": len(vals), "bias": bias, "coverage": cover,
                "J1": (cover is not None and cover >= 0.90) if arm == "A" else None,
                "J2": bias is not None and abs(bias) <= 0.03,
                "J3": err is not None and err_c is not None and err < err_c,
                "J3_err": err, "J3_err_C": err_c, "J3_n": len(dec)}

    arms = {k_: crit(k_) for k_ in ("A", "C", "P")}
    rep = {"measured_share_by_G": {g: float(np.mean([r["A"] is not None for r in rows if r["G"] == g]))
                                   for g in GS},
           "measured_share_by_L": {L: float(np.mean([r["A"] is not None for r in rows if r["L"] == L]))
                                   for L in LS},
           "mean_abs_A": float(np.mean([abs(r["A"] - r["truth"]) for r in meas])) if meas else None,
           "mean_abs_C": float(np.mean([abs(1.0 - r["truth"]) for r in meas])) if meas else None}
    return rows, arms, rep


def identity():
    """J4 on fixed probes (no randomness)."""
    def strat(name, beta, n_age=100, mu=1e-3):
        # deterministic: alternating noise around a known line
        fresh = [(a, mu * (1 + beta * a) + (2e-4 if a % 2 else -2e-4))
                 for a in range(n_age + 1)]
        return (name, mu, 400, fresh)
    ok = True
    ten = [strat(f"S{i}", -0.01) for i in range(10)]
    pts, ex = EL.normalise(ten)
    f = EL.fit(pts, excluded=ex)
    r = EL.life(f, 2)
    ok = ok and r.value is not None and abs(r.value - min(1.0, max(0.0, 1 + f.beta * 2))) < 1e-15
    nine = EL.fit(*EL.normalise(ten[:9]))
    ok = ok and EL.life(nine, 2).value is None
    ok = ok and EL.life(f, f.max_age + 1).value is None
    ok = ok and EL.life(f, None).value is None
    up = EL.fit(*EL.normalise([strat(f"U{i}", +0.01) for i in range(10)]))
    ok = ok and EL.life(up, 2).value == 1.0
    wide = EL.Fit(bars=100, strategies=10, excluded=0, beta=-0.01, se=1.0,
                  tcrit=2.0, max_age=100, reason=None)
    ok = ok and EL.life(wide, 1).value is None
    return ok


def feasibility():
    from adaptive_apex.governance import prereg_feasibility as PF
    return PF.require_inputs({"J1": PF.times_entry(WORLDS, 30),
                              "J2": PF.times_entry(WORLDS, 30),
                              "J3": PF.times_entry(WORLDS, 30),
                              "J4": PF.times_entry(6, 6)})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--prereg", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    feas = feasibility()
    rows, arms, rep = run(a.seed)
    j4 = identity()
    green = (arms["A"]["J1"] and arms["A"]["J2"] and arms["A"]["J3"] and j4
             and not arms["C"]["J3"] and not arms["P"]["J2"])
    rec = {"R24": R24, "seed": a.seed, "worlds": WORLDS, "prereg": a.prereg,
           "feasibility": feas, "arms": arms, "reported": rep, "J4_identity": j4,
           "verdict": "GREEN" if green else "RED", "rows": rows}
    text = json.dumps(rec, indent=2, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        print("record:", write_record(text + "\n", a.out))
    print(json.dumps({k: rec[k] for k in ("seed", "verdict", "arms", "reported",
                                          "J4_identity")}, indent=1, default=str))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
