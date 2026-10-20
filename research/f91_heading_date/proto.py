"""F91 close-only gap (session prod-49, 2026-10-20): an addendum heading the
verifier cannot date is read as IN RANGE, so an old undated addendum can stand
in for a cluster's own (it picked 610 for F21, strictly read).

Measures, on the live ledger and the live assignments ledger, the closing
addendum `handoff_check.closing_addendum` picks today against a prototype that
dates every heading:
  1. the LATEST ISO date anywhere in the heading (the shipped regex reads only
     a bare "(YYYY-MM-DD)" at the end, and misses "(Hussain, 2026-09-09)" and
     "(...; 2026-10-20)");
  2. else the author date of the commit that first ADDED the heading line
     (`git log -S`), so a committed heading is dated by its own landing;
  3. else - not yet committed - IN RANGE, because it is new by construction.
Rule 3 is the answer to prod-18's objection: dating from neighbours would drop
a new undated addendum; dating from git never can.

Run from the repo root: py -3.14 research/f91_heading_date/proto.py
Writes nothing. Prints per assigned cluster: hand date, shipped pick,
prototype pick, and every undated heading the shipped rule took in range.
"""
from __future__ import annotations

import functools
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from adaptive_apex.governance import assignments as AS          # noqa: E402
from adaptive_apex.governance import handoff_check as HC        # noqa: E402

ISO = re.compile(r"(20\d\d-\d\d-\d\d)")


@functools.lru_cache(maxsize=None)
def landed(n: int) -> str:
    """Author date of the first commit that ADDED this heading line, or ''."""
    r = subprocess.run(["git", "log", "--reverse", "--format=%ad", "--date=short",
                        "-S", f"## Addendum {n} ", "--", "MILESTONE_LEDGER.md"],
                       cwd=str(REPO), capture_output=True, text=True)
    lines = [l for l in r.stdout.split("\n") if l.strip()]
    return lines[0].strip() if lines else ""


def heading_date(n: int, heading: str) -> tuple:
    ds = ISO.findall(heading)
    if ds:
        return max(ds), "heading"
    d = landed(n)
    return (d, "git") if d else ("", "uncommitted")


def raw_blocks(ledger: str):
    hs = list(HC._HEADING.finditer(ledger))
    out = []
    for i, m in enumerate(hs):
        end = hs[i + 1].start() if i + 1 < len(hs) else len(ledger)
        out.append((int(m.group(1)), m.group(2), ledger[m.start():end]))
    return out


def pick_proto(ledger: str, cluster: str, since: str):
    """The shipped order (heading first, then body), every candidate DATED.
    Dating is lazy: only a block that heads or mentions the cluster is dated."""
    key_rx = re.compile(rf"(?<![A-Za-z0-9-]){re.escape(cluster)}(?![A-Za-z0-9-])")
    by_head = by_body = None
    for n, head, text in raw_blocks(ledger):
        heads = HC._heads_cluster(text, cluster)
        if not heads and not key_rx.search(text):
            continue
        d, how = heading_date(n, head)
        if d and d < since:
            continue
        if heads:
            by_head = (n, d, how)
        else:
            by_body = (n, d, how)
    return by_head or by_body


def main() -> int:
    ledger = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    shipped_undated = {n for n, d, _ in HC.addendum_blocks(ledger) if not d}
    rows = []
    for cluster, hist in sorted(AS.load().items()):
        a = hist[-1]
        old = HC.closing_addendum(ledger, cluster, a.handed_on)
        new = pick_proto(ledger, cluster, a.handed_on)
        rows.append({"cluster": cluster, "handed_on": a.handed_on, "state": a.state,
                     "shipped": old[0] if old else None,
                     "shipped_undated": bool(old and old[0] in shipped_undated),
                     "proto": new[0] if new else None,
                     "proto_dated_by": new[2] if new else None,
                     "proto_date": new[1] if new else None})
    moved = [r for r in rows if r["shipped"] != r["proto"]]
    how = {}
    for n, head, _ in raw_blocks(ledger):
        k = "heading" if ISO.search(head) else "no ISO date in heading"
        how[k] = how.get(k, 0) + 1
    print(json.dumps({"assignments": len(rows), "picks_moved": moved,
                      "headings_dated_by": how,
                      "unchanged": [r["cluster"] for r in rows if r["shipped"] == r["proto"]]},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
