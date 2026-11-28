"""CL-891 measurement leg: how much of a close's wall time its own output can attribute to T, to G, and to neither.

    py -3.14 research/measure_cl891_close_phases.py [--live ROOT] [--json]

Reads (never writes) `data/governance/close_queue.jsonl` and `data/governance/close_runs/*-runN.txt` under the live
root. For every finished run it takes:

  wall      the queue's started -> finished rows
  gates     the sum of the "  gate <path>: <VERDICT> rc <n> in <s> s" lines (`release_gates.run_gates` prints one per
            gate RUN; a gate reused from the record prints none), which is G's gate-run time and not G's whole time
  verify    "phase: verify started/finished" (CL-878; only closes after 2026-11-19 carry them)
  redcause  "phase: red cause started/finished" (same)

What no line says: T's own time, and G's time outside its gate runs (two hermetic exports, the history carry, the
attribution re-runs). `unread` below is wall - gates - redcause, where each is known.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import statistics
from pathlib import Path

GATE = re.compile(r"^  gate (\S+): (\w+) rc (-?\d+) in ([0-9.]+) s", re.M)
PHASE = re.compile(r"^  phase: (.+?) (started|finished) (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)$", re.M)
G_LINE = re.compile(r"^  (ok |BAD) G  (.*)$", re.M)
T_LINE = re.compile(r"^  (ok |BAD) T  (.*)$", re.M)


def ts(s: str) -> _dt.datetime:
    return _dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    gov = Path(a.live) / "data" / "governance"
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
    runs = []
    seen = {}
    for f in fins:
        n = seen[f["id"]] = seen.get(f["id"], 0) + 1
        st = starts.get(f["id"]) or []
        st = st[n - 1] if len(st) >= n else (st[-1] if st else None)
        if st is None:
            continue
        p = gov / "close_runs" / Path(st.get("output") or "x").name
        text = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
        wall = (ts(f["t"]) - ts(st["t"])).total_seconds()
        gates = [float(m.group(4)) for m in GATE.finditer(text)]
        ph = {}
        for m in PHASE.finditer(text):
            ph.setdefault(m.group(1), {})[m.group(2)] = ts(m.group(3))
        dur = {k: (v["finished"] - v["started"]).total_seconds() for k, v in ph.items()
               if "started" in v and "finished" in v}
        g = G_LINE.search(text)
        t = T_LINE.search(text)
        g_state = ("absent" if g is None else "not run" if g.group(2).startswith("NOT RUN") else "ran")
        runs.append({"id": f["id"], "attempt": n, "outcome": f.get("outcome"), "wall_s": wall,
                     "gate_runs": len(gates), "gates_s": round(sum(gates), 1), "g": g_state,
                     "t_ok": None if t is None else t.group(1) == "ok ", "verify_s": dur.get("verify"),
                     "redcause_s": dur.get("red cause"), "output": bool(text)})

    def h(x):
        return f"{x / 3600:.2f} h"

    with_out = [r for r in runs if r["output"]]
    ran_g = [r for r in with_out if r["g"] == "ran"]
    stamped = [r for r in with_out if r["verify_s"] is not None]
    print(f"finished runs {len(runs)}; with an output file {len(with_out)}; G ran {len(ran_g)}; "
          f"G not run {sum(r['g'] == 'not run' for r in with_out)}; no G line {sum(r['g'] == 'absent' for r in with_out)}")
    print(f"stamped (CL-878 phase lines) {len(stamped)}; of them G ran {sum(r['g'] == 'ran' for r in stamped)}")
    if ran_g:
        share = [r["gates_s"] / r["wall_s"] for r in ran_g if r["wall_s"] > 0]
        print(f"G ran: wall total {h(sum(r['wall_s'] for r in ran_g))}, gate-run lines total "
              f"{h(sum(r['gates_s'] for r in ran_g))}; share of wall min/median/max "
              f"{min(share):.2f}/{statistics.median(share):.2f}/{max(share):.2f}")
        zero = [r for r in ran_g if r["gate_runs"] == 0]
        print(f"G ran with NO gate-run line (all reused, or none selected): {len(zero)}, wall {h(sum(r['wall_s'] for r in zero))}")
        long_ = sorted(ran_g, key=lambda r: -r["wall_s"])[:8]
        for r in long_:
            print(f"  {r['id']} run{r['attempt']} {r['outcome']}: wall {h(r['wall_s'])}, gates {h(r['gates_s'])} "
                  f"({r['gate_runs']} run(s)), unread {h(r['wall_s'] - r['gates_s'])}")
    if stamped:
        print(f"stamped: verify total {h(sum(r['verify_s'] for r in stamped))}, red cause total "
              f"{h(sum(r['redcause_s'] or 0 for r in stamped))}, wall total {h(sum(r['wall_s'] for r in stamped))}")
        for r in stamped:
            print(f"  {r['id']} run{r['attempt']} {r['outcome']}: wall {h(r['wall_s'])}, verify {h(r['verify_s'])}, "
                  f"red cause {h(r['redcause_s'] or 0)}, G {r['g']}")
    if a.json:
        print(json.dumps(runs, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
