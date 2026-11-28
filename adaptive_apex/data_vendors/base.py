"""
Canonical market-data adapter interface — the contract any data-vendor
adapter implements. See docs/data-vendor-adapter-design.md for the full
design rationale, in particular why `fetch_ohlcv` has no `as_of` while
`fetch_delisted_universe` does, and why point-in-time adjusted-close
reconstruction is a separate layer (`pit_reconstructor.py`) rather than a
parameter on this interface.

Downstream consumers (RuntimePipeline, CostModel, the backtester) read
`CanonicalBar`/`DelistedSecurity` only — nothing here should ever need a
caller to branch on which vendor produced a row. `source_vendor` is
metadata, kept for provenance, not for downstream dispatch.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from typing import Literal, Optional


@dataclass(frozen=True)
class CanonicalBar:
    symbol: str
    date: date
    open: float
    high: float
    low: float
    close: float
    adjusted_close: float
    volume: float
    source_vendor: str
    #: The bar's own interval, as the vendor was asked for it — "d", "1h", "5m".
    #: Added 2026-08-13. It was a literal in the request and was dropped eleven
    #: lines later at construction, so a bar could not state its own resolution
    #: and every consumer had to assume one. §35's OBJ-OBS cannot be built by a
    #: source that cannot state its resolution; this is what lets this one.
    #:
    #: Defaulted to "d" so every existing construction site is unchanged: the
    #: adapter has only ever requested daily bars, so the default records what
    #: was already true rather than asserting something new.
    interval: str = "d"


@dataclass(frozen=True)
class CorporateAction:
    """A single split or dividend event, dated by its ex-date.

    The raw input point-in-time adjusted-close reconstruction needs —
    without this, canonical storage would only ever hold the vendor's
    already-fully-retroactive `adjusted_close`, and reconstructing "what was
    knowable as of date X" would be structurally impossible.
    """
    symbol: str
    ex_date: date
    action_type: Literal["split", "dividend"]
    split_factor: Optional[float]      # e.g. 4.0 for a 4-for-1 split; None for dividends
    dividend_amount: Optional[float]   # cash amount; None for splits
    source_vendor: str

    def __post_init__(self):
        if self.action_type == "split" and self.split_factor is None:
            raise ValueError(f"{self.symbol}: split action with no split_factor")
        if self.action_type == "dividend" and self.dividend_amount is None:
            raise ValueError(f"{self.symbol}: dividend action with no dividend_amount")


@dataclass(frozen=True)
class DelistedSecurity:
    symbol: str
    name: str
    delisted_date: date
    last_price_date: date
    source_vendor: str


@dataclass(frozen=True)
class ListedInstrument:
    """One tradeable instrument as the venue itself lists it.

    The complement of `DelistedSecurity`: what is listed NOW, not what left.
    Deliberately a thin mapping of the vendor's own row — `Code`, `Name`,
    `Country`, `Exchange`, `Currency`, `Type`, `Isin` — because the moment
    this type starts interpreting (deriving an asset class, guessing whether
    two share classes are one fund) it becomes a second opinion about the
    venue's own listing, which is the drift R-002 names.

    `isin` is Optional because the vendor genuinely omits it on some rows;
    None means "the venue did not state one", never "there isn't one".
    """
    symbol: str
    name: str
    country: str
    exchange: str
    currency: str
    instrument_type: str
    isin: Optional[str]
    source_vendor: str


@dataclass(frozen=True)
class SymbolResolution:
    query: str
    resolved_symbol: Optional[str]
    exchange: Optional[str]
    is_delisted: bool


@dataclass(frozen=True)
class VendorCapabilities:
    """Machine-checkable capability declaration. Declared, not inferred —
    an unstated assumption about what a vendor supports is exactly what
    causes undefined behavior when the next vendor doesn't match."""
    full_backfill: bool
    incremental_refresh: bool
    delisted_lookup: bool
    point_in_time_constituents: bool
    fundamentals: bool


class MarketDataAdapter(ABC):
    capabilities: VendorCapabilities

    @abstractmethod
    def fetch_ohlcv(self, symbol: str, start: date, end: date,
                    interval: str = "d") -> list[CanonicalBar]:
        """Raw fetch over a fixed historical range. No `as_of` — see design doc.

        `interval` added 2026-08-13, DEFAULTED so no existing caller changes.

        The signature could not express an interval, which made every adapter
        implementing it permanently daily-only AND UNDISCOVERABLY SO: a caller
        reading the signature could not tell whether daily was a choice or a
        limit, and an adapter that wanted to offer 4h bars had nowhere to say
        so. A defaulted parameter is the minimal fix — it makes the interval
        expressible and the daily default explicit, without touching a single
        call site.
        """
        raise NotImplementedError

    @abstractmethod
    def fetch_corporate_actions(
        self, symbol: str, start: date, end: date
    ) -> list[CorporateAction]:
        raise NotImplementedError

    @abstractmethod
    def fetch_delisted_universe(self, as_of: date) -> list[DelistedSecurity]:
        raise NotImplementedError

    @abstractmethod
    def resolve_symbol(self, query: str) -> SymbolResolution:
        raise NotImplementedError

    @abstractmethod
    def smoke_test(self) -> None:
        """Fast, cheap connectivity+auth check. Raises on failure; no
        return value carries meaning — a dead connection or bad key must
        surface immediately, not partway through a real backtest."""
        raise NotImplementedError
