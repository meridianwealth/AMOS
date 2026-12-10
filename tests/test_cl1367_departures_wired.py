r"""F314 / CL-1367: the departure derivation WIRED into the universe writer.

The row: `departures.apply_listing` / `diff` had no production caller, so
`run_prospecting` wrote every node 'listed' and a name that left vanished
without a record (18 on 2026-11-20). These tests plant in SCRATCH
directories only (tmp_path), never in a live store.

RED on HEAD 0e3112a0 (no `departures.write_snapshot`, no `derive`); the
twins are the same paths with a healthy listing.
"""

from __future__ import annotations

import json
import pathlib

import pytest

from adaptive_apex.prospecting import departures as dep
from adaptive_apex.prospecting.universe_graph import (InstrumentNode,
                                                      UniverseSnapshot, load)

REPO = pathlib.Path(__file__).resolve().parents[1]


def _node(sym, cls="equity", venue="ibkr", status="listed"):
    return InstrumentNode(instrument=sym, venue=venue, asset_class=cls,
                          market="m", segment="s", status=status)


def _built(on, *syms):
    nodes = []
    for s in syms:
        if s.endswith("-USD"):
            nodes.append(_node(s, cls="crypto", venue="kraken"))
        else:
            nodes.append(_node(s))
    return UniverseSnapshot(version=f"u-{on}", taken_on=on,
                            all_nodes=tuple(nodes))


def _scratch(tmp_path, *, us=None, us_on="2026-12-01", kraken=None,
             kraken_on="2026-12-01"):
    out = tmp_path / "prospecting"
    cache = tmp_path / "cache"
    out.mkdir(parents=True)
    cache.mkdir(parents=True)
    if us is not None:
        (cache / "catalogue_us_listing.json").write_text(json.dumps({
            "fetched_on": us_on,
            "venues": {t: {"exchange": "NASDAQ", "type": "Common Stock"}
                       for t in us}}), encoding="utf-8")
    if kraken is not None:
        (cache / "kraken_asset_pairs.json").write_text(json.dumps({
            "error": [], "_fetched_on": kraken_on,
            "result": {f"{b}USD": {"wsname": f"{b}/USD"} for b in kraken}}),
            encoding="utf-8")
    return out, cache


def _write(out, cache, snap):
    return dep.write_snapshot(snap, out_dir=out, cache_dir=cache)


def _status(path, sym):
    return {n.instrument: n.status for n in load(path).all_nodes}.get(sym)


def _payload(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- the plant

def test_plant_a_delisting_in_a_scratch_build_records_departed(tmp_path):
    out, cache = _scratch(tmp_path, us={"AAPL"}, us_on="2026-12-02")
    _write(out, cache, _built("2026-12-01", "AAPL.US", "AMD.US"))
    p = _write(out, cache, _built("2026-12-02", "AAPL.US", "AMD.US"))
    assert _status(p, "AMD.US") == "delisted"
    assert _status(p, "AAPL.US") == "listed"
    rows = [d for d in _payload(p)["departures"] if d["instrument"] == "AMD.US"]
    assert [(r["kind"], r["on"], r["status"]) for r in rows] == [
        ("DEPARTED", "2026-12-02", "delisted")]
    # the prior day's record is untouched: it still reads listed
    assert _status(out / "universe_u-2026-12-01.json", "AMD.US") == "listed"


def test_twin_a_listed_name_stays_listed_and_departs_nothing(tmp_path):
    out, cache = _scratch(tmp_path, us={"AAPL", "AMD"}, us_on="2026-12-02")
    _write(out, cache, _built("2026-12-01", "AAPL.US", "AMD.US"))
    p = _write(out, cache, _built("2026-12-02", "AAPL.US", "AMD.US"))
    assert {_status(p, s) for s in ("AAPL.US", "AMD.US")} == {"listed"}
    assert _payload(p)["departures"] == []


def test_plant_a_crypto_name_kraken_stopped_listing_is_delisted(tmp_path):
    out, cache = _scratch(tmp_path, kraken={"BTC"}, kraken_on="2026-12-02")
    _write(out, cache, _built("2026-12-01", "BTC-USD", "EOS-USD"))
    p = _write(out, cache, _built("2026-12-02", "BTC-USD", "EOS-USD"))
    assert _status(p, "EOS-USD") == "delisted"
    assert _status(p, "BTC-USD") == "listed"


# ------------------------------------------------- an unread listing departs nothing

def test_no_listing_file_departs_nothing(tmp_path):
    out, cache = _scratch(tmp_path)
    _write(out, cache, _built("2026-12-01", "AMD.US"))
    p = _write(out, cache, _built("2026-12-02", "AMD.US"))
    assert _status(p, "AMD.US") == "listed"
    assert _payload(p)["listing_basis"]["us"]["available"] is False


def test_a_stale_listing_cannot_delist_a_name_that_arrived_after_it(tmp_path):
    # the listing was fetched 12-01; NEW.US first appears 12-02
    out, cache = _scratch(tmp_path, us={"AAPL"}, us_on="2026-12-01")
    _write(out, cache, _built("2026-12-01", "AAPL.US"))
    p = _write(out, cache, _built("2026-12-02", "AAPL.US", "NEW.US"))
    assert _status(p, "NEW.US") == "listed"
    assert _payload(p)["departures"] == []


def test_an_unread_listing_carries_a_delisting_rather_than_flipping_back(tmp_path):
    out, cache = _scratch(tmp_path, us={"AAPL"}, us_on="2026-12-02")
    _write(out, cache, _built("2026-12-01", "AAPL.US", "AMD.US"))
    _write(out, cache, _built("2026-12-02", "AAPL.US", "AMD.US"))
    (cache / "catalogue_us_listing.json").unlink()
    p = _write(out, cache, _built("2026-12-03", "AAPL.US", "AMD.US"))
    assert _status(p, "AMD.US") == "delisted"
    assert len([d for d in _payload(p)["departures"]
                if d["instrument"] == "AMD.US"]) == 1


# ------------------------------------------------------------ retention (P-R19)

def test_a_delisted_node_is_retained_after_it_leaves_the_build(tmp_path):
    out, cache = _scratch(tmp_path, us={"AAPL"}, us_on="2026-12-02")
    _write(out, cache, _built("2026-12-01", "AAPL.US", "AMD.US"))
    _write(out, cache, _built("2026-12-02", "AAPL.US", "AMD.US"))
    p = _write(out, cache, _built("2026-12-03", "AAPL.US"))
    assert _status(p, "AMD.US") == "delisted"
    assert len([d for d in _payload(p)["departures"]
                if d["instrument"] == "AMD.US"]) == 1


def test_the_built_snapshot_is_not_mutated(tmp_path):
    """The hunt's downstream reads keep the BUILT snapshot: deriving the
    record changes nothing the loop looks at."""
    out, cache = _scratch(tmp_path, us={"AAPL"}, us_on="2026-12-02")
    _write(out, cache, _built("2026-12-01", "AAPL.US", "AMD.US"))
    snap = _built("2026-12-02", "AAPL.US", "AMD.US")
    _write(out, cache, snap)
    assert {n.status for n in snap.all_nodes} == {"listed"}


# ------------------------------------------- the 18 that vanished: the backfill

def test_names_that_vanished_before_the_wiring_are_recorded_on_their_day(tmp_path):
    out, cache = _scratch(tmp_path)
    for on, syms in (("2026-11-19", ("AAPL.US", "AUD.US", "EUR.US")),
                     ("2026-11-20", ("AAPL.US",))):
        # written the old way: no departures key, every node listed
        from adaptive_apex.prospecting.universe_graph import save
        save(_built(on, *syms), out / f"universe_u-{on}.json")
    p = _write(out, cache, _built("2026-11-21", "AAPL.US"))
    rows = sorted((d["instrument"], d["on"], d["status"])
                  for d in _payload(p)["departures"])
    assert rows == [("AUD.US", "2026-11-20", "unknown"),
                    ("EUR.US", "2026-11-20", "unknown")]
    nxt = _write(out, cache, _built("2026-11-22", "AAPL.US"))
    assert len(_payload(nxt)["departures"]) == 2     # carried, not repeated


def test_a_name_that_vanishes_after_the_wiring_is_recorded_once(tmp_path):
    out, cache = _scratch(tmp_path)
    _write(out, cache, _built("2026-12-01", "AAPL.US", "AMD.US"))
    p = _write(out, cache, _built("2026-12-02", "AAPL.US"))
    assert [(d["instrument"], d["on"], d["status"])
            for d in _payload(p)["departures"]] == [
        ("AMD.US", "2026-12-02", "unknown")]


# ------------------------------------------------------------------ the wiring

def test_the_universe_writer_goes_through_the_derivation():
    src = (REPO / "scripts" / "run_prospecting.py").read_text(encoding="utf-8")
    assert "write_snapshot(" in src
    assert "save_universe(snapshot" not in src


def test_a_delisting_on_a_routes_first_reading_says_its_date_is_unknown(tmp_path):
    # the previous snapshot was written before the wiring: no listing_basis
    out, cache = _scratch(tmp_path, us={"AAPL"}, us_on="2026-12-02")
    from adaptive_apex.prospecting.universe_graph import save
    save(_built("2026-12-01", "AAPL.US", "AMD.US"),
         out / "universe_u-2026-12-01.json")
    p = _write(out, cache, _built("2026-12-02", "AAPL.US", "AMD.US"))
    (row,) = _payload(p)["departures"]
    assert row["first_reading"] is True and "date unknown" in row["reason"]
    # a later departure on a route already read is dated as the event
    out2, cache2 = _scratch(tmp_path / "b", us={"AAPL", "AMD"}, us_on="2026-12-02")
    _write(out2, cache2, _built("2026-12-02", "AAPL.US", "AMD.US"))
    (cache2 / "catalogue_us_listing.json").write_text(json.dumps({
        "fetched_on": "2026-12-03",
        "venues": {"AAPL": {"type": "Common Stock"}}}), encoding="utf-8")
    p2 = _write(out2, cache2, _built("2026-12-03", "AAPL.US", "AMD.US"))
    (row2,) = _payload(p2)["departures"]
    assert "first_reading" not in row2 and row2["on"] == "2026-12-03"


def test_the_listing_read_goes_through_the_shared_cache_reader():
    """CL-351 / cache_reader_census: `read_listing` reads a data/cache file a
    feed republishes, so it may not open it plainly (found by A4 on the live
    tip after d69aa54f)."""
    from adaptive_apex.governance import cache_reader_census as C
    r = C.census()
    assert not [s for s in r["findings"]
                if s["file"] == "adaptive_apex/prospecting/departures.py"]
