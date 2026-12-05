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

TRIAL 2 (F263 / CL-989; R-CL989-1 RULED by Hussain, ledger addendum 1542 item 6: "keep the coordinator's
figure check only as a new ask with its own window and the two repairs"). Session A15, 2026-12-03.
  * Every row now carries `trial` (TRIAL = 2); a row without it is trial 1. `run` admits on the rows of
    its own trial only, so trial 2's window starts at its own first row ("from the day it is wired", as the
    first ruling read) and its spend and caps are its own. `admit` and `spent` stay pure over the rows given.
    WINDOW_DAYS 7 for trial 2 is RULED: chosen a priori when built (the ruling names "its own window" and
    no length; seven days at the ruled caps is the magnitude already authorised, USD 3.22), then RULED by
    Hussain, "yes" (ledger addendum 1609 item 9 and its dated note: 7 days, within the USD 3.22).
  * REPAIR (i), the source rule: `read_verdicts` reads a verdict LEAD when the source field of its line
    names only research notes or memory files (`MEMORY.md`, `project_*.md` / `feedback_*.md` / `user_*.md`
    / `reference_*.md`, a "(memory)" mark) and no other file or store. UNVERIFIABLE stays UNVERIFIABLE.
    The raw `verdicts` and `counts` are kept; `read` and `read_counts` sit beside them.
  * REPAIR (ii), the consumer: `next_turn_lines` gives the coordinator's next turn the WRONG and STALE
    lines (as read, so a LEAD is counted and not shown) of every trial-2 check it has not yet been shown;
    `tools/hooks/coordinator_stop.py` adds them as UserPromptSubmit context in either mode.
  LIMIT: the source rule reads the checker's own source field. A line without the "| claim | source |"
  shape has no source and keeps its verdict; a source naming a store in prose with no file token (for
  example "session-start close queue") is not a lead.

Pure apart from `record_path`'s I/O helpers; the clock is passed in.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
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
#: The trial this code runs (R-CL989-1, addendum 1542 item 6). A row without `trial` is trial 1.
TRIAL = 2
LEAD = "LEAD"
READ_VERDICTS = VERDICTS + (LEAD,)
#: The most claim lines one next-turn note carries; chosen a priori to keep the note under about 4,000
#: characters (a presentation's median is 714 characters, measured; 12 lines of at most 300).
NEXT_TURN_MAX_LINES = 12
NEXT_TURN_LINE_CHARS = 300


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


def trial_of(row: dict) -> int:
    t = row.get("trial")
    return t if isinstance(t, int) else 1


def of_trial(rows: List[dict], trial: int) -> List[dict]:
    return [r for r in rows if trial_of(r) == trial]


# ---- repair (i): the source rule ---------------------------------------------------------------------------
_FILE_TOKEN = re.compile(r"[\w.:/\\-]*[\w-]\.(?:md|py|jsonl|json|ya?ml|csv|txt|toml)\b|\(memory\)"
                         r"|\bdata[/\\][\w./\\-]+", re.I)
_MEMORY_NAME = re.compile(r"^(?:MEMORY|(?:project|feedback|user|reference|index)_[\w-]*)\.md$", re.I)
_RESEARCH = re.compile(r"(?:^|[/\\])research[/\\]", re.I)


def is_lead_source(source: str) -> bool:
    """True when the source names at least one research note or memory file and nothing else a token can see."""
    toks = _FILE_TOKEN.findall(source or "")
    if not toks:
        return False
    for t in toks:
        if t.lower() == "(memory)" or _RESEARCH.search(t):
            continue
        if _MEMORY_NAME.match(re.split(r"[/\\]", t)[-1]):
            continue
        return False
    return True


def claim_lines(text: str) -> Dict[int, Tuple[str, str, str]]:
    """Claim number -> (the checker's verdict, its source field, the whole line), first line per claim."""
    from adaptive_apex.governance import agent_roles as AR
    out: Dict[int, Tuple[str, str, str]] = {}
    for m in AR._FIG_LINE.finditer(text or ""):
        n = int(m.group(1))
        if n in out:
            continue
        # The shared regex's leading \s* can swallow a blank line before the claim: start past it.
        start = m.start() + len(m.group(0)) - len(m.group(0).lstrip())
        end = (text or "").find("\n", start)
        line = (text or "")[start: None if end < 0 else end].strip()
        parts = [p.strip() for p in line.split("|")]
        out[n] = (m.group(2).upper(), parts[2] if len(parts) >= 3 else "", line)
    return out


def read_verdicts(text: str) -> Dict[int, str]:
    """The checker's verdicts as READ: a verdict other than UNVERIFIABLE resting only on a lead is LEAD."""
    return {n: (LEAD if v != "UNVERIFIABLE" and is_lead_source(src) else v)
            for n, (v, src, _line) in claim_lines(text).items()}


def read_counts(read: Dict[int, str]) -> Dict[str, int]:
    return {v: sum(1 for x in read.values() if x == v) for v in READ_VERDICTS}


def flagged_lines(text: str) -> List[str]:
    """The WRONG and STALE lines as READ, each cut to NEXT_TURN_LINE_CHARS. Kept on the row at run time,
    because the row's `checker_text` is cut to 4,000 characters (on trial 1's store, 7 WRONG and 1 STALE
    sat past that cut, measured 2026-12-03)."""
    cl, read = claim_lines(text), read_verdicts(text)
    return [cl[n][2][:NEXT_TURN_LINE_CHARS] for n in sorted(cl) if read.get(n) in ("WRONG", "STALE")]


# ---- repair (ii): what the coordinator's next turn reads ----------------------------------------------------
def next_turn_lines(rows: List[dict], seen: Optional[List[str]]) -> Tuple[List[str], List[str]]:
    """(the lines to show, the run ids now seen). `seen` None is a fresh session: only the newest trial-2
    check is shown, and every check present is marked seen. Each check is shown once."""
    checked = [r for r in of_trial(rows, TRIAL) if r.get("act") == "checked" and r.get("run_id")]
    if seen is None:
        checked.sort(key=lambda r: str(r.get("at") or ""))
        new = checked[-1:]
        seen_now = [r["run_id"] for r in checked]
    else:
        known = set(seen)
        new = [r for r in checked if r["run_id"] not in known]
        seen_now = list(seen) + [r["run_id"] for r in new]
    out: List[str] = []
    for r in sorted(new, key=lambda r: str(r.get("at") or "")):
        text = str(r.get("checker_text") or "")
        bad = r.get("flagged_lines") if isinstance(r.get("flagged_lines"), list) else flagged_lines(text)
        rc = r.get("read_counts") if isinstance(r.get("read_counts"), dict) else read_counts(read_verdicts(text))
        leads = int(rc.get(LEAD) or 0)
        if not bad:
            continue
        out.append(f"FIGURE CHECK of your presentation at {str(r.get('reply_at') or r.get('at'))[:16]}Z "
                   f"(trial {TRIAL}, R-CL989-1): {len(bad)} WRONG or STALE as read; {leads} LEAD not shown "
                   f"(they rest only on a research note or a memory file). Read these before you present again:")
        out.extend(bad)
    if len(out) > NEXT_TURN_MAX_LINES:
        out = out[:NEXT_TURN_MAX_LINES] + [f"... {len(out) - NEXT_TURN_MAX_LINES} more line(s) in "
                                           f"{RECORD_REL.replace(os.sep, '/')}"]
    return out, seen_now[-200:]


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
            "reply_at": at, "model": MODEL, "trial": TRIAL}
    key = f"{event.get('session_id')}|{at}|{reply[:200]}".encode("utf-8")
    run_id = f"{on}-{hashlib.sha256(key).hexdigest()[:12]}"
    with lock():
        rows = of_trial(read_rows(live), TRIAL)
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
    read = read_verdicts(getattr(r, "text", "") or "")
    row = dict(base, act="checked" if getattr(r, "returncode", 1) == 0 else "failed", run_id=run_id,
               cost_usd=getattr(r, "cost_usd", None), model_ids=list(getattr(r, "model_ids", []) or []),
               verdicts={f"C{k}": v for k, v in sorted(verdicts.items())},
               counts=verdict_counts(verdicts),
               read={f"C{k}": v for k, v in sorted(read.items())}, read_counts=read_counts(read),
               flagged_lines=flagged_lines(getattr(r, "text", "") or ""),
               checker_text=(getattr(r, "text", "") or "")[:4000],
               draft=reply[:DRAFT_CHARS])
    append(row)
    return row
