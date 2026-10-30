"""Shadow proposals for D7's FIRST Stage-1 adaptation class — regime
thresholds. Built 2026-10-09 folding cluster `F59-D7-CLASS-UNPROPOSED`
(fault `CL-168`); the research is `research/R-F59-regime-threshold-
proposals.md` and §6 of that note is the part to read before changing
anything here, because three candidate designs died on measurement.

Architecture this module carries: ARCH-06 §25 v1.4 (adaptive proposals
enter the PRL contract as a scored prediction class); §41 v1.4 (Stage-1
exit evidence requires "a scored adaptation-proposal record"); D7 §3
(adaptive computation permitted from Stage 1 in SHADOW and PAPER,
"emitted as registered canonical objects, scored under the §25 contract,
and shall not be applied to any decision"); D7 §4's FIRST graded row,
verbatim — "Regime thresholds, volatility-conditioned sizing, signal
decay / Market data / Stage 1 (PAPER)"; S12's A1, the authority a
research seam holds.

THE GAP, NAMED (R3). D7 §4 grades TWO classes Stage-1 shadow-testable.
`research/shadow_proposals.py` raises the universe response and its own
docstring says of D7 "only that is graded Stage-1" — which D7's table
contradicts. That is R4 clause (a): the contradiction between two owners
IS the finding. What the estate did in the gap's absence: measure 7
("scored adaptation-proposal record for the testable classes") read
UNMEASURED / NO_INSTRUMENT nightly, and the one wired class declined on
22 consecutive sweeps for want of an occasion (`bg_proposals.jsonl`, 44
rows, 0 raised, 2026-09-19..2026-10-08, every row "funnel FLOWING").
A measure whose evidence no mechanism can produce never closes by
running.

WHAT THIS MECHANISM DOES THAT NO CHECK REQUIRES
================================================
- THE OCCASION STATISTIC IS CORRECTED FOR SERIAL DEPENDENCE, and without
  the correction a healthy world proposes. The hit sequence is a
  two-state chain with lag-1 autocorrelation rho = p11 - p01; the
  variance of its sample mean is inflated by (1+rho)/(1-rho). MEASURED
  2026-10-09 across all 51 instruments the loader holds: rho never below
  0.89, inflation 18-30x. The raw Kupiec LRs on the ten traded-loop
  instruments are 213-980 and the HONEST ones are 7.5-34.2.
- THE PROPOSAL IS BOUNDED BY THE PARAMETER'S OWN DOCUMENTED PURPOSE, and
  the bound BINDS on 6 of 10 instruments today. Where the restoring value
  would fall below the median, the seam DECLINES and writes both figures:
  the contradiction is the record, not a silence. Nothing about the
  criterion is widened to let a proposal through (R3's last clause).
- BOTH FORECAST HEADS ARE SCORABLE FROM MARKET DATA ALONE. The universe
  class's `if_applied` head resolves UNRESOLVABLE unless a human applies
  the change. Here the counterfactual is computable: the labeller is
  causal, so re-running it with the proposed value over bars strictly
  after the proposal is a pre-registered out-of-sample forecast and not
  an application. That is what D7 §2 and §43's G6 adaptation-calibration
  evidence actually want.
- THE CLASS'S OTHER TWO PARAMETERS ARE NAMED ABSENT, NEVER IMPLIED
  COVERED. Volatility-conditioned sizing has no parameter in this estate
  (grepped 2026-10-09: a ruled KELLY_FRACTION, a flat max_position_size,
  an evidence shrink — none conditions size on volatility). Signal decay
  has no adaptable constant; the decay RESPONSE is T-R14's, via
  `research/decay_monitor.py`. A generator covering one parameter must not
  let a reader infer a covered class.
- THE MACHINE REFUSAL IS RECORDED PER PROPOSAL. Each due proposal is
  offered to `AdaptiveProposalLedger.apply()` at the authority this seam
  holds (A1) and the REFUSED outcome is written as an `offered` row —
  D7 §5's Class-1 containment evidence made visible rather than merely
  true. The gate's refusal comes from the module that owns the gate.
- SILENCE IS WRITTEN. Every sweep writes a `considered` row with what was
  seen and why nothing was raised, so a sweep that raised nothing is
  distinguishable from one on which the seam never ran (H60's two-row
  honesty).
- EVERY NUMBER CARRIES ITS BASIS (R1) on the row it appears on.

WHAT IS NOT PROPOSED, DELIBERATELY
===================================
The ESTIMATION WINDOW. The measured cause of the drift is the expanding
quantile window carrying a higher-volatility past into today's threshold
(BTC -38%, ETH -56%, SOL -64% first half to second half of their labelled
series). Shortening it is the obvious fix and the literature refuses it as
a general rule: Pesaran & Timmermann (2007) show it can be OPTIMAL to keep
pre-break data, and that with break times and sizes unknown — this
estate's position — the bias-variance trade-off cannot be exploited
reliably. The window is recorded as the cause and logged separately; it is
a code change, not a parameter adaptation, so it is outside D7's class
either way.

DETERMINISM: no clock — `run_on` rides on the caller; the tick is the run
day's ordinal; ids are `RP-<run_on>-<instrument>-<parameter slug>`; no
randomness anywhere, and bisection is a fixed number of halvings so the
result is a pure function of the series.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import re
import statistics
from inspect import signature
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.governance.authority import AuthorityClass, Environment
from adaptive_apex.research.cell_prediction import (
    AS_EXPECTED, BETTER, INCONCLUSIVE, INVALID, WORSE, brier, log_score)
from adaptive_apex.research.hansen_spa import KC4_SIGNIFICANCE_LEVEL
from adaptive_apex.runtime.adaptive_proposal import (
    ADAPTIVE_PROPOSAL_REFUSED, AdaptiveProposalLedger, AdaptiveProposalMisuse)
from adaptive_apex.runtime.candidate_values import CandidateLedger
from adaptive_apex.runtime.prediction_ledger import PredictionLedger
from adaptive_apex.runtime.regime_estimator import (
    LABELLER_VERSION, filtered_labels, labeller_depth)

RECORD_REL = "data/loop_state/bg_regime_proposals.jsonl"

#: The record is this class's OWN, not `bg_proposals.jsonl`. The two
#: classes' rows carry different fields and `health/milestone_score.py`
#: `read_adaptation_record` reads one record PER CLASS — sharing a file
#: would make a universe sweep look like regime evidence.

#: Where the proposal is computed. D7 §3: SHADOW and PAPER from Stage 1.
ENVIRONMENT = Environment.SHADOW
STAGE = 1
#: The authority a research seam holds. S12: "A1 Recommend". Never A4,
#: which only G6 confers.
AUTHORITY_HELD = AuthorityClass.A1

#: D7 §4's FIRST row, verbatim, and the two sub-classes inside it that
#: this estate holds no parameter for.
D7_CLASS_RAISED = ("regime thresholds, volatility-conditioned sizing, "
                   "signal decay (D7 §4, Stage 1, PAPER/SHADOW)")
D7_CLASS_VERBATIM = "Regime thresholds, volatility-conditioned sizing, signal decay"

#: The LIVE calm/volatile boundary parameter, read from the live
#: labeller's own signature rather than restated. A second copy of 0.70
#: in this file would be R-002's shape: the number would drift the day
#: `filtered_labels` changed its default and nothing would say so.
LIVE_PARAMETER = "regime_estimator.filtered_labels.vol_quantile"
LIVE_MIN_HISTORY_PARAMETER = "regime_estimator.filtered_labels.min_history"

#: The occasion's level. CITED, never chosen here:
#: `research/hansen_spa.KC4_SIGNIFICANCE_LEVEL`, ruled by R-KILL-4 on
#: 2026-08-22, and addendum 477 (a) refused a second level in one estate.
COVERAGE_ALPHA = KC4_SIGNIFICANCE_LEVEL

#: THE BOUND, and it is the parameter's own documented purpose read as a
#: bound, not a tolerance. `regime_estimator.fit`'s R1 note, quoted:
#: "The volatile states are meant to name the tail, not the median bar".
#: A restoring value below this asks the parameter to stop being what it
#: is, so the seam declines and writes the contradiction.
MEDIAN_FLOOR = 0.50
MEDIAN_FLOOR_BASIS = ('cited: `regime_estimator.fit` R1 note — "The volatile '
                      'states are meant to name the tail, not the median bar"')

#: Horizon candidates: a month, a quarter, a half and a year of daily
#: bars. CHOSEN A PRIORI as the conventional calendar divisions; WHICH one
#: a proposal uses is derived per instrument by `select_horizon`.
HORIZON_CANDIDATES: Tuple[int, ...] = (21, 63, 126, 252)
#: The horizon rule: the shortest candidate whose own historical bucket
#: distribution puts no more than this share of windows in ONE bucket.
#: CHOSEN A PRIORI — a forecast whose outcome lands in one bucket more
#: than half the time carries less information than its bucket count
#: suggests. MEASURED 2026-10-09: this selects 126 for eight of the ten
#: traded-loop instruments and 63 for XLM-USD and XRP-USD, peak bucket
#: mass 0.358-0.486.
MAX_BUCKET_SHARE = 0.50

#: The window the occasion is measured on: the whole labelled series.
#: DERIVED FROM DATA — the effective sample is n/(variance inflation),
#: 74-196 bars over the ENTIRE history at the measured inflation, and
#: detecting a 0.30 -> 0.20 shift at this alpha with 80% power needs about
#: 165 effective observations. A shorter window cannot carry the test at
#: all (Campbell 2005's low-power finding, measured on our own series).
MIN_LABELLED_BARS = 300

#: The §25 buckets on a window's tail share, pre-registered from the
#: declared share d. The separate ZERO bucket is DERIVED FROM DATA: at
#: H=63 the median window's share is 0.000 for BTC, ETH and SOL, so a
#: partition without it would put most mass in one cell.
ZERO, THIN, AT, OVER = "ZERO", "THIN", "AT", "OVER"
BUCKETS: Tuple[str, ...] = (ZERO, THIN, AT, OVER)

CALM = "LOW_VOLATILITY_RANGE"

UNRESOLVABLE = "UNRESOLVABLE"
RAISE, DECLINE, NO_OCCASION, ABSENT = "RAISE", "DECLINE", "NO_OCCASION", "ABSENT"
#: A FOURTH status, and it exists because break-testing found the design
#: reporting NO_OCCASION on the most broken world it was shown. Where one
#: state never occurs the chain has no estimable transition probability,
#: so the serial-dependence correction is unmeasurable and the coverage
#: test cannot run at all. "No occasion" would say the parameter looks
#: fine; UNTESTABLE says the test has nothing to say. They are different
#: claims and a reader must not be handed the wrong one.
UNTESTABLE = "UNTESTABLE"

_SLUG = re.compile(r"[^a-z0-9]+")


class RegimeProposalMisuse(Exception):
    """The seam was asked something the record cannot answer."""


# ------------------------------------------------------- the live defaults

def live_default(parameter: str = "vol_quantile") -> float:
    """The value the live labeller actually uses, read from its own
    signature. **NOT a restatement**: three live call sites pass no
    override (`loop_background.py:191`, `:2509`,
    `run_specifications.py:1681`, all grepped 2026-10-09), so the
    signature default IS the deployed value."""
    p = signature(filtered_labels).parameters.get(parameter)
    if p is None or p.default is p.empty:
        raise RegimeProposalMisuse(
            f"{parameter!r} is not a defaulted parameter of filtered_labels; "
            "the live value cannot be read and must not be guessed")
    return p.default


def declared_tail_share() -> float:
    """The share of bars the live parameter CLAIMS are volatile: 1 - q."""
    return 1.0 - float(live_default("vol_quantile"))


def chi2_1_critical(alpha: float = COVERAGE_ALPHA) -> float:
    """The chi-square(1) critical value at `alpha`, computed rather than
    tabulated: for one degree of freedom it is the squared two-sided
    standard-normal quantile. DERIVED, so a change of alpha cannot leave
    a stale literal behind."""
    return statistics.NormalDist().inv_cdf(1.0 - alpha / 2.0) ** 2


# ------------------------------------------------------------- the record

def _jsonl(path) -> List[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def _append(path, row: Mapping) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _day(s: str) -> dt.date:
    return dt.date.fromisoformat(str(s)[:10])


def tick_of(run_on: str) -> int:
    """The run day's ordinal — the same number every store that keys by
    day would produce, and no clock is read to get it."""
    return _day(run_on).toordinal()


def proposal_id(run_on: str, instrument: str, parameter: str) -> str:
    slug = _SLUG.sub("-", f"{instrument} {parameter}".lower()).strip("-")
    return f"RP-{str(run_on)[:10]}-{slug}"


# ------------------------------------------------------- the hit sequence

def hit_sequence(series: Sequence[Mapping], q: float, *,
                 labeller: Optional[str] = None) -> Tuple[List[str], List[int]]:
    """(timestamps, hits) from the LIVE causal labeller. A hit is a bar
    the labeller did not call calm — the exceedance of the volatility
    threshold, read off `filtered_labels`' own output rather than
    recomputed. Re-implementing the threshold here would be a second
    estimator, which is the defect this estate is named for.

    `labeller` (F60 / CL-171, 2026-10-09): None is the live labeller at its
    own defaults; a NAMED version re-derives with that version's threshold
    depth, so a forecast is scored under the labeller it was made with.
    The depth is never restated here — `regime_estimator.labeller_depth`
    owns the map and refuses a version it cannot reproduce."""
    if labeller is None:
        labels = filtered_labels(series, vol_quantile=float(q))
    else:
        labels = filtered_labels(series, vol_quantile=float(q),
                                 depth=labeller_depth(labeller))
    ks = sorted(labels)
    return ks, [0 if labels[k][0] == CALM else 1 for k in ks]


def markov_dependence(hits: Sequence[int]) -> dict:
    """The hit process read as a two-state chain. `inflation` is the
    factor by which serial dependence inflates the variance of the sample
    mean, (1+rho)/(1-rho) with rho = p11 - p01 — the correction without
    which the occasion statistic fires on a healthy world (plant 1)."""
    n00 = n01 = n10 = n11 = 0
    for a, b in zip(hits, hits[1:]):
        if a == 0 and b == 0:
            n00 += 1
        elif a == 0 and b == 1:
            n01 += 1
        elif a == 1 and b == 0:
            n10 += 1
        else:
            n11 += 1
    p01 = (n01 / (n00 + n01)) if (n00 + n01) else None
    p11 = (n11 / (n10 + n11)) if (n10 + n11) else None
    if p01 is None or p11 is None:
        return {"p01": p01, "p11": p11, "rho": None, "inflation": None,
                "cells": {"n00": n00, "n01": n01, "n10": n10, "n11": n11},
                "basis": ("one state never occurs in this window, so no "
                          "transition probability is estimable; the "
                          "correction is UNMEASURABLE and the occasion is "
                          "declined rather than taken uncorrected")}
    rho = p11 - p01
    # rho >= 1 is unreachable from probabilities in [0,1] unless p01 == 0
    # and p11 == 1, an absorbing chain: the mean has no usable variance and
    # the inflation is reported as None rather than as infinity.
    infl = ((1.0 + rho) / (1.0 - rho)) if rho < 1.0 else None
    return {"p01": round(p01, 6), "p11": round(p11, 6), "rho": round(rho, 6),
            "inflation": (round(infl, 4) if infl is not None else None),
            "cells": {"n00": n00, "n01": n01, "n10": n10, "n11": n11},
            "basis": ("derived from data: lag-1 autocorrelation of the hit "
                      "indicator rho = p11 - p01, variance inflation "
                      "(1+rho)/(1-rho). MEASURED 2026-10-09 over 51 cached "
                      "instruments: rho never below 0.89, inflation 18-30x")}


def coverage_test(hits: Sequence[int], declared: float,
                  *, alpha: float = COVERAGE_ALPHA) -> dict:
    """Unconditional coverage on the hit sequence, with the
    serial-dependence correction applied and BOTH statistics reported.

    The raw statistic is Kupiec's (1995) proportion-of-failures likelihood
    ratio; the adjusted one divides it by the measured variance inflation.
    **Only the adjusted statistic decides** — §6(a) of the research note
    records why the independence leg of Christoffersen's (1998) test is
    NOT used: it rejects on 51 of 51 instruments because a regime label is
    SUPPOSED to be persistent, and R-EST-3 conjunct 3 asks for more
    persistence rather than less.

    **ITS SIZE, MEASURED ON THE LIVE LABELLER** (F65 / CL-203, 2026-10-30;
    `scripts/mc_f65_occasion_size.py`, `research/R-F65-occasion-size-long-
    memory.md`). The Markov inflation is NOT the variance of the realised
    share under the bounded labeller: the 1,008-bar threshold sample holds a
    healthy world's share near the declared one, so its true spread is
    smaller than the hits' persistence implies and this statistic is
    CONSERVATIVE — 0.5% to 8% against alpha 0.05 on the worlds whose memory
    matches the estate's own series (GPH d 0.27-0.57), 0.0-0.5% on a
    short-memory Markov world, which the data refute. A relabelled block
    bootstrap was pre-registered against it and REFUSED: it over-fires on
    long memory (12.5%). The price is power, carried as a limit.
    """
    n = len(hits)
    dep = markov_dependence(hits)
    out = {"n": n, "declared_share": declared, "alpha": alpha,
           "critical_value": round(chi2_1_critical(alpha), 6),
           "dependence": dep}
    if n < MIN_LABELLED_BARS:
        out.update(realised_share=None, kupiec_lr=None, adjusted_lr=None,
                   n_effective=None, significant=False,
                   why=(f"{n} labelled bar(s) against a floor of "
                        f"{MIN_LABELLED_BARS}: the test is not powered at "
                        "this length and a verdict here would be noise"))
        return out
    x = sum(hits)
    realised = x / n
    out["realised_share"] = round(realised, 6)
    if not 0.0 < declared < 1.0:
        raise RegimeProposalMisuse(
            f"declared share {declared!r} is outside (0,1); a coverage test "
            "against it is undefined")

    def ll(p: float) -> float:
        if p <= 0.0 or p >= 1.0:
            return 0.0 if (x == 0 and p == 0.0) or (x == n and p == 1.0) else float("-inf")
        return x * math.log(p) + (n - x) * math.log(1.0 - p)

    null = ll(declared)
    best = ll(realised) if 0.0 < realised < 1.0 else 0.0
    lr = -2.0 * (null - best)
    infl = dep.get("inflation")
    if infl is None or infl <= 0.0:
        out.update(kupiec_lr=round(lr, 6), adjusted_lr=None, n_effective=None,
                   significant=False, untestable=True,
                   why=("UNTESTABLE, not 'no occasion': one state never "
                        f"occurs in these {n} bars (realised share "
                        f"{realised:.4f}), so the chain has no estimable "
                        "transition probability and the serial-dependence "
                        "correction cannot be measured. The raw statistic "
                        f"is {lr:.1f} and has no honest scale here. This is "
                        "the test's blind spot and it sits at the EXTREME: "
                        "a series the labeller never calls volatile is the "
                        "strongest possible mis-calibration and the one "
                        "this statistic cannot speak to"))
        return out
    adj = lr / infl
    out.update(kupiec_lr=round(lr, 6), adjusted_lr=round(adj, 6),
               n_effective=round(n / infl, 2),
               significant=bool(adj > chi2_1_critical(alpha)),
               why=(f"Kupiec LR {lr:.1f} / inflation {infl:.1f} = {adj:.2f} "
                    f"against chi2(1) at alpha {alpha} = "
                    f"{chi2_1_critical(alpha):.4f}; effective sample "
                    f"{n / infl:.0f} of {n} bars"))
    return out


def drift(hits: Sequence[int]) -> dict:
    """First half against second half of the labelled series. The two
    causes of under-coverage must not be merged: MEASURED 2026-10-09,
    BTC/ETH/SOL are DRIFT (-38%, -56%, -64%) and XRP is LEVEL (flat at
    +6% and still 0.196 against a declared 0.300). Both figures ride on
    every row for that reason."""
    n = len(hits)
    if n < 2:
        return {"first_half": None, "second_half": None, "change": None,
                "basis": "fewer than two labelled bars"}
    h = n // 2
    a = sum(hits[:h]) / h
    b = sum(hits[h:]) / (n - h)
    return {"first_half": round(a, 6), "second_half": round(b, 6),
            "change": (round((b - a) / a, 6) if a > 0 else None),
            "basis": (f"derived from data: {h} bar(s) against {n - h}, the "
                      "labelled series split at its midpoint")}


def restoring_quantile(series: Sequence[Mapping], target: float,
                       *, halvings: int = 24,
                       lo: float = 0.02, hi: float = 0.98) -> Optional[float]:
    """The `vol_quantile` whose realised tail share equals `target` on
    THIS window, found by bisection on the live labeller itself.

    A fixed number of halvings, so the result is a pure function of the
    series and two runs agree to the bit. Monotone by construction: a
    lower quantile is a lower threshold, so the share can only rise.
    """
    if not 0.0 < target < 1.0:
        raise RegimeProposalMisuse(f"target share {target!r} outside (0,1)")
    for _ in range(int(halvings)):
        mid = (lo + hi) / 2.0
        _, h = hit_sequence(series, mid)
        if not h:
            return None
        if (sum(h) / len(h)) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


# ----------------------------------------------------------- the forecast

def bucket_of(share: Optional[float], declared: float) -> Optional[str]:
    """The §25 class a window's tail share falls in. ZERO is its own
    bucket by measurement, not by taste — see BUCKETS."""
    if share is None:
        return None
    if share <= 0.0:
        return ZERO
    if share < declared / 2.0:
        return THIN
    if share <= declared:
        return AT
    return OVER


def window_shares(hits: Sequence[int], horizon: int) -> List[float]:
    """Every contiguous `horizon`-bar window's tail share."""
    h = int(horizon)
    if h <= 0 or len(hits) < h:
        return []
    return [sum(hits[i:i + h]) / h for i in range(0, len(hits) - h + 1)]


def select_horizon(hits: Sequence[int], declared: float,
                   *, candidates: Sequence[int] = HORIZON_CANDIDATES,
                   max_bucket_share: float = MAX_BUCKET_SHARE) -> dict:
    """The shortest candidate whose own bucket distribution is not
    concentrated past `max_bucket_share`, with the measured concentration
    beside it. **Where no candidate clears the rule the longest is taken
    and the row SAYS the rule did not clear** — plant 4 refuses a silent
    fall back to the shortest."""
    tried = []
    for h in candidates:
        shares = window_shares(hits, h)
        if not shares:
            tried.append({"horizon": h, "windows": 0, "peak_bucket": None})
            continue
        counts: Dict[str, int] = {}
        for s in shares:
            b = bucket_of(s, declared)
            counts[b] = counts.get(b, 0) + 1
        peak = max(counts.values()) / len(shares)
        tried.append({"horizon": h, "windows": len(shares),
                      "peak_bucket": round(peak, 6),
                      "counts": dict(sorted(counts.items()))})
        if peak <= max_bucket_share:
            return {"horizon": h, "rule_cleared": True, "tried": tried,
                    "basis": (f"shortest of {tuple(candidates)} whose own "
                              f"bucket distribution puts at most "
                              f"{max_bucket_share} of windows in one bucket "
                              f"(measured {peak:.3f} at {h} bars)")}
    usable = [t for t in tried if t["peak_bucket"] is not None]
    if not usable:
        return {"horizon": None, "rule_cleared": False, "tried": tried,
                "basis": ("no candidate horizon fits inside the labelled "
                          "series; no forecast is made")}
    longest = usable[-1]
    return {"horizon": longest["horizon"], "rule_cleared": False,
            "tried": tried,
            "basis": (f"NO candidate cleared the {max_bucket_share} "
                      f"concentration rule (best {min(t['peak_bucket'] for t in usable):.3f}); "
                      f"the LONGEST usable horizon {longest['horizon']} is "
                      "taken and the rule's failure is stated, never a "
                      "silent fall back to the shortest")}


def share_forecast(hits: Sequence[int], horizon: int, declared: float) -> dict:
    """A distribution over the bucket the NEXT `horizon` bars' tail share
    will fall in, fitted on this series' own window history under
    Dirichlet(1) add-one so no bucket is ever impossible (line 8's pool
    rule). DERIVED FROM DATA at every sweep."""
    shares = window_shares(hits, horizon)
    counts = {b: 0 for b in BUCKETS}
    for s in shares:
        counts[bucket_of(s, declared)] += 1
    n = len(shares)
    probs = {b: (counts[b] + 1.0) / (n + len(BUCKETS)) for b in BUCKETS}
    point = max(BUCKETS, key=lambda b: (probs[b], -BUCKETS.index(b)))
    return {"probs": {b: round(p, 6) for b, p in probs.items()},
            "point": point, "fitted_windows": n, "counts": counts,
            "horizon_bars": int(horizon),
            "pool_probs": uniform(),
            "basis": (f"empirical over {n} overlapping {horizon}-bar window(s) "
                      "of this instrument's own labelled history under "
                      f"Dirichlet(1); pool baseline is uniform 1/{len(BUCKETS)}. "
                      "The windows OVERLAP, so they are not independent "
                      "observations and the fit is a base rate, not a "
                      "confidence statement")}


def uniform() -> Dict[str, float]:
    return {b: 1.0 / len(BUCKETS) for b in BUCKETS}


def classify_bucket(point: Optional[str], actual: Optional[str]) -> Tuple[str, str]:
    """§25's class on the bucket point. The buckets are ORDERED by tail
    share, so a miss has a direction: landing in a fuller bucket than
    forecast is BETTER for a label that was under-covering."""
    if actual is None:
        return INCONCLUSIVE, "the horizon window is not yet complete"
    if point not in BUCKETS or actual not in BUCKETS:
        return INVALID, f"point {point!r} or actual {actual!r} outside {BUCKETS}"
    if point == actual:
        return AS_EXPECTED, ""
    return ((BETTER, "") if BUCKETS.index(actual) > BUCKETS.index(point)
            else (WORSE, ""))


# -------------------------------------------------------------- the probes

def absent_parameters() -> List[dict]:
    """The sub-classes of D7 §4's first row this estate holds NO parameter
    for, each with what it holds instead. Measured 2026-10-09 by grep over
    `adaptive_apex/`, `scripts/` and `config/`. **Recorded so a generator
    covering one parameter cannot read as a covered class.**"""
    return [
        {"sub_class": "volatility-conditioned sizing", "status": ABSENT,
         "why": ("no parameter in this estate conditions size on volatility. "
                 "What it holds instead: `testing/evidence_sizing."
                 "KELLY_FRACTION` (a RULING — re-opening a settled ruling is "
                 "not a proposal), `config/system.yaml`'s flat "
                 "`max_position_size`, and the evidence shrink "
                 "t^2/(1+t^2). Measured 2026-10-09 by grep over "
                 "adaptive_apex, scripts and config")},
        {"sub_class": "signal decay", "status": ABSENT,
         "why": ("no adaptable decay constant. `alpha/ema_regime_v3."
                 "LOOKBACK_BARS` is a signal WINDOW, and changing a "
                 "strategy's lookback is a specification act under the "
                 "registry's pre-registration discipline, not a D7 "
                 "parameter adaptation. The decay RESPONSE is owned by "
                 "T-R14 through `research/decay_monitor.py`, which holds "
                 "no constant to propose about")},
    ]


def probe_min_history(hits_by_instrument: Mapping[str, Sequence[int]]) -> dict:
    """`min_history`: the bars withheld before the first label. The
    occasion is an instrument that gets NO labels, which a newly admitted
    short series produces (`prospecting/catalogue_discovery.py` can
    admit one). Reports the figure rather than nothing when it does not
    fire."""
    live = live_default("min_history")
    unlabelled = sorted(k for k, v in hits_by_instrument.items() if not v)
    thin = sorted((len(v), k) for k, v in hits_by_instrument.items() if v)
    row = {"parameter": LIVE_MIN_HISTORY_PARAMETER, "current_value": float(live),
           "instruments": len(hits_by_instrument),
           "unlabelled": unlabelled,
           "thinnest": ({"instrument": thin[0][1], "labelled_bars": thin[0][0]}
                        if thin else None)}
    if unlabelled:
        row.update(status=RAISE, why=(
            f"{len(unlabelled)} instrument(s) get no label at all at "
            f"min_history={live:g}: {', '.join(unlabelled[:5])}"))
    else:
        row.update(status=NO_OCCASION, why=(
            f"every instrument is labelled at min_history={live:g}; thinnest "
            f"{thin[0][1]} at {thin[0][0]} labelled bar(s)" if thin else
            "no instrument carried a series at all"))
    return row


def probe_vol_quantile(instrument: str, series: Sequence[Mapping], *,
                       alpha: float = COVERAGE_ALPHA,
                       median_floor: float = MEDIAN_FLOOR) -> dict:
    """One instrument's verdict on the live calm/volatile boundary:
    RAISE with a draft, DECLINE with the contradiction, or NO_OCCASION
    with the statistic that did not clear."""
    q = float(live_default("vol_quantile"))
    declared = 1.0 - q
    ts, hits = hit_sequence(series, q)
    seen = {"instrument": instrument, "parameter": LIVE_PARAMETER,
            "current_value": q, "declared_share": declared,
            # F60: the labeller every figure on this row was made with;
            # `_score` re-derives under the same one.
            "labeller_version": LABELLER_VERSION,
            "labelled_bars": len(hits),
            "first_labelled": (ts[0] if ts else None),
            "last_labelled": (ts[-1] if ts else None)}
    if not hits:
        return dict(seen, status=NO_OCCASION, hits=None,
                    why=("the live labeller returns no label for this series "
                         f"(min_history={live_default('min_history'):g}); "
                         "min_history is the probe for that, not this one"))
    cov = coverage_test(hits, declared, alpha=alpha)
    dft = drift(hits)
    seen.update(coverage=cov, drift=dft)
    if cov.get("untestable"):
        return dict(seen, status=UNTESTABLE, why=str(cov["why"]))
    if not cov["significant"]:
        return dict(seen, status=NO_OCCASION,
                    why=("no occasion: " + str(cov["why"])))
    restoring = restoring_quantile(series, declared)
    seen["restoring_value"] = (round(restoring, 6) if restoring is not None else None)
    if restoring is None:
        return dict(seen, status=DECLINE,
                    why=("the coverage deviation is significant but no "
                         "quantile restores the declared share on this "
                         "window; nothing is proposed"))
    if restoring < median_floor:
        return dict(seen, status=DECLINE,
                    why=(f"THE CONTRADICTION, recorded rather than resolved: "
                         f"the realised share is {cov['realised_share']:.4f} "
                         f"against a declared {declared:.4f} (adjusted LR "
                         f"{cov['adjusted_lr']:.2f} > "
                         f"{cov['critical_value']:.4f}), and the value that "
                         f"would restore it is {restoring:.4f} — BELOW the "
                         f"median floor {median_floor}. {MEDIAN_FLOOR_BASIS}. "
                         "On this instrument the boundary cannot be "
                         "recalibrated to its declared share without asking "
                         "the volatile states to name the median or more, so "
                         "nothing is proposed. R4 clause (a): the "
                         "contradiction IS the finding"),
                    median_floor=median_floor,
                    median_floor_basis=MEDIAN_FLOOR_BASIS)
    hz = select_horizon(hits, declared)
    if hz["horizon"] is None:
        return dict(seen, status=DECLINE, horizon=hz,
                    why=("the occasion holds and the restoring value is "
                         "admissible, but no candidate horizon fits inside "
                         "the labelled series, so the proposal would carry "
                         "no scorable claim"))
    _, hits_proposed = hit_sequence(series, restoring)
    draft = dict(
        seen,
        status=RAISE,
        horizon=hz,
        proposed_value=round(restoring, 6),
        proposed_config={LIVE_PARAMETER: round(restoring, 6)},
        median_floor=median_floor, median_floor_basis=MEDIAN_FLOOR_BASIS,
        d7_class=D7_CLASS_RAISED,
        forecasts={
            "no_change": dict(
                share_forecast(hits, hz["horizon"], declared),
                head=("the bucket the next horizon's tail share falls in, "
                      "under the CURRENT value, if nothing is applied")),
            "if_applied": dict(
                share_forecast(hits_proposed, hz["horizon"], declared),
                head=("the same bucket under the PROPOSED value — scored at "
                      "the horizon by re-running the CAUSAL labeller over "
                      "bars strictly after this proposal. No application is "
                      "needed and no lookahead is possible: the value is "
                      "fixed now and every bar's threshold comes from bars "
                      "before it")),
        },
        basis=(f"the live calm/volatile boundary {LIVE_PARAMETER} = {q:g} "
               f"claims {declared:.2%} of bars are volatile; the realised "
               f"share over {cov['n']} labelled bars is "
               f"{cov['realised_share']:.2%}. Kupiec LR {cov['kupiec_lr']:.1f} "
               f"corrected for serial dependence (rho "
               f"{cov['dependence']['rho']}, inflation "
               f"{cov['dependence']['inflation']}) is "
               f"{cov['adjusted_lr']:.2f} against chi2(1) at alpha {alpha} = "
               f"{cov['critical_value']:.4f}; effective sample "
               f"{cov['n_effective']} of {cov['n']}. First half "
               f"{dft['first_half']} against second half "
               f"{dft['second_half']}, so the cause is "
               + ("DRIFT" if (dft["change"] is not None and dft["change"] < -0.20)
                  else "LEVEL rather than drift") +
               f". The value restoring the declared share is "
               f"{restoring:.4f}, which stays at or above the median floor "
               f"{median_floor} ({MEDIAN_FLOOR_BASIS}). "
               "WHAT THIS PROPOSAL DOES NOT CLAIM: no downstream consumer "
               "criterion is currently failing — the library backtest's "
               "60-bar regime-bucket floor is clear on every cached "
               "instrument (measured 2026-10-09) — so the benefit is "
               "UNPROVEN and the if-applied head is how it gets settled. "
               "The estimation window is NOT this proposal's parameter: it "
               "was bounded by F60 (CL-171) as a code change outside D7's "
               "parameter class, at the depth R-EST-5's out-of-sample "
               "selection chose rather than a blanket shortening, which "
               "Pesaran & Timmermann (2007) refuse because pre-break data "
               "can be optimal to keep; every figure here is under "
               f"labeller {LABELLER_VERSION}"),
    )
    return draft


def generate(*, series_by_instrument: Mapping[str, Sequence[Mapping]],
             alpha: float = COVERAGE_ALPHA,
             median_floor: float = MEDIAN_FLOOR) -> dict:
    """The generator, pure. One probe per instrument on the boundary, one
    estate-wide probe on `min_history`, and the two ABSENT sub-classes —
    returning what to raise, what was declined and why, and what the
    estate holds no parameter for."""
    probes = [probe_vol_quantile(k, series_by_instrument[k], alpha=alpha,
                                 median_floor=median_floor)
              for k in sorted(series_by_instrument)]
    hits = {}
    q = float(live_default("vol_quantile"))
    for k in sorted(series_by_instrument):
        _, h = hit_sequence(series_by_instrument[k], q)
        hits[k] = h
    mh = probe_min_history(hits)
    raise_ = [p for p in probes if p["status"] == RAISE]
    if mh["status"] == RAISE:
        raise_ = raise_ + [mh]
    declined = [{"instrument": p.get("instrument"),
                 "parameter": p.get("parameter"), "status": p["status"],
                 "why": p["why"]}
                for p in probes if p["status"] != RAISE]
    if mh["status"] != RAISE:
        declined.append({"instrument": None, "parameter": mh["parameter"],
                         "status": mh["status"], "why": mh["why"]})
    return {"raise": raise_, "declined": declined,
            "absent": absent_parameters(),
            "seen": {"instruments": len(series_by_instrument),
                     "live_value": q,
                     "declared_share": 1.0 - q,
                     "alpha": alpha,
                     "critical_value": round(chi2_1_critical(alpha), 6),
                     "median_floor": median_floor,
                     "d7_class": D7_CLASS_VERBATIM,
                     "probes": len(probes) + 1,
                     "statement": (f"{len(raise_)} raise, "
                                   f"{len(declined)} declined, "
                                   f"{len(absent_parameters())} sub-class(es) "
                                   "with no parameter in this estate")}}


# ------------------------------------------------------------------- seam

class RegimeProposalSeam:
    """One sweep-end step: resolve what is due, offer it to the A4 gate,
    raise what the evidence supports, write the campaign row."""

    def __init__(self, record_path, *, run_on: str,
                 tick_ordinal: Optional[int] = None) -> None:
        self.record = Path(record_path)
        self.run_on = str(run_on)[:10]
        self.tick = tick_of(self.run_on)
        self.tick_ordinal = tick_ordinal
        self.rows = _jsonl(self.record)
        self._seq = max((int(r.get("seq", 0)) for r in self.rows), default=0) + 1
        self.ledger = AdaptiveProposalLedger(
            PredictionLedger(CandidateLedger(), scorer=None),
            environment=ENVIRONMENT, stage=STAGE)

    # ------------------------------------------------------------- state

    def _write(self, row: dict) -> dict:
        row = dict(row, seq=self._seq, run_on=self.run_on)
        self._seq += 1
        _append(self.record, row)
        self.rows.append(row)
        return row

    def raised(self) -> Dict[str, dict]:
        return {r["proposal_id"]: r for r in self.rows if r.get("kind") == "raised"}

    def open_ids(self) -> List[str]:
        resolved = {r.get("proposal_id") for r in self.rows
                    if r.get("kind") == "resolved"}
        return [pid for pid in self.raised() if pid not in resolved]

    def open_for(self, instrument: Optional[str], parameter: str) -> Optional[str]:
        for pid in self.open_ids():
            r = self.raised()[pid]
            if r.get("parameter") == parameter and r.get("instrument") == instrument:
                return pid
        return None

    # -------------------------------------------------------------- step

    def step(self, *, series_by_instrument: Mapping[str, Sequence[Mapping]]) -> dict:
        resolved = self.resolve_due(series_by_instrument)
        raised = self.raise_from(series_by_instrument=series_by_instrument)
        return self.campaign_row(resolved=resolved, raised=raised)

    def resolve_due(self, series_by_instrument: Mapping[str, Sequence[Mapping]]
                    ) -> List[dict]:
        """Every open proposal whose horizon this run has reached: offer it
        to the A4 gate (REFUSED at A1 — the containment evidence), then
        score BOTH heads against the bars that actually arrived.

        **The horizon window is bars strictly after the proposal's own last
        labelled bar**, so no bar the forecast was fitted on is scored.
        """
        out = []
        for pid in self.open_ids():
            r = self.raised()[pid]
            if self.tick < int(r["horizon_tick"]):
                continue
            offered = self._offer(pid, r)
            self._write(offered)
            series = series_by_instrument.get(r.get("instrument"))
            scores = self._score(r, series)
            out.append(self._write({
                "kind": "resolved", "proposal_id": pid,
                "instrument": r.get("instrument"), "parameter": r["parameter"],
                "tick": self.tick, "horizon_tick": r["horizon_tick"],
                "scores": scores}))
        return out

    def _offer(self, pid: str, r: Mapping) -> dict:
        """Rebuild the proposal in the estate's own ledger so the refusal
        comes from the module that owns the A4 gate, not from here."""
        try:
            self.ledger.propose(
                proposal_id=pid, parameter=r["parameter"],
                current_value=r["current_value"],
                proposed_value=r["proposed_value"], basis=r["basis"],
                tick=int(r["tick"]), horizon_tick=int(r["horizon_tick"]))
            outcome = self.ledger.apply(pid, authority_held=AUTHORITY_HELD,
                                        tick=self.tick)
            return {"kind": "offered", "proposal_id": pid, "tick": self.tick,
                    "authority_held": AUTHORITY_HELD.value,
                    "event": outcome.event, "applied": outcome.applied,
                    "refusal_reason": outcome.refusal_reason,
                    "record_fields": outcome.record_fields}
        except AdaptiveProposalMisuse as exc:
            return {"kind": "offered", "proposal_id": pid, "tick": self.tick,
                    "authority_held": AUTHORITY_HELD.value, "event": "MISUSE",
                    "applied": False,
                    "refusal_reason": f"{type(exc).__name__}: {exc}"}

    def _score(self, r: Mapping, series: Optional[Sequence[Mapping]]) -> dict:
        declared = float(r["declared_share"])
        horizon = int(r["horizon_bars"])
        after = str(r.get("last_labelled") or "")
        if not series:
            return {head: {"class": INCONCLUSIVE,
                           "why": "the instrument's series is absent at the horizon"}
                    for head in ("no_change", "if_applied")}
        scores = {}
        # F60: re-derive under the labeller the row was MADE with. A row
        # without the field predates it, and every such row was written
        # under the unbounded labeller — FILTERED-1 — which is DERIVED from
        # the record: the field was added in the same act as the bound.
        made_with = str(r.get("labeller_version") or "FILTERED-1")
        for head, q in (("no_change", float(r["current_value"])),
                        ("if_applied", float(r["proposed_value"]))):
            ts, hits = hit_sequence(series, q, labeller=made_with)
            fresh = [h for t, h in zip(ts, hits) if str(t) > after]
            fc = r["forecasts"][head]
            if len(fresh) < horizon:
                scores[head] = {
                    "class": INCONCLUSIVE, "bars_after_proposal": len(fresh),
                    "horizon_bars": horizon,
                    "why": (f"{len(fresh)} bar(s) after the proposal against a "
                            f"{horizon}-bar horizon; recorded, never scored as "
                            "a pass")}
                continue
            actual_share = sum(fresh[:horizon]) / horizon
            actual = bucket_of(actual_share, declared)
            cls, why = classify_bucket(fc["point"], actual)
            scores[head] = {
                "actual_share": round(actual_share, 6), "actual": actual,
                "point": fc["point"],
                "brier": round(brier(fc["probs"], actual, BUCKETS), 6),
                "pool_brier": round(brier(uniform(), actual, BUCKETS), 6),
                "log_score": round(log_score(fc["probs"], actual), 6),
                "class": cls, "why": why,
                "bars_after_proposal": len(fresh),
                "labeller_version": made_with,
                "basis": (f"the first {horizon} labelled bar(s) strictly after "
                          f"{after}, relabelled causally at q={q:g} under "
                          f"{made_with}; no bar the forecast was fitted on "
                          "is scored")}
        return scores

    def raise_from(self, *, series_by_instrument: Mapping[str, Sequence[Mapping]]
                   ) -> List[dict]:
        gen = generate(series_by_instrument=series_by_instrument)
        raised = []
        considered = {"kind": "considered", "tick": self.tick,
                      "tick_ordinal": self.tick_ordinal,
                      "seen": gen["seen"], "declined": gen["declined"],
                      "absent": gen["absent"], "raised": [],
                      "not_raised_open": []}
        for d in gen["raise"]:
            instrument = d.get("instrument")
            parameter = d["parameter"]
            open_id = self.open_for(instrument, parameter)
            if open_id:
                considered["not_raised_open"].append(
                    {"instrument": instrument, "parameter": parameter,
                     "open_proposal": open_id})
                continue
            pid = proposal_id(self.run_on, instrument or "estate", parameter)
            hz = d.get("horizon") or {}
            horizon_bars = int(hz.get("horizon") or 0)
            if horizon_bars <= 0:
                considered["declined"].append(
                    {"instrument": instrument, "parameter": parameter,
                     "status": DECLINE,
                     "why": ("no horizon was selected, so the proposal would "
                             "carry no scorable claim")})
                continue
            row = {
                "kind": "raised", "proposal_id": pid,
                "tick": self.tick, "tick_ordinal": self.tick_ordinal,
                # The horizon TICK is a calendar bound on when the claim may
                # be read; the horizon BARS are the claim's own unit. A bar
                # is not a day on a series with gaps, so both ride and the
                # scoring uses the BARS.
                "horizon_tick": self.tick + horizon_bars,
                "horizon_bars": horizon_bars,
                "horizon_basis": hz.get("basis"),
                "horizon_rule_cleared": hz.get("rule_cleared"),
                "environment": ENVIRONMENT.value, "stage": STAGE,
                "authority_held": AUTHORITY_HELD.value,
                "instrument": instrument, "parameter": parameter,
                "current_value": d["current_value"],
                "proposed_value": d["proposed_value"],
                "proposed_config": d["proposed_config"],
                "declared_share": d["declared_share"],
                "last_labelled": d.get("last_labelled"),
                "labelled_bars": d.get("labelled_bars"),
                "coverage": d.get("coverage"), "drift": d.get("drift"),
                "median_floor": d.get("median_floor"),
                "median_floor_basis": d.get("median_floor_basis"),
                "d7_class": d.get("d7_class", D7_CLASS_RAISED),
                "basis": d["basis"],
                "forecasts": d["forecasts"],
                "their_route": ("none: the calm/volatile boundary has no "
                                "counterparty; §25's their-route is declared "
                                "unmeasurable for a labelling parameter, as "
                                "line 8 declared it for a cell"),
                "how_to_decide": ("python scripts/proposal_decide.py --id "
                                  f"{pid} --disposition applied|refused --by "
                                  "<name> --on <date> --note <the act>; and "
                                  "applying it is a code change to "
                                  "`filtered_labels`' default, which only "
                                  "Hussain rules"),
            }
            self._write(row)
            raised.append(row)
            considered["raised"].append(pid)
        self._write(considered)
        return raised

    def campaign_row(self, *, resolved: Sequence[Mapping],
                     raised: Sequence[Mapping]) -> dict:
        rep = summarise(self.rows)
        return self._write({"kind": "campaign", "tick": self.tick,
                            "tick_ordinal": self.tick_ordinal,
                            "resolved_now": [r["proposal_id"] for r in resolved],
                            "raised_now": [r["proposal_id"] for r in raised],
                            "totals": rep["totals"], "skill": rep["skill"],
                            "classes": rep["classes"]})


# ---------------------------------------------------------------- report

def summarise(rows: Sequence[Mapping]) -> dict:
    raised = [r for r in rows if r.get("kind") == "raised"]
    resolved = [r for r in rows if r.get("kind") == "resolved"]
    offered = [r for r in rows if r.get("kind") == "offered"]
    resolved_ids = {r["proposal_id"] for r in resolved}
    open_ids = [r["proposal_id"] for r in raised
                if r["proposal_id"] not in resolved_ids]
    skill: Dict[str, dict] = {}
    classes: Dict[str, Dict[str, int]] = {"no_change": {}, "if_applied": {}}
    for head in ("no_change", "if_applied"):
        m, p = [], []
        for r in resolved:
            s = (r.get("scores") or {}).get(head) or {}
            if s.get("brier") is not None and s.get("pool_brier") is not None:
                m.append(float(s["brier"]))
                p.append(float(s["pool_brier"]))
            if s.get("class"):
                classes[head][s["class"]] = classes[head].get(s["class"], 0) + 1
        sk = (1.0 - (sum(m) / len(m)) / (sum(p) / len(p))) if m and sum(p) else None
        skill[head] = {"skill": (round(sk, 4) if sk is not None else None),
                       "n_scored": len(m)}
    return {
        "totals": {
            "raised": len(raised), "open": len(open_ids),
            "resolved": len(resolved),
            "refused_by_gate": sum(1 for o in offered
                                   if o.get("event") == ADAPTIVE_PROPOSAL_REFUSED),
            "applied_by_gate": sum(1 for o in offered if o.get("applied")),
            "considered": sum(1 for r in rows if r.get("kind") == "considered"),
        },
        "open_ids": open_ids,
        # `n_scored` on the no_change head is what `milestone_score` reads for
        # measure 7, so the key name matches the universe class's: one reader,
        # two records, the same shape.
        "skill": dict(skill, n_scored=skill["no_change"]["n_scored"],
                      no_change=skill["no_change"]["skill"]),
        "classes": classes,
    }


def record_report(record_path) -> dict:
    """What the nightly reads: the totals, the open proposals with their
    horizons, the last considered reason, and calibration on both heads
    against the uniform baseline."""
    rows = _jsonl(record_path)
    rep = summarise(rows)
    raised = {r["proposal_id"]: r for r in rows if r.get("kind") == "raised"}
    rep["open"] = [{"proposal_id": pid,
                    "instrument": raised[pid].get("instrument"),
                    "parameter": raised[pid].get("parameter"),
                    "horizon_bars": raised[pid].get("horizon_bars"),
                    "raised_on": raised[pid].get("run_on")}
                   for pid in rep["open_ids"]]
    considered = [r for r in rows if r.get("kind") == "considered"]
    rep["last_considered"] = considered[-1] if considered else None
    rep["last_run_on"] = max((r.get("run_on") or "" for r in rows), default=None)
    return rep
