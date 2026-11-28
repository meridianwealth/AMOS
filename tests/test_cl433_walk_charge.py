"""CL-433 (F10 LOOP-COST-INPUT): the Kraken creation walk charge, decided PER
INSTRUMENT from its own clean kappa bound by R-CL216-3's rule.

RULED by Hussain — ledger addendum 965 and its dated note of 2026-10-28
("yes"): BTC P3 (pending; the rule's P2 on its registered break world is
presented, not applied), ETH P3, SOL P1 with its bound stated, every
instrument without a bound P1 with the stated gap. Research note
`research/R-CL433-per-pair-walk-charge.md`.

Every block here is SYNTHETIC: no live store is read, so these tests are
hermetic.
"""
from datetime import date

import pytest

from adaptive_apex.execution import kappa_estimate as ke
from adaptive_apex.execution import venue_fee_measure as vf
from adaptive_apex.prospecting import cost_coverage as cc
from adaptive_apex.research import cell_cost as cl

AS_OF = date(2026, 10, 28)
TOUCH_BPS = 162.0
WALK_5K = 40.0


def _touch_block(instrument, *, venue="kraken", walk=WALK_5K, filled=True,
                 fits=False):
    return {"instrument": instrument, "venue": venue, "asset_class": "crypto",
            "source": cc.VENUE_MEASUREMENT, "round_trip": TOUCH_BPS / 1e4,
            "round_trip_bps": TOUCH_BPS, "round_trip_is_lower_bound": True,
            "figure_notional_usd": None,
            "touch_profile": {"5000.0": {"filled": filled, "fits_at_touch": fits,
                                         "walk_bps": walk}}}


# ─────────────────────────────────────────────── the declared decision

def test_the_declared_decisions_are_the_ruled_ones():
    got = {k: d["design"] for k, d in ke.WALK_CHARGE.items()}
    assert got == {"BTC-USD": "P3", "ETH-USD": "P3", "SOL-USD": "P1"}
    # P2 is never applied without a ruling: BTC's rule reading is P2 and its
    # design stays P3.
    assert ke.WALK_CHARGE["BTC-USD"]["rule_reads"] == "P2"
    assert all(d["design"] in ("P1", "P3") for d in ke.WALK_CHARGE.values())


def test_an_instrument_without_a_bound_is_P1_with_the_stated_gap():
    for inst in ("ACA-USD", "ALGO-USD", "PAXG-USD", "", None):
        d = ke.walk_decision(inst)
        assert d["design"] == "P1" and d["fraction"] == 0.0
        assert d["why"] == ke.WALK_UNOBSERVED and "UNOBSERVED" in d["why"]


def test_a_vendor_spelling_never_inherits_the_venue_pairs_decision():
    # The block keys on the venue's own symbol; a different spelling is a
    # different instrument here and reads P1 (R-CL223-1: no transfer).
    assert ke.walk_decision("ETH-USD.CC")["design"] == "P1"


def test_the_decision_names_the_bound_that_decided_it():
    why = ke.walk_decision("SOL-USD")["why"]
    assert "0.0000" in why and "n 152" in why and "addendum 965" in why
    assert "floor, not a measurement" in why


# ─────────────────────────────────────────────── the charge

def test_a_P3_instrument_is_charged_the_touch_plus_half_the_walk():
    rt, note = cl.block_round_trip(_touch_block("ETH-USD"), "crypto", as_of=AS_OF)
    assert rt == pytest.approx((TOUCH_BPS + 0.5 * WALK_5K) / 1e4, abs=1e-15)
    assert "PLUS 0.5 of the one-read buy-side walk" in note
    assert "0.6955" in note and "addendum 965" in note


def test_BTC_is_charged_P3_not_the_P2_its_rule_now_reads():
    rt, _ = cl.block_round_trip(_touch_block("BTC-USD"), "crypto", as_of=AS_OF)
    assert rt == pytest.approx((TOUCH_BPS + 0.5 * WALK_5K) / 1e4, abs=1e-15)


@pytest.mark.parametrize("inst", ["SOL-USD", "ACA-USD"])
def test_a_P1_instrument_is_charged_the_touch_alone_and_says_why(inst):
    rt, note = cl.block_round_trip(_touch_block(inst), "crypto", as_of=AS_OF)
    assert rt == pytest.approx(TOUCH_BPS / 1e4, abs=1e-15)
    assert "LOWER BOUND" in note and ke.walk_decision(inst)["why"] in note


def test_a_non_kraken_touch_block_carries_no_kappa_decision():
    rt, note = cl.block_round_trip(_touch_block("ETH-USD", venue="binance"),
                                   "crypto", as_of=AS_OF)
    assert rt == pytest.approx(TOUCH_BPS / 1e4, abs=1e-15)
    assert "addendum 965" not in note


@pytest.mark.parametrize("kw", [{"filled": False}, {"walk": None}])
def test_P3_with_no_walk_to_share_is_the_touch_and_says_so(kw):
    rt, note = cl.block_round_trip(_touch_block("ETH-USD", **kw), "crypto",
                                   as_of=AS_OF)
    assert rt == pytest.approx(TOUCH_BPS / 1e4, abs=1e-15)
    assert "gives no walk" in note


def test_a_walk_of_zero_at_the_touch_adds_nothing():
    rt, _ = cl.block_round_trip(_touch_block("ETH-USD", walk=0.0, fits=True),
                                "crypto", as_of=AS_OF)
    assert rt == pytest.approx(TOUCH_BPS / 1e4, abs=1e-15)


def test_the_fraction_is_the_designs_own():
    assert ke.WALK_DESIGN_FRACTION == {"P1": 0.0, "P3": 0.5, "P2": 1.0}
    for inst, d in ke.WALK_CHARGE.items():
        assert ke.walk_decision(inst)["fraction"] == ke.WALK_DESIGN_FRACTION[d["design"]]


# ─────────────────────────────────────────────── kappa_floor reads the clean subset

def _run(kappa, *, touch=0.0, age=0.5, pair="ETH-USD"):
    return {"pair": pair, "informative": True, "kappa": kappa,
            "first_fill_vs_touch_bps": touch, "snapshot_age_s": age,
            "notional_usd": 500.0, "ord_type": "m"}


def test_kappa_floor_twin_raw_and_clean_rows_read_the_same():
    clean = [_run(0.9 + 0.001 * i) for i in range(40)]
    dirty = [_run(0.0, touch=3.0) for _ in range(60)]   # off-touch: not clean
    assert ke.kappa_floor(clean + dirty) == ke.kappa_floor(clean)
    assert ke.kappa_floor(clean) == pytest.approx(0.9, abs=0.05)


def test_plant_the_raw_store_bound_is_what_the_old_floor_read():
    # The defect this fold fixes: summarising the RAW rows drags the bound
    # to the off-touch rows' 0.0. Re-planted here on the pre-fold arithmetic.
    clean = [_run(0.9 + 0.001 * i) for i in range(40)]
    dirty = [_run(0.0, touch=3.0) for _ in range(60)]
    raw_bound = ke.summarise(clean + dirty, seed=20261015)["__pooled__"]["kappa_lower95"]
    assert raw_bound == 0.0 and ke.kappa_floor(clean + dirty) > 0.8


def test_pair_floors_is_per_pair_over_the_clean_subset():
    rows = ([_run(1.0, pair="BTC-USD") for _ in range(25)]
            + [_run(0.2, pair="SOL-USD") for _ in range(25)]
            + [_run(5.0, pair="SOL-USD", age=9.0) for _ in range(25)])   # stale
    pf = ke.pair_floors(rows)
    assert pf["BTC-USD"]["lower95"] == pytest.approx(1.0)
    assert pf["SOL-USD"]["n"] == 25 and pf["SOL-USD"]["lower95"] == pytest.approx(0.2)


# ─────────────────────────────────────────────── the nightly line

def test_the_cost_drift_line_names_each_bound_even_with_nothing_measured():
    for line in (vf.one_line([]), ke.walk_charge_line()):
        for inst, d in ke.WALK_CHARGE.items():
            assert f"{inst} {d['design']} at lower95 {d['lower95']:.4f}" in line
        assert "rule reads P2 - presented" in line
        assert "every other Kraken touch block P1" in line
    assert vf.one_line([]).startswith("nothing measured yet")


def test_the_block_sentence_names_creations_walk_decision_for_kraken_only():
    note = cc.touch_snapshot_note({"filled": True, "fits_at_touch": False,
                                   "walk_bps": 10.0}, 5000.0, charged_fraction=0.5)
    assert "0.5 of it charged" in note
    plain = cc.touch_snapshot_note({"filled": True, "fits_at_touch": False,
                                    "walk_bps": 10.0}, 5000.0)
    assert plain.endswith("NOT charged (R-CL216-3)")
