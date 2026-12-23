r"""F314 / CL-1604: a token migration is recorded as a migration, not an exit.

The row: `departures` matched a node to the venue listing by symbol and knew
no rename, so EOS, which Kraken migrated one-to-one to Vaulta (A) on
2025-07-14, read as a plain departure the day it left AssetPairs, with no
link to A-USD, and any departure count read the rename as an exit.

The status stays `delisted` (the venue's own word: "we delisted all EOS spot
markets"); what changes is the RECORD: the departure carries its successor,
the snapshot carries the migrations it applied, and `exits` leaves a
migration out. Scratch directories only (tmp_path), never a live store.
"""

from __future__ import annotations

import json
import pathlib

from adaptive_apex.prospecting import departures as dep
from adaptive_apex.prospecting.universe_graph import (InstrumentNode,
                                                      UniverseSnapshot, load)


def _node(sym):
    if sym.endswith("-USD"):
        return InstrumentNode(instrument=sym, venue="kraken", asset_class="crypto",
                              market="m", segment="s", status="listed")
    return InstrumentNode(instrument=sym, venue="ibkr", asset_class="equity",
                          market="m", segment="s", status="listed")


def _built(on, *syms):
    return UniverseSnapshot(version=f"u-{on}", taken_on=on,
                            all_nodes=tuple(_node(s) for s in syms))


def _scratch(tmp_path, kraken, kraken_on, us=None, us_on=None):
    out, cache = tmp_path / "prospecting", tmp_path / "cache"
    out.mkdir(parents=True)
    cache.mkdir(parents=True)
    (cache / "kraken_asset_pairs.json").write_text(json.dumps({
        "error": [], "_fetched_on": kraken_on,
        "result": {f"{b}USD": {"wsname": f"{b}/USD"} for b in kraken}}),
        encoding="utf-8")
    if us is not None:
        (cache / "catalogue_us_listing.json").write_text(json.dumps({
            "fetched_on": us_on,
            "venues": {t: {"exchange": "NASDAQ", "type": "Common Stock"} for t in us}}),
            encoding="utf-8")
    return out, cache


def _two_days(tmp_path, kraken, *syms, d1="2026-12-01", d2="2026-12-02", **kw):
    out, cache = _scratch(tmp_path, kraken, d2, **kw)
    dep.write_snapshot(_built(d1, *syms), out_dir=out, cache_dir=cache)
    p = dep.write_snapshot(_built(d2, *syms), out_dir=out, cache_dir=cache)
    return p, json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def _row(payload, sym):
    rows = [r for r in payload["departures"] if r["instrument"] == sym]
    assert len(rows) == 1, rows
    return rows[0]


# ---------------------------------------------------------------- the plants (RED on HEAD)

def test_plant_eos_leaving_kraken_is_recorded_as_migrated_to_a(tmp_path):
    p, payload = _two_days(tmp_path, {"BTC", "A"}, "BTC-USD", "EOS-USD", "A-USD")
    r = _row(payload, "EOS-USD")
    assert r["kind"] == "DEPARTED" and r["status"] == "delisted"
    assert r["migrated_to"] == "A-USD"
    assert r["migrated_on"] == "2025-07-14"
    assert r["migration_source"].startswith("https://support.kraken.com/")
    assert "migration" in r["reason"] and "A-USD" in r["reason"]


def test_plant_the_snapshot_links_the_two_tickers(tmp_path):
    p, payload = _two_days(tmp_path, {"BTC", "A"}, "BTC-USD", "EOS-USD", "A-USD")
    links = [m for m in payload["migrations"] if m["old"] == "EOS-USD"]
    assert links and links[0]["new"] == "A-USD"
    assert links[0]["successor_in_universe"] is True
    assert links[0]["successor_listed"] is True


def test_plant_exits_leave_a_migration_out_of_the_departure_count(tmp_path):
    p, payload = _two_days(tmp_path, {"BTC", "A"}, "BTC-USD", "EOS-USD", "A-USD", "XYZ-USD")
    names = [r["instrument"] for r in dep.exits(payload["departures"])]
    assert names == ["XYZ-USD"]


def test_plant_a_migration_whose_successor_is_not_listed_says_so(tmp_path):
    p, payload = _two_days(tmp_path, {"BTC"}, "BTC-USD", "EOS-USD")
    r = _row(payload, "EOS-USD")
    assert r["migrated_to"] == "A-USD"
    link = [m for m in payload["migrations"] if m["old"] == "EOS-USD"][0]
    assert link["successor_in_universe"] is False and link["successor_listed"] is False


def test_plant_every_declared_migration_names_its_primary_source():
    assert dep.MIGRATIONS
    for m in dep.MIGRATIONS:
        assert m.old != m.new and m.route in dep.ROUTES
        assert m.source.startswith("https://") and m.quote and m.ratio
        assert len(m.on) == 10 and m.on[4] == "-"


# ---------------------------------------------------------------- the twins (GREEN on HEAD)

def test_twin_a_genuine_kraken_delisting_carries_no_successor(tmp_path):
    p, payload = _two_days(tmp_path, {"BTC"}, "BTC-USD", "XYZ-USD")
    r = _row(payload, "XYZ-USD")
    assert r["status"] == "delisted"
    assert "migrated_to" not in r


def test_twin_eos_status_is_still_the_venues_word_delisted(tmp_path):
    p, payload = _two_days(tmp_path, {"BTC", "A"}, "BTC-USD", "EOS-USD", "A-USD")
    assert {n.instrument: n.status for n in load(p).all_nodes}["EOS-USD"] == "delisted"


def test_twin_a_same_named_us_departure_is_not_a_kraken_migration(tmp_path):
    p, payload = _two_days(tmp_path, {"BTC"}, "BTC-USD", "EOS.US",
                           us={"AAPL"}, us_on="2026-12-02")
    r = _row(payload, "EOS.US")
    assert "migrated_to" not in r


def test_twin_a_departure_before_the_migration_date_is_not_the_migration(tmp_path):
    p, payload = _two_days(tmp_path, {"BTC", "A"}, "BTC-USD", "EOS-USD", "A-USD",
                           d1="2025-07-01", d2="2025-07-02")
    r = _row(payload, "EOS-USD")
    assert "migrated_to" not in r
