"""Has the vendor's FX daily candle MOVED — its feed, or its clock?

F14, CL-327 (addendum 797, *"kept modular"*): the DRIFT ALERT, and nothing
else. It reads the estate's own candle store (`series/fx_candle.py`, which
keeps each day's close at the vendor's candidate clocks beside the candle)
and the vendor's daily closes; the clock a pair is MATCHED to comes from the
pre-registered comparison (`series/fx_vendor_compare.py`).

WHY IT EXISTS
=============
The comparison reads the vendor's clock once, over a pre-registered window.
A vendor can change its feed or its cut later, silently, and every reader of
its daily candle would inherit the change. The alert re-reads the same
statistic on the newest days against the pair's OWN history.

THE RULE (pre-registered in research/R-F14-fx-aligned-candle.md §1, a priori)
==============================================================================
Per pair, e(D) = |log(C_store(clock, D) / C_vendor(D))| bp on each shared
weekday, at the pair's MATCHED clock.

* DRIFT when the median of e over the newest `RECENT` (20) shared days
  exceeds `TOL_BP` (1.0 bp, the comparison's own tolerance) AND exceeds
  `K` (3) times the pair's baseline: the median of the `BASELINE` (250)
  shared days before them, floored at `FLOOR_BP` (0.1 bp).
* CLOCK_MOVED when, over those 20 days, ANOTHER candidate clock reproduces
  the vendor by the comparison's own MATCH rule (median within `TOL_BP` and
  the nearest on at least `MIN_WIN`, 0.80, of the untied days). It is
  checked first. *(Dated amendment 2026-10-19, before any real reading: the
  rule as first registered, "the matched clock is nearest on fewer than 80%",
  read a 4 bp FEED shift as a clock move — the gate's I5 caught it on both
  fixed seeds. A moved feed makes a neighbouring clock nearer on some days
  without reproducing anything.)*
* QUIET otherwise; UNMEASURED with its reason when the pair has no matched
  clock, fewer than `RECENT` recent days or fewer than `MIN_BASELINE` (60)
  baseline days. **An UNMEASURED pair is not a quiet one.**

It ALERTS and decides nothing; no loop reads it (Hussain's terms).

PLANT (scripts/mc_f14_fx_candle.py P5): a vendor feed that shifts by a few bp
on its newest days must read DRIFT; its twin, unshifted, QUIET.
"""

from __future__ import annotations

import datetime as _dt
import math
import statistics
from dataclasses import dataclass
from typing import Dict, Mapping, Optional, Sequence

from adaptive_apex.series import fx_day as FD

RECENT = 20
BASELINE = 250
MIN_BASELINE = 60
TOL_BP = 1.0
K = 3.0
FLOOR_BP = 0.1
MIN_WIN = 0.80
TIE_BP = 0.01

QUIET = "QUIET"
DRIFT = "DRIFT"
CLOCK_MOVED = "CLOCK_MOVED"
UNMEASURED = "UNMEASURED"


@dataclass
class DriftReading:
    symbol: str
    state: str
    clock: Optional[str]
    recent_median_bp: Optional[float] = None
    baseline_median_bp: Optional[float] = None
    recent_win_share: Optional[float] = None
    recent_days: int = 0
    baseline_days: int = 0
    last_day: Optional[str] = None
    reason: str = ""

    def record(self) -> dict:
        return dict(self.__dict__)


def _bp(a: float, b: float) -> float:
    return abs(math.log(a / b)) * 1e4


def read(symbol: str, clock: Optional[str],
         store_closes: Mapping[str, Mapping[str, float]],
         vendor: Mapping[str, float]) -> DriftReading:
    """`store_closes` is {iso day: {clock label: close}}, the canonical close
    under the convention label and the comparison closes under theirs;
    `vendor` is {iso day: close}."""
    if not clock:
        return DriftReading(symbol, UNMEASURED, None,
                            reason="no matched vendor clock (the comparison "
                                   "read AMBIGUOUS, NONE or INSUFFICIENT)")
    days = sorted(d for d in store_closes
                  if d in vendor and vendor[d] > 0
                  and clock in store_closes[d]
                  and _dt.date.fromisoformat(d).weekday() in FD.TRADING_WEEKDAYS)
    if len(days) < RECENT:
        return DriftReading(symbol, UNMEASURED, clock, recent_days=len(days),
                            reason=f"{len(days)} shared days, under {RECENT}")
    recent, base = days[-RECENT:], days[:-RECENT][-BASELINE:]
    e = {d: _bp(store_closes[d][clock], vendor[d]) for d in days}
    rmed = statistics.median(e[d] for d in recent)
    if len(base) < MIN_BASELINE:
        return DriftReading(symbol, UNMEASURED, clock, rmed, None, None,
                            len(recent), len(base), recent[-1],
                            f"{len(base)} baseline days, under {MIN_BASELINE}")
    bmed = statistics.median(e[d] for d in base)
    wins: Dict[str, int] = {}
    untied = 0
    for d in recent:
        errs = sorted((_bp(v, vendor[d]), lab) for lab, v in store_closes[d].items())
        if len(errs) > 1 and errs[1][0] - errs[0][0] <= TIE_BP:
            continue
        untied += 1
        wins[errs[0][1]] = wins.get(errs[0][1], 0) + 1
    share = wins.get(clock, 0) / untied if untied else None
    # CLOCK_MOVED needs ANOTHER clock that now reproduces the vendor, by the
    # comparison's own MATCH rule; a moved FEED makes a neighbouring clock
    # nearer on some days without reproducing anything (found by running the
    # gate's I5, 2026-10-19, before any real reading: a 4 bp shift read as a
    # clock move on both fixed seeds).
    moved_to = None
    for lab in sorted({l for d in recent for l in store_closes[d]} - {clock}):
        ds = [d for d in recent if lab in store_closes[d]]
        if len(ds) < RECENT or not untied:
            continue
        m = statistics.median(_bp(store_closes[d][lab], vendor[d]) for d in ds)
        if m <= TOL_BP and wins.get(lab, 0) / untied >= MIN_WIN:
            moved_to = lab
    if moved_to:
        state, why = CLOCK_MOVED, (f"{moved_to} now reproduces the vendor "
                                   f"(nearest on {wins.get(moved_to, 0)} of "
                                   f"{untied} untied recent days)")
    elif rmed > TOL_BP and rmed > K * max(bmed, FLOOR_BP):
        state, why = DRIFT, (f"recent median {rmed:.2f} bp against a "
                             f"baseline of {bmed:.2f} bp; no other clock "
                             f"reproduces the vendor")
    else:
        state, why = QUIET, ""
    return DriftReading(symbol, state, clock, rmed, bmed, share, len(recent),
                        len(base), recent[-1], why)


def store_closes(candles: Sequence) -> Dict[str, Dict[str, float]]:
    """{iso day: {label: close}} from stored candles (COMPLETE ones only)."""
    out: Dict[str, Dict[str, float]] = {}
    for c in candles:
        if not c.complete or c.close is None:
            continue
        row = dict(c.clocks)
        row[FD.CONVENTION] = c.close
        out[c.date] = row
    return out
