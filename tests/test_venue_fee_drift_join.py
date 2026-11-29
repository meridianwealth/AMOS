"""F10: the COST DRIFT reader joins on the registry's identity, compares a fee
in MONEY against the venue's own band, and resolves known by the CHECK day.

Fault rows CL-198 (a bare `CHFZAR` read as ABSENT beside the registry's
`CHFZAR.FOREX`) and the engineering half of CL-152 (three pre-Y08 ISUS preview
rows read as DRIFT against the superseded v2, priced in pence). The gate is
`scripts/mc_f10_cost_input.py` I7, which runs the same on the live stores.
"""
from __future__ import annotations

import copy

import pytest

from adaptive_apex.execution import venue_fee_measure as v
from adaptive_apex.execution.cost_registry import CostRegistry, build_default_registry

ON = "2026-10-12"

#: The 2026-10-01 ISUS preview as `latest_measurements` carries it: the
#: venue priced GBP 10.03 (0.1222 shares) and quoted a GBP 1.00-1.06 band.
ISUS_ROW = {"run_on": "2026-10-01", "venue": "ibkr", "instrument": "ISUS",
            "source": "what-if preview", "measured": True, "side": "BUY",
            "notional_usd": 1000.0, "share_price_usd": 8184.0, "fee_bps": 10.6,
            "raw": {"amount": {"amount": "10.03 GBP (0.1222 Shares)",
                               "commission": "1.00 ... 1.06 GBP",
                               "total": "~ 11.06 GBP"}}}
#: F85 / CL-741 (2026-11-29): the stored row's own p90 (1.425, the 2026-10-01
#: CHFZAR row of `data/health/ibkr_quote_spreads.jsonl`) is carried, because an
#: undeclared point is now read against both the median and the p90.
BARE_SPREAD = {"run_on": "2026-10-01", "venue": "ibkr", "instrument": "CHFZAR",
               "source": "quote sample", "measured": True,
               "median_spread_bps": 1.226, "p90_spread_bps": 1.425,
               "two_sided": 12, "samples": 12}


def test_a_bare_symbol_joins_to_the_one_registry_id_at_its_venue():
    got = v.drift_vs_registry([BARE_SPREAD], on=ON, max_age_days=None)[0]
    assert got["status"] == "EQUAL", got
    assert got["registry_instrument"] == "CHFZAR.FOREX"


def test_a_bare_symbol_two_ids_could_mean_is_REFUSED_not_guessed():
    reg = build_default_registry()
    amb = CostRegistry()
    for s in reg.schedules:
        amb.register(s)
    twin = copy.deepcopy(next(s for s in reg.schedules
                              if s.instrument_id == "CHFZAR.FOREX" and s.effective_to is None))
    twin.instrument_id = "CHFZAR.IDEALPRO"
    amb.register(twin)
    got = v.drift_vs_registry([BARE_SPREAD], on=ON, registry=amb,
                              max_age_days=None)[0]
    assert got["status"] == "AMBIGUOUS" and "refused" in got["detail"]


def test_the_ISUS_preview_lands_INSIDE_the_venues_band_against_the_correction():
    got = v.drift_vs_registry([ISUS_ROW], on=ON, max_age_days=None)[0]
    assert got["status"] == "EQUAL", got
    assert got["priced_currency"] == "GBP" and got["priced_amount"] == pytest.approx(10.03)
    assert got["measured_band"] == [1.00, 1.06]
    assert got["schedule"].startswith("ISUS_IBKR_MEASURED")


def test_a_registry_figure_outside_the_band_is_DRIFT():
    row = copy.deepcopy(ISUS_ROW)
    row["raw"]["amount"]["commission"] = "3.00 ... 3.06 GBP"
    assert v.drift_vs_registry([row], on=ON,
                               max_age_days=None)[0]["status"] == "DRIFT"


def test_known_by_the_measurement_day_would_read_the_superseded_v2():
    """Why `known_by` is the CHECK day: before the correction was recorded the
    same row resolves v2, the floor-as-an-add error G37 corrected."""
    early = v.drift_vs_registry([ISUS_ROW], on="2026-10-05",
                                max_age_days=None)[0]
    assert early["status"] == "DRIFT"
    assert "INTERIM_UNMEASURED@2" in early["schedule"]


def test_a_row_whose_priced_amount_cannot_be_read_is_UNMEASURED_never_a_drift():
    row = copy.deepcopy(ISUS_ROW)
    row["raw"] = {}
    got = v.drift_vs_registry([row], on=ON, max_age_days=None)[0]
    assert got["status"] == "UNMEASURED"


def test_a_Y08_row_with_bps_withheld_is_still_compared_in_money(tmp_path):
    """Y08 withholds `commission_bps` where the contract's currency differs
    from the request; the commission in money is still a measurement."""
    import json
    row = {"run_on": "2026-10-02", "symbol": "ISUS", "side": "BUY",
           "notional_usd": 1000.0, "commission_bps": None, "commission_usd": 1.06,
           "commission_bps_absent": "contract currency GBP != request USD",
           "ordered_amount": 10.03, "ordered_currency": "GBP", "last_price": 8184.0,
           "raw_response": ISUS_ROW["raw"]}
    (tmp_path / v.IBKR_PREVIEWS_BASENAME).write_text(json.dumps(row) + "\n", encoding="utf-8")
    rows = v.latest_measurements(str(tmp_path))
    assert len(rows) == 1 and rows[0]["ordered_amount"] == 10.03
    assert v.drift_vs_registry(rows, on=ON,
                               max_age_days=None)[0]["status"] == "EQUAL"
