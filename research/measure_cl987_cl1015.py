"""Read-only measurement for F233 / CL-987 and CL-1015 over the close record (the queue's close_runs outputs).

M1 (CL-987): every gate line the close attributed FOLD, parsed from its "(FOLD: c1 P->C, c2 P->C, ...)" note in
first-parent order. A turn is a pair reading not-failing at the parent and failing at the commit. The turn is
UNPERSISTED when a LATER pair reads GREEN at its parent or at its commit: that later state contains the turning
commit and passed. Counts: FOLD lines, lines whose every turn is unpersisted (the CL-987 shape), and lines with no
later pair at all, where nothing in the record can test persistence.

M2 (CL-1015): every test cause labelled "an earlier close's turn, re-proved here" (a hint), with its probes, and
the gap in states between the hint and the head. The hint path probes nothing between them.

Usage: py -3.14 research/measure_cl987_cl1015.py [CLOSE_RUNS_DIR]
Default dir: the live tree's close_runs under its data/governance (read only; nothing is written).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DEFAULT = Path("C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/governance/close_runs")
FAILING = {"RED", "TIMEOUT", "ERROR"}
FOLD_NOTE = re.compile(r"(scripts/mc_[\w]+\.py): [^;]*?\(FOLD: ([^)]*)\)")
PAIR = re.compile(r"([0-9a-f]{8}) (\w+)->(\w+)")


def m1(text: str):
    out = []
    for g, note in FOLD_NOTE.findall(text):
        pairs = PAIR.findall(note)
        turns = [i for i, (_, p, c) in enumerate(pairs) if p not in FAILING and p != "ABSENT" and c in FAILING
                 or (p == "ABSENT" and c in FAILING)]
        if not turns:
            continue
        unpersisted = []
        for i in turns:
            later = pairs[i + 1:]
            green_after = [s for s, p, c in later if p == "GREEN" or c == "GREEN"]
            unpersisted.append((pairs[i][0], bool(later), green_after))
        out.append({"gate": g, "pairs": len(pairs), "turns": unpersisted})
    return out


def m2(text: str):
    out = []
    for ln in text.splitlines():
        if ln.startswith("RED CAUSE ") and "re-proved here" in ln:
            try:
                c = json.loads(ln[len("RED CAUSE "):])
            except ValueError:
                continue
            pr = c.get("probes") or []
            states = [int(p.split(":")[0]) for p in pr if p.split(":")[0].isdigit()]
            head = states[0] if states else None
            hint = max((s for s in states if s != head), default=None)
            out.append({"red": c.get("red"), "commit": (c.get("commit") or "")[:10], "probes": pr,
                        "head": head, "hint": hint, "gap": (head - hint) if head is not None and hint else None})
    return out


def main(argv):
    d = Path(argv[1]) if len(argv) > 1 else DEFAULT
    files = sorted(d.glob("*.txt"))
    fold, hints, seen = [], [], set()
    for f in files:
        t = f.read_text(encoding="utf-8", errors="replace")
        for r in m1(t):
            key = (f.name.split("-run")[0], r["gate"])
            if key in seen:
                continue
            seen.add(key)
            fold.append({"close": f.name, **r})
        for r in m2(t):
            hints.append({"close": f.name, **r})
    every_unp = [r for r in fold if all(t[2] for t in r["turns"])]
    untestable = [r for r in fold if all(not t[1] for t in r["turns"])]
    print(f"files read: {len(files)}")
    print(f"M1 FOLD gate lines with a turn (one per close and gate): {len(fold)}")
    print(f"   every turn UNPERSISTED (a later pair state reads GREEN): {len(every_unp)}")
    for r in every_unp:
        print(f"     {r['close']}  {r['gate']}  turns {[(t[0], t[2]) for t in r['turns']]}")
    print(f"   no later pair to test persistence: {len(untestable)}")
    print(f"   persisted (later pairs all failing): {len(fold) - len(every_unp) - len(untestable)}")
    print(f"M2 hinted test causes: {len(hints)}")
    for h in hints:
        print(f"     {h['close']}  {h['red']}  hint {h['hint']} head {h['head']} gap {h['gap']}  probes {h['probes']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
