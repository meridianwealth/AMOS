r"""MC gate for F91 / CL-701: a WAITING ALONE claim reserves against new claimants.

    py -3.14 scripts/mc_cl701_waiting_alone.py [--worlds 400] [--seed N] [--replay PATH]

PRE-REGISTERED (fixed before the first run; research/R-CL701-waiting-alone-reserves.md section 6):
  Worlds: 3-7 sessions, 3-6 files, each session works 2-4 tasks in turn; a task claims 1-2 files, is ALONE
  with probability 0.2, holds 1-4 ticks, and extends by one file with probability 0.3 mid-hold. Every
  waiting or yielded session re-polls every tick, in a seeded random order; a holder releases on time.
  All claims go through the shipped `fold_claims.claim` / `release` on a temp ledger per world.
    W1  no world stalls: every world finishes within 400 ticks (0 stalled worlds), shipped;
    W2  no NEW claimant is ever granted while an alone claim that queued earlier is waiting (0), shipped;
    W3  safety unchanged: never two active holders on one unit, never an active alone claim beside another
        active claim (0 violations), shipped;
    W4  materiality: the mean ticks an alone task waits from first request to grant is LOWER shipped than
        under the pre-CL-701 decide by more than 2 standard errors of the per-world paired difference.
  REPORTED, not gated: the mean wait of NON-alone tasks under both (the reservation's cost).
  PLANT (same path): `fold_claims.decide` replaced by its HEAD 0d9c6f43 text (`_decide_head`, verbatim
  logic): W2 must read RED. The shipped run is the GREEN twin.

`--replay PATH` reads a claims ledger READ-ONLY and counts, row by row, the claims granted to a NEW
claimant while an alone claim was waiting (the live record of the gap). No clock is read; a world is
determined by (seed, index). Exit 0 when every gated clause holds, 1 when one fails (named), 2 on misuse.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fold_claims as FCL          # noqa: E402

R24 = {
    "red": ["plant decide = HEAD 0d9c6f43 text (W2 RED)"],
    "green": ["shipped fold_claims.decide, unpatched"],
    "same_path": "fold_claims.claim / release / fold",
    "seeds": {"fixed": [701, 702], "fresh": "--seed"},
}
MAX_TICKS = 400


def _decide_head(st, session, cluster, want, alone=False):
    """`fold_claims.decide` as it stood at HEAD 0d9c6f43, before CL-701."""
    k = (session, cluster)
    mine = st.active.get(k)
    union = sorted(set(mine.units if mine else ()) | set(want))
    holders = []
    for hk, h in st.active.items():
        if hk == k:
            continue
        if alone or h.alone or FCL.overlap(union, h.units):
            holders.append(list(hk))
    if not holders:
        return FCL.Decision("claim", union, [], "granted")
    if [h for h in holders if tuple(h) in st.waiting]:
        return FCL.Decision("yield", union, holders, "stuck")
    return FCL.Decision("wait", union, holders, "held")


def _world(seed: int, idx: int, ledger: str):
    rng = random.Random(seed * 1_000_003 + idx)
    files = [f"f{i}.py" for i in range(rng.randint(3, 6))]
    sessions = []
    for s in range(rng.randint(3, 7)):
        tasks = []
        for t in range(rng.randint(2, 4)):
            tasks.append({"cluster": f"C{s}_{t}", "want": rng.sample(files, rng.randint(1, 2)),
                          "alone": rng.random() < 0.2, "hold": rng.randint(1, 4),
                          "extend": rng.choice(files) if rng.random() < 0.3 else None})
        sessions.append({"name": f"s{s}", "tasks": tasks, "t": 0, "state": "idle",
                         "since": None, "left": 0, "extended": False})
    stats = {"alone_wait": [], "plain_wait": [], "overtakes": 0, "unsafe": 0, "stalled": 0}
    tick = 0
    qn = [0]
    while any(s["t"] < len(s["tasks"]) for s in sessions):
        tick += 1
        if tick > MAX_TICKS:
            stats["stalled"] = 1
            break
        order = list(range(len(sessions)))
        rng.shuffle(order)
        for i in order:
            s = sessions[i]
            if s["t"] >= len(s["tasks"]):
                continue
            task = s["tasks"][s["t"]]
            if s["state"] == "held":
                s["left"] -= 1
                if task["extend"] and not s["extended"] and s["left"] == 1:
                    d = FCL.claim(ledger, s["name"], task["cluster"], [task["extend"]],
                                  on="d", alone=task["alone"])
                    if d.verb == "claim":
                        s["extended"] = True
                    elif d.verb == "yield":
                        s["state"], s["since"], s["extended"] = "want", tick, True
                        continue
                    else:
                        s["left"] += 1           # waits for the extension
                        continue
                if s["left"] <= 0:
                    FCL.release(ledger, s["name"], task["cluster"], on="d")
                    s["t"] += 1
                    s["state"], s["extended"] = "idle", False
                continue
            if s["state"] == "idle":
                s["state"], s["since"] = "want", tick
            new = True                           # a session in "want" holds nothing for this task
            earlier_alone = [o for o in sessions if o is not s and o["state"] == "want"
                             and o.get("q") is not None and o["tasks"][o["t"]]["alone"]
                             and (s.get("q") is None or o["q"] < s["q"])]
            d = FCL.claim(ledger, s["name"], task["cluster"], task["want"], on="d",
                          alone=task["alone"])
            if d.verb != "claim" and s.get("q") is None:
                qn[0] += 1
                s["q"] = qn[0]                   # its place: the first refusal of the episode
            if d.verb == "claim":
                s["q"] = None
                if new and earlier_alone:
                    stats["overtakes"] += 1
                (stats["alone_wait"] if task["alone"] else stats["plain_wait"]).append(tick - s["since"])
                s["state"], s["left"] = "held", task["hold"]
        st = FCL.fold(FCL.load(ledger))
        act = list(st.active.values())
        for a in range(len(act)):
            for b in range(a + 1, len(act)):
                if act[a].alone or act[b].alone or FCL.overlap(act[a].units, act[b].units):
                    stats["unsafe"] += 1
    return stats


def run(worlds: int, seeds, plant: bool):
    orig = FCL.decide
    agg = {"alone_wait": [], "plain_wait": [], "overtakes": 0, "unsafe": 0, "stalled": 0,
           "per_world_alone": []}
    try:
        if plant:
            FCL.decide = _decide_head
        for seed in seeds:
            for i in range(worlds):
                with tempfile.TemporaryDirectory() as td:
                    s = _world(seed, i, str(Path(td) / "claims.jsonl"))
                for key in ("overtakes", "unsafe", "stalled"):
                    agg[key] += s[key]
                agg["alone_wait"] += s["alone_wait"]
                agg["plain_wait"] += s["plain_wait"]
                agg["per_world_alone"].append(
                    sum(s["alone_wait"]) / len(s["alone_wait"]) if s["alone_wait"] else None)
    finally:
        FCL.decide = orig
    return agg


def replay(path: str):
    """READ-ONLY: claims granted to a NEW claimant while an alone claim waited."""
    rows = FCL.load(path)
    alone_keys = {(r["session"], r["cluster"]) for r in rows if r["verb"] == "claim" and r.get("alone")}
    st = FCL.State()
    hits = []
    for i, r in enumerate(rows):
        k = (r["session"], r["cluster"])
        if r["verb"] == "claim" and k not in st.active:
            waiting_alone = [w for w in st.waiting if w in alone_keys and w != k and w not in st.active]
            if waiting_alone:
                hits.append((i, r["on"], "/".join(k), ["/".join(w) for w in waiting_alone]))
        st = FCL.fold(rows[: i + 1])
    yields = [(i, r["on"], r["session"] + "/" + r["cluster"]) for i, r in enumerate(rows)
              if r["verb"] == "yield" and (r["session"], r["cluster"]) in alone_keys]
    return hits, yields


def _mean_se(xs):
    xs = [x for x in xs if x is not None]
    if len(xs) < 2:
        return float("nan"), float("nan"), len(xs)
    m = sum(xs) / len(xs)
    v = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return m, math.sqrt(v / len(xs)), len(xs)


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--replay")
    a = ap.parse_args(argv)
    if a.replay:
        hits, yields = replay(a.replay)
        print(f"REPLAY {a.replay}: {len(hits)} grant(s) to a NEW claimant while an alone claim waited")
        for h in hits:
            print(f"  row {h[0]} {h[1]} granted {h[2]} past {', '.join(h[3])}")
        print(f"  {len(yields)} yield row(s) by an alone claim: " + ", ".join(f"row {y[0]}" for y in yields))
        return 0
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    ship = run(a.worlds, seeds, plant=False)
    head = run(a.worlds, seeds, plant=True)
    diffs = [(h - s) if (h is not None and s is not None) else None
             for h, s in zip(head["per_world_alone"], ship["per_world_alone"])]
    md, se, n = _mean_se(diffs)
    for name, r in (("SHIPPED", ship), ("PLANT (HEAD decide)", head)):
        ma, sa, na = _mean_se(r["alone_wait"])
        mp, sp, np_ = _mean_se(r["plain_wait"])
        print(f"{name}: stalled {r['stalled']}, overtakes {r['overtakes']}, unsafe {r['unsafe']}, "
              f"alone wait {ma:.3f} (se {sa:.3f}, n {na}), plain wait {mp:.3f} (se {sp:.3f}, n {np_})")
    print(f"paired per-world alone-wait difference HEAD - SHIPPED: {md:.3f} (se {se:.3f}, n {n})")
    fails = []
    if ship["stalled"]:
        fails.append(f"W1 {ship['stalled']} stalled world(s)")
    if ship["overtakes"]:
        fails.append(f"W2 {ship['overtakes']} overtake(s) shipped")
    if ship["unsafe"]:
        fails.append(f"W3 {ship['unsafe']} unsafe pair(s)")
    if not (md > 2 * se):
        fails.append(f"W4 alone wait not lower by 2 se ({md:.3f} vs 2*{se:.3f})")
    plant_red = head["overtakes"] > 0
    print(f"PLANT W2 {'RED (as it must)' if plant_red else 'GREEN — the plant does not bite'}")
    if not plant_red:
        fails.append("plant W2 did not read RED")
    print("PASS" if not fails else "FAIL: " + "; ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":                                       # pragma: no cover
    sys.exit(main())
