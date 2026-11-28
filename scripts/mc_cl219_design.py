r"""CL-219 — which door should count the rules tried on one instrument? Simulated, pre-registered.

    py -3.14 scripts/mc_cl219_design.py [--seed 20261014] [--reps 400] [--plant NAME] [--write]

The decision rule, the worlds and the metrics are fixed in
`artifacts/cl219_cross_rule_kc4_2026-10-14/preregistration.md` (sha1 in `prereg_sha1.txt`), written before this
ran. Four designs for KC4's door, every other door unchanged (D0 is what runs):

  D0 CURRENT          global SPA over the candidate's own grid, consistent p <= 0.05
  D1 WIDE-GLOBAL      global SPA over own grid + every other rule's candidate on the instrument (R-KILL-4's pool, literal)
  D2 WIDE-CANDIDATE   the same pool; the CANDIDATE's own studentised mean must clear the bootstrapped maximum
  D3 SIDAK-COUNT      D0's p against 1 - 0.95^(1/k)

THE SPA HERE IS VECTORISED and is checked against `adaptive_apex/research/hansen_spa.py` `spa_test` on the same
bootstrap draws before anything is scored (I0): the simulation's numbers are the production test's numbers, at
499 resamples rather than R-KILL-4's 10,000 (stated in every record).

Seeded; no clock; writes one JSON record under the artifact folder and refuses to overwrite one (append-only).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import hansen_spa as HS  # noqa: E402

OUT = os.path.join(REPO, "artifacts", "cl219_cross_rule_kc4_2026-10-14")
ALPHA = HS.KC4_SIGNIFICANCE_LEVEL
BLOCK = HS.KC4_BLOCK_LENGTH
DRAWS = 499
G = 5
CAND = 1                     # the grid's fixed member, as GRIDS[family][1]
T_DEV, T_HELD = 750, 375
RHO_B, RHO_W = 0.45, 0.85
SR_EDGE, SR_POOR = 1.0, -0.75
DESIGNS = ("D0", "D1", "D2", "D3")
#: Round 2 (`preregistration_v2.md`): the screen selects on the development window; which rules the pool counts.
DESIGNS_V2 = ("D0", "D2", "D2c", "D2s")

R24 = {
    "red": ["--plant candidate-reads-global: D2 scored on the global maximum's p (it is D1) must FAIL D2's hold in "
            "the edge worlds, or the gate cannot tell the two designs apart",
            "--plant parity-break: the vectorised SPA drops Hansen's consistent recentring (every model centred "
            "at its own mean); I0's parity against hansen_spa.spa_test must go RED"],
    "green": ["the unplanted run: I0 parity exact, the pre-registered decision applied as written"],
    "same_path": "the same worlds, the same seeds and the same bootstrap draws; only the planted line differs",
    "seeds": {"fixed": [20261014], "fresh": "--seed 7 (recorded beside the fixed run)"},
}

WORLDS = {
    "W1": dict(K=4, edge=False), "W2": dict(K=8, edge=False), "W3": dict(K=16, edge=False),
    "W4": dict(K=4, edge=True), "W5": dict(K=8, edge=True), "W6": dict(K=16, edge=True),
    "W7": dict(K=16, edge=True, poor=8), "W8": dict(K=8, edge=True, garch=True),
    "W9": dict(K=8, edge=False, t_dev=250),
}


def boot_counts(T, rng):
    """Stationary-bootstrap draw counts, (DRAWS, T): how often each period is drawn."""
    q = 1.0 / BLOCK
    i = rng.integers(0, T, size=DRAWS)
    C = np.zeros((DRAWS, T))
    rows = np.arange(DRAWS)
    for _ in range(T):
        C[rows, i] += 1
        jump = rng.random(DRAWS) < q
        i = np.where(jump, rng.integers(0, T, size=DRAWS), (i + 1) % T)
    return C


def spa_core(D, C, plant=None):
    """D (T, M) loss differentials; C (R, T) draw counts. Returns t (M,), Z* (R, M) — Hansen's consistent rule."""
    T = D.shape[0]
    mu = D.mean(0)
    B = C @ D / T
    var = ((B - mu) ** 2).mean(0) - ((B - mu).mean(0)) ** 2
    om = np.sqrt(T * np.maximum(var, 0.0))
    om_safe = np.where(om > 0, om, np.inf)
    t = math.sqrt(T) * mu / om_safe
    thr = -(0.25 * T ** -0.25) * om
    g = mu if plant == "parity-break" else np.where(mu >= thr, mu, 0.0)
    Z = math.sqrt(T) * (B - g) / om_safe
    return t, Z


def p_global(t, Z, cols):
    stat = max(0.0, float(t[cols].max()))
    mz = np.maximum(0.0, Z[:, cols].max(1))
    return float((mz >= stat).mean())


def p_candidate(t, Z, cols, c):
    tc = float(t[c])
    if tc <= 0:
        return 1.0
    mz = np.maximum(0.0, Z[:, cols].max(1))
    return float((mz >= tc).mean())


def parity(plant=None):
    """I0: the vectorised p's equal spa_test's on the SAME draws (its own index generator, its own seed).

    The cases are built so the p-values land INSIDE (0.02, 0.98): a parity read only at p = 0 or 1 agrees with
    almost any arithmetic, and the first version of this check did exactly that (it passed the parity-break
    plant). A case set with no interior p-value is itself a RED.
    """
    rng = np.random.default_rng(99)
    out = []
    for M, T, mu in ((3, 120, 0.0008), (6, 200, 0.0006), (8, 300, 0.0004), (4, 250, 0.0010)):
        D = rng.standard_normal((T, M)) * 0.01 + np.linspace(-0.0004, mu, M)
        # a POOR, noisy model: Hansen's consistent rule drops it, a plain re-centring keeps it in the maximum
        D[:, -1] = rng.standard_normal(T) * 0.04 - 0.006
        seed = 4242 + M
        res = HS.spa_test(candidate="c0", candidate_returns=list(D[:, 0]),
                          pool_returns={f"m{k}": list(D[:, k]) for k in range(1, M)},
                          block_length=BLOCK, resamples=200, seed=seed)
        r = random.Random(seed)
        C = np.zeros((200, T))
        for b in range(200):
            for j in HS._stationary_bootstrap_indices(T, BLOCK, r):
                C[b, j] += 1
        # spa_test sorts model names; the max is order-free, so columns need no reorder.
        t, Z = spa_core(D, C, plant)
        stat = max(0.0, float(t.max()))
        p = float((np.maximum(0.0, Z.max(1)) >= stat).mean())
        out.append({"M": M, "T": T, "spa_test": res.p_consistent, "vectorised": p,
                    "equal": abs(res.p_consistent - p) < 1e-12})
    interior = sum(0.02 < o["spa_test"] < 0.98 for o in out)
    return all(o["equal"] for o in out) and interior >= 2, {"cases": out, "interior": interior}


def world_draw(w, rng):
    K = w["K"]; T = w.get("t_dev", T_DEV) + T_HELD
    shocks = (lambda n: rng.standard_t(4, n) / math.sqrt(2.0)) if w.get("garch") else rng.standard_normal
    f = shocks(T); u = np.stack([shocks(T) for _ in range(K)])
    e = np.stack([np.stack([shocks(T) for _ in range(G)]) for _ in range(K)])
    r = (math.sqrt(RHO_B) * f[None, None, :] + math.sqrt(RHO_W - RHO_B) * u[:, None, :]
         + math.sqrt(1 - RHO_W) * e)
    if w.get("garch"):
        h = np.empty(T); h[0] = 1.0; x = f
        for i in range(1, T):
            h[i] = 0.05 + 0.05 * x[i - 1] ** 2 * h[i - 1] + 0.90 * h[i - 1]
        r = r * np.sqrt(h / h.mean())[None, None, :]
    r = r * 0.01
    mu = np.zeros(K)
    if w.get("edge"):
        mu[0] = SR_EDGE / math.sqrt(252) * 0.01
    for j in range(1, 1 + w.get("poor", 0)):
        mu[j] = SR_POOR / math.sqrt(252) * 0.01
    r = r + mu[:, None, None]
    return r, w.get("t_dev", T_DEV)


def run_world(name, w, seed, reps, plant, rnd=1):
    designs = DESIGNS if rnd == 1 else DESIGNS_V2
    rng = np.random.default_rng([seed, int(name[1:])] + ([2] if rnd == 2 else []))
    K = w["K"]; null_rules = [j for j in range(K) if not (w.get("edge") and j == 0)]
    sidak = 1 - (1 - ALPHA) ** (1 / K)
    tallies = {d: {"kc4_any_null": 0, "final_any_null": 0, "power": 0} for d in designs}
    for _ in range(reps):
        r, td = world_draw(w, rng)
        dev = r[:, :, :td]; held = r[:, CAND, td:]
        g1 = held.mean(1) / held.std(1, ddof=1) * math.sqrt(held.shape[1]) > 1.6449
        D = dev.reshape(K * G, td).T
        C = boot_counts(td, rng)
        t, Z = spa_core(D, C)
        passes = {d: np.zeros(K, bool) for d in designs}
        cands = [j * G + CAND for j in range(K)]
        # round 2: a rule reaches the judge only when its candidate's DEVELOPMENT mean is above zero (the screen)
        reach = (dev[:, CAND, :].mean(1) > 0) if rnd == 2 else np.ones(K, bool)
        for j in range(K):
            if not reach[j]:
                continue
            own = list(range(j * G, j * G + G))
            wide = own + [c for c in cands if c not in own]
            p0 = p_global(t, Z, own)
            p1 = p_global(t, Z, wide)
            p2 = p1 if plant == "candidate-reads-global" else p_candidate(t, Z, wide, j * G + CAND)
            passes["D0"][j] = p0 <= ALPHA
            passes["D2"][j] = p2 <= ALPHA
            if rnd == 1:
                passes["D1"][j] = p1 <= ALPHA
                passes["D3"][j] = p0 <= sidak
            else:
                passes["D2c"][j] = p_candidate(t, Z, cands, j * G + CAND) <= ALPHA
                surv = own + [cands[i] for i in range(K) if reach[i] and i != j]
                passes["D2s"][j] = p_candidate(t, Z, surv, j * G + CAND) <= ALPHA
        for d in designs:
            k = passes[d]
            tallies[d]["kc4_any_null"] += bool(k[null_rules].any())
            tallies[d]["final_any_null"] += bool((k & g1)[null_rules].any())
            if w.get("edge"):
                tallies[d]["power"] += bool(k[0] and g1[0])
    out = {}
    for d in designs:
        tv = tallies[d]
        res = {"kc4_fwer": tv["kc4_any_null"] / reps, "final_fwer": tv["final_any_null"] / reps}
        if w.get("edge"):
            res["power"] = tv["power"] / reps
        res = {k: round(v, 4) for k, v in res.items()}
        res["kc4_fwer_se"] = round(math.sqrt(max(res["kc4_fwer"] * (1 - res["kc4_fwer"]), 1e-12) / reps), 4)
        out[d] = res
    return out


def decide(res, reps, rnd=1):
    designs = DESIGNS if rnd == 1 else DESIGNS_V2
    holds = {d: {w: res[w][d]["kc4_fwer"] <= ALPHA + 2 * math.sqrt(ALPHA * (1 - ALPHA) / reps)
                 for w in WORLDS} for d in designs}
    eligible = [d for d in designs if all(holds[d].values())]
    edge_w = ("W4", "W5", "W6", "W7", "W8")
    mean_pow = {d: round(sum(res[w][d]["power"] for w in edge_w) / len(edge_w), 4) for d in designs}
    se_pow = {d: round(math.sqrt(sum(res[w][d]["power"] * (1 - res[w][d]["power"]) / reps for w in edge_w))
                       / len(edge_w), 4) for d in designs}
    adopted, tied = None, []
    if eligible:
        best = max(eligible, key=lambda d: mean_pow[d])
        tied = [d for d in eligible if mean_pow[best] - mean_pow[d] <= 2 * max(se_pow[best], se_pow[d])]
        if rnd == 1:
            # 4: series over a count (D3 is the only count), then the smaller change (D0 < D1 < D2).
            order = ("D0", "D1", "D2", "D3")
            series = [d for d in tied if d != "D3"]
            adopted = min(series or tied, key=order.index)
        else:
            # v2 4: the pool closest to R-KILL-4's ruled definition first.
            adopted = min(tied, key=("D2", "D2c", "D2s", "D0").index)
    w7_drop = (round(res["W6"]["D2"]["power"] - res["W7"]["D2"]["power"], 4))
    return {"holds": holds, "eligible": eligible, "mean_power_W4_W8": mean_pow, "se": se_pow,
            "tied_with_best": tied, "adopted": adopted, "d2_power_drop_W6_to_W7": w7_drop,
            "d2_recentring_buys_robustness": w7_drop <= 0.10}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261014)
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--plant", choices=("candidate-reads-global", "parity-break"))
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--round", type=int, choices=(1, 2), default=1)
    a = ap.parse_args(argv)
    with open(os.path.join(OUT, "preregistration.md" if a.round == 1 else "preregistration_v2.md"), "rb") as fh:
        prereg = hashlib.sha1(fh.read()).hexdigest()
    ok0, par = parity(a.plant)
    if not ok0:
        print(f"I0 RED: the vectorised SPA disagrees with hansen_spa.spa_test: {par}")
        return 1
    res = {name: run_world(name, w, a.seed, a.reps, a.plant, a.round) for name, w in WORLDS.items()}
    dec = decide(res, a.reps, a.round)
    rec = {"inputs": {"seed": a.seed, "reps": a.reps, "draws": DRAWS, "draws_production": HS.KC4_RESAMPLES,
                      "block": BLOCK, "alpha": ALPHA, "grid": G, "t_dev": T_DEV, "t_held": T_HELD,
                      "rho_between": RHO_B, "rho_within": RHO_W, "sr_edge": SR_EDGE, "sr_poor": SR_POOR,
                      "plant": a.plant, "prereg_sha1": prereg, "round": a.round},
           "I0_parity": par, "worlds": res, "decision": dec}
    for name in WORLDS:
        print(name, WORLDS[name], res[name])
    print("DECISION:", json.dumps(dec, indent=1))
    if a.plant == "candidate-reads-global" and "D2" in dec["eligible"]:
        print("PLANT NOT CAUGHT: D2 read as D1 still holds")
        return 1
    if a.write:
        tag = "" if a.round == 1 else "_round2"
        path = os.path.join(OUT, f"design{tag}_seed{a.seed}_reps{a.reps}{'_' + a.plant if a.plant else ''}.json")
        from adaptive_apex.governance import gate_report as GR
        # F66: a record is never overwritten with other text; a differing run goes to scratch
        print("wrote", GR.write_record(json.dumps(rec, indent=1), path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
