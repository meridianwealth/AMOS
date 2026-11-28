"""Do builder sessions run better or worse on the split CLAUDE.md? The reader of
the before-and-after measurement (F173 / CL-693; the ruling is ledger note
bf671d83). The rules are PRE-REGISTERED in `research/R-F171-before-after-prereg.md`
sections 1 to 5, committed at 834b3f07 before any after-window data was read.
This script implements those rules and nothing else; a rule it needs that the
note does not state is named in section 9 of that note, dated, as this script's
own reading.

WHY IT EXISTS BEFORE THE DATA. A pre-registration fixes the measures; the code
that computes them is the other half of the fork. Written after the after-window
data is seen, every parsing choice (what counts as a builder, how a segment is
cut, how a close is joined to its session) is a choice that can be made, even
honestly, towards the result. So the reader is committed while only the before
and placebo windows have been read, and **it refuses to compute any after-window
OUTCOME until the first-read condition of section 5 holds**: 40 after-window
builder sessions, or the date 2026-11-27, whichever is first. Before that it
reports how many after sessions there are (the count that says when the read is
due) and nothing they did.

WHAT IT READS: the saved transcripts (`*.jsonl`, top-level files of the project
folders whose names begin with `--prefix`; `subagents/` files are not sessions
and are not read), the close queue record and the shell law's record.
WHAT IT WRITES: one JSON file of COUNTS and STATISTICS to `--out`. **No
transcript text is ever written**: the transcripts are the owner's private
record (the rule `scripts/measure_pointer_use.py` set).

Determinism: a pure function of its inputs and `--on`, the date the read is
made, which is passed in and never read from the clock (S8). The bootstrap is
seeded (171, section 3).

Usage:
  py -3.14 scripts/measure_cutover.py --on 2026-11-18 --out <file.json>
  py -3.14 scripts/measure_cutover.py --on 2026-11-18 --out <file.json> --placebo-only
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import math
import os
import random
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Optional, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

# ---- the pre-registered constants (research/R-F171-before-after-prereg.md) ----
#: Section 1: OLD at or above this first-call prompt size (the before-window minimum, section 7).
OLD_MIN_PROMPT = 117_252
#: Section 1: the landing commit 243d1fb3's time. CORE only for a segment that began at or after it.
LANDING = "2026-11-13T10:16:59Z"
#: Section 1: the hook's noise fix 14353a35 (`git show -s --format=%cI 14353a35`, 2026-11-13T10:29:04Z).
HOOK_FIX = "2026-11-13T10:29:04Z"
#: Section 1 and 3: the windows, by a session's start date (UTC), inclusive.
BEFORE = ("2026-11-06", "2026-11-12")
#: Section 3's early placebo half. RULED 2026-11-13 by Hussain, "recommendation taken" (CL-693, the
#: ledger note under addendum 1208; note section 10): widened from ("2026-10-30", "2026-11-05"), which
#: held 10 builder sessions, and classed by DATE inside it (`window_of`).
PLACEBO_EARLY = ("2026-10-23", "2026-11-05")
#: Section 5: the first read.
FIRST_READ_N = 40
FIRST_READ_DATE = "2026-11-27"
#: Section 5: under this many sessions no rate is given, only counts.
MIN_RATE_N = 20
#: Section 3.
RESAMPLES = 2000
SEED = 171
#: Section 2, M7.
RELEVANCE_WINDOW = 15
#: Section 1: the interactive CLI's entrypoint value in the records.
INTERACTIVE = "cli"
#: Chosen a priori (this script, section 9 of the note): the smallest detectable change is the
#: normal-approximation 80%-power, 5%-two-sided figure, (1.96 + 0.84) times the difference's standard error.
MDE_Z = 2.80

HOOK_HEAD = "POINTER THAT MAY GOVERN THIS PROMPT"
SHELL_TOOLS = frozenset({"Bash", "PowerShell"})
JOB_ID = re.compile(r"\b[A-Z][A-Z0-9]*-\d{8}T\d{6}Z-\d+\b")
BUILDER_RUN = (re.compile(r"tools[/\\]safe_commit\.py"), re.compile(r"tools[/\\]fold_claim\.py\s+claim\b"))
CLAIM_RUN = re.compile(r"tools[/\\]fold_claim\.py\s+claim\b")
SUBMIT_RUN = re.compile(r"tools[/\\]close_queue\.py\s+submit\s+(\S+)(?:.*?--session[ =](\S+))?")
#: Section 2, M2: the four most-missed steps, each a run or a skill.
M2_STEPS = {
    "m2_never_handoff_check": re.compile(r"tools[/\\]handoff_check\.py"),
    "m2_never_record_ruling": re.compile(r"tools[/\\]record_ruling\.py"),
    "m2_never_log_fault": re.compile(r"tools[/\\]log_fault\.py"),
}
WHERE_RUN = re.compile(r"tools[/\\]where\.py")
CLEAR = "<command-name>/clear</command-name>"
BUILD_METHOD_CMD = "<command-name>/build-method</command-name>"

#: The compared measures (section 3: M1 to M5 and M9), in report order.
COMPARED = ("m1_first_close_passed",
            "m2_never_handoff_check", "m2_never_record_ruling", "m2_never_log_fault", "m2_never_build_method",
            "m3_refuse", "m3_report",
            "m4_cache_creation", "m4_cache_read", "m4_input", "m4_output", "m4_first_prompt",
            "m5_compactions",
            "m9_tool_calls", "m9_minutes")


def ts(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


# ---------------------------------------------------------------- one session

@dataclass
class Segment:
    start: str
    first_prompt: Optional[int] = None
    kind: str = "EMPTY"           # OLD, CORE, UNCLASSIFIED; EMPTY when no model call followed the cut


@dataclass
class Session:
    file: str
    session_ids: set = field(default_factory=set)
    start: Optional[str] = None
    entrypoint: Optional[str] = None
    model: Optional[str] = None
    builder: bool = False
    segments: List[Segment] = field(default_factory=list)
    compactions: int = 0
    usage: Dict[str, dict] = field(default_factory=dict)        # message id -> its LAST usage
    calls: List[dict] = field(default_factory=list)             # {name, text, t, id}
    results: Dict[str, str] = field(default_factory=dict)       # tool_use id -> result text
    skills: List[str] = field(default_factory=list)
    commands: List[str] = field(default_factory=list)           # slash commands typed
    injections: List[Tuple[int, str]] = field(default_factory=list)   # (calls before it, text)

    @property
    def kind(self) -> str:
        kinds = {s.kind for s in self.segments if s.kind != "EMPTY"}
        if not kinds or "UNCLASSIFIED" in kinds:
            return "UNCLASSIFIED"
        if kinds == {"OLD"}:
            return "OLD"
        if kinds == {"CORE"}:
            return "CORE"
        return "MIXED"


def _text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out = []
        for b in content:
            if isinstance(b, dict):
                if b.get("type") == "text":
                    out.append(b.get("text", ""))
                elif b.get("type") == "tool_result":
                    out.append(_text_of(b.get("content")))
            elif isinstance(b, str):
                out.append(b)
        return "\n".join(out)
    return ""


def _strings(obj) -> Iterable[str]:
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def classify(seg: Segment) -> str:
    """Section 1: which file a segment loaded, MEASURED by its first call's prompt size, never by date alone."""
    if seg.first_prompt is None:
        return "EMPTY"
    if seg.first_prompt >= OLD_MIN_PROMPT:
        return "OLD"
    if seg.start and seg.start >= LANDING:
        return "CORE"
    return "UNCLASSIFIED"


def read_session(path: str) -> Session:
    s = Session(file=path)
    cut_pending = True                       # the session start is a cut
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip().strip("\x00")
            if not line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if not isinstance(r, dict):
                continue
            if r.get("sessionId"):
                s.session_ids.add(r["sessionId"])
            t = r.get("timestamp")
            if t and s.start is None:
                s.start = t
            if s.entrypoint is None and r.get("entrypoint"):
                s.entrypoint = r["entrypoint"]
            typ = r.get("type")
            if typ == "system" and r.get("subtype") == "compact_boundary":
                s.compactions += 1
                cut_pending = True
                continue
            if typ == "attachment":
                for v in _strings(r.get("attachment")):
                    if HOOK_HEAD in v:
                        s.injections.append((len(s.calls), v[v.index(HOOK_HEAD):]))
                        break
                continue
            if typ == "user":
                msg = r.get("message") or {}
                text = _text_of(msg.get("content"))
                if CLEAR in text:
                    s.commands.append("clear")
                    cut_pending = True
                if BUILD_METHOD_CMD in text:
                    s.commands.append("build-method")
                if isinstance(msg.get("content"), list):
                    for b in msg["content"]:
                        if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("tool_use_id"):
                            s.results[b["tool_use_id"]] = _text_of(b.get("content"))
                continue
            if typ == "assistant":
                msg = r.get("message") or {}
                u = msg.get("usage")
                if isinstance(u, dict) and msg.get("id"):
                    if cut_pending:
                        size = sum(int(u.get(k) or 0) for k in
                                   ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                        s.segments.append(Segment(start=t or s.start or "", first_prompt=size))
                        cut_pending = False
                        if s.model is None:
                            s.model = msg.get("model")
                    s.usage[msg["id"]] = u          # one count per message id: the last record of it
                for b in msg.get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        name, inp = b.get("name"), b.get("input") or {}
                        if name == "Skill" and isinstance(inp, dict):
                            s.skills.append(str(inp.get("skill", "")))
                        text = (inp.get("command", "") if name in SHELL_TOOLS and isinstance(inp, dict)
                                else json.dumps(inp, sort_keys=True))
                        s.calls.append({"name": name, "text": str(text).replace("\\\\", "/").replace("\\", "/"),
                                        "raw": str(text), "t": t, "id": b.get("id")})
    for seg in s.segments:
        seg.kind = classify(seg)
    s.builder = s.entrypoint == INTERACTIVE and any(
        c["name"] in SHELL_TOOLS and any(rx.search(c["raw"]) for rx in BUILDER_RUN) for c in s.calls)
    return s


def discover(projects: str, prefix: str) -> List[str]:
    out = []
    for d in sorted(glob.glob(os.path.join(projects, prefix + "*"))):
        out.extend(sorted(glob.glob(os.path.join(d, "*.jsonl"))))
    return out


# ---------------------------------------------------------------- the records

def read_jsonl(path: Optional[str]) -> List[dict]:
    if not path or not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip().strip("\x00")
            if not line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict):
                out.append(r)
    return out


@dataclass
class Close:
    id: str
    cluster: str
    session: str
    t: str
    rerun: bool
    first_outcome: Optional[str] = None
    causes: List[dict] = field(default_factory=list)


def closes_from(rows: List[dict]) -> Dict[str, Close]:
    """Every close and its FIRST run's outcome (section 2, M1); a re-run is its own row and is marked."""
    out: Dict[str, Close] = {}
    for r in rows:
        ev, jid = r.get("event"), r.get("id")
        if ev == "submitted" and jid:
            out[jid] = Close(id=jid, cluster=r.get("cluster", ""), session=r.get("session", ""),
                             t=r.get("t", ""), rerun=bool(r.get("rerun_of")))
        elif ev == "finished" and jid in out and out[jid].first_outcome is None:
            out[jid].first_outcome = r.get("outcome")
            out[jid].causes = r.get("causes") or []
    return out


def session_closes(s: Session, closes: Dict[str, Close]) -> List[Close]:
    """The closes a session submitted: the job id its own submit printed, else the record's submit row with the same
    cluster and --session name within ten minutes of the run (this script's reading, note section 9)."""
    got: Dict[str, Close] = {}
    for c in s.calls:
        if c["name"] not in SHELL_TOOLS:
            continue
        m = SUBMIT_RUN.search(c["raw"])
        if not m:
            continue
        ids = [i for i in JOB_ID.findall(s.results.get(c["id"] or "", "")) if i in closes]
        if ids:
            got[ids[0]] = closes[ids[0]]
            continue
        cluster, name, t = m.group(1), (m.group(2) or "").strip("'\""), ts(c["t"])
        for cl in closes.values():
            ct = ts(cl.t)
            if cl.cluster == cluster and (not name or cl.session == name) and t and ct \
                    and abs((ct - t).total_seconds()) <= 600:
                got[cl.id] = cl
                break
    return [got[k] for k in sorted(got)]


# ---------------------------------------------------------------- measures

def artefacts_in(text: str) -> List[str]:
    from scripts.measure_pointer_use import artefacts_of
    out = set()
    for ln in text.splitlines():
        out.update(artefacts_of(ln))
    return sorted(out)


def measures(s: Session, closes: Dict[str, Close], refusals: Dict[str, List[dict]]) -> dict:
    """One builder session's values for every measure of section 2. None where the session has no such event."""
    v: dict = {}
    mine = [c for c in session_closes(s, closes) if not c.rerun and c.first_outcome]
    v["closes"] = len(mine)
    v["m1_first_close_passed"] = (sum(c.first_outcome == "CLOSED" for c in mine) / len(mine)) if mine else None
    shell = [c for c in s.calls if c["name"] in SHELL_TOOLS]
    for key, rx in M2_STEPS.items():
        v[key] = 0 if any(rx.search(c["raw"]) for c in shell) else 1
    v["m2_never_build_method"] = 0 if ("build-method" in s.skills or "build-method" in s.commands) else 1
    rows = [r for sid in s.session_ids for r in refusals.get(sid, [])]
    v["m3_refuse"] = sum(r.get("mode") == "REFUSE" for r in rows)
    v["m3_report"] = sum(r.get("mode") == "REPORT" for r in rows)
    tot = collections.Counter()
    for u in s.usage.values():
        tot["m4_cache_creation"] += int(u.get("cache_creation_input_tokens") or 0)
        tot["m4_cache_read"] += int(u.get("cache_read_input_tokens") or 0)
        tot["m4_input"] += int(u.get("input_tokens") or 0)
        tot["m4_output"] += int(u.get("output_tokens") or 0)
    v.update({k: tot[k] for k in ("m4_cache_creation", "m4_cache_read", "m4_input", "m4_output")})
    v["m4_first_prompt"] = s.segments[0].first_prompt if s.segments else None
    v["m5_compactions"] = s.compactions
    v["m6_where_skill"] = sum(k == "where" for k in s.skills)
    v["m6_where_py"] = sum(bool(WHERE_RUN.search(c["raw"])) for c in shell)
    v["m6_injections"] = len(s.injections)
    v["m6_injection_chars"] = sum(len(t) for _, t in s.injections)
    rel = []
    for pos, text in s.injections:
        arts = [a.replace("\\", "/") for a in artefacts_in(text)]
        nxt = s.calls[pos:pos + RELEVANCE_WINDOW]
        rel.append(1 if arts and any(a in c["text"] for a in arts for c in nxt) else 0)
    v["m7_relevant"], v["m7_injections"] = sum(rel), len(rel)
    v["m8_causes"] = dict(collections.Counter(
        str(cz.get("label", "UNKNOWN")) for c in mine for cz in c.causes))
    claim = next((c for c in s.calls if c["name"] in SHELL_TOOLS and CLAIM_RUN.search(c["raw"])), None)
    submit = next((c for c in s.calls if c["name"] in SHELL_TOOLS and SUBMIT_RUN.search(c["raw"])), None)
    v["m9_tool_calls"] = v["m9_minutes"] = None
    if claim and submit:
        i, j = s.calls.index(claim), s.calls.index(submit)
        t0, t1 = ts(claim["t"]), ts(submit["t"])
        if j > i and t0 and t1:
            v["m9_tool_calls"] = j - i
            v["m9_minutes"] = round((t1 - t0).total_seconds() / 60.0, 2)
    return v


def _before_landing(s: Session) -> bool:
    """At least one model call, and every segment that made one began before the landing (chosen a
    priori with the CL-693 ruling: a placebo-dated session that ran on into the core file is MIXED
    and stays out, as section 1 already keeps it out of every other window)."""
    live = [g for g in s.segments if g.kind != "EMPTY"]
    return bool(live) and all((g.start or "") < LANDING for g in live)


def window_of(s: Session) -> Optional[str]:
    """Section 1 and 3: before, placebo_early, after, or None (MIXED, UNCLASSIFIED, or outside every window)."""
    d = (s.start or "")[:10]
    k = s.kind
    if k == "OLD" and BEFORE[0] <= d <= BEFORE[1]:
        return "before"
    if PLACEBO_EARLY[0] <= d <= PLACEBO_EARLY[1] and _before_landing(s):
        # CL-693, ruled 2026-11-13: in this window alone a session is classed by DATE. Every segment
        # before the landing loaded some version of the old file; the size rule exists to tell OLD
        # from CORE AFTER it, and the old file was smaller then (first calls from 110,644).
        return "placebo_early"
    if k == "CORE" and (s.start or "") >= LANDING:
        return "after"
    return None


def stratum(model: Optional[str]) -> str:
    return "opus" if model and "opus" in model.lower() else "other"


# ---------------------------------------------------------------- the comparison

def _mean(xs: List[float]) -> float:
    return sum(xs) / len(xs)


def _var(xs: List[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return sum((x - m) ** 2 for x in xs) / (len(xs) - 1)


def bootstrap(a: List[float], b: List[float], rng: random.Random) -> Tuple[float, float]:
    """95% percentile interval of mean(b) - mean(a), each group resampled over sessions with replacement."""
    ds = []
    for _ in range(RESAMPLES):
        ra = [a[rng.randrange(len(a))] for _ in a]
        rb = [b[rng.randrange(len(b))] for _ in b]
        ds.append(_mean(rb) - _mean(ra))
    ds.sort()
    return ds[int(0.025 * RESAMPLES)], ds[int(0.975 * RESAMPLES) - 1]


def compare(early: List[float], late: List[float], placebo: Optional[float], rng: random.Random) -> dict:
    """Section 3's rule for one measure: late minus early, its interval, and MOVED only if the interval excludes
    zero AND the difference is larger in size than the placebo's. Under MIN_RATE_N either side: counts only."""
    out = {"n_early": len(early), "n_late": len(late)}
    if len(early) < MIN_RATE_N or len(late) < MIN_RATE_N:
        out.update(verdict="COUNTS ONLY", sum_early=sum(early), sum_late=sum(late))
        return out
    diff = _mean(late) - _mean(early)
    lo, hi = bootstrap(early, late, rng)
    mde = MDE_Z * math.sqrt(_var(early) / len(early) + _var(late) / len(late))
    excludes_zero = lo > 0 or hi < 0
    if placebo is None and excludes_zero:
        # Section 3 needs BOTH legs. With no placebo the second cannot be scored, and reading that as
        # "no detectable change" would turn an unscorable test into a silent negative (measured
        # 2026-11-13: the as-written placebo window holds 10 OLD builder sessions; section 9 of the note).
        verdict = "NO PLACEBO: interval excludes zero, materiality unscorable"
    elif placebo is None:
        verdict = "NO PLACEBO: interval includes zero"
    else:
        verdict = "MOVED" if excludes_zero and abs(diff) > abs(placebo) else "NO DETECTABLE CHANGE"
    out.update(mean_early=_mean(early), mean_late=_mean(late), diff=diff, ci95=[lo, hi], placebo=placebo,
               smallest_detectable=mde, verdict=verdict)
    return out


def table(groups: Dict[str, List[dict]], early: str, late: str, placebos: Optional[Dict[str, Optional[float]]],
          rng: random.Random) -> dict:
    rows = {}
    for m in COMPARED:
        a = [g[m] for g in groups.get(early, []) if g.get(m) is not None]
        b = [g[m] for g in groups.get(late, []) if g.get(m) is not None]
        rows[m] = compare(a, b, (placebos or {}).get(m), rng)
    moved = [m for m, r in rows.items() if r["verdict"] == "MOVED"]
    note = None
    if len(moved) == 1:
        note = f"one of {len(COMPARED)} compared moved ({moved[0]}), not corrected for multiplicity: not a finding by itself"
    return {"rows": rows, "moved": moved, "note": note}


def placebo_diffs(groups: Dict[str, List[dict]]) -> Dict[str, Optional[float]]:
    out: Dict[str, Optional[float]] = {}
    for m in COMPARED:
        a = [g[m] for g in groups.get("placebo_early", []) if g.get(m) is not None]
        b = [g[m] for g in groups.get("before", []) if g.get(m) is not None]
        # The placebo is itself a difference of rates: under MIN_RATE_N either side it is not given (section 5).
        out[m] = (_mean(b) - _mean(a)) if len(a) >= MIN_RATE_N and len(b) >= MIN_RATE_N else None
    return out


def first_read_due(n_after: int, on: str) -> bool:
    """Section 5: the after window's outcomes may be read at 40 builder sessions or on 2026-11-27, whichever first."""
    return n_after >= FIRST_READ_N or on >= FIRST_READ_DATE


def described(vals: List[dict]) -> dict:
    """M6, M7 and M8: described, not compared (section 2)."""
    n = len(vals)
    inj = sum(v["m7_injections"] for v in vals)
    causes = collections.Counter()
    for v in vals:
        causes.update(v["m8_causes"])
    return {"sessions": n,
            "m6_where_skill": sum(v["m6_where_skill"] for v in vals),
            "m6_where_py": sum(v["m6_where_py"] for v in vals),
            "m6_injections": sum(v["m6_injections"] for v in vals),
            "m6_injection_chars": sum(v["m6_injection_chars"] for v in vals),
            "m7_relevant": sum(v["m7_relevant"] for v in vals), "m7_injections": inj,
            "m7_rate": (sum(v["m7_relevant"] for v in vals) / inj) if inj >= MIN_RATE_N else None,
            "m8_causes": dict(causes), "closes": sum(v["closes"] for v in vals)}


def run(sessions: List[Session], closes: Dict[str, Close], refusals: Dict[str, List[dict]], *, on: str,
        placebo_only: bool = False) -> dict:
    builders = [s for s in sessions if s.builder]
    census = collections.Counter(s.kind for s in builders)
    by_window: Dict[str, List[Session]] = collections.defaultdict(list)
    for s in builders:
        w = window_of(s)
        if w:
            by_window[w].append(s)
    n_after = len(by_window.get("after", []))
    due = first_read_due(n_after, on) and not placebo_only
    report = {"on": on, "prereg": "research/R-F171-before-after-prereg.md (834b3f07)",
              "builder_sessions": len(builders), "by_kind": dict(census),
              "sessions_read": len(sessions), "non_builder_sessions": len(sessions) - len(builders),
              "windows": {w: len(v) for w, v in sorted(by_window.items())},
              "first_read": {"after_sessions": n_after, "due": due,
                             "rule": f"{FIRST_READ_N} after-window builder sessions or {FIRST_READ_DATE}"}}
    read = ("placebo_early", "before") + (("after",) if due else ())
    vals = {w: [dict(measures(s, closes, refusals), model=stratum(s.model),
                     hook=("after_fix" if (s.start or "") >= HOOK_FIX else "before_fix"))
                for s in by_window.get(w, [])] for w in read}
    rng = random.Random(SEED)
    report["placebo"] = {}
    report["comparison"] = {}
    for name, keep in (("pooled", None), ("opus", "opus"), ("other", "other")):
        g = {w: [x for x in v if keep is None or x["model"] == keep] for w, v in vals.items()}
        report["placebo"][name] = table(g, "placebo_early", "before", None, rng)
        if due:
            pl = placebo_diffs(g)
            report["comparison"][name] = table(g, "before", "after", pl, rng)
            for hook in ("before_fix", "after_fix"):
                gh = dict(g, after=[x for x in g["after"] if x["hook"] == hook])
                report["comparison"][f"{name}_{hook}"] = table(gh, "before", "after", pl, rng)
    report["described"] = {w: described(v) for w, v in vals.items()}
    if not due:
        report["comparison"] = ("NOT READ: the first-read condition does not hold "
                                f"({n_after} of {FIRST_READ_N} after sessions, on {on})")
    return report


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--on", required=True, help="the date of the read, YYYY-MM-DD (never read from the clock)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--projects", default=os.path.join(os.path.expanduser("~"), ".claude", "projects"))
    ap.add_argument("--prefix", default="C--dev-AdaptiveApex")
    ap.add_argument("--close-record", default=None)
    ap.add_argument("--shell-record", default=None)
    ap.add_argument("--placebo-only", action="store_true",
                    help="read the two old weeks only, whatever the date (the reader's own check)")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.on):
        ap.error("--on must be YYYY-MM-DD")
    if a.close_record is None or a.shell_record is None:
        from adaptive_apex.governance import live_root as LR
        live = str(LR.live_root(REPO))
        a.close_record = a.close_record or os.path.join(live, "data", "governance", "close_queue.jsonl")
        a.shell_record = a.shell_record or os.path.join(live, "data", "governance", "shell_refusals.jsonl")
    sessions = [read_session(p) for p in discover(a.projects, a.prefix)]
    closes = closes_from(read_jsonl(a.close_record))
    refusals: Dict[str, List[dict]] = collections.defaultdict(list)
    for r in read_jsonl(a.shell_record):
        if r.get("kind") == "shell_refusal" and r.get("session_id"):
            refusals[r["session_id"]].append(r)
    rep = run(sessions, closes, refusals, on=a.on, placebo_only=a.placebo_only)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, indent=1, sort_keys=True, default=str)
    print(f"builder sessions {rep['builder_sessions']}, windows {rep['windows']}, "
          f"first read due: {rep['first_read']['due']} ({rep['first_read']['after_sessions']} of {FIRST_READ_N})")
    print(f"written: {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
