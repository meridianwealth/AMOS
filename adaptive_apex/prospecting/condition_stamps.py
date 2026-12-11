"""P-R38 condition stamps — priors and routing hints on every targeting
row; NEVER gates. A stamp used as a filter anywhere is a defect.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The spawner picks family x bar
blind: the table says WHICH instruments, but nothing says what conditions
they are in — volatility regime, liquidity tier, movement, timeframe
suitability. What the system does in its absence: R-CL-30 has no input
and every spawn prior is uniform ignorance.

THE FIVE RULED FIELDS (spec amendment, verbatim intent):
* vol_regime_label — FILTERED (trailing data only), never revised
  backward: the trailing-252d volatility tertile of the instrument's own
  history (low/mid/high), a label about the instrument's PRESENT.
* liquidity_tier — Amihud + volume, VETTED VENUES ONLY (EODHD OHLCV /
  Binance public are the estate's vetted feeds): quartile of Amihud
  illiquidity across the day's measured universe, tier1 = most liquid;
  unmeasured where no vetted volume exists.
* movement — ATR/range as share of price: the median daily true-range
  share (falls back to |log return| median where OHLC is absent, gap
  named).
* spread_tier — no quote data at L0: UNMEASURED, declared, until a quote
  source exists.
* timeframe_labels — P-R34's labels per ruled bar size.

NEVER GATES, STRUCTURALLY: stamps live in their own field on the row;
the ranking, screening and admission paths take no stamp argument (the
mutation pin in the tests strips stamps and asserts identical tables),
and the judge has no import path to them (mechanical pin).

DETERMINISM: pure functions of supplied readings; dates supplied.
"""

from __future__ import annotations

from typing import Mapping, Optional, Sequence, Tuple

from adaptive_apex.prospecting.sentinel import SentinelReading
from adaptive_apex.prospecting.timeframe_labels import (
    INTRADAY_BARS,
    UNMEASURED as UNMEASURED_LABEL,
    raw_label,
    standing_from_history,
)

UNMEASURED = "unmeasured"


def _tertile(value: float, all_values: Sequence[float]) -> str:
    xs = sorted(all_values)
    if len(xs) < 3:
        return UNMEASURED
    lo, hi = xs[len(xs) // 3], xs[2 * len(xs) // 3]
    return "low" if value <= lo else ("high" if value >= hi else "mid")


def _quartile_tier(value: float, all_values: Sequence[float]) -> str:
    xs = sorted(all_values)
    if len(xs) < 4:
        return UNMEASURED
    rank = sum(1 for x in xs if x < value) / len(xs)
    return f"tier{min(4, int(rank * 4) + 1)}"


def stamps_for(reading: SentinelReading, *,
               universe_vols: Sequence[float],
               universe_amihuds: Sequence[float],
               round_trip_cost: float,
               label_history: Optional[Sequence[Tuple[str, str]]] = None
               ) -> Mapping[str, object]:
    """The P-R38 stamp block for one instrument's daily reading. Reads
    the SAME sentinel outputs the table already carries — no new fetch,
    no new look, zero KC4.

    `label_history` (F327 / CL-1410) is this instrument's recorded 1d RAW
    reads, `(day, raw_label)`, before today (`timeframe_label_history.load`).
    Supplied, the 1d label is the STANDING label under P-R34's 5-day
    hysteresis and today's raw read rides beside it as `raw`; omitted, the
    label is today's raw read and its basis says hysteresis was not
    applied. The four intraday bars are labelled UNMEASURED with their
    basis."""
    vol = reading.daily_vol
    stamps: dict = {
        "vol_regime_label": (_tertile(vol, universe_vols)
                             if vol is not None else UNMEASURED),
        "spread_tier": UNMEASURED + " (no quote data at L0, declared)",
    }
    if reading.amihud_illiquidity is not None:
        stamps["liquidity_tier"] = _quartile_tier(
            reading.amihud_illiquidity, universe_amihuds)
    else:
        stamps["liquidity_tier"] = UNMEASURED + " (no vetted volume)"
    if reading.median_abs_return is not None:
        stamps["movement"] = round(reading.median_abs_return, 6)
        stamps["movement_basis"] = ("median |log return| share; ATR "
                                    "upgrade when OHLC threads to the "
                                    "sentinel (gap named)")
    else:
        stamps["movement"] = UNMEASURED
    raw, why = raw_label(
        median_range_share=reading.median_abs_return,
        round_trip_cost=round_trip_cost,
        vetted_volume=reading.median_dollar_volume is not None)
    if label_history is None:
        # No history supplied: the raw read, said so (never a silent
        # standing label).
        daily = {"label": raw, "raw": raw,
                 "basis": (f"raw read only, hysteresis NOT applied (no "
                           f"label history supplied): {why}")}
    else:
        standing, hwhy, since, flips = standing_from_history(
            list(label_history) + [(reading.computed_on, raw)])
        daily = {"label": standing, "raw": raw,
                 "basis": (f"standing {standing} since {since} ({hwhy}); "
                           f"today's raw read {raw}: {why}"),
                 "standing_since": since, "flips": flips,
                 "days_on_record": len({str(d) for d, _ in label_history}
                                       | {reading.computed_on})}
    labels: dict = {"1d": daily}
    for bar in INTRADAY_BARS:
        labels[bar] = {"label": UNMEASURED_LABEL,
                       "basis": ("no intraday bars at L0 (the sentinel "
                                 "reads daily closes): unmeasured, never "
                                 "guessed (P-R34; CL-24 kept coverage at "
                                 "1d)")}
    stamps["timeframe_labels"] = labels
    stamps["stamped_on"] = reading.computed_on
    stamps["use"] = ("P-R38: priors and routing hints for the spawner "
                     "(R-CL-30); NEVER gates; the judge has no access")
    return stamps
