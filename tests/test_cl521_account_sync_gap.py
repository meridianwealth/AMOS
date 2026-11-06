"""R-CL521-1 clause (vii): a minimum time between counted disagreements, so K_MISSES
means what it was measured to mean at any reconcile cadence. The gate is
`scripts/mc_cl521_account_sync_gap.py`.
"""
from __future__ import annotations

from adaptive_apex.runtime import account_sync as sync

SYM = "BTC-USD"


def _bad(s, now):
    return s.assess({"verdicts": [{"kind": sync.MISSING_LOCALLY, "identity": SYM}]},
                    venue_positions=[{"symbol": SYM, "quantity": 1.0}], local_positions=[],
                    venue_orders=[], local_order_ids=set(), now=now)


def _good(s, now):
    return s.assess({"verdicts": []}, venue_positions=[], local_positions=[], venue_orders=[],
                    local_order_ids=set(), now=now)


def test_two_misses_inside_the_gap_do_not_repair_and_the_gate_stays_held():
    s = sync.AccountSync()
    first, second = _bad(s, 0.0), _bad(s, 5.0)
    assert not first.repairs and not second.repairs
    assert second.runs[SYM] == 1
    assert not first.agrees and not second.agrees


def test_a_miss_past_the_gap_counts_and_repairs():
    s = sync.AccountSync()
    _bad(s, 0.0)
    r = _bad(s, sync.MIN_COUNT_GAP_S)
    assert r.runs[SYM] == 2 and [x.action for x in r.repairs] == [sync.ADOPT_POSITION]


def test_todays_cadence_counts_every_pass():
    s = sync.AccountSync()
    _bad(s, 0.0)
    assert _bad(s, 60.0).repairs


def test_with_no_clock_every_pass_counts_as_before():
    s = sync.AccountSync()
    _bad(s, None)
    assert _bad(s, None).repairs


def test_an_agreeing_pass_restarts_the_run_and_its_clock():
    s = sync.AccountSync()
    _bad(s, 0.0)
    _good(s, 30.0)
    assert s.counted_at == {} and s.runs == {}
    r = _bad(s, 100.0)
    assert r.runs[SYM] == 1 and not r.repairs


def test_a_cleared_run_counts_again_at_once():
    """`live_bot` clears `runs` after a repair: a stale stamp must not hold the next
    disagreement's first count."""
    s = sync.AccountSync()
    _bad(s, 0.0)
    s.runs.clear()
    assert _bad(s, 1.0).runs[SYM] == 1


def test_an_injected_clock_is_what_turns_the_gap_on():
    t = iter((0.0, 5.0, 60.0))
    s = sync.AccountSync(clock=lambda: next(t))
    assert not _bad(s, None).repairs
    assert not _bad(s, None).repairs
    assert _bad(s, None).repairs


def test_a_bot_built_as_today_counts_every_pass_whatever_its_own_clock_reads():
    """Today's runner hands `LiveBot` a clock and no `account_sync`. The bot's clock
    must not reach the count, so today's path is unchanged byte for byte."""
    from adaptive_apex.runtime.live_bot import LiveBot
    import inspect
    assert sync.AccountSync().clock is None
    assert "now=" not in inspect.getsource(LiveBot.reconcile)


def test_the_gap_is_per_identity():
    s = sync.AccountSync()
    _bad(s, 0.0)
    r = s.assess({"verdicts": [{"kind": sync.MISSING_LOCALLY, "identity": SYM},
                               {"kind": sync.MISSING_LOCALLY, "identity": "ETH-USD"}]},
                 venue_positions=[], local_positions=[], venue_orders=[],
                 local_order_ids=set(), now=10.0)
    assert r.runs == {SYM: 1, "ETH-USD": 1}
