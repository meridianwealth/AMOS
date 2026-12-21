"""F336 / CL-1416: the (b) reader (adaptive_apex/prospecting/cutover_yield.py) on the live stores, read-only.

    py -3.14 research/data/R-CL1416/b_reader_live_measure.py --live <live root> --end YYYY-MM-DD

Today's targeting table stands in for each tick's (stated proxy, R1, as in gates d4d10c95 and 41e118d1).
"""
from __future__ import annotations

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from adaptive_apex.prospecting.creation_universe_sync import load_targeting_rows, lookup, row_symbols  # noqa: E402
from adaptive_apex.prospecting.cutover_yield import read_yield, VERSIONS  # noqa: E402
from adaptive_apex.prospecting.long_leg import read_pool  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--start", default="2026-10-01")
    ap.add_argument("--end", required=True)
    a = ap.parse_args(argv)
    live = pathlib.Path(a.live)
    rows = load_targeting_rows(str(live / "data" / "prospecting" / "targeting_table.json"))
    on = {k: True for r in rows if r.get("instrument") for k in row_symbols(str(r["instrument"]), r.get("venue"))}
    r = read_yield(read_pool(live / "data" / "trials" / "kc4_pool.jsonl"), start=a.start, end=a.end,
                   on_table=lambda inst: lookup(on, inst) is not None)
    print(f"window {a.start}..{a.end}, table rows {len(rows)}")
    for v in VERSIONS:
        print(f"  {v}: incumbent {r.incumbent[v].present}/{r.incumbent[v].n}, table {r.table[v].present}/{r.table[v].n}, weight {r.weights[v]:.4f}")
    print(f"  unclassified {r.unclassified}")
    print(f"  pooled: incumbent {r.inc_pooled}, table {r.tab_pooled}, b_passes_pooled {r.b_passes_pooled}")
    print(f"  standardised: incumbent {r.inc_std}, table {r.tab_std}")
    print(f"  {r.why}")


if __name__ == "__main__":
    main()
