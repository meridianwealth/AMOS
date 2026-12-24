"""MC gate for F139 / CL-1676 (R-CL1676-1, step 4): does a reproduction filter recover a selector's recall on
change-caused failures from a nightly stream that mixes in failures the change did not cause?

Pre-registered in `research/R-CL1676-1-replay-population.md` section 4 (committed alone at 97382c91, before this
file). Every figure below is that section's, with its basis there. No live store is read and the shipped selector is
not run: the worlds are planted.

    py -3.14 scripts/mc_cl1676_reproduce.py                 # both registered seeds, 2,000 worlds each
    py -3.14 scripts/mc_cl1676_reproduce.py --seed 9 --worlds 500

Arms: O1 pools every nightly event; O2 reads co-change only; O5 adds the nightly events that fail 3 of 3 at the later
commit and pass 3 of 3 at the earlier, interleaved; P-O5k1 (the plant) runs once per commit, not interleaved.
"""
from __future__ import annotations

import argparse
import random
import sys

R24 = {
    "red": ["plant P-O5k1: one run per commit, not interleaved (G4)",
            "O1: every nightly event pooled, the rule as ruled (G3: must fail G1)"],
    "green": ["O5: co-change plus nightly events failing 3/3 at the later commit and passing 3/3 at the earlier, "
              "interleaved"],
    "same_path": "the replay's recall estimate over co-change plus nightly events",
    "seeds": {"fixed": [1676, 1677], "fresh": "--seed"},
}
N_NIGHT, N_CO = 117, 295
CAUSED_SHARE = (0.5, 0.7, 0.9)
TRUE_RECALL = (0.90, 0.93, 0.95, 0.97, 0.99)
NONCAUSED_KINDS = (("od", 0.59), ("infra", 0.28), ("nod", 0.065), ("history", 0.065))
P_NOD_FAIL = 0.5
P_INFRA_COVER = {True: 0.125, False: 0.5}
INTERMITTENT_SHARE, P_INTERMITTENT_FAIL = 0.1, 0.7
NONCAUSED_HIT = 0.4
BAR, BAND, LEVEL = 0.95, 0.02, 0.95


def _kind(rng):
    u, acc = rng.random(), 0.0
    for k, w in NONCAUSED_KINDS:
        acc += w
        if u < acc:
            return k
    return NONCAUSED_KINDS[-1][0]


def _counted(rng, ev, runs, interleave):
    """Does the reproduction filter count this event: fails every run at c1 and passes every run at c0?"""
    if ev["caused"]:
        p1 = P_INTERMITTENT_FAIL if ev["intermittent"] else 1.0
        return all(rng.random() < p1 for _ in range(runs))
    k = ev["kind"]
    if k in ("od", "history"):          # passes alone at both / fails at both: never fail-at-c1-and-pass-at-c0
        return False
    if k == "nod":
        return all(rng.random() < P_NOD_FAIL for _ in range(runs)) and \
            all(rng.random() >= P_NOD_FAIL for _ in range(runs))
    return rng.random() < (P_INFRA_COVER[interleave] if runs > 1 else P_INFRA_COVER[False])


def world(seed, idx):
    rng = random.Random(seed * 1000003 + idx)
    share, r = rng.choice(CAUSED_SHARE), rng.choice(TRUE_RECALL)
    co = [rng.random() < r for _ in range(N_CO)]
    night = []
    for _ in range(N_NIGHT):
        caused = rng.random() < share
        ev = {"caused": caused, "intermittent": caused and rng.random() < INTERMITTENT_SHARE,
              "kind": None if caused else _kind(rng)}
        ev["hit"] = rng.random() < (r if caused else NONCAUSED_HIT)
        night.append(ev)
    caused_hits = sum(co) + sum(e["hit"] for e in night if e["caused"])
    truth = caused_hits / (N_CO + sum(e["caused"] for e in night))

    def est(events):
        return (sum(co) + sum(e["hit"] for e in events)) / (N_CO + len(events))
    o5 = [e for e in night if _counted(rng, e, 3, True)]
    k1 = [e for e in night if _counted(rng, e, 1, False)]
    caused_n = sum(e["caused"] for e in night)
    kept_ids = {id(e) for e in o5}                       # identity: two events may carry equal fields
    dropped = sum(1 for e in night if e["caused"] and id(e) not in kept_ids)
    return {"truth": truth, "O1": est(night), "O2": est([]), "O5": est(o5), "P-O5k1": est(k1),
            "o5_dropped_caused": dropped / max(1, caused_n),
            "o5_noncaused_kept": sum(1 for e in o5 if not e["caused"])}


def judge(rs, arm):
    within = sum(abs(r[arm] - r["truth"]) <= BAND for r in rs) / len(rs)
    callable_ = [r for r in rs if abs(r["truth"] - BAR) >= BAND]
    agree = sum((r[arm] >= BAR) == (r["truth"] >= BAR) for r in callable_) / max(1, len(callable_))
    return within, agree, len(callable_)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args(argv)
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    print(f"seeds {seeds}, worlds {a.worlds} per seed; R24 {R24}")
    fails, notes = [], []
    for seed in seeds:
        rs = [world(seed, i) for i in range(a.worlds)]
        res = {arm: judge(rs, arm) for arm in ("O1", "O2", "O5", "P-O5k1")}
        for arm, (w, g, n) in res.items():
            print(f"seed {seed} {arm}: within {BAND} of truth in {w:.4f} of worlds; verdict agrees in {g:.4f} "
                  f"of {n} callable worlds")
        drop = sum(r["o5_dropped_caused"] for r in rs) / len(rs)
        kept = sum(r["o5_noncaused_kept"] for r in rs) / len(rs)
        print(f"seed {seed} O5 reported: caused events dropped {drop:.4f} (intermittent real bugs, Luo F.12); "
              f"non-caused events kept per world {kept:.2f}")
        w5, g5, _ = res["O5"]
        if w5 < LEVEL:
            fails.append(f"G1 seed {seed}: O5 within band in {w5:.4f} < {LEVEL}")
        if g5 < LEVEL:
            fails.append(f"G2 seed {seed}: O5 verdict agrees in {g5:.4f} < {LEVEL}")
        if res["O1"][0] >= LEVEL:
            fails.append(f"G3 seed {seed}: O1 passes G1 ({res['O1'][0]:.4f}); the model does not carry the defect")
        wk, gk, _ = res["P-O5k1"]
        if wk >= LEVEL and gk >= LEVEL:
            notes.append(f"G4 seed {seed}: P-O5k1 passes G1 and G2 ({wk:.4f}, {gk:.4f}): 3 runs are not needed "
                         "in this model (a finding, not a failure)")
    for n in notes:
        print(n)
    print("PASS" if not fails else "FAIL: " + "; ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
