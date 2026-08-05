"""Regression tests for the EQS/tradeability gate retirement (Hussain,
2026-07-31). The absolute spread-based gate (eqs_trade_min=65) was found
redundant with the economics engine's own cost-to-edge ratio check —
verified empirically against trend_breakout_v1/mean_reversion_v2's real
historical data (EQS_BLOCK/TRADEABILITY_BLOCK fired zero times across
3,180 real BTC daily bars for either strategy). These tests lock the
post-retirement contract: economics is the sole cost-vs-edge gate, and a
wide spread no longer blocks a trade on its own."""

from adaptive_apex.governance.authority import AuthorityRequest, Environment, AuthorityClass
from adaptive_apex.runtime.kernel import Kernel, KernelInput


class _Compliance:
    allowed = True
    reason = "OK"


class _Execution:
    def __init__(self, eqs: float, tradeability_ok: bool):
        self.eqs = eqs
        self.tradeability_ok = tradeability_ok


class _Features:
    def __init__(self, execution: _Execution):
        self.execution = execution


class _Economics:
    def __init__(self, pass_trade: bool, reason: str = "OK"):
        self.pass_trade = pass_trade
        self.reason = reason
        self.expected_net_edge_bps = 150.0 if pass_trade else 1.0


# Apex's actual declared position (Stage 0 / A1 / LOCAL) grants A1 with no
# gates passed — matches every other governance-passing fixture this
# session's tests use, so these tests isolate the EQS/economics behavior
# rather than tripping the (unrelated) governance ceiling.
_PASSING_GOVERNANCE = AuthorityRequest(
    program_stage=0, environment=Environment.LOCAL,
    authority_requested=AuthorityClass.A1,
)


def _payload(eqs: float, tradeability_ok: bool, economics_passes: bool,
             economics_reason: str = "OK") -> KernelInput:
    return KernelInput(
        compliance=_Compliance(),
        features=_Features(_Execution(eqs=eqs, tradeability_ok=tradeability_ok)),
        alpha=None,
        cost=None,
        economics=_Economics(economics_passes, economics_reason),
        governance_request=_PASSING_GOVERNANCE,
    )


def test_wide_spread_high_edge_trade_no_longer_blocked_by_eqs():
    """S023-like case: eqs=56 (ISUS's real 20bps spread) would have hard-
    blocked under the retired gate (eqs_trade_min=65). With economics
    passing (high edge clears the cost-to-edge ratio), the trade must now
    go through — this is the actual behavior change the retirement exists
    to produce."""
    payload = _payload(eqs=56.0, tradeability_ok=False, economics_passes=True)
    decision = Kernel().decide(payload)
    assert decision.action == "TRADE"
    assert "EQS_BLOCK" not in decision.reasons
    assert "TRADEABILITY_BLOCK" not in decision.reasons


def test_tight_spread_low_edge_trade_still_blocked_by_economics():
    """A trade that would have cleared the old EQS gate (tight spread,
    eqs=90) but has genuinely poor economics must still be blocked --
    proves economics remains the operative cost-vs-edge constraint, not
    that removal of EQS means nothing blocks anything."""
    payload = _payload(eqs=90.0, tradeability_ok=True, economics_passes=False,
                        economics_reason="REALISTIC_EDGE_TO_COST_TOO_LOW")
    decision = Kernel().decide(payload)
    assert decision.action == "NO_TRADE"
    assert "REALISTIC_EDGE_TO_COST_TOO_LOW" in decision.reasons


def test_wide_spread_low_edge_trade_still_blocked():
    """Wide spread AND poor economics: still blocked, but attributed to
    economics -- not resurrected as an EQS block."""
    payload = _payload(eqs=20.0, tradeability_ok=False, economics_passes=False,
                        economics_reason="REALISTIC_EDGE_TO_COST_TOO_LOW")
    decision = Kernel().decide(payload)
    assert decision.action == "NO_TRADE"
    assert "REALISTIC_EDGE_TO_COST_TOO_LOW" in decision.reasons
    assert "EQS_BLOCK" not in decision.reasons
    assert "TRADEABILITY_BLOCK" not in decision.reasons


def test_tight_spread_high_edge_trade_passes_same_as_before():
    """The unaffected case: tight spread, good economics -- passed before
    the retirement, passes after. Confirms the retirement didn't change
    behavior for the case EQS was never actually blocking anyway."""
    payload = _payload(eqs=90.0, tradeability_ok=True, economics_passes=True)
    decision = Kernel().decide(payload)
    assert decision.action == "TRADE"


def test_kernel_init_no_longer_takes_eqs_trade_min():
    """Regression: eqs_trade_min was removed from Kernel.__init__ entirely,
    not just unused -- confirms this is a real removal, not a deprecated
    no-op parameter left lying around."""
    import inspect

    sig = inspect.signature(Kernel.__init__)
    assert "eqs_trade_min" not in sig.parameters
