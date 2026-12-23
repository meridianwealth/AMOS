r"""MC gate and measurement for CL-1565 simulation 2: can a REGULARISED LINEAR model
learned over our own families' signals beat the best single family? Pre-registered
in `research/R-CL1565-2-learned-linear-prereg.md`, committed BEFORE this script.

    py -3.14 scripts/mc_cl1565_learned_linear.py                 # planted: K1-K5, GREEN
    py -3.14 scripts/mc_cl1565_learned_linear.py --all-plants    # three plants, each RED
    py -3.14 scripts/mc_cl1565_learned_linear.py --real --run-on 2026-12-23 \
        --cache-dir <live data/cache> --reserve <live holdout_reservations.jsonl> --out <record>

RESEARCH ONLY. Reuses simulation 1's charge, spans, statistics and real loader
(`scripts/mc_cl1565_weighted_ensemble.py`), never a second copy.

ARMS (prereg §2): B (best single family on FIT), L1s (L1 logistic C 0.01),
L1w (C 0.1), EN (elastic net 0.5, C 0.1), RF (100 trees, depth 3, leaf 50) -
RF reported, never deciding. Features at t: the families' positions at t and
r_t..r_{t-4} / trailing-60 sd; label r_{t+1} > 0; walk-forward, first fit on
FIT, expanding refit every 250 bars; a row t trains at bar s only if t+1 <= s
(`_train_end`). Position 1 if p > 0.5.

INVARIANTS: K1 P-worlds no linear arm trails B by >= 2 paired se; K2 C-worlds
(drive = (z0+z1+z2)/sqrt3) the better of L1s/L1w beats B with t >= 2; K3 null
SPA rejection <= 0.05 + 3 binomial se; K4 positions through t0 unmoved by
returns after t0; K5 charge identity. All at 2.5 bps.

PLANTS: --plant-lookahead-labels (`_train_end` admits row s) -> K4 RED;
--plant-uncounted-trials (`_spa_pool` = chosen arm alone) -> K3 RED;
--plant-cost-free (`_learned_charge` charges nothing) -> K5 RED.

R1: C 0.01/0.1, l1_ratio 0.5, 250-bar refit, RF shape, 60-bar sd, 5 lags: prereg
§1-2, a priori, sources named there. World counts 20/20/100 for runtime.
DETERMINISM: seed 20261223 threaded to every random_state; no clock.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import warnings
from typing import Dict, List, Mapping, Optional, Sequence

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import numpy as np                                          # noqa: E402
from sklearn.ensemble import RandomForestClassifier         # noqa: E402
from sklearn.linear_model import LogisticRegression         # noqa: E402

import scripts.mc_cl1565_weighted_ensemble as s1            # noqa: E402
from adaptive_apex.research import hansen_spa as hs        # noqa: E402
from adaptive_apex.research import holdout as ho           # noqa: E402

warnings.filterwarnings("ignore")

R24 = {
    "red": [
        "--plant-lookahead-labels: training at bar s admits row s, whose label "
        "r_{s+1} is not known at s. K4 RED - positions through t0 move when "
        "returns after t0 are replaced.",
        "--plant-uncounted-trials: the SPA pool is the arm with the best holdout "
        "mean alone, so the search over four learned arms is not deflated. K3 RED.",
        "--plant-cost-free: the learned arms are charged nothing. K5 RED.",
    ],
    "green": ["the same worlds, the same seed, no flag: K1-K5 OK, exit 0."],
    "same_path": ("`_train_end`, `_spa_pool` and `_learned_charge` are the one "
                  "function each; a plant rebinds exactly one and restores it."),
    "seeds": {"fixed": [20261223], "fresh": "--seed, run on the day"},
    "spa_resamples_on_worlds": 300,
}

SEED = 20261223
LEARNED = ("L1s", "L1w", "EN", "RF")
LINEAR = ("L1s", "L1w", "EN")
ARMS = ("B",) + LEARNED
REFIT = 250
LAGS = 5
VOL_WIN = 60
P_WORLDS, C_WORLDS, N_WORLDS = 20, 20, 100
BARS = 3000


# ---------------------------------------------------------------------------
# plant seams
# ---------------------------------------------------------------------------
def _train_end(s: int) -> int:
    """Rows usable for a fit made at bar s: t <= s - 1 (label r_{t+1} known)."""
    return s - 1


def _spa_pool(hold: Mapping[str, Sequence[float]], candidate: str) -> Dict[str, List[float]]:
    return {k: list(v) for k, v in hold.items() if k != "B"}


def _learned_charge(pos, ret, cost):
    return s1._charge(pos, ret, cost)


# ---------------------------------------------------------------------------
# features and models
# ---------------------------------------------------------------------------
def features(fam_pos: Sequence[Sequence[int]], ret: Sequence[float]) -> np.ndarray:
    n = len(ret)
    F = np.array(fam_pos, dtype=float).T                    # n x m
    r = np.array(ret, dtype=float)
    sd = np.zeros(n)
    for t in range(n):
        lo = max(0, t - VOL_WIN + 1)
        if t - lo + 1 >= 20:
            sd[t] = r[lo:t + 1].std(ddof=1)
    lags = np.zeros((n, LAGS))
    for k in range(LAGS):
        for t in range(n):
            if t - k >= 0 and sd[t] > 0:
                lags[t, k] = r[t - k] / sd[t]
    return np.hstack([F, lags])


def _model(arm: str, seed: int):
    if arm == "L1s":
        return LogisticRegression(penalty="l1", C=0.01, solver="saga", max_iter=2000, random_state=seed)
    if arm == "L1w":
        return LogisticRegression(penalty="l1", C=0.1, solver="saga", max_iter=2000, random_state=seed)
    if arm == "EN":
        return LogisticRegression(penalty="elasticnet", l1_ratio=0.5, C=0.1, solver="saga",
                                  max_iter=2000, random_state=seed)
    return RandomForestClassifier(n_estimators=100, max_depth=3, min_samples_leaf=50,
                                  random_state=seed, n_jobs=1)


def learned_positions(X: np.ndarray, ret: Sequence[float], fit_end: int, arm: str, seed: int) -> List[float]:
    n = len(ret)
    y = np.array([1 if (t + 1 < n and ret[t + 1] > 0) else 0 for t in range(n)])
    pos = [0.0] * n
    s = fit_end
    while s < n:
        hi = _train_end(s)                                   # rows 0..hi
        Xt, yt = X[:hi + 1], y[:hi + 1]
        nxt = min(n, s + REFIT)
        if hi >= 50 and len(set(yt.tolist())) == 2:
            mdl = _model(arm, seed)
            if arm in LINEAR:
                mu, sdv = Xt.mean(0), Xt.std(0)
                sdv[sdv == 0] = 1.0
                mdl.fit((Xt - mu) / sdv, yt)
                p = mdl.predict_proba((X[s:nxt] - mu) / sdv)[:, 1]
            else:
                mdl.fit(Xt, yt)
                p = mdl.predict_proba(X[s:nxt])[:, 1]
            for j, t in enumerate(range(s, nxt)):
                pos[t] = 1.0 if p[j] > 0.5 else 0.0
        s = nxt
    return pos


def arm_positions(fam_pos, ret, cost, fit, seed) -> Dict[str, List[float]]:
    nets = s1.family_nets(fam_pos, ret, cost)
    a, b = fit
    fit_sr = [s1.sharpe(row[a:b]) for row in nets]
    best = max(range(len(fam_pos)), key=lambda i: (fit_sr[i], -i))
    X = features(fam_pos, ret)
    out = {"B": [float(p) for p in fam_pos[best]]}
    for arm in LEARNED:
        out[arm] = learned_positions(X, ret, b, arm, seed)
    out["_best"] = best
    return out


def arm_nets(pos, ret, cost):
    return {k: (s1._charge(v, ret, cost) if k == "B" else _learned_charge(v, ret, cost))
            for k, v in pos.items() if not k.startswith("_")}


def spa_on_holdout(nets, span, *, resamples, seed):
    a, b = span
    hold = {k: list(v[a:b]) for k, v in nets.items()}
    cand = max(LEARNED, key=lambda k: (s1._mean(hold[k]), k))
    res = hs.spa_test(candidate=cand, candidate_returns=hold[cand], pool_returns=_spa_pool(hold, cand),
                      benchmark_returns=hold["B"], block_length=hs.KC4_BLOCK_LENGTH,
                      resamples=resamples, seed=seed)
    return cand, res


# ---------------------------------------------------------------------------
# planted worlds
# ---------------------------------------------------------------------------
def world(rng: random.Random, kind: str, bars: int = BARS):
    lat = [s1._latent(rng, bars) for _ in range(s1.N_FAM)]
    fam_pos = [[1 if lat[i][t] + s1.READ_NOISE * rng.gauss(0, 1) > 0 else 0 for t in range(bars)]
               for i in range(s1.N_FAM)]
    ret = []
    for t in range(bars):
        d = 0.0
        if t > 0:
            if kind == "P":
                d = lat[0][t - 1]
            elif kind == "C":
                d = (lat[0][t - 1] + lat[1][t - 1] + lat[2][t - 1]) / math.sqrt(3)
        ret.append(s1.MU * d + s1.SD * rng.gauss(0, 1))
    return fam_pos, ret


def run_world(rng, kind, cost, *, spa, resamples, seed):
    fam_pos, ret = world(rng, kind)
    sp = s1.spans_of(len(ret))
    pos = arm_positions(fam_pos, ret, cost, sp["fit"], seed)
    nets = arm_nets(pos, ret, cost)
    a, b = sp["holdout"]
    out = {"sr": {k: s1.sharpe(v[a:b]) for k, v in nets.items()}, "pos": pos, "ret": ret}
    if spa:
        cand, res = spa_on_holdout(nets, sp["holdout"], resamples=resamples, seed=seed)
        out["spa"] = {"candidate": cand, "reject": hs.kc4_verdict(res, alpha=hs.KC4_SIGNIFICANCE_LEVEL)}
    return out


def k4_causal(seed: int) -> dict:
    rng = random.Random(seed)
    bad = []
    for kind in ("P", "C"):
        fam_pos, ret = world(rng, kind, bars=900)
        sp = s1.spans_of(len(ret))
        t0 = sp["fit"][1] + REFIT        # a REFIT bar: the fit made at t0 is the one a leaked label reaches (gate defect 1, first run c585ddb3a)
        base = arm_positions(fam_pos, ret, s1.LOW_COST, sp["fit"], seed)
        ret2 = ret[:t0 + 1] + [0.05 * ((-1) ** j) for j in range(len(ret) - t0 - 1)]
        alt = arm_positions(fam_pos, ret2, s1.LOW_COST, sp["fit"], seed)
        for k in LEARNED:
            if any(abs(x - y) > 1e-12 for x, y in zip(base[k][:t0 + 1], alt[k][:t0 + 1])):
                bad.append(f"{kind}:{k}")
    return {"ok": not bad, "moved": bad}


def k5_charge(sample) -> dict:
    bad = []
    for kind, w in sample:
        for k, p in w["pos"].items():
            if k.startswith("_"):
                continue
            for cost in (0.0, s1.LOW_COST, 0.016):
                net = arm_nets({k: p}, w["ret"], cost)[k]
                gross = s1._charge(p, w["ret"], 0.0)
                held, ok = 0.0, True
                for nv, g, x in zip(net, gross, p):
                    if abs(nv - (g - cost / 2 * abs(x - held))) > 1e-12:
                        ok = False
                        break
                    held = x
                if not ok:
                    bad.append(f"{kind}:{k}@{cost}")
    return {"ok": not bad, "broken": sorted(set(bad))}


def run_planted(seed: int) -> dict:
    rng = random.Random(seed)
    res, sample = {}, []
    for kind, nw in (("P", P_WORLDS), ("C", C_WORLDS)):
        diffs = {k: [] for k in LEARNED}
        turn = {k: [] for k in ARMS}
        for j in range(nw):
            w = run_world(rng, kind, s1.LOW_COST, spa=False, resamples=0, seed=seed + j)
            if len(sample) < 3:
                sample.append((kind, w))
            for k in LEARNED:
                diffs[k].append(w["sr"][k] - w["sr"]["B"])
        res[kind] = {k: s1.paired(v) for k, v in diffs.items()}
    k1_bad = [k for k in LINEAR if res["P"][k]["mean"] <= -2 * res["P"][k]["se"]]
    best_l = max(("L1s", "L1w"), key=lambda k: res["C"][k]["t"])
    rejects = 0
    for j in range(N_WORLDS):
        w = run_world(rng, "N", s1.LOW_COST, spa=True, resamples=R24["spa_resamples_on_worlds"], seed=seed + j)
        rejects += 1 if w["spa"]["reject"] else 0
    rate = rejects / N_WORLDS
    bound = 0.05 + 3 * math.sqrt(0.05 * 0.95 / N_WORLDS)
    inv = {
        "K1": {"ok": not k1_bad, "trails_B_by_2se": k1_bad},
        "K2": {"ok": res["C"][best_l]["t"] >= 2.0, "arm": best_l, "t": res["C"][best_l]["t"]},
        "K3": {"ok": rate <= bound, "rate": rate, "bound": bound, "worlds": N_WORLDS},
        "K4": k4_causal(seed + 7),
        "K5": k5_charge(sample),
    }
    return {"paired_vs_B": res, "invariants": inv, "green": all(v["ok"] for v in inv.values())}


def _plant_lookahead(s: int) -> int:
    return s


def _plant_uncounted(hold, candidate):
    return {candidate: list(hold[candidate])}


def _plant_cost_free(pos, ret, cost):
    return s1._charge(pos, ret, 0.0)


PLANTS = {"lookahead-labels": ("_train_end", _plant_lookahead, "K4"),
          "uncounted-trials": ("_spa_pool", _plant_uncounted, "K3"),
          "cost-free": ("_learned_charge", _plant_cost_free, "K5")}


def run_plant(name: str, seed: int) -> dict:
    attr, fn, target = PLANTS[name]
    mod = sys.modules[__name__]
    orig = getattr(mod, attr)
    setattr(mod, attr, fn)
    try:
        if target == "K4":
            inv = {"K4": k4_causal(seed + 7)}
        elif target == "K5":
            rng = random.Random(seed)
            inv = {"K5": k5_charge([("P", run_world(rng, "P", s1.LOW_COST, spa=False, resamples=0, seed=seed))])}
        else:
            inv = run_planted(seed)["invariants"]
    finally:
        setattr(mod, attr, orig)
    return {"plant": name, "target": target, "red": not inv[target]["ok"], "invariants": inv}


# ---------------------------------------------------------------------------
# real
# ---------------------------------------------------------------------------
def real_measurement(run_on, cache_dir, seed, reservation_path):
    import scripts.mc_fit_arms as mfa
    from scripts.mc_f12_ensemble_rule import real_cells_kept_alive
    costs = mfa.registered_round_trip(run_on)
    cells, skipped, keep = real_cells_kept_alive(cache_dir)
    by_inst: Dict[str, list] = {}
    for c in cells:
        by_inst.setdefault(c.instrument, []).append(c)
    rows, excluded = {}, {}
    for inst, cs in sorted(by_inst.items()):
        ci = costs.get(inst, {"state": "ABSENT"})
        if ci.get("state") != "REGISTERED":
            excluded[inst] = ci.get("reason", "ABSENT")
            continue
        cost = ci["round_trip"]
        cs = sorted(cs, key=lambda c: c.family)
        mem = [c.members[c.candidate_key] for c in cs]
        n = min(len(m.pos) for m in mem)
        fam_pos = [m.pos[:n] for m in mem]
        ret = mem[0].logret[:n]
        dates = mem[0].dates[:n]
        dated = list(zip(dates, ret))
        reservation = "not requested"
        if reservation_path:
            try:
                _b, r = ho.reserve_dated(reservation_path, dated, instrument=inst, bar_size="1d", reserved_on=run_on)
                reservation = f"recorded={r is not None} boundary={_b.boundary_label}"
            except Exception as exc:                        # noqa: BLE001
                reservation = f"REFUSED {type(exc).__name__}: {exc}"
        dev = ho.boundary_for_dated(dated).index
        fe = int(dev * s1.FIT_SHARE)
        sp = {"fit": (0, fe), "validate": (fe, dev), "holdout": (dev, n)}
        pos = arm_positions(fam_pos, ret, cost, sp["fit"], seed)
        nets = arm_nets(pos, ret, cost)
        a, b = sp["holdout"]
        turn = {}
        for k in ARMS:
            held, tt = 0.0, 0.0
            for x in pos[k][a:b]:
                tt += abs(x - held)
                held = x
            turn[k] = round(tt / max(1, b - a) * 252, 1)
        cand, res = spa_on_holdout(nets, sp["holdout"], resamples=hs.KC4_RESAMPLES, seed=hs.KC4_SEED)
        nets0 = arm_nets(pos, ret, 0.0)
        rows[inst] = {"cost_bps": ci["round_trip_bps"], "families": len(cs), "B_family": cs[pos["_best"]].family,
                      "holdout_bars": n - dev, "first_holdout_date": dates[dev], "reservation": reservation,
                      "holdout_sr": {k: round(s1.sharpe(v[a:b]), 4) for k, v in nets.items()},
                      "holdout_sr_gross": {k: round(s1.sharpe(v[a:b]), 4) for k, v in nets0.items()},
                      "turnover_per_year": turn,
                      "spa": {"candidate": cand, "p_consistent": round(res.p_consistent, 4),
                              "reject": hs.kc4_verdict(res, alpha=hs.KC4_SIGNIFICANCE_LEVEL)}}
    across = {k: s1.paired([rows[i]["holdout_sr"][k] - rows[i]["holdout_sr"]["B"] for i in rows])
              for k in LEARNED} if rows else {}
    del keep
    return {"run_on": run_on, "instruments": rows, "excluded": excluded, "skipped": skipped,
            "across_vs_B": across}


def verdict(real) -> str:
    acr = real["across_vs_B"]
    if not acr:
        return "NO INSTRUMENTS"
    rejects = any(r["spa"]["reject"] for r in real["instruments"].values())
    ups = [k for k in LINEAR if acr[k]["mean"] >= acr[k]["se"]]
    downs = [k for k in LINEAR if acr[k]["mean"] <= -acr[k]["se"]]
    if ups and rejects:
        return f"ADDS EDGE ({', '.join(ups)})"
    if not ups and not downs:
        return "EQUIVALENT"
    if len(downs) == len(LINEAR):
        return "WORSE"
    return "MIXED"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--all-plants", action="store_true")
    for name in PLANTS:
        ap.add_argument(f"--plant-{name}", action="store_true")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--run-on")
    ap.add_argument("--cache-dir", default="data/cache")
    ap.add_argument("--reserve")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    payload = {"R24": R24, "seed": a.seed}
    code = 0
    if a.real:
        if not a.run_on:
            ap.error("--real needs --run-on")
        real = real_measurement(a.run_on, a.cache_dir, a.seed, a.reserve)
        real["verdict"] = verdict(real)
        payload["real"] = real
    else:
        chosen = [n for n in PLANTS if a.all_plants or getattr(a, "plant_" + n.replace("-", "_"))]
        if chosen:
            payload["plants"] = [run_plant(n, a.seed) for n in chosen]
            code = 0 if all(p["red"] for p in payload["plants"]) else 1
        else:
            payload["planted"] = run_planted(a.seed)
            code = 0 if payload["planted"]["green"] else 1
    text = json.dumps(payload, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    print(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
