"""Apply the two dispositions the instrument audit allows. Never a third.

**THE RULE.** Where the estate holds the instrument the spec names, reassign
to it. Where it does not, mark BLOCKED_DATA. An inverted or partial proxy is
never kept: it is not a weaker test, it is a test of something else — MAF05's
ruling applied to the instrument rather than to the rule.

**WHY A CONTRADICTED INSTRUMENT IS WORSE THAN A MISSING ONE.** A missing
instrument stops the run. A contradicted one produces a result that looks
exactly like a real one. S105 would have tested "defend against RISING rates"
using TLT, the most rate-sensitive asset in the estate, and returned a clean
number for the inverse of its own strategy.

**WHAT IS NOT TOUCHED.** Nine strategies name an instrument correctly that the
estate simply does not hold — CPER, FXY, FXF, PPLT, LIT, URA, IGF, TIP. Those
assignments are RIGHT and the strategies are data-blocked, which is already
their state. Changing them would be churn.

DETERMINISM: no clock, no randomness. Declared table, reported in full.
"""
from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SPEC_FILE = REPO / "data" / "specifications" / "section_e_library_2026-08-25.json"

#: The estate holds what the spec names. Reassign.
REASSIGN = {
    "S018": (["BTC-USD"], "spec is 'Bitcoin-miner equities give levered "
             "bitcoin exposure' — the EXPOSURE named is bitcoin. Assigned SPY, "
             "US large-cap equity, which carries no bitcoin exposure at all. "
             "BTC-USD is the unlevered version of the stated exposure and is "
             "stated as such: this tests the direction, not the leverage."),
    "S019": (["BTC-USD"], "spec is 'hold a small strategic BITCOIN sleeve as "
             "a digital-gold analogue'. Assigned GLD — the thing bitcoin is "
             "being compared TO, not the thing being held."),
    "S043": (["CEW"], "spec is 'commodity-linked currencies as a basket'. "
             "Assigned UUP, the US DOLLAR index, which is the funding "
             "currency these are quoted against and moves opposite to them. "
             "CEW is emerging-market currencies — an imperfect but "
             "directionally correct proxy, stated as imperfect."),
    "S062": (["EFA"], "spec is 'hold INTERNATIONAL equities FX-hedged'. "
             "Assigned SPY, US equities. EFA is developed international. "
             "**THE FX HEDGE IS STILL NOT EXPRESSED** — EFA is unhedged, so "
             "this tests the exposure and not the hedge, which is half the "
             "strategy. Recorded as a stated gap, not as a full test."),
    "S235": (["CEW"], "spec is 'terms-of-trade momentum drives COMMODITY-"
             "CURRENCY returns'. Assigned UUP, the US dollar. Same inversion "
             "as S043."),
}

#: The estate holds nothing that represents what the spec names, and a proxy
#: was assigned anyway. Block.
BLOCK = {
    "S033": ("carbon credits", "DBC is BROAD COMMODITIES — energy, metals, "
             "agriculture. Carbon credits are none of those and trade on "
             "their own compliance markets."),
    "S034": ("carbon credits", "as S033 — DBC is broad commodities, not "
             "carbon."),
    "S035": ("carbon credits", "as S033 — DBC is broad commodities, not "
             "carbon."),
    "S105": ("floating-rate notes", "**THE INVERSION.** The spec is 'hold "
             "floating-rate notes to DEFEND AGAINST RISING RATES'. A "
             "floating-rate note reprices with rates and has near-zero "
             "duration. TLT is 20+ year Treasuries — the LONGEST duration and "
             "most rate-sensitive asset in the estate, which loses most when "
             "rates rise. This would have tested the exact opposite of the "
             "stated strategy and returned a clean number for it."),
    "S175": ("municipal bonds", "the edge is the TAX TREATMENT, which no "
             "price series expresses. TLT is taxable Treasuries. Even with a "
             "muni price series this strategy is not backtestable on price "
             "alone."),
    "S219": ("small-cap VALUE", "IWM is small-cap BLEND. The spec is 'small + "
             "cheap' and IWM supplies only 'small'. Half the stated edge — "
             "the value tilt — is absent, so a result would describe "
             "small-cap beta rather than the strategy."),
    "S248": ("the VIX index level", "**THE INVERSION.** The spec is 'VIX > 30 "
             "signals oversold equities; BUY THE INDEX'. Assigned VXX, which "
             "IS volatility — so it would buy fear rather than equities. VXX "
             "is also an ETN on VIX FUTURES with roll decay: its price ranges "
             "18.95 to 4,416 across the sample because of reverse splits, so "
             "'VXX > 30' and 'VIX > 30' are unrelated conditions. Blocked "
             "twice over: wrong direction and no VIX level series."),
    "S249": ("the VIX term structure", "needs the VIX futures CURVE — at "
             "least two maturities — to detect backwardation. VXX is a single "
             "series with the curve already baked in and cannot express it."),
    "S260": ("stablecoins", "BTC-USD is not a stablecoin. A peg-dislocation "
             "trade needs the pegged asset, and the estate holds none."),
    "S265": ("stablecoins", "as S260 — the strategy is about a token trading "
             "below its peg; BTC-USD has no peg."),
    "S270": ("on-chain moving-average crossings", "assigned BTC-USD, which is "
             "right for the ASSET, but the Pi Cycle construction needs the "
             "specific long/short MA pair the spec names and the on-chain "
             "series it reads. Left assigned; blocked on the DATA."),
    "S276": ("PoW network hash rate", "assigned IGF, global infrastructure "
             "EQUITY. Hash rate is an on-chain network measure with no listed "
             "equity analogue."),
}


def main() -> int:
    doc = json.loads(SPEC_FILE.read_text(encoding="utf-8"))
    by = {s["strategy_id"]: s for s in doc["specifications"]}

    missing = sorted((set(REASSIGN) | set(BLOCK)) - set(by))
    if missing:
        print(f"ABORT: {missing} not in the specification file")
        return 1

    print("REASSIGNED — the estate holds what the spec names")
    for sid, (val, why) in sorted(REASSIGN.items()):
        s = by[sid]
        e = s["E_INSTRUMENT"]
        old = e.get("value")
        e["superseded_2026_08_25"] = {"was": old, "why": why}
        e["value"] = val
        e["precedence"] = "SPEC"
        e["basis"] = why
        print(f"  {sid:<7}{str(old)[:20]:<22}-> {'/'.join(val)}")

    print()
    print("BLOCKED — no held instrument represents what the spec names")
    for sid, (names, why) in sorted(BLOCK.items()):
        s = by[sid]
        e = s["E_INSTRUMENT"]
        old = e.get("value")
        e["superseded_2026_08_25"] = {"was": old, "why": why}
        # **THE ASSIGNMENT IS LEFT IN PLACE AND THE DATA VERDICT CHANGES.**
        # Blanking the instrument would lose the record of what was wrongly
        # assigned; the block is what stops it being run.
        prior = s.get("data_blocker") or ""
        s["data_verdict"] = "BLOCKED_DATA"
        s["data_blocker"] = (
            f"{prior + '; ' if prior else ''}no held instrument represents "
            f"{names}. {why}")
        print(f"  {sid:<7}{str(old)[:20]:<22}{names}")

    SPEC_FILE.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print()
    print(f"  {len(REASSIGN)} reassigned, {len(BLOCK)} blocked. Old values "
          "kept on every row.")
    print("  NOT TOUCHED: 9 strategies name an instrument correctly that the "
          "estate\n  does not hold (CPER, FXY, FXF, PPLT, LIT, URA, IGF, "
          "TIP). Those\n  assignments are RIGHT and already data-blocked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
