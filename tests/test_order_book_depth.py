"""The book behind the quote — canonical shape and Kraken's mapping.

No network. The adapter's parse step is separated from its fetch step
precisely so the failure modes below can be exercised deterministically; a
test that needed Kraken to be up would be skipped in CI and would therefore
never catch the crossed book it exists to catch.
"""
import pytest

from adaptive_apex.data_vendors.exceptions import (
    InvalidSymbolError, MalformedVendorResponseError,
)
from adaptive_apex.data_vendors.kraken_depth_adapter import (
    DEPTH_ENDPOINT, KrakenDepthAdapter,
)
from adaptive_apex.data_vendors.order_book import (
    BookLevel, OrderBookMisuse, OrderBookSnapshot,
)

AS_OF = "2026-08-21T12:00:00Z"


def _book(bids=((100.0, 2.0), (99.0, 3.0)), asks=((101.0, 1.0), (102.0, 4.0))):
    return OrderBookSnapshot(
        symbol="BTC-USD", venue="kraken", as_of=AS_OF,
        bids=tuple(BookLevel(p, s) for p, s in bids),
        asks=tuple(BookLevel(p, s) for p, s in asks))


# ───────────────────────────────────────────────────────── the canonical shape

def test_the_quote_comes_off_the_top_of_each_side():
    b = _book()
    assert (b.best_bid, b.best_ask) == (100.0, 101.0)
    assert b.mid == 100.5
    assert b.spread_bps == pytest.approx(1.0 / 100.5 * 10_000)


def test_a_one_sided_book_has_no_mid():
    """**Not a one-sided mid.** A book with no bids has no midpoint, and
    inventing one from the ask reports a price nobody would pay."""
    empty_bids = OrderBookSnapshot(symbol="BTC-USD", venue="kraken",
                                   as_of=AS_OF, bids=(), asks=(BookLevel(101.0, 1.0),))
    assert empty_bids.mid is None
    assert empty_bids.spread_bps is None
    assert empty_bids.depth_within(50.0) is None


def test_depth_is_measured_within_a_band_and_needs_one():
    """Depth is a curve. A single number would pin a band nobody chose."""
    b = _book()
    # mid 100.5; a 100bp band reaches +/- ~1.005, so only the top of each side.
    assert b.depth_within(100.0) == pytest.approx(100.0 * 2.0 + 101.0 * 1.0)
    # Widen it and the second levels come in.
    wide = b.depth_within(200.0)
    assert wide > b.depth_within(100.0)
    with pytest.raises(OrderBookMisuse, match="band of zero width"):
        b.depth_within(0.0)


def test_each_side_can_be_measured_alone():
    b = _book()
    assert b.depth_within(100.0, "bid") == pytest.approx(200.0)
    assert b.depth_within(100.0, "ask") == pytest.approx(101.0)
    with pytest.raises(OrderBookMisuse):
        b.depth_within(100.0, "middle")


def test_imbalance_reports_which_side_is_present():
    """C3-4's question. A summed total hides exactly this."""
    b = _book()
    assert b.imbalance(100.0) == pytest.approx(200.0 / 301.0)
    lopsided = _book(bids=((100.0, 50.0),), asks=((101.0, 1.0),))
    assert lopsided.imbalance(100.0) > 0.9


def test_an_empty_band_is_none_not_a_balanced_book():
    """**`None` is not 0.5.** Nothing within the band is a different state
    from a book balanced within it, and reading one as the other would report
    a healthy market where there is no market."""
    far = _book(bids=((50.0, 1.0),), asks=((200.0, 1.0),))
    assert far.imbalance(1.0) is None


def test_an_unsorted_book_is_refused():
    """Depth computed from an unsorted book reads plausibly and is wrong."""
    with pytest.raises(OrderBookMisuse, match="book order"):
        OrderBookSnapshot(symbol="X", venue="kraken", as_of=AS_OF,
                          bids=(BookLevel(99.0, 1.0), BookLevel(100.0, 1.0)),
                          asks=(BookLevel(101.0, 1.0),))


def test_a_snapshot_without_an_as_of_is_refused():
    """A book that cannot be sequenced cannot answer whether size rested."""
    with pytest.raises(OrderBookMisuse, match="as_of"):
        OrderBookSnapshot(symbol="X", venue="kraken", as_of="",
                          bids=(), asks=())


def test_an_unknown_arrival_time_is_none_never_now():
    """A level whose age the venue did not report must not read as fresh."""
    assert BookLevel(100.0, 1.0).arrived_at is None


def test_the_record_field_is_produced_from_the_book():
    """`depth_available_gbp` — declared on `Evaluation` since Milestone 11 and
    populated by nothing until this module."""
    assert _book().record_fields(100.0)["depth_available_gbp"] == pytest.approx(301.0)


# ─────────────────────────────────────────────────────────── Kraken's mapping

class _Http:
    def __init__(self, payload):
        self.payload, self.calls = payload, []

    def get(self, url, params=None):
        self.calls.append((url, params))
        return self.payload


def _payload(bids, asks, pair="XXBTZUSD", error=None):
    return {"error": error or [], "result": {pair: {"bids": bids, "asks": asks}}}


def test_a_kraken_book_maps_into_the_canonical_shape():
    http = _Http(_payload([["100.0", "2.0", "1755000000"]],
                          [["101.0", "1.0", "1755000001"]]))
    book = KrakenDepthAdapter(http).fetch_book("BTC-USD", as_of=AS_OF)

    assert (http.calls[0][0], http.calls[0][1]["pair"]) == (DEPTH_ENDPOINT, "XXBTZUSD")
    assert book.venue == "kraken" and book.as_of == AS_OF
    assert book.best_bid == 100.0 and book.best_ask == 101.0


def test_per_level_arrival_times_survive_the_mapping():
    """**THE R3 SURPLUS.** Kraken's third element is the basis of every
    fake-liquidity question; the obvious mapping drops it and nothing in the
    scenario register would ever catch the loss."""
    http = _Http(_payload([["100.0", "2.0", "1755000000"]],
                          [["101.0", "1.0", "1755000001"]]))
    book = KrakenDepthAdapter(http).fetch_book("BTC-USD", as_of=AS_OF)

    assert book.bids[0].arrived_at == 1755000000.0
    assert book.asks[0].arrived_at == 1755000001.0


def test_a_level_without_a_timestamp_maps_to_none():
    http = _Http(_payload([["100.0", "2.0"]], [["101.0", "1.0"]]))
    book = KrakenDepthAdapter(http).fetch_book("BTC-USD", as_of=AS_OF)
    assert book.bids[0].arrived_at is None


def test_an_error_body_is_not_an_empty_book():
    """Kraken reports errors with HTTP 200. Reading `result` without checking
    `error` turns a refused request into a market with no liquidity — the
    exact condition this feed exists to detect."""
    http = _Http({"error": ["EQuery:Unknown asset pair"], "result": {}})
    with pytest.raises(MalformedVendorResponseError, match="refused"):
        KrakenDepthAdapter(http).fetch_book("BTC-USD", as_of=AS_OF)


def test_a_crossed_book_is_refused():
    """A negative spread and a mid that never existed."""
    http = _Http(_payload([["102.0", "2.0"]], [["101.0", "1.0"]]))
    with pytest.raises(MalformedVendorResponseError, match="crossed"):
        KrakenDepthAdapter(http).fetch_book("BTC-USD", as_of=AS_OF)


def test_an_unregistered_symbol_is_refused_rather_than_guessed():
    """Kraken's legacy `XXBTZUSD` form is not reconstructible from `BTC-USD`
    by any rule that survives the next pair added."""
    with pytest.raises(InvalidSymbolError, match="no registered Kraken pair"):
        KrakenDepthAdapter(_Http({})).fetch_book("DOGE-USD", as_of=AS_OF)


def test_a_multi_pair_body_is_refused_rather_than_guessed():
    payload = {"error": [], "result": {"AAA": {"bids": [], "asks": []},
                                       "BBB": {"bids": [], "asks": []}}}
    with pytest.raises(MalformedVendorResponseError, match="guess"):
        KrakenDepthAdapter(_Http(payload)).fetch_book("BTC-USD", as_of=AS_OF)


def test_a_normalised_pair_name_is_accepted_when_it_is_the_only_one():
    payload = _payload([["100.0", "2.0"]], [["101.0", "1.0"]], pair="XBTUSD")
    book = KrakenDepthAdapter(_Http(payload)).fetch_book("BTC-USD", as_of=AS_OF)
    assert book.best_bid == 100.0


def test_non_numeric_levels_are_refused():
    http = _Http(_payload([["not-a-price", "2.0"]], [["101.0", "1.0"]]))
    with pytest.raises(MalformedVendorResponseError, match="not numeric"):
        KrakenDepthAdapter(http).fetch_book("BTC-USD", as_of=AS_OF)


# ──────────────────────────────────────────────────────────────── determinism

def test_neither_module_reads_a_clock_or_generates_randomness():
    """Standing rule. Checked against the source, not assumed — `as_of` is a
    property of the observation, not of when this code happened to run."""
    import pathlib
    root = pathlib.Path(__file__).resolve().parent.parent / "adaptive_apex" / "data_vendors"
    for name in ("order_book.py", "kraken_depth_adapter.py"):
        src = (root / name).read_text(encoding="utf-8")
        for forbidden in ("datetime.now", "time.time", "random.", "utcnow"):
            assert forbidden not in src, f"{forbidden} reached {name}"


def test_no_credential_is_accepted_by_the_public_adapter():
    """The endpoint is public. A reader looking for where the secret is
    handled should find that there is not one."""
    import inspect
    src = inspect.getsource(KrakenDepthAdapter)
    for forbidden in ("api_key", "apikey", "token", "secret"):
        assert forbidden not in src.lower(), (
            f"{forbidden} appears in a public-endpoint adapter")
