"""MC gate for R-CL1085-1 (F28 / CL-1085, session A9): parts B and C of
research/R-CL1085-1-four-steps.md, as pre-registered in its section 4.

    py -3.14 scripts/mc_cl1085_wiring.py [--live-root PATH] [--quick]

Arm B  the cancel-everything paths over a resting protective stop: B1 (today's code: the kill
       switch, a suspension and the dead-man each remove the stop; re-sent when the episode
       ends, which is generous to B1), B2 (spared on all three), B3 (spared on the kill switch and
       the dead-man, cancelled on a suspension). Plant P-door-unseq: the H3 door's sell sent over
       a resting stop (K7: refused).
Arm C  where a restart reads the stop's state: C1 the snapshot, C2 the venue by client id.

Read-only over the live tree's stores (the same three mc_f268_live_order_path reads). Every
criterion is judged per seed and per cell, never pooled. --quick is a smoke run and is NEVER a
run of record.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date, datetime
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from adaptive_apex.runtime import exit_plan  # noqa: E402
from adaptive_apex.runtime.tradeability import orders_to_cancel  # noqa: E402
from adaptive_apex.runtime.venue_guard import DeadMan  # noqa: E402

R24 = {
    "red": [
        "B1 (today's cancel paths): unprotected crossings > 0 in every cell",
        "B3: unprotected crossings > 0 in every cell (suspensions cancel the stop)",
        "P-door-unseq: an operator sell sent over a resting stop; refused sells > 0 (K7)",
        "C1 (snapshot): refused sells > 0, and believed-protected-but-bare hours > 0 where q_ext > 0",
    ],
    "green": ["B2: unprotected crossings 0 and p95 beyond stop < B1's, every cell",
              "the H3 door run as cancel, confirm, sell: refused sells 0",
              "C2 (venue by client id): refused sells 0 and believed-protected-but-bare hours 0"],
    "same_path": "each policy changes which path removes the stop and nothing else; B1's removal "
                 "is read from the shipped tradeability.orders_to_cancel and DeadMan.plan, and the "
                 "door's sequence from the shipped exit_plan.plan_strategy_exit",
    "seeds": {"fixed": [20261222, 20261223], "fresh": "the run day's ordinal (date.toordinal())"},
}

DISTANCES = (0.02, 0.05)                 # F268's stop distances, a priori
HOURS, BLOCK, EXIT_AT = 720, 24, 240     # F268's world, a priori
EPISODES = (1, 4)                        # halt episodes per 720 h, a priori (see section 4)
EP_LEN = (6, 24)                         # halt length in hours, a priori
OP_LAG = 2                               # hours from a kill to the operator's door, a priori
Q_EXT = (0.01, 0.05)                     # chance a stop is removed at the venue during a downtime
U_VENUE = 0.02                           # chance the venue cannot answer at a restart


def _closes(path):
    with open(path, encoding="utf-8") as f:
        rd = csv.reader(f)
        next(rd)
        return np.array([float(r[1]) for r in rd if len(r) > 1 and r[1]])


def _minute_overshoots(px, d):
    out = []
    for i in range(0, len(px) - 1, 10):
        stop = px[i] * (1 - d)
        hit = np.nonzero(px[i + 1:] <= stop)[0]
        if hit.size:
            out.append((stop - px[i + 1 + hit[0]]) / px[i])
    return np.array(out)


def _gaps(path):
    ts = sorted(datetime.fromisoformat(json.loads(l)["started"])
                for l in Path(path).read_text(encoding="utf-8").splitlines()
                if l.strip() and json.loads(l).get("module") == "heartbeat")
    return np.array([(b - a).total_seconds() / 3600 for a, b in zip(ts, ts[1:])])


def _p95(xs):
    return float(np.percentile(xs, 95)) if len(xs) else None


def _path(rng, rets):
    nblk = len(rets) // BLOCK
    b = rng.integers(0, nblk, HOURS // BLOCK)
    r = np.concatenate([rets[i * BLOCK:(i + 1) * BLOCK] for i in b])
    return np.concatenate([[1.0], np.exp(np.cumsum(r))])


def _blind(rng, gaps):
    """Hours our host is down (a heartbeat gap over 1.5 h), drawn from the measured gaps."""
    down = np.zeros(HOURS + 1, bool)
    t = 0.0
    while t <= HOURS:
        g = float(rng.choice(gaps))
        if g > 1.5:
            a = int(round(t))
            down[a + 1:min(HOURS + 1, a + int(round(g)))] = True
        t += max(g, 1.0)
    return down


def _shipped_b1_removes_stop():
    """B1's removal read from the shipped code, so a change there moves this gate."""
    stop = {"order_id": "S", "symbol": "X", "status": "WORKING", "side": "SELL"}
    by_cancel = any(v.order_id == "S" for v in orders_to_cancel([stop], "X", "halt"))
    by_deadman = DeadMan().plan(entry_resting=True) not in (None, 0)
    return by_cancel, by_deadman


def _door_refused(sequenced: bool) -> int:
    """The H3 door's first venue act over a RESTING stop: a sell is refused (K7)."""
    if not sequenced:
        return 1
    acts = exit_plan.plan_strategy_exit(stop_state=exit_plan.RESTING, quantity=1.0,
                                        stop_client_order_id="S")
    return int(any(a.kind == exit_plan.SELL for a in acts))


def arm_b(rng, rets, gaps, overs, worlds):
    by_cancel, by_deadman = _shipped_b1_removes_stop()
    door_seq, door_unseq = _door_refused(True), _door_refused(False)
    res = {}
    for d in DISTANCES:
        ov = overs[d] if len(overs[d]) else overs[DISTANCES[0]]
        for k in EPISODES:
            for L in EP_LEN:
                loss = {p: [] for p in ("B1", "B2", "B3")}
                bare = {p: 0 for p in ("B1", "B2", "B3")}
                fills_in_halt = 0
                refused = {"door_seq": 0, "P-door-unseq": 0}
                for _ in range(worlds):
                    p = _path(rng, rets)
                    down = _blind(rng, gaps)
                    halt = np.zeros(HOURS + 1, bool)
                    kind = np.zeros(HOURS + 1, int)          # 1 kill, 2 suspension
                    starts = []
                    for h in np.nonzero(rng.random(HOURS + 1) < k / HOURS)[0]:
                        kd = 1 if rng.random() < 0.5 else 2
                        halt[h:h + L] = True
                        kind[h:h + L] = kd
                        starts.append((int(h), kd))
                    stop = 1.0 - d
                    cross = np.nonzero(p[1:EXIT_AT + 1] <= stop)[0]
                    if not cross.size:
                        continue
                    c = int(cross[0]) + 1
                    for pol in ("B1", "B2", "B3"):
                        def removed(h):
                            if pol == "B2":
                                return False
                            if pol == "B3":
                                return bool(halt[h] and kind[h] == 2)
                            return bool((halt[h] and by_cancel) or (down[h] and by_deadman))
                        if not removed(c):
                            loss[pol].append(float(rng.choice(ov)) * 1e4)
                            if pol == "B2" and halt[c]:
                                fills_in_halt += 1
                            continue
                        bare[pol] += 1
                        # unprotected: out at the first hour the stop is back (episode over and
                        # host up), or the operator's door on a kill, whichever is first
                        h = c
                        while h <= HOURS and removed(h):
                            if halt[h] and kind[h] == 1 and h - max(s for s, _ in starts if s <= h) >= OP_LAG:
                                break
                            h += 1
                        h = min(h, HOURS)
                        loss[pol].append(max(0.0, (stop - p[h])) * 1e4)
                    # the door on each kill episode while a position is held under B2
                    for s, kd in starts:
                        if kd == 1 and s + OP_LAG < c:
                            refused["door_seq"] += door_seq
                            refused["P-door-unseq"] += door_unseq
                cell = {"triggered": {q: len(v) for q, v in loss.items()},
                        "p95_beyond_stop_bps": {q: _p95(v) for q, v in loss.items()},
                        "unprotected_crossings": bare, "B2_fills_during_halt": fills_in_halt,
                        "door_refused": refused}
                pb = cell["p95_beyond_stop_bps"]
                cell["CB1"] = (bare["B2"] == 0 and pb["B2"] is not None and pb["B1"] is not None
                               and pb["B2"] < pb["B1"] and refused["door_seq"] == 0)
                cell["CB2"] = (bare["B1"] > 0 and bare["B3"] > 0 and refused["P-door-unseq"] > 0)
                res[f"d={d},k={k},L={L}"] = cell
    return res


def arm_c(rng, rets, gaps, worlds):
    res = {}
    for d in DISTANCES:
        for q in Q_EXT:
            n = {"C1": {"refused": 0, "bare_believed_hours": 0, "blocked_hours": 0},
                 "C2": {"refused": 0, "bare_believed_hours": 0, "blocked_hours": 0}}
            restarts = 0
            for _ in range(worlds):
                p = _path(rng, rets)
                down = _blind(rng, gaps)
                stop = 1.0 - d
                state = "RESTING"
                h = 1
                while h <= EXIT_AT:
                    if not down[h]:
                        if state == "RESTING" and p[h] <= stop:
                            break                   # the stop fills while we watch: both agree
                        h += 1
                        continue
                    a = h
                    while h <= HOURS and down[h]:
                        h += 1
                    restarts += 1
                    venue = "RESTING"
                    if (p[a:h + 1] <= stop).any():
                        venue = "FILLED"
                    elif rng.random() < q:
                        venue = "GONE"
                    # C1: the snapshot says RESTING
                    if venue == "FILLED":
                        n["C1"]["refused"] += 1      # cancel unknown, then a sell with no balance
                    elif venue == "GONE":
                        end = h
                        while end <= EXIT_AT and p[end] > stop:
                            end += 1
                        n["C1"]["bare_believed_hours"] += end - h
                    # C2: the venue by client id
                    if rng.random() < U_VENUE:
                        n["C2"]["blocked_hours"] += 1
                    if venue != "RESTING":
                        break
                res[f"d={d},q={q}"] = {"restarts": restarts, **n,
                                       "CC1": n["C2"]["refused"] == 0 and n["C2"]["bare_believed_hours"] == 0,
                                       "CC2": n["C1"]["refused"] > 0 and n["C1"]["bare_believed_hours"] > 0}
    return res


def run_seed(seed, live, quick):
    rng = np.random.default_rng(seed)
    h = _closes(live / "data/cache/BTC-USD_CC_1h.csv")
    rets = np.diff(np.log(h))
    m = _closes(live / "data/cache/minutes/BTC-USD_CC_1m.csv")
    overs = {d: _minute_overshoots(m, d) for d in DISTANCES}
    gaps = _gaps(live / "data/loop_state/bar_ticks.jsonl")
    b = arm_b(rng, rets, gaps, overs, 200 if quick else 4000)
    c = arm_c(rng, rets, gaps, 200 if quick else 4000)
    ok = (all(x["CB1"] and x["CB2"] for x in b.values())
          and all(x["CC1"] and x["CC2"] for x in c.values()))
    return {"seed": seed, "arm_b": b, "arm_c": c, "green": ok}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", default="C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args(argv)
    live = Path(a.live_root)
    seeds = R24["seeds"]["fixed"] + [date.today().toordinal()]
    runs = [run_seed(s, live, a.quick) for s in seeds]
    verdict = "GREEN" if all(r["green"] for r in runs) else "RED"
    out = {"gate": "mc_cl1085_wiring", "prereg": "3caa8926", "quick": a.quick,
           "seeds": seeds, "runs": runs, "verdict": verdict, "R24": R24}
    print(json.dumps(out, indent=1, default=float))
    print("VERDICT", verdict, "(QUICK: not a run of record)" if a.quick else "")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
