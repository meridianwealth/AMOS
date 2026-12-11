"""F336 / CL-1431: creation's attention hand-off matches a targeting-table row
to its hunt cells by the bridge's own spelling rule, so equity and fx rows are
fronted, not only crypto.

The defect (`creation_universe_sync.attention_order`, before the fix): the
cell side was cut to its base before the first "." and the table side was
not. The table names equity and fx by the full vendor spelling ("SONY.US",
"EURUSD.FOREX"), so only crypto ("BTC-USD" against "BTC-USD.CC") ever matched.
All 461 "attention handoff" lines in the live bg_run.log read
"across ['crypto']" (research/R-CL1431-attention-match.md).

Plants fail on HEAD 919d10a7 (the bridge plant at the missing
`creation_symbol`); twins pass on HEAD and on the fix.
"""

import json

from adaptive_apex.prospecting import creation_universe_sync as cus


def _cells(*symbols):
    return [{"symbol": s, "_iv": "1d"} for s in symbols]


def _row(instrument, venue, index_value):
    return {"instrument": instrument, "venue": venue,
            "index_value": index_value}


# ---------------------------------------------------------------- plants (RED on HEAD)

def test_plant_equity_row_is_fronted():
    cells = _cells("AAPL.US", "SONY.US")
    out, n = cus.attention_order(cells, [_row("SONY.US", "ibkr", 0.5)])
    assert n == 1
    assert [c["symbol"] for c in out] == ["SONY.US", "AAPL.US"]


def test_plant_fx_row_is_fronted():
    cells = _cells("GBPUSD.FOREX", "EURUSD.FOREX")
    out, n = cus.attention_order(cells, [_row("EURUSD.FOREX", "ibkr", 0.2)])
    assert n == 1
    assert out[0]["symbol"] == "EURUSD.FOREX"


def test_plant_mixed_classes_ranked_by_index_across_them():
    cells = _cells("SONY.US", "ETH-USD.CC", "BTC-USD.CC", "AAPL.US")
    rows = [_row("BTC-USD", "kraken", 0.1), _row("SONY.US", "ibkr", 0.9)]
    out, n = cus.attention_order(cells, rows)
    assert n == 2
    assert [c["symbol"] for c in out[:2]] == ["SONY.US", "BTC-USD.CC"]


def test_plant_cross_exchange_namesake_is_not_fronted():
    """A row for AZN on one exchange fronts that listing only. Cutting
    both sides to the base (the other obvious fix) would front AZN.LSE
    for an AZN.US row: seven such pairs sit in creation's universe today."""
    cells = _cells("AZN.LSE", "AZN.US")
    out, n = cus.attention_order(cells, [_row("AZN.US", "ibkr", 0.7)])
    assert n == 1
    assert [c["symbol"] for c in out] == ["AZN.US", "AZN.LSE"]


# ---------------------------------------------------------------- twins (GREEN on HEAD)

def test_twin_crypto_row_still_matches_its_cc_cell():
    cells = _cells("ETH-USD.CC", "BTC-USD.CC")
    out, n = cus.attention_order(cells, [_row("BTC-USD", "kraken", 0.3)])
    assert n == 1
    assert out[0]["symbol"] == "BTC-USD.CC"


def test_twin_no_table_leaves_the_order_unchanged():
    cells = _cells("SONY.US", "BTC-USD.CC", "EURUSD.FOREX")
    out, n = cus.attention_order(cells, [])
    assert n == 0 and out == cells


def test_twin_a_reordering_never_a_filter():
    cells = _cells("A.US", "B.US", "C-USD.CC")
    out, _ = cus.attention_order(cells, [_row("C-USD", "kraken", 0.1)])
    assert sorted(c["symbol"] for c in out) == sorted(c["symbol"] for c in cells)


def test_plant_the_bridge_and_the_handoff_share_one_spelling(tmp_path):
    """Every synced entry's symbol is what `creation_symbol` gives for its
    verdict, so the bridge and the hand-off cannot drift apart."""
    buckets = {"verdicts": [
        {"instrument": "BTC-USD", "venue": "kraken", "bucket": "approved",
         "basis": "x"},
        {"instrument": "DOGE-USD", "venue": "kraken",
         "bucket": "pending_screen", "basis": "Group B research"},
        {"instrument": "SONY.US", "venue": "ibkr", "bucket": "approved",
         "basis": "y"},
    ]}
    p = tmp_path / "screen_buckets.json"
    p.write_text(json.dumps(buckets), encoding="utf-8")
    synced = cus.build_synced_universe(str(p))
    got = sorted(e["symbol"] for v in synced.values() for e in v)
    want = sorted(cus.creation_symbol(v["instrument"], v["venue"])
                  for v in buckets["verdicts"])
    assert got == want == ["BTC-USD.CC", "DOGE-USD.CC", "SONY.US"]
