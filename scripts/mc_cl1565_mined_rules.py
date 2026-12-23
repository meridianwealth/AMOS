r"""MC gate and PANEL measurement for CL-1565 simulation 6: MINED rules.
Pre-registered in `research/R-CL1565-6-mined-rules-prereg.md` (7b2a9b9c5, dated
K3b note 61ecaeaa8), committed BEFORE this script.

    py -3.14 scripts/mc_cl1565_mined_rules.py                       # gate: K1-K6 on worlds
    py -3.14 scripts/mc_cl1565_mined_rules.py --all-plants          # each plant RED
    py -3.14 scripts/mc_cl1565_mined_rules.py --real --cache-dir <live cache> --run-on <day> \
        --out artifacts/cl1565_sim6/real_<day>.json

RESEARCH ONLY. Nothing in the loops reads this. THE HOLDOUT IS NOT READ: every
series is truncated to its development span (`mc_cl1565_panel._test_span`)
before anything is computed; no reservation is written.

GRAMMAR (prereg §1): 51 causal primitives in six groups; rules = each primitive,
its negation, AND and OR of every cross-group pair: K = 2,170, all counted.
ARMS (prereg §2): MS per-series best fit Sharpe; MQ pooled, calendar-causal
(fit bars dated in years before the series' first test year, vol-scaled nets);
MG genetic programming (DEAP, depth <= 4, pop 100, 10 gens, 3 runs).
JUDGE beside it: `hansen_spa.spa_candidate_test` on the test span vs B, pool = the
other 2,169 rules, 1,000 resamples (disclosed deviation from the ruled 10,000).

R1 PROVENANCE: every grid value is the prereg's (chosen a priori, STW's universe
in subset); 2.94 = Bonferroni two-sided 0.05 over 15 programme arms; 1.645 the
uncorrected one-sided bar, labelled EXPLORATORY - NOT EDGE; world sizes and the
planted drift (+0.0015 / -0.0005 on MOM60) chosen a priori in prereg §4.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from typing import Dict, List, Sequence, Tuple

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.mc_cl1565_panel as pn                      # noqa: E402
import scripts.mc_cl1565_weighted_ensemble as s1          # noqa: E402

R24 = {
    "red": [
        "--plant-lookahead: primitives read close[t+1]. K4 RED - positions "
        "through t0 move when returns after t0 are replaced.",
        "--plant-uncounted: the fit-span SPA pool is the second-best rule alone. "
        "K3b RED - the null pass share exceeds 0.05 + 3 binomial se.",
        "--plant-cost-free: arms are charged nothing. K5 RED - net differs from "
        "gross - (c/2)|dp|.",
        "--plant-calendar-leak: MQ pools every fit bar whatever its date. K4 RED "
        "on the two-series panel.",
    ],
    "green": ["the same worlds, the same seed, no flag: K1-K6 OK, exit 0."],
    "same_path": ("`_close_view` (what a primitive may read), `_spa_pool` (the search "
                  "counted), `_rule_charge` (the charge), `_pool_years` (the calendar "
                  "cutoff): one function each, rebound by the plant and restored."),
}

SEED = 20261223
BAR_T = 2.94
EXPLORATORY_T = 1.645
N_ARMS_PROGRAMME = 15
WARMUP = 252
WORLD_BARS = 2000
LOW_COST = 2.5e-4
E_WORLDS, N_WORLDS = 30, 100
WORLD_RESAMPLES = 300
REAL_RESAMPLES = 1000
PLANT_ID = None                     # set after the grammar is built: MOM k=60 x=0
GP_POP, GP_GENS, GP_RUNS, GP_DEPTH = 100, 10, 3, 4
GP_CX, GP_MUT, GP_TOURN = 0.5, 0.2, 3
ARMS = ("MS", "MQ", "MG")

# ---------------------------------------------------------------------------
# the grammar
# ---------------------------------------------------------------------------
GROUPS: List[Tuple[str, str, tuple]] = []        # (group, name, params)
for f in (1, 5, 10, 20):
    for s in (50, 100, 150, 200):
        GROUPS.append(("MA", f"MA{f}>{s}", (f, s)))
for k in (20, 60, 120, 250):
    for x in (0.0, 0.05):
        GROUPS.append(("MOM", f"MOM{k}>{x}", (k, x)))
for n in (20, 50, 100, 250):
    for b in (0.0, 0.05):
        GROUPS.append(("CHN", f"CHN{n}b{b}", (n, b)))
for n in (5, 20, 50):
    for x in (0.02, 0.05, 0.10):
        GROUPS.append(("REV", f"REV{n}x{x}", (n, x)))
for n in (2, 14):
    for op, th in (("<", 10), ("<", 30), (">", 50), (">", 70)):
        GROUPS.append(("RSI", f"RSI{n}{op}{th}", (n, op, th)))
for n in (20, 60):
    GROUPS.append(("VOL", f"SD{n}<SD250", (n,)))
N_PRIM = len(GROUPS)
PLANT_ID = [g[1] for g in GROUPS].index("MOM60>0.0")


def _rules_index() -> List[Tuple[str, str, int, int]]:
    out = [("P", GROUPS[i][1], i, -1) for i in range(N_PRIM)]
    out += [("N", "NOT " + GROUPS[i][1], i, -1) for i in range(N_PRIM)]
    pairs = [(i, j) for i in range(N_PRIM) for j in range(i + 1, N_PRIM)
             if GROUPS[i][0] != GROUPS[j][0]]
    out += [("A", f"{GROUPS[i][1]} AND {GROUPS[j][1]}", i, j) for i, j in pairs]
    out += [("O", f"{GROUPS[i][1]} OR {GROUPS[j][1]}", i, j) for i, j in pairs]
    return out


RULES = _rules_index()
K = len(RULES)


def _close_view(close: np.ndarray) -> np.ndarray:
    """What a primitive at bar t may read: closes through t (the identity)."""
    return close


def _sma(c: np.ndarray, n: int) -> np.ndarray:
    cs = np.concatenate([[0.0], np.cumsum(c)])
    out = np.full(len(c), np.nan)
    out[n - 1:] = (cs[n:] - cs[:-n]) / n
    return out


def _rolling_max_prev(c: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(c), np.nan)
    if len(c) > n:
        w = np.lib.stride_tricks.sliding_window_view(c[:-1], n).max(axis=1)
        out[n:] = w
    return out


def _rolling_sd(r: np.ndarray, n: int) -> np.ndarray:
    """sd (ddof 1) of r over [t-n+1, t]; r[0] is nan-free 0."""
    out = np.full(len(r), np.nan)
    if len(r) >= n:
        w = np.lib.stride_tricks.sliding_window_view(r, n)
        out[n - 1:] = w.std(axis=1, ddof=1)
    return out


def primitives(close_in: np.ndarray) -> np.ndarray:
    """(N_PRIM, T) bool; False where a window is not full."""
    c = _close_view(np.asarray(close_in, dtype=float))
    T = len(c)
    lr = np.zeros(T)
    lr[1:] = np.diff(np.log(c))
    P = np.zeros((N_PRIM, T), dtype=bool)
    smas: Dict[int, np.ndarray] = {}

    def sma(n):
        if n not in smas:
            smas[n] = _sma(c, n)
        return smas[n]
    sd250 = _rolling_sd(lr, 250)
    with np.errstate(invalid="ignore", divide="ignore"):
        for i, (g, _name, p) in enumerate(GROUPS):
            if g == "MA":
                v = sma(p[0]) > sma(p[1])
            elif g == "MOM":
                k, x = p
                v = np.zeros(T, dtype=bool)
                v[k:] = c[k:] / c[:-k] - 1.0 > x
            elif g == "CHN":
                n, b = p
                v = c >= (1.0 - b) * _rolling_max_prev(c, n)
            elif g == "REV":
                n, x = p
                v = c < (1.0 - x) * sma(n)
            elif g == "RSI":
                n, op, th = p
                d = np.zeros(T)
                d[1:] = np.diff(c)
                up = _sma(np.maximum(d, 0.0), n)
                dn = _sma(np.maximum(-d, 0.0), n)
                rsi = 100.0 * up / (up + dn)
                rsi[:n] = np.nan
                v = (rsi < th) if op == "<" else (rsi > th)
            else:
                v = _rolling_sd(lr, p[0]) < sd250
            P[i] = np.nan_to_num(v, nan=0).astype(bool)
    return P


def rule_matrix(P: np.ndarray) -> np.ndarray:
    """(K, T) float positions in {0, 1}."""
    out = np.empty((K, P.shape[1]), dtype=np.float64)
    for r, (kind, _n, i, j) in enumerate(RULES):
        if kind == "P":
            out[r] = P[i]
        elif kind == "N":
            out[r] = ~P[i]
        elif kind == "A":
            out[r] = P[i] & P[j]
        else:
            out[r] = P[i] | P[j]
    return out


def _rule_charge(pos: np.ndarray, ret: np.ndarray, cost: float) -> np.ndarray:
    """Vectorised `s1._charge`: r_t p_{t-1} - (c/2)|p_t - p_{t-1}|, p_{-1} = 0."""
    prev = np.concatenate([np.zeros(pos.shape[:-1] + (1,)), pos[..., :-1]], axis=-1)
    return ret * prev - (cost / 2.0) * np.abs(pos - prev)


def sharpe_rows(x: np.ndarray) -> np.ndarray:
    """Row-wise `s1.sharpe` (ddof 1, sqrt(252), 0 where sd is 0)."""
    m = x.mean(axis=-1)
    sd = x.std(axis=-1, ddof=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(sd > 0, m / sd * math.sqrt(s1.PERIODS), 0.0)
    return out


def _spa_pool(nets: np.ndarray, cand: int, fit_sr: np.ndarray) -> Dict[str, List[float]]:
    """The search the judge corrects for: every OTHER rule of the grammar."""
    return {f"r{r}": nets[r].tolist() for r in range(nets.shape[0]) if r != cand}


def spa_p(nets: np.ndarray, cand: int, fit_sr: np.ndarray, bench, resamples: int) -> float:
    from adaptive_apex.research import hansen_spa as hs
    res = hs.spa_candidate_test(candidate=f"r{cand}", candidate_returns=nets[cand].tolist(),
                                pool_returns=_spa_pool(nets, cand, fit_sr),
                                benchmark_returns=bench, block_length=hs.KC4_BLOCK_LENGTH,
                                resamples=resamples, seed=hs.KC4_SEED)
    return res.p_candidate


# ---------------------------------------------------------------------------
# genetic programming (MG)
# ---------------------------------------------------------------------------
def _gp_toolbox():
    import operator
    from deap import base, creator, gp, tools
    pset = gp.PrimitiveSet("R", N_PRIM)
    pset.addPrimitive(np.logical_and, 2, name="AND")
    pset.addPrimitive(np.logical_or, 2, name="OR")
    pset.addPrimitive(np.logical_not, 1, name="NOT")
    if not hasattr(creator, "FitMax"):
        creator.create("FitMax", base.Fitness, weights=(1.0,))
        creator.create("Ind", gp.PrimitiveTree, fitness=creator.FitMax)
    tb = base.Toolbox()
    tb.register("expr", gp.genHalfAndHalf, pset=pset, min_=1, max_=3)
    tb.register("individual", tools.initIterate, creator.Ind, tb.expr)
    tb.register("population", tools.initRepeat, list, tb.individual)
    tb.register("select", tools.selTournament, tournsize=GP_TOURN)
    tb.register("mate", gp.cxOnePoint)
    tb.register("expr_mut", gp.genFull, min_=0, max_=2)
    tb.register("mutate", gp.mutUniform, expr=tb.expr_mut, pset=pset)
    lim = gp.staticLimit(key=operator.attrgetter("height"), max_value=GP_DEPTH)
    tb.decorate("mate", lim)
    tb.decorate("mutate", lim)
    return pset, tb


def mg_positions(P: np.ndarray, ret: np.ndarray, cost: float, fit_end: int,
                 seed: int) -> Tuple[np.ndarray, int, str]:
    """Allen-Karjalainen: fitness on fit[:2/3], selection on fit[2/3:], best held."""
    from deap import algorithms, gp, tools
    pset, tb = _gp_toolbox()
    tr_end = int(fit_end * 2 / 3)
    args = [P[i] for i in range(N_PRIM)]
    evals = [0]
    cache: Dict[str, np.ndarray] = {}

    def pos_of(ind):
        key = str(ind)
        if key not in cache:
            f = gp.compile(ind, pset)
            v = np.asarray(f(*args), dtype=bool)
            if v.shape != (P.shape[1],):
                v = np.full(P.shape[1], bool(v))
            cache[key] = v.astype(np.float64)
        return cache[key]

    def fit_of(ind):
        evals[0] += 1
        n = _rule_charge(pos_of(ind), ret, cost)
        return (float(sharpe_rows(n[:tr_end][None, :])[0]),)
    tb.register("evaluate", fit_of)
    best, best_sel, best_txt = None, -np.inf, ""
    for run in range(GP_RUNS):
        random.seed(seed + run)
        pop = tb.population(n=GP_POP)
        for gen in range(GP_GENS + 1):
            if gen:
                pop = algorithms.varAnd(tb.select(pop, len(pop)), tb, GP_CX, GP_MUT)
            for ind in pop:
                if not ind.fitness.valid:
                    ind.fitness.values = tb.evaluate(ind)
            top = tools.selBest(pop, 1)[0]
            n = _rule_charge(pos_of(top), ret, cost)
            sel = float(sharpe_rows(n[tr_end:fit_end][None, :])[0])
            if sel > best_sel:
                best, best_sel, best_txt = pos_of(top), sel, str(top)
    return best, evals[0], best_txt


# ---------------------------------------------------------------------------
# MQ: pooled, calendar-causal
# ---------------------------------------------------------------------------
def _pool_years(year: int, fit_years: np.ndarray) -> np.ndarray:
    """Which pooled fit bars series j may read: those dated in years < its test year."""
    return fit_years < year


def vol_scaled(nets: np.ndarray, ret: np.ndarray) -> np.ndarray:
    sd = _rolling_sd(ret, 60)
    prev = np.concatenate([[np.nan], sd[:-1]])
    with np.errstate(invalid="ignore", divide="ignore"):
        z = nets / prev
    z[:, ~np.isfinite(prev) | (prev <= 0)] = np.nan
    return z


def year_sums(nets: np.ndarray, ret: np.ndarray, years: np.ndarray) -> Dict[int, np.ndarray]:
    """{year: (3, K) [sum z, sum z^2, n]} over the given (fit-span) bars."""
    z = vol_scaled(nets, ret)
    out = {}
    for y in np.unique(years):
        m = years == y
        zz = z[:, m]
        ok = np.isfinite(zz)
        zz = np.where(ok, zz, 0.0)
        out[int(y)] = np.stack([zz.sum(axis=1), (zz * zz).sum(axis=1), ok.sum(axis=1)])
    return out


def mq_choice(pooled: Dict[int, np.ndarray], year: int) -> int:
    ys = np.array(sorted(pooled))
    use = ys[_pool_years(year, ys)]
    if not len(use):
        return -1
    S = sum(pooled[int(y)] for y in use)
    n = np.maximum(S[2], 1)
    m = S[0] / n
    var = S[1] / n - m * m
    with np.errstate(invalid="ignore", divide="ignore"):
        score = np.where((var > 0) & (S[2] > 1), m / np.sqrt(var), -np.inf)
    return int(np.argmax(score)) if np.isfinite(score).any() else -1


# ---------------------------------------------------------------------------
# one series (pass 1 and pass 2)
# ---------------------------------------------------------------------------
def _series(stem, cache_dir):
    import scripts.mc_fit_arms as mfa
    import scripts.run_specifications as rs
    from adaptive_apex.research import holdout as ho
    full = mfa._cached_series(stem, cache_dir)
    n_all = len(full) - rs.WARMUP
    dev = ho.boundary_for_dated([None] * n_all).index
    a, b = pn._test_span(dev, n_all)
    series = full[:rs.WARMUP + b]
    return series, a, b, rs.WARMUP


def _family_B(series, warm, ret_list, cost, a):
    import scripts.run_specifications as rs
    from scripts.loop_background import EFFECTS
    fam_pos, fams = [], []
    n = len(series)
    for family, rule in EFFECTS:
        _g, cand = rs.GRIDS[rule]
        fn = rs.SINGLE[rule]
        pos, p = [], 0
        try:
            for i in range(warm, n):
                p = fn(series, i, cand, p)
                pos.append(p)
        except Exception:                           # noqa: BLE001
            continue
        fam_pos.append(pos)
        fams.append(family)
    if len(fam_pos) < 2:
        return None
    nets = s1.family_nets(fam_pos, ret_list, cost)
    fit_sr = [s1.sharpe(r[:a]) for r in nets]
    best = max(range(len(fam_pos)), key=lambda i: (fit_sr[i], -i))
    zero = s1.family_nets(fam_pos, ret_list, 0.0)
    fz = [s1.sharpe(r[:a]) for r in zero]
    bz = max(range(len(fam_pos)), key=lambda i: (fz[i], -i))
    return {"pos": np.array(fam_pos[best], dtype=float), "family": fams[best],
            "pos_zero": np.array(fam_pos[bz], dtype=float)}


def pass1(args) -> dict:
    stem, cache_dir, cost, seed, idx, resamples = args
    series, a, b, warm = _series(stem, cache_dir)
    close = np.array([v for _d, v in series], dtype=float)
    dates = [d for d, _v in series][warm:]
    lr = np.zeros(len(close))
    lr[1:] = np.diff(np.log(close))
    ret = lr[warm:]
    B = _family_B(series, warm, ret.tolist(), cost, a)
    if B is None:
        return {"stem": stem, "skipped": "fewer than 2 families"}
    P = primitives(close)[:, warm:]
    pos = rule_matrix(P)
    nets = _rule_charge(pos, ret, cost)
    fit_sr = sharpe_rows(nets[:, :a])
    ms = int(np.argmax(fit_sr))
    bnet = _rule_charge(B["pos"], ret, cost)
    test = nets[:, a:b]
    p_judge = spa_p(test, ms, fit_sr, bnet[a:b].tolist(), resamples)
    mg_pos, mg_evals, mg_txt = mg_positions(P, ret, cost, a, seed + 1000 * idx)
    mgnet = _rule_charge(mg_pos, ret, cost)
    # zero-cost sensitivity: MS and B only (dated note, prereg)
    z_nets = _rule_charge(pos, ret, 0.0)
    ms0 = int(np.argmax(sharpe_rows(z_nets[:, :a])))
    b0 = _rule_charge(B["pos_zero"], ret, 0.0)
    years = np.array([int(d[:4]) for d in dates[:a]])
    ys = year_sums(nets[:, :a], ret[:a], years)
    sr = {"B": s1.sharpe(bnet[a:b].tolist()), "MS": s1.sharpe(test[ms].tolist()),
          "MG": s1.sharpe(mgnet[a:b].tolist())}
    return {"stem": stem, "a": a, "b": b, "fit_bars": a, "test_year": int(dates[a][:4]),
            "B_family": B["family"], "ms_rule": RULES[ms][1], "ms_fit_sr": float(fit_sr[ms]),
            "spa_p": p_judge, "mg_rule": mg_txt, "mg_evals": mg_evals, "K": K,
            "nets_computed": int(nets.shape[0]),
            "sr": sr, "zero": {"B": s1.sharpe(b0[a:b].tolist()),
                               "MS": s1.sharpe(z_nets[ms0, a:b].tolist())},
            "dates": dates[a:b], "b_net": bnet[a:b].round(9).tolist(),
            "diff": {"MS": (test[ms] - bnet[a:b]).round(7).tolist(),
                     "MG": (mgnet[a:b] - bnet[a:b]).round(7).tolist()},
            "_years": {int(y): v.tolist() for y, v in ys.items()}}


def pass2(args) -> dict:
    stem, cache_dir, cost, rule = args
    series, a, b, warm = _series(stem, cache_dir)
    close = np.array([v for _d, v in series], dtype=float)
    lr = np.zeros(len(close))
    lr[1:] = np.diff(np.log(close))
    ret = lr[warm:]
    P = primitives(close)[:, warm:]
    pos = rule_matrix(P)[rule]
    n = _rule_charge(pos, ret, cost)
    return {"stem": stem, "net": n[a:b].tolist()}


# ---------------------------------------------------------------------------
# the real panel
# ---------------------------------------------------------------------------
def real_measurement(cache_dir, run_on, seed, workers, resamples) -> dict:
    meta = pn.panel_meta(cache_dir, run_on)
    costs = {r["stem"]: r["cost"] for r in meta["panel"]}
    kinds = {r["stem"]: r["kind"] for r in meta["panel"]}
    jobs = [(r["stem"], cache_dir, r["cost"], seed, i, resamples)
            for i, r in enumerate(meta["panel"])]
    rows, skipped = [], []
    pooled: Dict[int, np.ndarray] = {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for out in ex.map(pass1, jobs, chunksize=1):
            if "skipped" in out:
                skipped.append(out)
                continue
            for y, v in out.pop("_years").items():
                arr = np.array(v)
                pooled[y] = pooled.get(y, 0) + arr
            rows.append(out)
    # MQ: calendar-causal pooled choice per series
    choice = {r["stem"]: mq_choice(pooled, r["test_year"]) for r in rows}
    jobs2 = [(r["stem"], cache_dir, costs[r["stem"]], choice[r["stem"]])
             for r in rows if choice[r["stem"]] >= 0]
    mq_net = {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for out in ex.map(pass2, jobs2, chunksize=2):
            mq_net[out["stem"]] = out["net"]
    fallback = []
    for r in rows:
        bnet = r.pop("b_net")
        if r["stem"] in mq_net:
            n = mq_net[r["stem"]]
            r["sr"]["MQ"] = s1.sharpe(n)
            r["diff"]["MQ"] = [round(x - y, 7) for x, y in zip(n, bnet)]
            r["mq_rule"] = RULES[choice[r["stem"]]][1]
        else:
            r["sr"]["MQ"] = r["sr"]["B"]
            r["diff"]["MQ"] = [0.0] * len(bnet)
            r["mq_rule"] = "fallback B (no earlier pooled year)"
            fallback.append(r["stem"])
    for r in rows:
        r["cost"] = {"sr": r["sr"]}
    saved = (pn.ARMS, pn.BAR_T)
    pn.ARMS, pn.BAR_T = ARMS, BAR_T
    try:
        primary = pn.summarise(rows, kinds, seed)
    finally:
        pn.ARMS, pn.BAR_T = saved
    exploratory = {k: ("EXPLORATORY - NOT EDGE: passes the uncorrected 1.645"
                       if primary[k]["t_adj"] >= EXPLORATORY_T else "below the uncorrected bar")
                   for k in ARMS}
    zero_d = [r["zero"]["MS"] - r["zero"]["B"] for r in rows]
    zero = pn.across(zero_d, primary["MS"]["rho"])
    return {"N": len(rows), "skipped": skipped, "K": K, "primary": primary,
            "exploratory_reading": exploratory, "judge_crosstab": crosstab(rows),
            "sensitivity_zero_cost_MS": {k: (round(v, 5) if isinstance(v, float) else v)
                                         for k, v in zero.items()},
            "mq_fallback": fallback, "trials": {
                "MS_per_series": K, "MQ_pooled": K,
                "MG_evaluations_total": sum(r["mg_evals"] for r in rows),
                "programme_arms": N_ARMS_PROGRAMME},
            "resamples": resamples,
            "per_series": {r["stem"]: {k: r[k] for k in (
                "B_family", "ms_rule", "ms_fit_sr", "spa_p", "mg_rule", "mg_evals",
                "mq_rule", "sr", "zero", "test_year", "fit_bars")} | {"kind": kinds[r["stem"]]}
                for r in rows}}


def crosstab(rows) -> dict:
    out = {}
    for lab, keep in (("SPA pass", lambda r: r["spa_p"] <= 0.05),
                      ("SPA fail", lambda r: r["spa_p"] > 0.05)):
        g = [r for r in rows if keep(r)]
        if not g:
            out[lab] = {"n": 0}
            continue
        d = [r["sr"]["MS"] - r["sr"]["B"] for r in g]
        over = [r["ms_fit_sr"] - r["sr"]["MS"] for r in g]
        out[lab] = {"n": len(g), "mean_d": s1._mean(d),
                    "se_d": (s1._sd(d) / math.sqrt(len(d))) if len(d) > 1 else None,
                    "mean_overstatement": s1._mean(over),
                    "share_test_sr_pos": sum(1 for r in g if r["sr"]["MS"] > 0) / len(g)}
    a, b = out.get("SPA pass", {}), out.get("SPA fail", {})
    if a.get("n", 0) > 1 and b.get("n", 0) > 1:
        out["pass_minus_fail"] = {"diff": a["mean_d"] - b["mean_d"],
                                  "se_iid": math.sqrt(a["se_d"] ** 2 + b["se_d"] ** 2),
                                  "caveat": "the split is not randomised"}
    return out


# ---------------------------------------------------------------------------
# worlds (the gate)
# ---------------------------------------------------------------------------
def world(rng: np.random.Generator, kind: str, bars: int = WORLD_BARS) -> np.ndarray:
    T = bars + WARMUP
    c = np.empty(T)
    c[0] = 100.0
    eps = rng.normal(0.0, 0.01, size=T)
    for t in range(1, T):
        drift = 0.0
        if kind == "E" and t - 1 >= 60:
            drift = 0.0015 if c[t - 1] / c[t - 61] - 1.0 > 0.0 else -0.0005
        c[t] = c[t - 1] * math.exp(drift + eps[t])
    return c


def _world_arrays(c, cost):
    lr = np.zeros(len(c))
    lr[1:] = np.diff(np.log(c))
    ret = lr[WARMUP:]
    P = primitives(c)[:, WARMUP:]
    pos = rule_matrix(P)
    return ret, P, pos, _rule_charge(pos, ret, cost)


def _spans(n):
    sp = s1.spans_of(n)
    return sp["fit"][1], sp["validate"][1]


def _one_world(args):
    kind, seed, spa = args
    rng = np.random.default_rng(seed)
    c = world(rng, kind)
    ret, P, pos, nets = _world_arrays(c, LOW_COST)
    a, b = _spans(len(ret))
    fit_sr = sharpe_rows(nets[:, :a])
    ms = int(np.argmax(fit_sr))
    out = {"kind": kind, "ms": ms, "contains_plant": PLANT_ID in (RULES[ms][2], RULES[ms][3]),
           "fit_sr": float(fit_sr[ms]), "test_sr": float(sharpe_rows(nets[ms, a:b][None])[0]),
           "nets_computed": int(nets.shape[0])}
    if spa:
        out["p_test"] = spa_p(nets[:, a:b], ms, fit_sr, None, WORLD_RESAMPLES)
        out["p_fit"] = spa_p(nets[:, :a], ms, fit_sr, None, WORLD_RESAMPLES)
    return out


def _binom_ok(k, n, p=0.05):
    return k / n <= p + 3 * math.sqrt(p * (1 - p) / n)


def k4_causal(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    c = world(rng, "E")
    ret, P, pos, nets = _world_arrays(c, LOW_COST)
    a, b = _spans(len(ret))
    t0 = a + (b - a) // 2
    c2 = c.copy()
    shock = np.exp(rng.normal(0, 0.02, size=len(c) - (WARMUP + t0 + 1)))
    c2[WARMUP + t0 + 1:] = c[WARMUP + t0] * np.cumprod(shock)
    ret2, P2, pos2, _n2 = _world_arrays(c2, LOW_COST)
    ms_same = bool(np.array_equal(pos[:, :t0 + 1], pos2[:, :t0 + 1]))
    g1, _e, _t = mg_positions(P, ret, LOW_COST, a, seed)
    g2, _e2, _t2 = mg_positions(P2, ret2, LOW_COST, a, seed)
    mg_same = bool(np.array_equal(g1[:t0 + 1], g2[:t0 + 1]))
    mq_same = k4_mq(seed)
    return {"ok": ms_same and mg_same and mq_same, "rules_through_t0": ms_same,
            "MG_through_t0": mg_same, "MQ_choice_unmoved": mq_same}


def k4_mq(seed: int) -> bool:
    """Two series: A dated from 2000, B from 2003 (252 bars a year). Replace every
    B return dated in or after A's first test year: A's MQ choice must not move."""
    rng = np.random.default_rng(seed + 7)

    def choice_for(cs, starts):
        pooled, test_year = {}, None
        for k, (c, y0) in enumerate(zip(cs, starts)):
            ret, _P, _pos, nets = _world_arrays(c, LOW_COST)
            a, _b = _spans(len(ret))
            years = y0 + np.arange(len(ret)) // 252
            for y, v in year_sums(nets[:, :a], ret[:a], years[:a]).items():
                pooled[y] = pooled.get(y, 0) + v
            if k == 0:
                test_year = int(years[a])
        return mq_choice(pooled, test_year), test_year
    cA = world(rng, "N", 2520)
    cB = world(rng, "N", 2520)
    first, ty = choice_for([cA, cB], [2000, 2003])
    cB2 = cB.copy()
    cut = WARMUP + max(ty - 2003, 0) * 252
    shock = np.exp(rng.normal(0.003, 0.03, size=len(cB) - cut))
    cB2[cut:] = cB[cut - 1] * np.cumprod(shock)
    second, _ty = choice_for([cA, cB2], [2000, 2003])
    return first == second


def k5_charge(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    c = world(rng, "N")
    ret, P, pos, nets = _world_arrays(c, LOW_COST)
    gross = _rule_charge(pos, ret, 0.0)
    prev = np.concatenate([np.zeros((pos.shape[0], 1)), pos[:, :-1]], axis=1)
    expect = gross - (LOW_COST / 2) * np.abs(pos - prev)
    ref = np.array(s1._charge(pos[5].tolist(), ret.tolist(), LOW_COST))
    err = max(float(np.abs(nets - expect).max()), float(np.abs(nets[5] - ref).max()))
    return {"ok": err <= 1e-12, "max_err": err}


def run_planted(seed: int, workers: int) -> dict:
    jobs = [("E", seed + i, False) for i in range(E_WORLDS)]
    jobs += [("N", seed + 10_000 + i, True) for i in range(N_WORLDS)]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(_one_world, jobs))
    E = [r for r in res if r["kind"] == "E"]
    N = [r for r in res if r["kind"] == "N"]
    k1 = sum(r["contains_plant"] for r in E) / len(E)
    over = [r["fit_sr"] - r["test_sr"] for r in N]
    t_over = s1._mean(over) / (s1._sd(over) / math.sqrt(len(over)))
    rej_t = sum(r["p_test"] <= 0.05 for r in N)
    rej_f = sum(r["p_fit"] <= 0.05 for r in N)
    inv = {
        "K1": {"ok": k1 >= 0.8, "share_contains_plant": k1, "worlds": len(E)},
        "K2": {"ok": s1._mean(over) > 0 and t_over >= 3, "mean_overstatement": s1._mean(over),
               "t": t_over},
        "K3": {"ok": _binom_ok(rej_t, len(N)), "pass_share_test": rej_t / len(N)},
        "K3b": {"ok": _binom_ok(rej_f, len(N)), "pass_share_fit": rej_f / len(N)},
        "K4": k4_causal(seed),
        "K5": k5_charge(seed),
        "K6": {"ok": all(r["nets_computed"] == K for r in res) and K == 2170, "K": K},
    }
    return {"invariants": inv, "green": all(v["ok"] for v in inv.values()),
            "worlds": {"E": len(E), "N": len(N)}}


# ---------------------------------------------------------------------------
# plants
# ---------------------------------------------------------------------------
def _plant_lookahead(close):
    c = np.asarray(close, dtype=float)
    return np.concatenate([c[1:], c[-1:]])


def _plant_uncounted(nets, cand, fit_sr):
    order = np.argsort(-fit_sr)
    other = int(order[1]) if int(order[0]) == cand else int(order[0])
    return {f"r{other}": nets[other].tolist()}


def _plant_cost_free(pos, ret, cost):
    prev = np.concatenate([np.zeros(pos.shape[:-1] + (1,)), pos[..., :-1]], axis=-1)
    return ret * prev


def _plant_calendar_leak(year, fit_years):
    return np.ones(len(fit_years), dtype=bool)


PLANTS = {"lookahead": ("_close_view", _plant_lookahead, "K4"),
          "uncounted": ("_spa_pool", _plant_uncounted, "K3b"),
          "cost-free": ("_rule_charge", _plant_cost_free, "K5"),
          "calendar-leak": ("_pool_years", _plant_calendar_leak, "K4")}


def run_plant(name: str, seed: int) -> dict:
    attr, fn, inv = PLANTS[name]
    mod = sys.modules[__name__]
    saved = getattr(mod, attr)
    setattr(mod, attr, fn)
    try:
        if inv == "K4":
            r = k4_causal(seed)
        elif inv == "K5":
            r = k5_charge(seed)
        else:
            res = [_one_world(("N", seed + 10_000 + i, True)) for i in range(N_WORLDS)]
            rej = sum(x["p_fit"] <= 0.05 for x in res)
            r = {"ok": _binom_ok(rej, len(res)), "pass_share_fit": rej / len(res),
                 "K3_under_plant": sum(x["p_test"] <= 0.05 for x in res) / len(res)}
    finally:
        setattr(mod, attr, saved)
    return {"plant": name, "invariant": inv, "result": r, "red": not r["ok"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--all-plants", action="store_true")
    for name in PLANTS:
        ap.add_argument(f"--plant-{name}", action="store_true")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--cache-dir")
    ap.add_argument("--run-on")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--resamples", type=int, default=REAL_RESAMPLES)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    payload = {"R24": R24, "seed": a.seed, "K": K, "workers": a.workers}
    code = 0
    chosen = [n for n in PLANTS if a.all_plants or getattr(a, "plant_" + n.replace("-", "_"))]
    if a.real:
        if not (a.cache_dir and a.run_on):
            ap.error("--real needs --cache-dir and --run-on")
        payload["run_on"] = a.run_on
        payload["real"] = real_measurement(a.cache_dir, a.run_on, a.seed, a.workers, a.resamples)
    elif chosen:
        payload["plants"] = [run_plant(n, a.seed) for n in chosen]
        code = 0 if all(p["red"] for p in payload["plants"]) else 1
    else:
        payload["planted"] = run_planted(a.seed, a.workers)
        code = 0 if payload["planted"]["green"] else 1
    text = json.dumps(payload, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    if a.real:
        r = payload["real"]
        print(json.dumps({k: r[k] for k in ("N", "primary", "exploratory_reading",
                                            "judge_crosstab", "trials")}, indent=1, default=str))
    else:
        print(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
