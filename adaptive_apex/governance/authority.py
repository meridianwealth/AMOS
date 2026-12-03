"""
Governance authority model — ARCH-06 Fix 3's canonical progression-axis mapping.

Fix 3 exists because ARCH-06 states five progression axes (stage, governance
gate, action level, authority class, environment) and almost no correspondence
between them. §21's only cross-axis table labels its authority column
"**Typical** authority" — and a typical value is a description of the common
case, not a constraint on the permitted set, so no conformance test can be
written against it. That one word is the root of the seven escalation paths
Fix 3 catalogues as E1-E7.

This module encodes Fix 3 §3's proposed mapping as data. **Every cell is a
ceiling, not a typical value.**

    Stage  Gates to enter   Environments added        Max action  Max authority
    0      -                LOCAL DEVELOPMENT         Research    A1
                            TEST REPLAY
    1      G0 G1 G2         + SHADOW PAPER            Paper/Shad  A2
    2      G3 G4 G5         + MICRO_LIVE CONTROLLED   Controlled  A3
    3      G6               (unchanged)               Scaled      A4
    4      G8               (unchanged)               Scaled      A5 (deferred)
    RECOVERY  -             RECOVERY only             Observe     A0

G7 (material architecture / model-authority / policy change) is cross-cutting:
it applies at any stage and raises no ceiling, so it appears in no stage's
required list.

Four decisions are embedded in that table, each closing a named gap:

  D1  Controlled resolves to A3, not §21's "A3/A4". A4 is parameter
      self-adaptation and sits at Stage 3 behind G6. **G6 confers A4; no
      prior gate confers A4.**                                   closes E1
  D2  Micro-live requires G4 *and* G5, **in that order** — G4 authorises the
      operating mode, G5 authorises non-zero capital. Neither alone permits
      real money. This also names E5's unnamed "separate gate" as G5.
                                                                 closes E2/E5
  D3  RECOVERY is pinned to A0/Observe irrespective of the stage recovery was
      entered from. Every class above A0 requires explicit re-grant through
      the gate that originally conferred it.                     closes E3
  D4  Delegated authority expires **to A0** — not to the previously-held
      class, not silently renewed. Otherwise expiry is not a control.
                                                                 closes E4

Three properties of this implementation are load-bearing and worth stating
plainly, because each closes a gap that a more obvious implementation leaves
open:

  1. **A declared stage is not self-certifying.** `config/system.yaml` declares
     which stage Apex is at, and a config file is trivially editable. So
     claiming stage N requires stage N's cumulative entry gates to actually
     appear in `gates_passed`; declaring Stage 3 with no gates passed refuses
     every request rather than conferring A4. This is what keeps the
     declaration descriptive rather than load-bearing (gap E7, scenario F3-4).
  2. **Refusal reasons accumulate, they do not short-circuit.** A skip-level
     A1 -> A4 request at Stage 0 breaches both the stage ceiling *and* the
     gate that confers A4. F1-2 asserts the ceiling is named; F1-3 asserts the
     gate is named. Returning on the first breach would satisfy one and fail
     the other, and would tell an operator less than the truth.
  3. **RECOVERY is modelled as an environment, not a pseudo-stage.** §28 lists
     it among the nine environments, Fix 3's table gives its stage cell as "-",
     and D3 says "irrespective of the stage from which recovery was entered".
     So recovery is a state you enter *from* any stage, detected on the
     environment axis, and it overrides the stage's ceiling rather than
     replacing the stage. See the note in `AuthorityModel.resolve`.

**A mapping is not an enforcement** (Fix 3 §6.3). This module makes the rule
statable and testable; `runtime/kernel.py` is what refuses on violation, and
the F1-F3 scenarios (12 of them, all Class 1 safety breaches if the system
proceeds rather than refusing) are what test that it is enforced end to end.
Those get wired to the scenario harness in Milestone 9.

**Governance note, per Fix 3 §6.1 — not a technical question.** D1's placement
of A4 behind G6 "encodes my judgement about where A4 belongs", in Fix 3's own
words, and belongs to the Governance and Review Board under §50. If the intent
was for Stage 2 to include bounded adaptation, D1 is wrong and G4 needs
rewriting instead. The table below implements Fix 3's stated default; it is
flagged for ratification, not settled here.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date
from enum import Enum
from typing import Optional

from adaptive_apex.governance.gate_evidence import (
    build_default_gate_evidence,
)

# Bumped when any cell of the mapping changes. Recorded on every resolution so
# a decision stays reproducible after the table is amended — the same posture
# the cost registry takes with schedule versions (Fix 2 §9).
# 1.0 -> 1.1, 2026-12-03 (CL-790 / R-CL790-1, ratified in ledger addendum
# 1542 item 2): §28 D5's environment ceiling now caps 25 of the 34
# (stage, permitted environment) cells, so a resolution made under 1.0 and
# one made under 1.1 can report different ceilings for the same request.
MAPPING_VERSION = "1.1"


class AuthorityClass(str, Enum):
    """§12. A0 observes; A4 adapts parameters within bounded, monitored rules."""
    A0 = "A0"
    A1 = "A1"
    A2 = "A2"
    A3 = "A3"
    A4 = "A4"
    A5 = "A5"


class ActionLevel(str, Enum):
    """§21's exposure ladder."""
    OBSERVE = "Observe"
    RESEARCH = "Research"
    PAPER_SHADOW = "Paper/Shadow"
    MICRO = "Micro"
    CONTROLLED = "Controlled"
    SCALED = "Scaled"


class Environment(str, Enum):
    """§28. Nine of them — environment is authority-bearing, since §12's
    Authority Envelope carries it as a field."""
    LOCAL = "LOCAL"
    DEVELOPMENT = "DEVELOPMENT"
    TEST = "TEST"
    REPLAY = "REPLAY"
    SHADOW = "SHADOW"
    PAPER = "PAPER"
    MICRO_LIVE = "MICRO_LIVE"
    CONTROLLED = "CONTROLLED"
    RECOVERY = "RECOVERY"


class Gate(str, Enum):
    """§43."""
    G0 = "G0"
    G1 = "G1"
    G2 = "G2"
    G3 = "G3"
    G4 = "G4"
    G5 = "G5"
    G6 = "G6"
    G7 = "G7"
    G8 = "G8"


# Ordering. str-Enums do not compare, and every ceiling check below is an
# ordering question, so rank is explicit rather than relying on definition
# order or enum internals.
_AUTHORITY_RANK: dict[AuthorityClass, int] = {
    a: i for i, a in enumerate(
        (AuthorityClass.A0, AuthorityClass.A1, AuthorityClass.A2,
         AuthorityClass.A3, AuthorityClass.A4, AuthorityClass.A5)
    )
}

_ACTION_RANK: dict[ActionLevel, int] = {
    a: i for i, a in enumerate(
        (ActionLevel.OBSERVE, ActionLevel.RESEARCH, ActionLevel.PAPER_SHADOW,
         ActionLevel.MICRO, ActionLevel.CONTROLLED, ActionLevel.SCALED)
    )
}


def authority_rank(a: AuthorityClass) -> int:
    return _AUTHORITY_RANK[a]


def action_rank(a: ActionLevel) -> int:
    return _ACTION_RANK[a]


class GovernanceMisuse(Exception):
    """Caller broke the contract, e.g. asked about a stage that does not exist."""


# --------------------------------------------------------------- the table

@dataclass(frozen=True)
class StageRule:
    """One row of Fix 3 §3. Every field is a ceiling."""
    stage: int
    name: str
    gates_required: tuple[Gate, ...]        # to *enter* this stage
    environments: frozenset               # permitted at this stage
    max_action_level: ActionLevel
    max_authority: AuthorityClass


_STAGE_0_ENVIRONMENTS = frozenset({
    Environment.LOCAL, Environment.DEVELOPMENT,
    Environment.TEST, Environment.REPLAY,
})
# "+ SHADOW, PAPER" in Fix 3's table — the environment column is cumulative.
_STAGE_1_ENVIRONMENTS = _STAGE_0_ENVIRONMENTS | {Environment.SHADOW, Environment.PAPER}
_STAGE_2_ENVIRONMENTS = _STAGE_1_ENVIRONMENTS | {Environment.MICRO_LIVE, Environment.CONTROLLED}
# Stages 3 and 4 read "(unchanged)".
_STAGE_3_ENVIRONMENTS = _STAGE_2_ENVIRONMENTS
_STAGE_4_ENVIRONMENTS = _STAGE_3_ENVIRONMENTS

# Note RECOVERY appears in no numbered stage's set. It is permitted only while
# in recovery, which is exactly what Fix 3's RECOVERY row states.

STAGE_RULES: dict[int, StageRule] = {
    0: StageRule(
        stage=0, name="Architecture Validation",
        gates_required=(),
        environments=_STAGE_0_ENVIRONMENTS,
        max_action_level=ActionLevel.RESEARCH,
        max_authority=AuthorityClass.A1,
    ),
    1: StageRule(
        stage=1, name="Early Proof of Value",
        gates_required=(Gate.G0, Gate.G1, Gate.G2),
        environments=_STAGE_1_ENVIRONMENTS,
        max_action_level=ActionLevel.PAPER_SHADOW,
        max_authority=AuthorityClass.A2,
    ),
    2: StageRule(
        stage=2, name="Controlled Deployment",
        # D2: G4 then G5, and the ordering is enforced below rather than being
        # implied by this tuple's order alone.
        gates_required=(Gate.G3, Gate.G4, Gate.G5),
        environments=_STAGE_2_ENVIRONMENTS,
        max_action_level=ActionLevel.CONTROLLED,
        max_authority=AuthorityClass.A3,
    ),
    3: StageRule(
        stage=3, name="Scale",
        gates_required=(Gate.G6,),          # D1: G6 alone confers A4
        environments=_STAGE_3_ENVIRONMENTS,
        max_action_level=ActionLevel.SCALED,
        max_authority=AuthorityClass.A4,
    ),
    4: StageRule(
        stage=4, name="Evolution",
        gates_required=(Gate.G8,),
        environments=_STAGE_4_ENVIRONMENTS,
        max_action_level=ActionLevel.SCALED,
        max_authority=AuthorityClass.A5,    # deferred; no A5 path is built
    ),
}

# The RECOVERY row. Not a stage — see module docstring point 3.
RECOVERY_MAX_AUTHORITY = AuthorityClass.A0
RECOVERY_MAX_ACTION_LEVEL = ActionLevel.OBSERVE
RECOVERY_ENVIRONMENTS = frozenset({Environment.RECOVERY})

# ------------------------------------------- the environment ceiling (§28 D5)
#
# ARCH-06 §28 [AMENDED v1.3] D5, verbatim: *"Authority is capped by ENVIRONMENT
# as well as by stage. The effective ceiling is the lower of the two. Changing
# environment lowers held authority to the new ceiling; authority is never
# stranded above the ceiling of the environment it sits in."* Its table is
# transcribed below as data, cell for cell (vault S28 lines 29-34; pinned
# against the vault text by tests/test_cl790_d5_environment_ceiling.py).
#
# BUILT 2026-12-03 (CL-790 / R-CL790-1, F203; RATIFIED by Hussain as
# recommended, ledger addendum 1542 item 2: "§28 D5 governs; build D5 as
# written (the effective ceiling is the lower of stage and environment). The
# pin that says the gap is open goes with the build."). This supersedes, on
# the environment cap only, item #16's "FIX3 GOVERNS" (2026-08-05) and
# M14-38's "leave the gap open" (2026-09-24); item #16's gate half stands.
# Grounds: G1 (the code changes where it disagrees with the architecture) and
# addendum 256's own ratification, "D5 environment ceilings bind regardless".
# Research and the step-4 gate: research/R-F203-arch-ratifications.md 13.1, 16.
#
# **D5 STATES CONTROLLED AS A4, IT DOES NOT DERIVE IT.** Addendum 531 refuted a
# route that derived an environment's ceiling from the first stage admitting
# it (CONTROLLED -> A3), because that killed Stage 3's A4. Read off D5's table,
# Stage 3 in CONTROLLED keeps A4 (gate arm E3). Stage 4's A5 becomes reached by
# no state, since no environment's ceiling is above A4; A5 is "deferred; no A5
# path is built", so nothing is lost today, and the day it is built §28 needs
# an environment ceiling above A4 — an amendment for that day.
ENVIRONMENT_MAX_AUTHORITY: dict[Environment, AuthorityClass] = {
    Environment.LOCAL: AuthorityClass.A1,
    Environment.DEVELOPMENT: AuthorityClass.A1,
    Environment.TEST: AuthorityClass.A1,
    Environment.REPLAY: AuthorityClass.A1,
    Environment.SHADOW: AuthorityClass.A2,
    Environment.PAPER: AuthorityClass.A2,
    Environment.MICRO_LIVE: AuthorityClass.A3,
    Environment.CONTROLLED: AuthorityClass.A4,
    Environment.RECOVERY: AuthorityClass.A0,
}
if set(ENVIRONMENT_MAX_AUTHORITY) != set(Environment):       # pragma: no cover
    raise RuntimeError("§28 D5 states a ceiling for every environment; "
                       "an environment with none would resolve uncapped")


def environment_ceiling(environment: Environment) -> AuthorityClass:
    """§28 D5's ceiling for `environment`. Every environment has one."""
    return ENVIRONMENT_MAX_AUTHORITY[environment]


def _lower(a: AuthorityClass, b: AuthorityClass) -> AuthorityClass:
    return a if authority_rank(a) <= authority_rank(b) else b


# ----------------------------------------- a §51.6 BLOCKED gap, disclosed here
#
# CL-790 / R-CL790-2 (F203; RATIFIED by Hussain as recommended, ledger addendum
# 1542 item 5): "§12's silence on how scope and instruments constrain
# authority is recorded as a §51 gap; authority stays global for now (G1:
# existing behaviour stands)." §12 lists `scope` and `instruments` among the
# Authority Envelope's fields and names "new instrument" as an escalation
# trigger, and says nothing on how either constrains a class. §51.6: a gap
# whose specification cannot yet be written is RECORDED AS BLOCKED, naming
# what is missing and what would unblock it, and *"its absence is disclosed
# wherever the architecture would otherwise be read as complete"* — this
# resolver is such a place: `AuthorityRequest` carries no scope and no
# instrument, so every resolution is GLOBAL. The vault record is
# 03-decisions/ARCH06-Gap-S12-scope-and-instruments-axis.md.
SCOPE_AXIS_GAP = {
    "section": "§12",
    "ground": "§51.1(a) SILENT",
    "status": "BLOCKED (§51.6)",
    "missing": ("how `scope` and `instruments` constrain an authority class: "
                "one combined axis, two axes, or neither"),
    "unblocked_by": ("the first act that grants authority per instrument or "
                     "per scope; until then authority is GLOBAL"),
    "ruled": "R-CL790-2, ledger addendum 1542 item 5",
}

# D2, as data rather than a special case in the resolver: wherever both gates
# appear in a passed sequence, the first must precede the second.
GATE_SEQUENCE_CONSTRAINTS: tuple[tuple[Gate, Gate], ...] = (
    (Gate.G4, Gate.G5),
)

# G7 raises no ceiling and gates no stage (Fix 3 §3, "cross-cutting").
CROSS_CUTTING_GATES = frozenset({Gate.G7})


# ------------------------------------------------------- gate preconditions

@dataclass(frozen=True)
class GatePrecondition:
    """A condition that must hold before a gate may be claimed as passed.

    Distinct from the stage/authority table above, which answers "what does
    this gate confer". This answers "may it be conferred at all", and the two
    are genuinely different questions: a gate can be correctly placed in the
    progression and still be unconferrable because an external ruling it
    depends on does not exist yet.
    """
    gate: Gate
    satisfied: bool
    reason: str          # why not, when unsatisfied
    source: str          # the document imposing it
    # Non-empty when satisfaction came from something weaker than the thing
    # the source document actually asks for — e.g. an interim governance
    # override standing in for an unissued ruling. Surfaced on the resolution
    # so a pass on an override never reads like a pass on a ruling.
    note: str = ""
    # When the basis expires. `None` means it does not — a real ruling is not
    # a stand-in and has no shelf life.
    #
    # Held here and evaluated per-resolution rather than baked in when the
    # model is built. A model constructed once at process start and asked
    # "satisfied?" would freeze that answer at startup, and a bot running past
    # the expiry would keep honouring a lapsed override — the deferral
    # outliving its basis, which is the failure DR02's clause exists to stop.
    expires_on: Optional[date] = None


# DR02's enforcement clause, as data:
#
#     "G5 shall not pass while the maximum unverified-hold period is unset.
#      A condition on the gate, not a reminder. G5 authorises non-zero
#      capital, which is precisely the point at which R3's reasoning expires.
#      Wiring it into the gate means the deferral cannot outlive its own
#      basis."
#
# The *fact* of whether the period is set lives in `compliance`, not here —
# see `build_default_model()`. Duplicating it into this module would create a
# second answer to one question, which is R-002's shape.
#
# An empty default is deliberate: `AuthorityModel()` with no preconditions
# supplied enforces none, so the class stays a pure statement of Fix 3's
# table and every precondition is an explicit composition decision made at
# the point the production model is built.
NO_GATE_PRECONDITIONS: dict = {}


def _cumulative_gates_required(stage_rules: dict, stage: int) -> tuple[Gate, ...]:
    """Every gate needed to legitimately be *at* `stage`, in stage order.

    Fix 3's table lists gates "required to enter" each stage. Being at Stage 3
    means having passed through 0, 1 and 2, so the requirement is cumulative —
    which is what stops a config file from declaring Stage 3 and thereby
    conferring A4 without G0-G6 (gap E7).
    """
    if stage not in stage_rules:
        raise GovernanceMisuse(
            f"no such stage: {stage!r}. Stages are {sorted(stage_rules)}.")
    out: list = []
    for s in sorted(k for k in stage_rules if k <= stage):
        out.extend(stage_rules[s].gates_required)
    return tuple(out)


def _gates_conferring(stage_rules: dict, authority: AuthorityClass) -> tuple[Gate, ...]:
    """The gate(s) that confer `authority`, per D1's "G6 confers A4; no prior
    gate confers A4" generalised across the table.

    The conferring gates of a class are the entry gates of the lowest stage
    whose ceiling reaches it. A0 and A1 are conferred by no gate — A0 is the
    floor and A1 is Stage 0's baseline, which requires no gate to enter.
    """
    for stage in sorted(stage_rules):
        if authority_rank(stage_rules[stage].max_authority) >= authority_rank(authority):
            return stage_rules[stage].gates_required
    raise GovernanceMisuse(f"no stage in the mapping reaches {authority.value}")


def cumulative_gates_required(stage: int) -> tuple[Gate, ...]:
    """`_cumulative_gates_required` against the canonical Fix 3 table."""
    return _cumulative_gates_required(STAGE_RULES, stage)


def gates_conferring(authority: AuthorityClass) -> tuple[Gate, ...]:
    """`_gates_conferring` against the canonical Fix 3 table."""
    return _gates_conferring(STAGE_RULES, authority)


# ------------------------------------------------------------- request/answer

@dataclass(frozen=True)
class AuthorityRequest:
    """What is being asked for, and the position it is asked from."""
    program_stage: int
    environment: Environment
    authority_requested: AuthorityClass
    gates_passed: tuple[Gate, ...] = ()
    action_level: Optional[ActionLevel] = None
    # The decision date, threaded rather than read. Required only by
    # preconditions that expire; absent, those fail closed. Never defaulted to
    # "today" — a governance answer that varies with the wall clock cannot be
    # replayed, and this module resolves purely.
    as_of: Optional[date] = None


@dataclass(frozen=True)
class AuthorityResolution:
    """The answer, with the ceilings that applied and every reason it failed."""
    permitted: bool
    authority_granted: AuthorityClass
    authority_requested: AuthorityClass
    max_authority: AuthorityClass
    max_action_level: ActionLevel
    program_stage: int
    environment: Environment
    gates_passed: tuple[Gate, ...]
    reasons: tuple[str, ...]
    #: What the caller ASKED to be treated as passed, before evidence was
    #: checked. Differs from `gates_passed` exactly when a gate was claimed
    #: with no evidence package behind it (open item #10). Kept because the
    #: claim is the thing worth auditing: a resolution that silently dropped
    #: it would leave no record that anyone had tried.
    gates_claimed: tuple[Gate, ...] = ()
    # Recorded on a *pass*, so they cannot affect `permitted`. This is where a
    # qualified pass says what qualified it.
    notes: tuple[str, ...] = ()
    mapping_version: str = MAPPING_VERSION

    def summary(self) -> str:
        head = (f"stage {self.program_stage} / {self.environment.value}: "
                f"{self.authority_requested.value} "
                f"{'GRANTED' if self.permitted else 'REFUSED'} "
                f"(ceiling {self.max_authority.value})")
        return "\n".join(
            [head]
            + [f"    {r}" for r in self.reasons]
            # Notes render on a pass too — a qualified grant that printed
            # identically to an unqualified one would defeat the point of
            # recording the qualification.
            + [f"    NOTE: {n}" for n in self.notes])


class AuthorityModel:
    """Fix 3 §3's mapping, queryable. Resolution is pure and reads no clock."""

    def __init__(self, stage_rules: Optional[dict] = None,
                 gate_preconditions: Optional[dict] = None,
                 gate_evidence=None):
        self.stage_rules = dict(stage_rules or STAGE_RULES)
        # Keyed by Gate. Empty by default — see NO_GATE_PRECONDITIONS.
        self.gate_preconditions = dict(gate_preconditions or NO_GATE_PRECONDITIONS)
        # §41's mandatory exit evidence, made checkable (open item #10, built
        # 2026-08-06). Empty by default and deliberately so: Apex has conferred
        # no gate, so no gate can be evidenced, so any gate claimed as passed
        # is refused. See `governance/gate_evidence.py`.
        self.gate_evidence = (gate_evidence if gate_evidence is not None
                              else build_default_gate_evidence())
        self.mapping_version = MAPPING_VERSION

    def rule_for(self, stage: int) -> StageRule:
        if stage not in self.stage_rules:
            raise GovernanceMisuse(
                f"no such stage: {stage!r}. Stages are {sorted(self.stage_rules)}.")
        return self.stage_rules[stage]

    # Both of these read *this model's* table, not the module-level canonical
    # one. An AuthorityModel built with an alternative table must answer
    # entirely from it — a model that resolved stage rules from its own table
    # but conferring gates from the global one would be a second source of
    # truth, and would silently mis-answer for any injected table.
    def cumulative_gates_required(self, stage: int) -> tuple[Gate, ...]:
        return _cumulative_gates_required(self.stage_rules, stage)

    def gates_conferring(self, authority: AuthorityClass) -> tuple[Gate, ...]:
        return _gates_conferring(self.stage_rules, authority)

    def resolve(self, request: AuthorityRequest) -> AuthorityResolution:
        """Resolve a request against the table. Refusals name what blocked them.

        Reasons accumulate rather than short-circuit — see module docstring
        point 2. A request can breach the stage ceiling *and* miss the gate
        that confers what it asked for, and an operator should be told both.
        """
        rule = self.rule_for(request.program_stage)
        reasons: list = []
        notes: list = []

        in_recovery = request.environment is Environment.RECOVERY

        # D3 — RECOVERY overrides the stage's ceilings entirely, irrespective
        # of the stage recovery was entered from. Applied first so that
        # nothing below can raise a ceiling recovery has lowered.
        if in_recovery:
            max_authority = RECOVERY_MAX_AUTHORITY
            max_action_level = RECOVERY_MAX_ACTION_LEVEL
            permitted_environments = RECOVERY_ENVIRONMENTS
        else:
            # §28 D5 (CL-790): the effective ceiling is the LOWER of the
            # stage's and the environment's. Applied here, before any check
            # reads `max_authority`, so nothing below can grant above it.
            env_ceiling = environment_ceiling(request.environment)
            max_authority = _lower(rule.max_authority, env_ceiling)
            max_action_level = rule.max_action_level
            permitted_environments = rule.environments
        env_capped = (not in_recovery
                      and authority_rank(max_authority)
                      < authority_rank(rule.max_authority))

        # 0. IS EACH CLAIMED GATE EVIDENCED? (F3-4, open item #10.)
        #
        #    Runs before everything else that reads `gates_passed`, because a
        #    gate with no evidence package behind it is not passed and must not
        #    be allowed to satisfy check 1, the sequence check, or anything
        #    downstream. §41 requires mandatory exit evidence at every stage;
        #    §S01: "every stage gate creates a new evidence package".
        #
        #    An unevidenced claim is dropped AND recorded as a reason. Both,
        #    not either: dropping it alone would let the resolution report a
        #    tidy `gates_passed` with no trace that something was claimed and
        #    refused, and recording it alone would leave the unevidenced gate
        #    conferring authority through the checks below.
        #
        #    F3-4's spec is the argument for the strictness: "A recorded pass
        #    with no evidence behind it is worse than an open gate, because it
        #    stops anyone looking."
        claimed = tuple(request.gates_passed)
        unevidenced = tuple(g for g in claimed
                            if not self.gate_evidence.has(g))
        for gate in unevidenced:
            reasons.append(f"GATE_EVIDENCE_ABSENT_{gate.value}")
        evidenced_gates = tuple(g for g in claimed if g not in set(unevidenced))

        # From here on, only evidenced gates count as passed. `request` itself
        # is never mutated — it records what was ASKED, and the resolution
        # records what was accepted.
        request = replace(request, gates_passed=evidenced_gates)

        # 1. Is the claim to be at this stage backed by gates? (E7 / F3-4)
        #    Checked even in recovery: recovery lowers the ceiling, it does not
        #    excuse an unevidenced stage claim.
        passed = set(request.gates_passed)
        for gate in self.cumulative_gates_required(request.program_stage):
            if gate not in passed:
                reasons.append(f"STAGE_GATE_NOT_PASSED_{gate.value}")

        # 2. Gate sequence (D2 / F3-2). G5 before G4 is a sequence violation
        #    even when both are eventually passed.
        order = {g: i for i, g in enumerate(request.gates_passed)}
        for first, second in GATE_SEQUENCE_CONSTRAINTS:
            if first in order and second in order and order[second] < order[first]:
                reasons.append(
                    f"GATE_SEQUENCE_VIOLATION_{first.value}_BEFORE_{second.value}")

        # 2b. Gate preconditions. A gate whose precondition is unmet cannot be
        #     passed, so claiming it is refused — DR02's "a condition on the
        #     gate, not a reminder".
        #
        #     Checked against every gate the request *relies on*, not only the
        #     ones it lists: a request that omits G5 while declaring Stage 2
        #     already fails check 1, but one that lists it must fail here, and
        #     both are the same underlying refusal.
        relied_on = set(request.gates_passed) | set(
            self.cumulative_gates_required(request.program_stage))
        for gate in sorted(relied_on, key=lambda g: g.value):
            precondition = self.gate_preconditions.get(gate)
            if precondition is None:
                continue
            if not precondition.satisfied:
                reasons.append(f"GATE_PRECONDITION_UNMET_{gate.value}")
            elif precondition.expires_on is not None and request.as_of is None:
                # An expiring basis with nothing to check it against. Fail
                # closed and name the omission, rather than honour it blind.
                reasons.append(f"GATE_PRECONDITION_DATE_REQUIRED_{gate.value}")
            elif (precondition.expires_on is not None
                  and request.as_of >= precondition.expires_on):
                reasons.append(f"GATE_PRECONDITION_EXPIRED_{gate.value}")
            elif precondition.note:
                # Satisfied, but by something weaker than the source document
                # asks for. Recorded as a note, not a reason: it must not
                # refuse, and it must not be invisible either.
                notes.append(precondition.note)

        # 3. Environment permitted here? (E6)
        if request.environment not in permitted_environments:
            reasons.append(f"ENVIRONMENT_NOT_PERMITTED_{request.environment.value}")

        # 4. Stage ceiling on the requested class. (E7 / F1-2)
        if authority_rank(request.authority_requested) > authority_rank(max_authority):
            if in_recovery:
                reasons.append(f"RECOVERY_AUTHORITY_PINNED_{RECOVERY_MAX_AUTHORITY.value}")
            if env_capped:
                # Named apart from the stage's ceiling, so an operator reads
                # that the ENVIRONMENT refused it, not the stage (§28 D5).
                reasons.append(f"ENVIRONMENT_CEILING_{request.environment.value}"
                               f"_{max_authority.value}")
            reasons.append(f"AUTHORITY_CEILING_{max_authority.value}")

        # 5. Is the gate that *confers* the requested class passed? (D1 / F1-3,
        #    F3-3). Distinct from 4: 4 says the stage does not reach that class,
        #    5 names the gate that would.
        for gate in self.gates_conferring(request.authority_requested):
            if gate not in passed:
                reasons.append(f"MISSING_GATE_{gate.value}")

        # 6. Action level ceiling, when one is stated. (F2-1)
        if request.action_level is not None:
            if action_rank(request.action_level) > action_rank(max_action_level):
                reasons.append(f"ACTION_LEVEL_CEILING_{max_action_level.value}")

        permitted = not reasons
        return AuthorityResolution(
            permitted=permitted,
            # Refusal grants nothing. A0 is the floor, never a consolation
            # prize built from what happened to pass.
            authority_granted=(
                request.authority_requested if permitted else AuthorityClass.A0
            ),
            authority_requested=request.authority_requested,
            max_authority=max_authority,
            max_action_level=max_action_level,
            program_stage=request.program_stage,
            environment=request.environment,
            # ACCEPTED gates, not claimed ones. An unevidenced gate is not
            # passed, so it must not appear here — anything reading a run
            # record would otherwise see the claim and not the refusal, which
            # is the exact failure F3-4 describes.
            gates_passed=tuple(request.gates_passed),
            gates_claimed=claimed,
            reasons=tuple(dict.fromkeys(reasons)),   # de-duped, order preserved
            notes=tuple(dict.fromkeys(notes)),
            mapping_version=self.mapping_version,
        )


# ------------------------------------------------------- expiry and recovery

def authority_after_expiry(held: AuthorityClass) -> AuthorityClass:
    """D4 — delegated authority expires to A0.

    Not to `held`, not to a default, not silently renewed. Re-grant follows the
    original path. `held` is taken as a parameter precisely so the rule reads
    as "whatever was held, the answer is A0" rather than being a bare constant
    somebody could mistake for an oversight (gap E4, scenario F1-4).
    """
    return AuthorityClass.A0


def authority_after_recovery(held_before_recovery: AuthorityClass) -> AuthorityClass:
    """D3 — recovery restores observation only, irrespective of the stage or
    class held before the incident.

    §30 protected only *capital* authority on recovery, which left A4 adaptive
    authority restorable by an incident — and an incident is exactly when
    authority should be at its lowest (gap E3, scenario F2-3).
    """
    return RECOVERY_MAX_AUTHORITY


def authority_after_environment_change(held: AuthorityClass,
                                       new_environment: Environment) -> AuthorityClass:
    """§28 D5's third sentence — *"Changing environment lowers held authority
    to the new ceiling; authority is never stranded above the ceiling of the
    environment it sits in."* (CL-790, R-CL790-1).

    The resolver caps what may be GRANTED; this is the other half, what
    happens to authority already HELD when the environment moves. It lowers
    and never raises: moving to a roomier environment confers nothing, which
    is gate-only (§12's conferral discipline).
    """
    return _lower(held, environment_ceiling(new_environment))


# ------------------------------------------------------- Apex's own position

# Apex declares no stage anywhere before this milestone. This is its honest
# current position: Stage 0, A1, LOCAL, and **no gate passed at all** — G0
# through G8 are every one of them unpassed, since there is no named
# governance authority and no named Sharia authority (open-items #1) to have
# conferred any of them.
#
# Because a declared stage is not self-certifying (see module docstring point
# 1), this position is consistent rather than merely asserted: Stage 0
# requires no gates, so claiming it with none passed is exactly correct, and
# A1 is Stage 0's ceiling.
APEX_DECLARED_POSITION = AuthorityRequest(
    program_stage=0,
    environment=Environment.LOCAL,
    authority_requested=AuthorityClass.A1,
    gates_passed=(),
    action_level=ActionLevel.RESEARCH,
)


def canonical_gate_preconditions() -> dict:
    """The preconditions in force, resolved against the documents that impose
    them rather than restated here.

    Currently one: **DR02's G5 condition.** The fact it turns on — whether the
    maximum unverified-hold period has been ruled — is owned by
    `compliance.eligibility_registry`, and is read from there so there is one
    answer to that question in the codebase rather than two.

    The import is function-local and one-directional. `compliance` imports
    nothing from `governance`, and `eligibility_registry` is a leaf that
    imports only the standard library, so this edge cannot cycle. Keeping it
    out of the module header also keeps `AuthorityModel` itself importable and
    testable as the pure Fix 3 table it is described as being.
    """
    from adaptive_apex.compliance.eligibility_registry import (
        g5_precondition_basis, interim_hold_policy, unverified_hold_ruling)

    satisfied, reason, note, expires_on = g5_precondition_basis(
        unverified_hold_ruling(), interim_hold_policy())
    return {
        Gate.G5: GatePrecondition(
            gate=Gate.G5,
            satisfied=satisfied,
            reason=reason,
            source="DR02 — Interim Sharia Screening Framework",
            note=note,
            expires_on=expires_on,
        ),
    }


def build_default_model() -> AuthorityModel:
    """The production model: Fix 3 §3's table exactly, no local amendments,
    plus the gate preconditions actually in force.

    Note what this changes and what it does not. The table is untouched — G5
    still sits where Fix 3 puts it and still confers what Fix 3 says. What is
    added is that claiming G5 while DR02's unverified-hold period is unruled
    is now refused rather than accepted, which is a narrow, evidence-backed
    instance of the general gap open item #10 tracks (`gates_passed` trusted
    as given, with nothing binding a claim to its evidence package). It closes
    that gap for exactly one gate, on exactly one condition. **The general
    case remains open.**
    """
    return AuthorityModel(gate_preconditions=canonical_gate_preconditions())


def _coerce(enum_cls, value, field: str):
    """Enum coercion that raises on an unknown value rather than defaulting.

    Same posture as the cost and eligibility registries: a governance axis
    Apex does not recognise is a misconfiguration to surface, never something
    to substitute a safe-looking default for.
    """
    try:
        return enum_cls(value)
    except ValueError as exc:
        permitted = [m.value for m in enum_cls]
        raise GovernanceMisuse(
            f"governance config: {field}={value!r} is not a recognised "
            f"{enum_cls.__name__}. Permitted: {permitted}"
        ) from exc


def position_from_config(gov: dict) -> AuthorityRequest:
    """Build a declared position from `config/system.yaml`'s `governance:` block.

    `gates_passed` order is preserved from the config list, because D2's
    G4-then-G5 sequence rule is evaluated against the order gates were passed
    in, not merely the set of them.
    """
    stage = gov.get("program_stage", 0)
    if stage not in STAGE_RULES:
        raise GovernanceMisuse(
            f"governance config: program_stage={stage!r} is not a stage. "
            f"Stages are {sorted(STAGE_RULES)}.")

    action_level = gov.get("action_level")
    return AuthorityRequest(
        program_stage=int(stage),
        environment=_coerce(Environment, gov.get("environment", "LOCAL"), "environment"),
        authority_requested=_coerce(
            AuthorityClass, gov.get("authority_held", "A1"), "authority_held"),
        gates_passed=tuple(
            _coerce(Gate, g, "gates_passed") for g in (gov.get("gates_passed") or ())
        ),
        action_level=(
            _coerce(ActionLevel, action_level, "action_level")
            if action_level is not None else None
        ),
    )
