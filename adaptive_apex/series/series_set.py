"""N series, each keyed by its own verified resolution.

R-TB-2 (ratified Hussain, 2026-08-14):

    Feature building, data loading, and provenance are shaped to accommodate
    N timeframes from the outset; adding a resolution is registering another
    series with its own sidecar and spacing check, never a rewrite. [...] The
    foundation is populated with the series that honestly exist today: where a
    timeframe's series is absent, its features are simply not built — not
    defaulted, not fabricated, not inferred from another resolution.

**ADDING A RESOLUTION IS ONE MORE PATH IN A LIST.** `SeriesSet.from_paths()`
takes file paths; each brings its own sidecar, its own cross-check, and its
own key. Nothing here enumerates permitted resolutions, and nothing here has
to change to admit one.

WHAT IT DOES WHEN ASKED FOR A RESOLUTION IT WAS NOT GIVEN
----------------------------------------------------------
It raises `ResolutionAbsent`, naming what was asked for and listing what is
registered. **No default and no nearest match** — asking for `1h` does not
quietly receive `4h`, exactly as `CostRegistry.resolve` will not return the
nearest schedule. A caller that needs a resolution nobody loaded has found a
data-acquisition item, and a manufactured number would hide it.

This resolves the h4 question as a consequence, and the resolution is the
ruling's: **h4 is not "optional"** — it is one of N timeframes, present when
its series is.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional, Sequence

from adaptive_apex.contracts.resolution import ResolutionAbsent
from adaptive_apex.series.provenance import (
    SeriesProvenance,
    SpacingVerification,
    load_and_verify,
)

__all__ = ["ResolutionAbsent", "ResolutionAlreadyRegistered",
           "InstrumentMismatch", "RegisteredSeries", "SeriesSet"]


class ResolutionAlreadyRegistered(ValueError):
    """Two series claim one resolution — which would silently win is the bug."""


class InstrumentMismatch(ValueError):
    """Two INSTRUMENTS in one set. Two instruments are two sets.

    THE DEFECT THIS CLOSES (2026-08-18)
    ------------------------------------
    `register` keyed on resolution alone and never read `prov.symbol`, so a
    second instrument bringing a FREE resolution joined with no error:

        SeriesSet.from_paths([BTCUSDT_BINANCE_4h, ETH_USD_BINANCE_1d])

    registered cleanly and the aligned replay emitted ONE event stamped
    `BTC-USD` carrying ETH's daily close of 1196.13 beside BTC's 4h close of
    16533.04 — a 14x price gap inside one event, and it passed the integrity
    gate because the resolutions looked complete.

    **The colliding case always refused, which is why this went unseen.** A
    second instrument at a resolution ALREADY HELD raised
    `ResolutionAlreadyRegistered`, and a test asserted exactly that and passed
    — while claiming a resolution key cannot carry an instrument. It only ever
    exercised the collision. The free-resolution case is the gap.

    RAISED AFTER `ResolutionAlreadyRegistered`, DELIBERATELY
    --------------------------------------------------------
    Resolution is checked first, and the ordering was ruled rather than
    assumed. Checking symbol first would change which exception two EXISTING
    checks observe — `test_a_second_instrument_cannot_join_one_resolution_
    keyed_set` and `test_two_series_cannot_claim_one_resolution`, both of
    which are cross-symbol (BTC/ETH and ISUS/SP500-BREADTH). Resolution-first
    closes the gap while moving neither, so this act carries **no R3
    departure**.

    **The accepted cost, stated once:** a cross-instrument attempt that ALSO
    collides on resolution is reported as a slot collision rather than an
    identity mismatch. The refusal is correct; only its reason is the less
    precise of the two.
    """


@dataclass(frozen=True)
class RegisteredSeries:
    """One series, its declaration, and the check that passed."""

    path: Path
    provenance: SeriesProvenance
    verification: SpacingVerification

    @property
    def resolution(self) -> str:
        return self.provenance.resolution

    @property
    def field_suffix(self) -> str:
        return self.provenance.field_suffix


class SeriesSet:
    """The N-timeframe foundation. Populated today with what exists."""

    def __init__(self):
        self._by_resolution: dict[str, RegisteredSeries] = {}

    # ── registration is configuration ────────────────────────────────────

    def register(self, data_path,
                 timestamps: Optional[Iterable[float]] = None
                 ) -> RegisteredSeries:
        """Load the sidecar, run the cross-check, key by verified resolution.

        Every refusal path in `provenance` fires here — an absent sidecar, a
        malformed one, a declaration the data contradicts. **A series only
        enters the set having stated its resolution and been checked.**
        """
        path = Path(data_path)
        prov, verification = load_and_verify(path, timestamps)
        existing = self._by_resolution.get(prov.resolution)
        if existing is not None:
            raise ResolutionAlreadyRegistered(
                f"resolution {prov.resolution!r} is already held by "
                f"{existing.path}; {path} claims it too. Two series at one "
                "resolution means one silently wins, which is the shape of "
                "the fabrication this foundation replaces.")

        # ONE SET, ONE INSTRUMENT. Read from the sidecar, never stored twice:
        # `prov.symbol` is the single authority for what instrument a series
        # is, and this compares against a symbol already in the set rather
        # than keeping a field of its own (R-002).
        held = self._first_symbol()
        if held is not None and prov.symbol != held:
            raise InstrumentMismatch(
                f"this set holds {held!r}; {path} declares {prov.symbol!r}. "
                "Two instruments are two sets. Registering both would key "
                f"{prov.symbol!r} under resolution {prov.resolution!r} beside "
                f"{held!r} at another, and every downstream event carries ONE "
                "symbol — so one instrument's bars would be stamped with the "
                "other's name and nothing further down could tell.")

        series = RegisteredSeries(path=path, provenance=prov,
                                  verification=verification)
        self._by_resolution[prov.resolution] = series
        return series

    def _first_symbol(self):
        """The instrument this set already holds, or `None` when empty.

        Derived on each call rather than cached in a field. A cached symbol
        would be a second place the set's instrument is written down, and the
        two could then disagree — which is the defect one level up from the
        one this guard closes.
        """
        for series in self._by_resolution.values():
            return series.provenance.symbol
        return None

    @property
    def symbol(self):
        """The set's instrument. `None` while empty.

        Safe to read as a single value BECAUSE `register` refuses a second
        instrument; before that guard existed this property could not have
        been written honestly.
        """
        return self._first_symbol()

    @classmethod
    def from_paths(cls, paths: Iterable) -> "SeriesSet":
        """THE CONFIGURATION SURFACE. A second resolution is a second path."""
        s = cls()
        for p in paths:
            s.register(p)
        return s

    # ── reading ──────────────────────────────────────────────────────────

    def resolutions(self) -> tuple[str, ...]:
        return tuple(sorted(self._by_resolution))

    def field_suffixes(self) -> tuple[str, ...]:
        return tuple(self._by_resolution[r].field_suffix
                     for r in self.resolutions())

    def __contains__(self, resolution: str) -> bool:
        return resolution in self._by_resolution

    def __len__(self) -> int:
        return len(self._by_resolution)

    def __iter__(self):
        return iter(self._by_resolution[r] for r in self.resolutions())

    def __getitem__(self, resolution: str) -> RegisteredSeries:
        try:
            return self._by_resolution[resolution]
        except KeyError:
            raise ResolutionAbsent(resolution, self.resolutions(),
                                   "in this series set") from None
