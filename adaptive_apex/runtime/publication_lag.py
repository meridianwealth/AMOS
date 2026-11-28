"""How long after a bar CLOSES its data source publishes it — measured, never assumed.

F131 / CL-521, R-CL521-1 clause (ii) (ledger addendum 1063): a bar module is
DUE at its holder's bar close PLUS THE MEASURED PUBLICATION LAG of its source.
Nothing in the estate measured that lag; the declared delay bound
(`fill_convention.DELAY_BOUNDS`) names only the poll and the accept-to-fill.

THE MEASUREMENT. A source is polled; a CLOSED bar is first seen at some poll.
Its observed lag is `first_seen_at - bar_close`. The bar appeared somewhere in
the interval since the previous poll, so the observed lag overstates the true
lag by at most one poll interval and never understates it. A bar already
present at the first poll of a run is NOT an observation (its first appearance
was before we looked) and is dropped, never read as a lag of zero.

THE SUMMARY. Per source, the distribution-free 95% upper bound on the p90 of
the observed lags (`execution_delay.quantile_upper_bound`, the statistic the
ratified FAST claim already uses). Too few observations reads UNMEASURED with
the count, never zero (R4 clause (c): absence of a measurement places no bound
on the value). The newest row of a source that returns its in-progress bar is
excluded by the CALLER, which knows the source (Kraken and Binance return the
open candle last; CL-83).

DETERMINISM: no clock is read; every instant is a parameter.
Research: `research/R-F131-bar-scheduler.md`. Gate: `scripts/mc_f131_bar_scheduler.py`.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.runtime.execution_delay import (
    CONFIDENCE, quantile_upper_bound, upper_bound_rank)

VERSION = "publication-lag-1"

#: The quantile the bound is on: the same p90 the delay record uses.
LAG_QUANTILE = 0.90

MEASURED = "MEASURED"
UNMEASURED = "UNMEASURED"


class PublicationLagMisuse(ValueError):
    """A sighting or a summary request that cannot be read honestly."""


@dataclass(frozen=True)
class Sighting:
    """One poll of one source: when it was asked, and the close instants of
    the CLOSED bars it returned (the caller has dropped an in-progress bar)."""
    source: str
    symbol: str
    interval: str
    polled_at: _dt.datetime
    closes: Tuple[_dt.datetime, ...]


@dataclass(frozen=True)
class LagSummary:
    source: str
    state: str
    n: int
    p90_upper_s: Optional[float]
    resolution_s: Optional[float]
    basis: str
    #: the observed median lag: where the scheduler FIRST asks for a bar
    #: (amendment 2 of the gate, research note section 6); the bound above is
    #: where it stops asking
    p50_s: Optional[float] = None

    def as_dict(self) -> dict:
        return {"source": self.source, "state": self.state, "n": self.n,
                "p90_upper_s": self.p90_upper_s, "p50_s": self.p50_s,
                "resolution_s": self.resolution_s, "basis": self.basis}


def _aware(t: _dt.datetime) -> _dt.datetime:
    if t.tzinfo is None:
        raise PublicationLagMisuse(f"naive instant {t!r}: every instant is UTC-aware")
    return t


def observed_lags(sightings: Iterable[Sighting]) -> Dict[str, List[float]]:
    """Per source, the observed lag in seconds of every bar whose FIRST
    appearance fell between two polls of one (source, symbol, interval).
    A bar present at the first poll is not an observation."""
    by_key: Dict[Tuple[str, str, str], List[Sighting]] = {}
    for s in sightings:
        _aware(s.polled_at)
        by_key.setdefault((s.source, s.symbol, s.interval), []).append(s)
    out: Dict[str, List[float]] = {}
    for (source, _sym, _iv), rows in by_key.items():
        rows.sort(key=lambda r: r.polled_at)
        seen = set(rows[0].closes)
        for r in rows[1:]:
            for c in r.closes:
                if c in seen:
                    continue
                seen.add(_aware(c))
                if c > r.polled_at:
                    raise PublicationLagMisuse(
                        f"{source}: a bar closing {c.isoformat()} returned as "
                        f"closed at {r.polled_at.isoformat()}; drop the "
                        f"in-progress bar before recording")
                out.setdefault(source, []).append(
                    (r.polled_at - c).total_seconds())
    return out


def poll_resolution_s(sightings: Iterable[Sighting]) -> Dict[str, float]:
    """Per source, the LARGEST gap between consecutive polls of one series:
    the most by which an observed lag can overstate the true one."""
    by_key: Dict[Tuple[str, str, str], List[_dt.datetime]] = {}
    for s in sightings:
        by_key.setdefault((s.source, s.symbol, s.interval), []).append(s.polled_at)
    out: Dict[str, float] = {}
    for (source, _s, _i), ts in by_key.items():
        ts.sort()
        gaps = [(b - a).total_seconds() for a, b in zip(ts, ts[1:])]
        if gaps:
            out[source] = max(out.get(source, 0.0), max(gaps))
    return out


def min_observations(q: float = LAG_QUANTILE, confidence: float = CONFIDENCE) -> int:
    """The fewest observations for which any order statistic bounds the
    q-quantile at `confidence` (29 for the p90 at 95%)."""
    n = 1
    while upper_bound_rank(n, q, confidence) is None:
        n += 1
    return n


def summarise(sightings: Sequence[Sighting]) -> Dict[str, LagSummary]:
    """Per source: MEASURED with the 95% upper bound on the p90 observed lag,
    or UNMEASURED with the count. The observed lag already overstates the true
    lag (it is read at the poll after the appearance), so the bound is an
    upper bound on the true p90 with no further addition; the poll resolution
    is reported beside it so a reader can see how coarse the observation was."""
    lags = observed_lags(sightings)
    res = poll_resolution_s(sightings)
    sources = sorted({s.source for s in sightings})
    out: Dict[str, LagSummary] = {}
    need = min_observations()
    for src in sources:
        xs = lags.get(src, [])
        up = quantile_upper_bound(xs, LAG_QUANTILE) if xs else None
        if up is None:
            out[src] = LagSummary(src, UNMEASURED, len(xs), None, res.get(src),
                                  f"{len(xs)} first sightings, {need} needed for a "
                                  f"95% bound on the p90")
            continue
        med = sorted(xs)[(len(xs) - 1) // 2]
        out[src] = LagSummary(src, MEASURED, len(xs), max(0.0, float(up)),
                              res.get(src),
                              f"95% upper bound on the p90 of {len(xs)} observed "
                              f"close-to-first-sight lags; each read at the poll "
                              f"after the bar appeared (resolution "
                              f"{res.get(src, 0.0):.0f} s), so never below the true lag",
                              p50_s=max(0.0, float(med)))
    return out


def summary_from_record(record: Optional[Mapping], source: str) -> Optional[LagSummary]:
    """A stored summary row back into a LagSummary, or None."""
    if not isinstance(record, Mapping):
        return None
    row = (record.get("sources") or {}).get(source)
    if not isinstance(row, Mapping):
        return None
    return LagSummary(source, str(row.get("state") or UNMEASURED),
                      int(row.get("n") or 0), row.get("p90_upper_s"),
                      row.get("resolution_s"), str(row.get("basis") or ""),
                      row.get("p50_s"))
