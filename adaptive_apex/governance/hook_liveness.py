r"""Did the PreToolUse hook RUN? The heartbeat and its reader (F151 / CL-633).

THE GAP. `tools/hooks/pre_tool_use.py` wrote a row only when a command matched
a forbidden form (R-LAW-2) or when the hook itself raised (CL-458's absence
counter, R-F121-6). A hook Claude Code never CALLS - a settings matcher that
does not match, a settings file not loaded, a hooks block made inert by a
managed file - writes nothing at all, so a dead hook read exactly like a quiet
day. Measured 2026-11-10: the refusal record held 2 rows in 13 days, 2,111
matched shell and file calls ran in 14 estate sessions that day, and the
transcripts carried no PreToolUse attachment for any of them (Claude Code
records a hook that exits 0 silently with no trace; measured 2026-10-28 and
re-read 2026-11-11, `research/R-F151-hook-upkeep.md` section 3).

THE HEARTBEAT. The hook calls `beat` on EVERY call it receives inside the
estate, before it judges anything. One row per (session id, UTC hour, tool
class) reaches the record `data/governance/hook_heartbeat.jsonl`; a marker
file in the machine's temporary folder keeps the other calls of that hour from
writing again, so the cost is one existence check per call and one locked
append per session-hour. A lost marker writes a duplicate row, which the
reader folds; a lost row is the failure the reader exists to see.

THE READER. A heartbeat alone cannot tell "no session ran" from "the hook is
dead". The denominator is Claude Code's own transcripts, which record every
tool call the model made (`tool_use`, with its timestamp and the session's
cwd). `read_day` puts the two side by side, per session and per hour: an hour
in which a session made a call the hook should have judged is COVERED when the
heartbeat or the absence counter has a row for that session in that hour or the
next (the hook runs after the transcript records the call, so it can fall into
the next hour, never the previous one). Per session:

    LIVE     every called hour covered
    PARTIAL  some called hours covered, some not   (the hours are named)
    DEAD     calls in the estate, no hour covered
    QUIET    the heartbeat ran, no call needed it  (never an alarm)

and the day reads DEAD when any session is DEAD, PARTIAL when any is PARTIAL,
LIVE when at least one session was covered and none failed, and UNMEASURED
when no transcript could be read or no estate call was made. UNMEASURED is
never a pass.

Reads only, but for `beat`. Dates and clocks are arguments (Standing rules,
determinism); `beat` takes the hook's own `now`."""
from __future__ import annotations

import collections
import datetime as _dt
import glob
import json
import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Set, Tuple

#: the record, one row per (session id, UTC hour, tool class). "heartbeat" in
#: the path classes it R-RUNTIME (`live_stores.CLASS_RULES`): it leaves git.
RECORD_REL = os.path.join("data", "governance", "hook_heartbeat.jsonl")
KIND = "hook_heartbeat"

#: the tools the project settings' PreToolUse matchers send to the hook, by
#: class. A class is the unit of liveness because each class is its own
#: matcher entry: a Write/Edit matcher can be dead while Bash's runs (CL-624's
#: probe found exactly that shape outside the project).
TOOL_CLASS = {"Bash": "shell", "PowerShell": "shell",
              "Write": "file", "Edit": "file", "MultiEdit": "file"}

#: where the once-an-hour markers live: the machine's temp folder, never the
#: repository - a marker is a cache, and losing one costs a duplicate row.
MARKER_DIRNAME = "amos_hook_heartbeat"

LIVE, PARTIAL, DEAD, QUIET, UNMEASURED = "LIVE", "PARTIAL", "DEAD", "QUIET", "UNMEASURED"

#: The first UTC day the heartbeat can have run all day. Chosen a priori: the
#: day after the build lands (2026-11-11), because a day the code reached a
#: tree part-way through would read PARTIAL for the hours before it. A day
#: before this reads UNMEASURED - no heartbeat existed - never DEAD.
HEARTBEAT_FROM = "2026-11-12"

_SAFE = re.compile(r"[^A-Za-z0-9_-]")


def record_path(live) -> Path:
    return Path(str(live)) / RECORD_REL


def tool_class(tool: Optional[str]) -> Optional[str]:
    return TOOL_CLASS.get(str(tool or ""))


def _hour(at: _dt.datetime) -> str:
    return at.astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H")


def beat(live, *, tool: Optional[str], session_id: Optional[str], now: _dt.datetime,
         marker_dir: Optional[str] = None) -> Optional[dict]:
    """Record that the hook ran for this call. The row written, or None when
    this session already beat for this class this hour (or the tool is not
    one the hook is wired for). Raises on a write failure: the caller's
    absence counter takes it (R-F121-6)."""
    cls = tool_class(tool)
    if cls is None:
        return None
    hour = _hour(now)
    sid = _SAFE.sub("_", str(session_id or "unknown"))[:80] or "unknown"
    mdir = Path(marker_dir or os.path.join(tempfile.gettempdir(), MARKER_DIRNAME))
    marker = mdir / f"{hour}.{sid}.{cls}"
    if marker.exists():
        return None
    mdir.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(str(marker), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        return None                         # a concurrent call of the same session won
    row = {"kind": KIND, "at": now.astimezone(_dt.timezone.utc).isoformat(timespec="seconds"),
           "hour": hour, "session_id": session_id, "class": cls, "tool": tool}
    from adaptive_apex.governance import locked_append
    p = record_path(live)
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        locked_append.append_line(p, json.dumps(row, sort_keys=True, ensure_ascii=False))
    except BaseException:
        try:                                # let the next call of the hour try again
            marker.unlink()
        except OSError:
            pass
        raise
    return row


def prune_markers(*, before_hour: str, marker_dir: Optional[str] = None) -> int:
    """Delete markers older than `before_hour` (`%Y-%m-%dT%H`). Markers are a
    cache in the temp folder; the hook calls this when it writes a row, so the
    folder never grows past a day of sessions."""
    mdir = Path(marker_dir or os.path.join(tempfile.gettempdir(), MARKER_DIRNAME))
    n = 0
    try:
        names = os.listdir(mdir)
    except OSError:
        return 0
    for name in names:
        if name[:13] < before_hour:
            try:
                os.unlink(mdir / name)
                n += 1
            except OSError:
                pass
    return n


# ------------------------------------------------------------------ reading
def read_beats(live, *, day: str) -> Dict[str, Set[Tuple[str, str]]]:
    """{session_id: {(hour, class)}} from the heartbeat record for one UTC day
    and the day after's first hour (a call at 23:59 beats at 00:00)."""
    out: Dict[str, Set[Tuple[str, str]]] = collections.defaultdict(set)
    nxt = (_dt.date.fromisoformat(day) + _dt.timedelta(days=1)).isoformat()
    try:
        text = record_path(live).read_text(encoding="utf-8")
    except OSError:
        return {}
    for line in text.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if not isinstance(r, dict) or r.get("kind") != KIND:
            continue
        h = str(r.get("hour") or "")
        if h[:10] in (day, nxt) and r.get("session_id"):
            out[str(r["session_id"])].add((h, str(r.get("class"))))
    return dict(out)


def read_error_hours(error_rows: Iterable[dict], *, day: str) -> Dict[str, Set[str]]:
    """{session_id: {hour}} from CL-458's absence-counter rows: an hour the
    hook RAN and raised is an hour it ran."""
    out: Dict[str, Set[str]] = collections.defaultdict(set)
    nxt = (_dt.date.fromisoformat(day) + _dt.timedelta(days=1)).isoformat()
    for r in error_rows:
        at = str(r.get("at") or "")
        if at[:10] in (day, nxt) and r.get("session_id"):
            try:
                out[str(r["session_id"])].add(_hour(_dt.datetime.fromisoformat(at)))
            except ValueError:
                continue
    return dict(out)


@dataclass
class SessionCalls:
    session_id: str
    cwd: str = ""
    hours: Dict[Tuple[str, str], int] = field(default_factory=dict)   # (hour, class) -> calls


def transcript_calls(projects_root: str, *, day: str, in_estate: Callable[[str], bool],
                     mtime_floor: Optional[float] = None) -> Tuple[Dict[str, SessionCalls], int]:
    """({session_id: SessionCalls}, transcripts read) - every tool call of a
    class the hook is wired for, made on `day` (UTC) from a cwd `in_estate`
    accepts. Subagent transcripts are not read: a subagent's calls run the
    same hook, so leaving them out can only miss a beat's evidence, never
    invent a silent hour."""
    out: Dict[str, SessionCalls] = {}
    read = 0
    estate_cache: Dict[str, bool] = {}
    for p in glob.glob(os.path.join(projects_root, "*", "*.jsonl")):
        try:
            if mtime_floor is not None and os.path.getmtime(p) < mtime_floor:
                continue
            fh = open(p, encoding="utf-8", errors="replace")
        except OSError:
            continue
        read += 1
        with fh:
            for line in fh:
                if '"tool_use"' not in line or day not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                ts = str(r.get("timestamp") or "")
                if not ts.startswith(day) or r.get("type") != "assistant":
                    continue
                cwd = str(r.get("cwd") or "")
                if cwd not in estate_cache:
                    try:
                        estate_cache[cwd] = bool(cwd) and in_estate(cwd)
                    except Exception:       # noqa: BLE001 - an unreadable cwd is not the estate
                        estate_cache[cwd] = False
                if not estate_cache[cwd]:
                    continue
                try:
                    hour = _hour(_dt.datetime.fromisoformat(ts.replace("Z", "+00:00")))
                except ValueError:
                    continue
                sid = str(r.get("sessionId") or "")
                for c in (r.get("message") or {}).get("content") or []:
                    if not (isinstance(c, dict) and c.get("type") == "tool_use"):
                        continue
                    cls = tool_class(c.get("name"))
                    if cls is None or not sid:
                        continue
                    s = out.setdefault(sid, SessionCalls(sid, cwd))
                    s.hours[(hour, cls)] = s.hours.get((hour, cls), 0) + 1
    return out, read


def _next_hour(h: str) -> str:
    t = _dt.datetime.strptime(h, "%Y-%m-%dT%H") + _dt.timedelta(hours=1)
    return t.strftime("%Y-%m-%dT%H")


@dataclass
class SessionReading:
    session_id: str
    verdict: str
    calls: int
    called_hours: int
    covered_hours: int
    silent: List[Tuple[str, str]]           # (hour, class) with calls and no beat


def judge_session(sid: str, calls: Optional[SessionCalls], beats: Set[Tuple[str, str]],
                  error_hours: Set[str]) -> SessionReading:
    hours = calls.hours if calls else {}
    covered, silent = 0, []
    for (h, cls), _n in sorted(hours.items()):
        ok = any((hh, cls) in beats or hh in error_hours for hh in (h, _next_hour(h)))
        if ok:
            covered += 1
        else:
            silent.append((h, cls))
    if not hours:
        verdict = QUIET
    elif covered == len(hours):
        verdict = LIVE
    elif covered:
        verdict = PARTIAL
    else:
        verdict = DEAD
    return SessionReading(sid, verdict, sum(hours.values()), len(hours), covered, silent)


@dataclass
class DayReading:
    day: str
    verdict: str
    transcripts_read: int
    sessions: List[SessionReading]
    reason: str = ""


def read_day(*, day: str, live, projects_root: str, in_estate: Callable[[str], bool],
             error_rows: Iterable[dict] = (), mtime_floor: Optional[float] = None) -> DayReading:
    if day < HEARTBEAT_FROM:
        return DayReading(day, UNMEASURED, 0, [], f"no heartbeat existed before {HEARTBEAT_FROM}")
    if mtime_floor is None:                 # a transcript last written before the day holds none of it
        mtime_floor = _dt.datetime.fromisoformat(day + "T00:00:00+00:00").timestamp()
    calls, read = transcript_calls(projects_root, day=day, in_estate=in_estate, mtime_floor=mtime_floor)
    beats = read_beats(live, day=day)
    errs = read_error_hours(error_rows, day=day)
    sids = sorted(set(calls) | {s for s in beats if any(h[:10] == day for h, _c in beats[s])})
    sessions = [judge_session(s, calls.get(s), beats.get(s, set()), errs.get(s, set())) for s in sids]
    if read == 0:
        return DayReading(day, UNMEASURED, 0, sessions, "no transcript could be read")
    if not calls:
        return DayReading(day, UNMEASURED, read, sessions, "no estate session made a call the hook judges")
    vs = {s.verdict for s in sessions}
    verdict = DEAD if DEAD in vs else PARTIAL if PARTIAL in vs else LIVE
    return DayReading(day, verdict, read, sessions)


def lines(r: DayReading) -> List[str]:
    out = [f"PRETOOLUSE HOOK LIVENESS {r.day}: {r.verdict}"
           + (f" ({r.reason})" if r.reason else "")
           + f" - {r.transcripts_read} transcript(s) read"]
    for s in r.sessions:
        out.append(f"  {s.verdict:8s} {s.session_id}  calls {s.calls}  hours {s.covered_hours}/{s.called_hours}")
        for h, cls in s.silent[:6]:
            out.append(f"           silent {h}:00Z {cls}")
        if len(s.silent) > 6:
            out.append(f"           ... {len(s.silent) - 6} more silent hour(s)")
    return out
