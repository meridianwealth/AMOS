"""CL-955 (F260-TURNOVER-TABLE-STALE), four-step step 1: WHY does the families'
turnover table read stale, and who reads it?

    py -3.14 -I research/measure_cl955_turnover_staleness.py --cache <live data/cache> \
        --old-rs <scratch copy of `git show d8837d81:scripts/run_specifications.py`> --json <out>

Read-only. Positions only: no return, no holdout boundary, no cost is read.

`loop_background.TURNOVER` was recorded on 2026-09-01 (8529976b) as *"position
flips per bar of each GRID candidate over six cached series"* (the ledger text of
that commit). R-CL895-1 F5 re-measured four families at 1.6x to 1.8x the recorded
figure on F198's longer series. Three causes could each produce that and they
call for different repairs:

  RULE    the rule's CODE changed after 2026-09-01 (d8837d81 is the last
          run_specifications commit before 8529976b);
  PERIOD  the market made more flips after 2026-09-01 (the series is longer);
  AGG     the aggregation differs (pooled bars, a mean or a median per name);
  SOURCE  the figure was never measured on this basket in this unit at all
          (leg P: addendum 99's own method, run starts on five ETFs).

The 2x2 below separates them: rule then / now x span cut at 2026-09-01 / whole.
The old rules are exec'd from the scratch copy's own source (top-level defs and
the WARMUP, SINGLE and GRIDS literals only), never imported, so none of the old
module's imports run. LIMIT: the series is the ADJUSTED cache of today
(`held_book.load_adjusted_series`), not the bytes read on 2026-09-01; a vendor
revision since then is inside the PERIOD leg's cut cell and is not separated.
"""
from __future__ import annotations

import argparse
import ast
import collections
import json
import math
import statistics
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import scripts.run_specifications as rs                              # noqa: E402
from adaptive_apex.research.held_book import load_adjusted_series    # noqa: E402
from adaptive_apex.research.stepping_view import StepView           # noqa: E402

BASKET = ("AMD.US", "AAPL.US", "MSFT.US", "XOM.US", "BTC-USD.CC", "ETH-USD.CC")
CUT = "2026-09-01"          # the day the table was recorded (8529976b)
KEEP = {"WARMUP", "SINGLE", "GRIDS"}


def load_old_rules(path: Path) -> dict:
    """The old module's rule defs and its WARMUP/SINGLE/GRIDS, exec'd alone."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    body = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            body.append(node)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names = {t.id for t in targets if isinstance(t, ast.Name)}
            if names & KEEP or any(n.isupper() for n in names):
                body.append(node)
    mod = ast.Module(body=body, type_ignores=[])
    ns: dict = {"math": math, "statistics": statistics, "collections": collections,
                "__name__": "old_rs"}
    ok = []
    for node in mod.body:
        try:
            exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), ns)
            ok.append(node)
        except Exception:                                         # noqa: BLE001
            pass       # a constant that needs an import the copy does not carry
    return ns


def flips_old(ns, series, family) -> tuple[int, int]:
    fn, cand, warm = ns["SINGLE"][family], ns["GRIDS"][family][1], ns["WARMUP"]
    pos = flips = n = 0
    for i in range(warm, len(series)):
        nxt = fn(series, i, cand, pos)
        flips += nxt != pos
        pos, n = nxt, n + 1
    return flips, n


def flips_now(series, family) -> tuple[int, int]:
    fn, cand = rs.SINGLE[family], rs.GRIDS[family][1]
    pos = flips = n = 0
    for i in range(rs.WARMUP, len(series)):
        nxt = fn(StepView(series, i), i, cand, pos)
        flips += nxt != pos
        pos, n = nxt, n + 1
    return flips, n


def agg(per: dict) -> dict:
    rates = [f / n for f, n in per.values() if n]
    tf = sum(f for f, _ in per.values())
    tn = sum(n for _, n in per.values())
    return {"pooled": tf / tn if tn else None,
            "mean": statistics.fmean(rates) if rates else None,
            "median": statistics.median(rates) if rates else None,
            "per_name": {k: (f / n if n else None) for k, (f, n) in per.items()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--old-rs", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    sys.path.insert(0, str(_ROOT / "scripts"))
    import scripts.loop_background as lb                              # noqa: E402
    old = load_old_rules(Path(a.old_rs))
    table = dict(lb.TURNOVER)
    fams = sorted(f for f in table
                  if f in rs.SINGLE and f in rs.GRIDS
                  and f in old.get("SINGLE", {}) and f in old.get("GRIDS", {}))
    series = {s: load_adjusted_series(s, a.cache) for s in BASKET}
    cut = {s: [r for r in v if r[0] <= CUT] for s, v in series.items()}
    out, errors = {}, {}
    for f in fams:
        cells = {}
        for rule, fn in (("old", lambda v, fam=f: flips_old(old, v, fam)),
                         ("now", lambda v, fam=f: flips_now(v, fam))):
            for span, src in (("cut", cut), ("whole", series)):
                per = {}
                for s in BASKET:
                    try:
                        per[s] = fn(src[s])
                    except Exception as exc:                      # noqa: BLE001
                        errors[f"{f}/{rule}/{span}/{s}"] = repr(exc)[:200]
                cells[f"{rule}_{span}"] = agg(per)
        out[f] = {"recorded": table[f],
                  "grid_candidate_old": old["GRIDS"][f][1],
                  "grid_candidate_now": rs.GRIDS[f][1],
                  "candidate_changed": old["GRIDS"][f][1] != rs.GRIDS[f][1],
                  **cells}
        o, n = cells["old_cut"]["pooled"], cells["now_whole"]["pooled"]
        print(f"{f:22s} rec {table[f]:.4f}  old/cut {o or 0:.4f}  old/whole "
              f"{cells['old_whole']['pooled'] or 0:.4f}  now/cut "
              f"{cells['now_cut']['pooled'] or 0:.4f}  now/whole {n or 0:.4f}")
    # ---- leg P: addendum 99's OWN method, re-run today. Phase 1 counted
    # in-market RUN STARTS (round trips) per bar of the strategy's return
    # series on EFA/GSG/IEF/SPY/VNQ (`phase1_measurements.turnover_table`);
    # the same positions are also counted in FLIPS per bar, so the unit of
    # each recorded figure can be read off which of the two it matches.
    import scripts.phase1_measurements as p1                          # noqa: E402
    per = rs.series_for(rs.load_prices(), list(p1.UNIVERSE))
    p1_rows = {r[0]: {"run_starts_per_bar": r[3], "trips": r[1], "bars": r[2]}
               for r in p1.turnover_table(per)}
    phase1 = {}
    for f in sorted(table):
        if f not in rs.SINGLE or f not in rs.GRIDS:
            continue
        fl = n = 0
        for t in p1.UNIVERSE:
            s = per.get(t)
            if not s:
                continue
            try:
                a_, b_ = flips_now(s, f)
            except Exception as exc:                              # noqa: BLE001
                errors[f"{f}/phase1/{t}"] = repr(exc)[:200]
                continue
            fl, n = fl + a_, n + b_
        r = p1_rows.get(f, {})
        phase1[f] = {"recorded": table[f],
                     "run_starts_per_bar_etf": r.get("run_starts_per_bar"),
                     "flips_per_bar_etf": fl / n if n else None,
                     "flips_per_bar_six": out.get(f, {}).get("now_whole", {}).get("pooled")}
        print(f"P {f:22s} rec {table[f]:.4f}  etf run-starts "
              f"{r.get('run_starts_per_bar') or 0:.4f}  etf flips {phase1[f]['flips_per_bar_etf'] or 0:.4f}")
    rec = {"measured_by": "research/measure_cl955_turnover_staleness.py",
           "phase1_leg": phase1, "phase1_universe": p1.UNIVERSE,
           "basket": BASKET, "cut": CUT,
           "bars": {s: [len(cut[s]), len(series[s]), series[s][0][0], series[s][-1][0]]
                    for s in BASKET},
           "families_not_in_old_module": sorted(set(table) - set(fams)),
           "families": out, "errors": errors}
    from adaptive_apex.governance.gate_report import write_record    # noqa: E402
    Path(a.json).parent.mkdir(parents=True, exist_ok=True)
    write_record(json.dumps(rec, indent=1, default=str), a.json)
    print("errors:", len(errors))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
