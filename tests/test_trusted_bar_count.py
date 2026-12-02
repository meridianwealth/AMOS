"""R-TB-4 — completeness is declared, not inferred.

Every provenanced series in the estate now declares how many of its bars from
the start are complete. The three Binance series and `isus_daily.csv` each
exclude their final bar; the rest trust every bar, and each of those was
ESTABLISHED rather than presumed.

**The exclusion is demonstrated here, not asserted.** A consumer is shown to
receive fewer bars than the file holds, and to be told so.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.research.bar_io import load_bars, load_trusted_bars
from adaptive_apex.series.provenance import (
    SCHEMA_VERSION,
    IncompleteTailConsumed,
    ProvenanceMalformed,
    SeriesProvenance,
    TailExclusion,
    load_provenance,
    read_timestamps,
    sidecar_path_for,
    trusted_prefix,
)
from tests.series_fixtures import write_provenance

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "data"

#: Every provenanced series, its bar count, and its declared trusted count.
#:
#: R1 — BASIS for each figure: bar counts are read from the files; trusted
#: counts were established by the mtime method (does the file's write time
#: fall inside the final bar's own window?), corroborated for the BTC pair by
#: aggregating the daily bar against its six 4-hour bars. Each sidecar states
#: its own ground, including where the ground is weak.
SERIES = [
    (DATA / "btc_1m_march.csv", 186, 186),
    (DATA / "BTCUSDT_1d_full.csv", 3210, 3210),   # ~~3180~~: 2025-11 restored, F70 / CL-784, 2026-12-02
    (DATA / "backtests/s023/sp500_breadth_daily.csv", 2911, 2911),
    (DATA / "backtests/s023/isus_daily.csv", 2928, 2927),
    (DATA / "markets/real/BTCUSDT_BINANCE_1d.jsonl", 1238, 1237),
    (DATA / "markets/real/BTCUSDT_BINANCE_4h.jsonl", 7427, 7426),
    (DATA / "markets/regime/ETH_USD_BINANCE_1d.jsonl", 3083, 3082),
]


# ═══════════════════════════ the schema


def test_the_schema_version_moved_and_old_sidecars_are_refused(tmp_path):
    """A v1 sidecar is REFUSED, not read with `trusted_bars` defaulted.

    That refusal is the whole design: a default of "all bars trusted" would
    reproduce exactly the silence this field ends.
    """
    assert SCHEMA_VERSION == 2

    csv = tmp_path / "x.csv"
    csv.write_text("ts,open,high,low,close,volume\n1,1,1,1,1,1\n", encoding="utf-8")
    write_provenance(csv)
    side = sidecar_path_for(csv)
    raw = json.loads(side.read_text(encoding="utf-8"))
    raw["schema_version"] = 1
    del raw["trusted_bars"]
    side.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ProvenanceMalformed):
        load_provenance(csv)


def test_trusted_bars_is_required_and_has_no_default(tmp_path):
    """**THE FIELD THAT MUST NOT HAVE A DEFAULT.**"""
    csv = tmp_path / "x.csv"
    csv.write_text("ts,open,high,low,close,volume\n1,1,1,1,1,1\n", encoding="utf-8")
    write_provenance(csv)
    side = sidecar_path_for(csv)
    raw = json.loads(side.read_text(encoding="utf-8"))
    del raw["trusted_bars"]
    side.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ProvenanceMalformed, match="trusted_bars"):
        load_provenance(csv)

    # And a nonsensical value is refused rather than coerced.
    for bad in (-1, "all", 1.5, True):
        raw["trusted_bars"] = bad
        side.write_text(json.dumps(raw), encoding="utf-8")
        with pytest.raises(ProvenanceMalformed, match="trusted_bars"):
            load_provenance(csv)


# ═══════════════════════════ the declared counts, against the real files


@pytest.mark.parametrize("path,bars,trusted",
                         SERIES, ids=[p.name for p, _, _ in SERIES])
def test_each_series_declares_a_trusted_count_matching_its_file(path, bars,
                                                                trusted):
    """Every sidecar declares one, and the declaration is internally
    consistent with the file — `0 <= trusted <= bars present`."""
    provenance = load_provenance(path)
    assert len(read_timestamps(path)) == bars
    assert provenance.trusted_bars == trusted
    assert 0 <= provenance.trusted_bars <= bars


@pytest.mark.parametrize("path", [p for p, b, t in SERIES if b != t],
                         ids=[p.name for p, b, t in SERIES if b != t])
def test_each_incomplete_series_states_its_ground_in_the_sidecar(path):
    """A count without a ground is a number nobody can check."""
    notes = load_provenance(path).notes
    assert "R-TB-4" in notes
    assert "EXCLUDED" in notes


def test_the_spacing_check_still_sees_every_bar():
    """**THE EXCLUSION IS AT CONSUMPTION, NOT AT READ, AND DELIBERATELY.**

    R-TB-1's cross-check MUST see the incomplete tail: its spacing is
    perfectly valid, and hiding it would change the measured mode on a short
    series. `read_timestamps` therefore reads everything, and only consumers
    apply the trusted count.
    """
    path = DATA / "markets/real/BTCUSDT_BINANCE_1d.jsonl"
    assert len(read_timestamps(path)) == 1238        # all of them
    assert load_provenance(path).trusted_bars == 1237  # fewer consumable


# ═══════════════════════════ the exclusion, DEMONSTRATED


def test_a_consumer_receives_fewer_bars_than_the_file_holds():
    """**THE DEMONSTRATION.** Not "the count is 1237" — the consumer actually
    gets 1237 objects where the file has 1238 lines."""
    path = DATA / "markets/real/BTCUSDT_BINANCE_1d.jsonl"

    everything = load_bars(path)
    consumable, exclusion = load_trusted_bars(path)

    assert len(everything) == 1238
    assert len(consumable) == 1237
    assert len(consumable) == len(everything) - 1


def test_the_excluded_bar_is_genuinely_absent_not_merely_flagged():
    """The final bar must not be reachable through the consumer's result."""
    path = DATA / "markets/real/BTCUSDT_BINANCE_1d.jsonl"

    everything = load_bars(path)
    consumable, _ = load_trusted_bars(path)

    dropped = everything[-1]
    assert dropped not in consumable
    assert consumable[-1] is not dropped
    assert consumable[-1].ts < dropped.ts
    assert all(bar.ts < dropped.ts for bar in consumable)


def test_the_exclusion_is_reported_and_cannot_be_obtained_without_it():
    """R-TB-4: visible, not silent. A consumer cannot receive the bars without
    also receiving the record — the return is a pair."""
    path = DATA / "markets/real/BTCUSDT_BINANCE_1d.jsonl"
    consumable, exclusion = load_trusted_bars(path)

    assert isinstance(exclusion, TailExclusion)
    assert exclusion.bars_present == 1238
    assert exclusion.bars_trusted == 1237
    assert exclusion.bars_excluded == 1
    assert exclusion.any_excluded
    assert "1 of 1238" in exclusion.summary()
    assert "EXCLUDED" in exclusion.summary()


def test_a_complete_series_reports_nothing_excluded_rather_than_staying_silent():
    """The negative control: a series with a complete tail must still produce
    a record, saying so. "Nothing excluded" and "never checked" must not look
    the same."""
    _, exclusion = load_trusted_bars(DATA / "markets/real/BTCUSDT_BINANCE_1d.jsonl")
    assert exclusion.any_excluded

    provenance = load_provenance(DATA / "BTCUSDT_1d_full.csv")
    # F70 / CL-784, 2026-12-02: ~~3180~~ -> 3210, 2025-11 restored from the archive's own vendor.
    kept, complete = trusted_prefix(list(range(3210)), provenance)
    assert len(kept) == 3210
    assert not complete.any_excluded
    assert "all 3210 bars are declared complete" in complete.summary()


# ═══════════════════════════ the replay path honours it too


def test_the_replay_path_excludes_the_incomplete_tail(tmp_path):
    """`iter_market_events` yields the trusted prefix only, and records what
    it withheld."""
    csv = tmp_path / "bars.csv"
    rows = ["ts,open,high,low,close,volume"]
    for i in range(6):
        rows.append(f"{1_780_185_600 + i * 14_400},1,1,1,1,1")
    csv.write_text("\n".join(rows) + "\n", encoding="utf-8")
    write_provenance(csv, trusted_bars=5)          # the last bar is incomplete

    adapter = CSVReplayAdapter(str(csv))
    events = list(adapter.iter_market_events())

    assert len(events) == 5
    assert adapter.exclusion.bars_present == 6
    assert adapter.exclusion.bars_excluded == 1
    # The withheld bar's timestamp is nowhere in what the consumer received.
    assert all(e.ts != 1_780_185_600 + 5 * 14_400 for e in events)


def test_a_declaration_the_file_cannot_support_is_refused():
    """A sidecar claiming more trusted bars than the file holds is refused,
    not clamped: the two disagree and neither is assumed right."""
    provenance = load_provenance(DATA / "markets/real/BTCUSDT_BINANCE_1d.jsonl")
    with pytest.raises(IncompleteTailConsumed, match="cannot support"):
        trusted_prefix(list(range(10)), provenance)     # declares 1237


def test_ignoring_the_marker_is_what_the_old_behaviour_was():
    """**A CONSUMER THAT IGNORES THE MARKER IS THE DEFECT.**

    Stated as a comparison rather than a mock: `load_bars` is the
    marker-ignoring consumer, and it returns the in-progress bar. It is kept
    because verification legitimately needs every bar — so the test pins the
    DIFFERENCE, which is what a fitting run would have silently consumed.
    """
    path = DATA / "markets/real/BTCUSDT_BINANCE_1d.jsonl"
    ignoring = load_bars(path)
    honouring, _ = load_trusted_bars(path)

    assert len(ignoring) - len(honouring) == 1
    smuggled = ignoring[-1]
    assert smuggled.ts.isoformat().startswith("2026-05-22")
    assert smuggled not in honouring
