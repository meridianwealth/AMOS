"""F82 / CL-300: the three fx crosses' USD 2.00 per-order figure is a MINIMUM.

IBKR's published fx tier is max(USD 2.00, 0.20 bps x notional) an order, the
form EURUSD.FOREX v1 and ISUS v3 already resolve by. Version 2 of CHFSGD /
CHFZAR / MXNZAR charged the rate PLUS USD 2.00, so every lookup carried up to
USD 2.00 an order that the venue never bills: 0.2 bps a side at USD 5,000 on a
single-order cross, and the whole 0.20 bps rate on top of the floor below
USD 100,000. Version 3 moves the figure to the floor, and `VERSION_STEPS`
restates it over version 2's range as a CORRECTION, exactly as ISUS v2 was.

The plant is an add-form version 3: it must turn the money pins RED. The twin
is the point-in-time read of version 2's range, which must NOT move — "what did
we believe then" stays answerable.
"""
import dataclasses
from datetime import date

import pytest

from adaptive_apex.execution import cost_registry as cr

CROSSES = ("CHFZAR.FOREX", "CHFSGD.FOREX", "MXNZAR.FOREX")
#: CHFSGD is a SYNTHETIC cross: two orders a side (CHF->USD->SGD), so its
#: figures are doubled - 0.40 bps and a USD 4.00 floor (`G37`).
FLOOR_USD = {"CHFZAR.FOREX": 2.00, "CHFSGD.FOREX": 4.00, "MXNZAR.FOREX": 2.00}
RATE_BPS = {"CHFZAR.FOREX": 0.20, "CHFSGD.FOREX": 0.40, "MXNZAR.FOREX": 0.20}
V2_DAY = date(2026, 10, 10)      # inside version 2's range


def _commission_bps(reg, inst, size, as_of, known_by):
    e = reg.resolve(instrument_id=inst, venue_id="ibkr",
                    account_class="retail_spot", side="BUY", size_usd=size,
                    as_of_timestamp=as_of, known_by=known_by)
    return e.schedule_version, e.commission.bps


def _published_bps(inst, size):
    """IBKR's published form, computed here independently of the registry."""
    return max(FLOOR_USD[inst] / size * 1e4, RATE_BPS[inst])


@pytest.fixture(scope="module")
def reg():
    return cr.build_default_registry()


@pytest.mark.parametrize("inst", CROSSES)
@pytest.mark.parametrize("size", [1_000.0, 5_000.0, 100_000.0, 250_000.0])
def test_version_3_charges_the_published_minimum_form(reg, inst, size):
    on = cr.FX_MINIMUM_FORM_EFFECTIVE
    version, bps = _commission_bps(reg, inst, size, on, on)
    assert version == "3"
    assert bps == pytest.approx(_published_bps(inst, size), abs=1e-9)


@pytest.mark.parametrize("inst", CROSSES)
def test_version_2s_range_is_RESTATED_for_a_lookup_that_knows(reg, inst):
    version, bps = _commission_bps(reg, inst, 5_000.0, V2_DAY,
                                   cr.FX_MINIMUM_FORM_RECORDED)
    assert version == "2c"
    assert bps == pytest.approx(_published_bps(inst, 5_000.0), abs=1e-9)


@pytest.mark.parametrize("inst", CROSSES)
def test_TWIN_point_in_time_reads_of_version_2_do_not_move(reg, inst):
    """What the estate BELIEVED on a version-2 day is unchanged: rate + add."""
    version, bps = _commission_bps(reg, inst, 5_000.0, V2_DAY, V2_DAY)
    assert version == "2"
    assert bps == pytest.approx(RATE_BPS[inst] + FLOOR_USD[inst] / 5_000.0 * 1e4,
                                abs=1e-9)


def test_the_three_steps_are_declared_CORRECTIONS(reg):
    steps = {(s.instrument_id, s.from_version, s.to_version): s
             for s in cr.VERSION_STEPS
             if s.instrument_id in CROSSES and s.to_version == "3"}
    assert set(steps) == {(i, "2", "3") for i in CROSSES}
    for s in steps.values():
        assert s.kind == cr.CORRECTION
        assert s.restated_on == cr.FX_MINIMUM_FORM_RECORDED
    assert reg.correction_defects() == []


def test_no_open_fx_row_charges_its_USD_figure_as_an_ADD(reg):
    """The invariant the plant attacks, read off every open fx row."""
    on = cr.FX_MINIMUM_FORM_EFFECTIVE
    bad = [f"{s.instrument_id}@{s.version}" for s in reg.schedules
           if s.instrument_id.endswith(".FOREX") and s.venue == "ibkr"
           and not s.corrects and s.covers(on, on) and s.commission_flat_usd]
    assert bad == []


def test_PLANT_an_add_form_version_3_goes_RED(monkeypatch):
    """Re-plant the defect: version 3 keeps the flat add. The money pin and
    the invariant must both fail on the planted registry."""
    def planted(reg, v2):
        reg.register(dataclasses.replace(v2, effective_to=cr.FX_MINIMUM_FORM_EFFECTIVE))
        reg.register(dataclasses.replace(
            v2, version="3", effective_from=cr.FX_MINIMUM_FORM_EFFECTIVE,
            effective_to=None, recorded_at=cr.FX_MINIMUM_FORM_RECORDED))
    monkeypatch.setattr(cr, "_register_fx_v2_and_minimum_form", planted)
    planted_reg = cr.build_default_registry()
    on = cr.FX_MINIMUM_FORM_EFFECTIVE
    for inst in CROSSES:
        _, bps = _commission_bps(planted_reg, inst, 5_000.0, on, on)
        assert bps != pytest.approx(_published_bps(inst, 5_000.0), abs=1e-9), inst
    with pytest.raises(AssertionError):
        test_no_open_fx_row_charges_its_USD_figure_as_an_ADD(planted_reg)


def test_the_step_refuses_a_schedule_already_on_the_minimum_form(reg):
    eurusd = next(s for s in reg.schedules if s.instrument_id == "EURUSD.FOREX")
    with pytest.raises(cr.CostRegistryMisuse):
        cr._register_fx_v2_and_minimum_form(cr.CostRegistry(), eurusd)
