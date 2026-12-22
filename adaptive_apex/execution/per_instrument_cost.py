r"""Measure cost PER INSTRUMENT, and stamp the fee tier it was measured under.

`G09 CP-FABRIC-COST`. Hussain, 2026-10-01: *"take measurements per instruments to
increase the registry. we need near accurate figures rather and they have to be
tier recorded"* — a decision taken against a recommendation to declare the
per-class fallback, and the recommendation was wrong on its feasibility premise.

WHAT WAS WRONG WITH THE RECOMMENDATION, recorded because it matters
-------------------------------------------------------------------
Declaring the fallback rested on two legs. One holds and one did not.

**HOLDS — the free route from cached bars is refuted.** 87 of the 120 targeted
pairs have cached 15-minute series, and Roll-15m is validated on LIQUID names
(CHFZAR 1.14x, AMD 1.07x against real quotes, 2026-10-01). On an ILLIQUID name it
is not: GMAB.CO reads **86.8 bps from the bars against a live quoted 8.547 — a
factor of 10.16**, over 176 samples with the quote confirmed moving. Most of this
universe is thin, so pricing it from the cache would have registered figures an
order of magnitude wrong.

**DID NOT HOLD — "live measurement is infeasible" was an ASSUMPTION.** One call
to Kraken's `AssetPairs` disproves it: **all 109 of the 109 targeted crypto pairs
are listed on Kraken with USD quotes**, so each has a public order book, free and
unauthenticated. The remaining 11 are equities on exchanges EODHD's quote feeds
cover — proven on GMAB.CO the same day. The infeasibility was never checked.

WHY THE TIER IS PART OF THE MEASUREMENT AND NOT METADATA
--------------------------------------------------------
A venue fee is a function of the account's standing, so a cost measured today is
only true of the tier it was measured under. Kraken's own `TradeVolume` reports,
for this account on 2026-10-01: taker 80 bps, maker 40, 30-day volume 54.16 USD,
**next rung 60 bps at 2,500 USD of volume.** When that rung is crossed every
figure taken under the old one becomes a statement about a tier the account has
left — and nothing would say so unless the tier travels WITH the figure. That is
the same reasoning the registry already applies to dates, applied to the other
dimension that moves underneath a price.

DETERMINISM: every function here is pure given its inputs. The book and the tier
are fetched by the caller and passed in; nothing reads a clock or the network.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

#: The sizes a cost is quoted at. ~~Matches `prospecting/cost_coverage.SIZE_GRID_USD`~~
#: ~~so a measurement can be read against the coverage report that demanded it.~~
#:
#: *Struck 2026-10-13 by the `CL-217` fold.* The struck claim was FALSE: this
#: grid was (33, 1,000, 5,000, 25,000, 100,000) and the coverage grid is
#: (100, 1,000, 10,000, 100,000), sharing 2 of their sizes, with nothing but
#: this comment joining them. **The join is now a checked relation, not a
#: sentence:** this grid CONTAINS the coverage grid and both decision
#: notionals, refused otherwise by `tests/test_cost_size_grids.py` and the gate
#: `scripts/mc_cl216_cost_notional_basis.py`. The coverage grid is unchanged
#: (pinned a priori by `tests/test_cost_coverage.py`). The two are not made
#: ONE tuple, because they answer different questions: the coverage grid is
#: four registry resolutions per row, one per decade the estate's evidence sits
#: in; this one walks a fetched book, which costs nothing per size.
#:
#: R1 — chosen a priori, by a rule fixed before any size was measured: the
#: UNION of (a) every coverage size (100, 1,000, 10,000, 100,000), so each
#: coverage figure has a measurement beside it; (b) the two notionals a cost is
#: DECIDED at — `cost_coverage.BLOCK_NOTIONAL_USD` (1,000) and
#: `research/cell_cost.CREATION_NOTIONAL_USD` (5,000, R-F10-1); and (c) this
#: grid's own original sizes, kept so every row already in the store stays
#: comparable with the next (33, 25,000). The literature prescribes no dollar
#: grid (`research/R-CL216-CL217-cost-notional-and-grids.md` §3: XLM grids by
#: each stock's liquidity, Brauneis et al. by each pair's trade-size quantile),
#: so the union of the sizes this estate decides at is the honest default.
#: A row measured BEFORE this date carries the five old sizes; a reader asks
#: for a size and gets an absence where the row has none, never a neighbour.
SIZE_GRID_USD = (33.0, 100.0, 1_000.0, 5_000.0, 10_000.0, 25_000.0,
                 100_000.0)


class PerInstrumentMisuse(ValueError):
    """The measurement was asked for something its inputs cannot support."""


@dataclass(frozen=True)
class FeeTier:
    """The account's standing at the moment of measurement.

    `next_fee_bps` and `next_volume` are carried deliberately: they say how far
    the account is from the figure ceasing to apply, which a bare rate cannot.
    """
    venue: str
    taker_bps: float
    maker_bps: float
    volume_30d: float
    volume_currency: str
    tier_floor_volume: float
    next_fee_bps: Optional[float]
    next_volume: Optional[float]
    source: str

    def as_record(self) -> dict:
        d = {"venue": self.venue, "taker_bps": self.taker_bps,
             "maker_bps": self.maker_bps, "volume_30d": self.volume_30d,
             "volume_currency": self.volume_currency,
             "tier_floor_volume": self.tier_floor_volume,
             "next_fee_bps": self.next_fee_bps,
             "next_volume": self.next_volume, "source": self.source}
        d["distance_to_next_tier"] = (
            None if self.next_volume is None
            else max(0.0, self.next_volume - self.volume_30d))
        return d

    @classmethod
    def from_trade_volume_row(cls, row: dict) -> "FeeTier":
        """Build from `venue_fee_measure.kraken_trade_volume`'s own output.

        Refuses a row that is not `measured`: an unmeasured tier would make
        every figure stamped with it a guess about the account's standing.
        """
        if not row.get("measured"):
            raise PerInstrumentMisuse(
                f"the tier row is not measured ({row.get('basis', '')[:80]}); a "
                "figure cannot be stamped with a tier nobody read")
        for field in ("fee_bps", "maker_fee_bps", "volume_30d"):
            if row.get(field) is None:
                raise PerInstrumentMisuse(f"the tier row lacks {field}")
        return cls(venue=str(row.get("venue", "")),
                   taker_bps=float(row["fee_bps"]),
                   maker_bps=float(row["maker_fee_bps"]),
                   volume_30d=float(row["volume_30d"]),
                   volume_currency=str(row.get("volume_currency", "")),
                   tier_floor_volume=float(row.get("tier_volume") or 0.0),
                   next_fee_bps=(None if row.get("next_fee_bps") is None
                                 else float(row["next_fee_bps"])),
                   next_volume=(None if row.get("next_volume") is None
                                else float(row["next_volume"])),
                   source=str(row.get("source", "")))


def quoted_spread_bps(*, bids: Sequence[Tuple[float, float]],
                      asks: Sequence[Tuple[float, float]]) -> float:
    """The touch spread in bps. Refuses a one-sided or crossed book.

    A one-sided book is not a zero spread, and a crossed one is not a negative
    cost — both are states to refuse rather than numbers to report.
    """
    if not bids or not asks:
        raise PerInstrumentMisuse(
            "a one-sided book has no spread; it is not a zero")
    bid, ask = float(bids[0][0]), float(asks[0][0])
    if bid <= 0 or ask <= 0:
        raise PerInstrumentMisuse(f"non-positive touch: bid {bid} ask {ask}")
    if ask <= bid:
        raise PerInstrumentMisuse(
            f"crossed or locked book (bid {bid} >= ask {ask}); that is a venue "
            "state, not a negative cost")
    return (ask - bid) / ((ask + bid) / 2.0) * 1e4


def depth_to_fill_bps(*, levels: Sequence[Tuple[float, float]],
                      notional_usd: float, side: str = "BUY") -> dict:
    """Cost of consuming `notional_usd` against `levels`, BEYOND the touch.

    Beyond the touch, never versus the mid: the registry prices spread as its
    own component, so a vs-mid figure would have the half-spread charged twice
    (`Y05 CP-IMPACT-MEASURED`). Reports `filled: False` with what the book could
    absorb rather than extrapolating past the visible depth.
    """
    if notional_usd <= 0:
        raise PerInstrumentMisuse(f"notional must be positive, got {notional_usd}")
    if not levels:
        raise PerInstrumentMisuse(
            "no depth supplied; an empty book is not a zero cost")
    touch = float(levels[0][0])
    if touch <= 0:
        raise PerInstrumentMisuse(f"non-positive touch price {touch}")
    remaining, spend, filled_qty = notional_usd, 0.0, 0.0
    consumed = 0
    for price, size in levels:
        price, size = float(price), float(size)
        if price <= 0 or size <= 0:
            continue
        level_notional = price * size
        consumed += 1
        if level_notional >= remaining:
            q = remaining / price
            spend += q * price
            filled_qty += q
            remaining = 0.0
            break
        spend += level_notional
        filled_qty += size
        remaining -= level_notional
    if remaining > 0 or filled_qty <= 0:
        return {"filled": False, "notional_usd": notional_usd,
                "absorbed_usd": round(spend, 2),
                "levels_consumed": consumed,
                "reason": ("the visible book could not absorb this size; no "
                           "figure is extrapolated past the depth that exists")}
    vwap = spend / filled_qty
    beyond = (vwap / touch - 1.0) * 1e4
    if side.upper() == "SELL":
        beyond = -beyond
    return {"filled": True, "notional_usd": notional_usd,
            "vwap": vwap, "touch": touch,
            "impact_beyond_touch_bps": beyond,
            "levels_consumed": consumed,
            "fits_at_touch": consumed <= 1}


def fold_samples(samples: Sequence[dict], *, interval_s: float) -> dict:
    """One PUBLISHED row from N sampled books of the same instrument.

    Two things the first spelling of this measurement did not do, both found
    by measuring its own output on 2026-10-01 (G09, ledger addendum 485):

    **It kept only the median and threw the samples away.** R6's third
    verdict — *a cell inside its own cost error band returns NOT SURE* —
    needs a WIDTH, and `execution/cost_surface.py` says so in its own
    docstring: *"the row that makes the band decide anything is G09
    CP-FABRIC-COST"*. A median is not a band. The samples are now retained.

    **And the samples carried no dispersion to keep.** The published point
    spread equalled its own reported median on 105 of 105 rows; three
    independent samples of a moving touch would agree about a third of the
    time. They were taken 1.2 s apart — a rate-limit courtesy interval
    standing in for a sampling interval — so each instrument got ONE
    observation three times. So:

    **A width is RESOLVED only when at least two sample values DIFFER.**
    Where they do not, the width is None and the basis says the dispersion
    was not OBSERVED rather than measured at zero. This needs no threshold:
    identical samples are an absence, and a width of 0.0 on an absence reads
    as certainty. It is the third time this estate has met that shape in one
    day — a zero moving-range printed as a 3-sigma band (addendum 482) and a
    zero MAD floored into a plausibility bound (addendum 484) — so it is
    recorded here as a pattern and not as a local fix: **wherever a
    dispersion estimate can collapse, the collapse is a condition to
    declare, never a number to publish.**

    The published POINT is the sample CLOSEST to the median, not the middle
    sample by arrival order, so the profile and the all-in figure belong to
    the same observation as the headline spread. At an ODD sample count that
    is exactly the median; at an EVEN one `statistics.median` interpolates
    between the two middle values and NO observation carries it, so
    `quoted_spread_bps` (a real observation, and what `all_in_round_trip_bps`
    is derived from) and `quoted_spread_bps_median` (a summary) legitimately
    differ. Found by the MC gate against the equality form of this claim. On the shipped
    105 rows the two coincide (every sample was identical), so no stored
    figure changes meaning; it stops coinciding the moment the samples
    genuinely differ, which is the whole point of the change.

    Pure and deterministic: ties on the median break to the earliest
    sample.
    """
    if not samples:
        raise PerInstrumentMisuse("no samples: a row cannot be folded from "
                                  "nothing, and an absent instrument is "
                                  "ABSENT rather than zero")
    if interval_s is None or float(interval_s) < 0.0:
        raise PerInstrumentMisuse("interval_s is required and must be >= 0: a "
                                  "dispersion without its sample spacing "
                                  "cannot be judged")
    spreads = [float(s["quoted_spread_bps"]) for s in samples]
    med = statistics.median(spreads)
    chosen = min(range(len(samples)),
                 key=lambda i: (abs(spreads[i] - med), i))
    row = dict(samples[chosen])
    raw_distinct = len(set(spreads))
    tick_sizes = []
    tick_counts = []
    for sample, spread in zip(samples, spreads):
        try:
            tick = float(sample.get("tick_size_bps"))
        except (TypeError, ValueError):
            tick = 0.0
        if not math.isfinite(tick) or tick <= 0.0:
            tick_counts = []
            break
        count = round(spread / tick)
        if count < 1:
            tick_counts = []
            break
        tick_sizes.append(tick)
        tick_counts.append(count)
    state_values = tick_counts if len(tick_counts) == len(spreads) else spreads
    distinct = sorted(set(state_values))
    row["quoted_spread_bps_median"] = med
    row["samples_taken"] = len(samples)
    row["sample_interval_s"] = float(interval_s)
    row["quoted_spread_bps_samples"] = spreads
    row["spread_distinct_bps_samples"] = raw_distinct
    if len(tick_counts) == len(spreads):
        row["quoted_spread_tick_samples"] = tick_counts
        row["tick_size_bps_samples"] = tick_sizes
        row["spread_state_unit"] = "venue tick states"
    else:
        row["spread_state_unit"] = "raw bps (tick size unavailable)"
    if len(distinct) >= 2:
        row["quoted_spread_width_bps"] = (max(spreads) - min(spreads)) / 2.0
        #: `G33 CP-RANGE-BIAS` (2026-10-03). How many of the samples DIFFER.
        #: Recorded because it is the figure that decides what the width can
        #: mean, and nothing reported it: measured across the whole store,
        #: **65 rows have all three samples identical and 38 have exactly two
        #: distinct values. NOT ONE ROW HAS THREE.** So every resolved width in
        #: the estate is half of ONE observed difference between two book
        #: states.
        row["spread_distinct_samples"] = len(set(state_values))
        row["spread_width_is_lower_bound"] = True
        row["spread_dispersion_basis"] = (
            f"derived from data: HALF THE OBSERVED RANGE over "
            f"{len(samples)} samples {float(interval_s):g}s apart "
            f"([{min(spreads):.6g}, {max(spreads):.6g}] bps), of which "
            f"{len(set(state_values))} are DISTINCT in {row['spread_state_unit']}; "
            f"the raw bps values contain {raw_distinct} distinct encodings. "
            f"A range at this n is a crude scale estimate and is "
            f"not a sigma claim. "
            f"**THIS IS A LOWER BOUND ON THE HALF-WIDTH, NOT AN ESTIMATE OF "
            f"IT** (G33 CP-RANGE-BIAS): an observed range can never exceed the "
            f"true range, so half of it can never exceed the true half-width, "
            f"and that holds for ANY distribution. "
            f"**The obvious arithmetic correction is REFUTED and deliberately "
            f"NOT applied.** For a UNIFORM quantity the range has expectation "
            f"m(n-1)/(n+1), so a half-range would be scaled up by (n+1)/(n-1) "
            f"-- 2.00x at n=3 -- but the samples are not uniform and not "
            f"nearly: measured 2026-10-03 on 103 sampled rows, the median sat "
            f"EXACTLY at an endpoint of the observed range in 38 of 38 resolved "
            f"cases, against 7.6 expected under uniformity (20,000 simulated "
            f"worlds, P < 0.0001), because two of three reads were IDENTICAL. "
            f"Re-measured 2026-12-21 (CL-1460), once reads began to show three "
            f"distinct states, the endpoint figure no longer holds and the TIES "
            f"still do: resolved rows carry a tie far more often than reads "
            f"uniform on each row's own range would. "
            f"per_instrument_cost.range_shape_census re-tests that on the store. "
            f"A sample with two distinct values has no shape to estimate, so "
            f"importing a distributional factor would be the error of applying "
            f"a formula outside the regime that justifies it. "
            f"**What would actually fix this is more samples spaced far enough "
            f"apart for the touch to move** -- these are "
            f"{float(interval_s):g}s apart and read the same book, which is "
            f"addendum 485's finding reappearing as a quantity.")
    else:
        row["quoted_spread_width_bps"] = None
        #: `G33` (2026-10-03): recorded on BOTH branches. 65 of 103 stored rows
        #: land here, and the distinct count is precisely WHY — a reader who
        #: sees only `samples_taken = 3` cannot tell three observations from
        #: one read three times.
        row["spread_distinct_samples"] = len(set(state_values))
        row["spread_width_is_lower_bound"] = False
        row["spread_dispersion_basis"] = (
            f"UNRESOLVED — all {len(samples)} samples, taken "
            f"{float(interval_s):g}s apart, read the same "
            f"state {distinct[0]} in {row['spread_state_unit']}, so NO "
            f"DISPERSION WAS OBSERVED. That is "
            f"an ABSENCE, not a measurement of zero: a width of 0 here would "
            f"read as certainty. G09's NOT SURE verdict needs samples spaced "
            f"far enough apart for the touch to move — sessions and days, not "
            f"seconds.")
    # the all-in figure must be the CHOSEN sample's, and the chosen sample
    # is now the median one, so the headline and the arithmetic agree
    row["all_in_round_trip_bps"] = 2.0 * (
        float(row["fee_tier"]["taker_bps"]) + float(
            row["quoted_spread_bps"]) / 2.0)
    return row


#: CL-1460. The census's significance level. R1 — chosen a priori: one-sided,
#: and stricter than the conventional 0.05 because the census is re-run on a
#: growing store by a live-lane test every run, so a loose level would fire on
#: noise; the refutation it re-tests was first reported at P < 0.0001
#: (G33, 2026-10-03), and 0.001 sits between the two.
RANGE_SHAPE_ALPHA = 0.001
RANGE_SHAPE_ALPHA_BASIS = (
    "chosen a priori (CL-1460): one-sided 0.001, stricter than 0.05 because the "
    "census is re-run on a growing store every suite run; G33's own refutation "
    "was reported at P < 0.0001")


def uniform_tie_probability(*, n: int, k: int) -> float:
    """P(at least two of `n` reads are equal | min = a, max = a + k), for `n`
    iid reads uniform on the integers [a, a + k], `k` >= 1.

    Exact by counting: sequences over k + 1 values whose min and max are both
    hit number (k+1)^n - 2k^n + (k-1)^n (inclusion-exclusion); those with all
    values distinct choose the n - 2 middle values from the k - 1 interior
    ones, C(k-1, n-2) n!. At n = 3 this is 1/k. Pure.
    """
    if n < 2 or k < 1:
        raise PerInstrumentMisuse(f"need n >= 2 and k >= 1, got n={n} k={k}")
    total = (k + 1) ** n - 2 * k ** n + (k - 1) ** n
    distinct = math.comb(k - 1, n - 2) * math.factorial(n)
    return 1.0 - distinct / total


def poisson_binomial_upper_tail(ps: Sequence[float], t: int) -> float:
    """P(T >= t) for T a sum of independent Bernoulli(p_i). Exact, by the
    standard O(m^2) recursion over the count distribution. Pure."""
    dist = [1.0]
    for p in ps:
        nxt = [0.0] * (len(dist) + 1)
        for j, q in enumerate(dist):
            nxt[j] += q * (1.0 - p)
            nxt[j + 1] += q * p
        dist = nxt
    if t <= 0:
        return 1.0
    return float(min(1.0, sum(dist[t:]))) if t < len(dist) else 0.0


def _state_values(row: dict) -> Tuple[Optional[list], str]:
    """A stored row's samples in its declared state unit, the way
    `tests/test_band_bound_is_declared.py` reads them: per-sample ticks, then
    one tick for the row, else raw bps (no integer state to test)."""
    s = row.get("quoted_spread_bps_samples")
    if not s:
        return None, "none"
    raw = [float(x) for x in s]
    ticks = row.get("quoted_spread_tick_samples")
    if isinstance(ticks, list) and len(ticks) == len(raw):
        return sorted(int(t) for t in ticks), "tick"
    sizes = row.get("tick_size_bps_samples")
    if (isinstance(sizes, list) and len(sizes) == len(raw)
            and all(float(t) > 0 for t in sizes)):
        return sorted(round(v / float(t)) for v, t in zip(raw, sizes)), "tick"
    one = row.get("tick_size_bps")
    if one is not None and float(one) > 0:
        return sorted(round(v / float(one)) for v in raw), "tick"
    return sorted(raw), "raw"


def range_shape_census(rows: Sequence[dict], *,
                       alpha: float = RANGE_SHAPE_ALPHA) -> dict:
    """CL-1460: does the store still refute the UNIFORM range correction?

    `G33` refused `(n+1)/(n-1)` because the reads are not uniform, and its
    evidence was that two of three reads were identical. This tests that
    premise and nothing narrower: for each row whose reads differ, in integer
    state units, the chance of a tie if the reads were iid uniform on that
    row's own [min, max] (`uniform_tie_probability`); the number of rows that
    do carry a tie; and the exact one-sided tail of the observed count under
    that null (`poisson_binomial_upper_tail`). REFUTED at P <= alpha.

    The endpoint statistic the earlier tripwire read (the median at an end of
    the range) is reported beside it, never decided on: a book at one tick
    with occasional wide reads puts the median inside the range whenever two
    wide reads land together, while moving FURTHER from uniform.

    Raw-bps rows have no integer state and are counted, not tested; rows whose
    reads are all equal resolve no range and are counted, not tested. With no
    testable row the verdict is NO EVIDENCE, never a pass. Pure and
    deterministic; reads no clock and no store.
    """
    out = {"rows": 0, "unresolved": 0, "raw_unit_resolved": 0,
           "resolved_in_state_units": 0, "ties_observed": 0,
           "ties_expected_if_uniform": 0.0, "three_or_more_states": 0,
           "interior_medians": 0, "endpoint_medians": 0,
           "p_value": None, "alpha": float(alpha), "verdict": "NO EVIDENCE",
           "alpha_basis": RANGE_SHAPE_ALPHA_BASIS}
    ps = []
    for row in rows or ():
        vals, unit = _state_values(row)
        if vals is None:
            continue
        out["rows"] += 1
        if vals[-1] <= vals[0]:
            out["unresolved"] += 1
            continue
        if unit == "raw":
            out["raw_unit_resolved"] += 1
            continue
        n, k = len(vals), int(vals[-1] - vals[0])
        out["resolved_in_state_units"] += 1
        ps.append(uniform_tie_probability(n=n, k=k))
        out["ties_observed"] += len(set(vals)) < n
        out["three_or_more_states"] += len(set(vals)) >= 3
        pos = (statistics.median(vals) - vals[0]) / (vals[-1] - vals[0])
        if pos in (0.0, 1.0):
            out["endpoint_medians"] += 1
        else:
            out["interior_medians"] += 1
    if ps:
        out["ties_expected_if_uniform"] = round(sum(ps), 4)
        p = poisson_binomial_upper_tail(ps, out["ties_observed"])
        out["p_value"] = p
        out["verdict"] = "REFUTED" if p <= alpha else "NOT REFUTED"
    return out


def measure_instrument(*, instrument: str, venue_pair: str,
                       bids: Sequence[Tuple[float, float]],
                       asks: Sequence[Tuple[float, float]],
                       tier: FeeTier, run_on: str,
                       sizes: Sequence[float] = SIZE_GRID_USD) -> dict:
    """One instrument's cost, at every size, stamped with the tier.

    Pure: the book and the tier come from the caller. The record carries the
    tier INSIDE it, so a figure can never be read without the account standing
    it was true of.
    """
    if not run_on:
        raise PerInstrumentMisuse("run_on is required: a cost without a date "
                                  "cannot be resolved bitemporally")
    spread = quoted_spread_bps(bids=bids, asks=asks)
    profile = [depth_to_fill_bps(levels=asks, notional_usd=n, side="BUY")
               for n in sizes]
    return {
        "run_on": run_on, "instrument": instrument, "venue": tier.venue,
        "venue_pair": venue_pair,
        "quoted_spread_bps": spread,
        "half_spread_bps": spread / 2.0,
        "profile": profile,
        "fee_tier": tier.as_record(),
        "all_in_round_trip_bps": 2.0 * (tier.taker_bps + spread / 2.0),
        "basis": (
            "quoted spread from the venue's own public order book at the touch, "
            "plus walk-the-book BEYOND THE TOUCH at each size — never versus the "
            "mid, because the registry prices spread separately and a vs-mid "
            "figure double-charges the half-spread (Y05). The fee tier is "
            "recorded INSIDE this row: the figure is true of that tier only, and "
            "`distance_to_next_tier` says how far the account is from it "
            "ceasing to apply."),
    }
