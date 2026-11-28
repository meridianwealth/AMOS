r"""`G25 CP-TIER-LADDER` — the rung is resolved, and the resolution is APPLIED.

The row's done-when: *"a schedule carries the LADDER — a rate per rung, dated — and
resolves the rung from `account_fee_state` as of the LOOKUP date, so it stays a
dated function of a dated measurement and never a live lookup; a rung the account
has not been measured at REFUSES rather than guessing; and the staleness window
carries a stated bound instead of being unbounded."*

WHAT IS PINNED HERE AND WHAT IS PINNED BY THE MC GATE
=======================================================
These hold the STRUCTURE and the REFUSALS. The gate
(`scripts/mc_fee_ladder.py`) holds the invariants over random worlds: the
registered rows and the two real measurement dates sweep almost none of the
(volume, staleness, ladder) space, so a pass over them alone would be an
uncounted-trials pass.

**THE CLAIM THIS FILE EXISTS TO STOP DRIFTING** is the one that made the build
safe to land: today the resolution is numerically IDENTICAL to the registered
figure, because the venue's own `maxfee` equals its current `fee`. If a future edit
moves a number, `test_the_build_is_numerically_silent_today` fails and says so
rather than letting a silent re-pricing through as "the ladder working".
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from adaptive_apex.execution import account_fee_state as afs
from adaptive_apex.execution import cost_registry as cr
from adaptive_apex.execution import fee_ladder as fl
from adaptive_apex.execution.cost_surface import surface

#: **THE LADDER LIVES IN THE REGISTRY, NOT IN `fee_ladder`**, and a test importing
#: it from the wrong place is the first thing that would drift back.
#: `test_cost_registry_conformance`'s T1b holds cost rates to the registry as a
#: ratchet and caught the first build putting them here.
LADDER = cr.KRAKEN_SPOT_RETAIL_LADDER

#: The ladder's own source row is dated, so this is a constant.
FIRST_MEASURED = date(2026, 9, 26)
PRE_LADDER = date(2026, 6, 15)


def _newest_measured(instrument: str = "BTC-USD", root=None) -> date:
    """The newest date the LIVE ledger carries for a pair.

    **DERIVED, never hard-coded, and that is not fussiness.** The fee daemon
    appends to `data/health/venue_fee_measurements.jsonl` every day. Two tests here
    first hard-coded 2026-09-28 as a date one day stale; the daemon appended a
    2026-09-28 row while this build was in progress, staleness went 1 to 0, and both
    flipped into the same-day branch and failed. A test keyed to "today" against an
    append-only ledger a daemon writes is a test that will flake.

    `root` reads a planted ledger instead of the live one (F83 / CL-283's
    plants and twins); None is the live ledger, exactly as before.
    """
    kwargs = {} if root is None else {"root": root}
    return max(r.measured_on for r in afs.rungs("kraken", instrument, **kwargs))


def _one_day_stale(instrument: str = "BTC-USD") -> date:
    import datetime as _dt
    return _newest_measured(instrument) + _dt.timedelta(days=1)


def _past_the_window(instrument: str = "BTC-USD", root=None) -> date:
    """The first date the newest measurement no longer constrains: the newest
    `measured_on` plus the ladder's own window plus one day.

    F83 / CL-283: this test first hard-coded 2026-11-15, which was past the
    window only while the newest measurement was older than 2026-10-16, so the
    daemon's ordinary appends turned it red on that day with no code change.
    Derived here as `_one_day_stale` derives its date, from the same ledger and
    the ladder's own `max_staleness_days`, so it is past the window on any
    calendar.
    """
    import datetime as _dt
    return (_newest_measured(instrument, root=root)
            + _dt.timedelta(days=LADDER.max_staleness_days + 1))


# ───────────────────────────────────────── the ladder's own shape is a fact

def test_the_committed_ladder_matches_the_venues_own_response():
    """Each figure against the field it was read from, on the 2026-09-26 row.

    Not a restatement: the row is parsed out of the ledger and compared, so a
    ladder edited away from its source fails here.
    """
    rows = [r for r in afs.rungs("kraken", "BTC-USD")
            if r.measured_on == FIRST_MEASURED]
    assert rows, "the 2026-09-26 BTC-USD TradeVolume row is the ladder's source"
    row = rows[0]
    assert LADDER.rungs[0].from_volume == row.tier_volume == 0.0
    assert LADDER.rungs[0].taker_bps == row.taker_bps == 80.0
    assert LADDER.rungs[1].from_volume == row.next_volume == 2500.0
    assert LADDER.rungs[1].taker_bps == row.next_taker_bps == 60.0
    assert LADDER.ceiling_taker_bps == row.taker_bps, (
        "maxfee equals fee on this row — the registered rung IS the ceiling, "
        "which is what makes the error one-sided")
    assert LADDER.recorded_at == FIRST_MEASURED


def test_the_ladder_declares_itself_incomplete_and_that_is_load_bearing():
    """The response names no rung above 2,500, so the ladder must not claim one.

    `complete=False` is why resolution above the last rung returns an interval
    with no point instead of asserting 60 bps.
    """
    assert LADDER.complete is False
    assert LADDER.beyond_last_known(2500.0) is True
    assert LADDER.beyond_last_known(2499.0) is False


def test_the_span_is_the_stated_bound_that_replaced_unbounded():
    assert LADDER.span_bps == 75.0
    assert LADDER.floor_taker_bps == 5.0 and LADDER.ceiling_taker_bps == 80.0


def test_the_staleness_bound_is_the_venues_window_not_a_round_number():
    """30 is DERIVED from Kraken keying the fee on trailing 30-day volume."""
    assert fl.MAX_STALENESS_DAYS == 30
    assert LADDER.max_staleness_days == 30


def test_rung_for_volume_picks_the_highest_rung_at_or_below():
    for vol, expect in [(0.0, 80.0), (54.15999, 80.0), (2499.99, 80.0),
                        (2500.0, 60.0), (10_000_000.0, 60.0)]:
        assert LADDER.rung_for_volume(vol).taker_bps == expect, vol


# ───────────────────────────────────────── the ladder refuses malformed shapes

@pytest.mark.parametrize("kwargs,fragment", [
    (dict(rungs=()), "no rungs"),
    (dict(rungs=(fl.LadderRung(5.0, 80.0, 40.0, "b"),)), "must cover volume 0"),
    (dict(floor_taker_bps=90.0), "above ceiling"),
    (dict(basis=""), "provenance"),
])
def test_a_malformed_ladder_raises_rather_than_resolving(kwargs, fragment):
    with pytest.raises(fl.LadderMisuse) as exc:
        replace(LADDER, **kwargs)
    assert fragment in str(exc.value)


def test_rungs_must_ascend_and_may_not_share_a_volume():
    a = fl.LadderRung(0.0, 80.0, 40.0, "b")
    b = fl.LadderRung(2500.0, 60.0, 30.0, "b")
    with pytest.raises(fl.LadderMisuse) as exc:
        replace(LADDER, rungs=(b, a))
    assert "ascend" in str(exc.value)
    with pytest.raises(fl.LadderMisuse) as exc:
        replace(LADDER, rungs=(a, fl.LadderRung(0.0, 60.0, 30.0, "b")))
    assert "same volume" in str(exc.value)


def test_a_rung_off_its_own_ladders_span_is_a_misregistration():
    with pytest.raises(fl.LadderMisuse) as exc:
        replace(LADDER, rungs=(fl.LadderRung(0.0, 400.0, 40.0, "b"),))
    assert "outside" in str(exc.value)


def test_a_rung_with_a_blank_basis_raises_because_of_R1():
    """R1: provenance in the same breath as the figure. Never blank."""
    with pytest.raises(fl.LadderMisuse) as exc:
        fl.LadderRung(from_volume=0.0, taker_bps=80.0, maker_bps=40.0, basis="")
    assert "R1" in str(exc.value)


# ───────────────────────────────────────── bitemporality: the non-regression

def test_a_date_before_the_ladder_was_recorded_prices_exactly_as_before():
    """**THE NON-REGRESSION PROPERTY.** Found by break-testing, not by reading.

    A June-2026 decision could not have known a ladder measured in September, so
    neither its rungs nor its span is applied. The point is the registered figure
    and the interval is a single value — identical to pre-`G25` behaviour.
    """
    r = fl.resolve_rung(LADDER, venue="kraken", instrument="BTC-USD",
                        known_by=PRE_LADDER, declared_taker_bps=40.0)
    assert r.basis == fl.BASIS_DECLARED
    assert (r.point_bps, r.low_bps, r.high_bps) == (40.0, 40.0, 40.0)
    assert r.is_point is True
    assert r.opportunity_bps == 0.0 and r.exposure_bps == 0.0
    assert "not recorded until" in r.note


def test_a_superseded_rate_off_todays_ladder_still_prices():
    """BTC-USD v1 charged 40 bps, which is not on this ladder at all.

    The first draft raised here, which would have left the registry unable to
    price its own history — a worse defect than the one the check catches.
    """
    r = fl.resolve_rung(LADDER, venue="kraken", instrument="BTC-USD",
                        known_by=PRE_LADDER, declared_taker_bps=400.0)
    assert r.point_bps == 400.0, (
        "before the ladder existed it has no authority over a registration")


def test_known_by_is_required_and_no_clock_is_consulted():
    with pytest.raises(fl.LadderMisuse) as exc:
        fl.resolve_rung(LADDER, venue="kraken", instrument="BTC-USD",
                        known_by="2026-09-28", declared_taker_bps=80.0)
    assert "clock" in str(exc.value)


def test_the_resolution_is_a_pure_function_of_its_dates():
    """Determinism: the same arguments give the same answer, forever."""
    a = fl.resolve_rung(LADDER, venue="kraken", instrument="BTC-USD",
                        known_by=date(2026, 9, 28), declared_taker_bps=80.0)
    b = fl.resolve_rung(LADDER, venue="kraken", instrument="BTC-USD",
                        known_by=date(2026, 9, 28), declared_taker_bps=80.0)
    assert (a.point_bps, a.low_bps, a.high_bps, a.basis) == \
           (b.point_bps, b.low_bps, b.high_bps, b.basis)


# ───────────────────────────────────────── the three resolution regimes

def test_a_same_day_measurement_is_a_point_because_the_venue_said_so():
    r = fl.resolve_rung(LADDER, venue="kraken", instrument="BTC-USD",
                        known_by=FIRST_MEASURED, declared_taker_bps=80.0)
    assert r.basis == fl.BASIS_MEASURED
    assert r.staleness_days == 0
    assert r.is_point is True and r.taker_bps == 80.0
    assert r.exposure_bps == 0.0 and r.opportunity_bps == 0.0


def test_inside_the_window_the_bound_is_the_ladders_own_and_is_one_sided():
    """**The claim that made this safe to land, as a test.**

    The resolved rung is the ceiling, so the whole uncertainty is BELOW the point:
    a gate reading the worst case sees nothing new, and the 75 bps of possible
    over-charge is stated rather than unbounded.
    """
    r = fl.resolve_rung(LADDER, venue="kraken", instrument="BTC-USD",
                        known_by=_one_day_stale(), declared_taker_bps=80.0)
    assert r.basis == fl.BASIS_MEASURED and r.staleness_days == 1
    assert r.exposure_bps == 0.0, (
        "the registered rung is the venue's maxfee, so under-charging is "
        "impossible — this is the venue's own field, not an argument")
    assert r.opportunity_bps == 75.0
    assert r.taker_bps is None and r.is_point is False


def test_past_the_window_it_falls_back_and_NAMES_the_fallback():
    """A measurement older than the venue's window constrains nothing at all.

    A fall-back rather than a raise, because every date before 2026-09-26 has no
    measurement and raising would stop the registry pricing its own history. The
    basis says `declared` so it can never be read as a measurement.
    """
    r = fl.resolve_rung(LADDER, venue="kraken", instrument="BTC-USD",
                        known_by=_past_the_window(), declared_taker_bps=80.0)
    assert r.basis == fl.BASIS_DECLARED
    assert r.measured_on is None and r.staleness_days is None
    assert "30-day fee window" in r.note and "share no days" in r.note


# ─────────────── F83 / CL-283: the past-the-window date is derived, not fixed
def _planted_ledger(tmp_path, newest: date):
    """A ledger root holding the live newest BTC-USD fee row, re-dated to
    `newest`: the same row the resolver reads, with only its date moved."""
    import json
    import os
    from adaptive_apex.execution.venue_fee_measure import (
        HEALTH_DATA_DIR, LEDGER_BASENAME)
    rows = [json.loads(l) for l in open(os.path.join(HEALTH_DATA_DIR,
                                                     LEDGER_BASENAME),
                                        encoding="utf-8") if l.strip()]
    live = [r for r in rows if r.get("source") == afs.FEE_SOURCE
            and r.get("measured") and r.get("venue") == "kraken"
            and r.get("instrument") == "BTC-USD"
            and r.get("fee_bps") is not None]
    row = dict(live[-1], run_on=newest.isoformat())
    (tmp_path / LEDGER_BASENAME).write_text(json.dumps(row) + "\n",
                                            encoding="utf-8")
    return str(tmp_path)


def _resolve(known_by, root):
    return fl.resolve_rung(LADDER, venue="kraken", instrument="BTC-USD",
                           known_by=known_by, declared_taker_bps=80.0,
                           root=root)


def test_the_past_the_window_date_is_one_day_past_the_newest_measurements_window(
        tmp_path):
    """The pin: the derived date is the FIRST unconstrained day, and the day
    before it is still inside the window - so the derivation is exact, not
    merely far enough."""
    import datetime as _dt
    root = _planted_ledger(tmp_path, date(2026, 10, 20))
    edge = _past_the_window(root=root)
    assert edge == date(2026, 10, 20) + _dt.timedelta(
        days=LADDER.max_staleness_days + 1)
    assert _resolve(edge, root).basis == fl.BASIS_DECLARED
    inside = _resolve(edge - _dt.timedelta(days=1), root)
    assert inside.basis == fl.BASIS_MEASURED
    assert inside.staleness_days == LADDER.max_staleness_days


def test_a_calendar_a_year_ahead_still_reads_the_fallback(tmp_path):
    """Twin: the daemon keeps appending for a year; the derived date moves with
    it and the test's claim holds unchanged."""
    import datetime as _dt
    root = _planted_ledger(tmp_path, date(2026, 10, 20) + _dt.timedelta(days=365))
    r = _resolve(_past_the_window(root=root), root)
    assert r.basis == fl.BASIS_DECLARED and r.measured_on is None


def test_the_fixed_date_the_test_first_used_goes_red_once_the_ledger_catches_up(
        tmp_path):
    """Plant: the original hard-coded 2026-11-15, against a ledger whose newest
    measurement is 2026-10-20 (the live ledger's own newest on the day CL-283
    was fixed), resolves MEASURED - the red CL-283 logged, reproduced on the
    resolver's code as it stands."""
    root = _planted_ledger(tmp_path, date(2026, 10, 20))
    r = _resolve(date(2026, 11, 15), root)
    assert r.basis == fl.BASIS_MEASURED, (
        "the fixed date is inside the window of a 2026-10-20 measurement")


def test_a_declared_fallback_is_a_POINT_and_never_widens_toward_the_ceiling():
    """**The first version widened to the ladder's span here and was wrong twice.**

    `mc_cost_band`'s I4 caught it. Widening lets the ladder override a human's
    committed rate, and it manufactures the very false negatives `G25` bounds — a
    cell failing for want of a measurement nobody took. With no usable volume the
    registered figure is the only evidence there is.
    """
    for known_by, declared in [(date(2026, 11, 15), 80.0),     # past the window
                               (date(2026, 9, 26), 60.0)]:     # no row for it
        r = fl.resolve_rung(LADDER, venue="kraken", instrument="NOSUCH-USD",
                            known_by=known_by, declared_taker_bps=declared)
        assert r.basis == fl.BASIS_DECLARED
        assert (r.low_bps, r.point_bps, r.high_bps) == (declared, declared,
                                                        declared)
        assert r.is_point is True
        assert r.exposure_bps == 0.0 and r.opportunity_bps == 0.0
        assert "NOT widened" in r.note


def test_no_measurement_at_all_is_declared_and_says_which_earliest_exists():
    r = fl.resolve_rung(LADDER, venue="kraken", instrument="XRP-USD",
                        known_by=date(2026, 9, 26), declared_taker_bps=80.0)
    assert r.basis == fl.BASIS_MEASURED       # XRP was measured that day
    r2 = fl.resolve_rung(LADDER, venue="kraken", instrument="NOSUCH-USD",
                         known_by=date(2026, 9, 28), declared_taker_bps=80.0)
    assert r2.basis == fl.BASIS_DECLARED
    assert "no measured rung" in r2.note


# ───────────────────────────────────────── R4 clause (a), as code

def test_a_registered_rate_off_the_ladder_is_a_contradiction_not_a_choice():
    with pytest.raises(fl.LadderContradiction) as exc:
        fl.resolve_rung(LADDER, venue="kraken", instrument="BTC-USD",
                        known_by=date(2026, 9, 28), declared_taker_bps=200.0)
    assert "R4 clause" in str(exc.value)
    assert "does not choose" in str(exc.value)


def test_a_ladder_disagreeing_with_a_measured_fee_raises_addendum_360s_shape():
    """**The check that would have caught addendum 360 mechanically.**

    A published schedule that does not apply to this account is exactly a ladder
    disagreeing with a measured fee. Finding it took a human reading.
    """
    # `complete=True` is load-bearing here, and finding out why was the point.
    # An INCOMPLETE single-rung ladder puts every volume above zero past its last
    # known rung, so it makes no claim about the rung and CANNOT contradict the
    # venue — `beyond_last_known` is True and the check is skipped by design. Only
    # a ladder that claims to know the rung can disagree about it.
    wrong = replace(LADDER, complete=True, rungs=(
        fl.LadderRung(0.0, 25.0, 12.0, "a ladder that does not apply here"),))
    with pytest.raises(fl.LadderContradiction) as exc:
        fl.resolve_rung(wrong, venue="kraken", instrument="BTC-USD",
                        known_by=date(2026, 9, 28), declared_taker_bps=25.0)
    assert "addendum 360" in str(exc.value).lower() or "360" in str(exc.value)
    assert "the finding" in str(exc.value)


# ───────────────────────────────────────── the map, and what None means

def test_only_kraken_retail_spot_has_a_committed_ladder():
    """None is a real answer. IBKR's tiered plans are per-share and per-order,
    not a volume ladder, so inventing one would be a fabrication."""
    assert cr.ladder_for("kraken", "retail_spot") is LADDER
    assert cr.ladder_for("ibkr", "retail_spot") is None
    assert set(cr.LADDERS) == {("kraken", "retail_spot")}


def test_the_rule_module_holds_no_rate_of_its_own():
    """The split that T1b forced: rates in the registry, the RULE here.

    Asserted structurally rather than by reading, so a rate creeping back into the
    rule module fails here as well as in T1b.
    """
    for name in ("KRAKEN_SPOT_RETAIL_LADDER", "LADDERS", "ladder_for",
                 "laddered_pairs"):
        assert not hasattr(fl, name), (
            f"{name} belongs to cost_registry — changing a RATE is a registry "
            f"commit, changing the RULE is a change to fee_ladder")
    # **NOT A SOURCE SCAN.** Two drafts of this test scanned `inspect.getsource`
    # for rate literals and both matched the module's own PROSE — first the
    # docstring quoting a ledger row, then a comment naming the constants it had
    # moved away. The literal check belongs to `test_cost_registry_conformance`'s
    # T1b, which owns the frozen inventory and matches rate DECLARATIONS rather
    # than substrings; duplicating it here produced two false failures and would
    # have been a second, weaker implementation of a check that already exists.
    assert not [v for v in vars(fl).values()
                if isinstance(v, (fl.FeeLadder, fl.LadderRung))], (
        "the rule module holds a ladder or rung INSTANCE; the types are its, the "
        "instances are the registry's")


def test_the_laddered_pairs_come_from_the_ledger_not_a_list():
    pairs = cr.laddered_pairs()
    assert ("kraken", "BTC-USD", "retail_spot") in pairs
    assert ("kraken", "XRP-USD", "retail_spot") in pairs
    assert all(v == "kraken" for v, _, _ in pairs)


# ───────────────────────────────────────── the surface is the CONSUMER

def test_the_build_is_numerically_silent_today():
    """**THE LANDING PROPERTY, and the reason no re-scoring stage was triggered.**

    Every laddered row's point equals the registry's, because the resolved rung is
    the registered one. If this fails, a number moved — and that is a re-pricing
    to be ruled on, not a ladder quietly working.
    """
    for inst in ("BTC-USD", "XRP-USD"):
        for d in (date(2026, 9, 26), date(2026, 9, 28)):
            b = surface(instrument_id=inst, venue_id="kraken",
                        account_class="retail_spot", side="BUY",
                        size_usd=1_000.0, as_of=d)
            assert b.tier is not None, (inst, d)
            assert b.point_bps == b.estimate.total_bps, (inst, d, b.point_bps)
            assert b.tier_exposure_bps == 0.0, (inst, d)
            assert b.estimate.commission.bps == 80.0, (inst, d)


def test_no_worst_case_moves_while_the_rung_is_the_ceiling():
    b = surface(instrument_id="BTC-USD", venue_id="kraken",
                account_class="retail_spot", side="BUY", size_usd=1_000.0,
                as_of=_one_day_stale())
    assert b.worst_case_floor_bps == b.point_bps + float(b.width.floor_bps)
    assert b.tier_opportunity_bps == 75.0, (
        "the false-negative exposure addendum 362 counted 32 of, now a number")


def test_a_row_with_no_committed_ladder_prices_exactly_as_before():
    for inst, px in (("AMD.US", 150.0), ("ISUS", None), ("CHFZAR.FOREX", None)):
        b = surface(instrument_id=inst, venue_id="ibkr",
                    account_class="retail_spot", side="BUY", size_usd=10_000.0,
                    as_of=date(2026, 9, 28), share_price_usd=px)
        assert b.tier is None, inst
        assert b.point_bps == b.estimate.total_bps, inst
        assert b.tier_exposure_bps == 0.0 and b.tier_opportunity_bps == 0.0


def test_the_registry_rebases_only_the_commission_leg():
    """A ladder says nothing about spread, slippage or impact.

    **And the surface still invents no number** — `mc_cost_surface`'s I5. The
    rebasing happens in `CostRegistry.resolve`, so `point_bps` is exactly
    `estimate.total_bps` and the surface only reports which rung produced it.
    """
    b = surface(instrument_id="BTC-USD", venue_id="kraken",
                account_class="retail_spot", side="BUY", size_usd=1_000.0,
                as_of=date(2026, 9, 28))
    assert b.point_bps == b.estimate.total_bps
    assert b.estimate.commission.bps == b.tier.point_bps
    assert b.estimate.commission.spread_bps == b.tier.exposure_bps
    for leg in ("spread_cost", "slippage", "market_impact"):
        assert leg in b.estimate.components


def test_the_tier_line_appears_in_the_summary_and_the_raw_line_is_qualified():
    """A reader must not take the `reported, never applied` line for the whole
    story now that one line beside it IS applied."""
    text = surface(instrument_id="BTC-USD", venue_id="kraken",
                   account_class="retail_spot", side="BUY", size_usd=1_000.0,
                   as_of=date(2026, 9, 28)).summary()
    assert "TIER (measured)" in text
    assert "the TIER line below is the applied one" in text


def test_a_contradiction_propagates_out_of_the_surface_rather_than_becoming_a_note(
        monkeypatch):
    """R4 clause (a). A contradiction means the estate does not know what it is
    being charged, and pricing on a disputed number is worse than refusing."""
    monkeypatch.setitem(cr.LADDERS, ("kraken", "retail_spot"),
                        replace(LADDER, rungs=(
                            fl.LadderRung(0.0, 25.0, 12.0, "does not apply"),),
                                floor_taker_bps=5.0, ceiling_taker_bps=30.0))
    with pytest.raises(fl.LadderContradiction):
        surface(instrument_id="BTC-USD", venue_id="kraken",
                account_class="retail_spot", side="BUY", size_usd=1_000.0,
                as_of=date(2026, 9, 28))


# ───────────────────────────────────────── the gate's plants, asserted here

@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-return-newest-ladder"], True),
    (["--plant-ignore-staleness"], True),
    (["--plant-point-above-last-rung"], True),
    (["--plant-symmetric-band"], True),
])
def test_the_mc_gate_plants_fire(flags, expect_red):
    """**A GATE WHOSE PLANTS ARE NEVER RUN IS A GATE NOBODY CHECKS.**"""
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_fee_ladder.py",
         "--worlds", "500", "--seed", "20260928", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-1200:]
