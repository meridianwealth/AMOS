r"""MC gate and PANEL measurement for CL-1565 simulation 4: a META-LABELLING trade
filter on the best single family. Pre-registered in
`research/R-CL1565-4-meta-label-prereg.md` (630e73d75), committed BEFORE this
script was written.

    py -3.14 scripts/mc_cl1565_meta_label.py                     # planted worlds: K1-K5
    py -3.14 scripts/mc_cl1565_meta_label.py --all-plants        # plants
    py -3.14 scripts/mc_cl1565_meta_label.py --real --cache-dir <live cache> --run-on 2026-12-23 \
        --out artifacts/cl1565_sim4/real_2026-12-23.json

RESEARCH ONLY. Panel, spans (holdout NEVER read), costs and the across-panel
statistic are `mc_cl1565_panel`'s, imported.

ARMS: B (primary, unfiltered); ML (logistic L2, C 1.0); MRF (random forest,
100 trees, depth 3, leaf 20); MP (ML on permuted labels: the no-edge control).
An EPISODE is a run of B's position 1 entered at e, last held at x; its label is
1 if sum(ret[e+1..x+1]) - cost > 0, known at the close of x+1. A refit at s
trains only on episodes with x+1 <= s-1 (`_label_known`). Fewer than 30 known
episodes or one class: take every bet.

R1 PROVENANCE: 0.5, 30, 250, C 1.0 and the RF settings chosen a priori (prereg
§2); 2.81 = Bonferroni 0.05/10 programme arms; worlds, 0.3 anti-edge, counts and
2.5 bps as prereg §4 (a priori, sims 1-3's settings).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from typing import Dict, List, Sequence

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.mc_cl1565_weighted_ensemble as s1           # noqa: E402
import scripts.mc_cl1565_regime_selection as s3            # noqa: E402
import scripts.mc_cl1565_panel as pn                       # noqa: E402

R24 = {
    "red": [
        "--plant-lookahead-labels: a refit at s trains on every episode that has "
        "STARTED before s, its label read from returns not yet seen. K4 RED.",
        "--plant-cost-free: the filtered arms are charged nothing. K5 RED.",
        "--plant-label-free: the label ignores cost (reported, not gated).",
    ],
    "green": ["the same worlds, the same seed, no flag: K1-K5 OK, exit 0."],
    "same_path": ("`_label_known` names the last bar whose label a refit at s may "
                  "read; `_meta_charge` charges a filtered arm; `_label_cost` the "
                  "cost inside a label. A plant rebinds one, restored in finally."),
    "seeds": {"fixed": [20261223], "fresh": "--seed, run on the day"},
}

SEED = 20261223
THRESH = 0.5
MIN_EPISODES = 30
REFIT = 250
VOL_WIN = 60
LAGS = 5
FILTERS = ("ML", "MRF", "MP")
TRIALS = ("ML", "MRF")
BAR_T = 2.81
LOW_COST = 2.5e-4
ANTI = 0.3
C_WORLDS, P_WORLDS, N_WORLDS = 30, 30, 150
BARS = 3000


# ---------------------------------------------------------------------------
# plant seams
# ---------------------------------------------------------------------------
def _label_known(s: int) -> int:
    return s - 1


def _meta_charge(pos, ret, cost):
    return s1._charge(pos, ret, cost)


def _label_cost(cost: float) -> float:
    return cost


# ---------------------------------------------------------------------------
# episodes, features, the filter
# ---------------------------------------------------------------------------
def episodes(bpos: Sequence[float]) -> List[tuple]:
    out, n, t = [], len(bpos), 0
    while t < n:
        if bpos[t] > 0 and (t == 0 or bpos[t - 1] <= 0):
            x = t
            while x + 1 < n and bpos[x + 1] > 0:
                x += 1
            out.append((t, x))
            t = x + 1
        else:
            t += 1
    return out


def features(fam_pos: Sequence[Sequence[float]], ret: Sequence[float]) -> np.ndarray:
    n = len(ret)
    F = np.array(fam_pos, dtype=float).T
    r = np.array(ret, dtype=float)
    sd = np.zeros(n)
    for t in range(n):
        lo = max(0, t - VOL_WIN + 1)
        if t - lo + 1 >= 20:
            sd[t] = r[lo:t + 1].std(ddof=1)
    lags = np.zeros((n, LAGS))
    for k in range(LAGS):
        for t in range(k, n):
            if sd[t] > 0:
                lags[t, k] = r[t - k] / sd[t]
    # bars without a 20-bar sd get 0, a constant: a fill from the series' own
    # median would read the future (K4)
    lv = np.where(sd > 0, np.log(np.where(sd > 0, sd, 1.0)), 0.0)
    return np.hstack([F, lags, lv[:, None]])


def _model(arm: str, seed: int):
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier
    if arm == "MRF":
        return RandomForestClassifier(n_estimators=100, max_depth=3, min_samples_leaf=20,
                                      random_state=seed % 2 ** 32, n_jobs=1)
    return LogisticRegression(C=1.0, max_iter=2000)  # L2 is the default


def filtered(bpos, X, ret, cost, start, arm, seed) -> List[float]:
    """Positions of a filtered arm: B's where its episode is taken, else 0.
    Episodes entered before `start` are taken (the fit span is B's own)."""
    n = len(ret)
    eps = episodes(bpos)
    lc = _label_cost(cost)
    lab = []
    for e, x in eps:
        net = sum(ret[e + 1:min(n, x + 2)]) - lc
        lab.append(1 if net > 0 else 0)
    prng = random.Random(seed)
    pos = [float(p) for p in bpos]
    model, fitted_at, scale = None, None, None
    for (e, x), _ in zip(eps, lab):
        if e < start:
            continue
        s_fit = start + ((e - start) // REFIT) * REFIT
        if fitted_at != s_fit:
            fitted_at = s_fit
            hi = _label_known(s_fit)
            idx = [i for i, (ee, xx) in enumerate(eps) if min(n - 1, xx + 1) <= hi]
            y = [lab[i] for i in idx]
            if arm == "MP":
                prng.shuffle(y)
            model = None
            if len(idx) >= MIN_EPISODES and len(set(y)) == 2:
                Xt = X[[eps[i][0] for i in idx]]
                mu, sd = Xt.mean(0), Xt.std(0)
                sd[sd == 0] = 1.0
                scale = (mu, sd)
                model = _model(arm, seed)
                model.fit((Xt - mu) / sd, y)
        if model is None:
            continue
        p = model.predict_proba(((X[e] - scale[0]) / scale[1])[None, :])[0, 1]
        if p <= THRESH:
            for t in range(e, x + 1):
                pos[t] = 0.0
    return pos


def arms(fam_pos, ret, cost, fit, seed) -> Dict[str, List[float]]:
    nets = s1.family_nets(fam_pos, ret, cost)
    a, b = fit
    fit_sr = [s1.sharpe(r[a:b]) for r in nets]
    best = max(range(len(fam_pos)), key=lambda i: (fit_sr[i], -i))
    bpos = [float(p) for p in fam_pos[best]]
    X = features(fam_pos, ret)
    out = {"B": bpos, "_best": best}
    for arm in FILTERS:
        out[arm] = filtered(bpos, X, ret, cost, b, arm, seed)
    return out


def nets_of(pos, ret, cost):
    return {k: (s1._charge(v, ret, cost) if k == "B" else _meta_charge(v, ret, cost))
            for k, v in pos.items() if not k.startswith("_")}


# ---------------------------------------------------------------------------
# planted worlds
# ---------------------------------------------------------------------------
def world(rng: random.Random, kind: str, bars: int = BARS):
    lat = [s1._latent(rng, bars) for _ in range(s1.N_FAM)]
    fam_pos = [[1 if lat[i][t] + s1.READ_NOISE * rng.gauss(0, 1) > 0 else 0 for t in range(bars)]
               for i in range(s1.N_FAM)]
    vol, cur = [], (rng.random() < 0.5)
    for _ in range(bars):
        if rng.random() < 1.0 / s3.MEAN_BLOCK:
            cur = not cur
        vol.append(cur)
    ret = []
    for t in range(bars):
        sd = s3.SD_VOL if vol[t] else s3.SD_CALM
        mu = s1.MU * sd / s1.SD
        d = 0.0
        if t > 0 and kind == "C":
            d = (-ANTI * lat[0][t - 1]) if vol[t] else lat[0][t - 1]
        elif t > 0 and kind == "P":
            d = lat[0][t - 1]
        ret.append(mu * d + sd * rng.gauss(0, 1))
    return fam_pos, ret


def _one_world(args):
    kind, wseed = args
    rng = random.Random(wseed)
    fam_pos, ret = world(rng, kind)
    sp = s1.spans_of(len(ret))
    fit = (0, sp["fit"][1])
    test = (sp["fit"][1], sp["validate"][1])
    pos = arms(fam_pos, ret, LOW_COST, fit, wseed)
    nets = nets_of(pos, ret, LOW_COST)
    a, b = test
    sr = {k: s1.sharpe(v[a:b]) for k, v in nets.items()}
    d = [x - y for x, y in zip(nets["ML"][a:b], nets["B"][a:b])]
    m = sum(d) / len(d)
    sdv = math.sqrt(sum((v - m) ** 2 for v in d) / (len(d) - 1)) if len(d) > 1 else 0.0
    t1 = m / (sdv / math.sqrt(len(d))) if sdv > 0 else 0.0
    return {"kind": kind, "sr": sr, "t_ml_b": t1}


def k4_causal(seed: int) -> dict:
    rng = random.Random(seed)
    bad = 0
    for kind in ("C", "P", "N"):
        fam_pos, ret = world(rng, kind, bars=1500)
        sp = s1.spans_of(len(ret))
        fit = (0, sp["fit"][1])
        p0 = arms(fam_pos, ret, LOW_COST, fit, seed)
        t0 = sp["fit"][1] + 300
        ret2 = ret[:t0 + 1] + [rng.gauss(0, 0.02) for _ in range(len(ret) - t0 - 1)]
        p1 = arms(fam_pos, ret2, LOW_COST, fit, seed)
        for k in FILTERS:
            if p0[k][:t0 + 1] != p1[k][:t0 + 1]:
                bad += 1
    return {"ok": bad == 0, "arms_moved": bad}


def k5_charge(seed: int) -> dict:
    rng = random.Random(seed + 1)
    fam_pos, ret = world(rng, "C", bars=1500)
    sp = s1.spans_of(len(ret))
    pos = arms(fam_pos, ret, LOW_COST, (0, sp["fit"][1]), seed)
    nets = nets_of(pos, ret, LOW_COST)
    worst = 0.0
    for k in FILTERS:
        held, gross, turn = 0.0, 0.0, 0.0
        for r, p in zip(ret, pos[k]):
            gross += r * held
            turn += abs(p - held)
            held = p
        worst = max(worst, abs(sum(nets[k]) - (gross - LOW_COST / 2 * turn)))
    return {"ok": worst < 1e-12, "max_abs_gap": worst}


def run_planted(seed: int, workers: int) -> dict:
    jobs = ([("C", seed * 1000 + i) for i in range(C_WORLDS)]
            + [("P", seed * 1000 + 100 + i) for i in range(P_WORLDS)]
            + [("N", seed * 1000 + 300 + i) for i in range(N_WORLDS)])
    with ProcessPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(_one_world, jobs, chunksize=2))

    def paired(kind, arm):
        d = [r["sr"][arm] - r["sr"]["B"] for r in res if r["kind"] == kind]
        return s1.paired(d)
    c, p = paired("C", "ML"), paired("P", "ML")
    nrej = sum(1 for r in res if r["kind"] == "N" and r["t_ml_b"] >= 1.645)
    bar = 0.05 + 3 * math.sqrt(0.05 * 0.95 / N_WORLDS)
    out = {
        "K1": {"ok": p["mean"] > -p["se"], "P_ML_minus_B": p},
        "K2": {"ok": c["t"] >= 2.0, "C_ML_minus_B": c, "C_MRF_minus_B": paired("C", "MRF"),
               "C_MP_minus_B": paired("C", "MP")},
        "K3": {"ok": nrej / N_WORLDS <= bar, "rate": nrej / N_WORLDS, "bar": round(bar, 4)},
        "K4": k4_causal(seed),
        "K5": k5_charge(seed),
    }
    out["green"] = all(v["ok"] for v in out.values())
    return out


def _plant_lookahead(s):
    return 10 ** 9


def _plant_cost_free(pos, ret, cost):
    return s1._charge(pos, ret, 0.0)


def _plant_label_free(cost):
    return 0.0


PLANTS = {"lookahead-labels": ("_label_known", _plant_lookahead, "K4"),
          "cost-free": ("_meta_charge", _plant_cost_free, "K5"),
          "label-free": ("_label_cost", _plant_label_free, None)}


def run_plant(name: str, seed: int) -> dict:
    attr, fn, key = PLANTS[name]
    mod = sys.modules[__name__]
    saved = getattr(mod, attr)
    setattr(mod, attr, fn)
    try:
        if key == "K4":
            g = k4_causal(seed)
        elif key == "K5":
            g = k5_charge(seed)
        else:
            return {"plant": name, "gated": False, "C_world": _one_world(("C", seed * 1000))}
    finally:
        setattr(mod, attr, saved)
    return {"plant": name, "expects": key, "result": g, "red": not g["ok"]}


# ---------------------------------------------------------------------------
# the panel
# ---------------------------------------------------------------------------
def one_series(args) -> dict:
    stem, cache_dir, cost, seed = args
    import scripts.mc_fit_arms as mfa
    import scripts.run_specifications as rs
    from scripts.loop_background import EFFECTS
    from adaptive_apex.research import holdout as ho
    full = mfa._cached_series(stem, cache_dir)
    n_all = len(full) - rs.WARMUP
    dev = ho.boundary_for_dated([None] * n_all).index
    a, b = pn._test_span(dev, n_all)
    series = full[:rs.WARMUP + b]
    del full
    n = len(series)
    dates = [series[i][0] for i in range(rs.WARMUP, n)]
    ret = [math.log(series[i][1] / series[i - 1][1]) for i in range(rs.WARMUP, n)]
    fam_pos = []
    for _family, rule in EFFECTS:
        _g, cand = rs.GRIDS[rule]
        fn = rs.SINGLE[rule]
        pos, p = [], 0
        try:
            for i in range(rs.WARMUP, n):
                p = fn(series, i, cand, p)
                pos.append(p)
        except Exception:                           # noqa: BLE001
            continue
        fam_pos.append(pos)
    if len(fam_pos) < 2:
        return {"stem": stem, "skipped": f"{len(fam_pos)} families"}
    fit = (0, a)
    pos = arms(fam_pos, ret, cost, fit, seed)
    nets = nets_of(pos, ret, cost)
    sr = {k: round(s1.sharpe(v[a:b]), 5) for k, v in nets.items()}
    eps = [e for e in episodes(pos["B"]) if a <= e[0] < b]
    taken = {k: sum(1 for e, x in eps if pos[k][e] > 0) for k in FILTERS}
    return {"stem": stem, "cost": {"sr": sr}, "episodes_test": len(eps), "taken": taken,
            "dates": dates[a:b],
            "diff": {k: [round(x - y, 7) for x, y in zip(nets[k][a:b], nets["B"][a:b])]
                     for k in FILTERS}}


def real_measurement(cache_dir, run_on, seed, workers) -> dict:
    meta = pn.panel_meta(cache_dir, run_on)
    jobs = [(r["stem"], cache_dir, r["cost"], seed) for r in meta["panel"]]
    rows, skipped = [], []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for out in ex.map(one_series, jobs, chunksize=2):
            (skipped if "skipped" in out else rows).append(out)
    kinds = {r["stem"]: r["kind"] for r in meta["panel"]}
    saved_arms, saved_bar = pn.ARMS, pn.BAR_T
    pn.ARMS, pn.BAR_T = FILTERS, BAR_T
    try:
        primary = pn.summarise(rows, kinds, seed)
    finally:
        pn.ARMS, pn.BAR_T = saved_arms, saved_bar
    # ML/MRF minus the no-edge control MP, with MP's rho (conservative choice named)
    vs_mp = {}
    for k in TRIALS:
        d = [r["cost"]["sr"][k] - r["cost"]["sr"]["MP"] for r in rows]
        acr = pn.across(d, max(primary[k]["rho"], primary["MP"]["rho"]))
        vs_mp[k] = {kk: round(vv, 5) if isinstance(vv, float) else vv for kk, vv in acr.items()}
    readings = {}
    for k in TRIALS:
        r = primary[k]["reading"]
        if r == "ADDS EDGE" and vs_mp[k]["t_adj"] < BAR_T:
            r = "INCONCLUSIVE (beats B, not the no-edge control)"
        readings[k] = r
    return {"N": len(rows), "skipped": skipped, "primary": primary, "vs_MP": vs_mp,
            "readings": readings, "panel_medians": meta["medians"],
            "per_series": {r["stem"]: {"kind": kinds[r["stem"]], "sr": r["cost"]["sr"],
                                       "episodes_test": r["episodes_test"], "taken": r["taken"]}
                           for r in rows}}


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
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    payload = {"R24": R24, "seed": a.seed}
    code = 0
    chosen = [n for n in PLANTS if a.all_plants or getattr(a, "plant_" + n.replace("-", "_"))]
    if a.real:
        if not (a.cache_dir and a.run_on):
            ap.error("--real needs --cache-dir and --run-on")
        payload["real"] = real_measurement(a.cache_dir, a.run_on, a.seed, a.workers)
    elif chosen:
        payload["plants"] = [run_plant(n, a.seed) for n in chosen]
        code = 0 if all(p.get("red", True) for p in payload["plants"]) else 1
    else:
        payload["planted"] = run_planted(a.seed, a.workers)
        code = 0 if payload["planted"]["green"] else 1
    text = json.dumps(payload, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    if a.real:
        r = payload["real"]
        print(json.dumps({"N": r["N"], "primary": r["primary"], "vs_MP": r["vs_MP"],
                          "readings": r["readings"]}, indent=1, default=str))
    else:
        print(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
