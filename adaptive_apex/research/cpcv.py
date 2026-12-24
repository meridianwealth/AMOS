"""Combinatorially purged cross-validation (CPCV) over the development span: the splits, and the
out-of-sample PATHS they assemble into. F300 / CL-1304, session A15, 2026-12-24.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Selection read ONE out-of-sample path: the anchored
walk-forward with per-fold refit (`fold_refit.refit_reading`) plus the fixed final 25% holdout
(`holdout.HOLDOUT_FRACTION`). `walk_forward.py` says of itself *"CPCV IS THE MORE RIGOROUS
ALTERNATIVE AND IS NOT BUILT HERE"*. So a candidate's out-of-sample result was one draw, and nothing
on a judged row could show how much of a pass was that path's luck. `pbo.py`'s CSCV, recorded by
`selection_overfit`, answers a different question (does the in-sample best of the swept VARIANTS
stay above the median out of sample); it does not re-fit the judged process on other training
spans. Research and measurement: `research/R-CL1304-cpcv-path-distribution.md`.

WHAT CPCV IS, IN THIS MODULE'S TERMS
====================================
The development rows are cut into `groups` contiguous groups, in order. Every choice of
`test_groups` of them is one SPLIT: those groups are tested, the rest train. Around every tested
group, training rows are removed on BOTH sides:

  * a PURGE of `purge` rows immediately BEFORE the tested group (a training row there holds a
    position, or a label, that resolves inside the tested group), and
  * an EMBARGO of `embargo` rows immediately AFTER it (a training row there is serially dependent
    on the tested rows just read).

These are `walk_forward.py`'s own two words for the two things ("A PURGE drops training rows whose
outcome resolves inside the test window. An EMBARGO drops rows immediately after the test window
before training resumes"); the walk-forward never needs the after-side because its test spans are
always last.

Every group is tested in C(groups-1, test_groups-1) splits, so the splits assemble into that many
PATHS, each covering every group exactly once: path j takes, for each group, the j-th split (in
`itertools.combinations` order) that tests it. The count is arithmetic on the enumeration (each
group sits in C(N-1,k-1) of the C(N,k) subsets) and is the k/N * C(N,k) of the CPCV literature.

**THE PATHS ARE NOT INDEPENDENT.** They are re-arrangements of one return series and share
training data; a path count is not a sample size, and no p-value or confidence statement is read
off their spread (S3 of the research concedes the overlap; `research/R-CL140-141-holdout-and-
dominance.md` records the same objection for CSCV). The record says so on every reading.

**ON THE JUDGED STATION THE PATHS DIFFER ONLY THROUGH SELECTION AND MERGE.** The station's rules
carry no parameter fitted on returns (`fold_refit`'s docstring: what is re-fit is the toll gate, the
cost band, the screen, the window feasibility and the merge), so a split that selects and merges the
same bets as another reads the same returns on the same group. Measured on the planted world: with
every split selecting, all five paths are one series (`distinct_paths` 1). The distribution's
information is then WHICH splits select (`groups_unread` per path, `splits_selected`) and where the
merge moves; `distinct_paths` is recorded so five identical positive paths never read as five
confirmations. Where a family gains a fitted parameter, the same splits re-fit it.

**THIS DECIDES NOTHING.** It forms splits and paths and summarises them. A threshold on the path
distribution would be a new number in a decision path, which parks at the sitting.

DETERMINISM: no clock, no randomness; splits are enumerated, never sampled.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence, Tuple

from adaptive_apex.research.walk_forward import MIN_FOLD_ROWS

#: Groups the development span is cut into.
#:
#: R1 — BASIS: **chosen a priori, sized on our own judged rows**
#: (`research/data/R-CL1304/measure_judged_rows.txt`, the 355 judged rows whose door read the refit
#: walk-forward). With the ruled purge and embargo (max holding period), N=6, k=2 leaves a median
#: 0.61 of the development span to train on in the median split (0.75 of the anchored walk-forward's
#: longest training span), for 15 re-fits (three times the walk-forward's five) and 5 paths. N=10,
#: k=8 (skfolio's defaults, S4) leaves 0.14: a re-fit on a seventh of the data says nothing about
#: the judged process. N=10, k=2 leaves 0.74 for 45 re-fits; refused here on compute, recorded as
#: the measured alternative. No fetched source gives a principled rule (research §3).
GROUPS = 6

#: Groups tested per split.
#:
#: R1 — BASIS: **chosen a priori**: 2 is skfolio's stated minimum ("Must be at least 2", S4) and,
#: with k=1, CPCV is one path again (C(N-1,0) = 1); the smallest k keeps the most training data.
TEST_GROUPS = 2

#: What the reading is called on the judged row.
READING = "cpcv_refit_paths"

#: Said on every reading, because the spread of paths invites a confidence statement it cannot carry.
NOT_INDEPENDENT = ("the paths re-arrange one return series and share training rows: a path count "
                   "is not a sample size, and no p-value or interval is read off their spread")


class CpcvMisuse(Exception):
    """A split structure was requested that cannot be formed."""


@dataclass(frozen=True)
class Split:
    """One CPCV split: the tested groups, the training rows left after purge and embargo."""

    index: int
    test_groups: Tuple[int, ...]
    train: Tuple[int, ...]
    test: Tuple[int, ...]
    purged: int
    embargoed: int

    @property
    def thin(self) -> bool:
        return len(self.train) < MIN_FOLD_ROWS


@dataclass(frozen=True)
class CpcvPlan:
    rows: int
    groups: int
    test_groups: int
    purge: int
    embargo: int
    bounds: Tuple[Tuple[int, int], ...]
    splits: Tuple[Split, ...]
    notes: Tuple[str, ...] = field(default_factory=tuple)

    @property
    def paths(self) -> int:
        return math.comb(self.groups - 1, self.test_groups - 1)

    def assignment(self) -> Tuple[Tuple[int, ...], ...]:
        """`assignment()[j][g]` is the split whose test of group g sits on path j."""
        per_group = [[s.index for s in self.splits if g in s.test_groups]
                     for g in range(self.groups)]
        return tuple(tuple(per_group[g][j] for g in range(self.groups))
                     for j in range(self.paths))

    def summary(self) -> str:
        thin = tuple(s.index for s in self.splits if s.thin)
        return (f"CPCV N={self.groups} k={self.test_groups} · {len(self.splits)} splits · "
                f"{self.paths} paths · group~{self.rows // self.groups} · "
                f"purge={self.purge} embargo={self.embargo}"
                + (f" · THIN {thin}" if thin else ""))


def plan(rows: int, *, groups: int = GROUPS, test_groups: int = TEST_GROUPS,
         purge: int = 0, embargo: int = 0) -> CpcvPlan:
    """The splits over `rows` development rows (0..rows-1). The holdout is not an argument: the
    caller hands the development count, as `walk_forward.plan` takes `development` only."""
    if groups < 3:
        raise CpcvMisuse(f"groups={groups}: fewer than 3 groups is not a combinatorial split "
                         "(skfolio's own minimum, S4)")
    if not 1 < test_groups < groups:
        raise CpcvMisuse(f"test_groups={test_groups} with groups={groups}: k must be at least 2 "
                         "(k=1 is one path again) and below N (something must train)")
    if purge < 0 or embargo < 0:
        raise CpcvMisuse("purge and embargo cannot be negative")
    if rows // groups < 1:
        raise CpcvMisuse(f"{rows} rows cannot form {groups} groups; reducing the group count to "
                         "fit is the choice the split exists to keep out of the result")
    bounds = tuple((g * rows // groups, (g + 1) * rows // groups) for g in range(groups))
    notes = []
    if purge == 0 and embargo == 0:
        notes.append("PURGE AND EMBARGO BOTH ZERO: training rows either side of a tested group "
                     "are read; correct only where holding periods do not overlap the boundary")
    splits = []
    for i, tg in enumerate(itertools.combinations(range(groups), test_groups)):
        test, purged, embargoed = set(), set(), set()
        for g in tg:
            lo, hi = bounds[g]
            test.update(range(lo, hi))
            purged.update(range(max(0, lo - purge), lo))
            embargoed.update(range(hi, min(rows, hi + embargo)))
        purged -= test
        embargoed -= test | purged
        train = tuple(r for r in range(rows) if r not in test and r not in purged
                      and r not in embargoed)
        splits.append(Split(index=i, test_groups=tuple(tg), train=train,
                            test=tuple(sorted(test)), purged=len(purged),
                            embargoed=len(embargoed)))
    built = CpcvPlan(rows=rows, groups=groups, test_groups=test_groups, purge=purge,
                     embargo=embargo, bounds=bounds, splits=tuple(splits), notes=tuple(notes))
    thin = tuple(s.index for s in built.splits if s.thin)
    if thin:
        notes.append(f"THIN SPLITS {thin}: under {MIN_FOLD_ROWS} training rows after purge and "
                     "embargo. Reported, never resized.")
        built = CpcvPlan(rows=rows, groups=groups, test_groups=test_groups, purge=purge,
                         embargo=embargo, bounds=bounds, splits=tuple(splits), notes=tuple(notes))
    return built


def sharpe_per_bar(xs: Sequence[float]) -> Optional[float]:
    """The judge's estimator (mean over sample sd, ddof 1, per bar), as
    `fold_refit.RefitReading.walk_forward_only` reads it; None, never 0, on fewer than two bars."""
    xs = list(xs)
    if len(xs) < 2:
        return None
    m = sum(xs) / len(xs)
    var = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return m / math.sqrt(var) if var > 0 else 0.0


@dataclass(frozen=True)
class Path:
    index: int
    returns: Tuple[float, ...]
    #: groups whose split selected the cell, so their test bars are on this path
    groups_read: Tuple[int, ...]
    #: groups whose split's training span did not select the cell: no bars, as a walk-forward
    #: fold that does not select contributes none
    groups_unread: Tuple[int, ...]

    @property
    def sharpe_per_bar(self) -> Optional[float]:
        return sharpe_per_bar(self.returns)


def assemble(p: CpcvPlan,
             tested: Mapping[int, Optional[Mapping[int, Sequence[float]]]]) -> Tuple[Path, ...]:
    """The paths. `tested[split index]` is None where that split did not select, else a mapping
    group -> that group's out-of-sample returns in that split. A path's returns run in group
    order, so a path reads as one series through the development span."""
    out = []
    for j, row in enumerate(p.assignment()):
        rets, read, unread = [], [], []
        for g, s in enumerate(row):
            got = tested.get(s)
            if got is None:
                unread.append(g)
                continue
            rets.extend(float(x) for x in got[g])
            read.append(g)
        out.append(Path(index=j, returns=tuple(rets), groups_read=tuple(read),
                        groups_unread=tuple(unread)))
    return tuple(out)


def distribution(paths: Sequence[Path]) -> dict:
    """Every path's figure, then counts over them. No pass or fail word, no interval."""
    figs = [pa.sharpe_per_bar for pa in paths]
    formed = sorted(f for f in figs if f is not None)
    out = {"paths": [{"index": pa.index, "sharpe_per_bar": pa.sharpe_per_bar,
                      "bars": len(pa.returns), "groups_read": list(pa.groups_read),
                      "groups_unread": list(pa.groups_unread)} for pa in paths],
           "paths_formed": len(formed), "paths_total": len(paths),
           # identical paths are ONE reading, however many there are: on the judged station the
           # rules carry no fitted parameter, so two splits that select and merge the same bets
           # give the same returns (measured, research/data/R-CL1304/time_cpcv.txt)
           "distinct_paths": len({pa.returns for pa in paths if pa.sharpe_per_bar is not None}),
           "independent": False, "caution": NOT_INDEPENDENT}
    if formed:
        out.update(positive=sum(1 for f in formed if f > 0), min=formed[0],
                   median=formed[len(formed) // 2] if len(formed) % 2 else
                   (formed[len(formed) // 2 - 1] + formed[len(formed) // 2]) / 2,
                   max=formed[-1])
    return out
