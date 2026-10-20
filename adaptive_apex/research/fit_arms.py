r"""The five fitting arms, on one reserved holdout — the measurement CL-45 and
CL-51 cite, in the tree.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Fault row CL-60 names four
measurements that *"exist only in a session scratchpad — no script or artifact
in the repo, so none can be re-run"*. Two of the four are one experiment:
CL-45's four-arm holdout test (*"Script in the session scratchpad; nothing
written to the repo"*) and CL-51's fifth arm (*"Script `break_five_arms.py`,
session scratchpad — CL-60 applies"*).

**What the system does in their absence.** Both rows carry a verdict —
*"today's default is last on every measure; pooled and the ensemble both beat
it"* — and the ruling each asks for (*"adopting pooled fits is a ruling"*;
*"the merge line (about 0.95) is a ruling"*) has to be made on figures nobody
can recompute. The spec's own words are the counter-hypothesis the experiment
was built to test: `amos_creation_loop_v21.yaml` `family_conventions.fit`
reads *"pooled across instruments (Carver) — EXPERIMENT E1 with kill
criterion; Davey's per-market view is the counter-hypothesis"*, and CL-45
found *"No record of E1 anywhere"*.

WHAT THIS MODULE DOES THAT THE ROWS' REMEDY DOES NOT REQUIRE
=============================================================
* **The ensemble arm calls the SHIPPED station.** *(Dated note 2026-10-20,
  F12 build, CL-326 ruled in addendum 814: the station now trades the
  averaged POSITION; the arm calls it on the cell's member positions, and the
  caller hands the arm the station's stream (`GridStreams.station`), built at
  the cost of every other stream; without it the arm is the old average of net
  streams, `spec_ensemble.average_streams`, labelled as such.)* `spec_ensemble.ensemble` is
  the estate's one implementation of *"consumed as ensemble, never a pick"*
  (R-CL-06) and had zero callers outside tests (CL-51). This arm calls it, so
  the arm's number is the station's own arithmetic rather than a second
  average that could drift from it. **This is not CL-51's wiring**: the LOOP
  still judges a single point, and the 0.95 merge line is still a ruling.
* **The dev/holdout boundary is the loops' own.** `holdout.boundary_for_dated`
  is the single owner CL-95 consolidated eighteen copies into; computing a
  boundary here would make this the nineteenth.
* **It records the shrinkage WEIGHT, not just the shrunk arm's score.** CL-45
  asserts *"James-Stein weight collapsed to 0.00 on the printed cells, so
  partial pooling is pooled with extra steps"*. That claim is only checkable
  if the weight is on the record, so `ArmTable.shrink_weights` carries it per
  family.
* **It states what it did NOT vary.** Cost is a parameter and is recorded, so
  the caller can run both gross and at the registry's charge — Hussain's
  pre-adoption checklist names "cost differences" explicitly, and a single
  gross table cannot answer it.

THE FIVE ARMS, each a different answer to "which parameter is the one object?"
==============================================================================
  static    the family's fixed candidate, `run_specifications.GRIDS[f][1]` —
            what the loop runs today on every instrument.
  fitted    argmax of DEVELOPMENT Sharpe, per instrument. Davey's per-market
            view.
  pooled    argmax of the MEAN development Sharpe across instruments: one
            parameter per family, every instrument. Carver's rule.
  shrunk    partial pooling — each instrument's development score vector
            shrunk toward the pooled mean by a James-Stein weight, then
            argmax. Between the two, by construction.
  ensemble  the equal-weight average of EVERY grid member's returns, with no
            selection at all. The spec's own station.

GRADED RESEARCH, AND BOTH SIDES QUOTED
=======================================
| grade | source | what it says | side |
|---|---|---|---|
| A | Genre, Kenny, Meyer & Timmermann, *Int. J. Forecasting* 29(1) 2013 (ECB WP 1277), quoted from source | *"the equal-weighted combination sets a high benchmark that performs well relative to other forecasts"*; and the mechanism — *"Smith and Wallis (2009), highlight estimation error as a plausible explanation for the 'forecast combination puzzle' by which more simple combination schemes - such as the equally weighted combination - often perform best in practice"* | FOR the ensemble |
| A | the same paper, quoted from source | *"the equally weighted combination is optimal in population only under strongly restrictive assumptions"* | AGAINST the ensemble |
| A | Pesaran & Smith, *J. Econometrics* 68 1995, "Estimating long-run relationships from dynamic heterogeneous panels" (CITED AND NOT QUOTED — the primary PDF is paywalled; the result is stated from two secondary sources that agree) | pooled estimators are INCONSISTENT under coefficient heterogeneity in dynamic panels, and the inconsistency does not vanish as N and T grow | AGAINST pooling |
| B | Carver, *Systematic Trading* (practitioner; sells the book and ran a managed-futures book, so he is selling something — say so) | *"pool data across multiple instruments rather than fitting each instrument separately, as this provides more statistical power"*, fitting apart only on a statistically significant difference | FOR pooling |
| A | Lo, "The Statistics of Sharpe Ratios", *Financial Analysts Journal* 58(4) 2002 | the sampling variance of a Sharpe ratio, used here for the James-Stein weight's noise term | the shrinkage's basis |

**Agreement:** the three legs agree on the DIRECTION and disagree on the
reason, and the disagreement is the finding. The literature leg says equal
weighting wins *because of estimation error* and is not optimal in
population; the panel-econometrics leg says pooling is inconsistent when the
true parameters differ across markets; our own measurement (CL-45, D) put the
book's fixed point LAST of four and pooled first by 0.04 over the ensemble at
n=63 — a gap the row itself calls *"inside sampling noise"*. Reconciled: at
this sample size estimation error dominates and both the ensemble and pooling
beat a fixed point, so the measurement cannot separate them and the
literature's tiebreak favours the arm that spends no selection trial. That is
the reading; the DECISION is a ruling on CL-45 and CL-51 and this module does
not take it.

**What would overturn it, stated now:** more data per cell. Estimation error
falls with n and the heterogeneity term does not, so the arms' ordering is a
function of sample size and this table is one point on that curve.

DETERMINISM: pure over the streams given; no clock, no randomness, no I/O.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from .holdout import HOLDOUT_FRACTION, boundary_for_dated
from .pbo import sharpe as _per_bar_sharpe
from .spec_ensemble import EnsembleMisuse, average_streams

PERIODS_PER_YEAR = 252

ARMS: Tuple[str, ...] = ("static", "fitted", "shrunk", "pooled", "ensemble")

#: The bar CL-45 scores against — *"P(>0.5)"* — and the second, weaker bar it
#: reports on the null worlds. Both quoted from the row, not chosen here.
PASS_BAR = 0.5
POSITIVE_BAR = 0.0


class ArmMisuse(Exception):
    """An arm was asked for on inputs that cannot support it."""


@dataclass(frozen=True)
class GridStreams:
    """One cell: every grid member's dated net returns on one instrument.

    `candidate_key` names the member the loop runs today. It must be present:
    an arm table whose static arm is a guess is not a comparison with the
    status quo.
    """
    instrument: str
    family: str
    candidate_key: str
    variants: Mapping[str, Sequence[Tuple[str, float]]]
    #: CL-326 (ruled, addendum 814): the STATION's own dated net stream —
    #: `spec_ensemble.ensemble` over the members' positions, built by the
    #: caller at the same cost as `variants`, exactly as the caller builds
    #: every other stream (this module applies no cost). With it the ensemble
    #: arm IS the station; without it the arm is the average of `variants`,
    #: which equals the station gross and overcharges it net, and the arm's
    #: `chosen_key` says which of the two it is.
    station: Optional[Sequence[Tuple[str, float]]] = None

    def __post_init__(self) -> None:
        if self.candidate_key not in self.variants:
            raise ArmMisuse(
                f"{self.family} on {self.instrument}: the fixed candidate "
                f"{self.candidate_key!r} is not among the variants "
                f"{sorted(self.variants)!r}")


@dataclass(frozen=True)
class Split:
    """One variant's development and holdout scores, annualised."""
    dev: float
    holdout: float
    n_dev: int
    n_holdout: int
    boundary_date: Optional[str]


def annualised_sharpe(returns: Sequence[float],
                      periods: int = PERIODS_PER_YEAR) -> float:
    """Per-bar Sharpe scaled by sqrt(periods).

    `pbo.sharpe` is the per-bar owner (zero variance -> 0.0, never an error);
    this adds only the scaling, so there is one Sharpe in the estate and not
    a second.
    """
    return _per_bar_sharpe(returns) * math.sqrt(periods)


def sharpe_standard_error(sr_annual: float, n: int,
                          periods: int = PERIODS_PER_YEAR) -> float:
    """Lo (2002)'s iid standard error of an annualised Sharpe.

    se(SR_per_bar) = sqrt((1 + SR_pb^2 / 2) / n), scaled by sqrt(periods).
    **The iid assumption is wrong for these streams** — trading returns are
    autocorrelated and Lo's own paper gives the HAC correction — so this is
    used ONLY as the noise scale inside the James-Stein weight, where an
    approximate scale changes the amount of shrinkage and not its direction.
    It is never reported as an interval.
    """
    if n < 2:
        raise ArmMisuse("a standard error needs at least two observations")
    sr_pb = sr_annual / math.sqrt(periods)
    return math.sqrt((1.0 + 0.5 * sr_pb * sr_pb) / n) * math.sqrt(periods)


def split_variant(dated: Sequence[Tuple[str, float]],
                  fraction: float = HOLDOUT_FRACTION,
                  periods: int = PERIODS_PER_YEAR) -> Split:
    """Development and holdout annualised Sharpe at §46.9's boundary.

    The boundary comes from `holdout.boundary_for_dated` — the loops' one
    owner — so substituting this for a hand-rolled `dev_n` moves no boundary.
    """
    boundary = boundary_for_dated(dated, fraction=fraction)
    dev = [r for _d, r in dated[:boundary.index]]
    hold = [r for _d, r in dated[boundary.index:]]
    return Split(dev=annualised_sharpe(dev, periods),
                 holdout=annualised_sharpe(hold, periods),
                 n_dev=len(dev), n_holdout=len(hold),
                 boundary_date=boundary.boundary_label)


def james_stein_weight(scores: Sequence[float],
                       noise_variance: float) -> float:
    """The shrinkage weight toward the common mean, clipped to [0, 1].

    w = 1 - (k - 2) * sigma^2 / sum (x_i - xbar)^2 for k >= 3, and 0 below
    that: with fewer than three groups the estimator has no shrinkage to
    offer and returning 1.0 (no shrinkage) would silently make the shrunk arm
    the fitted arm. 0.0 means FULLY pooled, which is what CL-45 reports
    happened — and that is a measurement of the data's homogeneity, not a
    bug in the estimator.
    """
    k = len(scores)
    if k < 3 or noise_variance <= 0.0:
        return 0.0
    mean = sum(scores) / k
    spread = sum((s - mean) ** 2 for s in scores)
    if spread <= 0.0:
        return 0.0
    return max(0.0, min(1.0, 1.0 - (k - 2) * noise_variance / spread))


@dataclass(frozen=True)
class ArmScore:
    """One arm's holdout score on one cell, and the basis of its choice."""
    instrument: str
    family: str
    arm: str
    holdout: float
    dev: Optional[float]
    chosen_key: Optional[str]
    n_holdout: int

    def as_dict(self) -> dict:
        return {"instrument": self.instrument, "family": self.family,
                "arm": self.arm, "holdout": round(self.holdout, 5),
                "dev": (None if self.dev is None else round(self.dev, 5)),
                "chosen_key": self.chosen_key, "n_holdout": self.n_holdout}


@dataclass(frozen=True)
class ArmSummary:
    """What CL-45 reports per arm: mean, median, pass rate."""
    arm: str
    n_cells: int
    mean: float
    median: float
    pass_rate: float
    positive_rate: float

    def as_dict(self) -> dict:
        return {"arm": self.arm, "n_cells": self.n_cells,
                "mean": round(self.mean, 4), "median": round(self.median, 4),
                "pass_rate": round(self.pass_rate, 4),
                "positive_rate": round(self.positive_rate, 4)}


@dataclass(frozen=True)
class ArmTable:
    """The whole comparison, with everything needed to re-run or audit it."""
    scores: Tuple[ArmScore, ...]
    summaries: Tuple[ArmSummary, ...]
    shrink_weights: Mapping[str, float]
    pooled_choice: Mapping[str, str]
    boundary_dates: Mapping[str, str]
    cost: float
    fraction: float
    refused: Tuple[Tuple[str, str], ...] = field(default=())
    #: Cells whose grid members did NOT all split at the same boundary date.
    #: CL-45's design is *"same reserved holdout"* for every arm, and a cell
    #: whose members have different warmups does not have one — the arms are
    #: then scored on different windows and the comparison is not paired.
    #: Recorded rather than refused, because which members are short is
    #: itself the finding; the gate asserts the list is empty.
    boundary_conflicts: Tuple[Tuple[str, Tuple[str, ...]], ...] = field(default=())

    def summary_for(self, arm: str) -> Optional[ArmSummary]:
        for s in self.summaries:
            if s.arm == arm:
                return s
        return None

    def as_dict(self) -> dict:
        return {
            "cost": self.cost, "fraction": self.fraction,
            "summaries": [s.as_dict() for s in self.summaries],
            "shrink_weights": {k: round(v, 6)
                               for k, v in sorted(self.shrink_weights.items())},
            "pooled_choice": dict(sorted(self.pooled_choice.items())),
            "boundary_dates": dict(sorted(self.boundary_dates.items())),
            "refused": [list(r) for r in self.refused],
            "boundary_conflicts": [[k, list(v)] for k, v in self.boundary_conflicts],
            "scores": [s.as_dict() for s in self.scores],
        }


def _median(xs: Sequence[float]) -> float:
    ordered = sorted(xs)
    n = len(ordered)
    mid = n // 2
    if n % 2:
        return ordered[mid]
    return 0.5 * (ordered[mid - 1] + ordered[mid])


def _ensemble_dated(cell: GridStreams) -> Tuple[List[Tuple[str, float]], str]:
    """The ensemble arm's dated stream and its label: the station where the
    caller supplied it, else the average of the cell's streams (CL-326: the
    station gross, an overcharge net). Reads no cost."""
    n = len(cell.variants)
    if cell.station is not None:
        return list(cell.station), f"<{n} members, station>"
    result = average_streams({v: {d: r for d, r in cell.variants[v]}
                              for v in sorted(cell.variants)})
    return sorted(result.returns.items()), f"<{n} members>"


def arm_table(cells: Sequence[GridStreams], *, cost: float,
              fraction: float = HOLDOUT_FRACTION,
              periods: int = PERIODS_PER_YEAR,
              select_on: str = "dev") -> ArmTable:
    """The five arms over every cell, scored on the reserved holdout.

    `cost` is RECORDED only — the caller builds the return streams and states
    what cost went into them, the station's included (CL-326). `select_on` is "dev" and exists so a gate can
    plant "full" (choosing on the whole series, holdout included) against the
    identical path; any value but "dev" and "full" is refused rather than
    silently treated as one of them.
    """
    if select_on not in ("dev", "full"):
        raise ArmMisuse(f"select_on={select_on!r} is neither 'dev' nor 'full'")
    if not cells:
        raise ArmMisuse("an arm table over no cells is not a comparison")

    splits: Dict[Tuple[str, str], Dict[str, Split]] = {}
    refused: List[Tuple[str, str]] = []
    boundary_dates: Dict[str, str] = {}
    conflicts: List[Tuple[str, Tuple[str, ...]]] = []
    for cell in cells:
        key = (cell.instrument, cell.family)
        per_variant: Dict[str, Split] = {}
        for vkey, dated in cell.variants.items():
            try:
                per_variant[vkey] = split_variant(dated, fraction, periods)
            except Exception as exc:                        # noqa: BLE001
                refused.append((f"{cell.family}|{cell.instrument}|{vkey}",
                                f"{type(exc).__name__}: {exc}"))
        if cell.candidate_key not in per_variant:
            refused.append((f"{cell.family}|{cell.instrument}",
                            "the fixed candidate produced no split; the cell "
                            "cannot be compared against the status quo"))
            continue
        splits[key] = per_variant
        label = per_variant[cell.candidate_key].boundary_date
        if label:
            boundary_dates[f"{cell.family}|{cell.instrument}"] = label
        seen = sorted({s.boundary_date for s in per_variant.values()
                       if s.boundary_date is not None})
        if len(seen) > 1:
            conflicts.append((f"{cell.family}|{cell.instrument}", tuple(seen)))

    def score_of(s: Split) -> float:
        """What a selection arm ranks on. 'full' is the gate's plant: the
        whole series, so the holdout is part of the choice."""
        if select_on == "dev":
            return s.dev
        n = s.n_dev + s.n_holdout
        if n <= 0:
            return s.dev
        return (s.dev * s.n_dev + s.holdout * s.n_holdout) / n

    # pooled: one variant per family, argmax of the mean selection score
    families = sorted({f for _i, f in splits})
    pooled_choice: Dict[str, str] = {}
    pooled_means: Dict[str, Dict[str, float]] = {}
    for family in families:
        cell_keys = [k for k in splits if k[1] == family]
        shared = set.intersection(*(set(splits[k]) for k in cell_keys))
        if not shared:
            refused.append((family, "no grid member split on every instrument, "
                                    "so there is no pooled choice to make"))
            continue
        means = {v: sum(score_of(splits[k][v]) for k in cell_keys) / len(cell_keys)
                 for v in sorted(shared)}
        pooled_means[family] = means
        pooled_choice[family] = max(means, key=lambda v: (means[v], v))

    # shrunk: per-instrument score vectors shrunk toward the pooled mean
    shrink_weights: Dict[str, float] = {}
    for family in families:
        if family not in pooled_means:
            continue
        cell_keys = sorted(k for k in splits if k[1] == family)
        if len(cell_keys) < 3:
            shrink_weights[family] = 0.0
            continue
        best_each = [max(score_of(splits[k][v]) for v in pooled_means[family])
                     for k in cell_keys]
        ses = [sharpe_standard_error(max(abs(b), 1e-9),
                                     splits[k][next(iter(pooled_means[family]))].n_dev,
                                     periods)
               for b, k in zip(best_each, cell_keys)]
        noise = sum(s * s for s in ses) / len(ses)
        shrink_weights[family] = james_stein_weight(best_each, noise)

    scores: List[ArmScore] = []
    for (instrument, family), per_variant in sorted(splits.items()):
        cell = next(c for c in cells
                    if c.instrument == instrument and c.family == family)

        def add(arm: str, vkey: Optional[str], split: Optional[Split],
                holdout: Optional[float] = None,
                n_holdout: Optional[int] = None) -> None:
            scores.append(ArmScore(
                instrument=instrument, family=family, arm=arm,
                holdout=(split.holdout if holdout is None else holdout),
                dev=(split.dev if split is not None else None),
                chosen_key=vkey,
                n_holdout=(split.n_holdout if n_holdout is None
                           else n_holdout)))

        add("static", cell.candidate_key, per_variant[cell.candidate_key])

        fitted_key = max(per_variant, key=lambda v: (score_of(per_variant[v]), v))
        add("fitted", fitted_key, per_variant[fitted_key])

        pkey = pooled_choice.get(family)
        if pkey in per_variant:
            add("pooled", pkey, per_variant[pkey])

        weight = shrink_weights.get(family, 0.0)
        if family in pooled_means:
            shared = pooled_means[family]
            shrunk = {v: (shared[v] + weight * (score_of(per_variant[v]) - shared[v]))
                      for v in shared if v in per_variant}
            if shrunk:
                skey = max(shrunk, key=lambda v: (shrunk[v], v))
                add("shrunk", skey, per_variant[skey])

        try:
            dated, ens_label = _ensemble_dated(cell)
        except EnsembleMisuse as exc:
            refused.append((f"{family}|{instrument}|ensemble", str(exc)))
        else:
            try:
                es = split_variant(dated, fraction, periods)
            except Exception as exc:                        # noqa: BLE001
                refused.append((f"{family}|{instrument}|ensemble", str(exc)))
            else:
                add("ensemble", ens_label, es)

    summaries: List[ArmSummary] = []
    for arm in ARMS:
        vals = [s.holdout for s in scores if s.arm == arm]
        if not vals:
            continue
        summaries.append(ArmSummary(
            arm=arm, n_cells=len(vals), mean=sum(vals) / len(vals),
            median=_median(vals),
            pass_rate=sum(1 for v in vals if v > PASS_BAR) / len(vals),
            positive_rate=sum(1 for v in vals if v > POSITIVE_BAR) / len(vals)))

    return ArmTable(scores=tuple(scores), summaries=tuple(summaries),
                    shrink_weights=dict(shrink_weights),
                    pooled_choice=dict(pooled_choice),
                    boundary_dates=dict(boundary_dates),
                    cost=cost, fraction=fraction, refused=tuple(refused),
                    boundary_conflicts=tuple(conflicts))
