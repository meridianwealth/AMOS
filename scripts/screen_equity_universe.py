"""Screen the single-equity candidates, register the diverse fifty, probe
their data. Operator-directed 2026-08-30.

Selection is result-blind: the table's composition (geography, sector,
volatility spread) was fixed before any price series was consulted, and
where the passes exceed fifty the trim rule is mechanical — cap the US
at 34 by dropping the last-listed member of its currently largest
sector, repeatedly. No return enters any choice.

Usage:
    python scripts/screen_equity_universe.py --run-on 2026-08-30
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import Counter
from dataclasses import asdict

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.compliance.equity_screen import RATIO_GAP, TABLE  # noqa: E402
from adaptive_apex.compliance.instrument_screening import (  # noqa: E402
    ScreeningVerdict)
from adaptive_apex.data_vendors.market_data import get_daily  # noqa: E402

SCREENING = REPO / "data" / "compliance" / "screening_register.jsonl"
UNIVERSE = REPO / "config" / "instrument_universe.yaml"
US_CAP = 34


def _register(symbol, verdict, basis, run_on):
    existing = set()
    if SCREENING.exists():
        for line in SCREENING.read_text(encoding="utf-8").splitlines():
            if line.strip():
                existing.add(json.loads(line)["instrument"])
    if symbol.upper() in existing:
        return
    v = ScreeningVerdict(instrument=symbol, verdict=verdict, basis=basis,
                         screened_on=run_on)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(SCREENING, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(asdict(v), ensure_ascii=False) + "\n")


def main() -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    run_on = args.run_on

    passes, n_fail, n_look = [], 0, 0
    for sym, region, sector, verdict, note in TABLE:
        if verdict == "PASS":
            _register(sym, "PASS",
                      f"business-activity clean; {note}. {RATIO_GAP}",
                      run_on)
            passes.append((sym, region, sector, note))
        elif verdict == "FAIL":
            _register(sym, "FAIL", f"business-activity screen: {note}",
                      run_on)
            n_fail += 1
        else:
            _register(sym, "NEEDS_LOOKTHROUGH", note, run_on)
            n_look += 1

    # mechanical US trim to the cap
    while sum(1 for s in passes if s[1] == "US") > US_CAP:
        us_sectors = Counter(s[2] for s in passes if s[1] == "US")
        biggest = us_sectors.most_common(1)[0][0]
        victim = next(s for s in reversed(passes)
                      if s[1] == "US" and s[2] == biggest)
        passes.remove(victim)
        print(f"  trim (US cap): {victim[0]} ({biggest})")

    selected = passes[:50]
    rows = []
    for sym, region, sector, note in selected:
        try:
            series = get_daily({"symbol": sym, "source": "eodhd",
                                "field": "adjusted_close"},
                               fetched_on=run_on)
            bars, first = len(series), series[0][0]
        except Exception as exc:
            bars, first = 0, f"NO DATA ({type(exc).__name__})"
        rows.append((sym, region, sector, bars, first))

    lines = ["", "equities_singles:   # fifty diverse single equities, "
                 "screened 2026-08-30 (addendum 135);",
             "                    # business-activity screen + certified-"
             "index membership (grade B, dated snapshot);",
             "                    # RATIO SCREENS NOT COMPUTED IN-HOUSE — "
             "fundamentals feed 403 on this subscription;",
             "                    # every pass rests on the certifying "
             "board's own ratio screens, verify on rebalance"]
    for sym, region, sector, bars, first in rows:
        lines.append(f"  - {{symbol: {sym}, source: eodhd, "
                     f"field: adjusted_close, region: {region}, "
                     f"sector: {sector}, screening: PASS-business+index, "
                     f"bars: {bars}, from: '{first}'}}")
    from adaptive_apex.governance.locked_append import open_append
    with open_append(UNIVERSE, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print(f"\nverdicts: {len(passes) + n_fail + n_look} screened — "
          f"{len(selected)} selected PASS, {n_fail} FAIL (rejected "
          f"bucket), {n_look} needs-lookthrough")
    print("regions:", dict(Counter(r for _, r, _, _, _ in rows)))
    print("sectors:", dict(Counter(s for _, _, s, _, _ in rows)))
    no_data = [r for r in rows if r[3] == 0]
    if no_data:
        print("NO DATA:", [r[0] for r in no_data])
    print(f"bars: min {min(r[3] for r in rows if r[3])}, "
          f"max {max(r[3] for r in rows)}")


if __name__ == "__main__":
    main()
