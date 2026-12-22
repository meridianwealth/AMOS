"""F353 / CL-1477: cache pairs below the provenance schema are named and retired losslessly.

Plants (RED on HEAD 79915398, where no mechanism exists) and green twins over a scratch cache
built in tmp_path; nothing here reads or writes the live `data/cache/`.
"""
from __future__ import annotations

import io
import json
import pathlib

import pytest

from adaptive_apex.series import provenance as pv

LEGACY = {"symbol": "OLD.US", "vendor": "EODHD", "field": "adjusted_close",
          "fetched_on": "2026-09-08", "bars": 2, "first": "2026-09-03", "last": "2026-09-04",
          "note": "disposable cache of an API fetch (addendum 132)"}


def _full(symbol: str, bars: int) -> dict:
    return {"symbol": symbol, "vendor": "EODHD", "field": "adjusted_close", "interval": "1d",
            "fetched_on": "2026-12-08", "bars": bars, "first": "2026-12-04", "last": "2026-12-07",
            "schema_version": pv.SCHEMA_VERSION, "series_id": f"{symbol}@1d",
            "bar_interval_seconds": 86400, "timestamp_unit": "seconds",
            "timestamp_convention": "open", "interval_declared_by": "VENDOR_DOCUMENTED",
            "venue": "ibkr", "source": "eodhd", "trusted_bars": bars,
            "completeness_basis": "SESSION_CALENDAR"}


def _pair(cache: pathlib.Path, stem: str, side: dict, rows: str = "date,value\n2026-09-03,1.0\n2026-09-04,2.0"):
    (cache / f"{stem}.csv").write_bytes(rows.encode("utf-8"))
    (cache / f"{stem}.provenance.json").write_bytes(json.dumps(side, indent=2).encode("utf-8"))


@pytest.fixture
def cache(tmp_path):
    c = tmp_path / "cache"
    c.mkdir()
    _pair(c, "OLD_US_daily", LEGACY)
    _pair(c, "NEW_US_daily", _full("NEW.US", 2))
    return c


def test_the_full_schema_twin_is_accepted_by_the_loader(cache):
    """GREEN twin: the fixture's full sidecar is one the loader reads, so a census naming it
    would be the census's fault, not the fixture's."""
    pv.load_provenance(cache / "NEW_US_daily.csv")
    with pytest.raises(pv.ProvenanceMalformed):
        pv.load_provenance(cache / "OLD_US_daily.csv")


def test_census_names_the_pre_schema_pair_and_only_it(cache):
    from adaptive_apex.data_vendors.legacy_pairs import census
    found = census(cache)
    assert [p.stem for p in found] == ["OLD_US_daily"]
    assert found[0].csv == "OLD_US_daily.csv"
    assert "omits required field" in found[0].reason


def test_census_names_another_schema_version(cache):
    from adaptive_apex.data_vendors.legacy_pairs import census
    _pair(cache, "V1_US_daily", dict(_full("V1.US", 2), schema_version=pv.SCHEMA_VERSION - 1))
    assert "V1_US_daily" in [p.stem for p in census(cache)]


def test_census_skips_a_pair_whose_publish_is_pending(cache):
    from adaptive_apex.data_vendors.legacy_pairs import census
    from adaptive_apex.runtime.durable_replace import pending_path
    pathlib.Path(pending_path(cache / "OLD_US_daily.provenance.json")).write_text("{}")
    assert census(cache) == []


def test_dry_run_removes_nothing(cache, tmp_path):
    from adaptive_apex.data_vendors.legacy_pairs import retire
    before = sorted(p.name for p in cache.iterdir())
    r = retire(cache, tmp_path / "retired", taken_on="2026-12-22", apply=False)
    assert r.retired == ["OLD_US_daily"] and not r.applied
    assert sorted(p.name for p in cache.iterdir()) == before
    assert not (tmp_path / "retired").exists()


def test_retire_archives_then_removes_the_legacy_pair_only(cache, tmp_path):
    from adaptive_apex.data_vendors.legacy_pairs import retire, remove_retired
    from compression import zstd
    old_csv = (cache / "OLD_US_daily.csv").read_bytes()
    old_side = (cache / "OLD_US_daily.provenance.json").read_bytes()
    new_bytes = (cache / "NEW_US_daily.csv").read_bytes()
    r = retire(cache, tmp_path / "retired", taken_on="2026-12-22", apply=True)
    assert r.retired == ["OLD_US_daily"]
    assert (cache / "OLD_US_daily.csv").exists()          # step 1 removes nothing
    r = remove_retired(cache, tmp_path / "retired")
    assert r.retired == ["OLD_US_daily"] and not r.refused
    assert not (cache / "OLD_US_daily.csv").exists()
    assert not (cache / "OLD_US_daily.provenance.json").exists()
    assert (cache / "NEW_US_daily.csv").read_bytes() == new_bytes      # the twin untouched
    dest = tmp_path / "retired"
    restored = {n: zstd.ZstdFile(io.BytesIO((dest / (n + ".zst")).read_bytes())).read()
                for n in ("OLD_US_daily.csv", "OLD_US_daily.provenance.json")}
    assert restored == {"OLD_US_daily.csv": old_csv, "OLD_US_daily.provenance.json": old_side}
    manifest = json.loads((dest / "manifest.json").read_text())
    assert manifest["taken_on"] == "2026-12-22"


def test_retire_refuses_a_pair_whose_bytes_moved_after_the_archive(cache, tmp_path):
    from adaptive_apex.data_vendors import legacy_pairs as lp
    lp.retire(cache, tmp_path / "retired", taken_on="2026-12-22", apply=True)
    (cache / "OLD_US_daily.csv").write_bytes(b"date,value\n2026-09-03,9.0\n")
    r = lp.remove_retired(cache, tmp_path / "retired")
    assert r.retired == [] and r.refused and r.refused[0]["stem"] == "OLD_US_daily"
    assert (cache / "OLD_US_daily.csv").exists()
    assert (cache / "OLD_US_daily.provenance.json").exists()


def test_retire_refuses_a_destination_inside_the_cache(cache):
    from adaptive_apex.data_vendors.legacy_pairs import retire
    from adaptive_apex.governance.store_archive import Refused
    with pytest.raises(Refused):
        retire(cache, cache / "retired", taken_on="2026-12-22", apply=True)
    assert (cache / "OLD_US_daily.csv").exists()


def test_retire_never_writes_over_an_existing_archive(cache, tmp_path):
    from adaptive_apex.data_vendors.legacy_pairs import retire
    from adaptive_apex.governance.store_archive import Refused
    (tmp_path / "retired").mkdir()
    with pytest.raises(Refused):
        retire(cache, tmp_path / "retired", taken_on="2026-12-22", apply=True)
    assert (cache / "OLD_US_daily.csv").exists()


def test_a_retired_series_is_a_miss_for_the_cache_door(cache, tmp_path, monkeypatch):
    """The mechanism's purpose: after retirement the reader without `refresh` no longer gets
    the months-old series as a HIT; it misses, so the refetch writes the whole schema."""
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.data_vendors.legacy_pairs import retire, remove_retired
    monkeypatch.setattr(md, "CACHE", cache)
    asked = []

    class Adapter:
        def fetch_ohlcv(self, symbol, start, end, expect_delisting=False):
            asked.append(symbol)
            raise md.MarketDataMisuse("stub: the vendor was asked")
    monkeypatch.setattr(md, "_production_adapter", lambda: Adapter())
    monkeypatch.setattr(md, "_verification_for", lambda s, i: {})
    retire(cache, tmp_path / "retired", taken_on="2026-12-22", apply=True)
    remove_retired(cache, tmp_path / "retired")
    with pytest.raises(md.MarketDataMisuse):
        md.get_daily({"symbol": "OLD.US"}, fetched_on="2026-12-22")
    assert asked == ["OLD.US"]


def test_measure_barclose_reads_no_undeclared_sidecar_after_retirement(cache, tmp_path, monkeypatch):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "measure_barclose", pathlib.Path(__file__).resolve().parents[1] / "scripts" / "measure_barclose.py")
    mb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mb)
    monkeypatch.setattr(mb, "CACHE", cache)
    before = mb.sidecar_conformance()
    assert before["sidecars_meeting_the_whole_schema"] == 1
    assert before["pairs_the_loader_refuses"] == ["OLD_US_daily"]
    from adaptive_apex.data_vendors.legacy_pairs import retire, remove_retired
    retire(cache, tmp_path / "retired", taken_on="2026-12-22", apply=True)
    remove_retired(cache, tmp_path / "retired")
    got = mb.sidecar_conformance()
    assert got["sidecars"] == got["sidecars_meeting_the_whole_schema"] == 1
    assert got["pairs_the_loader_refuses"] == []


def test_a_pair_re_published_since_the_archive_is_skipped_not_removed(cache, tmp_path):
    from adaptive_apex.data_vendors.legacy_pairs import retire, remove_retired
    retire(cache, tmp_path / "retired", taken_on="2026-12-22", apply=True)
    _pair(cache, "OLD_US_daily", _full("OLD.US", 2))        # a fetch cured it meanwhile
    r = remove_retired(cache, tmp_path / "retired")
    assert r.retired == [] and r.skipped[0]["stem"] == "OLD_US_daily"
    assert (cache / "OLD_US_daily.csv").exists()


def test_a_torn_archive_removes_nothing(cache, tmp_path):
    from adaptive_apex.data_vendors.legacy_pairs import retire, remove_retired
    retire(cache, tmp_path / "retired", taken_on="2026-12-22", apply=True)
    frame = tmp_path / "retired" / "OLD_US_daily.csv.zst"
    frame.write_bytes(frame.read_bytes()[:-4])
    r = remove_retired(cache, tmp_path / "retired")
    assert r.retired == [] and r.refused[0]["stem"] == "*"
    assert (cache / "OLD_US_daily.csv").exists()


def test_a_subfolder_store_with_its_own_sidecar_schema_is_refused(cache, tmp_path):
    """Break test F353#1: `splits`, `presample`, `fx_candles`, `minutes` and the `binance_ohlcv`
    companions keep sidecars the provenance loader never reads. Neither census nor removal may
    touch them."""
    from adaptive_apex.data_vendors.legacy_pairs import census, remove_retired, retire, NotAProvenanceStore
    splits = cache / "splits"
    splits.mkdir()
    _pair(splits, "000270_KO_splits", {"endpoint": "splits", "symbol": "000270.KO", "records": 1})
    with pytest.raises(NotAProvenanceStore):
        census(splits)
    with pytest.raises(NotAProvenanceStore):
        retire(splits, tmp_path / "retired", taken_on="2026-12-22", apply=True)
    retire(cache, tmp_path / "retired", taken_on="2026-12-22", apply=True)
    with pytest.raises(NotAProvenanceStore):
        remove_retired(splits, tmp_path / "retired")
    assert (splits / "000270_KO_splits.csv").exists()
    assert [p.stem for p in census(cache)] == ["OLD_US_daily"]      # the root ignores its subfolders
