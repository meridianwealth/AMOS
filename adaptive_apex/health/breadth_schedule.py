"""HC.breadth.record — R5's yearly breadth record, TAKEN on schedule and watched.

**THE GAP, NAMED BEFORE THE BUILD (R3; fault CL-248, cluster
F77-BREADTH-RECORD-UNSCHEDULED).** Addendum 533's R5, ratified 2026-10-03:
*"the effective rank is measured yearly with its sd (0.10 at 3,300 bars), may
never fall"*. F13 (addendum 703) built the record (`tools/breadth.py record`)
and took the first one by hand on 2026-10-13. Nothing ran it again, nothing
knew when it was due, and nothing would have said so when it was a year old:
no file under `scripts/` or `adaptive_apex/` called it. In the gap's absence
the next record would have been taken only if a session remembered, and R5's
"never fall" could lapse with no record of the lapse.

**WHAT THIS DOES.** The nightly asks one question:

  * the DUE DATE is ANCHORED to the first record, never chained from the
    newest: period k opens on the anchor's k-th anniversary (a 29 February
    anchor opens on 28 February in a common year). Chen, Toueg & Aguilera
    (DSN 2000; IEEE Trans. Computers 2002) show that a timer restarted at each
    arrival has no bound on detection time and that deadlines fixed to the
    SCHEDULED times do; chained, the record's date drifts later every year by
    however late it was taken (measured in `scripts/mc_f77_breadth_schedule.py`).
    R-F77-1, RATIFIED as worded (addendum 715; a rolling schedule drifted up to
    145 days in its break test);
  * on the FIRST NIGHT a period is open and unrecorded, in the live tree, the
    record is TAKEN by running the tool in a subprocess (so the loop's import
    tree never enters the nightly, and a hang is bounded by a timeout). It
    costs about 22 seconds once a year (measured 2026-10-14), so H11's
    tier-by-cost puts it on the first night, not the next Sunday (R-F77-2,
    RATIFIED in addendum 722). Its break test
    (`artifacts/breaktest_rf77_2_2026-10-15/`) HOLDS: the weekly tier is 12 to
    13 days late at the p99 on the real miss rate, 29 days slower to read a
    broken take as RED, meets the gate's false-RED bar at no grace up to 30
    days, and saves no hang time;
  * the record is WRITE-ONCE and its date never goes backwards (the tool
    refuses both), so a manual run and the nightly on one day, or an estate
    copy's planted run day, can never make a second record for a period
    (Beyer et al., *Site Reliability Engineering* ch. 24: skip rather than
    double-launch, and keep the record of what launched).

The receipt:

  GREEN    not due, the newest record holds and is committed; or taken tonight
           and it holds
  AMBER    the newest record reads FALL under R5's never-fall (R-F13-2) — an
           INTERIM reading when that record is off-schedule (R-F77-3, RATIFIED
           in addendum 715 with that wording; the detail says so); or it
           has sat uncommitted more than COMMIT_GRACE_DAYS (an untracked file
           is one `git clean` from gone — CL-167's rule)
  ERROR    due, and tonight's take failed — the tool's own words — inside the
           grace (GRACE_DAYS, one day, chosen by the gate's rule)
  RED      due for more than GRACE_DAYS with no record: the yearly record has
           lapsed, which R5 forbids
  SKIPPED  not the live tree (an estate copy never takes the record), or a
           record dated after `run_on` exists (a planted past run day)

A period that passed with no record at all is named in every receipt's detail
and in the next record itself (`missed_periods`); history cannot be repaired,
so it is evidence, not a standing colour.

Born in SHADOW (H68): AMBER and RED are capped to SKIPPED with what they would
read until the detector gate adopts the question. **The TAKE is not capped** —
it is a ruled job, not a detector, and runs whether or not the alarm may sound
(the F58 weekly evidence snapshot is the precedent: H38a lets the checker
orchestrate a ruled job).

DETERMINISM: no clock is read. `run_on` is the caller's date, the runner and
the commit check are passed in, and the record's data are cut at its own date
by the tool (`tools/breadth.py`, point in time).
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence, Tuple

from .ledger import CheckReceipt

SCHEDULE_VERSION = "breadth-schedule-1"
QUESTION = "HC.breadth.record"
#: The record measures the diversity of the family book the loop hunts —
#: the family-coverage component's subject (chosen a priori).
COMPONENT = (13, "Family-coverage quota")
#: R5 (addendum 533, ratified 2026-10-03): "measured yearly".
PERIOD_YEARS = 1
#: Days a period may stand open and unrecorded before RED. DERIVED FROM DATA
#: AND SIMULATION by a rule fixed before the run (`scripts/mc_f77_breadth_schedule.py`):
#: the smallest of 1, 3, 7, 14, 30 with ZERO false RED in the measured world
#: (the nightly missed 1 of 40 nights, 2026-09-04 .. 10-14) and at most one
#: per 100 periods in the stressed one. It picked 1 (stressed: 0.23 per 100
#: periods; 7 days read 0.115). The author's a-priori 7 was refuted by its own
#: rule and is not kept: because the take runs EVERY night, a period still
#: open after one more night means the take failed twice, which is a person's
#: act already, and the night-1 ERROR has said why.
GRACE_DAYS = 1
#: Days a taken record may sit untracked before AMBER (chosen a priori: one
#: weekly cycle, the same bound as the take's grace).
COMMIT_GRACE_DAYS = 7
#: The subprocess bound: about 30x the measured 22 s (chosen a priori).
TAKE_TIMEOUT_S = 900

RECORD_REL = ("artifacts", "breadth")
_NAME = re.compile(r"^breadth_(\d{4}-\d{2}-\d{2})\.json$")

NO_RECORD, NOT_DUE, DUE, BACKDATED = "NO_RECORD", "NOT_DUE", "DUE", "BACKDATED"


def add_years(d: _dt.date, k: int) -> _dt.date:
    """The k-th anniversary; 29 February falls to 28 February in a common year."""
    try:
        return d.replace(year=d.year + k)
    except ValueError:
        return d.replace(year=d.year + k, day=28)


@dataclass(frozen=True)
class Status:
    state: str
    run_on: str
    anchor: Optional[str] = None
    period: Optional[int] = None         #: the period open on run_on (0 = the anchor's)
    period_opens: Optional[str] = None
    next_due: Optional[str] = None
    newest: Optional[str] = None
    days_open: Optional[int] = None       #: days the open period has stood unrecorded
    missed_periods: Tuple[int, ...] = field(default_factory=tuple)

    def as_dict(self) -> dict:
        return {k: (list(v) if isinstance(v, tuple) else v) for k, v in self.__dict__.items()}


def period_of(anchor: _dt.date, day: _dt.date) -> int:
    """The largest k with add_years(anchor, k) <= day (day >= anchor)."""
    k = day.year - anchor.year
    while k > 0 and add_years(anchor, k) > day:
        k -= 1
    return max(k, 0)


def status(record_dates: Sequence[str], run_on: str) -> Status:
    """Where the yearly record stands on `run_on`, from the records' own dates.
    Pure: the dates are the only input."""
    day = _dt.date.fromisoformat(run_on)
    dates = sorted(_dt.date.fromisoformat(d) for d in record_dates)
    if not dates:
        return Status(NO_RECORD, run_on, period=0, period_opens=run_on, next_due=run_on, days_open=0)
    anchor, newest = dates[0], dates[-1]
    if newest > day:
        return Status(BACKDATED, run_on, anchor=anchor.isoformat(), newest=newest.isoformat())
    k = period_of(anchor, day)
    opens = add_years(anchor, k)
    nxt = add_years(anchor, k + 1)
    covered = {period_of(anchor, d) for d in dates}
    missed = tuple(j for j in range(k) if j not in covered)
    base = dict(anchor=anchor.isoformat(), period=k, period_opens=opens.isoformat(),
                newest=newest.isoformat(), missed_periods=missed)
    if k in covered:
        return Status(NOT_DUE, run_on, next_due=nxt.isoformat(), **base)
    return Status(DUE, run_on, next_due=opens.isoformat(), days_open=(day - opens).days, **base)


def record_dates(repo: str) -> List[str]:
    d = os.path.join(repo, *RECORD_REL)
    try:
        names = os.listdir(d)
    except OSError:
        return []
    return sorted(m.group(1) for m in (_NAME.match(n) for n in names) if m)


def record_path(repo: str, day: str) -> str:
    return os.path.join(repo, *RECORD_REL, f"breadth_{day}.json")


def _read(repo: str, day: str) -> dict:
    try:
        with open(record_path(repo, day), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


# ---- the two effects the nightly needs, passed in so nothing here reads git or spawns


def subprocess_runner(repo: str, run_on: str) -> Tuple[bool, str]:
    """Take the record: the tool, its own `--scheduled` mode (write-once,
    point in time, never backwards). Returns (ok, the tool's last words)."""
    cmd = [sys.executable, os.path.join(repo, "tools", "breadth.py"), "record",
           "--as-of", run_on, "--write", "--scheduled"]
    try:
        r = subprocess.run(cmd, cwd=repo, capture_output=True, text=True,
                           timeout=TAKE_TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"{type(exc).__name__}: {exc}"[:300]
    words = (r.stdout.strip().splitlines() or [""])[-1] if r.returncode == 0 else (
        (r.stderr.strip().splitlines() or r.stdout.strip().splitlines() or [f"exit {r.returncode}"])[-1])
    return r.returncode == 0, words[:300]


def git_tracked(repo: str, rel: str) -> Optional[bool]:
    """True when git tracks `rel`, False when not, None when git cannot say."""
    try:
        r = subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=repo,
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.returncode == 0


# ---- the receipt


def _receipt(run_on: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def judge(st: Status, *, live: bool, newest_record: Optional[dict] = None,
          took: Optional[Tuple[bool, str]] = None, tracked: Optional[bool] = None,
          days_untracked: Optional[int] = None, shadow: bool = False) -> Tuple[str, str]:
    """(outcome, detail) for one night. Pure."""
    missed = (f"; periods with NO record: {list(st.missed_periods)} (R5 lapsed there; "
              f"carried in the next record)" if st.missed_periods else "")
    if st.state == BACKDATED:
        return "SKIPPED", (f"a record dated {st.newest} exists after run_on {st.run_on}: a record's "
                           f"date never goes backwards, so none is taken for a past day")
    if st.state in (DUE, NO_RECORD) and not live:
        return "SKIPPED", (f"not the live tree: an estate copy never takes the record "
                           f"(it would be due since {st.period_opens})")
    if st.state in (DUE, NO_RECORD):
        if took and took[0]:
            nf = (newest_record or {}).get("never_fall")
            if nf == "FALL":
                out, det = "AMBER", (f"TAKEN tonight for period {st.period}; R5's never-fall reads "
                                     f"FALL against the record of {(newest_record or {}).get('previous')}")
            else:
                out, det = "GREEN", (f"TAKEN tonight for period {st.period} (opened {st.period_opens}); "
                                     f"never-fall {nf or 'not read: first record'}; next due "
                                     f"{add_years(_dt.date.fromisoformat(st.anchor or st.run_on), (st.period or 0) + 1)}")
            out, det = out, det + missed
        else:
            why = took[1] if took else "not attempted"
            if (st.days_open or 0) > GRACE_DAYS:
                out, det = "RED", (f"the yearly record has LAPSED: period {st.period} opened "
                                   f"{st.period_opens}, {st.days_open} days unrecorded (grace "
                                   f"{GRACE_DAYS}); tonight's take failed: {why}{missed}")
            else:
                out, det = "ERROR", (f"due since {st.period_opens} ({st.days_open} days, grace "
                                     f"{GRACE_DAYS}); tonight's take failed: {why}{missed}")
    else:
        nf = (newest_record or {}).get("never_fall")
        det = (f"not due: newest record {st.newest} covers period {st.period}; next due "
               f"{st.next_due}; never-fall {nf or 'not read: first record'}")
        out = "GREEN"
        if nf == "FALL":
            out, det = "AMBER", det + " — R5 says the effective rank may never fall"
            if (newest_record or {}).get("scheduled") is False:
                det += ("; INTERIM: the newest record is off-schedule, read against the newest "
                        "scheduled one, and the year's reading is the next scheduled record's (R-F77-3)")
        if tracked is False and (days_untracked or 0) > COMMIT_GRACE_DAYS:
            out = "AMBER"
            det += (f"; the record {st.newest} is NOT COMMITTED after {days_untracked} days "
                    f"(an untracked record is one git clean from gone)")
        elif tracked is None:
            det += "; git could not say whether the record is committed"
        det += missed
    if shadow and out in ("AMBER", "RED"):
        out, det = "SKIPPED", (f"SHADOW — not adopted by the detector gate, so not raised; it "
                               f"would read {out}: " + det)
    return out, det


def breadth_record_receipt(run_on: str, repo: str = ".", *, live: bool,
                           shadow: bool = False,
                           runner: Callable[[str, str], Tuple[bool, str]] = subprocess_runner,
                           tracker: Callable[[str, str], Optional[bool]] = git_tracked,
                           ) -> Tuple[CheckReceipt, Status]:
    """One night: read the schedule, take the record if it is due here, judge."""
    note = (f"{SCHEDULE_VERSION}; records under artifacts/breadth; anchored yearly "
            f"(R5, addendum 533); grace {GRACE_DAYS}d")
    try:
        st = status(record_dates(repo), run_on)
        took = None
        if st.state in (DUE, NO_RECORD) and live:
            took = runner(repo, run_on)
            if took[0]:
                after = status(record_dates(repo), run_on)
                if after.state != NOT_DUE:
                    took = (False, f"the tool reported success and no record for {run_on} exists: {took[1]}")
        newest = record_dates(repo)
        rec = _read(repo, newest[-1]) if newest else None
        tracked, days_untracked = None, None
        if st.state == NOT_DUE and newest:
            rel = "/".join(RECORD_REL + (f"breadth_{newest[-1]}.json",))
            tracked = tracker(repo, rel)
            days_untracked = ((_dt.date.fromisoformat(run_on) - _dt.date.fromisoformat(newest[-1])).days
                              if tracked is False else None)
        outcome, detail = judge(st, live=live, newest_record=rec, took=took, tracked=tracked,
                                days_untracked=days_untracked, shadow=shadow)
    except Exception as exc:                                  # said, never silent
        return _receipt(run_on, "ERROR", note, f"could not run: {type(exc).__name__}: {exc}"), \
            Status(NO_RECORD, run_on)
    return _receipt(run_on, outcome, note, detail), st
