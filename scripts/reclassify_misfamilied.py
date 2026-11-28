"""Move seven strategies to the family their own words describe.

**THE DEFECT.** `signature()`'s docstring says two specifications are the same
test when they match on *"family, the params that will actually be swept, and
the instruments."* It returns `(family, instruments)`. Parameters were never
in it — the docstring described a check the code did not perform.

So strategies were grouped on family and universe alone and run with the
FAMILY's candidate parameters. Nine tested strategies state their own entry
value in `stated_in_spec`, and all nine were run with something else.

**BUT SEVEN OF THOSE NINE ARE NOT PARAMETER DEFECTS.** Reading the specs
rather than the parameter fields:

  S155  "price vs 200dma"          -> close > SMA(200)   ALREADY CORRECT
  S199  "RSI(14), enter <30"       -> RSI(14) 30/70      ALREADY CORRECT

  S211  "hold SPY above its 200dma"    classified ts_momentum -> is ma_cross
  S168  "20-day-high momentum"         classified ts_momentum -> is breakout
  S167  "20-day-high breakout"         classified xs_momentum -> is breakout
  S172  "SMA 50x200 golden cross"      needs a TWO-MA crossover
  S171  "SMA/EMA 10x30 cross"          needs a TWO-MA crossover
  S242  "triple-EMA 9/21/55 alignment" needs a THREE-MA alignment
  S226  "StochRSI(14) oversold cross"  needs StochRSI, not RSI

**WHY FIXING THE PARAMETER WOULD HAVE MADE IT WORSE.** Setting S171's N to 10
yields `close > SMA(10)` — a clean number for a rule nobody wrote, with a
parameter that now matches the spec, so the record would read as correct on
inspection. The original defect at least looked wrong.

This script changes the FAMILY assignment only. It never edits a rule, a
threshold or a criterion, and it never touches a strategy whose classification
was right.

DETERMINISM: no clock, no randomness. Rewrites one JSON file in place from a
declared table, and reports every change.
"""
from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SPEC_FILE = REPO / "data" / "specifications" / "section_e_library_2026-08-25.json"

#: strategy -> (new family, candidate, sweep, why)
#: Every `why` quotes the strategy's OWN spec_text. A reclassification whose
#: justification is not the strategy's own words is another classifier guess.
MOVES = {
    "S211": ("ma_cross", {"N": 200},
             {"N": [50, 100, 150, 200, 250]},
             "spec: 'Hold SPY only when above its 200dma (trend filter)'. That "
             "is price-versus-average, which is what ma_cross implements. It "
             "was in ts_momentum, a TRAILING-RETURN rule, and was run at "
             "N=252 — a lookback it never mentions."),
    "S168": ("breakout", {"N": 20, "M": 10},
             {"N": [20, 40, 55, 100], "M": [10, 20, 40]},
             "spec: 'Momentum 20d high: 20-day-high momentum'. A 20-day HIGH "
             "is a Donchian breakout. It was in ts_momentum and run at N=252."),
    "S167": ("breakout", {"N": 20, "M": 10},
             {"N": [20, 40, 55, 100], "M": [10, 20, 40]},
             "spec: 'Buy on a 20-day high breakout'. It was in xs_momentum, a "
             "CROSS-SECTIONAL ranking rule, which needs a universe to rank "
             "and has no 20-day high in it at all."),
    "S172": ("ma_crossover", {"fast": 50, "slow": 200, "mode": "sma"},
             {"fast": [10, 20, 50, 9], "slow": [30, 50, 200, 21],
              "mode": ["sma", "ema"]},
             "spec: 'Slow MA cross 50/200 (golden/death cross)'. Two moving "
             "averages crossing, not price against one."),
    "S171": ("ma_crossover", {"fast": 10, "slow": 30, "mode": "sma"},
             {"fast": [10, 20, 50, 9], "slow": [30, 50, 200, 21],
              "mode": ["sma", "ema"]},
             "spec: 'Fast MA cross 10/30 trend entry | SMA/EMA 10x30 cross'."),
    "S242": ("ma_crossover", {"fast": 9, "slow": 21, "mode": "ema"},
             {"fast": [10, 20, 50, 9], "slow": [30, 50, 200, 21],
              "mode": ["sma", "ema"]},
             "spec: 'Triple-EMA alignment confirms trend | EMA 9/21/55'. "
             "**THE 55 IS NOT CARRIED.** The grid sweeps pairs, so this runs "
             "as the 9/21 leg of a three-line rule and is a WEAKER test than "
             "the spec describes. Stated rather than silently approximated."),
    "S226": ("stoch_rsi", {"n": 14, "lower": 0.2, "upper": 0.8},
             {"n": [14, 21], "lower": [0.2, 0.1], "upper": [0.8, 0.9]},
             "spec: 'Stochastic-RSI oversold cross | StochRSI(14)'. StochRSI "
             "rescales RSI against its own recent range and spans 0-1 by "
             "construction; plain RSI rarely reaches its extremes. A 30/70 "
             "band and a 0.2/0.8 band are not the same threshold in different "
             "units."),
}

#: Correct as classified and as parameterised. Listed so the next reader can
#: see they were CHECKED rather than missed.
LEFT_ALONE = {
    "S155": "spec says 'price vs 200dma'; ma_cross candidate is N=200. Match.",
    "S199": "spec says 'RSI(14), enter <30'; candidate is n=14, 30/70. Match.",
}


def main() -> int:
    from adaptive_apex.research.library_retired import refuse
    refuse("scripts/reclassify_misfamilied.py")  # CL-575
    doc = json.loads(SPEC_FILE.read_text(encoding="utf-8"))
    by = {s["strategy_id"]: s for s in doc["specifications"]}

    missing = sorted(set(MOVES) - set(by))
    if missing:
        print(f"ABORT: {missing} not in the specification file")
        return 1

    print(f"{'id':<7}{'from':<16}{'to':<16}{'candidate'}")
    for sid, (fam, cand, sweep, why) in sorted(MOVES.items()):
        s = by[sid]
        old = s["family"]
        if old == fam:
            print(f"{sid:<7}{old:<16}{'(already)':<16}")
            continue
        s["family"] = fam
        s["E15_candidate_and_sweep"] = {
            "value": {"candidate": cand, "sweep": sweep},
            "precedence": "SPEC",
            "basis": why,
        }
        # **THE RECLASSIFICATION IS RECORDED ON THE ROW**, not only in this
        # script. A spec that changed family with no note on it is a spec
        # nobody can audit later.
        s["reclassified_2026_08_25"] = {
            "from_family": old, "to_family": fam, "why": why,
            "ruling": "MAF05 — a strategy tested as something else is not a "
                      "weak result; it is not a result.",
        }
        print(f"{sid:<7}{old:<16}{fam:<16}{cand}")

    SPEC_FILE.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(f"\n  {len(MOVES)} reclassified, written to {SPEC_FILE.name}")
    print("  CHECKED AND LEFT ALONE:")
    for k, v in sorted(LEFT_ALONE.items()):
        print(f"    {k}  {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
