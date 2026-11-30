"""Measure a WEEKLY full close against a close per cluster, on the record (F257 / CL-946, cycle 4). Read-only.

Asked for by amos-assistant, 2026-11-30, by Hussain's ask: is one weekly full close, over every cluster built that
week at one pinned commit, better than a close per cluster? Prints, per ISO week (Monday 00:00Z to Monday):

  A. the per-cluster closes: submissions, distinct clusters, finished runs by outcome, and which checks failed
     (the BAD letters of each finished run's HANDOFF CHECK lines);
  B. gate-hours by source (`close`, `attribution`, `release_gate`) from `data/governance/gate_verdicts.jsonl`;
     the per-cluster design's G is `close` + `attribution`;
  C. the promotion nights (rows with source `release_gate`, grouped by `on`): each night's gate-hours, its distinct
     gates, and how many it read non-GREEN. The promotion already runs the gates at ONE pinned commit a night, so a
     night is the record's own measurement of what a full G at one commit costs;
  D. the weekly design's attribution: every gate non-GREEN at the week's LAST promotion night and GREEN at its FIRST
     ("new in the week"), the commits of the week on the live line that select it (`release_gates.select` over each
     commit's changed paths, the gate index of THIS tree: a stated approximation), the clusters those commits name,
     and the gate-runs a culprit search would cost: LINEAR (CL-441's pairs, 2 runs per selecting commit) and
     BISECTION (ceil(log2(n+1)) + 2 runs, red_cause's model);
  E. the blast radius: of the week's clusters (an F-number in a commit subject), how many are touched by at least
     one new-in-week red gate, i.e. would be held if those reds were not attributed;
  F. the test reds' culprit windows on the record (the first probe "N:red" of each test cause) and their labels.

Writes nothing. Run: py -3.14 research/measure_cl946_weekly_close.py [--json]
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import math
import re
import statistics
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from adaptive_apex.governance.close_queue import RECORD_REL  # noqa: E402
from adaptive_apex.governance import release_gates as RG  # noqa: E402

WEEKS = [("2026-11-09", "2026-11-16"), ("2026-11-16", "2026-11-23"), ("2026-11-23", "2026-11-30")]
FNUM = re.compile(r"\bF(\d+)\b")


def _live_root() -> Path:
    from adaptive_apex.governance.live_root import live_root
    return Path(live_root())


def _week(day: str):
    for a, b in WEEKS:
        if a <= day < b:
            return a
    return None


def _git(root: Path, *args) -> str:
    return subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def close_side(live: Path) -> dict:
    rows = [json.loads(x) for x in open(live / RECORD_REL, encoding="utf-8")]
    out = {a: {"submitted": 0, "clusters": set(), "finished": collections.Counter(), "bad": collections.Counter(),
               "bad_sets": collections.Counter(), "own_red": 0, "reached_g": 0} for a, _ in WEEKS}
    for r in rows:
        w = _week(r.get("t", "")[:10])
        if w is None:
            continue
        o = out[w]
        if r["event"] == "submitted":
            o["submitted"] += 1
            o["clusters"].add(r["cluster"])
        elif r["event"] == "finished":
            o["finished"][r["outcome"]] += 1
            letters = set()
            for ln in r.get("lines") or []:
                m = re.match(r"BAD ([A-Z])  (.*)", ln)
                if m:
                    if m.group(1) == "G" and m.group(2).startswith("NOT RUN"):
                        continue
                    letters.add(m.group(1))
            if r["outcome"] in ("CLOSED", "NOT_CLOSED"):
                for x in letters:
                    o["bad"][x] += 1
                o["bad_sets"]["".join(sorted(letters)) or "-"] += 1
                if r["outcome"] == "CLOSED" or "G" in letters or not (letters - {"G"}):
                    o["reached_g"] += 1
            if any(c.get("label") == "OWN" for c in r.get("causes") or []):
                o["own_red"] += 1
    for o in out.values():
        o["clusters"] = len(o["clusters"])
        o["finished"] = dict(o["finished"])
        o["bad"] = dict(o["bad"])
        o["bad_sets"] = dict(o["bad_sets"])
    return out


def gate_side(live: Path):
    rows = [json.loads(x) for x in open(live / "data/governance/gate_verdicts.jsonl", encoding="utf-8")]
    hours = {a: collections.Counter() for a, _ in WEEKS}
    nights = collections.defaultdict(list)
    med = collections.defaultdict(list)
    for r in rows:
        on = r.get("on") or ""
        w = _week(on)
        s = float(r.get("seconds") or 0.0)
        if r.get("verdict") == "GREEN" and s:
            med[r["gate"]].append(s)
        if w is None:
            continue
        hours[w][r.get("source")] += s / 3600.0
        if r.get("source") == "release_gate":
            nights[on].append(r)
    median_s = {g: statistics.median(v) for g, v in med.items()}
    per_night = {}
    for on, rs in sorted(nights.items()):
        commits = collections.Counter(r["commit"] for r in rs)
        commit = commits.most_common(1)[0][0]
        last = {}
        for r in rs:
            if r["commit"] == commit:
                last[r["gate"]] = r                      # the newest row per gate decides
        per_night[on] = {"commit": commit, "commits": len(commits), "gates": len(last),
                         "hours": round(sum(float(r.get("seconds") or 0) for r in rs) / 3600.0, 1),
                         "non_green": sorted(g for g, r in last.items() if r.get("verdict") != "GREEN"),
                         "verdict": {g: r.get("verdict") for g, r in last.items()}}
    return {w: {k: round(v, 1) for k, v in c.items()} for w, c in hours.items()}, per_night, median_s


def week_commits(live: Path, a: str, b: str):
    """[(sha, subject, session, [paths])] on the live line, a <= commit time < b."""
    raw = _git(live, "log", "--first-parent", f"--since={a}T00:00:00Z", f"--until={b}T00:00:00Z",
               "--name-only", "--format=@@%H\t%s\t%(trailers:key=Commit-Session,valueonly,separator=%x2C)")
    out = []
    for block in raw.split("@@")[1:]:
        lines = block.strip("\n").split("\n")
        sha, subj, sess = (lines[0].split("\t") + ["", ""])[:3]
        out.append((sha, subj, sess.strip(), [p for p in lines[1:] if p.strip()]))
    return out


def cluster_of(subj: str, sess: str) -> str:
    m = FNUM.search(subj)
    return f"F{m.group(1)}" if m else (f"session:{sess}" if sess else "?")


def attribution_side(live: Path, per_night: dict, median_s: dict) -> dict:
    index = RG.gate_index(REPO)
    out = {}
    for a, b in WEEKS:
        ns = [n for n in sorted(per_night) if a <= n < b]
        if len(ns) < 2:
            out[a] = {"nights": ns, "note": "fewer than two promotion nights"}
            continue
        first, last = per_night[ns[0]], per_night[ns[-1]]
        new = sorted(g for g in last["non_green"] if first["verdict"].get(g) == "GREEN")
        standing = sorted(g for g in last["non_green"] if first["verdict"].get(g) not in (None, "GREEN"))
        absent_first = sorted(g for g in last["non_green"] if g not in first["verdict"])
        commits = week_commits(live, a, b)
        clusters_week = {cluster_of(s, se) for _, s, se, _ in commits}
        sel = {}
        for sha, subj, sess, paths in commits:
            for g in RG.select(paths, index)["gates"]:
                sel.setdefault(g, []).append((sha, cluster_of(subj, sess)))
        rows, lin_h, bis_h, touched = [], 0.0, 0.0, set()
        for g in new:
            hits = sel.get(g, [])
            n = len(hits)
            m = median_s.get(g, float(RG.GATE_BUDGETS_S.get(g, RG.TIMEOUT_S)))
            lin = 2 * n * m / 3600.0
            bis = (math.ceil(math.log2(n + 1)) + 2) * m / 3600.0 if n else 0.0
            cl = sorted({c for _, c in hits})
            touched |= set(cl)
            lin_h += lin
            bis_h += bis
            rows.append({"gate": g, "selecting_commits": n, "clusters": len(cl), "median_s": round(m, 1),
                         "linear_h": round(lin, 2), "bisect_h": round(bis, 2)})
        out[a] = {"first_night": ns[0], "last_night": ns[-1], "nights": len(ns),
                  "commits": len(commits), "clusters_named": len(clusters_week),
                  "non_green_last": len(last["non_green"]), "new_in_week": len(new),
                  "standing": len(standing), "absent_first": len(absent_first),
                  "linear_h": round(lin_h, 1), "bisect_h": round(bis_h, 1),
                  "clusters_touched_by_new_reds": len(touched),
                  "selecting_commits_median": statistics.median([r["selecting_commits"] for r in rows]) if rows else 0,
                  "clusters_per_new_red_median": statistics.median([r["clusters"] for r in rows]) if rows else 0,
                  "new": rows}
    return out


def nightly_side(live: Path, per_night: dict, median_s: dict) -> list:
    """G. The same attribution read night to night: each pair of consecutive promotion nights on DIFFERENT commits,
    the gates GREEN on the earlier and non-GREEN on the later, by verdict kind, and the commits between the two
    promotion commits that select each (the hybrid's culprit window)."""
    index = RG.gate_index(REPO)
    ns = sorted(per_night)
    out = []
    for p, n in zip(ns, ns[1:]):
        a, b = per_night[p], per_night[n]
        if a["commit"] == b["commit"] or b["gates"] < 100:
            continue
        new = sorted(g for g in b["non_green"] if a["verdict"].get(g) == "GREEN")
        kinds = collections.Counter(b["verdict"][g] for g in new)
        raw = _git(live, "log", "--first-parent", "--name-only",
                   "--format=@@%H\t%s\t%(trailers:key=Commit-Session,valueonly,separator=%x2C)",
                   f"{a['commit']}..{b['commit']}")
        commits = []
        for block in raw.split("@@")[1:]:
            lines = block.strip("\n").split("\n")
            sha, subj, sess = (lines[0].split("\t") + ["", ""])[:3]
            commits.append((sha, cluster_of(subj, sess.strip()), [x for x in lines[1:] if x.strip()]))
        sel = collections.defaultdict(list)
        for sha, cl, paths in commits:
            for g in RG.select(paths, index)["gates"]:
                sel[g].append(cl)
        bis = sum((math.ceil(math.log2(len(sel[g]) + 1)) + 2) * median_s.get(g, 900.0) for g in new if sel[g])
        unselected = sum(1 for g in new if not sel[g])
        touched = set().union(*[set(sel[g]) for g in new]) if new else set()
        out.append({"from": p, "to": n, "commits": len(commits),
                    "clusters_named": len({c for _, c, _ in commits}), "new_non_green": len(new),
                    "kinds": dict(kinds), "new_selected_by_no_commit": unselected,
                    "bisect_h": round(bis / 3600.0, 1), "clusters_touched_by_new": len(touched)})
    return out


def promotion_failures(live: Path) -> list:
    out = []
    for x in open(live / "data/governance/promotion_acts.jsonl", encoding="utf-8"):
        r = json.loads(x)
        e = r.get("event", r)
        nf = e.get("new_failures") or []
        out.append({"commit": (e.get("commit") or "")[:10], "new_failures": len(nf),
                    "gates": sum(1 for f in nf if f.startswith("gate:")),
                    "tests": sum(1 for f in nf if not f.startswith("gate:")),
                    "kind": e.get("kind") or e.get("verdict") or e.get("act")})
    return out


def test_windows(live: Path) -> dict:
    rows = [json.loads(x) for x in open(live / RECORD_REL, encoding="utf-8")]
    win, lab = [], collections.Counter()
    for r in rows:
        if r["event"] != "finished" or not ("2026-11-09" <= r["t"][:10] < "2026-11-30"):
            continue
        for c in r.get("causes") or []:
            if c.get("kind") != "test":
                continue
            lab[c.get("label")] += 1
            p = (c.get("probes") or [""])[0]
            m = re.match(r"(\d+):", p)
            if m:
                win.append(int(m.group(1)))
    win.sort()
    q = (lambda f: win[int(f * (len(win) - 1))]) if win else (lambda f: None)
    return {"causes": sum(lab.values()), "labels": dict(lab), "window_n": len(win),
            "window_q25_med_q75_max": [q(0.25), q(0.5), q(0.75), q(1.0)]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    live = _live_root()
    cs = close_side(live)
    hours, per_night, median_s = gate_side(live)
    att = attribution_side(live, per_night, median_s)
    tw = test_windows(live)
    nights = {on: {k: v for k, v in n.items() if k != "verdict"} | {"non_green": len(n["non_green"])}
              for on, n in per_night.items()}
    gates_total = len(list((REPO / "scripts").glob(RG.GATE_GLOB)))
    night = nightly_side(live, per_night, median_s)
    pf = promotion_failures(live)
    res = {"closes": cs, "gate_hours": hours, "promotion_nights": nights, "attribution": att,
           "nightly": night, "promotion_acts": pf, "test_windows": tw, "gates_in_tree": gates_total}
    if args.json:
        print(json.dumps(res, indent=1, default=str))
        return 0
    for a, _ in WEEKS:
        print(f"== week of {a}")
        print("  closes:", json.dumps(cs[a], default=str))
        print("  gate-h:", hours[a], " per-cluster G (close+attribution):",
              round(hours[a].get("close", 0) + hours[a].get("attribution", 0), 1))
        x = {k: v for k, v in att[a].items() if k != "new"}
        print("  weekly design:", json.dumps(x))
    print("promotion nights:")
    for on, n in nights.items():
        print(" ", on, n)
    print("night to night:")
    for x in night:
        print(" ", x)
    print("promotion acts:")
    for x in pf:
        print(" ", x)
    print("test windows:", tw, " gates in tree:", gates_total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
