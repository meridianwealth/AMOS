r"""R-CL588-1 Step 1 measurement (F123 / CL-588, session A2, 2026-12-02). READ-ONLY.

Re-draws `scripts/mc_cl490_whole_window.py`'s worlds for a seed in the gate's own order
(`run_seed`: `g.make_world` per kind, `g.truth(g.run_world(...))`), and for every IMMATERIAL,
not-below world drives the SHIPPED verdict under VERDICT_SCOPE "every_recorded" (A2) only,
recording per world: kind, tick in bp of price (`tick_bp`), alarmed. Material, below, W6 and
old-flip worlds are not driven (J1 reads none of them); the random stream is consumed exactly as
the gate consumes it, so world k here is world k there.

    py -3.14 research/measure_rcl588_1_options.py --seed 5 [--worlds 40] --out PATH.json

Writes only `--out` (outside the artifacts folder). Every J1 option is then scored on these rows
by `research/score_rcl588_1_options.py`.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True

import scripts.mc_cl490_whole_window as gate      # noqa: E402
g = gate.g


def immaterial_rows(seed: int, per_kind: int) -> list:
    rnd = random.Random(seed)
    rows = []
    for kind in gate.KINDS + ("W6_partial",):
        for i in range(per_kind):
            w = g.make_world(rnd, kind)
            t = g.truth(w, g.run_world(w, rounded=True))
            if kind == "W6_partial" or t["below"] or t["material"]:
                continue
            rows.append({"kind": kind, "i": i, "tick_bp": gate.tick_bp(w),
                         "a2_alarm": bool(gate.drive(w, "every_recorded"))})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--worlds", type=int, default=40)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = immaterial_rows(a.seed, a.worlds)
    rec = {"seed": a.seed, "per_kind": a.worlds, "immaterial": len(rows),
           "a2_fp": sum(r["a2_alarm"] for r in rows), "rows": rows}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1), a.out)
    print(f"seed {a.seed}: immaterial {rec['immaterial']} a2_fp {rec['a2_fp']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
