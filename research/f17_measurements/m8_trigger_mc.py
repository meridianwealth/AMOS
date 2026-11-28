"""M8 (F17 / CL-50): planted families. What does a re-validation trigger cost when the
plateau has not moved, and what does it buy when it has?

PRE-REGISTERED 2026-11-05, before the first run. One family: 5 grid members, 25
instruments, 20 years of 252 bars. A member's true per-bar Sharpe on every instrument is
a hump of height H over the grid, centred on the plateau. STABLE: centre at the book
member, always. DRIFT: the centre moves to the far member in year 10, and stays.
Noise: yearly per-instrument member Sharpes are normal with sd sqrt(1/252); members
correlate 0.8 within an instrument and instruments 0.3 within a member-year (values
chosen a priori, near the estate's measured dev dispersion being sampling noise).
Rules for year y, from data after the convention's last use (at most 3 trailing years):
  BOOK     the book member, always
  ENS      the mean of the members
  ANNUAL   the pooled argmax over the trailing 3 years, every year (a calendar cadence)
  T1645    move only when the argmax beats the current convention by a paired t over
           instruments of 1.645 on those years; the clock restarts after a move
  T3       the same at t >= 3.0
Metric: mean true Sharpe earned minus BOOK's and ENS's; moves per family-decade.
Decision: a trigger is worth proposing iff on DRIFT it beats ENS by more than 2 SE and on
STABLE it loses less than max(0.002, 2 SE) to ENS. Ties keep the default, ENS, the object
Hussain ruled in addendum 814. 400 families per (world, H); seed base 20261105.
"""
import json
import math

import numpy as np

M, N, Y = 5, 25, 20
HS = (0.01, 0.02, 0.04)
RUNS = 400


def true_sharpe(y, world, h):
    c = 2 if world == "STABLE" or y < 10 else 4
    return np.array([h * max(0.0, 1 - abs(m - c) / 2) for m in range(M)])


def family(seed, world, h):
    rng = np.random.default_rng(seed)
    sd = math.sqrt(1 / 252)
    scores = np.zeros((Y, M, N))
    tr = np.zeros((Y, M))
    for y in range(Y):
        tr[y] = true_sharpe(y, world, h)
        common = rng.normal(size=(1,))
        by_inst = rng.normal(size=(N,))
        for m in range(M):
            e = np.sqrt(.3) * common + np.sqrt(.7) * (np.sqrt(.8) * by_inst + np.sqrt(.2) * rng.normal(size=N))
            scores[y, m] = tr[y, m] + sd * e
    out = {}
    pooled = scores.mean(2)
    # BOOK and ENS
    out["BOOK"] = float(np.mean([tr[y, 2] for y in range(3, Y)]))
    out["ENS"] = float(np.mean([tr[y].mean() for y in range(3, Y)]))
    earned = []
    for y in range(3, Y):
        arg = int(pooled[y - 3:y].sum(0).argmax())
        earned.append(tr[y, arg])
    out["ANNUAL"] = float(np.mean(earned))
    moves_annual = sum(int(pooled[y - 3:y].sum(0).argmax()) != int(pooled[y - 4:y - 1].sum(0).argmax()) for y in range(4, Y))
    out["moves_ANNUAL"] = moves_annual
    for name, bar in (("T1645", 1.645), ("T3", 3.0)):
        cur, last, e, moves = 2, 0, [], 0
        for y in range(3, Y):
            start = max(last, y - 3)
            if y - start >= 1:
                window = scores[start:y].mean(0)
                arg = int(window.mean(1).argmax())
                d = window[arg] - window[cur]
                sd_d = d.std(ddof=1)
                t = d.mean() / (sd_d / math.sqrt(N)) if sd_d > 0 else 0.0
                if arg != cur and t >= bar:
                    cur, last, moves = arg, y, moves + 1
            e.append(tr[y, cur])
        out[name] = float(np.mean(e))
        out["moves_" + name] = moves
    return out


res = {}
for world in ("STABLE", "DRIFT"):
    for h in HS:
        rows = [family(20261105 + 7 * i + int(h * 1000) + (0 if world == "STABLE" else 100000), world, h) for i in range(RUNS)]
        rec = {}
        for a in ("ANNUAL", "T1645", "T3", "BOOK"):
            d = np.array([r[a] - r["ENS"] for r in rows])
            rec[a + "_minus_ENS"] = (round(float(d.mean()), 5), round(float(d.std(ddof=1) / math.sqrt(RUNS)), 5))
        for a in ("ANNUAL", "T1645", "T3"):
            rec["moves_per_decade_" + a] = round(float(np.mean([r["moves_" + a] for r in rows])) / 1.7, 2)
        res[f"{world}_H{h}"] = rec
        print(world, h, json.dumps(rec), flush=True)
json.dump(res, open("C:/t/f17/m8_result.json", "w"), indent=1)
