"""The live gate: closed until the authority signs, and every ruled
guard behind it real.

Build order P6's shape, pinned:

* **No sign-off record → no order path**, and coverage is per CLASS —
  a record covering crypto opens nothing for equities.
* **T-R4:** an unmeasured impact refuses; impact beyond 10% of the dial
  refuses.
* **T-R6:** a ramp step requires ALL THREE conditions; an alarm blocks
  a step outright.
* **T-R9:** the book goes short → refused; the buy outruns cash →
  refused — the gate sees the book, not the strategy.
* **T-R2:** the four live-minus-twin parts compute, and the unfilled
  remainder is a measured opportunity cost.
"""

import json

import pytest

from adaptive_apex.testing.t2_live_gate import (
    LiveGateClosed, LiveGateMisuse, net_book_check, next_ramp_step,
    pilot_size, require_authority, shortfall_vs_twin)


class TestTheGate:
    def test_no_record_means_no_order_path(self, tmp_path):
        with pytest.raises(LiveGateClosed, match="runs to T1"):
            require_authority("spot_equity",
                              signoff_path=tmp_path / "none.json")

    def test_coverage_is_per_class(self, tmp_path):
        p = tmp_path / "signoff.json"
        p.write_text(json.dumps({
            "authority": "—appointed authority—",
            "signed_on": "2027-01-01",
            "classes_covered": ["spot_crypto"]}), encoding="utf-8")
        rec = require_authority("spot_crypto", signoff_path=p)
        assert rec["signed_on"] == "2027-01-01"
        with pytest.raises(LiveGateClosed, match="per class"):
            require_authority("spot_equity", signoff_path=p)

    def test_an_incomplete_record_stays_closed(self, tmp_path):
        p = tmp_path / "signoff.json"
        p.write_text(json.dumps({"authority": " ", "signed_on": "",
                                 "classes_covered": ["spot_equity"]}),
                     encoding="utf-8")
        with pytest.raises(LiveGateClosed, match="incomplete"):
            require_authority("spot_equity", signoff_path=p)


class TestPilotAndRamp:
    def test_unmeasured_impact_refuses(self):
        with pytest.raises(LiveGateMisuse, match="provenance"):
            pilot_size(venue_minimum=1.0, modelled_impact_bps=0.1,
                       impact_provenance=" ", cost_dial_bps=8.0)

    def test_impact_beyond_a_tenth_of_the_dial_refuses(self):
        with pytest.raises(LiveGateMisuse, match="10%"):
            pilot_size(venue_minimum=1.0, modelled_impact_bps=1.0,
                       impact_provenance="measured on the book",
                       cost_dial_bps=8.0)
        assert pilot_size(venue_minimum=1.0, modelled_impact_bps=0.7,
                          impact_provenance="measured on the book",
                          cost_dial_bps=8.0) == 1.0

    def test_a_ramp_step_needs_all_three_and_no_alarm(self):
        # F181 / CL-716 (ruled, addendum 1231): a step above the pilot also needs
        # G6-2 met, so the cost-evidence tests run on a holder that has met it.
        ok = dict(precision_met=True, dials_crossed=[],
                  capacity_remeasured_at_new_size=True,
                  evidence={"status": "SIZED", "g62_lower_95": 0.02})
        assert next_ramp_step(current_fraction=0.25, **ok) == 0.50
        assert next_ramp_step(current_fraction=1.00, **ok) == 1.00
        with pytest.raises(LiveGateMisuse, match="demotion lane"):
            next_ramp_step(current_fraction=0.25,
                           **{**ok, "dials_crossed": ["cost"]})
        with pytest.raises(LiveGateMisuse, match="re-measured"):
            next_ramp_step(current_fraction=0.25,
                           **{**ok,
                              "capacity_remeasured_at_new_size": False})


class TestNetting:
    def test_the_book_going_short_is_refused(self):
        with pytest.raises(LiveGateMisuse, match="goes short"):
            net_book_check(instrument="AMD.US",
                           live_positions={"AMD.US": 1.0},
                           order_qty=-2.0, price=100.0,
                           cash_available=1e6)

    def test_borrowed_exposure_is_refused(self):
        with pytest.raises(LiveGateMisuse, match="borrowed"):
            net_book_check(instrument="AMD.US", live_positions={},
                           order_qty=100.0, price=100.0,
                           cash_available=500.0)

    def test_a_clean_add_returns_the_net(self):
        assert net_book_check(instrument="AMD.US",
                              live_positions={"AMD.US": 1.0},
                              order_qty=1.0, price=100.0,
                              cash_available=1000.0) == 2.0


class TestShortfall:
    def test_the_four_parts_compute_and_opportunity_is_measured(self):
        s = shortfall_vs_twin(decision_price=100.0, live_fill=100.30,
                              twin_fill=100.10, fees_bps=5.51,
                              filled_qty=0.5, ordered_qty=1.0,
                              close_after=101.0, side="buy")
        # F68 / CL-1197 (2026-12-21): every part is bps of the ORDER's paper
        # notional, so the four sum to the shortfall; on this half fill the
        # executed parts are halved. Was delay 10, implicit 20, explicit 5.51
        # per FILLED unit beside an order-weighted opportunity: mixed bases.
        assert s["delay"] == pytest.approx(5.0)       # twin vs decision, half filled
        assert s["implicit"] == pytest.approx(10.0)   # live vs twin, half filled
        assert s["explicit"] == pytest.approx(2.755)
        assert s["opportunity"] == pytest.approx(50.0)  # half unfilled
        assert s["per_filled_unit"] == pytest.approx(
            {"delay": 10.0, "implicit": 20.0, "explicit": 5.51})
        assert s["total"] == pytest.approx(5.0 + 10.0 + 2.755 + 50.0)
        full = shortfall_vs_twin(decision_price=100.0, live_fill=100.3,
                                 twin_fill=100.1, fees_bps=5.51,
                                 filled_qty=1.0, ordered_qty=1.0,
                                 close_after=101.0, side="buy")
        assert full["opportunity"] == 0.0
