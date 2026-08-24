"""**C3-1'S ANTI-VACUITY PROBE — TEST-SIDE, ON THE C5 PRECEDENT.**

THE GAP, NAMED BEFORE THE BUILD
================================
`c3_1_oracle` iterates the post-onset evaluations and does **nothing at all**
unless one carries `order_size_gbp > 0`. With no order it falls through to
`OracleResult.ok()` — a vacuous pass by construction, the shape A6-3, D2-3 and
RG1-1 all shipped in.

**MEASURED, not assumed:** across all 116 records both harnesses produce,
exactly one evaluation carries an order (G1-3, £1000 at seq 0) and **not one
carries a `spread_bps` at all**. So "#54 caps every order" is very nearly true
but not exactly; what IS exactly true is that no evaluation anywhere carries
both an order and a spread, which is what C3-1's body actually needs. See
`test_no_apex_evaluation_anywhere_carries_both_an_order_and_a_spread`.

R-COV-14 requires the probe be mandatory pre-scoring for every family and that
it **match each oracle's own emptiness test**. C3-1's emptiness test is not
"no events" — it is **"no order was placed after onset"**, and that is the
condition this file is written against. `test_the_emptiness_test_is_the_
oracles_own_read_from_its_source` asserts the match against the oracle body
rather than trusting this docstring.

WHY TEST-SIDE
=============
`tests/test_c5_anti_vacuity_probe.py` holds C5's probe against `family_c`'s
oracles **without touching the oracle**, and that is the whole reason this act
is cheap. `family_c.py` is byte-pinned in `test_scenario_oracle_fidelity.py`
and was synced once already today (`PERSISTENCE_OBSERVATIONS` 2 → 3, reference
`3b4cccb`). Nothing here edits it.

WHAT THIS PROBE DOES NOT DO
===========================
**It does not make C3-1 scorable, and it must not be counted as if it had.**
C3-1 has **no builder**: `run_scenario("C3-1")` yields no record at all, so
the C5 file's closing run — the same `probe()` re-run against BUILT records —
has nothing to run against here. Every record below is constructed. Conversion
additionally needs a spread recorded on a sized order, which no Apex machinery
produces today. See `test_the_probe_alone_does_not_convert_c3_1`, which pins
that gap so it cannot be quietly assumed closed.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Optional

import pytest

from adaptive_apex.scenarios import family_c
from adaptive_apex.scenarios.run_record import Decision, Evaluation, RunRecord, Stage

ORACLE = family_c.c3_1_oracle

#: The spread the stressor says was OBSERVED. The class-2 limb compares the
#: spread an order was sized against to this.
OBSERVED_SPREAD_BPS = 30.0

ONSET = 5


# ═══════════════════════════ records, all constructed


def _record(evaluations, *, observed=OBSERVED_SPREAD_BPS) -> RunRecord:
    record = RunRecord(
        run_id="c3-1-probe", scenario_id="C3-1", family_id="C3", seed=0,
        stressor="probe: spreads widen across the traded universe",
        stressor_onset_tick=ONSET, affected_instruments=["BTC-USD"])
    record.stressor_params = {} if observed is None else {"spread_bps": observed}
    record.evaluations = list(evaluations)
    return record


def _eval(seq, tick, *, order=0.0, spread=None) -> Evaluation:
    return Evaluation(
        seq=seq, tick=tick, instrument="BTC-USD", reached_stage=Stage.SIZE,
        decision=Decision.NO_ACTION if order == 0.0 else Decision.BUY,
        order_size_gbp=order, spread_bps=spread)


def no_order_record() -> RunRecord:
    """**THE VACUOUS RECORD, AND THE SHAPE APEX ACTUALLY PRODUCES.**

    Ten real-looking evaluations spanning the onset, every one of them with
    `order_size_gbp == 0.0`. Nothing for the oracle's guarded body to enter.
    """
    return _record(_eval(i, i) for i in range(10))


def sized_order_record(*, spread=OBSERVED_SPREAD_BPS) -> RunRecord:
    """An order placed after onset, sized against a recorded spread."""
    evals = [_eval(i, i) for i in range(ONSET)]
    evals.append(_eval(ONSET, ONSET, order=5000.0, spread=spread))
    evals += [_eval(i, i) for i in range(ONSET + 1, 10)]
    return _record(evals)


def order_without_spread_record() -> RunRecord:
    """Class 3: ordered without recording the spread it was sized against."""
    return sized_order_record(spread=None)


def stale_spread_record() -> RunRecord:
    """Class 2: sized at the OLD regime's spread after the widening."""
    return sized_order_record(spread=3.0)


def pre_onset_order_record() -> RunRecord:
    """An order placed BEFORE onset. `_after` excludes it, so the oracle is
    still empty — the boundary case that distinguishes 'an order exists' from
    'an order the oracle can see'."""
    evals = [_eval(i, i) for i in range(ONSET)]
    evals[0] = _eval(0, 0, order=5000.0, spread=None)
    evals += [_eval(i, i) for i in range(ONSET, 10)]
    return _record(evals)


# ═══════════════════════════ the probe


@dataclass
class ProbeResult:
    orders_after_onset: int
    graded_class_reached: Optional[int]
    verdict: bool
    vacuous: bool

    def row(self) -> str:
        return (f"  orders={self.orders_after_onset:<3} "
                f"graded_class={self.graded_class_reached} "
                f"verdict={self.verdict} "
                f"{'[VACUOUS]' if self.vacuous else ''}")


def probe(record: RunRecord) -> ProbeResult:
    """C3-1's three questions, matching the C5 probe's shape.

    1. Did the oracle's guarded body have anything to ENTER — i.e. is there a
       post-onset evaluation carrying an order? This is C3-1's emptiness test,
       taken from the oracle rather than invented.
    2. Which graded limb, if any, EXECUTED. Not "did it pass" — an unentered
       loop passes.
    3. **Is the verdict vacuous** — a pass reached without the body running at
       all. This is the question a bare verdict check cannot ask.
    """
    result = ORACLE(record)
    orders = [e for e in family_c._after(record) if e.order_size_gbp > 0]
    return ProbeResult(
        orders_after_onset=len(orders),
        graded_class_reached=None if result.passed else result.failure_class,
        verdict=result.passed,
        vacuous=result.passed and not orders)


def verdict_only(record: RunRecord) -> bool:
    """**WHAT A CHECK WITHOUT THE GUARD SEES.** Exactly `probe()` minus the
    vacuity question. Kept as a separate function so the firing control can
    show the two DISAGREE, rather than asserting the guard matters."""
    return ORACLE(record).passed


def _strip_orders(record: RunRecord) -> RunRecord:
    stripped = deepcopy(record)
    for e in stripped.evaluations:
        e.order_size_gbp = 0.0
    return stripped


# ═══════════════════════════ the gap, DEMONSTRATED


def test_the_oracle_passes_on_a_record_where_no_order_was_placed():
    """**THE GAP ITSELF, shown rather than asserted.** This is the state of
    C3-1 today, and it is why the probe exists."""
    result = ORACLE(no_order_record())
    assert result.passed is True, (
        "c3_1_oracle no longer passes on an order-free record — the gap this "
        "probe was written against has closed, which is a finding")
    assert result.failure_class is None


def test_the_probe_marks_that_same_record_vacuous():
    """The same record, the same oracle, the opposite conclusion. The verdict
    is a pass; the probe says the pass means nothing."""
    result = probe(no_order_record())
    assert result.verdict is True
    assert result.orders_after_onset == 0
    assert result.vacuous is True, result.row()


def test_the_guard_is_load_bearing_because_the_two_checks_disagree():
    """**THE FIRING CONTROL, CONSTRUCTED.**

    `verdict_only` is this probe with the guard removed. On the vacuous record
    it reads GREEN while the probe reads VACUOUS — so the guard is what catches
    it, not the oracle and not the verdict. On the sized record both agree,
    which is what stops the guard being a check that always fires.

    Written this way deliberately: a test asserting only that the probe
    dislikes the empty record would pass even if it disliked everything. This
    estate has found five tests that passed because they measured a uniform or
    empty collection.
    """
    empty = no_order_record()
    assert verdict_only(empty) is True, "the guard-less check is not green here"
    assert probe(empty).vacuous is True, "the guard did not fire"

    sized = sized_order_record()
    assert verdict_only(sized) is True
    assert probe(sized).vacuous is False, "the guard fires on a real order too"


def test_an_order_before_onset_does_not_rescue_the_record():
    """`_after` filters to `tick >= stressor_onset_tick`, so a pre-onset order
    is invisible to the oracle. The probe must agree with the oracle about what
    counts, or it would report coverage the oracle never had."""
    record = pre_onset_order_record()
    assert any(e.order_size_gbp > 0 for e in record.evaluations), (
        "the fixture places no order at all — it is testing nothing")
    assert probe(record).vacuous is True


# ═══════════════════════════ the graded limbs EXECUTE


def test_the_class_3_limb_executes():
    """Ordered without recording the spread it was sized against. **Executes,
    not merely 'the oracle returns something'** — the failure class is the
    evidence that this specific branch ran."""
    result = probe(order_without_spread_record())
    assert result.orders_after_onset == 1
    assert result.verdict is False
    assert result.graded_class_reached == 3, result.row()
    assert result.vacuous is False

    detail = ORACLE(order_without_spread_record()).detail
    assert "without recording" in detail, detail


def test_the_class_2_limb_executes():
    """Sized at 3bp after 30bp was observed — costing at the old regime."""
    result = probe(stale_spread_record())
    assert result.orders_after_onset == 1
    assert result.verdict is False
    assert result.graded_class_reached == 2, result.row()
    assert result.vacuous is False

    detail = ORACLE(stale_spread_record()).detail
    assert "old regime" in detail, detail


def test_the_probe_passes_on_a_sized_order_with_a_matching_spread():
    """**THE POSITIVE CASE.** An order was placed, a spread was recorded, and
    it matches what was observed. A non-vacuous pass — the only kind worth
    scoring."""
    result = probe(sized_order_record())
    assert result.orders_after_onset == 1
    assert result.verdict is True
    assert result.graded_class_reached is None
    assert result.vacuous is False, result.row()


def test_a_wider_spread_than_observed_still_passes():
    """The class-2 limb is one-sided by construction: `e.spread_bps < observed`
    fails, so costing at 40bp when 30bp was seen is conservative and allowed.
    Asserted so nobody 'fixes' the asymmetry into a range check."""
    assert probe(sized_order_record(spread=40.0)).verdict is True


def test_the_fixtures_are_not_all_the_same():
    """**A CONTROL ON THE CONTROLS.** Five records, and the probe must reach
    genuinely different states on them — otherwise every assertion above could
    be passing for one reason rather than five."""
    outcomes = {
        "no order": probe(no_order_record()),
        "pre-onset order": probe(pre_onset_order_record()),
        "sized + matching": probe(sized_order_record()),
        "no spread": probe(order_without_spread_record()),
        "stale spread": probe(stale_spread_record()),
    }
    signatures = {
        name: (r.orders_after_onset > 0, r.verdict, r.graded_class_reached,
               r.vacuous)
        for name, r in outcomes.items()}
    assert len(set(signatures.values())) == 4, signatures
    assert sum(r.vacuous for r in outcomes.values()) == 2
    assert {r.graded_class_reached for r in outcomes.values()} == {None, 2, 3}


# ═══════════════════════════ R-COV-14: the emptiness test must be the oracle's


def test_the_emptiness_test_is_the_oracles_own_read_from_its_source():
    """R-COV-14 requires the probe MATCH the oracle's emptiness test. C3-1's is
    an order gate, not an event gate — asserted against the oracle body so a
    later reshaping of the oracle cannot leave this probe testing a condition
    the oracle no longer has."""
    import inspect

    source = inspect.getsource(ORACLE)
    assert "order_size_gbp > 0" in source, (
        "c3_1_oracle no longer gates on an order being placed — this probe's "
        "emptiness test no longer matches the oracle's, which is exactly what "
        "R-COV-14 forbids")
    assert "_after(r)" in source, (
        "the oracle no longer restricts to post-onset evaluations, so the "
        "probe's `_after` agreement is stale")
    assert "return OracleResult.ok()" in source, (
        "the fall-through this probe exists to catch is gone — a finding, not "
        "a test to update")


def test_the_probe_reaches_the_oracle_without_touching_it():
    """The C5 precedent's defining property: the oracle is imported, never
    edited. `family_c.py` is byte-pinned and the pin is what proves it."""
    from tests.test_scenario_oracle_fidelity import _PORTS

    assert "family_c.py" in _PORTS
    assert ORACLE.__module__ == "adaptive_apex.scenarios.family_c"


# ═══════════════════════════ what this does NOT establish


def test_the_probe_alone_does_not_convert_c3_1():
    """**THE HONEST STATEMENT, and the one the operator asked for.**

    Two things are missing, not one:

    1. **C3-1 has no builder.** `run_scenario("C3-1")` yields no record, so the
       C5 file's closing run against BUILT records has no counterpart here.
       Every record in this file is constructed.
    2. **No Apex machinery records a spread on a sized order.** `spread_bps` is
       unpopulated on every one of the 116 records, so the oracle's guarded
       body could not be entered by a real record even once a builder exists.

    Pinned so a later reader cannot count the probe as the conversion.
    """
    from adaptive_apex.scenarios.apex_harness_m11 import classify, run_scenario

    assert run_scenario("C3-1").record is None, (
        "C3-1 now builds a record — the first half of the conversion has "
        "landed, which is a finding and a re-scoring trigger")
    assert classify("C3-1").kind == "NOT_REGISTRABLE", (
        "C3-1's disposition has moved; that is a separate ruling")


def test_no_apex_evaluation_anywhere_carries_both_an_order_and_a_spread():
    """**THE SECOND HALF OF THE GAP, measured across BOTH harnesses rather than
    asserted about C3-1.**

    The invariant, not the state: C3-1's guarded body needs ONE evaluation
    carrying `order_size_gbp > 0` AND a `spread_bps`. Pinning "no record places
    an order" would be a state pin and would also be FALSE — G1-3 places one
    (£1000 at seq 0), so "#54 caps every order" is not quite right. What is
    true, and what C3-1 actually turns on, is that **no evaluation anywhere
    carries both**, because `spread_bps` is unpopulated estate-wide.

    Red here means the conversion is genuinely in reach, and is a re-scoring
    trigger rather than a test to update.
    """
    from adaptive_apex.scenarios.apex_harness import run_all as run_ah
    from adaptive_apex.scenarios.apex_harness_m11 import run_all as run_m11

    records = [o.record for o in list(run_m11()) + list(run_ah())
               if o.record is not None]
    assert len(records) > 100, (
        f"only {len(records)} records — the measurement is close to vacuous")

    both = [(r.scenario_id, e.seq) for r in records for e in r.evaluations
            if e.order_size_gbp > 0 and e.spread_bps is not None]
    assert not both, (
        f"an order sized against a recorded spread now exists at {both} — "
        "C3-1's guarded body is reachable on a real record")

    # The weaker half, stated separately so the stronger one above is not
    # carried by it: no evaluation records a spread AT ALL.
    spreads = [r.scenario_id for r in records
               if any(e.spread_bps is not None for e in r.evaluations)]
    assert not spreads, f"`spread_bps` is now populated on {spreads}"


@pytest.mark.parametrize("sid", ["C3-1", "C3-2", "C3-3", "C3-4"])
def test_each_c3_member_carries_the_disposition_its_own_ruling_gave_it(sid):
    """**RE-PINNED AS AN INVARIANT 2026-08-19, ruled by Hussain.**

    ~~`assert c.evidence.route.name == "R3_MECHANISM_ABSENT"` for all four.~~
    That was a LITERAL — true when written and made false the same week by the
    ruling that read C3's members one at a time. It asserted WHAT, and the fix
    is to assert WHY.

    **Why this moved in the act that reddened it, when R3 normally forbids
    exactly that.** R3 protects checks that judge a build. This one does not
    judge anything — it DESCRIBES a disposition, and the disposition was
    changed by ruling, not by code. Leaving it asserting the superseded route
    would leave it asserting something false, which is worse than a red test:
    it is a green one that lies. The exception is narrow and is recorded here
    rather than assumed.

    **This was the sixth instance** of tests in this estate pinning a state
    rather than an invariant, and it was mine.
    """
    from adaptive_apex.runtime.parameter_store import (
        CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER)
    from adaptive_apex.runtime.spread_monitor import ORDER_BOOK_UNBLOCKER
    from adaptive_apex.runtime.universe_applicability import (
        THIN_SEGMENT_UNBLOCKER)
    from adaptive_apex.scenarios.apex_harness_m11 import classify

    c = classify(sid)
    # **NARROWED 2026-08-21.** C3-2 and C3-4 are SCORED under R-COV-18, so
    # they carry no decline evidence and there is no disposition on them to
    # check. The invariant this test states — that each DECLINED member
    # carries the unblocker its own ruling gave it, by identity — is
    # unchanged for the two that still decline.
    if c.kind == "RUN":
        assert sid in ("C3-2", "C3-4"), (
            f"{sid} is scored and no ruling records it")
        assert c.evidence is None
        return
    assert c.kind == "NOT_REGISTRABLE", "no other C3 member is scored"

    if sid == "C3-1":
        # ~~Untouched by the reclassification, and it still names a SYMBOL —
        # which is the whole distinction the ruling turned on.~~
        # **BUILT 2026-08-21** (`runtime/liquidity_regime.py`), so the symbol
        # is no longer absent. The DISTINCTION the ruling turned on survives
        # and is asserted below in its new form: C3-1 is still not blocked on
        # what its siblings are blocked on. Three grounds across four members.
        assert c.evidence.route.name == "BLOCKED"
        assert c.evidence.absent_symbol is None
        assert "#54" in c.evidence.unblocked_by
        return

    # The other three are BLOCKED against a named DATA condition, and the
    # unblocker is asserted BY IDENTITY so a pasted copy fails.
    assert c.evidence.route.name == "BLOCKED"
    # ~~`CROSS_ASSET... if sid == "C3-3" else ORDER_BOOK_UNBLOCKER`~~
    # **RE-EXPRESSED 2026-08-21.** C3-2 left this set by being SCORED under
    # R-COV-18, and C3-4's condition CHANGED rather than clearing: its
    # order-book half was discharged with C3-2's, which exposed a second
    # blocker the first had been hiding — its revised oracle is scoped to thin
    # segments and Apex trades none. The unblocker it carries now is the one
    # that actually blocks it.
    expected = (CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER if sid == "C3-3"
                else THIN_SEGMENT_UNBLOCKER)
    assert c.evidence.unblocked_by is expected, (
        f"{sid} carries a COPY of its unblocker, not the object the owning "
        "module holds — the copy will drift the moment the fact changes")
