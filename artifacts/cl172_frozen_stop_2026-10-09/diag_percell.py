"""Per-cell REAL false-retirement and BROKEN catch under (c), on the same W_ORIG_F / W_FAT / W_REGIME paths as the
registered parts (same seeds, same construction), skipping the expensive as-built stop-out (C does not use it)."""
import sys, json, statistics
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\scripts"); sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
import numpy as np
import mc_cl172_frozen_stop as m, mc_per_strategy_limits as psl, mc_cl172_retire_option as cl
out = {}
for world in ("W_ORIG_F", "W_FAT", "W_REGIME", "W_WEAK"):
    for seed in m.SEEDS:
        names, dates, X, M, fit_sl, src_sl = m.setup(world)
        Xf, Xs, Mf, Ms = X[fit_sl], X[src_sl], M[fit_sl], M[src_sl]
        psl.RAW_FIT = psl.RAW[fit_sl]
        dev = cl.dev_stats(Mf, psl.RAW[fit_sl])
        F = psl.fit(Xf, np.random.default_rng(seed))
        own = np.asarray(F["own"], float)
        costs, fx = cl.all_in_costs(names, F["w"])
        pr = [c["all_in_rt_bps"] for c in costs if c["all_in_rt_bps"] is not None]
        rt = np.array([c["all_in_rt_bps"] if c["all_in_rt_bps"] is not None else statistics.median(pr) for c in costs])
        cost_bar = rt / 1e4 * np.array([d["tpb"] for d in dev])
        R, Mw, types, death = m.build_world(world, Xs, Ms, F, cost_bar, np.random.default_rng([seed, m.WORLDS.index(world)]), paths=m.PATHS)
        isp = [c["all_in_rt_bps"] is not None for c in costs]
        tr = np.stack([cl.tr14_days(R[:, :, j], block=dev[j]["block"], dev_rho=dev[j]["dev_rho"], priced=isp[j]) for j in range(len(names))], axis=1)
        res = m.run_book2(R, F["w"], budgets=own * F["w"], rungs=False, retire=tr, death=death)
        a = res["acted"]
        for j, nm in enumerate(names):
            rm = types[:, j] == "REAL"; bm = types[:, j] == "BROKEN"
            d = out.setdefault(world, {}).setdefault(nm, {"dev_SR": float(psl.RAW[fit_sl][:, j].mean() / psl.RAW[fit_sl][:, j].std() * 252 ** .5), "limit": None if not np.isfinite(own[j]) else float(own[j]), "real_n": 0, "real_false": 0, "broken_n": 0, "broken_caught": 0})
            d["real_n"] += int(rm.sum()); d["real_false"] += int((a[rm, j] < m.H).sum())
            d["broken_n"] += int(bm.sum()); d["broken_caught"] += int(((a[bm, j] >= death[bm, j]) & (a[bm, j] < m.H)).sum())
for w_, cells in out.items():
    print(w_)
    for nm, d in cells.items():
        print(f"  {nm:32s} devSR {d['dev_SR']:+.2f} limit {d['limit'] if d['limit'] is None else round(d['limit'],3)}  REAL false {d['real_false']}/{d['real_n']} = {d['real_false']/max(1,d['real_n']):.3f}  BROKEN caught {d['broken_caught']}/{d['broken_n']} = {d['broken_caught']/max(1,d['broken_n']):.3f}")
json.dump(out, open(sys.argv[1], "w"), indent=1)
