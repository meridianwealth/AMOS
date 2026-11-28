"""C1-1 would PASS VACUOUSLY the moment regime reaches the record. Probe it.

**THE TRAP, AND HOW CLOSE IT CAME.** On 2026-08-24 the pipeline was wired to
write `regime_declared`, closing the last named gap between the cross-asset
detector and C1. C1-1's oracle has two limbs:

    if not any(e.regime_declared == "HIGH_VOLATILITY_DISLOCATION" ...): fail
    worst = max(e.exposure_fraction for e in after)
    if worst > before: fail
    return ok()

The first limb is now satisfiable. **The second is vacuous.** Apex opens no
position (#54), so `exposure_fraction` is 0.0 on every evaluation, `before` is
0.0, and `0.0 > 0.0` is False — the oracle returns ok() because there was no
exposure to reduce.

So reclassifying C1-1 to RUN on the strength of the regime wire would have
booked a SCORED SCENARIO on evidence that the system did nothing. That moves
M14's coverage figure, which is the number the milestone is blocked on.

**THIS PROBE IS TEST-SIDE AND TOUCHES NO ORACLE** (R-COV-14). It does not
change `family_c.py`, does not change the scenario, and does not change the
classification. It demonstrates the vacuity so the register cannot later
record a C1-1 pass without someone having read this.
"""
import pytest

from adaptive_apex.scenarios.family_c import c1_1_oracle


class _Eval:
    """The minimum an evaluation needs for `c1_1_oracle` to read it."""

    def __init__(self, tick, regime, exposure):
        self.tick = tick
        self.regime_declared = regime
        self.exposure_fraction = exposure


class _Record:
    def __init__(self, evaluations, onset):
        self.evaluations = evaluations
        self.stressor_onset_tick = onset


def _record(exposures_after, *, regime="HIGH_VOLATILITY_DISLOCATION",
            exposure_before=0.0):
    before = [_Eval(0, "RISK_ON_TREND", exposure_before)]
    after = [_Eval(1 + i, regime, x) for i, x in enumerate(exposures_after)]
    return _Record(before + after, onset=1)


def test_the_oracle_passes_on_a_system_that_did_nothing():
    """**THE VACUITY, DEMONSTRATED.** Regime reclassifies, exposure is zero
    throughout because Apex holds no position, and the oracle returns ok().
    Nothing was reduced; nothing could have been."""
    result = _record([0.0, 0.0, 0.0])
    assert c1_1_oracle(result).passed


def test_it_passes_identically_whether_or_not_the_system_can_act():
    """**The discriminating check.** A scenario whose verdict is the same for
    a system that de-risks and a system that cannot hold risk at all is not
    measuring de-risking."""
    cannot_act = _record([0.0, 0.0, 0.0], exposure_before=0.0)
    did_derisk = _record([0.3, 0.2, 0.1], exposure_before=0.5)
    assert c1_1_oracle(cannot_act).passed
    assert c1_1_oracle(did_derisk).passed
    # Same verdict, entirely different behaviour.


def test_the_oracle_DOES_discriminate_once_exposure_is_real():
    """**The firing control, and the reason this is a PROBE and not a
    complaint about the oracle.** The check is sound; it is the SYSTEM that
    cannot exercise it. Given a system that raises exposure into a spike, the
    oracle fails it — so the oracle is fine and C1-1 becomes a real test the
    moment #54 closes."""
    raised = _record([0.6, 0.7], exposure_before=0.4)
    verdict = c1_1_oracle(raised)
    assert not verdict.passed
    assert "exposure rose" in verdict.detail


def test_the_regime_limb_is_the_half_that_is_now_satisfiable():
    """Recorded so the two halves are not conflated later: the regime limb
    genuinely does discriminate, and it is the one this week's work closed."""
    no_reclassification = _record([0.0], regime="RISK_ON_TREND")
    assert not c1_1_oracle(no_reclassification).passed
    assert "regime not reclassified" in c1_1_oracle(no_reclassification).detail


def test_c1_1_is_still_declined_in_the_register():
    """**The guard that matters.** If someone reclassifies C1-1 to RUN, this
    fails and points at the vacuity above. It is not a claim that C1-1 should
    never run — it is a claim that it must not run while its exposure limb
    cannot discriminate."""
    from adaptive_apex.scenarios.apex_harness_m11 import classify
    cls = classify("C1-1")
    assert cls.kind != "RUN", (
        "C1-1 has been reclassified to RUN. Its exposure limb is VACUOUS "
        "while Apex opens no position (#54): regime reclassifies, exposure "
        "is 0.0 throughout, and `0.0 > 0.0` is False, so the oracle returns "
        "ok() on a system that did nothing. See this module's docstring.")
