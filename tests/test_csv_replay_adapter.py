import pytest

from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.series.provenance import (
    ProvenanceAbsent,
    ProvenanceMalformed,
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


# ═════════════════ `date` AS WELL AS `ts` (act 1b-i, 2026-08-18)


def test_a_ts_file_still_loads_unchanged():
    """**The control that stops the widening being a rewrite.**

    Eleven files in the estate carry `ts` and every one of them must be read
    exactly as before. Run against a REAL file, because the widening's risk is
    to the existing path, not to the new one.
    """
    events = list(CSVReplayAdapter("data/BTCUSDT_1d_full.csv").iter_market_events())
    # F70 / CL-784, 2026-12-02: ~~3180~~ -> 3210, the 30 bars of 2025-11 restored
    # from the archive's own vendor (research/R-F70-CL784-CL816-data-gap-rows.md).
    assert len(events) == 3210
    assert events[0].ts == 1502928000.0


def test_a_date_file_now_loads_with_the_timestamp_correct():
    """**THE REPAIR.** `isus_daily.csv` states its moment as `date`, and this
    path refused it outright on a missing column while the provenance layer
    read it happily — two layers disagreeing about what a bar file looks like.

    The timestamp is asserted as a VALUE, not merely as non-None: a widening
    that read the column but mis-converted it would pass a presence check and
    silently place every ISUS bar at the wrong moment.
    """
    events = list(
        CSVReplayAdapter("data/backtests/s023/isus_daily.csv").iter_market_events())

    assert len(events) == 2927          # 2928 rows, incomplete tail excluded
    assert events[0].ts == 1420156800.0  # 2015-01-02T00:00:00Z, exactly

    # RECORDED, NOT FIXED: ISUS is quoted in PENCE. This asserts the pence
    # rather than a converted figure, so the day a currency ruling lands and
    # a conversion is added, this test fails and names what changed.
    assert events[0].close == 2410.5, "GBX, not GBP — £24.105"


def test_a_file_with_neither_ts_nor_date_still_raises(tmp_path):
    """The refusal must survive the widening — and it is EARLIER than the work
    order for this act assumed.

    **Measured, not assumed:** a file naming no moment never reaches the
    adapter's missing-columns `RuntimeError`. `read_timestamps` runs inside
    `load_and_verify` in `__init__`, so the file is refused at CONSTRUCTION
    with `ProvenanceMalformed` — before `iter_market_events` is ever called.
    That is the better refusal (nothing is half-built) and it is asserted as
    what actually happens rather than as what was expected.
    """
    csv_path = tmp_path / "no_moment.csv"
    csv_path.write_text(
        "when,open,high,low,close,volume\n"
        "1000,100,110,90,105,10\n"
        "15400,105,115,100,112,12\n"
        "29800,112,120,111,118,15\n",
        encoding="utf-8")
    write_provenance(csv_path)

    with pytest.raises(ProvenanceMalformed, match="neither `ts` nor `date`"):
        CSVReplayAdapter(str(csv_path))


def test_the_widened_required_set_still_refuses_a_missing_ohlcv_column(tmp_path):
    """**The half of the refusal the widening could actually have broken.**

    `required` lost `ts` in this act. If the loosening had gone further than
    intended, a file missing a PRICE column would sail through — and the test
    above could not catch it, because that file is stopped one layer earlier
    for an unrelated reason. This is the case that exercises the adapter's own
    check, and it is the reason the two are separate tests.
    """
    csv_path = tmp_path / "no_volume.csv"
    csv_path.write_text(
        "ts,open,high,low,close\n"
        "1000,100,110,90,105\n"
        "15400,105,115,100,112\n"
        "29800,112,120,111,118\n",
        encoding="utf-8")
    write_provenance(csv_path)

    with pytest.raises(RuntimeError, match=r"missing required columns.*volume"):
        list(CSVReplayAdapter(str(csv_path)).iter_market_events())


def test_no_file_carries_both_ts_and_date_so_precedence_is_unexercised():
    """**The precedence rule exists and nothing in the estate exercises it.**

    `_moment_of` prefers `ts` over `date`, mirroring `read_timestamps`
    (`provenance.py:574-582`) — because two readers of one file MUST agree on
    which field names the moment, or the spacing check verifies a series the
    replay does not emit.

    Measured today: 11 files carry `ts`, 5 carry `date`, NONE carries both.
    This asserts that, so the rule cannot start being exercised unnoticed —
    and if a file ever carries both, the failure names which key wins rather
    than leaving a reader to find out from the source.
    """
    import csv as _csv
    import io
    import json as _json
    from pathlib import Path as _Path

    from adaptive_apex.replay.csv_replay_adapter import _MOMENT_ORDER, _moment_of

    assert _MOMENT_ORDER == ("ts", "date")

    both = []
    for path in sorted(_Path("data").rglob("*")):
        if not path.is_file() or path.suffix.lower() not in (".csv", ".jsonl"):
            continue
        try:
            first = path.open(encoding="utf-8-sig").readline()
        except OSError:
            continue
        if path.suffix.lower() == ".jsonl":
            try:
                keys = set(_json.loads(first))
            except ValueError:
                continue
        else:
            keys = set(next(_csv.reader(io.StringIO(first))))
        if {"ts", "date"} <= keys:
            both.append(str(path))

    assert both == [], (
        f"{both} carry BOTH `ts` and `date`. The precedence rule is now live: "
        f"`{_MOMENT_ORDER[0]}` WINS and `{_MOMENT_ORDER[1]}` is ignored for "
        "those rows. Confirm that is intended and that the spacing check in "
        "`read_timestamps` still chooses the same field, then retire this test "
        "deliberately.")

    # The rule itself, asserted directly — otherwise the survey above is the
    # only thing here, and it would pass against no precedence rule at all.
    assert _moment_of({"ts": 111, "date": "2015-01-02"}) == 111
    assert _moment_of({"date": "2015-01-02"}) == "2015-01-02"
    assert _moment_of({"ts": "", "date": "2015-01-02"}) == "2015-01-02"