"""How many INDEPENDENT bets a pool of trials really contains.

**THE GAP, NAMED BEFORE THE BUILD (R3), AND IT IS NOT "NOBODY COMPUTED
EFFECTIVE N".** Five implementations of an effective count already exist:

  * `scenarios/gate_scorer.effective_n(nominal, m, icc)`
  * `scenarios/gate_review.effective_n_on_planning_basis(nominal, m=4)`
  * `alpha/breadth_thrust_sizing.effective_n(events, universe, icc)`
  * `compliance/shortlist.effective_count(n, rho_bar)`
  * `research/deflated_sharpe.effective_trials(trial_returns)`

**All five are ONE formula** — Kish's design effect, `n / (1 + (m-1)*rho)` —
differing only in where rho comes from and what m means. Read before building,
as the spec requires, and none of them is what the loop asks for.

WHAT THIS DOES THAT THOSE FIVE DO NOT
======================================
Three things, and each is a separate departure:

1. **It counts CLUSTERS, not a shrunken nominal.** R-CL-17 rules effective N
   *"computed by ONE pre-registered clustering method ... NOT BY RAW COUNT"*.
   The design effect returns a continuous shrinkage of n; clustering returns
   how many distinct bets are actually present. On EFA/GSG/IEF/SPY/VNQ the two
   disagree: the design effect gives 2.52 while the tail clustering gives 3.
   They are different objects and the loop specifies the second.

2. **It correlates on the LOWER TAIL.** R-CL-17 and R-CL-18 both rule downside
   correlation for clustering; every one of the five uses full-sample. On the
   same universe the tail figure is roughly double (0.452 against 0.246), and
   `deflated_sharpe.effective_trials` — which feeds the deflation the creation
   score depends on — is currently computing the wrong one.

3. **It uses ONC**, the method R-CL-18 pre-registers, rather than the design
   effect. Hierarchical single-linkage remains available as the ruled fallback
   and the choice is RECORDED on the result, because a method chosen per run
   and not written down is a researcher degree of freedom wearing a method's
   clothes.

**Nothing here replaces the five.** They answer §46.2's scenario-coverage
question and §18's breadth question, which are not this question.

ONC, AND WHAT IS AND IS NOT IMPLEMENTED
========================================
López de Prado's Optimal Number of Clusters, from *Machine Learning for Asset
Managers*. Two stages:

* **Base clustering** — correlation becomes a distance, then for each candidate
  K the algorithm runs K-means several times and scores the partition by the
  **t-statistic of its silhouette scores** (mean over standard deviation),
  keeping the best. High intra-cluster and low inter-cluster correlation is
  what the silhouette rewards.
* **Recursive refinement** — the average cluster t-score is taken; clusters
  scoring below it are re-clustered by the same base stage, and the result is
  kept only if the average quality improves.

**Implemented: both stages, with recursion depth capped and stated.** A cap is
declared rather than left implicit because the refinement can otherwise
re-partition a pool indefinitely on noise, and an uncapped recursion whose
depth depends on the data is not a pre-registered method.

**DETERMINISM: every K-means is seeded.** `random_state` is threaded from a
module constant, so two runs on the same trials return the same partition. The
estate forbids unseeded randomness on any checked path, and a clustering that
returned a different effective N per run would make the deflation hurdle a
function of when it was computed.

WHY THE DESIGN-EFFECT FIGURE IS STILL REPORTED
===============================================
Not as a fallback and not as a cross-check — as a DISAGREEMENT that a reader
needs to see. Five modules compute it, the estate has reasoned in its terms
for months, and a new number that silently replaced it would leave two
answers in circulation with nothing saying they differ. `ClusteredTrials`
carries both.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from adaptive_apex.research.tail_correlation import (
    LOWER_TAIL_QUANTILE, tail_correlations)

#: Seed for every K-means initialisation.
#:
#: R1 — BASIS: **chosen a priori.** Any fixed value serves; what matters is
#: that it is fixed and threaded rather than absent. An unseeded K-means would
#: make the effective trial count — and therefore the deflation hurdle every
#: creation score clears — depend on when it was computed.
CLUSTERING_SEED = 20260827

#: How many K-means restarts per candidate K.
#:
#: R1 — BASIS: **chosen a priori**, at scikit-learn's own default. K-means is
#: sensitive to initialisation; ONC's base stage exists partly to average that
#: away, and ten restarts is the conventional point where the marginal restart
#: stops changing the partition.
KMEANS_RESTARTS = 10

#: How deep the recursive refinement may go.
#:
#: R1 — BASIS: **chosen a priori.** The refinement re-clusters below-average
#: clusters, and on noise it can continue until every element is its own
#: cluster — which would report maximum independence exactly when the evidence
#: is weakest, the unsafe direction. Two levels is enough to split a genuinely
#: mixed cluster once and stop.
MAX_REFINEMENT_DEPTH = 2

#: Fewest trials before clustering is attempted at all.
#:
#: R1 — BASIS: **chosen a priori.** Silhouette scores are undefined for one
#: cluster and meaningless for two elements. Below this the pool is reported
#: with its nominal count and a stated reason, never with an invented
#: partition.
MIN_TRIALS_TO_CLUSTER = 4


class TrialClusteringMisuse(Exception):
    """The clusterer was asked for a partition it cannot honestly produce."""


@dataclass(frozen=True)
class ClusteredTrials:
    """How many independent bets a pool holds, and how that was decided."""

    #: The blocs themselves, as tuples of trial ids.
    clusters: tuple
    #: **The loop's effective N** — the number of blocs.
    effective_trials: int
    nominal_trials: int
    #: `"ONC"` or `"hierarchical"`. Recorded because R-CL-18 requires the
    #: choice logged, not merely made.
    method: str
    #: Mean pairwise LOWER-TAIL correlation across the pool.
    mean_tail_correlation: Optional[float]
    #: Kish's design effect on the same correlation — the answer the estate's
    #: five existing implementations would give. Carried so the disagreement
    #: is visible rather than silently resolved.
    design_effect_trials: Optional[float]
    #: Why a partition was not attempted, where it was not.
    reason: str = ""

    @property
    def disagreement(self) -> Optional[float]:
        """Clusters minus design effect. Positive means clustering reports MORE
        independence — a HIGHER deflation hurdle, the conservative direction."""
        if self.design_effect_trials is None:
            return None
        return self.effective_trials - self.design_effect_trials


def _distance_matrix(ids, rho):
    """López de Prado's correlation distance, `sqrt(0.5 * (1 - rho))`.

    A metric on correlations: identical streams sit at 0, uncorrelated at
    ~0.707, perfectly opposed at 1. Pairs with no measured correlation are
    placed at the uncorrelated distance rather than at zero — absent evidence
    must not read as evidence of similarity.
    """
    n = len(ids)
    index = {t: i for i, t in enumerate(ids)}
    unrelated = math.sqrt(0.5)
    matrix = [[0.0 if i == j else unrelated for j in range(n)] for i in range(n)]
    for (a, b), r in rho.items():
        d = math.sqrt(max(0.0, 0.5 * (1.0 - r)))
        matrix[index[a]][index[b]] = d
        matrix[index[b]][index[a]] = d
    return matrix


def _silhouette_t(matrix, labels):
    """t-statistic of the silhouette scores: mean over standard deviation.

    ONC's quality measure. Higher is a partition with tighter clusters and
    wider gaps between them. Returns 0.0 where the statistic is undefined —
    one cluster, or zero dispersion — rather than a large number, because an
    undefined score must never win a comparison.
    """
    from sklearn.metrics import silhouette_samples
    import numpy as np

    if len(set(labels)) < 2:
        return 0.0
    scores = silhouette_samples(np.asarray(matrix), labels, metric="precomputed")
    sd = float(np.std(scores))
    if sd <= 0:
        return 0.0
    return float(np.mean(scores) / sd)


def _base_clustering(matrix, ids):
    """ONC stage one: the best K by silhouette t-statistic."""
    from sklearn.cluster import KMeans
    import numpy as np

    data = np.asarray(matrix)
    best = (None, -math.inf)
    for k in range(2, len(ids)):
        labels = KMeans(n_clusters=k, n_init=KMEANS_RESTARTS,
                        random_state=CLUSTERING_SEED).fit_predict(data)
        t = _silhouette_t(matrix, labels)
        if t > best[1]:
            best = (labels, t)
    return best


def _group(ids, labels):
    grouped: dict = {}
    for tid, label in zip(ids, labels):
        grouped.setdefault(int(label), []).append(tid)
    return tuple(sorted(tuple(sorted(v)) for v in grouped.values()))


def _refine(matrix, ids, labels, depth):
    """ONC stage two: re-cluster the below-average clusters, keep if better."""
    from sklearn.metrics import silhouette_samples
    import numpy as np

    if depth >= MAX_REFINEMENT_DEPTH or len(set(labels)) < 2:
        return labels
    scores = silhouette_samples(np.asarray(matrix), labels, metric="precomputed")
    per_cluster = {}
    for label in set(labels):
        idx = [i for i, l in enumerate(labels) if l == label]
        sub = [scores[i] for i in idx]
        sd = float(np.std(sub))
        per_cluster[label] = (float(np.mean(sub)) / sd) if sd > 0 else 0.0
    average = sum(per_cluster.values()) / len(per_cluster)
    poor = [l for l, t in per_cluster.items() if t < average]
    if len(poor) <= 2:
        return labels

    redo = [i for i, l in enumerate(labels) if l in poor]
    if len(redo) < MIN_TRIALS_TO_CLUSTER:
        return labels
    sub_matrix = [[matrix[i][j] for j in redo] for i in redo]
    sub_labels, sub_t = _base_clustering(sub_matrix, [ids[i] for i in redo])
    if sub_labels is None:
        return labels

    offset = max(labels) + 1
    proposed = list(labels)
    for position, i in enumerate(redo):
        proposed[i] = offset + int(sub_labels[position])
    if _silhouette_t(matrix, proposed) <= _silhouette_t(matrix, labels):
        return labels
    return _refine(matrix, ids, proposed, depth + 1)


def cluster_trials(series: dict, *, method: str = "ONC",
                   q: float = LOWER_TAIL_QUANTILE,
                   hierarchical_linkage: Optional[float] = None) -> ClusteredTrials:
    """Partition trials into independent bets by LOWER-TAIL correlation.

    `series` maps trial id -> {date: return}. `method` is `"ONC"` (R-CL-18's
    pre-registered default) or `"hierarchical"` (its ruled fallback); the
    choice is recorded on the result either way.
    """
    if method not in ("ONC", "hierarchical"):
        raise TrialClusteringMisuse(
            f"method {method!r} is neither ONC nor hierarchical. R-CL-18 "
            "pre-registers those two and requires the choice logged; a third "
            "picked per run is a researcher degree of freedom.")

    ids = sorted(series)
    nominal = len(ids)
    pairs = tail_correlations(series, q=q) if nominal >= 2 else ()
    # R-CL-25 (folded 2026-09-03): an UNMEASURED pair joins the same path
    # a never-aligned pair always took — absent from rho, so the fallback
    # below reports the NOMINAL count (more trials, harsher deflation:
    # the conservative direction) rather than a mean over invented rhos.
    rho = {(p.symbol_a, p.symbol_b): p.correlation for p in pairs
           if not p.unmeasured}
    mean_rho = (sum(rho.values()) / len(rho)) if rho else None

    deff_trials = None
    if mean_rho is not None and nominal >= 2:
        deff = 1.0 + (nominal - 1) * mean_rho
        deff_trials = (nominal / deff) if deff > 0 else None

    if nominal < MIN_TRIALS_TO_CLUSTER or not rho:
        return ClusteredTrials(
            clusters=tuple((t,) for t in ids), effective_trials=nominal,
            nominal_trials=nominal, method=method,
            mean_tail_correlation=mean_rho, design_effect_trials=deff_trials,
            reason=(f"{nominal} trials with {len(rho)} measurable pairs — below "
                    f"{MIN_TRIALS_TO_CLUSTER}, or no pair shared enough dated "
                    "observations. Reported at the nominal count rather than "
                    "with an invented partition, which would claim independence "
                    "nothing measured."))

    if method == "hierarchical":
        if hierarchical_linkage is None:
            raise TrialClusteringMisuse(
                "hierarchical clustering needs an explicit linkage. The "
                "estate's 0.70 was calibrated against FULL-SAMPLE correlation "
                "and the tail figure runs roughly double on the same universe.")
        from adaptive_apex.research.tail_correlation import tail_clusters
        blocs = tail_clusters(series, linkage=hierarchical_linkage, q=q)
        return ClusteredTrials(
            clusters=blocs, effective_trials=len(blocs), nominal_trials=nominal,
            method="hierarchical", mean_tail_correlation=mean_rho,
            design_effect_trials=deff_trials)

    matrix = _distance_matrix(ids, rho)
    labels, _t = _base_clustering(matrix, ids)
    if labels is None:
        return ClusteredTrials(
            clusters=tuple((t,) for t in ids), effective_trials=nominal,
            nominal_trials=nominal, method=method,
            mean_tail_correlation=mean_rho, design_effect_trials=deff_trials,
            reason="no candidate partition scored above negative infinity")
    labels = _refine(matrix, ids, list(labels), depth=0)
    blocs = _group(ids, labels)
    return ClusteredTrials(
        clusters=blocs, effective_trials=len(blocs), nominal_trials=nominal,
        method="ONC", mean_tail_correlation=mean_rho,
        design_effect_trials=deff_trials)
