"""R-CL1408-1 gate: can the fabric's change detector be calibrated so the forgetting rate it feeds is honest? (F327 / CL-1408)

Pre-registration: research/R-CL1408-1-fabric-learners.md section 9 (commit 8f49324c), committed before this file.
Imports the shipped change_detector (PH_DELTA, page_hinkley_flags) and attention_index.derived_discount; the
statistic is re-implemented with lambda as an argument and checked equal to the shipped one at lambda 0.05 (K4).
Writes no file. Exit 0 only if K1-K4 hold on every seed.

    py -3.14 scripts/mc_r_cl1408_1_detector.py [--json] [--fresh N]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.prospecting.attention_index import derived_discount  # noqa: E402
from adaptive_apex.prospecting.change_detector import (  # noqa: E402
    PH_DELTA, PH_LAMBDA, page_hinkley_flags)

R24 = {
    "red": ["P-SHIPPED: lambda 0.05 as shipped: at rho 0 the mean alarm-instant density exceeds 0.5",
            "P-SUM: CAL counting the SUM of per-patch alarms: at rho 0.02 mean |gamma - gamma_true| exceeds CAL's"],
    "green": ["CAL (lambda calibrated on shuffled yields to at most one false-alarm instant across the patch set, "
              "alarm instants counted): at rho 0 mean alarm instants per world at most 2"],
    "same_path": "CAL, SHIP and both plants run on the same seeded world per draw",
    "seeds": {"fixed": [1408, 20261211], "fresh": "a 32-bit integer drawn from the OS at run time"},
    "PREREG": "8f49324c",
}

PATCHES, T, WORLDS = 43, 102, 200
RHOS = (0.0, 0.005, 0.02)
LAMBDAS = tuple(0.05 * 2 ** k for k in range(11))
MEMBER_MEAN, MEMBER_CAP = 4, 331
Q_LO, Q_HI, BIG_JUMP, DETECT_WITHIN = 0.05, 0.6, 0.3, 10


def ph_flags(yields, lam):
    """The shipped Page-Hinkley statistic with lambda as an argument (same arithmetic as page_hinkley_flags)."""
    if len(yields) < 2:
        return ()
    flags = []
    mean = yields[0]
    m_pos = m_neg = 0.0
    min_pos, max_neg = 0.0, 0.0
    for i, y in enumerate(yields[1:], 1):
        mean += (y - mean) / (i + 1)
        m_pos += y - mean - PH_DELTA
        m_neg += y - mean + PH_DELTA
        min_pos = min(min_pos, m_pos)
        max_neg = max(max_neg, m_neg)
        if m_pos - min_pos > lam or max_neg - m_neg > lam:
            flags.append(i)
            m_pos = m_neg = min_pos = max_neg = 0.0
    return tuple(flags)


def world(seed, rho):
    rng = random.Random(seed)
    members = [min(MEMBER_CAP, 1 + int(rng.expovariate(1.0 / (MEMBER_MEAN - 1)))) for _ in range(PATCHES)]
    q = [rng.uniform(Q_LO, Q_HI) for _ in range(PATCHES)]
    ys = [[] for _ in range(PATCHES)]
    jumps = []          # (tick, patch, size)
    for t in range(T):
        for p in range(PATCHES):
            if t > 0 and rng.random() < rho:
                new = rng.uniform(Q_LO, Q_HI)
                jumps.append((t, p, abs(new - q[p])))
                q[p] = new
            ys[p].append(sum(1 for _ in range(members[p]) if rng.random() < q[p]) / members[p])
    shuffled = []
    for p in range(PATCHES):
        s = ys[p][:]
        rng.shuffle(s)
        shuffled.append(s)
    return ys, shuffled, jumps


def instants(ys, lam):
    return {i for y in ys for i in ph_flags(y, lam)}


def gamma(n):
    return derived_discount(breakpoints=n, horizon=T)["gamma"]


def score(ys, shuffled, jumps):
    true_n = len({t for t, _, _ in jumps})
    g_true = gamma(true_n)
    lam = next((l for l in LAMBDAS if len(instants(shuffled, l)) <= 1), LAMBDAS[-1])
    cal_inst = instants(ys, lam)
    cal_sum = sum(len(ph_flags(y, lam)) for y in ys)
    ship_inst = instants(ys, PH_LAMBDA)
    k4 = all(ph_flags(y, PH_LAMBDA) == page_hinkley_flags(y)[0] for y in ys)
    per_patch = [set(ph_flags(y, lam)) for y in ys]
    big = [(t, p) for t, p, s in jumps if s >= BIG_JUMP]
    hit = sum(1 for t, p in big if any(t <= f < t + DETECT_WITHIN for f in per_patch[p]))
    return dict(lam=lam, cal_n=len(cal_inst), ship_n=len(ship_inst),
                err_cal=abs(gamma(len(cal_inst)) - g_true), err_ship=abs(gamma(len(ship_inst)) - g_true),
                err_sum=abs(gamma(cal_sum) - g_true), g_cal=gamma(len(cal_inst)),
                big=len(big), hit=hit, k4=k4)


def run_seed(seed):
    master = random.Random(seed)
    out = {}
    for rho in RHOS:
        rows = []
        for _ in range(WORLDS):
            ys, sh, j = world(master.getrandbits(32), rho)
            rows.append(score(ys, sh, j))
        m = lambda f: sum(r[f] for r in rows) / WORLDS
        lams = sorted(r["lam"] for r in rows)
        big = sum(r["big"] for r in rows)
        out[rho] = dict(cal_n=m("cal_n"), ship_density=m("ship_n") / T, err_cal=m("err_cal"),
                        err_ship=m("err_ship"), err_sum=m("err_sum"), g_cal=m("g_cal"),
                        detect=(sum(r["hit"] for r in rows) / big if big else None),
                        lam_median=lams[len(lams) // 2], lam_max=lams[-1], k4=all(r["k4"] for r in rows))
    k1 = out[0.0]["cal_n"] <= 2
    red = {"P-SHIPPED": out[0.0]["ship_density"] > 0.5,
           "P-SUM": out[0.02]["err_sum"] > out[0.02]["err_cal"]}
    k2 = all(red.values())
    k3 = all(out[r]["err_cal"] < out[r]["err_ship"] for r in (0.0, 0.005))
    k4 = all(v["k4"] for v in out.values())
    return {"seed": seed, "K1": k1, "K2": k2, "K3": k3, "K4": k4, "red": red,
            "by_rho": {str(k): {f: (round(x, 4) if isinstance(x, float) else x) for f, x in v.items()}
                       for k, v in out.items()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fresh", type=int)
    a = ap.parse_args(argv)
    fresh = a.fresh if a.fresh is not None else int.from_bytes(os.urandom(4), "big")
    print(f"fresh seed {fresh}; PH_DELTA {PH_DELTA}, shipped PH_LAMBDA {PH_LAMBDA}")
    results = [run_seed(s) for s in R24["seeds"]["fixed"] + [fresh]]
    ok = True
    for res in results:
        print(f"seed {res['seed']}: K1 {res['K1']} K2 {res['K2']} K3 {res['K3']} K4 {res['K4']} | red {res['red']}")
        for rho, v in res["by_rho"].items():
            print(f"  rho {rho}: {v}")
        ok &= res["K1"] and res["K2"] and res["K3"] and res["K4"]
    if a.json:
        # the whole record on stdout; the caller keeps it (this gate writes no file)
        print(json.dumps({"R24": R24, "fresh": fresh, "results": results,
                          "verdict": "GREEN" if ok else "RED"}, sort_keys=True))
    print("GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
