r"""MC gate for F247 / CL-1466: an EXTENDING claim waits its turn too, except where waiting would close a cycle.

    py -3.14 scripts/mc_cl1466_extender_wait.py [--worlds 400] [--seed N]

PRE-REGISTERED in research/R-CL1466-extender-wait-order.md, section "Pre-registration", fixed before this
script was written and committed with it before any run. Worlds as `scripts/mc_f247_wait_reserves.py` with
ONE change chosen a priori: a task extends by one file with probability 0.6 (not 0.3) mid-hold.
  G1  no world stalls within 400 ticks (0), shipped;
  G2  no grant, new OR extending, of a NEWLY granted unit an EARLIER-queued waiting claim wants, unless that
      waiter reaches the grantee through the recorded waits-for edges (0), shipped. Read from the ledger's own
      fold before each grant, by this script's OWN reachability walk;
  G3  safety: never two active holders on one unit, never an active alone claim beside another (0), shipped;
  G4  CL-701 / CL-930 unchanged: no NEW claimant granted while an earlier alone claim waits, nor past an
      earlier overlapping ordinary wait (0), shipped;
  G5  materiality: the plant reads RED on G2, and the mean over worlds of the per-world MAXIMUM wait of an
      EXTENDING claim is lower shipped than under the plant by more than 2 standard errors of the paired
      per-world difference.
  REPORTED, not gated: yields, and the mean non-alone wait, in both arms.
  PLANT (same path): `fold_claims.decide` replaced by its text at 79915398c (`_decide_before`, verbatim
  logic). The shipped run is the GREEN twin.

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
    "red": ["plant decide = text at 79915398c: an extender never meets a reservation, and a holding waiter "
            "never reserves (G2 RED)"],
    "green": ["shipped fold_claims.decide, unpatched"],
    "same_path": "fold_claims.claim / release / fold",
    "seeds": {"fixed": [1466, 1467], "fresh": "--seed"},
}
MAX_TICKS = 400
P_EXTEND = 0.6


def _decide_before(st, session, cluster, want, alone=False):
    """`fold_claims.decide` as it stood at 79915398c (CL-930: only a claimant holding nothing meets a
    reservation, and only a waiter holding nothing makes one)."""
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
            if wk == k or wk in st.active:
                continue
            if my_seq is not None and w.get("seq", -1) >= my_seq:
                continue
            if w.get("alone") or FCL.overlap(union, w.get("want", [])):
                reserved.append(list(wk))
    if not holders and not reserved:
        return FCL.Decision("claim", union, [], "granted")
    stuck = [h for h in holders if tuple(h) in st.waiting]
    if stuck and not (alone and mine is None):
        return FCL.Decision("yield", union, holders, "stuck")
    return FCL.Decision("wait", union, holders + reserved, "held")


def _reaches(st, start, target):
    """This gate's own walk: does `start` wait, through recorded holders lists, on `target`?"""
    seen, stack = set(), [tuple(start)]
    while stack:
        n = stack.pop()
        if n == target:
            return True
        if n in seen:
            continue
        seen.add(n)
        stack.extend(tuple(h) for h in st.waiting.get(n, {}).get("holders", []))
    return False


def _audit(st, k, granted):
    """(G2 overtakes, G4 new-claimant overtakes) a grant of `granted` to `k` makes, read from fold `st`."""
    mine = st.active.get(k)
    newly = sorted(set(granted) - set(mine.units if mine else ()))
    my_seq = st.waiting.get(k, {}).get("seq")
    g2 = g4 = 0
    for wk, w in st.waiting.items():
        if wk == k:
            continue
        if my_seq is not None and w.get("seq", -1) >= my_seq:
            continue
        # G4 is CL-701 / CL-930 as `scripts/mc_f247_wait_reserves.py` reads it: a waiter that also holds is
        # outside it (it is G2's, the new reach)
        if mine is None and wk not in st.active and (w.get("alone")
                                                     or FCL.overlap(granted, w.get("want", []))):
            g4 += 1
        if newly and FCL.overlap(newly, w.get("want", [])) and not _reaches(st, wk, k):
            g2 += 1
    return g2, g4


def _world(seed: int, idx: int, ledger: str):
    rng = random.Random(seed * 1_000_003 + idx)
    files = [f"f{i}.py" for i in range(rng.randint(3, 6))]
    sessions = []
    for s in range(rng.randint(3, 7)):
        tasks = []
        for t in range(rng.randint(2, 4)):
            tasks.append({"cluster": f"C{s}_{t}", "want": rng.sample(files, rng.randint(1, 2)),
                          "alone": rng.random() < 0.2, "hold": rng.randint(1, 4),
                          "extend": rng.choice(files) if rng.random() < P_EXTEND else None})
        sessions.append({"name": f"s{s}", "tasks": tasks, "t": 0, "state": "idle",
                         "since": None, "left": 0, "extended": False, "ext_since": None})
    stats = {"plain_wait": [], "ext_wait": [], "g2": 0, "g4": 0, "unsafe": 0, "stalled": 0, "yields": 0}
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
            k = (s["name"], task["cluster"])
            if s["state"] == "held":
                s["left"] -= 1
                if task["extend"] and not s["extended"] and s["left"] == 1:
                    if s["ext_since"] is None:
                        s["ext_since"] = tick
                    before = FCL.fold(FCL.load(ledger))
                    d = FCL.claim(ledger, s["name"], task["cluster"], [task["extend"]],
                                  on="d", alone=task["alone"])
                    if d.verb == "claim":
                        g2, _ = _audit(before, k, d.units)
                        stats["g2"] += g2
                        stats["ext_wait"].append(tick - s["ext_since"])
                        s["extended"], s["ext_since"] = True, None
                    elif d.verb == "yield":
                        stats["yields"] += 1
                        s["state"], s["since"], s["extended"], s["ext_since"] = "want", tick, True, None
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
                g2, g4 = _audit(before, k, d.units)
                stats["g2"] += g2
                stats["g4"] += g4
                if not task["alone"]:
                    stats["plain_wait"].append(tick - s["since"])
                s["state"], s["left"] = "held", task["hold"]
            elif d.verb == "yield":
                stats["yields"] += 1
        st = FCL.fold(FCL.load(ledger))
        act = list(st.active.values())
        for a in range(len(act)):
            for b in range(a + 1, len(act)):
                if act[a].alone or act[b].alone or FCL.overlap(act[a].units, act[b].units):
                    stats["unsafe"] += 1
    return stats


def run(worlds: int, seeds, plant: bool):
    orig = FCL.decide
    agg = {"plain_wait": [], "ext_wait": [], "g2": 0, "g4": 0, "unsafe": 0, "stalled": 0, "yields": 0,
           "per_world_ext_max": []}
    try:
        if plant:
            FCL.decide = _decide_before
        for seed in seeds:
            for i in range(worlds):
                with tempfile.TemporaryDirectory() as td:
                    s = _world(seed, i, str(Path(td) / "claims.jsonl"))
                for key in ("g2", "g4", "unsafe", "stalled", "yields"):
                    agg[key] += s[key]
                agg["plain_wait"] += s["plain_wait"]
                agg["ext_wait"] += s["ext_wait"]
                agg["per_world_ext_max"].append(max(s["ext_wait"]) if s["ext_wait"] else None)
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
             for b, s in zip(before["per_world_ext_max"], ship["per_world_ext_max"])]
    md, se, n = _mean_se(diffs)
    print(f"seeds {seeds}, worlds {a.worlds} per seed")
    for name, r in (("SHIPPED", ship), ("PLANT (decide at 79915398c)", before)):
        mp, sp, np_ = _mean_se(r["plain_wait"])
        me, se_, ne = _mean_se(r["ext_wait"])
        mx, sx, nx = _mean_se(r["per_world_ext_max"])
        print(f"{name}: stalled {r['stalled']}, G2 overtakes {r['g2']}, G4 overtakes {r['g4']}, "
              f"unsafe {r['unsafe']}, yields {r['yields']}, non-alone wait {mp:.3f} (se {sp:.3f}, n {np_}), "
              f"extender wait {me:.3f} (se {se_:.3f}, n {ne}), per-world max extender wait {mx:.3f} "
              f"(se {sx:.3f}, n {nx})")
    print(f"paired per-world max extender wait, PLANT - SHIPPED: {md:.3f} (se {se:.3f}, n {n})")
    fails = []
    if ship["stalled"]:
        fails.append(f"G1 {ship['stalled']} stalled world(s)")
    if ship["g2"]:
        fails.append(f"G2 {ship['g2']} overtake(s) shipped")
    if ship["unsafe"]:
        fails.append(f"G3 {ship['unsafe']} unsafe pair(s)")
    if ship["g4"]:
        fails.append(f"G4 {ship['g4']} new-claimant overtake(s) shipped")
    plant_red = before["g2"] > 0
    print(f"PLANT G2 {'RED (as it must)' if plant_red else 'GREEN - the plant does not bite'}")
    if not plant_red:
        fails.append("G5 plant G2 did not read RED")
    if not (md > 2 * se):
        fails.append(f"G5 per-world max extender wait not lower by 2 se ({md:.3f} vs 2*{se:.3f})")
    print("PASS" if not fails else "FAIL: " + "; ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":                                       # pragma: no cover
    sys.exit(main())
