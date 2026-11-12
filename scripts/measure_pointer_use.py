"""Which of CLAUDE.md's pointer rows are actually USED, measured on the saved
session transcripts (F164 / CL-679, step 1 of Hussain's direction, ledger
note 6f7f115b). The rules are pre-registered in
`research/R-F164-pointer-use.md` sections 2 and 3; this script implements them
and nothing else.

WHAT IT READS: a CLAUDE.md file and a transcript folder (`*.jsonl`, top-level
sessions and their `subagents/` files). WHAT IT WRITES: one JSON file of
COUNTS to `--out` — per pointer row, its artefacts, sessions and days of use,
active days and tier. **No transcript text is ever written**: the transcripts
are the owner's private record, and a count is all the tiering needs.

Determinism: a pure function of the two inputs; no clock is read (dates come
from the records' own timestamps and the file's own dated lines).

Usage:
  py -3.14 scripts/measure_pointer_use.py --claude-md CLAUDE.md --transcripts <folder> --out <file.json>
"""
from __future__ import annotations

import argparse
import collections
import datetime as _dt
import glob
import json
import os
import re
import sys
from typing import Dict, List, Optional

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

HEADER = "| Question | Where the answer lives |"
CODE_SUFFIX = re.compile(r"\.(py|md|json|jsonl|yaml|yml|txt|js|csv|ps1)$")
DATED = re.compile(r"^\*Dated (?:addition|note|correction|clarification)[^0-9]*(\d{4}-\d{2}-\d{2})")
#: The opening map table predates every dated line: the restructure note's date.
MAP_DATE = "2026-08-05"
#: Tools whose input is a USE (pre-registration section 2). Edit/Write are
#: counted apart; Agent/SendMessage prompts are mentions and are excluded.
USE_TOOLS = frozenset({"Read", "Grep", "Glob", "Bash", "PowerShell", "Skill", "NotebookEdit"})
EDIT_TOOLS = frozenset({"Edit", "Write"})
#: Pre-registration section 3, a priori.
OFTEN_SHARE = 0.25
#: Rows a core rule cites as its tool: kept in CLAUDE.md whatever they measure.
VITAL = ("scripts/check_claim.py", "tools/capability_inventory.py",
         "tools/id_namespace.py", "tools/sectiongraph.py")
#: Distinctive terms for the rows that name no artefact (section 2), listed
#: here so the reader can see exactly what such a row was matched on.
HAND_TERMS = {
    "Whether the suite passes, and how many tests there are": ["pytest tests/"],
    "What IS edge, formally?": ["G6-2"],
    "May the checker fix things itself?": ["H38a"],
    "I self-resolved a provisional ruling": ["Addendum 718", "addendum 718"],
}
#: The interactive CLI's entrypoint value in the records.
INTERACTIVE = "cli"


def artefacts_of(line: str) -> List[str]:
    out = set()
    for span in re.findall(r"`([^`]+)`", line):
        for tok in span.split():
            tok = tok.strip(".,;:()")
            if not tok or tok.startswith("-"):
                continue
            # The slash is tested BEFORE a trailing one is stripped: a vault
            # folder written `01-architecture/` is a path, and stripping first
            # read it as a bare word (found on the sample, map rows 34-36).
            if "/" in tok or CODE_SUFFIX.search(tok):
                out.add(tok.replace("\\", "/").rstrip("/"))
    return sorted(out)


def is_specific(a: str) -> bool:
    return bool(CODE_SUFFIX.search(a))


#: Amendment 1 (made on a 21-file sample, BEFORE the full run; recorded in the
#: note's section 3a): an artefact named by this many pointer rows or more is a
#: HUB (the ledger, the commit route, the alert rules) and is not evidence for
#: any ONE row. Chosen a priori at 3.
HUB_ROWS = 3


def pointer_rows(text: str) -> List[dict]:
    rows = _raw_rows(text)
    named = collections.Counter(a for r in rows for a in set(r["artefacts"]))
    for r in rows:
        spec = [a for a in r["artefacts"] if is_specific(a)]
        own = [a for a in spec if named[a] < HUB_ROWS]
        broad = [a for a in r["artefacts"] if not is_specific(a) and named[a] < HUB_ROWS]
        if own:
            r["matched_on"], r["match_basis"] = own, "specific"
        elif spec:
            r["matched_on"], r["match_basis"] = spec, "hub-only"
        elif r["hand"]:
            r["matched_on"], r["match_basis"] = r["hand"], "hand"
        elif broad:
            r["matched_on"], r["match_basis"] = broad, "broad"
        else:
            r["matched_on"], r["match_basis"] = [], "none"
        r["hubs"] = sorted(a for a in r["artefacts"] if named[a] >= HUB_ROWS)
        del r["hand"]
    return rows


def _raw_rows(text: str) -> List[dict]:
    rows, in_tab, tab_no, date = [], False, 0, MAP_DATE
    for i, ln in enumerate(text.split("\n"), 1):
        m = DATED.match(ln)
        if m:
            date = m.group(1)
        if ln.startswith(HEADER):
            in_tab, tab_no = True, tab_no + 1
            continue
        if in_tab and ln.startswith("|---"):
            continue
        if in_tab and ln.startswith("|"):
            q = re.sub(r"\*\*", "", ln.strip().strip("|").split("|", 1)[0].strip())
            arts = artefacts_of(ln)
            hand = next((v for k, v in HAND_TERMS.items() if q.startswith(k)), [])
            rows.append({"line": i, "table": tab_no, "date": date, "question": q,
                         "artefacts": arts, "hand": list(hand),
                         "vital": any(v in arts for v in VITAL)})
            continue
        in_tab = False
    return rows


def _tool_texts(rec: dict):
    msg = rec.get("message") or {}
    content = msg.get("content")
    if not isinstance(content, list):
        return
    for c in content:
        if isinstance(c, dict) and c.get("type") == "tool_use":
            name = c.get("name") or ""
            text = json.dumps(c.get("input") or {}, ensure_ascii=False)
            # JSON escapes a backslash as two; read every path separator as "/".
            yield name, text.replace("\\\\", "/").replace("\\", "/")


def scan(folder: str, rows: List[dict]) -> dict:
    files = sorted(glob.glob(os.path.join(folder, "*.jsonl"))
                   + glob.glob(os.path.join(folder, "*", "subagents", "*.jsonl")))
    uses = collections.defaultdict(lambda: collections.defaultdict(set))   # row -> day -> sessions
    edits = collections.defaultdict(set)
    active = collections.defaultdict(set)          # day -> sessions with a counted call
    entry: Dict[str, str] = {}
    first_day = last_day = None
    terms = {r["line"]: r["matched_on"] for r in rows}
    unreadable = 0
    for path in files:
        parent = os.path.basename(os.path.dirname(os.path.dirname(path))) \
            if os.path.basename(os.path.dirname(path)) == "subagents" else \
            os.path.splitext(os.path.basename(path))[0]
        try:
            fh = open(path, encoding="utf-8", errors="replace")
        except OSError:
            unreadable += 1
            continue
        with fh:
            for raw in fh:
                if '"tool_use"' not in raw:
                    if parent not in entry and '"entrypoint"' in raw:
                        m = re.search(r'"entrypoint":"([^"]*)"', raw)
                        if m:
                            entry[parent] = m.group(1)
                    continue
                try:
                    rec = json.loads(raw)
                except ValueError:
                    unreadable += 1
                    continue
                if parent not in entry and rec.get("entrypoint"):
                    entry[parent] = rec["entrypoint"]
                day = str(rec.get("timestamp") or "")[:10]
                if len(day) != 10:
                    continue
                for name, text in _tool_texts(rec):
                    if name not in USE_TOOLS and name not in EDIT_TOOLS:
                        continue
                    if name in USE_TOOLS:
                        active[day].add(parent)
                        first_day = min(first_day or day, day)
                        last_day = max(last_day or day, day)
                    for line, ts in terms.items():
                        if any(t in text for t in ts):
                            if name in USE_TOOLS:
                                uses[line][day].add(parent)
                            else:
                                edits[line].add(parent)
    return {"files": len(files), "unreadable_records": unreadable, "uses": uses,
            "edits": edits, "active": active, "entry": entry,
            "first_day": first_day, "last_day": last_day}


def tier(rows: List[dict], s: dict, *, interactive_only: bool) -> List[dict]:
    keep = (lambda sess: s["entry"].get(sess) == INTERACTIVE) if interactive_only \
        else (lambda sess: True)
    out = []
    for r in rows:
        act = sorted(d for d, ss in s["active"].items()
                     if d >= r["date"] and any(keep(x) for x in ss))
        used_days, sessions = [], set()
        for d, ss in s["uses"].get(r["line"], {}).items():
            ss = {x for x in ss if keep(x)}
            if d >= r["date"] and ss:
                used_days.append(d)
                sessions |= ss
        share = (len(used_days) / len(act)) if act else None
        t = ("UNMEASURABLE" if r["match_basis"] == "none"
             else "OFTEN" if share is not None and share >= OFTEN_SHARE
             else "SOMETIMES" if used_days else "NEVER")
        out.append({"line": r["line"], "date": r["date"], "question": r["question"],
                    "matched_on": r["matched_on"], "match_basis": r["match_basis"],
                    "hubs": r["hubs"],
                    "vital": r["vital"], "active_days": len(act), "used_days": len(used_days),
                    "sessions": len(sessions), "share": (round(share, 4) if share is not None else None),
                    "edit_sessions": len({x for x in s["edits"].get(r["line"], ()) if keep(x)}),
                    "tier": t, "stays_in_core": t == "OFTEN" or r["vital"]})
    return out


#: Measure 2 (research note section 7), pre-registered before its run.
WINDOW_ACTIVE_DAYS = 28
OFTEN_DAYS = 7


def tier2(rows: List[dict], s: dict) -> List[dict]:
    """Lookups by sessions that never edited the row's artefacts, on the last
    `WINDOW_ACTIVE_DAYS` active days, counted as distinct days."""
    window = sorted(s["active"])[-WINDOW_ACTIVE_DAYS:]
    out = []
    for r in rows:
        builders = s["edits"].get(r["line"], set())
        days, sessions = [], set()
        for d in window:
            if d < r["date"]:
                continue
            ss = s["uses"].get(r["line"], {}).get(d, set()) - builders
            if ss:
                days.append(d)
                sessions |= ss
        t = ("UNMEASURABLE" if r["match_basis"] == "none"
             else "OFTEN-2" if len(days) >= OFTEN_DAYS
             else "SOMETIMES-2" if days else "NEVER-2")
        out.append({"line": r["line"], "question": r["question"], "tier": t,
                    "lookup_days": len(days), "lookup_sessions": len(sessions),
                    "builder_sessions": len(builders), "vital": r["vital"],
                    "stays_in_core": t == "OFTEN-2" or r["vital"]})
    return out, (window[0] if window else None, window[-1] if window else None)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--claude-md", required=True)
    ap.add_argument("--transcripts", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows = pointer_rows(open(a.claude_md, encoding="utf-8").read())
    s = scan(a.transcripts, rows)
    result = {
        "rule": "research/R-F164-pointer-use.md sections 2-3",
        "often_share": OFTEN_SHARE, "hub_rows": HUB_ROWS, "pointer_rows": len(rows),
        "tables": max((r["table"] for r in rows), default=0),
        "transcript_files": s["files"], "unreadable_records": s["unreadable_records"],
        "sessions": len(s["entry"]),
        "interactive_sessions": sum(1 for v in s["entry"].values() if v == INTERACTIVE),
        "entrypoints": dict(collections.Counter(s["entry"].values())),
        "window": [s["first_day"], s["last_day"]], "active_days": len(s["active"]),
        "all_sessions": tier(rows, s, interactive_only=False),
        "interactive": tier(rows, s, interactive_only=True),
    }
    result["measure2"], result["measure2_window"] = tier2(rows, s)
    result["measure2_rule"] = {"window_active_days": WINDOW_ACTIVE_DAYS,
                               "often_days": OFTEN_DAYS}
    # Through the record writer: a record under artifacts/ is never written
    # over with different text; anywhere else it is written as asked.
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(result, indent=1, sort_keys=True), a.out)
    for k in ("all_sessions", "interactive", "measure2"):
        c = collections.Counter(x["tier"] for x in result[k])
        print(k, dict(c), "stay:", sum(1 for x in result[k] if x["stays_in_core"]))
    print("rows", len(rows), "files", s["files"], "window", result["window"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
