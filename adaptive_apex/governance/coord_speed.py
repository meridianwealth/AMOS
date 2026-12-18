r"""RP-COORD-1's SPEED MEASURES, S1 to S4, and the scorer of its 14-day FORWARD BLOCK (F149 / CL-616 role 2).

THE RULING. Hussain, "yes" (dated note under addendum 1185, ledger a8038cde): role 2 qualifies on the
pre-registered block of research/R-CL616-role-2-coordinator.md section 10.5. It runs 14 days from the day the
duties start (day 0: amos-assistant's restart, given by it). It PASSES when Hussain's own status chases (S3),
labelled by a reader other than A1 and amos-assistant, are at most 8, AND none of the guards fails:
  S1  the idle-hand median does not rise above the baseline's 14 min;
  S2  the ask-to-hearing-back p75 FALLS below the baseline's 300 min;
  S4  the coordinator's own messages to him a day do not rise by more than a third.

ONE RULE FOR BOTH WINDOWS. The baseline was measured by two scratch scripts (A1, 2026-11-13). Their regexes
and their quantile rule are carried here VERBATIM, and `tests/test_cl616_coord_speed.py` holds that this
module reproduces the baseline's figures on the same transcripts' shape. A forward figure measured by a
different rule than its baseline would compare two instruments, not two periods.

  S1  a session's hand-off report (in) -> the coordinator's next message to that session that hands it a
      cluster (out), within 24 h; a report with no hand in 24 h is CENSORED and counted beside.
  S2  a session's ask naming an id (in) -> the coordinator's message to that session saying the id was RULED
      or RATIFIED (out); an ask never so relayed is censored and counted beside.
  S3  Hussain's messages that match the chase pattern: CANDIDATES only. The verdict counts the candidates the
      independent labeller marks as genuine status chases (25 of 32 in the baseline, labelled by A1). The
      labeller is shown the candidates' text and nothing of this hypothesis (`candidates`).
  S4  the coordinator's replies to Hussain a day: assistant turns that end the turn with text. NOT baselined in
      section 10.5 ("Not baselined yet"); `baseline_s4` measures it on the baseline window, and that figure is
      the guard's reference.

Quantiles use the scripts' rule, `xs[min(n-1, int(p*n))]` on the sorted list, and the median is the
statistics module's. Pure but for `extract`, which reads the transcripts once.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import statistics
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

# ------------------------------------------------------------------- the ruled and pre-registered figures
BLOCK_DAYS = 14                 # section 10.5, ruled (a8038cde)
#: DAY 0, the day the duties start: amos-assistant's restart, sent by it ("ROLE 2 DAY 0 = 2026-11-13T20:09Z",
#: 2026-11-13) and checked against its new transcript's first event, 2026-11-13T20:09:07Z. Day 14 is
#: 2026-11-27T20:09Z.
BLOCK_DAY0 = "2026-11-13T20:09:00Z"
S3_PASS_MAX = 8                 # "at most 8", ruled
BASELINE = {                    # section 10.5's table, derived from data (2026-10-15 to 2026-11-12)
    "S1_median_min": 14.0,
    "S2_p75_min": 300.0,
    "S3_genuine": 25, "S3_days": 24,
}
S4_RISE_MAX = 1.0 / 3.0         # "does not rise by more than a third", ruled
#: THE BASELINE'S TRUE WINDOW (measured 2026-11-13, A1). Section 10.5 says "2026-10-15 to 2026-11-12", but its
#: figures were computed on the four transcripts WHOLE, to the moment of measurement: the first event is
#: 2026-10-15T15:53:32Z and the last 2026-11-13T11:06:21Z. Only that window reproduces them (S1 n=86, median
#: 14.0; S2 n=333, p75 300.4; S3 32 candidates); cut at 2026-11-13T00:00Z, S1 reads n=85, median 8.6. The
#: ruled thresholds are the figures, so the window is the one that produced them.
BASELINE_START, BASELINE_END = "2026-10-15T00:00:00Z", "2026-11-13T11:07:00Z"


def baseline_window(events: Iterable["Event"]) -> List["Event"]:
    t0, t1 = _t(BASELINE_START), _t(BASELINE_END)
    return [e for e in events if e.ts and t0 <= _t(e.ts) < t1]


def baseline_s4(events: Sequence["Event"]) -> float:
    """S4's reference: replies per day on the baseline window, by the rule the block uses. Measured 2026-11-13:
    91.8 a day (2,706 replies over 29.46 days)."""
    days = (_t(BASELINE_END) - _t(BASELINE_START)).total_seconds() / 86400
    return sum(1 for e in baseline_window(events) if e.dir == "reply") / days

# ------------------------------------------------------------------- the patterns, VERBATIM from speed.py
HANDOFF = re.compile(r"\bLANDED\b.*\bSUITE\b|hand-?off report|STILL OPEN IN THIS CLUSTER", re.S | re.I)
HAND = re.compile(r"\b(take|hand(?:ed|ing)?|next cluster|start(?:s)? on|pick up)\b[^\n]{0,120}\bF\d{1,3}-[A-Z0-9-]+"
                  r"|\bF\d{1,3}-[A-Z0-9-]+\b[^\n]{0,80}\b(is yours|to you|handed)", re.I)
ID = re.compile(r"\bR-CL\d+-\d+[a-z]?\b|\bR-F\d+-\d+\b|\bCL-\d{2,4}\b")
ASK = re.compile(r"FOR HUSSAIN|ruling|provisional|needs? (?:his|Hussain)", re.I)
RULED = re.compile(r"\b(RULED|RATIFIED|ruled|ratified)\b")
CHASE = re.compile(r"\b(has|have|did|is|are)\b[^?\n]{0,60}\b(finish|finished|done|landed|closed|stuck|still)\b"
                   r"[^?\n]{0,60}\?|\bwhat(?:'s| is) (?:the )?status\b|\bwhere (?:is|are)\b|\bwhy (?:is|are|has|"
                   r"hasn't|isn't)\b[^?\n]{0,80}\?|\bwhich sessions\b|\bare (?:they|we) (?:idle|waiting)\b"
                   r"|\banything (?:stuck|stalled)\b", re.I)
_FROM = re.compile(r'from-name="([^"]+)"')


@dataclass(frozen=True)
class Event:
    ts: str                      # ISO, UTC
    dir: str                     # "in" | "out" | "human" | "reply"
    peer: Optional[str]
    text: str


def _t(s: str) -> _dt.datetime:
    return _dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def _norm(p: Optional[str]) -> str:
    return (p or "").split(" [")[0].strip()


def quant(xs: Sequence[float]) -> dict:
    """speed.py's summary rule, exactly."""
    if not xs:
        return {"n": 0}
    v = sorted(xs)
    f = lambda p: v[min(len(v) - 1, int(p * len(v)))]  # noqa: E731
    return {"n": len(v), "median": statistics.median(v), "p75": f(.75), "p90": f(.9)}


# -------------------------------------------------------------------------------------------- the measures
def s1(events: Sequence[Event]) -> Tuple[List[float], int]:
    E = sorted((e for e in events if e.ts), key=lambda e: e.ts)
    out, cens = [], 0
    for i, e in enumerate(E):
        if e.dir == "in" and HANDOFF.search(e.text):
            p, t0, hit = _norm(e.peer), _t(e.ts), None
            for f in E[i + 1:]:
                if _t(f.ts) - t0 > _dt.timedelta(hours=24):
                    break
                if f.dir == "in" and _norm(f.peer) == p and HANDOFF.search(f.text):
                    break
                if f.dir == "out" and _norm(f.peer) == p and HAND.search(f.text):
                    hit = f
                    break
            if hit:
                out.append((_t(hit.ts) - t0).total_seconds() / 60)
            else:
                cens += 1
    return out, cens


def s2(events: Sequence[Event]) -> Tuple[List[float], int]:
    E = sorted((e for e in events if e.ts), key=lambda e: e.ts)
    asks: Dict[Tuple[str, str], str] = {}
    out: List[float] = []
    for e in E:
        if e.dir == "in" and ASK.search(e.text):
            for i_ in set(ID.findall(e.text)):
                asks.setdefault((_norm(e.peer), i_), e.ts)
        if e.dir == "out" and RULED.search(e.text):
            for i_ in set(ID.findall(e.text)):
                k = (_norm(e.peer), i_)
                if k in asks:
                    d = (_t(e.ts) - _t(asks.pop(k))).total_seconds() / 60
                    if d >= 0:
                        out.append(d)
    return out, len(asks)


def s3_candidates(events: Sequence[Event]) -> List[Event]:
    return [e for e in sorted(events, key=lambda e: e.ts) if e.dir == "human" and CHASE.search(e.text)]


def s4_per_day(events: Sequence[Event], days: int) -> float:
    return sum(1 for e in events if e.dir == "reply") / days if days > 0 else float("nan")


def window(events: Iterable[Event], start: str, days: int) -> List[Event]:
    t0 = _t(start)
    t1 = t0 + _dt.timedelta(days=days)
    return [e for e in events if e.ts and t0 <= _t(e.ts) < t1]


def candidates(events: Sequence[Event]) -> List[dict]:
    """What the labeller sees: an id, the date and the message. Nothing of the hypothesis or the pass bar."""
    return [{"id": f"C{i + 1}", "ts": e.ts[:16], "text": e.text[:600]} for i, e in enumerate(s3_candidates(events))]


def score_block(events: Sequence[Event], day0: str, labels: Optional[Dict[str, bool]],
                s4_baseline_per_day: Optional[float], *, now: Optional[str] = None) -> dict:
    """The block's verdict, or PENDING with its reason. `labels`: candidate id -> genuine chase, from the
    independent labeller over `candidates(window(...))`. `now` (ISO) says whether the block is complete."""
    w = window(events, day0, BLOCK_DAYS)
    m1, c1 = s1(w)
    m2, c2 = s2(w)
    cand = candidates(w)
    q1, q2 = quant(m1), quant(m2)
    s4 = s4_per_day(w, BLOCK_DAYS)
    end = _t(day0) + _dt.timedelta(days=BLOCK_DAYS)
    res = {"day0": day0, "block_end": end.isoformat().replace("+00:00", "Z"),
           "S1": dict(q1, censored=c1), "S2": dict(q2, censored=c2), "S3_candidates": len(cand),
           "S4_per_day": s4, "S4_baseline_per_day": s4_baseline_per_day}
    why = []
    if now is not None and _t(now) < end:
        why.append(f"the block runs to {res['block_end']}")
    if labels is None:
        why.append("S3 is not labelled by the independent reader")
    elif set(labels) != {c["id"] for c in cand}:
        why.append("the labels do not cover exactly this block's candidates")
    if s4_baseline_per_day is None:
        why.append("no S4 baseline")
    if why:
        return dict(res, verdict="PENDING", why=why)
    genuine = sum(1 for c in cand if labels.get(c["id"]))
    checks = {
        "S3 at most 8": genuine <= S3_PASS_MAX,
        "S1 median does not rise": q1.get("n", 0) == 0 or q1["median"] <= BASELINE["S1_median_min"],
        "S2 p75 falls": q2.get("n", 0) > 0 and q2["p75"] < BASELINE["S2_p75_min"],
        "S4 rises by at most a third": s4 <= s4_baseline_per_day * (1 + S4_RISE_MAX),
    }
    return dict(res, S3_genuine=genuine, checks=checks, verdict="PASS" if all(checks.values()) else "FAIL")


# ------------------------------------------------------------------------------------- the edge: transcripts
def extract(paths: Iterable[str]) -> List[Event]:
    """The event stream, read as events.py read it (in, out, human), plus `reply`: an assistant turn that
    ends with text (S4). Duplicates across resumed transcripts are dropped."""
    out: List[Event] = []
    seen_in, seen_out, seen_reply, seen_h = set(), set(), set(), set()
    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if not ('"queue-operation"' in line or '"SendMessage"' in line or '"type":"user"' in line
                        or '"end_turn"' in line):
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                t, ts = d.get("type"), d.get("timestamp")
                if t == "queue-operation" and d.get("operation") == "enqueue" and isinstance(d.get("content"), str):
                    c = d["content"]
                    if c.startswith("<cross-session-message"):
                        m, k = _FROM.search(c[:400]), (ts, c[:200])
                        if k not in seen_in:
                            seen_in.add(k)
                            out.append(Event(ts, "in", m.group(1) if m else None, c[:4000]))
                elif t == "assistant" and not d.get("isSidechain"):
                    msg = d.get("message") or {}
                    for b in msg.get("content") or []:
                        if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "SendMessage":
                            i, k = b.get("input") or {}, b.get("id")
                            if k not in seen_out:
                                seen_out.add(k)
                                out.append(Event(ts, "out", i.get("to"), str(i.get("message") or "")[:4000]))
                    if msg.get("stop_reason") == "end_turn" and msg.get("id") not in seen_reply and any(
                            isinstance(b, dict) and b.get("type") == "text" and b.get("text", "").strip()
                            for b in msg.get("content") or []):
                        seen_reply.add(msg.get("id"))
                        out.append(Event(ts, "reply", None, ""))
                elif t == "user" and not d.get("isMeta") and not d.get("isSidechain"):
                    c = (d.get("message") or {}).get("content")
                    txt = c if isinstance(c, str) else (
                        "\n".join(b.get("text", "") for b in c)
                        if isinstance(c, list) and c and all(isinstance(b, dict) and b.get("type") == "text" for b in c)
                        else None)
                    if txt and not txt.lstrip().startswith(("<", "[Cross", "This session is being continued")):
                        k = (ts, txt[:200])
                        if k not in seen_h:
                            seen_h.add(k)
                            out.append(Event(ts, "human", None, txt[:2000]))
    return out


def coordinator_transcripts(project_dir: str, since: str, name: str = "amos-assistant") -> List[str]:
    """Every transcript in `project_dir` modified on or after `since` (YYYY-MM-DD) that declares itself the
    named session (`"agentName":"<name>"`), oldest first."""
    t0 = _t(since + "T00:00:00Z").timestamp()
    marker = f'"agentName":"{name}"'
    hits = []
    for n in os.listdir(project_dir):
        p = os.path.join(project_dir, n)
        if not n.endswith(".jsonl") or os.path.getmtime(p) < t0:
            continue
        with open(p, encoding="utf-8", errors="replace") as fh:
            if any(marker in ln for ln in fh):
                hits.append((os.path.getmtime(p), p))
    return [p for _m, p in sorted(hits)]


# ------------------------------------------------------------------------- F149 / CL-1341: keeping the events
#: The kept events, under the LIVE root (out of git), one row per event, appended through `locked_append`. Claude
#: Code deletes transcripts older than `cleanupPeriodDays` (default 30), and the baseline and the block were read
#: only from them: by 2026-12-10 the baseline replayed S2 n=67 against the ruled 333. Kept here as
#: `instruction_loads` keeps its digest, for the same reason. The text is kept (S3's labeller reads it) and
#: stays out of git.
RECORD_REL = os.path.join("data", "governance", "coord_events.jsonl")


def record_path(live) -> str:
    return os.path.join(str(live), RECORD_REL)


def _key(e: "Event") -> tuple:
    return (e.ts, e.dir, e.peer, e.text[:200])


def read_kept(live) -> List[Event]:
    """The kept events, oldest first as written. A line that does not parse is skipped: it can only fail to
    add an event, never invent one."""
    p = record_path(live)
    out: List[Event] = []
    if not os.path.exists(p):
        return out
    with open(p, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
                out.append(Event(str(d["ts"]), str(d["dir"]), d.get("peer"), str(d.get("text") or "")))
            except (ValueError, KeyError, TypeError):
                continue
    return out


def keep(live, events: Iterable[Event]) -> int:
    """Append the events not already kept, keyed by (time, direction, peer, the text's first 200 characters,
    `extract`'s own de-duplication key). Returns how many were added; any number of runs keeps each once."""
    from adaptive_apex.governance import locked_append
    have = {_key(e) for e in read_kept(live)}
    p = record_path(live)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    added = 0
    for e in events:
        k = _key(e)
        if k in have:
            continue
        locked_append.append_line(p, json.dumps({"ts": e.ts, "dir": e.dir, "peer": e.peer, "text": e.text},
                                                sort_keys=True, ensure_ascii=False))
        have.add(k)
        added += 1
    return added


def merged(kept: Iterable[Event], fresh: Iterable[Event]) -> List[Event]:
    """The kept events and the ones still on disk, each once, in time order: what every reader scores."""
    seen, out = set(), []
    for e in list(kept) + list(fresh):
        k = _key(e)
        if k not in seen:
            seen.add(k)
            out.append(e)
    return sorted(out, key=lambda e: e.ts)
