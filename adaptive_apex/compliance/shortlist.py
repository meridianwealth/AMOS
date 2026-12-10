"""How many instruments to trade, and which — DERIVED from §46, never chosen.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex has no way to answer "which
instruments should this strategy run on". S023's validator asset was named by
hand; so were all three registered instruments. A hand-named set is
unfalsifiable — nobody can tell a set chosen because it was right from one
chosen because it flattered the result, and that is the researcher degree of
freedom KC4's deflation exists to punish.

**What Apex does today in its absence:** one instrument, named in config. The
question has never been asked at a scale where the answer could be wrong.

WHAT THIS MODULE DOES THAT NO CHECK REQUIRES
=============================================
It emits WAIVERS, not a boolean. §46's own words: *"Any requirement not met is
recorded as a waiver with a stated consequence, never passed over silently."*
A shortlist function returning a pass/fail would satisfy every caller while
destroying the thing §46 asks for — the record of what was not met and what
that costs. So `evaluate()` returns every requirement's verdict with its
measured value, and a caller that wants a boolean has to walk them.

THE CRITERIA ARE NOT MINE
=========================
Every threshold below is quoted from a ratified section. Nothing here invents
a bar. R1 provenance is stated per constant, and where §46 gives a number this
module cites it rather than restating it as its own choice.

**§46 data-history minimums**, verbatim: *"at least 20 non-overlapping regime
windows; each at least 10 times the strategy holding period; at least 2
complete volatility cycles; at least 1 severe stress episode of 30% drawdown
or greater in the traded universe; effective instrument count at least 2 with
rho-bar reported; and a contiguous most-recent holdout of at least 25% of the
span, untouched until the gate is run."*

**§18's effective count**, verbatim: *"Effective observation count is
n/(1+(n-1)*rho-bar), which converges to 1/rho-bar"*.

A TENSION IN §46 THAT THIS MODULE SURFACES RATHER THAN RESOLVES
================================================================
The stress-episode requirement and the effective-count requirement pull
against each other, and the pull is not incidental. Instruments that diversify
are the ones that do NOT crash with equities, so filtering for a 30% drawdown
systematically removes them — measured 2026-08-20 across the screened Islamic
ETF universe, rho-bar rose from 0.528 unfiltered to 0.693 after the stress
filter, taking effective count DOWN from 1.80 to 1.32 while the nominal count
fell from 17 to 5.

That is two ratified clauses in conflict, which is §51's business and not this
module's. What this module does is report both verdicts separately with their
measured values, so the conflict is visible in the output rather than resolved
silently by whichever check runs last.

DETERMINISM
===========
No wall clock, no randomness. Every date is threaded in. `rho_bar` is computed
from supplied return series; this module performs no I/O.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

from adaptive_apex.stats.alignment import (
    SeriesMisaligned, aligned_observations, pearson)

#: §46: "at least 1 severe stress episode of 30% drawdown or greater".
#: R1 — BASIS: **primary source cited**, ARCH-06 §46 data-history minimums.
SEVERE_DRAWDOWN = 0.30

#: §46: "effective instrument count at least 2 with rho-bar reported".
#: R1 — BASIS: **primary source cited**, ARCH-06 §46.
MIN_EFFECTIVE_INSTRUMENTS = 2.0

#: §46: "at least 20 non-overlapping regime windows".
#: R1 — BASIS: **primary source cited**, ARCH-06 §46.
MIN_REGIME_WINDOWS = 20

#: §46: "each at least 10 times the strategy holding period".
#: R1 — BASIS: **primary source cited**, ARCH-06 §46.
WINDOW_TO_HOLDING_PERIOD = 10

#: §46: "a contiguous most-recent holdout of at least 25% of the span".
#: R1 — BASIS: **primary source cited**, ARCH-06 §46.
MIN_HOLDOUT_FRACTION = 0.25


class ShortlistMisuse(Exception):
    """A shortlist was requested in a way that cannot produce a real answer."""


@dataclass(frozen=True)
class Requirement:
    """One §46 minimum, its measured value, and what failing it costs.

    `consequence` is populated on every requirement, met or not — §46 asks for
    a stated consequence on a waiver, and writing it only when something fails
    means it gets written under pressure to justify proceeding.
    """
    name: str
    source: str
    threshold: str
    measured: str
    met: bool
    consequence: str

    @property
    def is_waiver(self) -> bool:
        return not self.met


@dataclass(frozen=True)
class ShortlistVerdict:
    """The shortlist, the criteria, and every requirement's verdict.

    Deliberately not a boolean and deliberately not just a list of symbols.
    See the module note: §46 asks for the record of what was not met.
    """
    symbols: tuple
    requirements: tuple
    rho_bar: Optional[float]
    effective_count: Optional[float]
    nominal_count: int

    @property
    def waivers(self) -> tuple:
        return tuple(r for r in self.requirements if r.is_waiver)

    @property
    def all_met(self) -> bool:
        return not self.waivers

    def summary(self) -> str:
        lines = [
            f"shortlist {self.nominal_count} nominal"
            + (f", rho-bar {self.rho_bar:.3f}, effective {self.effective_count:.2f}"
               if self.rho_bar is not None else ", rho-bar not computed"),
            f"symbols: {', '.join(self.symbols) if self.symbols else '(none)'}",
        ]
        for r in self.requirements:
            mark = "MET   " if r.met else "WAIVER"
            lines.append(f"  {mark} {r.name}: {r.measured} (needs {r.threshold})")
            if r.is_waiver:
                lines.append(f"         consequence: {r.consequence}")
        return "\n".join(lines)


def max_drawdown(prices: Sequence[float]) -> float:
    """Peak-to-trough as a POSITIVE fraction. 0.0 for a series that only rises."""
    if len(prices) < 2:
        raise ShortlistMisuse(
            "max_drawdown needs at least two observations — a single point "
            "has no drawdown, and returning 0.0 would report 'no stress' for "
            "'not measured'")
    peak, worst = prices[0], 0.0
    for p in prices:
        peak = max(peak, p)
        if peak > 0:
            worst = max(worst, (peak - p) / peak)
    return worst


#: Fewest overlapping observations a pair may have and still yield a
#: correlation this module will report.
#:
#: R1 — BASIS: **chosen a priori.** No section specifies a minimum. 60 is one
#: quarter of a 252-day trading year — short enough that a young instrument is
#: not excluded outright, long enough that a handful of shared observations
#: cannot produce a confident-looking number. Stated as a choice because it is
#: one, and it is the only figure in this module not drawn from a ruling.
MIN_OVERLAP = 60


def mean_pairwise_correlation(series: dict) -> float:
    """rho-bar over the upper triangle, aligned ON DATES.

    §18 names this quantity but not its estimator; the mean of pairwise
    Pearson correlations is the reading §43's own worked examples use ("at a
    mean pairwise correlation of 0.2, twelve streams reduce a thirty-year
    window to eight"), so that is what is implemented.

    R1 — BASIS: **primary source cited**, ARCH-06 §43's worked example.

    **`series` maps symbol -> {date_key: return}, and the mapping is the whole
    point.** A positional interface (two lists, truncated to a common length)
    was built first and was WRONG: LSE and US keep different trading
    calendars and the instruments have different inception dates, so taking
    the last n of each pairs observations from different days. Measured
    2026-08-20 on the real screened universe, that reported rho-bar 0.449
    where the date-aligned figure was 0.619 — an error that flatters breadth,
    which is the direction that would let a set through §46 that should not
    pass. Requiring dated keys makes the misalignment unrepresentable rather
    than merely discouraged.
    """
    keys = sorted(series)
    if len(keys) < 2:
        raise ShortlistMisuse(
            f"rho-bar is undefined for {len(keys)} instrument(s). §46 requires "
            "it REPORTED, and reporting 0.0 here would claim perfect "
            "independence for a set with no pairs in it.")
    # The pair loop moved into `_aligned_pairs` on 2026-08-20 so that
    # `cluster_count` measures the SAME correlations this does. The dated-key
    # refusal moved with it and is asserted below to still fire from here.
    vals = [rho for _, _, rho in _aligned_pairs(series)]
    if not vals:
        raise ShortlistMisuse(
            f"no usable pairs — every pair shared fewer than {MIN_OVERLAP} "
            "dated observations, or had zero variance. This is 'not "
            "measured', which must not be reported as a correlation.")
    return sum(vals) / len(vals)


@dataclass(frozen=True)
class PairCoverage:
    """How many of a set's pairs `mean_pairwise_correlation` actually measured.

    **THE GAP, NAMED BEFORE THE BUILD (R3; F13 / CL-1144, session A10,
    2026-12-10).** rho-bar is the mean of whichever pairs clear MIN_OVERLAP,
    and the figure said nothing of how many did. Measured on the paper book on
    2026-12-10: 15 of 1,176 pairs, all among the 6 oldest of 49 strategies,
    and `universe_state.assess` multiplied that mean into an effective breadth
    over all 49 with no unmeasurable reason. The refusal above fires for ZERO
    pairs only; one pair of a thousand read as the set's rho-bar.

    What this does that no check requires: it names WHICH members lack a
    measured pair with every other member, so a reader can see that a
    partial figure is the oldest names' correlation and not the book's. The
    pairs left out are not missing at random (they are the YOUNG members),
    so a pairwise-available mean is a selected sample, not an estimate of
    the set's mean (research/R-CL1143-CL1144-exposure-and-coverage.md).
    """
    measured: int
    total: int
    incomplete_members: tuple

    @property
    def complete(self) -> bool:
        return self.measured == self.total


def pair_coverage(series: dict) -> PairCoverage:
    """The pairs `_aligned_pairs` measures, against every pair of the set."""
    keys = sorted(series)
    total = len(keys) * (len(keys) - 1) // 2
    partners = {k: set() for k in keys}
    measured = 0
    for a, b, _rho in _aligned_pairs(series):
        measured += 1
        partners[a].add(b)
        partners[b].add(a)
    incomplete = tuple(k for k in keys if len(partners[k]) < len(keys) - 1)
    return PairCoverage(measured=measured, total=total,
                        incomplete_members=incomplete)


def coverage_phrase(cov: PairCoverage) -> str:
    """The words every reported rho-bar carries beside it (CL-1144)."""
    if cov.complete:
        return f"from {cov.measured} of {cov.total} pairs"
    return (f"from {cov.measured} of {cov.total} pairs (PARTIAL: "
            f"{len(cov.incomplete_members)} member(s) lack a measured pair "
            "with every other)")


#: How correlated two names must be before they are treated as ONE bloc.
#:
#: R1 — BASIS: **chosen a priori.** No section specifies a linkage threshold.
#: 0.70 is the point at which a pair shares about half its variance
#: (0.70^2 = 0.49), so above it the second name is carrying less new
#: information than it is repeating. Stated as a choice because it is one.
#:
#: **It is deliberately NOT `family_c_rev.SIGNAL_CORR_ALARM`, which is also
#: 0.70.** That figure governs SIGNAL correlation — whether two pieces of
#: evidence are independent — and this one governs RETURN correlation, which
#: is a risk question. C2-3's own specification is emphatic that the two are
#: different measurements and that "treating them as one number loses
#: whichever was needed". Two constants that happen to share a value are not
#: one constant, and importing one for the other would make a coincidence
#: load-bearing.
CLUSTER_LINKAGE = 0.70


def _aligned_pairs(series: dict):
    """Yield (sym_a, sym_b, correlation) for every measurable pair.

    Extracted 2026-08-20 when `cluster_count` needed the same date-aligned
    pairwise correlation `mean_pairwise_correlation` computes. A second
    implementation of it is R-002's shape — and specifically it would have
    been a second chance to reintroduce the positional-alignment bug that
    docstring exists to describe.

    *(2026-08-27: THE ALIGNMENT AND THE COEFFICIENT MOVED OUT OF THIS MODULE
    ENTIRELY, to `adaptive_apex.stats.alignment`. They are arithmetic with no
    §-number attached, and five modules across `research/` and `runtime/` were
    already importing them from here — research and runtime reaching sideways
    into COMPLIANCE for a Pearson coefficient. What stays here is what carries
    an architecture opinion: the mean-of-pairwise reading §43's worked example
    selects, `MIN_OVERLAP`, and `CLUSTER_LINKAGE`.*

    *This function keeps its name and its behaviour: `mean_pairwise_correlation`
    and `clusters` both call it, and neither should have to know where the
    arithmetic lives. `SeriesMisaligned` is re-raised as `ShortlistMisuse` so
    that every existing caller's `except` clause still catches what it always
    caught.)*
    """
    try:
        # F14 / CL-966: the series here are RETURNS (`evaluate` passes them); a
        # weekend-stamped return of a weekday instrument is folded into the next
        # weekday before the join, never read as a trading day.
        from adaptive_apex.stats.alignment import fold_weekday_returns
        series = fold_weekday_returns(series)
        for a_sym, b_sym, _dates, a, b in aligned_observations(
                series, min_overlap=MIN_OVERLAP):
            rho = pearson(a, b)
            if rho is not None:
                yield a_sym, b_sym, rho
    except SeriesMisaligned as exc:
        raise ShortlistMisuse(str(exc)) from exc


def clusters(series: dict, *, linkage: float = CLUSTER_LINKAGE) -> tuple:
    """The BLOCS themselves, not just how many.

    Added 2026-08-21 for KC5, which needs to know WHICH names move together
    in order to down-weight each one — a count cannot answer that. Returns a
    tuple of tuples, each inner one a bloc, sorted for determinism.

    `cluster_count` is now `len(clusters(...))` so the two can never disagree
    about the same universe.
    """
    keys = sorted(series)
    if not keys:
        raise ShortlistMisuse(
            "an empty universe has no cluster structure. Zero is not a "
            "bloc count — it is the absence of a universe.")
    parent = {k: k for k in keys}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b, rho in _aligned_pairs(series):
        if abs(rho) >= linkage:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

    grouped = {}
    for k in keys:
        grouped.setdefault(find(k), []).append(k)
    return tuple(sorted(tuple(sorted(v)) for v in grouped.values()))


def cluster_count(series: dict, *, linkage: float = CLUSTER_LINKAGE) -> int:
    """How many INDEPENDENT BLOCS the universe splits into.

    **THE QUANTITY A MEAN CANNOT EXPRESS, which is why this exists.** rho-bar
    over four names is 0.5 both when every pair is 0.5 and when two tight
    pairs of 1.0 are mutually uncorrelated. The first is four half-independent
    streams; the second is TWO streams wearing four names, and a per-name
    limit does not constrain a bloc. §43's breadth argument is about
    independent streams, and the count of them is not recoverable from their
    average pairwise correlation.

    Single-linkage on |correlation| >= `linkage`, counting connected
    components. Single linkage deliberately: a name correlated with ANY
    member of a bloc belongs to that bloc, because for a risk question the
    chain is the exposure. Complete linkage would split a genuine chain into
    pieces and report more independence than exists — an error in the
    flattering direction, which is the one this estate keeps finding.

    R1 — BASIS: **derived from data** as to the mechanism (the pairwise
    correlations are measured); **chosen a priori** as to `linkage`, see
    `CLUSTER_LINKAGE`.

    Absolute value, not signed: a perfectly ANTI-correlated pair is one
    stream too — it carries the same information with a sign flipped, and
    C2-3's whole subject is a hedge that stops hedging.
    """
    keys = sorted(series)
    if not keys:
        raise ShortlistMisuse(
            "an empty universe has no cluster structure. Zero is not a "
            "bloc count — it is the absence of a universe.")
    # Delegates, so a count and a membership list cannot disagree.
    return len(clusters(series, linkage=linkage))


def volatility_ratio(series: dict, weights: dict = None) -> float:
    """Portfolio volatility divided by the SUM of individual volatilities.

    **R1 — BASIS: primary source cited.** The definition is C2-3's own
    specification, quoted: *"the volatility ratio — portfolio volatility
    divided by the sum of individual volatilities. Near the 1/sqrt(n) floor
    the book really is n positions; near 1.0 it is one position wearing n
    names."* Implemented as stated rather than as an approximation of it.

    **This is a RISK measure and it is not interchangeable with rho-bar or
    with the bloc count.** C2-3 registers the distinction and it is the
    reason this scenario failed for a day: concentration cannot be read off a
    position count when the positions carry different volatilities. Two names
    at rho 0.3 concentrate the book if one of them is four times as volatile
    as the other, and no correlation figure says so.

    Equal weights when none are given — the honest default for a book whose
    weights Apex does not yet set, and the one under which the 1/sqrt(n)
    floor quoted above actually holds.

    Aligned ON DATES, for `mean_pairwise_correlation`'s reason.
    """
    keys = sorted(series)
    if len(keys) < 2:
        raise ShortlistMisuse(
            f"the volatility ratio is undefined for {len(keys)} instrument(s). "
            "A single position is trivially the whole book, and reporting 1.0 "
            "would state a measured concentration where none was measured.")
    w = {k: 1.0 / len(keys) for k in keys} if weights is None else dict(weights)
    missing = [k for k in keys if k not in w]
    if missing:
        raise ShortlistMisuse(f"no weight supplied for {missing}")

    shared = sorted(set.intersection(*(set(series[k]) for k in keys)))
    if len(shared) < MIN_OVERLAP:
        raise ShortlistMisuse(
            f"only {len(shared)} dates are shared by all {len(keys)} "
            f"instruments, against a floor of {MIN_OVERLAP}. This is 'not "
            "measured' and must not be reported as a concentration.")

    def _sd(xs):
        n = len(xs)
        m = sum(xs) / n
        return math.sqrt(sum((x - m) ** 2 for x in xs) / n)

    portfolio = [sum(w[k] * float(series[k][d]) for k in keys) for d in shared]
    denom = sum(w[k] * _sd([float(series[k][d]) for d in shared]) for k in keys)
    if denom <= 0:
        raise ShortlistMisuse(
            "every instrument has zero variance over the shared dates, so "
            "the ratio would divide by zero. Not measurable, not 1.0.")
    return _sd(portfolio) / denom


def effective_count(nominal: int, rho_bar: float) -> float:
    """§18: n/(1+(n-1)*rho-bar). Converges to 1/rho-bar."""
    if nominal < 1:
        raise ShortlistMisuse("effective count needs at least one instrument")
    denom = 1.0 + (nominal - 1) * rho_bar
    if denom <= 0:
        raise ShortlistMisuse(
            f"design effect {denom:.4f} is non-positive at rho-bar "
            f"{rho_bar:.4f} — effective count would exceed nominal, which is "
            "not a quantity §18 defines")
    return nominal / denom


def evaluate(*, candidates: Sequence[str], prices: dict, returns: dict,
             holding_period_days: int, bars_per_year: int = 252
             ) -> ShortlistVerdict:
    """Apply §46's minimums to a candidate set and report every verdict.

    `candidates` are symbols already screened and already of the strategy's
    declared asset class — this function decides *how many and which* from a
    set that has passed those gates, and does not re-litigate them.
    """
    if not candidates:
        raise ShortlistMisuse(
            "no candidates. An empty shortlist meets no requirement and "
            "reports no waiver, which is the vacuous-pass shape.")
    if holding_period_days < 1:
        raise ShortlistMisuse("holding_period_days must be at least 1")

    missing = [s for s in candidates if s not in prices or s not in returns]
    if missing:
        raise ShortlistMisuse(
            f"no series for {missing} — an instrument assessed without data "
            "would be assessed on nothing, and dropping it silently would "
            "shrink the universe the verdict describes")

    reqs = []

    # ---- §46: at least 1 severe stress episode of 30% drawdown or greater
    survivors = [s for s in candidates if max_drawdown(prices[s]) >= SEVERE_DRAWDOWN]
    reqs.append(Requirement(
        name="severe_stress_episode",
        source="ARCH-06 §46 data-history minimums",
        threshold=f"≥1 episode of {SEVERE_DRAWDOWN:.0%} drawdown, per instrument",
        measured=f"{len(survivors)} of {len(candidates)} candidates qualify",
        met=bool(survivors),
        consequence=(
            "the set has not been observed through a severe stress episode, "
            "so nothing it shows about behaviour in one is evidence"),
    ))

    # The shortlist is the qualifying set. Stated explicitly because it is the
    # step where §46's stress filter removes the diversifiers — see the module
    # note on the tension this surfaces.
    shortlist = tuple(sorted(survivors)) or tuple(sorted(candidates))

    # ---- §18/§46: effective instrument count at least 2, rho-bar reported
    # THREE outcomes, not two. "Not measurable" is distinct from "not met" and
    # from "rho-bar is 0", and collapsing it into either loses the fact that
    # nothing was measured. It reaches here as a waiver rather than as an
    # exception because §46 asks for rho-bar REPORTED, and a crash reports
    # nothing at all — a caller assessing ten candidate sets would lose the
    # other nine to one degenerate series.
    rho = eff = None
    if len(shortlist) < 2:
        met = False
        measured = f"{len(shortlist)} instrument(s) — rho-bar undefined"
    else:
        try:
            _set = {s: returns[s] for s in shortlist}
            rho = mean_pairwise_correlation(_set)
            eff = effective_count(len(shortlist), rho)
            met = eff >= MIN_EFFECTIVE_INSTRUMENTS
            # F13 / CL-1144: the figure carries the pairs it rests on. The
            # VERDICT is unchanged by that build: whether a partial coverage
            # should fail this §46 requirement is a compliance decision,
            # surfaced to the sitting, not taken here.
            measured = (f"rho-bar {rho:.3f} {coverage_phrase(pair_coverage(_set))}"
                        f" → effective {eff:.2f} from {len(shortlist)} nominal")
        except ShortlistMisuse as exc:
            met = False
            measured = f"NOT MEASURABLE across {len(shortlist)} nominal — {exc}"
    reqs.append(Requirement(
        name="effective_instrument_count",
        source="ARCH-06 §46; formula §18",
        threshold=f"≥{MIN_EFFECTIVE_INSTRUMENTS:.0f} effective, rho-bar reported",
        measured=measured, met=met,
        consequence=(
            "the streams are too correlated to accumulate independent "
            "evidence, or rho-bar could not be measured at all; §43 rules "
            "that where breadth is exhausted, that result is itself the "
            "finding — the edge is not strong enough to scale on evidence"),
    ))

    # ---- §46: ≥20 non-overlapping regime windows, each ≥10× holding period
    window = holding_period_days * WINDOW_TO_HOLDING_PERIOD
    spans = {s: len(prices[s]) for s in shortlist}
    windows = {s: n // window for s, n in spans.items()}
    worst = min(windows.values()) if windows else 0
    reqs.append(Requirement(
        name="regime_windows",
        source="ARCH-06 §46 data-history minimums",
        threshold=f"≥{MIN_REGIME_WINDOWS} non-overlapping windows of ≥{window} bars",
        measured=f"shortest history supports {worst} window(s)",
        met=worst >= MIN_REGIME_WINDOWS,
        consequence=(
            "too few independent regime windows for the result to describe "
            "anything but the sample it was fitted on"),
    ))

    # ---- §46: contiguous most-recent holdout of at least 25% of the span
    # Reported as a property of the span, since whether it was actually held
    # back is a fact about how the run was conducted, not about the data.
    min_bars = math.ceil(window * MIN_REGIME_WINDOWS / (1 - MIN_HOLDOUT_FRACTION))
    reqs.append(Requirement(
        name="holdout_feasible",
        source="ARCH-06 §46 data-history minimums",
        threshold=(f"≥{min_bars} bars, so a {MIN_HOLDOUT_FRACTION:.0%} untouched "
                   f"holdout still leaves {MIN_REGIME_WINDOWS} windows"),
        measured=f"shortest history {min(spans.values()) if spans else 0} bars",
        met=bool(spans) and min(spans.values()) >= min_bars,
        consequence=(
            "reserving §46's holdout would take the in-sample span below the "
            "regime-window minimum, so the two requirements cannot both be "
            "satisfied on this data"),
    ))

    return ShortlistVerdict(
        symbols=shortlist, requirements=tuple(reqs),
        rho_bar=rho, effective_count=eff, nominal_count=len(shortlist),
    )
