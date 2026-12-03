r"""CL-1045 / F273 — measurement for research/R-CL1045-ruled-not-applied.md (print-only, writes nothing).

    py -3.14 research/measure_cl1045_census.py            # the census, as text
    py -3.14 research/measure_cl1045_census.py --json     # the same, as JSON

THREE LEGS, each a reading of a store this tree already keeps:

  A. HELD SWITCHES. Every module-level UPPER constant in adaptive_apex/, scripts/ and tools/ whose value is None
     or False and whose comment block (the 10 lines above it) cites a ruling id. Each cited id is looked up in
     the ledger (leg B's reading). A switch whose comment says it is HELD (held / HELD / "his yes" / "turns on"
     / "is set to this addendum") and whose cited ruling is on the ledger as RULED or RATIFIED is the row's
     shape: ruled, still held.
  B. RULED RULING IDS. Addenda 500 on: an id is ruled where it appears in a RULINGS segment that
     `ruling_record.is_ruled_segment` reads as ruled, or in a numbered item of an addendum whose heading says
     RATIFIED or RULED by Hussain. An id named in a "Not ruled" / "not ruled" segment of the same addendum is
     dropped from that addendum's reading.
  C. FOLLOW-UP COMMITS. For each ruled id, the commits on this tree's history whose message cites the id and
     whose commit day is on or after the ruling's day (the addendum heading's own date). Zero is a CANDIDATE,
     never a finding: a ruling ratified "as built" owes nothing, and the session reads each candidate by hand
     (the note's audit table).

No clock: the ledger's own dates are the dates. No randomness.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
from typing import Dict, List, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.governance import ruling_record as RR  # noqa: E402

ROOTS = ("adaptive_apex", "scripts", "tools")
RID = re.compile(r"\bR-(?:CL-?\d+|F\d+[a-z]?|[A-Z]{2,}\d*(?:-[A-Z0-9]+)*)-\d+\b")
HELD_WORD = re.compile(r"\bHELD\b|\bheld\b|his yes|turns? on|is set to (?:this|the) addendum|live act|"
                       r"On his yes|until Hussain", re.I)
HEAD_RULED = re.compile(r"\b(RATIFIED|RULED)\b[^\n]{0,80}\bby Hussain\b|\bby Hussain\b[^\n]{0,40}\b(RATIFIED|RULED)\b")
ITEM = re.compile(r"(?m)^\s*\d+\.\s+(.*)$")
NOT_RULED = re.compile(r"\bnot\s+ruled\b|\bNOT\s+ruled\b|\bare not ruled\b|\bis not ruled\b", re.I)
DATE = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")


def held_switches() -> List[dict]:
    out = []
    for r in ROOTS:
        for dp, dn, fn in os.walk(os.path.join(ROOT, r)):
            dn[:] = [d for d in dn if d != "__pycache__"]
            for f in fn:
                if not f.endswith(".py"):
                    continue
                p = os.path.join(dp, f)
                try:
                    src = open(p, encoding="utf-8").read()
                    tree = ast.parse(src)
                except (OSError, SyntaxError, UnicodeDecodeError):
                    continue
                lines = src.splitlines()
                for node in tree.body:
                    tgt = val = None
                    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                        tgt, val = node.targets[0].id, node.value
                    elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
                        tgt, val = node.target.id, node.value
                    if not tgt or not tgt.lstrip("_").isupper():
                        continue
                    if not (isinstance(val, ast.Constant) and (val.value is None or val.value is False)):
                        continue
                    ctx = "\n".join(lines[max(0, node.lineno - 11):node.lineno - 1])
                    ids = sorted(set(RID.findall(ctx)))
                    if not ids:
                        continue
                    out.append({"path": os.path.relpath(p, ROOT).replace("\\", "/"), "line": node.lineno,
                                "name": tgt, "value": repr(val.value), "ids": ids,
                                "says_held": bool(HELD_WORD.search(ctx))})
    return out


def _segments_ruled(block: str) -> List[str]:
    segs = []
    for line in block.splitlines():
        if line.startswith("RULINGS"):
            for s in RR.split_top(RR.rulings_body(line)):
                if RR.is_ruled_segment(s):
                    segs.append(s)
    return segs


def ruled_ids(ledger_text: str, start: int = 500) -> Dict[str, dict]:
    """id -> the NEWEST addendum that rules it, with that addendum's date and the text that ruled it."""
    out: Dict[str, dict] = {}
    for m in RR._ADDENDUM.finditer(ledger_text):
        n = int(m.group(1))
        if n < start:
            continue
        block = RR._STRUCK.sub("", m.group(0))
        head = block.splitlines()[0]
        dates = DATE.findall(head)
        day = dates[-1] if dates else ""
        excluded = set()
        for s in re.split(r"(?<=[.;])\s+", block):
            if NOT_RULED.search(s):
                excluded |= set(RID.findall(s))
        found: Dict[str, str] = {}
        for s in _segments_ruled(block):
            for rid in RID.findall(s):
                found.setdefault(rid, s)
        if HEAD_RULED.search(head):
            for it in ITEM.findall(block):
                for rid in RID.findall(it[:200]):
                    found.setdefault(rid, it)
        for rid, s in found.items():
            if rid in excluded and not re.search(re.escape(rid) + r"[^;.]{0,120}\b(RATIFIED|RULED)\b", s):
                continue
            out[rid] = {"addendum": n, "day": day, "text": " ".join(s.split())[:300]}
    return out


def commit_index() -> List[Tuple[str, str, str]]:
    raw = subprocess.run(["git", "log", "--format=%x00%h%x01%cs%x01%B"], cwd=ROOT, capture_output=True,
                         check=True).stdout.decode("utf-8", "replace")
    out = []
    for rec in raw.split("\x00")[1:]:
        parts = rec.split("\x01", 2)
        if len(parts) == 3:
            out.append((parts[0], parts[1], parts[2]))
    return out


def follow_ups(rid: str, day: str, commits) -> List[str]:
    pat = re.compile(r"(?<![\w-])" + re.escape(rid) + r"(?![\w-]|-\d)")
    return [h for h, d, body in commits if d >= day and pat.search(body)
            and not re.match(r"\s*Ledger addendum \d+ \(session amos-assistant\)", body)]


def census() -> dict:
    ledger = open(os.path.join(ROOT, "MILESTONE_LEDGER.md"), encoding="utf-8", errors="replace").read()
    ruled = ruled_ids(ledger)
    switches = held_switches()
    for s in switches:
        s["ruled"] = {i: ruled[i] for i in s["ids"] if i in ruled}
        s["shape"] = ("RULED_STILL_HELD" if s["says_held"] and s["ruled"] else
                      "HELD_NOT_RULED" if s["says_held"] else "RULED_VALUE_OR_UNHELD")
    commits = commit_index()
    rulings = []
    for rid, r in sorted(ruled.items(), key=lambda kv: (kv[1]["addendum"], kv[0])):
        ups = follow_ups(rid, r["day"], commits) if r["day"] else []
        rulings.append({"id": rid, **r, "follow_up_commits": ups[:6], "n_follow_up": len(ups)})
    return {"switches": switches, "rulings": rulings}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    c = census()
    if a.json:
        print(json.dumps(c, indent=1))
        return 0
    print(f"A. HELD SWITCHES citing a ruling id: {len(c['switches'])}")
    for s in c["switches"]:
        print(f"  {s['shape']:<22} {s['path']}:{s['line']} {s['name']}={s['value']} ids={s['ids']} "
              f"ruled_at={[v['addendum'] for v in s['ruled'].values()]}")
    rs = c["rulings"]
    print(f"\nB. RULED RULING IDS (addenda 500 on): {len(rs)}; with no follow-up commit on or after the ruling day: "
          f"{sum(1 for r in rs if r['n_follow_up'] == 0)}")
    for r in rs:
        if r["n_follow_up"] == 0:
            print(f"  {r['id']:<14} add. {r['addendum']} ({r['day']}) | {r['text'][:170]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
