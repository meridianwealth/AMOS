"""ALIVE — bounded liveness. Build step 5, started in MEASURING MODE.

H16, verbatim: deadlines come *"from the first phase's MEASURED
distribution (control limits); `unmeasured` until then — no invented
deadlines"*. Invented deadlines are the fixed-margin mistake. So this
checker has two modes and says which it is in:

* MEASURING: it records stage ages and queue depths into its baseline and
  reports ``UNMEASURED`` — visible, honest, and not a pass;
* ENFORCING: once a stage's baseline holds >= BASELINE_FLOOR observations,
  the deadline is the baseline's upper control limit and breaches go AMBER
  (three consecutive -> RED, spec ``freeze_policy.amber``).

BASELINE_FLOOR = 20 observations. CHOSEN A PRIORI, and not free-handed: it
is the same matured-N floor the estate already rules for channel authority
(M-R2/M-R3, precision floors at matured N >= 20) — nothing new is chosen,
the existing floor is reused (the R-CL-16 pattern).

WIRING, NOT DUPLICATING (capability check on record, 2026-09-04):
``runtime/component_health.py`` classifies component AVAILABILITY
(load-bearing vs non-blocking, §30) and ``runtime/source_health.py`` holds
the source RECOVERING state. Neither watches queue ages or time-in-stage —
that gap is this module. Their verdicts enter here as observations
(``availability`` field), so a HALT from component_health surfaces as an
ALIVE red rather than being re-derived. No fourth copy.

REPEAT-ACTION DETECTOR: identical action set across N ticks with no state
change = loop. N is from the measured baseline; until measured, the
detector reports UNMEASURED (it never guesses N).
"""

from __future__ import annotations

import json
import os
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .. import HEALTH_DATA_DIR
from ..ledger import CheckReceipt

BASELINE_BASENAME = "alive_baselines.json"

#: Observations a stage needs before its deadline is FIRM. See module
#: docstring: M-R2/M-R3's matured-N floor, reused (Montgomery's 20+
#: trial-limit convention agrees — grade A).
BASELINE_FLOOR = 20

#: PROVISIONAL deadline floor — Wheeler's trial limits: useful from five
#: or six values, revised per point (grade B: shapes, so the deadline is
#: flagged provisional; it never claims firmness early). Added 2026-09-07.
PROVISIONAL_FLOOR = 6

#: Control-limit multiple over the baseline. 3-sigma — H8's Shewhart
#: convention (ARL0 ~ 370; grade A), the same limit PRODUCTIVE uses.
SIGMA_LIMIT = 3.0

#: XmR upper-limit constant (3/d2, d2=1.128): the moving-range estimator
#: is the standard dispersion basis for individuals data (grade A).
XMR_CONSTANT = 2.66


@dataclass(frozen=True)
class StageObservation:
    run_on: str
    stage: str            #: e.g. "tester.t1" or "fabric.screen_queue".
    age_ticks: float      #: Oldest item's age, threaded in by the probe.
    queue_len: int
    heartbeat_age: float  #: Ticks since the stage last wrote its ledger.
    availability: str = "OPERATIONAL"  #: From component_health, verbatim.


class AliveBaselines:
    """Per-stage measured distributions. Persisted so the first phase's
    measurements survive process restarts.

    ``read_only`` (I02 HC-BOUNDARY, 2026-10-02): the baselines are loaded
    and ``record`` updates them IN MEMORY only, so a caller may judge an
    observation against the live estate without becoming one of its
    samples. A test that evaluated a monitor on the live root recorded a
    2027-epoch age into the truth layer's baseline and the deadline read
    321.66 days (ledger addendum 496)."""

    def __init__(self, root: str = HEALTH_DATA_DIR, *,
                 read_only: bool = False) -> None:
        self.root = root
        self.read_only = read_only
        self.path = os.path.join(root, BASELINE_BASENAME)
        self._last_on_path = os.path.join(root, "alive_last_on.json")
        self.samples: Dict[str, List[float]] = {}
        self._last_on: Dict[str, str] = {}
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                self.samples = json.load(fh)
        if os.path.exists(self._last_on_path):
            with open(self._last_on_path, encoding="utf-8") as fh:
                self._last_on = json.load(fh)
        if not read_only:
            os.makedirs(self.root, exist_ok=True)

    def record(self, stage: str, age: float,
               on: Optional[str] = None) -> None:
        """One observation per stage per DAY when ``on`` is given: the
        cadence being measured is daily (the nightly design), and several
        same-day probe runs would stack near-identical samples into a
        hair-trigger deadline — the 2026-09-07 run's own false ambers.
        ``on=None`` (backfill's historical gaps) always records."""
        if on is not None:
            last = self._last_on.get(stage)
            if last == on:
                return
            self._last_on[stage] = on
            if not self.read_only:
                with open(self._last_on_path, "w", encoding="utf-8") as fh:
                    json.dump(self._last_on, fh, sort_keys=True)
        self.samples.setdefault(stage, []).append(age)
        if self.read_only:
            return
        os.makedirs(self.root, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self.samples, fh, sort_keys=True)

    def deadline(self, stage: str) -> Optional[float]:
        """Upper natural-process limit (XmR), or None while below the
        provisional floor. Ask ``tier`` whether it is firm yet."""
        xs = self.samples.get(stage, [])
        if len(xs) < PROVISIONAL_FLOOR:
            return None
        mean = statistics.fmean(xs)
        mrs = [abs(b - a) for a, b in zip(xs, xs[1:])]
        mr_bar = statistics.fmean(mrs) if mrs else 0.0
        if mr_bar == 0:
            # No dispersion OBSERVED yet (e.g. several same-day probe
            # runs all reading age ~0): limits need measured variation;
            # a zero-width deadline is a hair-trigger, not a measurement
            # (2026-09-07 — the first run's own false ambers).
            return None
        return mean + XMR_CONSTANT * mr_bar

    def tier(self, stage: str) -> str:
        n = len(self.samples.get(stage, []))
        if n < PROVISIONAL_FLOOR:
            return "UNMEASURED"
        return "PROVISIONAL" if n < BASELINE_FLOOR else "FIRM"


def check_alive(obs: StageObservation, baselines: AliveBaselines,
                component_no: int, component_label: str,
                amber_streak: int = 0) -> Tuple[CheckReceipt, int]:
    """One stage, one verdict. Records the observation into the baseline
    FIRST (measuring never stops), then judges if a deadline exists.

    ``amber_streak`` is the caller-held count of consecutive ambers on this
    stage; three -> RED (freeze_policy). Returned updated."""
    baselines.record(obs.stage, obs.age_ticks, on=obs.run_on)
    deadline = baselines.deadline(obs.stage)

    if obs.availability == "HALT":
        outcome, detail = "RED", (
            f"{obs.stage}: component_health reports HALT — availability "
            "verdict carried, not re-derived")
        streak = 0
    elif deadline is None:
        outcome = "SKIPPED"
        n = len(baselines.samples.get(obs.stage, []))
        detail = (f"{obs.stage}: deadline UNMEASURED ({n}/{BASELINE_FLOOR} "
                  "baseline observations) — measuring, not passing")
        streak = amber_streak
    elif obs.age_ticks > deadline:
        streak = amber_streak + 1
        if streak >= 3:
            outcome, detail = "RED", (
                f"{obs.stage}: age {obs.age_ticks:.1f} > measured deadline "
                f"{deadline:.1f} for the third consecutive run")
        else:
            outcome, detail = "AMBER", (
                f"{obs.stage}: age {obs.age_ticks:.1f} > measured deadline "
                f"{deadline:.1f} (amber {streak}/3)")
    else:
        outcome, detail = "GREEN", (
            f"{obs.stage}: age {obs.age_ticks:.1f} within measured "
            f"deadline {deadline:.1f}")
        streak = 0

    return CheckReceipt(
        run_on=obs.run_on, checker="ALIVE", component_no=component_no,
        component_label=component_label, question_id=f"{obs.stage}.A1",
        outcome=outcome, seed=None,
        inputs_note=(f"stage={obs.stage} age={obs.age_ticks} "
                     f"queue={obs.queue_len} avail={obs.availability}"),
        detail=detail), streak


# --------------------------------------------------------------------------
# Repeat-action detector.
# --------------------------------------------------------------------------

def detect_repeat_action(action_hashes: Sequence[str],
                         state_hashes: Sequence[str],
                         n_from_baseline: Optional[int]) -> str:
    """Identical action set across N ticks with NO state change = loop.

    Returns GREEN | RED | UNMEASURED. N comes from the measured baseline;
    None means unmeasured and the detector refuses to invent one."""
    if n_from_baseline is None:
        return "UNMEASURED"
    if len(action_hashes) < n_from_baseline:
        return "GREEN"
    tail_a = action_hashes[-n_from_baseline:]
    tail_s = state_hashes[-n_from_baseline:]
    if len(set(tail_a)) == 1 and len(set(tail_s)) == 1:
        return "RED"
    return "GREEN"
