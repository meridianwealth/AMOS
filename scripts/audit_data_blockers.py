"""Which data-blocked strategies need data they never actually ask for?

**THE DEFECT.** `data_blocker` names the series a strategy is waiting on. For
a large share of the library it names something the strategy does not use:

    MAF02  'require MA slope up before entering'   -> blocked on FUNDAMENTALS
           its own E9 reads `close > SMA(N)`
    S022   'Bollinger squeeze precedes expansion'  -> blocked on OPTIONS
           its own E9 reads `close >= highest close of the prior N bars`
    S064   'Darvas box breakout'                   -> blocked on ON-CHAIN
    S208   'rounding-bottom accumulation'          -> blocked on FUNDAMENTALS

Each has a family the runner implements, a concrete E9 already written, an
instrument, and a blocker naming data it never reads. They are runnable today.

**THE THIRD INSTANCE OF ONE SHAPE.** Found 2026-08-25, after the boilerplate
`basis` (19 specs given a reason describing a ratio when they were chart
patterns and hedge baskets) and the class-default instruments (S105's
'floating-rate notes to defend against rising rates' assigned TLT, the most
rate-sensitive asset held). In all three, a FIELD ASSERTED SOMETHING UNTRUE
ABOUT ITS SUBJECT, and in all three the assertion read as though it had been
checked.

A wrong blocker is the costly direction: it makes a runnable strategy look
like it needs a purchase. Fourteen strategies were cited as justification for
a GBP 59.99/month data subscription. Some of them do not need it.

**THE TEST APPLIED HERE.** A strategy is runnable if its resolved E9 and E10
read ONLY from the price series the estate already holds. That is decidable
from the E-fields themselves — no judgement about what the prose 'really
means', which is the inference that produced the 74-collapse.

DETERMINISM: no clock, no randomness. Reads, prints, writes nothing.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import scripts.run_specifications as R  # noqa: E402

SPEC_FILE = REPO / "data" / "specifications" / "section_e_library_2026-08-25.json"

#: **THE RULES THE RUNNER IMPLEMENTS READ CLOSES AND NOTHING ELSE.** Taken
#: from the source rather than assumed: every function in `SINGLE` indexes
#: `s[i][1]`, the close, and no other field exists on the series.
PRICE_ONLY_E9 = (
    r"close\s*>\s*SMA",
    r"close\s*>=\s*highest close",
    r"trailing N-bar return",
    r"close\s*<=?\s*SMA",
    r"RSI\(",
    r"rank on trailing return",
    r"z-score|stretch|standard deviations? (?:below|above)",
    r"calendar|turn of the month|day of month",
    r"inverse[- ]volatility|volatility[- ]target",
)

#: Data a price series genuinely cannot supply. A strategy naming one of these
#: IN ITS OWN E-FIELDS is honestly blocked.
REALLY_NEEDS = {
    "intraday": r"intraday|session|volume profile|TPO|order book|L2|tick",
    "volume": r"\bvolume\b|TRIN|arms index|up/down volume|advancing",
    "fundamentals": r"earnings|analyst|estimate|book value|P/E|dividend yield|"
                    r"buyback|insider|short interest|float",
    "on-chain": r"on-chain|hash rate|gas |burn rate|wallet|halving|unlock|"
                r"stablecoin|peg\b",
    "options": r"option|implied vol|\bIV\b|term structure|VIX",
    "cross-sectional universe": r"top third|across a universe of names|"
                                r"sector rotation across",
}


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    from adaptive_apex.research.library_retired import refuse
    refuse("scripts/audit_data_blockers.py")     # CL-575
    doc = json.loads(SPEC_FILE.read_text(encoding="utf-8"))
    have = set(R.load_prices())

    runnable, honest, no_rule = [], [], []
    for s in doc["specifications"]:
        if s["data_verdict"] != "BLOCKED_DATA":
            continue
        e9 = s["E9_entry"]
        if e9["precedence"] == "SPEC_SILENT" or not e9.get("value"):
            continue
        if s["family"] not in R.GRIDS:
            no_rule.append((s["strategy_id"], s["family"]))
            continue
        inst = s["E_INSTRUMENT"].get("value")
        inst = inst if isinstance(inst, list) else ([inst] if inst else [])
        if not inst or any(t not in have for t in inst):
            honest.append((s["strategy_id"], "no prices for "
                           + "/".join(t for t in inst if t not in have)
                           or "no instrument", s["data_blocker"]))
            continue

        # Does anything in the RESOLVED rule need data we lack?
        fields = " ".join(str(s[f].get("value") or "")
                          for f in ("E9_entry", "E10_exit", "E11_horizon"))
        need = [k for k, pat in REALLY_NEEDS.items()
                if re.search(pat, fields, re.I)]
        price_only = any(re.search(p, fields, re.I) for p in PRICE_ONLY_E9)

        if need:
            honest.append((s["strategy_id"], "rule reads " + "/".join(need),
                           s["data_blocker"]))
        elif price_only:
            runnable.append((s["strategy_id"], s["family"], "/".join(inst),
                             s["data_blocker"], s["spec_text"][:46]))
        else:
            honest.append((s["strategy_id"], "rule not recognised as "
                           "price-only", s["data_blocker"]))

    print("=" * 78)
    print(f"BLOCKED BUT RUNNABLE — the rule reads only prices we hold "
          f"({len(runnable)})")
    print("=" * 78)
    print(f"  {'id':<7}{'family':<18}{'inst':<10}{'blocker says':<24}spec")
    for sid, fam, inst, blk, txt in sorted(runnable):
        print(f"  {sid:<7}{fam:<18}{inst[:9]:<10}{(blk or '')[:23]:<24}{txt}")

    print()
    print(f"HONESTLY BLOCKED ({len(honest)})")
    for sid, why, blk in sorted(honest):
        print(f"  {sid:<7}{why[:44]:<46}{(blk or '')[:28]}")

    if no_rule:
        print()
        print(f"NO RULE IMPLEMENTED FOR THE FAMILY ({len(no_rule)})")
        for sid, fam in sorted(no_rule):
            print(f"  {sid:<7}{fam}")

    print()
    print(f"  {len(runnable)} strategies are waiting on data they never read.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
