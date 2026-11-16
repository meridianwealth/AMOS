"""US-listed equities on IBKR's tiered plan — the per-share leg of the cost
registry, registered 2026-09-22 under Hussain's ruling ("build the
per-share rule into the registry first, then a properly sized sample
trade measures it").

Pins: the per-share arithmetic on planted sizes (the USD 0.35 minimum
dominating a fractional pilot, the rate at institutional size, the 1%
maximum binding on a penny stock, SELL-only SEC and FINRA legs with the
TAF cap); a per-share lookup without a share price is refused, never
zero; the T2 dial reads the per-share part as RATE (size-invariant given
the price) and the minimum as a size term, and returns ABSENT with the
reason when no price is supplied; the book resolver threads a price
function; existing schedules are byte-identical in behaviour; the spread
estimators recover planted spreads at intraday frequency and the
daily-bar estimators' refutation is pinned as the finding it was; the
four registered figures match a re-derivation from the cached series.
"""

from __future__ import annotations

import math
import pathlib
import random
import sys
from datetime import date

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution import spread_estimate as se                  # noqa: E402
from adaptive_apex.execution.cost_registry import (                        # noqa: E402
    CostRegistryMisuse, CostSchedule, FINRA_TAF_CAP_USD, IBKR_US_TIERED_MIN_USD,
    SEC_SECTION_31_BPS, US_EQUITY_TIERED_SPREADS, build_default_registry,
    us_equity_ibkr_tiered)
from adaptive_apex.testing.cost_dial import (                              # noqa: E402
    CostDial, CostDialAbsent, resolve_book, resolve_cost_dial)

ON = date(2026, 9, 22)
AMD = 615.52


def _amd(side, size, px=AMD):
    return build_default_registry().resolve(
        instrument_id="AMD.US", venue_id="ibkr", account_class="retail_spot",
        side=side, size_usd=size, as_of_timestamp=ON, share_price_usd=px)


def test_the_minimum_dominates_a_fractional_pilot_and_the_rate_rules_at_size():
    pilot = _amd("BUY", 33.0)                       # the GBP 25 pilot buys 0.054 AMD
    # the broker's rule, found by this pin's first run: the 1% MAXIMUM caps
    # even the USD 0.35 minimum, so a USD 33 order pays 0.33, not 0.35
    shares = 33.0 / AMD
    comm = min(max(0.0035 * shares, IBKR_US_TIERED_MIN_USD), 0.01 * 33.0)
    assert comm == pytest.approx(0.33)
    assert pilot.commission.bps == pytest.approx(
        (comm + 0.0032 * shares) / 33.0 * 1e4, rel=1e-6)
    assert pilot.commission.bps > 99.0
    big = _amd("BUY", 100_000.0)                     # 162 shares: 0.57 + 0.52 venue
    assert big.commission.bps == pytest.approx((0.0035 + 0.0032) / AMD * 1e4, rel=1e-6)
    assert big.commission.bps < 0.2
    # `G22 CP-HALFSPREAD`: both the point and its BAND halve, because the
    # band is the uncertainty on the same halved quantity.
    assert big.spread_cost.bps == 0.08 and big.spread_cost.spread_bps == 10.715
    assert any("sample trade" in g for g in big.stated_gaps)


def test_the_one_percent_maximum_binds_on_a_penny_stock():
    sch = us_equity_ibkr_tiered("PENNY.US", 50.0, 10.0)
    parts = sch.price("BUY", 100.0, share_price_usd=0.10)   # 1,000 shares: 3.50 > 1.00
    venue_bps = 0.0032 * 1000 / 100.0 * 1e4
    assert parts["commission"].bps == pytest.approx(100.0 + venue_bps, rel=1e-9)


def test_sells_carry_sec_and_finra_and_buys_do_not():
    buy, sell = _amd("BUY", 10_000.0), _amd("SELL_TO_CLOSE", 10_000.0)
    assert buy.transaction_tax.bps == 0.0
    shares = 10_000.0 / AMD
    assert sell.transaction_tax.bps == pytest.approx(
        SEC_SECTION_31_BPS + 0.000195 * shares / 10_000.0 * 1e4, rel=1e-9)
    # the TAF cap binds on a very large sale of a cheap share
    sch = us_equity_ibkr_tiered("CHEAP.US", 1.0, 1.0)
    parts = sch.price("SELL_TO_CLOSE", 1_000_000.0, share_price_usd=2.0)   # 500k shares
    assert parts["transaction_tax"].bps == pytest.approx(
        SEC_SECTION_31_BPS + FINRA_TAF_CAP_USD / 1_000_000.0 * 1e4, rel=1e-9)


def test_a_per_share_lookup_without_a_price_is_refused_never_zero():
    reg = build_default_registry()
    with pytest.raises(CostRegistryMisuse, match="share price"):
        reg.resolve(instrument_id="AMD.US", venue_id="ibkr", account_class="retail_spot",
                    side="BUY", size_usd=1000.0, as_of_timestamp=ON)
    with pytest.raises(CostRegistryMisuse, match="share price"):
        _amd("BUY", 1000.0, px=0.0)


def test_existing_schedules_are_unchanged_by_the_new_fields():
    reg = build_default_registry()
    isus = reg.resolve(instrument_id="ISUS", venue_id="ibkr", account_class="retail_spot",
                       side="BUY", size_usd=1000.0, as_of_timestamp=date(2026, 9, 21))
    # `G22`: 5 commission + 10 half-spread (was 5 + 20).
    assert isus.total_bps == 15.0
    btc = reg.resolve(instrument_id="BTC-USD", venue_id="kraken", account_class="retail_spot",
                      side="BUY", size_usd=1000.0, as_of_timestamp=ON)
    assert btc.commission.bps == 80.0
    # Dated 2026-11-16 (F128 / CL-694, R-CL694-1): the four Toronto rows are
    # the first non-US rows priced per share (IBKR's CAD 0.008 a share), so
    # they need a share price exactly as the USEQ_ rows do. Declared by name.
    toronto = {f"EQ_{s}_TO_IBKR_TIERED_INTERIM_UNMEASURED" for s in ("DOL", "IMO", "STN", "TIH")}
    assert not any(s.needs_share_price for s in reg.schedules
                   if not s.schedule_id.startswith("USEQ_") and s.schedule_id not in toronto)
    assert {s.schedule_id for s in reg.schedules if s.schedule_id in toronto
            and s.needs_share_price} == toronto


def test_the_dial_reads_the_per_share_part_as_rate_and_the_minimum_as_size():
    small = resolve_cost_dial(instrument="AMD.US", on=ON, notional_usd=33.0,
                              share_price_usd=AMD)
    large = resolve_cost_dial(instrument="AMD.US", on=ON, notional_usd=100_000.0,
                              share_price_usd=AMD)
    assert isinstance(small, CostDial) and isinstance(large, CostDial)
    assert small.dial_bps == pytest.approx(large.dial_bps)          # size-invariant rate
    assert small.at_notional["flat_round_trip_bps"] > 190.0         # the 1%-capped minimum, twice
    assert large.at_notional["flat_round_trip_bps"] == pytest.approx(0.0, abs=1e-6)
    assert small.at_notional["share_price_usd"] == AMD
    # the rate carries spread both ways and the regulatory legs on the sell
    assert large.sell_rate_bps > large.buy_rate_bps
    assert large.sell_rate_bps - large.buy_rate_bps == pytest.approx(
        SEC_SECTION_31_BPS + 0.000195 / AMD * 1e4, rel=1e-6)


def test_the_dial_is_absent_with_the_reason_when_no_price_is_supplied():
    out = resolve_cost_dial(instrument="AMD.US", on=ON, notional_usd=33.0)
    assert isinstance(out, CostDialAbsent) and "PER SHARE" in out.reason
    rows = [{"strategy_id": "S-AMD", "instrument": "AMD.US"},
            {"strategy_id": "S-ISUS", "instrument": "ISUS"}]
    dials, absent = resolve_book(rows, on=ON, notional_usd=33.0,
                                 price_of=lambda inst, on: AMD if inst == "AMD.US" else None)
    assert "S-AMD" in dials and "S-ISUS" in dials         # ISUS needs no price
    dials2, absent2 = resolve_book(rows, on=ON, notional_usd=33.0)
    assert "S-AMD" in absent2 and "S-ISUS" in dials2


# ------------------------------------------------------- the spread estimators

def _bounce_world(s, v, n=20000, seed=3):
    rng = random.Random(seed)
    m, out = 100.0, []
    for _ in range(n):
        m *= 1 + rng.gauss(0, v)
        out.append(m * (1 + (s / 2 if rng.random() < 0.5 else -s / 2)))
    return out


def test_roll_recovers_a_planted_spread_at_intraday_frequency_and_reads_zero_without_bounce():
    for s in (0.0002, 0.0010, 0.0020):
        est, _ = se.roll_spread_bps(_bounce_world(s, 0.0005))
        assert est == pytest.approx(s * 1e4, abs=0.4)
    rng = random.Random(5)
    rng = random.Random(5)
    m, mom = 100.0, []
    r = 0.0
    for _ in range(5000):                                   # momentum: positive autocovariance
        r = 0.5 * r + rng.gauss(0, 0.001)
        m *= 1 + r
        mom.append(m)
    assert se.roll_spread_bps(mom)[0] == 0.0
    with pytest.raises(se.SpreadEstimateMisuse):
        se.roll_spread_bps([1.0, 2.0])


def test_corwin_schultz_recovers_a_flat_planted_spread_and_reads_volatility_as_spread():
    """The 2026-09-22 finding, pinned: at daily frequency on a volatile
    name the range estimator reads volatility as spread (a planted 2 bps
    read as tens of bps), which is why it is not the registered point."""
    s = 0.002
    hs, ls = [100 * (1 + s / 2)] * 300, [100 * (1 - s / 2)] * 300
    assert se.cs_spread_bps(hs, ls)[0] == pytest.approx(20.0, abs=0.05)
    rng = random.Random(1)
    H, L = [], []
    m = 100.0
    for _ in range(2000):
        path = [m]
        for _ in range(20):
            path.append(path[-1] * (1 + rng.gauss(0, 0.03 / 20 ** 0.5)))
        m = path[-1]
        H.append(max(path) * (1 + 0.0001)); L.append(min(path) * (1 - 0.0001))
    assert se.cs_spread_bps(H, L)[0] > 50.0            # a 2-bps spread read as > 50


#: The window that reproduces each registered figure, one per instrument,
#: baked into its own committed fixture. The end dates DIFFER because each
#: schedule was derived on the day it was registered against whatever the
#: cache then held — AMD through 2026-09-18 (6,534 pairs), the other three
#: through 2026-09-21 (2,246 and 2,997 pairs), each matching the pair count
#: its own basis string in cost_registry.py states.
_ROLL_FIXTURE_WINDOW = {"AMD.US": ("2025-09-22", "2026-09-18"),
                        "CHRW.US": ("2025-09-22", "2026-09-21"),
                        "AIQUY.US": ("2025-09-22", "2026-09-21"),
                        "ATEYY.US": ("2025-09-22", "2026-09-21")}


def test_the_registered_spreads_match_a_rederivation_from_the_cached_series():
    """REPAIRED 2026-09-23 (ruling R4, Hussain; ledger addendum 373).

    THIS CHECK WAS A TIME BOMB AND IT WENT OFF. It re-derived from
    `data/cache/*_15m.csv` — UNTRACKED files a daemon refreshes — over a
    window it hard-coded as ending 2026-09-22, while the registered
    figures had been derived from data ending 2026-09-18 and -21. The two
    agreed only because the cache had no later bars on the day the test
    was written. A refresh at 06:25 on 2026-09-23 moved AMD's read from
    21.43 to 17.78 and the suite went red on a defect nobody introduced.

    IT NOW READS A COMMITTED FIXTURE, so it pins ARITHMETIC rather than a
    mutable cache, and each instrument carries the window its own figure
    actually came from. It still fails if the estimator changes, which is
    what the check is for. It can no longer fail because a daemon ran.
    """
    for inst, spread, band, basis in US_EQUITY_TIERED_SPREADS:
        safe = inst.replace(".", "_")
        fixture = REPO / "tests" / "fixtures" / f"{safe}_15m_roll_window.csv"
        assert fixture.exists(), (
            f"{inst}: the committed roll-window fixture is missing. This "
            "check reads a fixture on purpose (ruling R4) — it must never "
            "fall back to data/cache, which is untracked and refreshed.")
        start, end = _ROLL_FIXTURE_WINDOW[inst]
        roll = se.roll_spread_from_close_csv(str(fixture), start=start, end=end)
        if "thin" in basis:
            assert roll["spread_bps"] == pytest.approx(spread, abs=0.01)
        else:
            assert band == pytest.approx(max(roll["spread_bps"], spread), abs=0.01)
            assert spread <= 1.0                          # one tick on a > USD 100 share


def test_the_roll_fixtures_are_not_the_live_cache():
    """The repair's own guard. If someone points this back at
    `data/cache`, or regenerates a fixture from a later window, the pair
    counts stop matching the basis strings in `cost_registry.py` and this
    fails. The counts are the link between the registered figure and the
    data it came from."""
    expected_pairs = {"AMD.US": 6534, "AIQUY.US": 2246, "ATEYY.US": 2997}
    for inst, pairs in expected_pairs.items():
        safe = inst.replace(".", "_")
        fixture = REPO / "tests" / "fixtures" / f"{safe}_15m_roll_window.csv"
        start, end = _ROLL_FIXTURE_WINDOW[inst]
        got = se.roll_spread_from_close_csv(str(fixture), start=start, end=end)
        assert got["pairs"] == pairs, (
            f"{inst}: fixture has {got['pairs']} pairs, the registered "
            f"basis states {pairs}. The fixture is not the window the "
            "figure was derived from.")
