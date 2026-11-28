"""The attention half of Look->Make (addendum 225): the creation sweep
front-loads cells the fabric's targeting table names, by the table's own
ranking — a reordering, never a filter.

THE GAP THIS PINS: addendum 210's bridge carried membership only; the
targeting table had NO consumer on the Make side (measured 2026-09-09:
2 of 86 tried instruments were table rows; the health replay found 20 of
the week's 21 top movers never tried). "Targeting rows become spawns
within one batch" cannot hold in catalogue order.
"""

from __future__ import annotations

import json

from adaptive_apex.prospecting.creation_universe_sync import (
    attention_order, load_targeting_rows)


def _cells(*symbols):
    return [{"symbol": s, "_iv": "1d"} for s in symbols]


ROWS = [{"instrument": "COW-USD", "index_value": 0.351},
        {"instrument": "RAY-USD", "index_value": 0.069},
        {"instrument": "SUSHI-USD", "index_value": 0.075}]


def test_table_instruments_move_to_the_front_by_the_fabrics_own_rank():
    cells = _cells("AAA-USD", "RAY-USD.CC", "BBB-USD", "COW-USD",
                   "SUSHI-USD.CC")
    ordered, n = attention_order(cells, ROWS)
    assert n == 3
    # Fabric's ranking, descending — not a new ranking invented here.
    assert [c["symbol"] for c in ordered[:3]] == [
        "COW-USD", "SUSHI-USD.CC", "RAY-USD.CC"]
    # The rest keep their existing relative order behind.
    assert [c["symbol"] for c in ordered[3:]] == ["AAA-USD", "BBB-USD"]


def test_reordering_never_filters():
    cells = _cells("AAA-USD", "COW-USD", "BBB-USD")
    ordered, _ = attention_order(cells, ROWS)
    assert sorted(c["symbol"] for c in ordered) == sorted(
        c["symbol"] for c in cells)


def test_no_table_or_empty_table_leaves_order_exactly_unchanged():
    cells = _cells("AAA-USD", "BBB-USD", "CCC-USD")
    for rows in ([], None, [{"no_instrument": 1}]):
        ordered, n = attention_order(cells, rows or [])
        assert n == 0
        assert [c["symbol"] for c in ordered] == ["AAA-USD", "BBB-USD",
                                                  "CCC-USD"]


def test_vendor_symbol_suffixes_match_table_instruments():
    ordered, n = attention_order(_cells("KEEP-USD.CC"),
                                 [{"instrument": "KEEP-USD",
                                   "index_value": 0.2}])
    assert n == 1


def test_malformed_index_values_rank_at_zero_not_crash():
    ordered, n = attention_order(
        _cells("AAA-USD", "BBB-USD"),
        [{"instrument": "AAA-USD", "index_value": "not-a-number"},
         {"instrument": "BBB-USD", "index_value": 0.5}])
    assert n == 2
    assert ordered[0]["symbol"] == "BBB-USD"


def test_all_timeframe_cells_of_a_targeted_instrument_front_together():
    cells = [{"symbol": "COW-USD", "_iv": iv} for iv in ("1d", "1h")] \
        + _cells("AAA-USD")
    ordered, n = attention_order(cells, ROWS)
    assert n == 2
    assert {c["_iv"] for c in ordered[:2]} == {"1d", "1h"}


def test_loader_tolerates_absent_and_malformed_files(tmp_path):
    assert load_targeting_rows(str(tmp_path / "nope.json")) == []
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert load_targeting_rows(str(bad)) == []
    good = tmp_path / "tt.json"
    good.write_text(json.dumps({"rows": ROWS}), encoding="utf-8")
    assert len(load_targeting_rows(str(good))) == 3
