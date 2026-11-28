r"""`X16 M14-38` — the deferred table-vs-S51 choice is SETTLED, and the answer is
that **the TABLE ROUTE CANNOT WORK.** Proof, so nobody builds it again.

THE ROW, AND WHAT WAS DEFERRED
==============================
*"Environment authority ceiling is a mapping with no enforcement: Stage 1 in
LOCAL grants A2 where the oracle caps A1."* Ruled 2026-09-24 to **"leave the gap
open"**, with one thing deferred: *"the table-vs-S51 choice is taken before
Stage-1 exit, not now."* Stage-1 exit is the current milestone, so it came due.

THE TABLE ROUTE, AND WHY IT LOOKED RIGHT
=========================================
Fix 3 §3's environment column is CUMULATIVE — *"+ SHADOW, PAPER"* — and
`_STAGE_1_ENVIRONMENTS` encodes that by union, so each environment is admitted
at exactly one stage. The obvious derivation is therefore
*environment ceiling = the ceiling of the stage that first admits it*:

      LOCAL DEVELOPMENT TEST REPLAY   first admitted stage 0   ->  A1
      SHADOW PAPER                    first admitted stage 1   ->  A2
      MICRO_LIVE CONTROLLED           first admitted stage 2   ->  A3
      RECOVERY                        no numbered stage        ->  A0

It is total (all eight numbered-stage environments have exactly one first
stage), it needs no amendment, and **it produces the row's done-when exactly**:
`min(stage 1 = A2, LOCAL = A1)` is A1.

**IT WAS BUILT, AND THE SUITE REFUTED IT.**
`test_g5_unverified_hold.py::test_stages_2_and_3_are_unblocked_under_the_interim
_override[3-CONTROLLED-A4-Scaled]` failed, and the reason generalises.

WHY IT CANNOT WORK — THE TABLE'S OWN STAGES 3 AND 4
====================================================
**Stages 3 and 4 add NO environments.** The table reads *"(unchanged)"* and the
code encodes it: `_STAGE_3_ENVIRONMENTS = _STAGE_2_ENVIRONMENTS`,
`_STAGE_4_ENVIRONMENTS = _STAGE_3_ENVIRONMENTS`.

So the highest environment ceiling available anywhere under the derivation is
**A3**, from the Stage-2 environments. Stage 3 grants A4 and Stage 4 grants A5 —
and under the derivation **both become unreachable in every environment.** The
derivation does not tighten a loose ceiling; it kills the two highest ones.

**That is the settled answer: the table CANNOT express an environment ceiling,
because its own later rows need ceilings no environment carries.** An amendment
is required where a table is silent; here the table is not silent, it is
INCOMPATIBLE — and that is a stronger result than silence, because it rules the
cheap route out rather than leaving it untried.

WHAT FOLLOWS
=============
**`S51`, the architecture amendment route, is the only remaining one**, and that
is a governance act: it must state each environment's ceiling as its own fact
rather than deriving one, and it must say what Stage 3 and Stage 4 operate in if
their environments cap below their stages. **The 2026-09-24 ruling to "leave the
gap open" therefore STANDS, and is now evidenced rather than merely deferred.**

This file holds the proof. It asserts the refutation, not the fix — so a future
session reaching for the obvious derivation finds out here, in seconds, instead
of by breaking the authority model.
"""
from __future__ import annotations

import pytest

from adaptive_apex.governance.authority import (
    STAGE_RULES,
    AuthorityClass,
    Environment,
    authority_rank,
)


def _first_admitting_stage(env: Environment):
    for stage in sorted(STAGE_RULES):
        if env in STAGE_RULES[stage].environments:
            return stage
    return None


def _table_route_ceiling(env: Environment) -> AuthorityClass:
    """The derivation under test: the ceiling of the first stage admitting it."""
    stage = _first_admitting_stage(env)
    assert stage is not None, env
    return STAGE_RULES[stage].max_authority


# ------------------------------------------- the derivation IS well-formed

def test_every_numbered_stage_environment_has_exactly_ONE_first_stage():
    """The derivation is total and unambiguous — which is why it was tempting.
    Its failure is not a hole in the mapping."""
    for env in Environment:
        if env is Environment.RECOVERY:
            assert _first_admitting_stage(env) is None, (
                "RECOVERY must appear in no numbered stage; Fix 3 models it as "
                "an environment that overrides, not a stage")
            continue
        assert _first_admitting_stage(env) is not None, env


def test_the_derivation_WOULD_give_the_rows_done_when_for_LOCAL():
    """`min(stage 1, LOCAL)` is A1, exactly as the row asks. The route is not
    refuted by failing the row — it is refuted by what it costs elsewhere."""
    assert _table_route_ceiling(Environment.LOCAL) is AuthorityClass.A1
    assert STAGE_RULES[1].max_authority is AuthorityClass.A2


# ------------------------------------------- and it kills A4 and A5

def test_stages_3_and_4_add_NO_environments_which_is_the_whole_problem():
    assert STAGE_RULES[3].environments == STAGE_RULES[2].environments
    assert STAGE_RULES[4].environments == STAGE_RULES[3].environments


def test_the_highest_environment_ceiling_anywhere_is_only_A3():
    best = max((_table_route_ceiling(e) for e in Environment
                if e is not Environment.RECOVERY), key=authority_rank)
    assert best is AuthorityClass.A3, (
        f"the derivation's ceiling is now {best.value}; if the table has gained "
        "a higher environment this refutation must be re-measured")


@pytest.mark.parametrize("stage", [3, 4])
def test_the_table_route_makes_the_stages_OWN_ceiling_unreachable(stage):
    """**The refutation.** Under the derivation, no environment that stage 3 or
    4 permits carries a ceiling as high as the stage's own, so A4 and A5 become
    dead — the derivation does not tighten a loose ceiling, it removes two."""
    stage_ceiling = STAGE_RULES[stage].max_authority
    reachable = [e for e in STAGE_RULES[stage].environments
                 if authority_rank(_table_route_ceiling(e))
                 >= authority_rank(stage_ceiling)]
    assert not reachable, (
        f"stage {stage}'s {stage_ceiling.value} would be reachable in "
        f"{[e.value for e in reachable]}, so the refutation no longer holds "
        "and the table route must be re-evaluated")


def test_A4_and_A5_exist_in_the_vocabulary_so_killing_them_is_a_real_loss():
    """If these were unused names the refutation would be academic. They are
    the ceilings of two declared stages."""
    assert STAGE_RULES[3].max_authority is AuthorityClass.A4
    assert STAGE_RULES[4].max_authority is AuthorityClass.A5


# ------------------------------------------- the gap stays open, on purpose

def test_the_environment_ceiling_is_NOT_enforced_and_that_is_the_RULING():
    """**The 2026-09-24 ruling stands: leave the gap open.** Stage-1-in-LOCAL
    still resolves the stage's A2, which is the known gap, and closing it needs
    `S51` rather than a derivation.

    This asserts the gap EXISTS. If it is ever closed, this test should fail and
    be retired deliberately — with the amendment cited, which is the thing the
    derivation could not supply.
    """
    import inspect

    from adaptive_apex.governance import authority as mod
    src = inspect.getsource(mod.AuthorityModel.resolve)
    assert "environment_ceiling" not in src, (
        "an environment ceiling is being enforced in resolve(); if that is "
        "deliberate it needs the S51 amendment that says what stages 3 and 4 "
        "operate in, and this test retired with that citation")

    m = mod.build_default_model()
    r = m.resolve(mod.AuthorityRequest(
        program_stage=1, environment=Environment.LOCAL,
        authority_requested=AuthorityClass.A2,
        gates_passed=(mod.Gate.G0, mod.Gate.G1, mod.Gate.G2),
        action_level=mod.ActionLevel.PAPER_SHADOW))
    assert r.max_authority is AuthorityClass.A2, (
        "Stage-1-in-LOCAL no longer reports the stage ceiling, so the gap has "
        "moved; re-read X16 before changing this")
