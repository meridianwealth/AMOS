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
           "RegisteredSeries", "SeriesSet"]


class ResolutionAlreadyRegistered(ValueError):
    """Two series claim one resolution — which would silently win is the bug."""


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
        series = RegisteredSeries(path=path, provenance=prov,
                                  verification=verification)
        self._by_resolution[prov.resolution] = series
        return series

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
