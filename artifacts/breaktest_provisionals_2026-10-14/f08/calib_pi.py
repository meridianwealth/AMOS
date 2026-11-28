"""EXPLORATORY (not in the prereg): which pi reproduces the REAL judged-row rates (KC4 own-grid 18.2%, g1 0.68%)?"""
import sys, math, numpy as np
sys.path.insert(0, ".")
import sim
seed = 4242
for pi in (0.0, 0.02, 0.05, 0.10, 0.25):
    for sr in (0.5, 1.0):
        w = dict(sim.CENTRAL, pi=pi, sr=sr)
        rng = np.random.default_rng([seed, int(pi * 100), int(sr * 10)])
        judged = kc4 = g1m = g1s = 0
        for _ in range(1500):
            P, r, edge = sim.draw_cell(w, rng)
            dev = r[:, :, :sim.T_DEV]; held = r[:, sim.CAND, sim.T_DEV:]
            cd = dev[:, sim.CAND, :]
            reach = cd.mean(1) / cd.std(1, ddof=1) * math.sqrt(sim.T_DEV) > 0.5
            if not reach.any(): continue
            D = dev.reshape(P * sim.G, sim.T_DEV).T
            t, Z = sim.spa_core(D, sim.boot_counts(sim.T_DEV, rng))
            for j in np.where(reach)[0]:
                judged += 1
                kc4 += sim.p_global(t, Z, list(range(j * sim.G, j * sim.G + sim.G))) <= 0.05
                g1m += sim.g1_mintrl(held[j])
                h = held[j]; g1s += h.mean() / h.std(ddof=1) * math.sqrt(len(h)) > 2.3263
        print(f"pi={pi} sr={sr} judged={judged} kc4={kc4/judged:.3f} g1_mintrl={g1m/judged:.3f} g1_strict={g1s/judged:.3f}", flush=True)
