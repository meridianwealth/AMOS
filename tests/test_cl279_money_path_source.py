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
    assert all(v["byte_identical"] for v in real["kept_on_ohlcv"].values())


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
