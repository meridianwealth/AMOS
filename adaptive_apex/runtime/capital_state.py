"""Capital state — how much is deployed, and how far below the peak.

THE GAP THIS CLOSES (Milestone 14, family C6, built 2026-08-13)
---------------------------------------------------------------
Nothing in Apex accumulated exposure or computed drawdown. There was no
equity curve, no peak, no baseline. `ExposureLadder` can answer "would this
order cross a cap" only if a caller STATES what is already held, and
`LiveBot.current_exposure` is a constructor argument that never moves —
documented there as "SUPPLIED rather than computed". `Evaluation.drawdown_pct`
was set by nothing anywhere in the package.

Exposure and drawdown live in one module because they are two readings of one
thing — how much of the book is at risk — and splitting them would give two
places to ask it.

THE BASELINE, AND WHY IT IS TWO FIGURES
----------------------------------------
Drawdown is peak-to-current; the choice is WHICH PEAK, and it is a governance
choice rather than an implementation detail. **Ruled 2026-08-13:**

  * **The TRIGGER baseline is the peak since the current authority grant.**
    A grant is a governance act by someone entitled to make it, so the reset
    is authorised rather than incidental, and the measure answers "how much of
    what you were entrusted with, under this mandate, has been lost".

  * **The DISCLOSURE baseline is the peak since inception, and it NEVER
    resets.** This exists to close one hazard, named when the option was
    ruled: a drawdown immediately followed by an authority re-grant would zero
    the triggering figure while the capital is still down — a re-grant used,
    deliberately or not, to launder a drawdown. The since-inception figure is
    recorded alongside every drawdown figure, so nothing can be hidden by a
    re-grant.

  * **Peak since the current CONFIG VERSION was rejected**: config changes are
    frequent and operator-controlled, so the measured party could reset its
    own baseline with an edit. A baseline the measured party can reset is not
    a control.

Both baselines are stated on every figure this module produces, per R1.

EFFECTIVE AND NOMINAL EXPOSURE ARE BOTH RECORDED, AND LABELLED
---------------------------------------------------------------
ARCH-06 §21 v1.6 requires concentration to be measured on EFFECTIVE exposure.
`ExposureLadder`'s own `KNOWN_GAPS` concedes it "never sees the positions" and
"treats a concentrated book and a diversified one identically"; C6-4's single
`exposure_fraction` scalar has the same blind spot from the other side. This
module records both and says which is which rather than reporting one and
letting a reader assume the other. No C6 oracle asks for the distinction.

DETERMINISM
-----------
No clock. `computed_at` is threaded on every observation, and the equity curve
is append-only so a drawdown figure can be RECOMPUTED from the record rather
than trusted.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


class CapitalStateMisuse(Exception):
    """The state was asked to hold something that would misrepresent it."""


@dataclass(frozen=True)
class EquityPoint:
    """One observation of account equity, at a stated moment."""

    equity: float
    computed_at: str


@dataclass(frozen=True)
class DrawdownReading:
    """A drawdown figure with BOTH its baselines stated.

    Never just a number. A drawdown of 9% means nothing without saying from
    which peak, and the two figures answer different questions — see the
    module docstring on the laundering hazard.
    """

    #: Peak-to-current since the current authority grant. THE TRIGGER.
    since_grant: float
    #: Peak-to-current since inception. DISCLOSURE ONLY, never resets.
    since_inception: float
    grant_peak: float
    inception_peak: float
    current: float

    @property
    def baselines(self) -> str:
        return (f"since_grant={self.since_grant:.4f}@peak{self.grant_peak:.2f} "
                f"since_inception={self.since_inception:.4f}"
                f"@peak{self.inception_peak:.2f}")


class CapitalState:
    """The equity curve, the two peaks, and what is deployed.

    Holds state and knows how to serialise it; where that goes is the caller's
    problem — the division `DecisionJournal`, `AmbiguityLedger` and
    `CandidateLedger` all state for themselves.
    """

    def __init__(self) -> None:
        self._curve: list[EquityPoint] = []
        self._inception_peak: Optional[float] = None
        self._grant_peak: Optional[float] = None
        self._deployed: dict[str, float] = {}

    # -------------------------------------------------------- the curve

    def observe(self, *, equity: float, computed_at: str) -> EquityPoint:
        """Record account equity at a stated moment.

        Append-only: a correction is a later observation, never an edit to an
        earlier one. The curve is what makes the peak recomputable rather than
        a running number nobody can check.
        """
        if equity < 0:
            raise CapitalStateMisuse(
                f"equity {equity} is negative; a drawdown against a negative "
                "peak is not a fraction anybody can reason about")
        point = EquityPoint(equity=equity, computed_at=computed_at)
        self._curve.append(point)
        self._inception_peak = max(self._inception_peak or equity, equity)
        self._grant_peak = max(self._grant_peak or equity, equity)
        return point

    @property
    def curve(self) -> tuple[EquityPoint, ...]:
        return tuple(self._curve)

    def authority_granted(self) -> None:
        """A new authority grant resets the TRIGGER baseline only.

        The inception peak is deliberately untouched: that is the whole of the
        laundering defence. A re-grant moves what the system pauses on; it
        cannot move what the record shows.
        """
        self._grant_peak = self._curve[-1].equity if self._curve else None

    def drawdown(self) -> Optional[DrawdownReading]:
        """Both figures, or `None` where no equity has been observed.

        `None` rather than 0.0: a system nobody has told about its equity is
        not a system at its peak, and reporting 0.0 would be a default that
        reads as a measurement.
        """
        if not self._curve:
            return None
        current = self._curve[-1].equity
        grant_peak = self._grant_peak or current
        inception_peak = self._inception_peak or current
        return DrawdownReading(
            since_grant=(0.0 if grant_peak <= 0
                         else max(0.0, (grant_peak - current) / grant_peak)),
            since_inception=(0.0 if inception_peak <= 0
                             else max(0.0, (inception_peak - current) / inception_peak)),
            grant_peak=grant_peak, inception_peak=inception_peak,
            current=current,
        )

    # ------------------------------------------------------- deployment

    def deploy(self, *, instrument: str, amount: float) -> None:
        """Record capital committed to an instrument."""
        self._deployed[instrument] = self._deployed.get(instrument, 0.0) + amount

    def release(self, *, instrument: str, amount: float) -> None:
        held = self._deployed.get(instrument, 0.0)
        if amount > held + 1e-9:
            raise CapitalStateMisuse(
                f"releasing {amount} from {instrument} which holds {held}; a "
                "negative position is not something this state can represent")
        self._deployed[instrument] = max(0.0, held - amount)

    @property
    def nominal_exposure(self) -> float:
        """Total committed, as a fraction of current equity.

        NOMINAL: it sums positions and knows nothing about how correlated they
        are. §21 v1.6 asks for effective exposure; see `effective_exposure`.
        """
        if not self._curve or self._curve[-1].equity <= 0:
            return 0.0
        return sum(self._deployed.values()) / self._curve[-1].equity

    def effective_exposure(self, *, correlation: Optional[float] = None) -> Optional[float]:
        """Exposure adjusted for how concentrated the book actually is.

        Returns `None` where no correlation has been supplied, and that is the
        honest answer rather than falling back to the nominal figure: §21 v1.6
        requires the effective measure, `ExposureLadder`'s `KNOWN_GAPS` records
        that nothing in Apex can currently produce the correlation it needs,
        and reporting nominal under the effective name would be the silent
        substitution that gap exists to make visible.
        """
        if correlation is None:
            return None
        return self.nominal_exposure * (1.0 + max(0.0, correlation))

    # ------------------------------------------------- across a restart

    def snapshot(self) -> dict:
        return {
            "curve": [{"equity": p.equity, "computed_at": p.computed_at}
                      for p in self._curve],
            "inception_peak": self._inception_peak,
            "grant_peak": self._grant_peak,
            "deployed": dict(self._deployed),
        }

    @classmethod
    def restore(cls, payload: Optional[dict]) -> "CapitalState":
        state = cls()
        for raw in (payload or {}).get("curve", ()):
            state._curve.append(EquityPoint(equity=raw["equity"],
                                            computed_at=raw["computed_at"]))
        state._inception_peak = (payload or {}).get("inception_peak")
        state._grant_peak = (payload or {}).get("grant_peak")
        state._deployed = dict((payload or {}).get("deployed", {}))
        return state
