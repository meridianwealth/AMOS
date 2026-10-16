"""CL-259 (F13): the breadth record's reference-series reader stands on the
NEWEST ADJUSTED cached file, never a raw one while an adjusted one exists,
and says which — `adaptive_apex/series/adjusted_source.py`.

Plant first: `test_plant_the_old_order_reads_the_frozen_adjusted_file` is the
fault, written against the old rule kept callable as `legacy_load`, and FAILS
under it. Twin: on a tie the new rule equals the old one exactly.
"""
import json
import pathlib

import pytest

from adaptive_apex.series import adjusted_source as asrc


def _write(cache: pathlib.Path, stem: str, symbol: str, *, ohlcv_end: int,
           daily_end: int, daily_field="adjusted_close", split_at=None,
           ratio=4.0, daily_sidecar=True):
    """A stem written the way the data layer writes it: an `_ohlcv` file
    frozen at bar `ohlcv_end` (adjusted for the split only if it knew it)
    and a `_daily` file to bar `daily_end`. Raw closes step by the split."""
    dates = [f"2026-01-{d:02d}" if d <= 28 else f"2026-02-{d - 28:02d}" for d in range(1, 41)]
    adj = [100.0 + i for i in range(40)]
    raw = [a * (ratio if split_at is not None and i < split_at else 1.0) for i, a in enumerate(adj)]
    with (cache / f"{stem}_ohlcv.csv").open("w", encoding="utf-8", newline="") as fh:
        fh.write("date,open,high,low,close,adjusted_close,volume\n")
        for i in range(ohlcv_end + 1):
            known = split_at is not None and split_at <= ohlcv_end
            a = adj[i] if known else raw[i]
            fh.write(f"{dates[i]},{raw[i]},{raw[i]},{raw[i]},{raw[i]},{a},1\n")
    (cache / f"{stem}_ohlcv.provenance.json").write_text(json.dumps(
        {"symbol": symbol, "fields": "ohlcv+adj", "fetched_on": dates[ohlcv_end]}), encoding="utf-8")
    vals = adj if daily_field == "adjusted_close" else raw
    with (cache / f"{stem}_daily.csv").open("w", encoding="utf-8", newline="") as fh:
        fh.write("date,value\n")
        for i in range(daily_end + 1):
            fh.write(f"{dates[i]},{vals[i]}\n")
    if daily_sidecar:
        (cache / f"{stem}_daily.provenance.json").write_text(json.dumps(
            {"symbol": symbol, "field": daily_field, "fetched_on": dates[daily_end]}), encoding="utf-8")
    return dates


# --------------------------------------------------------------------------- the plant
def test_plant_the_old_order_reads_the_frozen_adjusted_file(tmp_path):
    """THE FAULT: an adjusted `_ohlcv` frozen six weeks back beside a current
    adjusted `_daily`. The old order returns the frozen file; the resolver
    returns the current one and names the file it superseded."""
    dates = _write(tmp_path, "AMD_US", "AMD.US", ohlcv_end=20, daily_end=39)
    legacy = asrc.legacy_load("AMD_US", tmp_path)
    assert legacy[-1][0] == dates[20]                      # the defect, reproduced
    r = asrc.resolve("AMD_US", tmp_path)
    assert r.state == asrc.ADJUSTED_NEWEST and r.adjusted
    assert r.data_through == dates[39] and r.rows[-1][0] == dates[39]
    assert r.chosen.suffix == "_daily.csv" and r.chosen.adjusted_basis == asrc.SIDECAR_FIELD_ADJUSTED
    assert [c.suffix for c in r.superseded] == ["_ohlcv.csv"]
    assert r.superseded[0].data_through == dates[20] and r.superseded[0].fetched_on == dates[20]
    assert "superseded AMD_US_ohlcv.csv through " + dates[20] in r.reason


def test_a_raw_equity_daily_is_never_chosen_while_an_adjusted_file_exists(tmp_path):
    """The row's own remedy, "never silently to an unadjusted one": a `.US`
    daily whose sidecar says `close`, newer than the frozen ohlcv and carrying
    a 4-for-1 jump, loses to the frozen adjusted file, and is NAMED."""
    dates = _write(tmp_path, "XYZ_US", "XYZ.US", ohlcv_end=20, daily_end=39,
                   daily_field="close", split_at=30)
    r = asrc.resolve("XYZ_US", tmp_path)
    assert r.chosen.suffix == "_ohlcv.csv" and r.data_through == dates[20]
    assert [c.suffix for c in r.ineligible] == ["_daily.csv"]
    assert r.ineligible[0].adjusted is False and asrc.SIDECAR_FIELD_RAW in r.ineligible[0].adjusted_basis
    # the raw file would have carried the split as a fake return
    raw = asrc._rows(tmp_path / "XYZ_US_daily.csv", "value")
    px = dict(raw)
    assert px[dates[29]] / px[dates[30]] == pytest.approx(4.0 * 129 / 130, rel=1e-6)


def test_a_non_equity_raw_close_is_adjusted_by_identity(tmp_path):
    """A `.CC` daily whose field is `close` is eligible: no corporate action
    exists to adjust for (`split_records.applies_to` is False)."""
    dates = _write(tmp_path, "BTC-USD_CC", "BTC-USD.CC", ohlcv_end=20, daily_end=39, daily_field="close")
    r = asrc.resolve("BTC-USD_CC", tmp_path)
    assert r.chosen.suffix == "_daily.csv" and r.data_through == dates[39]
    assert r.chosen.adjusted_basis == asrc.NO_CORPORATE_ACTIONS


def test_a_raw_only_equity_reads_raw_only_and_says_so(tmp_path):
    dates = _write(tmp_path, "QQQ_US", "QQQ.US", ohlcv_end=20, daily_end=39, daily_field="close")
    (tmp_path / "QQQ_US_ohlcv.csv").unlink()
    r = asrc.resolve("QQQ_US", tmp_path)
    assert r.state == asrc.RAW_ONLY and r.adjusted is False
    assert r.rows[-1][0] == dates[39] and "RAW ONLY" in r.reason
    assert r.as_record()["state"] == asrc.RAW_ONLY


def test_an_unreadable_daily_sidecar_on_an_equity_is_not_trusted_as_adjusted(tmp_path):
    dates = _write(tmp_path, "AMD_US", "AMD.US", ohlcv_end=20, daily_end=39, daily_sidecar=False)
    r = asrc.resolve("AMD_US", tmp_path)
    assert r.chosen.suffix == "_ohlcv.csv" and r.data_through == dates[20]
    assert r.ineligible[0].adjusted is None and asrc.SIDECAR_UNREADABLE in r.ineligible[0].adjusted_basis


# --------------------------------------------------------------------------- the twin
def test_twin_on_a_tie_the_new_rule_equals_the_old_order_exactly(tmp_path):
    _write(tmp_path, "AMD_US", "AMD.US", ohlcv_end=39, daily_end=39)
    r = asrc.resolve("AMD_US", tmp_path)
    assert r.chosen.suffix == "_ohlcv.csv"
    assert r.rows == asrc.legacy_load("AMD_US", tmp_path)


def test_the_resolver_is_deterministic_and_the_record_names_every_file(tmp_path):
    _write(tmp_path, "AMD_US", "AMD.US", ohlcv_end=20, daily_end=39)
    a, b = asrc.resolve("AMD_US", tmp_path), asrc.resolve("AMD_US", tmp_path)
    assert a.as_record() == b.as_record() and a.rows == b.rows
    rec = a.as_record()
    assert set(rec) == {"state", "reason", "chosen", "superseded", "ineligible"}
    assert rec["chosen"]["file"] == "AMD_US_daily.csv" and rec["superseded"][0]["file"] == "AMD_US_ohlcv.csv"
    assert rec["chosen"]["fetched_on"] is not None


def test_absent_stem_reads_absent(tmp_path):
    r = asrc.resolve("NOPE_US", tmp_path)
    assert r.state == asrc.ABSENT and r.rows == [] and r.chosen is None


def test_symbol_from_stem_inverts_the_writers_spelling():
    assert asrc.symbol_from_stem("AMD_US") == "AMD.US"
    assert asrc.symbol_from_stem("BTC-USD_CC") == "BTC-USD.CC"
    assert asrc.symbol_from_stem("EURUSD_FOREX") == "EURUSD.FOREX"


def test_the_candidate_set_is_the_provenance_modules_order():
    from adaptive_apex.series import cache_provenance as cp
    assert asrc.CANDIDATE_SUFFIXES == cp.PREFERRED_SUFFIXES == ("_ohlcv.csv", "_daily.csv")


# --------------------------------------------------------------------------- the readers
def test_the_collinearity_reader_delegates_to_the_resolver(tmp_path):
    import scripts.mc_family_collinearity as mfc
    dates = _write(tmp_path, "AMD_US", "AMD.US", ohlcv_end=20, daily_end=39)
    assert mfc._cached_series("AMD_US", str(tmp_path))[-1][0] == dates[39]
    assert mfc._cached_source("AMD_US", str(tmp_path)).state == asrc.ADJUSTED_NEWEST


def test_the_breadth_record_carries_each_series_source(monkeypatch, tmp_path):
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
    import breadth as tool
    import scripts.mc_family_collinearity as mfc
    dates = _write(tmp_path, "AMD_US", "AMD.US", ohlcv_end=20, daily_end=39)
    monkeypatch.setattr(mfc, "CL18_STEMS", {"AMD": "AMD_US"})
    monkeypatch.setattr(mfc, "_cached_series", lambda stem, cd: asrc.load(stem, tmp_path))
    monkeypatch.setattr(mfc, "_cached_source", lambda stem, cd: asrc.resolve(stem, tmp_path))
    through, source = {}, {}
    tool._reference_streams([], before=dates[39], through=through, source=source)
    assert through == {"AMD": dates[38]}
    assert source["AMD"]["chosen"]["file"] == "AMD_US_daily.csv"
    assert source["AMD"]["superseded"][0]["data_through"] == dates[20]
