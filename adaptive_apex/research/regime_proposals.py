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
from adaptive_apex.governance.locked_append import open_append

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
#: A FIFTH status (F87 / CL-295, 2026-11-13): the whole history deviates but
#: the bars the live labeller still holds do not. "No occasion" would hide
#: that the whole-history statistic cleared; RAISE would name a value that is
#: wrong going forward. Not milestone_score's STALE (a record's age).
STALE_EVIDENCE = "STALE_EVIDENCE"

#: THE OCCASION'S EVIDENCE WINDOW (F87 / CL-295, 2026-11-13). The live
#: labeller sets each bar's threshold from its last `labeller_depth` bars
#: (F60), so a hit labelled more than one depth ago was made by a threshold
#: sample the labeller no longer holds. The occasion must hold on the WHOLE
#: history (the power the floor above was derived for) AND on the last
#: EVIDENCE_DEPTH labelled bars, and the restoring value is computed on those
#: bars alone. IMPORTED, never restated: `labeller_depth(LABELLER_VERSION)`,
#: so the window follows the labeller. Rule E of
#: `scripts/mc_f87_occasion_window.py`, chosen there by the rule its note
#: registered before the run (`research/R-CL295-occasion-evidence-window.md`
#: §0.1): the depth window ALONE (rule B) opened an arm on 0.675 of unchanged
#: worlds, a sliding window looked at every sweep; the conjunction opens none
#: there and quiets the stale re-raise.
EVIDENCE_DEPTH = labeller_depth(LABELLER_VERSION)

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
    """The record's rows. F32 / CL-739: through `governance.jsonl_rows`, the
    estate's guarded reader (CL-544), because the live regime loop now imports
    this module and a hard stop's NUL tail must not stop it. `strict=False`
    keeps the old rule: a line that is not JSON is skipped, and now named."""
    from adaptive_apex.governance import jsonl_rows as _JR
    return _JR.rows(Path(path), strict=False)


def _append(path, row: Mapping) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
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
                       lo: float = 0.02, hi: float = 0.98,
                       last: Optional[int] = None) -> Optional[float]:
    """The `vol_quantile` whose realised tail share equals `target` on
    THIS window, found by bisection on the live labeller itself.

    A fixed number of halvings, so the result is a pure function of the
    series and two runs agree to the bit. Monotone by construction: a
    lower quantile is a lower threshold, so the share can only rise.

    `last` (F87 / CL-295): the share is read over the last `last` labelled
    bars only — the labeller still runs over the WHOLE series, so every
    bar's threshold is the one it really had. None reads every labelled bar.
    """
    if not 0.0 < target < 1.0:
        raise RegimeProposalMisuse(f"target share {target!r} outside (0,1)")
    for _ in range(int(halvings)):
        mid = (lo + hi) / 2.0
        _, h = hit_sequence(series, mid)
        if last is not None:
            h = h[-int(last):]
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


# ------------------------------------------- D7 §3.2: the computed arm

#: D7 §3.2 (RATIFIED by Hussain, "ratified", ledger addendum 796; text in
#: `research/R-ADOPT-UNDER-COOLDOWN.md` §8, landed in the vault's D7 note).
#: This class's effect is COMPUTABLE from market data whatever value runs
#: (§3.2 clause 1), so its arm is computed and NOTHING is adopted: the
#: incumbent's and the proposal's hit sequences are both re-derived by the
#: causal labeller over bars strictly after the proposal.
#:
#: The three numbers, registered before any arm opens and never changed for
#: an arm (clause 2). WINDOW: 3,767 labelled bars — DERIVED in
#: `scripts/mc_adopt_under_cooldown.derived_window`: the median measured hit
#: inflation 24.3 (R-F59 §3.2), the declared share 0.30, the material move
#: 0.10 (F59 §7, a priori), power 0.80 at the FIRST decision's spent alpha;
#: named in addendum 796 item (2). `tests/test_f87_occasion_window.py` pins
#: it equal to that gate's `W_REP`. COOLDOWN: equal to the window (§3.2
#: clause 2, ratified text). CRITERION: replication, below.
ARM_WINDOW_BARS = 3767
ARM_COOLDOWN_BARS = ARM_WINDOW_BARS
#: The family alpha of §43's kill criterion (clause 3), imported.
FAMILY_ALPHA = KC4_SIGNIFICANCE_LEVEL
KEPT, REVERTED = "KEPT", "REVERTED"


def spent_alpha(k: int, *, alpha: float = FAMILY_ALPHA) -> float:
    """The k-th decision ever taken on the parameter, across every
    instrument, is tested at alpha * 6 / (pi^2 k^2); the series sums to
    alpha (§3.2 clause 3, ratified text; the gate's `spent_alpha`, pinned equal).
    """
    if int(k) < 1:
        raise RegimeProposalMisuse(f"decision index {k!r} must be 1 or more")
    return alpha * 6.0 / (math.pi ** 2 * int(k) * int(k))


def _lag1(xs: Sequence[float]) -> float:
    n = len(xs)
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs)
    if v <= 0:
        return 0.0
    return sum((xs[i] - m) * (xs[i + 1] - m) for i in range(n - 1)) / v


def replication_keep(hits: Sequence[int], declared: float, *,
                     proposes_lower: bool, alpha_k: float) -> dict:
    """§3.2 clause 2's KEEP CRITERION: the deviation the proposal predicted
    RECURS, one-sided, on the window's bars and no others. A proposal to
    LOWER the quantile says the incumbent under-covers, so the incumbent's
    share over the window must lie below the declared share; the variance is
    inflated by the window's own lag-1 autocorrelation, (1+r)/(1-r).

    Ported from `scripts/mc_adopt_under_cooldown.one_sided`, the criterion
    the ratified gate ran (§3.2 clause 2's keep criterion, ratified text);
    the test pins the verdict equal."""
    n = len(hits)
    if n == 0:
        raise RegimeProposalMisuse("an empty window decides nothing")
    mean = sum(hits) / n
    var = sum((x - mean) ** 2 for x in hits) / n
    out = {"n": n, "share": round(mean, 6), "declared_share": declared,
           "alpha_k": alpha_k, "side": ("below" if proposes_lower else "above")}
    if var <= 0:
        return dict(out, kept=False, z=None, critical=None,
                    why=("the window's hits never vary, so the criterion has "
                         "no variance to test against; REVERTED rather than "
                         "kept on an untestable window"))
    r = min(max(_lag1(hits), 0.0), 0.999)
    se = math.sqrt(var * (1 + r) / (1 - r) / n)
    z = ((declared - mean) if proposes_lower else (mean - declared)) / se
    crit = statistics.NormalDist().inv_cdf(1 - alpha_k)
    return dict(out, kept=bool(z > crit), z=round(z, 6), lag1=round(r, 6),
                critical=round(crit, 6),
                why=(f"incumbent share {mean:.4f} over {n} bars against "
                     f"declared {declared:.4f}, one-sided {out['side']}, "
                     f"lag-1 {r:.3f}: z {z:.3f} against {crit:.3f} at the "
                     f"spent alpha {alpha_k:.6f}"))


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
    # F87 / CL-295: the deviation must also hold on the bars the labeller
    # still holds, and the restoring value is read on those bars alone.
    depth = EVIDENCE_DEPTH
    last = depth if (depth is not None and len(hits) > depth) else None
    recent = hits[-last:] if last else hits
    cov_recent = coverage_test(recent, declared, alpha=alpha) if last else cov
    seen["evidence_window"] = {
        "bars": len(recent), "depth": depth, "first": ts[-len(recent)],
        "whole_history": last is None,
        "basis": (f"the last {depth} labelled bars, the live labeller "
                  f"{LABELLER_VERSION}'s own threshold depth "
                  "(`labeller_depth`, imported); F87 / CL-295")}
    seen["coverage_recent"] = cov_recent
    if cov_recent.get("untestable"):
        return dict(seen, status=UNTESTABLE,
                    why=("the whole history deviates, and on the labeller's "
                         f"own last {len(recent)} bars " + str(cov_recent["why"])))
    if not cov_recent["significant"]:
        return dict(seen, status=STALE_EVIDENCE,
                    why=(f"STALE EVIDENCE: the whole history deviates "
                         f"(realised {cov['realised_share']:.4f}, adjusted LR "
                         f"{cov['adjusted_lr']:.2f}) but the last "
                         f"{len(recent)} labelled bars, the labeller's own "
                         f"depth, do not (realised "
                         f"{cov_recent['realised_share']:.4f}, "
                         f"{cov_recent['why']}). The deviation sits in bars "
                         "labelled by threshold samples the labeller no "
                         "longer holds; a value restoring it would be wrong "
                         "going forward, so nothing is proposed"))
    restoring = restoring_quantile(series, declared, last=last)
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
               f". On the labeller's own last {len(recent)} labelled bars the "
               f"share is {cov_recent['realised_share']:.2%} and the deviation "
               f"holds there too (F87 / CL-295: evidence the labeller no "
               f"longer holds does not raise). The value restoring the "
               f"declared share ON THOSE BARS is "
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


# ------------------------------------------------- the series (F32 / CL-733)
#
# THE GAP, NAMED BEFORE THE BUILD (R3). The sweep priced its universe through
# `scripts/run_specifications.load_prices()`, which opens
# `artifacts/crypto_group_a_prices_raw.csv`: a file written once on
# 2026-08-25 that nothing rewrites. Addendum 132 (operator, 2026-08-28) had
# already retired price files on disk - "No loop code opens a price file
# directly any more" - and named `data_vendors/market_data.py` the one door;
# this reader never moved. In its absence every proposal sat after the file's
# last bar, so at its horizon `_score` found zero bars and the proposal was
# resolved INCONCLUSIVE for good: S1-7 could never read MET whatever its rule.
#
# WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE. "Scorable" needs only bars
# after the proposal. This also (i) applies R-TB-4 through
# `series/trusted_series.trusted_reading`, the creation loop's own consumer
# rule, so a bar still forming at the fetch is never scored as an outcome -
# MEASURED 2026-11-16: the frozen file's ETH-USD 2026-08-25 close is 2.7% off
# the vendor's closed bar, the forming-bar fault exactly; (ii) records per
# instrument what was read, its newest trusted bar and what was excluded, so
# a stale cache is visible on the sweep's own row; and (iii) defers rather
# than burns a due proposal whose window the series does not yet cover
# (`window_short`, R-CL733-1 provisional).
#
# IT FETCHES ONLY ON A MISS. Keeping the cache current is the tester's
# `testing/bar_refresh.py` and the creation loop's job, and the vendor memory
# they share governs every ask; a second refresher here would duplicate both.
# MEASURED 2026-11-16: all ten Group A dailies in `data/cache/` were fetched
# that day and end 2026-11-15 or 2026-11-16.

#: The regime loop's instruments are EODHD crypto composites (market_data's
#: own docstring: "crypto composites (``BTC-USD.CC``)").
SERIES_INTERVAL = "1d"


def vendor_symbol(instrument: str) -> str:
    """`BTC-USD` -> `BTC-USD.CC`; a symbol already carrying an exchange
    suffix is returned as it is."""
    s = str(instrument)
    return s if "." in s else f"{s}.CC"


def load_series(instruments: Sequence[str], *, fetched_on: str,
                get_bars=None, trusted_reading=None,
                refresh: bool = False) -> dict:
    """The sweep's series, through the ruled data layer, trusted prefix only.

    Returns `{"series": {instrument: [{"ts", "close"}, ...]}, "missing":
    [instrument, ...], "readings": {instrument: {...}}}`. A failed read is a
    MISSING instrument with its reason recorded, never a stopped sweep.
    `get_bars` and `trusted_reading` are injectable so the tests and the
    gate run offline; the defaults are `market_data.get_bars` and
    `trusted_series.trusted_reading`, the creation loop's own pair.
    `refresh` is passed to the data layer only when True (CL-739: the live
    regime loop asks for its dollar leg once a UTC day when it is stale);
    the sweep never sets it.
    """
    if get_bars is None:
        from adaptive_apex.data_vendors.market_data import get_bars
    if trusted_reading is None:
        from adaptive_apex.series.trusted_series import trusted_reading
    series, missing, readings = {}, [], {}
    for inst in instruments:
        sym = vendor_symbol(inst)
        try:
            raw = get_bars({"symbol": sym, "source": "eodhd"},
                           interval=SERIES_INTERVAL, fetched_on=fetched_on,
                           **({"refresh": True} if refresh else {}))
        except Exception as exc:                            # noqa: BLE001
            missing.append(inst)
            readings[inst] = {"symbol": sym, "state": "READ_FAILED",
                              "why": f"{type(exc).__name__}: {str(exc)[:160]}"}
            continue
        tr = trusted_reading(raw, sym, SERIES_INTERVAL)
        kept = list(tr.kept)
        if not kept:
            missing.append(inst)
            readings[inst] = dict(tr.as_dict(), why="no trusted bar")
            continue
        series[inst] = [{"ts": str(d)[:10], "close": float(v)} for d, v in kept]
        readings[inst] = dict(tr.as_dict(), last_trusted=series[inst][-1]["ts"])
    return {"series": series, "missing": missing, "readings": readings}


def window_short(scores: Mapping[str, Mapping]) -> Optional[dict]:
    """The first head whose horizon window the series does not cover, or
    None. An absent series and a window with fewer bars than the horizon are
    both data gaps; any other INCONCLUSIVE is an outcome and is resolved."""
    for head in ("no_change", "if_applied"):
        s = scores.get(head) or {}
        if s.get("class") != INCONCLUSIVE:
            continue
        hb, ba = s.get("horizon_bars"), s.get("bars_after_proposal")
        if hb is None and "absent" in str(s.get("why", "")):
            return {"head": head, "bars_after_proposal": 0, "why": s.get("why")}
        if hb is not None and ba is not None and int(ba) < int(hb):
            return {"head": head, "bars_after_proposal": int(ba), "why": s.get("why")}
    return None


def series_read(got: Mapping) -> dict:
    """The compact per-instrument record of a `load_series` result."""
    out = {}
    for inst, rd in (got.get("readings") or {}).items():
        out[inst] = {k: rd.get(k) for k in ("symbol", "state", "last_trusted",
                                            "bars_in", "bars_excluded", "why")
                     if rd.get(k) is not None}
    return out


def swept_on(record_path, run_on: str) -> bool:
    """Has a sweep already written its campaign row for `run_on`?"""
    day = str(run_on)[:10]
    return any(r.get("kind") == "campaign" and str(r.get("run_on", ""))[:10] == day
               for r in _jsonl(record_path))


def sweep_once(record_path, *, run_on: str, instruments: Sequence[str],
               loader=None) -> dict:
    """One sweep per run day - the scheduled entry (F32 / CL-195, CL-733).

    The creation loop calls this at every sweep end; in `--continuous` that
    is many times a day and the proposal's own unit is the DAY (`tick_of`),
    so a second call on a swept day does nothing and says so. The record
    itself is the guard, so a manual run and the loop cannot both sweep a
    day either. `loader` defaults to `load_series`.
    """
    if swept_on(record_path, run_on):
        return {"skipped": True, "run_on": str(run_on)[:10],
                "why": "a campaign row for this run day is already recorded"}
    got = (loader or load_series)(list(instruments), fetched_on=str(run_on)[:10])
    seam = RegimeProposalSeam(record_path, run_on=run_on,
                              tick_ordinal=tick_of(run_on))
    seam.series_read = series_read(got)
    camp = seam.step(series_by_instrument=got["series"])
    return {"skipped": False, "run_on": seam.run_on, "campaign": camp,
            "missing": got["missing"], "readings": got["readings"]}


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
        decided = self.decide_arms(series_by_instrument)
        raised = self.raise_from(series_by_instrument=series_by_instrument)
        return self.campaign_row(resolved=resolved, raised=raised,
                                 decided=decided)

    # ------------------------------------------------ D7 §3.2: the arm

    def arm_decisions(self) -> Dict[str, dict]:
        return {r["proposal_id"]: r for r in self.rows
                if r.get("kind") == "arm_decided"}

    def open_arms(self) -> List[str]:
        done = self.arm_decisions()
        return sorted(pid for pid, r in self.raised().items()
                      if (r.get("arm") or {}).get("opened") and pid not in done)

    def arm_blocker(self, instrument: Optional[str], parameter: str,
                    series: Optional[Sequence[Mapping]]) -> Optional[str]:
        """Why no arm may open for (instrument, parameter) now, or None.
        One arm at a time; after a decision the instrument is held for the
        registered cooldown, counted in bars after the decided window."""
        for pid in self.open_arms():
            r = self.raised()[pid]
            if r.get("instrument") == instrument and r.get("parameter") == parameter:
                return f"an arm is open for this instrument and parameter: {pid}"
        last = [d for d in self.arm_decisions().values()
                if d.get("instrument") == instrument
                and d.get("parameter") == parameter]
        if last:
            d = max(last, key=lambda x: str(x.get("window_end") or ""))
            end = str(d.get("window_end") or "")
            after = sum(1 for b in (series or ()) if str(b.get("ts")) > end)
            if after < ARM_COOLDOWN_BARS:
                return (f"COOLDOWN: {after} of {ARM_COOLDOWN_BARS} bars since "
                        f"{d['proposal_id']}'s window ended {end} (D7 §3.2 "
                        "clause 2: the cooldown equals the window)")
        return None

    def decide_arms(self, series_by_instrument: Mapping[str, Sequence[Mapping]]
                    ) -> List[dict]:
        """Every open arm whose window has filled is KEPT or REVERTED by the
        registered criterion alone, both arms on the record, no human act
        (§3.2 clause 4). `k` counts every decision ever taken on the
        parameter, across all instruments (clause 3). Nothing is applied: a
        KEPT arm is a PROMOTION CANDIDATE and the released value stands."""
        out = []
        for pid in self.open_arms():
            r = self.raised()[pid]
            arm = r["arm"]
            series = series_by_instrument.get(r.get("instrument"))
            if not series:
                continue
            made_with = str(r.get("labeller_version") or "FILTERED-1")
            after = str(arm["opened_after"])
            w = int(arm["window_bars"])
            ts0, h0 = hit_sequence(series, float(r["current_value"]), labeller=made_with)
            fresh = [(t, h) for t, h in zip(ts0, h0) if str(t) > after]
            if len(fresh) < w:
                continue
            ts1, h1 = hit_sequence(series, float(r["proposed_value"]), labeller=made_with)
            fresh1 = [h for t, h in zip(ts1, h1) if str(t) > after][:w]
            window = [h for _, h in fresh[:w]]
            k = 1 + sum(1 for d in self.arm_decisions().values()
                        if d.get("parameter") == r["parameter"])
            a_k = spent_alpha(k)
            crit = replication_keep(
                window, float(r["declared_share"]),
                proposes_lower=float(r["proposed_value"]) < float(r["current_value"]),
                alpha_k=a_k)
            verdict = KEPT if crit["kept"] else REVERTED
            out.append(self._write({
                "kind": "arm_decided", "proposal_id": pid,
                "instrument": r.get("instrument"), "parameter": r["parameter"],
                "tick": self.tick, "k": k, "alpha_k": round(a_k, 8),
                "verdict": verdict, "promotion_candidate": verdict == KEPT,
                "applied": False,
                "window_bars": w, "window_start": fresh[0][0],
                "window_end": fresh[w - 1][0],
                "arms": {"incumbent": {"value": r["current_value"],
                                       "share": crit["share"]},
                         "proposed": {"value": r["proposed_value"],
                                      "share": round(sum(fresh1) / len(fresh1), 6)}},
                "criterion": crit, "labeller_version": made_with,
                "basis": ("D7 §3.2 (addendum 796): computed arm, nothing "
                          f"adopted; the {w} labelled bars strictly after "
                          f"{after}; decision {k} on {r['parameter']} across "
                          f"all instruments at alpha {FAMILY_ALPHA} spent as "
                          "alpha*6/(pi^2 k^2). A KEPT arm is a promotion "
                          "candidate only: promotion is application, A4 "
                          "behind G6 or a separate dated act")}))
        return out

    def resolve_due(self, series_by_instrument: Mapping[str, Sequence[Mapping]]
                    ) -> List[dict]:
        """Every open proposal whose horizon this run has reached: offer it
        to the A4 gate (REFUSED at A1 — the containment evidence), then
        score BOTH heads against the bars that actually arrived.

        **The horizon window is bars strictly after the proposal's own last
        labelled bar**, so no bar the forecast was fitted on is scored.
        """
        out = []
        self.awaiting = []
        offered_ids = {o.get("proposal_id") for o in self.rows
                       if o.get("kind") == "offered"}
        for pid in self.open_ids():
            r = self.raised()[pid]
            if self.tick < int(r["horizon_tick"]):
                continue
            # The A4 offer is made ONCE, on the first sweep at or past the
            # horizon tick, whether or not the window is covered yet: D7 §5's
            # containment evidence is about application at the horizon, not
            # about scoring. A deferred proposal is never offered twice, so
            # `refused_by_gate` counts proposals, not sweeps (CL-733).
            if pid not in offered_ids:
                self._write(self._offer(pid, r))
                offered_ids.add(pid)
            series = series_by_instrument.get(r.get("instrument"))
            scores = self._score(r, series)
            # F32 / CL-733 (PROVISIONAL R-CL733-1): a due proposal whose
            # horizon window the series does not yet cover is NOT resolved.
            # Until 2026-11-16 it was resolved INCONCLUSIVE, permanently, so
            # a sweep that ran before the morning cache refresh, or on a
            # stale file, spent the claim on a data gap rather than on the
            # forecast. It stays open, and this sweep says so by name.
            short = window_short(scores)
            if short:
                self.awaiting.append(self._write({
                    "kind": "awaiting_bars", "proposal_id": pid,
                    "instrument": r.get("instrument"),
                    "parameter": r["parameter"], "tick": self.tick,
                    "horizon_tick": r["horizon_tick"],
                    "horizon_bars": r.get("horizon_bars"),
                    "bars_after_proposal": short.get("bars_after_proposal"),
                    "why": short.get("why"),
                    "rule": ("R-CL733-1 (provisional): a window the series "
                             "does not cover is a data gap, not an outcome; "
                             "the proposal resolves on the first sweep whose "
                             "series covers it")}))
                continue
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
                # F87, 2026-11-13: the probe carried this since F60 but the
                # raised row never did, so `_score` (and the arm) fell back
                # to FILTERED-1 for every row raised under FILTERED-2.
                "labeller_version": d.get("labeller_version"),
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
                # F87, 2026-11-13: this line named `proposal_decide.py` with
                # no class, so the script read the UNIVERSE record and
                # answered "never raised" for every RP- id (R4 clause (a)).
                "how_to_decide": ("the ARM is decided mechanically (D7 §3.2, "
                                  "addendum 796) after "
                                  f"{ARM_WINDOW_BARS} bars; no human act "
                                  "decides it. A KEPT arm is a promotion "
                                  "candidate: python scripts/proposal_decide.py "
                                  f"--class regime --id {pid} --disposition "
                                  "promoted|declined --by <name> --on <date> "
                                  "--note <the act>. Promotion is a code change "
                                  "to `filtered_labels`' default: application, "
                                  "A4 behind G6 or a separate dated act the "
                                  "governance authority rules"),
            }
            series = series_by_instrument.get(instrument)
            blocker = self.arm_blocker(instrument, parameter, series)
            if blocker is None and instrument is not None and d.get("last_labelled"):
                row["arm"] = {
                    "opened": True, "computed": True, "adopted": False,
                    "opened_after": d["last_labelled"],
                    "window_bars": ARM_WINDOW_BARS,
                    "cooldown_bars": ARM_COOLDOWN_BARS,
                    "criterion": "replication",
                    "side": ("below" if d["proposed_value"] < d["current_value"]
                             else "above"),
                    "family": parameter, "family_alpha": FAMILY_ALPHA,
                    "basis": ("D7 §3.2 (addendum 796): a computed arm; the "
                              "three numbers are registered here, before the "
                              "arm's first bar, and never changed for it")}
            else:
                row["arm"] = {"opened": False,
                              "why": (blocker or "no instrument series to "
                                      "compute an arm on")}
            self._write(row)
            raised.append(row)
            considered["raised"].append(pid)
        self._write(considered)
        return raised

    def campaign_row(self, *, resolved: Sequence[Mapping],
                     raised: Sequence[Mapping],
                     decided: Sequence[Mapping] = ()) -> dict:
        rep = summarise(self.rows)
        return self._write({"kind": "campaign", "tick": self.tick,
                            "tick_ordinal": self.tick_ordinal,
                            "resolved_now": [r["proposal_id"] for r in resolved],
                            "raised_now": [r["proposal_id"] for r in raised],
                            "arms_decided_now": [r["proposal_id"] for r in decided],
                            # CL-733: due, but the series does not cover the window yet.
                            "awaiting_bars_now": [r["proposal_id"] for r in
                                                  getattr(self, "awaiting", [])],
                            # CL-733: what each instrument's series was, as read.
                            "series_read": getattr(self, "series_read", None),
                            "arms": rep["arms"],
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
    decided = [r for r in rows if r.get("kind") == "arm_decided"]
    decided_ids = {r["proposal_id"] for r in decided}
    promotions = [r for r in rows if r.get("kind") == "promotion"]
    arms = {
        "opened": sum(1 for r in raised if (r.get("arm") or {}).get("opened")),
        "open": sum(1 for r in raised if (r.get("arm") or {}).get("opened")
                    and r["proposal_id"] not in decided_ids),
        "decided": len(decided),
        "kept": sum(1 for r in decided if r.get("verdict") == KEPT),
        "reverted": sum(1 for r in decided if r.get("verdict") == REVERTED),
        "promoted": sum(1 for r in promotions if r.get("disposition") == PROMOTED),
    }
    return {
        "arms": arms,
        "totals": {
            "raised": len(raised), "open": len(open_ids),
            "resolved": len(resolved),
            "refused_by_gate": sum(1 for o in offered
                                   if o.get("event") == ADAPTIVE_PROPOSAL_REFUSED),
            "applied_by_gate": sum(1 for o in offered if o.get("applied")),
            "considered": sum(1 for r in rows if r.get("kind") == "considered"),
        },
        "open_ids": open_ids,
        # ~~`n_scored` on the no_change head is what `milestone_score` reads for
        # measure 7, so the key name matches the universe class's: one reader,
        # two records, the same shape.~~ (struck 2026-11-17, F53 / CL-740: the
        # milestone scorer no longer reads this key. S1-7 is Rule A, scored on
        # the proposal's OWN claim by `milestone_score.regime_claim` from the
        # `raised` and `resolved` rows. The key stays for the campaign report.)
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


# ------------------------------------------------- promotion, the human act

PROMOTED, DECLINED = "PROMOTED", "DECLINED"


def decide_promotion(record_path, *, proposal_id: str, disposition: str,
                     by: str, on: str, note: str) -> dict:
    """D7 §3.2 clause 4: the arm is decided by the criterion alone; what is
    left to a human is PROMOTION of a KEPT arm to the released copy, which is
    application and stays A4 behind G6 or a separate dated act. This records
    that act (`scripts/proposal_decide.py --class regime`). It applies
    nothing: the act itself is the code change `--note` names.

    REFUSED: an unknown id; an arm never opened or not yet decided; a
    REVERTED arm (the criterion reverted it, and a human may not re-open
    that); a second promotion decision; a blank name or note; a bad date."""
    if disposition not in (PROMOTED, DECLINED):
        raise RegimeProposalMisuse(
            f"disposition must be {PROMOTED} or {DECLINED}, got {disposition!r}")
    if not (by or "").strip():
        raise RegimeProposalMisuse("--by is required: an unsigned decision is not one")
    if not (note or "").strip():
        raise RegimeProposalMisuse(
            "--note is required: name the act (the ruling and the commit) or "
            "the reason for declining")
    day = _day(on).isoformat()
    rows = _jsonl(record_path)
    raised = {r["proposal_id"]: r for r in rows if r.get("kind") == "raised"}
    if proposal_id not in raised:
        raise RegimeProposalMisuse(f"{proposal_id}: never raised on {record_path}")
    if not (raised[proposal_id].get("arm") or {}).get("opened"):
        raise RegimeProposalMisuse(
            f"{proposal_id}: no arm was opened for it, so there is no "
            "decided arm to promote (D7 §3.2: promotion follows a KEPT arm)")
    decided = {r["proposal_id"]: r for r in rows if r.get("kind") == "arm_decided"}
    if proposal_id not in decided:
        raise RegimeProposalMisuse(
            f"{proposal_id}: its arm is still open; it is decided by the "
            "criterion at its window's end, never by a human act")
    if decided[proposal_id].get("verdict") != KEPT:
        raise RegimeProposalMisuse(
            f"{proposal_id}: its arm was {decided[proposal_id].get('verdict')} "
            "by the registered criterion; only a KEPT arm is a promotion "
            "candidate")
    if any(r.get("kind") == "promotion" and r.get("proposal_id") == proposal_id
           for r in rows):
        raise RegimeProposalMisuse(
            f"{proposal_id}: already decided; a second decision would "
            "overwrite the one that is the evidence")
    seq = max((int(r.get("seq", 0)) for r in rows), default=0) + 1
    row = {"kind": "promotion", "seq": seq, "proposal_id": proposal_id,
           "instrument": raised[proposal_id].get("instrument"),
           "parameter": raised[proposal_id].get("parameter"),
           "proposed_value": raised[proposal_id].get("proposed_value"),
           "disposition": disposition, "by": by.strip(), "on": day,
           "note": note.strip(), "run_on": day,
           "basis": ("D7 §3.2 clause 4 (addendum 796): promotion of a KEPT "
                     "arm is application, A4 behind G6 or a separate dated "
                     "act; this row records the act, it applies nothing")}
    _append(record_path, row)
    return row


def promotion_candidates(record_path) -> List[dict]:
    """KEPT arms with no promotion decision yet."""
    rows = _jsonl(record_path)
    done = {r.get("proposal_id") for r in rows if r.get("kind") == "promotion"}
    return [r for r in rows if r.get("kind") == "arm_decided"
            and r.get("verdict") == KEPT and r["proposal_id"] not in done]
