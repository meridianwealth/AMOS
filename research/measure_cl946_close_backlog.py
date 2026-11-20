"""Measure the close queue's backlog and what its runs spend (F257 / CL-946). Read-only.

Reads the live close-queue record (`data/governance/close_queue.jsonl` under the live root) and prints:
  1. arrivals, finishes and the open depth per day;
  2. per finished run: its slot-hours, its outcome and its red causes' labels;
  3. the slot-hours spent on runs whose every red is someone else's (PEER, ENV or UNKNOWN), against runs with
     an OWN red and runs that CLOSED;
  4. how often the same red test recurs across runs at the same pinned head (the shared-red share).

Writes nothing. Run: py -3.14 research/measure_cl946_close_backlog.py [--since 2026-11-10] [--json]
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.governance.close_queue import RECORD_REL  # noqa: E402


def _live_root() -> Path:
    from adaptive_apex.governance.live_root import live_root  # the one resolver of the live tree
    return Path(live_root())


def _t(s: str) -> dt.datetime:
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def _head(lines) -> str:
    for ln in lines or []:
        if "HEAD " in ln:
            return ln.split("HEAD ", 1)[1].split(")", 1)[0]
    return "?"


def measure(rows, since: str):
    sub, can, fin_ev, started = {}, {}, [], collections.defaultdict(list)
    for r in rows:
        e, i = r.get("event"), r.get("id")
        if e == "submitted":
            sub[i] = r
        elif e == "canceled":
            can[i] = r
        elif e == "finished":
            fin_ev.append(r)
        elif e == "started":
            started[i].append(r)
    done = {f["id"] for f in fin_ev if f.get("outcome") != "DIED"} | {
        f["id"] for f in fin_ev if f.get("outcome") == "DIED"
        and sum(1 for g in fin_ev if g["id"] == f["id"] and g.get("outcome") == "DIED") >= 3}
    out = {"days": {}, "runs": [], "totals": {}}
    days = sorted({r["t"][:10] for r in rows if r.get("t", "") >= since})
    for d in days:
        end = d + "T23:59:59Z"
        opened = [i for i, s in sub.items() if s["t"] <= end
                  and not any(f["id"] == i and f["t"] <= end and f.get("outcome") != "DIED" for f in fin_ev)
                  and not (i in can and can[i]["t"] <= end)]
        out["days"][d] = {
            "arrivals": sum(1 for s in sub.values() if s["t"][:10] == d),
            "finish_events": sum(1 for f in fin_ev if f["t"][:10] == d),
            "canceled": sum(1 for c in can.values() if c["t"][:10] == d),
            "open_at_end": len(opened)}
    for f in fin_ev:
        if f["t"] < since:
            continue
        st = [s for s in started[f["id"]] if s["t"] <= f["t"]]
        hours = round((_t(f["t"]) - _t(st[-1]["t"])).total_seconds() / 3600, 2) if st else None
        labels = sorted({c.get("label") for c in f.get("causes") or []})
        reds = sorted({(c.get("red") or "").split(" ")[0] for c in f.get("causes") or [] if c.get("red")})
        out["runs"].append({"id": f["id"], "finished": f["t"], "outcome": f.get("outcome"), "hours": hours,
                            "labels": labels, "head": _head(f.get("lines")), "reds": reds})
    groups = collections.defaultdict(float)
    for r in out["runs"]:
        h = r["hours"] or 0.0
        if r["outcome"] == "CLOSED":
            groups["CLOSED"] += h
        elif r["outcome"] == "DIED":
            groups["DIED"] += h
        elif "OWN" in r["labels"]:
            groups["NOT_CLOSED with an OWN red"] += h
        elif r["labels"]:
            groups["NOT_CLOSED, every red someone else's"] += h
        else:
            groups["NOT_CLOSED, no cause recorded"] += h
    out["totals"]["slot_hours_by_kind"] = {k: round(v, 1) for k, v in sorted(groups.items())}
    out["totals"]["runs_by_kind"] = dict(collections.Counter(
        "CLOSED" if r["outcome"] == "CLOSED" else "DIED" if r["outcome"] == "DIED"
        else "OWN" if "OWN" in r["labels"] else "OTHERS" if r["labels"] else "NONE" for r in out["runs"]))
    per_head = collections.defaultdict(collections.Counter)
    for r in out["runs"]:
        for t in r["reds"]:
            per_head[r["head"]][t] += 1
    shared = {h: {t: n for t, n in c.items() if n > 1} for h, c in per_head.items()}
    out["totals"]["red_tests_recurring_at_one_head"] = {h: v for h, v in shared.items() if v}
    hrs = [r["hours"] for r in out["runs"] if r["hours"] is not None and r["outcome"] != "DIED"]
    out["totals"]["run_hours_median"] = round(statistics.median(hrs), 2) if hrs else None
    op = [i for i in sub if i not in can and not any(f["id"] == i and f.get("outcome") != "DIED" for f in fin_ev)]
    out["totals"]["open_now"] = len(op)
    out["totals"]["open_now_by_submit_day"] = dict(sorted(collections.Counter(sub[i]["t"][:10] for i in op).items()))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-11-10")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    path = _live_root() / RECORD_REL
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    m = measure(rows, a.since)
    m["source"] = {"record": str(path), "rows": len(rows), "newest": rows[-1].get("t")}
    if a.json:
        print(json.dumps(m, indent=1))
        return 0
    print("SOURCE", m["source"])
    print("DAY        arrive finish cancel open_at_end")
    for d, v in m["days"].items():
        print(f"{d}  {v['arrivals']:6} {v['finish_events']:6} {v['canceled']:6} {v['open_at_end']:11}")
    for k, v in m["totals"].items():
        print(k, json.dumps(v))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
