r"""How much data does this synced instrument actually have?

`M14-32c` (register G02). The pin: **"a synced row without a data profile
is REFUSED, not defaulted."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** the profile. Measured 2026-09-26 over
`config/instrument_universe_synced.yaml`:

      1,256   synced rows
          0   carrying `bars`, `first`, `last` or `fetched_on`
      1,107   provenance sidecars on disk
      1,055   synced rows with a sidecar to read — **84%**
        201   with none

**Not one synced row carries a data profile**, so nothing downstream can
tell a 9,000-bar series from a 40-bar one, and every depth check either
re-reads the cache itself or assumes.

**What the system does today in its absence:** the row is silent, so a
consumer defaults. A defaulted depth is the worst kind of wrong here —
a strategy whose declared floor is 504 bars, handed a 40-bar series
presented as adequate, computes indicators on noise and nothing says so.

THE REFUSAL IS THE POINT, NOT THE ENRICHMENT
==============================================
Attaching the profile is the easy half and 84% of rows can have one. **The
row's pin is about the other 201.** A row with no sidecar must be REFUSED
— returned as `PROFILE_ABSENT` with the reason — rather than given zeros,
because zero bars and unknown bars are different facts and only one of
them is a reason to drop an instrument.

**Nothing here writes the universe file.** It reads the sidecars and
returns enriched rows; persisting them is a separate act, and the
universe file is configuration.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

PROFILE_PRESENT = "PROFILE_PRESENT"
PROFILE_ABSENT = "PROFILE_ABSENT"
PROFILE_MALFORMED = "PROFILE_MALFORMED"
STATES = (PROFILE_PRESENT, PROFILE_ABSENT, PROFILE_MALFORMED)

#: The four fields a profile is. Fewer than all four is not a profile:
#: a bar count with no window cannot say whether the bars are recent, and
#: a window with no count cannot say whether it is dense.
PROFILE_FIELDS = ("bars", "first", "last", "fetched_on")


class ProfileRefused(ValueError):
    """A synced row was used without a data profile."""


@dataclass(frozen=True)
class Profile:
    symbol: str
    state: str
    bars: Optional[int]
    first: Optional[str]
    last: Optional[str]
    fetched_on: Optional[str]
    reason: str

    @property
    def usable(self) -> bool:
        return self.state == PROFILE_PRESENT

    def as_row(self) -> Dict[str, object]:
        """The fields to merge onto a synced row. **Empty when absent** —
        never zeros, because a defaulted depth is what this refuses."""
        if not self.usable:
            return {"data_profile": self.state,
                    "data_profile_reason": self.reason}
        return {"bars": self.bars, "first": self.first, "last": self.last,
                "fetched_on": self.fetched_on,
                "data_profile": PROFILE_PRESENT}


def load_sidecars(cache_dir: str = "data/cache") -> Dict[str, dict]:
    """symbol -> its newest-fetched provenance sidecar.

    Newest by `fetched_on`, because a symbol has one sidecar per interval
    and the question here is what the estate holds, not what one interval
    holds.
    """
    out: Dict[str, dict] = {}
    root = Path(cache_dir)
    if not root.is_dir():
        return out
    for path in sorted(root.rglob("*.provenance.json")):
        try:
            side = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        symbol = str(side.get("symbol") or "")
        if not symbol:
            continue
        seen = out.get(symbol)
        if seen is None or str(side.get("fetched_on") or "") > str(
                seen.get("fetched_on") or ""):
            out[symbol] = side
    return out


def profile_for(symbol: str, sidecars: Dict[str, dict]) -> Profile:
    """The profile, or a REFUSAL naming which of the four is missing."""
    side = sidecars.get(str(symbol))
    if side is None:
        return Profile(symbol, PROFILE_ABSENT, None, None, None, None,
                       "no provenance sidecar for this symbol — the "
                       "estate holds no cached series to profile")
    missing = [f for f in PROFILE_FIELDS if side.get(f) in (None, "")]
    if missing:
        return Profile(
            symbol, PROFILE_MALFORMED, None, None, None, None,
            f"sidecar is missing {missing} — a bar count with no window "
            "cannot say whether the bars are recent, and a window with no "
            "count cannot say whether it is dense")
    try:
        bars = int(side["bars"])
    except (TypeError, ValueError):
        return Profile(symbol, PROFILE_MALFORMED, None, None, None, None,
                       f"sidecar bars={side.get('bars')!r} is not a count")
    return Profile(symbol, PROFILE_PRESENT, bars, str(side["first"]),
                   str(side["last"]), str(side["fetched_on"]),
                   "profile read from the provenance sidecar")


def enrich(rows: Iterable[dict], sidecars: Dict[str, dict]) -> List[dict]:
    """Synced rows with their profile attached. **Reads; never writes.**

    A row whose profile is absent gets the STATE and the reason, not
    zeros. The universe file is configuration and persisting is a
    separate act.
    """
    out = []
    for row in rows:
        fresh = dict(row)
        fresh.update(profile_for(str(row.get("symbol", "")),
                                 sidecars).as_row())
        out.append(fresh)
    return out


def require_profile(row: dict) -> Tuple[int, str, str]:
    """`(bars, first, last)` for a consumer, or a REFUSAL.

    **This is the pin.** A consumer that needs depth calls this, and a row
    without a profile stops here rather than being handed a default it
    cannot tell from a measurement.
    """
    state = row.get("data_profile")
    if state != PROFILE_PRESENT:
        raise ProfileRefused(
            f"{row.get('symbol')!r} has no data profile "
            f"({state or 'never enriched'}): "
            f"{row.get('data_profile_reason', 'not enriched at all')}. "
            "REFUSED rather than defaulted — zero bars and unknown bars "
            "are different facts and only one is a reason to drop an "
            "instrument")
    return int(row["bars"]), str(row["first"]), str(row["last"])


def coverage(rows: Sequence[dict]) -> Dict[str, int]:
    counts = {s: 0 for s in STATES}
    for row in rows:
        counts[str(row.get("data_profile", PROFILE_ABSENT))] = counts.get(
            str(row.get("data_profile", PROFILE_ABSENT)), 0) + 1
    return counts


def profile_line(counts: Dict[str, int]) -> str:
    total = sum(counts.values())
    body = ", ".join(f"{s} {counts.get(s, 0)}" for s in STATES
                     if counts.get(s))
    return (f"DATA PROFILE (M14-32c): {body} of {total} synced row(s). A "
            "row without one is REFUSED at the point a consumer needs "
            "depth, never handed a default it cannot tell from a "
            "measurement.")
