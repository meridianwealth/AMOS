import pytest

from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.series.provenance import (
    ProvenanceAbsent,
    ResolutionMismatch,
    ResolutionUnverifiable,
)
from tests.series_fixtures import write_provenance


def test_csv_replay_adapter_emits_market_events(tmp_path):
    csv_path = tmp_path / "bars.csv"

    # Three rows, not two: R-TB-1's cross-check needs at least two spacings
    # for a modal value to exist, and a one-spacing file is REFUSED rather
    # than waved through. The third row is that requirement, not decoration.
    csv_path.write_text(
        "ts,open,high,low,close,volume\n"
        "1000,100,110,90,105,10\n"
        "15400,105,115,100,112,12\n"
        "29800,112,120,111,118,15\n",
        encoding="utf-8",
    )
    write_provenance(csv_path)

    adapter = CSVReplayAdapter(
        csv_path=str(csv_path),
        symbol="BTC-USD",
        venue="replay",
    )
    assert adapter.resolution == "4h"

    events = list(adapter.iter_market_events())

    assert len(events) == 3

    assert events[0].symbol == "BTC-USD"
    assert events[0].venue == "replay"
    assert events[0].ts == 1000.0
    assert events[0].open == 100.0
    assert events[0].high == 110.0
    assert events[0].low == 90.0
    assert events[0].close == 105.0
    assert events[0].price == 105.0
    assert events[0].volume == 10.0


def test_csv_replay_adapter_blocks_missing_columns(tmp_path):
    csv_path = tmp_path / "bad_bars.csv"

    csv_path.write_text(
        "ts,open,high,low,close\n"
        "1000,100,110,90,105\n"
        "15400,105,115,100,112\n"
        "29800,112,120,111,118\n",
        encoding="utf-8",
    )
    write_provenance(csv_path)

    adapter = CSVReplayAdapter(str(csv_path))

    try:
        list(adapter.iter_market_events())
        assert False, "Expected missing column failure"
    except RuntimeError as exc:
        assert "volume" in str(exc)


# ───────────────────────── R-TB-1: provenance is mandatory, and checked


def test_a_csv_without_a_sidecar_cannot_be_replayed(tmp_path):
    """THE FIRST HALF OF R-TB-1. Absence is a refusal, not a fallback.

    Before this, the adapter loaded anything and the path downstream named
    both `_d` and `_4h` off it — the R-BV-1 fabrication, which begins exactly
    here, at a file that cannot say what it is.
    """
    csv_path = tmp_path / "orphan.csv"
    csv_path.write_text("ts,open,high,low,close,volume\n1000,1,1,1,1,1\n",
                        encoding="utf-8")

    with pytest.raises(ProvenanceAbsent, match="provenance sidecar"):
        CSVReplayAdapter(str(csv_path))


def test_a_declared_interval_the_data_contradicts_is_refused(tmp_path):
    """THE SECOND HALF. A declaration alone can be wrong undetected.

    `data/markets/MANIFEST.json` declares `"bar_interval": "5m"` for eight
    series and nothing in this repository reads it — a declaration with no
    check is a comment. This is the check.
    """
    csv_path = tmp_path / "mislabelled.csv"
    csv_path.write_text(
        "ts,open,high,low,close,volume\n"
        "1000,1,1,1,1,1\n1060,1,1,1,1,1\n1120,1,1,1,1,1\n",
        encoding="utf-8")
    write_provenance(csv_path, bar_interval_seconds=86400)  # claims daily

    with pytest.raises(ResolutionMismatch, match="modal spacing"):
        CSVReplayAdapter(str(csv_path))


def test_a_file_too_short_to_check_is_refused_not_exempted(tmp_path):
    """A short file is not an exempt file.

    Passing it unchecked would make every two-bar file a hole in the
    mechanism, and holes of that shape are how a default returns.
    """
    csv_path = tmp_path / "tiny.csv"
    csv_path.write_text(
        "ts,open,high,low,close,volume\n1000,1,1,1,1,1\n1060,1,1,1,1,1\n",
        encoding="utf-8")
    write_provenance(csv_path)

    with pytest.raises(ResolutionUnverifiable, match="spacing"):
        CSVReplayAdapter(str(csv_path))