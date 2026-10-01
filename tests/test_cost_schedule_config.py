r"""`G06 CP-COST-CONFIG` — a schedule may be a DATA ROW, and a wrong row is refused.

The row's pin, from ledger addendum 363 step 5: *"a new instrument enters by a
data row alone, asserted by adding one in the test and resolving it with no code
change."* `test_a_new_instrument_enters_by_a_data_row_alone` is that assertion.

WHAT THE MC GATE HOLDS AND WHAT THESE HOLD
============================================
`scripts/mc_cost_schedule_config.py` sweeps the MALFORMED space — ten mutations
over 3,000 worlds, each of which must be refused with the offending field named.
These tests hold the named cases and the structural properties: the shipped file
is empty, an absent file changes nothing, and the lookup-time overlap guard this
build nearly broke still stands.
"""
from __future__ import annotations

import datetime as dt

import pytest
import yaml
from dataclasses import replace

from adaptive_apex.execution import cost_registry as cr
from adaptive_apex.execution.cost_schedule_config import (
    CostConfigInvalid, REQUIRED_KEYS, schedules_from_config,
)

ROW = {
    "schedule_id": "TEST_SOL_USD_SPOT_TAKER",
    "version": "1",
    "venue": "kraken",
    "account_class": "retail_spot",
    "instrument_id": "SOL-USD",
    "liquidity_role": "taker",
    "effective_from": dt.date(2026, 9, 1),
    "effective_to": None,
    "recorded_at": dt.date(2026, 9, 1),
    "commission_bps": 80.0,
    "commission_flat_usd": 0.0,
    "spread_bps": 6.0,
    "spread_spread_bps": 0.0,
    "slippage_bps": 0.0,
    "slippage_spread_bps": 0.0,
    "impact_coefficient": 0.0,
    "transaction_tax_bps": 0.0,
    "fx_conversion_bps": 0.0,
    "custody_annual_bps": 0.0,
    "typical_hold_days": 0.0,
    "provenance": "PRIMARY SOURCE: the venue's published Tier 1, read 2026-09-26",
}


def row(**over):
    r = dict(ROW)
    r.update(over)
    return r


# ─────────────────────────────────────────────── the pin

def test_a_new_instrument_enters_by_a_data_row_alone():
    """**363 step 5's pin, and the whole point of the row.**

    SOL-USD is in no builder function anywhere. It resolves because a row says
    so, and this test contains no code change to the registry.
    """
    reg = cr.registry_with_config({"schedules": [row()]})
    est = reg.resolve(instrument_id="SOL-USD", venue_id="kraken",
                      account_class="retail_spot", side="BUY", size_usd=1_000.0,
                      as_of_timestamp=dt.date(2026, 9, 20))
    assert est.commission.bps == 80.0
    # `G22 CP-HALFSPREAD`: the data row declares a 6.0 FULL spread; a side
    # pays 3.0. The row-entering mechanism this test guards is untouched.
    assert est.spread_cost.bps == 3.0
    assert est.schedule_id == "TEST_SOL_USD_SPOT_TAKER"


def test_the_data_path_and_the_code_path_price_identically():
    """One path, not two. A config row is a `CostSchedule` and nothing less."""
    hand = cr.CostSchedule(**{k: v for k, v in ROW.items() if k != "provenance"})
    from_config = schedules_from_config({"schedules": [row()]})[0]
    for f in cr.CostSchedule.__dataclass_fields__:
        if f == "stated_gaps":
            continue                       # the config row gains its provenance
        assert getattr(hand, f) == getattr(from_config, f), f
    assert hand.price("BUY", 5_000.0) == from_config.price("BUY", 5_000.0)


def test_a_date_before_the_row_opens_is_absent_not_priced():
    reg = cr.registry_with_config({"schedules": [row()]})
    with pytest.raises(cr.CostScheduleAbsent):
        reg.resolve(instrument_id="SOL-USD", venue_id="kraken",
                    account_class="retail_spot", side="BUY", size_usd=1_000.0,
                    as_of_timestamp=dt.date(2026, 8, 31))


# ─────────────────────────────────────────────── R1: the basis is required

def test_provenance_is_required_and_may_not_be_blank():
    for bad in ("", "   ", None, 7):
        with pytest.raises(CostConfigInvalid) as exc:
            schedules_from_config({"schedules": [row(provenance=bad)]})
        assert "provenance" in str(exc.value)
    assert "provenance" in REQUIRED_KEYS


def test_the_provenance_reaches_the_ESTIMATE_not_only_the_file():
    """A basis kept in a YAML comment is a basis no consumer can read.

    It is prefixed onto `stated_gaps`, which `RegistryCostEstimate` already
    reports, so whoever prices the instrument sees on what ground.
    """
    reg = cr.registry_with_config({"schedules": [row(
        stated_gaps=["slippage UNMEASURED for this instrument"])]})
    est = reg.resolve(instrument_id="SOL-USD", venue_id="kraken",
                      account_class="retail_spot", side="BUY", size_usd=1_000.0,
                      as_of_timestamp=dt.date(2026, 9, 20))
    assert est.stated_gaps[0].startswith("PROVENANCE: PRIMARY SOURCE:")
    assert "slippage UNMEASURED" in est.stated_gaps[1]


# ─────────────────────────────────────────────── no silent zero

def test_an_unknown_key_raises_and_names_it():
    """**THE ONE THAT MATTERS.** `CostSchedule` has eight fields defaulting to
    0.0, so a misspelled per-share leg would load as a schedule that does not
    charge it — the no-silent-zero rule broken by the mechanism meant to make
    registration easy."""
    with pytest.raises(CostConfigInvalid) as exc:
        schedules_from_config({"schedules": [row(commission_pershare_usd=0.0035)]})
    assert "commission_pershare_usd" in str(exc.value)
    assert "unknown key" in str(exc.value)


@pytest.mark.parametrize("key", REQUIRED_KEYS)
def test_every_required_key_is_actually_required(key):
    bad = row()
    bad.pop(key)
    with pytest.raises(CostConfigInvalid) as exc:
        schedules_from_config({"schedules": [bad]})
    assert key in str(exc.value)


def test_effective_to_is_required_as_a_key_although_null_is_a_valid_value():
    """Kimball's Type 2 mandates the expiration column. A schema where omission
    means "still open" cannot tell an open row from a forgotten one."""
    assert "effective_to" in REQUIRED_KEYS
    assert schedules_from_config({"schedules": [row(effective_to=None)]})[0].effective_to is None
    bad = row()
    bad.pop("effective_to")
    with pytest.raises(CostConfigInvalid):
        schedules_from_config({"schedules": [bad]})


# ─────────────────────────────────────────────── dates are parsed, not trusted

def test_an_iso_string_date_is_accepted_and_becomes_a_date():
    s = schedules_from_config({"schedules": [row(
        effective_from="2026-09-01", recorded_at="2026-09-01")]})[0]
    assert s.effective_from == dt.date(2026, 9, 1)
    assert isinstance(s.effective_from, dt.date)


def test_a_datetime_is_refused_because_a_fee_applies_for_a_day():
    with pytest.raises(CostConfigInvalid) as exc:
        schedules_from_config({"schedules": [
            row(recorded_at=dt.datetime(2026, 9, 1, 9, 30))]})
    assert "recorded_at" in str(exc.value)


def test_an_unparseable_date_is_refused():
    with pytest.raises(CostConfigInvalid) as exc:
        schedules_from_config({"schedules": [row(effective_from="1st Sept")]})
    assert "effective_from" in str(exc.value)


def test_an_inverted_or_empty_effective_range_is_refused():
    """A half-open `[from, to)` range that is empty covers no date at all, so it
    would read as `CostScheduleAbsent` rather than as the error it is."""
    for to in (dt.date(2026, 8, 1), dt.date(2026, 9, 1)):
        with pytest.raises(CostConfigInvalid) as exc:
            schedules_from_config({"schedules": [
                row(effective_from=dt.date(2026, 9, 1), effective_to=to)]})
        assert "effective_to" in str(exc.value)


# ─────────────────────────────────────────────── config extends, never overrides

def test_a_row_overlapping_a_measured_schedule_is_refused_at_load():
    """Two sources for one number is R-002. There is no precedence rule to get
    wrong, because the collision is refused."""
    victim = next(s for s in cr.build_default_registry().schedules
                  if s.instrument_id == "BTC-USD")
    clash = row(instrument_id=victim.instrument_id, venue=victim.venue,
                account_class=victim.account_class,
                effective_from=victim.effective_from,
                effective_to=victim.effective_to)
    with pytest.raises(cr.CostRegistryMisuse) as exc:
        cr.registry_with_config({"schedules": [clash]})
    assert "overlap" in str(exc.value).lower()


def test_an_adjacent_range_is_not_an_overlap():
    """Half-open, which is what `covers()` implements — BTC-USD v1 ends exactly
    where v2 begins and both are legitimate."""
    reg = cr.build_default_registry()
    assert reg.overlaps() == []
    btc = [s for s in reg.schedules if s.instrument_id == "BTC-USD"
           and s.venue == "kraken"]
    assert len(btc) >= 2
    v1 = min(btc, key=lambda s: s.effective_from)
    v2 = min((s for s in btc if s.effective_from > v1.effective_from),
             key=lambda s: s.effective_from)
    assert v1.effective_to == v2.effective_from, "the adjacency this relies on"


def test_the_measured_registry_has_no_overlaps():
    cr.build_default_registry().assert_no_overlaps()


# ─────────────────────────────────────────────── the check this build nearly broke

def test_register_is_still_a_bare_append_and_resolve_still_catches_the_overlap():
    """**R3, recorded as a test rather than as a note.**

    `G06`'s first draft put the overlap refusal in `register()`, and
    `test_t5_overlapping_schedules_are_a_defect_not_a_tie_to_break` went red —
    it registers one schedule twice to prove `resolve()` refuses. The check was
    right and the placement was wrong. This asserts both halves of that
    disposition: registration still accepts the pair, and the lookup still
    refuses it.
    """
    reg = cr.CostRegistry()
    reg.register(cr.kraken_btc_usd_spot_taker())
    reg.register(replace(cr.kraken_btc_usd_spot_taker(), version="1a"))
    assert len(reg.schedules) == 2, "register must not refuse; resolve must"
    assert len(reg.overlaps()) == 1
    with pytest.raises(cr.CostRegistryMisuse):
        reg.resolve(instrument_id="BTC-USD", venue_id="kraken",
                    account_class="retail_spot", side="BUY", size_usd=1_000.0,
                    as_of_timestamp=dt.date(2026, 6, 15))


# ─────────────────────────────────────────────── the shipped file

def test_the_shipped_config_is_empty_and_changes_nothing():
    """Registering a schedule is a MEASUREMENT act. A refactor that added a row
    would be registering a figure it had not measured."""
    import pathlib
    path = pathlib.Path(__file__).resolve().parents[1] / cr.COST_SCHEDULES_CONFIG
    assert yaml.safe_load(path.read_text(encoding="utf-8")) == {"schedules": []}
    assert ([s.schedule_id for s in cr.registry_with_config().schedules]
            == [s.schedule_id for s in cr.build_default_registry().schedules])


def test_an_absent_config_file_yields_exactly_the_measured_registry(monkeypatch):
    monkeypatch.setattr(cr, "COST_SCHEDULES_CONFIG",
                        "config/does_not_exist_cost_schedules.yaml")
    assert ([s.schedule_id for s in cr.registry_with_config().schedules]
            == [s.schedule_id for s in cr.build_default_registry().schedules])


@pytest.mark.parametrize("empty", [{}, {"schedules": []}, {"schedules": None}, None])
def test_an_empty_config_changes_nothing(empty):
    assert ([s.schedule_id for s in cr.registry_with_config(empty).schedules]
            == [s.schedule_id for s in cr.build_default_registry().schedules])


def test_load_schedules_builds_only_the_config_rows():
    """The signature is unchanged, so it stays a drop-in for anything that
    finds it — but it is NOT the composed registry."""
    reg = cr.load_schedules({"schedules": [row()]})
    assert [s.schedule_id for s in reg.schedules] == ["TEST_SOL_USD_SPOT_TAKER"]


def test_a_non_mapping_config_or_row_is_refused():
    with pytest.raises(CostConfigInvalid):
        schedules_from_config({"schedules": ["not a mapping"]})
    with pytest.raises(CostConfigInvalid):
        schedules_from_config({"schedules": "not a list"})
    with pytest.raises(CostConfigInvalid):
        schedules_from_config([1, 2, 3])


# ─────────────────────────────────────────────── the gate's plants

@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-ignore-unknown-keys"], True),
    (["--plant-trust-dates"], True),
    (["--plant-allow-overlap"], True),
    (["--plant-optional-provenance"], True),
])
def test_the_mc_gate_plants_fire(flags, expect_red):
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_cost_schedule_config.py",
         "--worlds", "400", "--seed", "20260926", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-900:]
