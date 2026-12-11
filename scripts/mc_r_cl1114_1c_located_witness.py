r"""R-CL1114-1 gate 3: section 16's O2''' (the step consulted on every record HEAD serves raw or
holds, ALREADY_ADJUSTED by the noise rule included; the step's ADJUSTED never relabels; a YOUNG
record of at least WITNESS_MIN_LOG the step cannot read RAW is HELD, cut before its own date; the
series guard counts only mature records) against pre-registration 3 in
research/R-CL1114-1-located-witness.md section 17.

    py -3.14 scripts/mc_r_cl1114_1c_located_witness.py --seed 20261217 --out artifacts/mc_r_cl1114_1/run5.json
    py -3.14 scripts/mc_r_cl1114_1c_located_witness.py --seed 20261218 --out artifacts/mc_r_cl1114_1/run6.json

The worlds, cells and C2-C5 scoring are the section-9 gate's, loaded from commit 3844c205
(git show), never rewritten. The reading under test is the candidate module
research/cl1114/o3_candidate_split_adjust.py and HEAD is series/split_adjust.py, BOTH loaded from
the pre-registration's commit (git show), so a build landed later cannot reach what is scored.
C1 (live replay) is restated here only because the consulted set widened: a record the candidate
does not consult may not move. C6 runs scripts/mc_f70_data_acts.py (as at the pre-registration's
commit) with the candidate in place of split_adjust. Read-only on the live cache; deterministic
for a seed.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import types
from pathlib import Path

R24 = "R-CL1114-1 four-step gate 3: O2''' under section 9's C1-C5 and C6 (mc_f70_data_acts), fresh seeds"

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
PREREG3 = "920fd308c51f81e95b05c98b6aef18e9c50bad11"
GATE1 = "3844c2056bd278c2b87e48099683c2b818b97d32"
C6_SEEDS = (20261219, 20261220)


def _show(commit, path):
    return subprocess.run(["git", "-C", str(HERE), "show", f"{commit}:{path}"], capture_output=True,
                          text=True, check=True, encoding="utf-8").stdout


def _module(name, src):
    mod = types.ModuleType(name)
    mod.__file__ = name + ".py"
    sys.modules[name] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def load():
    g = _module("mc_r_cl1114_1_at_gate1", _show(GATE1, "scripts/mc_r_cl1114_1_located_witness.py"))
    g.HERE = HERE
    head = _module("split_adjust_at_prereg3", _show(PREREG3, "adaptive_apex/series/split_adjust.py"))
    cand = _module("o3_candidate_at_prereg3",
                   _show(PREREG3, "research/cl1114/o3_candidate_split_adjust.py"))
    g.SA = head
    g.o2_adjust = lambda symbol, dated, records, witness: cand.adjust(symbol, dated, records,
                                                                     witness=witness)
    return g, head, cand


def _live_series(g):
    """Every live intraday series with records and a witness: (sym, iv, raw, witness, records)."""
    from adaptive_apex.data_vendors import market_data as md, split_records as sr
    md.CACHE = g.LIVE / "data" / "cache"
    sr.SPLITS_DIR = md.CACHE / "splits"
    for sp in sorted(sr.SPLITS_DIR.glob("*_splits.csv")):
        safe = sp.name[:-len("_splits.csv")]
        sym = safe[: safe.rfind("_")] + "." + safe[safe.rfind("_") + 1:]
        if not sr.applies_to(sym):
            continue
        _, recs = sr.records_for(sym)
        if not recs:
            continue
        for iv in ("1h", "15m"):
            p = md.CACHE / f"{safe}_{iv}.csv"
            if not p.exists():
                continue
            raw = md._read_cached(p, lambda rr: [(x["date"], float(x["value"])) for x in rr])
            w = sr.adjusted_daily_witness(sym, raw)
            if raw and w:
                yield sym, iv, raw, w, recs


def feasibility(g, head, cand):
    """o4e (R-CL951-1, ratified addendum 1542), read BEFORE anything is scored: each declared deciding
    input's decision count, from the design's own constants or from HEAD's verdicts alone (no
    candidate reading, no outcome). seeds: the planted worlds this run decides; c6_seeds: the
    mc_f70 runs; consulted_set: the live records HEAD serves raw or holds (C1's domain); young_hold:
    the C6 runs whose S7 and S9 read it; guard: the W3g worlds (C4's domain)."""
    from adaptive_apex.governance import prereg_feasibility as PF
    fwd = [r for r in g.RATIOS if r >= 1]
    worlds = (len(g.RATIOS) * 5 + len(fwd) * 2) * len(g.Q_NOISE) * g.N_WORLDS
    consulted = sum(1 for sym, iv, raw, w, recs in _live_series(g)
                    for hr in head.adjust(sym, raw, recs, witness=w).readings if cand._consulted(hr))
    return PF.require_inputs({"seeds": PF.times_entry(worlds),
                              "c6_seeds": PF.times_entry(len(C6_SEEDS)),
                              "consulted_set": PF.times_entry(consulted),
                              "young_hold": PF.times_entry(len(C6_SEEDS)),
                              "guard": PF.times_entry(len(fwd) * len(g.Q_NOISE) * g.N_WORLDS)})


def live_replay(g, head, cand):
    moved, applied, seam_left, n_series = [], 0, [], 0
    for sym, iv, raw, w, recs in _live_series(g):
            n_series += 1
            h = head.adjust(sym, raw, recs, witness=w)
            a = cand.adjust(sym, raw, recs, witness=w)
            for hr, ar in zip(h.readings, a.readings):
                if not cand._consulted(hr):
                    if (hr.verdict, hr.bar) != (ar.verdict, ar.bar):
                        moved.append([sym, iv, hr.effective_date, hr.verdict, ar.verdict])
                    continue
                if ar.by == cand.BY_WITNESS_STEP and ar.verdict == head.APPLIED:
                    applied += 1
                    last = {}
                    for t, v in a.series:
                        last[t[:10]] = v
                    days = sorted(x for x in last if (w.get(x) or 0) > 0)
                    i = days.index(ar.bar[:10])
                    st = (math.log(last[days[i]] / w[days[i]])
                          - math.log(last[days[i - 1]] / w[days[i - 1]]))
                    rec = next(x for x in recs if x.effective_date == ar.effective_date)
                    if abs(st) > head.WITNESS_TOL * abs(math.log(rec.factor)):
                        seam_left.append([sym, iv, ar.effective_date, round(st, 5)])
                elif (hr.verdict, hr.bar) != (ar.verdict, ar.bar):
                    moved.append([sym, iv, hr.effective_date, hr.verdict, ar.verdict, "consulted"])
    return {"series": n_series, "moved": moved, "step_applied": applied, "seam_left": seam_left}


def run_c6(cand):
    import adaptive_apex.series as pkg
    sys.modules["adaptive_apex.series.split_adjust"] = cand
    pkg.split_adjust = cand
    from adaptive_apex.data_vendors import market_data as md
    md.NON_US_ADJUSTED_DEFAULT = False      # the gate's own pin (3d1b48df)
    f70 = _module("mc_f70_data_acts_at_prereg3", _show(PREREG3, "scripts/mc_f70_data_acts.py"))
    return {str(s): f70.run(s)["ok"] for s in C6_SEEDS}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    g, head, cand = load()
    feas = feasibility(g, head, cand)             # o4e: before anything is scored
    cells = [g.score_cell(a.seed, r, s) for r in g.RATIOS for s in g.Q_NOISE]
    live = live_replay(g, head, cand)
    c6 = run_c6(cand)
    c1 = not live["moved"] and not live["seam_left"] and live["step_applied"] > 0
    c2 = all(c["worlds"]["W2"]["step_applied"] == 0 for c in cells)
    c3_fail = [[c["ratio"], c["s_q"], c["worlds"]["W1a"]["applied"]] for c in cells
               if c["c3_counts"] and c["worlds"]["W1a"]["applied"] < g.C3_NEED * g.N_WORLDS]
    c4 = all(c["worlds"]["W3g"]["step_applied"] == 0 for c in cells if "W3g" in c["worlds"])
    c5 = all(c["worlds"][k]["step_wrong_bar"] == 0 for c in cells for k in ("W1b", "W4", "W5"))
    c6_ok = all(v for ok in c6.values() for k, v in ok.items() if k != "S4")
    rec = {"r24": R24, "prereg": PREREG3, "gate1": GATE1, "seed": a.seed, "n_worlds": g.N_WORLDS,
           "feasibility": feas, "cells": cells, "live": live, "c6": c6,
           "s4_reported": {s: ok.get("S4") for s, ok in c6.items()},
           "w3_single_record_step_applied": [[c["ratio"], c["s_q"], c["worlds"]["W3"]["step_applied"]]
                                             for c in cells if "W3" in c["worlds"]],
           "c3_failing_cells": c3_fail}
    rec["verdict"] = {"C1_live": "PASS" if c1 else "FAIL", "C2_adjusted": "PASS" if c2 else "FAIL",
                      "C3_raw": "PASS" if not c3_fail else "FAIL",
                      "C4_guard": "PASS" if c4 else "FAIL", "C5_bar": "PASS" if c5 else "FAIL",
                      "C6_f70": "PASS" if c6_ok else "FAIL"}
    print("VERDICT", json.dumps(rec["verdict"]), "S4", json.dumps(rec["s4_reported"]), flush=True)
    from adaptive_apex.governance.gate_report import write_record
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n", a.out)
    return 0 if all(v == "PASS" for v in rec["verdict"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
