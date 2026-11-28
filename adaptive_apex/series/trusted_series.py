r"""R-TB-4 AT THE LOADER THE SWEEP ACTUALLY USES — the consumer's own rule.

Fault `CL-142`, cluster `F43-TRUSTED-PREFIX-UNENFORCED`. The research is
`research/R-CL142-trusted-prefix-at-the-sweep.md`; read §6 before changing
any of this, because two of its designs were refuted by running them.

THE GAP, NAMED BEFORE THE BUILD (R3)
======================================
**What is missing.** `R-TB-4` (ratified Hussain, 2026-08-14) is quoted in
full by `provenance.IncompleteTailConsumed`; its operative half is *"Bars
beyond it are declared incomplete and must not be consumed: excluded from
replay windows and from fitting, with the exclusion visible rather than
silent. The series still loads; only the incomplete tail is refused. **A
consumer that ignores the marker is the defect.**"*

The declaration is written by reached code — `data_vendors/market_data.py`
emits the full schema at every fetch site, and says in its own docstring that
it deliberately stops there: *"The returned series is UNCHANGED — nothing is
dropped here; the declaration travels beside the data and the consumer's own
rule decides."* The reader exists too (`provenance.trusted_prefix`). **What
is missing is the consumer's rule**: `research/bar_io.py` `load_trusted_bars`
has no non-test caller anywhere, and `trusted_prefix`'s only non-test callers
are that dead function and a plant harness.

**What the system does in its absence.** `scripts/loop_background.py`
`_instrument_cell` takes the whole file from `get_bars` and keys five things
on `series[-1]`: the interval-aware bar floor, the staleness gate, the
identity/reference-price check, `data_date` (which in `--continuous` IS
`cell_run_on`), and the per-cell fit, where `run_specifications.single_returns`
computes positions through the end of the series. **Measured 2026-10-08: 870
of 5,105 loadable (instrument, interval) cells, every one by exactly one
bar.**

WHAT THIS DOES THAT NO CHECK REQUIRES
=======================================
The narrowest thing that would turn a check green is a call to
`trusted_prefix`. That is not enough, and each of these is a measured reason:

1. **It covers the intraday intervals.** `series/cache_provenance.py`'s
   nightly census reads only the two files the HELD BOOK prefers
   (`_ohlcv.csv`, `_daily.csv`), so 463 of the 786 affected files and 32
   whole stems are invisible to it. The sweep reads `<stem>_{interval}.csv`.
2. **It translates the count through the 4h/8h RESAMPLE.** Those intervals
   have NO cache file: `get_bars` returns `hourly[k-1::k]` from the 1h
   series. `trusted_prefix` applied with the 1h count would drop about `k`
   times too many bars and nothing downstream would say so.
   *Dated note, 2026-11-19 (F43 / CL-864, session A1):* `get_bars` no longer
   returns `hourly[k-1::k]`; since CL-518 it cuts by the clock, and the `// k`
   translation stood the rule down on 1,120 of 2,518 cells. The translation
   is now by STAMP against the record's `origin_close`
   (`_resampled_reading`), which reads the resampler's contract (a bar
   carries its closing finer bar's stamp) rather than its arithmetic.
3. **It reports the BASIS**, so a reader can tell a vendor-stated open bar
   (450 files) from one whose completeness nobody could establish (244, all
   at venue `unregistered`).
4. **It refuses to slice on a length disagreement** rather than dropping the
   wrong bars. Vacuous on today's stores — 0 of 3,215 — and therefore
   planted in `scripts/mc_f43_trusted_prefix.py` rather than trusted.
5. **It is a stated NO-OP where the record cannot answer** (146 files, 134 of
   them the legacy `_ohlcv` shape), recorded as a named state rather than as
   a silent pass or a refusal that would stop the loop on every such series.

IT RECORDS WHAT IT CANNOT DO; IT NEVER GUESSES
================================================
Where the record answers, the tail is REFUSED — that is the ruling and this
module performs it. Where the record cannot answer, **nothing is excluded and
the state says so by name.** That is not this module softening the rule: an
exclusion needs a declaration, and R-TB-4's mechanism IS the declaration. A
refusal here would stop the creation loop on 146 series over a sidecar that
predates the schema, which is `hypothesis_registry.py`'s distinction — *"A
gate refuses; a record records"* — applied where the loop would otherwise
die of a reporting gap.

ORDER MATTERS, AND IT IS PART OF THE FIX
==========================================
`trusted_bars` counts FROM THE START of the series, so anything that trims
the front invalidates it. `scripts/loop_background.py` truncates three crypto
series at a date (`TRUNCATE`, :2196) immediately after loading. **The
exclusion must be applied BEFORE that truncation.** Pinned by
`tests/test_f43_trusted_prefix.py`.

DETERMINISM: no clock and no randomness. Nothing here asks whether a bar has
closed BY NOW — that question was designed, built in a scratch draft and
REFUTED twice over (it reads the wall clock inside a decision path, and it
re-derives completeness at the consumer, which is exactly what *"Completeness
is declared, not inferred"* forbids). The place to improve a stale
declaration is a refetch, which rewrites it. See the research note §6.
"""

from __future__ import annotations

import pathlib
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

from . import provenance as pv

#: The states a reading can be in. `OK` means the record answered — not that
#: it excluded anything.
READING_STATES = (
    "OK",
    "RECORD_ABSENT",
    "RECORD_MALFORMED",
    "RECORD_AMBIGUOUS",
    "FILE_ABSENT",
    "LENGTH_DISAGREES",
    "DECLARATION_EXCEEDS_DATA",
    "INTERVAL_UNKNOWN",
    # F43 / CL-864 (2026-11-19): the resampled path places the prefix by
    # stamp; these are its two ways of not being able to.
    "RECORD_PREDATES_SERIES",
    "BOUNDARY_UNSTATED",
)

#: The states in which nothing is excluded and the whole series is consumed,
#: which is today's behaviour. Named as a set so a caller can ask the
#: question once instead of listing them, and so the nightly line can say how
#: many series the rule could not reach.
UNREACHED_STATES = tuple(s for s in READING_STATES if s != "OK")


def safe_stem(symbol: str) -> str:
    """The cache stem for a symbol — `market_data`'s rule, not a second one.

    That module spells it inline at four write sites as
    ``symbol.replace("/", "-").replace(".", "_")`` and exports no helper, so
    this is a restatement and is treated as one: `tests/test_f43_trusted_prefix.py`
    pins it BEHAVIOURALLY against real symbols rather than against the source
    text — the file this names must be the file `get_bars` reads, and the
    test checks that by row count, which a source-text pin could not.
    """
    return str(symbol).replace("/", "-").replace(".", "_")


@dataclass(frozen=True)
class CacheRead:
    """Which file `get_bars(spec, interval=...)` reads, and how.

    `factor` is 1 for an interval with a cache file of its own and `k` for
    one `get_bars` resamples in memory, in which case `path` is the SOURCE
    file's path (the 1h one) and never the resampled interval's, because no
    such file is ever written.
    """

    interval: str
    path: Optional[pathlib.Path]
    factor: int
    resampled_from: Optional[str]

    @property
    def is_resampled(self) -> bool:
        return self.factor > 1


def resolve_cache_read(symbol: str, interval: str,
                       cache_dir=None) -> CacheRead:
    """The file `get_bars` would open for this (symbol, interval), or None.

    The routing is `market_data`'s own and is READ from it rather than
    restated: `_RESAMPLE_FROM_1H` is imported, and `INTERVALS` bounds what
    may be asked. The two file-naming rules are the ones that module spells
    at its write sites — `1d` publishes `<stem>_daily.csv` (`get_daily`),
    every other native interval publishes `<stem>_{interval}.csv`
    (`_eodhd_intraday` and the Binance branch of `get_bars`). 15m is
    resampled from the vendor's 5m BEFORE it is published, so its file holds
    15-minute bars and its declaration is about them.
    """
    from ..data_vendors.market_data import (CACHE, INTERVALS,
                                            _RESAMPLE_FROM_1H)

    cache = pathlib.Path(cache_dir) if cache_dir is not None else CACHE
    if interval not in INTERVALS:
        return CacheRead(interval, None, 1, None)

    factor, source = 1, None
    if interval in _RESAMPLE_FROM_1H:
        factor, source = _RESAMPLE_FROM_1H[interval], "1h"
    file_interval = source or interval
    suffix = "daily" if file_interval == "1d" else file_interval
    path = cache / f"{safe_stem(symbol)}{suffix and '_' + suffix}.csv"
    present = path.exists() or _present_under_lock(path)
    return CacheRead(interval, path if present else None, factor, source)


def _present_under_lock(path: pathlib.Path) -> bool:
    """Is a cache file that looked absent really absent? (CL-359's gate.)

    A publish renames the pair over the live names, and for a moment the
    name is gone: measured under a publisher, `os.stat` on the CSV raised
    FileNotFoundError 1,256 times in 512,917 calls (175 publishes in 7 s),
    and the gate read 2 of 755 served series as FILE_ABSENT. The publish
    holds the pair lock throughout, so the second look is taken under it.
    Only where the pair's lock file exists (it has been read or published
    before): a file that never existed is answered without creating a lock
    file beside it, so asking about absent intervals leaves nothing behind.
    """
    import os
    if not os.path.exists(os.path.abspath(os.fspath(path)) + ".rwlock"):
        return False
    from adaptive_apex.governance.locked_append import pair_lock
    with pair_lock(path):
        return path.exists()


@dataclass(frozen=True)
class TrustedReading:
    """What the record says about the series the sweep is about to fit.

    `kept` is what may be consumed. `exclusion` is
    `provenance.TailExclusion` where the record answered and None otherwise,
    so a caller that receives data also receives the record of what was
    withheld — `trusted_prefix`'s own contract, carried up.
    """

    symbol: str
    interval: str
    state: str
    kept: list
    exclusion: Optional[pv.TailExclusion]
    bars_in: int
    trusted: Optional[int]
    basis: Optional[str]
    reason: Optional[str]
    data_file: Optional[str]
    factor: int
    #: CL-359: where the record came from — "served" (the sidecar the data
    #: layer read under the same pair lock as the series in hand), "separate"
    #: (one read of the sidecar now, because the series did not come from
    #: the data layer in this process; the two may be different vintages,
    #: and this says so), or None where no record was read.
    record_read: Optional[str] = None

    @property
    def bars_excluded(self) -> int:
        return self.bars_in - len(self.kept)

    @property
    def any_excluded(self) -> bool:
        return self.bars_excluded > 0

    @property
    def rule_reached(self) -> bool:
        """Did the ruling get a chance to apply? NOT whether it excluded."""
        return self.state == "OK"

    def note(self) -> str:
        """One line for the record the loop already writes. Says what is
        unmeasured as a STATE, never as a silence."""
        if self.state != "OK":
            return (f"R-TB-4 NOT APPLIED ({self.state}): "
                    f"{self.reason or 'no reason recorded'}; all "
                    f"{self.bars_in} bar(s) consumed, as today")
        if not self.any_excluded:
            return (f"R-TB-4 applied: all {self.bars_in} bar(s) are declared "
                    f"complete (basis {self.basis}); nothing excluded")
        return (f"R-TB-4 applied: {self.bars_excluded} of {self.bars_in} "
                f"bar(s) EXCLUDED as incomplete (trusted prefix "
                f"{self.trusted}, basis {self.basis}"
                + (f", resampled 1:{self.factor}" if self.factor > 1 else "")
                + ")")

    def as_dict(self) -> dict:
        return {"symbol": self.symbol, "interval": self.interval,
                "state": self.state, "bars_in": self.bars_in,
                "bars_kept": len(self.kept),
                "bars_excluded": self.bars_excluded,
                "trusted": self.trusted, "basis": self.basis,
                "reason": self.reason, "data_file": self.data_file,
                "factor": self.factor, "record_read": self.record_read,
                "note": self.note()}


def _unreached(symbol, interval, series, state, reason, read,
               record_read=None) -> TrustedReading:
    """Nothing excluded, the whole series consumed, the state NAMED."""
    return TrustedReading(
        symbol=symbol, interval=interval, state=state, kept=list(series),
        exclusion=None, bars_in=len(series), trusted=None, basis=None,
        reason=reason,
        data_file=read.path.name if read.path is not None else None,
        factor=read.factor, record_read=record_read)


def _the_record(path):
    """(sidecar path, sidecar text, "served" | "separate") — ONE record.

    CL-359 (F103). Before this, the rule read the sidecar three times
    (`load_provenance`, `_sidecar_bars`, `_basis_of`), each at its own moment
    and each after the series was read, so a publish between any two paired
    the series with another vintage's count, prefix or basis. Now:

    * where the data layer served this file in this process, the sidecar it
      read UNDER THE SAME PAIR LOCK as the series (`market_data.
      served_sidecar`) — the record of the series in hand;
    * otherwise, ONE read of the sidecar now, under the pair lock, labelled
      "separate", because nothing then ties it to the series in hand.

    A canonical-spelling sidecar (`<file>.csv.provenance.json`) sends the read
    down the separate route, so `resolve_sidecar`'s ambiguity refusal still
    applies to it. Raises what `resolve_sidecar` raises.
    """
    from ..data_vendors import market_data as md
    append_p, _replace = pv.sidecar_candidates(path)
    served, side_text = md.served_sidecar(path)
    if served and side_text is not None and not append_p.exists():
        return path.with_suffix(".provenance.json"), side_text, "served"
    from adaptive_apex.governance.locked_append import pair_lock
    from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
    with pair_lock(path):
        sidecar, _spelling = pv.resolve_sidecar(path)
        text = read_shared_text(sidecar, encoding="utf-8-sig")
    return sidecar, text, "separate"


def _raw(text) -> Optional[dict]:
    import json
    try:
        raw = json.loads(text.lstrip("\ufeff"))
    except (ValueError, AttributeError):
        return None
    return raw if isinstance(raw, dict) else None


def trusted_reading(series: Sequence, symbol: str, interval: str,
                    cache_dir=None) -> TrustedReading:
    """The consumable prefix of a series `get_bars` returned, and the record.

    `series` is passed in rather than re-loaded, deliberately: re-reading it
    here would make this a second loader that could disagree with the one
    whose rows are about to be fitted, which is the R-002 shape this estate
    exists to close. `cache_provenance.verdict_for` takes the caller's bar
    count for the same reason and says so.
    """
    read = resolve_cache_read(symbol, interval, cache_dir)
    if read.path is None:
        from ..data_vendors.market_data import INTERVALS
        if interval not in INTERVALS:
            return _unreached(
                symbol, interval, series, "INTERVAL_UNKNOWN",
                f"{interval!r} is not one of {INTERVALS}, so no cache file "
                "can be named for it", read)
        return _unreached(
            symbol, interval, series, "FILE_ABSENT",
            f"no cache file for {symbol!r} at {interval!r}"
            + (f" (it resamples 1:{read.factor} from "
               f"{read.resampled_from})" if read.is_resampled else ""), read)

    try:
        side_p, side_text, how = _the_record(read.path)
    except pv.ProvenanceAbsent as exc:
        return _unreached(symbol, interval, series, "RECORD_ABSENT",
                          str(exc)[:300], read)
    except pv.ProvenanceAmbiguous as exc:
        return _unreached(symbol, interval, series, "RECORD_AMBIGUOUS",
                          str(exc)[:300], read)
    except OSError as exc:
        return _unreached(symbol, interval, series, "RECORD_ABSENT",
                          f"the sidecar could not be read: {exc}"[:300], read)
    try:
        prov = pv.provenance_from_text(side_text, side_p)
    except pv.ProvenanceMalformed as exc:
        return _unreached(symbol, interval, series, "RECORD_MALFORMED",
                          str(exc)[:300], read, how)
    raw = _raw(side_text)

    if read.is_resampled:
        return _resampled_reading(series, symbol, interval, read, prov, raw,
                                  how)

    declared, trusted = _declared_and_trusted(read.path, prov, read.factor,
                                              raw=raw)

    if declared is None:
        return _unreached(
            symbol, interval, series, "RECORD_MALFORMED",
            f"{read.path.name}'s sidecar declares no bar count, so the file "
            "it describes cannot be matched to the series in hand", read, how)

    if declared != len(series):
        return _unreached(
            symbol, interval, series, "LENGTH_DISAGREES",
            f"{read.path.name}'s record describes {declared} bar(s)"
            + (f" after the 1:{read.factor} resample" if read.is_resampled
               else "")
            + f" and the series in hand holds {len(series)}. A trusted count "
            "counts FROM THE START, so it cannot be applied to a series of "
            "another length without dropping the wrong bars - the slice is "
            "refused and nothing is excluded", read, how)

    if trusted > declared:
        return _unreached(
            symbol, interval, series, "DECLARATION_EXCEEDS_DATA",
            f"{read.path.name} declares {trusted} trusted bar(s) against "
            f"{declared} present. Which bars are complete is then unknowable "
            "rather than fewer, so nothing is excluded and the torn record "
            "is reported", read, how)

    basis = _basis_from(raw)
    kept, exclusion = pv.trusted_prefix(
        list(series), _as_provenance(prov, trusted),
        reason=(f"incomplete tail declared by {read.path.name}'s own sidecar "
                f"(basis {basis})"
                + (f", translated through the 1:{read.factor} resample from "
                   f"{read.resampled_from}" if read.is_resampled else "")))
    return TrustedReading(
        symbol=symbol, interval=interval, state="OK", kept=kept,
        exclusion=exclusion, bars_in=len(series), trusted=trusted,
        basis=basis, reason=None, data_file=read.path.name,
        factor=read.factor, record_read=how)


def _stamp_seconds(value) -> Optional[float]:
    """A cache row's stamp, or a sidecar's ISO time, as epoch seconds.

    The cache spells an intraday stamp ``YYYY-MM-DD HH:MM`` in UTC
    (`market_data`'s sidecar notes say *"UTC stamps"*); a sidecar's
    `origin_close` is ISO-8601 with its offset; a test fixture may use epoch
    numbers. None where the value is none of these, never a guess.
    """
    import datetime as _dt
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    try:
        return float(text)
    except ValueError:
        pass
    try:
        t = _dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=_dt.timezone.utc)      # the cache's UTC spelling
    return t.timestamp()


def _resampled_reading(series, symbol, interval, read, prov, raw, how
                       ) -> TrustedReading:
    """R-TB-4 on a 4h or 8h series, by STAMP (F43 / CL-864).

    **Why not a count.** Until 2026-11-19 the 1h record's counts were divided
    by `k`, a restatement of `get_bars`' old positional resample
    (`hourly[k-1::k]`). CL-518 (8f1a9e87, 2026-11-04) made the resample a cut
    BY THE CLOCK (`series/clock_bars.py`), the counts stopped agreeing, and the
    rule stood down as LENGTH_DISAGREES on 1,120 of the sweep's 2,518 cells
    (`data/loop_state/bg_trusted_prefix.json`, run_on 2026-11-19).

    **The rule now reads the resampler's own contract, not its arithmetic.**
    `clock_bars.cut` keeps a slot's LAST finer bar *"carrying that bar's own
    stamp"* (the positional resample did the same), so a resampled bar is
    complete exactly when the 1h bar carrying its stamp is inside the
    record's trusted prefix. The record states where that prefix ends:
    `origin_close`, the newest trusted bar's close. A resampled bar is kept
    iff its stamp (an OPEN stamp) is earlier than that close. Where the
    record carries no `origin_close` (UNDETERMINED writes null) and exactly
    one source bar is untrusted, that bar's open stamp is the record's
    `last`, and a resampled bar is kept iff its stamp is earlier.

    Measured before adoption over all 945 1h cache files at both factors
    (`research/measure_f43_residue.py`, `artifacts/f43_residue/run1.json`):
    this rule equals the truth read by INDEX on 1,890 of 1,890; the count
    translation stood down on 1,726 and sliced the wrong bars on 36.

    **What it does that no count could:** it is indifferent to how the
    resampler groups bars, so the next change of resample cannot silently
    stand it down again. What it still refuses: a series in hand with a bar
    stamped after the record's own `last` was not cut from this record's file
    (RECORD_PREDATES_SERIES), and a record that states no boundary it can use
    (BOUNDARY_UNSTATED). Both consume everything and say so by name, as every
    unreached state does.
    """
    bars = _bars_from(raw) if raw is not None else None
    trusted = prov.trusted_bars
    if bars is None:
        return _unreached(
            symbol, interval, series, "RECORD_MALFORMED",
            f"{read.path.name}'s sidecar declares no bar count, so its "
            "trusted prefix cannot be located", read, how)
    if trusted > bars:
        return _unreached(
            symbol, interval, series, "DECLARATION_EXCEEDS_DATA",
            f"{read.path.name} declares {trusted} trusted bar(s) against "
            f"{bars} present. Which bars are complete is then unknowable "
            "rather than fewer, so nothing is excluded and the torn record "
            "is reported", read, how)

    stamps = [_stamp_seconds(row[0]) for row in series]
    if any(s is None for s in stamps):
        return _unreached(
            symbol, interval, series, "BOUNDARY_UNSTATED",
            f"a {interval} bar's stamp could not be read as a time, so it "
            "cannot be placed against the record's trusted prefix", read, how)
    last = _stamp_seconds((raw or {}).get("last"))
    if last is not None and stamps and stamps[-1] > last:
        return _unreached(
            symbol, interval, series, "RECORD_PREDATES_SERIES",
            f"the series in hand ends at {series[-1][0]}, after "
            f"{read.path.name}'s record's last bar {(raw or {}).get('last')}; "
            "it was not cut from the file this record describes, so the "
            "record's prefix says nothing about it", read, how)

    origin_close = _stamp_seconds((raw or {}).get("origin_close"))
    if origin_close is not None:
        limit, how_limit = origin_close, "origin_close"
    elif trusted == bars:
        limit, how_limit = None, "all trusted"
    elif bars - trusted == 1 and last is not None:
        limit, how_limit = last, "the record's last bar"
    else:
        return _unreached(
            symbol, interval, series, "BOUNDARY_UNSTATED",
            f"{read.path.name}'s record trusts {trusted} of {bars} bar(s) and "
            "states neither the newest trusted close nor a single untrusted "
            "bar, so where its prefix ends in time is not stated", read, how)

    kept_n = (len(series) if limit is None
              else sum(1 for s in stamps if s < limit))
    basis = _basis_from(raw)
    kept, exclusion = pv.trusted_prefix(
        list(series), _as_provenance(prov, kept_n),
        reason=(f"incomplete tail declared by {read.path.name}'s own sidecar "
                f"(basis {basis}), placed by stamp against {how_limit} "
                f"through the 1h-to-{interval} cut"))
    return TrustedReading(
        symbol=symbol, interval=interval, state="OK", kept=kept,
        exclusion=exclusion, bars_in=len(series), trusted=kept_n,
        basis=basis, reason=None, data_file=read.path.name,
        factor=read.factor, record_read=how)


def _declared_and_trusted(path, prov, factor, raw=None
                          ) -> Tuple[Optional[int], Optional[int]]:
    """(bars the record describes, bars it trusts), AT THE ASKED INTERVAL.

    *Dated note, 2026-11-19 (F43 / CL-864, session A1):* NO LONGER CALLED for
    a resampled interval; `_resampled_reading` places the prefix by stamp.
    The `factor > 1` branch below and the paragraph after this note describe
    the positional resample CL-518 retired, and are kept as the record of
    what this read until then.

    **THE RESAMPLE TRANSLATION, and it is the part a naive build gets
    wrong.** `get_bars` returns `hourly[k-1::k]` for 4h and 8h, so the j-th
    resampled bar closes at source index ``(j+1) * k - 1``. It is trusted
    exactly when that index sits inside the source's trusted prefix, which
    gives ``trusted // k`` resampled bars against ``n // k`` present.

    Derived and then BROKEN against the live cache: 10 resample cases over
    five symbols and both factors, each checked twice over - the last trusted
    resampled bar's closing source bar must fall INSIDE the source prefix and
    the first excluded one's must fall outside. 0 failures. The consequence
    is not obvious and is recorded in the research note: a resampled series
    loses a bar only when the untrusted source bar happens to be a
    group-CLOSING one, about one time in `k`, which the measurement confirmed
    (59 of 948 at 4h against 6.1% predicted, 25 at 8h against 3.1%).
    """
    # CL-359: `raw` is the SAME record `prov` was parsed from; reading the
    # file again here could read a later vintage's count.
    declared = _bars_from(raw) if raw is not None else _sidecar_bars(path)
    if declared is None:
        return None, None
    if factor > 1:
        return declared // factor, prov.trusted_bars // factor
    return declared, prov.trusted_bars


def _sidecar_bars(path) -> Optional[int]:
    """The `bars` field of the sidecar beside `path`, or None.

    Read through `resolve_sidecar` so both spellings answer and a torn pair
    still raises, rather than opening a path this module guessed.
    """
    import json

    try:
        sidecar, _spelling = pv.resolve_sidecar(path)
        from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
        raw = json.loads(read_shared_text(sidecar, encoding="utf-8-sig"))
    except Exception:                                      # noqa: BLE001
        return None
    return _bars_from(raw)


def _bars_from(raw) -> Optional[int]:
    value = raw.get("bars") if isinstance(raw, dict) else None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _basis_of(path) -> Optional[str]:
    """`completeness_basis` from the sidecar — the WORD, never re-derived.

    It is not a `_REQUIRED` provenance field, so a conforming sidecar may
    omit it; absent, this returns None and the note prints None rather than
    a basis nobody declared.
    """
    import json

    try:
        sidecar, _spelling = pv.resolve_sidecar(path)
        from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
        raw = json.loads(read_shared_text(sidecar, encoding="utf-8-sig"))
    except Exception:                                      # noqa: BLE001
        return None
    return _basis_from(raw)


def _basis_from(raw) -> Optional[str]:
    value = raw.get("completeness_basis") if isinstance(raw, dict) else None
    return str(value) if value else None


def _as_provenance(prov: pv.SeriesProvenance, trusted: int
                   ) -> pv.SeriesProvenance:
    """`prov` with the trusted count the ASKED interval uses.

    Only ever differs for a resampled interval, where the file's own count is
    about the source bars. Built by `dataclasses.replace` so a new required
    provenance field cannot be dropped here silently.
    """
    import dataclasses

    if trusted == prov.trusted_bars:
        return prov
    return dataclasses.replace(prov, trusted_bars=trusted)


def fold(readings) -> dict:
    """Every reading of one sweep, folded — for the loop's own record.

    Says what the rule could not reach as a COUNT PER STATE, never as a
    silence: a run in which the rule reached nothing and a run in which it
    reached everything and excluded nothing are different, and this tells
    them apart.

    **Takes the RECORDED form — `as_dict()` — and not the reading itself**,
    deliberately. A `TrustedReading` holds `kept`, which is the whole series;
    a `--continuous` sweep holds its process for days across 1,340
    instruments and five intervals, so a caller that kept the readings to
    fold them at the end would retain every bar it had loaded. The recorded
    form is the few fields a fold needs. A `TrustedReading` is accepted too
    so a test or a one-shot caller need not convert.
    """
    rows = [r.as_dict() if isinstance(r, TrustedReading) else dict(r)
            for r in readings]
    by_state: dict = {}
    for r in rows:
        by_state[r["state"]] = by_state.get(r["state"], 0) + 1
    excluding = [r for r in rows if r.get("bars_excluded", 0) > 0]
    by_basis: dict = {}
    for r in excluding:
        by_basis[str(r["basis"])] = by_basis.get(str(r["basis"]), 0) + 1
    return {
        "cells": len(rows),
        "by_state": by_state,
        "rule_reached": sum(1 for r in rows if r["state"] == "OK"),
        "excluding": len(excluding),
        "bars_excluded": sum(r.get("bars_excluded", 0) for r in rows),
        "by_basis": by_basis,
        "largest_exclusion": max((r.get("bars_excluded", 0) for r in rows),
                                 default=0),
    }


def line(folded: dict, run_on: str) -> str:
    """One line for a nightly report."""
    states = folded["by_state"]
    return (f"TRUSTED PREFIX (R-TB-4, {run_on}): {folded['cells']} cell(s); "
            + ", ".join(f"{k} {states[k]}" for k in sorted(states))
            + f"; the rule reached {folded['rule_reached']}, excluded a tail "
              f"on {folded['excluding']} ({folded['bars_excluded']} bar(s), "
              f"largest {folded['largest_exclusion']})"
            + (f"; by basis " + ", ".join(
                f"{k} {folded['by_basis'][k]}"
                for k in sorted(folded["by_basis"])) if folded["by_basis"]
               else ""))
