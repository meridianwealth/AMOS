"""F47 / CL-1293 (R-CL1293-1, RULED by Hussain 2026-12-14, addendum 1758): J8 reads a bar CL-1026's rule
drops and records as accounted for ONLY where the bytes support the record.

Note: research/R-CL1293-1-j8-recorded-drops.md. Gate:
scripts/mc_r_cl1293_1_j8_drops.py (holds `j8_drop_failures`, which J8 ships).

Each test builds a throwaway cache of one stem kept on `_ohlcv` by a TIE (both
files end the same day), and runs J8's real leg on it with an empty registry.
"""
from __future__ import annotations

import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import scripts.mc_cl279_money_path_source as gate                    # noqa: E402
from adaptive_apex.series import vendor_non_trading as vnt          # noqa: E402

DATES = ["2003-08-27", "2003-08-28", "2003-08-29", "2003-09-01", "2003-09-02",
         "2003-09-03", "2003-09-04", "2003-09-05"]
HOLIDAY = "2003-09-01"          # LRLCY_US's real recorded drop: US Labor Day


def _cache(tmp_path, *, holiday_volume):
    cache = tmp_path / "cache"
    cache.mkdir()
    rows = ["date,open,high,low,close,adjusted_close,volume"]
    for k, d in enumerate(DATES):
        v = 10.0 + k
        vol = holiday_volume if d == HOLIDAY else 1000.0 + k
        rows.append(f"{d},{v},{v},{v},{v},{v},{vol}")
    (cache / "TIE_US_ohlcv.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    daily = ["date,value"] + [f"{d},{10.0 + k}" for k, d in enumerate(DATES) if d != HOLIDAY]
    (cache / "TIE_US_daily.csv").write_text("\n".join(daily) + "\n", encoding="utf-8")
    repo = tmp_path / "repo"
    (repo / "data" / "tester").mkdir(parents=True)
    (repo / "data" / "tester" / "registry.jsonl").write_text("", encoding="utf-8")
    return cache, repo


def _real(cache, repo, monkeypatch):
    monkeypatch.setattr(gate, "REPO", repo)
    return gate.real_leg(gate.shipped(), cache=cache)


def test_plant_a_recorded_vendor_holiday_drop_passes_j8(tmp_path, monkeypatch):
    """RED on HEAD: the tie stem's holiday (volume 0, absent from `_daily`) is
    dropped and recorded by CL-1026; J8 read byte-identity and failed."""
    cache, repo = _cache(tmp_path, holiday_volume=0.0)
    real = _real(cache, repo, monkeypatch)
    assert real["J8"] == "PASS", real["fails"]
    row = real["kept_on_ohlcv"]["TIE_US"]
    assert row["byte_identical"] is False          # R-d: identity is not claimed
    assert row["recorded_drops"] == 1
    assert row["j8_reasons"] == []


def test_twin_the_same_stem_with_no_holiday_passes_byte_identical(tmp_path, monkeypatch):
    """GREEN twin, same path: the bar traded (volume > 0), so the rule keeps
    it and the series is the old loader's, byte for byte."""
    cache, repo = _cache(tmp_path, holiday_volume=5.0)
    real = _real(cache, repo, monkeypatch)
    assert real["J8"] == "PASS", real["fails"]
    row = real["kept_on_ohlcv"]["TIE_US"]
    assert row["byte_identical"] is True
    assert row["recorded_drops"] == 0


def test_plant_the_rule_dropping_a_traded_bar_fails_j8(tmp_path, monkeypatch):
    """The fault O2 cannot see: the drop rule itself drops a traded bar and
    records it. J8 re-derives the drop from the bytes and fails."""
    cache, repo = _cache(tmp_path, holiday_volume=0.0)
    real_drop = vnt.drop

    def bugged(rows, volumes, sibling_dates, *, sibling=""):
        kept, rd = real_drop(rows, volumes, sibling_dates, sibling=sibling)
        d, v = kept.pop(1)
        return kept, {**rd, "state": vnt.DROPPED,
                      "dropped": rd["dropped"] + [{"date": d, "original": v, "volume": 0.0}]}
    monkeypatch.setattr(vnt, "drop", bugged)
    real = _real(cache, repo, monkeypatch)
    assert real["J8"] == "FAIL"
    assert ("kept_on_ohlcv", "TIE_US") in real["fails"]
    reasons = {r for r, _ in real["kept_on_ohlcv"]["TIE_US"]["j8_reasons"]}
    assert {"drop_not_zero_volume", "drop_not_absent_from_sibling"} <= reasons


@pytest.mark.parametrize("version", [2, 0])
def test_plant_a_record_of_an_unknown_rule_version_fails_j8(tmp_path, monkeypatch, version):
    """R-a: J8 re-derives vendor_non_trading v1; a record of another version
    fails until J8 is brought with the rule."""
    cache, repo = _cache(tmp_path, holiday_volume=0.0)
    monkeypatch.setattr(vnt, "RULE_VERSION", version)
    real = _real(cache, repo, monkeypatch)
    assert real["J8"] == "FAIL"
    reasons = {r for r, _ in real["kept_on_ohlcv"]["TIE_US"]["j8_reasons"]}
    assert "drop_rule_unknown" in reasons
