"""MC gate for F14 / CL-917, SECOND ROUND: the first round's gate with ONE
change, the removed members' proportions taken from our own data.

Pre-registered in research/R-CL917-reused-symbols.md, section "Step 4c — FRESH
pre-registration, second round (committed before its gate exists)", commit
d8340be0, before this file was written. The first round's gate
(scripts/mc_cl917_reused_symbols.py, 74aece14) is imported unchanged: its
statistic, its arms, rule A, the date test, the error and `run` are used as
they ran. Only `world` is replaced, and only in how many members of each kind
are planted:

    4   depart, symbol REUSED            (12% of the removed, step 1: 36 of 302)
    17  leave the index and keep trading (54%: 163 of 302)
    10  depart, symbol NOT reused        (34%: 103 of 302)
    2   old-holder traps, unchanged

Every other number is the first round's. Criteria S1 to S5 are unchanged, S5
(the plant: C's mean error above AS_IS's) exactly as it failed.

Run: py -3.14 scripts/mc_cl917_reused_symbols_v2.py [--seed N ...] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import scripts.mc_cl917_reused_symbols as G1  # noqa: E402

R24 = {
    "red": [
        "C: every removed member cut at its removal day and given the delisting haircut; S5 needs its "
        "mean error ABOVE doing nothing, in every seed, on worlds with the estate's own proportions.",
        "AS_IS: joined by ticker, a reused symbol's member reads another listing; S1 needs AB no worse.",
    ],
    "green": [
        "AB on the same worlds: S1 no worse than AS_IS, S2 no worse than A, S3 no old-holder series "
        "admitted, S4 rule A exact, in every seed.",
    ],
    "same_path": (
        "The first round's gate, imported: one world, four arms, the same statistic. Only the counts "
        "of planted members per kind differ."),
    "seeds": {
        "fixed": [9172, 14112],
        "fresh": "202611202: the run day with a 2 for the second round, passed with --seed, run once "
                 "after the fixed seeds",
    },
}

#: The pre-registration's counts (Step 4c), derived from step 1's measured proportions.
N_REUSED, N_LEAVE, N_DEPART_CLEAN, N_TRAP = 4, 17, 10, 2


def world(rng):
    g = G1
    idx = rng.permutation(g.N_MEMBERS).tolist()
    reused = set(idx[:N_REUSED])
    clean = set(idx[N_REUSED:N_REUSED + N_DEPART_CLEAN])
    leave = set(idx[N_REUSED + N_DEPART_CLEAN:N_REUSED + N_DEPART_CLEAN + N_LEAVE])
    a = N_REUSED + N_DEPART_CLEAN + N_LEAVE
    trap = set(idx[a:a + N_TRAP])
    members = []
    for i in range(g.N_MEMBERS):
        departs = i in reused or i in clean
        own = rng.normal(g.DEPART_DRIFT if departs else g.DRIFT, g.VOL, g.N_DAYS)
        m = {"own": own, "removed": None, "kind": "stay", "plain": (0, g.N_DAYS - 1, own),
             "old": None, "old_returns": None, "reused": False}
        if departs:
            d = int(rng.integers(g.DEPART_LO, g.DEPART_HI + 1))
            m.update(kind="depart", removed=d, own_end=d, plain=(0, d, own[:d + 1]))
            if i in reused:
                start = min(d + int(rng.integers(g.REUSE_GAP_LO, g.REUSE_GAP_HI + 1)), g.N_DAYS - 60)
                new = rng.normal(g.REUSE_DRIFT, g.VOL, g.N_DAYS - start)
                m.update(reused=True, plain=(start, g.N_DAYS - 1, new))
                if rng.random() < g.P_SERVED_OLD:
                    m.update(old=(0, d), old_returns=own[:d + 1])
        elif i in leave:
            m.update(kind="leave", removed=int(rng.integers(g.DEPART_LO, g.DEPART_HI + 1)))
        elif i in trap:
            m.update(kind="trap", old=(-300, -1), old_returns=rng.normal(g.DRIFT, g.VOL, 300))
        members.append(m)
    return members


def run(seed: int) -> dict:
    saved = G1.world
    G1.world = world
    try:
        return G1.run(seed)
    finally:
        G1.world = saved


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    runs = [run(s) for s in (a.seed or R24["seeds"]["fixed"])]
    doc = {"prereg": "research/R-CL917-reused-symbols.md Step 4c (d8340be0)", "r24": R24,
           "planted": {"reused": N_REUSED, "leave": N_LEAVE, "depart_unreused": N_DEPART_CLEAN,
                       "trap": N_TRAP},
           "first_round_gate": "scripts/mc_cl917_reused_symbols.py (74aece14)", "runs": runs}
    text = json.dumps(doc, indent=1, sort_keys=True, default=float)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    print(text)
    ok = all(v["PASS"] for v in runs)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
