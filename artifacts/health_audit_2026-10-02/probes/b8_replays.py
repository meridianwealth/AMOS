"""B8 behavioural replays on the REAL deciding functions, read-only.
  (1) judge(): perturb g2 / g3 / g4 / g5 -> does the verdict move?
  (2) hunt_allocation.build_plan(): perturb TIER_SPLIT, and the reward.
  (3) kc4_pool: regime_label population; tier stamped on KU spawns.
No write anywhere (build_plan is pure; hunt_plan(), which appends, is NOT called)."""
import copy, dataclasses, json, pathlib, random, sys
REPO = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True

from adaptive_apex.research.judge import (G5Annotation, g3_predicted_retention,
                                          g4_correlation_to_book, judge)
from adaptive_apex.research.robustness_gate import assemble, DoorState
from adaptive_apex.research.creation_score import compute
from adaptive_apex.research import hunt_allocation as ha
from adaptive_apex.research import creation_feedback as cf

print("=" * 30, "(1) judge()")
rng = random.Random(7)
held = [rng.gauss(0.001, 0.01) for _ in range(1100)]
g1 = assemble(observations=1100, min_track_record=400.0, mintrl_reason="",
              plateau_passed=True, plateau_reason="evaluated",
              median_lag_bars=0.0, median_hold_bars=10, lag_reason="",
              resampled_p95_drawdown=0.1, drawdown_limit=0.2, drawdown_reason="",
              cost_sr_per_year=0.05, family_cost_ceiling=0.3, cost_reason="x",
              kc1_pass=True, kc1_ratio=2.0, kc2_pass=True, kc2_ratio=1.0,
              kc3_pass=True, kc_reason="")
print("g1 state:", g1.state)
g2 = compute(held, effective_trials=2, trial_sr_variance=0.01)
g3 = g3_predicted_retention(in_sample_score=0.001, out_of_sample_score=0.0005)
g4 = g4_correlation_to_book({}, held_book=())
g5 = G5Annotation(edge_class="ts_momentum", historical_fade_rate=None, note="")
base = judge(g1=g1, g2=g2, g3=g3, g4=g4, g5=g5)
print("baseline:", base.state, "| g2.deflated_sharpe =", round(g2.deflated_sharpe, 4))
for label, kw in [
    ("g2.deflated_sharpe -> 0.0001", dict(g2=dataclasses.replace(g2, deflated_sharpe=0.0001))),
    ("g2.deflated_sharpe -> 0.9999", dict(g2=dataclasses.replace(g2, deflated_sharpe=0.9999))),
    ("g3 predicted_retention -> -9.0", dict(g3=dataclasses.replace(g3, predicted_retention=-9.0))),
    ("g5 historical_fade_rate -> 0.99", dict(g5=dataclasses.replace(g5, historical_fade_rate=0.99))),
]:
    args = dict(g1=g1, g2=g2, g3=g3, g4=g4, g5=g5)
    args.update(kw)
    v = judge(**args)
    print(f"  perturb {label}: state {v.state} -> decision differs: {v.state != base.state}")

print("=" * 30, "(2) build_plan()")
rows = cf._jsonl(REPO / "data" / "loop_state" / "bg_progress.jsonl")
plans = ha.read_plans(REPO / "data" / "loop_state" / "bg_hunt_allocation.jsonl")
last = [p for p in plans if p.get("kind") == "plan"][-1]
cells_by_arm = {a: v["queued_cells"] for a, v in last["arms"].items() if v.get("queued_cells")}
print("progress rows:", len(rows), "| last plan", last["run_on"], "tick", last["tick_ordinal"],
      "| queued arms:", len(cells_by_arm), "| plan arms:", len(last["arms"]))
phantom = sorted(a for a in last["arms"] if a.count("@") > 1)
print("arms in the REAL last plan whose key has a third part (vendor leaked into the interval):", phantom)
print("   their looks:", {a: last["arms"][a]["looks"] for a in phantom})
kw = dict(progress_rows=rows, cells_by_arm=cells_by_arm, n_effects=16,
          tick_ordinal=last["tick_ordinal"], on=last["run_on"], phase=last["phase"],
          density_gate=(True, "probe"), quota=([], {}))
p0 = ha.build_plan(**kw)
cap0 = {a: v["cells"] for a, v in p0["arms"].items()}
same_as_live = cap0 == {a: v["cells"] for a, v in last["arms"].items()}
print("replay reproduces the live plan's cells/arm exactly:", same_as_live)
finds = {a: v["finds"] for a, v in p0["arms"].items() if v["finds"]}
looks = sum(v["looks"] for v in p0["arms"].values())
print("reward actually fed: arms with any find:", finds, "| total looks", looks,
      "| pool yield", p0["pool_yield_per_cell"])
print("focus:", p0["focus"], "| shadow arms:", len(p0["shadow"]["arms"]))

# (a) TIER_SPLIT perturbed
orig = dict(ha.TIER_SPLIT)
ha.TIER_SPLIT = {"KK": 0.05, "KU": 0.05, "UU": 0.90}
p1 = ha.build_plan(**kw)
ha.TIER_SPLIT = orig
cap1 = {a: v["cells"] for a, v in p1["arms"].items()}
tc0 = {a: v["tier_cells"] for a, v in p0["arms"].items()}
tc1 = {a: v["tier_cells"] for a, v in p1["arms"].items()}
print(f"(a) TIER_SPLIT 50/35/15 -> 5/5/90: cells/arm (the cap the loop reads) differ: {cap0 != cap1};"
      f" tier_cells annotations differ: {tc0 != tc1}; focus differs: {p0['focus'] != p1['focus']}")

# (b) reward removed: every FINAL PASS stripped
rows_b = [dict(r, outcome=str(r.get("outcome", "")).replace("FINAL PASS", "")) for r in rows]
p2 = ha.build_plan(**dict(kw, progress_rows=rows_b))
cap2 = {a: v["cells"] for a, v in p2["arms"].items()}
chg = {a: (cap0[a], cap2[a]) for a in cap0 if cap0[a] != cap2.get(a)}
print(f"(b) reward REMOVED (no FINAL PASS anywhere): cells/arm differ on {len(chg)} arm(s): {chg}; focus {p2['focus']}")

# (c) reward perturbed: 40 extra finds on crypto@1h
rows_c = rows + [{"cell": f"FAKE{i}-USD.CC|trend|@1h|2026-09-30", "outcome": "judged: PASSED FINAL PASS"} for i in range(40)]
p3 = ha.build_plan(**dict(kw, progress_rows=rows_c))
cap3 = {a: v["cells"] for a, v in p3["arms"].items()}
chg3 = {a: (cap0[a], cap3[a]) for a in cap0 if cap0[a] != cap3.get(a)}
print(f"(c) reward PERTURBED (+40 finds on crypto@1h): cells/arm differ on {len(chg3)} arm(s): {chg3}; focus {p3['focus']}")

print("=" * 30, "(3) kc4_pool witnesses")
pool = REPO / "data" / "trials" / "kc4_pool.jsonl"
n = lab = 0
types = {}
ku_tier = {}
fam_shapes = {}
with pool.open(encoding="utf-8") as fh:
    for line in fh:
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        n += 1
        if r.get("regime_label"):
            lab += 1
        if str(r.get("trial_id", "")).startswith("S-BG-") and str(r.get("event", "")).startswith("REGISTERED"):
            b = str(r.get("basis", ""))
            t = "known_known" if "tier known_known" in b else "known_unknown" if "tier known_unknown" in b else \
                "unknown_unknown" if "tier unknown_unknown" in b else "?"
            ku = ("Faber" in b) or ("grade" in b)   # KU hypotheses cite a grade / Faber
            ku_tier[(("KU-cited" if ku else "KK-cited"), t)] = ku_tier.get((("KU-cited" if ku else "KK-cited"), t), 0) + 1
print("pool rows:", n, "| rows with a non-empty regime_label:", lab)
print("S-BG spawn registrations by (citation kind, tier stamped in the trial basis):", ku_tier)
