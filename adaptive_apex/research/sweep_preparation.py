"""R-CL475-1 (ledger addendum 1024), the preparation half: which queued
instrument the creation loop PREPARES, and how the data-gate record stays whole
when it does not.

THE GAP, NAMED (R3). `scripts/loop_background.py` called `prepare_instrument`
for every queued (instrument, interval) before the arm cap was consulted.
Measured on sweep tick 288 (2026-11-01T17:36 to 2026-11-02T02:36, 8.9 h): about
6,400 instrument-intervals were queued, 215 family cells ran, and 713
instrument-level refusal rows were written. Every other prepared instrument
passed the gate and then had all its cells DEFERRED by the arm cap, so the
preparation (a vendor refresh, the gate, the labels) was thrown away. Every
intraday arm runs ONE cell a sweep, so on those arms almost every preparation
after the first runnable instrument was waste. What the system did in the gap's
absence: a sweep took ~9 h, about 89% of it before the instrument-level rows
(research/R-F07-hunt-allocator-learner.md, CL-475).

THE MECHANISM, and what it does that the check does not require.
  * `should_prepare` is asked BEFORE preparation. An instrument is prepared
    unless ALL of these hold: its interval is intraday, the sweep is capped,
    its arm has spent its cells for this sweep, and it cannot carry a pending
    coverage-quota look (`quota_candidate`, the same test the cell pipeline
    applies). A skipped instrument is NOT marked done: it is eligible on the
    next sweep, exactly like a deferred cell.
  * THE DAILY INTERVAL IS ALWAYS PREPARED. The premium stage
    (`adaptive_apex/research/premium_stage.py`) observes every prepared daily
    instrument, registers each hold screen once, ever, and forms bucket groups
    from the members it observed in the sweep. Skipping a daily instrument
    would change which members a once-ever bucket verdict is judged on. That
    is a change in what is judged, not waste, so it is out of this act's scope.
  * THE GATE RECORD STAYS WHOLE. `data/loop_state/bg_data_gate.json` is read
    by the fabric's hand-off (`adaptive_apex/prospecting/handoff.py`
    `gate_finding`), by the failure-learning line and by the emitter. The loop
    kept the records in a process global and rewrote the file from it, so a
    restarted loop wrote only what it had prepared since starting. While every
    instrument was prepared every sweep, that was invisible. Once preparation
    is skipped, a record not re-measured would vanish at the next restart and
    the hand-off would read "gate: unmeasured". `carry_in` loads the previous
    file under the in-memory records at sweep start and flags each record
    `carried` with the day it was last gated (`gated_on`). A record the sweep
    re-measures is a NEW dict written by `prepare_instrument`, which carries
    no flag. `stamp_out` dates those with the sweep's run day at the write.
    Every reader keeps reading the same keys, and the age of a verdict is now
    on the record, where before it was implicit.

THE FIRST PLANT (1024 (ii)): `scripts/mc_cl475_daily_budget.py` runs the
hand-off's own reader over the file a skipping sweep writes after a restart,
and requires every spawned strategy's gate state to equal the state a
non-skipping sweep gives. Without `carry_in` it reads "unmeasured" and is RED.

DETERMINISM: no clock. The run day is threaded in.
"""

from __future__ import annotations

from typing import Mapping, MutableMapping, Optional, Tuple

#: The premium stage's hold interval. Read from its owner, so the two cannot
#: drift (`premium_stage.HOLD_INTERVAL`); the literal is the fallback only
#: while that module cannot import (it imports numpy and the trial registry).
try:
    from adaptive_apex.research.premium_stage import HOLD_INTERVAL as _HOLD
except Exception:                                       # noqa: BLE001
    _HOLD = "1d"
ALWAYS_PREPARED_INTERVAL = _HOLD

SKIP_POLICY = ("R-CL475-1 (ledger addendum 1024): an intraday instrument is "
               "not prepared once its arm has spent this sweep's cells, unless "
               "it can carry a pending quota look; the daily interval is always "
               "prepared (premium stage and bucket groups); a skipped "
               "instrument is not marked and is eligible next sweep")


def quota_candidate(sym: str, *, bucket_of: Mapping[str, str],
                    quota_pending, quota_member: Mapping) -> bool:
    """Can `sym` carry a pending quota look this sweep? The cell pipeline's
    own test, lifted: a pending (effect, bucket) whose bucket is `sym`'s and
    whose assigned member is `sym` or unassigned."""
    bkt = bucket_of.get(sym, "unbucketed")
    return any(b == bkt and quota_member.get((f, b), sym) == sym
               for f, b in quota_pending)


def should_prepare(*, interval: str, arm: str, run_by_arm: Mapping[str, int],
                   cap_by_arm: Optional[Mapping[str, int]],
                   quota_ok: bool) -> Tuple[bool, str]:
    """(prepare?, why). Pure; the loop asks it before `prepare_instrument`."""
    if interval == ALWAYS_PREPARED_INTERVAL:
        return True, "daily interval: always prepared (premium stage)"
    if not cap_by_arm:
        return True, "uncapped sweep: every instrument is prepared"
    if run_by_arm.get(arm, 0) < cap_by_arm.get(arm, 10 ** 9):
        return True, "the arm has cells left this sweep"
    if quota_ok:
        return True, "carries a pending quota look"
    return False, "the arm's cells for this sweep are spent: not prepared, not marked"


def carry_in(records: MutableMapping[str, dict], previous: Optional[Mapping],
             ) -> int:
    """At sweep start: load the previous file's records under the in-memory
    ones, and flag EVERY record now held as carried with the day it was last
    gated. Returns how many came from the file. A record a sweep re-measures
    is replaced by a new dict, so the flag never survives a fresh measurement."""
    prev_on = str((previous or {}).get("run_on") or "")
    loaded = 0
    for k, rec in dict((previous or {}).get("records") or {}).items():
        if k not in records and isinstance(rec, dict):
            records[k] = dict(rec)
            records[k].setdefault("gated_on", prev_on or None)
            loaded += 1
    for rec in records.values():
        if isinstance(rec, dict) and not rec.get("carried"):
            rec["carried"] = True
            rec.setdefault("gated_on", prev_on or None)
    return loaded


def stamp_out(records: MutableMapping[str, dict], run_on: str) -> int:
    """At the write: date every record measured this sweep (no `carried`
    flag) with the sweep's run day. Returns how many were measured."""
    n = 0
    for rec in records.values():
        if isinstance(rec, dict) and not rec.get("carried"):
            rec["gated_on"] = run_on
            n += 1
    return n
