from __future__ import annotations

from pathlib import Path
from dataclasses import dataclass

from adaptive_apex.series.provenance import (
    TailExclusion,
    _iter_rows,
    _timestamp_seconds,
    load_and_verify,
)

#: The keys a bar row may use to state its moment, in PRECEDENCE ORDER.
#:
#: Mirrors `provenance.read_timestamps` (`provenance.py:574-582`) deliberately
#: and must keep mirroring it: that function decides which field the SPACING
#: CHECK measures, and this one decides which field the REPLAY emits. If they
#: disagreed, a series would be verified on one clock and replayed on another
#: — the sidecar would certify bars nobody ran.
_MOMENT_ORDER = ("ts", "date")
_MOMENT_KEYS = frozenset(_MOMENT_ORDER)


def _moment_of(row: dict):
    """The row's moment, `ts` before `date`.

    No file in the estate carries both — measured, 11 carry `ts`, 5 carry
    `date`, none carries both — so the precedence is unexercised today and is
    pinned by a test rather than left to be discovered. It exists because
    `read_timestamps` already had to choose, and a second reader silently
    choosing differently is worse than either choice.
    """
    for key in _MOMENT_ORDER:
        value = row.get(key)
        if value not in (None, ""):
            return value
    raise RuntimeError(
        f"row carries neither `ts` nor `date`: {sorted(row)}")


@dataclass
class ReplayMarketEvent:
    symbol: str
    venue: str
    ts: float
    open: float
    high: float
    low: float
    close: float
    volume: float
    price: float


class CSVReplayAdapter:
    """
    Reads historical OHLCV bars — **CSV or JSONL** — and emits one market
    event at a time.

    Expected fields:
    ts, open, high, low, close, volume

    Optional columns:
    symbol, venue

    `venue` is the venue whose measured cost schedule the replay is priced
    against, and it must be one the cost registry has a schedule for. It
    defaulted to "replay" — not a venue, and so it fell through FeeEngine to
    the `paper_default` 10bps maker row, pricing every replayed decision at
    20bps round trip against a measured 80. That was R-002 living in the
    backtest path; the default is now Apex's one validated venue.

    PROVENANCE IS MANDATORY (R-TB-1, 2026-08-14)
    ---------------------------------------------
    **A CSV without a `.provenance.json` sidecar cannot be replayed.** The
    sidecar declares the bar interval, the timestamp unit and the timestamp
    convention; the constructor cross-checks the declared interval against the
    file's own spacing and refuses on mismatch. Nothing is defaulted and
    nothing is inferred from the filename — `data/btc_1m_march.csv` is 4-hour
    bars whose "1m" means one month, and a filename parser would be wrong by
    240x.

    This is what lets the replay path STATE a resolution its source supports,
    which is the first of §35's two conjuncts for constructing observations at
    all. Before it, the path had no resolution to state and so mapped one
    series into two named ones — the R-BV-1 fabrication.
    """

    def __init__(
        self,
        data_path: str | None = None,
        symbol: str | None = None,
        venue: str | None = None,
        *,
        csv_path: str | None = None,
    ):
        """`data_path` is a CSV **or** a JSONL bar file.

        THE PARAMETER WAS RENAMED, AND THE OLD NAME STILL WORKS. `csv_path`
        was accurate when the class read one format and became a lie when it
        read two — "a class named for one format reading two is a lie the
        next reader inherits". The keyword is retained because callers pass
        it by name across the estate and a silent breakage would be a worse
        defect than the wrong name; it is not deprecated by comment alone,
        it is simply an accepted alias.

        The CLASS name is unchanged. Renaming `CSVReplayAdapter` would touch
        every call site and every test that names it, which is a rename with
        no governance content — recorded as a known misnomer rather than
        performed here.
        """
        if (data_path is None) == (csv_path is None):
            raise TypeError(
                "pass exactly one of `data_path` (preferred) or `csv_path` "
                "(the retained alias). Passing both leaves it ambiguous which "
                "file was meant, and passing neither names no file at all.")
        self.data_path = Path(data_path if data_path is not None else csv_path)

        if not self.data_path.exists():
            raise FileNotFoundError(f"bar file not found: {self.data_path}")

        # Raises ProvenanceAbsent / ProvenanceMalformed / ResolutionMismatch /
        # ResolutionUnverifiable. Every one of them is a refusal to replay a
        # file that cannot say what it is.
        self.provenance, self.verification = load_and_verify(self.data_path)

        # R-TB-4. Set on the first pass through the file; None until then,
        # because the exclusion is a fact about the data and this adapter has
        # not read the data yet. `None` and "nothing excluded" are different
        # states and are not collapsed into one.
        self.exclusion = None

        # The sidecar declares the instrument; explicit arguments still win,
        # because a caller may legitimately replay one venue's bars priced
        # against another's schedule and that is a stated choice rather than
        # a silent one.
        self.symbol = symbol or self.provenance.symbol
        self.venue = venue or self.provenance.venue

        # F281 / CL-1154 (PROVISIONAL R-CL1154-1): the choice above is STATED
        # where the bars came from another venue than the one this replay
        # prices at. Read from the sidecar's `data_venue` field only, never
        # inferred from `source` text; None when undeclared or the same venue.
        # Printed once per adapter, not once per bar. The pricing is unmoved.
        data_venue = self.provenance.data_venue
        self.cross_venue = None
        if data_venue and data_venue != self.venue:
            self.cross_venue = (
                f"cross-venue: {self.data_path.name} carries {data_venue} bars, "
                f"replayed and priced at {self.venue}")
            print(self.cross_venue)

    @property
    def csv_path(self) -> Path:
        """The retained alias, as an attribute. Same file, older name."""
        return self.data_path

    @property
    def resolution(self) -> str:
        """The verified resolution of this source. Derived from the checked
        interval, never declared separately, so it cannot disagree with it."""
        return self.provenance.resolution

    @property
    def field_suffix(self) -> str:
        return self.provenance.field_suffix

    def iter_market_events(self):
        """Yield ONLY the bars the series declares complete (R-TB-4).

        The incomplete tail is refused, not passed on for a downstream caller
        to notice: under R-TB-3 a bar still open at `t` does not exist for a
        decision at `t`, and here it was open at the moment the FILE was
        written — the same rule at the other end of the pipeline.

        **The exclusion is recorded on `self.exclusion`, not merely applied.**
        R-TB-4 requires it be visible, on the ground that a consumer silently
        dropping a bar is only marginally better than one silently using it.
        """
        # ~~`required = {"ts", ...}`~~ — WIDENED 2026-08-18 (act 1b-i). A bar
        # file states its moment as EITHER `ts` or `date`, never both, and
        # this path accepted only the first. `isus_daily.csv` carries `date`
        # and was refused outright on a missing column, so the second
        # instrument could be REGISTERED in a `SeriesSet` (that layer already
        # read both) and then not replayed. Two layers disagreed about what a
        # bar file looks like; this is the one that was wrong.
        #
        # **The file is NOT rewritten and no derived copy is made** (ruled).
        # A converted copy would be a second source for one series' bars, free
        # to drift from the sidecar that verifies it — R-002's exact shape,
        # and the reason the repair is here rather than in the data.
        #
        # ═══ RECORDED, DELIBERATELY NOT FIXED: ISUS IS QUOTED IN PENCE ═══
        #
        # `isus_daily.csv` carries GBX. Its last row closes at **7677**, which
        # is **£76.77**. Until this act the adapter refused the file on a
        # missing `ts`, and THAT REFUSAL WAS THE ONLY THING KEEPING PENCE OUT
        # OF THE GENERAL REPLAY PATH. After this widening the file loads and
        # yields ~7677 where a GBP consumer would expect ~76.77 — a 100x
        # error that looks like a plausible price, not like a fault.
        #
        # **No conversion is added here, and adding one would be the error.**
        # The currency ruling has not been made: whether Apex holds one
        # denomination, converts at the adapter, or carries a unit on the
        # event is a decision with consequences for cost, sizing and the cost
        # registry, and it is not engineering's to take. A conversion slipped
        # in beside a column fix would settle it silently and permanently.
        #
        # **What contains it today:** nothing routes ISUS through this
        # adapter. `breadth_replay_adapter.py` reads the file with its own
        # `csv.DictReader` (:113-122) and `scripts/s023_backtest.py` uses
        # that, so the pence stay inside a path that already expects them.
        # The exposure is created by this act and is real; it is bounded by
        # having no caller, which is a fact about today and not a guarantee.
        required = {"open", "high", "low", "close", "volume"}
        emitted = total = 0
        for row in _iter_rows(self.data_path):
            missing = required - set(row)
            # THE MOMENT-KEY LIMB IS UNREACHABLE TODAY, AND IS KEPT ANYWAY.
            # Measured 2026-08-18: a file naming no moment is refused in
            # `__init__` by `read_timestamps` inside `load_and_verify`, with
            # `ProvenanceMalformed`, before this loop runs at all — earlier
            # and cleaner than a refusal here. What remains reachable is a
            # missing OHLCV column, which is what the widened `required`
            # still catches and what its own test exercises.
            #
            # Kept on the estate's stated precedent for exactly this shape:
            # *"an unreached branch that would raise the moment it IS reached
            # is a trap"* (`apex_harness.py`, the NOT_APPLICABLE branch). If
            # a future path constructs an adapter without the provenance
            # check, this refuses rather than emitting a bar with no moment.
            if missing or not (_MOMENT_KEYS & set(row)):
                if not (_MOMENT_KEYS & set(row)):
                    missing = missing | {"ts` or `date"}
                raise RuntimeError(
                    f"{self.data_path.suffix.lstrip('.').upper() or 'file'} "
                    f"missing required columns: {sorted(missing)}. "
                    f"Found columns: {sorted(row)}")

            symbol = row.get("symbol") or self.symbol
            venue = row.get("venue") or self.venue

            close = float(row["close"])

            total += 1
            if emitted >= self.provenance.trusted_bars:
                # Beyond the trusted prefix. Counted, then dropped.
                continue
            emitted += 1

            yield ReplayMarketEvent(
                symbol=symbol,
                venue=venue,
                # THE ONE FORMAT MISMATCH, AND IT IS NOT REIMPLEMENTED HERE.
                # CSV carries epoch seconds; JSONL carries ISO-8601. The
                # coercion — with its naive-datetime refusal — already exists
                # in `series/provenance.py` and is REUSED. A second ISO->epoch
                # conversion would be R-002's shape in the timestamp layer:
                # two implementations of one fact, free to drift.
                #
                # `_moment_of` mirrors `read_timestamps`' precedence exactly
                # (`provenance.py:574-582`): `ts` wins, `date` is the
                # fallback. Two readers of one file MUST agree on which field
                # names the moment, or the spacing check verifies a series the
                # replay does not emit. `_timestamp_seconds` already handles
                # a bare `2015-01-02` — verified, 1420156800.0 — so nothing
                # about the conversion is extended here.
                ts=_timestamp_seconds(_moment_of(row), self.data_path),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=close,
                volume=float(row["volume"]),
                price=close,
            )

        self.exclusion = TailExclusion(
            series_id=self.provenance.series_id,
            bars_present=total, bars_trusted=emitted,
            reason="declared incomplete by the series' own sidecar (R-TB-4)")