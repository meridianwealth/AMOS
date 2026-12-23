"""STANDING DRAFTS — draft, for amos-assistant to log, each standing red that no row owns (F74 / CL-1457).

    py -3.14 tools/standing_drafts.py run --live <tree> --on 2026-12-15T09:00:00Z            # write and list
    py -3.14 tools/standing_drafts.py run --live <tree> --on 2026-12-15T09:00:00Z --dry-run  # list only

Reads, read-only, the newest failed promotion (`data/governance/promotion_acts.jsonl`), the close record
(`data/governance/close_queue.jsonl`) and the live register's OPEN rows. Routes the promotion's failing nodes
through `red_routing` and drafts each standing UNOWNED red (`governance/standing_drafts.select`).

Writes, in the live tree: new events appended to `data/governance/standing_drafts.jsonl` (DRAFTED or WITHDRAWN,
never a rewrite), and each currently DRAFTED node's door JSON at `data/governance/standing_drafts/<slug>.json`,
rewritten in place. Prints one line per draft with the door command that logs it.

It LOGS NOTHING and excuses nothing. The logger is amos-assistant, never a closer (R-F91-7, RATIFIED), and it picks
the owner. `--on` is the run's time, passed in rather than read from the clock (S8).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import jsonl_rows as JR                        # noqa: E402
from adaptive_apex.governance import red_routing as RR                       # noqa: E402
from adaptive_apex.governance import standing_drafts as SD                   # noqa: E402

EVENTS_REL = Path("data/governance/standing_drafts.jsonl")
DRAFTS_REL = Path("data/governance/standing_drafts")


def slug(node: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", SD.norm(node))[:150]


def failed_promotions(live: Path) -> list:
    p = live / "data/governance/promotion_acts.jsonl"
    if not p.exists():
        return []
    return [(r.get("event") or {}) for r in JR.rows(p, strict=False) if (r.get("event") or {}).get("new_failures")]


def close_reads(live: Path):
    """({node: UNKNOWN readings}, [(finished, {nodes read red})]) from the close record."""
    from adaptive_apex.governance import close_queue as CQ
    unknown, reads = {}, []
    path = live / CQ.RECORD_REL
    if not path.exists():
        return unknown, reads
    for j in CQ.fold(CQ.read(path)).values():
        red = set()
        for c in (j.causes or []):
            n = SD.norm(str(c.get("red") or ""))
            if not n:
                continue
            red.add(n)
            if c.get("label") == "UNKNOWN":
                unknown[n] = unknown.get(n, 0) + 1
        # F347 / CL-1463 (R-CL1463-1 W3, step 5): a red a close NAMED (older than the fold, or arrived after the
        # submit) is a close's reading of a red no row owns, counted as an UNKNOWN reading is
        for d in (getattr(j, "named", None) or []):
            n = SD.norm(str(d.get("red") or ""))
            if n:
                red.add(n)
                unknown[n] = unknown.get(n, 0) + 1
        if red and j.finished:
            reads.append((str(j.finished), red))
    return unknown, reads


def plan(live: Path, *, on: str, open_rows=None, source_of=None):
    """(new events, drafts) for one run. Pure apart from its reads."""
    fails = failed_promotions(live)
    events = JR.rows(live / EVENTS_REL, strict=False) if (live / EVENTS_REL).exists() else []
    if not fails:
        return [], [], events
    newest = fails[-1]
    if open_rows is None:
        from adaptive_apex.governance.id_registry import build_index
        open_rows = RR.open_rows_from_index(build_index())

    def _src(path):
        try:
            return (live / path).read_text(encoding="utf-8", errors="replace")[:4000]
        except OSError:
            return ""
    routes = RR.route(newest["new_failures"], newest.get("record") or {}, open_rows=open_rows,
                      source_of=source_of or _src,
                      failed_attempts=[e.get("new_failures") or [] for e in reversed(fails)])
    unknown, reads = close_reads(live)
    drafts = SD.select(routes, unknown, open_rows)
    drafted = {SD.norm(d.node) for d in drafts}
    cur = SD.current(events)
    since = {}
    for e in events:
        if e["state"] == SD.DRAFTED:
            since[e["node"]] = str(e["on"])
    seen = {SD.norm(n) for n in newest["new_failures"]}
    seen |= {n for n, st in cur.items() if st == SD.DRAFTED
             and any(fin > since.get(n, "") and n in red for fin, red in reads)}
    new = SD.advance(events, drafted, seen, on=on)
    return new, drafts, events


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--live", required=True)
    r.add_argument("--on", required=True, help="the run's time, ISO (S8: never read from the clock)")
    r.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    live = Path(a.live)
    new, drafts, events = plan(live, on=a.on)
    state = SD.current(list(events) + new)
    if not a.dry_run:
        from adaptive_apex.governance import locked_append as LA
        from adaptive_apex.runtime import durable_replace as DR
        (live / DRAFTS_REL).mkdir(parents=True, exist_ok=True)
        for e in new:
            LA.append_line(str(live / EVENTS_REL), json.dumps(e, sort_keys=True))    # one row; it adds the newline
        for d in drafts:
            if state.get(SD.norm(d.node)) == SD.DRAFTED:
                DR.write_text(str(live / DRAFTS_REL / f"{slug(d.node)}.json"),
                              json.dumps(SD.door_draft(d), indent=1, ensure_ascii=False) + "\n")
    print(f"STANDING DRAFTS (CL-1457) on {a.on}: {sum(1 for s in state.values() if s == SD.DRAFTED)} drafted, "
          f"{sum(1 for e in new if e['state'] == SD.DRAFTED)} new, "
          f"{sum(1 for e in new if e['state'] == SD.WITHDRAWN)} withdrawn" + (" (dry run)" if a.dry_run else ""))
    for d in drafts:
        if state.get(SD.norm(d.node)) == SD.DRAFTED:
            print(f"  {SD.norm(d.node)} [{d.kind}, {d.age} night(s), {d.closes} close(s)]: "
                  f"py -3.14 tools/log_fault.py --draft {live / DRAFTS_REL / (slug(d.node) + '.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
