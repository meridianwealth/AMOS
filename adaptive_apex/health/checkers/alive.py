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

WHAT THE BASELINE HOLDS (I08 HC-ALIVE-ORDER, 2026-10-02; build-order ruling
R-6b). The SPACING BETWEEN WRITES of a store, in days — never the store's age
on the night it was looked at. Until this date the baseline mixed the two: the
backfill seeded it with "gaps between consecutive DISTINCT dates" and the
nightly then appended the age at the moment of the run into the same list. An
age depends on when the run happened; a spacing does not. `observe` records a
spacing when it sees that a write has happened since the last look, and the
OPEN gap — how long since the last write, the thing being judged — is never
recorded, so a stall cannot move the limit it is judged by. Simulated before
it was built (ledger addendum 501, 400 worlds a cell): false alarms per 100
healthy nights 0.00 against 1.55 on a daily writer and 2.52 against 10.78 on
an irregular one, every stall still caught. Recording only in-control points
instead — the first idea — measured 10.81 and was dropped.

A STORE NEVER SEEN WRITTEN. With too few spacings there is no deadline, and
a store that simply stopped would read UNMEASURED for ever. So the looks since
the last seen write are counted, and at BASELINE_FLOOR of them (the same 20
the firm tier rests on, reused) the absence of a write is the measurement:
AMBER, saying so. A snapshot store (not a row ledger) is exempt — a signed
record is meant to sit still — and is judged only once it has shown, by being
rewritten, that it is a refreshed store.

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
LAST_WRITE_BASENAME = "alive_last_write.json"

#: A store's last-write time must move by more than this, in seconds, to
#: count as a new write. File times are exact; this only absorbs float noise.
WRITE_EPSILON_S = 1.0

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
    #: Epoch of the look, threaded in from the runner's one clock read. With
    #: it the check can tell that a write happened since the last look and
    #: record the spacing; without it (a drill) the check only judges.
    observed_at: Optional[float] = None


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
        self._last_write_path = os.path.join(root, LAST_WRITE_BASENAME)
        self.samples: Dict[str, List[float]] = {}
        self._last_on: Dict[str, str] = {}
        #: stage -> {"t": epoch of the last write seen, "quiet": looks since}
        self._last_write: Dict[str, dict] = {}
        if os.path.exists(self._last_write_path):
            with open(self._last_write_path, encoding="utf-8") as fh:
                self._last_write = json.load(fh)
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                self.samples = json.load(fh)
        if os.path.exists(self._last_on_path):
            with open(self._last_on_path, encoding="utf-8") as fh:
                self._last_on = json.load(fh)
        if not read_only:
            os.makedirs(self.root, exist_ok=True)

    def observe(self, stage: str, age_days: float, now: float,
                on: Optional[str] = None, *,
                persist: bool = True) -> Optional[float]:
        """One look at a store last written ``age_days`` ago.

        If a write has happened since the last look, the spacing between the
        two last-writes is recorded, in days, and returned. The open gap
        itself is never recorded. One look per stage per DAY when ``on`` is
        given: a second run the same day changes nothing, so same-day probe
        runs cannot stack short spacings into a hair-trigger limit (the
        2026-09-07 false ambers)."""
        if on is not None and self._last_on.get(stage) == on:
            return None
        last_write = now - age_days * 86400.0
        entry = self._last_write.get(stage)
        span = None
        if entry is None:
            self._last_write[stage] = {"t": last_write, "quiet": 0}
        elif last_write > entry["t"] + WRITE_EPSILON_S:
            span = (last_write - entry["t"]) / 86400.0
            self.samples.setdefault(stage, []).append(span)
            self._last_write[stage] = {"t": last_write, "quiet": 0}
        else:
            entry["quiet"] = int(entry.get("quiet", 0)) + 1
        if on is not None:
            self._last_on[stage] = on
        if persist:
            self.flush()
        return span

    def flush(self) -> None:
        """Write what ``observe`` holds. A caller looking at many stores
        passes ``persist=False`` and flushes once."""
        if self.read_only:
            return
        os.makedirs(self.root, exist_ok=True)
        for path, obj in ((self._last_write_path, self._last_write),
                          (self._last_on_path, self._last_on),
                          (self.path, self.samples)):
            from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
            _dr.write_text(path, json.dumps(obj, sort_keys=True), encoding="utf-8")

    def quiet_looks(self, stage: str) -> int:
        """Looks at this stage since a write was last seen."""
        return int((self._last_write.get(stage) or {}).get("quiet", 0))

    def record(self, stage: str, age: float,
               on: Optional[str] = None) -> None:
        """Append one SPACING sample directly — the backfill's historical
        gaps and a drill's planted baseline. The nightly does not call this;
        it calls ``observe``.

        One observation per stage per DAY when ``on`` is given: the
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
                from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
                _dr.write_text(self._last_on_path, json.dumps(self._last_on, sort_keys=True), encoding="utf-8")
        self.samples.setdefault(stage, []).append(age)
        if self.read_only:
            return
        os.makedirs(self.root, exist_ok=True)
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(self.path, json.dumps(self.samples, sort_keys=True), encoding="utf-8")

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
    """One stage, one verdict. The open gap (``age_ticks``) is judged
    against the limit of the spacings between writes and is NEVER recorded
    into it. When the look carries its own time, a write seen since the last
    look closes a spacing first (measuring never stops) — see ``observe``.

    ``amber_streak`` is the caller-held count of consecutive ambers on this
    stage; three -> RED (freeze_policy). Returned updated."""
    if obs.observed_at is not None:
        baselines.observe(obs.stage, obs.age_ticks, obs.observed_at,
                          on=obs.run_on)
    deadline = baselines.deadline(obs.stage)

    if obs.availability == "HALT":
        outcome, detail = "RED", (
            f"{obs.stage}: component_health reports HALT — availability "
            "verdict carried, not re-derived")
        streak = 0
    elif deadline is None and baselines.quiet_looks(obs.stage) >= BASELINE_FLOOR:
        streak = amber_streak + 1
        outcome = "RED" if streak >= 3 else "AMBER"
        detail = (f"{obs.stage}: no write seen in "
                  f"{baselines.quiet_looks(obs.stage)} looks (age "
                  f"{obs.age_ticks:.2f}); too few spacings to set a deadline "
                  "— the absence of a write is the measurement")
    elif deadline is None:
        outcome = "SKIPPED"
        n = len(baselines.samples.get(obs.stage, []))
        detail = (f"{obs.stage}: deadline UNMEASURED ({n}/{PROVISIONAL_FLOOR} "
                  "spacings between writes seen) — measuring, not passing")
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
