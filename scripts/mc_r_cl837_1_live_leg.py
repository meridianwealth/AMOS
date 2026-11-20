r"""R-CL837-1 step 4: which live-state tests a builder runs before landing (A, B, G; D as a plant).

The gate pre-registered in `research/R-CL837-1-live-leg-four-steps.md`, section "4. Step 4 —
pre-registration" (commit 102d089c). It prints to stdout only and writes no file.

    py -3.14 scripts/mc_r_cl837_1_live_leg.py [--seed N] [--landings 20000]

With no --seed it runs the three fixed seeds; --seed N adds the fresh seed (N must not be a
fixed one). Exit 0 when the plants behave (RED fails, GREEN twin passes), 1 otherwise. The
criteria K1-K4 for G are PRINTED per world and seed; they are the finding, not the exit code.

THE WORLD (grade E, a proxy of the estate's landings): every figure below is the
pre-registration's, with its basis there.
"""
from __future__ import annotations

import argparse
import itertools
import math
import sys

import numpy as np

R24 = {
    "red": [
        "A (no leg) fails K1 in every world-seed where B catches at least one code red (reach 0 below B's)",
        "D (B refusing on a THIS CHANGE label or an INCOMPLETE run) fails K4 in every world-seed",
    ],
    "green": [
        "G in the worlds with phi = 0 and tau = 0: false label share 0, reach >= B's, no refusal",
    ],
    "same_path": "one simulate() per world and seed; A, B, G and D read the same draws (common random numbers)",
    "seeds": {"fixed": [8371, 4402, 20261120], "fresh": "--seed N, not a fixed seed"},
}

PER_DAY = 250
FOCUSED_SHARE = 0.33
PC = (0.50, 0.60)
R_CODE = (0.0004, 0.002)
CLASSES = ((0.8, 0.15, 0.05), (0.5, 0.4, 0.1), (0.2, 0.7, 0.1))
PHI = (0.0, 0.001, 0.01, 0.05)
TAU = (0.0, 2.0)
FOC_FILES = ((1, 3, 10), (0.6, 0.3, 0.1))
CLO_FILES = ((1, 7, 20, 61), (0.5, 0.35, 0.10, 0.05))
P_MANIFEST = 1 / 1512
ALL_FILES = 67
NODES_PER_FILE = 2.8
EXPORT_S, PER_FILE_S = 80.0, 3.7
STORE_MEAN_S = 12 * 3600.0
GAP_S = 90.0
P_INCOMPLETE = 0.01
K2_BUDGET_S, K3_BOUND = 60.0, 0.10


def run_cost(files):
    return EXPORT_S + PER_FILE_S * files


def simulate(seed: int, n: int, pc: float, r: float, cls, phi: float, tau: float) -> dict:
    rng = np.random.default_rng(seed)
    u = rng.random(n)
    f_files = rng.choice(FOC_FILES[0], size=n, p=FOC_FILES[1])
    c_files = rng.choice(CLO_FILES[0], size=n, p=CLO_FILES[1])
    manifest = rng.random(n) < P_MANIFEST
    code = rng.random(n) < r
    klass = rng.choice(3, size=n, p=cls)                      # 0 F, 1 C, 2 O
    parent_flake = rng.random(n) < phi                        # the parent reading of a code red
    incomplete = rng.random(n) < P_INCOMPLETE

    holds_f = (u < FOCUSED_SHARE) | (code & (klass == 0))
    holds_c = (u < pc) | holds_f | (code & (klass == 1)) | manifest
    files_b = np.where(holds_f, f_files, 0)
    files_g = np.where(holds_c, np.maximum(c_files, files_b), 0)
    files_g = np.where(manifest, ALL_FILES, files_g)
    nodes_b = np.rint(files_b * NODES_PER_FILE).astype(int)
    nodes_g = np.maximum(np.rint(files_g * NODES_PER_FILE).astype(int), nodes_b)

    # flakes: B's nodes, and G's extra nodes, each red with phi in the reading with the change;
    # each such red is read again at the parent and is labelled THIS CHANGE when that reading is green
    k_b = rng.binomial(nodes_b, phi)
    k_x = rng.binomial(nodes_g - nodes_b, phi)
    fl_b = rng.binomial(k_b, 1 - phi)
    fl_x = rng.binomial(k_x, 1 - phi)

    # store reds: events at tau per day, one random live file each, exponential duration
    st_b = np.zeros(n, dtype=int)                              # store reds seen (both readings red)
    st_g = np.zeros(n, dtype=int)
    sfl_b = np.zeros(n, dtype=int)                             # store reds that end inside the gap
    sfl_g = np.zeros(n, dtype=int)
    if tau > 0:
        sec_per_landing = 86400.0 / PER_DAY
        n_ev = rng.poisson(tau * n / PER_DAY)
        starts = rng.uniform(0, n, size=n_ev)
        durs = rng.exponential(STORE_MEAN_S / sec_per_landing, size=n_ev)
        p_end_in_gap = 1 - math.exp(-GAP_S / STORE_MEAN_S)
        for s, d in zip(starts, durs):
            a, b = int(math.ceil(s)), min(n, int(math.ceil(s + d)))
            if a >= b:
                continue
            v = rng.random(b - a)
            e = rng.random(b - a) < p_end_in_gap
            hb = v < files_b[a:b] / ALL_FILES
            hg = v < files_g[a:b] / ALL_FILES
            st_b[a:b] += hb & ~e
            st_g[a:b] += hg & ~e
            sfl_b[a:b] += hb & e
            sfl_g[a:b] += hg & e

    code_this_b = code & (klass == 0) & ~parent_flake
    code_this_g = code & (klass <= 1) & ~parent_flake
    false_b = fl_b + sfl_b
    false_g = fl_b + fl_x + sfl_g
    red_b = (code & (klass == 0)) | (k_b > 0) | (st_b + sfl_b > 0)
    red_g = (code & (klass <= 1)) | (k_b + k_x > 0) | (st_g + sfl_g > 0)
    cost_b = np.where(holds_f, run_cost(files_b) * (1 + red_b), 0.0)
    cost_g = np.where(holds_c, run_cost(files_g) * (1 + red_g), 0.0)

    n_code = int(code.sum())

    def score(this_true, false, cost, refused):
        t, f = int(this_true.sum()), int(false.sum())
        return {"reach": (t / n_code) if n_code else 0.0, "caught": t, "cost": float(cost.mean()),
                "false_share": (f / (t + f)) if (t + f) else 0.0, "false": f, "refusals": int(refused)}

    d_refuse = (holds_f & incomplete) | (holds_f & ((code_this_b.astype(int) + false_b) > 0))
    return {"n_code": n_code,
            "A": score(np.zeros(n, bool), np.zeros(n, int), np.zeros(n), 0),
            "B": score(code_this_b, false_b, cost_b, 0),
            "G": score(code_this_g, false_g, cost_g, 0),
            "D": score(code_this_b, false_b, cost_b, d_refuse.sum())}


def wilson(k: int, m: int) -> str:
    if m == 0:
        return "n/a"
    z = 1.96
    p = k / m
    c = (p + z * z / (2 * m)) / (1 + z * z / m)
    h = z * math.sqrt(p * (1 - p) / m + z * z / (4 * m * m)) / (1 + z * z / m)
    return f"[{max(0.0, c - h):.3f}, {min(1.0, c + h):.3f}]"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--landings", type=int, default=20000)
    a = ap.parse_args()
    seeds = list(R24["seeds"]["fixed"])
    if a.seed is not None:
        if a.seed in seeds:
            print(f"--seed {a.seed} is a fixed seed; a fresh seed must differ")
            return 2
        seeds.append(a.seed)
    worlds = list(itertools.product(PC, R_CODE, range(len(CLASSES)), PHI, TAU))
    print(f"R-CL837-1 gate: {len(worlds)} worlds x seeds {seeds} x {a.landings} landings")
    fails = {k: [] for k in ("K1", "K2", "K3", "K4")}
    b_k3 = []
    plant_a = plant_d = green = True
    a_vacuous = 0
    for wi, (pc, r, ci, phi, tau) in enumerate(worlds):
        for si, seed in enumerate(seeds):
            res = simulate(seed * 1000 + wi, a.landings, pc, r, CLASSES[ci], phi, tau)
            B, G, A, D = res["B"], res["G"], res["A"], res["D"]
            tag = f"pc={pc} r={r} cls={CLASSES[ci]} phi={phi} tau={tau} seed={seed}"
            if not G["reach"] >= B["reach"]:
                fails["K1"].append(tag)
            if not G["cost"] <= K2_BUDGET_S:
                fails["K2"].append(tag)
            if not G["false_share"] <= K3_BOUND:
                fails["K3"].append((tag, G["false_share"], G["false"], G["caught"]))
            if G["refusals"]:
                fails["K4"].append(tag)
            if not B["false_share"] <= K3_BOUND:
                b_k3.append(tag)
            if B["caught"] > 0:
                plant_a &= not (A["reach"] >= B["reach"])
            else:
                a_vacuous += 1
            plant_d &= D["refusals"] > 0
            if phi == 0 and tau == 0:
                green &= G["false_share"] == 0 and G["reach"] >= B["reach"] and G["refusals"] == 0
            if si == 0:
                print(f"  {tag}: code reds {res['n_code']}; reach B {B['caught']}/{res['n_code']} "
                      f"{wilson(B['caught'], res['n_code'])} G {G['caught']}/{res['n_code']} "
                      f"{wilson(G['caught'], res['n_code'])}; cost B {B['cost']:.1f}s G {G['cost']:.1f}s; "
                      f"false share B {B['false_share']:.3f} G {G['false_share']:.3f} "
                      f"(G {G['false']} false / {G['caught']} true); D refusals {D['refusals']}")
    total = len(worlds) * len(seeds)
    print("\nCRITERIA FOR G (per world and seed, never pooled):")
    for k, v in fails.items():
        print(f"  {k}: {'HOLDS' if not v else 'FAILS'} in {total - len(v)} of {total}")
    worlds_k3 = sorted({(t[0].split(' seed=')[0]) for t in fails["K3"]})
    print(f"  K3 fails in {len(worlds_k3)} world(s): " + "; ".join(worlds_k3))
    print(f"  B fails K3 in {len(b_k3)} of {total}; worlds where G fails K3 and B does not: "
          f"{len({t[0] for t in fails['K3']} - set(b_k3))}")
    print("\nPLANTS:")
    print(f"  RED A fails K1 where B caught any: {'YES' if plant_a else 'NO'} "
          f"({a_vacuous} world-seed(s) where B caught none, not scored)")
    print(f"  RED D fails K4 everywhere: {'YES' if plant_d else 'NO'}")
    print(f"  GREEN G at phi=0, tau=0: {'YES' if green else 'NO'}")
    ok = plant_a and plant_d and green
    print(f"\nPLANTS {'BEHAVE' if ok else 'DO NOT BEHAVE'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
