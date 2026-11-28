"""F147 / CL-614 — may nr7_close carry a second registered point, NR4, and does that make it judgeable?

    py -3.14 scripts/mc_cl614_nr4_point.py --cache-dir <the live series cache> [--seed N] [--plant P] [--out FILE]

The pre-registration is `research/R-CL614-nr4-second-point.md` section 7, committed (78172f6c) before this
script first ran. Clauses:

  P1  NR4 benched on equity 1d through `run_rule_bench.bench_family` and `read_verdict`, against nr7_close's own
      book, reads ADMIT (`rule_bench.verdict`'s doors and bars, unchanged).
  P2  on each reference instrument, `station_doors.build` over ({n: 4}, {n: 7}) at `MERGE_LINE` holds TWO bets.
  P3  on each, `leave_one_bet_out` EVALUATES (passed is not None). Its True or False is reported, never gated.
  P4  `rule_bench.family_false_pass` at k_new = 2, the rest as `mc_cl577_rule_programme._door_inputs` reads it
      for nr7_close, `rho_new_new` the MEASURED median correlation of the two points' gross returns: clears
      CL-254's 0.05.

Plants, each must read RED: `merged` (merge line 0.0: P2, P3), `one_point` (grid ({n: 7},): P2, P3), `nodoor`
(the critical value of an undeflated single test: P4). The GREEN twin of P1, added after the first run read P1
RED (a clause that has only ever read RED is not shown able to pass): `twin_nr7` benches n = 7 itself through
the same harness and must read ADMIT, reproducing the 2026-11-06 admission.

Reads the cache READ-ONLY through the bench's own reader and `range_input`, both pointed at `--cache-dir`; writes
only `--out`. NOT a decision path.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

R24 = {
    "red": ["merged: the merge line set to 0.0, so the two points merge into one bet; P2 and P3 must read RED",
            "one_point: the grid back to ({n: 7},); P2 and P3 must read RED",
            "nodoor: the critical value of an undeflated single test; P4 must read RED"],
    "green": ["twin_nr7: n = 7 benched through the same harness must read ADMIT on P1, reproducing the "
              "2026-11-06 admission (+0.584)"],
    "same_path": "every plant and the twin run the one `run` path, through `run_rule_bench.bench_family`, "
                 "`station_doors.build` and `rule_bench.family_false_pass`, on the same cache and instruments",
    "seeds": {"fixed": [20261106, 614], "fresh": "the run day, as --seed (20261110 on 2026-11-10)"},
}

GRID = ({"n": 4}, {"n": 7})
SEEDS = (20261106, 614)
PLANTS = ("merged", "one_point", "nodoor", "twin_nr7")
FAMILY = "nr7_close"
PROBE = "nr4_point"          # the second point, benched under its own name inside this process only


def _point_cache(cache_dir: str):
    """Aim the bench's reader and the range reader at the given cache. Read-only: both read shared."""
    from adaptive_apex.data_vendors import market_data as md
    import scripts.run_rule_bench as rrb
    live = os.path.dirname(os.path.dirname(os.path.abspath(cache_dir)))
    rrb.REPO = live
    md.CACHE = pathlib.Path(cache_dir)
    return rrb


def p1_bench(rrb, as_of: str, n: int = 4) -> tuple:
    from adaptive_apex.research import rule_bench as rb
    from adaptive_apex.research import rule_library as rl
    import scripts.run_specifications as rs
    base = rl.CANDIDATES[FAMILY]
    rl.CANDIDATES[PROBE] = base._replace(grid=({"n": n},), candidate={"n": n})
    try:
        for fam, rule in rl.CANDIDATES.items():
            rs.SINGLE.setdefault(fam, rule.fn)
            rs.GRIDS.setdefault(fam, ([dict(g) for g in rule.grid], dict(rule.candidate)))
        cell = rrb.Cell("equity", "1d")
        with open(os.path.join(REPO, "artifacts", "rule_programme_2026-11-06", "bench",
                               f"{FAMILY}__equity__1d.json"), encoding="utf-8") as fh:
            sibling = json.load(fh)
        admitted = [f for f in rl.ADMITTED if f in sibling["book"]]
        rec = rrb.bench_family(PROBE, cell, admitted, as_of)
        rec["book"] = [f for f in rec["book"] if f != FAMILY]       # nr7 is the same family, never its book
        state, why = rrb.read_verdict(rec)
    finally:
        rl.CANDIDATES.pop(PROBE, None)
        rs.SINGLE.pop(PROBE, None)
        rs.GRIDS.pop(PROBE, None)
    keep = {k: rec[k] for k in ("median_trades_per_year", "median_cost_sharpe", "max_excess_phi", "nearest",
                                "causal", "breadth", "with_trades_on")}
    keep["phi_with_nr7"] = {s: rec["instruments"][s]["phi"].get(FAMILY) for s in rec["instruments"]}
    return state == rb.ADMIT, {"verdict": state, "reason": why, **keep}, cell


def p23_station(cell, plant) -> tuple:
    import scripts.run_specifications as rs
    from adaptive_apex.research import spec_ensemble as se
    from adaptive_apex.research import station_doors as sd
    grid = ({"n": 7},) if plant == "one_point" else GRID
    line = 0.0 if plant == "merged" else se.MERGE_LINE
    rows, corr = {}, []
    for sym, s in sorted(cell.series.items()):
        pts = [{**g, "symbol": sym, "interval": "1d"} for g in grid]
        labels = {d: "x" for d, _ in s}
        b = sd.build(s, rs.SINGLE[FAMILY], pts, cost=0.0, labels=labels, warmup=rs.WARMUP, line=line,
                     registered=pts)
        rd = sd.leave_one_bet_out(b, labels=labels)
        gross = {}
        for p in pts:
            pos = sd.member_positions(s, rs.SINGLE[FAMILY], p, rs.WARMUP)
            lr = sd.bar_logrets(s, rs.WARMUP)
            g, prev = [], 0
            for i in range(len(lr)):
                g.append(lr[i] if prev else 0.0)
                prev = pos[i]
            gross[p["n"]] = g
        rho = None
        if len(gross) == 2:
            a, c = gross[4], gross[7]
            ma, mc = statistics.fmean(a), statistics.fmean(c)
            va = sum((x - ma) ** 2 for x in a)
            vc = sum((x - mc) ** 2 for x in c)
            if va > 0 and vc > 0:
                rho = sum((x - ma) * (y - mc) for x, y in zip(a, c)) / math.sqrt(va * vc)
                corr.append(rho)
        rows[sym] = {"bets": len(b.station.bets), "plateau_passed": rd.passed, "plateau_reason": rd.reason,
                     "gross_rho_full_span": None if rho is None else round(rho, 4)}
    two = all(r["bets"] == 2 for r in rows.values()) and len(rows) == 4
    evaluates = all(r["plateau_passed"] is not None for r in rows.values()) and len(rows) == 4
    return two, evaluates, rows, (statistics.median(corr) if corr else None)


def p4_door(rho_nn: float, seed: int, plant) -> tuple:
    import numpy as np
    import scripts.mc_cl577_rule_programme as m577
    from adaptive_apex.research import rule_bench as rb
    row = [r for r in m577._door_inputs() if r["family"] == FAMILY][0]
    got = rb.family_false_pass(k_old=max(row["k_old"], 1), k_new=2, others=row["others"], rho_old=0.45,
                               rho_new_old=row["rho_new_old"], rho_new_new=rho_nn, rho_other=0.20,
                               seed=seed, reps=rb.DOOR_REPS)
    if plant == "nodoor":
        L = rb.door_cholesky(max(row["k_old"], 1), 2, row["others"], 0.45, row["rho_new_old"], rho_nn, 0.20)
        rng = np.random.default_rng([seed, 2])
        fw, _ = rb.door_run(L, max(row["k_old"], 1) + 2, 1.6449, None, rng, rb.DOOR_REPS)
        got["clears"] = rb.upper95(fw, rb.DOOR_REPS) <= rb.CL254_FWER_BAR
        got["nodoor_fwer"] = round(fw, 4)
    return got["clears"], {**row, "k_new": 2, "rho_new_new": round(rho_nn, 4), **got}


def run(cache_dir: str, as_of: str, seed: int, plant=None) -> dict:
    rrb = _point_cache(cache_dir)
    p1, r1, cell = p1_bench(rrb, as_of, n=7 if plant == "twin_nr7" else 4)
    p2, p3, rows, rho = p23_station(cell, plant)
    rho_nn = rho if rho is not None else 0.37
    p4, r4 = p4_door(rho_nn, seed, plant)
    ok = {"P1": p1, "P2": p2, "P3": p3, "P4": p4}
    return {"as_of": as_of, "seed": seed, "plant": plant, "R24": R24, "ok": ok, "green": all(ok.values()),
            "P1": r1, "station": rows, "median_gross_rho": None if rho is None else round(rho, 4), "P4": r4}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache-dir", required=True)
    ap.add_argument("--as-of", default="2026-11-10")
    ap.add_argument("--seed", type=int, default=SEEDS[0])
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    res = run(a.cache_dir, a.as_of, a.seed, a.plant)
    text = json.dumps(res, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    print(json.dumps({"plant": a.plant, "seed": a.seed, "ok": res["ok"], "green": res["green"]}))
    return 0 if res["green"] or a.plant else 1


if __name__ == "__main__":
    sys.exit(main())
