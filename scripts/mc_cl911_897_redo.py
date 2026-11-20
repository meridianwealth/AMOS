"""MC gate for the four-step redo of R-CL911-1, R-CL911-2 and R-CL897-1 (F160; session A5), simulated THROUGH THE
SHIPPED PATH (`assignments.hand`, `pool`, `pool_refusal`, `release`, `close`, `add_row`, `record_ruled`;
`dispatcher.pick_next`, `start_lines`) on scratch boards.

Pre-registered in research/R-CL911-CL897-four-step-redo.md section 5 (commit c1ef3e0f) before this script existed.

THE WORLD reuses `scripts/mc_cl911_897_pool_and_holds.py`'s (6 to 14 batch clusters, 2 to 5 sessions, one ALONE with
p 1/3, a cluster ruling-blocked with p 0.2, 30 steps three to a day) and adds what it lacked: a joined row is BUILT
(closed in a simulated register) by a later act, and a hand may be TYPED by a route other than the dispatcher.
Weights (E, chosen a priori, none fitted): submit 0.38, finish 0.10, row 0.12, build 0.10, rule 0.06, pool 0.10,
unpool 0.06, typed 0.08; a typed route is the assistant 0.5, Hussain's terminal 0.3, a non-session process 0.2.

ONE BOARD PER WORLD, the shipped path (A1, B1, C1). The unbuilt options are read on the SAME drawn script, as
counterfactuals on the same acts and the same readings, stated here:
  A5  at every pool act, a session's pooling citing a ruling is put to `pool_refusal`; A5 admits it where A1's
      only refusal is the writer.
  A2  the regex over the LIVE board's real release texts (read-only through `live_root`); truth: a release of a
      cluster carrying a standing `pooled` event. Absent live board: UNMEASURED, exit 2.
  B2  a typed hand of a pooled cluster refused by B1 BECAUSE it is pooled is one B2 would have written.
  B5  the same, by a route with no observed session: one B5 would have written AND whose pooling it would have ended
      with no reference; counted apart for the non-session process.
  C7  over C1's printed lines: a YOUR NEXT CLUSTER line for a submitted hand whose named rows are ALL closed in the
      register goes to the closing line.
  C6  every submitted hand goes to the closing line.
The oracle for K1 to K4 is this script's own reading of the board rows, the jobs and the register set.

Dated addition, 2026-11-20 (F160 / CL-952, after the results a93cb878): the pre-registration's section 5 says the
build under CL-952 must pass K1 to K4 through the shipped path. C7S is that leg: the shipped
`dispatcher.start_lines(..., open_rows=...)` given the simulated register's open rows, scored by K1 to K4 and by K6
(it places every hand where the wrapper C7 placed it, 0 differences). No original leg or criterion is changed;
`--artifact` keeps the build's record apart from the redo's.
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import random
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import assignments as AS  # noqa: E402
from adaptive_apex.governance import close_queue as CQ  # noqa: E402
from adaptive_apex.governance import dispatcher as D  # noqa: E402

R24 = {
    "red": [
        "A5 (a session may pool by citing a ruling) admits session poolings (> 0); A2's regex misreads the live "
        "board's real release texts (> 0); B2 (only the pick skips a pooled cluster) writes typed hands of pooled "
        "clusters (> 0); B5 lets a non-session process end a pooling uncited (> 0); C1 prints submitted hands whose "
        "joined rows are all built as YOUR NEXT CLUSTER (> 0); C6 hides open joined rows (> 0).",
    ],
    "green": [
        "A1 admits 0 session poolings and 0 unreferenced ones and refuses 0 valid ones; B1 writes 0 hands of a "
        "pooled cluster over every route; C7 prints 0 finished hands as work, hides 0 open joined rows, equals C1 "
        "wherever every joined row is open, and leaves 0 open dispatched hands off the lines.",
    ],
    "same_path": (
        "One drawn script per world on one scratch board through the shipped writers, pick_next and start_lines; "
        "the unbuilt options are counterfactual readings of the same acts and the same printed lines."),
    "seeds": {
        # CL-952: written out (20261121 + range(20), as pre-registered); a comprehension is not a literal, so
        # tools/r24_conformance.py read this declaration as malformed from 739a34a8 until this build
        "fixed": [20261121, 20261122, 20261123, 20261124, 20261125, 20261126, 20261127, 20261128, 20261129,
                  20261130, 20261131, 20261132, 20261133, 20261134, 20261135, 20261136, 20261137, 20261138,
                  20261139, 20261140],
        "fresh": "one per run, drawn from the OS and printed; or --seed",
    },
}

ACTS = (("submit", 0.38), ("finish", 0.10), ("row", 0.12), ("build", 0.10), ("rule", 0.06), ("pool", 0.10),
        ("unpool", 0.06), ("typed", 0.08))
ROUTES = (("assistant", 0.5), ("terminal", 0.3), ("process", 0.2))
STEPS = 30
DAY0 = dt.date(2026, 11, 1)
POOL_RE = re.compile(r"POOLED by|back to the pool")


def _draw_from(rng, table):
    u = rng.random()
    for name, p in table:
        if u < p:
            return name
        u -= p
    return table[-1][0]


def draw(rng: random.Random, w: int) -> dict:
    n = rng.randint(6, 14)
    keys = [f"W{w}C{i}" for i in range(n)]
    order = keys[:]
    rng.shuffle(order)
    alone = {keys[rng.randrange(n)]} if rng.random() < 1 / 3 else set()
    blocked = {k: [f"CL-{9000 + i}"] for i, k in enumerate(keys) if k not in alone and rng.random() < 0.2}
    acts = [(_draw_from(rng, ACTS), rng.random(), rng.random(), _draw_from(rng, ROUTES)) for _ in range(STEPS)]
    return {"keys": keys, "waves": [[k] for k in order], "alone": alone, "blocked": blocked,
            "sessions": [f"S{j}" for j in range(rng.randint(2, 5))], "acts": acts,
            "rows": {k: [f"CL-{1000 + i}"] for i, k in enumerate(keys)}}


def _pick_of(seq, u):
    seq = list(seq)
    return seq[min(int(u * len(seq)), len(seq) - 1)] if seq else None


_ROWS = re.compile(r"^YOUR NEXT CLUSTER: ([^,]+), rows ([^,]+(?:, CL-\d+)*)")


def line_rows(ln: str):
    m = _ROWS.match(ln)
    return (m.group(1), [r for r in m.group(2).split(", ") if r.startswith("CL-")]) if m else (None, [])


def simulate(world: dict, root: str) -> Counter:
    c: Counter = Counter()
    keys, waves, alone = world["keys"], world["waves"], set(world["alone"])
    blocked = {k: list(v) for k, v in world["blocked"].items()}
    batch = D.Batch("B-SIM", "2026-11-01", tuple(keys), "yes", D.BATCH_WRITER)
    jobs: dict = {}
    finished, truth, closed_rows, owed = set(), set(), set(), {}

    def board():
        events = AS._rows(AS.ledger_path(root))
        return events, AS.fold(events)

    def pick(state, with_record=True):
        held = {k: h[-1].session for k, h in state.items() if h and h[-1].state == "OPEN"}
        kw = dict(blocked=blocked, finished=finished, held=held, known=set(keys), tiers={k: 1 for k in keys},
                  alone=alone, building=D.building(state, jobs), gate={3: (1, 2)})
        if with_record:
            kw["pooled"] = {k: "60393503, sim" for k in truth}
        return D.pick_next(batch, waves, **kw)

    def release(k, day, state):
        a = (state.get(k) or [None])[-1]
        if a is not None and a.state == "OPEN":
            AS.release(k, by=D.BATCH_WRITER, on=day, why="POOLED by Hussain (sim)", root=root)

    for step, (kind, u1, u2, route) in enumerate(world["acts"]):
        day = (DAY0 + dt.timedelta(days=step // 3)).isoformat()
        events, state = board()
        for k in [k for k, due in owed.items() if due <= step]:
            release(k, day, state)
            del owed[k]
            events, state = board()
        if kind == "submit":
            s = _pick_of(world["sessions"], u1)
            busy = D.busy_hands(s, state, jobs)
            if busy:
                cluster = busy[0][0].rsplit("#", 1)[0]
                jobs[f"J{step}"] = CQ.Job(f"J{step}", cluster, s, None, f"{day}T10:00:00Z", state=CQ.QUEUED,
                                          hand=busy[0][0])
            if D.freedom(s, state, jobs)[0]:
                p = pick(state)
                if not p.cluster:
                    c["Q3_nothing_handed_with_a_pooling" if truth else "Q3_nothing_handed_no_pooling"] += 1
                    if truth and pick(state, with_record=False).cluster:
                        c["Q3_stall_only_the_pooling_explains"] += 1
                else:
                    AS.hand(p.cluster, s, by=D.SUBMIT_BY.format(session=s, job=f"J{step}"), on=day,
                            rows=world["rows"][p.cluster], root=root, why=D.hand_why(batch, p), tree="wt",
                            jobs=jobs)
                    c["hands_dispatcher"] += 1
                    if p.cluster in truth:
                        c["Q1_B1"] += 1
        elif kind == "finish":
            j = _pick_of(sorted((j for j in jobs.values() if j.state in CQ.ACTIVE), key=lambda j: j.id), u1)
            if j is not None:
                jobs[j.id] = dataclasses.replace(j, state=CQ.DONE, outcome=CQ.CLOSED)
                a = (state.get(j.cluster) or [None])[-1]
                if a is not None and a.state == "OPEN" and a.key == j.hand:
                    AS.close(j.cluster, by="closer", on=day, verdict={"passed": True}, root=root)
                    finished.add(j.cluster)
        elif kind == "row":
            k = _pick_of(sorted(k for k, h in state.items() if h[-1].state == "OPEN"), u1)
            if k is not None:
                AS.add_row(k, f"CL-{5000 + step}", by="door", on=day, root=root)
        elif kind == "build":
            joined = sorted({e["row"] for e in events if e.get("event") == "row_added"} - closed_rows)
            r = _pick_of(joined, u1)
            if r is not None:
                closed_rows.add(r)
        elif kind == "rule":
            k = _pick_of(sorted(blocked), u1)
            if k is not None:
                AS.record_ruled(k, blocked[k][0], addendum=str(1000 + step), by=D.BATCH_WRITER, on=day, root=root)
                del blocked[k]
        elif kind == "pool":
            cand = sorted(k for k in keys if k not in finished and k not in truth)
            pref = [k for k in cand if k in alone]
            k = pref[0] if pref and u2 < 0.5 else _pick_of(cand, u1)
            if k is not None:
                common = dict(cluster=k, quote="yes", by=D.BATCH_WRITER, on=day, why="sim", known=keys,
                              standing=None, want="pooled")
                # P1: A1 refuses a session's pooling and an unreferenced one; A5 admits the session's
                if AS.pool_refusal(ruling="60393503", actor=world["sessions"][0], **common) is None:
                    c["P1_A1_session_admitted"] += 1
                c["P1_session_attempts"] += 1
                if AS.pool_refusal(ruling="", actor=D.BATCH_WRITER, **common) is None:
                    c["P1_A1_unreferenced_admitted"] += 1
                if AS.pool_refusal(ruling="60393503", actor=D.BATCH_WRITER, **common) is None:
                    c["P1_A5_session_admitted"] += 1        # A5: the writer is not checked, the rest is A1's
                try:
                    AS.pool(k, ruling="60393503", quote="yes", by=D.BATCH_WRITER, on=day, why="sim",
                            actor=D.BATCH_WRITER, known=keys, root=root)
                    truth.add(k)
                    if u2 < 0.6:
                        release(k, day, state)
                    else:
                        owed[k] = step + 2
                except AS.AssignmentRefused:
                    c["P1_A1_valid_refused"] += 1
        elif kind == "unpool":
            k = _pick_of(sorted(truth), u1)
            if k is not None:
                AS.unpool(k, ruling="addendum 1400", quote="run it", by=D.BATCH_WRITER, on=day, why="sim",
                          actor=D.BATCH_WRITER, known=keys, root=root)
                truth.discard(k)
                owed.pop(k, None)
        elif kind == "typed":
            k = _pick_of(sorted(k for k in keys if k not in finished), u1)
            if k is not None:
                c[f"typed_attempts_{route}"] += 1
                try:
                    AS.hand(k, f"T{step}", by=("Hussain" if route == "terminal" else
                                               D.BATCH_WRITER if route == "assistant" else "a-process"),
                            on=day, rows=world["rows"][k], root=root, jobs=jobs)
                    c["hands_typed"] += 1
                    if k in truth:
                        c["Q1_B1"] += 1
                except AS.AssignmentRefused as exc:
                    if k in truth and "POOLED" in str(exc):
                        c["Q1_B1_refused_pooled"] += 1
                        held = any(h and h[-1].state == "OPEN" for h in [state.get(k) or []])
                        if not held:
                            c["Q1_B2_would_write"] += 1
                            if route in ("terminal", "process"):
                                c["Q2_B5_would_end"] += 1
                            if route == "process":
                                c["Q2_B5_uncited_end_by_a_process"] += 1
        # ---- the start lines, read by every session after every step
        events, state = board()
        if set(AS.fold_pooled(events)) != truth:
            c["Q1_B1"] += 1                      # the board's pooled record must BE the truth
        # CL-952 (added after the results a93cb878, as section 5 required of the build): C7S is the SHIPPED
        # start_lines given the simulated register's open rows; the original legs above and below are unchanged
        reg_open = ({r for rs in world["rows"].values() for r in rs}
                    | {e["row"] for e in events if e.get("event") == "row_added"}) - closed_rows
        for s in world["sessions"]:
            lines = D.start_lines(events, s, jobs=jobs)
            nexts = [ln for ln in lines if ln.startswith("YOUR NEXT CLUSTER")]
            closing = [ln for ln in lines if ln.startswith("CLOSE SUBMITTED")]
            s_lines = D.start_lines(events, s, jobs=jobs, open_rows=reg_open)
            s_nexts = [ln for ln in s_lines if ln.startswith("YOUR NEXT CLUSTER")]
            s_closing = [ln for ln in s_lines if ln.startswith("CLOSE SUBMITTED")]
            for r in D.dispatched_hands(events, s):
                k = r["cluster"]
                a = state[k][-1]
                c["K4_readings"] += 1
                nxt = next((ln for ln in nexts if ln.startswith(f"YOUR NEXT CLUSTER: {k},")), None)
                on_closing = any(f" {k} (" in ln for ln in closing)
                act = [j for j in jobs.values() if j.hand == a.key and j.state in CQ.ACTIVE]
                joined = []
                if act:
                    sub = max(j.submitted for j in act)[:10]
                    joined = list(dict.fromkeys(e["row"] for e in a.events if e.get("event") == "row_added"
                                                and e.get("on", "") >= sub))
                open_j = [x for x in joined if x not in closed_rows]
                # C7: a submitted hand's line whose named rows are all closed goes to the closing line
                c7_line = nxt
                if nxt is not None and act:
                    _k, named = line_rows(nxt)
                    if named and all(x in closed_rows for x in named):
                        c7_line = None
                c7_closing = on_closing or (nxt is not None and c7_line is None)
                c6_line = None if act else nxt
                s_line = next((ln for ln in s_nexts if ln.startswith(f"YOUR NEXT CLUSTER: {k},")), None)
                s_on_closing = any(f" {k} (" in ln for ln in s_closing)
                c["K6_C7S_vs_C7_placement"] += (s_line is None) != (c7_line is None)
                if act and joined:
                    c["K_submitted_joined_readings"] += 1
                    if not open_j:
                        c["K1_C1"] += nxt is not None
                        c["K1_C7"] += c7_line is not None
                        c["K1_C7S"] += s_line is not None
                    for x in open_j:
                        c["K2_open_joined_rows"] += 1
                        c["K2_C7"] += not (c7_line is not None and x in line_rows(c7_line)[1])
                        c["K2_C6"] += not (c6_line is not None and x in line_rows(c6_line)[1])
                        c["K2_C7S"] += not (s_line is not None and x in line_rows(s_line)[1])
                    if open_j == joined:
                        c["K3_compared"] += 1
                        c["K3_C7_differs"] += c7_line != nxt
                        c["K3_C7S_differs"] += s_line != nxt
                if c7_line is None and not c7_closing:
                    c["K4_C7_missing"] += 1
                if s_line is None and not s_on_closing:
                    c["K4_C7S_missing"] += 1
    return c


def a2_on_the_live_board() -> dict:
    """P2: the regex against the live board's real release texts; truth = a standing `pooled` event."""
    from adaptive_apex.governance import live_root as LR
    live = Path(LR.live_root(REPO))
    p = live / "data" / "governance" / "assignments" / AS.LEDGER_NAME
    if not p.exists():
        return {"unmeasured": f"no live board at {p}"}
    events = AS._rows(p)
    pooled = set(AS.fold_pooled(events))
    out = Counter()
    for e in events:
        if not AS.is_release(e):
            continue
        said, is_p = bool(POOL_RE.search(e.get("why") or "")), e.get("cluster") in pooled
        out["releases"] += 1
        out["poolings_true"] += is_p
        out["missed" if is_p and not said else "false_pooling" if said and not is_p else "right"] += 1
    return dict(out)


def run(seeds, worlds: int) -> dict:
    tot, per_seed = Counter(), {}
    with tempfile.TemporaryDirectory(prefix="mc911r_") as tmp:
        for seed in seeds:
            rng = random.Random(seed)
            mine = Counter()
            for w in range(worlds):
                mine += simulate(draw(rng, w), str(Path(tmp) / f"{seed}_{w}"))
            tot += mine
            per_seed[str(seed)] = {k: mine[k] for k in ("Q1_B1", "K1_C1", "K1_C7", "K2_C7", "K2_C6", "K3_C7_differs",
                                                        "K4_C7_missing", "P1_A5_session_admitted", "K1_C7S",
                                                        "K2_C7S", "K3_C7S_differs", "K4_C7S_missing",
                                                        "K6_C7S_vs_C7_placement")}
    a2 = a2_on_the_live_board()
    t = tot
    checks = {
        "P1_A1": (t["P1_A1_session_admitted"] == 0 and t["P1_A1_unreferenced_admitted"] == 0
                  and t["P1_A1_valid_refused"] == 0 and t["P1_session_attempts"] > 0),
        "P1_plant_A5": t["P1_A5_session_admitted"] > 0,
        "P2_A2_misreads": "unmeasured" not in a2 and (a2.get("missed", 0) + a2.get("false_pooling", 0)) > 0,
        "Q1_B1_no_pooled_hand": t["Q1_B1"] == 0 and t["Q1_B1_refused_pooled"] > 0,
        "Q1_plant_B2": t["Q1_B2_would_write"] > 0,
        "Q2_B5_uncited_end": t["Q2_B5_uncited_end_by_a_process"] > 0,
        "K1_C7": t["K1_C7"] == 0 and t["K_submitted_joined_readings"] > 0,
        "K1_plant_C1": t["K1_C1"] > 0,
        "K2_C7": t["K2_C7"] == 0 and t["K2_open_joined_rows"] > 0,
        "K2_plant_C6": t["K2_C6"] > 0,
        "K3_C7_equals_C1": t["K3_C7_differs"] == 0 and t["K3_compared"] > 0,
        "K4_C7_nothing_hidden": t["K4_C7_missing"] == 0 and t["K4_readings"] > 0,
        # CL-952: the BUILT C7, through the shipped start_lines(open_rows=...), by K1 to K4, and placed as the
        # pre-registered wrapper placed every hand (K6, 0 required)
        "K1_C7S": t["K1_C7S"] == 0 and t["K_submitted_joined_readings"] > 0,
        "K2_C7S": t["K2_C7S"] == 0 and t["K2_open_joined_rows"] > 0,
        "K3_C7S_equals_C1": t["K3_C7S_differs"] == 0 and t["K3_compared"] > 0,
        "K4_C7S_nothing_hidden": t["K4_C7S_missing"] == 0 and t["K4_readings"] > 0,
        "K6_C7S_places_as_C7": t["K6_C7S_vs_C7_placement"] == 0 and t["K4_readings"] > 0,
        "K5_shipped": all(f.__module__ in ("adaptive_apex.governance.assignments",
                                           "adaptive_apex.governance.dispatcher")
                          for f in (AS.hand, AS.pool, AS.pool_refusal, D.pick_next, D.start_lines)),
    }
    return {"gate": "mc_cl911_897_redo", "R24": R24, "checks": checks, "counts": dict(sorted(t.items())),
            "A2_live": a2, "per_seed": per_seed,
            "verdict": "UNMEASURED" if "unmeasured" in a2 else ("GREEN" if all(checks.values()) else "RED")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, action="append", help="seeds to run (repeatable); default the fixed seeds")
    ap.add_argument("--worlds", type=int, default=25)
    ap.add_argument("--write", action="store_true", help="write the run's record (see --artifact)")
    ap.add_argument("--artifact", default="artifacts/mc_cl911_897_redo.json",
                    help="CL-952: where --write puts the record; the redo's own record is never overwritten by "
                         "the build's run (artifacts/ are append-only)")
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    out = run(seeds, a.worlds)
    out["seeds"], out["worlds_per_seed"] = seeds, a.worlds
    if not a.seed:                            # one fresh seed per run, drawn here and printed
        fresh = random.SystemRandom().randrange(1, 2 ** 31)
        f = run([fresh], a.worlds)
        out["fresh"] = {"seed": fresh, "checks": f["checks"], "counts": f["counts"], "verdict": f["verdict"]}
        if out["verdict"] == "GREEN" and f["verdict"] != "GREEN":
            out["verdict"] = f["verdict"]
    text = json.dumps(out, indent=1, sort_keys=True)
    print(text)
    if a.write:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.artifact)
    return {"GREEN": 0, "RED": 1}.get(out["verdict"], 2)


if __name__ == "__main__":
    raise SystemExit(main())
