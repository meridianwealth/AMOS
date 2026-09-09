#!/usr/bin/env python3
"""
checker_v8_sim.py — design_sims class
=====================================
Head-to-head: the v7 checker AS BUILT (steps 1-14, seven checkers, H27-H33
machinery) vs the v8 design AS RULED (2026-09-08 fold-in: CAPABILITY checker
H34-H36, known-opportunity replay H37, closure chain + H39 false-closure
re-probe, escalation L3/L4 H41, boundary questions H40). Simulates the
DESIGNS as stochastic world models, per the checkersim/checker_v6_ext
tradition — no component needs to exist to be modelled.

ARMS
  V7        seven checkers + work-order machine, as built. Blind by
            construction to architectural fault classes and lost
            opportunities; H33 recurrence escalation reaches PROCESS fixes
            only (halves a recurring class's re-raise rate, does not cure
            the architectural root). No H39 re-probe at close.
  V8        everything V7 has, untouched, plus: CAPABILITY detection of
            architectural classes (nightly light / quarterly heavy),
            weekly opportunity replay over the covered type share,
            L3 architectural review that CURES misplaced/overloaded
            components, H40 lineage detection of boundary violations,
            H39 fresh-seed re-probe at every close.
  V8_noH39  V8 with the re-probe off — reported to ATTRIBUTE how much of
            V8's margin is the already-ratified H39 (measured in
            remediation_authority_sim) vs the genuinely new lenses.

DECISION RULE — PRE-REGISTERED BEFORE FIRST RUN (do not edit after results):
  (1) CONSTRAINT: V8 adds ZERO freeze days over V7 in every world
      (CAPABILITY findings never freeze, H42 is amber-only; the shared
      operational freeze machinery is identical in both arms and so cancels
      — the model encodes no v8 freeze path, and the run asserts none
      appears); AND in the architectural-fault-free world W0 (the
      self-flattery guard: nothing for the new lenses to find) V8's total
      damage may exceed V7's by at most 2% — its overhead must surface as
      agent-days, not damage.
  (2) Then, direction: V8 must beat V7 on TOTAL damage (fault + opportunity)
      in every world that contains architectural faults or opportunities,
      across the whole sweep. V8_noH39 is reported for attribution only.
  Directions and orderings carry; absolute day-counts are NOT transferable
  to the estate (standing honesty note).

PARAMETER GRADES: the seven operational fault classes and their detection
rates are carried unchanged from checker_v6_ext.py (the same priors the
v6/v7 rulings rest on). The wrong-fix shape follows the APR literature
(majority-plausible-but-wrong, grade A for shape; rates non-transferable).
Everything architectural (arrival rates, damages, CAPABILITY detection,
replay catch, review costs, capability false-positive rate) is a DECLARED
PRIOR, grade E, swept where load-bearing — including a 3x-flaky-CAPABILITY
adversarial config so the new lens pays for its own false positives, and a
half-coverage config because H37 is blocked on the I-class opportunity
list and replay only sees what the list covers.

CRN (the remediation sim's D2 lesson): the fault/opportunity schedule and
every per-fault draw vector are generated once per seed; all arms consume
draw k of fault j at the same model point (detection draw index = day
since onset; fix/H39 draw index = attempt number). Arm-local noise
(capability false positives) uses a FIXED stable seed shared by both v8
arms — never the salted builtin hash(), which is not reproducible across
processes.

Seeds: 40 per configuration, base 20260909. Reproduce on Hussain's machine
before any ruling ratifies.

CORRECTION RECORD (break-your-own-fix; append, never rewrite):
  rev 1 (2026-09-09): pre-run review caught four wiring defects before the
  first run — resurfaced false closures stayed processed=True and could
  never be re-detected (they would have bled forever, inflating every
  arm's damage and V8's H39 margin); builtin hash() used for a seed
  (salted per process, breaking reproducibility); the opportunity-loss
  account did not respect fix DATE (fixing a type would have retro-
  recovered moves already missed); duplicate replay work orders could be
  queued for one opportunity type. All fixed before results existed; the
  decision rule above is unchanged.
"""

import random
import statistics

BASE_SEED = 20260909
N_SEEDS = 40
DAYS = 168          # 24 weeks, estate convention
N_COMP = 50
WIP = 8

# ---- operational fault classes: carried verbatim from checker_v6_ext.py ----
# name: (arrival/comp/day, damage/day, light_det, heavy_det). The per-lens
# routing of checker_v6_ext cancels here: both arms run all seven checkers
# identically, so only detection probabilities matter.
OP_FAULT = {
    "correctness":      (0.010 / 7, 0.43, 0.60, 0.92),
    "stuck":            (0.012 / 7, 0.15, 0.90, 0.95),
    "hallucination":    (0.006 / 7, 0.60, 0.80, 0.90),
    "prod_drift":       (0.008 / 7, 0.20, 0.40, 0.70),
    "arch_drift":       (0.004 / 7, 0.30, 0.50, 0.85),
    "goal_ambiguity":   (0.002 / 7, 0.35, 0.30, 0.60),
    "joint_desync":     (0.005 / 7, 0.25, 0.70, 0.90),
    "governance_stall": (0.006 / 7, 0.20, 0.65, 0.90),
}

# ---- architectural fault classes: V7 detection is 0 BY CONSTRUCTION ------
# name: (arrival/comp/day, damage/day, cap_light_det, cap_heavy_det,
#        fix_cost_agent_days) — all grade E declared priors.
ARCH_FAULT = {
    "orphan_component":     (0.0008, 0.05, 0.30, 0.95, 0.5),
    "two_owner_function":   (0.0006, 0.08, 0.30, 0.95, 0.5),
    "component_missing":    (0.0004, 0.50, 0.15, 0.90, 3.0),
    "misplaced_overloaded": (0.0005, 0.15, 0.10, 0.80, 3.0),
    "boundary_violation":   (0.0006, 0.02, 0.20, 0.20, 0.5),  # H40 is a nightly lineage scan, no quarterly boost
}
CAP_HEAVY_EVERY = 90        # quarterly heavy pass (spec cadence)
ERUPT_P = 0.01              # boundary violation erupts into an incident
ERUPT_DMG = 2.0
RERAISE_EVERY = 10          # misplaced component re-raises an operational symptom
RERAISE_DMG = 0.43          # one correctness-class instance each time
RERAISE_FIX_COST = 0.3      # agent-days per instance fix (v7 route)
H33_LIMIT = 3               # recurrences before v7's process fix / v8's L3 review
H33_PROCESS_FACTOR = 0.5    # v7 process fix halves the re-raise burden; root stays
L3_REVIEW_COST = 3.0        # agent-days for an architectural review (v8 cure)

# ---- opportunities (H37) -------------------------------------------------
OPP_RATE = 0.15             # qualifying moves/day estate-wide
OPP_TYPES = 6
OPP_VALUE = (0.3, 1.5)      # damage-equivalent loss per missed move
REPLAY_CATCH_WK = 0.7       # weekly replay names the first-lost stage
OPP_FIX_COST = 2.0          # agent-days to fix a drop cause
LIST_COVERAGE_SWEEP = [1.0, 0.5]   # H37 blocked on the I-class list; replay sees only covered types

# ---- fixes, closure, overhead --------------------------------------------
WRONG_FIX_SWEEP = [0.15, 0.30]
HIDDEN_FACTOR = 0.5         # a wrongly-fixed fault keeps bleeding at this rate, hidden
FC_LAG_MEAN = 10.0          # days until a false closure resurfaces without H39
H39_CATCH = 0.9
H39_COST = 0.2              # extra agent-days per close for the re-probe
CAP_FA_SWEEP = [0.02, 0.06] # false architectural findings/day (3x = flaky new lens)
CAP_FA_COST = 0.5           # agent-days wasted per false capability finding
FIX_P = 0.85                # locator-quality fix success (checker_v6_ext, locators on)
OP_FIX_COST = 0.5
MAXD = 400                  # pre-drawn vector length per fault
V8_NOISE_SEED = 87180908    # stable arm-local seed, shared by V8 and V8_noH39


def build_world(seed, arch_scale, opp_on):
    """CRN: one schedule + draw vectors, identical for every arm."""
    rng = random.Random(seed)
    faults = []
    for d in range(DAYS):
        for cls, (p, _dm, _l, _h) in OP_FAULT.items():
            for _ in range(sum(1 for _ in range(N_COMP) if rng.random() < p)):
                faults.append(_fault(rng, d, cls, "op"))
        for cls, (p, _dm, _l, _h, _c) in ARCH_FAULT.items():
            for _ in range(sum(1 for _ in range(N_COMP) if rng.random() < p * arch_scale)):
                faults.append(_fault(rng, d, cls, "arch"))
    opps = []
    if opp_on:
        for d in range(DAYS):
            if rng.random() < OPP_RATE:
                opps.append(dict(day=d, typ=rng.randrange(OPP_TYPES),
                                 value=rng.uniform(*OPP_VALUE),
                                 covered=rng.random()))
    return faults, opps


def _fault(rng, d, cls, kind):
    return dict(day=d, cls=cls, kind=kind,
                det=[rng.random() for _ in range(MAXD)],
                fix=[rng.random() for _ in range(12)],
                h39=[rng.random() for _ in range(12)],
                lag=[rng.expovariate(1.0 / FC_LAG_MEAN) for _ in range(12)],
                erupt=[rng.random() for _ in range(MAXD)])


def run_world(world, arm, wrong_p, cap_fa, coverage, wip=WIP):
    faults, opps = world
    v8 = arm in ("V8", "V8_noH39")
    h39 = arm == "V8"
    noise = random.Random(V8_NOISE_SEED)
    damage = opp_loss = agent = 0.0
    false_closures = wrong_escalations = detected_arch = 0
    freeze = 0.0            # no v8 freeze path exists in the model, by design; asserted in main
    ttd = []
    active = []
    queue = []
    pending = sorted(faults, key=lambda f: f["day"])
    pi = 0
    reraise_count = {}
    opp_fixed = {}          # type -> day its drop cause was cured
    traced_types = set()    # replay work order already queued for this type

    for d in range(DAYS):
        while pi < len(pending) and pending[pi]["day"] <= d:
            f = pending[pi]
            f.update(hidden=False, attempt=0, resurface=None, processed=False)
            active.append(f)
            pi += 1
        heavy_op = d % 7 == 0
        cap_heavy = v8 and d % CAP_HEAVY_EVERY == 0

        for f in list(active):
            age = min(d - f["day"], MAXD - 1)
            if f["hidden"]:                       # false closure: bleeds, invisible
                damage += _dmg(f) * HIDDEN_FACTOR
                if f["resurface"] is not None and d >= f["resurface"]:
                    f["hidden"] = False
                    f["processed"] = False        # resurfaced: detectable again (rev-1 fix)
                    false_closures += 1
                continue
            damage += _dmg(f)
            if f["cls"] == "misplaced_overloaded" and age > 0 and age % RERAISE_EVERY == 0:
                n = reraise_count.get(id(f), 0) + 1
                reraise_count[id(f)] = n
                if v8 and n >= H33_LIMIT and not f["processed"]:
                    queue.append((L3_REVIEW_COST, f))       # L3: architectural review cures the root
                    f["processed"] = True
                else:
                    factor = H33_PROCESS_FACTOR if n > H33_LIMIT else 1.0
                    damage += RERAISE_DMG * factor          # instance symptom, instance fix (v7 route)
                    agent += RERAISE_FIX_COST * factor
            if f["cls"] == "boundary_violation" and f["erupt"][age] < ERUPT_P:
                damage += ERUPT_DMG                         # both arms eat eruptions
            if f["processed"]:
                continue
            if f["kind"] == "op":
                _p, _dm, ld, hd = OP_FAULT[f["cls"]]
                det = hd if heavy_op else ld
            else:
                if not v8:
                    continue                                # V7: blind, by construction
                _p, _dm, cl, ch, _c = ARCH_FAULT[f["cls"]]
                det = ch if cap_heavy else cl
            if f["det"][age] < det:
                ttd.append(d - f["day"])
                if f["kind"] == "arch":
                    detected_arch += 1
                cost = OP_FIX_COST if f["kind"] == "op" else ARCH_FAULT[f["cls"]][4]
                queue.append((cost, f))
                f["processed"] = True

        if v8 and noise.random() < cap_fa:                  # flaky new lens pays for itself
            agent += CAP_FA_COST
            wrong_escalations += 1

        if v8 and d % 7 == 6 and opps:                      # weekly replay over covered types
            for o in opps:
                if (o["day"] <= d and o["typ"] not in opp_fixed
                        and o["typ"] not in traced_types
                        and o["covered"] < coverage
                        and noise.random() < REPLAY_CATCH_WK):
                    traced_types.add(o["typ"])
                    queue.append((OPP_FIX_COST, ("opp", o["typ"])))

        served, queue = queue[:wip], queue[wip:]
        for cost, item in served:
            agent += cost
            if isinstance(item, tuple):
                opp_fixed[item[1]] = d                      # future moves of this type recovered
                continue
            f = item
            a = min(f["attempt"], 11)
            f["attempt"] += 1
            true_fix = f["fix"][a] < FIX_P * (1 - wrong_p)
            if true_fix or (v8 and f["cls"] == "misplaced_overloaded"):
                if f in active:
                    active.remove(f)                        # cured (L3 review always cures the root)
            elif f["fix"][a] < FIX_P:                       # plausible-but-wrong fix
                if h39 and f["h39"][a] < H39_CATCH:
                    agent += H39_COST
                    f["processed"] = False                  # caught at close: order reopens
                else:
                    if h39:
                        agent += H39_COST                   # re-probe ran and missed
                    f["hidden"] = True
                    f["processed"] = True
                    f["resurface"] = d + f["lag"][a]
            else:
                f["processed"] = False                      # visibly failed fix: retry

    for o in opps:
        fixed_day = opp_fixed.get(o["typ"])
        if fixed_day is None or o["day"] <= fixed_day:      # only FUTURE moves are recovered (rev-1 fix)
            opp_loss += o["value"]
    return dict(total=damage + opp_loss, damage=damage, opp_loss=opp_loss,
                ttd=statistics.mean(ttd) if ttd else float("nan"),
                agent=agent, freeze=freeze, fc=false_closures,
                arch_found=detected_arch, wrong_esc=wrong_escalations)


def _dmg(f):
    return OP_FAULT[f["cls"]][1] if f["kind"] == "op" else ARCH_FAULT[f["cls"]][1]


def _fresh(w):
    faults, opps = w
    return ([dict(f) for f in faults], [dict(o) for o in opps])


def mc(worlds, arm, wrong_p, cap_fa, coverage):
    rs = [run_world(_fresh(w), arm, wrong_p, cap_fa, coverage) for w in worlds]
    return {k: statistics.mean(r[k] for r in rs) for k in rs[0]}


WORLDS_SPEC = [
    ("W0 arch-free", 0.0, False),
    ("W1 baseline",  1.0, True),
    ("W2 arch-x3",   3.0, True),
]

if __name__ == "__main__":
    print(f"checker_v8_sim rev1 | seeds={N_SEEDS} base={BASE_SEED} days={DAYS} comps={N_COMP}")
    print("DECISION RULE (pre-registered, lexicographic per H19): see module docstring.\n")
    hdr = (f"{'config':38s} {'arm':>9s} {'total':>8s} {'fault':>8s} {'opp':>7s} "
           f"{'agent-d':>8s} {'fc':>5s} {'arch':>5s} {'wrongE':>6s}")
    constraint_ok = True
    direction_ok = True
    for wname, scale, opp_on in WORLDS_SPEC:
        worlds = [build_world(BASE_SEED + s * 7919, scale, opp_on) for s in range(N_SEEDS)]
        print(hdr)
        for wrong_p in WRONG_FIX_SWEEP:
            for cap_fa in CAP_FA_SWEEP:
                for cov in (LIST_COVERAGE_SWEEP if opp_on else [1.0]):
                    label = f"{wname} wrong={wrong_p} capFA={cap_fa} cov={cov}"
                    res = {}
                    for arm in ("V7", "V8", "V8_noH39"):
                        m = mc(worlds, arm, wrong_p, cap_fa, cov)
                        res[arm] = m
                        print(f"{label:38s} {arm:>9s} {m['total']:8.1f} {m['damage']:8.1f} "
                              f"{m['opp_loss']:7.1f} {m['agent']:8.1f} {m['fc']:5.1f} "
                              f"{m['arch_found']:5.1f} {m['wrong_esc']:6.1f}")
                    assert res["V8"]["freeze"] == res["V7"]["freeze"] == 0.0
                    if scale == 0.0 and not opp_on:
                        if res["V8"]["total"] > res["V7"]["total"] * 1.02:
                            constraint_ok = False
                    elif res["V8"]["total"] >= res["V7"]["total"]:
                        direction_ok = False
        print()
    print("PRE-REGISTERED VERDICT:")
    print(f"  constraint (zero added freeze by construction, asserted; "
          f"W0 damage within 2%): {'PASS' if constraint_ok else 'FAIL'}")
    print(f"  direction (V8 beats V7 on total damage in every arch/opp config): "
          f"{'PASS' if direction_ok else 'FAIL'}")
