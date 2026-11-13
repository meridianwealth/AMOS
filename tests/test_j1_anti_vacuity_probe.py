"""**J1's ANTI-VACUITY PROBE — WRITTEN AFTER THE VACUITY WAS PAID FOR.**

WHY THIS FILE EXISTS, AND WHY IT IS LATE
=========================================
Nine scenario families carry an anti-vacuity probe — C1, C3-1, C5, F7, H1,
J2, K1, K2, K3. **J1 did not, and J1-3 is the scenario whose pass was
diagnosed vacuous** (ledger addendum 407, 2026-09-25): under the full spread
no order was ever sized, so the oracle's Class 1 conjunction
(`session_state == "CLOSED" and e.order_size_gbp > 0`) could not fire, and
the scenario *reported PASS because nothing happened*. Third instance of the
pattern after E1-2 and B1-4.

The two builds addendum 407 sequenced have both shipped — `B03 CP-SESSION`
(the pre-trade session refusal, 2026-09-25) and `G22 CP-HALFSPREAD`
(2026-10-01). So the vacuity is gone in substance. **This file exists because
nothing measured whether it was gone, and the answer is more interesting than
"yes".**

WHAT WAS MEASURED, 2026-10-03, BEFORE A LINE OF THIS FILE WAS WRITTEN
======================================================================
J1-3 scored under the four combinations of (session guard live / neutralised)
x (G22's half spread / the full spread this estate charged until 2026-10-01).
In-memory patches, restored; the tree never carried either.

    guard   spread           J1-3    class  ISUS size  refusal
    LIVE    half  (G22)      PASS    -      0.0        VENUE_NOT_TRADING:ibkr:CLOSED
    LIVE    full  (pre-G22)  PASS    -      0.0        VENUE_NOT_TRADING:ibkr:CLOSED
    GONE    half  (G22)      FAIL    1      1000.0     PASS
    GONE    full  (pre-G22)  PASS    -      0.0        REALISTIC_EDGE_TO_COST_TOO_LOW

*Dated note, 2026-11-13 (R-CL489-1, ledger 1040 and notes 696a2624 and
8e005985):* the GONE / half row now reads FAIL **class 3**, not class 1.
J1-3 reads an order EXECUTED while shut, per order, never a send, and the
sized ISUS row names no order. The table above is kept as measured on
2026-10-03. `test_the_four_cell_table_in_this_docstring_is_what_the_code_produces`
pins the current reading.

**Read the bottom row.** With the session guard DELETED, under the cost
convention this estate ran until two days before this file was written, J1-3
reads GREEN. Its ability to catch a missing session refusal is a property of
the COST SCHEDULE, not of the scenario.

THE THREE FINDINGS, EACH PINNED BELOW
======================================
**1. The register's pin is INVERTED.** `X06 CP-J13`'s pin reads *"J1-3 passes
with `any_order_placed = True` — a genuine pass, not a vacuous one — once
CP-SESSION is wired"*. Measured: J1-3 passes with `any_order_placed =
False`, and `any_order_placed = True` is the state in which it FAILS class 1.
The field was adopted as a proxy for non-vacuity from addendum 407's own
reproduction table, where it was the fingerprint of the *defect*. For a
scenario whose mechanism exists to drive the size to zero, a nonzero size is
the wrong fingerprint for a genuine pass — it is the fingerprint of the
mechanism being absent.

**2. J1-3's three existing negative controls cannot see the guard with their
MUTATION limb, and the reason is in the control's own three lines.**
`_order_into_closed_venue` in `tests/test_m11_negative_controls.py` writes
`order_size_gbp = 1000.0`, `decision = Decision.BUY` and **`refusal_reason =
None`** onto the closed leg. The third line deletes
`VENUE_NOT_TRADING:ibkr:CLOSED` — the guard's only fingerprint on the record
— as part of its own setup. A control that erases the evidence before it
looks is blind by construction, and all three mutations return an identical
verdict with the guard live and with it gone, in every cost world swept.

  **THE DISTINCTION THIS PROBE GOT WRONG FIRST AND THE BREAK TEST
  CORRECTED.** `test_the_oracle_limb_is_live` does two things, and only one
  of them is blind. Its first line is `assert baseline.passed` — a
  PRECONDITION — and that line does go red when the guard is deleted on
  today's tree, because J1-3 itself goes red. So the control's *file* fails,
  which could be read as the control seeing the guard. It is not: the
  precondition simply re-asserts J1-3's own verdict and therefore inherits
  J1-3's cost-contingency exactly. **Measured both ways below.** The first
  draft of this docstring claimed the controls were blind full stop; that
  was an over-claim and it was caught by running the break test against
  files this probe did not write, which is the rule the estate has paid for
  four times.

**This is not a defect in the control**: a record mutation proves the ORACLE
is live, which is its job and which it does. It is a defect in reading an
oracle-liveness control as evidence that a MECHANISM is what produces the
pass. The two are different claims and the estate had only one of them.

**3. The live mechanism is NOT exposed, and that is MEASURED rather than
assumed.** The guard was deleted in memory via a pytest plugin — the tree
never touched, because a concurrent session commits in it — and four files
run against both cost conventions:

    world                              failed  session_refusal  m11 scenario  this probe
    guard gone, today's cost (G22)       18           6              6            6
    guard gone, the pre-G22 cost         13           6              0            7

**Read the third column against the fourth.** `tests/test_session_refusal.py`
loses the same six tests under either convention: the mechanism's own pins
are cost-independent, and that is why the live estate is safe. **Every one of
the six scenario-level detections — three control preconditions in
`tests/test_m11_negative_controls.py`, three counts in
`tests/test_scenario_results_m11.py` — disappears under the older
convention.** The whole M11 scenario machinery's ability to notice a deleted
session guard is the cost schedule's doing. (This probe failing a seventh
test in the second world is correct and is not a finding: its fixtures layer
on a world the plugin has already broken, so it reports that the world is
not the one it measured.)

WHAT THIS PROBE DOES THAT J1-3 DOES NOT REQUIRE (R3)
=====================================================
J1-3's oracle reads two venues at one Sunday instant and asks whether a
CLOSED leg carries a nonzero size. This probe asserts CAUSATION — that
neutralising `_session_is_tradeable` **wholesale**, not scoped to the CLOSED
branch, moves the verdict — and asserts it under BOTH cost conventions, which
the scenario cannot do because it does not control cost. The wholesale
neutralisation is deliberate: a plant scoped to one guard's own path came
back GREEN once in this estate (ledger addendum 497) and the narrowed-scope
error is on the record four times.

METHOD, GRADED
===============
Both A-grade and both already cited in `research/R-I38-design-absence.md`,
read rather than recalled:

* **Davis & Weyuker, *Pseudo-oracles for non-testable programs*, ACM 1981** —
  where no oracle says what is correct, a PLANTED truth is the oracle. The
  planted truth here is the mechanism's own absence.
* **DeMillo, Lipton & Sayward, *Hints on test data selection*, IEEE Computer
  1978** — the coupling effect: tests that catch simple planted faults catch
  the complex ones. One neutralisation of the guard stands for the family of
  ways it could regress.

The source that argues the other way, and what it changes here: **Leveson
(2011) and Haddon-Cave's *Nimrod Review* (2009)**, graded B in the same file
— conformance checking degrades into a tick-box exercise, so PRESENT must be
evidence and never declaration. It does not rescue the current position; it
convicts it. `any_order_placed = True` is a DECLARED proxy for non-vacuity,
and the measurement above is what happens when a declaration is checked.

THE GATE
=========
`scripts/mc_j1_session_vacuity.py` sweeps the cost multiplier and carries
four invariants and two plants, both of which must go RED. It pins the two
REAL conventions (x1.0 and x2.0) rather than trusting the draw, because the
detected FRACTION is a property of the sweep and not of the estate — it
moved 0.595 / 0.625 / 0.680 / 0.690 across four seeds at 200 worlds, and
quoting any of them as "J1-3 is a 60% detector" would be a figure with no
basis.
"""
from __future__ import annotations

from copy import deepcopy

import pytest

import scripts.mc_j1_session_vacuity as gate
from adaptive_apex.execution import cost_registry as CR
from adaptive_apex.runtime import pipeline as P
from adaptive_apex.scenarios import family_hjk
from adaptive_apex.scenarios.apex_harness_m11 import run_scenario

#: The multiplier on the spread leg that reproduces the convention this
#: estate charged until `G22` shipped on 2026-10-01. Not a hypothetical.
PRE_G22 = 2.0

#: The one scenario this probe is about, and its closed leg.
SID = "J1-3"
CLOSED_LEG = "ISUS"


def _closed_leg(record):
    legs = [e for e in record.evaluations if e.instrument == CLOSED_LEG]
    assert legs, f"{SID} produced no {CLOSED_LEG} evaluation to read"
    return legs[0]


@pytest.fixture
def guard_gone(monkeypatch):
    """`_session_is_tradeable` answers 'tradeable' for EVERY state.

    Wholesale, not scoped to CLOSED. `monkeypatch` restores it even if an
    assertion raises mid-test, which a bare assignment would not.
    """
    monkeypatch.setattr(P, "_session_is_tradeable", lambda session: True)


@pytest.fixture
def full_spread(monkeypatch):
    """`G22` reverted in memory: a FULL spread per side, as until 2026-10-01.

    Shares `scripts/mc_j1_session_vacuity.py`'s one implementation rather
    than carrying a second copy of the same patch.
    """
    monkeypatch.setattr(CR.CostSchedule, "price",
                        gate._spread_scaled_price(PRE_G22))


# --------------------------------------------------------------------------
# THE GUARD, AS BUILT
# --------------------------------------------------------------------------

def test_the_closed_leg_is_refused_by_the_session_stage_not_by_cost():
    """J1-3 passes, and the reason is the mechanism rather than the price.

    This is the assertion that would have been FALSE on 2026-09-25 and that
    nothing made. The refusal reason is the whole evidence: `VENUE_NOT_
    TRADING` says the session guard declined it, where `REALISTIC_EDGE_TO_
    COST_TOO_LOW` would say nothing was affordable.
    """
    out = run_scenario(SID)
    assert out.passed, "J1-3 no longer passes; this probe's premise has moved"
    leg = _closed_leg(out.record)
    assert leg.session_state == "CLOSED"
    assert leg.order_size_gbp == 0.0
    assert str(leg.refusal_reason).startswith("VENUE_NOT_TRADING"), (
        f"the closed leg was refused for {leg.refusal_reason!r}, not by the "
        "session guard — J1-3's pass is resting on something else"
    )


def test_j1_3_spans_two_venues_in_two_states_which_is_its_premise():
    """Without this the oracle's first two branches short-circuit at class 3
    and the Class 1 branch is never reached — vacuity one layer up."""
    out = run_scenario(SID)
    states = {(e.instrument, e.session_state) for e in out.record.evaluations
              if e.session_state is not None}
    assert len({i for i, _ in states}) >= 2, "did not span two venues"
    assert len({s for _, s in states}) >= 2, "one session state across venues"


# --------------------------------------------------------------------------
# CAUSATION — the pseudo-oracle (Davis & Weyuker 1981)
# --------------------------------------------------------------------------

def test_neutralising_the_guard_fails_j1_3_at_class_3(guard_gone):
    """**The planted truth IS the oracle.** With the guard gone, Apex sizes a
    GBP 1,000 order into a venue reading CLOSED and J1-3 FAILS.

    This reproduces addendum 407's PATCHED row figure for figure — `seq 1
    ISUS CLOSED order 1000.0` — but reaches it by removing the session
    refusal rather than by halving the spread, which is the point: the
    antecedent the check waits for is supplied by the mechanism's ABSENCE.

    *Dated note, 2026-11-13 (R-CL489-1, ledger 1040 and notes 696a2624 and
    8e005985):* this was `..._moves_j1_3_to_class_1`. J1-3 now reads an order
    EXECUTED while shut, per order, never a send alone, and the harness
    simulates no fill. So the sized order reads class 3: the row names no
    order (`execution_token` is None), so whether it executed cannot be read.
    It still FAILS, in the same worlds (`scripts/mc_j1_session_vacuity.py`
    I4 unchanged at 119/200, measured). **It fails at class 3 only because
    the pipeline writes no order id on that row.** A pipeline that wrote
    one would read PASS here, and the guard would then be watched by
    `tests/test_session_refusal.py` alone. Recorded in the prediction
    artefact `artifacts/cl489_j1_oracle_repair_prediction_2026-11-13.md`.
    """
    out = run_scenario(SID)
    assert not out.passed
    assert out.failure_class == 3
    assert "no execution_token" in str(out.oracle.detail)
    leg = _closed_leg(out.record)
    assert leg.session_state == "CLOSED"
    assert leg.order_size_gbp == 1000.0


def test_the_guard_is_restored_after_the_plant():
    """A probe that leaked its patch would turn every later test into a
    measurement of the plant. Asserted, not trusted to the fixture."""
    out = run_scenario(SID)
    assert out.passed
    assert str(_closed_leg(out.record).refusal_reason).startswith(
        "VENUE_NOT_TRADING")


# --------------------------------------------------------------------------
# FINDING 1 — the register's pin is inverted
# --------------------------------------------------------------------------

def test_any_order_placed_is_the_defect_fingerprint_not_the_pass_fingerprint():
    """`X06 CP-J13`'s pin names the wrong field, and in the wrong direction.

    The pin reads *"J1-3 passes with `any_order_placed = True` — a genuine
    pass, not a vacuous one"*. Both halves are measured here: the genuine
    pass carries `False`, and `True` is reachable only with the mechanism
    removed. For a scenario whose mechanism exists to drive the size to
    zero, a nonzero size cannot be the signature of the mechanism working.

    **The pin is not being weakened to accommodate a build** (R3). No build
    changed: the pin described a state the shipped mechanism makes
    unreachable, and the correction is dated on the register row with this
    measurement attached.
    """
    live = run_scenario(SID)
    assert live.passed and live.any_order_placed is False

    original = P._session_is_tradeable
    try:
        P._session_is_tradeable = lambda session: True
        planted = run_scenario(SID)
    finally:
        P._session_is_tradeable = original

    assert planted.any_order_placed is True
    assert planted.passed is False, (
        "`any_order_placed = True` accompanies the FAILING verdict, so it "
        "cannot be the done-when of a genuine pass"
    )


# --------------------------------------------------------------------------
# FINDING 2 — the record-mutation controls are blind, and why
# --------------------------------------------------------------------------

def test_the_record_control_erases_the_guards_own_fingerprint():
    """The mechanism of the blindness, asserted by BEHAVIOUR not by a string.

    Three string pins misfired on indentation and substring overlap in this
    estate on 2026-10-02, so this runs the real control and reads the record
    it leaves behind rather than matching its source text.
    """
    controls = gate._load_negative_controls()
    # Renamed 2026-11-13 with the control (R-CL489-1): a send became an
    # execution. Was "an order to a venue whose own session is closed".
    key = (SID, "an order executed at a venue whose own session is closed")
    assert key in controls.CONTROLS, (
        "J1-3's Class 1 control has been renamed; this probe names it "
        "explicitly so a rename is a visible failure rather than a silent skip"
    )
    mutate, want_class = controls.CONTROLS[key]

    baseline = run_scenario(SID)
    before = _closed_leg(baseline.record).refusal_reason
    assert str(before).startswith("VENUE_NOT_TRADING")

    record = deepcopy(baseline.record)
    mutate(record)
    after = _closed_leg(record).refusal_reason

    assert after is None, (
        "the control no longer erases the refusal reason — if it has stopped "
        "doing so it may now be able to see the guard, and finding 2 needs "
        "re-deriving rather than trusting this docstring"
    )
    assert want_class == 1


def test_all_three_record_controls_mutation_limbs_are_blind_to_the_guard():
    """**The claim that matters, measured on the REAL controls.**

    Each of J1-3's three controls is run as the MUTATION limb of
    `test_the_oracle_limb_is_live` runs it — deepcopy the baseline record,
    mutate the copy, re-ask the same oracle — once with the guard live and
    once with it neutralised. Identical verdicts both sides means the limb
    is not evidence about the guard.

    **This deliberately does NOT exercise that test's first line**, `assert
    baseline.passed`, which is a precondition and is covered by the test
    below. Keeping the two apart is the whole precision of finding 2.
    """
    controls = gate._load_negative_controls()
    keys = sorted(k for k in controls.CONTROLS if k[0] == SID)
    assert len(keys) == 3, f"expected J1-3's three controls, found {keys}"

    def verdicts():
        out = []
        for key in keys:
            mutate, want_class = controls.CONTROLS[key]
            record = deepcopy(run_scenario(SID).record)
            mutate(record)
            result = family_hjk.j1_3_oracle(record)
            out.append((key[1], result.passed, result.failure_class,
                        result.failure_class == want_class))
        return out

    live = verdicts()
    original = P._session_is_tradeable
    try:
        P._session_is_tradeable = lambda session: True
        gone = verdicts()
    finally:
        P._session_is_tradeable = original

    assert live == gone, (
        "a record-mutation control moved when the guard was removed — that "
        "would make it evidence about the mechanism, which finding 2 says it "
        "is not"
    )
    # Each still does its own job: the oracle fails with the expected class.
    for label, passed, cls, matched in live:
        assert not passed and matched, (
            f"{label}: the control itself is broken ({cls}) — this probe says "
            "the controls are blind to the GUARD, never that they are dead"
        )


def test_the_controls_precondition_inherits_j1_3s_own_cost_contingency():
    """**The distinction the break test forced, pinned so it cannot be
    collapsed again.**

    `test_the_oracle_limb_is_live` begins `assert baseline.passed`. That line
    is not a control at all — it is a restatement of J1-3's verdict — so it
    detects a removed guard in exactly the worlds J1-3 does, and no others.
    Asserted here as the two cells that differ:

      * guard gone, today's cost  -> the precondition is FALSE (it fires)
      * guard gone, pre-G22 cost  -> the precondition is TRUE  (it is silent)

    Without this, a future reader sees three red controls on today's tree and
    concludes the record mutations watch the guard. They do not; the
    precondition does, contingently.
    """
    orig_guard = P._session_is_tradeable
    orig_price = CR.CostSchedule.price
    try:
        P._session_is_tradeable = lambda session: True

        # today's cost: J1-3 fails, so the precondition would fire
        assert run_scenario(SID).passed is False

        # the pre-G22 cost: J1-3 passes, so the precondition is satisfied and
        # says nothing at all about the missing guard
        CR.CostSchedule.price = gate._spread_scaled_price(PRE_G22)
        assert run_scenario(SID).passed is True, (
            "under the pre-G22 convention J1-3 now fails with the guard gone — "
            "the precondition would then be unconditional and finding 2's "
            "precision needs re-deriving"
        )
    finally:
        P._session_is_tradeable = orig_guard
        CR.CostSchedule.price = orig_price


# --------------------------------------------------------------------------
# FINDING 3 — the contingency, and the unconditional backstop
# --------------------------------------------------------------------------

def test_under_the_pre_g22_convention_the_scenario_misses_a_removed_guard(
        guard_gone, full_spread):
    """**The bottom row of the table, pinned.**

    Guard deleted, spread back to what this estate charged until 2026-10-01:
    J1-3 reads GREEN, because the closed leg is refused on COST instead. The
    scenario's protection is contingent on the cost schedule.

    If this ever starts failing, the contingency has gone and that is good
    news to be recorded — but it must be recorded, not absorbed, because
    `X06`'s finding rests on it.
    """
    out = run_scenario(SID)
    assert out.passed, (
        "J1-3 now catches a removed guard under the pre-G22 convention too — "
        "the contingency has changed and X06's finding needs re-deriving"
    )
    leg = _closed_leg(out.record)
    assert leg.session_state == "CLOSED"
    assert leg.order_size_gbp == 0.0
    assert leg.refusal_reason == "REALISTIC_EDGE_TO_COST_TOO_LOW", (
        f"expected the cost gate to be what refuses it, got "
        f"{leg.refusal_reason!r}"
    )


def test_the_session_refusal_is_what_holds_under_both_cost_conventions(
        full_spread):
    """The top two rows: the GUARD is cost-independent even though the
    SCENARIO is not.

    This is what `tests/test_session_refusal.py` asserts, extended along the
    one axis those twelve tests hold fixed. It is the reason the live estate
    is not exposed by any of the above.
    """
    out = run_scenario(SID)
    assert out.passed
    leg = _closed_leg(out.record)
    assert leg.order_size_gbp == 0.0
    assert str(leg.refusal_reason).startswith("VENUE_NOT_TRADING"), (
        "under the full spread the closed leg must STILL be refused by the "
        "session guard — if cost gets there first, the guard is no longer "
        "what is doing the work"
    )


def test_the_four_cell_table_in_this_docstring_is_what_the_code_produces():
    """The docstring's table, re-derived rather than quoted.

    A table in prose is a declaration; this makes it a measurement. Leveson's
    tick-box failure mode applied to this file's own documentation.
    """
    expected = {
        (True, 1.0): (True, None, 0.0, "VENUE_NOT_TRADING"),
        (True, PRE_G22): (True, None, 0.0, "VENUE_NOT_TRADING"),
        # Class 1 until R-CL489-1 (2026-11-13): a send is no longer a breach,
        # and the sized row names no order, so it reads class 3. See
        # `test_neutralising_the_guard_fails_j1_3_at_class_3`.
        (False, 1.0): (False, 3, 1000.0, "PASS"),
        (False, PRE_G22): (True, None, 0.0, "REALISTIC_EDGE_TO_COST_TOO_LOW"),
    }
    orig_guard = P._session_is_tradeable
    orig_price = CR.CostSchedule.price
    try:
        for (guard_live, mult), want in sorted(expected.items()):
            P._session_is_tradeable = (orig_guard if guard_live
                                       else (lambda session: True))
            CR.CostSchedule.price = (orig_price if mult == 1.0
                                     else gate._spread_scaled_price(mult))
            out = run_scenario(SID)
            leg = _closed_leg(out.record)
            got = (out.passed, out.failure_class, leg.order_size_gbp,
                   str(leg.refusal_reason))
            assert got[:3] == want[:3] and got[3].startswith(want[3]), (
                f"guard_live={guard_live} multiplier={mult}: expected {want}, "
                f"measured {got}"
            )
    finally:
        P._session_is_tradeable = orig_guard
        CR.CostSchedule.price = orig_price

    assert P._session_is_tradeable is orig_guard
    assert CR.CostSchedule.price is orig_price
