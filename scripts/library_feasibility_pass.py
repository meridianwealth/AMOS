"""What could be tested TODAY, across the 144 strategies nobody has assessed.

**THE GAP, NAMED (R3).** 244 strategies; 7 tested. The bottleneck was assumed
to be data and rulings, and it is not: 81 are rejected, 19 are the assessed
queue, and **144 have never been adjudicated or feasibility-assessed at all**
— 107 at verdict `review`, 37 slotted with no feasibility level. Nobody has
looked at what they would need.

Worse, the 37 that WERE slotted were assessed against a stack that did not yet
hold point-in-time membership, a survivorship-free breadth series, a
participation series or any macro data. Their assessments are stale in the
direction that matters: they may be testable now and nothing would say so.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT SCORES AGAINST A MEASURED STACK, NOT A REMEMBERED ONE.** Every capability
below was probed against the live subscription on 2026-08-24, and the probe is
recorded next to the verdict. An inventory written from memory is how the S023
README came to say point-in-time constituents were "confirmed unavailable from
EODHD" when the truth was that our PLAN does not carry them.

**IT SEPARATES THREE THINGS A SINGLE WORD WOULD HIDE.** "Blocked" covers a
strategy needing a vendor we do not pay for, a strategy needing a ruling only
Hussain can give, and a strategy nobody has read. They need different actions
from different people, so they are reported separately.

**IT ASSIGNS NO FEASIBILITY LEVEL.** That is a governance act — the existing
levels trace to Hussain's 2026-07-31 rulings. This produces the EVIDENCE an
assessment would rest on: what the strategy needs, whether the stack holds it,
and what remains. The level itself is not ours to set.

DETERMINISM
===========
No clock: capabilities are a declared table, dated, not probed at import.
Classification is the existing rule list, applied in order.

Usage:
    python scripts/library_feasibility_pass.py
    python scripts/library_feasibility_pass.py --testable   # the shortlist
"""

from __future__ import annotations

import argparse
import collections
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.research import strategy_library as sl  # noqa: E402
from scripts.library_data_requirements import classify  # noqa: E402

#: **MEASURED 2026-08-24 against the live subscription**, not recalled.
#: value = (held?, what was probed and what came back)
STACK = {
    "OHLCV": (True,
              "EODHD /eod — 806 PIT tickers cached 2010-2026, any symbol on "
              "demand. Verified."),
    "BREADTH": (True,
                "BUILT THIS WEEK. sp500_breadth_daily_pit.csv, 3,926 rows "
                "from 2011-01-04 over point-in-time membership, plus the "
                "%-below-200dMA participation series, 3,932 days."),
    "MACRO": (True,
              "FRED wired. VIXCLS/T10YIE/T10Y2Y/DFF/CPIAUCSL return full "
              "history. PARTIAL: BAMLH0A0HYM2 (ICE BofA HY OAS) serves only "
              "793 rows from 2023-08-25 whatever window is asked — appears "
              "licence-restricted on the keyless endpoint. A free FRED API "
              "key may lift it."),
    "EVENTS / CORP ACTIONS": (
        "PARTIAL",
        "EODHD /div and /splits BOTH REACHABLE on this plan — dividends "
        "carry declarationDate, recordDate, paymentDate back to 2012. "
        "BUT /calendar/earnings is 403, so earnings DATES are absent: an "
        "event study on dividends or splits is possible today; one on "
        "earnings is not."),
    "SENTIMENT / ALT": (
        "PARTIAL",
        "EODHD /sentiments REACHABLE — 2,181 daily rows per symbol back to "
        "2016-02-19, with count and normalized score. BUT /news ignores its "
        "`from` parameter and returns only current items, so headline-level "
        "history is absent. Aggregate daily sentiment yes; news-event "
        "studies no. Starts 2016, five years after the price window."),
    "FUNDAMENTALS": (False,
                     "EODHD /fundamentals returns 403 on this plan — for "
                     "AAPL as well as for the index, so it is a plan limit "
                     "not a data limit. Fundamentals Data Feed, GBP "
                     "59.99/month, is the cheapest tier carrying it."),
    "INSIDER / OWNERSHIP": (False,
                            "EODHD /insider-transactions returns 403. Same "
                            "tier as fundamentals."),
    "INTRADAY": (False,
                 "EODHD /intraday returns 403; this plan is EOD only. A "
                 "different product or vendor entirely."),
    "UNCLASSIFIED": (None,
                     "the classifier ABSTAINED — the spec names no data type "
                     "it recognises. Needs a human read, and that is a "
                     "finding about the spec, not about the stack."),
}


def disposition(strategy) -> tuple:
    """(bucket, requirement, note). Buckets are actions, not adjectives."""
    req = classify(strategy)[0]
    held, why = STACK[req]

    if held is None:
        return "READ THE SPEC", req, "classifier abstained"
    if held is False:
        return "BLOCKED — VENDOR", req, why.split(".")[0]
    if not strategy.instruments_ruled:
        # **TWO DIFFERENT GATES, AND COLLAPSING THEM WASTES THE RULING.** A
        # `slot` verdict means the panel already wants the strategy, so the
        # only thing missing is which instruments it trades — one ruling and
        # it is testable. A `review` verdict means the panel has not decided
        # whether to pursue it at all; ruling its universe first would be
        # specifying something that may never be built.
        if strategy.slotted:
            return "NEEDS AN INSTRUMENT RULING", req, \
                "slotted, data held, no instrument cell — one ruling from live"
        return "NEEDS ADJUDICATION FIRST", req, \
            "verdict is `review`: the panel has not decided to pursue it"
    return ("TESTABLE NOW" if held is True else "TESTABLE — PARTIAL DATA"), \
        req, why.split(".")[0]


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--testable", action="store_true")
    args = ap.parse_args()

    lib = sl.strategies()
    unassessed = [s for s in lib
                  if s.feasibility_level is None and str(s.verdict or "")
                  .strip().lower().startswith(("slot", "review"))]

    rows = [(s,) + disposition(s) for s in unassessed]
    buckets = collections.Counter(b for _, b, _, _ in rows)

    print(f"THE UNASSESSED {len(unassessed)}  —  what stands in the way\n")
    for b, n in buckets.most_common():
        print(f"  {b:<24} {n:>4}")

    print("\nby requirement, within each bucket:")
    per = collections.Counter((b, r) for _, b, r, _ in rows)
    for (b, r), n in sorted(per.items(), key=lambda x: (-x[1], x[0])):
        print(f"  {b:<24} {r:<22} {n:>4}")

    ready = [x for x in rows if x[1] == "NEEDS AN INSTRUMENT RULING"]
    print(f"\n{'='*74}")
    print(f"ONE RULING FROM TESTABLE — slotted, data already held: {len(ready)}")
    print(f"{'='*74}")
    print("These carry a `slot` verdict, so the panel already wants them, and\n"
          "the stack already holds what they read. The only thing missing is\n"
          "which instruments they trade — the cheapest unblock in the library.\n")
    for st, b, r, note in sorted(ready, key=lambda x: (x[2], x[0].strategy_id)):
        print(f"  {st.strategy_id:6} [{r:<22}] {str(st.spec)[:72]}")
    if args.testable:
        return 0

    print(f"\n{'='*70}\nBLOCKED ON A VENDOR — the purchase decision\n{'='*70}")
    byreq = collections.defaultdict(list)
    for s, b, r, _ in rows:
        if b == "BLOCKED — VENDOR":
            byreq[r].append(s.strategy_id)
    for r, ids in sorted(byreq.items(), key=lambda x: -len(x[1])):
        print(f"  {r:<22} {len(ids):>3}   {STACK[r][1][:88]}")
        print(f"         {', '.join(sorted(ids))[:150]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
