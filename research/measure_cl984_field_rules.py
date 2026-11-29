"""CL-984 (c), step 4 measurement leg (pre-registered, section 15): on the 14
non-US forward symbols, how often each forward-leg rule's position differs
between raw `close` and `adjusted_close`, and the annualised return gap of the
rule run on each field (each evaluated on its own field, as c0's forward stage
would). One vendor request per symbol (both fields come in one response); reads
only; prints to stdout, writes nothing. Reported with no pass or fail word.

    py -3.14 research/measure_cl984_field_rules.py --since 2016-01-01 --until 2026-11-28

The rules are the gate's own (`scripts/mc_cl984_field_choice.py` positions/ann),
imported, not copied. The vendor key is read by the estate's data layer and is
never printed.
"""
import argparse
import importlib.util
import sys
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_spec = importlib.util.spec_from_file_location(
    "mc_cl984", ROOT / "scripts" / "mc_cl984_field_choice.py")
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)

SYMBOLS = ("005930.KO", "009150.KO", "1308.HK", "ABBN.SW", "AI.PA", "ASML.AS", "BHP.AU",
           "DOL.TO", "DPLM.LSE", "IMO.TO", "PME.AU", "STN.TO", "TIH.TO")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", required=True)
    a = ap.parse_args()
    from adaptive_apex.data_vendors import aux_feeds as AF
    ad = AF._eodhd()
    print(f"{a.since}..{a.until}; per rule: share of days the position differs | "
          "ann(rule on adjusted, eval adjusted) - ann(rule on close, eval close)")
    print("symbol      bars  " + "  ".join(f"{r:<20}" for r in G.RULES))
    for sym in SYMBOLS:
        try:
            bars = ad.fetch_ohlcv(sym, date.fromisoformat(a.since), date.fromisoformat(a.until))
        except Exception as exc:                        # noqa: BLE001
            print(f"{sym:<10} ERROR {type(exc).__name__}")
            continue
        keep = [b for b in bars if b.close and b.adjusted_close]
        c = np.array([b.close for b in keep], dtype=float)
        j = np.array([b.adjusted_close for b in keep], dtype=float)
        if len(c) < 200:
            print(f"{sym:<10} {len(c):>5} too few bars")
            continue
        cells = []
        for rule in G.RULES:
            pc, pj = G.positions(c, rule), G.positions(j, rule)
            diff = float(np.mean(pc != pj))
            gap = G.ann(pj, j) - G.ann(pc, c)
            cells.append(f"{diff:6.3f} | {gap:+8.4f}   ")
        print(f"{sym:<10} {len(c):>5}  " + "  ".join(cells))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
