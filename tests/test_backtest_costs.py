"""Backtests must resolve cost, not declare it — and must say how much stuck.

**THE DEFECT THIS PINS (R-002).** Four backtest runners each carried their own
cost constant — `ROUND_TRIP_BPS = 11.02`, `= 50.0` — while CLAUDE.md names
`execution/cost_registry.py` "the single source". They were matched to it BY
HAND: correct on the day, structurally unable to stay correct. The registry
knows Kraken's taker fee doubled on 2026-07-31; a flat scalar cannot.

**AND THE REGISTRY CANNOT PRICE THE BACKTEST WINDOW.** Measured 2026-08-25:
16 of 3,582 ISUS bars resolve (0.45%), and there is NO US-equity schedule at
all (0.0%). So the fix is not to invent history into the registry — it is to
ask, fall back explicitly, and COUNT the fallback.
"""
import datetime as dt

import pytest

from adaptive_apex.research.backtest_costs import (
    BacktestCostMisuse, CostBasis, price_window,
)


DATES_2011 = [dt.date(2011, 1, 3) + dt.timedelta(days=i) for i in range(30)]
DATES_2026 = [dt.date(2026, 8, 3) + dt.timedelta(days=i) for i in range(10)]


# ── the registry is asked first ──────────────────────────────────────────────

def test_a_date_the_registry_covers_is_RESOLVED_not_assumed():
    """ISUS/ibkr is registered from 2026-07-31, so August 2026 must resolve."""
    b = price_window(instrument_id="ISUS", venue_id="ibkr",
                     account_class="retail_spot", dates=DATES_2026,
                     size_usd=10_000.0, interim_per_side_bps=25.0,
                     interim_basis="interim, for the test")
    assert b.resolved_bars > 0
    assert b.resolved_fraction == 1.0


def test_a_date_before_the_schedule_is_ASSUMED_and_counted():
    """**The registry refuses rather than substituting a nearest match**, and
    that refusal is the fact the run must carry."""
    b = price_window(instrument_id="ISUS", venue_id="ibkr",
                     account_class="retail_spot", dates=DATES_2011,
                     size_usd=10_000.0, interim_per_side_bps=25.0,
                     interim_basis="interim, for the test")
    assert b.resolved_bars == 0 and b.assumed_bars == len(DATES_2011)
    assert b.refusals and "No cost schedule" in b.refusals[0]


def test_an_instrument_with_no_schedule_reports_zero_coverage():
    """**There is no US-equity schedule at all.** Zero is the honest output;
    it names the gap instead of implying the figure came from the registry."""
    b = price_window(instrument_id="SPY", venue_id="ibkr",
                     account_class="retail_spot", dates=DATES_2026,
                     size_usd=10_000.0, interim_per_side_bps=5.51,
                     interim_basis="interim, for the test")
    assert b.resolved_fraction == 0.0
    assert "0 RESOLVED" in b.summary()


# ── the fallback cannot be silent ────────────────────────────────────────────

def test_an_interim_without_a_stated_basis_is_refused():
    """**A number with no basis is the hand-matched constant this replaced**
    (R1: state the basis in the same breath as the figure)."""
    with pytest.raises(BacktestCostMisuse, match="needs a stated basis"):
        price_window(instrument_id="SPY", venue_id="ibkr",
                     account_class="retail_spot", dates=DATES_2026,
                     size_usd=10_000.0, interim_per_side_bps=5.51,
                     interim_basis="")


def test_no_interim_means_UNPRICED_rather_than_zero():
    """A window the registry cannot price and for which nobody named an
    interim has NO cost — and asking for one raises rather than returning
    0.0, which would read as a free instrument."""
    b = price_window(instrument_id="SPY", venue_id="ibkr",
                     account_class="retail_spot", dates=DATES_2026,
                     size_usd=10_000.0)
    assert b.total_bars == 0
    with pytest.raises(BacktestCostMisuse, match="no cost to report"):
        b.round_trip_bps


def test_the_summary_carries_cost_AND_coverage_together():
    """**The number alone is what let a hand-matched constant pass for a
    resolved one.** They travel together or the defect returns in a new
    shape."""
    b = price_window(instrument_id="ISUS", venue_id="ibkr",
                     account_class="retail_spot",
                     dates=DATES_2011 + DATES_2026, size_usd=10_000.0,
                     interim_per_side_bps=25.0,
                     interim_basis="interim, for the test")
    s = b.summary()
    assert "round trip" in s and "RESOLVED" in s and "ASSUMED" in s
    assert b.resolved_bars and b.assumed_bars      # a genuinely mixed window


# ── no runner may declare its own constant again ─────────────────────────────

RUNNERS = ("scripts/library_backtest.py", "scripts/backtest_s023_breadth.py",
           "scripts/backtest_s054_crisis.py",
           "scripts/backtest_s210_index_add.py")


@pytest.mark.parametrize("name", RUNNERS)
def test_no_runner_defines_a_live_round_trip_constant(name):
    """**THE REGRESSION GUARD.** A fresh `ROUND_TRIP_BPS = ...` is a second
    source of truth for cost, silently correct until a fee changes."""
    import pathlib
    src = (pathlib.Path(__file__).resolve().parent.parent / name).read_text(
        encoding="utf-8")
    for line in src.splitlines():
        stripped = line.strip()
        if stripped.startswith("ROUND_TRIP_BPS"):
            pytest.fail(
                f"{name} declares {stripped!r}. Cost is resolved through "
                "execution/cost_registry.py; an interim goes in "
                "INTERIM_PER_SIDE_BPS with a stated INTERIM_BASIS so the run "
                "can report how much of its cost was resolved.")


@pytest.mark.parametrize("name", RUNNERS)
def test_every_runner_resolves_through_the_registry(name):
    import pathlib
    src = (pathlib.Path(__file__).resolve().parent.parent / name).read_text(
        encoding="utf-8")
    assert "price_window" in src, f"{name} does not consult the registry"
    assert "INTERIM_BASIS" in src, f"{name} has no stated interim basis"
    assert "_COST_BASIS.summary()" in src, (
        f"{name} does not record its cost COVERAGE on the run; a run that "
        "reported a rate without saying how much was resolved would look "
        "exactly like the defect this replaced")
