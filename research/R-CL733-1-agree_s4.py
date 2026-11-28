"""Built rule_a_class (S4) vs the sim's S4, on the sim's own worlds."""
import random, sys, collections
sys.path.insert(0, ".")
import scripts.mc_cl733_1_stopped_series as S
from adaptive_apex.health import milestone_score as MS

def built_rows(props, as_of):
    rows = [{"kind": "campaign", "run_on": as_of}]
    for p in props:
        if p["run_on"] > as_of:
            continue
        rows.append({"kind": "raised", "proposal_id": p["pid"], "run_on": p["run_on"],
                     "horizon_tick": p["ht"], "horizon_bars": p["h"]})
        if p["first"] and p["first"] <= as_of:
            rows.append({"kind": "resolved", "proposal_id": p["pid"], "run_on": p["first"], "out": p["out"]})
    return rows

for seed in (int(a) for a in sys.argv[1:]):
    rng = random.Random(seed)
    n = 0; diff = collections.Counter()
    for q in S.QS:
        for s in S.SS:
            for k in S.KS:
                if s == 0 and k != 1:
                    continue
                for pl in S.PLATES:
                    for _ in range(S.WORLDS):
                        props = S.world(rng, q, s, k, pl)
                        a = S.END.isoformat()
                        sim = S.read(props, "S4", a)
                        got = MS.rule_a_class(built_rows(props, a), a, claim=S.claim, tick_of=S.tick)
                        n += 1
                        ks, kb = (sim["state"], sim["reason"]), (got["state"], got["reason"])
                        if ks != kb:
                            diff[(f"q{q}", ks, kb)] += 1
    print("seed", seed, "worlds", n, "disagree", sum(diff.values()))
    for key, v in diff.most_common():
        print("  ", v, key)
