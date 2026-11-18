r"""Read the agent law's first week: what the shell law recorded, what the
session-start hook presented, and whether a session's first act cited a clause
(R-LAW-1 and R-LAW-2, ledger addenda 940 and 941; F121 / CL-446, CL-447).

    py -3.14 tools/agent_law.py refusals [--since 2026-10-28] [--session S]
    py -3.14 tools/agent_law.py week --since 2026-10-28 [--until 2026-11-04]
    py -3.14 tools/agent_law.py errors [--since 2026-10-29]

`errors` is the absence counter (CL-458, addendum 996): per day, how many shell
calls ran UNJUDGED because the PreToolUse hook raised, by exception type. The
hook fails open, so a broken day reads here and never as a quiet one.

`liveness --on DAY` (F151 / CL-633) reads whether the PreToolUse hook RAN: its
heartbeat against every estate transcript's shell and file calls that day, per
session and hour (`adaptive_apex/governance/hook_liveness.py`). DEAD or PARTIAL
names the silent hours; it exits 1 on either, 0 otherwise.

`refusals` lists every row of the shell law's record by rule, session and
mode, with each row's matched segment and id, so a person can ADJUDICATE the
report-only week: addendum 941 judges it on zero ordinary acts refused, and
only a reader can say which rows were ordinary.

`week` reads this project's Claude Code transcripts, where Claude Code records
every hook run as a `hook_success` attachment (its stdout, exit code and
duration; measured on 2026-10-28). Per session it reports whether the
session-start hook PRESENTED (its first line is this estate's heading), how
long the presentation was and whether it named an unread part, and whether
the session's first act after it CITED a clause. "Cited" is pre-registered
here, before any week was read: the first assistant text or tool input after
the presentation contains one of CLAUSE_TOKENS. The shell hook's own
durations are NOT read: a PreToolUse run that prints nothing leaves no
attachment (measured 2026-10-28 with a live probe), so a transcript count of
its runs would read zero, never its cost. Addendum 940: "Its first week's record — what it
presented, and how often a session's first act cited a clause — is the
measurement this ruling is judged on."

Reads only; writes nothing. Dates are arguments, never the clock."""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import live_root, shell_law as SL  # noqa: E402

PRESENT_HEAD = "GOVERNING CLAUSES - presented at session start by R-LAW-1"
#: what "cites a clause" means, fixed before the first week was read: a token
#: naming one of the clauses the hook presents
CLAUSE_TOKENS = ("§28", "28.A", "28.B", "28.C", "28.D", "28.E", "28.F", "28.G", "ARCH-06",
                 "standing rule", "Standing rule", "R1 ", "R2 ", "R3 ", "R4 ", "CL-167",
                 "R-LAW-", "FIX_DRILL")


def transcripts_dir(repo=REPO) -> str:
    slug = str(Path(repo)).replace(":", "-").replace("\\", "-").replace("/", "-").replace("_", "-")
    return os.path.join(os.path.expanduser("~"), ".claude", "projects", slug)


def refusals(rows, *, since: str = "", session: str = ""):
    rows = [r for r in rows if str(r.get("on") or "") >= since and (not session or r.get("session") == session)]
    by = collections.Counter((r.get("rule"), r.get("mode"), r.get("session")) for r in rows)
    return rows, by


def _texts(rec: dict):
    msg = rec.get("message") or {}
    for c in msg.get("content") or []:
        if isinstance(c, dict):
            if c.get("type") == "text":
                yield c.get("text") or ""
            elif c.get("type") == "tool_use":
                yield json.dumps(c.get("input") or {}, ensure_ascii=False)


def read_session(path: str, since: str, until: str) -> dict:
    """One transcript: presented?, the presentation, the first act after it,
    and the shell hook's durations."""
    out = {"presented": False, "chars": None, "unread": None, "matcher": None,
           "first_act_cites": None, "day": None}
    after = False
    try:
        fh = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return out
    with fh:
        for line in fh:
            if '"hook_success"' not in line and not (after and '"assistant"' in line):
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            day = str(r.get("timestamp") or "")[:10]
            if day and (day < since or (until and day > until)):
                continue
            a = r.get("attachment") or {}
            if a.get("type") == "hook_success":
                stdout = str(a.get("stdout") or "")
                if a.get("hookEvent") == "SessionStart" and stdout.startswith(PRESENT_HEAD) and not out["presented"]:
                    out.update(presented=True, chars=len(stdout), unread="COULD NOT READ" in stdout,
                               matcher=a.get("hookName"), day=day)
                    after = True
                continue
            if after and r.get("type") == "assistant" and out["first_act_cites"] is None:
                text = " ".join(_texts(r))
                if text.strip():
                    out["first_act_cites"] = any(t in text for t in CLAUSE_TOKENS)
    return out


def week(tdir: str, *, since: str, until: str = "") -> dict:
    sessions = {}
    for p in sorted(glob.glob(os.path.join(tdir, "*.jsonl"))):
        s = read_session(p, since, until)
        if s["presented"]:
            sessions[Path(p).stem] = s
    pres = [s for s in sessions.values() if s["presented"]]
    acted = [s for s in pres if s["first_act_cites"] is not None]
    return {"since": since, "until": until or None, "sessions_presented": len(pres),
            "with_unread": sum(1 for s in pres if s["unread"]),
            "chars_max": max((s["chars"] for s in pres), default=None),
            "first_act_read": len(acted),
            "first_act_cites": sum(1 for s in acted if s["first_act_cites"]),
            "by_session": sessions}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):                       # pragma: no cover
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("refusals")
    r.add_argument("--since", default="")
    r.add_argument("--session", default="")
    e = sub.add_parser("errors")
    e.add_argument("--since", default="")
    lv = sub.add_parser("liveness")
    lv.add_argument("--on", required=True, help="the UTC day to read, YYYY-MM-DD")
    lv.add_argument("--projects", default=os.path.join(os.path.expanduser("~"), ".claude", "projects"))
    w = sub.add_parser("week")
    w.add_argument("--since", required=True)
    w.add_argument("--until", default="")
    w.add_argument("--transcripts", default=transcripts_dir())
    a = ap.parse_args(argv)
    if a.cmd == "refusals":
        rows, by = refusals(SL.read_rows(live_root.live_root()), since=a.since, session=a.session)
        print(f"SHELL LAW RECORD — {len(rows)} row(s) (report-only until {SL.ENFORCE_FROM})")
        for (rule, mode, s), n in sorted(by.items(), key=lambda kv: (-kv[1], str(kv[0]))):
            print(f"  {n:4d}  {rule:20s} {mode:7s} {s}")
        for row in rows:
            print(f"  {row.get('at')}  {row.get('id')}  {row.get('session')}  {row.get('rule')}  "
                  f"{row.get('mode')}  {row.get('segment')}")
        return 0
    if a.cmd == "errors":
        rows = SL.read_hook_errors(live_root.live_root(), since=a.since)
        by = collections.Counter((r.get("on"), r.get("error")) for r in rows)
        print(f"SHELL HOOK ERRORS — {len(rows)} unjudged call(s)")
        for (on, err), n in sorted(by.items()):
            print(f"  {on}  {n:5d}  {err}")
        return 0
    if a.cmd == "liveness":
        from adaptive_apex.governance import hook_liveness as HL
        from tools.hooks.pre_tool_use import in_estate
        live = live_root.live_root()
        r = HL.read_day(day=a.on, live=live, projects_root=a.projects,
                        in_estate=lambda cwd: in_estate(cwd, str(live)),
                        error_rows=SL.read_hook_errors(live, since=a.on))
        print("\n".join(HL.lines(r)))
        return 1 if r.verdict in (HL.DEAD, HL.PARTIAL) else 0
    res = week(a.transcripts, since=a.since, until=a.until)
    print(json.dumps({k: v for k, v in res.items() if k != "by_session"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
