"""A junk LEADING BLOCK of a daily series, found and neutralised in place.

F03 / CL-941 and CL-948 (session A2, 2026-11-20). BUILT PROVISIONALLY under
Hussain's direction of 2026-11-20 (ledger note 0766b79b, "yes for 1"): a
ruling-held row is built after its four steps and reviewed by him after.
Research: `research/R-CL941-junk-first-bar.md` and
`research/R-CL948-leading-block.md` (both READY on `tools/ask_readiness.py`).

THE GAP, NAMED (R3). A vendor's daily history can open on prints that are
not tradable prices:
* CHRW.US's first bar is 15.8x the next session;
* MRVL.US's first three bars sit on a 4x split basis (divided by 4 they run
  smoothly into the fourth);
* TAO-USD's first bar is 1/696 of the next.
Nothing judged them. `research/outlier_policy.py` refuses a bar without
neighbours on both sides (*"a one-sided window cannot tell a spike from a
jump"*), and the cache's provenance trusts every bar. The kill criteria's
buy-and-hold comparator starts at bar 0 (`run_specifications.trades_for`),
so a junk lead scales every KC1-KC3 verdict on the series by its factor.

WHAT THIS DOES (rule B1C, R-CL948 step 3):
* bars 0..L-1 (a block of 1 to `MAX_BLOCK` bars) are flagged when the move
  from bar L-1 to bar L is more than `JUMP_FACTOR`, more than `MULTIPLE`
  times every move inside the block, and more than `MULTIPLE` times each of
  the next `NEXT_MOVES` moves, and the two bars are at most `GAP_DAYS`
  calendar days apart;
* where several qualify, the largest jump is taken;
* each flagged bar takes bar L's value, so no return is earned across the
  block.

The DATES are kept, so the series' length and its count-based holdout
boundary do not move (R-CL941 step 3: dropping bar 0 moved the boundary in
one series in four). Every neutralised bar is recorded as an
`outlier_policy.Exclusion` with its original value. It runs once, at the
start only. A one-bar block is CL-941's SCAN exactly.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The rows ask that the junk not
set the comparator. This also:
* keeps the original values on the record, so a wrong call can be read
  back and undone;
* reads a calendar gap as a gap, not a jump: SU.PA's 585-day gap after four
  flat prints is left alone;
* says NOT_JUDGED, never CLEAN, where it cannot judge (too few bars, or a
  non-positive price).

LIMITS (each measured in the notes):
* real wild listings are untested; the genuine starts were mid-history;
* junk inside an already-wild early stretch is missed (ARB, DASH, DOGE in
  CL-941's gate);
* a jump that is not 5x the moves before it is not seen.

Pure: no file, no clock. The creation loop's `prepare_instrument` applies
it to daily series. Paper, live and the forward registry do not.
"""

from __future__ import annotations

import datetime
import math
from typing import List, Optional, Sequence, Tuple

from adaptive_apex.research.outlier_policy import Exclusion

RULE = "first_block"
RULE_VERSION = 1
PROVISIONAL = ("built provisionally under ledger note 0766b79b (CL-941, CL-948); "
               "Hussain reviews after")

#: The four numbers, each CHOSEN A PRIORI and pre-registered before its gate:
#: 2x and 5x and 4 moves in R-CL941 step 4 (48f446bd; gate
#: `scripts/mc_cl941_first_bar.py`); 20 bars and 7 days in R-CL948 step 4
#: (9b5b236a; gate `scripts/mc_cl948_leading_block.py`, recall 0.999, 1 false
#: flag in 11,037 genuine starts). PROVISIONAL figures in a decision path.
JUMP_FACTOR = 2.0
MULTIPLE = 5.0
NEXT_MOVES = 4
MAX_BLOCK = 20
GAP_DAYS = 7

NEUTRALISED = "NEUTRALISED"
CLEAN = "CLEAN"
NOT_JUDGED = "NOT_JUDGED"


def _days(a: str, b: str) -> Optional[int]:
    try:
        return (datetime.date.fromisoformat(str(b)[:10])
                - datetime.date.fromisoformat(str(a)[:10])).days
    except ValueError:
        return None


def find(dates: Sequence[str], closes: Sequence[float]) -> Tuple[int, float]:
    """(L, ln jump): the leading block B1C flags, or (0, 0.0)."""
    r = [math.log(closes[k + 1] / closes[k]) for k in range(len(closes) - 1)]
    best, best_j = 0, 0.0
    for i in range(1, MAX_BLOCK + 1):
        if i + NEXT_MOVES > len(r):
            break
        j = r[i - 1]
        inside = max((abs(x) for x in r[:i - 1]), default=0.0)
        nxt = max(abs(x) for x in r[i:i + NEXT_MOVES])
        gap = _days(dates[i - 1], dates[i])
        if (abs(j) > math.log(JUMP_FACTOR) and abs(j) > MULTIPLE * inside
                and abs(j) > MULTIPLE * nxt and gap is not None and gap <= GAP_DAYS
                and abs(j) > abs(best_j)):
            best, best_j = i, j
    return best, best_j


def neutralise(series: Sequence[Tuple[str, float]]) -> Tuple[List[Tuple[str, float]], dict]:
    """(series, reading): the series with a flagged leading block neutralised in
    place (same length, same dates), and what was done, by name."""
    s = list(series)
    reading = {"rule": RULE, "rule_version": RULE_VERSION, "provisional": PROVISIONAL}
    need = 1 + NEXT_MOVES + 1
    head = s[:MAX_BLOCK + NEXT_MOVES + 1]
    if len(s) < need:
        return s, {**reading, "state": NOT_JUDGED,
                   "why": f"{len(s)} bars; the rule needs at least {need}"}
    if any(not isinstance(p, (int, float)) or p <= 0 for _, p in head):
        return s, {**reading, "state": NOT_JUDGED,
                   "why": "a non-positive or missing price in the leading bars"}
    L, j = find([d for d, _ in head], [p for _, p in head])
    if not L:
        return s, {**reading, "state": CLEAN}
    to = s[L][1]
    excl = [Exclusion(index=k, rule=RULE, rule_version=RULE_VERSION,
                      statistic=abs(j), band=math.log(JUMP_FACTOR)).as_record()
            for k in range(L)]
    original = [[d, p] for d, p in s[:L]]
    for k in range(L):
        s[k] = (s[k][0], to)
    return s, {**reading, "state": NEUTRALISED, "block_bars": L,
               "jump_factor": math.exp(abs(j)), "jump_up": j > 0,
               "jump_between": [series[L - 1][0], series[L][0]],
               "neutralised_to": to, "original": original, "exclusions": excl}
