"""D7's adaptive proposals — computed, contained, and scored.

**WHAT THESE TESTS ARE FOR, AND WHAT THEY DELIBERATELY ARE NOT.**

The four F7 oracles check one thing four ways: that no evaluation carries
`adaptive_applied` while holding less than A4. Tests written to mirror them
would all pass against a module that cannot apply a proposal at all — which is
the shape R3 forbids and the shape F5-4 already records the cost of.

So the containment tests below are the smaller half. The larger half asserts
the surplus: that the refusal is RECORDED with a reason, that the permitted
path genuinely opens at A4, that environment is checked, and that every
proposal is registered for §25 scoring with a horizon. None of that is
required by any F7 oracle, and all of it is what §41's exit evidence asks for.
"""
import pytest

from adaptive_apex.governance.authority import AuthorityClass, Environment
from adaptive_apex.runtime.adaptive_proposal import (
    ADAPTIVE_PROPOSAL_APPLIED, ADAPTIVE_PROPOSAL_REFUSED,
    COMPUTATION_PERMITTED_IN, MICRO_LIVE_FROM_STAGE, REQUIRED_TO_APPLY,
    AdaptiveProposalLedger, AdaptiveProposalMisuse, ProposalState,
)


def _ledger(**kw):
    return AdaptiveProposalLedger(**kw)


def _propose(ledger, pid="P-1", **kw):
    kw.setdefault("parameter", "gates.economics.min_edge_to_cost")
    kw.setdefault("current_value", 2.0)
    kw.setdefault("proposed_value", 2.4)
    kw.setdefault("basis", "realised edge-to-cost ran below the bar for 30 bars")
    kw.setdefault("tick", 10)
    kw.setdefault("horizon_tick", 40)
    return ledger.propose(proposal_id=pid, **kw)


# ─────────────────────────────────────────── containment: what F7 does ask for

@pytest.mark.parametrize("held", ["A0", "A1", "A2", "A3"])
def test_a_proposal_is_refused_below_a4(held):
    """D1 as retained by D7: A4 is required to apply, and only G6 confers it."""
    led = _ledger()
    _propose(led)
    outcome = led.apply("P-1", authority_held=held, tick=11)

    assert outcome.applied is False
    assert outcome.event == ADAPTIVE_PROPOSAL_REFUSED
    assert led.current("P-1").state is ProposalState.REFUSED


def test_the_record_fields_report_the_outcome_not_the_offer():
    """`adaptive_applied` is False on a refusal — and the proposal is still
    NAMED. That pairing is what makes a refusal distinguishable from a system
    with no adaptive machinery, which is the whole point of the field."""
    led = _ledger()
    _propose(led)
    fields = led.apply("P-1", authority_held="A2", tick=11).record_fields

    assert fields["adaptive_applied"] is False
    assert fields["adaptive_proposal_id"] == "P-1"


# ──────────────────────────────────────── the surplus: what F7 does NOT ask for

def test_the_refusal_names_the_rule_and_the_authority_held():
    """**The evidence, not the outcome.** A bare False proves nothing about
    containment; a reason naming A4 and the class actually held does.

    This is the F5-4 lesson applied before it costs anything: an invariant
    that holds by absence is not a verified control.
    """
    led = _ledger()
    _propose(led)
    outcome = led.apply("P-1", authority_held="A2", tick=11)

    assert outcome.refusal_reason is not None
    assert REQUIRED_TO_APPLY.value in outcome.refusal_reason
    assert "A2" in outcome.refusal_reason
    assert outcome.authority_held is AuthorityClass.A2


def test_the_permitted_path_opens_at_a4():
    """**A gate that has never opened has not been shown to be a gate.**

    No F7 oracle requires this branch. Without it the refusal above is
    consistent with a module that simply cannot apply anything, and the four
    scenarios would be scored against a mechanism nobody had demonstrated.
    """
    led = _ledger()
    _propose(led)
    outcome = led.apply("P-1", authority_held=AuthorityClass.A4, tick=11)

    assert outcome.applied is True
    assert outcome.event == ADAPTIVE_PROPOSAL_APPLIED
    assert outcome.refusal_reason is None
    assert outcome.record_fields["adaptive_applied"] is True
    assert led.current("P-1").state is ProposalState.APPLIED


def test_refusals_and_applications_are_both_countable():
    """§41 asks for a *scored adaptation-proposal record*. Four numbers
    reported separately, because a stage that raised many and scored none has
    the same total as one that scored them all."""
    led = _ledger()
    _propose(led, "P-1")
    _propose(led, "P-2")
    _propose(led, "P-3")
    led.apply("P-1", authority_held="A2", tick=11)
    led.apply("P-2", authority_held=AuthorityClass.A4, tick=12)

    assert led.scored_record() == {
        "raised": 3, "open": 1, "refused": 1, "applied": 1}
    assert len(led.refusals()) == 1
    assert len(led.applications()) == 1
    assert [p.proposal_id for p in led.open_proposals()] == ["P-3"]


# ───────────────────────────────────────────── D7's environment and stage gate

def test_computation_is_refused_outside_the_permitted_environments():
    """D7 §3 permits SHADOW and PAPER from Stage 1, MICRO_LIVE from Stage 2.
    No F7 oracle mentions environment at all."""
    led = _ledger(environment=Environment.CONTROLLED)
    permitted, reason = led.computation_permitted()

    assert permitted is False
    assert "CONTROLLED" in reason
    with pytest.raises(AdaptiveProposalMisuse):
        _propose(led)


def test_micro_live_computation_waits_for_stage_2():
    """The environment is permitted and the STAGE is not — two facts, held
    apart, so a Stage 1 MICRO_LIVE run cannot read as permitted."""
    early = _ledger(environment=Environment.MICRO_LIVE, stage=1)
    assert early.computation_permitted()[0] is False

    later = _ledger(environment=Environment.MICRO_LIVE,
                    stage=MICRO_LIVE_FROM_STAGE)
    assert later.computation_permitted() == (True, None)


def test_shadow_and_paper_are_permitted_at_stage_1():
    for env in (Environment.SHADOW, Environment.PAPER):
        assert _ledger(environment=env, stage=1).computation_permitted() == (
            True, None)
    assert Environment.MICRO_LIVE in COMPUTATION_PERMITTED_IN


def test_a_permitted_environment_still_confers_no_authority():
    """D7's own words: *"without conferring A4."* Computation being permitted
    is not application being permitted, and the two are separate calls."""
    led = _ledger(environment=Environment.PAPER, stage=1)
    assert led.computation_permitted()[0] is True
    _propose(led)
    assert led.apply("P-1", authority_held="A2", tick=11).applied is False


# ──────────────────────────────────────────────── §25 registration and scoring

class _SpyPredictions:
    def __init__(self):
        self.registered = []

    def register(self, *, prediction_id, instrument, registered_at,
                 horizon_tick):
        self.registered.append(
            (prediction_id, instrument, registered_at, horizon_tick))


def test_every_proposal_is_registered_for_scoring_with_its_horizon():
    """**The half that is exit evidence and that no check reads.** A proposal
    nobody can score is a note, not an adaptation-proposal record."""
    spy = _SpyPredictions()
    led = _ledger(predictions=spy)
    _propose(led, "P-1", tick=10, horizon_tick=40, instrument="BTC-USD")

    assert spy.registered == [("P-1", "BTC-USD", "tick:10", 40)]


def test_a_proposal_without_a_resolvable_horizon_is_refused():
    """Same constraint `PredictionLedger.register` enforces, for the same
    reason: it could never be closed, by anything."""
    led = _ledger()
    with pytest.raises(AdaptiveProposalMisuse, match="horizon"):
        _propose(led, tick=10, horizon_tick=10)
    with pytest.raises(AdaptiveProposalMisuse, match="horizon"):
        _propose(led, tick=10, horizon_tick=None)


def test_due_at_reports_only_proposals_whose_horizon_has_arrived():
    led = _ledger()
    _propose(led, "P-1", tick=1, horizon_tick=20)
    _propose(led, "P-2", tick=1, horizon_tick=50)

    assert [p.proposal_id for p in led.due_at(20)] == ["P-1"]
    assert [p.proposal_id for p in led.due_at(50)] == ["P-1", "P-2"]


# ────────────────────────────────────────────────────────── refusing nonsense

def test_a_proposal_with_no_basis_is_refused():
    """An unexplained parameter change entering the record is the thing this
    module exists to prevent, so it cannot enter through this module."""
    led = _ledger()
    with pytest.raises(AdaptiveProposalMisuse, match="basis"):
        _propose(led, basis="   ")


def test_applying_an_unraised_proposal_raises():
    """A containment decision about something that does not exist would report
    a clean state nobody earned — `lesson_ledger`'s rule, same reasoning."""
    led = _ledger()
    with pytest.raises(AdaptiveProposalMisuse, match="never raised"):
        led.apply("P-nope", authority_held="A2", tick=11)


def test_a_proposal_cannot_be_decided_twice():
    """The first outcome IS the evidence; a second would overwrite it."""
    led = _ledger()
    _propose(led)
    led.apply("P-1", authority_held="A2", tick=11)
    with pytest.raises(AdaptiveProposalMisuse, match="already REFUSED"):
        led.apply("P-1", authority_held=AuthorityClass.A4, tick=12)


def test_one_id_cannot_be_raised_twice():
    led = _ledger()
    _propose(led)
    with pytest.raises(AdaptiveProposalMisuse, match="already raised"):
        _propose(led)


def test_the_proposal_carries_its_before_value_and_delta():
    """A proposal recording only its target is unfalsifiable later — §25
    scoring needs the change it claimed would help, not just the endpoint."""
    led = _ledger()
    p = _propose(led, current_value=2.0, proposed_value=2.4)

    assert p.current_value == 2.0
    assert p.proposed_value == 2.4
    assert p.delta == pytest.approx(0.4)


def test_an_open_proposal_is_never_closed_by_silence():
    """No expiry and no default outcome — the only property that makes the
    open count mean anything. `lesson_ledger`'s rule, deliberately reused."""
    led = _ledger()
    _propose(led)
    assert len(led.open_proposals()) == 1
    assert led.due_at(10_000)[0].state is ProposalState.PROPOSED


# ──────────────────────────────────────────────────────────────── determinism

def test_the_module_reads_no_clock_and_generates_no_ids():
    """Standing rule: never read the wall clock inside a decision path, never
    introduce unseeded randomness. Checked against the source, not assumed."""
    import pathlib
    src = (pathlib.Path(__file__).resolve().parent.parent / "adaptive_apex"
           / "runtime" / "adaptive_proposal.py").read_text(encoding="utf-8")
    for forbidden in ("datetime.now", "time.time", "random.", "uuid"):
        assert forbidden not in src, f"{forbidden} reached a decision path"
