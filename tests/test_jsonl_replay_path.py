"""The replay path reads JSONL as well as CSV — an extension, not a build.

The CSV assumption was confined to `iter_market_events`: `__init__` already
called `load_and_verify` (JSONL-capable since the provenancing turn),
`ReplayMarketEvent` is format-agnostic, and `AlignedSeriesReplay` consumes
only floats and the dataclass. The sole mismatch was `ts` arriving as ISO-8601
rather than epoch.

**THE COERCION IS REUSED, NOT REIMPLEMENTED.** `series/provenance.py`'s
`_timestamp_seconds` already does it, with the naive-datetime refusal. A
second ISO→epoch conversion would be R-002's shape in the timestamp layer.

**R-TB-4 WAS THE PREREQUISITE.** Without it, extending the adapter would have
converted a documented, pinned finding — every Binance series ends on a bar
that had not closed — into a silent data defect, because the replay path would
have consumed the in-progress bar.
"""

from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from adaptive_apex.replay import csv_replay_adapter as adapter_module
from adaptive_apex.replay.aligned_series_replay import AlignedSeriesReplay
from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.series import provenance as provenance_module
from adaptive_apex.series.provenance import ProvenanceMalformed
from adaptive_apex.series.series_set import SeriesSet
from tests.series_fixtures import write_provenance

REPO = Path(__file__).resolve().parents[1]
BTC_1D = REPO / "data" / "markets" / "real" / "BTCUSDT_BINANCE_1d.jsonl"
BTC_4H = REPO / "data" / "markets" / "real" / "BTCUSDT_BINANCE_4h.jsonl"
BARS_CSV = REPO / "data" / "btc_1m_march.csv"


# ═══════════════════════════ JSONL through the real path


def test_a_jsonl_series_replays_with_its_iso_timestamps_coerced():
    """The one format mismatch, handled."""
    adapter = CSVReplayAdapter(str(BTC_1D))
    events = list(adapter.iter_market_events())

    assert adapter.resolution == "1d"
    assert len(events) == 1237
    # ISO-8601 in the file; epoch seconds on the event.
    assert isinstance(events[0].ts, float)
    assert events[0].ts == 1_672_531_200.0        # 2023-01-01T00:00:00+00:00
    assert events[0].close == 16616.75
    # And the spacing the sidecar declares is what the events actually show.
    assert events[1].ts - events[0].ts == 86_400.0


def test_the_csv_path_is_unchanged():
    """The extension must not have moved the format it already read."""
    adapter = CSVReplayAdapter(str(BARS_CSV))
    events = list(adapter.iter_market_events())

    assert adapter.resolution == "4h"
    assert len(events) == 186
    assert events[1].ts - events[0].ts == 14_400.0


def test_the_coercion_is_reused_rather_than_reimplemented():
    """**R-002's SHAPE IN THE TIMESTAMP LAYER, REFUSED.**

    Asserted structurally: the adapter calls provenance's function object, so
    there is exactly one ISO→epoch implementation and the two cannot drift.
    """
    assert adapter_module._timestamp_seconds is provenance_module._timestamp_seconds
    assert adapter_module._iter_rows is provenance_module._iter_rows

    source = inspect.getsource(CSVReplayAdapter.iter_market_events)
    assert "fromisoformat" not in source, (
        "the adapter parses ISO timestamps itself — that is a second "
        "implementation of one fact, free to drift from provenance's")


# ═══════════════════════════ the two inherited refusals
#
# Sharper here than in provenance, and the reasons differ.


def test_a_naive_datetime_is_refused_because_alignment_would_be_wrong(tmp_path):
    """In provenance a naive stamp is invisible to the spacing check because a
    whole-hour offset shifts every bar EQUALLY.

    Here the consequence is worse and concrete: `bar_close_time` adds the
    interval to the stamp, so every close would be computed wrong by that same
    offset — and R-TB-3's visibility rule would admit bars that had not closed.
    """
    p = tmp_path / "naive.jsonl"
    p.write_text(
        '{"ts": "2023-01-01T00:00:00", "open": 1, "high": 1, "low": 1, '
        '"close": 1, "volume": 1}\n'
        '{"ts": "2023-01-01T04:00:00", "open": 1, "high": 1, "low": 1, '
        '"close": 1, "volume": 1}\n'
        '{"ts": "2023-01-01T08:00:00", "open": 1, "high": 1, "low": 1, '
        '"close": 1, "volume": 1}\n', encoding="utf-8")
    write_provenance(p, bar_interval_seconds=14_400)

    with pytest.raises(ProvenanceMalformed, match="no timezone"):
        CSVReplayAdapter(str(p))


def test_a_malformed_line_is_refused_because_skipping_changes_visibility(tmp_path):
    """In provenance a skipped line becomes a gap attributed to the market.

    Here it is sharper: skipping silently changes WHICH BARS ARE VISIBLE at
    `t`, so alignment would produce decision moments that never existed —
    built from a window missing a bar nobody was told about.
    """
    p = tmp_path / "broken.jsonl"
    p.write_text(
        '{"ts": "2023-01-01T00:00:00+00:00", "open": 1, "high": 1, "low": 1, '
        '"close": 1, "volume": 1}\n'
        '{ not json\n', encoding="utf-8")
    write_provenance(p, bar_interval_seconds=14_400)

    with pytest.raises(ProvenanceMalformed, match="line 2"):
        CSVReplayAdapter(str(p))


# ═══════════════════════════ R-TB-4 applied on the JSONL path


def test_the_incomplete_tail_is_excluded_from_a_jsonl_replay():
    """**WHY R-TB-4 WAS THE PREREQUISITE.** Without it this adapter would now
    be feeding the in-progress final bar into every replay."""
    adapter = CSVReplayAdapter(str(BTC_1D))
    events = list(adapter.iter_market_events())

    assert len(events) == 1237
    assert adapter.exclusion.bars_present == 1238
    assert adapter.exclusion.bars_excluded == 1
    # The excluded bar opened 2026-05-22; nothing emitted reaches it.
    assert max(e.ts for e in events) < 1_779_408_000.0


def test_the_matched_pair_aligns_end_to_end_on_real_data():
    """The whole point of the extension: the fit's training data, through the
    real replay path, under R-TB-3."""
    series = SeriesSet.from_paths([BTC_1D, BTC_4H])
    replay = AlignedSeriesReplay(series)
    moments = list(replay.iter_market_events())

    assert replay.resolutions == ("1d", "4h")
    assert replay.driving_resolution == "4h"
    # 7426 trusted 4h bars, less the 5-bar warm-up before the first daily close.
    assert len(moments) == 7421

    # R-TB-3 holds across the whole real series, not just a fixture.
    for moment in moments:
        for resolution in replay.resolutions:
            registered = series[resolution]
            close = (moment.latest[resolution].ts
                     + registered.provenance.bar_interval_seconds)
            assert close <= moment.ts


def test_alignment_never_sees_an_excluded_bar():
    """The two rules compose: a bar excluded as incomplete cannot appear in
    any visible window, because it never enters the stream."""
    series = SeriesSet.from_paths([BTC_1D, BTC_4H])
    replay = AlignedSeriesReplay(series)
    moments = list(replay.iter_market_events())

    latest_daily = max(m.latest["1d"].ts for m in moments)
    latest_h4 = max(m.latest["4h"].ts for m in moments)

    assert latest_daily < 1_779_408_000.0     # the excluded 2026-05-22 daily
    assert latest_h4 < 1_779_465_600.0        # the excluded 16:00 4h bar


# ═══════════════════════════ the naming


def test_the_parameter_was_renamed_and_the_old_name_still_works():
    """A class named for one format reading two is a lie the next reader
    inherits — so the parameter is `data_path`. `csv_path` is retained as an
    accepted alias because callers pass it by name across the estate, and a
    silent breakage would be a worse defect than the wrong name."""
    by_new = CSVReplayAdapter(str(BTC_1D))
    by_old = CSVReplayAdapter(csv_path=str(BTC_1D))

    assert by_new.data_path == by_old.data_path
    assert by_new.csv_path == by_new.data_path      # attribute alias too


def test_passing_both_names_or_neither_is_refused():
    """Ambiguity is refused rather than resolved by precedence."""
    with pytest.raises(TypeError, match="exactly one"):
        CSVReplayAdapter(str(BTC_1D), csv_path=str(BTC_4H))
    with pytest.raises(TypeError, match="exactly one"):
        CSVReplayAdapter()


def test_the_not_found_error_no_longer_says_csv(tmp_path):
    with pytest.raises(FileNotFoundError, match="bar file not found"):
        CSVReplayAdapter(str(tmp_path / "absent.jsonl"))
