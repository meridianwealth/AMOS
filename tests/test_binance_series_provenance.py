"""The three Binance series under R-TB-1, and JSONL support for the loader.

These run against the REAL files on disk, not fixtures. That is the point: the
estimator R-EST-6 ratified will train on exactly these bytes, and a fixture
would prove the machinery works without proving the data is usable.

Fixtures appear only where a real file cannot exhibit the shape — a naive
timestamp, malformed JSON — because no file in the estate has one.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest

from adaptive_apex.series.provenance import (
    ProvenanceMalformed,
    load_and_verify,
    load_provenance,
    read_timestamps,
    sidecar_path_for,
)
from adaptive_apex.series.series_set import (
    InstrumentMismatch,
    ResolutionAlreadyRegistered,
    SeriesSet,
)

REPO = Path(__file__).resolve().parents[1]
BTC_1D = REPO / "data" / "markets" / "real" / "BTCUSDT_BINANCE_1d.jsonl"
BTC_4H = REPO / "data" / "markets" / "real" / "BTCUSDT_BINANCE_4h.jsonl"
ETH_1D = REPO / "data" / "markets" / "regime" / "ETH_USD_BINANCE_1d.jsonl"

DAY = 86_400
H4 = 14_400


def _bars(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def _ts(bar):
    return datetime.fromisoformat(bar["ts"])


# ═══════════════════════════ Act 1 — JSONL is read, and by the same loader


def test_the_loader_reads_jsonl_as_well_as_csv():
    """An EXTENSION of `read_timestamps`, not a parallel reader.

    Everything downstream — `verify_spacing`, `SeriesProvenance`, `SeriesSet`
    — consumes a list of floats and was already format-agnostic, so the
    reader was the only format-bound part of the machinery.
    """
    stamps = read_timestamps(BTC_1D)
    assert len(stamps) == 1238
    assert all(isinstance(s, float) for s in stamps)
    # And the CSV path is untouched: same function, same call, a real CSV.
    assert len(read_timestamps(REPO / "data" / "bars.csv")) == 3


def test_a_full_iso_datetime_with_offset_is_read():
    """The `.jsonl` shape. The CSV `date` branch parsed `%Y-%m-%d` only and
    would have raised on `2023-01-01T00:00:00+00:00`."""
    stamps = read_timestamps(BTC_1D)
    expected = datetime.fromisoformat("2023-01-01T00:00:00+00:00").timestamp()
    assert stamps[0] == expected


def test_a_naive_datetime_is_refused_rather_than_assumed_utc(tmp_path):
    """**A whole-hour offset error shifts every bar equally, so it is
    invisible to the spacing check** — the assumption would never be caught.
    Refused instead.

    Fixture rather than real file: no series in the estate carries one, which
    is why the guard has to be built rather than observed.
    """
    p = tmp_path / "naive.jsonl"
    p.write_text('{"ts": "2023-01-01T09:30:00"}\n', encoding="utf-8")
    with pytest.raises(ProvenanceMalformed, match="no timezone"):
        read_timestamps(p)


def test_a_date_only_stamp_still_resolves_to_utc_midnight(tmp_path):
    """The one naive case that IS admissible, and it is admissible because it
    carries no time to be wrong about — `isus_daily.csv`'s reading, unchanged
    by this extension."""
    p = tmp_path / "dates.jsonl"
    p.write_text('{"date": "2023-01-01"}\n{"date": "2023-01-02"}\n', encoding="utf-8")
    stamps = read_timestamps(p)
    assert stamps[1] - stamps[0] == DAY


def test_a_malformed_line_is_refused_not_skipped(tmp_path):
    """A partially-read series is worse than an unreadable one: the bars that
    failed to parse become a GAP the spacing check would attribute to the
    market."""
    p = tmp_path / "broken.jsonl"
    p.write_text('{"ts": 1}\n{ not json\n{"ts": 3}\n', encoding="utf-8")
    with pytest.raises(ProvenanceMalformed, match="line 2"):
        read_timestamps(p)


# ═══════════════════════════ Acts 2 & 3 — the sidecars and the cross-check


@pytest.mark.parametrize("path,resolution,interval,bars", [
    (BTC_1D, "1d", DAY, 1238),
    (BTC_4H, "4h", H4, 7427),
    (ETH_1D, "1d", DAY, 3083),
])
def test_each_series_declares_and_passes_the_spacing_check(path, resolution,
                                                           interval, bars):
    """R-TB-1 in full, against real data: declaration AND check, or nothing."""
    prov, verification = load_and_verify(path)

    assert prov.resolution == resolution
    assert prov.bar_interval_seconds == interval
    assert verification.modal_spacing_seconds == float(interval)
    assert verification.spacings_examined == bars - 1
    # Crypto trades continuously: no weekends, so no gaps. Reported as a fact
    # about these series, not assumed of any series.
    assert verification.multiples_seen == (1,)
    assert not verification.is_irregular


@pytest.mark.parametrize("path", [BTC_1D, BTC_4H, ETH_1D])
def test_each_series_is_open_stamped_and_says_so(path):
    """**The silent four-hour lookahead Track B named.** Binance klines stamp
    the OPEN — `binance_adapter.py` maps `ts` from `row[0]`, documented as
    `open_time_ms`, and discards `row[6]`, the close time.
    """
    assert load_provenance(path).timestamp_convention == "open"


@pytest.mark.parametrize("path", [BTC_1D, BTC_4H, ETH_1D])
def test_each_declaration_is_independent_of_the_file_it_is_checked_against(path):
    """The grade must be EARNED. VENDOR_DOCUMENTED because the interval was a
    REQUEST PARAMETER to a documented endpoint, so it derives from the request
    rather than from measuring the file — unlike `btc_1m_march.csv`, which
    carries MEASURED_FROM_FILE and states of itself that it passes by
    construction.
    """
    prov = load_provenance(path)
    assert prov.interval_declared_by == "VENDOR_DOCUMENTED"
    assert prov.declaration_is_independent is True


@pytest.mark.parametrize("path", [BTC_1D, BTC_4H, ETH_1D])
def test_the_in_progress_final_bar_is_recorded_in_the_sidecar(path):
    """**THE FINDING THE SPACING CHECK CANNOT MAKE.**

    Every one of these three files ends with a bar that had not closed when
    the file was written. An in-progress bar carries a perfectly ordinary
    stamp, so spacing stays uniform and the cross-check passes — a stated
    limit of R-TB-1's mechanism, not a defect in it.

    The sidecar is where a consumer meets it, so the sidecar is where it is
    asserted to be.
    """
    notes = load_provenance(path).notes
    assert "IN-PROGRESS" in notes
    assert "MUST BE DROPPED" in notes


#: CL-371 (F22 fifth fold, 2026-10-23): each file's write time, MEASURED once
#: from its mtime in the live working copy (which predates the files' first
#: commit, 8e81ea73 of 2026-07-28, so it is the fetch's own), keyed to the
#: sha256 of its bytes with line endings normalised. The mtime itself is not
#: a property of the bytes: a clone, a `git archive` export or a release sets
#: it to the extraction time, so the old reading failed in every sealed copy
#: and flipped between two of them (prod-18, SPLIT-breaktest §4 N11).
RECORDED_WRITES = {
    "data/markets/real/BTCUSDT_BINANCE_1d.jsonl":
        ("90fb467edf568d35517aa3f3e840a08f637a2888b73bf39dea2cc6b4460ec9e2", 1779468370.889686),
    "data/markets/real/BTCUSDT_BINANCE_4h.jsonl":
        ("7097bc1fcd66c4bb4fb1fc8e580f29ba24fff7bb2e0aeccab2a3d42fef41800a", 1779468376.8014262),
    "data/markets/regime/ETH_USD_BINANCE_1d.jsonl":
        ("e7267fa9739b32dec78f92f6a5334274b697e878b1054e13d0e74328b8b20442", 1781121001.2782724),
}


@pytest.mark.parametrize("path,interval", [(BTC_1D, DAY), (BTC_4H, H4),
                                           (ETH_1D, DAY)])
def test_the_final_bar_had_not_closed_when_the_file_was_written(path, interval):
    """The evidence for the note above, re-derived rather than trusted.

    The file's ~~mtime~~ RECORDED write time falls INSIDE the final bar's own
    window. This test would begin to fail if the files were ever refetched to
    completion — which is the right behaviour: the note would then be wrong
    and must be removed deliberately rather than left standing. *(2026-10-23,
    CL-371: a refetch is now detected by the CONTENT digest, not the mtime,
    which a clone or an export rewrites without any refetch.)*
    """
    import hashlib
    digest, written = RECORDED_WRITES[path.relative_to(REPO).as_posix()]
    assert hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == digest, (
        "the series' bytes changed since the write time was recorded: it was "
        "refetched, so the sidecar's IN-PROGRESS note may be false and must be "
        "struck with a dated correction, and this record re-measured")
    last_open = _ts(_bars(path)[-1]).timestamp()
    assert last_open < written < last_open + interval, (
        "the final bar no longer looks in-progress; if the series was "
        "refetched, the sidecar's IN-PROGRESS note is now false and must be "
        "struck with a dated correction rather than silently kept")


# ═══════════════════════════ Act 4 — the matched pair


def test_the_btc_pair_shares_a_span_and_yields_six_bars_a_day():
    daily, h4 = _bars(BTC_1D), _bars(BTC_4H)
    assert daily[0]["ts"] == h4[0]["ts"] == "2023-01-01T00:00:00+00:00"
    assert len(h4) / len(daily) == pytest.approx(6.0, abs=0.01)
    # Exactly one short of 6x, and the shortfall is explained rather than
    # tolerated: the final day's 20:00 bar had not begun when the file was
    # written. 6*1238 = 7428; the file holds 7427.
    assert len(h4) == 6 * len(daily) - 1


def test_the_daily_series_is_a_true_aggregate_not_a_relabelling():
    """**THE ONE THAT MATTERS.** The same question
    `test_aligned_series_replay` asks of the synthetic fixture, asked of real
    data — because the fitted estimator's value rests entirely on these two
    series being genuinely matched rather than one written twice, which is
    precisely the R-BV-1 fabrication.

    Verdict: on all 1237 COMPLETE days, every one of open / high / low /
    close / volume matches the aggregate of that day's six 4-hour bars
    exactly. No divergence at any tolerance. And no daily bar equals any
    single 4-hour bar, so the daily series is not a relabelling of one.
    """
    daily, h4 = _bars(BTC_1D), _bars(BTC_4H)

    by_day: dict = {}
    for bar in h4:
        by_day.setdefault(_ts(bar).replace(hour=0), []).append(bar)
    complete = {day: sorted(bars, key=_ts)
                for day, bars in by_day.items() if len(bars) == 6}
    assert len(complete) == 1237

    checked = copies = 0
    for bar in daily:
        chunk = complete.get(_ts(bar).replace(hour=0))
        if chunk is None:
            continue                    # the in-progress final day
        checked += 1
        assert bar["open"] == chunk[0]["open"]
        assert bar["high"] == max(c["high"] for c in chunk)
        assert bar["low"] == min(c["low"] for c in chunk)
        assert bar["close"] == chunk[-1]["close"]
        assert bar["volume"] == pytest.approx(
            sum(c["volume"] for c in chunk), rel=1e-12)
        if any(c["high"] == bar["high"] and c["low"] == bar["low"]
               and c["volume"] == bar["volume"] for c in chunk):
            copies += 1

    assert checked == 1237
    assert copies == 0, (
        f"{copies} daily bars are identical to a single 4-hour bar — the "
        "daily series would be a relabelling, not an aggregate")


def test_the_incomplete_final_day_does_not_aggregate_and_that_is_the_evidence():
    """The final daily bar disagrees with the aggregate of the five 4-hour
    bars that exist for it — on CLOSE and VOLUME only, while open, high and
    low agree exactly.

    That asymmetry is the signature of two snapshots of one still-forming day
    taken moments apart, and it is what makes the in-progress finding
    conclusive rather than suspected: a genuinely complete day could not
    produce it.
    """
    daily, h4 = _bars(BTC_1D), _bars(BTC_4H)
    last = daily[-1]
    tail = sorted([b for b in h4 if _ts(b).replace(hour=0)
                   == _ts(last).replace(hour=0)], key=_ts)

    assert len(tail) == 5
    assert last["open"] == tail[0]["open"]
    assert last["high"] == max(c["high"] for c in tail)
    assert last["low"] == min(c["low"] for c in tail)
    assert last["close"] != tail[-1]["close"]
    assert last["volume"] != pytest.approx(sum(c["volume"] for c in tail))


# ═══════════════════════════ the pair as a registered SeriesSet


def test_the_btc_pair_registers_as_a_two_resolution_series_set():
    """What the estimator will be handed. Both series verified, keyed by
    resolution, ready for R-TB-3's alignment."""
    series = SeriesSet.from_paths([BTC_1D, BTC_4H])
    assert series.resolutions() == ("1d", "4h")
    assert series.field_suffixes() == ("_d", "_4h")


def test_a_second_instrument_cannot_join_one_resolution_keyed_set():
    """ETH is a second INSTRUMENT, not a second resolution.

    `SeriesSet` is keyed by resolution, so it refuses — correctly. Recorded
    because it is a real constraint on how cross-instrument work must be
    structured: two instruments are two sets, and a resolution key cannot
    carry an instrument.
    """
    series = SeriesSet.from_paths([BTC_1D, BTC_4H])
    with pytest.raises(ResolutionAlreadyRegistered):
        series.register(ETH_1D)

    assert SeriesSet.from_paths([ETH_1D]).resolutions() == ("1d",)


def test_the_eth_series_span_does_not_match_the_btc_pair():
    """Stated so a cross-instrument run intersects spans rather than assuming
    them: ETH runs 2018-01-01 → 2026-06-10, BTC 2023-01-01 → 2026-05-22."""
    eth, btc = _bars(ETH_1D), _bars(BTC_1D)
    assert eth[0]["ts"] < btc[0]["ts"]
    assert eth[-1]["ts"] > btc[-1]["ts"]


@pytest.mark.parametrize("path", [BTC_1D, BTC_4H, ETH_1D])
def test_each_sidecar_travels_beside_its_series(path):
    assert sidecar_path_for(path).exists()
    assert sidecar_path_for(path).name == path.name + ".provenance.json"


# ═════════════════ THE INSTRUMENT GUARD (act 0b, 2026-08-18)
#
# `test_a_second_instrument_cannot_join_one_resolution_keyed_set` above is
# UNCHANGED and still passes: it registers ETH at a resolution BTC already
# holds, so the resolution check fires first, exactly as before. Its docstring
# claimed a resolution key cannot carry an instrument — TRUE only as of this
# act, and only these tests verify it. It was green while the claim was false
# because it exercised nothing but the collision.


def test_a_second_instrument_cannot_join_on_a_FREE_resolution():
    """**THE PROBE. This is the case that used to join silently.**

    BTC at 4h, ETH at 1d — no resolution collision, so nothing refused it.
    `SeriesSet.from_paths([BTC_4H, ETH_1D])` registered cleanly and the
    aligned replay then emitted ONE event stamped `BTC-USD` carrying ETH's
    daily close of 1196.13 beside BTC's 4h close of 16533.04.

    Run against the REAL files, per this module's own premise: a fixture
    would prove the guard works without proving these bytes are refused.
    """
    with pytest.raises(InstrumentMismatch) as exc:
        SeriesSet.from_paths([BTC_4H, ETH_1D])

    message = str(exc.value)
    assert "BTC-USD" in message and "ETH-USD" in message, (
        "the refusal must name BOTH instruments — a reader who cannot see "
        "which two collided cannot act on it")


def test_the_refusal_is_on_the_INSTRUMENT_not_the_resolution():
    """**Without this, the probe above proves nothing new.**

    `ResolutionAlreadyRegistered` already refused a second 1d series, so a
    test that merely observes "registration refused" would have passed before
    this act. What is new is a refusal where the resolutions do NOT collide —
    4h against 1d, two free slots — and the two exceptions are distinct types
    so the reason is checkable rather than inferred.
    """
    with pytest.raises(InstrumentMismatch):
        SeriesSet.from_paths([BTC_4H, ETH_1D])

    # The colliding case still raises the OTHER exception, unchanged. If this
    # ever became InstrumentMismatch the check order would have flipped, and
    # two existing tests elsewhere would be silently observing a new type.
    series = SeriesSet.from_paths([BTC_1D, BTC_4H])
    with pytest.raises(ResolutionAlreadyRegistered):
        series.register(ETH_1D)


def test_a_single_instrument_at_two_resolutions_still_registers():
    """**The negative control on the guard itself.**

    A guard that refused every second series would pass both tests above and
    would have broken the estate's only real multi-resolution set. This is the
    shape act 0b must NOT prevent, and it is the shape the loop act needs.
    """
    series = SeriesSet.from_paths([BTC_1D, BTC_4H])
    assert series.resolutions() == ("1d", "4h")
    assert series.symbol == "BTC-USD"

    # Each instrument on its own is fine; two SETS is the supported shape.
    assert SeriesSet.from_paths([ETH_1D]).symbol == "ETH-USD"
