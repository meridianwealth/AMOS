"""Lower-tail (exceedance) correlation — what two return streams do together
when both are falling.

**THE GAP, NAMED BEFORE THE BUILD (R3).** R-CL-17 and R-CL-18 both rule that
g4's diversification test and the trial registry's clustering use DOWNSIDE
correlation rather than average correlation. Neither had an implementation:
`capability_inventory --check` returned no module for `exceedance`, `tail
dependence` or `downside`, and the estate's only correlation estimator,
`compliance/shortlist.mean_pairwise_correlation`, is full-sample Pearson.

**What the system did in its absence:** measured diversification on the
average, which is the number that is smallest exactly when it matters least.

WHY THE TAIL IS A DIFFERENT NUMBER, MEASURED HERE
==================================================
Longin & Solnik (2001, Journal of Finance) define exceedance correlation as
the correlation of realisations jointly beyond a threshold, and find that
correlation between large NEGATIVE returns does not converge to zero — it
rises with the threshold — while correlation between large positive returns
decays toward zero. Ang & Chen (2002, JFE) find the same asymmetry between US
stocks and the market. **Grade A: peer-reviewed and replicated.**

**MEASURED ON THIS ESTATE'S OWN DATA AND IT REPRODUCES.** EFA/GSG/IEF/SPY/VNQ
daily log returns, 4,800 bars from `artifacts/gtaa5_basket_prices_raw.csv`:
mean pairwise **full-sample rho = 0.246** against a mean pairwise **lower-tail
rho of 0.452 unshrunk, 0.422 as this module reports it** at the tenth
percentile. (The two tail figures differ only by the shrinkage below; both are
given because a reader comparing against the sweep table needs the unshrunk
one and a reader checking `mean_lower_tail_correlation` needs the other.)

The tail figure is roughly DOUBLE the average one. A diversification test run
on the average would have credited these five with about twice the
independence they have when it matters.

THE THRESHOLD, AND WHY IT IS 0.10
==================================
R1 — BASIS: **derived from data**, the sweep above. Lower-tail rho by quantile
on that universe:

    q     0.02   0.05   0.10   0.15   0.20   0.25   0.30   0.40   0.50
    rho   0.247  0.391  0.452  0.452  0.474  0.477  0.479  0.473  0.463
    min n     3     12     37     77    147    226    319    600    979

The estimate is FLAT from 0.10 through 0.50 and collapses below it, because
the joint-exceedance count collapses: three shared observations at q=0.02
cannot support a correlation. So 0.10 is the smallest — most extreme, most
tail-relevant — quantile at which the estimate is stable, and nothing is
bought by relaxing it: the numbers above 0.10 are the same number with more
non-tail data mixed in.

**Both legs must exceed.** A pair is included only where BOTH series sit at or
below their own tenth percentile, which is Longin & Solnik's joint condition
and not "either leg is falling".

THE FLOOR, AND THE ASYMMETRY IT EXPOSES
========================================
R-CL-18 rules that below a minimum tail count the estimate shrinks toward the
full-sample correlation and the row is flagged. Implemented as ruled.

**WHICH WAY THE SHRINKAGE CUTS WAS REASONED WRONG FIRST AND THEN MEASURED.**
The first draft of this docstring argued that full-sample rho is HIGHER than a
thin tail rho, because a pair with few joint exceedances is tail-independent —
so shrinkage would tighten g4 and loosen clustering. **The measurement says the
opposite, and the opposite is worse.**

Per-pair on the same universe, sorted by joint count:

    pair        full     tail   premium   joint n   shrunk
    EFA SPY   +0.886   +0.857    -0.029      331     no
    SPY VNQ   +0.750   +0.674    -0.076      276     no
    GSG SPY   +0.388   +0.589    +0.201      161     no
    IEF VNQ   -0.153   +0.263    +0.416       78     no
    EFA IEF   -0.264   +0.316    +0.580       47     YES
    IEF SPY   -0.297   +0.222    +0.519       47     YES
    GSG IEF   -0.220   -0.045    +0.175       37     YES

**Every shrunk pair is an IEF pair, and every one has a LARGE POSITIVE
premium.** Bonds diversify equities on the average and stop diversifying them
in the joint tail — the correlation changes SIGN, which is the Longin-Solnik
asymmetry in its starkest form and exactly the case an average-correlation test
would get wrong. Meanwhile the equity names, already obviously one bet, carry a
NEGATIVE premium: the tail measure adds nothing where the answer was never in
doubt and everything where the two look independent.

So the thin pairs are the ones whose full-sample figure is FURTHEST BELOW their
tail figure, and shrinking pulls them DOWN:

* **for g4 it LOOSENS** — a candidate reads as less correlated to the held book
  than the tail says, so it is easier to pass. Anti-conservative.
* **for clustering it TIGHTENS** — less merging, more blocs, a higher effective
  trial count and therefore a higher deflation hurdle at g2. Conservative.

That is the reverse of the first reading on both counts, and it matters because
the anti-conservative side is now g4 — the diversification gate — on precisely
the pairs that look most diversifying.

**The ruling is in force and is implemented as written; a fix that contradicts
an in-force ruling is not a fix.** What this module adds is that
`shrunk_toward_full_sample` is returned on the result rather than buried, so
the caller can see it. **A g4 caller should treat a flagged pair as an estimate
biased toward passing, and the flag is the only warning it gets.**

DETERMINISM
===========
No clock, no randomness, no I/O. Alignment, the coefficient and the quantile
all come from `adaptive_apex.stats.alignment`, imported rather than
reimplemented. A second alignment here would be R-002's shape and specifically
a third chance to reintroduce the positional-pairing bug that reported rho-bar
0.449 where the truth was 0.619.

*(They lived in `compliance/shortlist` until 2026-08-27. Five modules across
`research/` and `runtime/` were importing arithmetic from a COMPLIANCE module;
`stats/` is the leaf they should have been reaching for. What is still
imported from `shortlist` is what carries an architecture opinion —
`MIN_OVERLAP`, and `ShortlistMisuse` for the "not measured" refusal that §46
words.)*
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

from adaptive_apex.stats.alignment import (
    aligned_observations, pearson, quantile)

#: The quantile defining "the lower tail", applied to EACH leg separately.
#:
#: R1 — BASIS: **derived from data** — the quantile sweep in this module's
#: docstring, on EFA/GSG/IEF/SPY/VNQ daily log returns, 4,800 bars. It is the
#: smallest quantile at which the estimate is stable; below it the joint count
#: collapses and the estimate with it.
LOWER_TAIL_QUANTILE = 0.10

#: Fewest JOINT exceedances a pair may have and still be reported unshrunk.
#:
#: R1 — BASIS: **chosen a priori**, at the same figure and for the same reason
#: as `shortlist.MIN_OVERLAP` — enough observations that a handful cannot
#: produce a confident-looking number. It is deliberately the same number
#: rather than a new one, because inventing a second floor for the same kind
#: of question is how two floors drift apart.
#:
#: **It counts a different population.** `MIN_OVERLAP` counts shared DATES;
#: this counts JOINT EXCEEDANCES, of which there are far fewer — on the
#: measured universe, a median of 161 per pair at q=0.10 against 4,800 shared
#: dates, with the thinnest pair at 37. So this floor genuinely bites, and it
#: bites first on the tail-independent pairs, which is where the evidence
#: really is thinnest.
MIN_TAIL_OBSERVATIONS = 60

#: Fewest SHARED DATES a pair may have before it is considered at all.
#:
#: R1 — BASIS: **chosen a priori**, at the same figure as
#: `shortlist.MIN_OVERLAP` and for the same reason — one quarter of a trading
#: year, short enough not to exclude a young instrument and long enough that a
#: handful of shared observations cannot produce a confident-looking number.
#:
#: **It is declared here rather than imported from `shortlist`**, which is
#: where the identical figure also lives. Importing it would have made a
#: research module depend on a compliance one for a constant, which is the
#: coupling the 2026-08-27 move to `stats/` existed to remove — and it would
#: have meant that changing a shortlist threshold silently changed a
#: diversification gate. Two constants that happen to share a value are not one
#: constant.
MIN_ALIGNED_OBSERVATIONS = 60


class TailCorrelationMisuse(ValueError):
    """The estimator was asked for something it cannot honestly return."""


@dataclass(frozen=True)
class TailCorrelation:
    """One pair's lower-tail correlation, and what it rests on."""

    symbol_a: str
    symbol_b: str
    #: The reported figure: the tail estimate where measured, None where
    #: UNMEASURED (R-CL-25: below the tail-count floor, or single shock
    #: type where labels were supplied). The former shrink-toward-full-
    #: sample blend is REMOVED — its direction flips with tail
    #: composition (the register's own basis) and cannot be pre-registered.
    correlation: Optional[float]
    #: The raw tail estimate. None where too few joint exceedances
    #: existed to compute one at all.
    tail_correlation: Optional[float]
    #: Full-sample Pearson on the same aligned dates — the comparison
    #: that shows whether the tail is doing any work.
    full_sample_correlation: float
    #: How many observations had BOTH legs at or below their own quantile.
    joint_observations: int
    #: Shared dated observations before the tail condition.
    aligned_observations: int
    #: True where the pair is UNMEASURED (R-CL-25). **Load-bearing for
    #: gate 4 — a gate cannot pass on an unmeasured pair — and for every
    #: clustering caller: an unmeasured pair asserts no link.**
    unmeasured: bool

    @property
    def tail_premium(self) -> Optional[float]:
        """Tail correlation minus full-sample. Positive is the Longin-Solnik
        asymmetry: more correlated when both are falling."""
        if self.tail_correlation is None:
            return None
        return self.tail_correlation - self.full_sample_correlation


def _report(tail: Optional[float], n: int,
            distinct_shocks: Optional[int]) -> tuple:
    """R-CL-25 (ratified 2026-08-28, registered addendum 168; this module
    brought into force 2026-09-03): below the ruled minimum tail count,
    OR when the tail window holds only a single shock type, the pair's
    downside correlation is recorded UNMEASURED and gate 4 cannot pass on
    it. **The R-CL-18 shrinkage-toward-full-sample clause is REMOVED** —
    the register's own basis: the shrinkage direction flips with tail
    composition (measured on our data, P2.1), so it cannot be
    pre-registered, and unmeasured-cannot-pass is direction-agnostic.
    Returns (reported_or_None, unmeasured).

    `distinct_shocks` is the count of distinct regime labels among the
    joint tail observations; None means labels were not supplied and the
    shock-type condition is NOT evaluated (declared — the count floor
    still binds; callers thread labels as they gain them)."""
    if tail is None or n < MIN_TAIL_OBSERVATIONS:
        return None, True
    if distinct_shocks is not None and distinct_shocks < 2:
        return None, True
    return tail, False


def tail_correlations(series: dict, *,
                      q: float = LOWER_TAIL_QUANTILE,
                      regime_labels: Optional[dict] = None) -> tuple:
    """Lower-tail correlation for every measurable pair.

    `series` maps symbol -> {date: return}. Dated keys are required and the
    refusal comes from `aligned_observations`, which owns it.
    """
    if not 0.0 < q < 1.0:
        raise TailCorrelationMisuse(
            f"quantile {q} is not in (0, 1); a tail needs a threshold inside "
            "the distribution")
    out = []
    # F14 / CL-966: a weekend-stamped return of a weekday instrument is folded
    # into the next weekday before the join, never read as a trading day.
    from adaptive_apex.stats.alignment import fold_weekday_returns
    series = fold_weekday_returns(series)
    for a_sym, b_sym, _dates, a, b in aligned_observations(
            series, min_overlap=MIN_ALIGNED_OBSERVATIONS):
        full = pearson(a, b)
        if full is None:
            continue
        ta, tb = quantile(a, q), quantile(b, q)
        idx = [i for i in range(len(a)) if a[i] <= ta and b[i] <= tb]
        tail = pearson([a[i] for i in idx], [b[i] for i in idx]) if len(idx) >= 2 else None
        distinct = None
        if regime_labels is not None:
            distinct = len({regime_labels.get(_dates[i]) for i in idx
                            if regime_labels.get(_dates[i]) is not None})
        reported, unmeasured = _report(tail, len(idx), distinct)
        out.append(TailCorrelation(
            symbol_a=a_sym, symbol_b=b_sym,
            correlation=reported, tail_correlation=tail,
            full_sample_correlation=full,
            joint_observations=len(idx), aligned_observations=len(a),
            unmeasured=unmeasured))
    return tuple(out)


def mean_lower_tail_correlation(series: dict, *,
                                q: float = LOWER_TAIL_QUANTILE) -> float:
    """rho-bar over the lower tail — the downside twin of
    `shortlist.mean_pairwise_correlation`, and directly comparable to it."""
    pairs = [p for p in tail_correlations(series, q=q) if not p.unmeasured]
    if not pairs:
        raise TailCorrelationMisuse(
            "no MEASURED pairs — every pair was unmeasured (R-CL-25: thin "
            "tail or single shock type) or shared too few dated "
            "observations. That is 'not measured', which must not be "
            "reported as a correlation.")
    return sum(p.correlation for p in pairs) / len(pairs)


def tail_clusters(series: dict, *, linkage: float,
                  q: float = LOWER_TAIL_QUANTILE) -> tuple:
    """Blocs by LOWER-TAIL correlation — R-CL-17's clustering measure.

    Same union-find shape as `shortlist.clusters`, on the tail coefficient
    instead of the full-sample one. `linkage` is REQUIRED rather than
    defaulted: `shortlist.CLUSTER_LINKAGE` was chosen against full-sample
    correlation, and the measurement in this module's docstring shows the tail
    figure runs roughly double on the same universe — so silently reusing 0.70
    would apply a threshold calibrated for one distribution to another. The
    tail linkage is an unmeasured ruling and the caller must state it.
    """
    keys = sorted(series)
    if not keys:
        raise TailCorrelationMisuse(
            "an empty universe has no cluster structure. Zero is not a bloc "
            "count — it is the absence of a universe.")
    parent = {k: k for k in keys}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for pair in tail_correlations(series, q=q):
        # R-CL-25: an unmeasured pair asserts NO link — never assumed
        # similar; each member stays in its own bloc unless measured in.
        if pair.correlation is not None and abs(pair.correlation) >= linkage:
            ra, rb = find(pair.symbol_a), find(pair.symbol_b)
            if ra != rb:
                parent[ra] = rb

    grouped = {}
    for k in keys:
        grouped.setdefault(find(k), []).append(k)
    return tuple(sorted(tuple(sorted(v)) for v in grouped.values()))
