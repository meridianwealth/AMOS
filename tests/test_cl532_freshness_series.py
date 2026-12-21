"""F14 / CL-532: HC.freshness counts price series, from each sidecar's own record."""
import json

from adaptive_apex.data_vendors import freshness as fr
from adaptive_apex.health import freshness_wire as FW

SERIES = {"symbol": "AMD.US", "vendor": "eodhd", "interval": "1d", "fetched_on": "2026-11-04", "last": "2026-01-02", "bars": 5}
SPLITS = {"symbol": "AEP.US", "endpoint": "splits", "records": 1, "last": "1962-10-31", "fetched_on": "2026-10-13", "interval": None}
BLOCK = {"symbol": "AMD.US", "role": "PRE-SAMPLE block (F70, CL-212)", "last": "1999-01-01", "fetched_on": "2026-10-13"}
COMPANION = {"symbol": "BTC.CC", "vendor": "binance", "interval": "1h", "fetched_on": "2026-11-04", "last": "2026-01-02",
             "companion_of": "BTC_CC_1h.csv"}


def _estate(tmp_path, **files):
    for name, body in files.items():
        (tmp_path / f"{name}.provenance.json").write_text(json.dumps(body), encoding="utf-8")
    return str(tmp_path)


def test_only_a_price_series_is_read_and_the_rest_are_counted_by_what_they_are(tmp_path):
    root = _estate(tmp_path, a=SERIES, b=SPLITS, c=BLOCK, d=COMPANION)
    over = {}
    got = fr.scan(root, not_series=over)
    assert [r.symbol for r in got] == ["AMD.US"]
    assert over == {"a splits record": 1, "a pre-sample block": 1, "a companion of a series already counted": 1}


def test_a_splits_record_is_no_longer_the_worst_series(tmp_path):
    """The row's headline: 'AEP.US missing 16117 bar(s)' was a splits record."""
    root = _estate(tmp_path, a=SPLITS)
    assert fr.scan(root) == []


def test_the_record_decides_and_not_the_folder(tmp_path):
    sub = tmp_path / "splits"
    sub.mkdir()
    (sub / "x.provenance.json").write_text(json.dumps(SERIES), encoding="utf-8")
    assert [r.symbol for r in fr.scan(str(tmp_path))] == ["AMD.US"]


def test_the_receipt_says_what_it_passed_over(tmp_path):
    root = _estate(tmp_path, a=SERIES, b=SPLITS)
    r = FW.freshness_receipt("2026-11-04", root=root, cache_dir=root)
    assert "1 price-series sidecars" in r.inputs_note and "1 a splits record" in r.inputs_note


def test_a_stale_series_still_reads_stale(tmp_path):
    root = _estate(tmp_path, a=SERIES)
    r = FW.freshness_receipt("2026-11-04", root=root, cache_dir=root)
    assert r.outcome == "AMBER"


def test_the_plain_call_still_works(tmp_path):
    assert fr.scan(str(tmp_path / "absent")) == []
