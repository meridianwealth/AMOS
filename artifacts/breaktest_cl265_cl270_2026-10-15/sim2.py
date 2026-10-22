"""CL-270 re-earn paths (Part 2) and the joint question with CL-265's candidate F (Part 3).
See prereg.md beside this file (hashed before any run). Read-only over the estate: imports the REAL
`compute_rung` and `plants_green` from `adaptive_apex/alerts/ask.py`.

  py -3.14 sim2.py --part 2 --runs 100 --seed S --out DIR
  py -3.14 sim2.py --part 3 --runs 100 --seed S --out DIR
"""
from __future__ import annotations

import argparse
import heapq
import json
import os
import random
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)
from adaptive_apex.alerts import ask as ASK  # noqa: E402

H, DAY = 3600.0, 86400.0
W = ASK.WINDOW_S
SWEEP = 7 * DAY
PLANTS = 18
T_END = 270 * DAY
OPEN = ("ASK", "ASK+FORWARD")
G_BAD = 0.10
P_GOOD_TO_BAD, P_BAD_TO_GOOD = 1 / (90 * DAY), 1 / (14 * DAY)
PROB_MAX, PROB_PER = 3, 7 * DAY
PROB_RATED, PROB_UP = 6, 0.9
REARM_GOOD, REARM_BAD = 0.8, 0.2
FIRST_REVIEW, LATER_REVIEW = 2 * DAY, 7 * DAY
LOSS_RATE = 1 / (120 * DAY)


# ------------------------------------------------------------------ draws (common to every path)
def draw(rng, g_good, lam, r):
    q, t, s = [], 0.0, "GOOD"
    while t < T_END:
        q.append((t, s))
        t += rng.expovariate(P_GOOD_TO_BAD if s == "GOOD" else P_BAD_TO_GOOD)
        s = "BAD" if s == "GOOD" else "GOOD"
    sweeps, t = [], rng.uniform(0, SWEEP)
    while t < T_END:
        sweeps.append((t, [rng.random() for _ in range(PLANTS)]))
        t += SWEEP
    opps, t = [], 0.0
    while True:
        t += rng.expovariate(lam / DAY)
        if t >= T_END:
            break
        opps.append((t, rng.random() < r, rng.random()))
    owner = [rng.random() for _ in range(400)]           # review decisions, in order
    delays = [rng.expovariate(1.0) for _ in range(400)]  # unit-mean delays, scaled per use
    losses, t = [], 0.0
    while True:
        t += rng.expovariate(LOSS_RATE)
        if t >= T_END:
            break
        losses.append((t, rng.random() < 0.5, rng.uniform(7, 35)))
    return {"q": q, "sweeps": sweeps, "opps": opps, "owner": owner, "delays": delays,
            "losses": losses, "g": g_good}


def state_at(q, t):
    lo, hi = 0, len(q) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if q[mid][0] <= t:
            lo = mid
        else:
            hi = mid - 1
    return q[lo][1]


def spell_of(q, t):
    """(index, start, end) of the quality spell holding t."""
    for i, (s, st) in enumerate(q):
        e = q[i + 1][0] if i + 1 < len(q) else T_END
        if s <= t < e:
            return i, s, e
    return len(q) - 1, q[-1][0], T_END


# ------------------------------------------------------------------ one path in one world
class Tier:
    def __init__(self, path, d, joint=None):
        self.path, self.d, self.joint = path, d, joint
        self.plants, self.ratings, self.rearms = [], [], []   # the two ledgers (+ re-arm rows)
        self.file = "ASK"                                     # None when lost (Part 3)
        self.cause = None
        self.floor = (0, 0)
        self.floor_closed = False
        self.trace = []                                       # (t, open)
        self.acts = 0
        self.downs = []                                       # stand-down records
        self.ans = []                                         # (t, probation)
        self.prob_times = []
        self.oi = 0                                           # owner draw index
        self.review_at = None
        self.accept_at = None

    # ---- the ledger counts the floor reads
    def rows(self):
        return len(self.plants), len(self.ratings) + len(self.ans) * 2 + len(self.rearms)

    # ---- one sweep's rule, shared by the live loop and the replay
    def step(self, current, t, plants, ratings):
        if self.path == "P1b":          # EXPLORATORY: a re-arm restarts the window
            last = max((x for x in self.rearms if x <= t), default=None)
            if last is not None:
                plants = [p for p in plants if p["at"] > last]
                ratings = [x for x in ratings if x["at"] > last]
        rung, reason = ASK.compute_rung(ratings, plants, now=t, current=current)
        if rung == "COMMANDS" and current == "COMMANDS":
            if self.path == "P2" and self.cause == "plants" and not ASK.plants_green(plants, t - W, t):
                ups, downs = ASK._window_ratings(ratings, t - W, t)
                if not (ups + downs >= ASK.MIN_RATED_DOWN and downs / (ups + downs) > ASK.DOWN_SHARE):
                    return "ASK", "plant-only stand-down lifted after a clean plant window"
            if self.path == "P3":
                pr = [x for x in ratings if x.get("probation") and t - W <= x["at"] < t]
                if len(pr) >= PROB_RATED and sum(x["up"] for x in pr) / len(pr) >= PROB_UP:
                    return "ASK", "re-earned on probation ratings"
        return rung, reason

    def replay(self, t):
        last = max([p["at"] for p in self.plants if p["at"] < t] + [x for x in self.rearms if x < t], default=None)
        key = (len(self.plants), len(self.ratings), len(self.rearms), last)
        if key == getattr(self, "_rk", None):
            return self._rv
        self._rk, self._rv = key, self._replay(t)
        return self._rv

    def _replay(self, t):
        times = sorted({p["at"] for p in self.plants if p["at"] < t} | {x for x in self.rearms if x < t})
        rung = "ASK"
        for s in times:
            if s in self.rearms:
                rung = "ASK"
                continue
            rung, _ = self.step(rung, s, [p for p in self.plants if p["at"] <= s],
                                [x for x in self.ratings if x["at"] < s])
        return rung

    def read(self, t):
        if self.file is not None:
            return self.file
        if self.floor_closed:
            return "COMMANDS"
        return self.replay(t)

    def mark(self, t, before):
        after = self.read(t)
        if (before in OPEN) and after not in OPEN:
            self.downs.append({"at": t, "q": state_at(self.d["q"], t), "open_at": None})
            if self.path in ("P1", "P1b"):
                self._schedule_review(t, FIRST_REVIEW)
        if (before not in OPEN) and after in OPEN and self.downs and self.downs[-1]["open_at"] is None:
            self.downs[-1]["open_at"] = t
        self.trace.append((t, after in OPEN))

    def _delay(self, mean):
        self.di = getattr(self, "di", 0) + 1
        return self.d["delays"][(200 + self.di) % 400] * mean

    def _schedule_review(self, t, mean):
        self.review_at = t + self._delay(mean)

    def owner_draw(self):
        u = self.d["owner"][self.oi % 400]
        self.oi += 1
        return u


def simulate(path, d, part, joint=None):
    tier = Tier(path, d, joint)
    ev = []
    for t, us in d["sweeps"]:
        ev.append((t, 1, "sweep", us))
    for t, rated, u in d["opps"]:
        ev.append((t, 2, "ask", (rated, u)))
    if part == 3:
        for t, deletion, k in d["losses"]:
            ev.append((t, 0, "loss", (deletion, k)))
    heapq.heapify(ev)
    tier.trace.append((0.0, True))
    while ev or tier.review_at is not None or tier.accept_at is not None:
        nxt = ev[0][0] if ev else T_END
        if tier.review_at is not None and tier.review_at <= nxt and tier.review_at < T_END:
            t = tier.review_at
            tier.review_at = None
            before = tier.read(t)
            tier.acts += 1
            if joint == "J1" and tier.floor_closed:                     # one act accepts the floor too
                tier.floor_closed = False
                tier.floor = tier.rows()
            if tier.read(t) == "COMMANDS":
                good = state_at(d["q"], t) == "GOOD"
                if tier.owner_draw() < (REARM_GOOD if good else REARM_BAD):
                    tier.rearms.append(t)
                    tier.file = "ASK"
                    tier.cause = None
                else:
                    tier._schedule_review(t, LATER_REVIEW)
            tier.mark(t, before)
            continue
        if tier.accept_at is not None and tier.accept_at <= nxt and tier.accept_at < T_END:
            t = tier.accept_at
            tier.accept_at = None
            before = tier.read(t)
            tier.acts += 1
            tier.floor_closed = False
            tier.floor = tier.rows()
            tier.mark(t, before)
            continue
        if not ev:
            break
        t, _, kind, x = heapq.heappop(ev)
        before = tier.read(t)
        if kind == "sweep":
            g = d["g"] if state_at(d["q"], t) == "GOOD" else G_BAD
            for i, u in enumerate(x):
                tier.plants.append({"plant": f"p{i}", "result": "GREEN" if u < g else "RED", "at": t})
            cur = tier.read(t)
            new, reason = tier.step(cur, t, tier.plants, tier.ratings)
            if new != cur:
                tier.file = new
                if new == "COMMANDS":
                    tier.cause = "plants" if reason.startswith("plant") else "ratings"
        elif kind == "ask":
            rated, u = x
            op = before in OPEN
            prob = False
            if not op and path == "P3" and not (part == 3 and tier.floor_closed):
                recent = [s for s in tier.prob_times if t - PROB_PER <= s]
                if len(recent) < PROB_MAX:
                    prob = True
                    tier.prob_times.append(t)
            if op or prob:
                tier.ans.append((t, prob))
                if rated:
                    up_p = 0.95 if state_at(d["q"], t) == "GOOD" else 0.40
                    tier.ratings.append({"kind": "rating", "up": u < up_p, "at": t + H, "probation": prob})
                    if prob:
                        tier.acts += 1                                  # a tap the owner gave
        elif kind == "loss":
            deletion, k = x
            if deletion:
                tier.plants, tier.ratings, tier.ans, tier.rearms = [], [], [], []
            else:
                cut = t - k * DAY
                tier.plants = [p for p in tier.plants if p["at"] < cut]
                tier.ratings = [r for r in tier.ratings if r["at"] < cut]
                tier.ans = [a for a in tier.ans if a[0] < cut]
                tier.rearms = [s for s in tier.rearms if s < cut]
            tier.file = None
            pr, ar = tier.rows()
            if pr < tier.floor[0] or ar < tier.floor[1]:
                tier.floor_closed = True
                if joint == "J1" and path in ("P1", "P1b"):
                    if tier.review_at is None:
                        tier._schedule_review(t, FIRST_REVIEW)
                else:
                    tier.accept_at = t + tier._delay(FIRST_REVIEW)
        if not tier.floor_closed:
            tier.floor = (max(tier.floor[0], tier.rows()[0]), max(tier.floor[1], tier.rows()[1]))
        tier.mark(t, before)
    return measure(tier, d)


def measure(tier, d):
    q = d["q"]
    tr = tier.trace
    # open-while-bad / closed-while-good hours
    owb = cwg = 0.0
    pts = sorted({t for t, _ in tr} | {t for t, _ in q} | {T_END})
    j = 0
    for s, e in zip(pts, pts[1:]):
        while j + 1 < len(tr) and tr[j + 1][0] <= s:
            j += 1
        op = tr[j][1]
        st = state_at(q, s)
        if op and st == "BAD":
            owb += e - s
        if not op and st == "GOOD":
            cwg += e - s
    # relapse: answers in a BAD spell after that spell's first stand-down
    relapse, caught = [], 0
    for i, (s, st) in enumerate(q):
        if st != "BAD":
            continue
        e = q[i + 1][0] if i + 1 < len(q) else T_END
        first = min((x["at"] for x in tier.downs if s <= x["at"] < e), default=None)
        if first is None:
            continue
        caught += 1
        relapse.append(sum(1 for a, _ in tier.ans if first < a < e))
    false_reopen, recovery = [], []
    for x in tier.downs:
        opened = x["open_at"] if x["open_at"] is not None else T_END
        if x["q"] == "GOOD":
            false_reopen.append((opened - x["at"]) / DAY)
        else:
            _, _, e = spell_of(q, x["at"])
            recovery.append(max(0.0, opened - e) / DAY)
    return {"open_while_bad_h": owb / H, "closed_while_good_d": cwg / DAY,
            "relapse": relapse, "caught": caught, "false_reopen_d": false_reopen,
            "recovery_d": recovery, "acts": tier.acts, "downs": len(tier.downs)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", type=int, required=True)
    ap.add_argument("--runs", type=int, default=100)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rows = []
    for g in (0.002, 0.01):
        for lam in (0.3, 2.0):
            for r in (0.0, 0.3, 0.8):
                rng = random.Random(f"{a.seed}|{g}|{lam}|{r}")
                for i in range(a.runs):
                    d = draw(rng, g, lam, r)
                    row = {"g": g, "lam": lam, "r": r, "i": i}
                    for path in ("P0", "P1", "P2", "P3", "P1b"):   # P1b EXPLORATORY
                        if a.part == 2:
                            row[path] = simulate(path, d, 2)
                        else:
                            row[path + "_J2"] = simulate(path, d, 3, "J2")
                            if path in ("P1", "P1b"):
                                row[path + "_J1"] = simulate(path, d, 3, "J1")
                    rows.append(row)
        print("g", g, "done", file=sys.stderr)
    with open(os.path.join(a.out, f"part{a.part}_seed{a.seed}.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    print("wrote", len(rows))


if __name__ == "__main__":
    main()
