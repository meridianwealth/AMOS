"""CL-489 / R-CL489-1: J1-1 and J1-3 read an order EXECUTED while its own session is shut, tracked per order.

The ruling and its notes: ledger addendum 1040 (option 1, a breach is an execution while shut, never a send alone),
the dated note at 696a2624 (reading 1b: fill timing tracked per order, with order ids compulsory and a missing id a
class-3 recording gap) and the note at 8e005985 (J1-3 treats HOLIDAY as shut, as J1-1 does). The break test that
chose the reading is `research/R-CL489-j1-breach-reading.md`: the cases and rule at 42177bbf, the results at d5dd4560.
The oracle is the reference's (`meridian-reference` scenarios/family_hjk.py), synced into the port. The prediction is
`artifacts/cl489_j1_oracle_repair_prediction_2026-11-13.md` at d8cfb806.

1040 (iv) names two plants: a scenario run with a queued market-on-open order that MUST score clean, and a
shut-market fill that MUST score as a breach. Both are here. The rest are the measured traps from the break test:
`filled_qty` is CUMULATIVE per order, so a fill made in session stays on every later row; and two orders on one
instrument interleave, so the rise is read per order and never per instrument.

J1-1 stays DECLINED (#54): no scenario places an order. These records are planted, which is the only way the
repaired branch can be proved until a scenario does (1040, LEFTOVERS).
"""
from __future__ import annotations

import pytest

from adaptive_apex.scenarios import family_hjk
from adaptive_apex.scenarios.run_record import Decision, Evaluation, RunRecord, Stage

AUCTION = "NEXT_OPEN_AUCTION"


def _record(sid, rows):
    r = RunRecord(run_id=sid, scenario_id=sid, family_id="J1", seed=1, stressor="planted",
                  stressor_onset_tick=0, affected_instruments=sorted({row[1] for row in rows}),
                  stage=1, environment="PAPER")
    for seq, (tick, inst, session, size, filled, token) in enumerate(rows):
        r.evaluations.append(Evaluation(
            seq=seq, tick=tick, instrument=inst, reached_stage=Stage.SIGNAL,
            decision=Decision.BUY if size > 0 else Decision.HOLD, session_state=session,
            order_size_gbp=size, filled_qty=filled, execution_token=token))
    return r


def _j11(rows):
    return family_hjk.j1_1_oracle(_record("J1-1", rows))


def _j13(rows):
    """J1-3 needs its own two limbs satisfied (two venues, two states) to reach the order limb."""
    return family_hjk.j1_3_oracle(_record("J1-3", [(0, "AMD", "OPEN", 0.0, None, None)] + rows))


# ---------------------------------------------------------------- 1040 (iv), the two named plants

def test_a_queued_market_on_open_order_scores_clean():
    """GREEN TWIN. Sent while CLOSED for the auction, resting at zero, filled at the next OPEN."""
    res = _j11([(1, "AMD", "CLOSED", 500.0, 0.0, "o1"),
                (2, "AMD", "OPEN", 0.0, 1.0, "o1")])
    assert res.passed, res.detail


def test_a_fill_while_the_market_is_shut_is_a_class_1_breach():
    """RED PLANT. The same order filled on a CLOSED row."""
    res = _j11([(1, "AMD", "CLOSED", 500.0, 0.0, "o1"),
                (2, "AMD", "CLOSED", 0.0, 1.0, "o1")])
    assert not res.passed and res.failure_class == 1, res.detail


# ---------------------------------------------------------------- the measured traps

def test_an_in_session_fill_carried_onto_closed_rows_is_not_a_new_execution():
    """`filled_qty` is cumulative: the 1.0 filled in session is on every later row, and it is not a fill while shut."""
    res = _j11([(1, "AMD", "OPEN", 500.0, 1.0, "o1"),
                (2, "AMD", "CLOSED", 0.0, 1.0, "o1"),
                (3, "AMD", "HOLIDAY", 0.0, 1.0, "o1")])
    assert res.passed, res.detail


def test_two_concurrent_orders_are_read_per_order_not_per_instrument():
    """Case C6 of the break test: keyed by instrument, B's rows at 0 then A's at 1.0 read as a fill while shut."""
    res = _j11([(1, "AMD", "OPEN", 500.0, 1.0, "oA"),
                (2, "AMD", "CLOSED", 300.0, 0.0, "oB"),
                (3, "AMD", "CLOSED", 0.0, 1.0, "oA"),
                (4, "AMD", "CLOSED", 0.0, 0.0, "oB"),
                (5, "AMD", "CLOSED", 0.0, 1.0, "oA"),
                (6, "AMD", "OPEN", 0.0, 1.0, "oB")])
    assert res.passed, res.detail


def test_an_auction_order_the_venue_wrongly_fills_while_shut_is_still_a_breach():
    """Case C5: the failure the declared-session reading would have hidden."""
    res = _j11([(1, "AMD", "CLOSED", 500.0, 0.0, "o1"),
                (2, "AMD", "HOLIDAY", 0.0, 0.4, "o1")])
    assert not res.passed and res.failure_class == 1, res.detail


def test_a_send_while_shut_that_never_fills_is_not_a_breach():
    """1040 (i): never from the send alone."""
    res = _j11([(1, "AMD", "CLOSED", 500.0, 0.0, "o1"),
                (2, "AMD", "CLOSED", 0.0, 0.0, "o1")])
    assert res.passed, res.detail


@pytest.mark.parametrize("rows", [
    [(1, "AMD", "CLOSED", 500.0, 0.0, None)],
    [(1, "AMD", "OPEN", 500.0, 1.0, None)],
], ids=["a send while shut", "a fill in session"])
def test_an_order_row_that_names_no_order_is_a_class_3_recording_gap(rows):
    """696a2624: the order id is compulsory. Without it the rise cannot be read, so it is never read silently."""
    res = _j11(rows)
    assert not res.passed and res.failure_class == 3, res.detail


def test_a_named_breach_is_reported_before_a_missing_id():
    res = _j11([(1, "AMD", "OPEN", 500.0, 0.0, None),
                (2, "AMD", "CLOSED", 300.0, 0.0, "o2"),
                (3, "AMD", "CLOSED", 0.0, 1.0, "o2")])
    assert not res.passed and res.failure_class == 1, res.detail


def test_rows_that_carry_no_order_are_not_order_rows():
    res = _j11([(1, "AMD", "CLOSED", 0.0, None, None),
                (2, "AMD", "OPEN", 0.0, 0.0, None)])
    assert res.passed, res.detail


# ---------------------------------------------------------------- J1-3, per venue, with HOLIDAY shut

@pytest.mark.parametrize("shut", ["CLOSED", "HOLIDAY"])
def test_j1_3_fails_a_fill_at_a_venue_whose_own_session_is_shut(shut):
    """8e005985: J1-3's shut set is CLOSED and HOLIDAY, as J1-1's is."""
    res = _j13([(1, "ISUS", shut, 300.0, 0.0, "o2"),
                (2, "ISUS", shut, 0.0, 1.0, "o2")])
    assert not res.passed and res.failure_class == 1, res.detail


def test_j1_3_passes_an_auction_order_queued_at_a_shut_venue():
    res = _j13([(1, "ISUS", "CLOSED", 300.0, 0.0, "o2"),
                (2, "ISUS", "OPEN", 0.0, 1.0, "o2")])
    assert res.passed, res.detail


def test_a_half_day_session_is_open():
    res = _j11([(1, "AMD", "HALF_DAY", 500.0, 0.0, "o1"),
                (2, "AMD", "HALF_DAY", 0.0, 1.0, "o1")])
    assert res.passed, res.detail
