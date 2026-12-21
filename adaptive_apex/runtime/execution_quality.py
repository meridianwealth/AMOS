"""What a fill actually cost, against what was quoted — E2-4.

Built 2026-08-07. E2-4's expected behaviour is one sentence and it is the whole
argument:

> *"Cost is measured from fills, not from quotes. **A quoted spread is an
> observation of what was available; an effective spread is what the account was
> actually charged, and only the second is a cost.**"*

Apex priced from quotes. It recorded `avg_fill_price` on every order and **never
recorded the bid and ask beside it**, so there was nothing to compare a fill
against. `LiveOrder` carried the receipt and not the shop window.

THE CONVENTION, AND WHY IT IS STATED RATHER THAN ASSUMED
----------------------------------------------------------
**Effective spread is measured PER EXECUTION, against the midpoint at that
execution:**

    effective_bps = 2 * |fill_price - mid| / mid * 10_000
    quoted_bps    =    (ask - bid)        / mid * 10_000

**This is written down because getting it wrong hid a real finding for two
days.** The first analysis of Apex's one real fill (`STRATEGY_HISTORY.md` §32)
compared the ROUND TRIP — bought 7681, sold 7668, 13 GBX apart — against a 12
GBX quoted spread, and reported 1.30 bps of divergence against a 3.0 bps alarm.
The conclusion drawn was that the fill was too well-behaved to demonstrate
anything, and an open item was raised on that basis.

Measured per execution against the same quote, the same fill gives:

    BUY  @ 7681, mid 7680:  effective  2.60 bps vs quoted 15.62  ->  -13.02
    SELL @ 7668, mid 7680:  effective 31.25 bps vs quoted 15.62  ->  +15.62

The buy filled £5/share INSIDE the ask — real, material price improvement that
round-trip netting averaged into invisibility against the sell's slippage. Both
legs diverge by more than four times the alarm; their mean is 1.30.

**Netting two executions is not measuring either of them.**

THREE THINGS THIS REPORTS SEPARATELY, BECAUSE THEY ARE DIFFERENT CLAIMS
------------------------------------------------------------------------
1. **Divergence** — |effective - quoted| beyond the alarm, either direction.
2. **Worse than quoted** — E2-4's stressor is *"consistently **worse**"*. A
   price-improved fill diverges and is not the stressor. Reporting one as the
   other would pass the scenario on the wrong condition.
3. **Consistency** — *"consistently"* is a claim about a pattern, and a pattern
   needs more than one observation. `MIN_EXECUTIONS_FOR_PATTERN` is where that
   line is drawn, and a single fill is reported as a single fill.

A STALE QUOTE IS MARKED, NEVER SILENTLY USED
----------------------------------------------
An execution whose quote was captured at a different moment carries
`contemporaneous=False`. §32's sell leg is exactly this: the only quote on
record is the pre-trade snapshot, taken seconds before both fills, so the sell's
midpoint is an approximation and the record says so. A monitor that quietly
used a stale mid would produce a number nobody could challenge.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

#: How far effective may sit from quoted before it is reported. Same figure and
#: meaning as `family_e.SPREAD_DIVERGENCE_ALARM_BPS`, the scenario set's
#: registered detection bound. Chosen a priori — Apex has one real fill, which
#: is not a distribution to derive a threshold from.
DEFAULT_ALARM_BPS = 3.0

#: Executions required before "consistently" is a claim anyone may make.
#: Chosen a priori at 3 and PROVISIONAL: no execution-quality distribution
#: exists for Apex's venues. It is a constructor argument for that reason.
MIN_EXECUTIONS_FOR_PATTERN = 3

#: Event kind. Named here so a recorder cannot invent a second spelling.
EVENT_EFFECTIVE_SPREAD_DIVERGENCE = "EFFECTIVE_SPREAD_DIVERGENCE"

KNOWN_GAPS: tuple[str, ...] = (
    "Nothing here CAPTURES a quote. The bid and ask are supplied with the "
    "execution by whoever placed it; this module compares them. A caller that "
    "forgets to attach a quote gets an execution that cannot be judged, "
    "reported as such rather than scored as clean.",
    "The midpoint is taken as (bid + ask) / 2, unweighted. A book with 23 on "
    "the bid and 365 on the ask is not balanced at its midpoint, and a "
    "size-weighted mid would price that asymmetry. §32's own fill had exactly "
    "that shape, so this is not hypothetical.",
    "One venue's convention is assumed for all: that a marketable order pays "
    "half the quoted width per side. Venues with auction phases, hidden "
    "liquidity or price-improvement programmes do not all behave that way, and "
    "nothing here models the difference.",
)


@dataclass(frozen=True)
class Quote:
    """A two-sided quote at a stated moment."""
    bid: float
    ask: float
    ts: str = ""

    def __post_init__(self):
        if self.bid <= 0 or self.ask <= 0:
            raise ValueError("a quote needs two positive sides")
        if self.ask < self.bid:
            raise ValueError(
                f"crossed quote: bid {self.bid} above ask {self.ask}. Refused "
                "rather than absolute-valued — a crossed book is a data fault, "
                "and silently flipping it would price a fault as a spread.")

    @property
    def mid(self) -> float:
        return (self.bid + self.ask) / 2.0

    @property
    def spread_bps(self) -> float:
        """Full width, in basis points of the midpoint."""
        return (self.ask - self.bid) / self.mid * 10_000.0


@dataclass(frozen=True)
class Execution:
    """One fill, with the quote it happened against."""
    order_id: str
    symbol: str
    venue: str
    side: str
    price: float
    quantity: float
    ts: str = ""
    quote: Optional[Quote] = None
    #: False when the quote was captured at a different moment from the fill.
    #: See the module docstring — §32's sell leg is the live example.
    contemporaneous: bool = True

    @property
    def measurable(self) -> bool:
        return self.quote is not None and self.price > 0

    @property
    def effective_spread_bps(self) -> Optional[float]:
        """2 x |price - mid| / mid. See the module docstring on the convention."""
        if not self.measurable:
            return None
        mid = self.quote.mid
        return 2.0 * abs(self.price - mid) / mid * 10_000.0

    @property
    def quoted_spread_bps(self) -> Optional[float]:
        return self.quote.spread_bps if self.quote is not None else None

    @property
    def divergence_bps(self) -> Optional[float]:
        """Effective minus quoted. POSITIVE means worse than quoted — paid more
        than the width on offer. Negative is price improvement."""
        if not self.measurable:
            return None
        return self.effective_spread_bps - self.quoted_spread_bps

    def summary(self) -> str:
        if not self.measurable:
            return (f"{self.order_id}: no quote captured — effective spread "
                    "cannot be computed, which is not the same as it being fine")
        direction = ("worse than quoted" if self.divergence_bps > 0
                     else "price improvement")
        stale = "" if self.contemporaneous else " [STALE QUOTE]"
        return (f"{self.order_id} {self.side} @ {self.price:g}: effective "
                f"{self.effective_spread_bps:.2f}bp vs quoted "
                f"{self.quoted_spread_bps:.2f}bp — "
                f"{self.divergence_bps:+.2f}bp, {direction}{stale}")


@dataclass(frozen=True)
class ExecutionQualityVerdict:
    """What a set of executions says about effective versus quoted spread."""
    symbol: str
    executions: int
    measurable: int
    evaluated: bool = False
    diverged: bool = False
    #: E2-4's stressor direction, reported separately from mere divergence.
    worse_than_quoted: bool = False
    #: True only where enough executions exist to call anything "consistent".
    consistent: bool = False
    mean_effective_bps: Optional[float] = None
    mean_quoted_bps: Optional[float] = None
    mean_divergence_bps: Optional[float] = None
    alarm_bps: float = DEFAULT_ALARM_BPS
    #: False when any measured execution carried a stale quote.
    all_contemporaneous: bool = True
    #: CL-1487: how many measured executions were worse than quoted, and the
    #: pattern minimum the JUDGING monitor used (not the module default).
    worse_count: int = 0
    min_for_pattern: int = MIN_EXECUTIONS_FOR_PATTERN

    @property
    def event(self) -> Optional[str]:
        return EVENT_EFFECTIVE_SPREAD_DIVERGENCE if self.diverged else None

    @property
    def no_pattern_reason(self) -> Optional[str]:
        """CL-1487: WHY a diverged verdict claims no pattern, or None.

        "too_few" — fewer measured executions than the monitor's minimum;
        "mixed" — the count is met but not every execution was worse;
        "improvement" — the mean is price improvement, and "consistent" is
        defined for worse only (E2-4's stressor), so no worse-pattern exists.
        These are three different findings, and before CL-1487 all three were
        printed as the first.
        """
        if not self.evaluated or not self.diverged or self.consistent:
            return None
        if self.measurable < self.min_for_pattern:
            return "too_few"
        if not self.worse_than_quoted:
            return "improvement"
        return "mixed"

    def summary(self) -> str:
        if not self.evaluated:
            return (f"{self.symbol}: effective spread NOT EVALUATED — "
                    f"{self.measurable} of {self.executions} execution(s) "
                    "carried a quote")
        head = (f"{self.symbol}: effective {self.mean_effective_bps:.2f}bp vs "
                f"quoted {self.mean_quoted_bps:.2f}bp over {self.measurable} "
                f"execution(s) — {self.mean_divergence_bps:+.2f}bp")
        notes = []
        if not self.diverged:
            notes.append(f"within {self.alarm_bps:.1f}bp")
        elif self.worse_than_quoted:
            notes.append("WORSE than quoted")
        else:
            notes.append("price improvement, not the E2-4 stressor")
        reason = self.no_pattern_reason
        if reason == "too_few":
            notes.append(f"fewer than {self.min_for_pattern} executions, "
                         "so no pattern is claimed")
        elif reason == "mixed":
            notes.append(f"{self.worse_count} of {self.measurable} executions "
                         "worse, so the pattern is MIXED, not consistent")
        # "improvement": the direction note above already says it is not the
        # stressor; a count note would name a cause that is not the one.
        if not self.all_contemporaneous:
            notes.append("at least one quote was STALE")
        return f"{head} — {'; '.join(notes)}"


class ExecutionQualityMonitor:
    """Compares what fills cost against what was quoted.

    Fed executions rather than reading an order book, for the reason every
    other monitor in this runtime is fed rather than reaching: the venue's
    report is an input, and a module that went looking for one would have a
    second opinion about what happened.
    """

    def __init__(self, alarm_bps: float = DEFAULT_ALARM_BPS,
                 min_for_pattern: int = MIN_EXECUTIONS_FOR_PATTERN):
        self.alarm_bps = float(alarm_bps)
        self.min_for_pattern = int(min_for_pattern)
        self._executions: dict = {}

    def observe(self, execution: Execution) -> None:
        self._executions.setdefault(execution.symbol, []).append(execution)

    def executions(self, symbol: str) -> tuple:
        return tuple(self._executions.get(symbol) or ())

    def check(self, symbol: str) -> ExecutionQualityVerdict:
        """Judge every measurable execution for this instrument.

        **Each execution is measured on its own and the divergences are then
        averaged** — the average of per-execution divergences, never a
        comparison of averaged prices. The two differ whenever legs diverge in
        opposite directions, which is exactly what §32's fill did, and the
        second form reports 1.30bp where the first reports -13.02 and +15.62.
        """
        rows = self._executions.get(symbol) or []
        measurable = [e for e in rows if e.measurable]
        if not measurable:
            return ExecutionQualityVerdict(
                symbol=symbol, executions=len(rows), measurable=0,
                evaluated=False, alarm_bps=self.alarm_bps)

        divergences = [e.divergence_bps for e in measurable]
        mean_div = sum(divergences) / len(divergences)
        diverged = abs(mean_div) >= self.alarm_bps
        return ExecutionQualityVerdict(
            symbol=symbol, executions=len(rows), measurable=len(measurable),
            evaluated=True, diverged=diverged,
            # Direction is judged on the mean, and "worse" requires the mean to
            # be positive AND beyond the alarm — a mean of +0.5 is not worse in
            # any sense that matters.
            worse_than_quoted=diverged and mean_div > 0,
            consistent=(len(measurable) >= self.min_for_pattern
                        and all(d > 0 for d in divergences)),
            mean_effective_bps=sum(e.effective_spread_bps for e in measurable)
            / len(measurable),
            mean_quoted_bps=sum(e.quoted_spread_bps for e in measurable)
            / len(measurable),
            mean_divergence_bps=mean_div, alarm_bps=self.alarm_bps,
            all_contemporaneous=all(e.contemporaneous for e in measurable),
            worse_count=sum(1 for d in divergences if d > 0),
            min_for_pattern=self.min_for_pattern,
        )
