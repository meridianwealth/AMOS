"""
Point-in-time adjusted-close reconstruction.

No vendor endpoint answers "what would the adjusted series have shown as of
a past date" — `adjusted_close` as returned by any vendor is computed
retroactively using every split/dividend known *today*. This module
recomputes the adjustment from raw components (raw `close` +
`CorporateAction`s), using only actions knowable as of a given date, so a
simulated historical decision point never sees a later split or dividend
baked into its price series.

See docs/data-vendor-adapter-design.md for why this lives as a layer above
`MarketDataAdapter.fetch_ohlcv` rather than as an `as_of` parameter on the
fetch itself.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date

from .base import CanonicalBar, CorporateAction


def reconstruct(
    symbol: str,
    as_of: date,
    bars: list[CanonicalBar],
    actions: list[CorporateAction],
) -> list[CanonicalBar]:
    """Return `bars` for `symbol` with `adjusted_close` recomputed using only
    corporate actions with `ex_date <= as_of` — the actions that were
    actually knowable at that simulated decision point.

    A split or dividend with `ex_date > as_of` is excluded entirely: it had
    not happened yet as of `as_of`, so it must not affect any bar's
    reconstructed price, no matter how long ago that bar's own date is.
    """
    applicable = sorted(
        (a for a in actions if a.symbol == symbol and a.ex_date <= as_of),
        key=lambda a: a.ex_date,
    )
    relevant_bars = sorted(
        (b for b in bars if b.symbol == symbol and b.date <= as_of),
        key=lambda b: b.date,
    )

    result = []
    for bar in relevant_bars:
        factor = 1.0
        for action in applicable:
            if action.ex_date <= bar.date:
                # Already reflected in this bar's own raw (unadjusted) close —
                # the bar traded at that price on that date regardless of
                # what happens to shares afterward.
                continue
            if action.action_type == "split":
                factor /= action.split_factor
            elif action.action_type == "dividend":
                if bar.close:
                    factor *= 1 - (action.dividend_amount / bar.close)
        result.append(replace(bar, adjusted_close=bar.close * factor))

    return result
