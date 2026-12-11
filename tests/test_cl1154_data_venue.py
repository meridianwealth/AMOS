"""F281 / CL-1154: a provenance sidecar names where its bars CAME FROM (`data_venue`) apart from `venue`, the
pricing and calendar venue, which never moves; the replay STATES a cross-venue pricing; the one writer that fetches
another exchange's bars declares it (PROVISIONAL R-CL1154-1, option (b2), research/R-CL1154-data-venue.md section 9).

The plant is the audited case (V-107): Binance bars under `venue` "kraken" with nothing machine-readable saying so.
The twins: bars from their own pricing venue, and an old sidecar with no field, state nothing.
"""
from __future__ import annotations

import inspect
import json
from pathlib import Path

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.series import provenance as pv

REPO = Path(__file__).resolve().parents[1]
ROWS = "ts,open,high,low,close,volume\n" + "".join(f"{1700000000 + 86400 * i},1,1,1,1,1\n" for i in range(5))
FIVE = (
    "data/BTCUSDT_1d_full.csv.provenance.json",
    "data/btc_1m_march.csv.provenance.json",
    "data/markets/real/BTCUSDT_BINANCE_1d.jsonl.provenance.json",
    "data/markets/real/BTCUSDT_BINANCE_4h.jsonl.provenance.json",
    "data/markets/regime/ETH_USD_BINANCE_1d.jsonl.provenance.json",
)


def _series(tmp_path: Path, *, venue: str, data_venue=None, source="binance-public-klines, test") -> Path:
    csv = tmp_path / "S_1d.csv"
    csv.write_text(ROWS, encoding="utf-8")
    side = {"schema_version": 2, "series_id": "T", "bar_interval_seconds": 86400, "timestamp_unit": "seconds",
            "timestamp_convention": "open", "interval_declared_by": "VENDOR_DOCUMENTED", "symbol": "BTC-USD",
            "venue": venue, "source": source, "trusted_bars": 5}
    if data_venue is not None:
        side["data_venue"] = data_venue
    (tmp_path / ("S_1d.csv" + pv.SIDECAR_SUFFIX)).write_text(json.dumps(side), encoding="utf-8")
    return csv


def test_plant_binance_bars_priced_at_kraken_load_their_origin_and_the_replay_states_it(tmp_path, capsys):
    csv = _series(tmp_path, venue="kraken", data_venue="binance")
    p = pv.load_provenance(csv)
    assert p.data_venue == "binance"
    assert p.venue == "kraken"                       # the pricing and calendar venue never moves
    a = CSVReplayAdapter(csv_path=str(csv))
    assert a.venue == "kraken"                       # still priced on the Kraken schedule
    assert a.cross_venue and "binance" in a.cross_venue and "kraken" in a.cross_venue
    assert a.cross_venue in capsys.readouterr().out  # stated, not only stored


def test_twin_own_venue_bars_and_an_old_sidecar_state_nothing(tmp_path, capsys):
    (tmp_path / "own").mkdir()
    (tmp_path / "old").mkdir()
    own = _series(tmp_path / "own", venue="kraken", data_venue="kraken")
    old = _series(tmp_path / "old", venue="kraken")
    assert pv.load_provenance(own).data_venue == "kraken"
    assert pv.load_provenance(old).data_venue is None
    for csv in (own, old):
        a = CSVReplayAdapter(csv_path=str(csv))
        assert a.venue == "kraken"
        assert a.cross_venue is None
    assert "cross-venue" not in capsys.readouterr().out


def test_an_explicit_pricing_venue_is_stated_against_the_data_venue(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    a = CSVReplayAdapter(csv_path=str(_series(tmp_path / "a", venue="kraken", data_venue="binance")), venue="ibkr")
    assert a.venue == "ibkr" and "ibkr" in a.cross_venue and "binance" in a.cross_venue
    b = CSVReplayAdapter(csv_path=str(_series(tmp_path / "b", venue="kraken", data_venue="ibkr")), venue="ibkr")
    assert b.venue == "ibkr" and b.cross_venue is None


def test_the_statement_is_read_from_the_field_never_inferred_from_source(tmp_path):
    # A source naming Binance with no data_venue declares nothing: the string is never parsed into a venue (R-TB-1).
    a = CSVReplayAdapter(csv_path=str(_series(tmp_path, venue="kraken", source="binance-public-klines")))
    assert a.provenance.data_venue is None and a.cross_venue is None


@pytest.mark.parametrize("bad", ["", 7, None])
def test_a_declared_data_venue_that_names_nothing_is_refused(tmp_path, bad):
    csv = _series(tmp_path, venue="kraken")
    side = tmp_path / ("S_1d.csv" + pv.SIDECAR_SUFFIX)
    raw = json.loads(side.read_text(encoding="utf-8"))
    raw["data_venue"] = bad
    side.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(pv.ProvenanceMalformed):
        pv.load_provenance(csv)


def _rows(n=60):
    return [(f"2026-11-01 {(i // 4) % 24:02d}:{(i % 4) * 15:02d}", 100.0 + i) for i in range(n)]


def test_the_writer_declares_the_data_venue_it_is_given_and_none_otherwise():
    f = md._completeness_sidecar(_rows(), symbol="BTC-USD.CC", interval="15m", observed_at="2026-11-30T00:00:00Z",
                                 source="binance-public-klines", data_venue="binance")
    g = md._completeness_sidecar(_rows(), symbol="BTC-USD.CC", interval="15m", observed_at="2026-11-30T00:00:00Z",
                                 source="binance-public-klines")
    assert f["data_venue"] == "binance" and f["venue"] == "kraken"
    assert "data_venue" not in g and g["venue"] == "kraken"
    p = pv.provenance_from_text(json.dumps(f), Path("w_15m.csv" + pv.SIDECAR_SUFFIX))
    assert (p.data_venue, p.venue) == ("binance", "kraken")


def test_the_binance_fetch_passes_its_data_venue_and_the_companion_copies_the_declaration():
    assert 'data_venue="binance"' in inspect.getsource(md.get_bars)
    # The companion copies the close file's declaration whole (F43 / CL-83), so it inherits data_venue with no
    # second argument to keep in step.
    assert "declared = dict(completeness or {})" in inspect.getsource(md._write_companion)


def test_the_five_tracked_binance_sidecars_declare_their_origin_and_keep_their_venue():
    for rel in FIVE:
        path = REPO / rel
        p = pv.provenance_from_text(path.read_text(encoding="utf-8"), path)
        assert p.data_venue == "binance", rel
        assert p.venue == "kraken", rel
