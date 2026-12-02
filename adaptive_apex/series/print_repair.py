"""F18 / CL-97, R-CL97-1 (session A2, 2026-12-02; BUILT PROVISIONALLY under
ledger note 0766b79b, Hussain reviews after): a daily bad print is repaired
ONLY where the instrument's own 1h record refutes it.

THE GAP, NAMED BEFORE THE BUILD (R3)
====================================
`config/outlier_policy.yaml`'s neighbour rule (BNHLS 2009, Q4) runs WATCH-ONLY
in the data gate since the 2026-10-09 sitting (CL-39 sub-ruling 6): *"flagging
every price it judges bad and changing nothing, until evidence shows what it
catches and whether it ever mistakes a real crash-and-recovery for an error;
it then returns to him before it may fix data."* Nothing returned, so a
flagged print reached every judged daily series unaltered.

The evidence, measured on the live cache 2026-12-02
(`research/R-CL97-1-bad-print-alter.md` step 1): the rule flags 170 daily bars
in 67 series, and it DOES mistake real moves — NOK.US 2021-01-27 (+0.33 and
back, the 1h file shows the move) and stablecoin depegs. A rule acting on the
flag alone would erase them (Arnott, Harvey & Markowitz 2019, 3(d), grade A:
*"Assuming the observation is based on valid data, the model should explain
all data"*).

WHAT THIS MODULE DOES (option A, pre-registered at 593adf9b, gate
`scripts/mc_cl97_1_corroborated_repair.py` GREEN on two seeds)
=============================================================
A daily bar is repaired only when ALL hold:

1. the neighbour rule flags it, at the policy file's own values
   (`outlier_policy.scan_with_policy`, no copy of k or the window here);
2. it is a ONE-BAR spike: the next bar undoes at least `SHAPE` of the jump
   (a level that persists is not a print; blocks belong to `seam_repair` and
   `first_block`);
3. the instrument's own 1h record covers that day AND refutes the print: its
   day return (last 1h close over the previous day's last 1h close) is under
   `REFUTE` of the daily jump in size, or of the opposite sign. No 1h reading
   is NOT a refutation: the bar stays, recorded as unread.

The repair writes the PREVIOUS close into the bar (a "no new price that day"
value, as the policy's live quarantine would leave it; a neighbour mean would
put the next days' prices into the bar, a hindsight leak). The date stays, so
the count-based holdout boundary does not move (CL-941's precedent). Every
repaired bar is an `outlier_policy.Exclusion` record carrying its original
value and the 1h reading; every flagged bar NOT repaired is recorded with the
reason, so the watch record is kept.

STATED LIMITS: on the live cache only 28 of 125 flagged daily spikes have a
1h reading, so A alters 25 bars and leaves 97 flagged spikes as they are; a
1h record that is itself flat on a real move would make A erase it (not
covered by the worlds; auditable from each record's `h1_day_return`).
Intraday intervals are not touched. Deterministic: no clock, no randomness.
"""
from __future__ import annotations

import math
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research.outlier_policy import Exclusion, scan_with_policy

RULE = "print_repair"
RULE_VERSION = 1
PROVISIONAL = ("built provisionally under ledger note 0766b79b (R-CL97-1, CL-97); "
               "Hussain reviews after")

#: CHOSEN A PRIORI and pre-registered before the gate (R-CL97-1 step 3,
#: 8a38084b; step 4, 593adf9b). SHAPE: a one-bar spike is >= 80% undone by the
#: next bar. REFUTE: the 1h day return under half the daily jump; the gate's
#: sensitivity at 1/3 and 2/3 moved no count. PROVISIONAL figures in a
#: decision path.
SHAPE = 0.8
REFUTE = 0.5

REPAIRED = "REPAIRED"
CLEAN = "CLEAN"
WATCHED = "WATCHED"          # flagged, not repaired (reasons per bar)
NOT_JUDGED = "NOT_JUDGED"


def day_returns(hourly: Sequence[Tuple[str, float]]) -> Dict[str, float]:
    """{day: log(last 1h close that day / last 1h close of the previous day
    present)} from (timestamp, close) rows, in their own order."""
    last: Dict[str, float] = {}
    for ts, v in hourly:
        try:
            v = float(v)
        except (TypeError, ValueError):
            continue
        if v > 0:
            last[str(ts)[:10]] = v
    days = sorted(last)
    return {d: math.log(last[d] / last[p]) for p, d in zip(days, days[1:])}


def repair(series: Sequence[Tuple[str, float]], policy: Mapping,
           h1_day_returns: Optional[Mapping[str, float]]) -> Tuple[List[Tuple[str, float]], dict]:
    """(series, reading): the daily series with refuted one-bar prints set to
    the previous close (same length, same dates), and what was done, by name."""
    s = list(series)
    reading = {"rule": RULE, "rule_version": RULE_VERSION, "provisional": PROVISIONAL,
               "h1_days": len(h1_day_returns or {})}
    px = [p for _, p in s]
    if len(px) < 3 or any(not isinstance(p, (int, float)) for p in px):
        return s, {**reading, "state": NOT_JUDGED, "why": "fewer than 3 numeric bars"}
    scan = scan_with_policy(px, policy)
    repaired, watched = [], []
    for e in scan.exclusions:
        i = e.index
        d = s[i][0]
        if i < 1 or i + 1 >= len(px) or min(px[i - 1], px[i], px[i + 1]) <= 0:
            watched.append({"index": i, "date": d, "why": "edge or non-positive"})
            continue
        up = math.log(px[i] / px[i - 1])
        back = math.log(px[i + 1] / px[i])
        if up == 0 or -back / up < SHAPE:
            watched.append({"index": i, "date": d, "why": "not a one-bar spike"})
            continue
        x = (h1_day_returns or {}).get(str(d)[:10])
        if x is None:
            watched.append({"index": i, "date": d, "why": "no 1h reading that day"})
            continue
        if not (abs(x) < REFUTE * abs(up) or x * up < 0):
            watched.append({"index": i, "date": d, "why": "the 1h record shows the move",
                            "h1_day_return": x, "jump": up})
            continue
        rec = Exclusion(index=i, rule=RULE, rule_version=RULE_VERSION,
                        statistic=e.statistic, band=e.band).as_record()
        rec.update({"date": d, "original": px[i], "set_to": s[i - 1][1],
                    "jump": up, "h1_day_return": x})
        repaired.append(rec)
    for rec in repaired:                       # previous close, from the ORIGINAL series
        i = rec["index"]
        s[i] = (s[i][0], px[i - 1])
    state = REPAIRED if repaired else (WATCHED if watched else CLEAN)
    return s, {**reading, "state": state, "flagged": len(scan.exclusions),
               "repaired": repaired, "watched": watched}
