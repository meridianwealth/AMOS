"""R-CL1102-1's gate (F68 / CL-1102, session A2): in what unit condition (d) reads "25% of the dial".

Pre-registered at the commit before this one: research/R-CL1102-1-d-limit-units.md section 5. Runs the
SHIPPED `promotion_judge.shortfall_ci_gate` (empirical-Bernstein width on a declared range, R-CL1086-2)
unchanged, under two arms: D0 passed the round-trip dial 2d (limit 0.5 d) and D1 passed the per-fill dial
d (limit 0.25 d), d = 1. Re-asked after every fill from n = 30 to H = 480; stops at the first `met`.

Usage: py -3.14 scripts/mc_cl1102_d_limit_units.py --seed N [--paths 500] [--out PATH]
No clock (S8); seeded `random.Random` only.
"""
from __future__ import annotations

import argparse
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from adaptive_apex.testing.promotion_judge import shortfall_ci_gate  # noqa: E402

R24 = {"plants": ["P-D0: the shipped gate passed the round-trip dial gives limit / d = 0.5, not the ruled 0.25",
                  "P-OUT: one fill above the declared range R is refused (met False at every n), never clipped"],
       "twin": "the shipped gate passed the per-fill dial gives limit / d = 0.25",
       "red": ["P-D0 limit / d != 0.25", "P-OUT never met"],
       "green": ["K1: MISS(D1) <= 0.05 in every world",
                 "K2: STOP(D1) >= 0.95 in every world with s <= 0.5"],
       "same_path": "both arms read the same fills of each path, through the same shipped gate",
       "seeds": {"fixed": [1102, 20261222], "fresh": "passed as --seed, never run before"}}

D = 1.0
H = 480
FLOOR = 30
WORLDS = [(1.5, 0.25), (1.5, 0.5), (4.5, 0.25), (4.5, 0.5), (4.5, 1.0)]   # (R / d, s)
ARMS = {"D0": 2.0 * D, "D1": D}                                         # cost_dial_bps passed


def beta_params(mu: float, sd: float, r: float):
    m, v = mu / r, (sd / r) ** 2
    k = m * (1.0 - m) / v - 1.0
    if k <= 0:
        raise ValueError(f"infeasible Beta: mean {mu}, sd {sd}, range {r}")
    return m * k, (1.0 - m) * k


def path(rng: random.Random, r: float, s: float):
    a, b = beta_params(D, s * D, r)
    return [r * rng.betavariate(a, b) for _ in range(H)]


def run_arm(xs, dial: float, r: float):
    for n in range(FLOOR, H + 1):
        res = shortfall_ci_gate(xs[:n], cost_dial_bps=dial, shortfall_range_bps=(0.0, r))
        if res.met:
            return n, sum(xs[:n]) / n
    return None, None


def plants(r: float = 4.5):
    rt = shortfall_ci_gate([D] * FLOOR, cost_dial_bps=2.0 * D, shortfall_range_bps=(0.0, r))
    pf = shortfall_ci_gate([D] * FLOOR, cost_dial_bps=D, shortfall_range_bps=(0.0, r))
    p_d0_red = abs(rt.limit / D - 0.25) > 1e-12
    twin_green = abs(pf.limit / D - 0.25) < 1e-12
    # one fill above R, then a sample the gate would otherwise accept at once
    out_xs = [r * 1.01] + [D] * (H - 1)
    p_out_red = not any(shortfall_ci_gate(out_xs[:n], cost_dial_bps=D,
                                          shortfall_range_bps=(0.0, r)).met
                        for n in range(FLOOR, H + 1))
    return {"P-D0 limit/d": rt.limit / D, "P-D0 RED": p_d0_red, "P-OUT RED": p_out_red,
            "twin limit/d": pf.limit / D, "twin GREEN": twin_green}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--paths", type=int, default=500)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    lines = [f"mc_cl1102_d_limit_units seed={a.seed} paths={a.paths} H={H} floor={FLOOR}",
             "R24 " + repr(R24)]
    pl = plants()
    lines.append("PLANTS " + repr(pl))
    k1 = k2 = True
    for wi, (r, s) in enumerate(WORLDS):
        rng = random.Random(a.seed * 1000 + wi)
        stats = {arm: {"stopped": 0, "ns": [], "miss": 0} for arm in ARMS}
        for _ in range(a.paths):
            xs = path(rng, r * D, s)
            for arm, dial in ARMS.items():
                n, m = run_arm(xs, dial, r * D)
                if n is not None:
                    st = stats[arm]
                    st["stopped"] += 1
                    st["ns"].append(n)
                    st["miss"] += abs(m - D) > 0.25 * D
        row = [f"WORLD R={r}d s={s}"]
        for arm, st in stats.items():
            stop = st["stopped"] / a.paths
            ns = sorted(st["ns"])
            n50 = ns[len(ns) // 2] if ns else None
            miss = st["miss"] / st["stopped"] if st["stopped"] else None
            row.append(f"{arm}: STOP {stop:.3f} N50 {n50} MISS "
                       f"{'n/a' if miss is None else f'{miss:.4f}'}")
            if arm == "D1":
                if miss is None or miss > 0.05:
                    k1 = False
                if s <= 0.5 and stop < 0.95:
                    k2 = False
        lines.append(" | ".join(row))
    plants_ok = pl["P-D0 RED"] and pl["P-OUT RED"] and pl["twin GREEN"]
    verdict = ("GREEN" if (k1 and k2 and plants_ok) else
               "GATE BROKEN" if not plants_ok else "RED")
    lines.append(f"K1 {'HOLDS' if k1 else 'FAILS'} | K2 {'HOLDS' if k2 else 'FAILS'} | "
                 f"plants {'RED as required' if plants_ok else 'NOT RED'} | VERDICT {verdict}")
    text = "\n".join(lines) + "\n"
    print(text, end="")
    out = a.out or os.path.join(os.path.dirname(HERE), "artifacts", "mc_cl1102_d_limit_units",
                                f"seed_{a.seed}.txt")
    from adaptive_apex.governance.gate_report import write_record
    write_record(text, out)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
