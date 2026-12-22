r"""MC gate for F247 / CL-1466, TRIAL 2: the queue for extenders (trial 1) plus the yield rule made exact.

    py -3.14 scripts/mc_cl1466_exact_yield.py [--worlds 400] [--seed N]

PRE-REGISTERED in research/R-CL1466-extender-wait-order.md, section "Trial 2", committed with this script before
any run. Trial 1 (`scripts/mc_cl1466_extender_wait.py`) FAILED its pre-registration: yields rose 57%. Worlds,
the plant and the reachability audit are trial 1's, imported, not copied.
  G1  no stall (0), shipped;            G3  safety (0), shipped;
  G2  no overtake of an earlier waiter that does not reach the grantee (0), shipped; the plant RED on it;
  G4' no NEW claimant granted past an earlier waiter holding nothing (alone, or wanting an overlapping unit)
      unless that waiter reaches it through recorded waits (0), shipped;
  G5' per-world yields, shipped - plant: mean not above 0 by more than 2 se of the paired difference;
  G6' per-world MAXIMUM wait over every non-alone new claim and every extension, shipped - plant: mean not
      above 0 by more than 2 se.
  REPORTED: trial 1's decide (`_decide_trial1`, verbatim) on the same worlds.
PLANT: `fold_claims.decide` at 79915398c (trial 1's `_decide_before`). The shipped run is the GREEN twin.
No clock is read. Exit 0 when every gated clause holds, 1 when one fails (named), 2 on misuse.
"""
from __future__ import annotations

import argparse
import math
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fold_claims as FCL          # noqa: E402
from scripts import mc_cl1466_extender_wait as T1                # noqa: E402

R24 = {
    "red": ["plant decide = text at 79915398c, extenders never queue (G2 RED)"],
    "green": ["shipped fold_claims.decide, unpatched"],
    "same_path": "fold_claims.claim / release / fold",
    "seeds": {"fixed": [1466, 1467], "fresh": "--seed"},
}


def _decide_trial1(st, session, cluster, want, alone=False):
    """Trial 1's decide, verbatim logic: the queue for extenders, the yield rule unchanged."""
    k = (session, cluster)
    mine = st.active.get(k)
    union = sorted(set(mine.units if mine else ()) | set(want))
    holders = [list(hk) for hk, h in st.active.items()
               if hk != k and (alone or h.alone or FCL.overlap(union, h.units))]
    reserved = []
    my_seq = st.waiting.get(k, {}).get("seq")
    for wk, w in st.waiting.items():
        if wk == k or (my_seq is not None and w.get("seq", -1) >= my_seq):
            continue
        if not (w.get("alone") or FCL.overlap(union, w.get("want", []))):
            continue
        if T1._reaches(st, wk, k):
            continue
        reserved.append(list(wk))
    if not holders and not reserved:
        return FCL.Decision("claim", union, [], "granted")
    stuck = [h for h in holders if tuple(h) in st.waiting]
    if stuck and not (alone and mine is None):
        return FCL.Decision("yield", union, holders, "stuck")
    return FCL.Decision("wait", union, holders + reserved, "held")


def _audit2(st, k, granted):
    """(G2, G4') for a grant of `granted` to `k`, read from fold `st` with trial 1's own walk."""
    mine = st.active.get(k)
    newly = sorted(set(granted) - set(mine.units if mine else ()))
    my_seq = st.waiting.get(k, {}).get("seq")
    g2 = g4 = 0
    for wk, w in st.waiting.items():
        if wk == k or (my_seq is not None and w.get("seq", -1) >= my_seq):
            continue
        reach = T1._reaches(st, wk, k)
        if mine is None and wk not in st.active and not reach and (
                w.get("alone") or FCL.overlap(granted, w.get("want", []))):
            g4 += 1
        if newly and FCL.overlap(newly, w.get("want", [])) and not reach:
            g2 += 1
    return g2, g4


def run(worlds, seeds, decide):
    orig_d, orig_a = FCL.decide, T1._audit
    per = []
    try:
        if decide is not None:
            FCL.decide = decide
        T1._audit = _audit2
        for seed in seeds:
            for i in range(worlds):
                with tempfile.TemporaryDirectory() as td:
                    s = T1._world(seed, i, str(Path(td) / "claims.jsonl"))
                waits = s["plain_wait"] + s["ext_wait"]
                per.append({"g2": s["g2"], "g4": s["g4"], "stalled": s["stalled"], "unsafe": s["unsafe"],
                            "yields": s["yields"], "maxwait": max(waits) if waits else None})
    finally:
        FCL.decide, T1._audit = orig_d, orig_a
    return per


def _paired(a, b, key):
    d = [x[key] - y[key] for x, y in zip(a, b) if x[key] is not None and y[key] is not None]
    m = sum(d) / len(d)
    v = sum((x - m) ** 2 for x in d) / (len(d) - 1)
    return m, math.sqrt(v / len(d)), len(d)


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
    ship = run(a.worlds, seeds, None)
    plant = run(a.worlds, seeds, T1._decide_before)
    trial1 = run(a.worlds, seeds, _decide_trial1)
    print(f"seeds {seeds}, worlds {a.worlds} per seed")
    for name, r in (("SHIPPED (E2)", ship), ("PLANT (79915398c)", plant), ("TRIAL 1 (reported)", trial1)):
        print(f"{name}: stalled {sum(x['stalled'] for x in r)}, unsafe {sum(x['unsafe'] for x in r)}, "
              f"G2 {sum(x['g2'] for x in r)}, G4' {sum(x['g4'] for x in r)}, yields {sum(x['yields'] for x in r)}")
    my, sy, ny = _paired(ship, plant, "yields")
    mw, sw, nw = _paired(ship, plant, "maxwait")
    print(f"G5' yields per world, SHIPPED - PLANT: {my:.3f} (se {sy:.3f}, n {ny})")
    print(f"G6' max wait per world, SHIPPED - PLANT: {mw:.3f} (se {sw:.3f}, n {nw})")
    fails = []
    if sum(x["stalled"] for x in ship):
        fails.append("G1 stall")
    if sum(x["g2"] for x in ship):
        fails.append("G2 overtakes shipped")
    if not sum(x["g2"] for x in plant):
        fails.append("G2 plant did not read RED")
    if sum(x["unsafe"] for x in ship):
        fails.append("G3 unsafe")
    if sum(x["g4"] for x in ship):
        fails.append("G4' new-claimant overtakes shipped")
    if my > 2 * sy:
        fails.append(f"G5' yields higher ({my:.3f} > 2*{sy:.3f})")
    if mw > 2 * sw:
        fails.append(f"G6' max wait higher ({mw:.3f} > 2*{sw:.3f})")
    print("PASS" if not fails else "FAIL: " + "; ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":                                       # pragma: no cover
    sys.exit(main())
