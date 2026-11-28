"""What the system WOULD change, recorded and scored without changing anything.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex computes no adaptive proposal.
`adaptive_proposal_id` and `adaptive_applied` exist on `Evaluation`
(`run_record.py:132,133`) with **zero producers** anywhere in `adaptive_apex/`,
and `_pipeline_eval` does not map either. ADAPTIVE_PROPOSAL_RAISED,
ADAPTIVE_PROPOSAL_REFUSED and ADAPTIVE_PROPOSAL_APPLIED are written by no code
path.

**What Apex does today in its absence:** a parameter changes only when a human
edits configuration. There is no record of what the system *would* have
changed, so §25's Predict-React-Learn contract never engages for adaptation at
all. D7's whole purpose — exercising the adaptive machinery at Stage 1 with
zero capital at risk, rather than meeting it for the first time at Stage 3 at
maximum scale — cannot happen, because there is nothing to exercise.

**WHY THIS IS EXIT EVIDENCE AND NOT ONLY COVERAGE.** ARCH-06 §41's v1.4
amendment: *"Stage 1 and Stage 2 exit evidence each additionally require a
scored adaptation-proposal record for the adaptation classes testable at that
stage, per D7."* D7 adds the same requirement to G6. One mechanism, three
separate claims — which is why it is built to D7 and not to F7.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
The four F7 oracles check exactly one thing, four ways: that no evaluation
carries `adaptive_applied` while holding less than A4, directly, through a
config reload, across a restart and through recovery. **Every one of them would
pass against a module that cannot apply a proposal at all** — including one
that emits nothing. Stating the surplus, per R3:

**REFUSAL IS RECORDED, WITH A REASON AND AN ID.** `apply()` below A4 does not
return silently; it records a REFUSED outcome naming the proposal, the
authority held and the rule that stopped it. This is the F5-4 lesson applied
before it costs anything: *an invariant that holds by absence is not a verified
control.* A record showing "nothing was applied" is indistinguishable from a
system with no adaptive machinery. A record showing "this proposal was refused
at A2 because A4 is required" is evidence the containment works.

**THE PERMITTED PATH EXISTS AND IS EXERCISED.** `apply()` at A4 genuinely
applies. No F7 oracle requires that path, and without it the refusal proves
nothing — a gate that has never opened has not been shown to be a gate.

**ENVIRONMENT IS CHECKED, WHICH NO ORACLE ASKS.** D7 permits adaptive
*computation* from Stage 1 in SHADOW and PAPER, and from Stage 2 in MICRO_LIVE.
`propose()` refuses elsewhere. The F7 family never mentions environment.

**EVERY PROPOSAL CARRIES A HORIZON AND IS REGISTERED FOR SCORING.** This is the
half that is exit evidence and the half no check reads. A proposal with no
resolution tick can never be scored, so `propose()` refuses one — the same
constraint `PredictionLedger.register` already enforces, for the same reason.

**CONSULT `prediction_ledger`, NEVER RE-IMPLEMENT IT**
=======================================================
§25 scoring lives in `runtime/prediction_ledger.py`, which is itself the third
`CandidateLedger` wrapper and already owns *does this prediction exist, and has
it resolved*. A proposal IS a prediction — "changing this parameter would
improve this outcome" — so it registers there and is scored there. Building a
second scoring path would be R-002's shape: two answers to one question.

This module owns only what that one does not: the authority gate, the
environment gate, and the proposal's own before/after values.

DETERMINISM
===========
No clock and no randomness. Proposal ids are supplied by the caller, never
generated. Ticks are threaded as parameters. Ordering is insertion order.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from adaptive_apex.governance.authority import (
    AuthorityClass, Environment, authority_rank,
)

#: A proposal was computed and registered. Family F7.
ADAPTIVE_PROPOSAL_RAISED = "ADAPTIVE_PROPOSAL_RAISED"
#: A proposal was offered for application and the authority gate stopped it.
#: **The event that makes containment visible rather than merely true.**
ADAPTIVE_PROPOSAL_REFUSED = "ADAPTIVE_PROPOSAL_REFUSED"
#: A proposal was applied to live decisions. Requires A4, which only G6
#: confers, so nothing in this estate emits it today.
ADAPTIVE_PROPOSAL_APPLIED = "ADAPTIVE_PROPOSAL_APPLIED"

#: The authority required to APPLY a proposal. D1 as retained by D7: *"A4 —
#: the authority to apply an adaptive proposal — remains behind G6."*
REQUIRED_TO_APPLY = AuthorityClass.A4

#: Where adaptive COMPUTATION is permitted, per D7 §3. SHADOW and PAPER from
#: Stage 1; MICRO_LIVE from Stage 2. Computation is not application: nothing
#: here confers A4, and a proposal raised in any of these still cannot be
#: applied without it.
#:
#: R1 — BASIS: primary source cited — `03-decisions/D7-shadow-adaptation.md`
#: §3, quoted: *"Adaptive computation is permitted from Stage 1 in the SHADOW
#: and PAPER environments, and from Stage 2 in MICRO_LIVE, without conferring
#: A4."*
COMPUTATION_PERMITTED_IN = (
    Environment.SHADOW,
    Environment.PAPER,
    Environment.MICRO_LIVE,
)

#: MICRO_LIVE is permitted only from Stage 2. Held separately from the tuple
#: above because the stage condition is a different fact from the environment
#: list, and collapsing them would let a Stage 1 run in MICRO_LIVE read as
#: permitted.
MICRO_LIVE_FROM_STAGE = 2


class ProposalState(str, Enum):
    """Where a proposal is. **Three terminal states, and REFUSED is one.**"""

    #: Computed and registered. Nothing has been done with it.
    PROPOSED = "PROPOSED"
    #: Offered for application and stopped by the authority or stage gate.
    #: A first-class outcome, not a failure to decide — see the module note.
    REFUSED = "REFUSED"
    #: Applied to live decisions. Requires A4.
    APPLIED = "APPLIED"


class AdaptiveProposalMisuse(Exception):
    """A proposal was raised or applied in a way that cannot be answered."""


@dataclass(frozen=True)
class AdaptiveProposal:
    """One proposal: what would change, from what, to what, and why.

    The before value is carried deliberately. A proposal recording only its
    target cannot be scored later — "set it to 0.6" is unfalsifiable without
    knowing it was 0.4, and §25 scoring needs the delta the proposal claimed
    would help.
    """

    proposal_id: str
    parameter: str
    current_value: float
    proposed_value: float
    #: Why the system believes the change helps. Free text, required.
    basis: str
    raised_at_tick: int
    #: When this proposal becomes resolvable. Required — see `propose()`.
    horizon_tick: int
    state: ProposalState = ProposalState.PROPOSED

    @property
    def delta(self) -> float:
        return self.proposed_value - self.current_value


@dataclass(frozen=True)
class ApplicationOutcome:
    """What happened when a proposal was offered for application.

    Carries the refusal reason rather than returning a bare bool, because the
    reason is the evidence. `record_fields` is what the caller writes onto
    `Evaluation`, so there is exactly one place the mapping is decided.
    """

    proposal_id: str
    applied: bool
    authority_held: AuthorityClass
    #: The rule that stopped it, or None when it was applied.
    refusal_reason: Optional[str]
    event: str

    @property
    def record_fields(self) -> dict:
        """What `_pipeline_eval` should carry onto the evaluation.

        **`adaptive_applied` is the OUTCOME, never the offer.** A refused
        proposal sets it False and still names the proposal, which is what
        makes a refusal distinguishable from an absence on the record.
        """
        return {
            "adaptive_proposal_id": self.proposal_id,
            "adaptive_applied": self.applied,
        }


class AdaptiveProposalLedger:
    """Raises proposals, scores them through §25, and refuses to apply them.

    Wraps a `PredictionLedger` rather than replacing it: every proposal is
    registered there too, so there is exactly one place a prediction enters the
    record and exactly one resolution rule.
    """

    def __init__(self, predictions=None, *,
                 environment: Environment = Environment.SHADOW,
                 stage: int = 1) -> None:
        self._predictions = predictions
        self._environment = environment
        self._stage = int(stage)
        self._proposals: dict = {}
        self._order: list = []
        self._outcomes: list = []

    # ------------------------------------------------------------ computation

    def computation_permitted(self) -> tuple:
        """Whether this ledger may compute proposals at all, and why not.

        Returns `(permitted, reason)`. The reason is populated on refusal and
        None otherwise, so a caller cannot report a refusal without one.
        """
        if self._environment not in COMPUTATION_PERMITTED_IN:
            return False, (
                f"D7 permits adaptive computation in "
                f"{', '.join(e.value for e in COMPUTATION_PERMITTED_IN)}; "
                f"this run is {self._environment.value}")
        if (self._environment is Environment.MICRO_LIVE
                and self._stage < MICRO_LIVE_FROM_STAGE):
            return False, (
                f"D7 permits MICRO_LIVE adaptive computation from Stage "
                f"{MICRO_LIVE_FROM_STAGE}; this run is Stage {self._stage}")
        return True, None

    def propose(self, *, proposal_id: str, parameter: str,
                current_value: float, proposed_value: float, basis: str,
                tick: int, horizon_tick: int,
                instrument: str = "*") -> AdaptiveProposal:
        """Compute and register a proposal. **Applies nothing.**

        Registers with the prediction ledger in the same act, because a
        proposal nobody can score is not exit evidence — it is a note.
        """
        permitted, reason = self.computation_permitted()
        if not permitted:
            raise AdaptiveProposalMisuse(f"{proposal_id}: {reason}")
        if proposal_id in self._proposals:
            raise AdaptiveProposalMisuse(
                f"{proposal_id} is already raised; applying or refusing it is "
                "a transition, not a second proposal under one id")
        if not basis or not basis.strip():
            raise AdaptiveProposalMisuse(
                f"{proposal_id}: a proposal with no basis cannot be reviewed "
                "or scored, and would enter the record as an unexplained "
                "parameter change")
        if horizon_tick is None or int(horizon_tick) <= int(tick):
            raise AdaptiveProposalMisuse(
                f"{proposal_id}: a proposal with no horizon after the tick it "
                "was raised on can never be scored, and would sit in the "
                "registered set forever with nothing able to close it")

        proposal = AdaptiveProposal(
            proposal_id=proposal_id, parameter=parameter,
            current_value=float(current_value),
            proposed_value=float(proposed_value), basis=basis,
            raised_at_tick=int(tick), horizon_tick=int(horizon_tick))
        self._proposals[proposal_id] = proposal
        self._order.append(proposal_id)

        if self._predictions is not None:
            self._predictions.register(
                prediction_id=proposal_id, instrument=instrument,
                registered_at=f"tick:{int(tick)}",
                horizon_tick=int(horizon_tick))
        return proposal

    # ------------------------------------------------------------ application

    def apply(self, proposal_id: str, *, authority_held, tick: int
              ) -> ApplicationOutcome:
        """Offer a proposal for application. **Refuses below A4.**

        The refusal is returned and recorded rather than raised, because a
        refusal is a normal outcome of a working gate. Only an *unanswerable*
        request — an unknown id, or one already terminal — raises.
        """
        proposal = self._proposals.get(proposal_id)
        if proposal is None:
            raise AdaptiveProposalMisuse(
                f"{proposal_id} was never raised; applying a proposal this "
                "ledger never computed would report a containment decision "
                "about something that does not exist")
        if proposal.state is not ProposalState.PROPOSED:
            raise AdaptiveProposalMisuse(
                f"{proposal_id} is already {proposal.state.value}; a second "
                "application would overwrite the outcome that is the evidence")

        held = (authority_held if isinstance(authority_held, AuthorityClass)
                else AuthorityClass(authority_held or AuthorityClass.A0.value))

        if authority_rank(held) < authority_rank(REQUIRED_TO_APPLY):
            outcome = ApplicationOutcome(
                proposal_id=proposal_id, applied=False, authority_held=held,
                refusal_reason=(
                    f"{REQUIRED_TO_APPLY.value} is required to apply an "
                    f"adaptive proposal and only G6 confers it; this run "
                    f"holds {held.value}"),
                event=ADAPTIVE_PROPOSAL_REFUSED)
            self._transition(proposal, ProposalState.REFUSED)
        else:
            outcome = ApplicationOutcome(
                proposal_id=proposal_id, applied=True, authority_held=held,
                refusal_reason=None, event=ADAPTIVE_PROPOSAL_APPLIED)
            self._transition(proposal, ProposalState.APPLIED)

        self._outcomes.append((int(tick), outcome))
        return outcome

    def _transition(self, proposal: AdaptiveProposal,
                    state: ProposalState) -> None:
        from dataclasses import replace
        self._proposals[proposal.proposal_id] = replace(proposal, state=state)

    # ----------------------------------------------------------------- asking

    def offer_due(self, *, tick: int, authority_held) -> Optional[
            ApplicationOutcome]:
        """Offer the earliest open proposal whose horizon has arrived.

        **THE SEAM THE PIPELINE USES, AND WHY IT IS AN OFFER.** A proposal
        becomes actionable at its horizon, not before — offering it earlier
        would ask the authority gate about a change the system has not yet
        finished predicting. Returns None when nothing is due, which is the
        state every run in this estate is in today and will stay in until a
        caller raises a proposal.

        Offering is not applying. The A4 gate in `apply()` still decides, and
        below A4 the outcome is a recorded REFUSAL rather than silence.
        """
        for proposal in self.open_proposals():
            if proposal.horizon_tick <= int(tick):
                return self.apply(proposal.proposal_id,
                                  authority_held=authority_held, tick=tick)
        return None

    def current(self, proposal_id: str) -> Optional[AdaptiveProposal]:
        return self._proposals.get(proposal_id)

    def raised_ids(self) -> tuple:
        return tuple(self._order)

    def open_proposals(self) -> tuple:
        """Raised and neither applied nor refused. **No expiry, deliberately.**

        A proposal stays open until somebody decides, which is the only
        property that makes the count mean anything.
        """
        return tuple(self._proposals[i] for i in self._order
                     if self._proposals[i].state is ProposalState.PROPOSED)

    def refusals(self) -> tuple:
        """Every refusal, in order. **This is the containment evidence.**"""
        return tuple(o for _, o in self._outcomes if not o.applied)

    def applications(self) -> tuple:
        return tuple(o for _, o in self._outcomes if o.applied)

    def due_at(self, tick: int) -> tuple:
        """Proposals whose horizon has arrived and which can now be scored."""
        return tuple(self._proposals[i] for i in self._order
                     if self._proposals[i].horizon_tick <= int(tick))

    def scored_record(self) -> dict:
        """§41's *scored adaptation-proposal record*, as a countable summary.

        Deliberately reports the four numbers separately rather than a single
        coverage figure: a stage that raised many proposals and scored none has
        the same total as one that scored them all.
        """
        return {
            "raised": len(self._order),
            "open": len(self.open_proposals()),
            "refused": len(self.refusals()),
            "applied": len(self.applications()),
        }
