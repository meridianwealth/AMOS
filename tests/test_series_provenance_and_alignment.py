"""R-TB-1 and R-TB-2: provenance, the N-timeframe structure, and alignment.

Every case below is exercised against a REAL file in the estate wherever one
exists, and against a fixture only where no real file has the shape. The two
cases the instruction named specifically — irregular-but-correct spacing, and
unitless spacing — are both real-file cases, and both are marked.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.contracts.resolution import (
    AbsentResolution,
    ResolutionAbsent,
    ResolutionUnnameable,
    field_suffix,
    resolution_name,
)
from adaptive_apex.series.alignment import (
    RULING,
    STATUS,
    AlignmentUndeterminable,
    bar_close_time,
    latest_visible_bar,
    visible_bars,
)
from adaptive_apex.series.provenance import (
    MIN_SPACINGS,
    MULTIPLE_TOLERANCE_SECONDS,
    ProvenanceAbsent,
    ProvenanceMalformed,
    ResolutionMismatch,
    ResolutionUnverifiable,
    SeriesProvenance,
    load_and_verify,
    load_provenance,
    read_timestamps,
    sidecar_path_for,
    verify_spacing,
)
from adaptive_apex.series.series_set import (
    ResolutionAlreadyRegistered,
    SeriesSet,
)
from tests.series_fixtures import write_provenance

REPO = Path(__file__).resolve().parents[1]
_ISUS = REPO / "data" / "backtests" / "s023" / "isus_daily.csv"
_BREADTH = REPO / "data" / "backtests" / "s023" / "sp500_breadth_daily.csv"
_MARCH = REPO / "data" / "btc_1m_march.csv"
_FULL = REPO / "data" / "BTCUSDT_1d_full.csv"
_BARS = REPO / "data" / "bars.csv"


# ═════════════════════════════ the resolution vocabulary


def test_resolution_names_are_derived_not_enumerated():
    """R-TB-2's "never a rewrite", at the naming layer: an interval nobody
    anticipated already has a name."""
    assert resolution_name(14400) == "4h"
    assert resolution_name(86400) == "1d"
    assert resolution_name(60) == "1m"
    assert resolution_name(259200) == "3d"     # a weekend gap, named
    assert resolution_name(604800) == "1w"
    assert resolution_name(900) == "15m"       # never used here; still named


def test_the_daily_suffix_alias_is_the_only_one():
    """`close_d`, not `close_1d` — one alias, declared, because renaming the
    daily contract would change the check side of eleven test files."""
    assert field_suffix("1d") == "_d"
    assert field_suffix("4h") == "_4h"
    assert field_suffix("15m") == "_15m"


def test_an_interval_that_cannot_be_named_raises_rather_than_rounding():
    with pytest.raises(ResolutionUnnameable):
        resolution_name(0)
    with pytest.raises(ResolutionUnnameable):
        resolution_name(0.5)


# ═════════════════════════════ R-TB-1, half one: the declaration


def test_a_dataset_without_a_sidecar_cannot_be_loaded(tmp_path):
    csv = tmp_path / "x.csv"
    csv.write_text("ts\n1\n", encoding="utf-8")
    with pytest.raises(ProvenanceAbsent):
        load_provenance(csv)


def test_the_sidecar_travels_beside_the_file_under_its_full_name(tmp_path):
    """`x.csv` and `x.json` must not share one sidecar."""
    assert sidecar_path_for(tmp_path / "x.csv").name == "x.csv.provenance.json"
    assert sidecar_path_for(tmp_path / "x.json").name == "x.json.provenance.json"


@pytest.mark.parametrize("omit", ["bar_interval_seconds", "timestamp_unit",
                                  "timestamp_convention", "series_id",
                                  "interval_declared_by"])
def test_every_required_sidecar_field_is_required(tmp_path, omit):
    """None of them has a default — a defaulted provenance field is a claim
    nobody made."""
    csv = tmp_path / "x.csv"
    csv.write_text("ts\n1\n", encoding="utf-8")
    write_provenance(csv)
    side = sidecar_path_for(csv)
    raw = json.loads(side.read_text(encoding="utf-8"))
    del raw[omit]
    side.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ProvenanceMalformed, match="omits required field"):
        load_provenance(csv)


def test_an_unknown_schema_version_is_refused_not_read_best_effort(tmp_path):
    csv = tmp_path / "x.csv"
    csv.write_text("ts\n1\n", encoding="utf-8")
    write_provenance(csv)
    side = sidecar_path_for(csv)
    raw = json.loads(side.read_text(encoding="utf-8"))
    raw["schema_version"] = 99
    side.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ProvenanceMalformed, match="schema_version"):
        load_provenance(csv)


# ═════════════════════════════ R-TB-1, half two: the cross-check


def _prov(**kw) -> SeriesProvenance:
    base = dict(series_id="T", bar_interval_seconds=86400,
                timestamp_unit="seconds", timestamp_convention="close",
                interval_declared_by="VENDOR_DOCUMENTED", symbol="X",
                venue="v", source="s",
                # R-TB-4: required, no default. These helpers construct
                # provenance for SPACING tests, which see every bar by
                # design, so the value is immaterial to them — but it must
                # still be stated, which is the field working as intended.
                trusted_bars=0)
    base.update(kw)
    return SeriesProvenance(**base)


def test_irregular_but_correct_spacing_passes_THE_MONDAY_CASE():
    """**THE CASE THE ESTATE HAS ALREADY PAID FOR ONCE.**

    `data_integrity._baseline_spacing` used a median and refused 396 of the
    first 401 bars of S023's real backtest: a daily equity feed spaces at
    {1,1,1,1,3} days across a weekend, so every Monday exceeded 2x the median.
    It was not detecting stale data; it was detecting Mondays.

    Run here against the REAL `isus_daily.csv`, not a fixture. The modal rule
    accepts it and REPORTS the gaps as whole multiples rather than smoothing
    them away or refusing them.
    """
    prov, verification = load_and_verify(_ISUS)

    assert prov.resolution == "1d"
    assert verification.modal_spacing_seconds == 86400.0
    assert verification.multiples_seen == (1, 2, 3, 4, 5)
    assert verification.is_irregular
    assert verification.spacings_examined > 2900


def test_the_breadth_series_backs_the_underscore_d_suffix():
    """`breadth_advance_pct_d` asserted a daily resolution nothing backed.
    This is the something."""
    prov, verification = load_and_verify(_BREADTH)
    assert prov.resolution == "1d"
    assert verification.modal_spacing_seconds == 86400.0
    assert verification.is_irregular  # same weekends as the series it joins


def test_unitless_spacing_is_resolved_by_the_declaration_THE_BARS_CSV_CASE():
    """**THE CASE MEASUREMENT ALONE CANNOT SOLVE.**

    `data/bars.csv` spaces at 60. Sixty of what? The file cannot say and no
    amount of measuring it will make it say. The same three timestamps read as
    1-minute bars or as 60-millisecond bars depending ONLY on the declared
    unit — which is why measurement without a declaration is not provenance.
    """
    stamps = read_timestamps(_BARS)
    assert stamps == [1000.0, 1060.0, 1120.0]

    as_seconds = verify_spacing(stamps, _prov(bar_interval_seconds=60,
                                              timestamp_unit="seconds"))
    assert as_seconds.modal_spacing_seconds == 60.0
    assert resolution_name(60) == "1m"

    # The SAME three numbers, read as milliseconds, are 60ms apart — a
    # duration this schema cannot even name (`resolution_name` refuses
    # sub-second intervals as a decision nobody has taken). So the identical
    # file passes under one declared unit and is refused under another, which
    # is the whole of "measurement alone yields a number without a unit".
    with pytest.raises(ResolutionMismatch, match="modal spacing"):
        verify_spacing(stamps, _prov(bar_interval_seconds=60,
                                     timestamp_unit="milliseconds"))
    with pytest.raises(ResolutionUnnameable):
        resolution_name(0.06)

    # And bars.csv has NO sidecar in the repo, deliberately: nothing
    # independent states its unit, so writing one would be inventing the
    # provenance this mechanism exists to require.
    assert not sidecar_path_for(_BARS).exists()
    with pytest.raises(ProvenanceAbsent):
        load_provenance(_BARS)


def test_a_mislabelled_interval_is_refused_neither_side_silently_winning():
    with pytest.raises(ResolutionMismatch, match="modal spacing"):
        verify_spacing([0, 14400, 28800, 43200], _prov())  # 4h claimed daily


def test_a_partial_bar_step_is_refused_while_whole_gaps_are_not():
    """The multiple rule's two halves in one test."""
    whole = verify_spacing([0, 86400, 172800, 432000], _prov())
    assert whole.multiples_seen == (1, 3)

    with pytest.raises(ResolutionMismatch, match="not a whole multiple"):
        verify_spacing([0, 86400, 172800, 216000], _prov())  # +43200, half a bar


def test_a_series_too_short_to_check_is_refused():
    assert MIN_SPACINGS == 2
    with pytest.raises(ResolutionUnverifiable, match="at least 2"):
        verify_spacing([0, 86400], _prov())


def test_a_tied_mode_cannot_identify_an_interval():
    with pytest.raises(ResolutionUnverifiable, match="no unique modal"):
        verify_spacing([0, 86400, 259200], _prov())  # one 1d, one 3d


def test_timestamps_that_do_not_advance_are_refused():
    with pytest.raises(ResolutionMismatch, match="do not advance"):
        verify_spacing([0, 86400, 86400, 172800], _prov())


def test_the_multiple_tolerance_is_zero_and_that_is_a_stated_choice():
    """R1: chosen a priori at zero because no jitter has been MEASURED in this
    estate. A non-zero figure would be a number with nothing behind it."""
    assert MULTIPLE_TOLERANCE_SECONDS == 0.0
    with pytest.raises(ResolutionMismatch):
        verify_spacing([0, 86400, 172800, 259201], _prov())  # one second out


# ═════════════════════════════ filename parsing, refuted


def test_filename_parsing_is_refuted_on_real_evidence_THE_240x_ERROR():
    """`btc_1m_march.csv` is uniform 4-HOUR bars; its "1m" means one month of
    history. A filename parser would be wrong by 240x.

    So the conflict is REPORTED and never acted on: the resolution comes from
    the sidecar and the spacing, and the filename is only a prompt to re-read
    the filename.
    """
    prov, verification = load_and_verify(_MARCH)

    assert prov.resolution == "4h"
    assert verification.modal_spacing_seconds == 14400.0
    assert verification.multiples_seen == (1,)
    assert verification.filename_hint_conflicts is True   # reported, not obeyed


def test_a_measured_declaration_records_that_it_is_not_independent():
    """A sidecar written FROM the file makes the cross-check circular. It
    passes by construction, so the verification says so rather than reporting
    a pass that means less than it looks."""
    march, _ = load_provenance(_MARCH), None
    assert march.interval_declared_by == "MEASURED_FROM_FILE"
    assert march.declaration_is_independent is False

    isus = load_provenance(_ISUS)
    assert isus.declaration_is_independent is True


def test_a_whole_run_of_missing_bars_is_reported_not_smoothed(tmp_path):
    """~~`BTCUSDT_1d_full.csv` has one 31-day hole.~~ *(F70 / CL-784,
    2026-12-02: the archive's 2025-11 was restored from its own vendor, so the
    real file is now whole; the hole is re-made here by dropping that month
    from a copy, which keeps what this test pins.)* A 31-day step is a whole
    multiple, so the interval is right and the hole is real — and whether a
    31-day hole is acceptable is the caller's judgement, which is why it is
    reported."""
    lines = _FULL.read_text(encoding="utf-8").splitlines()
    nov = (1761955200, 1764460800)          # 2025-11-01 .. 2025-11-30, open-stamped UTC
    holed = tmp_path / "BTCUSDT_1d_full.csv"
    holed.write_text("\n".join([lines[0]] + [ln for ln in lines[1:]
                                             if not nov[0] <= int(ln.split(",")[0]) <= nov[1]]) + "\n",
                     encoding="utf-8")
    (tmp_path / (holed.name + ".provenance.json")).write_text(
        (_FULL.parent / (_FULL.name + ".provenance.json")).read_text(encoding="utf-8"),
        encoding="utf-8")
    prov, verification = load_and_verify(holed)
    assert prov.resolution == "1d"
    assert 31 in verification.multiples_seen
    assert load_and_verify(_FULL)[1].multiples_seen == (1,)      # the real archive, whole


# ═════════════════════════════ R-TB-2: the N-timeframe structure


def test_registering_a_second_resolution_is_one_more_path():
    """THE DELIVERABLE. No code change admits the second series."""
    one = SeriesSet.from_paths([_FULL])
    assert one.resolutions() == ("1d",)

    two = SeriesSet.from_paths([_FULL, _MARCH])
    assert two.resolutions() == ("1d", "4h")
    assert two.field_suffixes() == ("_d", "_4h")
    assert two["4h"].path == _MARCH


def test_asking_for_an_unregistered_resolution_gets_no_value_at_all():
    """No default, no nearest match — `CostRegistry.resolve`'s posture."""
    s = SeriesSet.from_paths([_MARCH])
    with pytest.raises(ResolutionAbsent) as exc:
        s["1h"]
    message = str(exc.value)
    assert "'1h'" in message
    assert "4h" in message            # names what IS present
    assert "nearest match" in message  # and says it will not substitute it


def test_two_series_cannot_claim_one_resolution():
    """Which one silently wins is the bug."""
    s = SeriesSet.from_paths([_ISUS])
    with pytest.raises(ResolutionAlreadyRegistered):
        s.register(_BREADTH)          # also 1d


def test_a_series_only_enters_the_set_having_been_checked(tmp_path):
    csv = tmp_path / "x.csv"
    csv.write_text("ts,open,high,low,close,volume\n"
                   "0,1,1,1,1,1\n60,1,1,1,1,1\n120,1,1,1,1,1\n",
                   encoding="utf-8")
    write_provenance(csv, bar_interval_seconds=86400)  # false claim
    s = SeriesSet()
    with pytest.raises(ResolutionMismatch):
        s.register(csv)
    assert len(s) == 0


# ═════════════════════════════ absence, downstream


def test_an_absent_resolution_refuses_at_the_line_that_wanted_it():
    """R-TB-2: *fails clearly rather than receiving a manufactured number.*

    `None` would not be clear enough — ``'NoneType' object has no attribute
    'zscore'`` names neither the resolution, nor why, nor the fix.
    """
    absent = AbsentResolution("4h", ("1d",), "in this market event")

    assert not absent                       # checkable without an exception
    with pytest.raises(ResolutionAbsent) as exc:
        absent.zscore
    message = str(exc.value)
    assert "'4h'" in message
    assert "1d" in message
    assert "zscore" in message
    assert "acquiring its series is the fix" in message


def test_the_feature_engine_builds_the_timeframes_the_event_carries():
    from adaptive_apex.features.engine import FeatureEngine

    daily_only = {
        "close_d": 105.0, "ema_50_d": 100.0, "ema_200_d": 92.0,
        "adx_14_d": 38.0, "atr_20_d": 2.5,
        "spread_bps": 6.0,
    }
    bundle = FeatureEngine().enrich(daily_only)

    assert bundle.resolutions_built == ("1d",)
    assert bundle.daily.close == 105.0
    assert not bundle.h4
    with pytest.raises(ResolutionAbsent):
        bundle.h4.breakout_up


def test_a_declared_resolution_whose_fields_are_absent_is_refused():
    """The sidecar's declaration-plus-measurement pairing, at the feature
    boundary: a claim the event does not support is not quietly built from
    whatever happens to be there."""
    from adaptive_apex.features.engine import FeatureEngine

    with pytest.raises(KeyError, match="declares resolutions"):
        FeatureEngine().enrich({
            "close_d": 1.0, "ema_50_d": 1.0, "ema_200_d": 1.0,
            "adx_14_d": 1.0, "atr_20_d": 1.0, "spread_bps": 1.0,
            "resolutions": ("1d", "4h"),
        })


def test_the_ingest_gate_requires_what_an_event_declares_and_no_more():
    """`gates.data_integrity.required_fields` names `close_d` AND `volume_4h`
    — it required every event to carry two resolutions, which is the R-BV-1
    fabrication written into configuration.

    A declaring event is asked for MORE, not less: the stems are required at
    EVERY declared resolution. An event that declares nothing is treated
    exactly as before.
    """
    from adaptive_apex.runtime.data_integrity import DataIntegrityGate

    gate = DataIntegrityGate(required_fields=("ts", "symbol", "close_d",
                                              "volume_4h", "spread_bps"))

    undeclared = {"ts": 1, "symbol": "X", "close_d": 1,
                  "volume_4h": 1, "spread_bps": 1}
    assert gate._required_for(undeclared) == ("ts", "symbol", "close_d",
                                              "volume_4h", "spread_bps")

    declared = dict(undeclared, resolutions=("4h",))
    required = gate._required_for(declared)
    assert "close_4h" in required and "volume_4h" in required
    assert "close_d" not in required
    assert "ts" in required and "spread_bps" in required


# ═════════════════════════════ Act 4: alignment, PROPOSED


def test_the_alignment_rule_is_marked_ratified():
    """R-TB-3, ratified 2026-08-14 — proposed in addendum 54, ratified
    unchanged in addendum 55.

    Checked rather than commented: a module still reading PROPOSED after
    ratification states the wrong thing about what governs, and a module
    reading RATIFIED before it would be worse.
    """
    assert STATUS == "RATIFIED"
    assert RULING == "R-TB-3"


def test_an_open_stamped_bar_is_not_available_at_its_stamp():
    """CLAUSE 1, and the reason `timestamp_convention` is a required field.

    Binance klines are open-stamped. Reading a 4h bar as available at its
    stamp is a FOUR-HOUR LOOKAHEAD that nothing else in this estate would
    catch.
    """
    open_stamped = _prov(bar_interval_seconds=14400, timestamp_convention="open")
    close_stamped = _prov(bar_interval_seconds=14400, timestamp_convention="close")

    assert bar_close_time(1000, open_stamped) == 1000 + 14400
    assert bar_close_time(1000, close_stamped) == 1000


def test_a_bar_closing_at_the_decision_moment_is_admissible():
    """CLAUSE 2, chosen to agree with `RegimeAssess.
    _verify_observation_side_filtered`, which permits a window element AT
    `effective_at` and refuses one after. Two anti-lookahead rules in one
    estate must not differ by one bar."""
    prov = _prov(bar_interval_seconds=14400, timestamp_convention="close")
    bars = [{"ts": t} for t in (0, 14400, 28800, 43200)]

    window = visible_bars(bars, provenance=prov, as_of=28800)

    assert len(window) == 3                     # the 28800 bar is IN
    assert window.bars[-1]["ts"] == 28800
    assert window.newest_close == 28800
    assert window.staleness_seconds == 0


def test_the_six_four_hour_bars_of_a_daily_decision():
    """THE CASE R-TB-2 NAMES. Six 4-hour bars close inside every daily bar,
    and the wrong rule hands the daily decision the one that closed after it.

    Open-stamped, because that is the convention the estate's 4h file uses.
    """
    prov = _prov(bar_interval_seconds=14400, timestamp_convention="open")
    day = 86400
    bars = [{"ts": day - 14400 * k} for k in range(6, 0, -1)]   # opens
    bars.append({"ts": day})                                     # the next one

    window = visible_bars(bars, provenance=prov, as_of=day)

    assert len(window) == 6
    assert window.newest_close == day
    assert {b["ts"] for b in window.bars} == {day - 14400 * k for k in range(6, 0, -1)}


def test_a_stale_last_close_is_reported_not_carried_forward():
    """CLAUSE 3. Advancing it toward the decision moment manufactures a bar
    that never existed — the R-BV-1 defect in a different costume."""
    prov = _prov(bar_interval_seconds=14400, timestamp_convention="close")
    bars = [{"ts": 0}, {"ts": 14400}, {"ts": 28800}]

    window = visible_bars(bars, provenance=prov, as_of=100000)

    assert len(window) == 3
    assert window.newest_close == 28800
    assert window.staleness_seconds == 71200


def test_nothing_visible_is_an_answer_not_an_error():
    prov = _prov(bar_interval_seconds=86400, timestamp_convention="close")
    window = visible_bars([{"ts": 86400}], provenance=prov, as_of=0)

    assert len(window) == 0
    assert not window
    assert window.newest_close is None
    assert window.staleness_seconds is None
    assert latest_visible_bar([{"ts": 86400}], provenance=prov, as_of=0) is None


def test_an_unreadable_convention_refuses_rather_than_assuming():
    prov = _prov(timestamp_convention="whenever")
    with pytest.raises(AlignmentUndeterminable, match="whole interval"):
        bar_close_time(0, prov)
