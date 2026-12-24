"""R-CL1651-1 gate (F283 / CL-1651, session A2): the two-month, confidence-weighted credit (D1)
against W0, M1 and M3.

Pre-registered in research/R-CL1651-1-two-month-credit.md section 4 (commit 07b9f55d), before this
script and before any run. World: 20 patches, p ~ U(0.1, 0.9), a hand-off every 60 weekdays per patch
for the first 2 years of a 1,008-weekday horizon, SD 0.01, q = 252; real with probability p (true
annual Sharpe U(0.5, 1.5)), else -0.2; worlds I (iid), D (half-life 1y), C (AR(1) rho 0.3); retired
(returns 0 after) past a 15% drawdown. Quarterly boundaries (63 weekdays, 16 of them).
  (a) D1's B <= +0.5 bp/day, every world, every seed;
  (b) D1's E < M1's E, every world, every seed;
  (c) D1's R >= W0's R + 0.10, every world, every seed;
  FALLS to M3 if M3's R >= D1's R + 0.02 everywhere and M3 meets (a).
  RED --plant-sign-weight: D1's weight replaced by the PSR of the strategy's own record; (a) must fail
  on at least one seed.

SAME PATH: prospecting.capped_credit.credit (D1, M1, M3 and their n_eff),
research.holdout_discipline.mintrl_at_target (W0 and M3's MinTRL), research.deflated_sharpe.
probabilistic_sharpe (the RED plant's weight only).

Reading of section 4 stated here: "Each seed runs 6 worlds per setting" = 6 independent draws of each
world (I, D, C) per seed, metrics pooled over the 6. A retired strategy's returns after retirement are
0 and stay in its record (section 4's world); section 3 (6)'s freeze of a post-cap leaver is reported
as D1f, no bar. Spearman of a constant vector (W0 before it credits anything) reads 0.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import statistics as st
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.prospecting import capped_credit as cc  # noqa: E402
from adaptive_apex.research.deflated_sharpe import probabilistic_sharpe  # noqa: E402
from adaptive_apex.research.holdout_discipline import mintrl_at_target  # noqa: E402

R24 = {
    "red": ["--plant-sign-weight: D1's weight is the PSR of the strategy's own record; (a) must fail"],
    "green": ["healthy: (a), (b), (c) decide; every rule's metrics reported either way"],
    "same_path": "capped_credit.credit, holdout_discipline.mintrl_at_target, deflated_sharpe.probabilistic_sharpe",
    "seeds": {"fixed": [1651, 2026], "fresh": "the run day as YYYYMMDD"},
}

SD = 0.01
Q = 252
T = 1008
HANDOFF_EVERY = 60
HANDOFF_UNTIL = 504
CAP_BARS = 42
BOUNDARY = 63
BOUNDARIES = list(range(BOUNDARY, T + 1, BOUNDARY))
PATCHES = 20
ROUTER_K = 4
RETIRE_DD = 0.15
REPS = 6
BOUND_BP = 0.5
R_MARGIN = 0.10
TIE = 0.02
WORLDS = {"I": (math.inf, 0.0), "D": (252.0, 0.0), "C": (math.inf, 0.3)}
RULES = ("W0", "M1", "M3", "D1", "D1f")
MINTRL = mintrl_at_target(Q, 0.0, 3.0, 1.0)


def _ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2.0
        i = j + 1
    return r


def spearman(a, b):
    if len(set(a)) < 2 or len(set(b)) < 2:
        return 0.0
    ra, rb = _ranks(a), _ranks(b)
    ma, mb = st.fmean(ra), st.fmean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den > 0 else 0.0


def _psr_weight(xs):
    sd = st.stdev(xs)
    if sd <= 0:
        return 0.0
    return probabilistic_sharpe(sharpe=st.fmean(xs) / sd, threshold=0.0, observations=len(xs),
                                skewness=0.0, kurtosis=3.0)


def strategies(rng, H, rho):
    """Every hand-off of one world: (patch, start, returns over its life, true mean per day, retired)."""
    qs = [rng.uniform(0.1, 0.9) for _ in range(PATCHES)]
    out = []
    for p in range(PATCHES):
        t = rng.randrange(HANDOFF_EVERY)
        while t < HANDOFF_UNTIL:
            real = rng.random() < qs[p]
            sr = rng.uniform(0.5, 1.5) if real else -0.2
            mu0 = sr / math.sqrt(Q) * SD
            rets, mus = [], []
            e = eq = peak = 0.0
            retired = None
            for d in range(T - t):
                m = mu0 * (2.0 ** (-d / H) if math.isfinite(H) else 1.0)
                e = rho * e + math.sqrt(1 - rho * rho) * rng.gauss(0, SD)
                if retired is not None:
                    rets.append(0.0)
                    mus.append(0.0)
                    continue
                r = m + e
                rets.append(r)
                mus.append(m)
                eq += r
                peak = max(peak, eq)
                if peak - eq > RETIRE_DD:
                    retired = d
            out.append((p, t, rets, mus, retired))
            t += HANDOFF_EVERY
    return out


def run_world(rng, H, rho, plant):
    strats = strategies(rng, H, rho)
    w0_at = int(math.ceil(MINTRL))
    pairs = {r: [] for r in RULES}  # (credit, truth, boundary index, strategy index)
    R = {r: [] for r in RULES}
    K = {r: {y: set() for y in (1, 2, 3, 4)} for r in RULES}
    frozen = {}
    for bi, bnd in enumerate(BOUNDARIES):
        cred = {r: [[] for _ in range(PATCHES)] for r in RULES}
        truth = [[] for _ in range(PATCHES)]
        for si, (p, t, rets, mus, retired) in enumerate(strats):
            if t >= bnd:
                continue
            age = bnd - t
            t2 = mus[age - 1]
            truth[p].append(t2)
            got = {}
            if age >= w0_at:
                got["W0"] = sum(rets[:w0_at]) / w0_at
            if age >= CAP_BARS:
                xs = rets[:age]
                for rule in ("M1", "M3", "D1"):
                    c = cc.credit(xs, Q, rule, mintrl=MINTRL)
                    if rule == "D1" and plant:
                        got[rule] = _psr_weight(xs) * c.mean
                    else:
                        got[rule] = c.credit
                if retired is not None and retired < age and si in frozen:
                    got["D1f"] = frozen[si]
                else:
                    got["D1f"] = got["D1"]
                    frozen[si] = got["D1"]
            for rule, c in got.items():
                cred[rule][p].append(c)
                pairs[rule].append((c, t2, bi, si))
                for y in (1, 2, 3, 4):
                    if bnd <= y * Q:
                        K[rule][y].add(si)
        tr = [st.fmean(x) if x else 0.0 for x in truth]
        for rule in RULES:
            pc = [sum(c) * len(c) / (len(c) + ROUTER_K) if c else 0.0 for c in cred[rule]]
            R[rule].append(spearman(pc, tr))
    return pairs, R, {r: {y: len(s) for y, s in K[r].items()} for r in RULES}


def _bp(x):
    return x * 1e4


def metrics(pairs):
    if not pairs:
        return {"E_bp": None, "B_bp": None, "n": 0}
    d = [c - t for c, t, _b, _s in pairs]
    return {"E_bp": round(_bp(math.sqrt(st.fmean([x * x for x in d]))), 4),
            "B_bp": round(_bp(st.fmean(d)), 4), "n": len(d)}


def run_seed(seed, plant):
    rng = random.Random(seed)
    out = {}
    for wname, (H, rho) in WORLDS.items():
        allp = {r: [] for r in RULES}
        allR = {r: [] for r in RULES}
        allK = {r: {y: 0 for y in (1, 2, 3, 4)} for r in RULES}
        for rep in range(REPS):
            pairs, R, K = run_world(rng, H, rho, plant)
            for r in RULES:
                allp[r] += [(c, t, b, (rep, s)) for c, t, b, s in pairs[r]]
                allR[r] += R[r]
                for y in K[r]:
                    allK[r][y] += K[r][y]
        res = {r: {**metrics(allp[r]), "R": round(st.fmean(allR[r]), 4),
                   "K_per_world": {f"y{y}": round(v / REPS, 1) for y, v in allK[r].items()}}
               for r in RULES}
        keys = {(b, s) for _c, _t, b, s in allp["W0"]}
        d1_on_w0 = [x for x in allp["D1"] if (x[2], x[3]) in keys]
        res["cost_vs_W0"] = {"D1_E_minus_W0_E_bp_on_W0_pairs":
                             (round(metrics(d1_on_w0)["E_bp"] - res["W0"]["E_bp"], 4)
                              if keys else None),
                             "W0_pairs": len(keys),
                             "D1_R_minus_W0_R": round(res["D1"]["R"] - res["W0"]["R"], 4)}
        out[wname] = res
    return out


def criteria(per):
    a, b, c, m3 = {}, {}, {}, {}
    for s, ws in per.items():
        a[s] = all(w["D1"]["B_bp"] <= BOUND_BP for w in ws.values())
        b[s] = all(w["D1"]["E_bp"] < w["M1"]["E_bp"] for w in ws.values())
        c[s] = all(w["D1"]["R"] >= w["W0"]["R"] + R_MARGIN for w in ws.values())
        m3[s] = all(w["M3"]["R"] >= w["D1"]["R"] + TIE and w["M3"]["B_bp"] <= BOUND_BP
                    for w in ws.values())
    allv = lambda d: all(d.values())  # noqa: E731
    falls_m3 = allv(m3)
    stands = allv(a) and allv(b) and allv(c) and not falls_m3
    verdict = "D1 STANDS" if stands else ("FALLS TO M3" if falls_m3 else "D1 NOT RECOMMENDED")
    return {"a_every_seed": allv(a), "a": a, "b_every_seed": allv(b), "b": b,
            "c_every_seed": allv(c), "c": c, "falls_to_m3": falls_m3, "m3": m3, "verdict": verdict}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, required=True)
    ap.add_argument("--plant-sign-weight", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    per = {str(s): run_seed(s, a.plant_sign_weight) for s in seeds}
    crit = criteria(per)
    if a.plant_sign_weight:
        outcome = "RED-AS-EXPECTED" if not crit["a_every_seed"] else "RED-NOT-CAUGHT"
    else:
        outcome = "PASS"
    rec = {"gate": "mc_r_cl1651_1_credit", "outcome": outcome, "criteria": crit, "per_seed": per,
           "mintrl_w0": MINTRL, "r24": R24, "plant_sign_weight": a.plant_sign_weight}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1) + "\n", a.out)
    print(json.dumps({"outcome": outcome, "criteria": crit}, indent=1))
    return 0 if outcome in ("PASS", "RED-AS-EXPECTED") else 1


if __name__ == "__main__":
    sys.exit(main())
