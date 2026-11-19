"""CL-878 measurement leg: what a close's red-cause localisation costs, from the close queue's own record.

    py -3.14 research/measure_cl878_close_localisation.py [--live ROOT] [--json] | --repeats

Reads (never writes) `data/governance/close_queue.jsonl` and `data/governance/close_runs/*-runN.txt` under the live
root. For every finished run: its wall time (started -> finished rows), outcome, the number of reds it localised and
their window sizes (the "red cause: locating ... over N commit(s)" lines), and the RED CAUSE lines with their probe
counts and labels. A run's output carries no timestamps (that is the fault), so localisation time cannot be read
directly; it is bounded here by probes x a per-probe cost measured separately (`--probe-seconds`).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

LOCATING = re.compile(r"red cause: locating (\S+) over (\d+) commit\(s\) \((\d+) code, (\d+) vault\)")
PREFIX = "RED CAUSE "


def ts(s: str) -> _dt.datetime:
    return _dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--json", action="store_true", help="print every run as JSON after the summary")
    a = ap.parse_args(argv)
    gov = Path(a.live) / "data" / "governance"
    starts, rows = {}, []
    for ln in (gov / "close_queue.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("event") == "started":
            starts.setdefault(r["id"], []).append(r)
        elif r.get("event") == "finished":
            rows.append(r)
    runs = []
    for f in rows:
        att = int(f.get("attempt") or 1)
        st = (starts.get(f["id"]) or [])
        st = st[att - 1] if len(st) >= att else (st[-1] if st else None)
        if st is None:
            continue
        hours = (ts(f["t"]) - ts(st["t"])).total_seconds() / 3600
        out = Path(st.get("output") or "")
        text = out.read_text(encoding="utf-8", errors="replace") if out.name and (gov / "close_runs" / out.name).exists() \
            else ""
        if not text and out.name:
            p = gov / "close_runs" / out.name
            text = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
        loc = [(m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))) for m in LOCATING.finditer(text)]
        causes = []
        for l in text.splitlines():
            if l.startswith(PREFIX):
                try:
                    causes.append(json.loads(l[len(PREFIX):]))
                except ValueError:
                    pass
        test_causes = [c for c in causes if c.get("kind") == "test"]
        runs.append({"id": f["id"], "attempt": att, "start": st["t"], "end": f["t"], "hours": round(hours, 2),
                     "outcome": f.get("outcome"), "located": len(loc), "windows": [x[1] for x in loc],
                     "probes": sum(len(c.get("probes") or []) for c in test_causes),
                     "labels": Counter(c.get("label") for c in test_causes),
                     "budget_skipped": sum(1 for c in test_causes if "red budget" in (c.get("evidence") or "")),
                     "budget_window": sum(1 for c in test_causes if "over the budget of" in (c.get("evidence") or "")),
                     "has_output": bool(text)})
    runs.sort(key=lambda r: r["start"])
    by_day = defaultdict(lambda: {"finished": 0, "hours": 0.0, "with_loc": 0})
    for r in runs:
        d = by_day[r["end"][:10]]
        d["finished"] += 1
        d["hours"] += r["hours"]
        d["with_loc"] += bool(r["located"])
    loc_runs = [r for r in runs if r["located"]]
    no_loc = [r for r in runs if r["has_output"] and not r["located"] and r["outcome"] not in ("DIED",)]
    wins = [w for r in runs for w in r["windows"]]
    labels = Counter()
    for r in runs:
        labels.update(r["labels"])
    probes_per_red = [r["probes"] / max(1, sum(r["labels"].values())) for r in loc_runs if sum(r["labels"].values())]
    summary = {
        "runs_finished": len(runs),
        "runs_with_localisation": len(loc_runs),
        "median_hours_with_localisation": round(statistics.median([r["hours"] for r in loc_runs]), 2) if loc_runs else None,
        "median_hours_without": round(statistics.median([r["hours"] for r in no_loc]), 2) if no_loc else None,
        "reds_located": len(wins),
        "window_commits_min_median_max": [min(wins), statistics.median(wins), max(wins)] if wins else None,
        "test_cause_labels": dict(labels),
        "probes_total": sum(r["probes"] for r in runs),
        "probes_per_located_red_median": round(statistics.median(probes_per_red), 1) if probes_per_red else None,
        "reds_over_red_budget": sum(r["budget_skipped"] for r in runs),
        "reds_over_probe_budget": sum(r["budget_window"] for r in runs),
        "by_finish_day": {k: {**v, "hours": round(v["hours"], 1)} for k, v in sorted(by_day.items())},
    }
    print(json.dumps(summary, indent=1, default=dict))
    print("\nLONGEST 12 RUNS")
    for r in sorted(runs, key=lambda r: -r["hours"])[:12]:
        print(f"  {r['id']} run{r['attempt']} {r['hours']:6.2f} h {r['outcome']:<11} located {r['located']} "
              f"windows {r['windows']} probes {r['probes']} labels {dict(r['labels'])}")
    if a.json:
        print(json.dumps({"summary": summary, "runs": runs}, default=dict))
    return 0


if __name__ == "__main__" and "--repeats" not in __import__("sys").argv:
    raise SystemExit(main())


def repeats(live: str = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod") -> dict:
    """CL-878 E2: probes spent re-locating a (node, commit) turn an EARLIER finished run had already located."""
    gov = Path(live) / "data" / "governance"
    starts, fins = {}, []
    for ln in (gov / "close_queue.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("event") == "started":
            starts.setdefault(r["id"], []).append(r)
        elif r.get("event") == "finished":
            fins.append(r)
    fins.sort(key=lambda r: r["t"])
    seen, total, repeat, located, located_repeat = set(), 0, 0, 0, 0
    for f in fins:
        p = gov / "close_runs" / f"{f['id']}-run{int(f.get('attempt') or 1)}.txt"
        if not p.exists():
            continue
        for l in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if not l.startswith(PREFIX):
                continue
            try:
                c = json.loads(l[len(PREFIX):])
            except ValueError:
                continue
            if c.get("kind") != "test":
                continue
            n = len(c.get("probes") or [])
            total += n
            if c.get("commit"):
                located += 1
                key = (c["red"], c["commit"])
                if key in seen:
                    repeat += n
                    located_repeat += 1
                seen.add(key)
    return {"probes_total": total, "turns_located": located, "turns_already_located_earlier": located_repeat,
            "probes_on_repeats": repeat, "distinct_turns": len(seen)}


if __name__ == "__main__" and "--repeats" in __import__("sys").argv:
    print(json.dumps(repeats(), indent=1))
