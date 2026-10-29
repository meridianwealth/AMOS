r"""The provenance verdict for a series the loops LOAD — `series/provenance.py`
given its first reader on the creation path (CL-99, protocol item P3.3).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Fault row CL-99: *"The hypothesis
registry, the family mechanism and the series provenance modules exist and are
reached by nothing"*, with protocol item P3.3 reading ABSENT —
*"every derived series carries its provenance — source, transformation,
parameters, date — on the record a reader can open, not in a session"*.

**What the system does in its absence, and the first half is not what the row
says.** The provenance is WRITTEN, by reached code:
`data_vendors/market_data.py:149` emits a sidecar for every cached series. The
VERIFIER is what is dead. `research/held_book.py` `load_adjusted_series` — the
creation loop's own series loader (`scripts/loop_background.py`) — opens the
CSV with `csv.DictReader` and never opens the record beside it. So P3.3 was
half-built in the direction that looks safe, which `provenance.py`'s own
docstring already names: *"a declaration with no check is indistinguishable
from a comment."*

### Why wiring the verifier "for reach" would have failed on every series

Measured 2026-10-08, and this is the finding that had to come first. The
writer and the reader disagreed about WHERE the record lives:
`provenance.sidecar_path_for` resolved `foo.csv` to
`foo.csv.provenance.json`; `market_data.py` writes `foo.provenance.json`.
Over `data/`: **6 sidecars in the first spelling against 3,367 in the
second**, so the verifier could see 0.18% of the estate's provenance and
would have raised `ProvenanceAbsent` on every traded series.
`provenance.resolve_sidecar` (this act) resolves both and refuses a torn
pair; without it this module would be a wiring that reports a universal
absence and teaches its reader to ignore it.

WHAT THIS MODULE DOES THAT THE CHECK DOES NOT REQUIRE
======================================================
`protocol_lens` grades P3.3 on reach and exercise. Reach alone would be the
narrowest thing that turns it green. What this does instead is answer, per
instrument and on the record, the question the provenance exists to answer —
**is the series this loop is about to fit the series the record describes?** —
in four parts, each its own verdict and none of them a gate:

* **the record is readable at all** (OK / ABSENT / MALFORMED / AMBIGUOUS).
  Measured over the 1,340 instruments the loop can load: **143 MALFORMED** —
  the legacy minimal `_ohlcv` shape (*"disposable OHLCV cache (stage 8 act 1,
  addendum 173)"*), which omits every R-TB-1 required field. Those are the
  `_ohlcv` files, and `load_adjusted_series` PREFERS `_ohlcv` under R-A1, so
  the malformed shape sits on exactly the files the loop reaches for first.
  *(Dated note 2026-10-17, CL-279, ledger addendum 751: the loader no longer
  prefers `_ohlcv`; it reads the newest ADJUSTED candidate, which is the
  `_daily` file on 1,327 of 1,340 stems, so the malformed `_ohlcv` sidecars
  are now read only where that file is still the one loaded. The 143 was
  measured under the old order and is not re-measured here.)*
* **the symbol agrees.** A sidecar's `symbol` against the stem the loader was
  asked for — the identity check a stale or mis-copied cache file fails.
* **the TRUSTED PREFIX.** R-TB-4 rules that bars beyond `trusted_bars`
  *"must not be consumed: excluded from replay windows and from fitting"*.
  Measured: **316 of 1,340 instruments load MORE bars than the record
  trusts, every one of them by exactly +1** — the newest bar, declared not
  closed. One bar in ~7,500 moves no Sharpe, and that is not the point: the
  newest bar is the one a live decision keys on, so a rule evaluated at the
  end of the series is evaluated on a bar the record says had not closed.
* **the spacing cross-check, WHERE IT APPLIES AND NOWHERE ELSE** (below).

**IT RECORDS. IT DOES NOT REFUSE.** Deliberately, and the reason is on the
record rather than in a preference: `hypothesis_registry.py` states the
principle — *"A gate refuses; a record records. They are separate mechanisms
and neither substitutes for the other."* Refusing here would stop the
creation loop on 316 instruments it runs on today. **Applying R-TB-4's
exclusion is RULED ALREADY and built nowhere**, which is a different defect
with a money-path before-and-after, and it is logged as its own fault rather
than ridden along with this build (R3).

THE SPACING CHECK'S DOMAIN, DECLARED BEFORE IT RUNS
====================================================
`provenance.verify_spacing` requires every spacing to be a whole multiple of
the declared interval at `MULTIPLE_TOLERANCE_SECONDS = 0.0`. A daily equity
series is not uniformly spaced — weekends and holidays make 3x and 4x steps —
and the module handles that: whole multiples pass, partial steps raise. So
the check is in domain for daily bars. What is NOT in domain is a series
whose loaded rows are DATES rather than epoch stamps: `load_adjusted_series`
returns `(date_string, close)`, and `verify_spacing` takes seconds. This
module therefore reads the timestamps from the FILE
(`provenance.read_timestamps`) rather than converting the loader's dates,
and where the file's stamps cannot be read it reports `SPACING_UNREADABLE`
and says so instead of fabricating a pass.

**Declared rather than discovered, because the L09 precedent is explicit:
after you build a guard, measure what it refuses on REAL data.** The counts
above are that measurement, taken before any of this ran inside a loop.

DETERMINISM: no clock, no randomness. The run date is threaded as a
parameter wherever a verdict is dated.
"""

from __future__ import annotations

import pathlib
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from . import provenance as pv

#: The states a record can be in. `OK` means the record was read and the
#: four questions below were answerable — not that every answer was good.
RECORD_STATES = ("OK", "ABSENT", "MALFORMED", "AMBIGUOUS", "UNREADABLE")

#: The two files an adjusted-series reader can stand on — a CANDIDATE SET
#: and, in this order, the tie-break; never a preference.
#:
#: ~~The loader's own preference, R-A1: adjusted close where it exists.
#: Duplicated here as a LOOKUP ORDER ... `tests/test_cache_provenance.py`
#: pins the two orders identical.~~ RETIRED 2026-10-17 by Hussain's ruling on
#: CL-279 (ledger addendum 751, *"switch to option a"*: *"retire
#: `cache_provenance.PREFERRED_SUFFIXES` to a candidate set"*). The loader now
#: reads the newest ADJUSTED candidate by its own record
#: (`adjusted_source.resolve`, CL-259's rule), so the file it reads is no
#: longer a function of this order, and `data_file_for` asks the rule itself.
CANDIDATE_SUFFIXES = ("_ohlcv.csv", "_daily.csv")

#: The retired name, kept DEFINED and equal so anything importing it still
#: resolves (`adjusted_source`, its tests); it no longer orders a read.
PREFERRED_SUFFIXES = CANDIDATE_SUFFIXES


@dataclass(frozen=True)
class SeriesVerdict:
    """What the record says about the series the loop is about to use.

    Every field is a reading. Nothing here refuses, and `ok` is deliberately
    not defined: a caller that wants one condition must say which, because
    "is this series fine?" has four different answers with four different
    owners.
    """
    instrument: str
    #: The data file the loader would have used, relative to the cache dir.
    data_file: Optional[str]
    record_state: str
    #: Which sidecar spelling answered — `provenance.resolve_sidecar`'s word.
    sidecar_spelling: Optional[str]
    reason: Optional[str]

    loaded_bars: Optional[int]
    trusted_bars: Optional[int]
    #: The sidecar's `symbol` against the instrument key asked for.
    declared_symbol: Optional[str]
    symbol_agrees: Optional[bool]
    #: "OK" | "MISMATCH" | "UNVERIFIABLE" | "SPACING_UNREADABLE" | None
    spacing_state: Optional[str]
    spacing_reason: Optional[str]

    @property
    def bars_past_trusted(self) -> Optional[int]:
        """How many loaded bars the record does NOT trust. R-TB-4's quantity."""
        if self.loaded_bars is None or self.trusted_bars is None:
            return None
        return max(self.loaded_bars - self.trusted_bars, 0)

    @property
    def consumes_untrusted_bars(self) -> Optional[bool]:
        past = self.bars_past_trusted
        return None if past is None else past > 0

    def as_dict(self) -> dict:
        return {
            "instrument": self.instrument,
            "data_file": self.data_file,
            "record_state": self.record_state,
            "sidecar_spelling": self.sidecar_spelling,
            "reason": self.reason,
            "loaded_bars": self.loaded_bars,
            "trusted_bars": self.trusted_bars,
            "bars_past_trusted": self.bars_past_trusted,
            "consumes_untrusted_bars": self.consumes_untrusted_bars,
            "declared_symbol": self.declared_symbol,
            "symbol_agrees": self.symbol_agrees,
            "spacing_state": self.spacing_state,
            "spacing_reason": self.spacing_reason,
        }


def data_file_for(instrument: str, cache_dir) -> Optional[pathlib.Path]:
    """The file `held_book.load_adjusted_series` reads, or None.

    The stem transform is that loader's, read from it rather than re-decided:
    `instrument.replace("/", "-").replace(".", "_")`.

    CL-279 (ruled 2026-10-17, ledger addendum 751): the loader reads
    `adjusted_source.resolve`'s chosen file, so this asks the SAME rule rather
    than keeping a second copy of a file order — the verdict below reads the
    record of the file whose rows were loaded. Where the rule chose nothing
    because every candidate is unreadable, the first existing candidate is
    named, so its record is still read and reported (a MALFORMED sidecar is a
    finding, not an absence).
    """
    from .adjusted_source import resolve        # lazy: adjusted_source imports this module
    safe = str(instrument).replace("/", "-").replace(".", "_")
    cache = pathlib.Path(cache_dir)
    chosen = resolve(safe, cache).chosen
    if chosen is not None:
        return pathlib.Path(chosen.path)
    for suffix in CANDIDATE_SUFFIXES:
        candidate = cache / f"{safe}{suffix}"
        if candidate.exists():
            return candidate
    return None


def _symbol_matches(declared: Optional[str], instrument: str) -> Optional[bool]:
    """Does the sidecar's symbol name the instrument asked for?

    Compared on the SAFE form both sides, because the cache stem is the
    symbol with `.` and `/` substituted (`AMD.US` -> `AMD_US`) and comparing
    the raw strings would report a mismatch on every correctly named file.
    A sidecar with no `symbol` field returns None — unknown, never agreement.
    """
    if not declared:
        return None

    def safe(value: str) -> str:
        return str(value).replace("/", "-").replace(".", "_").upper()

    return safe(declared) == safe(instrument)


def verdict_for(instrument: str, loaded_bars: Optional[int],
                cache_dir: str = "data/cache",
                check_spacing: bool = True) -> SeriesVerdict:
    """Read the record beside the series the loop loaded, and report.

    `loaded_bars` is what the CALLER actually got from
    `load_adjusted_series`, passed in rather than re-read: re-loading the
    series here would make this module a second loader and could disagree
    with the one whose rows are about to be fitted — which is the R-002 shape
    this estate exists to close.
    """
    path = data_file_for(instrument, cache_dir)
    if path is None:
        return SeriesVerdict(
            instrument=instrument, data_file=None, record_state="ABSENT",
            sidecar_spelling=None,
            reason=("no cached series file under either preferred suffix "
                    f"{PREFERRED_SUFFIXES}"),
            loaded_bars=loaded_bars, trusted_bars=None, declared_symbol=None,
            symbol_agrees=None, spacing_state=None, spacing_reason=None)

    try:
        _sidecar, spelling = pv.resolve_sidecar(path)
    except pv.ProvenanceAbsent as exc:
        return SeriesVerdict(instrument, path.name, "ABSENT", None, str(exc),
                             loaded_bars, None, None, None, None, None)
    except pv.ProvenanceAmbiguous as exc:
        return SeriesVerdict(instrument, path.name, "AMBIGUOUS", None,
                             str(exc), loaded_bars, None, None, None, None,
                             None)

    try:
        prov = pv.load_provenance(path)
    except pv.ProvenanceMalformed as exc:
        return SeriesVerdict(instrument, path.name, "MALFORMED", spelling,
                             str(exc), loaded_bars, None, None, None, None,
                             None)
    except (pv.ProvenanceAbsent, pv.ProvenanceAmbiguous) as exc:
        # resolve_sidecar agreed a moment ago, so this is a race with a
        # writer rather than a state: reported as such, never as a verdict
        # about the series.
        return SeriesVerdict(instrument, path.name, "UNREADABLE", spelling,
                             f"the record moved while being read: {exc}",
                             loaded_bars, None, None, None, None, None)

    spacing_state = spacing_reason = None
    if check_spacing:
        try:
            stamps = pv.read_timestamps(path)
        except Exception as exc:                            # noqa: BLE001
            spacing_state = "SPACING_UNREADABLE"
            spacing_reason = (f"the file's own timestamps could not be read "
                              f"({type(exc).__name__}: {exc}); no pass is "
                              f"reported for a check that did not run")
        else:
            try:
                pv.verify_spacing(stamps, prov)
                spacing_state = "OK"
            except pv.ResolutionMismatch as exc:
                spacing_state, spacing_reason = "MISMATCH", str(exc)
            except pv.ResolutionUnverifiable as exc:
                spacing_state, spacing_reason = "UNVERIFIABLE", str(exc)

    return SeriesVerdict(
        instrument=instrument, data_file=path.name, record_state="OK",
        sidecar_spelling=spelling, reason=None, loaded_bars=loaded_bars,
        trusted_bars=prov.trusted_bars,
        declared_symbol=prov.symbol,
        symbol_agrees=_symbol_matches(prov.symbol, instrument),
        spacing_state=spacing_state, spacing_reason=spacing_reason)


@dataclass(frozen=True)
class ProvenanceReport:
    """Every verdict, folded — what the estate's provenance says tonight."""
    run_on: str
    verdicts: Tuple[SeriesVerdict, ...]

    @property
    def by_state(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for v in self.verdicts:
            out[v.record_state] = out.get(v.record_state, 0) + 1
        return out

    @property
    def untrusted(self) -> Tuple[SeriesVerdict, ...]:
        """Series the loop loads past the prefix the record trusts (R-TB-4)."""
        return tuple(v for v in self.verdicts if v.consumes_untrusted_bars)

    @property
    def symbol_disagreements(self) -> Tuple[SeriesVerdict, ...]:
        return tuple(v for v in self.verdicts if v.symbol_agrees is False)

    @property
    def spacing_problems(self) -> Tuple[SeriesVerdict, ...]:
        return tuple(v for v in self.verdicts
                     if v.spacing_state in ("MISMATCH", "SPACING_UNREADABLE"))

    def as_dict(self) -> dict:
        return {
            "run_on": self.run_on,
            "instruments": len(self.verdicts),
            "by_record_state": self.by_state,
            "consuming_untrusted_bars": len(self.untrusted),
            "bars_past_trusted_max": max(
                (v.bars_past_trusted or 0 for v in self.verdicts), default=0),
            "symbol_disagreements": [v.instrument
                                     for v in self.symbol_disagreements],
            "spacing_problems": [[v.instrument, v.spacing_state]
                                 for v in self.spacing_problems],
            "verdicts": [v.as_dict() for v in self.verdicts],
        }

    def line(self) -> str:
        """One line for a nightly report. Says what is unmeasured as a state,
        never as a silence."""
        states = self.by_state
        return (f"SERIES PROVENANCE ({self.run_on}): "
                f"{len(self.verdicts)} instrument(s); "
                + ", ".join(f"{k} {states[k]}" for k in sorted(states))
                + f"; {len(self.untrusted)} consuming bars the record does "
                  f"not trust (R-TB-4), "
                f"{len(self.symbol_disagreements)} symbol disagreement(s), "
                f"{len(self.spacing_problems)} spacing problem(s)")


def report(instruments_and_bars: Sequence[Tuple[str, Optional[int]]],
           run_on: str, cache_dir: str = "data/cache",
           check_spacing: bool = True) -> ProvenanceReport:
    """One verdict per instrument the caller loaded, folded into a report."""
    verdicts: List[SeriesVerdict] = [
        verdict_for(instrument, bars, cache_dir, check_spacing)
        for instrument, bars in instruments_and_bars]
    return ProvenanceReport(run_on=run_on, verdicts=tuple(verdicts))


# --------------------------------------------------------------------------
# the nightly census — P3.3's receipt
# --------------------------------------------------------------------------
QUESTION_ID = "HC.data.series_provenance"

#: The instruments the creation loop can load: anything with a cached series
#: under one of the preferred suffixes. Deliberately the WHOLE cache and not
#: the traded universe: the 316 instruments consuming untrusted bars are
#: spread across the sweep's universe, and a census scoped to the two traded
#: names would have read clean on the day the defect was found.
def cached_instruments(cache_dir: str = "data/cache") -> List[str]:
    """Every cache stem the loader could answer for, once each."""
    cache = pathlib.Path(cache_dir)
    stems = set()
    for suffix in CANDIDATE_SUFFIXES:
        for path in cache.glob(f"*{suffix}"):
            stems.add(path.name[: -len(suffix)])
    return sorted(stems)


def rows_in(path) -> Optional[int]:
    """The data rows in a cache CSV — a COUNT, never a parse.

    `load_adjusted_series` drops a row whose value will not parse, so this
    is an upper bound on what the loader returns. The bound is the honest
    direction for the R-TB-4 question: it can only over-state how many bars
    the loop consumes, so a series this reports as WITHIN the trusted prefix
    is within it, and one it reports as OVER is checked by the on-demand
    measurement before anything is concluded about that instrument. Stated
    because a cheap proxy presented as the real count is how a census starts
    lying.
    """
    try:
        from adaptive_apex.runtime.durable_replace import open_shared  # CL-351: shares delete
        with open_shared(path, "utf-8") as fh:
            first = fh.readline()
            if not first:
                return 0
            return sum(1 for line in fh if line.strip())
    except OSError:
        return None


def census(run_on: str, cache_dir: str = "data/cache",
           check_spacing: bool = False) -> ProvenanceReport:
    """Every cached series' provenance verdict, with bar counts from `rows_in`.

    `check_spacing` defaults OFF for the nightly: the spacing cross-check
    reads every timestamp in every file, which is a different order of work
    from counting lines, and its own domain is narrower (see the module
    docstring). The on-demand measurement turns it on.
    """
    # CL-359 (F103): ~~`rows_in` on every CSV, then each sidecar in
    # `report`~~ — the whole loop lay between a file's count and its
    # record's reading, so a publish inside it paired one vintage's rows with
    # another's trusted prefix. Each pair is now read ONCE, under one pair
    # lock, its digest checked (`market_data.read_pair`), and the count, the
    # record and the spacing all come from that one read.
    verdicts: List[SeriesVerdict] = []
    for stem in cached_instruments(cache_dir):
        path = data_file_for(stem, cache_dir)
        verdicts.append(_verdict_from_pair(stem, path, check_spacing))
    return ProvenanceReport(run_on=run_on, verdicts=tuple(verdicts))


def _verdict_from_pair(instrument: str, path, check_spacing: bool
                       ) -> SeriesVerdict:
    """`verdict_for`'s reading over one `market_data.read_pair` (CL-359).
    A pair whose sidecar describes other bytes reads PAIR_MISMATCH, named
    with both digests; it is a record that does not describe its file."""
    if path is None:
        return SeriesVerdict(
            instrument=instrument, data_file=None, record_state="ABSENT",
            sidecar_spelling=None,
            reason=("no cached series file under either preferred suffix "
                    f"{PREFERRED_SUFFIXES}"),
            loaded_bars=None, trusted_bars=None, declared_symbol=None,
            symbol_agrees=None, spacing_state=None, spacing_reason=None)
    from ..data_vendors import market_data as md
    try:
        pr = md.read_pair(path)
    except md.CachePairMismatch as exc:
        return SeriesVerdict(instrument, path.name, "PAIR_MISMATCH", None,
                             str(exc), None, None, None, None, None, None)
    except OSError as exc:
        return SeriesVerdict(instrument, path.name, "UNREADABLE", None,
                             f"the pair could not be read: {exc}", None,
                             None, None, None, None, None)
    rows = pr.rows
    if pr.sidecar_state == "ABSENT":
        return SeriesVerdict(instrument, path.name, "ABSENT", None,
                             f"no provenance sidecar beside {path.name} "
                             "under either spelling", rows, None, None, None,
                             None, None)
    if pr.sidecar_state == "AMBIGUOUS":
        return SeriesVerdict(instrument, path.name, "AMBIGUOUS", None,
                             f"two sidecars travel with {path.name} and they "
                             "differ", rows, None, None, None, None, None)
    try:
        prov = pv.provenance_from_text(pr.sidecar_text, pr.sidecar_path)
    except pv.ProvenanceMalformed as exc:
        return SeriesVerdict(instrument, path.name, "MALFORMED", pr.spelling,
                             str(exc), rows, None, None, None, None, None)
    spacing_state = spacing_reason = None
    if check_spacing:
        try:
            stamps = pv.timestamps_from_csv_text(pr.text, path)
        except Exception as exc:                            # noqa: BLE001
            spacing_state = "SPACING_UNREADABLE"
            spacing_reason = (f"the file's own timestamps could not be read "
                              f"({type(exc).__name__}: {exc}); no pass is "
                              f"reported for a check that did not run")
        else:
            try:
                pv.verify_spacing(stamps, prov)
                spacing_state = "OK"
            except pv.ResolutionMismatch as exc:
                spacing_state, spacing_reason = "MISMATCH", str(exc)
            except pv.ResolutionUnverifiable as exc:
                spacing_state, spacing_reason = "UNVERIFIABLE", str(exc)
    return SeriesVerdict(
        instrument=instrument, data_file=path.name, record_state="OK",
        sidecar_spelling=pr.spelling, reason=None, loaded_bars=rows,
        trusted_bars=prov.trusted_bars, declared_symbol=prov.symbol,
        symbol_agrees=_symbol_matches(prov.symbol, instrument),
        spacing_state=spacing_state, spacing_reason=spacing_reason)


def provenance_receipt(run_on: str, repo: str = ".",
                       cache_dir: Optional[str] = None,
                       shadow: bool = False):
    """The nightly receipt for P3.3. AMBER on a record nobody can read, or on
    a series consumed past the prefix its own record trusts.

    **Born in SHADOW**, per the detector gate (H68): a would-be AMBER is
    reported as such and raises nothing until the benchmark has caught an
    instance of the class on a seed the checker has not seen. The counts are
    on the record from the first night either way, which is the point — the
    316 and the 143 were invisible because nothing asked, not because
    anything disagreed.
    """
    from ..health.ledger import CheckReceipt

    directory = cache_dir or pathlib.Path(repo) / "data" / "cache"
    rep = census(run_on, str(directory))
    states = rep.by_state
    unreadable = sum(v for k, v in states.items() if k != "OK")
    parts: List[str] = []
    if unreadable:
        worst = sorted((k for k in states if k != "OK"),
                       key=lambda k: -states[k])
        parts.append(
            f"{unreadable} of {len(rep.verdicts)} cached series carry a "
            f"provenance record nothing can read ("
            + ", ".join(f"{k} {states[k]}" for k in worst) + ")")
    if rep.untrusted:
        worst_over = max((v.bars_past_trusted or 0) for v in rep.untrusted)
        parts.append(
            f"{len(rep.untrusted)} series are loaded PAST the prefix their "
            f"own record trusts (R-TB-4: bars beyond `trusted_bars` must not "
            f"be consumed), the largest by {worst_over} bar(s); e.g. "
            + ", ".join(f"{v.instrument} {v.loaded_bars}>{v.trusted_bars}"
                        for v in rep.untrusted[:6]))
    if rep.symbol_disagreements:
        parts.append(
            f"{len(rep.symbol_disagreements)} series whose sidecar names "
            f"ANOTHER symbol: "
            + ", ".join(v.instrument for v in rep.symbol_disagreements[:6]))
    outcome = "AMBER" if parts else "GREEN"
    head = (" | ".join(parts) if parts else
            "every cached series carries a readable provenance record and "
            "none is loaded past the prefix its record trusts")
    detail = (f"{head} || {len(rep.verdicts)} cached series: "
              + ", ".join(f"{k} {states[k]}" for k in sorted(states)))
    if shadow and outcome == "AMBER":
        outcome = "SKIPPED"
        detail = ("SHADOW — not adopted by the detector gate, so not raised; "
                  "it would read AMBER: " + detail)
    return CheckReceipt(
        run_on=run_on, checker="CORRECT", component_no=17,
        component_label="Data gate", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=(f"{directory}: the sidecar beside each series the "
                     f"creation loop's own loader would open, read through "
                     f"`series/provenance.resolve_sidecar`; bar counts from "
                     f"`rows_in` (an upper bound, stated)"),
        detail=detail), rep
