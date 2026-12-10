"""Gate for R-CL1184-1 (F176 / CL-1184, session A3): what does each disposition of the pre-control creation
passes let onward, on planted worlds shaped like the six weeks the fourteen came from?

Pre-registered in `research/R-CL1184-pre-control-passes.md` section 10 (commit 59713b7c) BEFORE this file
existed. The BHY is the estate's own `look_ledger.phase_end_control` (q 0.05), the procedure the weekly
closer calls. Prints to stdout; writes nothing.

    py -3.14 scripts/mc_r_cl1184_1_retro.py            # seeds 1184 (fixed) then 20261210 (fresh)

Exit 0 GREEN, 2 AMBER, 1 RED (section 10's decision).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy.special import ndtr

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import look_ledger as ll  # noqa: E402

R24 = {
    "red": ["C (every per-door pass onward): FDR >= 0.50 at pi1 0.01 (the uncontrolled selection, planted)"],
    "green": ["A'-exact (BHY q 0.05 on the true p's): FDR <= 0.06 at every pi1 (the on-time control, twin)",
              "A-hold: FDR and POWER exactly 0 at every pi1 (the carrier)"],
    "same_path": "one world per draw, every disposition applied to that same world",
    "seeds": {"fixed": [1184], "fresh": [20261210]},
}
SEEDS = (1184, 20261210)
#: derived from data: the six weeks' m (A7 / A2 closer runs on W35-W40), research note step 1
WEEK_M = (16, 1663, 780, 1106, 1147, 546)
PI1 = (0.001, 0.01, 0.05)
MU = 1.645                 # chosen a priori: a true edge passes its own 5% door half the time
DOOR = 0.05
WORLDS = 2000
REPLAY_SD = math.log(4.0) / 1.96   # A7: every replay variant moved p by less than 4x
Q = ll.PHASE_FDR_LEVEL


def _bhy(pvals, phase):
    looks = [ll.Look(trial_id=str(i), p_value=(None if p is None else float(p)))
             for i, p in enumerate(pvals)]
    c = ll.phase_end_control(looks, phase=phase, q=Q)
    return {int(t) for t in c.discoveries}


def run(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    out = {}
    for pi1 in PI1:
        acc = {k: {"fdp": 0.0, "pow": 0.0, "any": 0} for k in ("C", "A-hold", "A'-exact", "A'-replay")}
        for _ in range(WORLDS):
            onward = {k: [0, 0] for k in acc}           # [false, true]
            for wi, m in enumerate(WEEK_M):
                true = rng.random(m) < pi1
                z = rng.normal(MU, 1.0, m)
                p = np.where(true, 1.0 - ndtr(z), rng.random(m))
                sel = p < DOOR
                onward["C"][0] += int((sel & ~true).sum())
                onward["C"][1] += int((sel & true).sum())
                d = _bhy(list(p), f"w{wi}")
                for i in d:
                    onward["A'-exact"][1 if true[i] else 0] += 1
                err = np.exp(rng.normal(0.0, REPLAY_SD, m))
                rp = [min(1.0, float(p[i] * err[i])) if sel[i] else None for i in range(m)]
                d2 = _bhy(rp, f"r{wi}")
                for i in d2:
                    onward["A'-replay"][1 if true[i] else 0] += 1
                # A-hold: no pre-control pass goes onward
            for k, (f, t) in onward.items():
                n = f + t
                acc[k]["fdp"] += (f / n) if n else 0.0
                acc[k]["pow"] += t
                acc[k]["any"] += 1 if f else 0
        out[pi1] = {k: {"FDR": v["fdp"] / WORLDS, "POWER": v["pow"] / WORLDS, "ANYFALSE": v["any"] / WORLDS}
                    for k, v in acc.items()}
    return out


def main() -> int:
    verdicts = []
    for seed in SEEDS:
        res = run(seed)
        print(f"== seed {seed} ({'fixed' if seed == 1184 else 'fresh'}), {WORLDS} worlds per pi1")
        for pi1, r in res.items():
            for k, v in r.items():
                print(f"  pi1 {pi1:<6} {k:<10} FDR {v['FDR']:.4f}  POWER {v['POWER']:.3f}  ANYFALSE {v['ANYFALSE']:.3f}")
            gap = r["A'-exact"]["POWER"] - r["A-hold"]["POWER"]
            print(f"  pi1 {pi1:<6} P3 price of p = 1: A-hold gives up {gap:.3f} true edges per world against A'-exact")
        p0 = res[0.01]["C"]["FDR"] >= 0.50
        p1 = all(res[x]["A'-exact"]["FDR"] <= 0.06 for x in PI1)
        p2 = all(res[x]["A-hold"]["FDR"] == 0.0 and res[x]["A-hold"]["POWER"] == 0.0 for x in PI1)
        print(f"  P0 {'HOLD' if p0 else 'FAIL'} (C FDR at pi1 0.01 = {res[0.01]['C']['FDR']:.4f} >= 0.50)")
        print(f"  P1 {'HOLD' if p1 else 'FAIL'} (A'-exact FDR <= 0.06 at every pi1)")
        print(f"  P2 {'HOLD' if p2 else 'FAIL'} (A-hold exactly 0)")
        verdicts.append((p0, p1, p2))
    if not all(v[1] and v[2] for v in verdicts):
        print("VERDICT RED: P1 or P2 failed; nothing is built")
        return 1
    if not all(v[0] for v in verdicts):
        print("VERDICT AMBER: P0 failed on a seed; the record only, no hold")
        return 2
    print("VERDICT GREEN: P0, P1, P2 hold on both seeds; A-hold built PROVISIONAL")
    return 0


if __name__ == "__main__":
    sys.exit(main())
