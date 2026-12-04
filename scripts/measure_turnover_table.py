"""Reproduce `loop_background.TURNOVER` from each entry's own basis, and print the trace each figure stands on
(F260 / CL-955, CL-965; R-CL955-1 RULED, ledger addendum 1609).

    py -3.14 scripts/measure_turnover_table.py --as-of YYYY-MM-DD --cache <data/cache> [--json OUT]
        [--family F ...]

READ-ONLY. Positions only: no return, no holdout boundary, no cost is read, and nothing is written but `--json`.

For every entry whose `TURNOVER_BASIS.script` names THIS script, it measures flips per bar of the family's
GRID candidate on the entry's basket, bar size, window and aggregate (`turnover_basis.flips_per_bar`), and
reports the figure beside the recorded one with `rule_trace` of the code it ran. An entry whose basis this
script cannot run (another bar size, or a rule that reads more than closes) is listed with the reason, never
skipped silently.

* `source="frozen"`: the ETF basket from `artifacts/gtaa5_basket_prices_raw.csv` alone (tracked in git),
  aligned by `run_specifications.series_for`: the basket addendum 99 measured, reproducible in the sealed suite.
* `source="cache"`: `held_book.load_adjusted_series` on `--cache` (the live cache; the figure moves with the
  data, R-CL955 E3 D1: at most 2.64% in a year).

No clock (S8): the date on the record is `--as-of`.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs                                     # noqa: E402
from adaptive_apex.research.turnover_basis import flips_per_bar, rule_trace  # noqa: E402

ETF_FILE = REPO / "artifacts" / "gtaa5_basket_prices_raw.csv"
THIS = "scripts/measure_turnover_table.py"


def load_frozen(basket) -> dict:
    """The frozen ETF prices, parsed as `run_specifications.load_prices` parses them, aligned to one calendar."""
    out: dict = {}
    with ETF_FILE.open(encoding="utf-8") as fh:
        reader = csv.reader(fh)
        cols = next(reader)[1:]
        for row in reader:
            if not row or not row[0]:
                continue
            for t, v in zip(cols, row[1:]):
                if t and v not in (None, ""):
                    out.setdefault(t, {})[row[0]] = float(v)
    missing = [t for t in basket if t not in out]
    if missing:
        raise SystemExit(f"frozen basket names missing from {ETF_FILE.name}: {missing}")
    return rs.series_for(out, list(basket))


def load_cache(basket, cache) -> dict:
    from adaptive_apex.research.held_book import load_adjusted_series
    return {n: load_adjusted_series(n, cache) for n in basket}


def runnable(basis) -> str | None:
    """None when this script can reproduce the entry, else why not."""
    if basis.script != THIS:
        return f"its script is {basis.script}"
    if basis.bar_size != "1d":
        return f"bar size {basis.bar_size}: this script reads daily closes only"
    return None


def measure(family: str, basis, cache) -> dict:
    series = load_frozen(basis.basket) if basis.source == "frozen" else load_cache(basis.basket, cache)
    fn, cand = rs.SINGLE[family], rs.GRIDS[family][1]
    m = flips_per_bar(fn, cand, series, warmup=rs.WARMUP, window=basis.window, aggregate=basis.aggregate,
                      through=basis.through)
    return {**m, "trace": rule_trace(fn, cand)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--cache", default=None)
    ap.add_argument("--json", default=None)
    ap.add_argument("--family", action="append", default=None)
    a = ap.parse_args(argv)
    import scripts.loop_background as lb
    rows, skipped = {}, {}
    for fam in sorted(a.family or lb.TURNOVER_BASIS):
        basis = lb.TURNOVER_BASIS[fam]
        why = runnable(basis)
        if why:
            skipped[fam] = why
            print(f"SKIP {fam:22s} {why}")
            continue
        if basis.source == "cache" and not a.cache:
            skipped[fam] = "needs --cache"
            print(f"SKIP {fam:22s} needs --cache")
            continue
        m = measure(fam, basis, a.cache)
        rec = lb.TURNOVER[fam]
        rows[fam] = {"recorded": rec, "measured": m["value"], "rounded": round(m["value"], 4),
                     "reproduced": round(m["value"], 4) == rec,
                     "ratio_to_recorded": m["value"] / rec if rec else None,
                     "flips": m["flips"], "bars": m["bars"], "per_name": m["per_name"],
                     "trace": m["trace"], "basis": basis.as_record()}
        print(f"{'SAME' if rows[fam]['reproduced'] else 'DIFF'} {fam:22s} recorded {rec:.4f}  "
              f"measured {m['value']:.6f}  x{rows[fam]['ratio_to_recorded']:.3f}  trace {m['trace'][:12]}")
    out = {"measured_by": THIS, "as_of": a.as_of, "cache": a.cache, "warmup": rs.WARMUP,
           "rows": rows, "not_run": skipped}
    if a.json:
        from adaptive_apex.governance.gate_report import write_record
        written = write_record(json.dumps(out, indent=1, sort_keys=True) + "\n", a.json)
        print(f"record: {written}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
