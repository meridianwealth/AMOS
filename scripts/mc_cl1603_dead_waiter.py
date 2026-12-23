r"""MC gate for F247 / CL-1603: a waiter whose session has STOPPED leaves the queue, and the claims behind it are told.

    py -3.14 scripts/mc_cl1603_dead_waiter.py [--worlds 200] [--seed N]

PRE-REGISTERED in research/R-CL1603-dead-waiter.md, section "Pre-registration", fixed before this script was
written and committed with it before any run. Worlds: 6 sessions, 4 files, 300 ticks. A live session with no task
starts one with probability 0.3 (1-2 files), claims through `fold_claims.claim` on a temporary ledger, holds 1-5
ticks and releases through `fold_claims.release`. A waiting session re-claims ONLY on a pending notice
(`session_state.pending`). A live session dies with probability 0.02 a tick and is resumed after 20-60 ticks under
the SAME window id, re-claiming its task if it had one. A dead holder keeps its hold in both arms.
  G1  safety, both arms: never two active holders on one unit, never an active alone claim beside another (0);
  G2  SHIPPED: no drop row names a session alive at that tick (0);
  G3  materiality: mean over worlds of live-waiter-ticks-behind-a-dead-waiter lower SHIPPED than PLANT by more
      than 2 standard errors of the paired per-world difference, on every fixed seed;
  G4  PLANT's mean of that count is above 0 on every fixed seed.
  REPORTED, not gated: drops, notices, mean wait, stranded ticks.
  PLANT (same path): `fold_claims.claim` / `release` called with no registry reading (`gone=None`), which is
  HEAD's behaviour before CL-1603. SHIPPED passes the world's exact reading: the GREEN twin.

No clock is read; a world is determined by (seed, index). Exit 0 when every gated clause holds, 1 when one fails
(named), 2 on misuse.
"""
from __future__ import annotations

import argparse
import math
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fold_claims as FCL          # noqa: E402
from adaptive_apex.governance import session_state as SS         # noqa: E402

R24 = {
    "red": ["plant: fold_claims.claim / release with gone=None (HEAD before CL-1603): a stopped waiter keeps its "
            "place and reserves (G4 above 0, G3)"],
    "green": ["shipped fold_claims.claim / release with the world's exact registry reading"],
    "same_path": "fold_claims.claim / release / fold, session_state notices",
    "seeds": {"fixed": [1603, 1604], "fresh": "--seed"},
}
N_SESS, N_FILES, TICKS = 6, 4, 300
P_START, P_DIE = 0.3, 0.02
HOLD = (1, 5)
DOWN = (20, 60)
ON = "2026-12-23"


def world(seed: int, idx: int, shipped: bool) -> dict:
    rng = random.Random(seed * 100003 + idx)
    tmp = Path(tempfile.mkdtemp(prefix="mc1603_"))
    led = str(tmp / "claims.jsonl")
    live = str(tmp / "live")
    Path(live).mkdir()
    sess = [f"S{i}" for i in range(N_SESS)]
    win = {s: f"w-{s}" for s in sess}
    alive = {s: True for s in sess}
    back_at = {s: None for s in sess}
    task = {s: None for s in sess}       # (cluster, units) the session is working on
    hold_left = {s: 0 for s in sess}
    seen = {s: 0 for s in sess}          # notices already consumed
    out = {"unsafe": 0, "false_drop": 0, "behind_dead": 0, "stranded": 0, "drops": 0, "notices": 0,
           "wait_ticks": 0}
    ntask = 0

    def reading():
        if not shipped:
            return None
        return {"names": sorted(s for s in sess if alive[s]), "windows": sorted(win[s] for s in sess if alive[s]),
                "complete": True, "source": "world"}

    def claim(s):
        c, units = task[s]
        d = FCL.claim(led, s, c, units, on=ON, context=win[s], gone=reading(), notices_live=live)
        if d.verb == "claim":
            hold_left[s] = rng.randint(*HOLD)
        elif d.verb == "yield":
            pass                          # re-claims on the next notice, or when it polls again below
        return d

    for t in range(TICKS):
        nrows_before = len(FCL.load(led))
        for s in sess:
            if not alive[s]:
                if back_at[s] == t:
                    alive[s] = True
                    seen[s] = len(SS.pending(live, s))
                    if task[s] is not None:
                        st = FCL.fold(FCL.load(led))
                        if (s, task[s][0]) not in st.active:
                            claim(s)
                continue
            if rng.random() < P_DIE:
                alive[s] = False
                back_at[s] = t + rng.randint(*DOWN)
                continue
            st = FCL.fold(FCL.load(led))
            if task[s] is None:
                if rng.random() < P_START:
                    ntask += 1
                    k = rng.randint(1, 2)
                    task[s] = (f"C{ntask}", sorted(rng.sample([f"f{i}.py" for i in range(N_FILES)], k)))
                    claim(s)
                continue
            key = (s, task[s][0])
            if key in st.active and key not in st.waiting:
                hold_left[s] -= 1
                if hold_left[s] <= 0:
                    FCL.release(led, s, task[s][0], on=ON, notices_live=live, gone=reading())
                    task[s] = None
                continue
            # waiting (or yielded): act only on a new notice
            pend = SS.pending(live, s)
            if len(pend) > seen[s]:
                seen[s] = len(pend)
                claim(s)
        # read the state after the tick
        rows = FCL.load(led)
        for r in rows[nrows_before:]:
            if r.get("dropped"):
                out["drops"] += 1
                if alive.get(r["session"]):
                    out["false_drop"] += 1
            if r.get("told"):
                out["notices"] += len(r["told"])
        st = FCL.fold(rows)
        owners = {}
        alones = [k for k, h in st.active.items() if h.alone]
        for k, h in st.active.items():
            for u in h.units:
                if u in owners:
                    out["unsafe"] += 1
                owners[u] = k
        if alones and len(st.active) > 1:
            out["unsafe"] += 1
        live_waiting = [k for k in st.waiting if alive[k[0]]]
        out["wait_ticks"] += len(live_waiting)
        for k in live_waiting:
            if any(tuple(h) in st.waiting and not alive[h[0]] for h in st.waiting[k]["holders"]):
                out["behind_dead"] += 1
        live_holding = [k for k in st.active if alive[k[0]] and k not in st.waiting]
        if live_waiting and not live_holding and all(task[s] is not None for s in sess if alive[s]):
            out["stranded"] += 1
    return out


def _mean_se(xs):
    n = len(xs)
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / (n - 1) if n > 1 else 0.0
    return m, math.sqrt(v / n) if n > 1 else 0.0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args(argv)
    if a.worlds < 2:
        print("--worlds must be at least 2")
        return 2
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    fails = []
    print(f"seeds {seeds}, worlds {a.worlds} per seed; R24 {R24}")
    for seed in seeds:
        ship = [world(seed, i, True) for i in range(a.worlds)]
        plant = [world(seed, i, False) for i in range(a.worlds)]
        for name, rs in (("SHIPPED", ship), ("PLANT (gone=None)", plant)):
            tot = {k: sum(r[k] for r in rs) for k in rs[0]}
            print(f"seed {seed} {name}: " + ", ".join(f"{k} {v}" for k, v in tot.items()))
        g1 = sum(r["unsafe"] for r in ship) + sum(r["unsafe"] for r in plant)
        g2 = sum(r["false_drop"] for r in ship)
        ms, _ = _mean_se([r["behind_dead"] for r in ship])
        mp, _ = _mean_se([r["behind_dead"] for r in plant])
        md, se = _mean_se([p["behind_dead"] - s["behind_dead"] for s, p in zip(ship, plant)])
        print(f"seed {seed}: live-waiter-ticks-behind-a-dead-waiter mean SHIPPED {ms:.3f}, PLANT {mp:.3f}; "
              f"paired PLANT - SHIPPED {md:.3f} (se {se:.3f}, n {len(ship)})")
        if g1:
            fails.append(f"G1 seed {seed}: {g1} unsafe tick(s)")
        if g2:
            fails.append(f"G2 seed {seed}: {g2} false drop(s)")
        if not md > 2 * se:
            fails.append(f"G3 seed {seed}: paired difference {md:.3f} not above 2 se {2 * se:.3f}")
        if not mp > 0:
            fails.append(f"G4 seed {seed}: PLANT mean {mp:.3f} - the plant does not bite")
    print("PASS" if not fails else "FAIL: " + "; ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
