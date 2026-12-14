"""CL-1223 (F257): what the close route's finished runs say, read from the live record.

Read-only. Measures, over `finished` events in data/governance/close_queue.jsonl
dated on or after --since:
  * outcomes (CLOSED, NOT_CLOSED, DIED, REFUSED ...);
  * for NOT_CLOSED: which checks failed (BAD T / G / R / B / other);
  * for NOT_CLOSED: the cause label set, and whether ANY red is OWN;
  * the counterfactual "would it have closed if only OWN reds counted":
    NOT_CLOSED whose only BAD line is T and whose causes carry no OWN label
    (a T red with no cause record is NOT counted as cleared: unknown stays unknown);
  * submit-to-finish lag (days) for finished runs.

Usage: py -3.14 research/measure_cl1223_close_yield.py [--since 2026-11-25] [--record PATH]
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
from datetime import datetime
from pathlib import Path

LIVE = Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/governance/close_queue.jsonl")


def _t(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def bad_checks(lines):
    out = set()
    for ln in lines or []:
        s = ln.strip()
        if s.startswith("BAD "):
            k = s[4:].split()[0]
            if "NOT RUN" in s:
                continue
            out.add(k)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-11-25")
    ap.add_argument("--record", default=str(LIVE))
    a = ap.parse_args(argv)
    rows = [json.loads(l) for l in open(a.record, encoding="utf-8") if l.strip()]
    sub = {}
    for r in rows:
        if r.get("event") == "submitted" and r.get("id") and r["id"] not in sub:
            sub[r["id"]] = _t(r["t"])
    fin = [r for r in rows if r.get("event") == "finished" and r.get("t", "") >= a.since]
    print(f"record {a.record}: {len(rows)} rows; finished since {a.since}: {len(fin)}")
    print("outcomes:", dict(collections.Counter(r.get("outcome") for r in fin)))
    nc = [r for r in fin if r.get("outcome") == "NOT_CLOSED"]
    checks = collections.Counter(",".join(sorted(bad_checks(r.get("lines")))) or "(none)" for r in nc)
    print(f"NOT_CLOSED n={len(nc)}; failing-check sets:", dict(checks))
    labsets = collections.Counter(
        "+".join(sorted({c.get("label") for c in r.get("causes") or []})) or "(no causes)" for r in nc)
    print("NOT_CLOSED cause label sets:", dict(labsets))
    own = sum(1 for r in nc if any(c.get("label") == "OWN" for c in r.get("causes") or []))
    print(f"NOT_CLOSED naming an OWN red: {own} of {len(nc)}")
    t_only_no_own = [r for r in nc if bad_checks(r.get("lines")) == {"T"} and (r.get("causes") or [])
                     and not any(c.get("label") == "OWN" for c in r["causes"])]
    print(f"NOT_CLOSED whose ONLY failing check is T and whose located causes carry no OWN: "
          f"{len(t_only_no_own)} of {len(nc)}  (an upper bound on what an OWN-only T would clear; "
          f"G was NOT RUN on these and could still fail)")
    lag = [(_t(r["t"]) - sub[r["id"]]).total_seconds() / 86400 for r in fin if r.get("id") in sub]
    if lag:
        lag.sort()
        print(f"submit-to-finish days n={len(lag)}: median {statistics.median(lag):.1f}, "
              f"p90 {lag[int(0.9 * (len(lag) - 1))]:.1f}, max {lag[-1]:.1f}")
    open_ids = {r["id"] for r in rows if r.get("event") == "submitted"} - {
        r["id"] for r in rows if r.get("event") in ("finished", "canceled")}
    print(f"submitted with no finished/canceled event: {len(open_ids)}")
    return 0



def excuse_reading(record=str(LIVE), since="2026-11-25"):
    """Per NOT_CLOSED T line: each unowned red, and the excuse refusal the close printed for it, if any.
    Returns Counter of reason codes per red ('(no row named)' when the close printed no refusal for it)."""
    import re
    rows = [json.loads(l) for l in open(record, encoding="utf-8") if l.strip()]
    fin = [r for r in rows if r.get("event") == "finished" and r.get("t", "") >= since
           and r.get("outcome") == "NOT_CLOSED"]
    reasons, reds_seen, per_close = collections.Counter(), collections.Counter(), []
    for r in fin:
        t = next((l for l in r.get("lines") or [] if l.strip().startswith("BAD T")), None)
        if not t or "failing test(s)" not in t:
            continue
        body, _, ref = t.partition("; excuse REFUSED - ")
        reds = re.findall(r"(tests/[^\s\[;]+(?:\[[^\]]*\])?) \[(?:red|read)", body)
        refused = {}
        for part in ref.split("; "):
            node, sep, why = part.rpartition(": ")
            if sep and node.startswith("tests/"):
                refused[node.strip()] = why.strip()
        for n in reds:
            reds_seen[n] += 1
            why = refused.get(n)
            code = why.split()[-1] if why else "(no row named)"
            reasons[code] += 1
        per_close.append((r["id"], len(reds)))
    return reasons, reds_seen, per_close


if __name__ == "__main__":
    raise SystemExit(main())
