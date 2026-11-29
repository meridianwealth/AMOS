"""Screen the crypto candidates by category, verify data and venue, and
register the top-50 Sharia-screened set to the tradeable universe.

Operator-directed 2026-08-30. Order of operations, each side recorded:

1. Every candidate is screened by `crypto_category_screen` (grade-B
   practitioner framework, stated) — verdicts to the screening register
   (keyed SYMBOL-USD.CC), FAILs to the rejected bucket, never re-asked.
2. §8 stays sovereign: Group A's ten are the ratified core (not
   re-screened); Group B's four are research-only by ruling and cannot
   be promoted here, whatever their category says.
3. Every category-PASS coin is probed for EODHD daily data (a fetch is
   free) and checked against Kraken's public AssetPairs for a USD spot
   listing (the trade route; public endpoint, no key, no order path).
4. The top 50 = the ten ratified core + the top-ranked passing coins
   with data; written to `config/instrument_universe.yaml` under
   `crypto_extension`, each row carrying screening basis, bars held,
   and venue status.

Usage:
    python scripts/screen_crypto_universe.py --run-on 2026-08-30
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.compliance.crypto_category_screen import (  # noqa: E402
    CANDIDATES, CATEGORY_RULES)
from adaptive_apex.compliance.crypto_screening import (        # noqa: E402
    GROUP_A_SPOT_ROUTE, GROUP_B_RESEARCH_ONLY)
from adaptive_apex.compliance.instrument_screening import (    # noqa: E402
    ScreeningVerdict)
from adaptive_apex.data_vendors.market_data import get_daily   # noqa: E402

SCREENING = REPO / "data" / "compliance" / "screening_register.jsonl"
UNIVERSE = REPO / "config" / "instrument_universe.yaml"
TARGET = 50


def _kraken_usd_pairs() -> set:
    """Kraken's listed USD spot pairs, from the public endpoint."""
    with urllib.request.urlopen(
            "https://api.kraken.com/0/public/AssetPairs", timeout=30) as r:
        data = json.loads(r.read())
    out = set()
    for info in data.get("result", {}).values():
        ws = info.get("wsname", "")
        if ws.endswith("/USD"):
            out.add(ws.split("/")[0].upper())
    return out


def _register(symbol_cc, verdict, basis, run_on, equivalent=None):
    existing = set()
    if SCREENING.exists():
        for line in SCREENING.read_text(encoding="utf-8").splitlines():
            if line.strip():
                existing.add(json.loads(line)["instrument"])
    if symbol_cc in existing:
        return False
    v = ScreeningVerdict(instrument=symbol_cc, verdict=verdict,
                         basis=basis, screened_on=run_on,
                         equivalent=equivalent)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(SCREENING, "a", encoding="utf-8") as fh:
        from dataclasses import asdict
        fh.write(json.dumps(asdict(v), ensure_ascii=False) + "\n")
    return True


def main() -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    run_on = args.run_on

    kraken = _kraken_usd_pairs()
    print(f"kraken USD spot pairs listed: {len(kraken)}")

    passes, fails, look = [], [], []
    for sym, cat, rank in sorted(CANDIDATES, key=lambda c: c[2]):
        verdict, rule = CATEGORY_RULES[cat]
        basis = (f"category screen v1 (grade B practitioner framework, "
                 f"addendum 133): {cat} — {rule}")
        if sym in GROUP_B_RESEARCH_ONLY:
            verdict = "FAIL"
            basis = (f"§8 Group B RESEARCH-ONLY by ratified ruling; the "
                     f"category verdict ({CATEGORY_RULES[cat][0]} as "
                     f"{cat}) is recorded but the ruling governs")
        _register(f"{sym}-USD.CC", verdict, basis, run_on)
        (passes if verdict == "PASS" else
         fails if verdict == "FAIL" else look).append((sym, cat, rank))

    # data probe + venue check for the passing extension, rank order
    extension = []
    for sym, cat, rank in passes:
        if sym in GROUP_A_SPOT_ROUTE:
            continue
        try:
            series = get_daily({"symbol": f"{sym}-USD.CC",
                                "source": "eodhd"}, fetched_on=run_on)
        except Exception as exc:
            print(f"  {sym:<6} NO DATA at vendor "
                  f"({type(exc).__name__}) — excluded, recorded")
            continue
        bars = len(series)
        listed = sym in kraken
        extension.append((rank, sym, cat, bars, series[0][0], listed))
        if len(extension) + len(GROUP_A_SPOT_ROUTE) >= TARGET:
            break

    lines = ["", "crypto_extension:   # AAOIFI-style category screen v1 "
                 "(operator-directed 2026-08-30, addendum 133);",
             "                    # grade-B practitioner framework — "
             "token FUNCTION, not balance sheets;",
             "                    # §8's Group A stays the ratified core, "
             "Group B stays research-only"]
    for rank, sym, cat, bars, first, listed in extension:
        venue = ("trade_via: \"" + sym + "-USD @ kraken\""
                 if listed else
                 "trade_via: \"NOT LISTED on kraken USD spot — research "
                 "until a venue route exists\"")
        lines.append(
            f"  - {{symbol: {sym}-USD.CC, source: eodhd, "
            f"screening: PASS-category-v1-{cat}, {venue}, "
            f"bars: {bars}, from: '{first}'}}")
    from adaptive_apex.governance.locked_append import open_append
    with open_append(UNIVERSE, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    total = len(GROUP_A_SPOT_ROUTE) + len(extension)
    print(f"\ncategory verdicts: {len(passes)} pass, {len(fails)} fail "
          f"(rejected bucket), {len(look)} needs-lookthrough")
    print(f"tradeable crypto universe: {len(GROUP_A_SPOT_ROUTE)} ratified "
          f"core + {len(extension)} extension = {total}")
    kr = sum(1 for e in extension if e[5])
    print(f"kraken USD spot listed: {kr}/{len(extension)} of the extension")
    for rank, sym, cat, bars, first, listed in extension:
        print(f"  #{rank:<3} {sym:<6} {cat:<13} {bars:>5} bars from "
              f"{first}  {'kraken' if listed else 'no-venue'}")


if __name__ == "__main__":
    main()
