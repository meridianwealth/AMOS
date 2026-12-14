"""CL-1457 gate: a standing red that no row owns is DRAFTED once, for a session other than the closer to log, its
owner cell names only OPEN rows that name its file (never a session from file history), and a draft is WITHDRAWN,
never deleted, only once nothing reads the node red (R-CL1457-1, PROVISIONAL).

    py -3.14 scripts/mc_cl1457_standing_drafts.py                 # fixed seeds
    py -3.14 scripts/mc_cl1457_standing_drafts.py --seed N        # plus a fresh one
    py -3.14 scripts/mc_cl1457_standing_drafts.py --record        # through gate_report.write_record

Pre-registered in research/R-CL1457-standing-reds-drafted.md section 4 (commit 5c591db7), before this script and
before any build code.
  M1  the live record (newest failed promotion, close UNKNOWN causes): select's condition holds both ways, and no
      drafted node is named exactly in an OPEN row. The count is reported, not predicted.
  M2  no door_draft cell carries a session name, and every candidate is an OPEN row naming the file.
  M3  planted worlds: at most one DRAFTED per node between WITHDRAWNs; current() holds each node once.
  M4  planted timelines: WITHDRAWN only when absent from the newest promotion AND every close since its DRAFTED;
      DRAFTED again when it reds again; the event list only grows.
  M5  by AST, neither the module nor the tool imports the door's writer or log_fault or calls handoff_check; a node
      with only a draft is refused by judge_excuse.
  M6  the gate's own plants: (a) owner from history turns M2 RED, (b) one draft per close turns M3 RED, (c) withdraw
      on the first absent promotion turns M4 RED, (d) a deleted entry turns M4 RED.

Reads the live tree read-only. Writes nothing but its own record under --record.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import pathlib
import random
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report                             # noqa: E402
from adaptive_apex.governance import red_routing as RR                       # noqa: E402
try:                                                                         # the build's module: absent before
    from adaptive_apex.governance import standing_drafts as SD               # noqa: E402
except ImportError:                                                          # the build, which reads RED
    SD = None

FIXED_SEEDS = (20261215, 1457)
RECORD = REPO / "artifacts" / "mc_cl1457_standing_drafts" / "run_2026-12-15.json"
LIVE = pathlib.Path(os.environ.get("AMOS_LIVE_ROOT", r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"))
SESSION_NAME = re.compile(r"\b(A\d{1,2}|adaptive-apex-oneclick-prod-\w+|amos-assistant)\b")

R24 = {
    "red": ["a drafted node fails select's condition, or a qualifying UNOWNED node is not drafted (M1)",
            "a draft cell names a session, or a candidate row does not name the file (M2)",
            "a node is drafted twice without a withdrawal between (M3)",
            "a withdrawal while a later close still reads the node, or an event removed (M4)",
            "any of the four gate plants passes the invariant it targets (M6)"],
    "green": ["select's condition holds both ways on the live record (M1)",
              "owner cells are <decide> or OPEN rows naming the file (M2)",
              "one draft per node between withdrawals (M3)",
              "withdrawn only when unread, redrafted on a new red, events append-only (M4)",
              "nothing in the build logs a row or excuses a red (M5)"],
    "same_path": "plants and the built module run on the same seeded worlds and timelines; only the owner source, "
                 "the per-close drafting, the withdrawal test or the deletion differs",
    "seeds": {"fixed": [20261215, 1457], "fresh": "--seed N, any integer"},
}


# --------------------------------------------------------------------------------------------- the live record
def _live_inputs():
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.governance.id_registry import build_index
    fails = []
    for line in open(LIVE / "data/governance/promotion_acts.jsonl", encoding="utf-8", errors="replace"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        ev = r.get("event") or {}
        if ev.get("new_failures"):
            fails.append(ev)
    newest = fails[-1]
    attempts = [e.get("new_failures") or [] for e in reversed(fails)]
    open_rows = RR.open_rows_from_index(build_index())

    def source_of(path):
        try:
            return (REPO / path).read_text(encoding="utf-8", errors="replace")[:4000]
        except OSError:
            return ""
    routes = RR.route(newest["new_failures"], newest.get("record") or {}, open_rows=open_rows,
                      source_of=source_of, failed_attempts=attempts)
    close_unknown = {}
    for j in CQ.fold(CQ.read(LIVE / CQ.RECORD_REL)).values():
        for c in (j.causes or []):
            if c.get("label") == "UNKNOWN":
                n = str(c.get("red"))
                close_unknown[n] = close_unknown.get(n, 0) + 1
    return routes, close_unknown, open_rows


def _norm(node):
    return node[len(RR.GATE_PREFIX):] if node.startswith(RR.GATE_PREFIX) else node


def m1_m2_live():
    routes, close_unknown, open_rows = _live_inputs()
    cu = {_norm(k): v for k, v in close_unknown.items()}
    drafts = SD.select(routes, close_unknown)
    got = {_norm(d.node) for d in drafts}
    want = {_norm(r.node) for r in routes
            if r.key == RR.UNOWNED and (cu.get(_norm(r.node), 0) >= 1 or r.age >= 2)}
    fails = []
    if got != want:
        fails.append(f"select differs: extra {sorted(got - want)[:5]}, missing {sorted(want - got)[:5]}")
    open_text = "\n".join(open_rows.values())
    exact = sorted(n for n in got if n in open_text)
    if exact:
        fails.append(f"drafted nodes named exactly in an OPEN row: {exact[:5]}")
    m2 = _m2_check([SD.door_draft(d) for d in drafts], drafts, open_rows)
    return dict(m1_drafted=len(got), m1_unowned=sum(1 for r in routes if r.key == RR.UNOWNED),
                m1_routes=len(routes), m1_fails=fails, m2_live_fails=m2)


def _m2_check(jsons, drafts, open_rows):
    fails = []
    for j, d in zip(jsons, drafts):
        for cell, v in j.items():
            if SESSION_NAME.search(str(v)):
                fails.append(f"{d.node}: cell {cell} names a session: {str(v)[:80]}")
        for cid in d.candidates:
            if d.path not in open_rows.get(cid, ""):
                fails.append(f"{d.node}: candidate {cid} does not name {d.path}")
    return fails


# --------------------------------------------------------------------------------------------- planted worlds
def _world(rng):
    nodes = [f"tests/test_w{i}.py::test_n" if rng.random() < 0.5 else f"{RR.GATE_PREFIX}scripts/mc_w{i}.py"
             for i in range(rng.randint(1, 40))]
    steps = []                                   # ("P", failing set) or ("C", unknown set), in time order
    for _ in range(rng.randint(1, 6)):
        for _ in range(rng.randint(0, 3)):
            steps.append(("C", {n for n in nodes if rng.random() < 0.3}))
        steps.append(("P", {n for n in nodes if rng.random() < 0.5}))
        for _ in range(rng.randint(0, 3)):
            steps.append(("C", {n for n in nodes if rng.random() < 0.3}))
    open_rows = {f"CL-{9000 + i}": f"`{n.split('::')[0].replace(RR.GATE_PREFIX, '')}` row"
                 for i, n in enumerate(nodes) if rng.random() < 0.3}
    return nodes, steps, open_rows


def _replay(steps, *, advance, select=None):
    """Run the pipeline over a timeline. Returns (event snapshots after each promotion, close reads with step)."""
    select = select or SD.select
    events, snaps, closes, unknown, fails_hist = [], [], [], {}, []
    for t, (kind, s) in enumerate(steps):
        if kind == "C":
            closes.append((t, set(s)))
            for n in s:
                unknown[n] = unknown.get(n, 0) + 1
            continue
        fails_hist.append(set(s))
        routes = [RR.Route(node=n, owner="", key=RR.UNOWNED, kind=RR.RED,
                           age=_age(n, fails_hist)) for n in sorted(s)]
        drafted = {d.node for d in select(routes, unknown)}
        cur = SD.current(events)
        since = {n: _drafted_at(events, n) for n, st in cur.items() if st == "DRAFTED"}
        seen = set(s) | {n for n, t0 in since.items() if any(tc > t0 and n in r for tc, r in closes)}
        events = events + advance(events, drafted, seen, on=t)
        snaps.append((t, list(events), set(s)))
    return snaps, closes


def _age(n, hist):
    a = 0
    for s in reversed(hist):
        if n not in s:
            break
        a += 1
    return a


def _drafted_at(events, n):
    t = -1
    for e in events:
        if e["node"] == n and e["state"] == "DRAFTED":
            t = e["on"]
    return t


def _m3(snaps):
    fails = []
    for _, events, _ in snaps:
        last = {}
        for e in events:
            if e["state"] == "DRAFTED" and last.get(e["node"]) == "DRAFTED":
                fails.append(f"{e['node']} drafted twice without a withdrawal (on {e['on']})")
            last[e["node"]] = e["state"]
        if len(SD.current(events)) != len({e["node"] for e in events}):
            fails.append("current() does not hold each node once")
    return fails[:5]


def _m4(snaps, closes):
    fails = []
    prev = []
    for t, events, failing in snaps:
        if events[:len(prev)] != prev:
            fails.append(f"step {t}: an event was removed or rewritten")
        for e in events[len(prev):]:
            if e["state"] != "WITHDRAWN":
                continue
            t0 = _drafted_at(prev, e["node"])
            if e["node"] in failing or any(t0 < tc <= t and e["node"] in r for tc, r in closes):
                fails.append(f"{e['node']} withdrawn at {t} while still read red")
        prev = events
    return fails[:5]


def m3_m4_m6(seed):
    rng = random.Random(seed)
    m2f, m3f, m4f, m6 = [], [], [], {"a": [], "b": [], "c": [], "d": []}
    for _ in range(200):
        nodes, steps, open_rows = _world(rng)
        snaps, closes = _replay(steps, advance=SD.advance)
        m3f += _m3(snaps)
        m4f += _m4(snaps, closes)
        routes = [RR.Route(node=n, owner="", key=RR.UNOWNED, kind=RR.RED, age=2) for n in nodes]
        drafts = [SD.Draft(**{**d.__dict__, "candidates": SD.candidates(d.path, open_rows)})
                  for d in SD.select(routes, {})]
        m2f += _m2_check([SD.door_draft(d) for d in drafts], drafts, open_rows)
        # plants
        m6["a"] += _m2_check([{**SD.door_draft(d), "owner": "A5 (last commit on the file)"} for d in drafts],
                             drafts, open_rows)

        def per_close(events, drafted, seen, *, on):
            return [{"node": n, "state": "DRAFTED", "on": on} for n in sorted(drafted)] + \
                   [e for e in SD.advance(events, set(), seen, on=on) if e["state"] == "WITHDRAWN"]
        sb, cb = _replay(steps, advance=per_close)
        m6["b"] += _m3(sb)

        def first_absent(events, drafted, seen, *, on):
            return SD.advance(events, drafted, {n for n in seen if n in drafted}, on=on)
        sc, cc = _replay(steps, advance=first_absent)
        m6["c"] += _m4(sc, cc)
        sd_, cd = _replay_deleting(steps)
        m6["d"] += _m4(sd_, cd)
    fails = []
    if m2f:
        fails.append(f"M2 planted: {m2f[:3]}")
    if m3f:
        fails.append(f"M3: {m3f[:3]}")
    if m4f:
        fails.append(f"M4: {m4f[:3]}")
    for k, v in m6.items():
        if not v:
            fails.append(f"M6 plant ({k}) passed the invariant it targets")
    return dict(seed=seed, fails=fails, m6_caught={k: bool(v) for k, v in m6.items()})


def _replay_deleting(steps):
    """Plant (d): a withdrawal deletes the node's entries instead of appending WITHDRAWN."""
    events, snaps, closes, unknown, hist = [], [], [], {}, []
    for t, (kind, s) in enumerate(steps):
        if kind == "C":
            closes.append((t, set(s)))
            for n in s:
                unknown[n] = unknown.get(n, 0) + 1
            continue
        hist.append(set(s))
        routes = [RR.Route(node=n, owner="", key=RR.UNOWNED, kind=RR.RED, age=_age(n, hist)) for n in sorted(s)]
        drafted = {d.node for d in SD.select(routes, unknown)}
        cur = SD.current(events)
        since = {n: _drafted_at(events, n) for n, st in cur.items() if st == "DRAFTED"}
        seen = set(s) | {n for n, t0 in since.items() if any(tc > t0 and n in r for tc, r in closes)}
        new = SD.advance(events, drafted, seen, on=t)
        gone = {e["node"] for e in new if e["state"] == "WITHDRAWN"}
        events = [e for e in events if e["node"] not in gone] + [e for e in new if e["state"] != "WITHDRAWN"]
        snaps.append((t, list(events), set(s)))
    return snaps, closes


# --------------------------------------------------------------------------------------------- M5
def m5():
    fails = []
    for rel in ("adaptive_apex/governance/standing_drafts.py", "tools/standing_drafts.py"):
        tree = ast.parse((REPO / rel).read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            names = []
            if isinstance(n, ast.Import):
                names = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                names = [f"{n.module}.{a.name}" for a in n.names] + [str(n.module)]
            for nm in names:
                if any(k in nm for k in ("log_fault", "handoff_check")) or nm.endswith("fault_intake.write"):
                    fails.append(f"{rel} imports {nm}")
            if isinstance(n, ast.Attribute) and n.attr in ("write_row", "log_row", "judge_excuse"):
                fails.append(f"{rel} calls .{n.attr}")
    from adaptive_apex.governance import handoff_check as HC
    ok, code = HC.judge_excuse("tests/test_x.py::test_y", "", "", closer="F0", closer_session="A0",
                               own_rows=(), state=None, clusters={})
    if ok:
        fails.append(f"a node with only a draft was excused ({code})")
    return dict(m5_fails=fails)


def run(seeds):
    out = {"r24": R24}
    if SD is None:
        return {**out, "verdict": "RED (1 failure(s))",
                "failures": ["adaptive_apex/governance/standing_drafts.py does not exist (the build is not landed)"]}
    out.update(m1_m2_live())
    out.update(m5())
    out["planted"] = [m3_m4_m6(s) for s in seeds]
    fails = out["m1_fails"] + out["m2_live_fails"] + out["m5_fails"] + [f for p in out["planted"] for f in p["fails"]]
    out["verdict"] = "GREEN" if not fails else f"RED ({len(fails)} failure(s))"
    out["failures"] = fails
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []))
    text = json.dumps(res, indent=1, default=str)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
