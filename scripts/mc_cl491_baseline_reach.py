"""MC gate for CL-491 (F10 LOOP-COST-INPUT, 2026-11-03): the alert queue's
first-run baseline is TIME-LIMITED and released inside a flood budget.

    py -3.14 scripts/mc_cl491_baseline_reach.py                  # the gate, fixed seeds
    py -3.14 scripts/mc_cl491_baseline_reach.py --seed N         # plus a fresh seed
    py -3.14 scripts/mc_cl491_baseline_reach.py --plant-never    # a plant; RED is success
    py -3.14 scripts/mc_cl491_baseline_reach.py --record         # the dated record

THE GAP (R3). The notifier's first run records every standing P1 as `baseline`
and, before this fold, held it for as long as it stood. Seven conditions
baselined on 2026-10-03 still stood on 2026-11-03 and had never reached a
person: an OPEN money-path order, a fix-class-I task, five T2 refusals.

PRE-REGISTERED, before the first run (research note
research/R-CL456-CL491-drift-and-reach.md §5). Each world is a ten-day notifier
timeline, polled every 15 minutes, starting at a random local hour:
  * a first-run backlog of B ~ U{0..60} P1 conditions; each is TRANSIENT with
    probability 0.5 (clears after Exp(mean 6 h)) and otherwise STANDING (clears
    after U(2, 30) days, or never with probability 0.3);
  * fresh conditions after the first run at rate U(0, 20) a day, each lasting
    Exp(mean 12 h);
  * after each first send, the operator acknowledges with probability 0.5,
    U(0, 6) h later.
The REAL `queue.plan` and `queue.dispatch` run every poll over an in-memory
outbox (the outbox module's own `fold`); only the file I/O is replaced.

INVARIANTS, every world:
  I1 REACH       a baseline standing 36 h (24 h shelf + up to 9 h quiet + the
                 budget's wait) has been sent
  I2 NOT_EARLY   no baseline is sent before 24 h of standing
  I3 FLOOD       no release is the tenth (or later) send in its 10 minutes
  I4 NOT_STALE   no condition is released after it cleared
  I5 QUIET       no release falls in quiet hours
  I0 CONSTANTS  the shipped shelf and budget are the pre-registered ones
  I6 NEUTRAL     every non-baseline decision equals the decision of a plan run
                 without the baseline keys (the release changes nothing else)
DECISION RULE: adopt as built iff I1-I6 hold on every world of the fixed seeds
(and the fresh seed when given), and each plant turns its invariant RED.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import outbox as ob  # noqa: E402
from adaptive_apex.alerts import queue  # noqa: E402
from adaptive_apex.alerts.rules import Candidate  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl491_baseline_reach"
FIXED_SEEDS = (20261103, 491, 7)
N_WORLDS = 60                    # pre-registered, per seed
DAYS = 10
POLL_S = 900
H = 3600.0
REACH_S = 36 * H
#: The PRE-REGISTERED shelf and flood budget the invariants read. Never the
#: queue's live constants: a plant patches those, and an invariant that reads
#: what the plant moved cannot fire (found by this gate's first plant run).
SHELF_RULED_S = 24 * H
WINDOW_RULED_S = 600
MAX_RULED = 9
PLANTS = ("never", "no-budget", "ignore-quiet", "no-shelf")

R24 = {
    "red": ["--plant-never: the shelf never expires, the pre-fold rule (I1)",
            "--plant-no-budget: RELEASE_MAX unbounded (I3)",
            "--plant-ignore-quiet: releases sent inside quiet hours (I5)",
            "--plant-no-shelf: BASELINE_SHELF_S 0, released on the next poll (I2)"],
    "green": ["I1-I6 as built: 3 fixed seeds x 60 worlds x 960 polls, every world"],
    "same_path": "the real queue.plan and queue.dispatch over the same drawn timelines; "
                 "each plant changes one constant or one branch of the release",
    "seeds": {"fixed": [20261103, 491, 7], "fresh": "--seed, the run day"},
}


class _MemOutbox:
    """The outbox module's interface over a list (append, read, fold)."""

    def __init__(self):
        self.rows = []

    def append(self, root, row):
        self.rows.append(dict(row))
        return row

    def read(self, root="."):
        return list(self.rows)

    fold = staticmethod(ob.fold)


class _Sender:
    def __init__(self):
        self.n = 0

    def send(self, text, silent=False, buttons=None):
        self.n += 1
        return {"ok": True, "message_id": self.n}


def _world(rng):
    t0_hour = rng.randrange(24)
    conds = []                                  # (key, start, end or inf, baseline?)
    for i in range(rng.randint(0, 60)):
        if rng.random() < 0.5:
            end = rng.expovariate(1 / (6 * H))
        else:
            end = math.inf if rng.random() < 0.3 else rng.uniform(2, 30) * 24 * H
        conds.append((f"B{i:02d}", 0.0, end, True))
    rate = rng.uniform(0, 20) / (24 * H)
    t, j = 0.0, 0
    while True:
        t += rng.expovariate(rate) if rate > 0 else math.inf
        if t >= DAYS * 24 * H:
            break
        conds.append((f"F{j:03d}", t, t + rng.expovariate(1 / (12 * H)), False))
        j += 1
    return t0_hour, conds


def _plan_fn(plant):
    """The REAL queue.plan, with exactly one change for a plant."""
    if plant == "ignore-quiet":
        def plan(c, s, *, now, hour, day, first_run):
            # releases see a daytime hour; everything else sees the real one
            real = queue.plan(c, s, now=now, hour=hour, day=day, first_run=first_run)
            day_ = queue.plan(c, s, now=now, hour=12, day=day, first_run=first_run)
            return [b if (a.kind == "defer" and "baseline release" in a.reason) else a
                    for a, b in zip(real, day_)]
        return plan
    return queue.plan


def run_world(rng, plant, mem):
    """One timeline. `mem` is the outbox the real dispatch reaches through
    `queue.ob`, so the gate and the queue read one record."""
    t0_hour, conds = _world(rng)
    sender = _Sender()
    plan = _plan_fn(plant)
    acks = {}
    res = {"I1": True, "I2": True, "I3": True, "I4": True, "I5": True, "I6": True,
           "backlog": sum(1 for c in conds if c[3]), "releases": 0, "sends": 0}
    sent_at, released_at = {}, {}
    for p in range(int(DAYS * 24 * H // POLL_S)):
        now = p * POLL_S
        hour = int((t0_hour * H + now) // H) % 24
        for k, at in list(acks.items()):
            if at <= now:
                mem.rows.append({"kind": "ack", "at": now, "day": "d", "key": k, "tier": "P1"})
                del acks[k]
        live = [c for c in conds if c[1] <= now < c[2]]
        cands = [Candidate("P1", k, k, "T", ("l",), "s", 50) for k, *_ in live]
        states = ob.fold(mem.rows)
        first = not mem.rows
        decs = plan(cands, states, now=now, hour=hour, day="d", first_run=first)
        # I6: non-baseline decisions equal a plan without the baseline keys
        shelf = {k for k, s in states.items() if s.baseline}
        if shelf and plant is None:
            base = {d.key: (d.kind, d.count) for d in
                    queue.plan([c for c in cands if c.key not in shelf], states, now=now,
                               hour=hour, day="d", first_run=first)}
            for d in decs:
                if d.key not in shelf and d.key in base and base[d.key] != (d.kind, d.count):
                    res["I6"] = False
        queue.dispatch(decs, root="mem", sender=sender, render=lambda d: d.key, now=now,
                       day="d", sleep=lambda s: None)
        live_keys = {c.key for c in cands}
        for d in decs:
            if d.kind not in ("send", "repeat", "escalate"):
                continue
            if d.key not in sent_at:
                sent_at[d.key] = now
                if rng.random() < 0.5:
                    acks[d.key] = now + rng.uniform(0, 6) * H
            if d.key in shelf and d.kind == "send" and d.key not in released_at:
                released_at[d.key] = now
                res["releases"] += 1
                if now < SHELF_RULED_S:
                    res["I2"] = False
                if d.key not in live_keys:
                    res["I4"] = False
                if queue.in_quiet_hours(hour):
                    res["I5"] = False
                window = sum(1 for r in mem.rows if r.get("kind") in ("sent", "repeat", "escalated")
                             and now - WINDOW_RULED_S < r["at"] <= now)
                if window > MAX_RULED:
                    res["I3"] = False
    for key, start, end, base in conds:
        if base and end >= REACH_S and REACH_S <= DAYS * 24 * H:
            if key not in sent_at or sent_at[key] > REACH_S:
                res["I1"] = False
    res["sends"] = sender.n
    return res


def run(seeds, plant=None, n_worlds=N_WORLDS):
    saved = (queue.ob, queue.BASELINE_SHELF_S, queue.RELEASE_MAX)
    try:
        if plant == "never":
            queue.BASELINE_SHELF_S = math.inf
        elif plant == "no-shelf":
            queue.BASELINE_SHELF_S = 0
        elif plant == "no-budget":
            queue.RELEASE_MAX = 10 ** 9
        out = {"seeds": list(seeds), "n_worlds": n_worlds, "plant": plant, "per_seed": {}}
        allinv = {f"I{i}": True for i in range(1, 7)}
        for seed in seeds:
            agg = {f"I{i}": 0 for i in range(1, 7)}
            backlog = releases = sends = 0
            for w in range(n_worlds):
                rng = random.Random(seed * 100_003 + w)
                # route the queue's outbox calls to this world's memory
                mem = _MemOutbox()
                queue.ob = mem
                r = run_world(rng, plant, mem)
                for k in agg:
                    agg[k] += 0 if r[k] else 1
                backlog += r["backlog"]; releases += r["releases"]; sends += r["sends"]
            out["per_seed"][str(seed)] = {"worlds_failing": agg, "backlog": backlog,
                                         "releases": releases, "sends": sends}
            for k in allinv:
                allinv[k] = allinv[k] and agg[k] == 0
        # I0: the healthy run tests the SHIPPED constants, which must be the
        # pre-registered ones (a plant run reads them patched, by design)
        allinv["I0"] = plant is not None or (
            queue.BASELINE_SHELF_S == SHELF_RULED_S and queue.RELEASE_MAX == MAX_RULED
            and queue.RELEASE_WINDOW_S == WINDOW_RULED_S)
        out["invariants"] = allinv
        return out
    finally:
        queue.ob, queue.BASELINE_SHELF_S, queue.RELEASE_MAX = saved


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=N_WORLDS)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant, args.worlds)
    print(json.dumps(res, indent=1, default=str))
    inv = res["invariants"]
    if plant is None:
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; {len(seeds)} seeds x {args.worlds} worlds ran)")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    target = {"never": "I1", "no-budget": "I3", "ignore-quiet": "I5", "no-shelf": "I2"}[plant]
    fired = not inv[target]
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {target} "
          f"({len(seeds)} seeds x {args.worlds} worlds ran)")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
