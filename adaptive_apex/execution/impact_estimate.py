"""Market impact, MEASURED rather than guessed — 2026-09-22 (ledger
addendum 331). Hussain: "im sure theres a way to measure impact as well.
go research thoroughly and come back to me with what you found."

He was right and my "at our sizes it is essentially zero" was an
assertion. Impact is measurable without placing a single order, by four
methods of increasing fidelity, three of which the estate can run today.

THE FOUR METHODS, GRADED.
  1. WALK THE BOOK (exact, the ground truth for a marketable order).
     Given the resting depth, a market order of size Q consumes levels
     until filled; the volume-weighted fill against the mid IS the
     impact of that order, arithmetic, no model. Free for crypto from
     Kraken's public Depth endpoint; for equities it needs a depth
     subscription. Grade A: it is not an estimate, it is the book.
  2. THE SQUARE-ROOT LAW (Toth et al. 2011 Phys Rev X; Bouchaud's
     restatement): I = Y * sigma * sqrt(Q / V), with sigma the DAILY
     volatility, V the daily volume in the same units as Q, and Y a
     dimensionless prefactor of order 1. Grade A for the form, B for Y.
     STATED LIMIT, from the literature itself: the law is established
     for "large" metaorders, Q/V >~ 1e-3. Below that it is an
     EXTRAPOLATION, and it must over-estimate, because an order smaller
     than the quantity resting at the touch walks no book at all and
     pays only the spread.
  3. AMIHUD (2002) ILLIQUIDITY: the average daily |return| per dollar
     traded, a return-per-dollar slope. Computable from the daily OHLCV
     the estate already caches. Grade A as a published proxy, C as a
     per-order number: it is a cross-sectional ranking device, and its
     own literature notes the overnight return inflates it.
  4. KYLE'S LAMBDA (1985): regress price change on signed order flow.
     Needs trade-and-quote data with trade signing. Grade A, not
     reachable without tick data. Recorded, not built.

THE DECISIVE QUESTION AT OUR SIZE, and it is a simpler one than any
model: is the order larger than the quantity displayed at the touch? If
not, the order crosses the spread and stops, and impact beyond the
spread is ZERO by construction. That single comparison needs one quote
with sizes, which the estate's own snapshot call already returns.

TWO FINDINGS FROM THE FIRST LIVE RUN, 2026-09-22, both fixed here:
  * ONE BOOK READ IS NOT A MEASUREMENT. Eight reads of the same pair
    four seconds apart put the top-of-book notional between USD 86 and
    USD 42,796 (a 499x range) and the walked impact of a USD 25,000
    order between 0.006 and 3.018 bps (518x). Depth is as variable as
    the spread and must be SAMPLED, with a median and a p90, exactly as
    the quote sampler does. `sample_impact` below is that instrument; a
    single walk is a snapshot and is labelled one.
  * THE VOLUME COLUMN'S UNITS DIFFER BY ASSET CLASS. The daily cache
    reports equity volume in SHARES (so dollar volume is close x volume)
    and crypto volume already in QUOTE CURRENCY. Reading crypto the
    equity way implied a daily volume of 2.4e15 dollars and drove every
    square-root estimate silently to 0.00. The unit is now stated per
    class and an implausible implied volume REFUSES rather than
    returning a zero. The physical check that settles it: the cached
    figure for bitcoin is ~3.1e10, and there are only ~2.1e7 bitcoin in
    existence, so the column cannot be a share count.

A THIRD FINDING, 2026-09-22, and it is about this module: the first cut
FETCHED AND PARSED Kraken's book itself, duplicating
`data_vendors/kraken_depth_adapter.py`, which already maps that endpoint
into the canonical `OrderBookSnapshot`. That is the R-002 shape — two
implementations of one fact — and it happened because the standing rule
was skipped: `tools/capability_inventory.py --check depth` was not run
before building, and it names both the adapter and `data_vendors/
order_book.py` at the top of its answer. `kraken_depth` now DELEGATES to
the adapter and only reshapes its output for the walk. The arithmetic
here (walking a book for one order's cost) is genuinely new: the
canonical book answers "how much rests within a band", which is a
different question.

A FOURTH, from the break-test of the ANSWER (addendum 332): at our sizes
the square-root law is the wrong SHAPE, not merely the wrong constant.
The Y that would reproduce the walked book varies 12x across sizes,
while a PIECEWISE rule — the half-spread until the order exceeds the
quantity resting at the touch, and the walked cost after that — matched
the book with a mean absolute error of 0.000 bps against the law's
0.095. `piecewise_impact_bps` below is that rule.

DETERMINISM: pure functions of the supplied book or series; the venue
fetch is injectable.
"""

from __future__ import annotations

import math
import statistics
from typing import Callable, Dict, List, Optional, Sequence, Tuple

#: The square-root law's prefactor. A PRIORI, UNRULED: the literature
#: says "of order unity"; 1.0 is the conservative reading (larger Y =
#: larger estimated impact = a stricter gate).
#: *(Dated note, 2026-12-25, F304 / CL-1312, session A15:)* a SECOND consumer reads this constant:
#: `testing/capacity_sweep.capacity_reading`, the T2 budget's capacity reading (the notional at which a
#: strategy's measured edge is eaten by impact, `budget.capacity`, record only). There a LARGER Y means a
#: SMALLER capacity, the conservative direction too. This module prices impact at a notional; the question
#: "at what size is the edge consumed" is answered there, not here (research/R-CL1312-capacity-sweep.md).
SQRT_LAW_Y = 1.0

#: The participation below which the square-root law is an
#: extrapolation, from the literature's own stated domain.
SQRT_LAW_VALID_ABOVE = 1e-3


#: Above this, an implied daily notional is not a market, it is a units
#: error. A priori, UNRULED: global equity turnover is ~1e11 USD a day,
#: so 1e13 for ONE instrument cannot be right.
IMPLAUSIBLE_DAILY_NOTIONAL = 1e13


class ImpactMisuse(Exception):
    pass


def daily_notional(close: float, volume: float, *, instrument: str) -> float:
    """The day's traded notional, with the cache's per-class units made
    explicit. Crypto rows carry quote-currency volume already; equity
    rows carry a share count. An implausible result raises rather than
    flowing on as a number nobody checks."""
    if close <= 0 or volume <= 0:
        raise ImpactMisuse("close and volume must be positive")
    notional = volume if instrument.upper().endswith(".CC") else close * volume
    if notional > IMPLAUSIBLE_DAILY_NOTIONAL:
        raise ImpactMisuse(
            f"{instrument}: implied daily notional {notional:.3g} exceeds "
            f"{IMPLAUSIBLE_DAILY_NOTIONAL:.0g} — the volume column's units are not "
            "what this call assumed; refusing rather than reporting a tiny impact")
    return notional


# ---------------------------------------------------------------- the book

def walk_the_book(levels: Sequence[Tuple[float, float]], notional: float,
                  *, mid: float, side: str = "BUY") -> dict:
    """The exact cost of a marketable order against resting depth.

    `levels` is [(price, quantity), ...] from the touch outward, on the
    side being consumed (asks for a BUY). Returns the volume-weighted
    fill, the impact against the mid in bps, and whether the order was
    fully filled by the visible book.
    """
    if notional <= 0 or mid <= 0:
        raise ImpactMisuse("notional and mid must be positive")
    if not levels:
        raise ImpactMisuse("no depth supplied: an empty book is not a zero impact")
    spent = 0.0
    qty = 0.0
    consumed = 0
    for px, avail in levels:
        if px <= 0 or avail <= 0:
            continue
        level_notional = px * avail
        take = min(level_notional, notional - spent)
        if take <= 0:
            break
        qty += take / px
        spent += take
        consumed += 1
        if spent >= notional - 1e-9:
            break
    if qty <= 0:
        raise ImpactMisuse("nothing could be filled against the supplied book")
    vwap = spent / qty
    filled_fraction = spent / notional
    sign = 1.0 if side == "BUY" else -1.0
    impact_bps = sign * (vwap / mid - 1.0) * 1e4
    touch = levels[0][0]
    return {"vwap": vwap, "impact_vs_mid_bps": impact_bps,
            "impact_beyond_touch_bps": sign * (vwap / touch - 1.0) * 1e4,
            "levels_consumed": consumed, "filled_fraction": filled_fraction,
            "fully_filled_by_visible_book": filled_fraction >= 0.999,
            "top_of_book_notional": levels[0][0] * levels[0][1],
            "order_fits_at_touch": notional <= levels[0][0] * levels[0][1],
            "basis": "arithmetic against resting depth: not a model"}


# ------------------------------------------------------------- the models

def sqrt_law_impact_bps(*, notional: float, daily_volume_notional: float,
                        daily_vol: float, y: float = SQRT_LAW_Y) -> dict:
    """I = Y sigma sqrt(Q/V), in bps, with its validity stated."""
    if daily_volume_notional <= 0 or notional <= 0:
        raise ImpactMisuse("notional and daily volume must be positive")
    if daily_vol <= 0:
        raise ImpactMisuse("daily volatility must be positive")
    participation = notional / daily_volume_notional
    bps = y * daily_vol * math.sqrt(participation) * 1e4
    return {"impact_bps": bps, "participation": participation,
            "within_validated_domain": participation >= SQRT_LAW_VALID_ABOVE,
            "y": y,
            "basis": ("Toth et al. 2011 / Bouchaud: I = Y sigma sqrt(Q/V), Y of order 1; "
                      "established for Q/V >= 1e-3, an EXTRAPOLATION and an upper bound "
                      "below that")}


def amihud_illiquidity(series_ohlcv: Sequence[Dict], *, window: int = 250) -> dict:
    """Amihud (2002): mean over the window of |daily return| / daily
    dollar volume. The returned `bps_per_usd` is the implied price move
    per dollar traded; multiply by a notional for an implied impact."""
    rows = list(series_ohlcv)[-(window + 1):]
    ratios, prev = [], None
    for r in rows:
        try:
            close, vol = float(r["close"]), float(r["volume"])
        except (KeyError, TypeError, ValueError):
            continue
        if prev and prev > 0 and close > 0 and vol > 0:
            dollar_volume = close * vol
            ratios.append(abs(close / prev - 1.0) / dollar_volume)
        prev = close
    if len(ratios) < 20:
        raise ImpactMisuse("fewer than 20 usable days: Amihud is a window average")
    illiq = statistics.mean(ratios)
    return {"illiq": illiq, "days": len(ratios), "bps_per_usd": illiq * 1e4,
            "basis": ("Amihud 2002: mean |return| / dollar volume. A cross-sectional "
                      "ranking proxy; its own literature notes the overnight return "
                      "inflates it, so treat a per-order number as an upper bound")}


def amihud_impact_bps(illiq: float, notional: float) -> float:
    return illiq * notional * 1e4


# ------------------------------------------------------------- the venue

def piecewise_impact_bps(*, notional: float, levels: Sequence[Tuple[float, float]],
                         mid: float, spread_bps: float, side: str = "BUY") -> dict:
    """The shape the book actually shows (addendum 332, arm 2): an order
    that fits inside the quantity resting at the touch pays the
    HALF-SPREAD and nothing more; one that does not pays the walked
    cost. Mean absolute error against the live book 0.000 bps, against
    the square-root law's 0.095."""
    if not levels:
        raise ImpactMisuse("no depth supplied: an empty book is not a zero impact")
    top_notional = levels[0][0] * levels[0][1]
    if notional <= top_notional:
        return {"impact_bps": spread_bps / 2.0, "regime": "inside the touch",
                "top_of_book_notional": top_notional,
                "basis": "an order smaller than the resting quantity pays the "
                         "half-spread and walks no book"}
    w = walk_the_book(levels, notional, mid=mid, side=side)
    return {"impact_bps": w["impact_vs_mid_bps"], "regime": "walks the book",
            "top_of_book_notional": top_notional, "levels_consumed": w["levels_consumed"],
            "basis": "the order exceeds the touch and pays the volume-weighted walk"}



#: `Y05 CP-IMPACT-MEASURED` (2026-10-01, addendum 474). The measures that may
#: and may not feed `CostSchedule.impact_coefficient`.
#:
#: The registry prices spread SEPARATELY, so the impact slot must carry only
#: what is paid BEYOND the touch. A vs-mid measure already contains the
#: half-spread and would have it charged twice.
IMPACT_MEASURES_FOR_REGISTRY = ("impact_beyond_touch_bps",)
IMPACT_MEASURES_REFUSED_BY_REGISTRY = {
    "piecewise_impact_bps": (
        "returns spread_bps/2.0 inside the touch and impact_vs_mid_bps when "
        "walking; both contain the spread, which `price()` already charges as "
        "spread_cost"),
    "impact_vs_mid_bps": (
        "measured from the mid, so it contains the half-spread to the touch"),
    "sqrt_law": (
        "a power law the estate's own walk-the-book profile refutes at these "
        "participations; see G28 CP-IMPACT-FORM"),
}


class ImpactMeasureRefused(ValueError):
    """A measure that would double-charge was offered to the registry."""


def registry_impact_bps(*, measure: str, value: float) -> float:
    """The ONE door into `CostSchedule.impact_coefficient`.

    `Y05 CP-IMPACT-MEASURED` (2026-10-01, addendum 474). **The row's
    constraint, made mechanical.** It said the slot *"must carry
    `impact_beyond_touch_bps`, never `piecewise_impact_bps`"*, and nothing
    enforced it — the two functions sit side by side in this module and return
    the same TYPE.

    **Since `G22 CP-HALFSPREAD` the overlap is exact.** `price()` charges
    `spread_bps / 2.0` as `spread_cost`; `piecewise_impact_bps` returns
    `spread_bps / 2.0` inside the touch. Feeding it here charges one quantity
    twice.

    A negative value is refused too: impact beyond the touch cannot be
    price improvement, and a negative would silently subtract from cost.
    """
    if measure in IMPACT_MEASURES_REFUSED_BY_REGISTRY:
        raise ImpactMeasureRefused(
            f"{measure} may not feed the registry's impact slot: "
            f"{IMPACT_MEASURES_REFUSED_BY_REGISTRY[measure]}. Use one of "
            f"{IMPACT_MEASURES_FOR_REGISTRY}.")
    if measure not in IMPACT_MEASURES_FOR_REGISTRY:
        raise ImpactMeasureRefused(
            f"{measure!r} is not a declared impact measure. Declare it in "
            f"IMPACT_MEASURES_FOR_REGISTRY or "
            f"IMPACT_MEASURES_REFUSED_BY_REGISTRY with its reason — an "
            f"undeclared measure is a guess about what it contains.")
    v = float(value)
    if v < 0.0:
        raise ImpactMeasureRefused(
            f"impact beyond the touch cannot be negative (got {v}): walking "
            f"further into a book cannot win price improvement, and a negative "
            f"here would subtract from the resolved cost.")
    return v

def _canonical_to_levels(snapshot) -> dict:
    """The canonical `OrderBookSnapshot` reshaped for the walk."""
    asks = [(l.price, l.size) for l in snapshot.asks]
    bids = [(l.price, l.size) for l in snapshot.bids]
    if not asks or not bids:
        raise ImpactMisuse(f"{snapshot.symbol}: one side of the book is empty")
    mid = snapshot.mid
    if not mid:
        raise ImpactMisuse(f"{snapshot.symbol}: no mid, so nothing to measure against")
    return {"pair": snapshot.symbol, "asks": asks, "bids": bids, "mid": mid,
            "spread_bps": (asks[0][0] - bids[0][0]) / mid * 1e4,
            "levels": {"asks": len(asks), "bids": len(bids)},
            "as_of": snapshot.as_of}


def kraken_depth(symbol: str, *, count: int = 500, as_of: str = "",
                 get: Optional[Callable] = None) -> dict:
    """Kraken's PUBLIC order book, THROUGH the estate's existing adapter
    (`data_vendors/kraken_depth_adapter.KrakenDepthAdapter`) rather than
    a second fetch of the same endpoint — see the module note on the
    duplication this replaced. No credentials, no order, no account.

    `symbol` is the ESTATE's own spelling ("BTC-USD"), not a venue pair
    code: the adapter owns that mapping and REFUSES an unregistered
    symbol rather than guessing one, which is why the raw pair code the
    first cut passed here was rejected on the first run after
    delegation. That refusal is the adapter working."""
    from adaptive_apex.data_vendors.kraken_depth_adapter import KrakenDepthAdapter

    class _Http:
        def get(self, url, params=None):
            if get is not None:
                return get(url, params)
            import requests
            return requests.get(url, params=params, timeout=15,
                                headers={"User-Agent": "AdaptiveApex/1.0"}).json()

    adapter = KrakenDepthAdapter(_Http(), count=count)
    try:
        snapshot = adapter.fetch_book(symbol, as_of=as_of or "unstamped")
    except Exception as exc:                    # noqa: BLE001 — the adapter's own refusals
        raise ImpactMisuse(f"{symbol}: {type(exc).__name__}: {str(exc)[:160]}") from exc
    return _canonical_to_levels(snapshot)


def sample_impact(*, symbol: str, notionals: Sequence[float], samples: int,
                  interval_s: float, get: Optional[Callable] = None,
                  sleep: Optional[Callable] = None,
                  depth: Optional[Callable] = None) -> dict:
    """Walk the book `samples` times and report the DISTRIBUTION of the
    impact at each size. One read is a snapshot; this is the
    measurement. A read that fails is recorded and never counted as a
    zero-impact sample."""
    import time as _time
    sleep = sleep or _time.sleep
    depth = depth or kraken_depth
    if samples < 1:
        raise ImpactMisuse("samples must be at least 1")
    series: Dict[float, List[float]] = {n: [] for n in notionals}
    tops: List[float] = []
    spreads: List[float] = []
    failures: List[str] = []
    for k in range(samples):
        try:
            book = depth(symbol) if get is None else depth(symbol, get=get)
        except Exception as exc:                # noqa: BLE001
            failures.append(f"{type(exc).__name__}: {str(exc)[:80]}")
            if k < samples - 1:
                sleep(interval_s)
            continue
        tops.append(book["asks"][0][0] * book["asks"][0][1])
        spreads.append(book["spread_bps"])
        for n in notionals:
            try:
                series[n].append(walk_the_book(book["asks"], n, mid=book["mid"])
                                 ["impact_vs_mid_bps"])
            except ImpactMisuse:
                pass
        if k < samples - 1:
            sleep(interval_s)
    def _stats(v):
        if not v:
            return {"absent": "no successful sample at this size"}
        sv = sorted(v)
        return {"samples": len(sv), "min": round(sv[0], 4),
                "median": round(statistics.median(sv), 4),
                "p90": round(sv[min(len(sv) - 1, int(0.9 * (len(sv) - 1)))], 4),
                "max": round(sv[-1], 4),
                "max_over_min": (round(sv[-1] / sv[0], 1) if sv[0] > 0 else None)}
    return {"symbol": symbol, "requested_samples": samples, "successful": len(tops),
            "failures": failures,
            "top_of_book_usd": _stats(tops), "spread_bps": _stats(spreads),
            "impact_bps_by_notional": {str(n): _stats(series[n]) for n in notionals},
            "basis": ("repeated walks of the public book: depth varies second to second, "
                      "so the median and p90 are the measurement and a single walk is a "
                      "snapshot")}


def impact_profile(*, notionals: Sequence[float], book: Optional[dict] = None,
                   daily_volume_notional: Optional[float] = None,
                   daily_vol: Optional[float] = None,
                   illiq: Optional[float] = None) -> List[dict]:
    """One row per size: every method that can speak, and silence from
    those that cannot. A method with no inputs is ABSENT, never zero."""
    out = []
    for n in notionals:
        row = {"notional": n}
        if book:
            row["book"] = walk_the_book(book["asks"], n, mid=book["mid"], side="BUY")
        else:
            row["book"] = {"absent": "no depth supplied for this instrument"}
        if daily_volume_notional and daily_vol:
            row["sqrt_law"] = sqrt_law_impact_bps(
                notional=n, daily_volume_notional=daily_volume_notional,
                daily_vol=daily_vol)
        else:
            row["sqrt_law"] = {"absent": "no volume or volatility supplied"}
        row["amihud_bps"] = (amihud_impact_bps(illiq, n) if illiq else None)
        out.append(row)
    return out

#: `G32 CP-IMPACT-PROFILE` (2026-10-03). Where the measured top-of-book
#: notionals live, so the bound below is DERIVED and not restated.
IMPACT_MEASUREMENT_STORE = "data/health/impact_measurements.jsonl"


class ImpactBoundUnmeasured(ImpactMisuse):
    """No measured top-of-book exists, so no zero-impact bound is derivable."""


def zero_impact_ceiling_usd(rows) -> dict:
    """The order size below which impact beyond the touch is **provably 0.0**.

    `G32 CP-IMPACT-PROFILE` (2026-10-03). **BOTH of the row's stated options are
    refuted by measurement, which is why this is a third one.**

    THE ROW OFFERED TWO, AND MEASUREMENT CLOSED BOTH
    =================================================
    *"a profile registered per instrument ... with `impact_threshold_usd` set to
    that instrument's measured top-of-book notional, dated"* **OR** *"the 0.0
    point recorded as a RULED choice with the ladder cited as the reason it is
    safe"*.

    **Option 2 is refuted by the pilot ceiling.** Impact beyond the touch is
    exactly 0.0 only while the order fits at the touch, and the measured
    top-of-book notionals are:

        2026-09-22  BTC-USD      USD    171
        2026-09-22  BTC-USD      USD    172
        2026-10-01  BTC-USD      USD  2,347
        2026-10-02  BTC-USD      USD 15,213
        2026-10-02  ETH-USD      USD  6,486
        2026-10-02  XRP-USD      USD  4,637

    The ratified order size is GBP 7 (about USD 9), which clears the WORST of
    those by 19x — so 0.0 is exact today. **But the GBP 1,000 pilot ceiling is
    about USD 1,300, which EXCEEDS the worst measured top-of-book of USD 171 by
    7.6x**, and `config/system.yaml`'s own `placeholder_notional_usd` of 1,000
    exceeds it too. A blanket ruled 0.0 would be false at the ceiling the
    programme already has.

    **Option 1 is refuted by the same numbers.** The top-of-book ranges USD 171
    to USD 15,213 across four measured days — an **89x** spread — so registering
    one day's value as `impact_threshold_usd` is the stale-figure defect this
    estate keeps paying for, on a quantity that moves second to second by the
    store's own basis note.

    THE THIRD OPTION, AND WHY IT IS HONEST
    =======================================
    Report the size below which 0.0 is **provable from the worst observation
    ever recorded**, and say what it rests on. Below it, no second level is
    consumed on ANY measured day, so 0.0 is arithmetic rather than a model.
    Above it, the answer is not "some impact" — it is **UNKNOWN on a thin day**,
    which is a different claim and the one `G28`'s ladder refuses to extrapolate
    past.

    This is deliberately the MINIMUM and not the median: a ceiling set at the
    median top-of-book would be wrong on half the days, and the direction of
    that error admits cells that cannot pay.

    Pure: takes the rows, reads no store and no clock. `rows` are
    `data/health/impact_measurements.jsonl` dicts.
    """
    tops = []
    for r in rows or ():
        if not isinstance(r, dict):
            continue
        t = r.get("top_of_book_usd")
        if t is None:
            continue
        try:
            v = float(t)
        except (TypeError, ValueError):
            continue
        if v > 0:
            tops.append((v, str(r.get("run_on") or "undated"),
                         str(r.get("instrument") or "?")))
    if not tops:
        raise ImpactBoundUnmeasured(
            "no measured top-of-book notional on record, so no zero-impact "
            "bound is derivable. An unmeasured bound is ABSENT, not infinite - "
            "and not zero either.")
    tops.sort()
    worst, worst_on, worst_inst = tops[0]
    best = tops[-1][0]
    return {
        "ceiling_usd": worst,
        "observations": len(tops),
        "worst_on": worst_on,
        "worst_instrument": worst_inst,
        "largest_usd": best,
        "spread_ratio": (best / worst) if worst else None,
        "basis": (
            f"the SMALLEST top-of-book notional ever measured: USD {worst:,.2f} "
            f"on {worst_on} ({worst_inst}), over {len(tops)} observations "
            f"spanning USD {worst:,.0f} to USD {best:,.0f} - a "
            f"{best / worst:.0f}x spread across days. Below this an order "
            f"consumes no second level on ANY measured day, so impact beyond "
            f"the touch is 0.0 by arithmetic. The MINIMUM is used and not the "
            f"median deliberately: a median ceiling would be wrong on half the "
            f"days, and that error admits cells that cannot pay."),
    }


def zero_impact_holds(size_usd: float, rows) -> dict:
    """Is 0.0 impact beyond the touch PROVABLE at this size? `G32`.

    Returns the verdict and the margin, never a bare boolean: a caller that
    learns only *no* cannot tell a size just over the bound from one far past
    the deepest book ever seen.
    """
    if size_usd is None or float(size_usd) <= 0:
        raise ImpactMisuse("size must be positive")
    c = zero_impact_ceiling_usd(rows)
    size = float(size_usd)
    holds = size <= c["ceiling_usd"]
    return {
        "holds": holds,
        "size_usd": size,
        "ceiling_usd": c["ceiling_usd"],
        "margin": (c["ceiling_usd"] / size) if size else None,
        "verdict": (
            f"0.0 beyond the touch is PROVABLE at USD {size:,.2f}: it is "
            f"{c['ceiling_usd'] / size:.1f}x inside the worst measured "
            f"top-of-book"
            if holds else
            f"0.0 beyond the touch is NOT provable at USD {size:,.2f}: it "
            f"exceeds the worst measured top-of-book of USD "
            f"{c['ceiling_usd']:,.2f} by {size / c['ceiling_usd']:.1f}x. On a "
            f"thin day this order walks the book, and the impact is UNKNOWN "
            f"rather than some particular number - G28's ladder refuses to "
            f"extrapolate past what was measured."),
        "basis": c["basis"],
    }
