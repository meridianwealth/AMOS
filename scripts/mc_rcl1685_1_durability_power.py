"""R-CL1685-1 step 4 gate (F01 / CL-1685, session A12, 2026-12-24): is the durability comparison
informative at a judged cell's development length? Pre-registered in
research/R-CL1685-1-decay-root-four-steps.md section 4 (commit e9e489c05) before this file existed.
Prints to stdout; writes no file.

    py -3.14 scripts/mc_rcl1685_1_durability_power.py --seed <an unseen integer>
"""
from __future__ import annotations

import argparse
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE)]

from adaptive_apex.research import edge_decay as ED  # noqa: E402  (its own trend and contradicts_durability_claim)

R24 = {
    "red": ["CROWDABLE truth (edge falls linearly to 0.42 of itself) read against root structural-durable: "
            "the comparison must say contradicts (M3)"],
    "green": ["DURABLE truth (constant edge) read against root structural-durable: contradicts at most 0.20 (M2)",
              "M1: P(material | CROWDABLE) - P(material | DURABLE) >= 0.20"],
    "same_path": "edge_decay.trend(returns) and DecayTrend.contradicts_durability_claim(root), on the same drawn series",
    "seeds": {"fixed": [1685, 20261224], "fresh": "--seed <an unseen integer>, printed"},
}

FIXED = (1685, 20261224)
LENGTHS = (250, 750, 1500)
CELLS = 2000
SIGMA, MU0, KEEP = 0.01, 0.0004, 0.42
M1_MIN, M2_MAX, M3_MIN = 0.20, 0.20, 0.20


def series(rng: random.Random, n: int, world: str):
    out = []
    for t in range(n):
        mu = MU0 if world == "DURABLE" else MU0 * (1.0 - (1.0 - KEEP) * t / max(n - 1, 1))
        out.append(rng.gauss(mu, SIGMA))
    return out


def run(seed: int):
    """{(world, L): (P(material), P(contradicts True vs structural-durable))}"""
    rng = random.Random(seed)
    res = {}
    for L in LENGTHS:
        for world in ("DURABLE", "CROWDABLE"):
            mat = con = 0
            for _ in range(CELLS):
                t = ED.trend(series(rng, L, world))
                mat += bool(t.material)
                con += t.contradicts_durability_claim("structural-durable") is True
            res[(world, L)] = (mat / CELLS, con / CELLS)
    return res


def judge(res):
    out = {}
    for L in LENGTHS:
        m1 = res[("CROWDABLE", L)][0] - res[("DURABLE", L)][0]
        m2 = res[("DURABLE", L)][1]
        m3 = res[("CROWDABLE", L)][1] - m2
        out[L] = {"M1": (m1, m1 >= M1_MIN), "M2": (m2, m2 <= M2_MAX), "M3": (m3, m3 >= M3_MIN)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    a = ap.parse_args(argv)
    if a.seed in FIXED:
        ap.error(f"--seed {a.seed} is a fixed seed; give an unseen one")
    held = {L: True for L in LENGTHS}
    for seed in FIXED + (a.seed,):
        res = run(seed)
        print(f"seed {seed}{' (fresh)' if seed == a.seed else ''}")
        for (w, L), (m, c) in sorted(res.items(), key=lambda x: (x[0][1], x[0][0])):
            print(f"  L={L:5} {w:9} P(material)={m:.3f} P(contradicts|structural-durable)={c:.3f}")
        for L, ms in judge(res).items():
            line = "  ".join(f"{k} {v:+.3f} {'HOLDS' if ok else 'FAILS'}" for k, (v, ok) in ms.items())
            print(f"  L={L:5} {line}")
            held[L] &= all(ok for _, ok in ms.values())
    for L in LENGTHS:
        print(f"L={L}: {'INFORMATIVE (all criteria hold on all seeds)' if held[L] else 'UNDERPOWERED (a criterion fails)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
