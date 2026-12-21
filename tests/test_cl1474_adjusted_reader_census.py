"""F47 / CL-1474: every standing-loop read of the vendor's adjusted close is
through the CL-1442 break door or declared with its reason
(`adaptive_apex/governance/adjusted_reader_census.py`)."""
from __future__ import annotations

import textwrap

import pytest

from adaptive_apex.governance import adjusted_reader_census as arc


def _repo(tmp_path, body: str):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "loopx.py").write_text(textwrap.dedent(body), encoding="utf-8")
    return tmp_path, {"loopx": "scripts/loopx.py"}


@pytest.fixture(scope="module")
def live():
    """One census of the live tree (it walks every standing loop's reach)."""
    return arc.census()


def test_the_live_tree_has_no_undeclared_reader_and_no_stale_declaration(live):
    """PLANT P1 (RED on f4e6f46f: the census did not exist, so nothing named the
    readers the break reading leaves out)."""
    r = live
    assert r["findings"] == [], r["findings"]
    assert r["stale"] == [], r["stale"]
    assert r["sites"], "the census found no read at all: it is not looking"


def test_an_undeclared_row_read_is_a_finding(tmp_path, monkeypatch):
    """PLANT P2: a loop reading a cached row's adjusted close directly."""
    monkeypatch.setattr(arc, "DECLARED_SITES", {})
    repo, loops = _repo(tmp_path, """
        def series(rows):
            return [(r["date"], float(r["adjusted_close"])) for r in rows]
    """)
    r = arc.census(repo, loops)
    assert [(s["fn"], s["kind"], s["verdict"]) for s in r["sites"]] == [("series", "key", arc.FINDING)]


def test_the_same_read_through_the_door_is_not_a_finding(tmp_path, monkeypatch):
    """TWIN of P2: the same read in a function that serves it through cut_adjusted."""
    monkeypatch.setattr(arc, "DECLARED_SITES", {})
    repo, loops = _repo(tmp_path, """
        from adaptive_apex.data_vendors.split_records import cut_adjusted
        def series(sym, rows):
            return cut_adjusted(sym, [(r["date"], float(r["adjusted_close"])) for r in rows])
    """)
    r = arc.census(repo, loops)
    assert r["findings"] == []
    assert [s["verdict"] for s in r["sites"]] == [arc.DOOR]


def test_a_common_name_resolve_is_not_the_door(tmp_path, monkeypatch):
    """`resolve` and `load` count only on adjusted_source (aux_feeds has its own `resolve`)."""
    monkeypatch.setattr(arc, "DECLARED_SITES", {})
    repo, loops = _repo(tmp_path, """
        def resolve(x):
            return x
        def series(bars):
            resolve(1)
            return [b.adjusted_close for b in bars]
    """)
    r = arc.census(repo, loops)
    assert [s["verdict"] for s in r["sites"] if s["fn"] == "series"] == [arc.FINDING]


def test_building_a_bar_is_not_a_read_and_an_ohlcv_call_is(tmp_path, monkeypatch):
    monkeypatch.setattr(arc, "DECLARED_SITES", {})
    repo, loops = _repo(tmp_path, """
        def make(Bar, md):
            b = Bar(close=1.0, adjusted_close=1.0)
            return md.get_daily_ohlcv({"symbol": "X.US"}, fetched_on="2026-12-21")
    """)
    r = arc.census(repo, loops)
    assert [(s["kind"], s["verdict"]) for s in r["sites"]] == [("ohlcv_call", arc.FINDING)]


def test_a_declaration_matching_no_read_is_stale(tmp_path, monkeypatch):
    monkeypatch.setattr(arc, "DECLARED_SITES", {("scripts/loopx.py", "gone", "key"): "was here"})
    repo, loops = _repo(tmp_path, "x = 1\n")
    assert arc.census(repo, loops)["stale"] == [("scripts/loopx.py", "gone", "key")]


def test_every_not_reached_declaration_is_listed(tmp_path, monkeypatch):
    """The readers CUT_SERVED will not reach are named, so turning it on can say so.
    F47 / CL-1480 (2026-12-21): this read the LIVE census for breadth_pit_feed._ask, a
    limit CL-1480 closed (its store is now read through the door); the mechanism is
    pinned on a planted declaration instead, so no live limit is required to exist."""
    monkeypatch.setattr(arc, "DECLARED_SITES", {
        ("scripts/loopx.py", "window", "attr"): "NOT REACHED, LIMIT: planted",
        ("scripts/loopx.py", "ratio", "attr"): "RATIO, NOT A PRICE: planted"})
    repo, loops = _repo(tmp_path, """
        def window(bars):
            return [b.adjusted_close for b in bars]
        def ratio(bars):
            return [b.adjusted_close / b.close for b in bars]
    """)
    assert arc.census(repo, loops)["not_reached"] == [("scripts/loopx.py", "window")]


@pytest.mark.parametrize("field,cut", [("adjusted_close", True), ("close", False)])
def test_the_proxy_fidelity_route_reads_the_adjusted_close_through_the_door(
        tmp_path, monkeypatch, field, cut):
    """PLANT P3 (RED on f4e6f46f: the route read column 5 as written) and its
    TWIN (a close route is not an adjusted read and is not passed)."""
    import scripts.measure_proxy_fidelity as mpf
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.data_vendors import split_records as sr
    rows = [("2026-12-0%d" % i, 1.0, 1.0, 1.0, 10.0 * i, 20.0 * i, 5.0) for i in range(1, 4)]
    monkeypatch.setattr(md, "get_daily_ohlcv", lambda spec, **k: rows)
    seen = []

    def spy(symbol, dated, *, kind="daily", cache=None):
        seen.append((symbol, kind))
        return list(dated)[1:]
    monkeypatch.setattr(sr, "cut_adjusted", spy)
    route = {"symbol": "ROUTE.LSE", "field": field}
    series, _ = mpf._route_series(route, fetched_on="2026-12-21", fetch=False, cache=tmp_path)
    if cut:
        assert seen == [("ROUTE.LSE", "ohlcv")]
        assert series == [("2026-12-02", 40.0), ("2026-12-03", 60.0)]
    else:
        assert seen == []
        assert series == [("2026-12-01", 10.0), ("2026-12-02", 20.0), ("2026-12-03", 30.0)]
