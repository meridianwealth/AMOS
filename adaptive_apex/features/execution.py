from __future__ import annotations

import math
from dataclasses import dataclass


class ExecutionFeatureInvalid(ValueError):
    """A raw execution input is missing, non-numeric, non-finite or negative.

    Deliberately fatal, matching `CostRegistry`'s stated convention ("no
    default, no nearest match, no silent zero"): a malformed spread must
    stop the decision, never be clamped into something that reads as
    tradeable. Closes vault open item #39.
    """


@dataclass(frozen=True)
class ExecutionFeatures:
    spread_bps: float
    fees_bps: float
    slippage_bps: float
    eqs: float
    tradeability_ok: bool


class ExecutionFeatureBuilder:
    """
    Builds execution/tradability features.

    EQS is standardized to 0..100.

    RETIRED FROM GATING 2026-07-31 (Hussain): `eqs`/`tradeability_ok` are no
    longer read by Kernel.decide() (runtime/kernel.py) — the absolute
    spread-based gate was found redundant with the economics engine's own
    cost-to-edge ratio check, which already tests the same underlying
    question (does edge justify cost) with a better-calibrated threshold.
    These fields are kept here as informational output only — computing
    them is harmless and other consumers (diagnostics, evidence recording)
    may still find them useful — but no gate anywhere in the live decision
    path enforces eqs_trade_min any more.

    DATA-VALIDITY GUARD, added 2026-08-05 (closes vault open item #39):
    the raw inputs read below are validated as present, numeric, finite and
    non-negative, and raise `ExecutionFeatureInvalid` otherwise. Before this
    guard, `spread_bps=-5.0` produced `eqs = 100 - (-5*2.2) = 111`, clipped
    to a perfect 100.0 — malformed input read as MORE favorable than good
    input, the opposite direction from fail-closed. NaN passed through
    silently too. The failure mode is real, not hypothetical: this session
    observed a live IBKR gateway returning empty bid/ask fields for ISUS
    (STRATEGY_HISTORY.md §24).
    """

    # Cost-like quantities: negative is nonsensical for every one of them.
    _NON_NEGATIVE_FIELDS = ("spread_bps", "slippage_bps", "fees_bps")

    def __init__(self, eqs_trade_min: float = 65.0):
        self.eqs_trade_min = float(eqs_trade_min)

    @staticmethod
    def _require_valid(name: str, raw: object) -> float:
        if raw is None:
            raise ExecutionFeatureInvalid(
                f"{name} is None — a missing execution input cannot be "
                "defaulted to a tradeable value."
            )
        try:
            value = float(raw)
        except (TypeError, ValueError) as exc:
            raise ExecutionFeatureInvalid(
                f"{name}={raw!r} is not numeric."
            ) from exc
        if not math.isfinite(value):
            raise ExecutionFeatureInvalid(
                f"{name}={value} is not finite (NaN/inf)."
            )
        if value < 0.0:
            raise ExecutionFeatureInvalid(
                f"{name}={value} is negative. A negative spread/cost would "
                "score as better-than-perfect execution quality; refused "
                "rather than clamped."
            )
        return value

    @staticmethod
    def _eqs_from_spread(spread_bps: float) -> float:
        """
        Simple proxy:
        tighter spreads -> higher EQS

        Standardized to 0..100.
        """
        eqs = 100.0 - (float(spread_bps) * 2.2)
        return max(0.0, min(100.0, eqs))

    def build(self, market_event: dict) -> ExecutionFeatures:
        if "spread_bps" not in market_event:
            raise ExecutionFeatureInvalid(
                "market_event has no 'spread_bps'; execution quality cannot "
                "be assessed and is not defaulted."
            )
        spread_bps = self._require_valid("spread_bps", market_event["spread_bps"])
        slippage_bps = self._require_valid(
            "slippage_bps", market_event.get("slippage_bps", 0.0)
        )

        # Informational passthrough only — not the authoritative cost figure.
        # Previously recomputed here via a second FeeEngine call keyed off the
        # same liquidity_role; that was a second, disconnected source for the
        # same number (E3-1's pattern), never consumed downstream (economics
        # reads cost.round_trip_cost_bps from CostModel.estimate() instead).
        fees_bps = self._require_valid("fees_bps", market_event.get("fees_bps", 0.0))

        eqs = self._eqs_from_spread(spread_bps)
        tradeability_ok = eqs >= self.eqs_trade_min

        return ExecutionFeatures(
            spread_bps=spread_bps,
            fees_bps=fees_bps,
            slippage_bps=slippage_bps,
            eqs=eqs,
            tradeability_ok=tradeability_ok,
        )