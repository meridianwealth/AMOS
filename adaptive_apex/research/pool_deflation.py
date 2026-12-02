"""The programme's trial count and Sharpe dispersion, read from the KC4 pool, as
the creation score deflates against them (F17 / CL-07).

**THE GAP (R3).** R-CL-23 deflates the creation score *"against the clustered
effective trial count from the trial registry"* and ARCH-06 s18 makes that count
*"monotonic across the programme, never reset"*. The judge passed the cluster
count of ONE cell's grid, 2 on most rows, and the variance of that grid; the hold
route passed its own running count of screens, so 34 holds judged in one sweep
read 11 up to 694 and their scores fell with the order they were judged in, not
with their evidence. Two owners disagreed, which is R4 clause (a)'s finding.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE: it sets the variance at the
HOLDOUT'S OWN LENGTH, and it counts cells rather than re-reads.

THE COUNT
=========
`effective_trials` = the sum over every sweep cell (family, instrument, bar size)
of that cell's largest measured cluster count, plus every hold screen, plus the
screen keys beyond the sweep cells, each taken as one bet. All bar sizes count: it
is one programme. Three decisions, each measured
(`research/R-F17-creation-feedback-circuit.md`):

  * **Summed, not re-clustered.** ONC over the whole registry was the obvious
    build and it fails: on seeded samples of real daily cells it read 29 of 60, 48
    of 150 and then 6 of 300, so the count FELL as cells were added, and it runs a
    KMeans for every candidate K. The sum treats cells as independent, an
    overcount, and the overcount costs little: E[max SR] grows like
    sqrt(2 ln N), so doubling about 5,000 moves the daily bar about 5%.
  * **A cell counts once.** A re-judgement reads an overlapping holdout, and
    addendum 642 rules re-reads out of the count. The largest K over a cell's
    batches keeps the count monotonic in `as_of`, as s18 requires.
  * **A cell with no measured cluster counts `UNMEASURED_CELL_K`.** Cluster ids
    start with F06, so most of the pool has none.

THE VARIANCE
============
`trial_sr_variance` as `deflate` takes it is the variance of the Sharpes a trial
of THIS length would show. The pool's dev Sharpes were measured on long windows,
so their variance understates a short holdout's noise, and on planted worlds a
plain pool variance ranked lucky short holdouts above real edges (AUC down 0.133,
SE 0.038, against the cell arm). So the dispersion of TRUE Sharpes is estimated by
moments, variance minus mean sampling noise, floored at zero, and the holdout's
noise is added back: `variance_at(T)` = dispersion + 1/T. Bailey and Lopez de
Prado state V[SR] across the trials and Lopez de Prado and Lewis rescale it to the
selected strategy's FREQUENCY; the rescaling to its LENGTH is ours, grade E, and
carried by `scripts/mc_cl07_pool_deflation.py`. Dispersion is read within the
candidate's own bar size, so no annualisation enters.

The score gates nothing (addendum 621); this changes what it says, never a
verdict. DETERMINISM: a pure function of the trials and `as_of`. No clock, no I/O.

THE NESTED LOOK (added 2026-12-02, F266 / CL-994, R-CL994-1 PROVISIONAL; nothing
above changed)
==================================================================================
`regime_weight_test.run_nested_test` registers one EPISODE `<sid>-NESTED` per
judged strategy (R-CL-09: *"ONE trial in KC4 (nested), not three"*). The EPISODE
branch above reads only screen keys, so until this date the look was skipped without
a word. It is now read as R-CL-23's clustered count reads its parent: **inside its
own cell**. A flat look tests the development stream KC4 already tested (only the
benchmark differs), so in a cell already counted it adds nothing; a cell present only
through looks counts `UNMEASURED_CELL_K`; a look whose `w_form` is not `flat`, or is
not recorded, is a configuration of its own and adds one (lower-tail correlation to
its parent fell to 0.53 on live series, which no linear clustering covers). The
reading names `nested_looks`, `nested_cells_added` and `nested_non_flat`. This rests
on the station gating nothing; `tests/test_cl994_nested_trial_count.py` fails by name
the day it does. The alternative, one per look (about +14,868 a year at the measured
rate), is the ruling's other option: `research/R-CL994-1-nested-trial-count-ask.md`.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Iterable, Optional

from adaptive_apex.research.trial_registry import (
    TrialRegistryMisuse, TrialType, parse_cluster_id)

#: R1, derived from data: the loop's own floor on a cell's count
#: (`max(clustered.effective_trials, 2)`); the mean K measured where ids exist on
#: daily cells was 2.10 on 2026-11-04.
UNMEASURED_CELL_K = 2
#: R1, chosen a priori: the estate's CLT rule of thumb for a moment estimate
#: (`creation_feedback.MIN_OBS_REGIME_CELL`). Below it dispersion reads 0 and says so.
MIN_TRIALS_FOR_DISPERSION = 30

_DEV_FORM = re.compile(r"dev Sharpe (-?[0-9.]+(?:[eE]-?\d+)?) over (\d+) bars")
_SCREEN_KEY = re.compile(r"^SCREEN-(.+)-\d{4}-\d{2}-\d{2}")
_HOLD_SCREEN = "HOLD-SCREEN-"


class PoolDeflationMisuse(Exception):
    """A reading asked of something that cannot supply one."""


@dataclass(frozen=True)
class PoolReading:
    """The programme as of one date, for one bar size's dispersion."""

    as_of: str
    interval: str
    effective_trials: int
    sweep_cells: int
    cells_measured: int
    cells_unmeasured: int
    sweep_clusters: int
    hold_screens: int
    screens_beyond_sweep: int
    dispersion: float
    dispersion_trials: int
    dispersion_basis: str
    #: F266 / CL-994 (R-CL994-1, PROVISIONAL): the nested regime-weight looks
    #: (`<sid>-NESTED`) read as of this date, the cells present only through
    #: them, and the looks counted one each for a w that is not `flat`.
    nested_looks: int = 0
    nested_cells_added: int = 0
    nested_non_flat: int = 0

    def variance_at(self, holdout_bars: int) -> float:
        """The variance of Sharpe a trial of this length would show."""
        if holdout_bars < 2:
            raise PoolDeflationMisuse(
                f"holdout_bars={holdout_bars}: a Sharpe needs two bars")
        return self.dispersion + 1.0 / holdout_bars

    def as_record(self, holdout_bars: Optional[int] = None) -> dict:
        rec = {
            "state": "MEASURED", "scope": "programme", "as_of": self.as_of,
            "interval": self.interval,
            "pool_effective_trials": self.effective_trials,
            "sweep_cells": self.sweep_cells,
            "cells_measured": self.cells_measured,
            "cells_unmeasured": self.cells_unmeasured,
            "sweep_clusters": self.sweep_clusters,
            "hold_screens": self.hold_screens,
            "screens_beyond_sweep": self.screens_beyond_sweep,
            "dispersion": self.dispersion,
            "dispersion_trials": self.dispersion_trials,
            "dispersion_basis": self.dispersion_basis,
            "nested_looks": self.nested_looks,
            "nested_cells_added": self.nested_cells_added,
            "nested_non_flat": self.nested_non_flat,
        }
        if holdout_bars is not None:
            rec["holdout_bars"] = holdout_bars
            rec["variance_used"] = self.variance_at(holdout_bars)
        return rec


def _cell_of(trial) -> Optional[tuple]:
    parts = (trial.instrument_bar_size or "").split()
    if len(parts) != 2 or not trial.family:
        return None
    return trial.family, parts[0], parts[1]


def _k_of(cluster_id: Optional[str]) -> Optional[int]:
    if not cluster_id:
        return None
    try:
        return parse_cluster_id(cluster_id)[3]
    except TrialRegistryMisuse:
        return None


def read_pool(trials: Iterable, *, as_of: str, interval: str) -> PoolReading:
    """The reading as of `as_of`; a trial dated after it does not exist yet."""
    if not as_of or not interval:
        raise PoolDeflationMisuse(
            f"as_of={as_of!r}, interval={interval!r}: a reading is point in "
            "time and its dispersion belongs to one bar size")
    day = as_of[:10]
    k_of_cell: dict = {}
    batches: dict = {}
    screens, holds = set(), set()
    looks, look_cells, non_flat = 0, set(), 0
    for t in trials:
        if (t.date or "")[:10] > day:
            continue
        if t.trial_type is TrialType.EPISODE and t.trial_id.endswith("-NESTED"):
            # F266 / CL-994: a nested look (the id run_nested_test registers)
            # joins its own cell; a w other than flat, or none recorded, is a
            # configuration of its own
            looks += 1
            cell = _cell_of(t)
            if cell is not None:
                look_cells.add(cell)
            if t.w_form != "flat":
                non_flat += 1
            continue
        if t.trial_type is TrialType.SWEEP_VARIANT:
            cell = _cell_of(t)
            if cell is None:
                continue
            k = _k_of(t.cluster_id)
            k_of_cell[cell] = max(k_of_cell.get(cell) or 0, k or 0) or None
            found = _DEV_FORM.search(t.result_summary or "")
            if found and cell[2] == interval:
                batches.setdefault(cell, {}).setdefault(t.date[:10], []).append(
                    (float(found.group(1)), int(found.group(2))))
        elif t.trial_id.startswith(_HOLD_SCREEN):
            holds.add(t.trial_id)
        elif t.trial_type is TrialType.EPISODE:
            found = _SCREEN_KEY.match(t.trial_id)
            if found:
                screens.add(found.group(1))
    measured = sum(1 for k in k_of_cell.values() if k)
    clusters = sum((k or UNMEASURED_CELL_K) for k in k_of_cell.values())
    look_only = len(look_cells - set(k_of_cell))
    beyond = max(0, len(screens) - len(k_of_cell))
    # a cell's NEWEST batch only: a re-judgement re-reads an overlapping window
    # and would weight the dispersion by how often a cell was revisited
    sharpes = [m for by_day in batches.values() for m in by_day[max(by_day)]
               if m[1] >= 2]
    dispersion, basis = 0.0, (f"{len(sharpes)} {interval} trials, below "
                              f"{MIN_TRIALS_FOR_DISPERSION}: dispersion read as "
                              "0 and the holdout's noise stands alone")
    if len(sharpes) >= MIN_TRIALS_FOR_DISPERSION:
        mean = sum(s for s, _ in sharpes) / len(sharpes)
        total = sum((s - mean) ** 2 for s, _ in sharpes) / (len(sharpes) - 1)
        noise = sum(1.0 / t for _, t in sharpes) / len(sharpes)
        dispersion = max(0.0, total - noise)
        basis = (f"variance {total:.6g} less mean noise {noise:.6g} across "
                 f"{len(sharpes)} {interval} trials")
    return PoolReading(
        as_of=day, interval=interval,
        effective_trials=(clusters + len(holds) + beyond
                          + look_only * UNMEASURED_CELL_K + non_flat),
        sweep_cells=len(k_of_cell), cells_measured=measured,
        cells_unmeasured=len(k_of_cell) - measured, sweep_clusters=clusters,
        hold_screens=len(holds), screens_beyond_sweep=beyond,
        dispersion=dispersion, dispersion_trials=len(sharpes),
        dispersion_basis=basis, nested_looks=looks,
        nested_cells_added=look_only, nested_non_flat=non_flat)


def expected_bar_change(n_from: int, n_to: int) -> float:
    """sqrt(ln n_to / ln n_from), the rough scale of E[max SR] between two counts;
    a reader's aid for the order effect, used by the gate and never by the judge."""
    if n_from < 2 or n_to < 2:
        raise PoolDeflationMisuse("a count below 2 has no maximum to speak of")
    return math.sqrt(math.log(n_to) / math.log(n_from))
