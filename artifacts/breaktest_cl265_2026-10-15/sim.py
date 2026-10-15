"""Break test of the CL-265 ruling proposal — see prereg.md beside this file (hashed before the run).

Read-only over the estate: imports the REAL `compute_rung` and constants from
`adaptive_apex/alerts/ask.py` and writes nothing outside the folder given by --out.

  py -3.14 sim.py --runs 100 --seed 265 --out <dir>         one seed
  py -3.14 sim.py --replay-check                            R0: replay reproduces the live rung file
"""
from __future__ import annotations

import argparse
import bisect
import copy
import json
import os
import random
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)
from adaptive_apex.alerts import ask as ASK  # noqa: E402

H = 3600.0
DAY = 86400.0
W = ASK.WINDOW_S
SWEEP = 7 * DAY
PLANTS = 18
HORIZON = 90 * DAY
WARM = (60 * DAY, 150 * DAY)          # L falls after this much history
OPEN = ("ASK", "ASK+FORWARD")
ARMS = ("A", "B", "C", "D", "E", "F")   # F is EXPLORATORY, added after the smoke run, not pre-registered
CASES = ("1_deleted_standdown", "2_deleted_ask", "3a_all_deleted_standdown", "3b_all_deleted_ask",
         "4a_rung_torn", "4b_plants_last_line_torn", "4c_both_torn",
         "5a_rewind_rung_intact", "5b_rewind_rung_deleted")


# ------------------------------------------------------------------ one world
class World:
    def __init__(self, arm):
        self.arm = arm                  # "O" oracle or an arm letter
        self.file = {"rung": "ASK", "reason": "initial", "at": None}  # dict | None | "CORRUPT"
        self.plants = []                # rows {plant, result, at}
        self.ratings = []               # rows {kind: rating, up, at}
        self.asks_n = 0                 # ask + answer rows (counted for the evidence floor)
        self.snap = (0, 0)              # (plant rows, ask-ledger rows) at the newest snapshot
        self.floor = (0, 0)             # F: rows ever seen, out of the tree, never lowered
        self._replay_key = None
        self._replay_val = None

    # the ask-ledger row count the floor compares (asks + answers + ratings)
    def ask_rows(self):
        return self.asks_n + len(self.ratings)

    # -------------------------------------------------------------- the gate's read
    def read(self, now):
        f = self.file
        if isinstance(f, dict):
            return f["rung"]
        unreadable = f == "CORRUPT"
        a = self.arm
        if a in ("O", "A"):
            return "ASK"
        if a == "B":
            return "COMMANDS"
        empty = not self.plants and not self.ratings and not self.asks_n
        if a == "C":
            if unreadable:
                return "COMMANDS"
            if empty:
                return "ASK"
            return "COMMANDS" if self._stand_down_either(now) else "ASK"
        if a == "F" and (len(self.plants) < self.floor[0] or self.ask_rows() < self.floor[1]):
            return "COMMANDS"
        if a in ("D", "E", "F"):
            if a == "E" and (len(self.plants) < self.snap[0] or self.ask_rows() < self.snap[1]):
                return "COMMANDS"
            if empty:
                return "ASK"
            return self._replay(now)
        raise ValueError(a)

    def _stand_down_either(self, now):
        for lo, hi in ((now - W, now), (now - 2 * W, now - W)):
            if ASK.plants_green(self.plants, lo, hi):
                return True
            ups, downs = ASK._window_ratings(self.ratings, lo, hi)
            if ups + downs >= ASK.MIN_RATED_DOWN and downs / (ups + downs) > ASK.DOWN_SHARE:
                return True
        return False

    def _replay(self, now):
        times = sorted({r["at"] for r in self.plants if r["at"] < now})
        key = (len(self.plants), len(self.ratings), times[-1] if times else None)
        if key == self._replay_key:
            return self._replay_val
        rung = "ASK"
        for t in times:
            rung, _ = ASK.compute_rung(self.ratings, self.plants, now=t, current=rung)
        self._replay_key, self._replay_val = key, rung
        return rung

    # -------------------------------------------------------------- loop_alerts' sweep
    def sweep(self, t, results):
        for i, green in enumerate(results):
            self.plants.append({"plant": f"p{i}", "result": "GREEN" if green else "RED", "at": t})
        current = self.read(t)
        rung, reason = ASK.compute_rung(self.ratings, self.plants, now=t, current=current)
        if rung != current:
            self.file = {"rung": rung, "reason": reason, "at": t}


# ------------------------------------------------------------------ the draws
def draw_run(rng, g, lam, r_rate):
    """Common random numbers: every event of the run, before any world reacts to it."""
    end = WARM[1] + HORIZON + 7 * DAY
    good = rng.random() < 0.5
    up_p = 0.95 if good else 0.4
    sweeps = []
    t = rng.uniform(0, SWEEP)
    while t < end:
        sweeps.append((t, [rng.random() < g for _ in range(PLANTS)]))
        t += SWEEP
    opps = []
    t = 0.0
    while True:
        t += rng.expovariate(lam / DAY)
        if t >= end:
            break
        opps.append((t, rng.random() < r_rate, rng.random() < up_p))
    snaps = []
    t = rng.uniform(0, SWEEP)
    while t < end:
        snaps.append(t)
        t += SWEEP
    return {"sweeps": sweeps, "opps": opps, "snaps": snaps, "good": good, "end": end}


def events(run, lo, hi):
    ev = [(t, 0, ("sweep", res)) for t, res in run["sweeps"] if lo <= t < hi]
    ev += [(t, 1, ("ask", rated, up)) for t, rated, up in run["opps"] if lo <= t < hi]
    ev += [(t, 2, ("snap",)) for t in run["snaps"] if lo <= t < hi]
    ev.sort(key=lambda e: (e[0], e[1]))
    return ev


def step(w, ev, trace):
    t, _, e = ev
    if e[0] == "sweep":
        w.sweep(t, e[1])
    elif e[0] == "ask":
        if w.read(t) in OPEN:
            w.asks_n += 2                              # the ask row and its answer
            if e[1]:
                w.ratings.append({"kind": "rating", "up": e[2], "at": t + H})
    else:
        w.snap = (len(w.plants), w.ask_rows())
    w.floor = (max(w.floor[0], len(w.plants)), max(w.floor[1], w.ask_rows()))
    if trace is not None:
        trace.append((t, w.read(t) in OPEN))


# ------------------------------------------------------------------ the losses
def lose(w, case, L, k_days):
    if case in ("1_deleted_standdown", "2_deleted_ask"):
        w.file = None
    elif case.startswith("3"):
        w.file, w.plants, w.ratings, w.asks_n = None, [], [], 0
    elif case == "4a_rung_torn":
        w.file = "CORRUPT"
    elif case == "4b_plants_last_line_torn":
        if w.plants:
            w.plants.pop()                              # `_read` skips the torn last line
    elif case == "4c_both_torn":
        w.file = "CORRUPT"
        if w.plants:
            w.plants.pop()
    elif case.startswith("5"):
        cut = L - k_days * DAY
        w.plants = [r for r in w.plants if r["at"] < cut]
        n_before = len(w.ratings)
        w.ratings = [r for r in w.ratings if r["at"] < cut]
        w.asks_n = int(w.asks_n * (len(w.ratings) / n_before)) if n_before else w.asks_n // 2
        if case == "5b_rewind_rung_deleted":
            w.file = None
    w._replay_key = None


def wants(case, oracle_open):
    if case in ("1_deleted_standdown", "3a_all_deleted_standdown"):
        return not oracle_open
    if case in ("2_deleted_ask", "3b_all_deleted_ask"):
        return oracle_open
    return True


# ------------------------------------------------------------------ one run, every case and arm
def run_one(rng, g, lam, r_rate):
    run = draw_run(rng, g, lam, r_rate)
    k_days = rng.choice((7, 21, 35))
    L0 = rng.uniform(*WARM)
    base = World("O")
    for ev in events(run, 0.0, L0):
        step(base, ev, None)
    out = {}
    # the oracle after L0, and the first instant >= L0 that suits each case
    for case in CASES:
        pre = copy.deepcopy(base)
        evs = events(run, L0, run["end"])
        L = None
        if wants(case, pre.read(L0) in OPEN):
            L = L0
        else:                                           # walk forward to the first suitable sweep
            for ev in evs:
                step(pre, ev, None)
                if ev[2][0] == "sweep" and wants(case, pre.read(ev[0] + 1) in OPEN):
                    L = ev[0] + 1
                    break
            if L is None or L > WARM[1] + 30 * DAY:
                out[case] = None
                continue
        hi = L + HORIZON
        post = events(run, L, hi)
        traces = {}
        for arm in ("O",) + ARMS:
            w = copy.deepcopy(pre)
            w.arm = arm
            if arm != "O":
                lose(w, case, L, k_days)
            tr = [(L, w.read(L) in OPEN)]
            for ev in post:
                step(w, ev, tr)
            traces[arm] = tr
        out[case] = {arm: measure(traces["O"], traces[arm], L, hi) for arm in ARMS}
        out[case]["O_reach"] = reach(traces["O"])
    return out


def at(trace, t):
    i = bisect.bisect_right([x[0] for x in trace], t) - 1
    return trace[max(i, 0)][1]


def measure(o, a, lo, hi):
    pts = sorted({lo, hi} | {t for t, _ in o if lo <= t <= hi} | {t for t, _ in a if lo <= t <= hi})
    wo = wc = 0.0
    for s, e in zip(pts, pts[1:]):
        oo, aa = at(o, s), at(a, s)
        if aa and not oo:
            wo += e - s
        elif oo and not aa:
            wc += e - s
    return {"wrong_open_h": wo / H, "wrong_closed_h": wc / H, "reach": reach(a)}


def reach(trace):
    """None if never closed after L; else whether it read open again after first closing."""
    closed = False
    for _, op in trace:
        if not op:
            closed = True
        elif closed:
            return True
    return False if closed else None


# ------------------------------------------------------------------ R0
def replay_check():
    root = REPO
    plants = ASK.plant_rows(root)
    asks = ASK.asks(root)
    w = World("D")
    w.plants, w.ratings = plants, [r for r in asks if r.get("kind") == "rating"]
    w.asks_n = len(asks)
    w.file = None
    now = max(r["at"] for r in plants) + 1
    live = ASK.read_rung(root)["rung"]
    got = w._replay(now)
    return {"live_file": live, "replayed": got, "reproduces": live == got,
            "plant_rows": len(plants), "sweeps": len({r['at'] for r in plants}),
            "ask_rows": len(asks), "ratings": len(w.ratings)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=100)
    ap.add_argument("--seed", type=int, default=265)
    ap.add_argument("--out")
    ap.add_argument("--replay-check", action="store_true")
    a = ap.parse_args()
    if a.replay_check:
        print(json.dumps(replay_check(), indent=1))
        return
    rows = []
    for g in (0.002, 0.01, 0.03):
        for lam in (0.3, 2.0):
            for r_rate in (0.0, 0.5):
                rng = random.Random(f"{a.seed}|{g}|{lam}|{r_rate}")
                for i in range(a.runs):
                    rows.append({"g": g, "lam": lam, "r": r_rate, "i": i,
                                 "cases": run_one(rng, g, lam, r_rate)})
        print("g", g, "done", file=sys.stderr)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, f"runs_seed{a.seed}.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    print("wrote", len(rows), "runs")


if __name__ == "__main__":
    main()
