"""Decompose C vs C_FJ on the registered W_ORIG_F paths: the unit convention (additive venue units vs a compounded
fraction) against the judge's cadence and floors. Diagnostic, post-registration, labelled as such."""
import sys, statistics, json
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\scripts"); sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
import numpy as np
import mc_cl172_frozen_stop as m, mc_per_strategy_limits as psl, mc_cl172_retire_option as cl
res = {}
for world in ("W_ORIG_F", "W_REGIME"):
  for seed in m.SEEDS:
    names, dates, X, M, fit_sl, src_sl = m.setup(world)
    Xf, Xs, Mf, Ms = X[fit_sl], X[src_sl], M[fit_sl], M[src_sl]
    psl.RAW_FIT = psl.RAW[fit_sl]; dev = cl.dev_stats(Mf, psl.RAW[fit_sl])
    F = psl.fit(Xf, np.random.default_rng(seed)); own = np.asarray(F["own"], float)
    costs, _ = cl.all_in_costs(names, F["w"]); pr = [c["all_in_rt_bps"] for c in costs if c["all_in_rt_bps"] is not None]
    rt = np.array([c["all_in_rt_bps"] if c["all_in_rt_bps"] is not None else statistics.median(pr) for c in costs]); cb = rt / 1e4 * np.array([d["tpb"] for d in dev])
    R, Mw, types, death = m.build_world(world, Xs, Ms, F, cb, np.random.default_rng([seed, m.WORLDS.index(world)]), paths=m.PATHS)
    P, Hh, n = R.shape
    eq = np.exp(np.cumsum(R, axis=1)); dd = 1 - eq / np.maximum.accumulate(np.maximum(eq, 1.0), axis=1)
    cs = np.cumsum(R, axis=1); add = np.maximum.accumulate(np.maximum(cs, 0.0), axis=1) - cs
    def first(mask):
        a = np.argmax(mask, axis=1).astype(float); a[~mask.any(axis=1)] = np.inf; return a
    v = {"additive_daily": np.full((P, n), np.inf), "fraction_daily": np.full((P, n), np.inf), "fraction_judge": np.full((P, n), np.inf)}
    for j in range(n):
        if not np.isfinite(own[j]): continue
        v["additive_daily"][:, j] = first(add[:, :, j] >= own[j])
        v["fraction_daily"][:, j] = first(dd[:, :, j] > own[j])
        v["fraction_judge"][:, j] = m.frozen_fj_days(R[:, :, j], Mw[:, :, j], own[j])
    for k, a in v.items():
        r = res.setdefault(world, {}).setdefault(k, {"real": [], "broken": []})
        rm = types == "REAL"; bm = types == "BROKEN"
        r["real"].append(float(np.mean(a[rm] < Hh))); r["broken"].append(float(np.mean((a[bm] >= death[bm]) & (a[bm] < Hh))))
print(json.dumps(res, indent=1)); json.dump(res, open(sys.argv[1], "w"), indent=1)
