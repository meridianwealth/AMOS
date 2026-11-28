"""WHICH FILL a verdict stands on — the convention each engine prices a decision
at, declared once, and the same rule replayed under the others (CL-476, F01).

THE GAP (R3)
============
Three engines price one decision three ways and none says so. The creation
judge (`scripts/run_specifications.py` `single_returns`: ``held =
positions[t].get(i - 1, 0)`` then ``math.log(s[i][1] / s[i - 1][1])``) fills a
position decided on close i-1 AT close i-1. The paper twin
(`adaptive_apex/testing/t1_paper.py` `step_paper`: *"execute yesterday's
decision at TODAY's close, worsened"*) fills it at close i. The live path fills
it when the order reaches the venue: minutes after the close on a continuous
venue (`adaptive_apex/runtime/execution_delay.py`), at the NEXT OPEN for a
daily equity order sent after the session (fault CL-479). No pass row, registry
row or frozen T0 record named the convention a strategy was judged under, so a
reader of a pass could not know which of three strategies had been tested.

WHAT THIS MODULE IS
===================
1. `ENGINES` — the convention each engine RUNS, with the file and the quoted
   line it was read from. A declaration, pinned by tests that recompute the
   engine's own returns through `convention_returns`: if an engine's fill
   moves, the declaration fails rather than drifts.
2. `convention_returns` — ONE replay primitive. A position decided at bar i-1
   is executed at `fill[i-1]` and held to `fill[i]`; the turn is charged at
   bar i exactly as `single_returns` charges it. With ``fill = closes`` it IS
   `single_returns` for one instrument, float for float (the twin test).
3. `fills_for` — the fill prices of each convention from a series' own
   columns: SAME_CLOSE (the close the rule read), NEXT_CLOSE (the next close),
   NEXT_OPEN (the next bar's open — only where `open_clock` says the open
   column IS the next executable price), and `latency_fills` for a continuous
   venue (the price a fixed latency after a cutoff, from finer bars).
4. `open_clock` — whether a series' OPEN column can stand for the next
   executable price, per calendar year. MEASURED, not assumed: on the vendor's
   FX cross dailies the open is on another clock from the close since 2011
   (sd(log open[i+1]/close[i]) is a full day's move on a market that never
   closes), so a "next-open" figure there is a next-close fill in true time.
5. `sensitivity` — the holdout Sharpe under each convention with its standard
   error and the shift in standard errors, and a WORD: ROBUST, SENSITIVE
   (an executable convention moves the Sharpe down by one standard error or
   more) or UNMEASURED (named, with why). RECORDED; it gates nothing.

WHAT IT IS NOT
==============
It does not choose the judge's convention. Which fill the judge and the paper
twin SHARE is a ruling on what a pass MEANS (CL-476, "Needs a ruling" YES;
the equity leg is CL-479's). Nothing here is read by a decision path.

*(Superseded 2026-11-02, the same day, by the ruling: CL-476 RULED by
Hussain, "yes", option (1), R-CL476-1, ledger addendum 1019. The paragraph
above is kept as what this module was before the ruling.)*

THE RULING (R-CL476-1) AND WHAT THIS MODULE NOW CARRIES FOR IT
==============================================================
The creation judge prices each decision at the fill its VENUE can give: a
continuous venue (FX, crypto) at the signal close plus the MEASURED execution
delay, priced from the series' own 1h bars; a session venue (exchange-listed
equities) at the next open; and the NEXT CLOSE, bar by bar, wherever the
series cannot price that fill, the fallback named on the row. The paper twin
stays at T-R1. New judgements only.

6. `FillPlan` / `plan_fills` — the fill of every decision, bar by bar: the
   price INSIDE the next bar at which it executes, flagged executable or
   fallback, with the reason. A decision's fill always lies in the bar after
   it (an open, a close plus a delay shorter than the bar, or the next close),
   so the fills are in time order and any mix of them is a real execution
   path whose P&L telescopes — nothing is earned at a seam.
7. `earned` — the ONE per-bar formula: the position decided two bars back is
   held from the bar's open-of-holding (the previous close) to the fill, the
   position decided one bar back from the fill to the close; a turn is
   charged on the bar its fill lies in. Returns stay DATED BY THE MARKET BAR
   they happen in, so a date join (the regime labels, g4, the cross-rule
   pool) still pairs the same market day. `run_specifications.single_returns`
   and `spec_ensemble.ensemble` call it when handed a plan.
8. `FillPlan.fill_path` — the same fills indexed by DECISION, for the readers
   that score whole trades on a price path (the kill criteria): a decision at
   bar k executes at ``fill_path[k]``.
9. `measured_latency_s` — the execution delay the judge may add, read from
   `adaptive_apex/runtime/execution_delay.py`'s own record and only where that
   record BOUNDS it; an unmeasured delay is no delay at all, so the bar falls
   back to the next close, named.

DETERMINISM: no clock is read and no random draw is made; every instant is a
parameter.
"""

from __future__ import annotations

import datetime as _dt
import math
import statistics
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

#: The record's schema version. Bumped on any change to a key's meaning.
#: 2: the judge prices at the venue-executable fill (R-CL476-1) and the block
#: names the plan its verdict stood on.
VERSION = "fill-convention-3"

#: The ruling the judge's fill rests on (ledger addendum 1019).
RULING = "R-CL476-1"

SAME_CLOSE = "same_close"
NEXT_CLOSE = "next_close"
NEXT_OPEN = "next_open"
CLOSE_PLUS_LATENCY = "close_plus_latency"
#: CL-517 question (b), RULED (R-CL517-2, ledger addendum 1057): a sub-day
#: decision priced at its close plus a DECLARED per-venue delay bound, because
#: the venue's delay is not yet measured. A judgement priced so may enter T0
#: and T1 paper and WAITS ON A MEASURED DELAY before T2 (`delay_wait_reason`).
CLOSE_PLUS_BOUND = "close_plus_bound"
#: The judge's convention since R-CL476-1: the venue's executable fill bar by
#: bar, the next close where the series cannot price it.
VENUE_EXECUTABLE = "venue_executable"

CONTINUOUS = "continuous"
SESSION = "session"

#: What each convention MEANS, in one sentence — the words a record carries.
MEANING = {
    SAME_CLOSE: ("decided on close i, filled AT close i (zero latency); "
                 "executable only by a closing-auction order on a signal "
                 "computed before the auction cutoff"),
    NEXT_CLOSE: "decided on close i, filled at close i+1 (one bar of delay)",
    NEXT_OPEN: ("decided on close i, filled at the open of bar i+1 (the next "
                "session's open on a session venue)"),
    CLOSE_PLUS_LATENCY: ("decided on close i, filled a fixed latency after "
                         "it on a continuous venue, priced from finer bars"),
    CLOSE_PLUS_BOUND: ("decided on close i (a sub-day bar), filled the "
                       "venue's DECLARED a-priori delay bound after it, "
                       "priced from finer bars, because its measured delay "
                       "does not exist yet (R-CL517-2)"),
    VENUE_EXECUTABLE: ("decided on close i, filled where its venue can fill "
                       "it (continuous: close plus the measured delay; "
                       "session: the next open), at close i+1 on any bar the "
                       "series cannot price that (R-CL476-1)"),
}


@dataclass(frozen=True)
class Engine:
    """One engine's fill, read from its code — never assumed."""
    name: str
    convention: str
    source: str
    quote: str


#: The conventions the estate's engines RUN today. Each is pinned by a test
#: that recomputes the engine's returns through this module.
#:
#: Since R-CL476-1 the creation JUDGE prices at the venue-executable fill
#: (its plan is handed to `single_returns`, which then calls `earned`); the
#: sweep's screen and the pilot that nominate a candidate to the judge still
#: read `single_returns` with no plan, the same close. That split is
#: deliberate and one-directional: a same-close screen is the OPTIMISTIC fill
#: (the gate's run 2 reads it passing every edge an executable judge passes),
#: so it can only send the judge more candidates, never withhold an
#: executable one; the judge's verdict is the one priced at the venue.
#:
#: [Dated note, 2026-11-04, F16 / CL-523:] `paper_twin` below is the twin's
#: DAILY fill and its declaration is unchanged. A SUB-DAY step now fills at
#: the first close of its own series at or after the decision's close instant
#: plus `decision_delay_s` (the judge's delay owners), which is the next close
#: only where the bar is longer than the delay (`t1_paper.FillDelay`).
ENGINES = {
    "creation_judge": Engine(
        "creation_judge", VENUE_EXECUTABLE,
        "scripts/run_specifications.py single_returns",
        "g = fc.earned(hp2, hp1, f, s[i - 1][1], s[i][1])"),
    "creation_screen": Engine(
        "creation_screen", SAME_CLOSE,
        "scripts/run_specifications.py single_returns",
        "held = positions[t].get(i - 1, 0); "
        "r = math.log(s[i][1] / s[i - 1][1]) if held else 0.0"),
    "paper_twin": Engine(
        "paper_twin", NEXT_CLOSE,
        "adaptive_apex/testing/t1_paper.py step_paper",
        "# 1) execute yesterday's decision at TODAY's close, worsened"),
}

#: The live path is VENUE-dependent and not one engine's constant: a
#: continuous venue fills a latency after the close; a session-venue daily
#: order sent after the close fills at the next open (fault CL-479).
LIVE_BY_VENUE_CLASS = {
    "continuous": CLOSE_PLUS_LATENCY,
    "session": NEXT_OPEN,
}

#: The code-history fact that lets a judged row written BEFORE this record
#: existed be attributed rather than guessed: the two lines of
#: `single_returns` that set the fill have not changed since the function was
#: written (`git log -L` on them returns one commit). Derived from code
#: history, 2026-11-02.
JUDGE_FILL_SINCE = {"commit": "f530a04f", "date": "2026-08-25"}

#: Materiality: one standard error of the holdout Sharpe. CHOSEN A PRIORI as
#: CL-476's own footing (the row fixed it before measuring), so this record
#: and the row read the same line.
MATERIAL_SE = 1.0

#: `open_clock`'s line for a CONTINUOUS venue: the open column is the next
#: executable price only where sd(log open[i+1]/close[i]) is below this share
#: of sd(close-to-close). DERIVED FROM DATA, 2026-11-02, from the empty gap
#: between the two populations it separates: BTC-USD.CC reads 0.00 to 0.11 in
#: every year 2010-2026, the FX crosses CHFSGD and CHFZAR read 0.97 to 1.01 in
#: every year 2011-2026 (scratchpad measurement, re-run by
#: `scripts/mc_cl476_fill_convention.py`). Years between (the crosses'
#: 2003-2010, 0.13 to 0.74) are MIXED and refused, never interpolated.
OPEN_ALIGNED_MAX = 0.25

#: Fewer than this many bars in a calendar year and its open clock is not read.
OPEN_CLOCK_MIN_BARS = 50

ALIGNED = "ALIGNED"
MISALIGNED = "MISALIGNED"
SESSION_OPEN = "SESSION_OPEN"
UNREAD = "UNREAD"

ROBUST = "ROBUST"
SENSITIVE = "SENSITIVE"
UNMEASURED = "UNMEASURED"


class FillConventionUndefined(ValueError):
    """A convention asked of a series that cannot price it."""


# ── the one replay primitive ────────────────────────────────────────────────

def positions_for(rule: Callable, series: Sequence, params: Mapping,
                  warmup: int) -> Dict[int, int]:
    """The rule's position at each bar from `warmup`, exactly as
    `single_returns` walks it: ``pos = fn(s, i, params, pos)``."""
    pos, seq = 0, {}
    for i in range(warmup, len(series)):
        pos = rule(series, i, params, pos)
        seq[i] = pos
    return seq


def convention_returns(series: Sequence, positions: Mapping[int, int],
                       fill: Sequence[Optional[float]], cost: float,
                       warmup: int) -> List[Tuple[str, Optional[float]]]:
    """Per-bar net log return of ONE instrument under a fill.

    A position decided at bar i-1 is executed at ``fill[i-1]`` and held until
    the next decision executes at ``fill[i]``; a turn at bar i is charged
    ``cost / 2`` at bar i, as `single_returns` charges it. With
    ``fill[i] == series[i][1]`` this IS `single_returns` for one instrument.
    A bar whose fill is None (no price exists yet, or the clock is refused)
    reads None and is dropped by every reader, never zero.
    """
    out: List[Tuple[str, Optional[float]]] = []
    for i in range(warmup, len(series)):
        if i < 1:
            out.append((series[i][0], None))
            continue
        held = positions.get(i - 1, 0)
        a, b = fill[i - 1], fill[i]
        if held and (a is None or b is None or a <= 0 or b <= 0):
            out.append((series[i][0], None))
            continue
        r = math.log(b / a) if held else 0.0
        if positions.get(i, 0) != held:
            r -= cost / 2
        out.append((series[i][0], r))
    return out


def fills_for(convention: str, closes: Sequence[float],
              opens: Optional[Sequence[Optional[float]]] = None
              ) -> List[Optional[float]]:
    """The execution price of a decision made at each bar, by convention.

    SAME_CLOSE: the close the rule read. NEXT_CLOSE: the next bar's close.
    NEXT_OPEN: the next bar's open — `opens` must be on the close's clock
    (`open_clock`); a None open is a bar with no executable price.
    The last bar of a delayed convention has no fill yet and reads None.
    """
    n = len(closes)
    if convention == SAME_CLOSE:
        return list(closes)
    if convention == NEXT_CLOSE:
        return [closes[i + 1] if i + 1 < n else None for i in range(n)]
    if convention == NEXT_OPEN:
        if opens is None or len(opens) != n:
            raise FillConventionUndefined(
                "NEXT_OPEN needs an open column of the same length as the "
                "closes; a series without one cannot price a next-open fill")
        return [opens[i + 1] if i + 1 < n else None for i in range(n)]
    raise FillConventionUndefined(f"unknown convention {convention!r}")


def latency_fills(decision_times: Sequence[_dt.datetime],
                  fine: Sequence[Tuple[_dt.datetime, float]],
                  latency: _dt.timedelta) -> List[Optional[float]]:
    """The price `latency` after each decision instant, from finer bars keyed
    by their CLOSE instant: the first fine close at or after the decision
    plus the latency. None where no fine bar exists within one fine step of
    that instant (a gap is not a fill). Both sequences must be sorted."""
    out: List[Optional[float]] = []
    j = 0
    step = (fine[1][0] - fine[0][0]) if len(fine) > 1 else latency
    for t in decision_times:
        target = t + latency
        while j < len(fine) and fine[j][0] < target:
            j += 1
        if j < len(fine) and fine[j][0] - target <= step:
            out.append(fine[j][1])
        else:
            out.append(None)
    return out


# ── the judge's plan (R-CL476-1) ───────────────────────────────────────────

#: Fallback reasons, the words a record carries for a bar priced at the next
#: close instead of its venue's fill.
NO_OPEN = "no recorded open for the bar"
NO_LATENCY = "execution delay not measured"
NO_CLOCK = "the bar's close instant is not on a confirmed clock"
#: CL-517: the finer bars are the 1h file for a bar of an hour or more and the
#: minute store (`series/minute_bars.py`) for a sub-hour bar. No judged row has
#: ever carried this reason (no delay is bounded yet), so its words could change.
NO_FINE = "no finer bar inside the next bar at the close plus the delay"
INTRADAY_SESSION = ("an intraday bar on a session venue: its next open is not "
                    "a session open")
#: CL-517 (F131): an intraday decision on a session venue whose next bar lies
#: in the NEXT session — its fill would be that session's open, which no
#: intraday file records.
SESSION_BOUNDARY = ("an intraday decision whose next bar is in the next "
                    "session: that session's open is not recorded")
NOT_PLANNED = "no fill plan was built for this call"
#: R-CL521-2 (Hussain, ledger addendum 1064): the rule's own words on a record.
LATE_RULE = ("R-CL521-2: a delay longer than its bar fills at the first close "
             "of the same series at or after the decision's close plus the "
             "delay; R-CL521-3: past the session's close an entry is not "
             "taken and an exit carries to the next session's first close at "
             "or after its open plus the delay")
#: A decision whose delay fits inside its next bar, where an EARLIER decision's
#: late fill lands on that bar's close: both fill there, on an irregular bar.
LATE_SAME_BAR = "an earlier decision's late fill lands on this bar's close"
#: The ONE declared word for R-CL521-2 and R-CL521-3 in the judge: "same_series"
#: as ruled; "next_close" reverts every such decision to the shipped fallback.
LATE_FILL_POLICY = "same_series"
#: R-CL568-1 (addendum 1086, Hussain, "yes"): where the delay bound exceeds a one-hour
#: bar by this small margin, a decision is SCORED at the next close. The rest of
#: R-CL521-2 stands, and R-CL521-3 still reads the BOUND, so a decision whose bound
#: runs past its session's close is held exactly as before. The margin is the 60 s
#: the ruling was given on, IBKR's 3,660 s against a 3,600 s bar, read as narrowly as
#: that: a bound further over goes back to R-CL521-2. It falls away when the scheduler
#: brings the bound under the bar. Measured, one week of minutes, mean |error| in bps
#: ruled / next close: SPY 12.45 / 2.24, EURUSD 5.22 / 2.91; no trade-level result
#: moves beyond noise (`scripts/measure_cl568_late_close_choice.py`). "as_ruled_1064"
#: reverts it.
HOUR_BAR_S = 3600.0
LATE_HOUR_MARGIN_S = 60.0
LATE_HOUR_POLICY = "next_close"
LATE_HOUR_POLICIES = ("next_close", "as_ruled_1064")
LATE_HOUR_RULE = ("R-CL568-1: a delay bound over a one-hour bar by at most 60 s is "
                  "scored at the next close; the bound still decides what is held")
LATE_FILL_POLICIES = ("same_series", "next_close")

#: F153 / CL-541: a fill taken from the FINE feed is carried onto the judged
#: series' own level by the fine feed's RETURN over the delay window: fill =
#: close[j-1] * fine(t) / fine(close instant of j-1), so no leg is priced at
#: the other feed's level. Measured (research/R-CL521-ii-bound-pricing.md
#: section 1): EURUSD's 15m bar close sat a median +2.74 bps above the minute
#: close at the same instant on 99.4% of 469 bars, which a fill priced at the
#: minute level charged or credited as return wherever only one leg fell back.
#: A fine feed with no close AT the anchor instant cannot be carried and falls
#: back (`NO_ANCHOR`). "level" reverts to the minute level, as before.
#: AMENDED 2026-11-11, same day (session A6): the first form carried the ratio
#: at ONE instant, close[j-1] / fine(close j-1), which imports that close's
#: TRANSIENT noise into the fill; `scripts/mc_cl476_fill_convention.py` (a
#: world whose closes carry observation noise over an exact fine price) read
#: I8/I9 RED on it. The level carried is now the MEDIAN of close / fine over
#: the last `ANCHOR_WINDOW` anchor instants up to and including bar j-1
#: (causal): a persistent offset is removed, a transient one is diluted rather
#: than imported (Putnins 2013: feeds whose noise differs). R1: 20, chosen a
#: priori, one trading day of 1h bars and a week of 15m sessions' worth of
#: closes; the median's breakdown point is half the window.
FINE_ANCHOR_POLICY = "ratio"
FINE_ANCHOR_POLICIES = ("ratio", "level")
ANCHOR_WINDOW = 20
NO_ANCHOR = "no fine close at the decision bar's own close to carry the fill from"


@dataclass(frozen=True)
class Retimed:
    """A rule's decided path carried to where its decisions FILL.

    `positions[j]` reads as a decided position always has: held from the close
    of bar j+1, so every reader's formula stands unchanged. `refused` are the
    entries R-CL521-3 did not take, `carried` the exits it carried, each a
    decision bar index. `moved` counts a fill that lands on the close an
    earlier fill already took. One position per bar cannot show two orders on
    one close, and netting them would drop the round trip's cost the paper twin
    charges (measured: 13 of 474 fills on SPY's 1h series, the only difference
    from the twin), so the later order goes to the next close, a bar past the
    rule's first close, and pays its leg there."""
    positions: Mapping[int, object]
    refused: Tuple[int, ...] = ()
    carried: Tuple[int, ...] = ()
    moved: int = 0


def venue_class_for(symbol: str) -> str:
    """CONTINUOUS for a venue that never closes in the trading week (crypto
    `.CC`, every `.FOREX` pair including spot metals), SESSION otherwise. The
    same suffix rule `loop_background` uses for its calendar class."""
    return CONTINUOUS if symbol.endswith((".CC", ".FOREX")) else SESSION


def earned(prev2: float, prev1: float, fill: float, c0: float,
           c1: float) -> float:
    """The GROSS log return on one bar, dated by that bar: the position decided
    two bars back is held from the previous close `c0` to `fill` (where the
    decision of one bar back executes, inside this bar), the position decided
    one bar back from `fill` to this close `c1`. Positions are weights (0/1
    for a single rule, p-bar for a station). With ``fill == c1`` this is the
    one-bar-delayed (next-close) return; with ``fill == c0`` it is the
    same-close return."""
    g = 0.0
    if prev2:
        g += prev2 * math.log(fill / c0)
    if prev1:
        g += prev1 * math.log(c1 / fill)
    return g


@dataclass(frozen=True)
class FillPlan:
    """Where each decision executes, bar by bar.

    ``inner[j]`` is the price INSIDE bar j at which the decision taken on bar
    j-1 executes (``inner[0]`` is None: nothing was decided before the first
    bar). ``executable[j]`` says whether that price is the venue's fill
    (`target`) or the next-close fallback, ``reasons[j]`` why a fallback
    fell back."""
    venue_class: str
    target: str
    inner: Tuple[Optional[float], ...]
    executable: Tuple[bool, ...]
    reasons: Tuple[str, ...]
    latency_s: Optional[float] = None
    latency_basis: str = ""
    inputs: Tuple[Tuple[str, str], ...] = ()
    #: R-CL521-2/3, by DECISION bar k and empty on every plan neither touches:
    #: the bar at whose close (or inside which) decision k fills, None where
    #: the series ends first; whether its delay runs past its session's close;
    #: that session's close, for the record of an entry not taken.
    fill_bar: Tuple[Optional[int], ...] = ()
    past_close: Tuple[bool, ...] = ()
    session_close: Tuple[Optional[str], ...] = ()
    late_priced_s: Optional[float] = None   # R-CL568-1

    def __post_init__(self):
        n = len(self.inner)
        if len(self.executable) != n or len(self.reasons) != n:
            raise FillConventionUndefined("a plan's columns differ in length")
        if self.fill_bar and not (len(self.fill_bar) == len(self.past_close)
                                  == len(self.session_close) == n):
            raise FillConventionUndefined("a plan's late columns differ in length")

    def retimed(self, decided: Mapping[int, object]) -> Retimed:
        """The rule's decided path at its fills. On a plan with no late column
        it is the path itself, so every plan R-CL521 does not touch prices
        float for float as it did.

        The walk is the paper twin's (`testing/t1_paper.py` `_decide`), read
        against what the queue will leave and not what the rule last said: a
        refused entry is asked again at the next bar while the signal stands,
        and an exit is only ever an exit of something the queue holds. Nothing
        here reads a price, so no future value can reach a decision."""
        if not self.fill_bar:
            return Retimed(positions=decided)
        fills: Dict[int, object] = {}
        refused, carried = [], []
        moved, intended, last = 0, 0, 0
        for k in sorted(decided):
            v = decided[k]
            if bool(v) == bool(intended):
                continue
            late = k < len(self.past_close) and self.past_close[k]
            if late and v:
                refused.append(k)
                continue
            if late:
                carried.append(k)
            intended = v
            f = self.fill_bar[k] if k < len(self.fill_bar) else None
            if f is None:
                continue                # the series ends before it fills
            if f <= last:
                f = last + 1
                moved += 1
                if f >= len(self.inner):
                    continue            # no close left to carry it to
            fills[f], last = v, f
        held, out = 0, {}
        for j in range(len(self.inner) - 1):
            if j + 1 in fills:
                held = fills[j + 1]
            if j in decided:
                out[j] = held
        last_key = len(self.inner) - 1
        if last_key in decided:
            out[last_key] = held
        return Retimed(positions=out, refused=tuple(refused),
                       carried=tuple(carried), moved=moved)

    @property
    def n_executable(self) -> int:
        return sum(1 for j in range(1, len(self.inner)) if self.executable[j])

    @property
    def n_fallback(self) -> int:
        return len(self.inner) - 1 - self.n_executable

    def convention(self) -> str:
        """The single word the plan's bars add up to: its target when every
        bar is executable, NEXT_CLOSE when none is, VENUE_EXECUTABLE (the
        mix, counted in the record) otherwise."""
        if self.n_fallback == 0 and self.n_executable:
            return self.target
        if self.n_executable == 0:
            return NEXT_CLOSE
        return VENUE_EXECUTABLE

    def split(self, closes: Sequence[float]
              ) -> Tuple[List[float], List[float]]:
        """``(a, b)`` per bar: ``a[j] = log(inner[j] / c[j-1])`` and
        ``b[j] = log(c[j] / inner[j])`` — the two holdings `earned` weighs.
        Bar 0 reads (0, 0)."""
        if len(closes) != len(self.inner):
            raise FillConventionUndefined("plan and closes differ in length")
        a, b = [0.0], [0.0]
        for j in range(1, len(closes)):
            f = self.inner[j]
            a.append(math.log(f / closes[j - 1]))
            b.append(math.log(closes[j] / f))
        return a, b

    def fill_path(self) -> List[Optional[float]]:
        """The fills indexed by DECISION: a decision on bar k executes at
        ``fill_path[k] == inner[k + 1]``; the last bar's decision has no fill
        yet and reads None."""
        return [self.inner[k + 1] for k in range(len(self.inner) - 1)] + [None]

    def counts_between(self, dates: Sequence[str], first: str, last: str) -> dict:
        """Counts over the bars dated in [first, last], for a record."""
        ex = fb = 0
        why: Dict[str, int] = {}
        for j in range(1, len(self.inner)):
            if first <= dates[j] <= last:
                if self.executable[j]:
                    ex += 1
                else:
                    fb += 1
                    why[self.reasons[j]] = why.get(self.reasons[j], 0) + 1
        return {"executable": ex, "fallback": fb,
                "fallback_reasons": dict(sorted(why.items()))}

    def as_record(self, dates: Optional[Sequence[str]] = None,
                  holdout_from: Optional[str] = None) -> dict:
        why: Dict[str, int] = {}
        for j in range(1, len(self.inner)):
            if not self.executable[j]:
                why[self.reasons[j]] = why.get(self.reasons[j], 0) + 1
        rec = {
            "ruling": RULING,
            "venue_class": self.venue_class,
            "target": self.target,
            "target_means": MEANING[self.target],
            "convention": self.convention(),
            "bars_executable": self.n_executable,
            "bars_fallback": self.n_fallback,
            "fallback": NEXT_CLOSE,
            "fallback_reasons": dict(sorted(why.items())),
            "latency_s": self.latency_s,
            "latency_basis": self.latency_basis,
            "inputs": dict(self.inputs),
        }
        if self.fill_bar:
            rec["late_rule"] = LATE_RULE
        if self.late_priced_s is not None:
            rec["late_hour_rule"] = LATE_HOUR_RULE
            rec["decisions_past_close"] = sum(self.past_close)
            rec["decisions_past_their_bar"] = sum(
                1 for k, f in enumerate(self.fill_bar[:-1])
                if f is None or f != k + 1)
        if dates is not None and holdout_from is not None:
            rec["holdout"] = self.counts_between(dates, holdout_from, "~")
        return rec


def next_close_plan(closes: Sequence[float], *, venue_class: str, target: str,
                    reason: str, latency_s: Optional[float] = None,
                    latency_basis: str = "",
                    inputs: Sequence[Tuple[str, str]] = ()) -> FillPlan:
    """Every bar at the pre-registered fallback, with one reason."""
    n = len(closes)
    return FillPlan(
        venue_class=venue_class, target=target,
        inner=(None,) + tuple(closes[1:]),
        executable=(False,) * n, reasons=("",) + (reason,) * (n - 1),
        latency_s=latency_s, latency_basis=latency_basis,
        inputs=tuple(inputs))


def plan_fills(series: Sequence[Tuple[str, float]], *, venue_class: str,
               interval: str = "1d",
               opens: Optional[Mapping[str, float]] = None,
               close_utc: Optional[Mapping[str, _dt.datetime]] = None,
               fine: Optional[Sequence[Tuple[_dt.datetime, float]]] = None,
               latency_s: Optional[float] = None, latency_basis: str = "",
               why_no_inputs: str = "",
               inputs: Sequence[Tuple[str, str]] = (),
               session_day: Optional[Mapping[str, object]] = None,
               bounded: bool = False,
               closure: Optional[Mapping[str, tuple]] = None) -> FillPlan:
    """The judge's fills for one series, bar by bar (R-CL476-1).

    SESSION: a decision on bar j-1 executes at bar j's OPEN, ``opens[date]``,
    already on the series' own price scale; a bar with no positive open falls
    back. An intraday bar on a session venue falls back entirely (its "next
    open" is the next bar, not the next session) — UNLESS (CL-517,
    R-CL517-4, provisional) a bounded delay, each bar's close instant, finer
    bars and each bar's trading day (`session_day`) are all given: inside a
    session the venue trades continuously, so a decision is then priced as a
    continuous venue's is, at its close plus the delay, and only where its
    next bar lies in the SAME session; a decision whose next bar opens the
    next session falls back (`SESSION_BOUNDARY`).

    CONTINUOUS: a decision on bar j-1 executes at the first 1h close at or
    after ``close_utc[date_{j-1}] + latency_s``, provided that 1h close lies
    inside bar j (no later than ``close_utc[date_j]``); ``fine`` is keyed by
    each 1h bar's CLOSE instant and sorted. With no measured latency every bar
    falls back (`NO_LATENCY`); a bar whose own or previous close instant is
    not on a confirmed clock falls back (`NO_CLOCK`); a bar with no such 1h
    close falls back (`NO_FINE`).

    The fallback is the next close: ``inner[j] = close[j]``.

    `bounded` (R-CL517-2): `latency_s` is the venue's DECLARED bound, not a
    measurement, and the plan's target is CLOSE_PLUS_BOUND, so every record
    names what its fills stood on.

    `closure` (R-CL521-2 and R-CL521-3, Hussain, ledger addenda 1064 and 1065)
    maps a bar's stamp to (its session's close, the next session's open), only
    where the market really closes, and {} for a venue that never does
    (`intraday_session.session_closures`). Given, on a SUB-DAY bar: a delay
    longer than the bar fills at the first close of the SAME series at or after
    the decision's close plus the delay, from the series alone, so no finer bar
    is needed; a delay running past the session's close is held (`retimed`).
    Not given, and for a daily bar, nothing changes. Those plans carry the late
    columns and `FillPlan.retimed` turns a rule's path into its fills.
    """
    closes = [c for _, c in series]
    dates = [d for d, _ in series]
    n = len(series)
    target = NEXT_OPEN if venue_class == SESSION else CLOSE_PLUS_LATENCY
    if venue_class not in (SESSION, CONTINUOUS):
        raise FillConventionUndefined(f"venue class {venue_class!r}")
    if LATE_FILL_POLICY not in LATE_FILL_POLICIES:
        raise FillConventionUndefined(f"LATE_FILL_POLICY {LATE_FILL_POLICY!r}")
    late = (closure if interval != "1d" and LATE_FILL_POLICY == "same_series"
            else None)
    common = dict(venue_class=venue_class, target=target,
                  latency_s=latency_s, latency_basis=latency_basis,
                  inputs=tuple(inputs))
    if venue_class == SESSION:
        if interval != "1d":
            if (latency_s is None or not close_utc or not session_day
                    or not (fine or late is not None)):
                return next_close_plan(closes, reason=INTRADAY_SESSION, **common)
            common["target"] = CLOSE_PLUS_BOUND if bounded else CLOSE_PLUS_LATENCY
            return _latency_plan(series, close_utc, fine or (), latency_s, common,
                                 session_day=session_day, late=late,
                                 priced_s=pricing_delay_s(interval, latency_s))
        if not opens:
            return next_close_plan(closes, reason=why_no_inputs or NO_OPEN,
                                   **common)
        inner: List[Optional[float]] = [None]
        ex, why = [False], [""]
        for j in range(1, n):
            o = opens.get(dates[j])
            if o is not None and o > 0:
                inner.append(float(o))
                ex.append(True)
                why.append("")
            else:
                inner.append(closes[j])
                ex.append(False)
                why.append(NO_OPEN)
        return FillPlan(inner=tuple(inner), executable=tuple(ex),
                        reasons=tuple(why), **common)
    if bounded and interval != "1d":
        common["target"] = CLOSE_PLUS_BOUND
    if latency_s is None:
        return next_close_plan(closes, reason=why_no_inputs or NO_LATENCY,
                               **common)
    if not close_utc or not (fine or late is not None):
        return next_close_plan(closes, reason=why_no_inputs or NO_FINE,
                               **common)
    return _latency_plan(series, close_utc, fine or (), latency_s, common,
                         late=late, priced_s=pricing_delay_s(interval, latency_s))


def session_closures(clock, close_at, *, reach_days=14):
    """R-CL521-3: for each bar, (the close of the session it lies in, the next
    session's open), only where the market really closes after it. Contiguous
    trading days are one session (fx runs 17:00 to 17:00 from Monday to Friday,
    so only Friday's close is a closure). A 24-hour UTC venue has none; a bar
    outside every session, or a venue with no clock, is not named. Read by the
    paper twin (`scripts/t1_paper_run.py`) and the judge
    (`scripts/loop_background.py`), so the two hold the same decisions."""
    if clock.kind is None or clock.venue == "utc_day":
        return {}
    one = _dt.timedelta(days=1)
    by_day, out = {}, {}
    for d, t in close_at.items():
        day = clock.day_of(t)
        if day is None:
            continue
        if day not in by_day:
            close, cur, nxt = clock.bounds(day)[1], day, None
            for _ in range(reach_days):
                cur = cur + one
                b = clock.bounds(cur)
                if b is None:
                    continue
                if b[0] <= close:
                    close = b[1]
                    continue
                nxt = b[0]
                break
            by_day[day] = (close, nxt)
        out[d] = by_day[day]
    return out


def pricing_delay_s(interval: str, delay_s: Optional[float]) -> Optional[float]:
    """The delay a decision is SCORED at: the delay itself, but for R-CL568-1's case.
    What is held past a session's close reads the delay itself, always. One answer
    for the judge and the twin, which `scripts/mc_cl521_judge_late_fill.py` holds equal."""
    if LATE_HOUR_POLICY not in LATE_HOUR_POLICIES:
        raise FillConventionUndefined(f"LATE_HOUR_POLICY {LATE_HOUR_POLICY!r}")
    if (delay_s is not None and interval == "1h" and LATE_HOUR_POLICY == "next_close"
            and 0.0 < float(delay_s) - HOUR_BAR_S <= LATE_HOUR_MARGIN_S):
        return HOUR_BAR_S
    return delay_s


def _first_close_at(times: Sequence, after: int, due: _dt.datetime) -> Optional[int]:
    """The first bar after `after` whose close instant is at or after `due`."""
    for f in range(after + 1, len(times)):
        if times[f] is not None and times[f] >= due:
            return f
    return None


def _latency_plan(series, close_utc, fine, latency_s, common, *,
                  session_day: Optional[Mapping[str, object]] = None,
                  late: Optional[Mapping[str, tuple]] = None,
                  priced_s: Optional[float] = None) -> FillPlan:
    """A decision on bar j-1 executes at the first fine close at or after its
    close instant plus the delay, provided that fine close lies inside bar j;
    with `session_day`, only where bars j-1 and j share a trading day.

    With `late` (R-CL521-2/3; see `plan_fills`), a decision whose delay ends
    past bar j fills at the first close of this series at or after it, and one
    whose delay ends past its session's close is marked to be held. A MISSING
    fine bar inside bar j is a data gap, not a long delay, and stays NO_FINE.

    `priced_s` (R-CL568-1): where it differs from the delay, the late fill is the
    first close at or after the decision plus it; the hold still reads the delay."""
    closes = [c for _, c in series]
    dates = [d for d, _ in series]
    n = len(series)
    lat = _dt.timedelta(seconds=float(latency_s))
    if late is None or priced_s is None or float(priced_s) == float(latency_s):
        priced = lat
    else:
        priced = _dt.timedelta(seconds=float(priced_s))
        common = dict(common, late_priced_s=float(priced_s))
    inner, ex, why = [None], [False], [""]
    times = [close_utc.get(d) for d in dates]
    fill_bar: List[Optional[int]] = list(range(1, n)) + [None]
    past = [False] * n
    sess: List[Optional[str]] = [None] * n
    late_fills = set()
    k = 0
    if FINE_ANCHOR_POLICY not in FINE_ANCHOR_POLICIES:
        raise FillConventionUndefined(f"FINE_ANCHOR_POLICY {FINE_ANCHOR_POLICY!r}")
    fine_at = {t: v for t, v in fine}
    # the persistent close/fine level as of each bar, from that bar's own and
    # earlier anchors only (causal); None where no anchor has been seen
    anchor_level: List[Optional[float]] = []
    ratios: List[float] = []
    for i in range(n):
        ti = close_utc.get(dates[i])
        f = fine_at.get(ti) if ti is not None else None
        if f is not None and f > 0 and closes[i] > 0:
            ratios.append(float(closes[i]) / float(f))
            del ratios[:-ANCHOR_WINDOW]
        anchor_level.append(statistics.median(ratios) if ratios else None)
    for j in range(1, n):
        t0, t1 = close_utc.get(dates[j - 1]), close_utc.get(dates[j])
        if t0 is None or t1 is None or t1 <= t0:
            inner.append(closes[j])
            ex.append(False)
            why.append(NO_CLOCK)
            continue
        if late is not None:
            due = t0 + lat
            shut = late.get(dates[j - 1])
            f = _first_close_at(times, j - 1, due) if due > t1 else j
            # R-CL521-3 reads the bound whatever R-CL568-1 does to the price
            over = shut is not None and (
                due > shut[0] or (f is not None and times[f] > shut[0]))
            if priced != lat:
                f = _first_close_at(times, j - 1, t0 + priced) if t0 + priced > t1 else j
            if over or due > t1:
                if over:
                    past[j - 1] = True
                    sess[j - 1] = shut[0].strftime("%Y-%m-%dT%H:%M:%SZ")
                    f = (None if shut[1] is None
                         else _first_close_at(times, j - 1, shut[1] + lat))
                fill_bar[j - 1] = f
                if f is not None:
                    late_fills.add(f)
                inner.append(closes[j])
                ex.append(True)
                why.append("")
                continue
        if session_day is not None:
            d0, d1 = session_day.get(dates[j - 1]), session_day.get(dates[j])
            if d0 is None or d1 is None or d0 != d1:
                inner.append(closes[j])
                ex.append(False)
                why.append(SESSION_BOUNDARY)
                continue
        target_t = t0 + lat
        while k < len(fine) and fine[k][0] < target_t:
            k += 1
        if k < len(fine) and fine[k][0] <= t1 and fine[k][1] > 0:
            if FINE_ANCHOR_POLICY == "ratio":
                level = anchor_level[j - 1]
                if level is None:
                    inner.append(closes[j])
                    ex.append(False)
                    why.append(NO_ANCHOR)
                    continue
                inner.append(float(fine[k][1]) * level)
            else:
                inner.append(float(fine[k][1]))
            ex.append(True)
            why.append("")
        else:
            inner.append(closes[j])
            ex.append(False)
            why.append(NO_FINE)
    if any(past) or any(f is None or f != i + 1
                        for i, f in enumerate(fill_bar[:-1])):
        for f in late_fills:
            if f < len(inner) and ex[f] and inner[f] != closes[f]:
                inner[f], ex[f], why[f] = closes[f], False, LATE_SAME_BAR
        common = dict(common, fill_bar=tuple(fill_bar), past_close=tuple(past),
                      session_close=tuple(sess))
    return FillPlan(inner=tuple(inner), executable=tuple(ex),
                    reasons=tuple(why), **common)


def executable_returns(series: Sequence, positions: Mapping[int, float],
                       plan: FillPlan, cost: float,
                       warmup: int) -> List[Tuple[str, float]]:
    """Per-bar net log return of ONE instrument under a plan, dated by the
    market bar — the reference `single_returns` is pinned against."""
    closes = [c for _, c in series]
    out = []
    for i in range(warmup, len(series)):
        hp2 = 1.0 if positions.get(i - 2, 0) else 0.0
        hp1 = 1.0 if positions.get(i - 1, 0) else 0.0
        r = earned(hp2, hp1, plan.inner[i], closes[i - 1], closes[i]) if i >= 1 else 0.0
        if hp1 != hp2:
            r -= cost / 2
        out.append((series[i][0], r))
    return out


def measured_latency_s(record: Optional[Mapping], venue: str
                       ) -> Tuple[Optional[float], str]:
    """The delay the judge may add for `venue`, from
    `adaptive_apex/runtime/execution_delay.py`'s report: the larger of the
    ENTRY and EXIT legs' 95% upper bounds on the p90 bar-close-to-fill delay,
    and only when BOTH legs carry a bound. Anything less is no measurement:
    (None, the reason). The bound is the conservative reading (the ratified
    FAST claim gates on the same statistic)."""
    if not isinstance(record, Mapping):
        return None, "no execution-delay record"
    summ = record.get("summaries") or {}
    ups = []
    for leg in ("ENTRY", "EXIT"):
        s = summ.get(f"{venue}/{leg}")
        up = s.get("p90_upper_s") if isinstance(s, Mapping) else None
        if up is None:
            state = (record.get("horizon_rule") or {}).get(venue, {})
            return None, (f"{NO_LATENCY}: {venue} {leg} unbounded "
                          f"({(state.get('legs') or {}).get(leg, 'no summary')}"
                          f", record as of {record.get('as_of', '?')})")
        ups.append(float(up))
    return max(ups), (f"95% upper bound on the p90 bar-close-to-fill delay, "
                      f"max of ENTRY and EXIT, {venue}, record as of "
                      f"{record.get('as_of', '?')}")


#: Which venue's delay a continuous suffix reads (`execution_delay` venues).
LATENCY_VENUE = {".CC": "kraken", ".FOREX": "ibkr"}


# -- the declared delay bound (CL-517 question (b), R-CL517-2) -----------------

@dataclass(frozen=True)
class DelayBound:
    seconds: float
    dated: str
    basis: str


#: R-CL517-2 (ledger addendum 1057, Hussain "yes" to option 1): where the
#: venue's delay is unmeasured, a SUB-DAY decision may be priced at its close
#: plus this bound, never smaller than the live loop's own poll interval.
#: R1, per venue:
#:   * the poll interval is MEASURED: the tester cycle that runs the live path
#:     (`scripts/t2_live_run.py`) ran 24 times a day on each of 2026-10-24 to
#:     2026-11-02 (`data/tester/loop_progress.jsonl`), 3,600 s, its daemon
#:     argument (`scripts/daemon_manager.py`, tester, --interval-seconds 3600);
#:   * kraken's accept-to-fill is MEASURED at 0.0 s venue-side by the two
#:     Kraken probes (addendum 1057's reading);
#:   * ibkr's is CHOSEN A PRIORI at 60 s: no IBKR probe has filled; a market
#:     order on a liquid IBKR FX pair or US name fills in seconds, and one
#:     minute is the coarsest bar any fill here is priced from.
#: Consequence, measured and recorded (research/R-CL517-intraday-horizon.md):
#: a bound of an hour is longer than a 15m or a 1h bar, so no finer bar lies
#: inside the next bar ~~and those decisions fall back to the next close
#: (NO_FINE) by the ruling's own clause~~ (struck 2026-11-06: R-CL521-2, addendum
#: 1064, prices them at the first close of the same series at or after the
#: bound; `plan_fills`); on 4h and 8h bars it prices.
DELAY_BOUNDS = {
    "ibkr": DelayBound(3660.0, "2026-11-03",
                       "the live loop's measured poll interval 3,600 s plus an "
                       "a-priori 60 s IBKR accept-to-fill (no IBKR probe has "
                       "filled)"),
    "kraken": DelayBound(3600.0, "2026-11-03",
                         "the live loop's measured poll interval 3,600 s plus "
                         "the Kraken probes' measured 0.0 s accept-to-fill"),
}
#: The ONE declared word (R-CL517-2 (v)): "bound" prices a sub-day decision at
#: the bound where the delay is unmeasured; "next_close" reverts every such
#: decision to the next-close fallback, named NO_LATENCY as before.
DELAY_BOUND_POLICY = "bound"
DELAY_BOUND_POLICIES = ("bound", "next_close")


#: F153 / CL-629 (R-CL629-1 (iii), R-CL521-1 (v)): once the live bar loop has
#: decided enough times on a venue's OWN bars for a bound
#: (`bar_scheduler.scheduler_bound`: the 95% upper bound on the p90 of its
#: measured close-to-decision delay plus accept-to-fill), that DERIVED bound
#: replaces the declared one for the venue; until then the declared bound
#: stands, and an unmeasured part is never read as zero. "declared" reverts.
DERIVED_BOUND_POLICY = "derived"
DERIVED_BOUND_POLICIES = ("derived", "declared")


def derived_latency_s(venue: str, root=None) -> Tuple[Optional[float], str]:
    """The live bar loop's derived bound for `venue`, or (None, why)."""
    if DERIVED_BOUND_POLICY not in DERIVED_BOUND_POLICIES:
        raise FillConventionUndefined(f"DERIVED_BOUND_POLICY {DERIVED_BOUND_POLICY!r}")
    if DERIVED_BOUND_POLICY == "declared":
        return None, "DERIVED_BOUND_POLICY declared: the derived bound is reverted"
    from adaptive_apex.runtime.bar_scheduler import scheduler_bound
    b = scheduler_bound(venue, root)
    return b.seconds, (f"DERIVED BOUND (R-CL629-1 (iii)): {b.basis}" if b.seconds is not None
                       else b.basis)


def declared_latency_s(venue: str, interval: str) -> Tuple[Optional[float], str]:
    """The bound for a SUB-DAY decision on `venue`, or (None, why): the bound
    DERIVED from the live bar loop's own decisions where one exists
    (`derived_latency_s`), else the declared one."""
    if interval == "1d":
        return None, "a daily decision: the bound is for sub-day decisions only"
    if DELAY_BOUND_POLICY not in DELAY_BOUND_POLICIES:
        raise FillConventionUndefined(f"DELAY_BOUND_POLICY {DELAY_BOUND_POLICY!r}")
    if DELAY_BOUND_POLICY == "next_close":
        return None, "DELAY_BOUND_POLICY next_close: the bound is reverted"
    d, dwhy = derived_latency_s(venue)
    if d is not None:
        return d, dwhy
    b = DELAY_BOUNDS.get(venue)
    if b is None:
        return None, f"no declared delay bound for venue {venue!r}"
    return b.seconds, (f"A PRIORI BOUND (R-CL517-2, dated {b.dated}): "
                       f"{b.seconds:.0f} s for {venue}, {b.basis}; derived: {dwhy}")


def decision_delay_s(symbol: str, interval: str, delay_record: Optional[Mapping]
                     ) -> Tuple[Optional[float], str, bool]:
    """The delay a SUB-DAY decision on `symbol` is charged, and its basis:
    the venue's MEASURED delay (`measured_latency_s`), else the declared
    bound (`declared_latency_s`, R-CL517-2) — the two owners the creation
    judge reads, in the judge's order (`scripts/loop_background.py`
    `_judge_fill_plan`). (seconds or None, basis, bounded).

    F16 / CL-523 (2026-11-04): the paper twin's sub-day fill reads this, so
    the twin and the judge charge one delay from one owner. A daily decision
    reads (None, why): the twin's daily fill is the next close, unchanged."""
    if interval == "1d":
        return None, "a daily decision: the twin fills it at the next close", False
    venue = venue_of_symbol(symbol)
    lat, basis = measured_latency_s(delay_record, venue or "?")
    if lat is not None:
        return lat, basis, False
    b, bb = declared_latency_s(venue or "?", interval)
    if b is None:
        return None, f"{bb} (measured: {basis})", False
    return b, f"{bb} (measured: {basis})", True


def _plan_of(row: Mapping) -> Mapping:
    block = row.get("fill_convention") if isinstance(row, Mapping) else None
    if not isinstance(block, Mapping):
        return {}
    return block.get("plan") or {}


def priced_under_bound(row: Mapping) -> bool:
    """Did any bar of this judged row's verdict stand on the declared bound?"""
    plan = _plan_of(row)
    return (plan.get("target") == CLOSE_PLUS_BOUND
            and int(plan.get("bars_executable") or 0) > 0)


def venue_of_symbol(symbol: str) -> Optional[str]:
    """The `execution_delay` venue a symbol's orders go to."""
    for suf, v in LATENCY_VENUE.items():
        if symbol.endswith(suf):
            return v
    return "ibkr" if venue_class_for(symbol) == SESSION else None


def delay_wait_reason(row: Mapping, delay_record: Optional[Mapping]) -> Optional[str]:
    """R-CL517-2 (iii): a strategy judged under the bound may not be promoted
    toward T2 or live while its venue's delay is unmeasured. The reason, or
    None (not priced under the bound, or its venue now measured)."""
    if not priced_under_bound(row):
        return None
    venue = venue_of_symbol(str(row.get("instrument") or ""))
    lat, why = measured_latency_s(delay_record, venue or "?")
    if lat is not None:
        return None
    return (f"WAITS ON A MEASURED DELAY: judged under the declared bound "
            f"({str(_plan_of(row).get('latency_basis', ''))[:120]}); {why}")


#: CL-815 (F131): the ratified declared-horizon rule, ledger addendum 665
#: (2026-10-09, Hussain, "okay the proposal is ratified"): *"keep 60 minutes
#: provisionally, applied only at bar sizes of an hour or less and only once the
#: measured bar-close-to-fill delay is under about 5 minutes; at 15 minutes or
#: more such a cell waits on faster execution"*. Both numbers are the ruling's
#: own; the 5- and 15-minute lines live in `runtime/execution_delay.py`.
DECLARED_HORIZON_S = 3600.0
HORIZON_RULE_MAX_BAR_S = 3600.0
_INTERVAL_UNIT_S = {"m": 60.0, "h": 3600.0, "d": 86400.0}


def interval_seconds(interval: str) -> Optional[float]:
    """'15m' -> 900.0, '1h' -> 3600.0, '1d' -> 86400.0; None if unreadable."""
    s = str(interval or "").strip().lower()
    if len(s) < 2 or s[-1] not in _INTERVAL_UNIT_S or not s[:-1].isdigit():
        return None
    return int(s[:-1]) * _INTERVAL_UNIT_S[s[-1]]


def horizon_wait_reason(row: Mapping, delay_record: Optional[Mapping]) -> Optional[str]:
    """CL-815: the declared-horizon rule (addendum 665) for one judged row, read
    from the verdict `runtime/execution_delay.horizon_rule_state` already writes
    into the delay record. The reason a sub-hour cell may not go toward T2, or
    None.

    * A bar over an hour: the rule does not apply (None). A row with no
      interval is daily, the estate's reading (`get("interval") or "1d"`).
    * WAITS_ON_EXECUTION (a leg measured SLOW, or UNMEASURED): the cell WAITS
      ON FASTER EXECUTION. Unlike R-CL517-2's wait (`delay_wait_reason`), this
      one does NOT lift when the delay is measured; it lifts when it is FAST
      or between the lines.
    * HORIZON_RULE_APPLIES (both legs FAST): the 60-minute line applies. Self-
      resolved, PROVISIONAL (R-CL815-1): a cell's declared horizon is its BAR,
      the only horizon a judged row declares; a bar under 60 minutes is a sub-
      hour horizon, which addendum 665 rules WAITING ON FINER DATA.
    * JUDGED_AT_MEASURED_DELAY (R-F63-2, ratified addendum 683): None.
    * No record, no state for the venue, or a verdict word this reader does not
      know: it waits. An unread state is not a fast one (R-F63-3's own rule)."""
    interval = str(row.get("interval") or "1d")
    bar_s = interval_seconds(interval)
    if bar_s is None:
        return (f"WAITS ON FASTER EXECUTION (addendum 665): interval {interval!r} is "
                f"unreadable, so the declared-horizon rule cannot be ruled out")
    if bar_s > HORIZON_RULE_MAX_BAR_S:
        return None
    from adaptive_apex.runtime import execution_delay as _ed
    venue = venue_of_symbol(str(row.get("instrument") or ""))
    state = ((delay_record or {}).get("horizon_rule") or {}).get(venue or "?") \
        if isinstance(delay_record, Mapping) else None
    verdict = state.get("verdict") if isinstance(state, Mapping) else None
    as_of = (delay_record or {}).get("as_of", "?") if isinstance(delay_record, Mapping) else "?"
    if verdict == _ed.JUDGED_AT_MEASURED_DELAY:
        return None
    if verdict == _ed.HORIZON_RULE_APPLIES:
        if bar_s < DECLARED_HORIZON_S:
            return (f"WAITING ON FINER DATA (addendum 665): {venue} executes FAST, and a "
                    f"{interval} cell's horizon is its bar, under the provisional "
                    f"{DECLARED_HORIZON_S / 60:.0f}-minute line (R-CL815-1); record as of {as_of}")
        return None
    legs = (state or {}).get("legs") if isinstance(state, Mapping) else None
    return (f"WAITS ON FASTER EXECUTION (addendum 665): a {interval} cell on {venue}, "
            f"whose declared-horizon verdict reads {verdict or 'NO RECORD'}"
            f"{f' (legs {dict(legs)})' if isinstance(legs, Mapping) else ''}; record as of {as_of}")


def bound_rejudges_due(rows: Sequence[Mapping], delay_record: Optional[Mapping]
                       ) -> List[dict]:
    """R-CL517-2 (iv): the judged rows priced under the bound whose venue now
    has a MEASURED delay; each owes a re-run under it."""
    due = []
    for r in rows:
        if not priced_under_bound(r):
            continue
        venue = venue_of_symbol(str(r.get("instrument") or ""))
        lat, why = measured_latency_s(delay_record, venue or "?")
        if lat is None:
            # F153 / CL-520 (R-CL520-1, provisional): a bound DERIVED from the
            # live bar loop's own decisions supersedes the a-priori one a row
            # was priced on, so that row owes its re-run too. Retire-only.
            stood = str(_plan_of(r).get("latency_basis") or "")
            d, dwhy = derived_latency_s(venue or "?")
            if d is not None and not stood.startswith("DERIVED BOUND"):
                lat, why = d, dwhy
        if lat is not None:
            due.append({"strategy_id": r.get("strategy_id"),
                        "instrument": r.get("instrument"),
                        "interval": r.get("interval"), "venue": venue,
                        "measured_latency_s": lat, "basis": why})
    return due


# ── the open column's clock ────────────────────────────────────────────────

@dataclass(frozen=True)
class OpenClockYear:
    year: str
    bars: int
    ratio: Optional[float]
    verdict: str


def open_clock(rows: Sequence[Tuple[str, float, float]], *,
               continuous: bool) -> Dict[str, OpenClockYear]:
    """Per calendar year, whether `open[i+1]` can stand for the next
    executable price after `close[i]`. ``rows`` are (date, open, close).

    A CONTINUOUS venue never closes, so the next bar opens where the last one
    closed: the ratio sd(log open[i+1]/close[i]) / sd(log close[i+1]/close[i])
    must be below `OPEN_ALIGNED_MAX`, else the year is MISALIGNED and a
    next-open fill there is refused. A SESSION venue's overnight gap is real
    price movement and the ratio cannot test it: its years read SESSION_OPEN
    (accepted as the recorded session open, NOT verified against a quote).
    """
    by: Dict[str, Tuple[List[float], List[float]]] = {}
    for k in range(1, len(rows)):
        _, _, c0 = rows[k - 1]
        d, o1, c1 = rows[k]
        if c0 <= 0 or o1 <= 0 or c1 <= 0:
            continue
        g, cc = by.setdefault(d[:4], ([], []))
        g.append(math.log(o1 / c0))
        cc.append(math.log(c1 / c0))
    out: Dict[str, OpenClockYear] = {}
    for y, (g, cc) in sorted(by.items()):
        if len(g) < OPEN_CLOCK_MIN_BARS:
            out[y] = OpenClockYear(y, len(g), None, UNREAD)
            continue
        if not continuous:
            out[y] = OpenClockYear(y, len(g), None, SESSION_OPEN)
            continue
        sc = _pstdev(cc)
        ratio = (_pstdev(g) / sc) if sc > 0 else None
        verdict = (UNREAD if ratio is None else
                   ALIGNED if ratio < OPEN_ALIGNED_MAX else MISALIGNED)
        out[y] = OpenClockYear(y, len(g), ratio, verdict)
    return out


def usable_opens(rows: Sequence[Tuple[str, float, float]], *,
                 continuous: bool) -> List[Optional[float]]:
    """The open column with every bar in a refused year set to None, so a
    next-open fill is priced only where the clock was read and accepted."""
    clock = open_clock(rows, continuous=continuous)
    ok = {y for y, v in clock.items() if v.verdict in (ALIGNED, SESSION_OPEN)}
    return [o if d[:4] in ok else None for d, o, _ in rows]


# ── the sensitivity record ─────────────────────────────────────────────────

def _pstdev(xs: Sequence[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / n)


def bar_sharpe(xs: Sequence[float]) -> float:
    """Per-bar Sharpe, the judge's own arithmetic (`loop_background.sharpe`:
    sample variance, zero where the variance is zero)."""
    n = len(xs)
    if n < 2:
        return 0.0
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / (n - 1)
    return m / math.sqrt(v) if v > 0 else 0.0


def sharpe_se(sr: float, n: int) -> float:
    """Lo (2002)'s iid standard error of a per-bar Sharpe:
    sqrt((1 + sr^2 / 2) / n). Serial dependence is NOT corrected here; the
    record says so (`se_basis`)."""
    return math.sqrt((1.0 + sr * sr / 2.0) / n) if n > 0 else float("nan")


@dataclass
class ConventionReading:
    convention: str
    bars: int
    sharpe_bar: Optional[float]
    se_bar: Optional[float]
    shift_se: Optional[float]
    reason: str = ""

    def as_record(self) -> dict:
        return {"convention": self.convention, "bars": self.bars,
                "sharpe_bar": self.sharpe_bar, "se_bar": self.se_bar,
                "shift_se": self.shift_se, "reason": self.reason}


@dataclass
class Sensitivity:
    judged_under: str
    readings: List[ConventionReading]
    word: str
    note: str
    gates: bool = field(default=False)

    def as_record(self) -> dict:
        return {
            "version": VERSION,
            "judged_under": self.judged_under,
            "judged_under_means": MEANING[self.judged_under],
            "readings": [r.as_record() for r in self.readings],
            "word": self.word,
            "note": self.note,
            "material_se": MATERIAL_SE,
            "se_basis": ("Lo (2002) iid standard error of the judge's "
                         "per-bar Sharpe; serial dependence uncorrected"),
            "gates": False,
        }


def sensitivity(dated: Mapping[str, Sequence[Tuple[str, Optional[float]]]],
                holdout_from: str, *, judged_under: str = SAME_CLOSE,
                executable: Sequence[str] = (NEXT_OPEN, CLOSE_PLUS_LATENCY,
                                             NEXT_CLOSE),
                why_absent: Optional[Mapping[str, str]] = None,
                context: Sequence[str] = ()) -> Sensitivity:
    """Holdout Sharpe under each convention, on the SAME dates.

    ``dated`` maps a convention to its `convention_returns` output. The
    holdout is every date on or after ``holdout_from``, intersected across
    the conventions present so that no convention is scored on a bar another
    one dropped. SENSITIVE when any EXECUTABLE convention reads the Sharpe
    lower by `MATERIAL_SE` standard errors or more; ROBUST when every one
    present reads within it; UNMEASURED when the judged convention or every
    executable one is absent. A convention named in ``why_absent`` is listed
    with its reason, never silently. A convention in ``context`` is read on
    the same dates and listed, and never moves the word (since R-CL476-1 the
    judge's old same-close fill is context: it is the optimistic one).
    """
    why_absent = dict(why_absent or {})
    present = {c: {d: r for d, r in rows if r is not None and d >= holdout_from}
               for c, rows in dated.items()}
    if judged_under not in present or not present[judged_under]:
        return Sensitivity(judged_under, [], UNMEASURED,
                           "the judged convention has no holdout returns")
    # A convention is scored only if it prices EVERY holdout bar the judged
    # convention prices, bar the final one (a delayed fill has no price for
    # it yet). A convention unpriced on any other bar is ABSENT, named with
    # the count: its gaps fall where a position is HELD (a refused open-clock
    # year voids exactly the held bars), so intersecting the dates with it
    # would score every convention on the flat bars only — the defect the
    # gate's live leg found on its first run (all three read -2.91 on the
    # FX crosses), never a smaller window.
    judged_days = sorted(present[judged_under])
    must = set(judged_days[:-1])
    for c in list(present):
        if c == judged_under:
            continue
        unpriced = must - set(present[c])
        if unpriced:
            why_absent.setdefault(c, (
                f"unpriced on {len(unpriced)} of {len(must)} holdout bars the "
                "judged convention prices (a refused open clock, a gap in the "
                "finer bars, or no column)"))
            del present[c]
    common = set(present[judged_under])
    for c, m in present.items():
        common &= set(m)
    days = sorted(common)
    if len(days) < 2:
        return Sensitivity(judged_under, [], UNMEASURED,
                           "fewer than two holdout bars common to every "
                           "convention present")
    base = bar_sharpe([present[judged_under][d] for d in days])
    se = sharpe_se(base, len(days))
    readings = [ConventionReading(judged_under, len(days), base, se, 0.0,
                                  "the convention the verdict stands on")]
    worst = None
    for c in executable:
        if c == judged_under:
            continue
        if c not in present:
            readings.append(ConventionReading(
                c, 0, None, None, None,
                why_absent.get(c, "not computed for this series")))
            continue
        sr = bar_sharpe([present[c][d] for d in days])
        shift = (sr - base) / se if se > 0 else None
        readings.append(ConventionReading(c, len(days), sr, se, shift))
        if shift is not None:
            worst = shift if worst is None else min(worst, shift)
    for c in context:
        if c == judged_under or c in executable:
            continue
        if c not in present:
            readings.append(ConventionReading(
                c, 0, None, None, None,
                why_absent.get(c, "not computed for this series")))
            continue
        sr = bar_sharpe([present[c][d] for d in days])
        readings.append(ConventionReading(
            c, len(days), sr, se, (sr - base) / se if se > 0 else None,
            "context: never moves the word"))
    if worst is None:
        return Sensitivity(judged_under, readings, UNMEASURED,
                           "no executable convention could be priced on "
                           "this series")
    word = SENSITIVE if worst <= -MATERIAL_SE else ROBUST
    note = (f"the worst executable convention moves the holdout Sharpe "
            f"{worst:+.2f} standard errors (line {-MATERIAL_SE:+.1f})")
    return Sensitivity(judged_under, readings, word, note)


def judged_record(series: Sequence, rule: Callable, params: Mapping,
                  cost: float, warmup: int, holdout_from: str,
                  plan: Optional[FillPlan] = None) -> dict:
    """The block a judged row carries: the convention its verdict stands on,
    the plan that priced it, every engine's convention, and the verdict's
    sensitivity to the paper twin's fill. RECORDED; `gates` is False, and
    nothing that forms the verdict reads it.

    With a ``plan`` (the loop's judge since R-CL476-1) the verdict stands on
    the plan's fills; the twin's next close is the one convention the word
    reads, and the pre-ruling same close is listed as context. Without one
    (a direct caller, a test) the verdict stands on the same close, as before
    the ruling, and the block says so: next open and latency are then named
    absent with their reasons, never priced from a proxy.
    """
    closes = [c for _, c in series]
    pos = positions_for(rule, series, params, warmup)
    same = convention_returns(series, pos, closes, cost, warmup)
    held = plan.retimed(pos) if plan is not None else None
    twin = executable_returns(
        series, pos, next_close_plan(closes, venue_class=SESSION,
                                     target=NEXT_CLOSE, reason="the twin"),
        cost, warmup)
    if plan is None:
        dated = {SAME_CLOSE: same, NEXT_CLOSE: twin}
        why = {NEXT_OPEN: "no fill plan: the judge read closes only",
               CLOSE_PLUS_LATENCY: "no fill plan: the judge read no finer bars"}
        rec = sensitivity(dated, holdout_from, why_absent=why).as_record()
        rec["plan"] = {"convention": SAME_CLOSE, "reason": NOT_PLANNED}
    else:
        judged = plan.convention()
        dated = {judged: executable_returns(series, held.positions, plan, cost,
                                            warmup),
                 SAME_CLOSE: same}
        if judged != NEXT_CLOSE:
            dated[NEXT_CLOSE] = twin
        rec = sensitivity(dated, holdout_from, judged_under=judged,
                          executable=(NEXT_CLOSE,),
                          context=(SAME_CLOSE,)).as_record()
        if judged == NEXT_CLOSE and rec["readings"]:
            # every bar fell back: the judge and the twin priced the same
            # fill, so there is no twin gap to measure — never UNMEASURED
            rec["word"] = ROBUST
            rec["note"] = ("every bar fell back to the next close, the paper "
                           "twin's own fill: judge and twin read the same "
                           "returns")
        rec["plan"] = plan.as_record([d for d, _ in series], holdout_from)
        if plan.fill_bar:
            # R-CL521-3 (ii) and (iii): the count over the whole series and,
            # for the verdict's own window, each entry with its three instants
            rec["plan"]["unfillable_entries"] = len(held.refused)
            rec["plan"]["carried_exits"] = len(held.carried)
            rec["plan"]["fills_moved_one_close"] = held.moved
            rec["plan"]["unfillable_in_holdout"] = [
                {"decision_bar": series[k][0], "delay_s": plan.latency_s,
                 "session_close_utc": plan.session_close[k]}
                for k in held.refused if series[k][0] >= holdout_from]
    rec["engines"] = {e.name: {"convention": e.convention, "source": e.source}
                      for e in ENGINES.values()}
    rec["live_by_venue_class"] = dict(LIVE_BY_VENUE_CLASS)
    rec["ruling"] = (f"{RULING} (ledger addendum 1019): the judge prices at "
                     "the venue-executable fill, the next close where the "
                     "series cannot; the twin stays at T-R1; new judgements "
                     "only. This block records and gates nothing")
    return rec


def judged_convention_of(row: Mapping) -> dict:
    """The convention a judged row's verdict stands on — read from the row's
    own block where it carries one, else attributed from the code-history
    fact `JUDGE_FILL_SINCE` (every creation judgement since the judge's fill
    was written ran it), never guessed beyond that."""
    block = row.get("fill_convention") if isinstance(row, Mapping) else None
    if isinstance(block, Mapping) and block.get("judged_under"):
        return {"convention": block["judged_under"], "basis": "recorded",
                "word": block.get("word")}
    run_on = (row or {}).get("run_on") or ""
    if run_on and run_on >= JUDGE_FILL_SINCE["date"]:
        return {"convention": SAME_CLOSE, "basis": (
            "attributed from code history: single_returns' fill lines are "
            f"unchanged since {JUDGE_FILL_SINCE['commit']} "
            f"({JUDGE_FILL_SINCE['date']})"), "word": None}
    return {"convention": None, "basis": "UNRECORDED", "word": None}
