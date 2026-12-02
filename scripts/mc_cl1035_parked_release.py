"""MC gate for F160 / CL-1035 (session A5): a release PARKED on what it waits for, simulated THROUGH THE SHIPPED
PATH (`assignments.hand`, `release(waits_on=, open_rows=)`, `record_ruled`, `parked_reading`;
`dispatcher.pick_next(parked=)`) on scratch boards.

Pre-registered in research/R-CL1035-parked-release.md, section "Pre-registration", committed with this script and
before any scored run.

THE WORLD (E, chosen a priori, none fitted): 6 to 12 clusters in one batch, 1 to 3 rows each; 2 to 5 sessions;
40 steps. Each cluster's hidden TRUTH: buildable (p 0.45), waiting on a ruling (0.2), on his act (0.15), or on a
peer cluster (0.2; the peer is a buildable cluster). Each step one act: submit 0.55 (a free session takes the pick
and works it: a buildable cluster is built and finished; a waiting one is released), wake 0.20 (one waiting
cluster becomes buildable: a ruling's wake is recorded `ruled` on the board with p 0.8, an act's with p 0.6, the
rest are wakes NOBODY RECORDED, the lost-wakeup case), leave 0.25 (a session holding a buildable cluster gives it
back for a session reason, a plain release). A peer wait wakes when its peer finishes.

ARMS, each on its OWN scratch board, replaying the same drawn acts:
  S   today: every release is plain.
  P   the build: a release of a waiting cluster is parked on its true wait (R-CLn-1 / act: / the peer key);
      a session-reason release stays plain.
  H3  every release parks (the "default park" candidate), a session-reason one on 'act: session left'.
  H2  inference only: no park; the pick's `blocked` also holds every ruling-waiting cluster (the sitting widened).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import assignments as AS  # noqa: E402
from adaptive_apex.governance import dispatcher as D  # noqa: E402

R24 = {
    "red": [
        "S (a plain release, today) re-hands a cluster already released as waiting (bounces > 0); H3 (park every "
        "release) refuses a wanted re-hand of a cluster given back for a session reason (> 0); H2 (the sitting "
        "widened, no park) still bounces clusters waiting on his act or a peer (> 0).",
    ],
    "green": [
        "P bounces 0 clusters already released as waiting while the record is unmoved; P keeps 0 clusters parked "
        "after a RECORDED wake (no starvation); P refuses 0 wanted re-hands; every pick that hands nothing names "
        "every standing park in its why (0 unnamed).",
    ],
    "same_path": (
        "One drawn act script per world, replayed on one scratch board per arm through the shipped writers, "
        "parked_reading and pick_next; H2 differs only in the blocked map it passes."),
    "seeds": {
        "fixed": [1035, 20261202],
        "fresh": "one per run, drawn from the OS and printed; or --seed",
    },
}

ARMS = ("S", "P", "H3", "H2")
ACTS = (("submit", 0.55), ("wake", 0.20), ("leave", 0.25))


def draw(rng: random.Random) -> dict:
    n = rng.randint(6, 12)
    keys = [f"F{900 + i}-SIM" for i in range(n)]
    rows, nxt = {}, 1
    for k in keys:
        m = rng.randint(1, 3)
        rows[k] = [f"CL-{nxt + j}" for j in range(m)]
        nxt += m
    truth = {}
    for k in keys:
        u = rng.random()
        truth[k] = "build" if u < 0.45 else "ruling" if u < 0.65 else "act" if u < 0.80 else "peer"
    builds = [k for k in keys if truth[k] == "build"]
    peer = {}
    for k in keys:
        if truth[k] == "peer":
            if builds:
                peer[k] = rng.choice(builds)
            else:
                truth[k] = "ruling"
    acts = []
    for _ in range(40):
        u, c = rng.random(), 0.0
        for name, w in ACTS:
            c += w
            if u < c:
                break
        acts.append((name, rng.random(), rng.random()))
    return {"keys": keys, "rows": rows, "truth": truth, "peer": peer,
            "sessions": [f"S{i}" for i in range(rng.randint(2, 5))], "acts": acts}


def _pick_of(seq, u):
    return seq[min(int(u * len(seq)), len(seq) - 1)] if seq else None


def simulate(world: dict, arm: str, root: str) -> Counter:
    AS.ledger_path = (lambda root_=None, _r=root: AS.store_dir(root_ or _r) / AS.LEDGER_NAME)
    c = Counter()
    keys, rows = world["keys"], world["rows"]
    truth = dict(world["truth"])
    waiting = {k for k in keys if truth[k] != "build"}
    finished: set = set()
    holder: dict = {}                       # session -> cluster
    released_waiting: set = set()           # released as waiting, record unmoved since (the bounce oracle)
    session_released: set = set()           # given back for a session reason, still buildable
    recorded_wake: set = set()
    unrecorded_wake: set = set()
    batch = D.Batch("B-SIM", "2026-12-02", tuple(keys), "yes", D.BATCH_WRITER)
    ones = {k: 1 for k in keys}
    day = "2026-12-02"

    def open_now():
        return {r for k in keys if k not in finished for r in rows[k]}

    def parked():
        if arm not in ("P", "H3"):
            return {}
        ev = AS._rows(AS.ledger_path())
        return AS.parked_reading(ev, open_of=lambda k: set(rows[k]) if k not in finished else set(),
                                 finished=finished, open_now=open_now())

    def wake(k, recorded):
        waiting.discard(k)
        truth[k] = "build"
        released_waiting.discard(k)
        if recorded:
            recorded_wake.add(k)
            if not any(h == k for h in holder.values()):
                AS.record_ruled(k, rows[k][0], addendum=9000, by="sim", on=day)
        else:
            unrecorded_wake.add(k)

    for name, u1, u2 in world["acts"]:
        if name == "submit":
            s = _pick_of(world["sessions"], u1)
            if s in holder:                 # the session finishes its buildable hand, then is free
                k = holder.pop(s)
                AS.release(k, by="sim", on=day, why="built (sim close)")
                finished.add(k)
                c["built"] += 1
                for q, pq in world["peer"].items():
                    if pq == k and q in waiting:
                        wake(q, recorded=True)
                continue
            pk = parked()
            blocked = {}
            if arm == "H2":
                blocked = {k: [f"R-CL{rows[k][0][3:]}-1"] for k in waiting if world["truth"][k] == "ruling"
                           and k not in finished}
            p = D.pick_next(batch, [[k for k in keys if k not in finished and k not in blocked]],
                            blocked=blocked, finished=finished, held={v: s_ for s_, v in holder.items()},
                            known=set(keys), tiers=ones, alone=set(), building=set(), gate={3: (1, 2)},
                            parked=pk, researched={k: ["note"] for k in blocked})
            # every standing park is named when nothing is handed
            if p.cluster is None:
                for k in pk:
                    if k not in p.why:
                        c["unnamed_park"] += 1
            # starvation: a recorded wake still parked, a wanted re-hand refused
            for k in pk:
                if k in recorded_wake and k not in finished:
                    c["starved_after_recorded_wake"] += 1
                if k in session_released:
                    c["wanted_refused"] += 1
                if k in unrecorded_wake:
                    c["parked_after_unrecorded_wake"] += 1
            if p.cluster is None or p.research_only:
                continue
            k = p.cluster
            AS.hand(k, s, by="dispatcher at sim", on=day, rows=list(rows[k]), jobs={})
            if k in released_waiting and k in waiting:
                c["bounce"] += 1
                c[f"bounce_{world['truth'][k]}"] += 1
            c["hands"] += 1
            session_released.discard(k)
            if k in waiting:                # nothing buildable: given back
                kw = {}
                if arm in ("P", "H3"):
                    t = truth[k]
                    w = (f"R-CL{rows[k][0][3:]}-1" if t == "ruling" else
                         "act: his account act" if t == "act" else world["peer"][k])
                    kw = {"waits_on": [w], "open_rows": list(rows[k])}
                AS.release(k, by="sim", on=day, why="nothing buildable", **kw)
                released_waiting.add(k)
            else:                           # buildable: the session holds it until its next submit
                holder[s] = k
        elif name == "wake":
            k = _pick_of(sorted(k for k in waiting if world["truth"][k] in ("ruling", "act")), u1)
            if k is None:
                continue
            p_rec = 0.8 if world["truth"][k] == "ruling" else 0.6
            wake(k, recorded=u2 < p_rec)
        else:                               # leave: a session gives back a buildable hand for its own reason
            held_build = sorted(s for s, k in holder.items() if k not in waiting)
            s = _pick_of(held_build, u1)
            if s is None:
                continue
            k = holder.pop(s)
            kw = {"waits_on": ["act: session left"], "open_rows": list(rows[k])} if arm == "H3" else {}
            AS.release(k, by="sim", on=day, why="session reason", **kw)
            session_released.add(k)
    return c


def run(seeds, worlds: int) -> dict:
    tot = {a: Counter() for a in ARMS}
    orig = AS.ledger_path
    try:
        for seed in seeds:
            rng = random.Random(seed)
            for w in range(worlds):
                world = draw(rng)
                for a in ARMS:
                    with tempfile.TemporaryDirectory() as td:
                        tot[a].update(simulate(world, a, td))
    finally:
        AS.ledger_path = orig
    S, P, H3, H2 = (tot[a] for a in ARMS)
    verdict = {
        "red_S_bounces": S["bounce"] > 0,
        "red_H3_refuses_wanted": H3["wanted_refused"] > 0,
        "red_H2_bounces_act_or_peer": (H2["bounce_act"] + H2["bounce_peer"]) > 0,
        "green_P_no_bounce": P["bounce"] == 0,
        "green_P_no_starvation": P["starved_after_recorded_wake"] == 0,
        "green_P_no_wanted_refused": P["wanted_refused"] == 0,
        "green_P_parks_named": P["unnamed_park"] == 0,
    }
    return {"seeds": list(seeds), "worlds_per_seed": worlds, "arms": {a: dict(tot[a]) for a in ARMS},
            "verdict": verdict, "GREEN": all(verdict.values()),
            "stated_limit": {"P_parked_after_unrecorded_wake": P["parked_after_unrecorded_wake"]}}


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--fresh", action="store_true", help="one OS-drawn seed, printed")
    ap.add_argument("--artifact")
    a = ap.parse_args(argv)
    if a.fresh:
        seeds = [random.SystemRandom().randrange(1, 2 ** 31)]
    else:
        seeds = a.seed or list(R24["seeds"]["fixed"])
    out = run(seeds, a.worlds)
    text = json.dumps(out, indent=1, sort_keys=True)
    print(text)
    if a.artifact:
        from adaptive_apex.governance import gate_report
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        gate_report.write_record(text + "\n", a.artifact)     # never over a record that says something else
    print("GATE", "GREEN" if out["GREEN"] else "RED")
    return 0 if out["GREEN"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
