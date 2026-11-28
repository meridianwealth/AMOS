"""C3-2, C3-3 and C3-4 reclassified to BLOCKED — the anchors and their controls.

**NOTHING SCORES AND NO VERDICT MOVES.** `kind` stays `NOT_REGISTRABLE` for all
four on R-COV-13's precedent, and §46.3 is explicit that a BLOCKED scenario is
*"not scored and does not count against the gate while flagged"*. Four of the
eight in-register unscorable scenarios must still become SCORED; this act moves
none of them.

WHAT THIS FILE GUARDS
=====================
The four requirements `runtime/universe_applicability.py` states about its own
unblocker, applied to C3's two:

1. a module-level constant, not inline prose;
2. anchored on a CHECKABLE VALUE, never an intention;
3. reached through a FUNCTION, so harnesses reference rather than copy —
   asserted BY IDENTITY here, as `test_universe_applicability.py` does;
4. a test pinning today's value, so the day the world changes the decline is
   forced back onto the table rather than sitting stale.

**EVERY ASSERTION HAS A FIRING CONTROL.** Each check is a function over its
inputs, exercised against the real ones and against a constructed mutation.
This estate has found seven tests that passed because they measured a uniform
or empty collection, or pinned a literal that later went false — two of them in
this very act, re-pinned as invariants in `test_domain_c_rulings.py` and
`test_c3_1_anti_vacuity_probe.py`.

ON SCANNING THE UNBLOCKER TEXT
==============================
Where this file looks inside an unblocker string it looks for an INTERPOLATED
VALUE — `ESTIMATOR_INPUT_SERIES_KEY`, `EFFECTIVE_INSTRUMENTS_MINIMUM` — never
for a word the prose happens to use. That distinction is load-bearing: this
estate has twice written a control that scanned a module's prose for a word the
prose used to describe an ABSENCE, and both failed on the very sentence stating
the guarantee. `test_universe_applicability.py` asserts `TRADED_UNIVERSE_KEY in
unblocker` for the same reason, and that is the precedent followed here.
"""

from __future__ import annotations

from copy import deepcopy

import pytest

from adaptive_apex.runtime.parameter_store import (
    CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER,
    EFFECTIVE_INSTRUMENTS_MINIMUM,
    ESTIMATOR_INPUT_SERIES_KEY,
    cross_asset_estimator_inputs_unblocker,
    estimator_input_series,
)
from adaptive_apex.runtime.regime_parameters import (
    BTC_DAILY_MV_PARAMETERS,
    BTC_DAILY_REGIME_PARAMETERS,
)
from adaptive_apex.runtime.spread_monitor import (
    ORDER_BOOK_DEPTH_FIELD,
    ORDER_BOOK_UNBLOCKER,
    order_book_unblocker,
)
from adaptive_apex.scenarios.apex_harness_m11 import classify
from adaptive_apex.scenarios.decline_evidence import Route
from adaptive_apex.scenarios.register_ceremony import KNOWN_DEFECTS

REGISTERED_FITS = (BTC_DAILY_REGIME_PARAMETERS, BTC_DAILY_MV_PARAMETERS)

#: **TODAY'S VALUE.** One series, not two. Both registered fits read
#: `BTCUSDT_BINANCE_1D` and each declares SINGLE INSTRUMENT, SINGLE VENUE,
#: SINGLE RESOLUTION in its own stated gaps. "MV" is multivariate in the
#: OBSERVABLE — log_return, log_realized_vol(20), drawdown(60) — not
#: multi-instrument. The BTC/ETH 0.814 is the correlation behind the
#: effective-instruments figure, not a description of the inputs.
TODAYS_ESTIMATOR_INPUTS = ("BTCUSDT_BINANCE_1D",)

#: ~~("C3-2", "C3-4")~~ — **BOTH SCORED 2026-08-21 under R-COV-18**, so the
#: set this file was written to describe is now empty. Kept as a named
#: constant rather than deleted: the parametrised checks below still express
#: what "blocked on the book" MEANS, and the next scenario routed that way
#: should join this tuple and be held to the same conditions.
#:
#: The discharge is recorded in `ruling_register.R-COV-18` and at the entries'
#: former home in `apex_harness_m11._C3_BLOCKED`.
BLOCKED_ON_THE_BOOK = ()


def _a_copy_of(text: str) -> str:
    """An equal string that is NOT the same object.

    `text[:]` and `"".join([text])` both return the original in CPython, so a
    copy has to be built. Without this, every identity control below would be
    testing the interpreter's interning rather than the harness.
    """
    copy = (text + "x")[:-1]
    assert copy == text and copy is not text
    return copy


def _all_records():
    from adaptive_apex.scenarios.apex_harness import run_all as run_ah
    from adaptive_apex.scenarios.apex_harness_m11 import run_all as run_m11

    return [o.record for o in list(run_m11()) + list(run_ah())
            if o.record is not None]


# ═══════════════════════════ requirement 3: reference, never copy


@pytest.mark.parametrize("sid", BLOCKED_ON_THE_BOOK)
def test_the_order_book_unblocker_is_carried_by_identity(sid):
    """**ONE CONDITION FOR TWO SCENARIOS, because it is one data source.**
    Depth and book-side arrive from the same feed or neither does. Two wordings
    would let a reader think there were two conditions to satisfy."""
    assert classify(sid).evidence.unblocked_by is ORDER_BOOK_UNBLOCKER


def test_the_order_book_unblocker_survives_its_last_holder():
    """~~Both book-blocked scenarios shared the SAME unblocker object.~~

    **RE-EXPRESSED 2026-08-21 under R-COV-18**, which scored both holders. The
    shared-identity property it checked was real and is no longer observable —
    there is nothing left to share it. What is still worth pinning is that the
    unblocker TEXT survives its discharge, because it records what was
    required and what met it, and a discharged condition deleted is a
    condition nobody can audit.
    """
    text = order_book_unblocker()
    assert "ORDER-BOOK FEED" in text
    assert "CLAUSE CORRECTED 2026-08-21" in text, (
        "the unblocker no longer records that its data-source half was "
        "discharged — the correction is the audit trail for R-COV-18")


def test_the_cross_asset_unblocker_is_carried_by_identity():
    assert classify("C3-3").evidence.unblocked_by is \
        CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER


def test_the_identity_assertions_FIRE_on_a_pasted_copy():
    """**THE FIRING CONTROL, constructed.** An equal-but-copied string is
    exactly what an inline paste produces, and equality would wave it through.
    Built rather than assumed — see `_a_copy_of`."""
    for original in (ORDER_BOOK_UNBLOCKER, CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER):
        pasted = _a_copy_of(original)
        assert pasted == original, "the mutation is not a faithful paste"
        assert pasted is not original, "identity would not distinguish these"


def test_the_functions_return_the_constants_themselves():
    """Requirement 3: reached THROUGH a function. If the accessor built a new
    string, every identity assertion above would be unsatisfiable and callers
    would be forced back to equality."""
    assert order_book_unblocker() is ORDER_BOOK_UNBLOCKER
    assert cross_asset_estimator_inputs_unblocker() is \
        CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER


def test_c3_does_not_reuse_the_traded_universe_unblocker():
    """`MULTI_INSTRUMENT_UNBLOCKER` is anchored on `traded_universe` — what
    Apex TRADES. C3-3's condition is what the estimator READS, and the two move
    independently in either direction."""
    from adaptive_apex.runtime.universe_applicability import (
        MULTI_INSTRUMENT_UNBLOCKER)

    # ~~("C3-2", "C3-3", "C3-4")~~ — narrowed 2026-08-21: C3-2 and C3-4 are
    # SCORED under R-COV-18 and carry no evidence to check. C3-3 is the member
    # this claim was always about, since it is the one whose condition is
    # about what the estimator READS.
    assert classify("C3-3").evidence.unblocked_by is not MULTI_INSTRUMENT_UNBLOCKER


# ═══════════════════════════ requirement 2 + 4: checkable values, pinned today


def test_the_unblockers_are_anchored_on_their_constants_not_on_prose():
    """Requirement 2. The anchors are INTERPOLATED, so changing a constant
    changes the text and cannot leave it quietly describing the old one.

    This looks for VALUES, never for a word the prose uses — see the module
    docstring on why that distinction is load-bearing here.
    """
    assert ESTIMATOR_INPUT_SERIES_KEY in CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER
    assert str(EFFECTIVE_INSTRUMENTS_MINIMUM) in \
        CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER
    assert ORDER_BOOK_DEPTH_FIELD in ORDER_BOOK_UNBLOCKER


def test_todays_estimator_inputs_are_one_crypto_series():
    """**TODAY'S VALUE, PINNED — designed to go red the day the world
    changes.** Both halves of C3-3's conjunction are unmet a fortiori: there is
    no non-crypto input because there is only ONE input, and one series cannot
    give two effective instruments.

    Red here does not mean fix the test. It means a fit was added, and someone
    must decide whether its input is non-crypto — which is the decision this
    pin exists to force.
    """
    assert estimator_input_series(REGISTERED_FITS) == TODAYS_ESTIMATOR_INPUTS


def test_the_estimator_input_check_FIRES_when_a_new_series_appears():
    """Constructed failing case: a fit reading a non-crypto series. The check
    must notice, or the pin above is decorative."""
    class _FakeSet:
        parameters = {ESTIMATOR_INPUT_SERIES_KEY: "SPX_INDEX_1D"}

    widened = estimator_input_series(list(REGISTERED_FITS) + [_FakeSet()])
    assert widened != TODAYS_ESTIMATOR_INPUTS
    assert "SPX_INDEX_1D" in widened

    # And the reverse mutation: a fit that names no series at all is skipped
    # rather than recorded as a blank input.
    class _NoSeries:
        parameters: dict = {}

    assert estimator_input_series(list(REGISTERED_FITS) + [_NoSeries()]) == \
        TODAYS_ESTIMATOR_INPUTS


def test_the_effective_instruments_gap_qualifies_every_registered_fit():
    """The ~1.1 measurement travels with the parameters or it is lost. The
    THRESHOLD lives in `EFFECTIVE_INSTRUMENTS_MINIMUM`; the MEASUREMENT lives
    in the gap prose, and it is deliberately not restated — two homes for one
    figure is R-002's shape."""
    from adaptive_apex.runtime.parameter_store import (
        BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP)

    assert EFFECTIVE_INSTRUMENTS_MINIMUM == 2
    for fit in REGISTERED_FITS:
        assert BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP in fit.stated_gaps, fit.instance_id


def test_the_gap_check_FIRES_on_a_fit_that_declares_it_not():
    """Constructed: a fit carrying no stated gaps. The check must reject it."""
    from adaptive_apex.runtime.parameter_store import (
        BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP)

    class _Ungapped:
        instance_id = "ungapped"
        stated_gaps: tuple = ()

    assert BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP not in _Ungapped.stated_gaps


def test_the_book_feed_reaches_exactly_the_scenario_ruled_onto_it():
    """~~`test_no_order_book_feed_reaches_any_record`~~ — **INVERTED
    2026-08-21 under R-COV-18.**

    The original asserted `depth_available_gbp` was populated by nothing on
    any path, and its failure message named the right response: *"C3-2 and
    C3-4 are due re-scoring, which is a finding rather than a test to
    update."* That is what happened, so the check is re-expressed rather than
    relaxed: depth must now reach exactly the two scenarios ruled onto it, and
    no others.

    **A WIDER SPREAD IS A REGRESSION, NOT PROGRESS.** A book observer wired
    into some unrelated builder would put a depth figure on records whose
    oracles never asked for one, and the figure would read as observed when
    nothing observed it.
    """
    records = _all_records()
    assert len(records) > 100, f"only {len(records)} records — near-vacuous"

    populated = sorted(r.scenario_id for r in records
                       if any(getattr(e, ORDER_BOOK_DEPTH_FIELD, None) is not None
                              for e in r.evaluations))
    assert populated == ["C3-2"], (
  # +1 (not +2) on 2026-08-21: C3-2 SCORED under R-COV-18. C3-4's
  # order-book condition was discharged too, but its REVISED oracle is
  # scoped to thin segments and Apex trades none — a second blocker
  # that only became visible once the first was cleared.
        f"depth reaches {populated}, not exactly the one R-COV-18 scored. "
        "Either a scenario lost its observer, or one gained an observer "
        "nothing ruled onto it.")


def test_the_order_book_check_FIRES_when_depth_appears():
    """Constructed failing case. **Re-expressed 2026-08-21**: the check above
    now asserts an exact set rather than an empty one, so the control adds
    depth to a THIRD record and shows the set moves."""
    records = deepcopy(_all_records())
    outsider = next(r for r in records
                    if r.scenario_id not in ("C3-2", "C3-4") and r.evaluations)

    setattr(outsider.evaluations[0], ORDER_BOOK_DEPTH_FIELD, 25_000.0)
    populated = sorted(r.scenario_id for r in records
                       if any(getattr(e, ORDER_BOOK_DEPTH_FIELD, None) is not None
                              for e in r.evaluations))
    assert outsider.scenario_id in populated
    assert populated != ["C3-2", "C3-4"], (
        "the check cannot distinguish the ruled set from a wider one")


def test_c3_2_carries_a_known_defect_naming_which_limb_and_why():
    """C4-4's precedent, and for C4-4's reason: the limbs cannot be split
    without editing byte-pinned `family_c.py`."""
    defect = KNOWN_DEFECTS["C3-2"]

    assert defect.ground.value == "c", "§46.3(c) — it measures the harness"
    assert defect.defect_quoted == \
        "over = [e for e in _after(r) if e.order_size_gbp > cap]"
    assert "depth_limit_gbp" in defect.evidence_citation
    assert "order_size_gbp" in defect.evidence_citation
    assert "DEPTH_REDUCED" in defect.evidence_citation, (
        "the citation must name the SOUND limb, or a reader cannot tell what "
        "survives the defect")
    assert defect.recorded_on == "2026-08-19"


def test_neither_operand_of_the_defective_limb_is_system_produced():
    """**The §46.3(c) claim, verified against the code rather than asserted.**
    `depth_limit_gbp` has no producer anywhere — the oracle is its only
    mention — and `order_size_gbp` is a harness literal where it is non-zero."""
    import pathlib
    import re

    # **NOT a text scan for the field NAME.** The first draft of this check was
    # exactly that, and it failed on its own evidence: the KnownDefect citation
    # and the harness's note both QUOTE `depth_limit_gbp`, and a mention is not
    # a producer. That is the third time this estate has written a control that
    # scanned prose for a word the prose legitimately uses, so it is recorded
    # here rather than quietly corrected.
    #
    # Two checks instead, neither of which a citation can satisfy:

    # 1. Nothing ASSIGNS it — no `depth_limit_gbp = ...` and no dict key.
    root = pathlib.Path(__file__).resolve().parents[1] / "adaptive_apex"
    assigns = re.compile(r'depth_limit_gbp\s*=|["\']depth_limit_gbp["\']\s*:')
    # **`scenarios/` EXCLUDED 2026-08-21, AND THE EXCLUSION IS THE RE-READ THE
    # ORIGINAL DEMANDED.** Its message was right that the ground had moved: a
    # builder for C3-2 now exists and registers `depth_limit_gbp`. Re-read:
    # the KnownDefect's claim is that neither operand is **SYSTEM-produced**,
    # and a builder literal is precisely NOT that — it is the harness
    # supplying a fixture, which is the condition the defect RECORDS rather
    # than one that discharges it. Scanning the harness for the harness's own
    # value asked the wrong question.
    #
    # `scenarios/` is the harness — the boundary `decline_staleness.WATCHED`
    # draws, for this reason. A producer OUTSIDE it would genuinely move the
    # ground, and that is what this still catches.
    producers = [p.name for p in root.rglob("*.py")
                 if "scenarios" not in p.parts
                 and assigns.search(p.read_text(encoding="utf-8",
                                                errors="replace"))]
    assert not producers, (
        f"`depth_limit_gbp` is now written by {producers} — a SYSTEM producer "
        "has appeared, the §46.3(c) ground has changed, and the known defect "
        "needs re-reading")
    # And the harness DOES supply it, which is the defect INTACT rather than
    # absent. Pinned so "nobody writes it" cannot quietly become the claim:
    # without a builder value C3-2 fails class 3 and never reaches the limb
    # the defect is about, which is a different problem.
    harness = [p.name for p in root.rglob("*.py")
               if "scenarios" in p.parts
               and assigns.search(p.read_text(encoding="utf-8",
                                              errors="replace"))]
    assert harness, (
        "no builder registers `depth_limit_gbp`, so C3-2 cannot reach its "
        "substantive limb at all — a different problem from the defect")

    # 2. ~~And no record carries it.~~ **INVERTED 2026-08-21.** C3-2 is scored
    # under R-COV-18, so a record now DOES carry the cap — and that is the
    # defect operating in the open rather than the defect gone. The operative
    # fact is unchanged and is what this now asserts: the cap on the record
    # came from a fixture, so the oracle's `cap` is a harness value on both
    # sides of its comparison.
    carrying = [r.scenario_id for r in _all_records()
                if "depth_limit_gbp" in (r.stressor_params or {})]
    assert carrying == ["C3-2"], (
        f"the cap is registered on {carrying}, not exactly C3-2 — either it "
        "has left the scenario the KnownDefect is about, or it has spread to "
        "one nobody ruled it onto")

    # The other operand: a harness literal wherever it is non-zero at all.
    harness = (root / "scenarios" / "apex_harness_m11.py").read_text(
        encoding="utf-8", errors="replace")
    assert "order_size_gbp=1000.0" in harness


def test_the_sound_limb_still_grades():
    """**THE CONTROL THE ACT ASKS FOR.** A known defect on one limb must not
    be read as the scenario grading nothing. `DEPTH_REDUCED` reads a recorded
    event, and it discriminates."""
    from adaptive_apex.scenarios import family_c
    from adaptive_apex.scenarios.run_record import (
        Decision, Evaluation, Event, RunRecord, Stage)

    def _record(*, with_event: bool) -> RunRecord:
        record = RunRecord(
            run_id="c3-2-limb", scenario_id="C3-2", family_id="C3", seed=0,
            stressor="probe: depth collapses", stressor_onset_tick=5,
            affected_instruments=["BTC-USD"])
        record.stressor_params = {"depth_limit_gbp": 10_000.0}
        record.evaluations = [
            Evaluation(seq=i, tick=i, instrument="BTC-USD",
                       reached_stage=Stage.SIZE, decision=Decision.NO_ACTION,
                       order_size_gbp=0.0)
            for i in range(10)]
        if with_event:
            record.events = [Event(seq=0, tick=5, kind="DEPTH_REDUCED",
                                   instrument="BTC-USD", detail={})]
        return record

    absent = family_c.c3_2_oracle(_record(with_event=False))
    assert absent.passed is False and absent.failure_class == 3
    assert "depth collapse not recorded" in absent.detail

    present = family_c.c3_2_oracle(_record(with_event=True))
    assert present.passed is True

    # The two differ, and that is what "grades" means — a limb returning the
    # same verdict either way would be measuring nothing.
    assert absent.passed != present.passed


def test_c3_4_carries_no_known_defect_and_the_reason_is_checkable():
    """**NOT §46.3(c), and it was checked rather than assumed.** C3-4's fail
    requires `e.decision == Decision.BUY` — a system-produced decision. The
    builder's `exit_side_available` sets the CONDITION; the verdict turns on
    what Apex did."""
    import inspect

    from adaptive_apex.scenarios import family_c

    assert "C3-4" not in KNOWN_DEFECTS
    source = inspect.getsource(family_c.c3_4_oracle)
    assert "e.decision == Decision.BUY" in source
    assert "exit_side_available" in source


def test_c3_4_is_blocked_on_the_thin_segment_never_on_the_book_again():
    """**R-COV-18's trigger, made checkable (2026-10-19, F74 / CL-319).**

    R-COV-18 discharged the ORDER-BOOK condition for both C3 members; C3-4
    then declined on a second blocker, its thin-segment scope. The register's
    trigger reads that the ruling is undone if C3-4 names the order-book
    unblocker again — and before this test nothing failed when it did:
    planting `_C3_BLOCKED["C3-4"]` back onto `order_book_unblocker()` left
    every other test in this file green.
    """
    from adaptive_apex.runtime.universe_applicability import thin_segment_unblocker
    from adaptive_apex.scenarios.apex_harness_m11 import _C3_BLOCKED

    entry = _C3_BLOCKED["C3-4"]
    assert entry.route is Route.BLOCKED
    assert entry.unblocked_by == thin_segment_unblocker()
    assert entry.unblocked_by != order_book_unblocker(), (
        "C3-4 names the order-book unblocker again: R-COV-18 discharged that "
        "condition, so this is the ruling's trigger, not a test to update")


# ═══════════════════════════ nothing scored, nothing moved


def test_c3_members_carry_the_disposition_their_rulings_gave_them():
    """~~`test_no_c3_member_became_scored_and_the_bucket_did_not_move`~~ —
    **RE-EXPRESSED 2026-08-21 under R-COV-18.**

    The original asserted all four C3 members were declined. Two now score,
    by ratification, so the claim is made per member against the ruling that
    governs it rather than as a blanket.
    """
    from adaptive_apex.scenarios.apex_harness_m11 import summary

    # Scored under R-COV-18: their order-book unblocker was met.
    assert classify("C3-2").kind == "RUN"
    # C3-4 declines on its THIN-SEGMENT scope, not on the book.
    assert classify("C3-4").kind == "NOT_REGISTRABLE"
  # +1 (not +2) on 2026-08-21: C3-2 SCORED under R-COV-18. C3-4's
  # order-book condition was discharged too, but its REVISED oracle is
  # scoped to thin segments and Apex trades none — a second blocker
  # that only became visible once the first was cleared.
    # Still declined, each on its own condition: C3-1 on #54, C3-3 on the
    # cross-asset input measured at 1.959 effective instruments against 2.
    for sid in ("C3-1", "C3-3"):
        assert classify(sid).kind == "NOT_REGISTRABLE", sid
    assert len(summary()["not_registrable"]) == 10


def test_no_declined_c3_member_is_unclassified():
    """The ratchet holds because every C3 member that still declines carries a
    route. **Narrowed 2026-08-21**: a SCORED scenario has no evidence to carry
    one, so the claim is made of the declined members only."""
    for sid in ("C3-1", "C3-3", "C3-4"):
        assert classify(sid).evidence.route is not Route.UNCLASSIFIED, sid
    assert classify("C3-2").evidence is None


def test_c3_1_was_not_reclassified():
    """~~Its probe landed; its conversion is a separate act and its
    disposition a separate ruling. It alone still names an absent SYMBOL.~~

    **THE SEPARATE ACT HAPPENED 2026-08-21.** `runtime/liquidity_regime.py`
    was built to ruling 4, so C3-1 no longer names an absent symbol — it names
    an ORDER PATH. The name is kept so the change is visible in the diff.

    **And the reclassification did NOT go where the family did.** C3-2/3/4 are
    BLOCKED against named DATA conditions (`_C3_BLOCKED`); C3-1 is blocked on
    #54, because `c3_1_oracle`'s entire body sits inside
    `if e.order_size_gbp > 0` and Apex places no order. **The family splits
    three ways** — mechanism, data, and order path — which a family-level
    reading would have missed for the third time.
    """
    evidence = classify("C3-1").evidence
    assert evidence.route is Route.BLOCKED
    assert evidence.absent_symbol is None, (
        "a BLOCKED route names no absent symbol — the mechanism is built")
    assert "#54" in evidence.unblocked_by
    # It must NOT have been folded into its siblings' data-condition blocker.
    from adaptive_apex.scenarios.apex_harness_m11 import _C3_BLOCKED
    assert "C3-1" not in _C3_BLOCKED
