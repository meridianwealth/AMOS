r"""CL-219 (F08) — the cross-rule KC4 door, gated on the SHIPPED module.

    py -3.14 scripts/mc_cl219_cross_rule_kc4.py [--seed 20261014] [--reps 400] [--plant NAME] [--write]

The design (D2) was chosen by `scripts/mc_cl219_design.py`, pre-registered, two rounds, two seeds — on a VECTORISED
copy of the arithmetic. This gate holds `adaptive_apex/research/cross_rule_door.py` and
`hansen_spa.spa_candidate_test`, as shipped, to that design:

  I1  PARITY: on the design's own worlds, the shipped `p_candidate` EQUALS the design's `p_candidate` on the same
      bootstrap draws, with interior p-values in the case set (a parity read only at 0 or 1 proves nothing).
  I2  HOLDS: the shipped door, with the screen's selection on the development window (round 2), keeps KC4's claim —
      P(any null rule passes) <= 0.05 + 2 se — in W3 (16 null rules), W6 (one edge among 16), W9 (small N) and
      W22 (the live sweep's 22 rules, one edge; beyond the design's reach, added here).
  I3  NO RE-CUT: with nothing across rules (no other rule, unseen look or earlier look) the door is NOT CONSULTED
      and moves nothing; with prior looks only it is consulted at the split level.
  I4  ONE DIRECTION: `apply` lowers `final` only; CANNOT_EVALUATE refuses under GATE; RECORD never lowers.
  I5  COST: at R-KILL-4's 10,000 resamples on a 1,500-bar window and a pool of 25, the door's wall time beside
      `spa_test`'s on the same inputs. GREEN when the door costs at most 3x the test the judge already runs
      (R1: chosen a priori — the judge runs once per pilot survivor; tripling its SPA is the most this door may add).
  I6  DETERMINISM: two 20-replication runs, one digest (I5's timings excluded).

Writes one JSON record under `artifacts/cl219_cross_rule_kc4_2026-10-14/` through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import sys
import time

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

from adaptive_apex.research import cross_rule_door as X  # noqa: E402
from adaptive_apex.research import hansen_spa as HS  # noqa: E402
import mc_cl219_design as DES  # noqa: E402

OUT = os.path.join(REPO, "artifacts", "cl219_cross_rule_kc4_2026-10-14")
SIM_RESAMPLES = 199          # stated: production is R-KILL-4's 10,000 (I5 runs that)

R24 = {
    "red": ["--plant candidate-reads-global: the shipped test returns the global p as the candidate's — I1 and I2 "
            "(W6, a null rule riding the edge) must go RED",
            "--plant fail-open: apply passes a door that could not evaluate — I4 must go RED",
            "--plant re-cut: the nothing-across-rules branch decides instead of standing aside — I3 must go RED"],
    "green": ["the unplanted run over the same worlds, seeds and draws"],
    "same_path": "the shipped cross_rule_door.evaluate / apply and hansen_spa.spa_candidate_test, monkeypatched "
                 "only on the planted line",
    "seeds": {"fixed": [20261014], "fresh": "--seed 7"},
}


def plant(name):
    if name == "candidate-reads-global":
        real = HS.spa_candidate_test

        def fake(**kw):
            r = real(**kw)
            return HS.CandidateSPAResult(**{**r.__dict__, "p_candidate": r.p_global})
        HS.spa_candidate_test = fake
    elif name == "fail-open":
        real_apply = X.apply

        def fake_apply(v, final):
            if v.state == X.CANNOT_EVALUATE:
                return final, ""
            return real_apply(v, final)
        X.apply = fake_apply
    elif name == "re-cut":
        X.not_consulted = lambda reason, **kw: X.CrossRuleVerdict(
            X.FAILED, 1.0, 1.0, 0.05, 0.05, 0, (), (), 0, None, X.POLICY_GATE, reason)
    elif name:
        raise SystemExit(f"unknown plant {name}")


def i1(seed):
    """Shipped p_candidate == the design's vectorised p_candidate on the same draws."""
    rng = np.random.default_rng([seed, 1])
    cases = []
    for wname in ("W4", "W6", "W9"):
        w = DES.WORLDS[wname]
        r, td = DES.world_draw(w, rng)
        K, G = w["K"], DES.G
        dev = r[:, :, :td]
        D = dev.reshape(K * G, td).T
        bseed = seed + int(wname[1:])
        rr = random.Random(bseed)
        C = np.zeros((SIM_RESAMPLES, td))
        for b in range(SIM_RESAMPLES):
            for j in HS._stationary_bootstrap_indices(td, DES.BLOCK, rr):
                C[b, j] += 1
        t, Z = DES.spa_core(D, C)
        for j in (0, 1):
            c = j * G + DES.CAND
            own = list(range(j * G, j * G + G))
            cands = [k * G + DES.CAND for k in range(K)]
            wide = own + [x for x in cands if x not in own]
            p_des = DES.p_candidate(t, Z, wide, c)
            pool = {f"col{x}": list(D[:, x]) for x in wide if x != c}
            res = HS.spa_candidate_test(candidate="cand", candidate_returns=list(D[:, c]),
                                        pool_returns=pool, block_length=DES.BLOCK,
                                        resamples=SIM_RESAMPLES, seed=bseed)
            cases.append({"world": wname, "rule": j, "design": p_des, "shipped": res.p_candidate,
                          "equal": abs(p_des - res.p_candidate) < 1e-12})
    interior = sum(0.02 < x["design"] < 0.98 for x in cases)
    return all(x["equal"] for x in cases) and interior >= 2, {"cases": cases, "interior": interior}


#: Beyond the design: the live sweep's `EFFECTS` holds 22 rules (measured 2026-10-14), the design stopped at 16.
#: W22 is the full sweep with one edge — an extension of I2's reach, never a change to the pre-registered worlds.
EXTRA_WORLDS = {"W22": dict(K=22, edge=True)}


def i2(seed, reps):
    out, ok = {}, True
    for wname in ("W3", "W6", "W9", "W22"):
        w = DES.WORLDS.get(wname) or EXTRA_WORLDS[wname]
        rng = np.random.default_rng([seed, int(wname[1:]), 9])
        K, G = w["K"], DES.G
        null = [j for j in range(K) if not (w.get("edge") and j == 0)]
        any_null = power = 0
        for rep in range(reps):
            r, td = DES.world_draw(w, rng)
            dev = r[:, :, :td]
            reach = dev[:, DES.CAND, :].mean(1) > 0
            passed = np.zeros(K, bool)
            for j in range(K):
                if not reach[j]:
                    continue
                own = {f"g{k}": list(dev[j, k]) for k in range(G) if k != DES.CAND}
                rules = X.RulePool({f"rule{k}": list(dev[k, DES.CAND]) for k in range(K) if k != j})
                v = X.evaluate(candidate=f"rule{j}", candidate_dev=list(dev[j, DES.CAND]),
                               own_grid_dev=own, rules=rules, alpha=HS.KC4_SIGNIFICANCE_LEVEL,
                               block_length=DES.BLOCK, resamples=SIM_RESAMPLES, seed=seed + rep)
                passed[j] = X.apply(v, True)[0]
            any_null += bool(passed[null].any())
            power += bool(w.get("edge") and passed[0])
        f = any_null / reps
        se = math.sqrt(max(f * (1 - f), 0.05 * 0.95) / reps)
        holds = f <= 0.05 + 2 * se
        ok &= holds
        out[wname] = {"kc4_fwer": f, "se": round(se, 4), "holds": holds,
                      "power": (power / reps) if w.get("edge") else None}
    return ok, out


def i3():
    s = [0.001 * math.sin(i) for i in range(300)]
    g = {"g": [0.0005 * math.cos(i) for i in range(300)]}
    v0 = X.evaluate(candidate="c", candidate_dev=s, own_grid_dev=g, rules=X.RulePool({}),
                    alpha=0.05, block_length=5.0, resamples=200, seed=1)
    v1 = X.evaluate(candidate="c", candidate_dev=s, own_grid_dev=g, rules=X.RulePool({}, prior_looks=6),
                    alpha=0.05, block_length=5.0, resamples=200, seed=1)
    ok = (v0.state == X.NOT_CONSULTED and X.apply(v0, True) == (True, "")
          and v1.state in (X.PASSED, X.FAILED) and abs(v1.level - 0.05 * 2 / 8) < 1e-12)
    return ok, {"nothing_across": v0.state, "moves_final": X.apply(v0, True)[0] is not True,
                "prior_only_state": v1.state, "prior_only_level": v1.level}


def i4():
    def v(state, policy):
        return X.CrossRuleVerdict(state, 0.5, 0.01, 0.05, 0.05, 3, (), (), 0, None, policy, "r")
    bad = []
    for state in (X.PASSED, X.FAILED, X.CANNOT_EVALUATE, X.NOT_CONSULTED):
        for policy in (X.POLICY_GATE, X.POLICY_RECORD):
            for final in (False, True):
                got = X.apply(v(state, policy), final)[0]
                want = final and not (policy == X.POLICY_GATE
                                      and state in (X.FAILED, X.CANNOT_EVALUATE))
                if got != want:
                    bad.append([state, policy, final, got, want])
    return not bad, {"bad": bad}


def i5():
    rng = np.random.default_rng(5)
    T = 1500
    cand = list(rng.standard_normal(T) * 0.01)
    pool = {f"m{k}": list(rng.standard_normal(T) * 0.01) for k in range(25)}
    t0 = time.perf_counter()
    HS.spa_test(candidate="c", candidate_returns=cand, pool_returns=pool,
                block_length=HS.KC4_BLOCK_LENGTH, resamples=HS.KC4_RESAMPLES, seed=HS.KC4_SEED)
    t1 = time.perf_counter()
    HS.spa_candidate_test(candidate="c", candidate_returns=cand, pool_returns=pool,
                          block_length=HS.KC4_BLOCK_LENGTH, resamples=HS.KC4_RESAMPLES,
                          seed=HS.KC4_SEED)
    t2 = time.perf_counter()
    spa_s, door_s = t1 - t0, t2 - t1
    return door_s <= 3 * spa_s, {"spa_test_s": round(spa_s, 1), "door_s": round(door_s, 1),
                                 "T": T, "pool": 25, "resamples": HS.KC4_RESAMPLES}


def run(seed, reps, plant_name, timing=True):
    plant(plant_name)
    res = {}
    for name, fn in (("I1", lambda: i1(seed)), ("I2", lambda: i2(seed, reps)), ("I3", i3), ("I4", i4)):
        ok, det = fn()
        res[name] = {"ok": bool(ok), "detail": det}
    if timing:
        ok, det = i5()
        res["I5"] = {"ok": bool(ok), "detail": det}
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261014)
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--plant", default=None)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    res = run(a.seed, a.reps, a.plant, timing=not a.plant)
    if not a.plant:
        digest = lambda r: hashlib.sha256(json.dumps(
            {k: v for k, v in r.items() if k != "I5"}, sort_keys=True, default=str).encode()).hexdigest()
        # determinism needs two identical runs, not 400 replications twice: two 20-rep runs
        d1 = digest(run(a.seed, 20, None, timing=False))
        d2 = digest(run(a.seed, 20, None, timing=False))
        res["I6"] = {"ok": d1 == d2, "detail": {"digest": d1, "rerun": d2, "reps": 20}}
    for k, v in res.items():
        print(k, "GREEN" if v["ok"] else "RED", json.dumps(v["detail"], default=str)[:600])
    red = [k for k, v in res.items() if not v["ok"]]
    print(f"VERDICT: {'RED ' + ','.join(red) if red else 'GREEN'} ({len(res)} invariants run"
          f"{', plant ' + a.plant if a.plant else ''})")
    if a.write:
        from adaptive_apex.governance import gate_report as GR
        path = os.path.join(OUT, f"gate_seed{a.seed}_reps{a.reps}{'_' + a.plant if a.plant else ''}.json")
        print("wrote", GR.write_record(json.dumps(
            {"seed": a.seed, "reps": a.reps, "plant": a.plant, "sim_resamples": SIM_RESAMPLES,
             "results": res}, indent=1, default=str), path))
    if a.plant:
        return 0 if red else 1          # a plant that does not go RED is a broken gate
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
