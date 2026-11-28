"""Retract the seven rows produced by running a strategy as the wrong KIND of
rule.

**WHAT IS BEING RETRACTED, AND WHY IT IS NOT THE SAME DEFECT AS THE BATCH.**
The `-runnable-2026-08-25` batch collapsed 74 strategies onto 19 results by
mapping every spec to a family label. That was retracted in full.

This is narrower and subtler. The `spec-*` runs read each strategy's own
Section E specification and honoured its instrument — but `signature()`
grouped on `(family, instruments)` while its docstring claimed it also grouped
on *"the params that will actually be swept"*. It did not. So every member of
a group ran with the FAMILY's candidate parameters, and seven strategies whose
own specs state a different rule were run as something they are not:

    S211  'hold SPY above its 200dma'      run as trailing-return, N=252
    S168  '20-day-high momentum'           run as trailing-return, N=252
    S167  '20-day-high breakout'           run as cross-sectional ranking
    S172  'SMA 50x200 golden cross'        run as close > SMA(200)
    S171  'SMA/EMA 10x30 cross'            run as close > SMA(200)
    S242  'triple-EMA 9/21/55 alignment'   run as close > SMA(200)
    S226  'StochRSI(14) oversold cross'    run as plain Wilder RSI

MAF05's ruling governs both: *a strategy tested as something else is not a
weak result; it is not a result.*

**TWO STRATEGIES WERE CHECKED AND ARE NOT RETRACTED.** S155 ('price vs
200dma', run at N=200) and S199 ('RSI(14) enter <30', run at n=14, 30/70) were
classified correctly AND parameterised correctly. Retracting them to be tidy
would destroy valid evidence.

**THIS APPENDS, IT DOES NOT DELETE.** The wrong rows stay visible. Every
defect in this programme was diagnosable only because the wrong text was still
there to compare against.

DETERMINISM: no clock. `recorded_on` is passed in.
"""
from __future__ import annotations

import sys
import pathlib

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.research.post_test_record import (  # noqa: E402
    PostTestRecord, append, read,
)

WHY = {
    "S211": ("'Hold SPY only when above its 200dma (trend filter)' — price "
             "versus a moving average", "a TRAILING-RETURN rule at N=252, a "
             "lookback the spec never mentions"),
    "S168": ("'Momentum 20d high: 20-day-high momentum' — a Donchian "
             "breakout", "a TRAILING-RETURN rule at N=252"),
    "S167": ("'Buy on a 20-day high breakout'", "a CROSS-SECTIONAL ranking "
             "rule, which needs a universe to rank and contains no 20-day "
             "high at all"),
    "S172": ("'Slow MA cross 50/200 (golden/death cross)' — two averages "
             "crossing", "close > SMA(200), a price-versus-average FILTER"),
    "S171": ("'Fast MA cross 10/30 | SMA/EMA 10x30 cross'",
             "close > SMA(200), a price-versus-average FILTER"),
    "S242": ("'Triple-EMA alignment confirms trend | EMA 9/21/55'",
             "close > SMA(200), a single-line FILTER"),
    "S226": ("'Stochastic-RSI oversold cross | StochRSI(14)' — RSI rescaled "
             "against its own recent range, spanning 0-1 by construction",
             "plain Wilder RSI with 30/70 bands, an indicator whose extremes "
             "are rarely reached; the two bands are not the same threshold in "
             "different units"),
}


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: retract_misfamilied.py <recorded_on>")
        return 1
    on = sys.argv[1]
    done = 0
    for sid, (stated, ran_as) in sorted(WHY.items()):
        existing = read(sid)
        live = [r for r in existing
                if str(r.get("run_id") or "").startswith("spec-")]
        if not live:
            print(f"  {sid}: no spec-* row to retract, skipped")
            continue
        gaps = (
            f"**RETRACTION. THE `spec-*` ROWS ON THIS FILE ARE INVALID.** "
            f"This strategy's own specification states {stated}. It was run "
            f"as {ran_as}.\n\n"
            "HOW. `signature()` in scripts/run_specifications.py grouped "
            "specifications on `(family, instruments)` while its own docstring "
            "claimed it also grouped on 'the params that will actually be "
            "swept'. It did not, so every member of a group ran with the "
            "FAMILY's candidate parameters rather than its own. Seven "
            "strategies were affected; two others that state their own values "
            "(S155, S199) were checked and found correctly parameterised, and "
            "are NOT retracted.\n\n"
            "RULING. MAF05, 2026-08-21: a strategy tested as something else is "
            "not a weak result; it is not a result. This strategy is therefore "
            "UNTESTED, not failed.\n\n"
            "NOT A PARAMETER DEFECT. Correcting the parameter alone would have "
            "produced a rule nobody specified WITH a parameter matching the "
            "spec — a record that reads as correct on inspection. The family "
            "assignment was repaired instead (scripts/reclassify_misfamilied."
            "py), and where no rule of the right form existed one was built.\n\n"
            "Found 2026-08-25 by Hussain asking whether each strategy had been "
            "checked for rules of its own before being grouped."
        )
        rec = PostTestRecord(
            strategy_id=sid, run_id=f"{sid}-MISFAMILY-RETRACTION-{on}",
            recorded_on=on, stated_gaps=gaps,
            measured={},
        )
        append(rec)
        print(f"  {sid}: retracted {len(live)} spec-* row(s)")
        done += 1
    print(f"\n  {done} strategies retracted. Rows APPENDED, nothing deleted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
