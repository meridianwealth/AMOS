"""The regime-conditional edge map — continuous weights, never switches.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The spec's `edge_map` node —
*"aggregates trials into edge probability per regime → continuous weights
(never on/off switches)"* — was referenced by two modules as a ROUTE
(`forward_feedback`'s regime-edge dial re-estimates it; the decay monitor
files lessons against it) and implemented by nothing. The router could
prescribe a re-estimation of a map that did not exist.

THE ESTIMATOR IS THE PSR, PER CELL — NOT A NEW INVENTION
=========================================================
R1 — BASIS: **primary source cited.** "Edge probability per regime" is
implemented as the Probabilistic Sharpe Ratio (Bailey & López de Prado
2012) of the regime cell's own return series against a zero-Sharpe
threshold — the probability the cell's true SR is positive, from the same
`deflated_sharpe.probabilistic_sharpe` the estate already trusts for MinTRL
and the creation score. Composing the existing estimator is deliberate: a
second edge-probability formula would be a second implementation of the
same question (R-002's shape).

CONTINUOUS, STRUCTURALLY
=========================
The weight IS the probability, in [0, 1]. There is no threshold, cutoff or
switch parameter anywhere in the signature — pinned by test — because a
map that can be binarised at the source hands every consumer an on/off
switch with a continuous costume.

THREE STATES PER CELL
======================
A cell below the minimum observation count gets **no weight at all** —
`edge_probability` None with the reason — not 0.5, not 0. Half is a claim
of measured indifference; zero is a claim of measured absence; a thin cell
supports neither. The minimum is REQUIRED with provenance (the same
posture as the data gate's per-cell minimum: it is an unmeasured number,
and a default here would measure it silently).

THE WINDOW IS DECLARED, AND HELD-OUT NEVER ENTERS
==================================================
The spec: initial weights are fitted **in-sample only**; re-estimation uses
**forward data only** (comprehension Q5). `window_kind` is required and
closed — ``in_sample`` or ``forward`` — and ``held_out`` is refused BY
NAME: the held-out window is the judge's evidence, and a map fitted on it
would spend the loop's one honest look twice.

THE NOVELTY SCORE LIVES WITH THE JUDGE
=======================================
The node's "novelty score = correlation of the edge's returns to the held
book" is `judge.g4_correlation_to_book`, already built. It is pointed to,
not duplicated.

DETERMINISM
===========
Pure arithmetic over the supplied series. No clock, no randomness, no I/O.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional

from adaptive_apex.research.deflated_sharpe import probabilistic_sharpe

#: The edge threshold the probability is measured against. Zero is not a
#: choice among alternatives: "has edge" means a positive true Sharpe, and
#: any higher bar would be a performance hurdle, which is the judge's
#: business, not the map's.
EDGE_SHARPE_THRESHOLD = 0.0

WINDOW_KINDS = ("in_sample", "forward")


class EdgeMapMisuse(Exception):
    """The map was asked for a weight it cannot honestly produce."""


@dataclass(frozen=True)
class RegimeEdge:
    """One regime cell: its evidence, and its weight or the reason there
    is none."""

    label: str
    observations: int
    sharpe: Optional[float]
    #: The continuous weight, in [0, 1]. None where the cell cannot be
    #: estimated — a third state, never collapsed to 0.5 or 0.
    edge_probability: Optional[float]
    reason: str = ""


@dataclass(frozen=True)
class EdgeMapEstimate:
    """The map: per-regime continuous weights, and the window they rest on."""

    window_kind: str
    cells: tuple

    @property
    def weights(self) -> dict:
        """Only the estimable cells. A consumer needing every regime must
        look at `cells` and face the Nones."""
        return {c.label: c.edge_probability for c in self.cells
                if c.edge_probability is not None}


def _moments(series):
    n = len(series)
    mean = sum(series) / n
    devs = [x - mean for x in series]
    var = sum(d * d for d in devs) / n
    if var == 0:
        return mean, 0.0, 0.0, 3.0
    sd = math.sqrt(var)
    skew = sum(d ** 3 for d in devs) / n / sd ** 3
    kurt = sum(d ** 4 for d in devs) / n / sd ** 4  # NON-excess: Normal = 3
    return mean, sd, skew, kurt


def estimate(*, regime_returns: Mapping, window_kind: str,
             minimum_observations: int,
             minimum_observations_provenance: str) -> EdgeMapEstimate:
    """The map, from per-regime return series the caller joined at the
    registry (the regime label joins trials THERE, never at the screen).

    `regime_returns` maps each FILTERED-marked label — ``(label,
    "FILTERED")`` tuples, the same marking the data gate and the lag
    measurement refuse to go without — to that cell's per-period returns.
    """
    if window_kind == "held_out":
        raise EdgeMapMisuse(
            "the held-out window is the judge's evidence. A map fitted on "
            "it spends the loop's one honest look twice — initial fits are "
            "in-sample only, re-estimation is forward only (Q5).")
    if window_kind not in WINDOW_KINDS:
        raise EdgeMapMisuse(
            f"window_kind {window_kind!r} is not in {WINDOW_KINDS}; the "
            "fit's provenance is part of the estimate, not a nicety")
    if not (minimum_observations_provenance or "").strip():
        raise EdgeMapMisuse(
            "the per-cell minimum is an unmeasured number; using one "
            "without provenance measures it silently (R1)")
    if not regime_returns:
        raise EdgeMapMisuse("an empty map is not an estimate of anything")

    cells = []
    for key in sorted(regime_returns, key=str):
        if not (isinstance(key, tuple) and len(key) == 2
                and key[1] == "FILTERED"):
            raise EdgeMapMisuse(
                f"label {key!r} is not marked FILTERED. A map fitted on "
                "hindsight labels promises weights the live loop cannot "
                "reproduce — the same refusal as the gate and the lag test.")
        label = key[0]
        series = list(regime_returns[key])
        n = len(series)
        if n < minimum_observations:
            cells.append(RegimeEdge(
                label=label, observations=n, sharpe=None,
                edge_probability=None,
                reason=(f"{n} observations against a minimum of "
                        f"{minimum_observations} "
                        f"({minimum_observations_provenance}); the cell is "
                        "CANNOT-ESTIMATE — not 0.5, which would claim "
                        "measured indifference, and not 0, which would "
                        "claim measured absence")))
            continue
        mean, sd, skew, kurt = _moments(series)
        if sd == 0:
            cells.append(RegimeEdge(
                label=label, observations=n, sharpe=None,
                edge_probability=None,
                reason="zero variance: a Sharpe is undefined and a "
                       "probability built on one would be an artefact"))
            continue
        sharpe = mean / sd
        p = probabilistic_sharpe(
            sharpe=sharpe, threshold=EDGE_SHARPE_THRESHOLD,
            observations=n, skewness=skew, kurtosis=kurt)
        cells.append(RegimeEdge(label=label, observations=n,
                                sharpe=sharpe, edge_probability=p))
    return EdgeMapEstimate(window_kind=window_kind, cells=tuple(cells))
