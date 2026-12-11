"""MC gate for R-CL1403-1 (F322 / CL-1403): the index order against a reserved class floor.

Pre-registered in research/R-CL1403-1-index-order-no-floor.md section 4 (commit 035269d9),
before this file existed. Implements that section exactly; nothing here is tuned.

    py -3.14 scripts/mc_r_cl1403_1_floor.py

Exit 0 GREEN, 2 AMBER, 1 RED (section 4's decision). Deterministic: seeded, no clock.
"""
from __future__ import annotations

import math
import random
import sys

R24 = {
    "red": ["D (focus, then every other row by vol): V_D < V_A in >= 95% of unbiased worlds (the shipped cut, planted)"],
    "green": ["A (focus, then every other patch by index): mean(V_A - V_B) > 0, 95% interval above 0, unbiased worlds (the carrier)"],
    "same_path": "one world per draw, every cut applied to that same world",
    "seeds": {"fixed": [1403], "fresh": [20261211]},
}
SEEDS = (1403, 20261211)
CLASSES = ("equity", "crypto", "forex", "commodity")
PATCHES_PER_CLASS = 10      # chosen a priori (section 4)
MAX_INSTRUMENTS = 8         # chosen a priori
SIGMA = 0.15                # chosen a priori: index noise
BETAS = (0.0, -0.3)         # chosen a priori: forex bias, 0 decides, -0.3 reported
TOP_K = 8                   # the live focus size
TABLE = 60                  # chosen a priori: the cut, scaled so it binds
FLOOR = 5                   # 10 of 120 scaled to 60, per class (forex, commodity)
WORLDS = 5000


def world(rng, beta):
    patches = []
    for cls in CLASSES:
        for k in range(PATCHES_PER_CLASS):
            v = rng.random()
            x = v + rng.gauss(0.0, SIGMA) + (beta if cls == "forex" else 0.0)
            hi, lo = (0.08, 0.04) if cls == "crypto" else (0.02, 0.002)
            vols = [rng.uniform(lo, hi) for _ in range(rng.randint(1, MAX_INSTRUMENTS))]
            patches.append({"id": f"{cls}{k}", "cls": cls, "v": v, "x": x, "vols": vols})
    return patches


def rows_of(p):
    return [(p, vol) for vol in sorted(p["vols"], reverse=True)]


def cut_a(patches):
    by_x = sorted(patches, key=lambda p: (-p["x"], p["id"]))
    return [r for p in by_x for r in rows_of(p)][:TABLE]


def cut_d(patches):
    by_x = sorted(patches, key=lambda p: (-p["x"], p["id"]))
    focus = by_x[:TOP_K]
    head = [r for p in focus for r in rows_of(p)]
    rest = sorted((r for p in by_x[TOP_K:] for r in rows_of(p)), key=lambda r: -r[1])
    return (head + rest)[:TABLE]


def cut_b(patches):
    a = cut_a(patches)
    focus_ids = {p["id"] for p in sorted(patches, key=lambda p: (-p["x"], p["id"]))[:TOP_K]}
    keys = {(r[0]["id"], r[1]) for r in a}
    admit = []
    for cls in ("forex", "commodity"):
        cands = [r for p in sorted((p for p in patches if p["cls"] == cls),
                                   key=lambda p: (-p["x"], p["id"]))
                 for r in rows_of(p)]
        have = sum(1 for r in a if r[0]["cls"] == cls)
        need = max(0, FLOOR - have)
        admit += [r for r in cands if (r[0]["id"], r[1]) not in keys][:need]
    if not admit:
        return a
    out = list(a)
    for r in admit:
        for j in range(len(out) - 1, -1, -1):
            victim = out[j]
            if victim[0]["id"] in focus_ids or victim[0]["cls"] in ("forex", "commodity"):
                continue
            out[j] = r
            break
    return out


def value(rows):
    return sum(r[0]["v"] for r in rows) / len(rows)


def run(seed):
    rng = random.Random(seed)
    res = {}
    for beta in BETAS:
        d_lt_a, diffs, b_wins = 0, [], 0
        for _ in range(WORLDS):
            ps = world(rng, beta)
            va, vb, vd = value(cut_a(ps)), value(cut_b(ps)), value(cut_d(ps))
            d_lt_a += vd < va
            diffs.append(va - vb)
            b_wins += vb > va
        m = sum(diffs) / len(diffs)
        sd = math.sqrt(sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1))
        se = sd / math.sqrt(len(diffs))
        res[beta] = {"d_lt_a": d_lt_a / WORLDS, "mean": m, "lo": m - 1.96 * se,
                     "hi": m + 1.96 * se, "b_wins": b_wins / WORLDS}
    return res


def main() -> int:
    p0_all = p1_all = True
    for seed in SEEDS:
        res = run(seed)
        print(f"== seed {seed} ({'fixed' if seed == 1403 else 'fresh'}), {WORLDS} worlds per beta")
        for beta, r in res.items():
            print(f"  beta {beta:+.1f}  share V_D < V_A {r['d_lt_a']:.4f}  mean(V_A - V_B) {r['mean']:+.5f} "
                  f"[{r['lo']:+.5f}, {r['hi']:+.5f}]  share B beats A {r['b_wins']:.4f}")
        p0 = res[0.0]["d_lt_a"] >= 0.95
        p1 = res[0.0]["lo"] > 0.0
        print(f"  P0 {'HOLD' if p0 else 'FAIL'} (V_D < V_A in >= 95% of unbiased worlds)")
        print(f"  P1 {'HOLD' if p1 else 'FAIL'} (mean(V_A - V_B) > 0, interval above 0, unbiased)")
        r2 = res[-0.3]
        print(f"  P2 reported: forex biased -0.3, mean(V_A - V_B) {r2['mean']:+.5f} "
              f"[{r2['lo']:+.5f}, {r2['hi']:+.5f}], B beats A in {r2['b_wins']:.4f} of worlds")
        p0_all &= p0
        p1_all &= p1
    if not p1_all:
        print("VERDICT RED: P1 failed; the recommendation is withdrawn, the ask goes neutral")
        return 1
    if not p0_all:
        print("VERDICT AMBER: P1 holds, P0 failed; the recommendation stands on steps 1 to 3 alone")
        return 2
    print("VERDICT GREEN: P0 and P1 hold on both seeds; CONFIRM R-CL1403-1 (option A)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
