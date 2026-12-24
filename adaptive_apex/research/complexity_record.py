"""F306 / CL-1315: what a judged verdict's object COSTS in free parameters,
recorded on the row, and the reader that measures whether complexity costs
anything out of sample.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `parameter_plateau.evaluate`
computes `parameter_count` and every caller drops it; on the station path
(`JUDGED_OBJECT = "station"`, addendum 814) the plateau is not even run, so the
count is never formed. The judged row therefore carries NO statement of how
many free parameters its object has, which of them the registered grid varied,
and which were fixed before registration — the degrees of freedom no trial
count holds (a family with three parameters and two registered points is
deflated as two trials). In its absence, nothing can ever measure whether a
more complex family pays for its parameters on the holdout, so a complexity
penalty could only ever be asserted, never derived from data.

WHY THIS RECORDS AND DOES NOT PENALISE
======================================
Research note `research/R-CL1315-complexity-penalty.md`. The penalty the row
asks about is a noise-fit correction to an IN-SAMPLE, fitted Sharpe; the judge
reads a pre-registered (E15a convention, never fitted here), grid-averaged
object on a once-read holdout, which carries no in-sample optimism to correct.
Measured on the live judged rows (note section 10): the holdout Sharpe does not
fall with parameter count. A penalty that moves a verdict would be a NEW
NUMBER in a decision path and its size a governance figure (the register
row's own classification), and the evidence today does not support one. So
`record` gates nothing and `profile` is the standing measurement a future
ruling would stand on.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE
==============================================
The row's check is "something reads parameter_count". This also (a) names the
FIXED parameters, which the plateau's count folds in silently and no trial
count sees; (b) measures at FAMILY level, because parameter count is constant
within a family and a cell-level correlation would count one family's cells as
independent evidence (pseudo-replication); (c) reports a cost that APPEARS
later — the reading turns COST_INDICATED on the record itself, with no code
change, the day complexity starts costing.

DETERMINISM: no clock, no I/O; the permutation is seeded by the caller.
"""

from __future__ import annotations

import random
import statistics
from typing import Iterable, Mapping, Optional, Sequence

from adaptive_apex.research.parameter_plateau import _hashable, discover_axes

#: One-sided level for the family-level permutation test. Chosen a priori: the
#: conventional level, and the same one R-CL-28's simplicity gate uses
#: (`research/simplicity_gate.py`). It labels a reading; it decides no verdict.
ALPHA = 0.05

#: Fewest families, and fewest distinct parameter counts, for a reading at all.
#: Chosen a priori: with five ranked points a one-sided permutation test can
#: reach p = 1/120 < ALPHA; with four the floor is 1/24, too near ALPHA to read,
#: and one distinct count has no slope.
MIN_FAMILIES = 5
MIN_DISTINCT_COUNTS = 2

#: The record's key on a judged row.
ROW_KEY = "complexity"


class ComplexityMisuse(Exception):
    """A complexity record or profile was asked of something it cannot read."""


def record(grid: Sequence[Mapping], *, judged_object: str,
           members: Optional[int] = None) -> dict:
    """The judged object's complexity, from the registered grid alone.

    `parameter_count` is the plateau door's own formula (every name in the
    grid); `varying` are the names some registered point moves; `fixed` are the
    names every point holds at one value — chosen before registration, so no
    trial in the pool counts them. `axis_count` is after collinear collapse
    (`parameter_plateau.discover_axes`, the one definition).
    """
    grid = list(grid)
    if not grid or not all(isinstance(p, Mapping) for p in grid):
        raise ComplexityMisuse(
            "a complexity record needs the registered grid of parameter "
            "points; without it the count would be invented")
    names = sorted({k for p in grid for k in p})
    axes = discover_axes(grid)
    varying = sorted(n for a in axes for n in a)
    fixed = [n for n in names if n not in varying]
    return {
        "parameter_count": len(names),
        "varying_parameters": varying,
        "fixed_parameters": fixed,
        "axis_count": len(axes),
        "collapsed_axes": [sorted(a) for a in axes if len(a) > 1],
        "grid_points": len(grid),
        "distinct_points": len({tuple(sorted((k, _hashable(v)) for k, v in p.items()))
                                for p in grid}),
        "judged_object": judged_object,
        "members": members,
        "gates": False,
        "basis": ("F306 / CL-1315: recorded, never gating; the reader is "
                  "complexity_record.profile (research/R-CL1315-complexity-penalty.md)"),
    }


def _ranks(xs: Sequence[float]) -> list:
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    out = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for t in range(i, j + 1):
            out[order[t]] = (i + j) / 2.0
        i = j + 1
    return out


def spearman(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
    """Spearman's rho with ties averaged; None where either side is constant."""
    if len(xs) != len(ys) or len(xs) < 2:
        raise ComplexityMisuse("spearman needs two equal-length series of 2+")
    rx, ry = _ranks(xs), _ranks(ys)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / (sxx * syy) ** 0.5


def profile(cells: Iterable[Mapping], *, seed: int,
            permutations: int = 4000) -> dict:
    """Does a family's holdout Sharpe fall as its parameter count rises?

    `cells` are one judged read per cell: mappings with `family`,
    `parameter_count` and `holdout_sharpe` (axis_count optional). The test is
    at FAMILY level — each family's median holdout Sharpe against its count —
    because the count is a property of the family, and permuting cells would
    treat one family's many cells as independent evidence.

    The reading: COST_INDICATED where the one-sided permutation p (rho this
    negative or more, by chance) is below ALPHA; NO_COST_MEASURED otherwise;
    INSUFFICIENT below MIN_FAMILIES or MIN_DISTINCT_COUNTS. It gates nothing.
    """
    fam_k: dict = {}
    fam_s: dict = {}
    fam_a: dict = {}
    n_cells = 0
    for c in cells:
        fam, k, s = c.get("family"), c.get("parameter_count"), c.get("holdout_sharpe")
        if fam is None or k is None or s is None:
            continue
        if fam in fam_k and fam_k[fam] != k:
            raise ComplexityMisuse(
                f"{fam} carries two parameter counts ({fam_k[fam]} and {k}): "
                "rows from two conventions were mixed; profile one at a time")
        fam_k[fam] = k
        fam_a.setdefault(fam, c.get("axis_count"))
        fam_s.setdefault(fam, []).append(float(s))
        n_cells += 1
    fams = sorted(fam_k)
    med = [statistics.median(fam_s[f]) for f in fams]
    ks = [fam_k[f] for f in fams]
    out = {"families": len(fams), "cells": n_cells, "alpha": ALPHA,
           "seed": seed, "permutations": permutations, "gates": False,
           "level": "family (median holdout Sharpe per family)",
           "by_family": {f: {"parameter_count": fam_k[f], "axis_count": fam_a[f],
                             "cells": len(fam_s[f]), "median_holdout_sharpe": m}
                         for f, m in zip(fams, med)}}
    by_k: dict = {}
    for f, m in zip(fams, med):
        by_k.setdefault(fam_k[f], []).append(m)
    out["by_parameter_count"] = {k: {"families": len(v), "median": statistics.median(v)}
                                 for k, v in sorted(by_k.items())}
    if len(fams) < MIN_FAMILIES or len(set(ks)) < MIN_DISTINCT_COUNTS:
        out.update(rho=None, p_one_sided=None, reading="INSUFFICIENT",
                   reason=(f"{len(fams)} families over {len(set(ks))} distinct "
                           f"parameter counts; a reading needs {MIN_FAMILIES} "
                           f"and {MIN_DISTINCT_COUNTS}"))
        return out
    rho = spearman(ks, med)
    if rho is None:
        out.update(rho=None, p_one_sided=None, reading="INSUFFICIENT",
                   reason="the family medians are all equal; no slope to read")
        return out
    rng = random.Random(seed)
    shuffled = list(med)
    hits = 0
    for _ in range(permutations):
        rng.shuffle(shuffled)
        r = spearman(ks, shuffled)
        if r is not None and r <= rho:
            hits += 1
    p = (hits + 1) / (permutations + 1)
    out.update(rho=rho, p_one_sided=p,
               reading="COST_INDICATED" if p < ALPHA else "NO_COST_MEASURED",
               reason=("holdout Sharpe falls with parameter count beyond chance"
                       if p < ALPHA else
                       "no fall of holdout Sharpe with parameter count beyond chance"))
    return out
