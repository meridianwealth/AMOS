"""Source provenance per series: a declared interval, and a mandatory check.

R-TB-1 (ratified Hussain, 2026-08-14):

    Every dataset declares its bar interval in a sidecar file travelling
    alongside it, and the loader performs a mandatory spacing cross-check,
    refusing on mismatch.

**NEITHER HALF SUFFICES ALONE, AND THAT IS THE WHOLE DESIGN.**

* A declaration alone can be wrong and nothing notices. The estate already
  demonstrates this: `adaptive_apex/data/markets/MANIFEST.json` declares
  ``"bar_interval": "5m"`` for eight series and **no code in this repository
  reads it** — a declaration with no check is indistinguishable from a comment.
* Measurement alone yields a number without a unit. `data/bars.csv` spaces at
  60 — 60 of what? Seconds gives 1-minute bars; milliseconds gives 60ms bars.
  The file cannot say, and no amount of measuring it will make it say.

So the sidecar supplies the unit and the claim, the file supplies the
spacing, and the loader refuses when they disagree.

POSTURE — `CostRegistry`, DELIBERATELY
--------------------------------------
No default, no nearest match, raise rather than guess. A file without a
sidecar does not get an assumed interval; it fails to load. A declared 4h that
measures 1d does not get the measured value; it raises. This is §29's
`CostRegistry.resolve` shape applied to a different kind of lookup, and it is
the same reasoning: a silently substituted value is a measurement nobody made.

FILENAME PARSING IS REFUTED AS A PROVENANCE SOURCE
--------------------------------------------------
On evidence at HEAD: `data/btc_1m_march.csv` is uniform 14400-second spacing —
**4-hour bars** — behind a filename whose "1m" means one month of history. A
parser would read 1-minute and be wrong by 240x. It survives here only as an
ADDITIONAL cross-check (`filename_hint_conflicts`), never as a source.

THE TIMESTAMP CONVENTION IS PART OF PROVENANCE, NOT A DETAIL
-------------------------------------------------------------
A bar stamped with its OPEN time is not available at that time — it is
available one interval later, when it closes. Reading an open-stamped 4h bar
as available at its stamp is a four-hour lookahead, silently. `alignment.py`
cannot state the visibility rule without knowing which convention a series
uses, so `timestamp_convention` is a REQUIRED sidecar field with no default.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional, Sequence, Tuple

from adaptive_apex.contracts.resolution import field_suffix, resolution_name
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: Sidecar naming. The FULL filename plus this suffix, so that two files
#: sharing a stem with different extensions cannot share one sidecar.
SIDECAR_SUFFIX = ".provenance.json"

#: Bumped when a required field is added. A sidecar at an unknown version is
#: refused rather than read best-effort — a half-understood declaration is
#: worse than an absent one, because it reads as present.
#: Bumped to 2 on 2026-08-14 by R-TB-4, which added `trusted_bars` as a
#: REQUIRED field. A version-1 sidecar is refused rather than read with the
#: field defaulted — see `trusted_bars` on `SeriesProvenance` for why a
#: default is the one thing this field must not have.
SCHEMA_VERSION = 2

#: Seconds per timestamp unit. THE FIX FOR bars.csv's UNITLESS 60.
TIMESTAMP_UNITS: dict[str, float] = {
    "seconds": 1.0,
    "milliseconds": 0.001,
}

#: How the declared interval was established, and whether that establishment
#: is INDEPENDENT of the spacing the check measures. A `MEASURED_FROM_FILE`
#: declaration makes the cross-check circular — it will pass by construction —
#: so the verification records that it was not independent rather than
#: reporting a pass that means less than it looks.
DECLARATION_SOURCES: dict[str, bool] = {
    "VENDOR_DOCUMENTED": True,
    "BUILDER_EMITTED": True,
    "MEASURED_FROM_FILE": False,
}

#: Whether `ts` stamps the bar's opening or closing moment. No default: see
#: the module docstring.
TIMESTAMP_CONVENTIONS = ("open", "close")

#: Tolerance when testing whether a spacing is an integer multiple of the
#: declared interval.
#:
#: R1 — BASIS: **chosen a priori at zero**, with the reason stated rather
#: than a number invented. Every series in the estate carries exact integer
#: epoch stamps (`bars.csv` 1000/1060/1120; `btc_1m_march.csv` 1772323200.0;
#: `BTCUSDT_1d_full.csv` 1502928000; `isus_daily.csv` ISO dates resolving to
#: exact UTC midnights), so no jitter has been MEASURED and any non-zero
#: figure would be a number with nothing behind it. If a jittery feed is ever
#: registered, this is set from that feed's measured jitter and recorded —
#: not guessed now to leave room.
MULTIPLE_TOLERANCE_SECONDS = 0.0

#: The fewest spacings at which a cross-check is possible.
#:
#: R1 — BASIS: **derived from what a mode is.** One spacing cannot distinguish
#: "the bar interval" from "a gap"; two is the fewest at which a most-frequent
#: value can exist at all. Below this the loader raises
#: `ResolutionUnverifiable` — it does NOT pass by default, which would make
#: every short file exempt from the check.
MIN_SPACINGS = 2


class ProvenanceAbsent(FileNotFoundError):
    """No sidecar travels with this data file — so it cannot be loaded."""


class ProvenanceMalformed(ValueError):
    """The sidecar exists but does not declare what it must."""


class ResolutionUnverifiable(ValueError):
    """The file cannot support a cross-check — too short, or no unique mode."""


class ResolutionMismatch(ValueError):
    """The declaration and the measured spacing disagree. THE REFUSAL."""


class ProvenanceAmbiguous(ValueError):
    """Two sidecars travel with one data file and they do not agree.

    Resolving this by preferring one would be the nearest-match this module
    refuses everywhere else: two records about one series that differ are a
    torn record, and which one is right is not a loader's question.
    """


@dataclass(frozen=True)
class SeriesProvenance:
    """What a data file declares about itself."""

    series_id: str
    bar_interval_seconds: int
    timestamp_unit: str
    timestamp_convention: str
    interval_declared_by: str
    symbol: str
    venue: str
    source: str
    #: How many bars FROM THE START of the series are complete (R-TB-4).
    #:
    #: **COMPLETENESS IS DECLARED, NOT INFERRED — and it has no default.** A
    #: default of "all bars trusted" would reproduce exactly the silence this
    #: field exists to end: all three Binance series end on a bar that had not
    #: closed when the file was written, and R-TB-1's spacing check cannot see
    #: that and never will. An in-progress bar carries a perfectly ordinary
    #: stamp; the check tests INTERVAL, and what is wrong here is COMPLETENESS.
    #:
    #: **THE HONEST LIMIT, STATED RATHER THAN DISCOVERED.** R-TB-1 pairs a
    #: declaration with an independent measurement, and that second half is
    #: NOT AVAILABLE here: nothing in a bar file distinguishes a closed final
    #: bar from an open one. Two partial cross-checks exist and neither
    #: generalises — a matched pair can be aggregated against each other (which
    #: is how the BTC finding was made conclusive), and file mtime falling
    #: inside the final bar's window is evidence but not durable. So this field
    #: is a CLAIM, checked only for internal consistency (`0 <= trusted_bars
    #: <= bars present`), and its truth rests on whoever wrote the sidecar.
    trusted_bars: int
    sidecar_path: Optional[Path] = None
    notes: str = ""
    #: Where the BARS CAME FROM, when that is not `venue` (F281 / CL-1154,
    #: PROVISIONAL R-CL1154-1, research/R-CL1154-data-venue.md section 9).
    #:
    #: `venue` is the PRICING AND CALENDAR venue: `CSVReplayAdapter` picks the
    #: replay's cost schedule from it, `bar_completeness.venue_for` closes the
    #: bar on its calendar. It is deliberately NOT moved for Binance bars
    #: priced on Kraken's schedule: moving it would move the cost a replay is
    #: charged. Origin is its own relation (W3C PROV-O), so it is its own field.
    #: OPTIONAL and read only when a sidecar declares it: None means "not
    #: declared", never "same as venue". Never inferred from `source` text.
    data_venue: Optional[str] = None

    @property
    def resolution(self) -> str:
        """Canonical name — derived, never declared, so it cannot disagree."""
        return resolution_name(self.bar_interval_seconds)

    @property
    def field_suffix(self) -> str:
        return field_suffix(self.resolution)

    @property
    def declaration_is_independent(self) -> bool:
        """False where the declaration was read off the file it is checked
        against, making the check circular. Recorded, not hidden."""
        return DECLARATION_SOURCES[self.interval_declared_by]

    @property
    def seconds_per_timestamp_unit(self) -> float:
        return TIMESTAMP_UNITS[self.timestamp_unit]


@dataclass(frozen=True)
class SpacingVerification:
    """The result of the mandatory cross-check. Constructed only on a pass."""

    modal_spacing_seconds: float
    spacings_examined: int
    multiples_seen: tuple[int, ...]
    declaration_is_independent: bool
    filename_hint_conflicts: bool = False

    @property
    def is_irregular(self) -> bool:
        """True where the series has gaps — normal for a session calendar."""
        return self.multiples_seen != (1,)


# ───────────────────────────────────────────────────── sidecar location/loading

def sidecar_path_for(data_path) -> Path:
    """The CANONICAL sidecar path: the data file's whole name plus the suffix.

    Unchanged, and deliberately so — three test files pin this spelling, and
    it is the form a reader should WRITE. What changed is only where a reader
    LOOKS; see `sidecar_candidates`.
    """
    p = Path(data_path)
    return p.with_name(p.name + SIDECAR_SUFFIX)


def sidecar_candidates(data_path) -> Tuple[Path, Path]:
    """Both spellings a sidecar is written under in this estate, canonical first.

    **THE GAP, NAMED BEFORE THE BUILD (R3), and it is the reason CL-99's
    `provenance.py` is unreached rather than a symptom of it.** The writer and
    the reader disagreed about where the record lives:

    * this module resolved `foo.csv` -> `foo.csv.provenance.json` (APPEND);
    * `data_vendors/market_data.py:149` writes
      `path.with_suffix(".provenance.json")` -> `foo.provenance.json`
      (REPLACE), and that writer is REACHED — it is how every cached series
      gets its sidecar.

    **Measured 2026-10-08 over `data/`: 6 sidecars in the APPEND form (two in
    `data/`, four under `data/backtests/s023/`) against 3,367 in the REPLACE
    form, of which 3,364 are in `data/cache/`. None has both.** So the
    verifier could see 6 of 3,373 records — 0.18% — and wiring it at the
    creation loop's loader "for reach" would have raised `ProvenanceAbsent`
    on every series the estate trades. That is why the wiring had to start
    here and not at the call site.

    **This is not the nearest match this module refuses.** The posture — no
    default, no nearest match, raise rather than guess — is about the VALUE a
    lookup returns. This resolves WHERE the record is, and a file found at
    either spelling is an exact record, not an approximation of one. Where
    both exist and differ, `resolve_sidecar` raises rather than preferring
    one, which is the same posture applied to a torn record.
    """
    p = Path(data_path)
    append = p.with_name(p.name + SIDECAR_SUFFIX)
    replace = p.with_suffix(SIDECAR_SUFFIX)
    return append, replace


def resolve_sidecar(data_path) -> Tuple[Path, str]:
    """(the sidecar that travels with this file, which spelling answered).

    Raises `ProvenanceAbsent` when neither spelling exists — absence stays a
    refusal. Raises `ProvenanceAmbiguous` when both exist and their bytes
    differ; identical bytes at both spellings are one record written twice and
    the canonical path is returned.
    """
    append, replace = sidecar_candidates(data_path)
    have = [(p, name) for p, name in ((append, "canonical"), (replace, "suffix-replaced"))
            if p.exists()]
    if not have:
        raise ProvenanceAbsent(
            f"no provenance sidecar at {append} or {replace}. Every dataset "
            "declares its bar interval in a sidecar travelling alongside it "
            "(R-TB-1); a file without one cannot state its resolution, and a "
            "path that cannot state a resolution honestly gets no observation "
            "rather than a default (ARCH-06 §35). Write the sidecar, or do "
            "not load the file.")
    if len(have) == 2:
        from adaptive_apex.runtime.durable_replace import read_shared_bytes  # CL-351: shares delete
        first = read_shared_bytes(have[0][0])
        second = read_shared_bytes(have[1][0])
        if first != second:
            raise ProvenanceAmbiguous(
                f"two sidecars travel with {Path(data_path).name} and they "
                f"differ: {have[0][0].name} and {have[1][0].name}. Which one "
                "describes the series is not a loader's question — delete the "
                "wrong one or reconcile them.")
    return have[0][0], have[0][1]


_REQUIRED = ("schema_version", "series_id", "bar_interval_seconds",
             "timestamp_unit", "timestamp_convention", "interval_declared_by",
             "symbol", "venue", "source", "trusted_bars")


class IncompleteTailConsumed(ValueError):
    """A consumer asked for bars the series declares incomplete.

    R-TB-4: bars beyond the trusted count *"must not be consumed: excluded
    from replay windows and from fitting"*. Under R-TB-3 a bar still open at
    `t` does not exist for a decision at `t` — this is the same rule at the
    other end of the pipeline, where the bar is open at the moment the FILE
    was written rather than at the moment of the decision.
    """


@dataclass(frozen=True)
class TailExclusion:
    """What was withheld, and why. **The exclusion made visible.**

    R-TB-4 requires the exclusion be visible rather than silent, on the
    stated ground that *"a consumer that silently drops a bar is only
    marginally better than one that silently uses it."* So consumption
    returns this alongside the data rather than quietly returning less of it.
    """

    series_id: str
    bars_present: int
    bars_trusted: int
    reason: str = ""

    @property
    def bars_excluded(self) -> int:
        return self.bars_present - self.bars_trusted

    @property
    def any_excluded(self) -> bool:
        return self.bars_excluded > 0

    def summary(self) -> str:
        if not self.any_excluded:
            return (f"{self.series_id}: all {self.bars_present} bars are "
                    "declared complete; nothing excluded")
        return (f"{self.series_id}: {self.bars_excluded} of "
                f"{self.bars_present} bars EXCLUDED as incomplete "
                f"(trusted prefix = {self.bars_trusted})"
                + (f" — {self.reason}" if self.reason else ""))


def trusted_prefix(items, provenance: SeriesProvenance,
                   *, reason: str = "") -> tuple[list, TailExclusion]:
    """The consumable prefix of `items`, and the record of what was withheld.

    **The exclusion is RETURNED, not logged and not implied.** A caller must
    receive the record to receive the data, so the fact that bars were dropped
    cannot be missed by a caller that simply does not look for it.

    Refuses when the declaration exceeds the data: a sidecar claiming more
    trusted bars than the file holds is a claim the file cannot support, and
    the R-TB-1 posture is to raise rather than take the smaller of the two.
    """
    present = len(items)
    trusted = provenance.trusted_bars
    if trusted > present:
        raise IncompleteTailConsumed(
            f"{provenance.series_id}: the sidecar declares {trusted} trusted "
            f"bars but the file holds {present}. A declaration the data "
            "cannot support is refused rather than silently clamped — the "
            "sidecar and the file disagree, and neither is assumed right.")
    return list(items[:trusted]), TailExclusion(
        series_id=provenance.series_id, bars_present=present,
        bars_trusted=trusted, reason=reason)


def load_provenance(data_path) -> SeriesProvenance:
    """Read the sidecar beside `data_path`. **Raises when it is absent.**

    Absence is a refusal and not a fallback: the alternative is an assumed
    interval, and an assumed interval is exactly what R-TB-1 exists to stop.
    """
    path, _spelling = resolve_sidecar(data_path)
    from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
    return provenance_from_text(read_shared_text(path, encoding="utf-8-sig"), path)


def provenance_from_text(text: str, path) -> SeriesProvenance:
    """`load_provenance`'s parse, from sidecar TEXT a caller already holds.

    CL-359 (F103): a reader that must pair a sidecar with the CSV read beside
    it reads both under ONE pair lock (`market_data.read_pair`) or takes the
    sidecar the door served WITH the series (`market_data.served_sidecar`),
    and parses that text here — never re-opens the file at a later moment,
    when a publish may have replaced it. `path` labels the messages and the
    record. The rules are `load_provenance`'s, unchanged: that function now
    reads the file and calls this.
    """
    path = Path(path)
    if text.startswith("\ufeff"):
        text = text[1:]
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ProvenanceMalformed(f"{path} is not readable JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise ProvenanceMalformed(
            f"{path} is JSON but not an object, so it declares no field at all")

    missing = [k for k in _REQUIRED if k not in raw]
    if missing:
        raise ProvenanceMalformed(
            f"{path} omits required field(s) {missing}. Every one of "
            f"{list(_REQUIRED)} is required and none has a default — a "
            "defaulted provenance field is a claim nobody made.")

    if raw["schema_version"] != SCHEMA_VERSION:
        raise ProvenanceMalformed(
            f"{path} declares schema_version {raw['schema_version']!r}; this "
            f"loader understands {SCHEMA_VERSION}. Refused rather than read "
            "best-effort: a half-understood declaration reads as present.")

    if raw["timestamp_unit"] not in TIMESTAMP_UNITS:
        raise ProvenanceMalformed(
            f"{path} declares timestamp_unit {raw['timestamp_unit']!r}; known "
            f"units are {sorted(TIMESTAMP_UNITS)}. The unit is what turns a "
            "measured spacing into a duration — see bars.csv's unitless 60.")

    if raw["timestamp_convention"] not in TIMESTAMP_CONVENTIONS:
        raise ProvenanceMalformed(
            f"{path} declares timestamp_convention "
            f"{raw['timestamp_convention']!r}; must be one of "
            f"{list(TIMESTAMP_CONVENTIONS)}. A bar stamped at its OPEN is not "
            "available at that stamp, and reading it as available is a "
            "silent one-interval lookahead.")

    if raw["interval_declared_by"] not in DECLARATION_SOURCES:
        raise ProvenanceMalformed(
            f"{path} declares interval_declared_by "
            f"{raw['interval_declared_by']!r}; must be one of "
            f"{sorted(DECLARATION_SOURCES)}.")

    trusted = raw["trusted_bars"]
    if not isinstance(trusted, int) or isinstance(trusted, bool) or trusted < 0:
        raise ProvenanceMalformed(
            f"{path} declares trusted_bars {trusted!r}; must be a non-negative "
            "whole number of bars counted FROM THE START of the series. There "
            "is deliberately no default: a defaulted 'all bars trusted' is "
            "exactly the silence R-TB-4 exists to end.")

    interval = raw["bar_interval_seconds"]
    if not isinstance(interval, int) or interval <= 0:
        raise ProvenanceMalformed(
            f"{path} declares bar_interval_seconds {interval!r}; must be a "
            "positive whole number of seconds.")

    data_venue = raw.get("data_venue")
    if "data_venue" in raw and (not isinstance(data_venue, str) or not data_venue.strip()):
        raise ProvenanceMalformed(
            f"{path} declares data_venue {data_venue!r}; when present it must "
            "name the venue the bars came from. A declared field that names "
            "nothing reads as a declaration nobody made (F281 / CL-1154).")

    return SeriesProvenance(
        series_id=str(raw["series_id"]),
        bar_interval_seconds=interval,
        timestamp_unit=str(raw["timestamp_unit"]),
        timestamp_convention=str(raw["timestamp_convention"]),
        interval_declared_by=str(raw["interval_declared_by"]),
        symbol=str(raw["symbol"]),
        venue=str(raw["venue"]),
        source=str(raw["source"]),
        trusted_bars=trusted,
        sidecar_path=path,
        notes=str(raw.get("notes", "")),
        data_venue=data_venue,
    )


# ─────────────────────────────────────────────────────── the mandatory check

def verify_spacing(timestamps: Sequence[float],
                   provenance: SeriesProvenance,
                   *,
                   data_path=None) -> SpacingVerification:
    """Cross-check the declared interval against the file's own spacing.

    THE RULE, and why it is this rule and not equality
    ---------------------------------------------------
    **The MODAL spacing must equal the declared interval, and every spacing
    must be a whole multiple of it.**

    Requiring all spacings to EQUAL the interval would refuse correct data,
    and this estate has already paid for that error once:
    `data_integrity._baseline_spacing` used a median and **refused 396 of the
    first 401 bars of S023's real backtest**, because a daily equity feed
    spaces at {1, 1, 1, 1, 3} days across a weekend. It was not detecting
    stale data; it was detecting Mondays.

    The mode is the statistic that survives that. Missing bars introduce
    LARGER multiples and never change which step is most frequent — so a
    session calendar with weekends and holidays passes with
    `multiples_seen == (1, 3, 4)` and its interval still reads 86400, while a
    4-hour file declared daily fails on the mode itself.

    R1 — no dominance FRACTION is imposed. A "the mode must be ≥ X% of
    spacings" rule would need an X, and no measurement in this estate supplies
    one; the whole-multiple rule already refuses the shapes such a threshold
    would catch. The mode is required only to be UNIQUE.
    """
    unit = provenance.seconds_per_timestamp_unit
    seconds = [float(t) * unit for t in timestamps]

    spacings: list[float] = []
    for i in range(1, len(seconds)):
        step = seconds[i] - seconds[i - 1]
        if step <= 0:
            raise ResolutionMismatch(
                f"{provenance.series_id}: timestamps do not advance at index "
                f"{i} ({seconds[i - 1]} then {seconds[i]}). Spacing cannot be "
                "measured on a series that is unordered or has duplicates.")
        spacings.append(step)

    if len(spacings) < MIN_SPACINGS:
        raise ResolutionUnverifiable(
            f"{provenance.series_id}: {len(spacings)} spacing(s) — at least "
            f"{MIN_SPACINGS} are needed for a most-frequent value to exist. "
            "The declaration is REFUSED rather than accepted unchecked; a "
            "short file is not an exempt file.")

    counts = Counter(spacings)
    ranked = counts.most_common()
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        raise ResolutionUnverifiable(
            f"{provenance.series_id}: no unique modal spacing — "
            f"{ranked[0][0]:.0f}s and {ranked[1][0]:.0f}s both occur "
            f"{ranked[0][1]} times. The bar interval cannot be identified "
            "from this file, so the declaration cannot be checked against it.")

    modal = ranked[0][0]
    declared = float(provenance.bar_interval_seconds)

    if abs(modal - declared) > MULTIPLE_TOLERANCE_SECONDS:
        raise ResolutionMismatch(
            f"{provenance.series_id}: sidecar declares "
            f"{provenance.bar_interval_seconds}s bars "
            f"({provenance.resolution}), but the file's modal spacing is "
            f"{modal:.0f}s ({resolution_name(modal) if modal == int(modal) else '?'}). "
            "The declaration and the data disagree; neither is assumed "
            "correct and neither is silently preferred. Fix the sidecar or "
            "the file.")

    multiples: set[int] = set()
    for step in sorted(counts):
        k = round(step / declared)
        if k < 1 or abs(step - k * declared) > MULTIPLE_TOLERANCE_SECONDS:
            raise ResolutionMismatch(
                f"{provenance.series_id}: spacing {step:.0f}s is not a whole "
                f"multiple of the declared {declared:.0f}s interval "
                f"(nearest is {k}x = {k * declared:.0f}s). Gaps of whole bars "
                "are permitted — a weekend is three daily bars, not a defect "
                "— but a partial-bar step means the file is not the "
                "resolution it claims.")
        multiples.add(k)

    return SpacingVerification(
        modal_spacing_seconds=modal,
        spacings_examined=len(spacings),
        multiples_seen=tuple(sorted(multiples)),
        declaration_is_independent=provenance.declaration_is_independent,
        filename_hint_conflicts=filename_hint_conflicts(data_path, provenance)
        if data_path is not None else False,
    )


def filename_hint_conflicts(data_path, provenance: SeriesProvenance) -> bool:
    """An ADDITIONAL cross-check, never a source.

    `btc_1m_march.csv` is 4-hour bars; its "1m" means one month of history.
    So a conflict here is REPORTED and never acted on — it is a prompt to
    re-read the filename, not evidence about the data.
    """
    stem = Path(data_path).name.lower()
    for token, seconds in (("_1m", 60), ("_5m", 300), ("_1h", 3600),
                           ("_4h", 14400), ("_1d", 86400)):
        if token in stem:
            return seconds != provenance.bar_interval_seconds
    return False


def _timestamp_seconds(value, data_path) -> float:
    """One row's timestamp as epoch seconds, whatever shape it arrived in.

    Three shapes exist in the estate and all three are read here rather than
    at three call sites:

    * a NUMBER — `bars.csv`'s 1000, `btc_1m_march.csv`'s 1772323200.0. Its
      UNIT is not decided here: `verify_spacing` scales by the sidecar's
      declared `timestamp_unit`, which is the whole of R-TB-1's second half.
    * a DATE-ONLY string — `isus_daily.csv`, `sp500_breadth_daily.csv`.
      Resolves to exact UTC midnight.
    * a FULL ISO-8601 datetime, offset included — every `.jsonl` series,
      written by `run_calibration.save_bars` and
      `run_regime_backtest._save_bars` as `bar.ts.isoformat()`.

    A NAIVE datetime is REFUSED rather than assumed UTC. Assuming would make a
    series in another zone off by hours with nothing to say so, and a
    whole-hour offset error is invisible to a spacing check because it shifts
    every bar equally.
    """
    from datetime import datetime, timezone

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)

    text = str(value).strip()
    try:
        return float(text)
    except ValueError:
        pass

    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ProvenanceMalformed(
            f"{data_path}: timestamp {value!r} is neither a number nor an "
            "ISO-8601 date or datetime, so the series' spacing cannot be "
            "measured and its declared interval cannot be checked."
        ) from None

    if parsed.tzinfo is None:
        if parsed.time() == parsed.time().min:
            # A date-only stamp. UTC midnight is the reading `isus_daily.csv`
            # has always been given, and it is stated rather than inferred.
            parsed = parsed.replace(tzinfo=timezone.utc)
        else:
            raise ProvenanceMalformed(
                f"{data_path}: timestamp {value!r} carries a time but no "
                "timezone. It is REFUSED rather than assumed UTC: a "
                "whole-hour offset error shifts every bar equally and is "
                "therefore invisible to the spacing check, so the assumption "
                "would never be caught."
            )
    return parsed.timestamp()


def _iter_rows(data_path):
    """Rows of a bar file, as dicts. CSV and JSONL.

    **A dispatch, not a format abstraction.** JSONL support is an EXTENSION of
    the existing shape rather than a build: everything downstream —
    `verify_spacing`, `SeriesProvenance`, `SeriesSet` — consumes a list of
    floats and is already format-agnostic, so the only format-bound thing in
    the machinery was this reader.
    """
    import csv
    import json

    path = Path(data_path)
    if path.suffix.lower() in (".jsonl", ".ndjson"):
        from adaptive_apex.runtime.durable_replace import open_shared  # CL-351: shares delete
        with open_shared(str(path), "utf-8-sig") as f:
            for number, line in enumerate(_jsonl_rows.lines(f), start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ProvenanceMalformed(
                        f"{path}: line {number} is not readable JSON ({exc}). "
                        "A partially-readable series is refused rather than "
                        "read best-effort — a file missing bars it does not "
                        "report is a gap the spacing check would attribute to "
                        "the market."
                    ) from None
        return

    from adaptive_apex.runtime.durable_replace import open_shared  # CL-351: shares delete
    with open_shared(str(path), "utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            yield {str(k).strip(): v for k, v in row.items()}


def read_timestamps(data_path) -> list[float]:
    """Timestamps from a bar file, from either a `ts` or a `date` field.

    CSV and JSONL. `bars.csv` and `btc_1m_march.csv` carry epoch `ts`;
    `isus_daily.csv` and `sp500_breadth_daily.csv` carry ISO `date`; the
    `.jsonl` series carry a full ISO-8601 `ts`. See `_timestamp_seconds`.
    """
    return _timestamps_of(_iter_rows(data_path), data_path)


def timestamps_from_csv_text(text: str, data_path) -> list[float]:
    """`read_timestamps` over CSV TEXT already read (CL-359): the census reads
    a cache CSV and its sidecar under one pair lock and checks the spacing on
    the very text whose record it read, never on a later read of the file.
    `data_path` labels the messages."""
    import csv
    import io

    if text.startswith("\ufeff"):
        text = text[1:]
    rows = ({str(k).strip(): v for k, v in row.items()}
            for row in csv.DictReader(io.StringIO(text, newline="")))
    return _timestamps_of(rows, data_path)


def _timestamps_of(rows, data_path) -> list[float]:
    out: list[float] = []
    for row in rows:
        if row.get("ts") not in (None, ""):
            out.append(_timestamp_seconds(row["ts"], data_path))
        elif row.get("date") not in (None, ""):
            out.append(_timestamp_seconds(row["date"], data_path))
        else:
            raise ProvenanceMalformed(
                f"{data_path}: row carries neither `ts` nor `date`, so "
                "its spacing cannot be measured and the declared interval "
                "cannot be checked.")
    return out


def load_and_verify(data_path,
                    timestamps: Optional[Iterable[float]] = None
                    ) -> tuple[SeriesProvenance, SpacingVerification]:
    """The loader R-TB-1 describes: declaration AND check, or nothing."""
    prov = load_provenance(data_path)
    ts = list(timestamps) if timestamps is not None else read_timestamps(data_path)
    return prov, verify_spacing(ts, prov, data_path=data_path)


# ──────────────────────────────────── a continuous (24/7) calendar: no hole passes

class SeriesHoled(ValueError):
    """A series on a CONTINUOUS calendar has a run of missing bars (F70 / CL-784).

    `runs` carries every run, so a caller (or a record) can name them."""

    def __init__(self, message: str, runs: Tuple["MissingRun", ...]):
        super().__init__(message)
        self.runs = runs


@dataclass(frozen=True)
class MissingRun:
    """One run of missing bars: the last bar before it, the first after, how many are absent."""

    after: str
    before: str
    bars_missing: int


def iso_utc(seconds: float) -> str:
    from datetime import datetime, timezone
    return datetime.fromtimestamp(float(seconds), tz=timezone.utc).isoformat()


def missing_runs(timestamps: Sequence[float],
                 provenance: SeriesProvenance) -> Tuple[MissingRun, ...]:
    """Every step of k > 1 declared intervals, as a run of k - 1 missing bars.

    On a session calendar a weekend is such a step and is not a defect, so this
    only DESCRIBES; `require_continuous` is the refusal, for a caller that
    declares a continuous calendar."""
    unit = provenance.seconds_per_timestamp_unit
    declared = float(provenance.bar_interval_seconds)
    secs = [float(t) * unit for t in timestamps]
    out = []
    for a, b in zip(secs, secs[1:]):
        k = round((b - a) / declared)
        if k > 1:
            out.append(MissingRun(after=iso_utc(a), before=iso_utc(b), bars_missing=k - 1))
    return tuple(out)


def require_continuous(data_path,
                       timestamps: Optional[Iterable[float]] = None,
                       *, alternate: str = ""
                       ) -> tuple[SeriesProvenance, SpacingVerification]:
    """`load_and_verify` for a series on a CONTINUOUS (24/7) calendar: any run of
    missing bars is REFUSED, each run named (F70 / CL-784).

    R-TB-1's check permits whole-multiple gaps because a session calendar has
    them, and leaves *"whether a 31-day hole is acceptable"* to the caller. A
    crypto daily series has no closed day, so for it every multiple above one
    is bars that exist at the venue and are absent from the file. The caller
    declares the calendar by calling this; nothing infers it. `alternate` names
    a whole series the caller may use instead; it is NAMED, never spliced in
    (two feeds are two quantities)."""
    ts = list(timestamps) if timestamps is not None else read_timestamps(data_path)
    prov, ver = load_and_verify(data_path, ts)
    runs = missing_runs(ts, prov)
    if runs:
        named = "; ".join(f"{r.after} .. {r.before}: {r.bars_missing} bar(s) missing"
                          for r in runs)
        raise SeriesHoled(
            f"{prov.series_id} ({data_path}): a continuous-calendar series with "
            f"{len(runs)} run(s) of missing bars, REFUSED: {named}. A hole is not "
            "smoothed, filled or skipped over: a return across it is a multi-bar "
            "move read as one bar."
            + (f" A whole series is {alternate}; it is another feed, used whole "
               "or not at all, never spliced into this one." if alternate else ""),
            runs)
    return prov, ver
