"""R-COST-CORRECTIONS (2026-10-09): a measurement CORRECTION is not a fee CHANGE.

Delegated by Hussain under addendum 665 (*"whichever is most optimal and best for
the estate"*); research note `research/R-COST-CORRECTIONS.md`; break-test
`scripts/mc_cost_corrections.py`. Tests both ways: what a correction now does,
and what it must never do — touch a point-in-time lookup, a genuine change, or
the no-default / no-overlap rules.
"""
from __future__ import annotations

import dataclasses
from datetime import date, timedelta

import pytest

from adaptive_apex.execution import cost_registry as cr
from adaptive_apex.execution.cost_registry import (
    CHANGE, CORRECTION, VERSION_STEPS, CostRegistry, CostRegistryMisuse,
    CostScheduleAbsent, build_default_registry, restated,
)
from adaptive_apex.execution.cost_schedule_config import (
    CostConfigInvalid, schedule_from_row,
)

RESTATED = date(2026, 10, 9)


def _q(reg, inst, as_of, known_by, *, venue="ibkr", size=5000.0, side="BUY"):
    return reg.resolve(instrument_id=inst, venue_id=venue, account_class="retail_spot",
                       side=side, size_usd=size, as_of_timestamp=as_of, known_by=known_by)


def _versions_only():
    reg = CostRegistry()
    for s in build_default_registry().schedules:
        reg.register(s)
    return reg


def _days(a, b):
    d = a
    while d < b:
        yield d
        d += timedelta(days=1)


# ------------------------------------------------------------ classification
def test_every_version_step_in_the_default_registry_is_classified():
    """A new version with no CHANGE/CORRECTION row fails here: the kind is a
    statement someone makes with its record, never inferred from the figures."""
    reg = build_default_registry()
    by = {}
    for s in reg.schedules:
        by.setdefault((s.instrument_id, s.venue), []).append(s)
    steps = set()
    for (inst, venue), rows in by.items():
        rows.sort(key=lambda s: s.effective_from)
        for a, b in zip(rows, rows[1:]):
            steps.add((inst, venue, a.version, b.version))
    declared = {(v.instrument_id, v.venue, v.from_version, v.to_version) for v in VERSION_STEPS}
    assert steps == declared
    assert all(v.kind in (CHANGE, CORRECTION) and v.provenance for v in VERSION_STEPS)
    assert all((v.restated_on is not None) == (v.kind == CORRECTION) for v in VERSION_STEPS)


def test_the_kraken_and_isus_plan_steps_are_CHANGES():
    kinds = {(v.instrument_id, v.from_version): v.kind for v in VERSION_STEPS}
    assert kinds[("BTC-USD", "1")] == CHANGE
    assert kinds[("ISUS", "1")] == CHANGE
    for inst in ("CHFZAR.FOREX", "CHFSGD.FOREX", "MXNZAR.FOREX"):
        assert kinds[(inst, "1")] == CORRECTION
    assert kinds[("ISUS", "2")] == CORRECTION


def test_a_CHANGE_can_never_be_restated_over_the_past():
    reg = build_default_registry()
    btc = sorted((s for s in reg.schedules if s.instrument_id == "BTC-USD"),
                 key=lambda s: s.version)
    step = next(v for v in VERSION_STEPS if v.instrument_id == "BTC-USD")
    with pytest.raises(CostRegistryMisuse):
        restated(btc[0], btc[1], step=step)


# ------------------------------------------------------- genuine change holds
@pytest.mark.parametrize("known_by", [date(2026, 6, 15), date(2026, 9, 26), RESTATED,
                                      date(2027, 1, 1)])
def test_kraken_june_stays_40_however_late_it_is_known(known_by):
    """The genuine change (40 -> 80 on 2026-07-31, verified on fills) is never
    applied backwards — including through the fee ladder, whose rung measured in
    October used to re-price a June lookup known by October at 80."""
    reg = build_default_registry()
    june = _q(reg, "BTC-USD", date(2026, 6, 15), known_by, venue="kraken", size=1000.0)
    assert june.schedule_version == "1" and june.commission.bps == 40.0
    assert not june.corrects
    if known_by >= date(2026, 8, 15):
        aug = _q(reg, "BTC-USD", date(2026, 8, 15), known_by, venue="kraken", size=1000.0)
        assert aug.schedule_version == "2" and aug.commission.bps == 80.0


def test_the_ladder_rung_measured_later_is_declared_not_applied_to_v1():
    est = _q(build_default_registry(), "BTC-USD", date(2026, 6, 15), RESTATED,
             venue="kraken", size=1000.0)
    assert est.tier is not None and est.tier.basis == "declared"
    assert "outside" in est.tier.note


# --------------------------------------------------------- the correction
def test_CHFZAR_known_by_the_restatement_resolves_the_measured_figure():
    reg = build_default_registry()
    est = _q(reg, "CHFZAR.FOREX", date(2026, 9, 20), RESTATED, size=100_000.0)
    assert est.schedule_version == "1c"
    assert est.spread_cost.bps == pytest.approx(cr.FX_CHFZAR_QUOTE_BPS / 2)
    assert est.corrects == (("FX_CHFZAR_IBKR_INTERIM_UNMEASURED", "1"),)
    assert reg.lookup_trail[-1]["corrects"] == ["FX_CHFZAR_IBKR_INTERIM_UNMEASURED@1"]


def test_CHFZAR_known_the_day_before_still_reads_what_the_registry_said_then():
    est = _q(build_default_registry(), "CHFZAR.FOREX", date(2026, 9, 20),
             RESTATED - timedelta(days=1), size=100_000.0)
    assert est.schedule_version == "1" and est.spread_cost.bps == pytest.approx(20.37 / 2)
    assert not est.corrects


def test_every_POINT_IN_TIME_lookup_is_byte_identical_to_the_versions_alone():
    """`known_by == as_of` — every caller that passes no `known_by` — can never
    reach a correction, because a correction restates a CLOSED past and is
    recorded on or after its end. Checked, not argued: every registered
    instrument, every day from 2026-05-01 to 2026-10-20."""
    built, base = build_default_registry(), _versions_only()
    insts = sorted({(s.instrument_id, s.venue) for s in base.schedules})
    for inst, venue in insts:
        px = 100.0 if inst.endswith(".US") else None
        for d in _days(date(2026, 5, 1), date(2026, 10, 21)):
            out = []
            for reg in (built, base):
                try:
                    e = reg.resolve(instrument_id=inst, venue_id=venue,
                                    account_class="retail_spot", side="BUY",
                                    size_usd=5000.0, as_of_timestamp=d,
                                    share_price_usd=px)
                    out.append((e.schedule_version, e.total_bps))
                except CostScheduleAbsent:
                    out.append("ABSENT")
            assert out[0] == out[1], (inst, d, out)


def test_rule_one_survives_no_schedule_before_the_first_one_even_known_today():
    with pytest.raises(CostScheduleAbsent):
        _q(build_default_registry(), "CHFZAR.FOREX", date(2018, 1, 2), RESTATED)


def test_the_restated_row_carries_the_new_versions_gaps_and_says_it_is_restated():
    reg = build_default_registry()
    row = next(s for s in reg.corrections if s.instrument_id == "CHFZAR.FOREX")
    v2 = next(s for s in reg.schedules if s.instrument_id == "CHFZAR.FOREX"
              and s.version == "2")
    assert row.stated_gaps[:-1] == v2.stated_gaps
    assert row.stated_gaps[-1].startswith("RESTATED PAST")
    assert row.unmeasured_uncertainty == v2.unmeasured_uncertainty
    assert (row.spread_bps, row.commission_bps) == (v2.spread_bps, v2.commission_bps)


def test_corrections_are_not_versions_and_row_for_finds_them():
    reg = build_default_registry()
    assert not any(s.corrects for s in reg.schedules)
    assert len(reg.corrections) == sum(v.kind == CORRECTION for v in VERSION_STEPS)
    est = _q(reg, "CHFSGD.FOREX", date(2026, 9, 15), RESTATED)
    assert reg.row_for(est) is next(s for s in reg.corrections
                                     if s.instrument_id == "CHFSGD.FOREX")


def test_upcoming_lists_neither_a_superseded_row_nor_a_correction():
    reg = build_default_registry()
    ahead = reg.upcoming(instrument_id="CHFZAR.FOREX", venue_id="ibkr",
                         account_class="retail_spot", as_of=date(2026, 9, 1),
                         known_by=RESTATED)
    assert [s.version for s in ahead] == ["2"]


def test_two_builds_answer_identically():
    a = [_q(build_default_registry(), i, date(2026, 9, 20), k).total_bps
         for i in ("CHFZAR.FOREX", "CHFSGD.FOREX", "MXNZAR.FOREX")
         for k in (date(2026, 9, 20), RESTATED)]
    b = [_q(build_default_registry(), i, date(2026, 9, 20), k).total_bps
         for i in ("CHFZAR.FOREX", "CHFSGD.FOREX", "MXNZAR.FOREX")
         for k in (date(2026, 9, 20), RESTATED)]
    assert a == b


# ------------------------------------------------------- malformed refused
def _chfzar(reg, v):
    return next(s for s in reg.schedules if s.instrument_id == "CHFZAR.FOREX"
                and s.version == v)


@pytest.mark.parametrize("change,needle", [
    (dict(recorded_at=date(2026, 9, 1)), "not after"),
    (dict(effective_from=date(2026, 9, 1)), "does not lie within"),
    (dict(effective_to=None), "does not lie within"),
    (dict(recorded_at=date(2026, 9, 20)), "inside the range"),
    (dict(corrects=(("NO_SUCH_SCHEDULE", "1"),)), "not registered"),
])
def test_a_malformed_correction_is_refused_at_load_and_at_lookup(change, needle):
    reg = _versions_only()
    v1, v2 = _chfzar(reg, "1"), _chfzar(reg, "2")
    bad = dataclasses.replace(
        v2, version="1x", effective_from=v1.effective_from, effective_to=v1.effective_to,
        recorded_at=RESTATED, corrects=((v1.schedule_id, v1.version),))
    bad = dataclasses.replace(bad, **change)
    reg.register(bad)
    with pytest.raises(CostRegistryMisuse, match=needle):
        reg.assert_no_overlaps()
    with pytest.raises(CostRegistryMisuse):
        _q(reg, "CHFZAR.FOREX", date(2026, 9, 20), RESTATED)


def test_an_UNDECLARED_overlap_is_still_a_defect_not_a_tie_to_break():
    reg = build_default_registry()
    v2 = _chfzar(reg, "2")
    reg.register(dataclasses.replace(v2, version="dup", effective_from=date(2026, 9, 11)))
    with pytest.raises(CostRegistryMisuse):
        reg.assert_no_overlaps()
    with pytest.raises(CostRegistryMisuse):
        _q(reg, "CHFZAR.FOREX", date(2026, 9, 20), RESTATED)


def test_config_may_not_declare_a_correction():
    row = {"schedule_id": "X", "version": "1", "venue": "ibkr",
           "account_class": "retail_spot", "instrument_id": "CHFZAR.FOREX",
           "liquidity_role": "taker", "effective_from": "2026-09-11",
           "effective_to": "2026-09-29", "recorded_at": "2026-10-09",
           "commission_bps": 0.2, "spread_bps": 0.0, "provenance": "test",
           "corrects": [["FX_CHFZAR_IBKR_INTERIM_UNMEASURED", "1"]]}
    with pytest.raises(CostConfigInvalid, match="corrects"):
        schedule_from_row(row)


# ------------------------------------------------------------- consumers
def test_cost_surface_reads_the_correction_rows_declared_unmeasured_set():
    """Matched against `schedules` alone, a correction row would be missed and
    its unmeasured components read as measured."""
    from adaptive_apex.execution.cost_surface import surface
    band = surface(instrument_id="CHFZAR.FOREX", venue_id="ibkr",
                   account_class="retail_spot", side="BUY", size_usd=100_000.0,
                   as_of=date(2026, 9, 20), known_by=RESTATED)
    assert band.estimate.schedule_version == "1c"
    assert band.width is not None


def test_cost_dial_prices_a_corrected_lookup_without_losing_the_row():
    from adaptive_apex.testing.cost_dial import resolve_cost_dial
    dial = resolve_cost_dial(instrument="CHFZAR.FOREX", on="2026-09-20", notional_usd=100_000.0,
                             known_by="2026-10-09")
    assert dial.schedule_version == "1c"
