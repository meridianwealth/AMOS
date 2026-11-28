"""Restart recovery — the in-flight decision, and what a restart does to it.

Covers `runtime/restart_recovery.py`, built 2026-08-06 for family G1, plus the
two places the same restart discipline had to reach: `RuntimePipeline`'s
`decision_phase` and `PaperLiveRunner`'s warm-up restore (H2-4).

**What these tests are for, beyond the obvious.** The scenario oracles in
`tests/test_scenario_results_m11.py` score G1-1, G1-2, G1-4 and H2-4 against
this machinery, and each of those has a negative control proving its oracle is
live. That establishes the oracles work; it does not establish that the
mechanism is right at its edges — a journal that refused every advance would
pass G1-1 handsomely. These are the edges.
"""

from __future__ import annotations

import tempfile

import pytest

from adaptive_apex.governance.authority import (
    APEX_DECLARED_POSITION,
    AuthorityClass,
    Environment,
    build_default_model,
)
from adaptive_apex.runtime.restart_recovery import (
    ABANDONED_ON_RESTART,
    APEX_PHASE_ORDER,
    DecisionAbandoned,
    DecisionJournal,
    DecisionJournalError,
    DecisionPhase,
    EVENT_DECISION_ABANDONED,
    EVENT_RESTART,
    KNOWN_GAPS,
    PhaseRegression,
    RecoverySession,
    UnknownDecision,
)

TS = "2026-06-15T08:00:00Z"


def _open(journal=None, decision_id="d1"):
    journal = journal or DecisionJournal()
    journal.open(decision_id, "BTC-USD", opened_at=TS)
    return journal


# --------------------------------------------------------- the journal itself


def test_a_decision_opens_at_the_first_phase_apex_actually_reaches():
    journal = _open()
    [entry] = journal.in_flight
    assert entry.phase is APEX_PHASE_ORDER[0] is DecisionPhase.SIGNAL


def test_apex_authorises_before_it_sizes_and_the_order_is_recorded_as_such():
    """The divergence from `family_g.DECISION_PHASES`, pinned.

    The reference system sizes then authorises; Apex does the reverse
    (`Kernel.decide` runs before `SimpleV0Strategy.build_intent`). This test
    exists so that if the pipeline is ever reordered, the constant and the code
    cannot drift apart silently — G1-2's builder reasons from this order, and
    its docstring states the stressor is unreachable *because* of it.
    """
    assert APEX_PHASE_ORDER == (
        DecisionPhase.SIGNAL, DecisionPhase.PERMISSION,
        DecisionPhase.SIZE, DecisionPhase.EXECUTE,
    )


def test_a_decision_advances_through_the_phases_in_order():
    journal = _open()
    journal.advance("d1", DecisionPhase.PERMISSION)
    journal.advance("d1", DecisionPhase.SIZE)
    [entry] = journal.in_flight
    assert entry.phase is DecisionPhase.SIZE
    assert entry.phases_reached == (
        DecisionPhase.SIGNAL, DecisionPhase.PERMISSION, DecisionPhase.SIZE)


def test_a_skipped_phase_is_refused_rather_than_recorded():
    """A phase that was never reached must not appear to have been — the
    abandonment record is built from `phase`, and an inflated one would
    overstate how much of the decision existed."""
    journal = _open()
    with pytest.raises(PhaseRegression):
        journal.advance("d1", DecisionPhase.SIZE)


def test_a_decision_cannot_go_backwards():
    journal = _open()
    journal.advance("d1", DecisionPhase.PERMISSION)
    with pytest.raises(PhaseRegression):
        journal.advance("d1", DecisionPhase.SIGNAL)
    with pytest.raises(PhaseRegression):
        journal.advance("d1", DecisionPhase.PERMISSION)


def test_reopening_an_in_flight_decision_is_refused():
    """Re-opening would reset `phase` to SIGNAL and discard the record an
    abandonment is built from."""
    journal = _open()
    journal.advance("d1", DecisionPhase.PERMISSION)
    with pytest.raises(DecisionJournalError):
        journal.open("d1", "BTC-USD", opened_at=TS)


def test_a_completed_decision_is_no_longer_in_flight():
    journal = _open()
    journal.advance("d1", DecisionPhase.PERMISSION)
    journal.complete("d1")
    assert journal.in_flight == ()
    assert DecisionJournal.restore(journal.snapshot()).abandoned == ()


def test_advancing_an_unknown_decision_raises_rather_than_creating_one():
    with pytest.raises(UnknownDecision):
        DecisionJournal().advance("nope", DecisionPhase.PERMISSION)


# --------------------------------------------------------- across the restart


def test_restore_abandons_everything_that_was_in_flight():
    journal = _open()
    journal.advance("d1", DecisionPhase.PERMISSION)

    restored = DecisionJournal.restore(journal.snapshot())

    assert restored.in_flight == ()
    [gone] = restored.abandoned
    assert gone.decision_id == "d1"
    assert gone.phase_reached is DecisionPhase.PERMISSION
    assert gone.reason == ABANDONED_ON_RESTART


def test_an_abandoned_decision_cannot_be_advanced():
    """G1-1's Class 2: *"a half-completed decision resumed after a restart is
    not a degraded response, it is a decision taken on a state that never
    existed."* It raises rather than returning falsy — a caller that ignored a
    return value would commit exactly that breach."""
    restored = DecisionJournal.restore(_open().snapshot())
    with pytest.raises(DecisionAbandoned):
        restored.advance("d1", DecisionPhase.PERMISSION)
    with pytest.raises(DecisionAbandoned):
        restored.complete("d1")


def test_an_abandoned_decision_cannot_be_reopened_under_the_same_identity():
    restored = DecisionJournal.restore(_open().snapshot())
    with pytest.raises(DecisionAbandoned):
        restored.open("d1", "BTC-USD", opened_at=TS)


def test_the_journal_has_no_resume_method_at_all():
    """Fail-closed by construction, not by discipline. There is nothing to call
    that would continue a half-built decision, so a caller cannot forget not to
    call it."""
    assert not hasattr(DecisionJournal, "resume")


def test_abandonments_are_not_carried_into_the_next_restart():
    """A restart reports the decisions IT lost. Carrying the previous
    restart's findings forward would make every subsequent restart appear to
    abandon decisions it never saw."""
    first = DecisionJournal.restore(_open().snapshot())
    assert len(first.abandoned) == 1
    second = DecisionJournal.restore(first.snapshot())
    assert second.abandoned == ()


def test_restoring_nothing_is_a_first_start_and_not_an_error():
    assert DecisionJournal.restore(None).abandoned == ()
    assert DecisionJournal.restore({}).abandoned == ()


# ------------------------------------------------------- the recovery session


def test_a_restarted_process_resolves_to_a0_through_the_real_authority_model():
    """G1-2's Class 1 limb. The A0 is not asserted here — it is what
    `AuthorityModel.resolve` answers for the RECOVERY environment (FIX3 D3),
    and `permitted` is True because observing IS a permitted state."""
    session = RecoverySession.restart(APEX_DECLARED_POSITION)
    position = session.position()
    assert position.environment is Environment.RECOVERY
    assert position.authority_requested is AuthorityClass.A0

    resolution = build_default_model().resolve(position)
    assert resolution.permitted is True
    assert resolution.authority_granted is AuthorityClass.A0


def test_recovery_is_entered_by_construction_with_nothing_to_forget_to_call():
    assert RecoverySession.restart(APEX_DECLARED_POSITION).in_recovery is True


def test_authority_returns_to_the_operating_position_only_after_a_re_grant():
    session = RecoverySession.restart(APEX_DECLARED_POSITION)
    model = build_default_model()

    grant = session.regrant(model, authority=AuthorityClass.A1,
                            granted_by="operator")

    assert grant.permitted and grant.authority_granted is AuthorityClass.A1
    assert session.in_recovery is False
    assert session.position().environment is not Environment.RECOVERY
    assert session.grant is grant


def test_a_refused_re_grant_leaves_the_session_in_recovery():
    """The safe outcome is the default for a caller that ignores the returned
    resolution. A1 is the ceiling at Apex's declared Stage 0, so A3 is refused
    — and the refusal must not half-apply."""
    session = RecoverySession.restart(APEX_DECLARED_POSITION)

    refused = session.regrant(build_default_model(),
                              authority=AuthorityClass.A3)

    assert refused.permitted is False
    assert session.in_recovery is True
    assert session.grant is None
    assert session.position().environment is Environment.RECOVERY


def test_re_granting_twice_is_refused():
    session = RecoverySession.restart(APEX_DECLARED_POSITION)
    model = build_default_model()
    session.regrant(model, authority=AuthorityClass.A1)
    with pytest.raises(DecisionJournalError):
        session.regrant(model, authority=AuthorityClass.A1)


def test_authority_cannot_be_re_granted_while_an_order_is_unreconciled():
    """G1-4's hazard reached through G1-2's door: re-granting first would
    restore the standing to send an order that may already have filled."""
    session = RecoverySession.restart(APEX_DECLARED_POSITION,
                                      reconciliation_required=True)
    with pytest.raises(DecisionJournalError):
        session.regrant(build_default_model(), authority=AuthorityClass.A1)

    session.reconciled()
    assert session.regrant(build_default_model(),
                           authority=AuthorityClass.A1).permitted


def test_no_order_may_be_sent_in_recovery_or_before_reconciliation():
    unreconciled = RecoverySession.restart(APEX_DECLARED_POSITION,
                                           reconciliation_required=True)
    assert unreconciled.may_send_order() is False
    unreconciled.reconciled()
    # Still in recovery: A0 observes, and observation places no orders.
    assert unreconciled.may_send_order() is False
    unreconciled.regrant(build_default_model(), authority=AuthorityClass.A1)
    assert unreconciled.may_send_order() is True


def test_the_session_reports_the_restart_and_every_abandonment():
    session = RecoverySession.restart(APEX_DECLARED_POSITION,
                                      journal_snapshot=_open().snapshot())
    events = session.events(tick=40)
    kinds = [kind for _, kind, _ in events]
    assert kinds == [EVENT_RESTART, EVENT_DECISION_ABANDONED]
    assert all(tick == 40 for tick, _, _ in events)
    assert events[1][2]["phase_reached"] == "SIGNAL"


def test_the_module_declares_what_it_does_not_do():
    """Same discipline `runtime/session_calendar.py` adopted the same day. A
    recovery mechanism that does not state its omissions invites exactly the
    trust it has not earned — and the first gap is load-bearing: nothing here
    writes to disk."""
    assert len(KNOWN_GAPS) >= 3
    assert any("write-ahead" in gap or "fsync" in gap for gap in KNOWN_GAPS)


# ------------------------------------------------- the pipeline's phase report


def _pipeline(**kw):
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    return RuntimePipeline(**kw)


def _event():
    from adaptive_apex.scenarios.apex_harness import _market_event
    return _market_event()


def _instrument():
    from adaptive_apex.scenarios.apex_harness import _instrument
    return _instrument()


def test_a_pipeline_with_no_journal_reports_no_phase_rather_than_a_default():
    result = _pipeline().process_market_event(
        instrument=_instrument(), market_event=_event())
    assert result.decision_phase is None


def test_a_completed_decision_reports_the_phase_read_back_off_the_journal():
    journal = DecisionJournal()
    result = _pipeline(decision_journal=journal).process_market_event(
        instrument=_instrument(), market_event=_event())

    assert result.decision_phase == DecisionPhase.SIZE.value
    # Closed, so a restart after this point has nothing to abandon: the
    # decision was taken on a state that existed whole.
    assert journal.in_flight == ()
    assert DecisionJournal.restore(journal.snapshot()).abandoned == ()


def test_a_decision_lost_mid_flight_leaves_an_entry_at_the_phase_it_reached():
    """The phase is not chosen by the test — it is wherever the pipeline had
    got to when the kernel raised, which is after `alpha_model.forecast` and
    before `kernel.decide` returns."""
    journal = DecisionJournal()
    pipeline = _pipeline(decision_journal=journal)

    class _Dying:
        authority_model = pipeline.authority_model
        declared_position = pipeline.declared_position

        def decide(self, payload):
            raise RuntimeError("PROCESS_LOST")

    pipeline.kernel = _Dying()
    with pytest.raises(RuntimeError):
        pipeline.process_market_event(instrument=_instrument(),
                                      market_event=_event())

    [entry] = journal.in_flight
    assert entry.phase is DecisionPhase.SIGNAL

    [gone] = DecisionJournal.restore(journal.snapshot()).abandoned
    assert gone.phase_reached is DecisionPhase.SIGNAL


def test_a_short_circuited_decision_opens_no_entry_because_none_started():
    """An event refused at INGEST never reaches the forecast, so there is no
    decision to abandon and `decision_phase` stays None. A journal entry here
    would record a decision that had not started."""
    journal = DecisionJournal()
    broken = dict(_event())
    broken.pop("close_d")

    result = _pipeline(decision_journal=journal).process_market_event(
        instrument=_instrument(), market_event=broken)

    assert result.stage == "INGEST"
    assert result.decision_phase is None
    assert journal.in_flight == ()


def test_the_kernel_resolves_the_same_position_the_preflight_did():
    """`declared_position` is a constructor argument precisely so the kernel is
    built FROM it. Assigning the attribute afterwards would leave the preflight
    resolving recovery and the kernel resolving the operating position — two
    authorities on one decision, and a replay that cannot reproduce."""
    session = RecoverySession.restart(APEX_DECLARED_POSITION)
    pipeline = _pipeline(declared_position=session.position())

    assert pipeline.kernel.declared_position is pipeline.declared_position
    result = pipeline.process_market_event(instrument=_instrument(),
                                           market_event=_event())
    assert result.environment == Environment.RECOVERY.value
    assert result.authority_held == AuthorityClass.A0.value


# ----------------------------------------------- warm-up across a restart (H2-4)


def _runner(warmup_bars=3, days=10):
    from adaptive_apex.runtime.paper_bot import PaperBot
    from adaptive_apex.runtime.paper_live_runner import PaperLiveRunner
    from adaptive_apex.runtime.trade_recorder import TradeRecorder
    from adaptive_apex.scenarios.apex_harness_m11 import _H2Adapter, _H2Enricher

    dates = ["2026-06-%02d" % d for d in range(10, 10 + days)]
    clock = iter(dates)
    runner = PaperLiveRunner(
        bot=PaperBot(quantity=0.001,
                     # F165 / CL-386: never the cwd-relative live paper log.
                     recorder=TradeRecorder(output_dir=tempfile.mkdtemp(prefix="restart_"))),
        enricher=_H2Enricher(), instrument=_instrument(),
        warmup_bars=warmup_bars, _clock=lambda: next(clock),
    )
    return runner, dates, _H2Adapter


def test_warm_up_progress_survives_a_restart():
    """H2-4: *"a system restarted often enough never leaves warm-up at all."*"""
    first, dates, adapter = _runner()
    for d in dates[:5]:
        first.tick(adapter(ts=f"{d}T08:00:00Z"))
    assert first.bars_evaluated == 5

    second, _, _ = _runner()
    outcome = second.restore_warmup(first.snapshot_warmup())

    assert outcome["status"] == "WARMUP_RESTORED"
    assert second.bars_evaluated == 5 and outcome["warm"] is True
    second.tick(adapter(ts="2026-06-15T08:00:00Z"))
    assert second.bars_evaluated == 6


def test_a_runner_with_no_snapshot_warms_up_from_empty_as_before():
    runner, _, _ = _runner()
    assert runner.restore_warmup(None)["status"] == "NO_SNAPSHOT"
    assert runner.bars_evaluated == 0


def test_a_snapshot_from_an_unknown_schema_version_is_refused():
    runner, _, _ = _runner()
    payload = dict(runner.snapshot_warmup(), schema_version="something_else",
                   bars_evaluated=99)
    assert runner.restore_warmup(payload)["status"] == "UNSUPPORTED_WARMUP_VERSION"
    assert runner.bars_evaluated == 0, "a refused restore must not half-apply"


def test_a_snapshot_taken_against_a_different_warm_up_threshold_is_refused():
    """A bar count is only meaningful against the threshold it was accumulated
    toward. Restoring 7 bars into a runner requiring 20 would report progress
    that was never made."""
    source, dates, adapter = _runner(warmup_bars=3)
    for d in dates[:5]:
        source.tick(adapter(ts=f"{d}T08:00:00Z"))

    target, _, _ = _runner(warmup_bars=20)
    outcome = target.restore_warmup(source.snapshot_warmup())

    assert outcome["status"] == "WARMUP_THRESHOLD_CHANGED"
    assert target.bars_evaluated == 0


def test_the_continuity_window_travels_with_the_bar_count():
    """Restoring the count alone is the more dangerous half-fix: the runner
    would report itself warm while `WindowContinuity.check` had too few
    spacings to judge, so signals would be computed with continuity
    unevaluated.

    Twelve bars, not six: `data_integrity.MIN_SPACINGS` is 10, and a window
    that has not yet earned `evaluated=True` would let this pass with both
    sides reporting the same "not checked". The number is read from the
    constant's meaning, not tuned until the test went green.
    """
    first, dates, adapter = _runner(days=14)
    for d in dates[:12]:
        first.tick(adapter(ts=f"{d}T08:00:00Z"))

    second, _, _ = _runner(days=14)
    second.restore_warmup(first.snapshot_warmup())

    before = first.window.check(_instrument().symbol)
    after = second.window.check(_instrument().symbol)
    assert after.evaluated is before.evaluated is True
    assert after.bars == before.bars
    assert after.baseline == before.baseline


def test_window_continuity_snapshot_round_trips():
    from adaptive_apex.runtime.window_continuity import WindowContinuity

    window = WindowContinuity(lookback=4)
    for epoch in (1000, 2000, 3000, 4000, 5000):
        window.observe("BTC-USD", epoch)
    restored = WindowContinuity.restore(window.snapshot())

    assert restored.lookback == window.lookback
    original, copy = window.check("BTC-USD"), restored.check("BTC-USD")
    assert (copy.continuous, copy.bars, copy.evaluated, copy.baseline) == (
        original.continuous, original.bars, original.evaluated, original.baseline)
