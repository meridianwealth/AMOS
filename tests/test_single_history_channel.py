r"""CP-VENDOR-1: bars come from one place, and that is enforced, not agreed.

Register row E04. The pin: **"a bar fetch outside `market_data` fails a
test; the trading adapter cannot serve history."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** enforcement. The routing holds by CONVENTION —
`connectors/binance_adapter.py` carries an unused `KLINES_URL` **inside a
TRADING adapter**, so a future caller can fetch bars bypassing the cache,
the provenance sidecar and the `.CC` routing rule.

**What the system does today in its absence:** nothing stops it. The risk
the row names is a FUTURE caller, which is exactly why enforcement goes
last in the sequence — enforcing before the routing table and the fallback
existed would have bought nothing and paid to reopen the chokepoint twice.

**SCANNED BY AST, NOT BY GREP.** A text search over these modules matches
the docstrings that EXPLAIN the rule — four times today that produced a
false positive or, worse, a false negative. A URL is a string CONSTANT,
which the tree shows exactly.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

#: Endpoint fragments that serve BARS. Catalogue, fundamentals and quote
#: endpoints are deliberately absent: they are not history, and banning
#: them would make this check about vendors rather than about the history
#: channel.
BAR_ENDPOINTS = ("/api/v3/klines", "/api/eod/", "/api/intraday/")

#: The single channel. Nothing else may hold a bar endpoint.
THE_CHANNEL = "adaptive_apex/data_vendors/market_data.py"

#: DECLARED exceptions, each with the reason it is not a violation. An
#: allowlist with no reasons is a list of things somebody once tolerated.
ALLOWED = {
    "scripts/probe_intraday_50.py":
        "a one-shot MEASUREMENT probe, not a pipeline path: it is how the "
        "287-unlisted figure was measured and it writes no cache and no "
        "sidecar. Named here rather than silently skipped, because it IS "
        "a second place that knows the klines URL and a future reader "
        "should see that recorded.",
}

SCANNED_ROOTS = ("adaptive_apex", "scripts")


def _string_constants(path: Path):
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:                                        # pragma: no cover
        return []
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def _offenders():
    out = []
    for root in SCANNED_ROOTS:
        for path in sorted((REPO_ROOT / root).rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            rel = path.relative_to(REPO_ROOT).as_posix()
            if rel == THE_CHANNEL or rel in ALLOWED:
                continue
            for value in _string_constants(path):
                if any(frag in value for frag in BAR_ENDPOINTS):
                    out.append((rel, value))
    return out


# --------------------------------------------------------------------------
# THE PIN
# --------------------------------------------------------------------------

def test_no_bar_endpoint_lives_outside_the_single_channel():
    """The enforcement. A new bar fetch anywhere else fails here."""
    offenders = _offenders()
    assert not offenders, (
        "a bar endpoint outside the single history channel:\n  "
        + "\n  ".join(f"{rel}: {value}" for rel, value in offenders))


def test_the_trading_adapter_cannot_serve_history():
    """**The row's own example.** `BinanceAdapter` is a TRADING connector;
    a history method on it is a second channel waiting for a caller.

    Neutered rather than deleted, so a future caller gets the reason
    instead of an AttributeError — which is what the first draft of this
    test got, because it guessed the method was `get_ohlcv`. It is
    `fetch_klines`, and guessing a name is how a test ends up asserting
    that something does not exist rather than that it refuses.
    """
    from adaptive_apex.connectors.binance_adapter import BinanceAdapter
    adapter = BinanceAdapter()
    with pytest.raises(NotImplementedError) as exc:
        adapter.fetch_klines("BTC-USD", "1h")
    message = str(exc.value)
    assert "market_data" in message
    assert "trading adapter" in message.lower()


def test_the_channel_itself_still_holds_its_endpoints():
    """**The probe must fire on a case where it MUST.** If the scan found
    nothing because it is looking in the wrong place, the zero above is
    worthless."""
    channel = REPO_ROOT / THE_CHANNEL
    values = _string_constants(channel)
    assert any(frag in v for v in values for frag in BAR_ENDPOINTS), (
        "the scan cannot even see the single channel's own endpoints — "
        "it is looking in the wrong place or for the wrong strings")


def test_a_planted_violation_is_caught(tmp_path, monkeypatch):
    """Before trusting the zero."""
    planted = tmp_path / "adaptive_apex" / "sneaky.py"
    planted.parent.mkdir(parents=True)
    planted.write_text('URL = "https://api.binance.com/api/v3/klines"\n',
                       encoding="utf-8")
    (tmp_path / "scripts").mkdir()
    monkeypatch.setattr("tests.test_single_history_channel.REPO_ROOT",
                        tmp_path)
    assert _offenders() == [
        ("adaptive_apex/sneaky.py", "https://api.binance.com/api/v3/klines")]


# --------------------------------------------------------------------------
# THE ALLOWLIST
# --------------------------------------------------------------------------

def test_every_allowed_file_carries_its_reason():
    """An allowlist with no reasons is a list of things somebody once
    tolerated, and it never shrinks."""
    for rel, reason in ALLOWED.items():
        assert (REPO_ROOT / rel).is_file(), f"{rel} is allowed and absent"
        assert len(reason) > 60, f"{rel}: thin reason"


def test_the_allowlist_is_small_enough_to_read():
    """Each entry is a second place that knows a bar endpoint. If this
    grows, the single channel is single in name only."""
    assert len(ALLOWED) <= 2, sorted(ALLOWED)


def test_catalogue_and_fundamentals_endpoints_are_not_banned():
    """They are not history, and banning them would make this check about
    vendors rather than about the history channel."""
    assert not any(frag in "https://eodhd.com/api/exchange-symbol-list/"
                   for frag in BAR_ENDPOINTS)
    assert not any(frag in "https://eodhd.com/api/fundamentals/"
                   for frag in BAR_ENDPOINTS)
