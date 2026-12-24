"""The assurance hooks the nightly owes: MX-08's quarterly kill drill and the
recurring drift survey (F268 / CL-1301).

THE GAP, NAMED BEFORE THE BUILD (R3). Addendum 283 (2026-09-16) built the kill
drill (G-05, `scripts/run_kill_drill.py`) and the drift survey (G-18,
`scripts/run_drift_survey.py`) and recorded that the drill "rides the nightly
on a 90-day gate". The gate and both hooks were written into
`scripts/run_full_assurance.py`, the one-touch command; the nightly
(`scripts/run_health_checker.py`) imports `adaptive_apex.health.full_assurance`
and never ran the script, so after the hand-run of 2026-10-16 neither hook ran
again: one drill on record (KD-2026-09-16-SHADOW), the next due 2026-12-15 and
never fired, the drift ledger stale since 2026-10-16. The L report's calendar
line carried a literal "quarterly (never yet run)" that no store fed.

WHAT THIS DOES.
* `drill_due(root, run_on)` is the ONE due rule: the newest `kill_drill` row
  in `data/health/adversarial_runs.jsonl`, due on its 90th day (MX-08's
  "quarterly", chosen a priori as the clause's own word, carried unchanged from
  the script), or at once when no drill is on record or its date cannot be
  read (the script's behaviour, kept).
* `run_nightly_hooks(run_on, root)` runs the drill when due and the drift
  survey every night, each guarded so neither can stop the other or the night,
  and returns the lines the caller prints: a FAIL names its failed legs, a
  hook that raises is named with its exception. Both the nightly and the
  one-touch script call it, so the rule cannot drift between two copies again.
* `calendar_line(root)` is the L report's dated line, read from the store.

WHAT IT DOES NOT DO. It never drills LIVE: `live=False` is passed on every
call, so automation never latches the real switch (the drill's own docstring:
"nothing automated passes --live"; RTS 6 Art. 10, the tests "do not affect the
production environment"). It reads no clock: `run_on` is threaded (S8). It
grades nothing and adds no health question: a drill that stops firing again
is visible on this line and the L calendar, not on a receipt (stated as a
LEFTOVER of CL-1301).

*Dated note, 2026-12-24 (F20 / CL-1653, session A11):* that LEFTOVER is
built. `adaptive_apex/health/kill_drill_reading.py` grades the drill store as
HC.drill.kill_quarterly (component 46), appended by the nightly after these
hooks; this module still grades nothing, and its due rule is shared through
`drill_due_from`.
"""
from __future__ import annotations

import datetime as _dt
import importlib.util
import os
from typing import Callable, Optional

#: MX-08: "quarterly" — chosen a priori, the clause's own word (90 days),
#: moved here unchanged from scripts/run_full_assurance.py `_QUARTER_DAYS`.
QUARTER_DAYS = 90
DRILL_STORE = os.path.join("data", "health", "adversarial_runs.jsonl")
#: The code tree this module was loaded from (a worktree or a release), where
#: the two drill scripts live; the DATA root is the caller's `root`.
_CODE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _script(name: str):
    path = os.path.join(_CODE_ROOT, "scripts", name + ".py")
    spec = importlib.util.spec_from_file_location(f"_scheduled_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def last_drill(root: str) -> Optional[dict]:
    """The newest kill_drill row on record (store order), or None."""
    from adaptive_apex.governance import jsonl_rows as _jr   # CL-544: a NUL tail is not a row
    last = None
    try:
        for row in _jr.rows(os.path.join(root, DRILL_STORE)):
            if row.get("clazz") == "kill_drill":
                last = row
    except OSError:
        pass
    return last


def drill_due(root: str, run_on: str) -> dict:
    """{'due', 'last', 'next_due'}: due on the QUARTER_DAYS-th day after the
    newest drill; due at once with none on record or an unreadable date."""
    row = last_drill(root)
    return drill_due_from(row.get("run_on") if row else None, run_on)


def drill_due_from(last: Optional[str], run_on: str) -> dict:
    """The due rule on a drill date already read (F20 / CL-1653: the health
    receipt `kill_drill_reading` grades the same row the hook read, by this
    one rule, never a copy of it)."""
    if last is None:
        return {"due": True, "last": None, "next_due": None}
    try:
        nxt = _dt.date.fromisoformat(last) + _dt.timedelta(days=QUARTER_DAYS)
        return {"due": _dt.date.fromisoformat(run_on) >= nxt, "last": last,
                "next_due": nxt.isoformat()}
    except (TypeError, ValueError):
        return {"due": True, "last": last, "next_due": None}


def run_nightly_hooks(run_on: str, root: str = ".", *,
                      drill: Optional[Callable] = None,
                      survey: Optional[Callable] = None) -> list:
    """Run the drill when due (SHADOW only) and the drift survey; never raise.
    `drill` and `survey` default to the real scripts' `run_drill` and
    `run_survey`; tests pass fakes."""
    lines = []
    try:
        due = drill_due(root, run_on)
        if due["due"]:
            fn = drill or _script("run_kill_drill").run_drill
            row = fn(root, run_on=run_on, live=False)
            failed = sorted(k for k, v in (row.get("legs") or {}).items() if not v)
            lines.append(f"quarterly kill drill: {row.get('outcome')} ({row.get('rcp')})"
                         + (f"; failed legs: {', '.join(failed)}" if failed else ""))
        else:
            lines.append(f"quarterly kill drill: not due (last {due['last']}, "
                         f"next {due['next_due']})")
    except Exception as exc:                 # noqa: BLE001 - named on the line, never silent
        lines.append(f"kill drill hook error (assurance continues): "
                     f"{type(exc).__name__}: {exc}")
    try:
        fn = survey or _script("run_drift_survey").run_survey
        row = fn(root, run_on=run_on)
        lines.append(f"drift survey: {row.get('aligned')}/{row.get('chains')} chains aligned")
    except Exception as exc:                 # noqa: BLE001
        lines.append(f"drift survey hook error (assurance continues): "
                     f"{type(exc).__name__}: {exc}")
    return lines


def calendar_line(root: str) -> list:
    """The L report's dated line for the drill, from the store."""
    row = last_drill(root)
    if row is None:
        return ["quarterly (never yet run)", "MX-08 kill drill — owed, no drill on record"]
    due = drill_due(root, row.get("run_on") or "")
    return [f"quarterly (last {row.get('run_on')}, next due {due['next_due'] or 'now'})",
            f"MX-08 kill drill — last {row.get('outcome')} in {row.get('mode')}, "
            f"run by the nightly when due"]
