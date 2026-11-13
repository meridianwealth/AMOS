"""THE COORDINATOR'S FIGURE CHECK, A ONE-WEEK EXPERIMENT (F149 / CL-616 role 2; Hussain ruled "a",
relayed by amos-assistant 2026-11-13: run the figure checker on the coordinator's presentations,
outside its context, on Haiku, for seven days, at about USD 0.46 a day).

WHAT IT DOES. After the coordinator ends a turn on a PRESENTATION (a reply carrying "Recommendation:"),
an async Stop hook (`tools/hooks/coordinator_figure_check.py`) runs the read-only figure checker
(`agent_roles.ROLES["figure_checker"]`) as a separate headless session over that reply, and appends one
row per run to `data/governance/figure_checks.jsonl`: the verdict per claim (VERIFIED / WRONG / STALE /
UNVERIFIABLE), their counts, the cost, the reply's time and session id. It never holds a turn: the hook
is async, and nothing it returns can block. It decides nothing; after the week the WRONG and STALE count
and the spend are presented for keep or drop.

THE CAPS, each with its basis (R1):
  MODEL              claude-haiku-5-5: the exact model that passed RP-FIGURE-1 (`agent_roles.QUALIFICATIONS`).
  EXPECTED_RUN_USD   0.046: derived from data, that replay's measured cost (USD 0.045946).
  DAILY_CAP_USD      0.46: the authorised rate, Hussain's "a" on amos-assistant's USD 0.46 a day.
  WINDOW_DAYS        7: the authorised week, from the day of the first row (the day it is wired).
  WEEK_CAP_USD       3.22: seven days at the daily cap.
  RUN_BUDGET_USD     0.10: chosen a priori, about twice a measured run; passed to the run as
                     --max-budget-usd so one runaway run is bounded.
A run is started only if the day's spend plus EXPECTED_RUN_USD stays within the daily cap (and the
week's within the week cap). The spend counts each finished run at its reported cost and each unfinished
one at EXPECTED_RUN_USD, and the check and the reservation happen under one lock, so two turn ends cannot
both pass the same headroom. LIMIT: a run that costs more than expected can overshoot the day by at most
RUN_BUDGET_USD - EXPECTED_RUN_USD (USD 0.054), once, and the next run is then refused.

Pure apart from `record_path`'s I/O helpers; the clock is passed in.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

MODEL = "claude-haiku-5-5"
EXPECTED_RUN_USD = 0.046
DAILY_CAP_USD = 0.46
WINDOW_DAYS = 7
WEEK_CAP_USD = 3.22
RUN_BUDGET_USD = 0.10
#: The longest reply sent to the checker; a presentation's median is 714 characters (measured).
DRAFT_CHARS = 6000
RECORD_REL = os.path.join("data", "governance", "figure_checks.jsonl")
#: Set in the checker's own environment so the project's hooks inside that child session do nothing.
CHILD_ENV = "AMOS_COORDINATOR_HOOK_CHILD"
VERDICTS = ("VERIFIED", "WRONG", "STALE", "UNVERIFIABLE")


def record_path(live) -> Path:
    return Path(live) / RECORD_REL


def read_rows(live) -> List[dict]:
    p = record_path(live)
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("kind") == "figure_check":
            out.append(r)
    return out


def is_presentation(text: str) -> bool:
    from adaptive_apex.governance import coordinator_checks as CC
    return bool(CC._MARKER.search(CC.strip(text or "")))


def window_start(rows: List[dict]) -> Optional[str]:
    days = sorted(r["on"] for r in rows if r.get("on"))
    return days[0] if days else None


def spent(rows: List[dict], *, on: Optional[str] = None) -> float:
    """Each run once: its reported cost when it finished, EXPECTED_RUN_USD while it has not."""
    runs: Dict[str, Tuple[str, Optional[float]]] = {}
    for r in rows:
        rid = r.get("run_id")
        if not rid:
            continue
        if r.get("act") == "reserved":
            runs.setdefault(rid, (r.get("on"), None))
        elif r.get("act") in ("checked", "failed"):
            day = runs.get(rid, (r.get("on"), None))[0]
            c = r.get("cost_usd")
            runs[rid] = (day, float(c) if isinstance(c, (int, float)) else EXPECTED_RUN_USD)
    return round(sum((c if c is not None else EXPECTED_RUN_USD)
                     for day, c in runs.values() if on is None or day == on), 6)


def admit(rows: List[dict], on: str) -> Optional[str]:
    """None when a run may start today, else the reason it may not."""
    start = window_start(rows)
    if start is not None:
        end = (_dt.date.fromisoformat(start) + _dt.timedelta(days=WINDOW_DAYS)).isoformat()
        if on >= end:
            return f"window_closed: the {WINDOW_DAYS}-day experiment ran {start} to {end}"
    if spent(rows, on=on) + EXPECTED_RUN_USD > DAILY_CAP_USD + 1e-9:
        return f"daily_cap: USD {spent(rows, on=on):.4f} spent on {on} against USD {DAILY_CAP_USD:.2f}"
    if spent(rows) + EXPECTED_RUN_USD > WEEK_CAP_USD + 1e-9:
        return f"week_cap: USD {spent(rows):.4f} spent against USD {WEEK_CAP_USD:.2f}"
    return None


def prompt_for(reply: str) -> str:
    return "Draft for the owner, to be checked before it is sent:\n\n" + (reply or "")[:DRAFT_CHARS]


def verdict_counts(verdicts: Dict[int, str]) -> Dict[str, int]:
    return {v: sum(1 for x in verdicts.values() if x == v) for v in VERDICTS}


def run(event: dict, *, live, at: str, run_role: Callable, append: Callable, lock: Callable) -> Optional[dict]:
    """One Stop event: decide, reserve, run, record. Returns the row written last, or None when the reply
    is not a presentation. `run_role(prompt)` returns an object with text, cost_usd, model_ids and
    returncode; `append(row)` appends one row; `lock()` is a context manager over the reservation."""
    from adaptive_apex.governance import agent_roles as AR
    reply = str(event.get("last_assistant_message") or "")
    if not is_presentation(reply):
        return None
    on = at[:10]
    base = {"kind": "figure_check", "at": at, "on": on, "session_id": event.get("session_id"),
            "reply_at": at, "model": MODEL}
    key = f"{event.get('session_id')}|{at}|{reply[:200]}".encode("utf-8")
    run_id = f"{on}-{hashlib.sha256(key).hexdigest()[:12]}"
    with lock():
        rows = read_rows(live)
        why = admit(rows, on)
        if why:
            row = dict(base, act="skipped", reason=why, run_id=None)
            append(row)
            return row
        append(dict(base, act="reserved", run_id=run_id, reserved_usd=EXPECTED_RUN_USD))
    try:
        r = run_role(prompt_for(reply))
    except Exception as e:                  # noqa: BLE001 - recorded, never raised into the session
        row = dict(base, act="failed", run_id=run_id, cost_usd=None, error=type(e).__name__)
        append(row)
        return row
    verdicts = AR.parse_figure_verdicts(getattr(r, "text", "") or "")
    row = dict(base, act="checked" if getattr(r, "returncode", 1) == 0 else "failed", run_id=run_id,
               cost_usd=getattr(r, "cost_usd", None), model_ids=list(getattr(r, "model_ids", []) or []),
               verdicts={f"C{k}": v for k, v in sorted(verdicts.items())},
               counts=verdict_counts(verdicts), checker_text=(getattr(r, "text", "") or "")[:4000],
               draft=reply[:DRAFT_CHARS])
    append(row)
    return row
