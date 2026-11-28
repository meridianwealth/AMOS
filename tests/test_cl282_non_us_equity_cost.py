"""F82 / CL-282: an unregistered NON-US equity is derived, not charged the
declared constant with no floor and no bound.

`cell_cost.derive_non_us_equity` stands on CL-224's footing: a FLOOR (the
exchange's published tiered commission plus the levies charged on every trade
there - a true lower bound), the conditional taxes INCLUDED in the charge with
their conditions named, and an identified Roll-15m's 99% upper bound for the
spread. The fee table is `cost_registry.NON_US_EQUITY_TIERED`, data only.
"""
import math
import random
from datetime import date, timedelta
from pathlib import Path

import pytest

from adaptive_apex.execution import cost_registry as cr
from adaptive_apex.research import cell_cost as cl

REPO = Path(__file__).resolve().parents[1]
AS_OF = date(2026, 10, 19)
CONST = 2 * 5.51 / 1e4


def _write_15m(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("date,value\n")
        for d, v in rows:
            fh.write(f"{d},{v:.8f}\n")


def _bounce(seed, s_bps, sigma, n, price, end=AS_OF):
    rng = random.Random(seed)
    t0 = end - timedelta(minutes=15 * (n + 1))
    m, out = price, []
    for i in range(n):
        m *= math.exp(rng.gauss(0.0, sigma))
        q = 1.0 if rng.random() < 0.5 else -1.0
        out.append(((t0 + timedelta(minutes=15 * i)).strftime("%Y-%m-%d %H:%M"),
                    m * (1.0 + q * s_bps / 2e4)))
    return out


def test_the_table_carries_twelve_exchanges_and_LSE_is_the_measured_tier():
    t = cr.NON_US_EQUITY_TIERED
    assert set(t) == {"HK", "TO", "TSE", "KO", "AU", "SG", "LSE", "AS", "PA",
                      "XETRA", "CO", "SW"}
    assert t["LSE"].rate_bps == cr.ISUS_MEASURED_BPS
    assert t["LSE"].min_local == cr.ISUS_MEASURED_MIN
    assert t["LSE"].verify is False
    # R-CL282-1 RATIFIED (addendum 821): every figure was read from IBKR's own
    # page on 2026-10-20; until then each said VERIFY, grade-secondary.
    assert all(f.verify is False for f in t.values()), \
        "every figure is primary-read since addendum 821"
    assert all(f.source for f in t.values())
    assert all("addendum 821" in f.source for k, f in t.items() if k != "LSE")
    evidence = (REPO / "artifacts" / "f82_non_us_equity_cost_2026-10-19"
                / "ibkr_pricing_2026-10-20")
    assert (evidence / "SHA256SUMS.txt").is_file(), "the cited pages are on record"
    for k in ("AS", "PA", "XETRA", "SW"):
        assert "STATED GAP" in t[k].source and "maximum" in t[k].source


def test_HK_floor_and_charge_by_hand(tmp_path):
    d = cl.derive_non_us_equity("0005.HK", as_of=AS_OF, equity_rt=CONST,
                                cache_dir=str(tmp_path))
    assert d.case == "FEES_OR_CONSTANT"
    # floor: 5 bps a side + 0.85 bps of levies a side, both legs
    assert d.floor * 1e4 == pytest.approx(11.7, abs=1e-9)
    # charge: the floor + stamp duty 10 bps on BOTH legs (no conversion charged)
    assert d.round_trip * 1e4 == pytest.approx(31.7, abs=1e-9)
    assert "HK stamp duty" in d.basis and "exempt" in d.basis
    assert "VERIFY" not in d.basis and "READ FROM IBKR'S OWN PAGE" in d.basis


def test_the_conversion_is_printed_and_never_charged_inside_the_derivation(tmp_path):
    """RE-POINTED 2026-10-26 (F93 / CL-330, ruling 838, prod-7a). This test
    pinned R-CL282-2: a `CHARGE_FX_CONVERSION` flag, False, that could flip
    the derivation ALONE. Ruling 838 charges the conversion in creation AND the
    registry in one act, so the flag is retired (a switch for creation alone is
    the disagreement R-CL282-2 existed to prevent). The derivation stays a FEE
    figure - the cell's conversion is charged once, by
    `cell_cost.conversion_for_cell`, for every source - and still prints the
    explicit-route reference figure, which is unchanged."""
    d = cl.derive_non_us_equity("0005.HK", as_of=AS_OF, equity_rt=CONST,
                                cache_dir=str(tmp_path))
    assert not hasattr(cl, "CHARGE_FX_CONVERSION")
    assert "is NOT charged here" in d.basis and "conversion_for_cell" in d.basis
    conv = cl._fx_conversion_round_trip_bps(AS_OF, cl.CREATION_NOTIONAL_USD)
    assert conv == pytest.approx(8.0, abs=1e-9)   # max(USD 2, 0.2 bps) at USD 5,000, two legs
    assert f"{conv:.2f} bps" in d.basis


def test_KO_minimum_binds_at_the_a_priori_won_rate(tmp_path):
    d = cl.derive_non_us_equity("005930.KO", as_of=AS_OF, equity_rt=CONST,
                                cache_dir=str(tmp_path))
    mb = 4000.0 / (cl.CREATION_NOTIONAL_USD * 1300.0) * 1e4
    assert mb > 6.0
    assert d.floor * 1e4 == pytest.approx(12.0, abs=1e-9), "the floor leaves the minimum out"
    assert d.round_trip * 1e4 == pytest.approx(2 * mb + 20.0, abs=1e-9)


def test_canada_per_share_needs_a_price_and_is_capped(tmp_path):
    assert cl.derive_non_us_equity("RY.TO", as_of=AS_OF, equity_rt=CONST,
                                   cache_dir=str(tmp_path)) is None
    d = cl.derive_non_us_equity("PENNY.TO", as_of=AS_OF, equity_rt=CONST,
                                share_price_local=0.10, cache_dir=str(tmp_path))
    # CAD 0.008 a share at CAD 0.10 is 800 bps, capped at 0.5% of value
    assert d.floor * 1e4 == pytest.approx(2 * 50.0, abs=1e-9)


def test_an_identified_roll_is_charged_at_its_bound_never_below_the_constant(tmp_path):
    _write_15m(tmp_path / "THIN_HK_15m.csv", _bounce(3, 80.0, 0.001, 3000, 20.0))
    d = cl.derive_non_us_equity("THIN.HK", as_of=AS_OF, equity_rt=CONST,
                                cache_dir=str(tmp_path))
    assert d.case == "THIN_ROLL" and d.spread_bps > 0
    assert d.round_trip * 1e4 > 31.7 + d.spread_bps, "fees + the UPPER bound, not the point"
    # design 2: a cheap-fee exchange with a small identified spread keeps the constant
    _write_15m(tmp_path / "CHEAP_TO_15m.csv", _bounce(4, 3.0, 0.0005, 6000, 200.0))
    c = cl.derive_non_us_equity("CHEAP.TO", as_of=AS_OF, equity_rt=CONST,
                                cache_dir=str(tmp_path))
    assert c.round_trip >= CONST


def test_nothing_dated_on_or_after_the_day_is_read(tmp_path):
    past = _bounce(5, 0.5, 0.001, 3000, 20.0)
    _write_15m(tmp_path / "CAUS_HK_15m.csv", past)
    a = cl.derive_non_us_equity("CAUS.HK", as_of=AS_OF, equity_rt=CONST,
                                cache_dir=str(tmp_path))
    fut = [((AS_OF + timedelta(minutes=15 * i)).strftime("%Y-%m-%d %H:%M"),
            20.0 * (1.01 if i % 2 else 0.99)) for i in range(3000)]
    _write_15m(tmp_path / "CAUS_HK_15m.csv", past + fut)
    b = cl.derive_non_us_equity("CAUS.HK", as_of=AS_OF, equity_rt=CONST,
                                cache_dir=str(tmp_path))
    assert (a.case, a.round_trip) == (b.case, b.round_trip)


def test_an_exchange_outside_the_table_is_not_derived():
    assert cl.non_us_exchange("AMD.US") is None
    assert cl.derive_non_us_equity("X.ZZ", as_of=AS_OF, equity_rt=CONST) is None


def test_the_opt_in_moves_no_existing_contract():
    kw = dict(symbol="0005.HK", as_of=AS_OF, crypto_rt=0.016, equity_rt=CONST)
    assert cl.kind_interim("equity", **kw).round_trip == CONST
    assert cl.kind_interim("equity", **kw, derive_us=True).round_trip == CONST
    k = cl.kind_interim("equity", **kw, derive_us=True, derive_non_us=True)
    assert k.round_trip > CONST and "DERIVED interim for unregistered non-US" in k.basis


def test_the_creation_loop_opts_in_at_both_calls():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert src.count("derive_us=True, derive_non_us=True)") == 2
