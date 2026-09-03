"""Give each unrunnable strategy a reason that describes IT.

**THE DEFECT.** 19 of the 23 specifications that are SPEC_SILENT on
`E_INSTRUMENT` carry one identical sentence:

    "a ratio names a RELATIONSHIP between two assets and what to rotate into;
     neither leg is given as a tradeable and no destination is"

S119 is a Gartley chart pattern. S078 is bond duration timing. S221 is a
sovereign-crisis hedge basket. S080 is an ESG tilt. **None of them is a
ratio.** The sentence was pasted onto strategies it does not describe.

**WHY THIS IS A DEFECT AND NOT A TIDINESS PROBLEM.** `basis` exists to satisfy
R1 — provenance stated at the moment of proposing, so a reader can CHECK a
judgement instead of trusting it. A basis that describes the wrong thing is
worse than a blank one: a blank invites a question, and a confident wrong
sentence closes it. Someone reading S119's row learns that it is a ratio with
unnamed legs, which is false in every particular, and stops looking.

The VERDICT was right in all 19 cases — none names a tradeable instrument.
Only the stated reason was wrong, so nothing here changes what is runnable.

**WHAT IS DELIBERATELY NOT CHANGED.** The E9 boilerplate — *"family '(no
mechanism named)' has NO E15a convention"* on 119 strategies — is ACCURATE.
It describes exactly the situation it is attached to. It is left alone.

DETERMINISM: no clock, no randomness. Declared table, reported in full.
"""
from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SPEC_FILE = REPO / "data" / "specifications" / "section_e_library_2026-08-25.json"

WRONG = "a ratio names a RELATIONSHIP between two assets"

#: Prices the estate actually holds, so a basis can say whether the named legs
#: are even reachable rather than leaving that to be discovered at run time.
HAVE = {"BTC-USD", "CEW", "DBC", "EFA", "EWJ", "FXE", "GLD", "GSG", "IEF",
        "INDA", "IWM", "QQQ", "SLV", "SPY", "TLT", "USO", "UUP", "VNQ",
        "VUG", "VXX", "XLK", "XLP", "XLV"}

#: strategy -> the reason that actually applies to it.
BASIS = {
    # ── genuinely a ratio, and BOTH legs are named in the prose ─────────────
    "S020": "TRUE RATIO, both legs named: BTC-USD and gold (GLD), and the "
            "estate holds both. What is missing is the DESTINATION — the "
            "prose says 'rotate between the two' without saying which side an "
            "extreme reading puts you on. E15a carries NO convention for the "
            "`ratio` family, deliberately, so filling it is an amendment to a "
            "ratified ruling and not a specification decision.",
    "S115": "TRUE RATIO, both legs named: gold (GLD) and silver (SLV), and "
            "the estate holds both. Missing the DESTINATION only — 'trade the "
            "extremes' does not say long which leg. `ratio` has no E15a "
            "convention by ruling.",
    "S194": "TRUE RATIO, legs resolvable to GLD and SLV, both held. Missing "
            "the DESTINATION only. `ratio` has no E15a convention by ruling.",
    "S049": "TRUE RATIO, both legs named — copper and gold — but the estate "
            "holds NO copper series (CPER absent). Blocked on DATA as well as "
            "on the missing destination, so a ratio convention alone would "
            "not make it runnable.",
    "S190": "TRUE RATIO, both legs named — platinum and palladium — and the "
            "estate holds NEITHER (PPLT, PALL absent). Blocked on DATA first.",
    "S187": "A RELATIONSHIP with no legs named at all: 'the cheap leg of a "
            "cointegrated pair' states a selection RULE for finding a pair, "
            "not a pair. Two things are missing, not one — which universe to "
            "search, and what to hold once a pair is found.",

    # ── market internals used as a SIGNAL; the traded asset is never named ──
    "S245": "NOT A RATIO BETWEEN TRADEABLES. Up/down volume is a market "
            "INTERNAL — a breadth reading computed across an exchange, not an "
            "asset anyone holds. The signal is specified; the instrument it "
            "would be traded ON is never named.",
    "S178": "NOT A RATIO BETWEEN TRADEABLES. New-high/new-low is a breadth "
            "INTERNAL, not a pair of assets. The strategy says what the "
            "reading means and never says what to buy when it fires.",

    # ── chart patterns and indicators: a technique, not an asset ────────────
    "S119": "NOT A RATIO AT ALL — a Gartley harmonic pattern, which is a "
            "geometric PATTERN detected on some price series. The spec names "
            "the pattern and never names the series.",
    "S061": "NOT A RATIO — a cup-and-handle base is a chart PATTERN. Applies "
            "to whatever it is run on, and the spec says nothing about what "
            "that is.",
    "S125": "NOT A RATIO — Hull MA velocity is an INDICATOR. It computes on "
            "any series; the spec names no series.",
    "S256": "NOT A RATIO — volume-profile point-of-control is a "
            "MICROSTRUCTURE construct built from intraday volume at price. "
            "Needs both an instrument and intraday data; neither is given.",
    "S158": "NOT A RATIO — market-profile TPO is a MICROSTRUCTURE construct "
            "requiring intraday time-at-price. No instrument, and the data is "
            "not held either.",
    "S262": "NOT A RATIO — L2 order-book depth is EXECUTION microstructure. "
            "It describes how to time an entry, not what to enter. Needs a "
            "venue, an instrument and L2 data, none of which is given.",

    # ── on-chain signals with an unnamed destination ────────────────────────
    "S275": "NOT A RATIO — aggregate network gas spend is an ON-CHAIN "
            "measure. The spec says surging fees signal demand and does not "
            "say WHICH token to hold; 'the token' names no token.",
    "S027": "NOT A RATIO — protocol burn rate is an ON-CHAIN measure. Same "
            "gap: a signal with a destination that is described but never "
            "named.",

    # ── tilts and baskets: a criterion for choosing, not a choice ───────────
    "S080": "NOT A RATIO — an ESG tilt is a SCREEN over a universe. It says "
            "how to rank names and never says which universe is being ranked "
            "or what the resulting basket is.",
    "S221": "NOT A RATIO — a sovereign-crisis hedge is a BASKET described by "
            "its purpose ('safe-haven bonds/gold') rather than its members. "
            "Gold is resolvable to GLD; 'safe-haven bonds' is not one "
            "instrument, and the mix is the strategy.",
    "S078": "NOT A RATIO — duration timing shifts along a bond CURVE. It "
            "names 'long vs short-duration ETFs' as a category; the estate "
            "holds IEF and TLT, which could serve, but choosing them would be "
            "picking the strategy's instruments on its behalf.",
}


def main() -> int:
    doc = json.loads(SPEC_FILE.read_text(encoding="utf-8"))
    by = {s["strategy_id"]: s for s in doc["specifications"]}

    carrying = sorted(s["strategy_id"] for s in doc["specifications"]
                      if WRONG in (s["E_INSTRUMENT"].get("basis") or ""))
    print(f"carrying the boilerplate: {len(carrying)}")
    uncovered = [s for s in carrying if s not in BASIS]
    if uncovered:
        print(f"  ABORT: {uncovered} carry it and have no replacement written. "
              "A partial fix would leave the same defect looking handled.")
        return 1

    for sid in carrying:
        s = by[sid]
        old = s["E_INSTRUMENT"]["basis"]
        s["E_INSTRUMENT"]["basis"] = BASIS[sid]
        # **THE OLD TEXT IS KEPT.** Every defect in this programme was
        # diagnosable because the wrong text was still there to compare
        # against; a silent replacement destroys that.
        s["E_INSTRUMENT"]["superseded_basis_2026_08_25"] = {
            "was": old,
            "why": "boilerplate — described a ratio between two assets, which "
                   "this strategy is not. The VERDICT was correct; only the "
                   "stated reason was wrong. R1: a basis that describes the "
                   "wrong thing is worse than a blank one, because a blank "
                   "invites a question and a confident wrong sentence closes "
                   "it.",
        }
        kind = ("RATIO" if BASIS[sid].startswith("TRUE RATIO") else "not a ratio")
        print(f"  {sid:<7}{kind:<14}{BASIS[sid][:66]}")

    SPEC_FILE.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(f"\n  {len(carrying)} bases replaced; old text kept on each row.")
    print("  Nothing about what is RUNNABLE changed — the verdicts were right.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
