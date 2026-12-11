r"""R-CL1114-1 gate 4: section 22's round 5d (the step reads each session's last print, skipping a
stale repeat by HEAD's misplaced_prints identity; no step across a stale-close session; placement by
date, moved to D-1's last print only where it is bit-identical to D's first) against
pre-registration 4 in research/R-CL1114-1-located-witness.md section 23.

    py -3.14 scripts/mc_r_cl1114_1d_located_witness.py --seed 20261221 --out artifacts/mc_r_cl1114_1/run7.json
    py -3.14 scripts/mc_r_cl1114_1d_located_witness.py --seed 20261222 --out artifacts/mc_r_cl1114_1/run8.json

Gate 3 (scripts/mc_r_cl1114_1c_located_witness.py as fixed at f6c29579, loaded by git show) supplies
the worlds, cells, C1-C4 and C6; its candidate, HEAD's series/split_adjust.py and
scripts/mc_f70_data_acts.py are all loaded from the pre-registration's commit (git show), so a
build landed later cannot reach what is scored. C5 is replaced by C5' (section 21): the served
bytes of every witness_step application on W1b, W4 and W5 against the true adjusted series; C5 (the
bar label) is reported, deciding nothing. Read-only on the live cache; deterministic for a seed.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import subprocess
import sys
import types
from pathlib import Path

R24 = "R-CL1114-1 four-step gate 4: round 5d under C1-C4, C5' (served bytes) and C6, fresh seeds"

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
PREREG4 = "6ab8e23c6050be628fbef0fe22ca21e7c62b5528"
GATE3 = "f6c29579"
C6_SEEDS = (20261223, 20261224)
CAND_PATH = "research/cl1114/o5d_candidate_split_adjust.py"
GATE3_CAND_PATH = "research/cl1114/o3_candidate_split_adjust.py"


def _git_show(commit, path):
    return subprocess.run(["git", "-C", str(HERE), "show", f"{commit}:{path}"], capture_output=True,
                          text=True, check=True, encoding="utf-8").stdout


def _module(name, src):
    mod = types.ModuleType(name)
    mod.__file__ = name + ".py"
    sys.modules[name] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def load_gate3():
    """Gate 3's code at f6c29579, re-pointed: every file it shows comes from PREREG4, and its
    candidate path names round 5d's module."""
    g3 = _module("mc_r_cl1114_1c_at_f6c29579",
                 _git_show(GATE3, "scripts/mc_r_cl1114_1c_located_witness.py"))
    g3.PREREG3 = PREREG4
    g3.C6_SEEDS = C6_SEEDS

    def show(commit, path):
        if commit == PREREG4 and path == GATE3_CAND_PATH:
            path = CAND_PATH
        return _git_show(commit, path)
    g3._show = show
    return g3


def served_cell(g, cand, seed, ratio, s_q):
    """C5': W1b, W4, W5 on the served stream; per kind the witness_step applies, those with a
    served bar off the truth (> 1e-6), and those missing a bar the reading did not drop."""
    rng = random.Random(f"{seed}|{ratio}|{s_q}|served")
    f = 1.0 / ratio
    out = {}
    for kind in ("W1b", "W4", "W5"):
        c = {"n": 0, "step_applied": 0, "wrong": 0, "gap_undropped": 0, "gap_dropped": 0}
        for _ in range(g.N_WORLDS):
            bars, wit, recs, ev_bar, _ev_day = g.world(rng, kind, ratio, s_q)
            dates = [t for t, _ in bars]
            px = [v for _, v in bars]
            cut = (dates.index(f"{g.weekdays(g.DAYS)[g.EVENT - 1]} 20:00") if kind == "W5"
                   else dates.index(ev_bar))
            truth = {d: (v * f if k < cut else v) for k, (d, v) in enumerate(zip(dates, px))}
            a = cand.adjust("PLANT.XX", bars, recs, witness=wit)
            r = [x for x in a.readings if x.effective_date == recs[0].effective_date][0]
            c["n"] += 1
            if not (r.by == cand.BY_WITNESS_STEP and r.verdict == cand.APPLIED):
                continue
            c["step_applied"] += 1
            served = dict(a.series)
            c["wrong"] += any(abs(math.log(v / truth[d])) > 1e-6 for d, v in served.items())
            last = max((dates.index(d) for d in served), default=-1)
            gaps = [d for d in dates[:last + 1] if d not in served]
            dropped = set(getattr(r, "dropped", ()) or ())
            c["gap_undropped"] += any(d not in dropped for d in gaps)
            c["gap_dropped"] += bool(gaps) and all(d in dropped for d in gaps)
        out[kind] = c
    return {"ratio": ratio, "s_q": s_q, "worlds": out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    g3 = load_gate3()
    g, head, cand = g3.load()
    from adaptive_apex.governance import prereg_feasibility as PF
    served_n = 3 * len(g.RATIOS) * len(g.Q_NOISE) * g.N_WORLDS
    feas = _feasibility(PF, g, head, cand, g3, served_n)   # o4e: before anything is scored
    cells = [g.score_cell(a.seed, r, s) for r in g.RATIOS for s in g.Q_NOISE]
    served = [served_cell(g, cand, a.seed, r, s) for r in g.RATIOS for s in g.Q_NOISE]
    live = g3.live_replay(g, head, cand)
    c6 = g3.run_c6(cand)
    c1 = not live["moved"] and not live["seam_left"] and live["step_applied"] > 0
    c2 = all(c["worlds"]["W2"]["step_applied"] == 0 for c in cells)
    c3_fail = [[c["ratio"], c["s_q"], c["worlds"]["W1a"]["applied"]] for c in cells
               if c["c3_counts"] and c["worlds"]["W1a"]["applied"] < g.C3_NEED * g.N_WORLDS]
    c4 = all(c["worlds"]["W3g"]["step_applied"] == 0 for c in cells if "W3g" in c["worlds"])
    c5p = all(s["worlds"][k]["wrong"] == 0 and s["worlds"][k]["gap_undropped"] == 0
              for s in served for k in ("W1b", "W4", "W5"))
    c5_label = all(c["worlds"][k]["step_wrong_bar"] == 0 for c in cells for k in ("W1b", "W4", "W5"))
    c6_ok = all(v for ok in c6.values() for k, v in ok.items() if k != "S4")
    rec = {"r24": R24, "prereg": PREREG4, "gate3": GATE3, "candidate": CAND_PATH, "seed": a.seed,
           "n_worlds": g.N_WORLDS, "feasibility": feas, "cells": cells, "served": served,
           "live": live, "c6": c6,
           "s4_reported": {s: ok.get("S4") for s, ok in c6.items()},
           "c5_label_reported": "PASS" if c5_label else "FAIL",
           "w3_single_record_step_applied": [[c["ratio"], c["s_q"], c["worlds"]["W3"]["step_applied"]]
                                             for c in cells if "W3" in c["worlds"]],
           "c3_failing_cells": c3_fail}
    rec["verdict"] = {"C1_live": "PASS" if c1 else "FAIL", "C2_adjusted": "PASS" if c2 else "FAIL",
                      "C3_raw": "PASS" if not c3_fail else "FAIL",
                      "C4_guard": "PASS" if c4 else "FAIL",
                      "C5p_served": "PASS" if c5p else "FAIL",
                      "C6_f70": "PASS" if c6_ok else "FAIL"}
    print("VERDICT", json.dumps(rec["verdict"]), "S4", json.dumps(rec["s4_reported"]),
          "C5 label (reported)", rec["c5_label_reported"], flush=True)
    from adaptive_apex.governance.gate_report import write_record
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n", a.out)
    return 0 if all(v == "PASS" for v in rec["verdict"].values()) else 1


def _feasibility(PF, g, head, cand, g3, served_n):
    """o4e (R-CL951-1, addendum 1542): gate 3's five deciding inputs, from the design's own
    constants or HEAD's verdicts alone, plus `served` (C5''s worlds). Read BEFORE anything is
    scored."""
    fwd = [r for r in g.RATIOS if r >= 1]
    worlds = (len(g.RATIOS) * 5 + len(fwd) * 2) * len(g.Q_NOISE) * g.N_WORLDS
    consulted = sum(1 for sym, iv, raw, w, recs in g3._live_series(g)
                    for hr in head.adjust(sym, raw, recs, witness=w).readings if cand._consulted(hr))
    return PF.require_inputs({"seeds": PF.times_entry(worlds),
                              "c6_seeds": PF.times_entry(len(C6_SEEDS)),
                              "consulted_set": PF.times_entry(consulted),
                              "young_hold": PF.times_entry(len(C6_SEEDS)),
                              "guard": PF.times_entry(len(fwd) * len(g.Q_NOISE) * g.N_WORLDS),
                              "served": PF.times_entry(served_n)})


if __name__ == "__main__":
    raise SystemExit(main())
