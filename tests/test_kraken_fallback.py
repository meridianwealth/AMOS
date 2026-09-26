r"""CP-VENDOR-2: the Binance -> Kraken fallback, and the bound that is a refusal.

Register row E03. The pin, both clauses: **"a `.CC` intraday request falls
back Binance -> Kraken and the 270 acquire intraday; and the RULED bound
holds — a component whose declared bar floor exceeds 720 at the interval
requested is REFUSED AND NAMED, never silently truncated."**

**IT COULD NOT BE BUILT BEFORE E01.** Addendum 409 found that by reading
code: the refusal key had no vendor in it, so a fallback *"cannot tell 'try
the other one' from 'already tried both'."*
"""

from __future__ import annotations

import pytest

from adaptive_apex.data_vendors.kraken_ohlc_fallback import (
    FallbackRefused, KRAKEN_INTERVAL_MINUTES, KRAKEN_OHLC_CANDLES,
    clears_on_success, fallback_line, plan, should_try_fallback,
)
from adaptive_apex.data_vendors.routing import refusal_key

SYM = "FHE-USD.CC"


# --------------------------------------------------------------------------
# CLAUSE 1 — the fallback
# --------------------------------------------------------------------------

def test_a_crypto_intraday_request_falls_back_to_kraken():
    p = plan(SYM, "4h")
    assert p.primary == "binance" and p.fallback == "kraken"


def test_the_fallback_vendor_is_read_from_the_routing_table():
    """A second vendor decision must not appear in a second place."""
    import ast
    import inspect
    from adaptive_apex.data_vendors import kraken_ohlc_fallback as mod
    fn = ast.parse(inspect.getsource(mod.plan)).body[0]
    assert not [n for n in ast.walk(fn)
                if isinstance(n, ast.Constant) and n.value == "kraken"], (
        "the fallback vendor is hard-coded here as well as declared")


def test_daily_has_no_fallback_and_says_so():
    """Daily is eodhd's, and 116 of the 287 work fine there — there is
    nothing for a fallback to rescue."""
    with pytest.raises(FallbackRefused) as exc:
        plan(SYM, "1d")
    assert "no fallback is declared" in str(exc.value)


def test_the_capacity_is_stated_in_days_at_the_interval():
    """120 days at 4h — **not the 240 the row first recorded.**

    That figure assumed an 8h interval Kraken does not have; struck
    2026-09-25. The conclusion survived, the number did not.
    """
    p = plan(SYM, "4h")
    assert p.candles_available == KRAKEN_OHLC_CANDLES == 720
    assert p.days_available == 120.0


def test_the_eight_hour_interval_is_refused_before_any_request():
    """**Measured: `interval=480` returns `EGeneral:Invalid arguments`.**

    Asking and reading the error back would be a round trip to learn
    something the estate already knows.
    """
    assert "8h" not in KRAKEN_INTERVAL_MINUTES
    with pytest.raises(FallbackRefused) as exc:
        plan(SYM, "8h")
    assert "no 8h interval" in str(exc.value)
    assert "Invalid arguments" in str(exc.value)


# --------------------------------------------------------------------------
# CLAUSE 2 — the ruled bound is a REFUSAL
# --------------------------------------------------------------------------

def test_a_floor_within_the_cap_is_served():
    """The sentinel's 250 is the deepest declared floor in the pipeline —
    2.88x headroom."""
    p = plan(SYM, "4h", floor_bars=250)
    assert p.clears_floor is True


def test_a_floor_beyond_the_cap_is_refused_and_named():
    """**Silent truncation is the failure mode.** A component whose floor
    is 1,000 bars, handed 720 without being told, computes on a shorter
    history than it declared and nothing says so."""
    with pytest.raises(FallbackRefused) as exc:
        plan(SYM, "4h", floor_bars=1000)
    message = str(exc.value)
    assert "1000" in message and "720" in message
    assert "REFUSED AND NAMED" in message
    assert "silent truncation" in message.lower()


def test_the_boundary_is_inclusive():
    """Exactly 720 is served; 721 is not. A bound whose edge is untested
    is a bound nobody knows the shape of."""
    assert plan(SYM, "4h", floor_bars=720).clears_floor is True
    with pytest.raises(FallbackRefused):
        plan(SYM, "4h", floor_bars=721)


def test_no_floor_declared_is_served_rather_than_assumed():
    """A component that declares nothing has not declared 1,000."""
    assert plan(SYM, "4h", floor_bars=None).clears_floor is True


# --------------------------------------------------------------------------
# THE QUESTION A VENDORLESS KEY COULD NOT ANSWER
# --------------------------------------------------------------------------

def test_untried_and_exhausted_are_distinguishable():
    """**E01's whole reason for preceding this row.**"""
    binance = refusal_key(SYM, "4h", "binance")
    kraken = refusal_key(SYM, "4h", "kraken")
    assert should_try_fallback(SYM, "4h", [binance]) is True
    assert should_try_fallback(SYM, "4h", [binance, kraken]) is False
    assert should_try_fallback(SYM, "4h", []) is False


def test_a_refusal_at_one_interval_does_not_trigger_another():
    """A symbol unavailable at 4h stays available at 15m."""
    assert should_try_fallback(
        SYM, "15m", [refusal_key(SYM, "4h", "binance")]) is False


def test_a_success_clears_only_its_own_key_never_symbol_wide():
    """**116 of the 287 work fine on daily.** A symbol-wide clear — or a
    symbol-wide verdict — is what would have deleted them."""
    keys = [refusal_key(SYM, "4h", "binance"),
            refusal_key(SYM, "15m", "binance"),
            refusal_key(SYM, "1d", "eodhd")]
    cleared = clears_on_success(SYM, "4h", "binance", keys)
    assert cleared == (refusal_key(SYM, "4h", "binance"),)
    assert len(cleared) == 1


def test_an_unrouted_symbol_does_not_fall_back():
    """An equity has no crypto fallback, and asking is not an error."""
    assert should_try_fallback("AMD.US", "1h", []) is False


def test_the_line_states_the_capacity_and_the_refusal_rule():
    line = fallback_line([plan(SYM, "4h")])
    assert "binance -> kraken" in line
    assert "120.0 days at 4h" in line
    assert "REFUSED AND NAMED, never silently truncated" in line
    assert "none planned" in fallback_line([])
