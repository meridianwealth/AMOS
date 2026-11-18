r"""CL-767 STEP 4 (F119, session A10): the pre-registered simulation for the
parked-viewer reading of addendum 1147. Committed with research note section
16 BEFORE its first run; its results cite that commit.

THE MODEL. Sessions under ONE declared name live through seeded events:
  open      a new interactive window, working
  bg        a working window is backgrounded: it becomes a PARKED terminal
            (kind interactive, parkedJobId = j) and a bg entry with jobId j
            starts, working
  respawn   a bg entry is replaced by a new pid and a NEW job id; the parked
            terminal's parkedJobId is NOT updated (measured 2026-11-18)
  detach    a parked terminal becomes a working window again. World C clears
            its parkedJobId; world K KEEPS it (adversarial: undocumented)
  close     an entry goes away
  act       a random WORKING entity attempts a route act (commit, claim, close)

Each act is decided by the option under test, through session_identity's own
`reading(..., refuse_namesakes=True)` for O1 (the shipped code), and by
stand-ins for O4 (every namesake counts) and O2 (parked id equals the
actor's job). No wall clock is read; every draw comes from a seeded RNG.

THE MEASURES.
  collision        an ALLOWED act while another entity that landed an allowed
                   act within the last WINDOW steps is still alive and working
                   (what 1147 exists to prevent); counted once per run
  false refusal    an act REFUSED while the actor is the only working entity
                   under the name (what CL-767 is about)

Run:  py -3.14 scripts/mc_cl767.py            (seeds 7, 11, 767 and 31117)
"""
from __future__ import annotations

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from adaptive_apex.governance import session_identity as SI  # noqa: E402

R24 = {
    "red": [
        "O4, the status quo (every namesake counts): false refusals > 0, the defect reproduced",
        "O2, parked id == actor job: false refusals > 0 once a respawn occurs",
    ],
    "green": "O1 as built (b26aa65e): a non-bg entry carrying parkedJobId is a viewer, uncounted "
             "unless the actor is itself parked",
    "decision": "CONFIRM O1 iff H1 (collisions 0, world C) and H1b (collisions 0, world K) hold on "
                "EVERY seed, H2 (O1 false refusals 0, both worlds) holds, and the plants H3 and H4 are "
                "RED (else the model does not reach the case and no verdict is read). Any O1 collision "
                "OVERTURNS the recommendation: back to step 3",
}

SEEDS = (7, 11, 767, 31117)
RUNS = 2000          # chosen a priori: 2000 x 60 steps gives over 10^5 acts per seed and world
STEPS = 60
WINDOW = 5           # chosen a priori: the steps one landing spans (dry run, commit, sync)
P = {"open": 0.08, "bg": 0.10, "respawn": 0.06, "detach": 0.05, "close": 0.06, "act": 0.65}
NAME = "N"


class World:
    def __init__(self, rng: random.Random, keep_parked_on_detach: bool):
        self.rng, self.keep = rng, keep_parked_on_detach
        self.pid, self.job = 100, 0
        self.ents = {}   # pid -> dict(kind, job, parked, working)
        self.open()

    def _new_pid(self):
        self.pid += 1
        return self.pid

    def _new_job(self):
        self.job += 1
        return f"j{self.job}"

    def open(self):
        self.ents[self._new_pid()] = {"kind": "interactive", "job": None, "parked": None, "working": True}

    def working(self):
        return [p for p, e in self.ents.items() if e["working"]]

    def step(self, op):
        r = self.rng
        win = [p for p, e in self.ents.items() if e["kind"] == "interactive" and e["working"]]
        bgs = [p for p, e in self.ents.items() if e["kind"] == "bg"]
        parked = [p for p, e in self.ents.items() if e["parked"] and not e["working"]]
        if op == "open":
            self.open()
        elif op == "bg" and win:
            p = r.choice(win)
            j = self._new_job()
            self.ents[p].update(parked=j, working=False)
            self.ents[self._new_pid()] = {"kind": "bg", "job": j, "parked": None, "working": True}
        elif op == "respawn" and bgs:
            p = r.choice(bgs)
            e = self.ents.pop(p)
            self.ents[self._new_pid()] = dict(e, job=self._new_job())
        elif op == "detach" and parked:
            p = r.choice(parked)
            self.ents[p].update(working=True, parked=self.ents[p]["parked"] if self.keep else None)
        elif op == "close" and len(self.ents) > 1:
            del self.ents[r.choice(sorted(self.ents))]

    def entries(self, strip_parking=False):
        return [SI.Entry(f"{p}.json", p, NAME, "user", f"s{p}", 1, "cli", kind=e["kind"],
                         job_id=e["job"],
                         parked_job_id=None if strip_parking else e["parked"])
                for p, e in self.ents.items()]


def allowed(option: str, w: World, actor: int) -> bool:
    if option == "O1":
        r = SI.reading(NAME, w.entries(), [9, actor, 1], lambda e: True, refuse_namesakes=True)
        return r.refusal is None
    if option == "O4":
        r = SI.reading(NAME, w.entries(strip_parking=True), [9, actor, 1], lambda e: True,
                       refuse_namesakes=True)
        return r.refusal is None
    if option == "O2":
        a = w.ents[actor]
        others = [p for p, e in w.ents.items() if p != actor
                  and not (e["parked"] and e["kind"] != "bg" and e["parked"] == a["job"])]
        return not others
    raise ValueError(option)


def run(seed: int, option: str, keep: bool):
    rng = random.Random(f"{seed}:{option}:{keep}")
    acts = collisions = false_refusals = 0
    for _ in range(RUNS):
        w = World(rng, keep)
        recent = []      # (step, actor) of allowed acts
        hit = False
        for t in range(STEPS):
            op = rng.choices(list(P), weights=list(P.values()))[0]
            if op != "act":
                w.step(op)
                continue
            wk = w.working()
            if not wk:
                continue
            actor = rng.choice(wk)
            acts += 1
            ok = allowed(option, w, actor)
            if not ok and len(wk) == 1:
                false_refusals += 1
            if ok:
                # a collision: another entity that landed an act inside the window is STILL
                # alive and working now (two that never overlapped are not a collision)
                recent = [(s, a) for (s, a) in recent if t - s < WINDOW]
                if any(a != actor and a in w.ents and w.ents[a]["working"] for (_s, a) in recent) \
                        and not hit:
                    collisions += 1
                    hit = True
                recent.append((t, actor))
    return acts, collisions, false_refusals


def main() -> int:
    verdict = True
    for seed in SEEDS:
        res = {(o, k): run(seed, o, k) for o in ("O1", "O2", "O4") for k in (False, True)}
        print(f"seed {seed}")
        for (o, k), (acts, col, fr) in sorted(res.items()):
            print(f"  {o} world {'K' if k else 'C'}: acts {acts}, runs with a collision {col}, false refusals {fr}")
        h1 = res[("O1", False)][1] == 0
        h1b = res[("O1", True)][1] == 0
        h2 = res[("O1", False)][2] == 0 and res[("O1", True)][2] == 0
        h3 = res[("O4", False)][2] > 0                       # plant: the defect reproduced
        h4 = res[("O2", False)][2] > 0                       # plant: equality misses a respawn
        print(f"  H1 {h1}  H1b {h1b}  H2 {h2}  plants: H3 RED {h3}  H4 RED {h4}")
        verdict &= h1 and h1b and h2 and h3 and h4
    print("VERDICT:", "CONFIRM O1" if verdict else "NOT CONFIRMED: read the hypotheses above")
    return 0 if verdict else 1


if __name__ == "__main__":
    raise SystemExit(main())
