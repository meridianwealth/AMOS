from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Optional

AssetClass = Literal["crypto", "fx", "equity", "commodity"]


@dataclass(frozen=True)
class UniverseEntry:
    symbol: str
    asset_class: AssetClass
    sharia_approved: bool
    spot_only: bool = True
    swap_free_required: bool = False
    purification_required: bool = False
    notes: str = ""


@dataclass(frozen=True)
class InstrumentSpec:
    symbol: str
    asset_class: AssetClass
    instrument_type: str
    venue: str
    sharia_approved: bool
    spot_only: bool = True
    uses_leverage: bool = False
    swap_free: bool = False
    purification_required: bool = False
    notes: Optional[str] = None