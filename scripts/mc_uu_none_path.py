r"""Planted-control test of the UU finder's NONE PATH: can a hypothesis-free lead say "this structure is OUTSIDE
the eleven-shape vocabulary" (CL-34, CL-21; addendum 529's stated gap: "NONE is not yet a lead the finder can
issue").

    python scripts/mc_uu_none_path.py [--reps 20] [--workers 48] [--artifact artifacts/mc_uu_none_path.json]
    python scripts/mc_uu_none_path.py --plant shuffle      (NONE must read <= 5% + 3 SE on shuffled series)
    python scripts/mc_uu_none_path.py --plant drop-trend   (TREND removed from the vocabulary: AR1 must flip to NONE)

WHY (Hussain, 2026-10-07, CL-34 in the rulings sitting): "UU has to find shapes we dont currently screen or hunt
in so we can have a more diverse list of shapes and then strategies per shape. see if im right on this and then
put this in research and break testing to see if the ruling holds and helps our edge screener improve".

THE QUESTION. Addendum 529's finder answers Q1 (is this series' MEAN predictable beyond its own null) and names
the top feature CLUSTER. It cannot say NONE: a hidden 11-bar cycle was attributed to the lag cluster — the
nearest-neighbour filing that `shape_family_map.py` forbids by name ("wedging ... into the nearest family is the
74-collapse"). Two NONE rules are compared:

  A  RESIDUAL  project the series onto the IN-VOCABULARY clusters only (walk-forward, out of sample, ridge and a
               random forest averaged), then run the model-free battery (bicorrelation, Chow-Denning VR, Fisher g,
               permutation entropy; Westfall-Young min-p on shared residual-shuffle resamples) on the RESIDUAL.
               Structure left after every known shape has had its go = outside the vocabulary. This is BDS's
               own use (Brock et al. 1996: a specification test on a fitted model's residuals) and Hinich-
               Patterson's (pre-whiten, then test what is left).
  B  TOP-CLUSTER  the finder's clustered MDA: if its top cluster is not an in-vocabulary cluster, NONE.

THE VOCABULARY. The eleven shapes of `SHAPE_TO_FAMILY` (map version shape-family-map-1) that a single series'
own features can express: trend (TREND: lags, mom60), ma_cross and stretch (MA: distance from the 20/100 SMA),
oscillator_extreme (OSC: RSI-14), breakout (BRK: position in the 20/100-bar range), calendar (CAL: day of month,
day of week). NOT in it: VOL (inverse_volatility is a SIZING shape, not a mean predictor), PARTNER (no lead-lag
shape; ratio is a two-leg relative price), VOLUME, INTERACT. Chosen a priori from the map's own comments.

WORLDS (inherit `mc_uu_finder.world`, 3,300 bars on iid resamples of real returns; plus one new):
  null        NULL, GARCH, BOUNCE (structure that is not edge), REAL (block bootstrap)
  in-vocab    TREND, REVERT-OU, TOM, BREAKOUT, DOW, AR1 — the right lead is a shape, never NONE
  outside     CYCLE-11, VOL-COND, TWO-LAG, VOLUME-REV, SKEW-COND (new: the sign of the next mean follows the
              sign of the lagged 20-bar skewness — no feature in any cluster carries it) — the right lead is NONE
  limit       LEADLAG — outside, but a single-series residual test cannot see a partner's structure; reported apart

PLANTS (must go RED)
  shuffle     the series is shuffled first: the NONE rate (battery AND residual both fire) <= 5% + 3 SE pooled
  drop-trend  TREND is removed from the vocabulary: on AR1, NONE must take >= 80% of the battery's detections —
              proves rule A answers to the VOCABULARY, not to the world

DETERMINISM: one seed per (world, rep). Nothing reads the clock. K resamples 199 (p resolution 0.005).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scripts.mc_uu_finder as F  # noqa: E402

VOCAB_ALL = ("TREND", "MA", "OSC", "BRK", "CAL")
IN_VOCAB = ("TREND", "REVERT-OU", "TOM", "BREAKOUT", "DOW", "AR1")
OUTSIDE = ("CYCLE-11", "VOL-COND", "TWO-LAG", "VOLUME-REV", "SKEW-COND")
LIMIT = ("LEADLAG",)
NULLS = ("NULL", "GARCH", "BOUNCE", "REAL")
WORLDS = NULLS + IN_VOCAB + OUTSIDE + LIMIT
K = 199
_BASES = None


def _bases():
    global _BASES
    if _BASES is None:
        _BASES = F.ps._bases()
    return _BASES


def world(rng, bases, name):
    if name != "SKEW-COND":
        return F.world(rng, bases, name)
    base = bases[rng.integers(0, len(bases))]; sigma = float(base.std())
    r = rng.choice(base, F.N, replace=True); r = r / r.std() * sigma
    partner = rng.choice(bases[rng.integers(0, len(bases))], F.N, replace=True); partner = partner / partner.std() * sigma
    vol = np.exp(0.3 * rng.standard_normal(F.N))
    out = r.copy()
    for t in range(21, F.N):
        w = out[t - 20:t]; s = float(((w - w.mean()) ** 3).mean() / (w.std() ** 3 + 1e-12))
        out[t] = r[t] + 0.15 * sigma * np.sign(s)
    return out, partner, vol


def project_residual(r, partner, vol, vocab, seed, blocks=6, start=800):
    """Walk-forward OUT-OF-SAMPLE prediction of r_{t+1} from the in-vocabulary clusters only; the residual is what
    no known shape explained. Ridge and a random forest, averaged (the linear learner takes AR1, the tree takes
    the breakout's threshold). An empty vocabulary returns the demeaned series itself."""
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import Ridge
    X, names = F.features(r, partner, vol)
    y = np.concatenate([r[1:], [0.0]])[:-1]; X = X[:-1]
    cols = [names.index(f) for cl in vocab for f in F.CLUSTERS[cl]]
    n = len(y); edges = np.linspace(start, n, blocks + 1).astype(int)
    if not cols:
        e = y[start:]; return e - e.mean()
    Xv = X[:, cols]; pred = np.full(n, np.nan)
    for b in range(blocks):
        tr = slice(F.WARM, edges[b]); te = slice(edges[b], edges[b + 1])
        mu = Xv[tr].mean(0); sd = Xv[tr].std(0) + 1e-12
        p1 = Ridge(alpha=10.0).fit((Xv[tr] - mu) / sd, y[tr]).predict((Xv[te] - mu) / sd)
        p2 = RandomForestRegressor(n_estimators=60, max_depth=4, min_samples_leaf=40, max_features=0.6,
                                   random_state=seed + b, n_jobs=1).fit(Xv[tr], y[tr]).predict(Xv[te])
        pred[te] = 0.5 * (p1 + p2)
    e = y[start:] - pred[start:]
    return e - e.mean()


def residual_battery_p(e, rng, draws=K):
    """Four model-free statistics on the residual, one shared set of residual-shuffle resamples, Westfall-Young."""
    v = F.vol_path(e)
    def stats(a):
        x = (a - a.mean()) / F.vol_path(a)
        return np.array([F.bicorr_stat(x), F.mvr_stat(a), F.fisher_g_stat(a), F.neg_pe_stat(a)])
    obs = stats(e); null = np.empty((draws, 4))
    for i in range(draws):
        null[i] = stats(F.residual_shuffle(e, rng, v))
    p_obs = (1 + (null >= obs).sum(0)) / (draws + 1)
    ranks = (null[None, :, :] >= null[:, None, :]).sum(1); p_null = ranks / draws
    return float((1 + (p_null.min(1) <= p_obs.min()).sum()) / (draws + 1)), p_obs.tolist()


def run_cell(args):
    name, k, seed, plant = args
    bases = _bases()
    rng = np.random.default_rng([seed, WORLDS.index(name), k])
    r, partner, vol = world(rng, bases, name)
    if plant == "shuffle":
        perm = rng.permutation(F.N); r = r[perm]; vol = vol[perm]
    vocab = tuple(c for c in VOCAB_ALL if not (plant == "drop-trend" and c == "TREND"))
    _, pb = F.battery_p(r, partner, vol, rng, draws=K)
    e = project_residual(r, partner, vol, vocab, seed=int(rng.integers(0, 2 ** 31)))
    pr, pr_each = residual_battery_p(e, rng)
    r2, imp, top, spread, learner = F.attribute(r, partner, vol, rng)
    top_vocab = max((c for c in vocab), key=lambda c: imp[c])
    fired = pb <= 0.05
    lead_A = ("NONE" if pr <= 0.05 else top_vocab) if fired else "-"
    lead_B = ("NONE" if top not in vocab else top) if fired else "-"
    return {"world": name, "rep": k, "p_batt": pb, "p_resid": pr, "p_resid_each": pr_each, "sweep": F.sweep_p(r),
            "top": top, "top_vocab": top_vocab, "lead_A": lead_A, "lead_B": lead_B, "vocab": list(vocab)}


def score(rows):
    res = {}
    for w in WORLDS:
        R = [x for x in rows if x["world"] == w]
        if not R:
            continue
        det = [x for x in R if x["p_batt"] <= 0.05]
        exp = F.EXPECTED.get(w, set()) & set(VOCAB_ALL)
        d = {"n": len(R), "sweep": float(np.mean([x["sweep"] <= 0.05 for x in R])),
             "battery": len(det) / len(R),
             "sweep_or_battery": float(np.mean([(x["sweep"] <= 0.05) or (x["p_batt"] <= 0.05) for x in R]))}
        for rule in ("A", "B"):
            leads = [x["lead_" + rule] for x in det]
            d[f"none_{rule}"] = float(np.mean([l == "NONE" for l in leads])) if leads else None   # share of detections
            if w in OUTSIDE or w in LIMIT:
                d[f"correct_{rule}"] = d[f"none_{rule}"]
            elif w in IN_VOCAB:
                d[f"correct_{rule}"] = float(np.mean([l in exp for l in leads])) if leads else None
        res[w] = d
    return res


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--seed", type=int, default=20261007)
    ap.add_argument("--workers", type=int, default=48)
    ap.add_argument("--plant", choices=["shuffle", "drop-trend"], default=None)
    ap.add_argument("--worlds", default=None)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    worlds = [w.strip() for w in a.worlds.split(",")] if a.worlds else (["AR1"] if a.plant == "drop-trend" else list(WORLDS))
    jobs = [(w, k, a.seed, a.plant) for w in worlds for k in range(a.reps)]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        rows = list(ex.map(run_cell, jobs))
    res = score(rows)
    tag = f"  [PLANT {a.plant}]" if a.plant else ""
    print(f"UU NONE PATH — per world, {a.reps} reps, K={K}{tag}")
    print(f"{'world':11s}{'sweep':>7s}{'batt':>6s}{'sw|bt':>7s}{'NONE A':>8s}{'ok A':>6s}{'NONE B':>8s}{'ok B':>6s}")
    def pc(v):
        return f"{v*100:5.0f}%" if v is not None else "    — "
    for w, d in res.items():
        print(f"{w:11s}{pc(d['sweep']):>7s}{pc(d['battery']):>6s}{pc(d['sweep_or_battery']):>7s}{pc(d['none_A']):>8s}"
              f"{pc(d.get('correct_A')):>6s}{pc(d['none_B']):>8s}{pc(d.get('correct_B')):>6s}")
    payload = {"seed": a.seed, "reps": a.reps, "K": K, "plant": a.plant, "results": res, "vocab": list(VOCAB_ALL)}
    if a.plant == "shuffle":
        rate = float(np.mean([x["lead_A"] == "NONE" for x in rows])); n = len(rows)
        bar = 0.05 + 3 * math.sqrt(0.05 * 0.95 / n)
        verdict = "RED" if rate <= bar else "GREEN: FIX THE HARNESS"
        print(f"\nPLANT shuffle: NONE (rule A) on {n} shuffled cells {rate*100:.1f}% against {bar*100:.1f}% -> {verdict}")
        payload["plant_result"] = verdict.split(":")[0]; payload["plant_rate"] = rate
    if a.plant == "drop-trend":
        v = res["AR1"]["none_A"] or 0.0
        verdict = "RED" if v >= 0.8 else "GREEN: FIX THE HARNESS"
        print(f"\nPLANT drop-trend: AR1 detections filed NONE by rule A {v*100:.0f}% (bar 80%) -> {verdict}")
        payload["plant_result"] = verdict.split(":")[0]
    if a.plant is None:
        def pool(ws, key):
            v = [res[w][key] for w in ws if w in res and res[w].get(key) is not None]; return float(np.mean(v)) if v else None
        summ = {"outside_none_A": pool(OUTSIDE, "none_A"), "outside_none_B": pool(OUTSIDE, "none_B"),
                "invocab_false_none_A": pool(IN_VOCAB, "none_A"), "invocab_false_none_B": pool(IN_VOCAB, "none_B"),
                "null_any_lead": pool(NULLS[:3], "battery"),
                "recall_sweep_all_structured": pool(IN_VOCAB + OUTSIDE + LIMIT, "sweep"),
                "recall_sweep_or_battery": pool(IN_VOCAB + OUTSIDE + LIMIT, "sweep_or_battery"),
                "recall_sweep_outside": pool(OUTSIDE, "sweep"), "recall_sweep_or_battery_outside": pool(OUTSIDE, "sweep_or_battery")}
        payload["summary"] = summ
        print("\nSUMMARY " + json.dumps({k: (round(v, 3) if v is not None else None) for k, v in summ.items()}))
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        Path(a.artifact).with_suffix(".rows.jsonl").write_text("\n".join(json.dumps(x) for x in rows) + "\n", encoding="utf-8")
        print(f"artifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
