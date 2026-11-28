"""MC gate for F160 / CL-911, CL-897: a pooling the dispatcher reads, and start lines read at print time,
simulated THROUGH THE SHIPPED PATH (`dispatcher.pick_next`, `dispatcher.start_lines`, and the board's own writers
`assignments.hand`, `pool`, `unpool`, `release`, `close`, `add_row`, `record_ruled` on a scratch board).

Pre-registered in research/R-CL911-CL897-pooled-and-stale-holds.md (commit da081ba3) before this script existed.

THE WORLD (R1, each figure's basis; every probability is E, chosen a priori, none fitted): 6 to 14 batch
clusters, each in a wave of its own in a shuffled build order; 2 to 5 sessions; one cluster ALONE in a world with
p 1/3; a non-ALONE cluster ruling-blocked with p 0.2. 30 steps, three to a day (the board's rows carry a date and
no time, so steps of one day cannot be ordered by it, as on the live board). Each step is one act, drawn with the
weights in `ACTS`: a session SUBMITS the close of a hand it is building and the dispatcher hands it the next pick;
a queued close FINISHES; a ROW joins an open hand; a blocked row is RULED; the coordinator POOLS a cluster (its
open hand released at once with p 0.6, otherwise two steps later, the live order of 2026-11-19); or UNPOOLS one.
The stores give the shape only (hands at close submits, an ALONE hand holds the batch, holds written into the
hand row); no rate is taken from them.

POLICIES, on the same drawn script, each on its own scratch board:
  NEW  the shipped path: a pooling writes `pooled`, the pick reads `fold_pooled`, start lines get the queue.
  OLD  HEAD 31d02c64 reproduced as the plant: a pooling is its release and nothing more, the pick is not told,
       and start lines are printed with no close queue.

INVARIANTS (pre-registered; counts of a forbidden event, any non-zero under NEW is RED):
  I1 no hand of a cluster is written while it is pooled, by the dispatcher or by a direct hand. OLD above 0.
  I2 a pooled ALONE cluster with an OPEN hand never makes a pick research-only. OLD above 0.
  I3 with no cluster pooled, NEW's pick equals the pick made without the pooled record, on the same board.
  I4 a cluster unpooled is picked whenever the pick without the record would pick it, and is handed again at
     least once over the run (an un-remove that works).
  I5 no YOUR NEXT CLUSTER line carries the build-order hold words when no ALONE holder its row names is
     building. OLD above 0.
  I6 no YOUR NEXT CLUSTER line for a hand whose close is QUEUED or RUNNING and which no row joined on or after
     the submit day. OLD above 0.
  I7 a hand whose named ALONE holder IS still building keeps the hold words and the carry words.
  I8 every OPEN dispatched hand is on a YOUR NEXT CLUSTER line or on the closing line.
  I9 the policies call the shipped functions.
The oracle for I5 to I8 is this script's own reading of the board rows and the jobs, not `hold_reading` or
`close_standing`, so the shipped readers are checked against an independent one.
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
        "OLD, HEAD 31d02c64 reproduced: a pooling is only a release, so I1 counts hands of a pooled cluster "
        "(> 0) and I2 counts picks held to research by a pooled ALONE cluster (> 0); start lines printed with no "
        "close queue, so I5 counts stale build-order hold words (> 0) and I6 lines for queued hands (> 0).",
    ],
    "green": [
        "NEW, the shipped path: 0 hands of a pooled cluster by any route, 0 picks held by a pooled ALONE "
        "cluster, picks identical to the unpooled pick wherever nothing is pooled, every unpooled cluster picked "
        "when its turn comes, 0 stale hold words, 0 lines for queued hands, no standing hold dropped and no open "
        "hand left off the lines.",
    ],
    "same_path": (
        "Every world's script of acts is drawn once and both policies run it, each on its own scratch board "
        "through the same board writers and the same pick_next and start_lines; OLD differs only in not writing "
        "the pooled event, not passing the pooled record and not passing the close queue."),
    "seeds": {
        "fixed": [20261120 + i for i in range(40)],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
}

ACTS = (("submit", 0.45), ("finish", 0.12), ("row", 0.10), ("rule", 0.10), ("pool", 0.13), ("unpool", 0.10))
STEPS = 30
DAY0 = dt.date(2026, 11, 1)
_HOLDER = re.compile(r"([A-Za-z0-9-]+(?:, [A-Za-z0-9-]+)*) is ALONE and building")


def draw(rng: random.Random, w: int) -> dict:
    n = rng.randint(6, 14)
    keys = [f"W{w}C{i}" for i in range(n)]
    order = keys[:]
    rng.shuffle(order)
    alone = {keys[rng.randrange(n)]} if rng.random() < 1 / 3 else set()
    blocked = {k: [f"CL-{9000 + i}"] for i, k in enumerate(keys) if k not in alone and rng.random() < 0.2}
    acts = []
    for _ in range(STEPS):
        u, kind = rng.random(), ACTS[-1][0]
        for name, p in ACTS:
            if u < p:
                kind = name
                break
            u -= p
        acts.append((kind, rng.random(), rng.random()))
    return {"keys": keys, "waves": [[k] for k in order], "alone": alone, "blocked": blocked,
            "sessions": [f"S{j}" for j in range(rng.randint(2, 5))], "acts": acts,
            "rows": {k: [f"CL-{1000 + i}"] for i, k in enumerate(keys)}}


def _pick_of(seq, u):
    seq = list(seq)
    return seq[min(int(u * len(seq)), len(seq) - 1)] if seq else None


def simulate(world: dict, new: bool, root: str) -> Counter:
    c: Counter = Counter()
    keys, waves, alone = world["keys"], world["waves"], set(world["alone"])
    blocked = {k: list(v) for k, v in world["blocked"].items()}
    batch = D.Batch("B-SIM", "2026-11-01", tuple(keys), "yes", D.BATCH_WRITER)
    jobs: dict = {}
    finished, truth, tracked, owed = set(), set(), set(), {}

    def board():
        events = AS._rows(AS.ledger_path(root))
        return events, AS.fold(events)

    def pick(state, with_record: bool):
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

    for step, (kind, u1, u2) in enumerate(world["acts"]):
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
                p = pick(state, new)
                bld = [k for k in D.building(state, jobs) if k in alone]
                if p.research_only and p.hold == "order" and bld and all(k in truth for k in bld):
                    c["I2"] += 1
                if new:
                    ref = pick(state, False)
                    if truth:
                        c["picks_with_a_pooling"] += 1
                    else:
                        c["I3_compared"] += 1
                        if (p.cluster, p.research_only, p.hold) != (ref.cluster, ref.research_only, ref.hold):
                            c["I3"] += 1
                    if ref.cluster in tracked and ref.cluster not in truth and p.cluster != ref.cluster:
                        c["I4"] += 1
                if p.cluster:
                    AS.hand(p.cluster, s, by=D.SUBMIT_BY.format(session=s, job=f"J{step}"), on=day,
                            rows=world["rows"][p.cluster], root=root, why=D.hand_why(batch, p), tree="wt",
                            jobs=jobs)
                    c["hands"] += 1
                    if p.cluster in truth:
                        c["I1"] += 1
                    if p.cluster in tracked:
                        c["I4_handed_again"] += 1
                        tracked.discard(p.cluster)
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
        elif kind == "rule":
            k = _pick_of(sorted(blocked), u1)
            if k is not None:
                AS.record_ruled(k, blocked[k][0], addendum=str(1000 + step), by=D.BATCH_WRITER, on=day,
                                root=root)
                del blocked[k]
        elif kind == "pool":
            cand = sorted(k for k in keys if k not in finished and k not in truth)
            pref = [k for k in cand if k in alone]
            k = pref[0] if pref and u2 < 0.5 else _pick_of(cand, u1)
            if k is not None:
                truth.add(k)
                tracked.discard(k)
                if new:
                    AS.pool(k, ruling="60393503", quote="yes", by=D.BATCH_WRITER, on=day, why="sim",
                            actor=D.BATCH_WRITER, known=keys, root=root)
                    try:                      # I1, the direct route: the assistant's own typed hand
                        AS.hand(k, "S-DIRECT", by=D.BATCH_WRITER, on=day, rows=world["rows"][k], root=root,
                                jobs=jobs)
                        c["I1"] += 1
                    except AS.AssignmentRefused:
                        c["direct_hands_refused"] += 1
                if u2 < 0.6:
                    release(k, day, state)
                else:
                    owed[k] = step + 2
        elif kind == "unpool":
            k = _pick_of(sorted(truth), u1)
            if k is not None:
                truth.discard(k)
                if new:
                    AS.unpool(k, ruling="addendum 1400", quote="run it", by=D.BATCH_WRITER, on=day, why="sim",
                              actor=D.BATCH_WRITER, known=keys, root=root)
                    tracked.add(k)
                    c["unpooled"] += 1
        # ---- the start lines, read by every session after every step, against this script's own oracle
        events, state = board()
        if new and set(AS.fold_pooled(events)) != truth:
            c["I1"] += 1                      # the board's pooled record must BE the truth
        building = D.building(state, jobs)
        for s in world["sessions"]:
            lines = D.start_lines(events, s, jobs=jobs) if new else D.start_lines(events, s)
            for r in D.dispatched_hands(events, s):
                k = r["cluster"]
                a = state[k][-1]
                c["open_dispatched_hand_readings"] += 1
                nxt = next((ln for ln in lines if ln.startswith(f"YOUR NEXT CLUSTER: {k},")), None)
                closing = any(ln.startswith("CLOSE SUBMITTED") and f" {k} (" in ln for ln in lines)
                if nxt is None and not closing:
                    c["I8"] += 1
                act = [j for j in jobs.values() if j.hand == a.key and j.state in CQ.ACTIVE]
                if act:
                    sub = max(j.submitted for j in act)[:10]
                    joined = [e for e in a.events if e.get("event") == "row_added" and e.get("on", "") >= sub]
                    if not joined:
                        c["queued_hand_readings"] += 1
                        if nxt is not None:
                            c["I6"] += 1
                why = r.get("why") or ""
                if D.ORDER_HOLD in why and nxt is not None:
                    m = _HOLDER.search(why)
                    live = bool(m) and any(n in building for n in m.group(1).split(", "))
                    c["order_hold_readings_live" if live else "order_hold_readings_ended"] += 1
                    if not live and D.ORDER_HOLD in nxt:
                        c["I5"] += 1
                    if live and not (D.ORDER_HOLD in nxt and D.CARRY_WORDS in nxt):
                        c["I7"] += 1
    return c


def run(seeds, worlds: int) -> dict:
    tot = {"NEW": Counter(), "OLD": Counter()}
    per_seed = {}
    with tempfile.TemporaryDirectory(prefix="mc911_") as tmp:
        for seed in seeds:
            rng = random.Random(seed)
            mine = {"NEW": Counter(), "OLD": Counter()}
            for w in range(worlds):
                world = draw(rng, w)
                for name in ("NEW", "OLD"):
                    root = str(Path(tmp) / f"{seed}_{w}_{name}")
                    mine[name] += simulate(world, name == "NEW", root)
            for name in mine:
                tot[name] += mine[name]
            per_seed[str(seed)] = {n: {k: mine[n][k] for k in ("I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8")}
                                   for n in mine}
    new, old = tot["NEW"], tot["OLD"]
    checks = {
        "I1_new_hands_of_a_pooled_cluster": new["I1"] == 0 and new["direct_hands_refused"] > 0,
        "I1_plant_red": old["I1"] > 0,
        "I2_new_picks_held_by_a_pooled_alone": new["I2"] == 0,
        "I2_plant_red": old["I2"] > 0,
        "I3_nothing_else_moved": new["I3"] == 0 and new["I3_compared"] > 0,
        "I4_unpool_works": new["I4"] == 0 and new["I4_handed_again"] > 0,
        "I5_new_stale_hold_words": new["I5"] == 0 and new["order_hold_readings_ended"] > 0,
        "I5_plant_red": old["I5"] > 0,
        "I6_new_lines_for_queued_hands": new["I6"] == 0 and new["queued_hand_readings"] > 0,
        "I6_plant_red": old["I6"] > 0,
        "I7_no_standing_hold_dropped": new["I7"] == 0 and new["order_hold_readings_live"] > 0,
        "I8_no_open_hand_hidden": new["I8"] == 0 and new["open_dispatched_hand_readings"] > 0,
        "I9_shipped_functions": (D.pick_next.__module__ == "adaptive_apex.governance.dispatcher"
                                 and D.start_lines.__module__ == "adaptive_apex.governance.dispatcher"
                                 and AS.hand.__module__ == "adaptive_apex.governance.assignments"
                                 and AS.pool.__module__ == "adaptive_apex.governance.assignments"),
    }
    return {"gate": "mc_cl911_897_pool_and_holds", "R24": R24, "checks": checks,
            "NEW": dict(sorted(new.items())), "OLD": dict(sorted(old.items())), "per_seed": per_seed,
            "verdict": "GREEN" if all(checks.values()) else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, action="append", help="a fresh seed (repeatable); default the fixed seeds")
    ap.add_argument("--worlds", type=int, default=25)
    ap.add_argument("--write", action="store_true", help="write artifacts/mc_cl911_897_pool_and_holds.json")
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    out = run(seeds, a.worlds)
    out["seeds"] = seeds
    out["worlds_per_seed"] = a.worlds
    text = json.dumps(out, indent=1, sort_keys=True)
    print(text)
    if a.write:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", "artifacts/mc_cl911_897_pool_and_holds.json")
    return 0 if out["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
