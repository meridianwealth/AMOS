"""CL-279 (F47) — the two money-path readers stand on CL-259's rule, as ruled.

RULED by Hussain 2026-10-16, ledger addendum 751: *"switch to option a"* —
`held_book.load_adjusted_series` and `measure_strategy_metrics._series` read
`adjusted_source.resolve`, and `cache_provenance.PREFERRED_SUFFIXES` is
retired to a candidate set. Built under addendum 777; the invariants J1-J8
and the four plants were pre-registered in
`research/R-CL279-money-path-source.md` §0. These tests run the gate's own
checks on fewer worlds, so a regression reads here before it reads nightly.
"""
from __future__ import annotations

import json
import pathlib

import pytest

import scripts.mc_cl279_money_path_source as gate
import scripts.measure_strategy_metrics as msm
from adaptive_apex.research import held_book as hb
from adaptive_apex.series import adjusted_source as asrc

REPO = pathlib.Path(__file__).resolve().parents[1]
RECORD = REPO / "artifacts" / "cl279_money_path_source_2026-10-17" / "before_after.json"
WORLDS = 160


def test_the_shipped_readers_hold_every_invariant_on_drawn_worlds():
    run = gate.run_seed(gate.shipped(), 11, WORLDS)
    assert sum(run["n_fails"].values()) == 0, run["examples"]
    # the drawn worlds exercise every kind the invariants need
    for kind in ("tie", "tie_readjusted", "US_raw", "ohlcv_only", "raw_only", "absent"):
        assert run["counts"].get(kind, 0) > 0, kind


@pytest.mark.parametrize("plant,own", sorted(gate.PLANTS.items()))
def test_each_plant_goes_red_on_its_own_invariant(plant, own):
    run = gate.run_seed(gate.planted(plant), 11, WORLDS)
    assert run["n_fails"][own] > 0, (plant, run["n_fails"])


def test_the_live_cache_reads_one_series_per_instrument_and_the_kept_stems_are_byte_identical():
    real = gate.real_leg(gate.shipped())
    assert real["J8"] == "PASS", real["fails"]
    assert len(real["kept_on_ohlcv"]) >= 1
    # F47 / CL-1293 (R-CL1293-1, RULED by Hussain 2026-12-14, addendum 1758): a kept stem reads byte-identically
    # to the old loader, or differs ONLY by bars CL-1026's rule records, each
    # re-derived from the snapshot's bytes (scripts/mc_r_cl1293_1_j8_drops.py).
    for stem, v in real["kept_on_ohlcv"].items():
        assert v["byte_identical"] or (v["recorded_drops"] > 0 and v["j8_reasons"] == []), (stem, v)


def test_both_readers_return_the_resolvers_rows_for_a_declared_proxy():
    """ISUS is declared onto SPY.US: the metrics reader goes through the
    declaration, the held-book reader is handed the symbol — one series."""
    sym = "SPY.US"
    rows = asrc.resolve("SPY_US", REPO / "data" / "cache").rows
    assert msm._series("ISUS") == rows == hb.load_adjusted_series(sym, REPO / "data" / "cache")


def test_the_metrics_reader_keeps_its_absence_contract(tmp_path, monkeypatch):
    monkeypatch.setattr(msm, "CACHE", tmp_path)
    with pytest.raises(OSError):
        msm._series("NOPE.US")
    assert hb.load_adjusted_series("NOPE.US", tmp_path) == []


def test_the_held_book_report_names_each_members_file():
    book, report = hb.load_held_book(REPO)
    # never vacuous: on a tree with no cache this loop would pass over nothing
    # (found by running this file on a worktree without the cache)
    assert book and len(report["series"]) == len(book)
    for sid, s in report["series"].items():
        src = s["source"]
        assert src and src["chosen"] and src["chosen"]["file"].endswith(".csv"), sid
        assert src["state"] in asrc.STATES


def test_the_metrics_store_writer_publishes_sources_beside_the_metrics_not_inside():
    src = (REPO / "scripts" / "measure_strategy_metrics.py").read_text(encoding="utf-8")
    body = src[src.index("def main"):]
    assert '"series_sources": sources' in body
    assert "m[\"series_source" not in body


def test_the_before_after_record_was_taken_on_the_old_readers_and_names_the_nine():
    rec = json.loads(RECORD.read_text(encoding="utf-8"))
    assert "HEAD 49e7983" in rec["readers"]["before"]
    assert rec["published_store"]["evidence"].startswith("evidence@")
    kept = {k["stem"] for k in rec["cache_census"]["kept_on_ohlcv"]}
    assert kept == {"APT-USD_CC", "BUD_US", "DEO_US", "HSBC_US", "ISUS_LSE",
                    "LVMUY_US", "POL-USD_CC", "STX-USD_CC", "TON-USD_CC"}
    # every registry row has a before and an after
    for sid, e in rec["strategy_metrics"].items():
        assert "before" in e and "after" in e, sid


# --------------------------------------------------------------------------
# CL-631 (F118): J8's real leg read the live cache at two instants. Its census
# found AMD_US on a TIE (kept on `_ohlcv`), the creation loop's daily writer
# then extended `AMD_US_daily.csv` (2026-11-11T00:20:12Z, its vintage log), and
# the old loader (the `_ohlcv` file) and the resolver (now the newer `_daily`
# file) were compared on DIFFERENT bytes: a false FAIL. The plant writes the
# newer daily file between the census and the reads; the twin writes nothing.
# Both run on a scratch cache, never the live one.

def _cl631_stem(cache, stem, ohlcv_through, daily_through):
    """A `.US` stem with an adjusted `_ohlcv` file and an adjusted `_daily`
    file, each ending on its own last date (2026-11-02 + n days)."""
    import datetime as dt
    days = [(dt.date(2026, 10, 1) + dt.timedelta(days=i)).isoformat() for i in range(45)]
    od = [d for d in days if d <= ohlcv_through]
    dd = [d for d in days if d <= daily_through]
    sym = stem.replace("_", ".")
    with open(cache / f"{stem}_ohlcv.csv", "w", encoding="utf-8", newline="") as fh:
        fh.write("date,open,high,low,close,adjusted_close,volume\n")
        for i, d in enumerate(od):
            fh.write(f"{d},{100 + i},{100 + i},{100 + i},{100 + i},{100 + i},1000\n")
    (cache / f"{stem}_ohlcv.provenance.json").write_text(json.dumps(
        {"symbol": sym, "vendor": "EODHD", "fields": "ohlcv+adj", "fetched_on": od[-1],
         "bars": len(od)}), encoding="utf-8")
    with open(cache / f"{stem}_daily.csv", "w", encoding="utf-8", newline="") as fh:
        fh.write("date,value\n")
        for i, d in enumerate(dd):
            fh.write(f"{d},{100 + i}\n")
    (cache / f"{stem}_daily.provenance.json").write_text(json.dumps(
        {"symbol": sym, "vendor": "EODHD", "field": "adjusted_close", "interval": "1d",
         "fetched_on": dd[-1], "bars": len(dd)}), encoding="utf-8")


def _cl631_real_leg(tmp_path, monkeypatch, *, write_between):
    import scripts.measure_cl279_before_after as ba
    cache = tmp_path / "cache"
    cache.mkdir()
    _cl631_stem(cache, "AAA_US", "2026-11-09", "2026-11-09")   # a tie: kept on _ohlcv
    _cl631_stem(cache, "BBB_US", "2026-11-09", "2026-11-09")   # a tie the writer moves
    monkeypatch.setattr(ba, "CACHE", cache)
    real_jsonl = ba.jsonl
    monkeypatch.setattr(ba, "jsonl", lambda p, *a, **k: (
        [] if pathlib.Path(p).name == "registry.jsonl" else real_jsonl(p, *a, **k)))
    real_census = ba.census

    def census(*a, **k):
        out = real_census(*a, **k)
        if write_between:                 # the daily writer lands mid-read
            _cl631_stem(cache, "BBB_US", "2026-11-09", "2026-11-10")
        return out
    monkeypatch.setattr(ba, "census", census)
    return gate.real_leg(gate.shipped(), cache=cache)


def test_cl631_plant_a_daily_write_between_census_and_read_is_not_a_j8_fail(tmp_path, monkeypatch):
    """RED on the old real leg: it judged BBB_US kept on `_ohlcv` from the
    census and then read two different files for it."""
    real = _cl631_real_leg(tmp_path, monkeypatch, write_between=True)
    assert real["J8"] == "PASS", real["fails"]
    assert "AAA_US" in real["kept_on_ohlcv"]


def test_cl631_twin_no_write_between_reads_every_tie_identical(tmp_path, monkeypatch):
    real = _cl631_real_leg(tmp_path, monkeypatch, write_between=False)
    assert real["J8"] == "PASS", real["fails"]
    assert set(real["kept_on_ohlcv"]) == {"AAA_US", "BBB_US"}
    assert all(v["byte_identical"] for v in real["kept_on_ohlcv"].values())


def test_cl631_plant_a_nan_bar_on_a_tie_reads_identical(tmp_path, monkeypatch):
    """J8 asks for BYTE-identical rows. Compared with `==`, a NaN bar (which
    both readers parse alike) read as a difference: NaN is not equal to
    itself. The record's own digest compares the bytes."""
    import scripts.measure_cl279_before_after as ba
    cache = tmp_path / "cache"
    cache.mkdir()
    _cl631_stem(cache, "AAA_US", "2026-11-09", "2026-11-09")
    p = cache / "AAA_US_ohlcv.csv"
    lines = p.read_text(encoding="utf-8").splitlines()
    cells = lines[-1].split(",")
    cells[5] = "nan"
    lines[-1] = ",".join(cells)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    monkeypatch.setattr(ba, "CACHE", cache)
    real_jsonl = ba.jsonl
    monkeypatch.setattr(ba, "jsonl", lambda q, *a, **k: (
        [] if pathlib.Path(q).name == "registry.jsonl" else real_jsonl(q, *a, **k)))
    real = gate.real_leg(gate.shipped(), cache=cache)
    assert real["J8"] == "PASS", real["fails"]
    assert real["kept_on_ohlcv"]["AAA_US"]["byte_identical"]
