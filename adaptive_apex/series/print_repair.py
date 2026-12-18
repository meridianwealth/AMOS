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


# =====================================================================================================
# F18 / CL-1112, CL-1128, R-CL1112-1 (session A14, 2026-12-14; BUILT PROVISIONALLY under ledger note
# 0766b79b, Hussain reviews after): the FORWARD guard. The rule above is a HISTORY rule (it needs bars
# on both sides); a paper step judges its newest bar with no right-hand neighbour. Research and gate:
# research/R-CL1112-1128-forward-print-guard.md, scripts/mc_cl1112_forward_print_guard.py.
#
# THE GAP (R3). Since CL-1397 a close at x10 or more of its predecessor is held on the paper path; a
# print under x10 is stepped and booked for good (the engine never revisits a processed bar), and the
# S1-1 bound reads it on both its book and its comparator. `outlier_policy.yaml` states the live rule
# (`live: quarantine_until_judged`) and nothing on the forward path implemented it.
#
# WHAT IT DOES. A bar after `after` is QUARANTINED, marked at the previous accepted close ("no new
# price that day"), when ALL hold:
#   1. the policy's neighbour band, applied to the bar's one-bar log RETURN against the previous
#      half_window one-bar log returns of the SERVED series (left side only), flags it, at the policy
#      file's own k, half_window, min_side and granularity (no copy here);
#   2. the bar before it was not FLAGGED (one bar at most: a level that persists is not a print, a
#      level shift must not be re-flagged against a substituted close every day, and the bar that
#      returns from a print booked earlier must not be held at the bad level);
#   3. the instrument's own cached 1h day return does NOT confirm the move (REFUTE, read the other way
#      round). Unread is not confirmation: a real move is then marked one day late, never erased.
# Every flag is recorded (quarantined, or passed with why); a quarantined bar is an
# `outlier_policy.Exclusion` carrying the original close, the jump and the 1h reading.
#
# STATED LIMITS. The 1h file is the same vendor's other product (CL-1217): a bad level both files carry
# reads as confirmed. A real move on a lagging 1h file is marked a day late (about 0.09% of bars,
# measured). A persisting bad level under x10 is booked from its second bar. Deterministic: no clock.
# =====================================================================================================

FORWARD_RULE = "forward_quarantine"
FORWARD_RULE_VERSION = 1
QUARANTINED = "QUARANTINED"
FORWARD_PROVISIONAL = ("built provisionally under ledger note 0766b79b (R-CL1112-1, CL-1112, CL-1128); "
                       "Hussain reviews after")


def _band(policy: Mapping) -> Tuple[float, int, int, float]:
    rule = policy["data_errors"]["rule"]
    return (float(rule["k"]), int(rule["half_window"]), int(rule["min_side"]),
            float(rule["granularity_ticks"]))


def return_flag(prev_logs: Sequence[float], x: float, policy: Mapping) -> Optional[Tuple[bool, float]]:
    """(flagged, deviation in MAD units) for log price `x` judged on its LEFT neighbours' one-bar log
    returns; None where the band cannot judge (fewer than min_side returns, or no dispersion)."""
    k, hw, ms, gt = _band(policy)
    logs = list(prev_logs)[-(hw + 1):]
    rets = [b - a for a, b in zip(logs, logs[1:])]
    if len(rets) < ms or not logs:
        return None
    ordered = sorted(rets)
    n = len(ordered)
    med = ordered[n // 2] if n % 2 else 0.5 * (ordered[n // 2 - 1] + ordered[n // 2])
    scale = sum(abs(r - med) for r in rets) / n
    if scale <= 0.0:
        return None
    steps = [abs(b - a) for a, b in zip(logs, logs[1:]) if b != a]
    allowance = gt * min(steps) if steps else 0.0
    dev = abs((x - logs[-1]) - med)
    return dev > k * scale + allowance, dev / scale


def confirms(h1_day_return: Optional[float], jump: float) -> Optional[bool]:
    """True where the 1h day return shows the move (at least REFUTE of it, same sign); False where it
    refutes it; None where there is no reading."""
    if h1_day_return is None:
        return None
    return not (abs(h1_day_return) < REFUTE * abs(jump) or h1_day_return * jump < 0)


def quarantine_forward(series: Sequence[Tuple[str, float]], policy: Mapping,
                       h1_day_returns: Optional[Mapping[str, float]],
                       after: str) -> Tuple[List[Tuple[str, float]], dict]:
    """(series, reading): bars dated after `after` that the forward rule quarantines set to the
    previous accepted close (same length, same dates); every flag recorded by name."""
    s = list(series)
    reading = {"rule": FORWARD_RULE, "rule_version": FORWARD_RULE_VERSION,
               "provisional": FORWARD_PROVISIONAL, "after": str(after)[:10],
               "h1_days": len(h1_day_returns or {})}
    try:
        px = [float(p) for _, p in s]
    except (TypeError, ValueError):
        return s, {**reading, "state": NOT_JUDGED, "why": "a non-numeric close"}
    logs = [math.log(p) if p > 0 else None for p in px]
    quarantined, passed = [], []
    hw = _band(policy)[1]

    def flagged(j: int) -> bool:
        if j < 1 or logs[j] is None:
            return False
        got_j = return_flag([x for x in logs[max(0, j - hw - 1):j] if x is not None], logs[j], policy)
        return bool(got_j and got_j[0])
    for i in range(1, len(s)):
        d = str(s[i][0])[:10]
        if d <= str(after)[:10] or logs[i] is None:
            continue
        prev = [x for x in logs[max(0, i - hw - 1):i] if x is not None]
        got = return_flag(prev, logs[i], policy)
        if not got or not got[0]:
            continue
        if flagged(i - 1):
            # the one-bar cap, widened by the twin test: a bar after ANY flagged bar (quarantined,
            # confirmed, or booked before admission) is a return to or from a level, not a print;
            # quarantining it would hold the earlier bad level
            passed.append({"index": i, "date": d, "why": "the bar before it was flagged"})
            continue
        base = s[i - 1][1]
        jump = math.log(px[i] / float(base)) if float(base) > 0 else None
        if jump is None:
            continue
        x = (h1_day_returns or {}).get(d)
        c = confirms(x, jump)
        if c:
            passed.append({"index": i, "date": d, "why": "the 1h record shows the move",
                           "h1_day_return": x, "jump": jump})
            continue
        rec = Exclusion(index=i, rule=FORWARD_RULE, rule_version=FORWARD_RULE_VERSION,
                        statistic=got[1], band=_band(policy)[0]).as_record()
        rec.update({"date": d, "original": px[i], "set_to": float(base), "jump": jump,
                    "h1_day_return": x, "why": ("no 1h reading that day" if c is None
                                                else "the 1h record refutes the move")})
        quarantined.append(rec)
        s[i] = (s[i][0], float(base))
    state = QUARANTINED if quarantined else (WATCHED if passed else CLEAN)
    return s, {**reading, "state": state, "quarantined": quarantined, "passed": passed}


def screened_dates(consumed: Sequence[Mapping], history: Sequence[Tuple[str, float]], policy: Mapping,
                   h1_day_returns: Optional[Mapping[str, float]]) -> Dict[str, dict]:
    """S1-1 (CL-1128): {date: why} of the bars a leg's returns must NOT be read across — every bar the
    paper stage FIRST consumed (`holder_restatement.STORE_CONSUMED` rows: date, value, prev_date,
    prev_value) that the forward rule flags on that consumed vintage and the 1h record does not
    confirm. Judged as the paper step would have judged it: the cached history before the bar, its
    previous bar replaced by the consumed vintage's. The caller drops the bar's date AND the next date
    of the leg from BOTH sides of the book."""
    hist = sorted((str(d)[:10], float(v)) for d, v in history if v and float(v) > 0)
    out: Dict[str, dict] = {}
    seen = set()
    hw = _band(policy)[1]
    for r in sorted(consumed, key=lambda r: str(r.get("date", ""))):
        d = str(r.get("date", ""))[:10]
        if not d or d in seen:
            continue
        seen.add(d)
        try:
            v, pv = float(r.get("value")), float(r.get("prev_value"))
        except (TypeError, ValueError):
            continue
        if v <= 0 or pv <= 0:
            continue
        prev = [math.log(x) for dd, x in hist if dd < d][-(hw + 1):]
        if prev:
            prev[-1] = math.log(pv)
        got = return_flag(prev, math.log(v), policy)
        if not got or not got[0]:
            continue
        if str(r.get("prev_date", ""))[:10] in out:
            continue                    # the return from a screened print, already dropped with it
        jump = math.log(v / pv)
        if confirms((h1_day_returns or {}).get(d), jump):
            continue
        out[d] = {"rule": FORWARD_RULE, "jump": jump, "statistic": got[1],
                  "h1_day_return": (h1_day_returns or {}).get(d)}
    return out
