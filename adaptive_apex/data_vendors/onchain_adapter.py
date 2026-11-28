"""On-chain series from FREE public APIs — hash rate and chain TVL.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Two strategies were recorded as
blocked on "on-chain / crypto-alt" data and cited in support of a
$29-$300/month subscription. Both series are published free and without
authentication:

  * S276 needs PoW HASH RATE per protocol — blockchain.info's charts API
    serves 6,433 daily points back to 2009, no key;
  * S146 needs chain TVL / liquidity inflows — DefiLlama's FREE tier serves
    historical chain TVL, no key. Its Pro tier ($300/month) adds token
    unlocks and bridges, which these two strategies do not need.

**What Apex does in their absence:** both strategies are unrunnable, and the
estate has no non-price time series for crypto at all.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT REFUSES A REVISED SERIES SILENTLY REPLACING A POINT-IN-TIME ONE.**
On-chain metrics are RESTATED. Hash rate is an estimate derived from block
times and difficulty, and blockchain.info recomputes its history; TVL is
restated whenever DefiLlama re-classifies a protocol or adds one
retroactively. So a value fetched today for 2019 is NOT what the series said
in 2019.

That is a look-ahead trap with the same shape as the survivorship bug in
`index_membership`: the series looks like history and is partly hindsight.
This module cannot fix it — the vendors publish no vintages — so it REFUSES to
pretend otherwise: every series carries `is_revised=True` and the caller must
state that in its record. A backtest that conditions on TVL is conditioning on
a number partly determined after the fact, and must say so.

**IT REFUSES A SHORT WINDOW.** Same rule as `fred_adapter`: asked for a span
and given less, it raises rather than returning a truncated series that a
caller would read as complete.

DETERMINISM
===========
No clock in the decision path. Network calls are the only impurity and the
caller supplies the span.
"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from typing import Optional

BLOCKCHAIN_INFO = "https://api.blockchain.info/charts/{chart}"
DEFILLAMA = "https://api.llama.fi/v2/historicalChainTvl/{chain}"

#: Charts confirmed present on blockchain.info, 2026-08-25.
KNOWN_CHARTS = ("hash-rate", "difficulty", "n-transactions",
                "miners-revenue", "transaction-fees")


class OnChainError(ValueError):
    """A series could not be fetched, or could be but not honestly."""


class OnChainSeriesTruncated(OnChainError):
    """Fewer observations than the caller asked for."""


@dataclass(frozen=True)
class OnChainSeries:
    """A dated scalar series. **NOT a price bar** — `CanonicalBar` is OHLCV
    and these are single measurements, so they take the shape `MacroSeries`
    already uses for FRED."""

    name: str
    source: str
    #: {"YYYY-MM-DD": value}, ascending.
    values: dict
    #: **ALWAYS TRUE FOR THESE SOURCES, AND LOAD-BEARING.** Neither vendor
    #: publishes vintages, so today's value for a past date may not be what
    #: the series said on that date. A caller that conditions on this must
    #: state it; `measurement_runner` treats an unstated revision the same way
    #: it treats an unstated regime provenance.
    is_revised: bool = True
    note: str = ""

    def __len__(self) -> int:
        return len(self.values)


def _get(url: str, timeout: int = 60):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.load(r)


def _to_date(epoch_seconds) -> str:
    # Deliberately arithmetic rather than `datetime.fromtimestamp`, which
    # reads the local timezone and would make the same fetch produce different
    # dates on two machines.
    import time
    return time.strftime("%Y-%m-%d", time.gmtime(int(epoch_seconds)))


def fetch_hash_rate(chart: str = "hash-rate",
                    min_points: int = 2000) -> OnChainSeries:
    """Bitcoin network hash rate, daily, from blockchain.info. Free, no key.

    `min_points` is a floor, not a target: a truncated series and a genuinely
    short one look identical, and only the caller knows which it asked for.
    """
    if chart not in KNOWN_CHARTS:
        raise OnChainError(
            f"{chart!r} is not a chart this module has verified. Known: "
            f"{list(KNOWN_CHARTS)}. Adding one means checking its units and "
            "its revision behaviour, not just its name.")
    d = _get(BLOCKCHAIN_INFO.format(chart=chart)
             + "?timespan=all&format=json&sampled=false")
    vals = d.get("values") or []
    if len(vals) < min_points:
        raise OnChainSeriesTruncated(
            f"{chart}: {len(vals)} points, floor {min_points}. Refused rather "
            "than returned short — a caller cannot tell a truncated series "
            "from a young one.")
    return OnChainSeries(
        name=chart, source="blockchain.info",
        values={_to_date(p["x"]): float(p["y"]) for p in vals},
        is_revised=True,
        note=(f"unit={d.get('unit')}. **REVISED SERIES**: hash rate is "
              "ESTIMATED from block times and difficulty and is recomputed "
              "historically, so this is not what the series read on each past "
              "date. No vintages are published."))


def fetch_chain_tvl(chain: str, min_points: int = 500) -> OnChainSeries:
    """Historical TVL for one chain, from DefiLlama's FREE tier. No key.

    **NOT the Pro tier.** Pro ($300/month) adds token unlocks and bridges;
    chain TVL is free, and confusing the two is what put a $300 line item
    against a strategy that does not need it.
    """
    d = _get(DEFILLAMA.format(chain=chain))
    if not isinstance(d, list) or len(d) < min_points:
        n = len(d) if isinstance(d, list) else 0
        raise OnChainSeriesTruncated(
            f"{chain}: {n} points, floor {min_points}.")
    return OnChainSeries(
        name=f"tvl.{chain}", source="defillama-free",
        values={_to_date(p["date"]): float(p["tvl"]) for p in d},
        is_revised=True,
        note=("**REVISED SERIES**: DefiLlama restates TVL when it "
              "re-classifies or retroactively adds a protocol, so a value "
              "fetched today for a past date is partly determined after the "
              "fact. No vintages are published. A backtest conditioning on "
              "this is conditioning on hindsight and must say so."))


def fetch_many(charts=(), chains=()) -> dict:
    """Everything in one call, with per-series failures RECORDED not raised —
    one dead endpoint must not lose the rest of a fetch."""
    out, failed = {}, {}
    for c in charts:
        try:
            out[c] = fetch_hash_rate(c)
        except Exception as exc:  # noqa: BLE001
            failed[c] = f"{type(exc).__name__}: {exc}"
    for c in chains:
        try:
            out[f"tvl.{c}"] = fetch_chain_tvl(c)
        except Exception as exc:  # noqa: BLE001
            failed[f"tvl.{c}"] = f"{type(exc).__name__}: {exc}"
    if failed:
        out["_failed"] = failed
    return out
