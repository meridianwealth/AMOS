import pytest

from adaptive_apex.runtime.kernel import KernelDecision


def test_no_trade_with_empty_reasons_raises():
    with pytest.raises(ValueError):
        KernelDecision(action="NO_TRADE", reasons=())


def test_trade_with_pass_reason_constructs():
    decision = KernelDecision(action="TRADE", reasons=("PASS",))
    assert decision.action == "TRADE"
    assert decision.reasons == ("PASS",)
