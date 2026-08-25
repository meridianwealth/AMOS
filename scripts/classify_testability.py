"""Which of the 234 untested strategies can actually be RUN, and which cannot.

**TWO GATES, AND THE SECOND IS THE ONE THAT BITES.**

  1. **DATA** — does the estate hold what the signal reads? Probed, not
     recalled: EODHD `/eod` serves daily OHLCV for any listed ticker, so this
     gate is looser than it looks. What it does NOT serve is fundamentals,
     earnings dates, insider filings, intraday, options, credit spreads and
     on-chain.
  2. **MECHANISM** — does the SPEC name a computable trigger, or would running
     it require inventing one? **MAF05 is what the second gate exists for.**
     Its spec said *"MA as dynamic support/resistance; buy bounces off the MA
     in uptrend"*, the mechanism was inferred, and it ran as an exact copy of
     S096 — byte-identical results for two different strategies. A strategy
     tested on an invented mechanism is not a weak result; it is not a result.

**A STRATEGY THAT FAILS GATE 2 IS NOT "HARD".** It is unspecified, and the fix
is a specification, not effort. Recording it as NOT_TESTED with that reason is
the honest outcome and keeps it in the conviction register's denominator.

WHAT COUNTS AS SPECIFIED
========================
The spec must name a TRIGGER that can be computed from a price series without
a choice nobody made. `Params:` naming a threshold counts — the threshold's
VALUE is swept, but its existence must be stated. Phrases naming only an
intention ("hold for stable income", "trade with it") do not.

DETERMINISM
===========
Pure text classification over the library. No clock, no randomness.

Usage:
    python scripts/classify_testability.py
    python scripts/classify_testability.py --runnable
"""

from __future__ import annotations

import argparse
import collections
import pathlib
import re
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.research import strategy_library as sl  # noqa: E402
from scripts.build_conviction_register import load  # noqa: E402

#: Gate 1. Each pattern names a data class the estate does NOT hold, probed
#: against the live subscription on 2026-08-24/25.
DATA_BLOCKERS = {
    "fundamentals": r"fundamental|valuation|p/?b\b|p/?e\b|book value|roe\b|"
                    r"earnings (accel|revis|surpris|estimate|yield)|"
                    r"balance.?sheet|free cash|dividend growth|quality",
    "earnings dates": r"earnings (date|gap|announc|drift|momentum)|pead|"
                      r"post-?earnings|guidance",
    "insider / ownership": r"insider|form.?4|13[fd]\b|ownership|buyback|"
                           r"repurchase|short interest",
    "intraday": r"intraday|minute|tick data|order.?book|microstructur|"
                r"flash.?crash|point of control|volume profile|opening range",
    "options": r"option|implied vol|skew|gamma|put.?call|straddle|"
               r"vix future|term structure of vol",
    "credit spreads": r"credit spread|high.?yield|oas\b|cds\b",
    "on-chain / crypto-alt": r"on.?chain|mvrv|nupl|token unlock|funding rate|"
                             r"staking|defi|tvl\b|hash.?rate|miner",
    "analyst estimates": r"analyst|consensus|estimate revis",
    "PIT volume": r"up.?down volume|trin\b|arms index|on.?balance volume|"
                  r"accumulation.?distribution",
    "news / social text": r"news|headline|social media|twitter|reddit|"
                          r"google trend|sentiment score",
}

#: Gate 2. A trigger this estate can compute from a price series. The spec
#: must NAME one of these; the parameter value is swept, its existence is not
#: inferred.
MECHANISMS = {
    "ma_cross": r"moving average|\bma\b|\bema\b|\bsma\b|200-?day|golden cross",
    "breakout": r"breakout|donchian|channel|n-?day high|52-?week high|"
                r"new high|turtle",
    "stretch_reversion": r"stretch|overextend|revert|mean.?reversion|"
                         r"oversold|overbought|\brsi\b|z-?score|"
                         r"standard deviation|bollinger",
    "xs_momentum": r"cross-?sectional|relative strength|rank|rotation|"
                   r"momentum.*(top|best|strong)|12-?1|trailing return",
    "ts_momentum": r"time-?series momentum|trend.?follow|trend|absolute "
                   r"momentum",
    "ratio": r"ratio (signals|of|between)|copper/?gold|gold/?silver|"
             r"\bspread between\b|relative price",
    "vol_target": r"risk parity|equal.?risk|inverse.?vol|volatility target|"
                  r"vol.?scal",
    "threshold_macro": r"vix\s*[<>]|vix (above|below|>|<)\s*\d|"
                       r"yield curve invert|breakeven",
    "seasonality": r"seasonal|calendar|turn of the month|sell in may|"
                   r"santa|january effect|day.?of.?week",
}

#: Phrases that name an INTENTION rather than a trigger. Presence of one of
#: these with NO mechanism hit is the MAF05 shape.
INTENT_ONLY = r"hold .* for|allocate to|exposure to|tilt toward|" \
              r"maintain a|diversif|buy and hold|park cash"


def classify(strategy) -> dict:
    text = f"{strategy.spec} {strategy.instruments or ''}"
    blockers = [k for k, p in DATA_BLOCKERS.items()
                if re.search(p, text, re.I)]
    mechanisms = [k for k, p in MECHANISMS.items()
                  if re.search(p, text, re.I)]
    intent_only = bool(re.search(INTENT_ONLY, text, re.I)) and not mechanisms

    if blockers:
        return {"verdict": "BLOCKED_DATA", "why": "; ".join(blockers),
                "mechanisms": mechanisms}
    if not mechanisms:
        return {"verdict": "NOT_SPECIFIED",
                "why": ("the spec names an intention, not a trigger"
                        if intent_only else
                        "no computable trigger named in the spec"),
                "mechanisms": []}
    return {"verdict": "RUNNABLE", "why": "", "mechanisms": mechanisms}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runnable", action="store_true")
    args = ap.parse_args()

    reg = load()
    lib = {s.strategy_id: s for s in sl.strategies()}
    untested = [e for e in reg.entries if e.outcome.value == "NOT_TESTED"]

    rows = []
    for e in untested:
        s = lib[e.strategy_id]
        rows.append((e, s, classify(s)))

    counts = collections.Counter(c["verdict"] for _, _, c in rows)
    print(f"UNTESTED: {len(rows)}\n")
    for k, v in counts.most_common():
        print(f"  {k:<16} {v:>4}")

    runnable = [(e, s, c) for e, s, c in rows if c["verdict"] == "RUNNABLE"]
    print(f"\nRUNNABLE, in conviction order: {len(runnable)}")
    fams = collections.Counter(m for _, _, c in runnable
                               for m in c["mechanisms"])
    print("  mechanisms named (a strategy may name several):")
    for k, v in fams.most_common():
        print(f"    {k:<20} {v:>4}")

    if args.runnable:
        print()
        for e, s, c in runnable:
            print(f"  #{e.test_rank:<4} {e.strategy_id:6} conv "
                  f"{e.conviction}  [{'+'.join(c['mechanisms'])}]")
            print(f"         {str(s.spec)[:82]}")
        return 0

    print("\n  BLOCKED_DATA by cause:")
    bl = collections.Counter(
        w for _, _, c in rows if c["verdict"] == "BLOCKED_DATA"
        for w in c["why"].split("; "))
    for k, v in bl.most_common():
        print(f"    {k:<22} {v:>4}")
    print("\n  NOT_SPECIFIED by reason:")
    ns = collections.Counter(c["why"] for _, _, c in rows
                             if c["verdict"] == "NOT_SPECIFIED")
    for k, v in ns.most_common():
        print(f"    {v:>4}  {k}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
