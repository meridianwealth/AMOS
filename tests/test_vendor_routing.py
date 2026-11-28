r"""CP-VENDOR-3 and CP-VENDOR-4: the routing declared, and the key that needs it.

Register rows E02 and E01.

      E02's pin   "each `(class, interval)` names its vendor AND the
                  reason; an unrouted combination raises rather than
                  defaulting"
      E01's pin   "a symbol unavailable at one interval/vendor stays
                  available at another; the probe cannot issue a
                  symbol-wide verdict; and a refusal records WHICH VENDOR
                  refused, so a fallback can distinguish an untried vendor
                  from an exhausted one"

**E01 PRECEDES E03, AND ADDENDUM 409 FOUND THAT BY READING CODE.** The
`(instrument, interval)` dimension already existed; the missing one is the
VENDOR, and *"a Binance -> Kraken fallback cannot be built without it."*
"""

from __future__ import annotations

import pytest

from adaptive_apex.data_vendors.market_data import vendor_for
from adaptive_apex.data_vendors.routing import (
    CRYPTO, EQUITY, FX, NEVER_SERVES_HISTORY, ROUTES, UnroutedCombination,
    asset_class_of, parse_refusal_key, refusal_key, route_for,
    routing_line, vendor_for_symbol,
)


# --------------------------------------------------------------------------
# E02 — DECLARED, WITH THE REASON
# --------------------------------------------------------------------------

def test_every_route_names_a_vendor_and_a_reason():
    """A routing table without reasons is a lookup nobody can argue with."""
    assert ROUTES
    for r in ROUTES:
        assert r.vendor, r
        assert len(r.reason) > 30, f"{r.asset_class}/{r.interval}: thin reason"


def test_an_unrouted_combination_raises_rather_than_defaulting():
    """**Falling through is how `.CC` intraday would quietly go to eodhd**,
    which does not serve it — and the refusal that came back would look
    like the symbol not existing. True refusal, false conclusion."""
    with pytest.raises(UnroutedCombination):
        route_for("commodity", "1h")
    with pytest.raises(UnroutedCombination):
        route_for(CRYPTO, "1m")


def test_the_measured_strengths_are_the_reasons():
    """Addendum 403's measurements, each attached to the row it justifies."""
    assert "PAGINATED" in route_for(CRYPTO, "15m").reason
    assert "116" in route_for(CRYPTO, "1d").reason
    assert "ALL-IN-ONE" in route_for(EQUITY, "1h").reason


def test_crypto_intraday_declares_its_fallback_and_why():
    """E03 needs this: a fallback nobody declared is a fallback nobody can
    justify when it fires."""
    r = route_for(CRYPTO, "4h")
    assert r.vendor == "binance" and r.fallback == "kraken"
    assert "270" in r.fallback_reason
    assert "720" in r.fallback_reason


def test_ibkr_serves_no_history_by_declaration():
    """Absent from the table is a DECISION — *"authenticated quote/cost
    measurement, NEVER history"*. A history request routed to IBKR would
    be a category error, so there is no row to make one with."""
    assert "ibkr" in NEVER_SERVES_HISTORY
    assert not any(r.vendor == "ibkr" for r in ROUTES)


@pytest.mark.parametrize("symbol,expected", [
    ("BTC-USD.CC", CRYPTO), ("AMD.US", EQUITY),
    ("CHFSGD.FOREX", FX), ("ISUS", EQUITY),
])
def test_the_class_is_derived_from_the_symbol(symbol, expected):
    """Derived rather than looked up, so the routing cannot disagree with
    the universe file about what a symbol is."""
    assert asset_class_of(symbol) == expected


# --------------------------------------------------------------------------
# ONE ROUTING RULE, NOT TWO
# --------------------------------------------------------------------------

def test_market_data_delegates_rather_than_carrying_a_second_copy():
    """`vendor_for` encoded the rule as two conditionals. A second copy is
    R-002's shape, so it now delegates — and the anti-drift test in
    `tests/test_vendor_refusal_record.py` still checks the answer against
    the branch `get_bars` really takes."""
    for symbol, interval in [("BTC-USD.CC", "15m"), ("BTC-USD.CC", "1d"),
                             ("AMD.US", "1h"), ("AMD.US", "1d")]:
        assert vendor_for(symbol, interval) == vendor_for_symbol(
            symbol, interval)
    import ast
    import inspect
    fn = ast.parse(inspect.getsource(vendor_for)).body[0]
    assert not [n for n in ast.walk(fn)
                if isinstance(n, ast.Constant) and n.value == "binance"], (
        "the vendor name is hard-coded again — the rule has a second copy")


# --------------------------------------------------------------------------
# E01 — THE KEY CARRIES THE VENDOR
# --------------------------------------------------------------------------

def test_the_key_has_three_parts_at_every_interval():
    """Including 1d. The bare `sym` form looked symbol-shaped only because
    there has only ever been one daily vendor."""
    assert refusal_key("BTC-USD.CC", "1d", "eodhd") == "BTC-USD.CC@1d@eodhd"
    assert refusal_key("BTC-USD.CC", "15m", "binance") == \
        "BTC-USD.CC@15m@binance"


def test_a_key_without_a_vendor_is_refused():
    """**The whole reason CP-VENDOR-4 precedes CP-VENDOR-2.**"""
    with pytest.raises(ValueError) as exc:
        refusal_key("BTC-USD.CC", "15m", "")
    assert "untried" in str(exc.value) and "exhausted" in str(exc.value)


def test_the_old_two_part_form_is_refused_on_read():
    """A silently-accepted legacy key reads as a refusal by an unnamed
    vendor, which is indistinguishable from a refusal by every vendor."""
    with pytest.raises(ValueError):
        parse_refusal_key("BTC-USD.CC@15m")
    assert parse_refusal_key("BTC-USD.CC@15m@binance") == (
        "BTC-USD.CC", "15m", "binance")


def test_a_symbol_refused_at_one_vendor_stays_available_at_another():
    """The pin's first clause, as keys: the two refusals are distinct
    rows, so one does not condemn the other."""
    binance = refusal_key("FHE-USD.CC", "15m", "binance")
    kraken = refusal_key("FHE-USD.CC", "15m", "kraken")
    assert binance != kraken
    daily = refusal_key("FHE-USD.CC", "1d", "eodhd")
    assert daily not in (binance, kraken)


def test_the_key_stays_backward_compatible_for_every_reader():
    """**Checked before changing it.** Every reader of this key takes
    `split("@")[0]` for the symbol — `research/cost_sensitivity.py`,
    `scripts/mc_tiered_cost_pass_rate.py` and
    `scripts/measure_creation_funnel_by_gate.py` — so a third part changes
    nothing for them.
    """
    for symbol in ("BTC-USD.CC", "AMD.US"):
        key = refusal_key(symbol, "1d", "eodhd")
        assert key.split("@")[0] == symbol


def test_the_loop_builds_the_three_part_key():
    """The mechanism, not just the helper. A helper nothing calls is the
    built-and-unwired family this estate has recorded four times."""
    import inspect
    import importlib
    lb = importlib.import_module("scripts.loop_background")
    src = inspect.getsource(lb)
    assert "refusal_key(sym, hunt_iv" in src
    assert 'iv_key = sym if hunt_iv == "1d"' not in src


def test_the_routing_line_states_what_is_absent_by_declaration():
    line = routing_line()
    assert "declared (class, interval) routes" in line
    assert "RAISES" in line
    assert "serves no history by declaration, not by omission" in line
