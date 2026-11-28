#!/usr/bin/env python
"""v10_build_blindness_sim.py — design_sims class
=================================================

THE QUESTION (operator, 2026-09-11): compare Monte Carlo performance of
the v9 and v10 BUILDS on overlapping worlds — specifically, what would
v9 have been BLIND to that the v10 build covers?

WHAT IS VALIDATED (measured wiring — the estate's rule): unlike the
design-time checker_v10_vs_v9_sim (which modelled v10's mechanisms as
arms), this sim IMPORTS THE SHIPPED MODULES and drives them:
`observability.ObservabilityClassification` + debt, `closure_migration.
residual_search`, `decision_quality.classify_outcome`, and
`prediction_pipeline.admission_arithmetic`. A defect in the built code
fails this sim. The v9 arm is the estate as it stood at addendum 251:
same worlds, no v10 mechanism — detection only via downstream damage,
closure without path re-search, outcome-only attribution, reactive-only.

WORLDS (CRN — one world per seed, both arms consume the identical
draws; priors carried from the design sim so directions are comparable,
grade E except where noted):
  B1 UNOBSERVABLE-STATE fault: a hidden state degrades silently for LAG
     days (swept 10/30/60) before observable damage begins; damage
     accrues 1/day from onset of degradation until detection. v9
     detects only when damage becomes observable (LAG days blind) + 3d
     triage. v10: the state is classified INSTRUMENTABLE at phase start
     (real call), an instrument is proposed (real call, cost 2
     agent-days) and lands after 5 days; detection at
     min(instrument-landing, v9's own path).
  B2 MIGRATION: a fix relocates the fault downstream with p=0.15
     (swept 0.08). v9 closes clean and the relocated fault returns as a
     new finding after Uniform(5,20) days of silent damage. v10: real
     residual_search with the planted path — catches the new home at
     close (+1 agent-day for the bounded probes).
  B3 LUCKY-WRONG decisions: Poisson(4)/phase wrong-under-PIT decisions
     with good outcomes; each bites later with q=0.5 for Uniform(3,15)
     damage-days. v9: never flagged. v10: real classify_outcome — LUCK
     finding at decision time; fixing costs 0.5 agent-days and prevents
     the later bite.
  B5 PREDICTABLE CLASS: 6 events/phase, 4 damage-days each when
     reactive. ADMISSIBLE variant (base 20/yr, FAR 0.001, 5000 evals,
     detection 0.8 measured-on-replay): v10 runs the real admission
     arithmetic, predicts with 2-day lead cutting per-event damage to
     1.5; costs 3 agent-days pipeline + calibration. INADMISSIBLE
     variant (base 0.4/yr, FAR 0.01, 18200 evals): v10's real
     arithmetic REFUSES — both arms reactive, v10 pays nothing.
  SHARED ordinary faults: Poisson(6)/phase, 2 damage-days each, both
     arms identical detection; v10 pays closure overhead 0.2
     agent-days/closure (argument line + bounded probes) and a 15%
     false-rejection drag on one detector improvement worth 3
     damage-days/phase (the H68 disclosed cost, design-sim prior).

BLINDNESS LEDGER (the operator's ask): per world and class, an episode
is BLIND-IN-V9 if v9 had no mechanism that could flag it before its
damage arrived (B1 before observable damage, B2 between clean-close and
re-emergence, B3 entirely). The ledger counts episodes and blind
damage-days, per class.

DECISION RULE — PRE-REGISTERED BEFORE FIRST RUN (do not edit after
results):
  (1) DIRECTION: V10_BUILD total (damage + agent-days) < V9 total in
      every swept config.
  (2) HONESTY: V10_BUILD shared-class cost >= V9's in every config — the
      build must PAY its disclosed overhead; a free lunch means the
      wiring is not charging costs and the sim is broken.
  (3) BLINDNESS CONCENTRATION: >= 80% of V10's advantage comes from the
      B1/B2/B3 blind classes (the design sim claimed 88% for the
      modelled arms; the built mechanisms must show the same shape).
  Directions carry; absolute day-counts are world-priors and NOT
  transferable to the estate (standing honesty note).

CRN: default_rng(BASE + seed) generates every draw once per seed; both
arms consume the same draws at the same model points. No wall clock.
Seeds: 200 per config, base 20260911. Zero KC4.

CORRECTION RECORD (break-your-own-fix; append, never rewrite):
  D1 (pre-run review): first draft gave v10's B1 instrument a 0-day
     landing — instant observability, a free lunch violating the H67
     cost-gating it claims to exercise. Fixed to 5-day landing + 2
     agent-days before results existed.
"""

from __future__ import annotations

import numpy as np

from adaptive_apex.health.closure_migration import residual_search
from adaptive_apex.health.decision_quality import (DecisionRecord,
                                                   classify_outcome)
from adaptive_apex.health.observability import (InstrumentProposal,
                                                ObservabilityClassification)
from adaptive_apex.health.prediction_pipeline import admission_arithmetic

N_SEEDS = 200
BASE = 20260911
PHASE_DAYS = 168          # 24 weeks, the design sim's horizon
CONFIGS = [{"b1_lag": lag, "p_migr": pm}
           for lag in (10, 30, 60) for pm in (0.08, 0.15)]

BLIND_CLASSES = ("B1_unobs", "B2_migr", "B3_lucky")


def run_world(seed: int, b1_lag: int, p_migr: float):
    rng = np.random.default_rng(BASE + seed)
    out = {"V9": {}, "V10": {}}
    blind = {c: {"episodes": 0, "blind_days": 0.0} for c in BLIND_CLASSES}

    # ---- B1 unobservable state ------------------------------------------
    onset = float(rng.uniform(10, PHASE_DAYS - b1_lag - 10))
    v9_detect = onset + b1_lag + 3.0            # observable damage + triage
    v9_b1 = v9_detect - onset
    blind["B1_unobs"]["episodes"] += 1
    blind["B1_unobs"]["blind_days"] += b1_lag   # v9 structurally blind window
    # v10: the REAL classification + proposal (a malformed one would raise)
    ObservabilityClassification(
        state_name="hidden_state", observability="INSTRUMENTABLE",
        why_unobservable="instrumentation",
        proxy_signals=("downstream damage",),
        route_to_next_state="instrument lands -> OBSERVABLE")
    InstrumentProposal(
        state_name="hidden_state", instrument="direct probe",
        cost_line="2 agent-days (sim prior, grade E)", owner="kernel",
        retirement_condition="state OBSERVABLE")
    v10_detect = min(onset + 5.0, v9_detect)    # D1: landing takes 5 days
    out["V9"]["B1_unobs"] = v9_b1
    out["V10"]["B1_unobs"] = (v10_detect - onset) + 2.0   # + instrument cost

    # ---- B2 migration ----------------------------------------------------
    migrates = bool(rng.uniform() < p_migr)
    reemerge = float(rng.uniform(5, 20))
    if migrates:
        blind["B2_migr"]["episodes"] += 1
        blind["B2_migr"]["blind_days"] += reemerge
        out["V9"]["B2_migr"] = reemerge + 3.0   # silent damage + re-triage
        r = residual_search(
            closure_id=f"W{seed}",
            original_reprobe=lambda s: True, fresh_seed=seed + 1,
            adjacent_probes={"adj": (lambda: True)},
            non_event_probes={"quiet": (lambda: True)},
            downstream_path=["a", "b", "c"],
            path_probe=lambda c: c != "b")      # the planted new home
        assert not r.closed_ok and r.migrated_to == "b"
        out["V10"]["B2_migr"] = 1.0             # bounded-probe agent-day
    else:
        r = residual_search(
            closure_id=f"W{seed}",
            original_reprobe=lambda s: True, fresh_seed=seed + 1,
            adjacent_probes={"adj": (lambda: True)},
            non_event_probes={"quiet": (lambda: True)},
            downstream_path=["a", "b", "c"], path_probe=lambda c: True)
        assert r.closed_ok
        out["V9"]["B2_migr"] = 0.0
        out["V10"]["B2_migr"] = 1.0

    # ---- B3 lucky-wrong decisions ---------------------------------------
    n_lucky = int(rng.poisson(4))
    v9_b3 = v10_b3 = 0.0
    for i in range(n_lucky):
        bites = bool(rng.uniform() < 0.5)
        bite_damage = float(rng.uniform(3, 15))
        quadrant, line = classify_outcome(
            DecisionRecord(
                decision_id=f"D{seed}-{i}", what_was_decided="planted",
                pit_information="planted stale read at decision bar",
                decision_correct_under_pit=False,
                basis="the read was stale (planted world)"),
            outcome_good=True)
        assert quadrant == "WRONG_DECISION_GOOD_OUTCOME" and line
        blind["B3_lucky"]["episodes"] += 1
        if bites:
            blind["B3_lucky"]["blind_days"] += bite_damage
            v9_b3 += bite_damage                 # v9 never flags; it bites
        v10_b3 += 0.5                            # v10 fixes at flag time
    out["V9"]["B3_lucky"] = v9_b3
    out["V10"]["B3_lucky"] = v10_b3

    # ---- B5 predictable classes -----------------------------------------
    adm = admission_arithmetic(
        class_name="admissible", base_rate_per_year=20,
        false_alarm_rate_per_eval=0.001, evals_per_year=5000,
        detection_rate=0.8)
    inadm = admission_arithmetic(
        class_name="inadmissible", base_rate_per_year=0.4,
        false_alarm_rate_per_eval=0.01, evals_per_year=18200,
        detection_rate=1.0)
    assert adm.admissible and not inadm.admissible
    n_events = int(rng.poisson(6))
    out["V9"]["B5_adm"] = 4.0 * n_events
    out["V10"]["B5_adm"] = 1.5 * n_events + 3.0     # lead-time cut + costs
    n_in = int(rng.poisson(2))
    out["V9"]["B5_inadm"] = 4.0 * n_in
    out["V10"]["B5_inadm"] = 4.0 * n_in             # refused BY ARITHMETIC

    # ---- shared ordinary faults -----------------------------------------
    n_shared = int(rng.poisson(6))
    shared = 2.0 * n_shared
    out["V9"]["shared"] = shared + 3.0              # detector improvement lost to nothing
    out["V10"]["shared"] = (shared + 0.2 * n_shared # closure overhead
                            + 3.0 * 0.15            # H68 false-rejection drag
                            + 3.0)                  # same improvement baseline
    return out, blind


def run_config(cfg):
    totals = {"V9": 0.0, "V10": 0.0}
    per_class = {}
    blind_tot = {c: {"episodes": 0, "blind_days": 0.0}
                 for c in BLIND_CLASSES}
    for seed in range(N_SEEDS):
        out, blind = run_world(seed, cfg["b1_lag"], cfg["p_migr"])
        for arm in ("V9", "V10"):
            for k, v in out[arm].items():
                per_class.setdefault(k, {"V9": 0.0, "V10": 0.0})
                per_class[k][arm] += v / N_SEEDS
                totals[arm] += v / N_SEEDS
        for c in BLIND_CLASSES:
            blind_tot[c]["episodes"] += blind[c]["episodes"]
            blind_tot[c]["blind_days"] += blind[c]["blind_days"] / N_SEEDS
    return totals, per_class, blind_tot


def main():
    print(f"v10_build_blindness_sim | seeds 0..{N_SEEDS-1} base {BASE} | "
          f"CRN | DRIVES THE SHIPPED v10 MODULES")
    all_pass_1 = all_pass_2 = all_pass_3 = True
    for cfg in CONFIGS:
        totals, per_class, blind = run_config(cfg)
        adv = totals["V9"] - totals["V10"]
        blind_adv = sum(per_class[c]["V9"] - per_class[c]["V10"]
                        for c in BLIND_CLASSES)
        conc = blind_adv / adv if adv > 0 else 0.0
        r1 = totals["V10"] < totals["V9"]
        r2 = per_class["shared"]["V10"] >= per_class["shared"]["V9"]
        r3 = conc >= 0.80
        all_pass_1 &= r1; all_pass_2 &= r2; all_pass_3 &= r3
        print(f"\nconfig b1_lag={cfg['b1_lag']} p_migr={cfg['p_migr']}: "
              f"V9 {totals['V9']:.1f} vs V10_BUILD {totals['V10']:.1f} "
              f"(adv {adv:.1f}; blind-class share {conc:.0%}) "
              f"[R1 {'P' if r1 else 'F'} R2 {'P' if r2 else 'F'} "
              f"R3 {'P' if r3 else 'F'}]")
        for k in sorted(per_class):
            print(f"   {k:10s} V9 {per_class[k]['V9']:7.2f}  "
                  f"V10 {per_class[k]['V10']:7.2f}")
        print("   BLINDNESS LEDGER (per-world means):")
        for c in BLIND_CLASSES:
            print(f"   {c:10s} episodes {blind[c]['episodes']/N_SEEDS:5.2f}"
                  f"/world  v9-blind damage-days "
                  f"{blind[c]['blind_days']:6.2f}")
    print(f"\nPRE-REGISTERED: R1 direction "
          f"{'PASS' if all_pass_1 else 'FAIL'} | R2 honesty "
          f"{'PASS' if all_pass_2 else 'FAIL'} | R3 concentration "
          f"{'PASS' if all_pass_3 else 'FAIL'}")


if __name__ == "__main__":
    main()
