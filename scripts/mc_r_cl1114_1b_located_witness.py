r"""R-CL1114-1 gate 2: section 12's O2'' (DISAGREES re-read; the series guard keyed on the step)
against pre-registration 2 in research/R-CL1114-1-located-witness.md section 13 (commit 96246644).

    py -3.14 scripts/mc_r_cl1114_1b_located_witness.py --seed 20261213 --out artifacts/mc_r_cl1114_1/run3.json
    py -3.14 scripts/mc_r_cl1114_1b_located_witness.py --seed 20261214 --out artifacts/mc_r_cl1114_1/run4.json

The worlds, cells, live replay and `witness_step` are the section-9 gate's, loaded from commit
3844c205 (git show), never rewritten; `series/split_adjust.py` from the pre-registration's commit.
Only the composition below is new. Read-only on the live cache; deterministic for a seed.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import types
from dataclasses import replace
from pathlib import Path

R24 = "R-CL1114-1 four-step gate 2: O2'' under section 9's C1-C5, fresh seeds"

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
PREREG2 = "962466448a1c42a6df8c3915523ba73e9556a8b2"
GATE1 = "3844c2056bd278c2b87e48099683c2b818b97d32"


def load_gate1():
    src = subprocess.run(["git", "-C", str(HERE), "show",
                          f"{GATE1}:scripts/mc_r_cl1114_1_located_witness.py"],
                         capture_output=True, text=True, check=True, encoding="utf-8").stdout
    mod = types.ModuleType("mc_r_cl1114_1_at_gate1")
    mod.__file__ = "mc_r_cl1114_1_at_gate1.py"
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    mod.HERE = HERE                 # its own root came from the stand-in __file__ (run 3's crash)
    mod.PREREG = PREREG2            # split_adjust from THIS pre-registration's commit
    mod.load_shipped()
    return mod


def make_o2b(g):
    SA = g.SA
    consult = (SA.UNDISCRIMINATED, SA.NOT_THE_RATIO, SA.DISAGREES)

    def guarded(dates, px, witness, records):
        return any(abs(math.log(r.factor)) >= SA.WITNESS_MIN_LOG
                   and g.witness_step(dates, px, witness, r.effective_date,
                                      math.log(r.factor))[0] == "ADJUSTED"
                   for r in records)

    def o2b_adjust(symbol, dated, records, witness):
        head = SA.adjust(symbol, dated, records, witness=witness)
        if not witness or not any(r.verdict in consult for r in head.readings):
            return head
        s = [(d, float(p)) for d, p in dated]
        dates = [d for d, _ in s]
        px = [p for _, p in s]
        if guarded(dates, px, witness, records):
            return head
        out = SA.Adjustment(symbol, s)
        for rec in sorted(records, key=lambda r: r.effective_date):
            reading, bj = SA.read_record(px, dates, rec, witness)
            if bj is None and reading.verdict in consult:
                v, j = g.witness_step(dates, px, witness, rec.effective_date, math.log(rec.factor))
                if v == "RAW":
                    reading, bj = replace(reading, verdict=SA.APPLIED, bar=dates[j], by=g.BY_STEP), j
                elif v == "ADJUSTED":
                    reading = replace(reading, verdict=SA.ALREADY_ADJUSTED, by=g.BY_STEP)
            if bj is not None:
                px = g.apply_at(px, bj, rec.factor)
                drop = set(SA.misplaced_prints(dates, px, bj, math.log(rec.factor)))
                if drop:
                    reading = replace(reading, dropped=tuple(dates[j] for j in sorted(drop)))
                    dates = [d for j, d in enumerate(dates) if j not in drop]
                    px = [p for j, p in enumerate(px) if j not in drop]
            out.readings.append(reading)
        cut = min((dates.index(r.bar) for r in out.readings if r.verdict == SA.PENDING), default=None)
        if out.applied or cut is not None:
            out.series = list(zip(dates, px))[:cut]
        return out
    return o2b_adjust, consult


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    g = load_gate1()
    g.o2_adjust, g.RAWSET = make_o2b(g)
    cells = [g.score_cell(a.seed, r, s) for r in g.RATIOS for s in g.Q_NOISE]
    live = g.live_replay()
    c1 = not live["moved"] and not live["step_applied_seam_left"] and live["step_applied"] > 0
    c2 = all(c["worlds"]["W2"]["step_applied"] == 0 for c in cells)
    c3_fail = [[c["ratio"], c["s_q"], c["worlds"]["W1a"]["applied"]] for c in cells
               if c["c3_counts"] and c["worlds"]["W1a"]["applied"] < g.C3_NEED * g.N_WORLDS]
    c4 = all(c["worlds"]["W3g"]["step_applied"] == 0 for c in cells if "W3g" in c["worlds"])
    c5 = all(c["worlds"][k]["step_wrong_bar"] == 0 for c in cells for k in ("W1b", "W4", "W5"))
    rec = {"r24": R24, "prereg": PREREG2, "gate1": GATE1, "seed": a.seed, "n_worlds": g.N_WORLDS,
           "cells": cells, "live": live,
           "w3_single_record_step_applied": [[c["ratio"], c["s_q"], c["worlds"]["W3"]["step_applied"]]
                                             for c in cells if "W3" in c["worlds"]],
           "c3_failing_cells": c3_fail}
    rec["verdict"] = {"C1_live": "PASS" if c1 else "FAIL", "C2_adjusted": "PASS" if c2 else "FAIL",
                      "C3_raw": "PASS" if not c3_fail else "FAIL",
                      "C4_guard": "PASS" if c4 else "FAIL", "C5_bar": "PASS" if c5 else "FAIL"}
    print("VERDICT", json.dumps(rec["verdict"]), flush=True)
    from adaptive_apex.governance.gate_report import write_record
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n", a.out)
    return 0 if all(v == "PASS" for v in rec["verdict"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
