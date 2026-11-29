r"""MC gate for F247 / CL-930 face 3: an ORDINARY waiting claim reserves the units it wants.

    py -3.14 scripts/mc_f247_wait_reserves.py [--worlds 400] [--seed N]

PRE-REGISTERED (fixed before this script was written; research/R-F247-claim-ruling-check.md, section
"Pre-registration"). Worlds as `scripts/mc_cl701_waiting_alone.py`: 3-7 sessions, 3-6 files, 2-4 tasks
each; a task claims 1-2 files, is ALONE with probability 0.2, holds 1-4 ticks, extends by one file with
probability 0.3 mid-hold; every waiting session re-polls each tick in a seeded order. All claims go through
the shipped `fold_claims.claim` / `release` on a temp ledger per world.
  G1  no world stalls within 400 ticks (0), shipped;
  G2  no NEW claimant is granted a unit an EARLIER-queued waiting claim wants (0 overlapping overtakes),
      shipped — read from the ledger's own fold before each grant;
  G3  safety: never two active holders on one unit, never an active alone claim beside another (0), shipped;
  G4  CL-701 unchanged: no NEW claimant is granted while an earlier alone claim waits (0), shipped;
  G5  materiality: the mean over worlds of the per-world MAXIMUM non-alone wait is lower shipped than under
      the plant by more than 2 standard errors of the paired per-world difference.
  REPORTED, not gated: the mean non-alone wait under both (the reservation's cost).
  PLANT (same path): `fold_claims.decide` replaced by its text at 5c16b51b (`_decide_before`, verbatim
  logic: only an ALONE wait reserves): G2 must read RED. The shipped run is the GREEN twin.

No clock is read; a world is determined by (seed, index). Exit 0 when every gated clause holds, 1 when one
fails (named), 2 on misuse.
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

R24 = {
    "red": ["plant decide = text at 5c16b51b, only an ALONE wait reserves (G2 RED)"],
    "green": ["shipped fold_claims.decide, unpatched"],
    "same_path": "fold_claims.claim / release / fold",
    "seeds": {"fixed": [947, 948], "fresh": "--seed"},
}
MAX_TICKS = 400


def _decide_before(st, session, cluster, want, alone=False):
    """`fold_claims.decide` as it stood at 5c16b51b (CL-701: only a waiting ALONE claim reserves)."""
    k = (session, cluster)
    mine = st.active.get(k)
    union = sorted(set(mine.units if mine else ()) | set(want))
    holders = []
    for hk, h in st.active.items():
        if hk == k:
            continue
        if alone or h.alone or FCL.overlap(union, h.units):
            holders.append(list(hk))
    reserved = []
    if mine is None:
        my_seq = st.waiting.get(k, {}).get("seq")
        for wk, w in st.waiting.items():
            if wk == k or wk in st.active or not w.get("alone"):
                continue
            if my_seq is not None and w.get("seq", -1) >= my_seq:
                continue
            reserved.append(list(wk))
    if not holders and not reserved:
        return FCL.Decision("claim", union, [], "granted")
    stuck = [h for h in holders if tuple(h) in st.waiting]
    if stuck and not (alone and mine is None):
        return FCL.Decision("yield", union, holders, "stuck")
    return FCL.Decision("wait", union, holders + reserved, "held")


def _overtakes(st, k, granted):
    """(overlapping overtakes, alone overtakes) a grant of `granted` to NEW key `k` makes, read from `st`."""
    if k in st.active:
        return 0, 0
    my_seq = st.waiting.get(k, {}).get("seq")
    ov = al = 0
    for wk, w in st.waiting.items():
        if wk == k or wk in st.active:
            continue
        if my_seq is not None and w.get("seq", -1) >= my_seq:
            continue
        if w.get("alone"):
            al += 1
        elif FCL.overlap(granted, w.get("want", [])):
            ov += 1
    return ov, al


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
    stats = {"plain_wait": [], "overlap_overtakes": 0, "alone_overtakes": 0, "unsafe": 0, "stalled": 0}
    tick = 0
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
                        s["left"] += 1
                        continue
                if s["left"] <= 0:
                    FCL.release(ledger, s["name"], task["cluster"], on="d")
                    s["t"] += 1
                    s["state"], s["extended"] = "idle", False
                continue
            if s["state"] == "idle":
                s["state"], s["since"] = "want", tick
            before = FCL.fold(FCL.load(ledger))
            d = FCL.claim(ledger, s["name"], task["cluster"], task["want"], on="d", alone=task["alone"])
            if d.verb == "claim":
                ov, al = _overtakes(before, (s["name"], task["cluster"]), d.units)
                stats["overlap_overtakes"] += ov
                stats["alone_overtakes"] += al
                if not task["alone"]:
                    stats["plain_wait"].append(tick - s["since"])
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
    agg = {"plain_wait": [], "overlap_overtakes": 0, "alone_overtakes": 0, "unsafe": 0, "stalled": 0,
           "per_world_max": []}
    try:
        if plant:
            FCL.decide = _decide_before
        for seed in seeds:
            for i in range(worlds):
                with tempfile.TemporaryDirectory() as td:
                    s = _world(seed, i, str(Path(td) / "claims.jsonl"))
                for key in ("overlap_overtakes", "alone_overtakes", "unsafe", "stalled"):
                    agg[key] += s[key]
                agg["plain_wait"] += s["plain_wait"]
                agg["per_world_max"].append(max(s["plain_wait"]) if s["plain_wait"] else None)
    finally:
        FCL.decide = orig
    return agg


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
    a = ap.parse_args(argv)
    if a.worlds < 2:
        print("--worlds must be at least 2")
        return 2
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    ship = run(a.worlds, seeds, plant=False)
    before = run(a.worlds, seeds, plant=True)
    diffs = [(b - s) if (b is not None and s is not None) else None
             for b, s in zip(before["per_world_max"], ship["per_world_max"])]
    md, se, n = _mean_se(diffs)
    for name, r in (("SHIPPED", ship), ("PLANT (decide at 5c16b51b)", before)):
        mp, sp, np_ = _mean_se(r["plain_wait"])
        mx, sx, nx = _mean_se(r["per_world_max"])
        print(f"{name}: stalled {r['stalled']}, overlapping overtakes {r['overlap_overtakes']}, "
              f"alone overtakes {r['alone_overtakes']}, unsafe {r['unsafe']}, "
              f"non-alone wait {mp:.3f} (se {sp:.3f}, n {np_}), per-world max {mx:.3f} (se {sx:.3f}, n {nx})")
    print(f"paired per-world max non-alone wait, PLANT - SHIPPED: {md:.3f} (se {se:.3f}, n {n})")
    fails = []
    if ship["stalled"]:
        fails.append(f"G1 {ship['stalled']} stalled world(s)")
    if ship["overlap_overtakes"]:
        fails.append(f"G2 {ship['overlap_overtakes']} overlapping overtake(s) shipped")
    if ship["unsafe"]:
        fails.append(f"G3 {ship['unsafe']} unsafe pair(s)")
    if ship["alone_overtakes"]:
        fails.append(f"G4 {ship['alone_overtakes']} alone overtake(s) shipped")
    if not (md > 2 * se):
        fails.append(f"G5 per-world max wait not lower by 2 se ({md:.3f} vs 2*{se:.3f})")
    plant_red = before["overlap_overtakes"] > 0
    print(f"PLANT G2 {'RED (as it must)' if plant_red else 'GREEN - the plant does not bite'}")
    if not plant_red:
        fails.append("plant G2 did not read RED")
    print("PASS" if not fails else "FAIL: " + "; ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":                                       # pragma: no cover
    sys.exit(main())
