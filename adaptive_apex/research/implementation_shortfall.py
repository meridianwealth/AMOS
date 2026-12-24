"""What the decision was worth, and what actually reached the account.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The library reserves `Net-vs-gross
cost gap` and nothing computed it. Apex knows what it MODELLED a trade would
cost (`cost_registry`) and, since 2026-08-21, what slippage it realised
(`slippage_model`) — but nothing puts the decision price and the account
outcome side by side.

RESEARCH: PEROLD'S DECOMPOSITION, NOT A SUBTRACTION
====================================================
The first draft of this module computed `realised = gross - net` and called
it a cost gap. That is a subtraction, not a measurement, and it hides the only
thing worth knowing: WHICH cost.

Perold (1988) defines Implementation Shortfall as the difference between a
PAPER PORTFOLIO — every position taken instantly at the decision price — and
the real one. It decomposes into four components:

    IS = delay + explicit + implicit + opportunity

  * **Delay** — the price moved between deciding and sending.
  * **Explicit** — commissions and fees. The only one Apex modelled.
  * **Implicit** — spread and market impact on what did execute.
  * **Opportunity** — the cost of what NEVER executed.

**THE FOURTH IS THE ONE A SUBTRACTION CANNOT SEE.** A gross-minus-net gap is
computed over FILLED quantity, so an order that half-filled while the price
ran away shows a small cost and a large miss, and reports as cheap. That is
precisely the state `partial_position.resolve_remainder` was built for on
2026-08-21 — the two describe the same event from opposite ends.

**MARKET-ADJUSTED IS.** The literature's refinement strips the market's own
move so the shortfall reflects execution rather than direction. Supported and
NOT defaulted: without a benchmark return the adjustment is unavailable, and
this module reports the unadjusted figure and says which it gave.

R1 — BASIS: **primary source cited**, Perold's four-component decomposition
and the market-adjusted refinement.

THE ORDER'S SIDE (F289 / CL-1234, 2026-12-24)
=============================================
Every part is a COST, adverse positive, on BOTH sides: each price move is
multiplied by the side's sign, +1 for a buy and -1 for a sell. Perold's
shortfall is the paper portfolio's P&L minus the real one's, and a sell's
P&L runs the other way to a buy's, so a sell that fills BELOW its decision
price, or misses a market that then FALLS, has paid, not gained. Before this
the class had no side and read every order as a buy: the register's OMS16
sell fixture (sell 100, decision 100, 60 filled at 99, horizon 97) read
-180 bps where its cost is +180. The side is REQUIRED and never defaulted --
a default of "buy" is exactly the defect -- and is the estate's convention
already (`t2_live_gate.shortfall_vs_twin`, `exchange_rate_wire.
realised_fill_cost`: `sgn = 1 if side == "buy" else -1`). Research
`research/R-CL1234-shortfall-side.md`.

DETERMINISM
===========
Pure arithmetic over supplied prices and quantities. No clock, no randomness.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

#: Basis points per unit of relative price move.
BPS = 10_000.0

#: The two sides an order has; anything else is refused (CL-1234).
SIDES = ("buy", "sell")


class ShortfallMisuse(Exception):
    """A shortfall was requested in a way that cannot be answered."""


@dataclass(frozen=True)
class ImplementationShortfall:
    """Perold's four components, each measured rather than inferred."""

    decision_price: float
    arrival_price: float
    average_fill_price: float
    intended_quantity: float
    filled_quantity: float
    final_price: float
    explicit_cost_bps: float
    modelled_cost_bps: float
    side: str
    benchmark_return: Optional[float] = None

    def __post_init__(self):
        if self.side not in SIDES:
            raise ShortfallMisuse(
                f"side must be one of {SIDES}, not {self.side!r}: a price move "
                "is a cost to a buy and a gain to a sell, so a shortfall with "
                "no side has no sign (CL-1234)")

    @property
    def _sign(self) -> float:
        """+1 for a buy, -1 for a sell: every part reads adverse positive."""
        return 1.0 if self.side == "buy" else -1.0

    # ── the four components, all in bps of decision notional, adverse positive ──

    @property
    def delay_bps(self) -> float:
        """Price moved between DECIDING and the order arriving."""
        return (self._sign * (self.arrival_price - self.decision_price)
                / self.decision_price * BPS * self._fill_share)

    @property
    def implicit_bps(self) -> float:
        """Spread and impact on what DID execute — arrival to fill."""
        if self.filled_quantity <= 0:
            return 0.0
        return (self._sign * (self.average_fill_price - self.arrival_price)
                / self.decision_price * BPS * self._fill_share)

    @property
    def explicit_bps(self) -> float:
        """Commissions and fees, on the filled portion."""
        return self.explicit_cost_bps * self._fill_share

    @property
    def opportunity_bps(self) -> float:
        """**The cost of what never executed.**

        Priced at the FINAL price against the decision price, on the unfilled
        quantity — that is what the missed exposure would have earned or
        avoided. A gross-minus-net gap computes over filled quantity and
        therefore reports this as zero however large it was.
        """
        if self._miss_share <= 0:
            return 0.0
        return (self._sign * (self.final_price - self.decision_price)
                / self.decision_price * BPS * self._miss_share)

    @property
    def total_bps(self) -> float:
        return (self.delay_bps + self.implicit_bps + self.explicit_bps
                + self.opportunity_bps)

    # ── the model's own accuracy ──

    @property
    def realised_cost_bps(self) -> float:
        """Everything the trade actually cost, excluding opportunity — the
        figure comparable with what `cost_registry` modelled."""
        return self.delay_bps + self.implicit_bps + self.explicit_bps

    @property
    def model_error_bps(self) -> float:
        """Positive means the cost model was OPTIMISTIC."""
        return self.realised_cost_bps - self.modelled_cost_bps

    @property
    def market_adjusted_total_bps(self) -> Optional[float]:
        """Shortfall with the market's own move stripped out.

        None where no benchmark was supplied — reported as unavailable rather
        than silently returning the unadjusted number under an adjusted name.
        The market's move is stripped in the ORDER's direction (CL-1234): a
        market that rose costs a buy and pays a sell, so the adjustment is the
        side's sign times the benchmark return.
        """
        if self.benchmark_return is None:
            return None
        return self.total_bps - self._sign * self.benchmark_return * BPS

    @property
    def fill_rate(self) -> float:
        return self._fill_share

    @property
    def _fill_share(self) -> float:
        if self.intended_quantity <= 0:
            return 0.0
        return min(1.0, self.filled_quantity / self.intended_quantity)

    @property
    def _miss_share(self) -> float:
        return max(0.0, 1.0 - self._fill_share)

    def summary(self) -> str:
        adj = self.market_adjusted_total_bps
        return (
            f"{self.side} IS={self.total_bps:+.1f}bp "
            f"(delay {self.delay_bps:+.1f} · implicit {self.implicit_bps:+.1f} "
            f"· explicit {self.explicit_bps:+.1f} · opportunity "
            f"{self.opportunity_bps:+.1f}) · fill {self.fill_rate:.0%} · "
            f"model error {self.model_error_bps:+.1f}bp · "
            + (f"market-adjusted {adj:+.1f}bp" if adj is not None
               else "market-adjusted UNAVAILABLE (no benchmark supplied)"))


#: Components that a SIMULATED fill cannot honestly report.
#:
#: R1 — BASIS: **derived from the simulator's own construction.**
#: `PaperBrokerSimulator` computes `fill_price = reference_price * (1 +
#: execution_bps/10000)` from a spread/fee/slippage haircut. There is no
#: elapsed time between decision and arrival, and no size-dependent impact —
#: so `delay` is structurally zero and `implicit` is a MODEL of impact rather
#: than a measurement of it.
SIMULATION_ARTEFACTS = ("delay_bps", "implicit_bps")


def from_simulated_fill(fill, *, intended_quantity: float,
                        final_price: float, modelled_cost_bps: float,
                        explicit_cost_bps: float = 0.0,
                        benchmark_return: Optional[float] = None) -> tuple:
    """Decompose a `PaperBrokerSimulator.SimulatedFill`.

    Returns `(ImplementationShortfall, caveats)`.

    **TWO OF THE FOUR COMPONENTS ARE HONEST ON PAPER AND TWO ARE NOT**, and
    the caveats say which. `explicit` and `opportunity` are real: a
    commission is a commission, and an unfilled quantity costs whatever the
    price did. `delay` and `implicit` are artefacts of the simulator's
    construction — it fills instantly at a modelled haircut, so a near-zero
    delay is not evidence of fast execution.

    Reporting this without the caveats would be the same class of error as
    "fully backtested": a number that is arithmetically correct and means
    something other than what a reader will take it to mean.
    """
    reference = float(getattr(fill, "reference_price"))
    filled = float(getattr(fill, "quantity"))
    shortfall = measure(
        # CL-1234: the fill's own side (`SimulatedFill.side`); a fill that
        # carries none is refused by `measure`, never read as a buy.
        side=getattr(fill, "side", None),
        decision_price=reference,
        # The simulator has no separate arrival: decision and arrival are the
        # same instant BY CONSTRUCTION, which is why delay reads zero.
        arrival_price=reference,
        average_fill_price=float(getattr(fill, "price")) if filled else None,
        intended_quantity=intended_quantity, filled_quantity=filled,
        final_price=final_price, explicit_cost_bps=explicit_cost_bps,
        modelled_cost_bps=modelled_cost_bps,
        benchmark_return=benchmark_return)
    caveats = (
        "SIMULATED FILL: `delay_bps` is structurally zero — the simulator has "
        "no elapsed time between decision and arrival — and `implicit_bps` is "
        "the simulator's own modelled haircut rather than measured impact. "
        "`explicit_bps` and `opportunity_bps` are honest. Not evidence of "
        "execution quality.",
    )
    return shortfall, caveats


def measure(*, decision_price: float, arrival_price: float,
            average_fill_price: Optional[float], intended_quantity: float,
            filled_quantity: float, final_price: float,
            explicit_cost_bps: float, modelled_cost_bps: float,
            benchmark_return: Optional[float] = None,
            side: Optional[str] = None) -> ImplementationShortfall:
    """Decompose one order's shortfall.

    `average_fill_price` may be None where nothing filled — the opportunity
    component is then the WHOLE shortfall, which is the case a subtraction
    reports as costless.

    `side` ("buy" or "sell") is REQUIRED (CL-1234). It is keyword-optional in
    the signature only so that its absence is refused with a named
    `ShortfallMisuse` rather than a bare TypeError; it is never defaulted.
    """
    if side not in SIDES:
        raise ShortfallMisuse(
            f"side must be one of {SIDES}, not {side!r}: a shortfall with no "
            "side has no sign, and reading it as a buy ranks every sell "
            "backwards (CL-1234)")
    for name, value in (("decision_price", decision_price),
                        ("arrival_price", arrival_price),
                        ("final_price", final_price)):
        if value is None or value <= 0:
            raise ShortfallMisuse(
                f"{name} must be positive; a shortfall is measured as a "
                "RELATIVE move and a non-positive price has no relative move.")
    if intended_quantity <= 0:
        raise ShortfallMisuse(
            "an order with no intended quantity has no shortfall — there was "
            "no decision to fall short of.")
    if filled_quantity < 0 or filled_quantity > intended_quantity:
        raise ShortfallMisuse(
            f"filled {filled_quantity} against an intended "
            f"{intended_quantity}: a fill outside [0, intended] is a data "
            "fault to surface, not a shortfall to compute.")
    if average_fill_price is None and filled_quantity > 0:
        raise ShortfallMisuse(
            "quantity filled with no average fill price — the implicit "
            "component is unmeasurable and returning zero would report a "
            "free execution.")
    if explicit_cost_bps < 0 or modelled_cost_bps < 0:
        raise ShortfallMisuse("a negative cost is not a cost")

    return ImplementationShortfall(
        decision_price=float(decision_price),
        arrival_price=float(arrival_price),
        average_fill_price=float(average_fill_price or arrival_price),
        intended_quantity=float(intended_quantity),
        filled_quantity=float(filled_quantity),
        final_price=float(final_price),
        explicit_cost_bps=float(explicit_cost_bps),
        modelled_cost_bps=float(modelled_cost_bps),
        side=side,
        benchmark_return=benchmark_return)
