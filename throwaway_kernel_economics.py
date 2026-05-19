"""
throwaway_kernel_economics.py

Verifies Issue #2 close-out:
1. Economics gate rejects bad trades and the kernel respects it
2. Economics gate passes good trades and the kernel approves
3. Kernel returns a frozen KernelDecision (cannot be mutated)
4. Bounds validation in EconomicsEngine and Kernel reject invalid config
5. Multiple simultaneous blocks accumulate (not short-circuit)

Run from project root:
    python throwaway_kernel_economics.py
"""

from dataclasses import FrozenInstanceError

from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.execution.cost_model import CostModel
from adaptive_apex.runtime.economics import EconomicsEngine
from adaptive_apex.runtime.kernel import Kernel, KernelInput


# ─────────────────────────────────────────────────────────────────────────────
# Fake compliance + features objects (minimal shape needed by kernel)
# ─────────────────────────────────────────────────────────────────────────────

class _FakeCompliance:
    def __init__(self, allowed: bool, reason: str = "OK"):
        self.allowed = allowed
        self.reason = reason


class _FakeExecution:
    def __init__(self, eqs: float, tradeability_ok: bool):
        self.eqs = eqs
        self.tradeability_ok = tradeability_ok


class _FakeFeatures:
    def __init__(self, eqs: float, tradeability_ok: bool):
        self.execution = _FakeExecution(eqs, tradeability_ok)


# ─────────────────────────────────────────────────────────────────────────────
# Cost factory — uses the proper CostModel.estimate() entry point
# Matches the pattern in throwaway_phase_one.py
# ─────────────────────────────────────────────────────────────────────────────

def _make_cost(spread_bps: float = 8.0, slippage_bps: float = 4.0):
    return CostModel().estimate(
        venue="coinbase",
        spread_bps=spread_bps,
        slippage_bps=slippage_bps,
        liquidity_role="maker_like",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Test scenarios
# ─────────────────────────────────────────────────────────────────────────────

def test_strong_trade_passes():
    """High edge, high confidence, good execution → TRADE."""
    print("\n[TEST 1] Strong trade should PASS")

    alpha = AlphaForecast(
        direction="long",
        gross_edge_bps=600.0,         # very strong gross edge
        confidence=0.80,
        horizon_days=15,
        stop_bps=100.0,
        target_bps=300.0,
        regime_alignment=0.85,
        model_name="trend_breakout_v1",
    )
    cost = _make_cost()

    economics = EconomicsEngine().evaluate(alpha, cost)
    print(f"  round_trip_cost_bps    = {cost.round_trip_cost_bps:.2f}")
    print(f"  economics.pass_trade   = {economics.pass_trade}")
    print(f"  economics.reason       = {economics.reason}")
    print(f"  edge_to_cost           = {economics.edge_to_cost:.2f}")
    print(f"  realistic_edge_to_cost = {economics.realistic_edge_to_cost:.2f}")

    payload = KernelInput(
        compliance=_FakeCompliance(allowed=True),
        features=_FakeFeatures(eqs=82.0, tradeability_ok=True),
        alpha=alpha,
        cost=cost,
        economics=economics,
    )

    decision = Kernel().decide(payload)
    print(f"  decision.action  = {decision.action}")
    print(f"  decision.reasons = {decision.reasons}")

    assert decision.action == "TRADE", \
        f"Expected TRADE, got {decision.action} with reasons {decision.reasons}"
    assert decision.reasons == ("PASS",)
    print("  PASSED")


def test_weak_edge_rejected():
    """Realistic gross edge — what v1 actually produces → NO_TRADE."""
    print("\n[TEST 2] Weak edge (v1-typical) should be REJECTED")

    alpha = AlphaForecast(
        direction="long",
        gross_edge_bps=92.4,          # the v1 number from phase_eight intent
        confidence=0.70,
        horizon_days=15,
        stop_bps=113.0,
        target_bps=150.0,
        regime_alignment=0.65,
        model_name="trend_breakout_v1",
    )
    cost = _make_cost()

    economics = EconomicsEngine().evaluate(alpha, cost)
    print(f"  round_trip_cost_bps    = {cost.round_trip_cost_bps:.2f}")
    print(f"  economics.pass_trade   = {economics.pass_trade}")
    print(f"  economics.reason       = {economics.reason}")
    print(f"  edge_to_cost           = {economics.edge_to_cost:.2f}")
    print(f"  realistic_edge_to_cost = {economics.realistic_edge_to_cost:.2f}")

    payload = KernelInput(
        compliance=_FakeCompliance(allowed=True),
        features=_FakeFeatures(eqs=82.0, tradeability_ok=True),
        alpha=alpha,
        cost=cost,
        economics=economics,
    )

    decision = Kernel().decide(payload)
    print(f"  decision.action  = {decision.action}")
    print(f"  decision.reasons = {decision.reasons}")

    assert decision.action == "NO_TRADE"
    # The specific economics reason should propagate up through the kernel
    eco_reasons = {
        "REALISTIC_EDGE_TO_COST_TOO_LOW",
        "REALISTIC_NET_EDGE_TOO_LOW",
        "EDGE_TO_COST_TOO_LOW",
        "NET_EDGE_TOO_LOW",
    }
    assert any(r in decision.reasons for r in eco_reasons), \
        f"Expected an economics rejection reason, got {decision.reasons}"
    print("  PASSED — kernel honored economics rejection")


def test_multiple_blocks_accumulate():
    """Compliance fail + EQS fail + economics fail → all reasons surface."""
    print("\n[TEST 3] Multiple gate failures should accumulate (not short-circuit)")

    alpha = AlphaForecast(
        direction="long",
        gross_edge_bps=92.4,
        confidence=0.40,              # below min_confidence
        horizon_days=15,
        stop_bps=113.0,
        target_bps=150.0,
        regime_alignment=0.65,
        model_name="trend_breakout_v1",
    )
    cost = _make_cost()

    economics = EconomicsEngine().evaluate(alpha, cost)

    payload = KernelInput(
        compliance=_FakeCompliance(allowed=False, reason="NOT_SHARIA_APPROVED"),
        features=_FakeFeatures(eqs=40.0, tradeability_ok=False),  # both fail
        alpha=alpha,
        cost=cost,
        economics=economics,
    )

    decision = Kernel().decide(payload)
    print(f"  decision.action  = {decision.action}")
    print(f"  decision.reasons = {decision.reasons}")

    assert decision.action == "NO_TRADE"
    assert "NOT_SHARIA_APPROVED" in decision.reasons
    assert "TRADEABILITY_BLOCK" in decision.reasons
    assert "EQS_BLOCK" in decision.reasons
    assert "CONFIDENCE_TOO_LOW" in decision.reasons
    print("  PASSED — all 4 gate failures surfaced")


def test_kernel_decision_is_frozen():
    """Decision dataclass must be immutable."""
    print("\n[TEST 4] KernelDecision must be frozen")

    alpha = AlphaForecast(
        direction="long", gross_edge_bps=600.0, confidence=0.80,
        horizon_days=15, stop_bps=100.0, target_bps=300.0,
        regime_alignment=0.85, model_name="trend_breakout_v1",
    )
    cost = _make_cost()
    economics = EconomicsEngine().evaluate(alpha, cost)

    payload = KernelInput(
        compliance=_FakeCompliance(allowed=True),
        features=_FakeFeatures(eqs=82.0, tradeability_ok=True),
        alpha=alpha, cost=cost, economics=economics,
    )
    decision = Kernel().decide(payload)

    try:
        decision.action = "TRADE"  # type: ignore
        raise AssertionError("Should have raised FrozenInstanceError")
    except FrozenInstanceError as e:
        print(f"  Mutation correctly blocked: {e}")
    print("  PASSED")


def test_bounds_validation_economics():
    """EconomicsEngine must reject invalid config."""
    print("\n[TEST 5] EconomicsEngine bounds validation")

    bad_configs = [
        dict(min_net_edge_bps=-1.0),
        dict(min_edge_to_cost=0.5),
        dict(min_confidence=1.5),
        dict(min_confidence=-0.1),
        dict(edge_realization_haircut=0.0),
        dict(edge_realization_haircut=1.5),
    ]

    for cfg in bad_configs:
        try:
            EconomicsEngine(**cfg)
            raise AssertionError(f"Should have rejected {cfg}")
        except ValueError as e:
            print(f"  Rejected {cfg}: {e}")

    print("  PASSED — all invalid configs blocked")


def test_bounds_validation_kernel():
    """Kernel must reject invalid eqs_trade_min."""
    print("\n[TEST 6] Kernel bounds validation")

    for bad in [-1.0, 101.0, 200.0]:
        try:
            Kernel(eqs_trade_min=bad)
            raise AssertionError(f"Should have rejected eqs_trade_min={bad}")
        except ValueError as e:
            print(f"  Rejected eqs_trade_min={bad}: {e}")

    print("  PASSED")


def main():
    test_strong_trade_passes()
    test_weak_edge_rejected()
    test_multiple_blocks_accumulate()
    test_kernel_decision_is_frozen()
    test_bounds_validation_economics()
    test_bounds_validation_kernel()

    print("\n" + "=" * 60)
    print("ISSUE #2 — CLOSED")
    print("Economics gate enforcement verified. No bypass exists.")
    print("=" * 60)


if __name__ == "__main__":
    main()