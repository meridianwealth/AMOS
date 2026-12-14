"""The gate for R-CL1199-1: what the evidence sizer's ruled 30 counts, and the error behind its t^2.

    py -3.14 scripts/mc_r_cl1199_floor_unit.py                # fixed seeds
    py -3.14 scripts/mc_r_cl1199_floor_unit.py --seed N       # plus a fresh seed
    py -3.14 scripts/mc_r_cl1199_floor_unit.py --worlds 400   # a smaller run (not the gate's)

Pre-registered in research/R-CL1199-sizer-floor-unit-four-steps.md section 4 (commit 007d6676),
before this file existed. Arm K is the SHIPPED `evidence_sizing`; arm S-prime is the recommendation,
written here as a candidate because the row is a kept kind and is not built. Arms T and H are reported.
Pure: no store is read, nothing is written.
"""
from __future__ import annotations

import argparse
import math
import pathlib
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from adaptive_apex.testing import evidence_sizing as ES  # noqa: E402
from adaptive_apex.research.screen_core import hac_t_mean  # noqa: E402

R24 = {
    "red": ["K (the shipped evidence_sizing) misses the true edge below its lower bound in at least "
            "7.5% of W1 worlds at tau/s = 0.3 (M1)"],
    "green": ["S-prime misses at most 4.0% in every W1, W2 and W3 cell (M2), is unsized on the R15 "
              "shapes 2x16, 3x10, 29x1 and equals K on 30x1 (M3), and equals K on every hold (M4)"],
    "same_path": "both arms read the same drawn series; K is the shipped evidence_sizing, S-prime calls "
                 "it unchanged for holds and adds only the runs floor and the cluster-robust error",
    "seeds": {"fixed": [1199, 20261214], "fresh": "--seed N, not a fixed seed"},
}

S = 0.02
MUS = (0.0, 0.002)
WORLDS = 2000
FLOOR = ES.MIN_FORWARD_OBS
NOMINAL_MISS, M1_RED, M2_MAX = 0.025, 0.075, 0.040


# ------------------------------------------------------------------ the candidate (S-prime)

def runs_of(rets):
    """Cluster id per NON-ZERO return: a run of consecutive non-zero returns is one trade."""
    ids, g, prev = [], -1, False
    for x in rets:
        nz = x != 0.0
        if nz:
            if not prev:
                g += 1
            ids.append(g)
        prev = nz
    return ids


def s_prime(rets, unit):
    """The recommendation: holds are the shipped record; timing paths count runs and cluster."""
    if unit == "bars":
        return ES.evidence_sizing(rets)
    inf = [x for x in rets if x != 0.0]
    ids = runs_of(rets)
    G = (ids[-1] + 1) if ids else 0
    if G < FLOOR:
        return {"status": ES.UNSIZED_BELOW_FLOOR, "sized_fraction": 0.0, "lower": None, "G": G}
    n = len(inf)
    x = np.asarray(inf)
    m = float(x.mean())
    var = float(x.var(ddof=1))
    e = x - m
    sums = np.zeros(G)
    np.add.at(sums, np.asarray(ids), e)
    v_cr = G / (G - 1) * float((sums ** 2).sum()) / n ** 2
    lower = m - float(stats.t.ppf(0.975, G - 1)) * math.sqrt(v_cr)
    if var <= 0 or v_cr <= 0:
        return {"status": ES.NO_EVIDENCE, "sized_fraction": 0.0, "lower": lower, "G": G}
    if m <= 0:
        return {"status": ES.NON_POSITIVE, "sized_fraction": 0.0, "lower": lower, "G": G}
    t2 = m * m / v_cr
    full = min(m / var, ES.FULL_KELLY_CAP)
    sized = min(1.0, ES.KELLY_FRACTION * ES.shrink_factor(t2) * full)
    return {"status": ES.SIZED, "sized_fraction": sized, "lower": lower, "G": G}


def k_arm(rets):
    r = ES.evidence_sizing(rets)
    refused = r.status == ES.UNSIZED_BELOW_FLOOR or r.n_informative < 2
    return {"status": r.status, "sized_fraction": r.sized_fraction,
            "lower": None if refused else r.edge_lower_95}


def t_arm(rets):
    r = ES.evidence_sizing(rets)
    G = len(set(runs_of(rets)))
    return {"lower": None if G < FLOOR or r.n_informative < 2 else r.edge_lower_95}


def h_arm(rets):
    inf = [x for x in rets if x != 0.0]
    if len(inf) < FLOOR:
        return {"lower": None}
    h = hac_t_mean(inf)
    m = float(np.mean(inf))
    se = abs(m / h.t) if h.t != 0 else float("inf")
    return {"lower": m - ES.Z_95 * se}


# ------------------------------------------------------------------ the worlds

def timing(rng, mu, tau):
    G = int(rng.integers(30, 61))
    out = [0.0] * int(rng.geometric(1 / 5))
    for _ in range(G):
        L = int(min(60, max(1, rng.geometric(1 / 13))))
        u = rng.normal(0.0, tau) if tau > 0 else 0.0
        out += [float(mu + u + rng.normal(0.0, S)) or 1e-12 for _ in range(L)]
        out += [0.0] * max(1, int(rng.geometric(1 / 5)))
    return out


def hold(rng, mu, n):
    a, b = 0.08, 0.90
    omega = S * S * (1 - a - b)
    h, e, out = S * S, 0.0, []
    for _ in range(n):
        h = omega + a * e * e + b * h
        e = rng.normal(0.0, math.sqrt(h))
        out.append(float(mu + e) or 1e-12)
    return out


def r15(n_trades, bars):
    out = []
    for _ in range(n_trades):
        out += [0.0] * 5
        out += [0.03 if i % 2 == 0 else -0.02 for i in range(bars)]
    return out


def cells():
    for tr in (0.1, 0.3):
        for mu in MUS:
            yield (f"W1 tau/s={tr} mu={mu}", "trades", lambda r, mu=mu, tr=tr: timing(r, mu, tr * S), mu)
    for mu in MUS:
        yield (f"W2 tau=0 mu={mu}", "trades", lambda r, mu=mu: timing(r, mu, 0.0), mu)
    for n in (60, 250):
        for mu in MUS:
            yield (f"W3 hold n={n} mu={mu}", "bars", lambda r, mu=mu, n=n: hold(r, mu, n), mu)


def run(seed, worlds):
    rng = np.random.default_rng(seed)
    out = {}
    for name, unit, draw, mu in cells():
        tally = {a: [0, 0] for a in ("K", "S'", "T", "H")}
        fr = {"K": [], "S'": []}
        equal = True
        for _ in range(worlds):
            rets = draw(rng)
            k, sp = k_arm(rets), s_prime(rets, unit)
            sp_rec = sp if isinstance(sp, dict) else k_arm(rets)   # a hold's S-prime IS the shipped record
            arms = {"K": k, "S'": sp_rec, "T": t_arm(rets), "H": h_arm(rets)}
            for a, rec in arms.items():
                if rec["lower"] is not None:
                    tally[a][1] += 1
                    tally[a][0] += int(mu < rec["lower"])
            if mu == 0.0:
                fr["K"].append(k["sized_fraction"])
                fr["S'"].append(sp["sized_fraction"] if isinstance(sp, dict) else sp.sized_fraction)
            if unit == "bars":
                equal = equal and (not isinstance(sp, dict)) and sp == ES.evidence_sizing(rets)
        out[name] = {"unit": unit,
                     "miss": {a: (t[0] / t[1] if t[1] else None, t[1]) for a, t in tally.items()},
                     "no_edge_sized": {a: (float(np.mean(v)) if v else None) for a, v in fr.items()},
                     "holds_equal": equal if unit == "bars" else None}
    return out


def shapes():
    res = {}
    for n, b in ((2, 16), (3, 10), (29, 1), (30, 1)):
        rets = r15(n, b)
        k, sp = ES.evidence_sizing(rets), s_prime(rets, "trades")
        res[f"{n}x{b}"] = {"K": (k.status, round(k.sized_fraction, 6)),
                           "S'": (sp["status"], round(sp["sized_fraction"], 6))}
    return res


def judge(results, sh):
    w1 = [v for k, v in results.items() if k.startswith("W1 tau/s=0.3")]
    m1 = all(v["miss"]["K"][0] is not None and v["miss"]["K"][0] >= M1_RED for v in w1)
    m2 = all(v["miss"]["S'"][0] is not None and v["miss"]["S'"][0] <= M2_MAX for v in results.values())
    m3 = (all(sh[s]["S'"][0] == ES.UNSIZED_BELOW_FLOOR for s in ("2x16", "3x10", "29x1"))
          and sh["30x1"]["S'"] == sh["30x1"]["K"])
    m4 = all(v["holds_equal"] for v in results.values() if v["unit"] == "bars")
    return {"M1": m1, "M2": m2, "M3": m3, "M4": m4}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--worlds", type=int, default=WORLDS)
    a = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"]) + ([a.seed] if a.seed is not None else [])
    sh = shapes()
    print("R15 shapes:", sh)
    ok = True
    for seed in seeds:
        res = run(seed, a.worlds)
        print(f"\n== seed {seed} ({a.worlds} worlds a cell)")
        for name, v in res.items():
            miss = "  ".join(f"{k} {('-' if m is None else f'{m:.4f}')}/{n}" for k, (m, n) in v["miss"].items())
            ne = v["no_edge_sized"]
            nes = "" if ne["K"] is None else f"  no-edge sized K {ne['K']:.4f} S' {ne[chr(83) + chr(39)]:.4f}"
            print(f"{name:<24} miss {miss}{nes}")
        j = judge(res, sh)
        print("criteria:", j)
        ok = ok and all(j.values())
    print("GATE", "GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
