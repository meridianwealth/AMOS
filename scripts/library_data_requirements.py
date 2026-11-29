"""What data each of the 244 library strategies needs — derived, auditable.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Only 19 of 244 strategies carry a
`Feasibility 3 — data type(s) required` assessment. The other 225 have never
been costed, so every vendor argument made to date has been an argument about
8% of the library while sounding like an argument about the library.

**What was done in its absence:** a vendor comparison scored against the 19
queued candidates, which are 9 EOD-only, 4 fundamentals, 2 insider, and so on
— a profile that says "buy fundamentals". The full 244 is 61 Multi, 47 Eq, 29
Crypto, 18 Commodities, 6 Rates, 5 FX. Those are different questions with
different vendors, and the smaller sample was never representative.

WHAT THIS DOES, AND WHAT IT REFUSES TO DO
==========================================
It classifies the DATA TYPE each spec implies. That is a technical reading of
a sentence, and it is checkable — every classification carries the rule that
fired and the phrase that triggered it.

**IT DOES NOT FILL `Feasibility 1` OR `2`.** Those carry RULINGS — the
existing cells read *"RESOLVED (Hussain, 2026-07-31, Section F)"* and name
instruments and venues. Deriving an instrument set from a spec would put a
tester's opinion where an operator's ruling belongs, which is the exact error
that produced the S076 result on a universe nobody chose.

**IT DOES NOT WRITE TO THE WORKBOOK.** The scorecard is the source of truth;
this reads it and reports. A derived column written back would become
indistinguishable from an assessed one within a week.

**IT ABSTAINS.** A spec that matches no rule is reported UNCLASSIFIED rather
than defaulted to OHLCV. The default would be right most of the time, which is
precisely what makes it dangerous: the wrong ones would be invisible.

DETERMINISM
===========
Rules are ordered and fixed; no clock, no randomness. Two runs agree.

Usage:
    python scripts/library_data_requirements.py
    python scripts/library_data_requirements.py --unclassified
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.research import strategy_library as sl  # noqa: E402

#: Ordered rules. **First match wins, and order encodes cost**: a strategy
#: needing fundamentals AND prices is reported under fundamentals, because
#: that is the requirement that decides a purchase.
#:
#: Each entry is (bucket, pattern, why). `why` is printed with the match so a
#: reader can dispute the classification rather than take it on trust.
RULES = [
    ("INTRADAY", r"\bintraday\b|\b\d+\s*-?\s*(?:min|minute)\b|scalp|flash-crash|"
                 r"\b\d+\s*-\s*\d+\s*min\b",
     "sub-daily bars or an explicitly intraday mechanism"),

    # **`quality`, `profitab`, `accrual` and bare `payout` WERE HERE AND ARE
    # REMOVED.** They matched "Flight to Quality" (Treasuries), "Developer
    # Commit Activity" (crypto) and "Gas Fee / Network Activity" — prose
    # using a word the rule had claimed as a financial term. That is the same
    # defect this estate has now recorded three times: a control scanning
    # prose for a word the prose legitimately uses. Every pattern below names
    # a FILING LINE ITEM or a ratio built from one.
    ("FUNDAMENTALS", r"\bP/B\b|\bB/M\b|\bE/P\b|\bP/E\b|\bROE\b|\bROA\b|"
                     r"book value|earnings surprise|\bSUE\b|debt-equity|"
                     r"debt/equity|balance sheet|free cash flow|\bFCF\b|"
                     r"dividend yield|payout ratio|value composite|piotroski|"
                     r"altman|valuation multiple|earnings yield|"
                     r"revenue growth|profit margin|fundamental|"
                     # A factor strategy names the FACTOR, not the field it is
                     # built from — "value+momentum hybrid: combine cheapness
                     # with positive momentum" needs P/B and never says so.
                     # These terms are the factor names whose inputs ARE
                     # financial-statement fields.
                     r"cheapness|value factor|factor value|"
                     r"small-?cap.{0,20}premium|size factor",
     "an issuer financial-statement line item or a ratio built from one"),

    ("INSIDER / OWNERSHIP", r"insider|form[- ]4|institutional (?:owner|holding)|"
                            r"13f|short interest|congress",
     "filings about who holds or trades the security"),

    ("EVENTS / CORP ACTIONS", r"earnings (?:announce|calendar|date)|"
                              r"reconstitution|index (?:addition|deletion|"
                              r"rebalanc\w*)|s&p rebalance|russell|\bIPO\b|merger|spin-?off|buyback|"
                              r"guidance|8-K|delisting",
     "a dated corporate or index event"),

    ("BREADTH", r"advance/decline|\bA/D\b|mcclellan|up/down volume|"
                r"breadth|new highs?[- ]new lows?|percent above",
     "a statistic computed ACROSS a universe, not one instrument"),

    ("MACRO", r"\bVIX\b|yield curve|credit spread|\bFRED\b|inflation|\bCPI\b|"
              r"rates? differential|term structure|unemploy|\bPMI\b",
     "an economic or volatility series outside the price feed"),

    ("SENTIMENT / ALT", r"sentiment|narrative|social|news|google trend|"
                        r"funding rate|open interest|on-chain|\bNVT\b|"
                        r"hash rate|whale|positioning|\bCOT\b",
     "alternative data outside price, fundamentals and filings"),

    ("OHLCV", r"\bMA\b|moving average|\bSMA\b|\bEMA\b|breakout|channel|"
              r"momentum|reversion|\bRSI\b|\bATR\b|\bMACD\b|bollinger|"
              r"keltner|donchian|ichimoku|candle|pattern|volatility|trend|"
              r"volume|rotation|ratio|spread|carry|seasonal|gap|gann|gann|"
              r"renko|gann|pivot|support|resistance|stochastic|\bADX\b|"
              r"parabolic|drawdown|risk[- ]parity|allocation|hedge|correlat",
     "price, volume or a statistic derived from them"),
]

COMPILED = [(b, re.compile(p, re.I), w) for b, p, w in RULES]


def classify(strategy) -> tuple:
    """Return (bucket, why, matched_phrase). Never guesses."""
    # **`archetype` IS DELIBERATELY EXCLUDED.** It is a TAXONOMY LABEL, and
    # its vocabulary overlaps the thing being tested for: S154's family is
    # "Fundamental factor & quality-value" while its own human assessment
    # reads "OHLCV daily only". Classifying on it matched the family's name
    # rather than the strategy's need — the same shape as the `quality`
    # false positives, one field over. Only `spec` states the mechanism.
    text = " ".join(str(x or "") for x in (strategy.spec, strategy.asset_class))
    for bucket, pattern, why in COMPILED:
        m = pattern.search(text)
        if m:
            return bucket, why, m.group(0)
    return "UNCLASSIFIED", "no rule matched", ""


def validate() -> int:
    """**THE CONTROL.** 19 strategies carry a human `Feasibility 3`. The
    classifier is scored against them, because a derived column nobody
    checked is a guess wearing a table.
    """
    ws = sl._load()['Strategy scorecard']
    hdr = [str(c.value or '') for c in next(ws.iter_rows(min_row=1, max_row=1))]
    i3 = next(i for i, h in enumerate(hdr) if h.startswith('Feasibility 3'))
    human = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        sid = str(row[0] or '').split(' ')[0]
        txt = str(row[i3] or '')
        if txt.strip():
            human[sid] = txt

    # The human cell states the BINDING requirement in prose; map it to a
    # bucket by the same evidence-first standard.
    def human_bucket(t):
        t = t.upper()
        # **NEGATION FIRST.** S098's cell reads "OHLCV daily (volatility
        # computed from price history) - NO FUNDAMENTALS NEEDED", and a
        # substring test scored it FUNDAMENTALS. The mapper was reading a
        # denial as an assertion — the same defect as matching prose for a
        # word the prose uses to say the opposite.
        if 'NO FUNDAMENTALS' in t or 'NO FUNDAMENTAL ' in t:
            return 'OHLCV'
        if 'INTRADAY' in t: return 'INTRADAY'
        if 'INSIDER' in t: return 'INSIDER / OWNERSHIP'
        if 'EARNINGS-SURPRISE' in t or 'SUE' in t: return 'FUNDAMENTALS'
        if 'FUNDAMENTALS' in t or 'P/B' in t or 'ROE' in t: return 'FUNDAMENTALS'
        if 'RECONSTITUTION' in t or 'INDEX ADDITION' in t: return 'EVENTS / CORP ACTIONS'
        if 'BREADTH' in t or 'ADVANCE/DECLINE' in t: return 'BREADTH'
        if 'FRED' in t: return 'MACRO'
        if 'OHLCV' in t: return 'OHLCV'
        return None

    by_id = {s.strategy_id: s for s in sl.strategies()}
    agree = disagree = skipped = 0
    rows = []
    for sid, txt in sorted(human.items()):
        want = human_bucket(txt)
        if want is None or sid not in by_id:
            skipped += 1; continue
        got, _, phrase = classify(by_id[sid])
        if got == want:
            agree += 1
        else:
            disagree += 1
            rows.append((sid, want, got, phrase, txt[:58]))
    total = agree + disagree
    print(f"VALIDATION against {total} human assessments")
    print(f"  agree    : {agree}  ({100*agree/total if total else 0:.0f}%)")
    print(f"  disagree : {disagree}")
    if skipped:
        print(f"  skipped  : {skipped} (human cell states a requirement this "
              f"mapping does not express)")
    for sid, want, got, phrase, txt in rows:
        print()
        print(f"  {sid}: human={want}  derived={got}  [matched: {phrase!r}]")
        print(f"    human cell: {txt}")
    return 0


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--unclassified", action="store_true",
                    help="list the specs no rule matched")
    ap.add_argument("--bucket", help="list strategies in one bucket")
    ap.add_argument("--validate", action="store_true",
                    help="score the classifier against the 19 human assessments")
    args = ap.parse_args()

    if args.validate:
        return validate()

    strategies = sl.strategies()
    assessed = {s.strategy_id for s in strategies
                if s.feasibility_level is not None}

    buckets = defaultdict(list)
    for s in strategies:
        bucket, why, phrase = classify(s)
        buckets[bucket].append((s, why, phrase))

    if args.unclassified:
        for s, _, _ in buckets["UNCLASSIFIED"]:
            print(f"{s.strategy_id:<7} {str(s.asset_class)[:12]:<12} "
                  f"{str(s.spec)[:96]}")
        return 0

    if args.bucket:
        for s, why, phrase in buckets[args.bucket.upper()]:
            mark = "*" if s.strategy_id in assessed else " "
            print(f"{mark}{s.strategy_id:<7} {str(s.asset_class)[:12]:<12} "
                  f"[{phrase}] {str(s.spec)[:70]}")
        return 0

    total = len(strategies)
    print(f"LIBRARY DATA REQUIREMENTS — all {total} strategies")
    print(f"({len(assessed)} carry a human Feasibility 3; the rest are "
          f"derived here)\n")
    order = [b for b, _, _ in RULES] + ["UNCLASSIFIED"]
    print(f"{'requirement':<22} {'n':>4} {'%':>6}  {'of which assessed':>18}")
    for b in order:
        rows = buckets.get(b, [])
        if not rows:
            continue
        n_assessed = sum(1 for s, _, _ in rows if s.strategy_id in assessed)
        print(f"{b:<22} {len(rows):>4} {100*len(rows)/total:>5.1f}% "
              f"{n_assessed:>18}")

    # What a vendor must cover, cumulatively, cheapest-first.
    print("\nCUMULATIVE COVERAGE, cheapest requirement first:")
    running = 0
    for b in ("OHLCV", "BREADTH", "MACRO", "FUNDAMENTALS",
              "EVENTS / CORP ACTIONS", "INSIDER / OWNERSHIP",
              "SENTIMENT / ALT", "INTRADAY"):
        running += len(buckets.get(b, []))
        print(f"  + {b:<22} -> {running:>3} of {total} "
              f"({100*running/total:>5.1f}%)")

    n_unc = len(buckets.get("UNCLASSIFIED", []))
    if n_unc:
        print(f"\n{n_unc} UNCLASSIFIED — run with --unclassified. These are "
              "abstentions, not zeroes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
