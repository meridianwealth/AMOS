"""Give each blocked strategy a blocker that names what it actually needs.

**THE DEFECT, THIRD INSTANCE OF ONE SHAPE.** `data_blocker` is the field a
purchasing decision reads. For most of the blocked library it named something
the strategy does not use — the same failure as the boilerplate `basis` (19
specs told they were ratios when they were chart patterns) and the
class-default instruments (S105's floating-rate notes assigned TLT).

Re-derived 2026-08-25 against the 39 tickers now loadable, by reading each
spec's own words rather than its label. Three groups fall out, and only one of
them is about money:

**A — NO RULE IS IMPLEMENTED. The data is already here.** Seven strategies are
labelled as waiting on fundamentals, options or on-chain feeds when what they
lack is a rule form nobody has written. A Bollinger squeeze needs band-width
contraction; the runner has Donchian. No purchase supplies it.

**B — BLOCKED ON A SHARIA SCREEN, NOT ON DATA.** Four strategies name an
instrument that WAS FETCHED on 2026-08-25 and sits at UNDECIDABLE pending an
AAOIFI ratio screen on holdings the estate does not hold. The price series
exists. Calling these data-blocked hides that the obstacle is eligibility.

**C — GENUINELY WAITING ON DATA.** The rest, with the specific series named
rather than a category.

**WHY THE DISTINCTION IS LOAD-BEARING.** Fourteen strategies were cited as
justification for a GBP 59.99/month subscription. On the corrected labels, the
fundamentals tier buys far fewer than that, and seven of the "blocked" set
need an afternoon of rule-writing instead.

**NO VERDICT CHANGES HERE.** Every strategy stays exactly as runnable or
blocked as it was. Only the stated reason changes.

DETERMINISM: no clock, no randomness. Declared table, reported in full.
"""
from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SPEC_FILE = REPO / "data" / "specifications" / "section_e_library_2026-08-25.json"

#: strategy -> (group, corrected blocker)
LABELS = {
    # ── A: no rule implemented; the data is already here ────────────────────
    "S022": ("NO_RULE", "NO RULE IMPLEMENTED: a Bollinger squeeze is a "
             "BAND-WIDTH CONTRACTION followed by expansion. The runner has "
             "Donchian, which detects the breakout and not the squeeze. Needs "
             "no options data — the previous label said 'options' and no "
             "option datum appears in the specification. The assigned "
             "instrument VXX is also wrong for a general squeeze rule."),
    "S098": ("NO_RULE", "NO RULE IMPLEMENTED: the low-volatility anomaly ranks "
             "a UNIVERSE by realised volatility and holds the lowest. That is "
             "computable from the 39 price series now loaded; what is missing "
             "is a cross-sectional rank-by-volatility rule. Previous label "
             "said 'options'; the strategy reads no options. Assigned "
             "instrument VXX is wrong — it is a single volatility ETN, not a "
             "universe to rank."),
    "S125": ("NO_RULE", "NO RULE IMPLEMENTED: the Hull moving average is a "
             "specific weighted construction and its VELOCITY is the slope of "
             "that line. Price-only; no fundamentals are read. Also carries no "
             "instrument."),
    "S166": ("NO_RULE", "NO RULE IMPLEMENTED: MACD is a difference of two "
             "EMAs against a signal line. Price-only. The previous label said "
             "'options'."),
    "S208": ("NO_RULE", "NO RULE IMPLEMENTED: a rounding bottom is a SHAPE — a "
             "gradual curved base — and no implemented rule detects shape. "
             "Price-only data; the previous label said 'fundamentals'. "
             "Deliberately NOT tested as Donchian: a channel breakout detects "
             "no shape, so it would test something else (MAF05)."),
    "S252": ("NO_RULE", "NO RULE IMPLEMENTED: a volatility-contraction "
             "pattern is a sequence of TIGHTENING ranges before a breakout, "
             "with volume dry-up. Needs a contraction detector and volume; "
             "the previous label said 'on-chain / crypto-alt', which this "
             "1990s equity chart technique does not read."),
    "S271": ("NO_RULE", "NO RULE IMPLEMENTED: a logarithmic-regression "
             "corridor is a fitted log-linear channel, not an N-bar extreme. "
             "Price-only data — the previous label said 'fundamentals; "
             "on-chain'. This is the ONE blocked strategy that a rule build "
             "alone would unblock."),
    # ── B: blocked on the screen, not on data ───────────────────────────────
    "S018": ("SCREEN", "BLOCKED ON THE SHARIA SCREEN, NOT ON DATA. WGMI "
             "(bitcoin-miner equities) was fetched 2026-08-25 — 1,140 bars — "
             "and sits at UNDECIDABLE: an equity fund needs an AAOIFI ratio "
             "screen on holdings the estate does not hold, and the underlying "
             "activity is also §8's crypto pathway."),
    "S113": ("SCREEN", "BLOCKED ON THE SHARIA SCREEN, NOT ON DATA. GDX "
             "(gold-miner equities) was fetched 2026-08-25 — 5,096 bars. It "
             "is UNDECIDABLE pending a ratio screen; miners commonly carry "
             "conventional debt."),
    "S092": ("SCREEN", "BLOCKED ON TWO THINGS, AND THE SCREEN IS THE HARDER. "
             "EEM was fetched 2026-08-25 — 5,192 bars — and is UNDECIDABLE "
             "pending industry-exclusion and ratio screens. The strategy also "
             "needs VALUATION data (the 'depressed valuations' it buys) which "
             "the estate does not hold."),
    "S097": ("SCREEN", "BLOCKED ON TWO THINGS. VTV was fetched 2026-08-25 — "
             "5,192 bars — and is UNDECIDABLE: value indices are structurally "
             "overweight FINANCIALS, which the industry-exclusion screen "
             "removes outright, so this is likely to FAIL rather than pass. "
             "The strategy also needs factor return series."),
    # ── C: genuinely waiting on data, named specifically ────────────────────
    "S012": ("DATA", "NYSE advancing/declining ISSUES and VOLUME, "
             "point-in-time. TRIN is a ratio of those four numbers; no price "
             "series supplies them."),
    "S033": ("DATA", "a carbon-allowance price series (KRBN or the EUA "
             "futures curve). Not fetched; DBC, the previous assignment, is "
             "broad commodities and contains no carbon."),
    "S034": ("DATA", "as S033 — a carbon-allowance series. Not fetched."),
    "S063": ("DATA", "on-chain valuation metrics (MVRV, NUPL). Genuinely "
             "on-chain: these are computed from UTXO age and realised cap and "
             "have no price analogue."),
    "S085": ("DATA", "quarterly EARNINGS with report dates, to rank "
             "acceleration. EODHD Fundamentals tier."),
    "S086": ("DATA", "earnings report dates and ANALYST ESTIMATES, to compute "
             "standardised unexpected earnings. EODHD Fundamentals tier."),
    "S193": ("DATA", "as S086 — earnings dates plus estimates for SUE. EODHD "
             "Fundamentals tier."),
    "S099": ("DATA", "factor return series built in-house from a "
             "point-in-time S&P 500 universe (Hussain, 2026-07-31, Section "
             "C). Needs PIT constituents, not a vendor factor feed."),
    "S109": ("DATA", "INTRADAY bars. A session range needs the session, and "
             "the estate holds daily closes only."),
    "S135": ("DATA", "IPO LISTING DATES, to locate the post-listing base. No "
             "price series supplies a listing date."),
    "S145": ("DATA", "prices for Layer-1 tokens beyond bitcoin (ETH, SOL and "
             "peers). The estate holds BTC-USD only, and one token is not a "
             "rotation universe."),
    "S146": ("DATA", "Layer-1 token prices AND on-chain liquidity/TVL flows. "
             "Both absent."),
    "S158": ("DATA", "INTRADAY time-at-price. A market-profile TPO chart is "
             "built from time spent at each level within a session."),
    "S237": ("DATA", "token UNLOCK SCHEDULES — dated vesting cliffs per "
             "token. Not a market series at all."),
    "S255": ("DATA", "INTRADAY volume at price, to locate high-volume nodes."),
    "S256": ("DATA", "INTRADAY volume at price, to locate the point of "
             "control."),
    "S263": ("DATA", "L2 ORDER-BOOK DEPTH and intraday bars. A passive "
             "two-sided maker quotes against the book."),
    "S270": ("DATA", "STABLECOIN prices for the cash leg, plus a rule form "
             "the runner lacks: the spec names 111DMA vs 350DMA-times-two, "
             "and `ma_crossover` has no multiplier."),
    "S272": ("DATA", "prices for the 'high-beta tokens' the portfolio rotates "
             "INTO. The halving dates themselves are four public constants "
             "and are not the blocker."),
    "S276": ("DATA", "PoW network HASH RATE per protocol. Genuinely on-chain, "
             "and the previous instrument IGF (infrastructure equities) has "
             "no relation to it."),
}


def main() -> int:
    doc = json.loads(SPEC_FILE.read_text(encoding="utf-8"))
    by = {s["strategy_id"]: s for s in doc["specifications"]}
    counts = {"NO_RULE": 0, "SCREEN": 0, "DATA": 0}

    for sid, (group, label) in sorted(LABELS.items()):
        if sid not in by:
            print(f"  {sid}: not in the specification file, skipped")
            continue
        s = by[sid]
        old = s.get("data_blocker") or ""
        s["superseded_blocker_2026_08_25"] = {
            "was": old,
            "why": "re-derived from the strategy's own words against the 39 "
                   "tickers loadable after the 2026-08-25 fetch. The previous "
                   "label named data the strategy does not read, which is "
                   "what a purchasing decision would have been made on.",
        }
        s["data_blocker"] = label
        s["blocker_group_2026_08_25"] = group
        counts[group] += 1

    SPEC_FILE.write_text(json.dumps(doc, indent=1), encoding="utf-8")

    for g, title in (("NO_RULE", "NO RULE IMPLEMENTED — the data is here"),
                     ("SCREEN", "BLOCKED ON THE SHARIA SCREEN, NOT ON DATA"),
                     ("DATA", "GENUINELY WAITING ON DATA")):
        print(f"\n{title} ({counts[g]})")
        for sid, (grp, label) in sorted(LABELS.items()):
            if grp == g:
                print(f"  {sid:<7}{label[:96]}")

    print()
    print(f"  {counts['NO_RULE']} need ENGINEERING, not money.")
    print(f"  {counts['SCREEN']} need a SHARIA SCREEN; their prices are "
          "already loaded.")
    print(f"  {counts['DATA']} genuinely need data that must be bought or "
          "built.")
    print("\n  No verdict changed. Only the stated reason.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
