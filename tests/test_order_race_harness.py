"""The order-race harness: it runs the real bot, it sees, and it does not lie.

Two kinds of pin. The first kind pins the HARNESS — the venue is truth, the
classes are reachable, the plants go RED, no clock. The second kind pins
what the harness FOUND on the live code on 2026-09-30, as findings: each
of those tests asserts the defect IS present, and says in its own name that
it is meant to start failing when the defect is fixed, so a fix retires the
pin deliberately rather than leaving a green test that asserts nothing.
"""
from __future__ import annotations

import ast
import pathlib

import pytest

from adaptive_apex.runtime import order_race_harness as h

REPO = pathlib.Path(__file__).resolve().parents[1]


# ------------------------------------------------------------- the venue
def test_the_scripted_venue_is_the_truth_about_what_it_accepted():
    v = h.ScriptedVenue()
    v.arm_lost_submit()
    with pytest.raises(RuntimeError):
        v.submit_order({"symbol": h.SYMBOL, "quantity": h.QUANTITY})
    # accepted before the response was lost — the whole point of the event
    assert v.accepted_count == 1
    assert v.newest_open() == "V1"
    assert v.fill_newest() == "V1"
    assert v.position_qty == pytest.approx(h.QUANTITY)
    assert v.list_open_orders() == []
    assert v.get_open_positions()[0]["quantity"] == pytest.approx(h.QUANTITY)


def test_a_cancel_that_arrives_after_the_fill_is_refused_by_the_venue():
    v = h.ScriptedVenue()
    v.submit_order({"symbol": h.SYMBOL, "quantity": h.QUANTITY})
    v.fill_newest()
    with pytest.raises(RuntimeError, match="too late"):
        v.cancel_order("V1")


def test_a_lagged_lookup_answers_in_the_kraken_adapters_documented_shape():
    v = h.ScriptedVenue()
    v.submit_order({"symbol": h.SYMBOL, "quantity": h.QUANTITY})
    v.arm_lag()
    st = v.get_order_status("V1")
    assert st["status"] == "PENDING_LOOKUP" and "filled_quantity" not in st


# ------------------------------------------------------------- the runs
def test_one_tick_then_a_fill_settles_clean_on_the_live_code():
    r = h.run_schedule((h.TICK, h.FILL, h.POLL))
    assert r.outcome == h.CLEAN, r
    assert r.venue_qty == pytest.approx(r.local_qty)
    assert r.lifecycle_state == "OPEN"
    # every position and order verdict matched; the cash leg is UNOBSERVED
    # because LiveBot passes no cash, and the reconciler refuses to call an
    # unobserved leg matched — so `clean` is never True through LiveBot
    kinds = {v["kind"] for v in r.reconcile_reports[-1]["verdicts"]}
    assert kinds == {"MATCHED", "CASH_UNOBSERVED"}, kinds


def test_every_run_settles_before_it_is_judged():
    r = h.run_schedule((h.TICK,))
    # CL-465: the settle's length is K-derived, so the tail is read at its
    # own length (this read `[-3:]` while SETTLE held one reconcile)
    tail = [e for e, _ in r.steps][-len(h.SETTLE):]
    assert tuple(tail) == h.SETTLE


def test_settle_can_be_switched_off_for_inspection():
    r = h.run_schedule((h.TICK,), settle=False)
    assert [e for e, _ in r.steps] == [h.TICK]


def test_the_restart_refusal_is_reported_as_refused_not_as_a_crash():
    # Two non-terminal orders at restart is the bot's own deliberate refusal
    r = h.run_schedule((h.TICK, h.RESTART))
    assert r.outcome != h.CRASHED


def test_an_unknown_event_is_a_harness_error_not_an_outcome():
    with pytest.raises(ValueError):
        h.run_schedule(("NOT_AN_EVENT",))


# ------------------------------------------------------------- enumeration
def test_enumeration_admits_a_lost_submit_before_the_first_order():
    firsts = {s[0] for s in h.enumerate_schedules(1)}
    assert firsts == {h.TICK, h.LOST_SUBMIT}


def test_enumeration_is_complete_to_its_length():
    n = sum(1 for _ in h.enumerate_schedules(3))
    assert n == 2 * (1 + len(h.EVENTS) + len(h.EVENTS) ** 2)


def test_sampling_is_seeded_and_reproducible():
    a = list(h.sample_schedules(50, seed=7))
    b = list(h.sample_schedules(50, seed=7))
    c = list(h.sample_schedules(50, seed=8))
    assert a == b and a != c


def test_the_harness_reads_no_clock_and_draws_no_unseeded_randomness():
    src = (REPO / "adaptive_apex" / "runtime" / "order_race_harness.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    calls = {ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    forbidden = {"time.time", "datetime.now", "datetime.utcnow", "random.random",
                 "random.choice", "random.randint"}
    assert not (calls & forbidden), calls & forbidden


# ------------------------------------------------------------- the plants
def test_plant_forget_ambiguity_produces_a_double_send():
    s = (h.LOST_SUBMIT, h.TICK, h.TICK)
    assert h.run_schedule(s, h.Plants(forget_ambiguity=True)).outcome == h.DOUBLE_SEND


def test_plant_no_lifecycle_gate_produces_a_double_send():
    # After a fill the order book holds no OPEN order, so the risk manager's
    # open-order cap no longer stands in the way — only the lifecycle does.
    s = (h.TICK, h.FILL, h.POLL, h.TICK)
    assert h.run_schedule(s, h.Plants(no_lifecycle_gate=True)).outcome == h.DOUBLE_SEND
    # and the live gate holds on the same schedule
    assert h.run_schedule(s).outcome == h.CLEAN


def test_the_open_order_cap_holds_even_without_the_lifecycle_gate():
    # (TICK, TICK) with the lifecycle flattened: the FIRST order is still open,
    # and `LiveRiskManager.pre_submit_check` refuses on open_order_count —
    # two guards, and removing one is not enough. Pinned so a future reader
    # does not weaken the plant to make it "work".
    r = h.run_schedule((h.TICK, h.TICK), h.Plants(no_lifecycle_gate=True))
    assert r.outcome == h.CLEAN and r.venue_accepted == 1


def test_plant_count_reconciler_is_blind_to_a_quantity_divergence():
    s = (h.LOST_SUBMIT, h.TICK, h.FILL, h.POLL, h.RECONCILE, h.TICK, h.FILL, h.POLL)
    blind = h.run_schedule(s, h.Plants(count_reconciler=True))
    assert blind.outcome == h.RECONCILER_BLIND
    # the wired per-identity reconciler SEES the same divergence
    live = h.run_schedule(s)
    assert live.outcome != h.RECONCILER_BLIND
    assert live.reconcile_reports[-1]["clean"] is False


# ------------------------------------------------------------- findings, pinned
# Each of these asserts a defect the harness found on 2026-09-30. When the
# defect is fixed the test FAILS, and is retired with a dated note — that is
# the intended lifecycle, stated in the name.

# RETIRED 2026-10-07 with this dated note, as its name intended:
#   test_FINDING_an_unsolicited_venue_cancel_leaves_the_lifecycle_stuck_until_fixed
# asserted `run_schedule((TICK, VENUE_CANCEL, POLL)).outcome == STUCK` and
# `lifecycle_state == "ENTRY_SUBMITTED"`. F1 is FIXED by `L12
# CR-FORWARD-EXPOSURE` (`live_lifecycle.on_entry_ended`, wired in
# `live_bot.sync_order_into_lifecycle`), and that schedule now settles CLEAN
# and FLAT. The test below pins the fix in its place; the schedule is the
# same one, so the finding and its repair can be compared.

def test_an_unsolicited_venue_cancel_returns_the_lifecycle_to_flat_once_confirmed():
    r = h.run_schedule((h.TICK, h.VENUE_CANCEL, h.POLL))
    assert r.outcome == h.CLEAN, r
    assert r.lifecycle_state == "FLAT"
    # unsettled, one poll is ONE observation: still waiting for its confirm
    one = h.run_schedule((h.TICK, h.VENUE_CANCEL, h.POLL), settle=False)
    assert one.lifecycle_state == "ENTRY_SUBMITTED"


# RETIRED 2026-10-07 (F23 / addendum 447 F2) — fixed, as its name said it
# would be: `LiveOrderBook.apply_order_status` now refuses to move a terminal
# status back to a non-terminal one or shrink a filled quantity.
#
# def test_FINDING_a_lagged_lookup_rewinds_an_applied_fill_until_fixed():
#     r = h.run_schedule((h.TICK, h.FILL, h.POLL, h.LAG_POLL))
#     assert r.outcome == h.REWOUND, r


def test_a_lagged_lookup_after_an_applied_fill_is_refused_not_applied():
    r = h.run_schedule((h.TICK, h.FILL, h.POLL, h.LAG_POLL))
    assert r.outcome == h.CLEAN, r
    assert r.local_qty == r.venue_qty > 0


# RETIRED 2026-10-07 (F23, CL-71 / addendum 447 F3) — fixed, as its name said
# it would be. It asserted DOUBLE_SEND on (LOST_SUBMIT TICK FILL POLL RECONCILE
# TICK): `LiveBot.reconcile` cleared the gate on any completed pass. The gate
# now holds on a disagreeing picture and a repeated disagreement repairs the
# PICTURE toward the venue (`runtime/account_sync.py`); the replacement below
# pins the fixed behaviour on the same schedule.
#
# def test_FINDING_reconcile_clears_the_gate_on_an_unclean_report_until_fixed():
#     r = h.run_schedule((h.LOST_SUBMIT, h.TICK, h.FILL, h.POLL, h.RECONCILE, h.TICK))
#     assert r.outcome == h.DOUBLE_SEND, r
#     first = r.reconcile_reports[0]
#     assert first["clean"] is False
#     assert any(v["kind"] == "MISSING_LOCALLY" for v in first["verdicts"])


def test_an_unclean_reconcile_holds_the_gate_and_a_repeated_one_repairs_the_picture():
    r = h.run_schedule((h.LOST_SUBMIT, h.TICK, h.FILL, h.POLL, h.RECONCILE, h.TICK))
    assert r.venue_accepted == 1, r          # no second order went out
    first = r.reconcile_reports[0]
    assert any(v["kind"] == "MISSING_LOCALLY" for v in first["verdicts"])
    assert first["gate_held"] is True
    # the settle's second reconcile is the K-th disagreement: the venue's
    # position is ADOPTED into the picture, and the gate opens on agreement
    assert r.outcome == h.CLEAN, r
    assert r.local_qty == r.venue_qty > 0


# RETIRED (CL-465) with this dated note, as its name intended:
#   test_FINDING_a_lost_submit_that_fills_is_a_position_the_bot_thinks_it_does_not_hold
# asserted `run_schedule((LOST_SUBMIT, TICK, FILL)).outcome == DIVERGED`. Since
# F23 (addendum 615) that was the bot MID-REPAIR, judged after one reconcile
# where `account_sync` repairs on the K_MISSES-th: the settle, not the bot. The
# settle now reads K, and the same schedule is pinned below at both settles so
# the finding and its reading can be compared.

def test_a_lost_submit_that_fills_is_adopted_by_the_kth_reconcile():
    r = h.run_schedule((h.LOST_SUBMIT, h.TICK, h.FILL))
    assert r.outcome == h.CLEAN, r
    assert r.local_qty == r.venue_qty > 0
    # one reconcile short of K, the same run is still mid-repair
    short = h.run_schedule((h.LOST_SUBMIT, h.TICK, h.FILL) + h.settle_for(h.K_MISSES - 1),
                           settle=False)
    assert short.outcome == h.DIVERGED, short


# --------------------------------------------- CL-465: two venues, the bot's K
# The harness judged the F23 bot on a venue it does not trade on (no client-id
# lookup) and after one reconcile where it repairs on the second. Both are
# corrected; the oracle, `_classify`, is not touched.

#: sha256 of `inspect.getsource(_classify)` before CL-465 (HEAD d481aa8c).
CLASSIFY_SHA256 = "0bde3e68b8fc6cb825efe98e1d3a8d053d8e7f39b0aa8306deec32c2a80514eb"


def test_the_oracle_is_byte_identical_to_its_text_before_cl465():
    import hashlib
    import inspect
    got = hashlib.sha256(inspect.getsource(h._classify).encode()).hexdigest()
    assert got == CLASSIFY_SHA256


def test_the_settle_reads_k_from_the_account_sync_that_owns_it():
    from adaptive_apex.runtime import account_sync
    assert h.SETTLE == h.settle_for(account_sync.K_MISSES)
    assert h.SETTLE.count(h.RECONCILE) == account_sync.K_MISSES
    with pytest.raises(ValueError):
        h.settle_for(0)


def test_the_kraken_venue_echoes_and_finds_the_client_id_of_a_lost_submit():
    v = h.KrakenScriptedVenue()
    v.arm_lost_submit()
    with pytest.raises(RuntimeError):
        v.submit_order({"symbol": h.SYMBOL, "quantity": h.QUANTITY, "client_order_id": "C1"})
    assert v.lost_order_ids == {"V1"}
    assert v.list_open_orders()[0]["client_order_id"] == "C1"
    assert v.find_order_by_client_id("C1")["order_id"] == "V1"
    assert v.find_order_by_client_id("nobody") is None
    # the lookup answers from the listing row, never the lagged QueryOrders
    v.arm_lag()
    assert v.find_order_by_client_id("C1")["status"] == "OPEN"
    assert v.get_order_status("V1")["status"] == "PENDING_LOOKUP"


def test_the_no_echo_venue_still_cannot_be_asked_by_id():
    # F23's plant and its "scripted" arm stand on this venue
    assert getattr(h.ScriptedVenue(), "find_order_by_client_id", None) is None


def test_run_schedule_reads_the_module_venue_at_call_time():
    """F23 and F28 swap `h.ScriptedVenue` to run their own venues; a default
    bound at import would silently give both of their arms the same venue."""
    seen = []

    class Spy(h.ScriptedVenue):
        def __init__(self):
            super().__init__()
            seen.append(self)
    orig = h.ScriptedVenue
    h.ScriptedVenue = Spy
    try:
        h.run_schedule((h.TICK,))
    finally:
        h.ScriptedVenue = orig
    assert len(seen) == 1


def test_every_ordering_to_length_4_settles_clean_on_the_kraken_venue():
    for s in h.enumerate_schedules(4):
        r = h.run_schedule(s, venue_cls=h.KrakenScriptedVenue)
        assert r.outcome == h.CLEAN, (s, r.outcome, r.detail)
        assert r.venue_kind == "kraken"


def test_every_no_echo_block_to_length_4_is_exactly_cl179s_signature():
    blocked = 0
    for s in h.enumerate_schedules(4):
        r = h.run_schedule(s)
        assert r.outcome in (h.CLEAN, h.BLOCKED_FOREVER), (s, r.outcome, r.detail)
        if r.outcome == h.BLOCKED_FOREVER:
            blocked += 1
            assert r.fail_closed_foreign, s
            assert h.LOST_SUBMIT in s
    assert blocked > 0          # the case is reached, not vacuously absent


def test_plant_strip_echo_blocks_the_kraken_run():
    s = (h.LOST_SUBMIT, h.TICK)
    assert h.run_schedule(s, venue_cls=h.KrakenScriptedVenue).outcome == h.CLEAN
    planted = h.run_schedule(s, h.Plants(strip_echo=True), venue_cls=h.KrakenScriptedVenue)
    assert planted.outcome == h.BLOCKED_FOREVER and planted.venue_kind == "no_echo"


def test_plant_forget_pending_blocks_the_kraken_run():
    s = (h.LOST_SUBMIT, h.TICK)
    planted = h.run_schedule(s, h.Plants(forget_pending=True),
                             venue_cls=h.KrakenScriptedVenue)
    assert planted.outcome == h.BLOCKED_FOREVER, planted


def test_plant_never_repair_leaves_a_filled_lost_submit_diverged():
    s = (h.LOST_SUBMIT, h.TICK, h.FILL)
    assert h.run_schedule(s).outcome == h.CLEAN
    assert h.run_schedule(s, h.Plants(never_repair=True)).outcome == h.DIVERGED


def test_plant_held_gate_is_not_mistaken_for_cl179():
    # no lost submit anywhere: the held gate has no CL-179 cause to hide behind
    s = (h.TICK, h.FILL)
    assert h.run_schedule(s).outcome == h.CLEAN
    planted = h.run_schedule(s, h.Plants(held_gate=True))
    assert planted.outcome == h.BLOCKED_FOREVER
    assert planted.fail_closed_foreign is False


def test_the_harness_kraken_venue_agrees_with_f23s_on_every_ordering_to_length_4():
    """Two Kraken venue models exist (F23's carries its fault, mode and
    dead-man arenas besides). On the alphabet they must answer alike, or one
    of them has drifted from the adapter."""
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import mc_f23_testing_engine as f23
    for s in h.enumerate_schedules(4):
        a = h.run_schedule(s, venue_cls=h.KrakenScriptedVenue)
        b = h.run_schedule(s, venue_cls=f23.KrakenVenue)
        assert (a.outcome, a.venue_qty, a.local_qty) == (b.outcome, b.venue_qty, b.local_qty), s


# --------------------------------------------- CL-116: what DOUBLE_SEND means
# The classifier read `accepted_count >= 2`. Once F1 was fixed, a cancelled-
# UNFILLED entry followed by a re-entry - one position, never two - read as
# the gravest class. DOUBLE_SEND now means an accept on top of exposure
# ALREADY COMMITTED at the venue (a held position or another live order).

def test_a_reentry_after_a_confirmed_unfilled_cancel_is_clean_and_counted():
    r = h.run_schedule((h.TICK, h.VENUE_CANCEL, h.POLL, h.POLL, h.TICK))
    assert r.outcome == h.CLEAN, r
    assert r.venue_accepted == 2 and r.venue_overlapping == 0
    assert r.venue_reentries == 1          # visible, never silent


def test_an_accept_on_top_of_a_live_order_is_still_a_double_send():
    # the lost submit: the venue holds V1 OPEN while the bot believes nothing
    r = h.run_schedule((h.LOST_SUBMIT, h.TICK, h.TICK),
                       h.Plants(forget_ambiguity=True))
    assert r.outcome == h.DOUBLE_SEND and r.venue_overlapping >= 1


def test_an_accept_on_top_of_a_held_position_is_still_a_double_send():
    r = h.run_schedule((h.TICK, h.FILL, h.POLL, h.TICK),
                       h.Plants(no_lifecycle_gate=True))
    assert r.outcome == h.DOUBLE_SEND and r.venue_overlapping == 1


def test_no_double_exposure_is_ever_left_unclassified():
    """Over every ordering to length 5: venue quantity above one order is
    never CLEAN, and DOUBLE_SEND is never read without an overlapping
    accept — the definition is the venue's truth, both directions."""
    for s in h.enumerate_schedules(5):
        r = h.run_schedule(s)
        if r.venue_qty > h.QUANTITY + 1e-12:
            assert r.outcome != h.CLEAN, s
        if r.outcome == h.DOUBLE_SEND:
            assert r.venue_overlapping >= 1, s


def test_the_known_gap_is_named_in_the_gate_and_its_figure_is_measured():
    """R-CL465-1 (addendum 1039): the no_echo exception's gap is named in the
    gate's output, and the figure it names is re-measured here, so the text
    cannot go stale while the harness moves under it."""
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import mc_order_races as gate
    excused = total = 0
    for s in h.enumerate_schedules(5):
        r = h.run_schedule(s, h.Plants(held_gate=True))
        total += 1
        excused += r.outcome == h.BLOCKED_FOREVER and r.fail_closed_foreign
    assert f"{excused:,} of {total:,}" in gate.KNOWN_GAP, (excused, total)
    assert "never by loosening" in gate.KNOWN_GAP
