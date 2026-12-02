"""CL-1035 own measurement (F160, session A5): on the LIVE assignment board, every release followed by a
DISPATCHER hand of the same cluster. For each: did the record move between the release and the re-hand (a
`ruled`, `unpooled`, `row_added`, `row_moved` event on the cluster, or a change in its rows), and how did the
re-hand end (released again with no close submitted, i.e. a bounce; or a close / still open)? Read-only.

    py -3.14 research/measure_cl1035_rehands.py [--since 2026-11-01]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from adaptive_apex.governance import assignments as AS  # noqa: E402

MOVES = ("ruled", "unpooled", "row_added", "row_moved")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-11-01")
    a = ap.parse_args(argv)
    ev = AS._rows(AS.ledger_path())
    by = {}
    for i, e in enumerate(ev):
        if e.get("cluster"):
            by.setdefault(e["cluster"], []).append((i, e))
    out = []
    for k, seq in by.items():
        for j, (i, e) in enumerate(seq):
            if not (e.get("event") == "closed" and AS.is_release(e) and str(e.get("on", "")) >= a.since):
                continue
            nxt = next(((jj, x) for jj, (_, x) in enumerate(seq[j + 1:], j + 1)
                        if x.get("event") == "handed"), None)
            if nxt is None:
                continue
            jj, h = nxt
            if not str(h.get("by", "")).startswith("dispatcher"):
                continue
            between = [x.get("event") for _, x in seq[j + 1:jj] if x.get("event") in MOVES]
            rows_rel = sorted(e.get("rows") or [])
            rows_hand = sorted(h.get("rows") or [])
            after = next((x for _, x in seq[jj + 1:] if x.get("event") in ("closed", "pooled")), None)
            ended = ("OPEN" if after is None else "pooled" if after.get("event") == "pooled"
                     else "released" if AS.is_release(after) else "closed")
            out.append({"cluster": k, "released_on": e.get("on"), "rehand_to": h.get("session"),
                        "rehand_by": h.get("by"), "moved_between": between,
                        "rows_at_hand": rows_hand, "release_why": str(e.get("why", ""))[:160],
                        "rehand_ended": ended})
    moved = [r for r in out if r["moved_between"]]
    bounced = [r for r in out if r["rehand_ended"] in ("released", "pooled")]
    still = [r for r in out if not r["moved_between"]]
    print(json.dumps({"since": a.since, "dispatcher_rehands_after_release": len(out),
                      "with_record_move_between": len(moved),
                      "no_record_move_between": len(still),
                      "no_move_and_bounced": sum(1 for r in still if r["rehand_ended"] in ("released", "pooled")),
                      "no_move_and_not_bounced": [r["cluster"] + " -> " + r["rehand_ended"] for r in still
                                                  if r["rehand_ended"] not in ("released", "pooled")],
                      "moved_and_bounced": [r["cluster"] for r in moved if r in bounced],
                      "rows": out}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
