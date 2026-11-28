"""CL-766 (F06): measure the D1 reader's own size, read-only and seeded; prints, writes nothing.

  --leg f06   F06's REAL `d1_label_semantics`, unmodified, over seeds 1..N (300 worlds each): the
              COMPOSITION FWER per seed and pooled, and every slice p-value's rejection share at
              fixed levels (an exactly sized reader rejects at the level).
  --leg dep   CL-758's dependence world (`mc_cl758_dependence.world`, q 0.8) at rho 0, 0.5, 0.9:
              the per-slice size of the NAIVE pooled member-day reader against the per-date reader,
              on the same slices.

Run:  py -3.14 scripts/measure_cl766_reader_size.py --leg f06 --seeds 20
      py -3.14 scripts/measure_cl766_reader_size.py --leg dep --worlds 40
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_f06_trial_slots as f06  # noqa: E402

LEVELS = (0.1, 0.05, 0.01, 0.001, 3e-4, 1e-4)


def leg_f06(n_seeds: int) -> None:
    ps = []
    orig = f06._p_one_sided

    def rec(t, n):
        p = orig(t, n)
        ps.append(p)
        return p

    f06._p_one_sided = rec
    hits = 0
    try:
        for s in range(1, n_seeds + 1):
            r = f06.d1_label_semantics(s, f06.D1_SHARES, f06.D1_MEAN_RUN)
            hits += round(r["fwer"]["COMPOSITION"] * r["worlds"])
            print(s, {k: round(v, 4) for k, v in r["fwer"].items()}, flush=True)
    finally:
        f06._p_one_sided = orig
    w = n_seeds * f06.D1_WORLDS
    print(f"pooled COMPOSITION fwer {hits / w:.4f} over {w} worlds, se at 0.05 "
          f"{math.sqrt(0.05 * 0.95 / w):.4f}")
    n = len(ps)
    for a in LEVELS:
        k = sum(p <= a for p in ps)
        print(f"slice size at {a}: {k}/{n} = {k / n:.6f} (se {math.sqrt(a * (1 - a) / n):.6f})")


def leg_dep(worlds: int) -> None:
    import numpy as np
    import mc_cl758_dependence as d
    for rho in (0.0, 0.5, 0.9):
        rr = random.Random(766 + int(rho * 10))
        ng = np.random.default_rng(766 + int(rho * 10))
        naive, perdate = [], []
        for _w in range(worlds):
            PA, RA = d.world(rr, ng, 0.8, rho)
            for _k in range(d.TRIALS):
                end = rr.randrange(d.WINDOW, d.SERIES)
                pos, on = [], rr.random() < 0.5
                for _ in range(d.WINDOW):
                    if rr.random() < 0.05:
                        on = not on
                    pos.append(1.0 if on else -1.0)
                P = PA[:, end - d.WINDOW:end]
                R = RA[:, end - d.WINDOW:end] * np.array(pos)[None, :] / d.M
                for i in range(d.NS):
                    m = P == i
                    if m.sum() < d.MIN:
                        continue
                    sl = R[m]
                    naive.append(f06._p_one_sided(f06._t_stat(sl.tolist()), int(sl.size)))
                    y = (R * m).sum(0)[m.sum(0) > 0]
                    if y.size >= 2:
                        perdate.append(f06._p_one_sided(f06._t_stat(y.tolist()), int(y.size)))
        for name, ps in (("naive", naive), ("per-date", perdate)):
            arr = np.array(ps)
            row = "  ".join(f"{a}: {(arr <= a).mean():.5f} (se {math.sqrt(a * (1 - a) / arr.size):.5f})"
                            for a in (0.05, 0.01, 0.001))
            print(f"rho {rho} {name:8s} n={arr.size}  {row}", flush=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--leg", choices=("f06", "dep"), required=True)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--worlds", type=int, default=40)
    a = ap.parse_args(argv)
    if a.leg == "f06":
        leg_f06(a.seeds)
    else:
        leg_dep(a.worlds)
    return 0


if __name__ == "__main__":
    sys.exit(main())
