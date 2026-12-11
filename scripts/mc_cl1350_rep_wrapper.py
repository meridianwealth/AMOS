"""Wrapper gate for F79 / CL-1350, R-CL1350-1 pre-registration 2: runs the gate under test
(`scripts/mc_cl1350_flex_unit.py`, pinned at blob 00839608a12545ee42efb26562ee0f22ccf62b4f) on EXACTLY
section 4's seeds and modes, and writes ONE JSON record per mode and seed whose `feasibility` block
(`prereg_feasibility.require_inputs`, read BEFORE any world is scored) is at the TOP LEVEL, where the
readiness reader's F2 (R-CL951-1 o4e) reads it. It adds nothing to the scoring: the criteria below are
section 4's P1-P3, as the gate under test's own main() applies them.

R24 = "research/R-CL1350-1-flex-unit.md section 6"
  red:   --plant-default-unit (P2: WRONG > 0, every WRONG a pence world) and --plant-cash-mismatch
         (P3: RIGHT + WRONG = 0), each in every seed
  green: healthy (P1: WRONG = 0 and REFUSED_GE_1GBP = 0) in every seed
  same path: the gate under test's run() over the same seeded worlds
  seeds: fixed 1350 and 7, fresh 1724 (section 4's)

Usage: py -3.14 scripts/mc_cl1350_rep_wrapper.py --outdir artifacts/mc_cl1350_flex_unit_rep_2026-12-11
Exit 0 when P1-P3 all hold, 1 otherwise. No clock (the run day is a literal).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_cl1350_flex_unit as G  # noqa: E402
from adaptive_apex.governance import prereg_feasibility as pf  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

SEEDS = (1350, 7, 1724)
RUN_ON = "2026-12-11"
R24 = "research/R-CL1350-1-flex-unit.md section 6"
GATE_UNDER_TEST = "scripts/mc_cl1350_flex_unit.py@00839608a12545ee42efb26562ee0f22ccf62b4f"
MODES = {  # mode -> (deciding input, run() kwargs, prediction)
    "healthy": ("healthy_worlds", {}, "P1"),
    "plant_default_unit": ("plant_unit_worlds", {"plant_default_unit": True}, "P2"),
    "plant_cash_mismatch": ("plant_cash_worlds", {"plant_cash_mismatch": True}, "P3"),
}


def holds(pred: str, o: dict) -> bool:
    if pred == "P1":
        return o["WRONG"] == 0 and o["REFUSED_GE_1GBP"] == 0
    if pred == "P2":
        return o["WRONG"] > 0 and o["WRONG"] == o["WRONG_PENCE"]
    return o["RIGHT"] + o["WRONG"] == 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", required=True)
    a = ap.parse_args(argv)
    # read BEFORE any world is scored: every deciding input's count, from the gate's own literal
    feas = pf.require_inputs({inp: pf.times_entry(G.WORLDS) for inp, _, _ in MODES.values()})
    ok, summary = True, {}
    for mode, (inp, kw, pred) in MODES.items():
        for s in SEEDS:
            o = G.run(s, **kw)
            h = holds(pred, o)
            ok = ok and h
            summary[f"{mode}/{s}"] = {"prediction": pred, "held": h}
            rec = {"feasibility": feas, "deciding_input": inp, "mode": mode, "seed": s,
                   "prediction": pred, "held": h, "run_on": RUN_ON, "R24": R24,
                   "gate_under_test": GATE_UNDER_TEST, "gate": o}
            write_record(json.dumps(rec, indent=1) + chr(10), f"{a.outdir}/{mode}_seed{s}.json")
    verdict = "GREEN" if ok else "NOT GREEN"
    write_record(json.dumps({"feasibility": feas, "R24": R24, "seeds": list(SEEDS),
                             "gate_under_test": GATE_UNDER_TEST, "run_on": RUN_ON,
                             "by_mode_seed": summary, "verdict": verdict}, indent=1) + chr(10),
                 f"{a.outdir}/summary.json")
    print(json.dumps({"by_mode_seed": summary, "verdict": verdict}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
