"""The Kraken listings feed: the venue proposes, the board rules —
normalisation exact, known symbols never re-proposed, uncategorised
names queue ONCE and are admitted NOWHERE (fail-closed), and the cached
payload survives first contact where one exists."""

import json
import os

from adaptive_apex.prospecting.kraken_listing_feed import (
    CACHE_PATH, known_symbols, parse_usd_spot_bases, run_feed)


PAYLOAD = {"result": {
    "GRTUSD": {"wsname": "GRT/USD"},
    "XXBTZUSD": {"wsname": "XBT/USD"},
    "XDGUSD": {"wsname": "XDG/USD"},
    "NEWCOINUSD": {"wsname": "NEWCOIN/USD"},
    "NEWCOINEUR": {"wsname": "NEWCOIN/EUR"},        # non-USD: out
    "DARKUSD.d": {"wsname": "DARK/USD"},            # dark pool: out
}}


def test_parse_normalises_legacy_names_and_filters():
    bases = parse_usd_spot_bases(PAYLOAD)
    assert bases == {"GRT", "BTC", "DOGE", "NEWCOIN"}


def test_known_symbols_cover_ratified_candidates_and_screened():
    known = known_symbols()
    for s in ("BTC", "ETH", "DOGE", "GRT"):     # ratified / candidate
        assert s in known


def test_feed_queues_only_the_never_seen_and_only_once(tmp_path):
    q = str(tmp_path / "queue.jsonl")
    b = str(tmp_path / "buckets.json")
    c = str(tmp_path / "cache.json")
    counts = run_feed("2026-09-08", queue_path=q, buckets_path=b,
                      cache_path=c, fetch_fn=lambda: dict(PAYLOAD))
    assert counts["newly_queued"] == 1          # NEWCOIN only
    rows = [json.loads(l) for l in open(q, encoding="utf-8")]
    assert rows[0]["symbol"] == "NEWCOIN"
    assert rows[0]["status"] == "AWAITING_CATEGORY"
    counts2 = run_feed("2026-09-09", queue_path=q, buckets_path=b,
                       cache_path=c, fetch_fn=lambda: dict(PAYLOAD))
    assert counts2["newly_queued"] == 0         # once means once
    assert len(open(q, encoding="utf-8").readlines()) == 1


def test_fail_closed_queued_names_enter_no_universe(tmp_path):
    """The queue is a reporting surface: nothing in the universe builder
    or the sync reads it, so an AWAITING_CATEGORY name cannot become a
    node, a verdict or a hunt cell — verified by grep over the two
    consumers rather than assumed."""
    for consumer in ("adaptive_apex/prospecting/emission.py",
                     "adaptive_apex/prospecting/creation_universe_sync.py"):
        text = open(consumer, encoding="utf-8").read()
        assert "kraken_listing_queue" not in text


def test_first_contact_with_cached_real_payload_when_present():
    if not os.path.exists(CACHE_PATH):
        import pytest
        pytest.skip("no cached Kraken payload yet (feed not run live)")
    payload = json.load(open(CACHE_PATH, encoding="utf-8"))
    bases = parse_usd_spot_bases(payload)
    assert len(bases) > 50 and "BTC" in bases
