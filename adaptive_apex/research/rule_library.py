"""The programme's rule functions, each with its grid, scope and source (F142 / CL-577).

**WHY A MODULE OF ITS OWN.** `scripts/run_specifications.py` holds every older rule and three sessions were
editing it on the day this began. `CANDIDATES` holds rules that are built and being measured; `ADMITTED` names
the ones that entered, and only those reach `run_specifications.SINGLE`. A candidate the bench refuses stays
here, uncalled by any loop, so its refusal can be reproduced from the record. Nothing else reads this file's
candidates.

**A RULE IS A PURE FUNCTION `fn(s, i, p, pos)`**, the engine's contract: `s` is (stamp, close) rows, `i` the
decision bar, `pos` the position held. Each reads nothing later than `s[i]`. `pos` must stay 0 or 1: the engine
reads any change of it as a turn and charges it.

**NO RULE KEEPS STATE OUTSIDE ITS ARGUMENTS.** A ratchet needs its path, so it REPLAYS from a bar at which the
position is known. No cache: `run_specifications._ema`'s id-keyed cache served one series another's values
(fault CL-297), and a key of (series identity, bar) has that shape.

**A RANGE RULE READS ONLY THROUGH `range_input.bar_range`.** None means no signal at that bar and is never
carried: R-CL571-1 clause 3 forbids it, and it is why `load_aux` is not the seam (addendum 1092).

R1: every parameter's basis is on its rule. "CHOSEN A PRIORI" means fixed before any measurement of this rule,
in the pre-registration filed under the programme's dated evidence folder.

DETERMINISM: no clock, no randomness; a date comes from the bar.
"""
from __future__ import annotations

import datetime as _dt
import math
from functools import lru_cache
from typing import Callable, Dict, List, Mapping, NamedTuple, Optional, Tuple

#: Bars in one day on a 24-hour venue. A rule stated in days converts through this.
_BARS_PER_DAY = {"15m": 96, "1h": 24, "4h": 6, "8h": 3, "1d": 1}


def _per_day(p: Mapping) -> int:
    """Bars per day for this cell. Without an interval the rule is on daily bars, as a bare replay is."""
    return _BARS_PER_DAY.get(p.get("interval") or "1d", 1)


def _closes(s, a: int, b: int) -> List[float]:
    return [row[1] for row in s[max(a, 0):b + 1]]


# ------------------------------------------------------------------------------- the Donchian ratchet
def _ratchet_held(s, i: int, n: int) -> bool:
    """Whether the ratchet is long at bar `i`, from the closes alone.

    Zarattini, Pagani & Barbon (2025, SFI RP 25-80): enter when the close reaches the max of the last n closes;
    exit on a close below a stop, where stop = max(prior stop, channel midpoint) and the stop never moves down.

    The position is KNOWN at any bar whose close is under its own midpoint: a held rule exits there, because the
    stop is at least that midpoint, and a flat rule cannot enter, because the entry close is the channel's top.
    So walk back to the nearest such bar and replay forward. The position therefore does not depend on where a
    replay began, which is what lets the judge and the paper twin agree from their first such bar."""
    if i < n:
        return False
    start = i
    while start >= n:
        window = _closes(s, start - n + 1, start)
        if s[start][1] < (max(window) + min(window)) / 2:
            break
        start -= 1
    held, stop = False, 0.0
    for j in range(max(start + 1, n), i + 1):
        window = _closes(s, j - n + 1, j)
        hi, lo = max(window), min(window)
        mid = (hi + lo) / 2
        if held:
            stop = max(stop, mid)
            if s[j][1] < stop:
                held = False
        elif s[j][1] >= hi:
            held, stop = True, mid
    return held


def r_donchian_ratchet(s, i, p, pos):
    """The Donchian midpoint ratchet. `n_days` from S1's grid: its own per-trade table rules out 5 and 10 at this
    estate's crypto round trip, and 30 is the candidate, chosen a priori from that arithmetic."""
    return 1 if _ratchet_held(s, i, p["n_days"] * _per_day(p)) else 0


def r_ratchet_vote(s, i, p, pos):
    """A full-or-flat form of S1's nine-model average: long while at least half of `votes` ratchets are long.
    **The vote is not published**: S1's Combo averages fractional positions, which this engine cannot hold. A new
    rule, chosen a priori, and named as such."""
    k = _per_day(p)
    votes = p["votes"]
    return 1 if 2 * sum(_ratchet_held(s, i, n * k) for n in votes) > len(votes) else 0


# -------------------------------------------------------------------------------- the weekly impulse
def r_weekly_impulse(s, i, p, pos):
    """Liu & Tsyvinski (2021, RFS): a top-quintile weekly return predicts the next one to four weeks, while the
    middle quintile earns about nothing. So not `ts_momentum`'s sign above zero: long while a `look_days` return
    above the 80th percentile of its own trailing two years fired within the last `hold_days`.

    A signal inside the hold EXTENDS it. The source sorts weeks and has no position rule; extending is what a
    stateless rule can state, chosen a priori. One threshold, the one at this bar, is read for the whole hold."""
    k = _per_day(p)
    look, hold, years = p["look_days"] * k, p["hold_days"] * k, 730 * k
    if i < look + 2:
        return 0
    first = max(look, i - years + 1)
    rets = sorted(s[j][1] / s[j - look][1] - 1.0 for j in range(first, i + 1))
    if len(rets) < years // 2:
        return 0
    cut = rets[int(0.8 * len(rets))]
    for j in range(i, max(i - hold, look - 1), -1):
        if s[j][1] / s[j - look][1] - 1.0 > cut:
            return 1
    return 0


# -------------------------------------------------------------------------------- the abnormal fall
def r_abnormal_drop(s, i, p, pos):
    """Caporale & Plastun (2020, FMPM): long after a day whose return sits below mean - k sd, in the best cell of
    their table (ETH, k 1.5, 3.96% a trade, no cost charged, direction chosen after seeing the sample). The window
    of 63 and the hold of 3 are chosen a priori; the paper closes the same day by fitted timing."""
    n, k, hold = p["n"], p["k"], p["hold"]
    if i < n + hold + 1:
        return 0
    for j in range(i, i - hold, -1):
        rets = [math.log(s[t][1] / s[t - 1][1]) for t in range(j - n, j)]
        mu = sum(rets) / n
        sd = math.sqrt(sum((x - mu) ** 2 for x in rets) / n)
        if sd > 0 and math.log(s[j][1] / s[j - 1][1]) < mu - k * sd:
            return 1
    return 0


def r_abnormal_fall_days(s, i, p, pos):
    """`r_abnormal_drop` with its window and hold stated in DAYS, so one structure reads the same span at every bar
    size (F142 / CL-777, wave 3, `research/R-CL777-rule-programme-wave3.md`). On a sub-day cell the abnormal move
    is one BAR's return against the bars of the last `n_days`, which is a different event from a day's move: that
    difference is what the sub-day phi door reads. Bases: k 2.0 is Caporale & Plastun (2020, JES 48(1), section 3,
    full text) on five FX pairs, "k = 2", no costs charged; k 1.5 is the admitted crypto form's (FMPM 2020). The
    hold of one day is the next-day reversal of that JES paper's Strategy 2 and the upper end of Miralles-Quiros &
    Miralles-Quiros (2022, J. Applied Economics) "between 6 and 24 hours after the event"; the window of 63 days is
    `abnormal_drop`'s a priori one, since neither source states its own."""
    per = _per_day(p)
    return r_abnormal_drop(s, i, {"n": p["n_days"] * per, "k": p["k"], "hold": p["hold_days"] * per}, pos)


# ------------------------------------------------------------------- the abnormal rise (wave 4, F216 / CL-777)
def r_abnormal_rise_days(s, i, p, pos):
    """The mirror of `r_abnormal_fall_days`: long after a bar whose return sits ABOVE mean + k sd, held `hold_days`.
    Caporale, Gil-Alana & Plastun (Computational Economics, "Short-term price overreactions: identification,
    testing, exploitation", read at ABSTRACT depth only): after an overreaction day the counter-movement "does not
    generate profits in the FOREX" and the "inertia" rule (same direction) is the one reported profitable there.
    Their k, window and hold are NOT verified from that paper; k 2.0 is the same authors' stated FX value (JES
    48(1), 2020, "k = 2"), the one-day hold and the 63-day window are `abnormal_fall_fx`'s, chosen a priori.
    Grade E for our use: no cost was charged and no single-pair long-side figure was read
    (`research/R-CL777-rule-programme-wave4.md`). Window and hold are in DAYS, as the fall's are."""
    per = _per_day(p)
    n, k, hold = p["n_days"] * per, p["k"], p["hold_days"] * per
    if i < n + hold + 1:
        return 0
    for j in range(i, i - hold, -1):
        rets = [math.log(s[t][1] / s[t - 1][1]) for t in range(j - n, j)]
        mu = sum(rets) / n
        sd = math.sqrt(sum((x - mu) ** 2 for x in rets) / n)
        if sd > 0 and math.log(s[j][1] / s[j - 1][1]) > mu + k * sd:
            return 1
    return 0


def _stamp_day(stamp) -> str:
    return str(stamp)[:10]


def _next_bar_same_day(stamp, per: int) -> bool:
    """Whether the bar AFTER this one starts on the same calendar day, by the clock alone (24 hours cut into `per`
    bars). Read from this bar's own stamp, never from the next row, so the exit is causal."""
    text = str(stamp)
    if len(text) < 16:
        return False
    minutes = int(text[11:13]) * 60 + int(text[14:16])
    return minutes + (1440 // per) < 1440


def r_abnormal_day_momentum(s, i, p, pos):
    """Caporale & Plastun (2020, J. Economic Studies 48(1) 211-222, full-text HTML), Strategy 1: "when it becomes
    clear that the current day is a day with abnormal price change ... a position in the direction of abnormal
    price change should be opened. This position should then be closed at the end of the day." Long side only (the
    engine is long or flat). The day is abnormal once its return SO FAR (this bar's close over the previous day's
    last close) passes the mean plus k sd of the previous `n_days` daily returns; "k = 2" is the paper's. Held
    while the NEXT bar still starts on the same day, flat over the day's end. The paper charges no cost, tests in
    sample on five pairs 2008-2018, uses open-to-close returns and does not state its averaging period: 63 days is
    `abnormal_drop`'s a priori window. A sub-day rule only: on daily bars it can never hold."""
    per = _per_day(p)
    if per <= 1:
        return 0
    n, k = p["n_days"], p["k"]
    today = _stamp_day(s[i][0])
    if not _next_bar_same_day(s[i][0], per):
        return 0
    if pos and i and _stamp_day(s[i - 1][0]) == today:
        return 1                            # entered earlier today
    # A position carried in from another day (a session gap swallowed that day's last bars) ends here: the
    # entry test below reads today alone.
    ends: List[float] = []                  # the last close of each earlier day, newest first
    day = today
    for j in range(i - 1, -1, -1):
        d = _stamp_day(s[j][0])
        if d != day:
            ends.append(s[j][1])
            day = d
            if len(ends) == n + 1:
                break
    if len(ends) < n + 1:
        return 0
    rets = [math.log(ends[t] / ends[t + 1]) for t in range(n)]
    mu = sum(rets) / n
    sd = math.sqrt(sum((x - mu) ** 2 for x in rets) / n)
    if sd <= 0:
        return 0
    return 1 if math.log(s[i][1] / ends[0]) > mu + k * sd else 0


# ---------------------------------------------------------------------------------- the clock window
def r_clock_window(s, i, p, pos):
    """Long while the bar's stamp hour lies in [start_hour, end_hour), UTC. Quantpedia's Bitcoin window (21:00 to
    23:00, grade B/C, no cost charged), and the fix and own-hours family on FX. Measured here for its turnover.
    The stamp is read as written and no vendor's bar convention is resolved, because nothing past the cost door
    depends on the exact hour; a rule that passed it would owe `intraday_session`'s close instants."""
    stamp = s[i][0]
    if len(stamp) <= 10:
        return 0
    hour = int(stamp[11:13])
    return 1 if p["start_hour"] <= hour < p["end_hour"] else 0


# ---------------------------------------------------------------------------------- the filter rule
def r_filter_rule(s, i, p, pos):
    """Alexander's filter, long or flat, on closes (Sweeney 1986 for FX; Neely, Weller & Ulrich 2009 found the
    4, 5 and 10% filters about equal to their 1973-1980 values over 1981-2005, nothing else in their table held).
    Long once the close is `y` above its low since the last exit; flat once it is `y` below its high since entry.

    Replays the last `window` bars from flat: a wrong starting state ends at the first flip, so the position does
    not depend on where an engine began. `window` 504 is chosen a priori, two trading years, against a 5% filter
    that flips a few times a year."""
    y, window = p["y"], p["window"]
    if i < 2:
        return 0
    start = max(0, i - window)
    held, low, high = False, s[start][1], s[start][1]
    for j in range(start + 1, i + 1):
        c = s[j][1]
        if held:
            high = max(high, c)
            if c <= high * (1 - y):
                held, low = False, c
        else:
            low = min(low, c)
            if c >= low * (1 + y):
                held, high = True, c
    return 1 if held else 0


# ------------------------------------------------------------------------------- the calendar rules
def good_friday(year: int) -> _dt.date:
    """Two days before Western Easter (the anonymous Gregorian computus, Meeus's form). Here because
    `session_calendar.us_market_holidays` excludes it by its own declared gap, `KNOWN_GAPS`, and this rule's date
    moves on it: the gate's first run read April 2019, 2022 and 2025 a day late for that reason."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return _dt.date(year, month, day + 1) - _dt.timedelta(days=2)


@lru_cache(maxsize=1024)
def expiry_of(year: int, month: int) -> _dt.date:
    """The month's standard option expiry: the third Friday, or the trading day before it when that Friday is a US
    market holiday (Good Friday, and Juneteenth since 2022). A pure function of the date. Read from the estate's own
    calendar plus `good_friday`, unlike the turn-of-month rule, because an expiry that moves may move either way."""
    from adaptive_apex.runtime.session_calendar import us_market_holidays
    first = _dt.date(year, month, 1)
    friday = first + _dt.timedelta(days=(4 - first.weekday()) % 7 + 14)
    day = friday
    holidays = us_market_holidays(year) | {good_friday(year)}
    while day in holidays or day.weekday() >= 5:
        day -= _dt.timedelta(days=1)
    return day


def r_opex_week(s, i, p, pos):
    """Stivers & Sun (2013, JBF): large stocks earn more in the week of the third Friday. Long from the close of
    the Friday before that week, flat at the close `exit_offset` calendar days from expiry. `exit_offset` 0 reads
    the source's week as a decision at expiry's close, whose fill is the next open; -1 decides a day earlier, so
    that a next-open fill still ends inside the week. Both are in the grid because the fill, not the source,
    separates them. A calendar and a date only: no price."""
    today = _dt.date.fromisoformat(s[i][0][:10])
    expiry = expiry_of(today.year, today.month)
    first = _dt.date(today.year, today.month, 1)
    prior_friday = first + _dt.timedelta(days=(4 - first.weekday()) % 7 + 7)
    return 1 if prior_friday <= today < expiry + _dt.timedelta(days=p["exit_offset"]) else 0


def r_halloween(s, i, p, pos):
    """Bouman & Jacobsen (2002, AER); Zhang & Jacobsen (2021, JIMF): long November to April. A date only."""
    return 1 if _dt.date.fromisoformat(s[i][0][:10]).month in (11, 12, 1, 2, 3, 4) else 0


# ------------------------------------------------------------------------------------- the range rules
def _range(s, i, p):
    """Bar `i`'s (open, high, low) or None, through the ruled reader and no other."""
    from adaptive_apex.series import range_input as _ri
    return _ri.bar_range(s, i, p)


def _atr(s, i, k, p) -> Optional[float]:
    """Mean true range over `k` bars; None if any of them has no range read."""
    if i < k + 1:
        return None
    total = 0.0
    for j in range(i - k + 1, i + 1):
        bar = _range(s, j, p)
        if bar is None:
            return None
        prior = s[j - 1][1]
        total += max(bar.high - bar.low, abs(bar.high - prior), abs(bar.low - prior))
    return total / k


def r_ibs(s, i, p, pos):
    """Internal bar strength, (close - low) / (high - low), below `entry`; exit above `exit` (Pagonidis 2013, grade
    B; Kinlay 2016, grade B). The only direct test of it at a next-open fill reads open-to-open Sharpe -0.27 to
    0.36 against 2.73 to 3.73 close to close (Pandey & Joshi 2023, a student preprint)."""
    bar = _range(s, i, p)
    if bar is None:
        return pos
    span = bar.high - bar.low
    if span <= 0:
        return pos
    v = (s[i][1] - bar.low) / span
    if pos:
        return 0 if v > p["exit"] else pos
    return 1 if v < p["entry"] else 0


def r_keltner_break(s, i, p, pos):
    """A close above the n-bar mean plus `m` average true ranges; exit on a close under that mean. The form the
    equity range break test (addendum 1085) measured. Keltner's and LeBeau's own texts were not read; no
    peer-reviewed test was found, so this is grade C and benched for whether it is breakout under another name."""
    n = p["n"]
    if i < n + 1:
        return 0
    mean = sum(_closes(s, i - n + 1, i)) / n
    if pos:
        return 0 if s[i][1] < mean else pos
    atr = _atr(s, i, n, p)
    return 1 if atr is not None and s[i][1] > mean + p["m"] * atr else 0


def r_nr7_close(s, i, p, pos):
    """The narrowest range of the last `n`, with an up close, entered at the close; exit on a close above the prior
    bar's high (Crabel 1990 for the bar; the close entry and exit are a practitioner's, read only as a snippet).
    A narrow bar forecasts a WIDE one, not a direction: benched against vcp and bollinger_squeeze."""
    n = p["n"]
    if i < n + 1:
        return 0
    bar = _range(s, i, p)
    if pos:
        prior = _range(s, i - 1, p)
        return 0 if prior is not None and s[i][1] > prior.high else pos
    if bar is None or not s[i][1] > s[i - 1][1]:
        return 0
    span = bar.high - bar.low
    for j in range(i - n + 1, i):
        other = _range(s, j, p)
        if other is None or other.high - other.low <= span:
            return 0
    return 1


def r_chandelier(s, i, p, pos):
    """Enter when the `look_days` return is positive and the close is above the exit line; exit on a close under
    highest high over `k` bars less `alpha` average true ranges (LeBeau's Chandelier, its usual 22 and 3 from
    memory; alpha 2.5 from Nguyen 2026's stated plateau, a vendor's unreviewed preprint on swaps at 4 bps).
    Stated from the window and not ratcheted, so it carries no path. The only published 4h and 8h structure found."""
    k, alpha = p["k_days"] * _per_day(p) if "k_days" in p else p["k"], p["alpha"]
    look = p["look_days"] * _per_day(p)
    if i < max(k, look) + 1:
        return 0
    atr = _atr(s, i, k, p)
    if atr is None:
        return pos
    high = 0.0
    for j in range(i - k + 1, i + 1):
        bar = _range(s, j, p)
        if bar is None:
            return pos
        high = max(high, bar.high)
    line = high - alpha * atr
    if pos:
        return 0 if s[i][1] < line else pos
    return 1 if s[i][1] > s[i - look][1] and s[i][1] > line else 0


class Rule(NamedTuple):
    fn: Callable
    grid: Tuple[dict, ...]
    candidate: dict
    theme: str
    shape: str
    markets: Tuple[str, ...]
    intervals: Tuple[str, ...]
    needs_range: bool
    mechanism: str = "time_series"


#: Every grid point is a counted look on its cell, so grids stay small: addendum 533 R3 retired the 9-12 point
#: grids as search space. Each point is a value its source states or the note above gives a basis for.
CANDIDATES: Dict[str, Rule] = {
    "donchian_ratchet": Rule(
        r_donchian_ratchet, ({"n_days": 20}, {"n_days": 30}, {"n_days": 60}), {"n_days": 30},
        "momentum", "breakout", ("crypto",), ("1d", "8h", "4h"), False),
    "ratchet_vote": Rule(
        r_ratchet_vote, ({"votes": (20, 30, 60, 90, 150)},), {"votes": (20, 30, 60, 90, 150)},
        "momentum", "breakout", ("crypto",), ("1d",), False),
    "weekly_impulse": Rule(
        r_weekly_impulse,
        tuple({"look_days": 7, "hold_days": h} for h in (14, 21, 28)), {"look_days": 7, "hold_days": 28},
        "momentum", "trend", ("crypto",), ("1d", "8h"), False),
    "abnormal_drop": Rule(
        r_abnormal_drop, ({"n": 63, "k": 1.5, "hold": 1}, {"n": 63, "k": 1.5, "hold": 3}),
        {"n": 63, "k": 1.5, "hold": 3}, "short_term_reversal", "stretch", ("crypto",), ("1d",), False),
    "clock_window": Rule(
        r_clock_window, ({"start_hour": 21, "end_hour": 23},), {"start_hour": 21, "end_hour": 23},
        "seasonality", "calendar", ("crypto", "fx"), ("1h",), False),
    "filter_rule": Rule(
        r_filter_rule,
        tuple({"y": y, "window": 504} for y in (0.04, 0.05, 0.10)), {"y": 0.05, "window": 504},
        "momentum", "trend", ("fx",), ("1d", "8h", "4h"), False),
    "opex_week": Rule(
        r_opex_week, ({"exit_offset": 0}, {"exit_offset": -1}), {"exit_offset": 0},
        "seasonality", "calendar", ("equity",), ("1d",), False),
    "halloween": Rule(
        r_halloween, ({},), {}, "seasonality", "calendar", ("equity",), ("1d",), False),
    "ibs": Rule(
        r_ibs, ({"entry": 0.2, "exit": 0.8},), {"entry": 0.2, "exit": 0.8},
        "short_term_reversal", "oscillator_extreme", ("equity", "crypto"), ("1d",), True),
    "keltner_break": Rule(
        r_keltner_break, ({"n": 20, "m": 1.5},), {"n": 20, "m": 1.5},
        "momentum", "breakout", ("equity", "crypto"), ("1d",), True),
    "nr7_close": Rule(
        r_nr7_close, ({"n": 7},), {"n": 7},
        "momentum", "breakout", ("equity", "crypto"), ("1d", "8h"), True),
    "chandelier": Rule(
        r_chandelier,
        ({"k": 22, "alpha": 2.5, "look_days": 30}, {"k": 22, "alpha": 3.5, "look_days": 30}),
        {"k": 22, "alpha": 2.5, "look_days": 30},
        "momentum", "ma_cross", ("crypto",), ("8h", "4h"), True),
    # Wave 2 (the pre-registration of that name): the two rules whose wave 1 TURNOVER failed a door, moved along
    # the unit the failure named, and nothing else.
    "filter_fast": Rule(
        r_filter_rule,
        tuple({"y": y, "window": 504} for y in (0.01, 0.02, 0.03)), {"y": 0.02, "window": 504},
        "momentum", "trend", ("fx",), ("1d", "8h", "4h"), False),
    "chandelier_days": Rule(
        r_chandelier,
        ({"k_days": 22, "alpha": 3.5, "look_days": 30},), {"k_days": 22, "alpha": 3.5, "look_days": 30},
        "momentum", "ma_cross", ("crypto",), ("8h", "4h"), True),
    # Wave 3 (F142 / CL-777, the pre-registration of that name): the one structure the graded passes found with
    # post-2000 evidence on FX, and the one sub-day crypto event they found, both close-only (FX range is refused
    # as ratified, addenda 1083 and 1085). Both grids are the two sourced k values at the sourced one-day hold.
    # The crypto rule also names 1d so its own daily form exists for the sub-day phi door; on 1d it is expected to
    # read as `abnormal_drop` under another name, and that reading is recorded, not hidden. Not FX 1h or 15m: no
    # pass found a source at those speeds, and a 63-day window is 6,048 15m bars, longer than the bench's tail.
    "abnormal_fall_fx": Rule(
        r_abnormal_fall_days,
        ({"n_days": 63, "k": 2.0, "hold_days": 1}, {"n_days": 63, "k": 1.5, "hold_days": 1}),
        {"n_days": 63, "k": 2.0, "hold_days": 1},
        "short_term_reversal", "stretch", ("fx",), ("1d", "8h", "4h"), False),
    "abnormal_fall_subday": Rule(
        r_abnormal_fall_days,
        ({"n_days": 63, "k": 2.0, "hold_days": 1}, {"n_days": 63, "k": 1.5, "hold_days": 1}),
        {"n_days": 63, "k": 2.0, "hold_days": 1},
        "short_term_reversal", "stretch", ("crypto",), ("1d", "8h", "4h"), False),
    # Wave 4 (F216 / CL-777, the pre-registration of that name, `research/R-CL777-rule-programme-wave4.md`): the
    # two long-side structures three graded passes found for a single currency pair on closes alone. Both grids are
    # the fall's two k values (2.0 is Caporale & Plastun's stated FX value; 1.5 the admitted crypto form's); every
    # other setting is the fall's a priori one. Bench order is this order. `abnormal_day_momentum` names no 1d
    # (it cannot hold over a day's end) and no 15m (a 63-day window is 6,048 bars, longer than the bench's tail).
    "abnormal_rise_fx": Rule(
        r_abnormal_rise_days,
        ({"n_days": 63, "k": 2.0, "hold_days": 1}, {"n_days": 63, "k": 1.5, "hold_days": 1}),
        {"n_days": 63, "k": 2.0, "hold_days": 1},
        "momentum", "breakout", ("fx",), ("1d", "8h", "4h"), False),
    "abnormal_day_momentum": Rule(
        r_abnormal_day_momentum,
        ({"n_days": 63, "k": 2.0}, {"n_days": 63, "k": 1.5}), {"n_days": 63, "k": 2.0},
        "momentum", "breakout", ("fx",), ("8h", "4h", "1h"), False),
}

#: The rules that entered, each on the cells it was admitted on, which are narrower than the cells it was benched
#: on where a door refused one: `nr7_close` on crypto failed its venue comparison (14.53% against 14.2%). Read by
#: `run_specifications` and `family_scope`. A name here must read ADMITTED in `config/rule_programme.yaml`, and a
#: test holds that. `us_only`: the instrument must be US-listed, because the rule reads a US market's calendar.
ADMITTED_SCOPE: Dict[str, dict] = {
    "opex_week": {"markets": ("equity",), "intervals": ("1d",), "us_only": True},
    "nr7_close": {"markets": ("equity",), "intervals": ("1d",), "us_only": False},
    "abnormal_drop": {"markets": ("crypto",), "intervals": ("1d",), "us_only": False},
    # CL-777 wave 3 (2026-11-18): benched ADMIT on fx 1d and 8h; fx 4h refused by cost (RP-abnormal-fall-fx-4h).
    "abnormal_fall_fx": {"markets": ("fx",), "intervals": ("1d", "8h"), "us_only": False},
    # CL-777 wave 4 (2026-11-20): the rise benched ADMIT on fx 1d and 8h, the day momentum on fx 8h; fx 4h and
    # 1h refused by cost (RP-abnormal-rise-fx-4h, RP-abnormal-day-momentum-subday).
    "abnormal_rise_fx": {"markets": ("fx",), "intervals": ("1d", "8h"), "us_only": False},
    "abnormal_day_momentum": {"markets": ("fx",), "intervals": ("8h",), "us_only": False},
}
ADMITTED: Tuple[str, ...] = tuple(ADMITTED_SCOPE)

#: Admitted families the creation loop does NOT hunt, from a dated data day on (F147 / CL-614, R-CL614-1,
#: self-resolved under R-CL577-1, ledger addendum of 2026-11-10). The admission stands and its evidence is still
#: true; what stopped is the hunt. A family stays here only while every cell of it can never pass gate 1, and
#: leaves by deleting its entry, which is the one-word revert. Keyed on the DATA day the scope reads, never a
#: clock (the determinism rule): a cell on data before `from` is decided as before.
#: `nr7_close`: its grid has one point, so the plateau door (R-CL-15 door 2) reads CANNOT_EVALUATE on every
#: cell and gate 1 cannot pass; the one second point with a primary basis, Crabel's NR4, was benched on
#: 2026-11-10 and REFUSED by addendum 533 R2's breadth (+0.468 against 0.5), `scripts/mc_cl614_nr4_point.py`,
#: research/R-CL614-nr4-second-point.md.
PAUSED: Dict[str, dict] = {
    "nr7_close": {
        "from": "2026-11-10",
        "why": "nr7_close's grid has one point, so gate 1's plateau door can never evaluate it and no cell can "
               "pass (CL-614); its one sourced second point, NR4, was refused by the breadth door (+0.468 under "
               "0.5)",
        "reopen_when": "a second registered point clears the rule bench and CL-254's door "
                       "(scripts/mc_cl614_nr4_point.py shows the route)",
    },
}


def pause_reason(family: str, data_date: str) -> Optional[str]:
    """Why an admitted family is not hunted on this data day, or None. Read by `family_scope.ScopeContext.decide`
    before the family's cell scope, so a paused family spends no look."""
    entry = PAUSED.get(family)
    if entry is None or not data_date or str(data_date)[:10] < entry["from"]:
        return None
    return (f"{family} is paused from {entry['from']} (R-CL614-1): {entry['why']}; "
            f"reopens when {entry['reopen_when']}")


def scope_refusal(family: str, market: Optional[str], symbol: str, interval: str) -> Optional[str]:
    """Why an admitted programme family may not run on this cell, or None."""
    scope = ADMITTED_SCOPE[family]
    if interval not in scope["intervals"]:
        return f"{family} was admitted on {scope['intervals']} only (R-CL577-1); not {interval}"
    if market not in scope["markets"]:
        return f"{family} was admitted on {scope['markets']} only (R-CL577-1); {symbol} reads {market}"
    if scope["us_only"] and not symbol.upper().endswith(".US"):
        return f"{family} reads the US option calendar: US-listed names only"
    return None


def admitted_single() -> Dict[str, Callable]:
    return {f: CANDIDATES[f].fn for f in ADMITTED}


def admitted_grids() -> Dict[str, Tuple[List[dict], dict]]:
    return {f: ([dict(g) for g in CANDIDATES[f].grid], dict(CANDIDATES[f].candidate)) for f in ADMITTED}


__all__ = ["ADMITTED", "ADMITTED_SCOPE", "CANDIDATES", "Rule", "admitted_grids", "admitted_single", "expiry_of",
           "scope_refusal"]
