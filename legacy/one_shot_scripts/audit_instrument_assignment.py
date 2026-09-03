"""Find instruments that CONTRADICT the strategy they were assigned to.

**THE DEFECT.** `E_INSTRUMENT` resolves at `A_PRIORI_CLASS` for 53 of 59
tested strategies: the spec's `asset_class` column says 'Equity', so SPY. That
is sound where the spec names no asset. It is a defect where the spec DOES
name one and the class default overrode it.

Found by reading six specs:

    S019  'hold a small strategic BITCOIN sleeve'      -> GLD   (gold)
    S105  'FLOATING-RATE notes to defend against
           RISING rates'                               -> TLT   (20yr, the
                                                                 most rate-
                                                                 sensitive
                                                                 asset held)
    S062  'INTERNATIONAL equities, FX-hedged'          -> SPY   (US equities)
    S235  'COMMODITY currencies'                       -> UUP   (US dollar)
    S043  'commodity-linked currency basket'           -> UUP   (US dollar)
    S248  'VIX>30 signals oversold equities;
           BUY THE INDEX'                              -> VXX   (volatility)

S105 and S248 are the sharpest: each would test the INVERSE of its own stated
strategy and return a clean number for it.

**WHY THIS IS WORSE THAN NO INSTRUMENT.** A missing instrument stops the run.
A contradictory one produces a result, and the result looks exactly like a
real one. S248 would have reported "buy volatility when volatility spikes"
under the name of a strategy that says buy equities.

**THE RULE THIS RESTORES.** The runner already refuses to substitute across
asset classes — that refusal is what stopped S120 (healthcare) being tested on
a basket containing no healthcare. The same refusal was never applied WITHIN a
class: 'bitcoin' and 'gold' are both 'Commodity/Alt' to the classifier, and
'floating-rate' and '20-year Treasury' are both 'Bond'.

**WHAT THIS SCRIPT DOES.** Detects and REPORTS. It writes nothing. Each
conflict then gets one of two dispositions, applied by hand:

  * the estate holds the right instrument  -> reassign
  * it does not                            -> mark BLOCKED_DATA

Never a third option. An inverted proxy is not a weaker test, it is a test of
something else — MAF05's ruling, applied to the instrument rather than to the
rule.

DETERMINISM: no clock, no randomness. Reads, prints.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SPEC_FILE = REPO / "data" / "specifications" / "section_e_library_2026-08-25.json"

#: What the estate actually holds, and what each one IS. Written out so a
#: conflict can be described rather than merely flagged.
IS = {
    "SPY": "US large-cap equity", "QQQ": "US tech-heavy equity",
    "IWM": "US small-cap blend", "VUG": "US growth equity",
    "EFA": "developed international equity", "EWJ": "Japan equity",
    "INDA": "India equity", "VNQ": "US REITs",
    "XLK": "US technology", "XLP": "US staples", "XLV": "US healthcare",
    "IEF": "7-10yr Treasury", "TLT": "20+yr Treasury",
    "GLD": "gold", "SLV": "silver", "DBC": "broad commodities",
    "GSG": "broad commodities", "USO": "crude oil",
    "UUP": "US dollar index", "FXE": "euro", "CEW": "EM currencies",
    "BTC-USD": "bitcoin", "VXX": "VIX futures ETN",
}

#: A concrete noun in the prose -> what instrument would actually represent
#: it, or None where the estate holds nothing that does.
#:
#: **ORDER MATTERS.** Longer, more specific phrases first, so 'floating-rate
#: note' is not matched by 'note' and 'commodity currency' is not matched by
#: 'commodity'.
NAMES = [
    (r"floating[- ]rate", None, "floating-rate notes"),
    (r"commodity[- ](?:linked )?currenc", "CEW", "commodity currencies"),
    (r"\bmunis?\b|municipal", None, "municipal bonds"),
    (r"inflation[- ]linked|\bTIPS?\b", None, "inflation-linked bonds"),
    (r"international equit|FX[- ]hedged", "EFA", "international equity"),
    (r"\bbitcoin\b|\bBTC\b", "BTC-USD", "bitcoin"),
    (r"\buranium\b|nuclear", None, "uranium"),
    (r"\blithium\b|battery metal", None, "lithium"),
    (r"carbon[- ]credit|\bcarbon\b", None, "carbon credits"),
    (r"farmland|agribusiness", None, "farmland"),
    (r"private[- ]equity|\bPE\b|\bBDC\b", None, "private equity"),
    (r"music|royalt", None, "music royalties"),
    (r"infrastructure", None, "infrastructure equity"),
    (r"small[- ]cap value", None, "small-cap VALUE (IWM is blend)"),
    (r"\bVIX\b", None, "the VIX index itself (VXX is futures, not the level)"),
    (r"stablecoin|\bpeg\b", None, "stablecoins"),
    (r"\bplatinum\b|\bpalladium\b", None, "platinum/palladium"),
    (r"\bcopper\b", None, "copper"),
    (r"\bsilver\b", "SLV", "silver"),
    (r"\bgold\b", "GLD", "gold"),
    (r"\bJPY\b|japanese yen", None, "yen"),
    (r"\bCHF\b|swiss franc", None, "Swiss franc"),
]


def main() -> int:
    doc = json.loads(SPEC_FILE.read_text(encoding="utf-8"))
    conflicts, blocked, fine = [], [], 0

    for s in doc["specifications"]:
        e = s["E_INSTRUMENT"]
        assigned = e.get("value")
        if not assigned:
            continue
        assigned = assigned if isinstance(assigned, list) else [assigned]
        text = s["spec_text"]

        hit = None
        for pattern, want, label in NAMES:
            if re.search(pattern, text, re.I):
                hit = (want, label)
                break
        if hit is None:
            fine += 1
            continue
        want, label = hit

        if want is None:
            # The spec names something the estate cannot represent AT ALL.
            if assigned:
                blocked.append((s["strategy_id"], label,
                                "/".join(assigned), text[:60]))
            continue
        if want in assigned:
            fine += 1
            continue
        conflicts.append((s["strategy_id"], label, want,
                          "/".join(assigned),
                          "/".join(IS.get(a, a) for a in assigned), text[:58]))

    print("=" * 78)
    print(f"CONTRADICTED — the estate HOLDS the right instrument "
          f"({len(conflicts)})")
    print("=" * 78)
    print(f"  {'id':<7}{'spec names':<26}{'should be':<11}{'assigned':<12}"
          f"{'which is'}")
    for sid, label, want, got, what, txt in sorted(conflicts):
        print(f"  {sid:<7}{label[:25]:<26}{want:<11}{got:<12}{what}")
        print(f"         {txt}")

    print()
    print("=" * 78)
    print(f"NO PROXY EXISTS — assigned one anyway ({len(blocked)})")
    print("=" * 78)
    print(f"  {'id':<7}{'spec names':<34}{'assigned'}")
    for sid, label, got, txt in sorted(blocked):
        print(f"  {sid:<7}{label[:33]:<34}{got}")
        print(f"         {txt}")

    print()
    print(f"  no concrete asset named, class default is fine: {fine}")
    print()
    print("  DISPOSITIONS — two only. Reassign where the estate holds the")
    print("  right thing; mark BLOCKED_DATA where it does not. Never a third")
    print("  option: an inverted proxy is not a weaker test, it is a test of")
    print("  something else.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
