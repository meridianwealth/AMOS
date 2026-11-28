#!/usr/bin/env python3
"""
remediation_authority_sim.py — design_sims class
================================================
Rules the parked question (2026-09-08): may the Remediation Controller apply
fixes itself, or orchestrate-and-verify only? Also measures H39 (false-closure
fresh-seed re-probe) independently.

ARMS
  A        orchestrate-only: every fix lands via existing routes
           (I/D/R: Hussain from the page; C: Claude Code session)
  B_FULL   controller auto-applies all I/D/R instantly; C stays Claude Code
  B_FENCED controller auto-applies only deterministic+reversible R/D
           (a fenced share of R/D qualifies), after an earned-authority ramp
           of N supervised successes; I always human; C always Claude Code
Each arm runs WITH and WITHOUT the H39 false-closure re-probe at close.

DECISION RULE — PRE-REGISTERED BEFORE FIRST RUN (do not edit after results):
  A B-arm is adoptable only if its TOTAL damage (waiting + incident +
  apply-path + governance) beats arm A across the ENTIRE swept parameter
  range, not merely on average. Direction-level conclusions only; absolute
  day-counts are not transferable to the estate.

PARAMETER GRADES (all declared priors, grade E, swept where load-bearing):
  wrong-fix probability per class: C anchored to APR literature SHAPE
  (majority wrong; 73-81% band on C benchmarks — grade A for shape,
  rates marked non-transferable); R/D low; I low but a wrong AUTO-applied
  I is a governance incident with a separate, heavier cost.
  Apply-path own-bug rate: incident-record basis (grade B, qualitative).
  Everything else: declared prior, swept.

Seeds: 200 per configuration, base seed 20260908. Reproduce on Hussain's
machine before any ruling ratifies.

CORRECTIONS (rev 2, same day — break-your-own-fix record):
  D1: B_FENCED ramp deadlock — supervised successes now count HUMAN-applied
      successes of fenced-class (D/R) fixes; previously only auto successes
      counted, which cannot accrue before the ramp opens (arm silently = A).
  D2: common random numbers — all arms now face the IDENTICAL finding stream
      and per-finding draw vectors; previously arm identity perturbed the
      seed, making comparisons unfair.
  D3: lexicographic scoring per H19 — a wrong AUTO-applied governance input
      (class I) is a MANDATE-CLASS CONSTRAINT VIOLATION, not a cost. The
      pre-registered rule is applied lexicographically: (1) constraint —
      zero governance incidents; (2) then total damage across the sweep.
      Rev-1's single summed damage number was the weighted-sum mistake H19
      forbids; its "B_FULL wins" headline is void.

REV 3 (2026-09-08): adds arm B_DYNAMIC (Hussain's proposal, researched:
  Parasuraman-Sheridan-Wickens 2000 levels; adaptive-beats-static, Calhoun
  2011; adjustable autonomy, Scerri et al. JAIR 2002 — grade A). Per
  symptom-type earned auto-apply: only D/R, deterministic, severity <= cap;
  each type needs N_TYPE supervised successes; FIRST auto failure demotes the
  type to propose-only (demote-fast), re-earn at 2x. C and I never auto.
  World gains per-type heterogeneous wrong-rates (a few rotten types among
  clean ones) and per-finding severity multipliers — heterogeneity is the
  mechanism dynamic exploits and static fencing cannot.

REV 4 (2026-09-08, on ruling): arm B_COMBINED = H38a + H38b as one policy.
  Pure-shadow measuring phase (28 days, prior); entries earn live auto via
  SHADOW COUNTERFACTUAL vindication — every auto-eligible finding scores the
  would-be auto outcome while the human still applies; H39 re-probe forced on;
  first live auto failure demotes the entry back to shadow re-earn at 2x.

CL-134 (2026-10-08, cluster F37-SALTED-HASH-SEEDS): "Reproduce on Hussain's
  machine" was not possible to the figure until this date. The per-type
  multiplier stream was seeded random.Random(hash(("types", seed)) & ...);
  hashing a tuple holding a str is salted per interpreter, so every fresh run
  drew a different set of rotten types. Measured over 32 interpreters: every
  VERDICT and DIRECTION held (B_FULL fails the constraint, B_FENCED and
  B_DYNAMIC pass it and beat A everywhere, 32 of 32), while the figures moved
  -- governance incidents 12,756-15,192 (addendum 219 recorded 14,940), and
  B_DYNAMIC's worst margin over A +0.26% to +0.40% (recorded +0.3%), a band
  about half the margin itself. The stream is now types_seed(seed). The
  decision rule above is unchanged; the D2/fault-localisation lesson "never
  hash()" is now enforced estate-wide by
  adaptive_apex/governance/salted_hash_scan.py.
"""

import random
import statistics
from dataclasses import dataclass

BASE_SEED = 20260908
N_SEEDS = 200
DAYS = 168  # 24 weeks, estate convention

FIND_RATE = 1.0
CLASS_MIX = {"I": 0.15, "D": 0.25, "R": 0.30, "C": 0.30}
SEVERITY = {"I": 1.0, "D": 0.6, "R": 0.4, "C": 1.2}
HUMAN_LATENCY = (0.5, 2.0)
CC_LATENCY = (2.0, 5.0)
WRONG_C_SWEEP = [0.3, 0.5, 0.8]
WRONG_RD = 0.05
WRONG_I = 0.05
HUMAN_CHECK_FACTOR = 0.5
APPLY_BUG_SWEEP = [0.005, 0.02]
APPLY_BUG_DAMAGE = (2.0, 6.0)
GOV_INCIDENT_DAMAGE = (5.0, 15.0)   # retained for reporting; NOT traded (D3)
FENCED_SHARE = 0.6
RAMP_N = 20
ROLLBACK_FACTOR = 0.3
FC_LAG_MEAN = 10.0
REPROBE_CATCH_SWEEP = [0.5, 0.7, 0.9]
REFIX_ATTEMPTS_MAX = 3
MAXA = REFIX_ATTEMPTS_MAX

# rev 3 — B_DYNAMIC parameters (all declared priors, grade E)
TYPES_PER_CLASS = 6   # rev3b: matched to the ~18-runbook scale (granularity defect fixed)
ROTTEN_SHARE = 0.15        # share of types with elevated wrong-rate
ROTTEN_MULT = 6.0          # rotten type wrong-rate multiplier
SEV_MULT_RANGE = (0.5, 2.0)
SEV_CAP = 1.0              # "small bugs": auto-eligible only if sev_mult <= cap
N_TYPE = 3            # rev3b                 # supervised successes to earn auto, per type
N_TYPE_REEARN = 6     # rev3b
SHADOW_PHASE_DAYS = 28  # rev4: pure-shadow measuring phase before any graduation (prior)         # after a demotion

@dataclass
class Result:
    damage: float
    wait: float
    incident: float
    apply_bug: float
    gov_incidents: int      # D3: a COUNT (constraint), not damage
    false_closures: int
    auto_share: float
    auto_wrong: int         # rev3b: wrong fixes that were AUTO-applied       # diagnostic: fraction of D/R fixes auto-applied

def types_seed(seed):
    """The seed of a world's per-type multiplier stream: the string
    'types|{seed}'. random.seed's version-2 scheme converts a str to an int
    with every bit used (CPython: the UTF-8 bytes plus their SHA-512), the
    same in every interpreter; the builtin hash() it replaces is salted per
    process. A str, not an int, so the stream stays distinct from the
    world's own random.Random(seed) (CL-134)."""
    return f"types|{int(seed)}"


def build_world(seed):
    """CRN (D2): one world = finding stream + per-finding draw vectors,
    identical for every arm."""
    rng = random.Random(seed)
    findings = []
    t = 0.0
    while True:
        t += rng.expovariate(FIND_RATE)
        if t >= DAYS:
            break
        r, acc, cls = rng.random(), 0.0, "C"
        for k, p in CLASS_MIX.items():
            acc += p
            if r <= acc:
                cls = k
                break
        draws = {
            "wrong":   [rng.random() for _ in range(MAXA)],
            "lat_h":   [rng.uniform(*HUMAN_LATENCY) for _ in range(MAXA)],
            "lat_cc":  [rng.uniform(*CC_LATENCY) for _ in range(MAXA)],
            "bug":     [rng.random() for _ in range(MAXA)],
            "bug_dmg": [rng.uniform(*APPLY_BUG_DAMAGE) for _ in range(MAXA)],
            "catch":   [rng.random() for _ in range(MAXA)],
            "lag":     [rng.expovariate(1.0 / FC_LAG_MEAN) for _ in range(MAXA)],
            "fence":   rng.random(),
            "type":    rng.randrange(TYPES_PER_CLASS),
            "sev":     rng.uniform(*SEV_MULT_RANGE),
        }
        findings.append((t, cls, draws))
    # rev 3: per-(class,type) wrong-rate multiplier, fixed per world
    # CL-134 (2026-10-08): was random.Random(hash(("types", seed)) & 0xffffffff),
    # salted per interpreter (see the CL-134 note in the module docstring).
    trng = random.Random(types_seed(seed))
    tmult = {}
    for cls in CLASS_MIX:
        for ty in range(TYPES_PER_CLASS):
            tmult[(cls, ty)] = ROTTEN_MULT if trng.random() < ROTTEN_SHARE else 1.0
    return findings, tmult

def run_world(world, arm, reprobe, wrong_c, apply_bug_p, reprobe_catch):
    findings, tmult = world
    wait = incident = bug_dmg = 0.0
    gov = fcs = 0
    aw = 0
    supervised = 0          # D1: human-applied successes of fenced classes
    auto_n = dr_n = 0
    # rev 3: per-type ledgers for B_DYNAMIC
    t_sup = {}              # supervised successes per (cls,type)
    t_dem = {}              # demoted flag -> required re-earn count
    t_shadow = {}           # rev4: shadow counterfactual successes per (cls,type)
    for (t0, cls, d) in findings:
        base_wrong = wrong_c if cls == "C" else (WRONG_I if cls == "I" else WRONG_RD)
        base_wrong = min(0.95, base_wrong * tmult[(cls, d["type"])])
        key = (cls, d["type"])
        t_cur = t0
        if cls in ("D", "R"):
            dr_n += 1
        for a in range(MAXA):
            auto = False
            if arm == "B_FULL" and cls in ("I", "D", "R"):
                auto = True
            elif arm == "B_FENCED" and cls in ("D", "R"):
                if d["fence"] < FENCED_SHARE and supervised >= RAMP_N:
                    auto = True
            elif arm == "B_DYNAMIC" and cls in ("D", "R"):
                need = t_dem.get(key, N_TYPE)
                if (d["fence"] < FENCED_SHARE and d["sev"] <= SEV_CAP
                        and t_sup.get(key, 0) >= need):
                    auto = True
            elif arm == "B_COMBINED" and cls in ("D", "R"):
                eligible = d["fence"] < FENCED_SHARE and d["sev"] <= SEV_CAP
                need = t_dem.get(key, N_TYPE)
                if (eligible and t_cur > SHADOW_PHASE_DAYS
                        and t_shadow.get(key, 0) >= need):
                    auto = True
                elif a == 0:
                    # rev4b: shadow scores EVERY D/R finding (eligibility gates
                    # application, never learning) — earning-base defect fixed
                    if d["wrong"][a] >= min(0.95, base_wrong):
                        t_shadow[key] = t_shadow.get(key, 0) + 1
                    else:
                        t_shadow[key] = 0   # a wrong counterfactual resets
            if cls == "C":
                lat = d["lat_cc"][a]
            elif auto:
                lat = 0.05
            else:
                lat = d["lat_h"][a]
            lat = min(lat, DAYS - t_cur)
            wait += SEVERITY[cls] * lat
            t_fix = t_cur + lat
            if t_fix >= DAYS:
                break
            if auto and d["bug"][a] < apply_bug_p:
                bug_dmg += d["bug_dmg"][a]
            if auto and cls in ("D", "R"):
                auto_n += 1
            p_wrong = base_wrong if auto else base_wrong * HUMAN_CHECK_FACTOR
            wrong = d["wrong"][a] < p_wrong
            if not wrong:
                if (not auto) and cls in ("D", "R"):
                    supervised += 1        # D1 fix
                    t_sup[key] = t_sup.get(key, 0) + 1
                break
            if auto and arm in ("B_DYNAMIC", "B_COMBINED"):
                t_sup[key] = 0             # demote-fast: first auto failure
                t_shadow[key] = 0
                t_dem[key] = N_TYPE_REEARN
            if auto:
                aw += 1
            if auto and cls == "I":
                gov += 1                   # D3: counted, not costed
            if reprobe and d["catch"][a] < reprobe_catch:
                det_lag = 0.1
            else:
                det_lag = d["lag"][a]
                fcs += 1
            det_lag = min(det_lag, DAYS - t_fix)
            inc_factor = ROLLBACK_FACTOR if (auto and arm == "B_FENCED") else 1.0
            incident += SEVERITY[cls] * det_lag * inc_factor
            t_cur = t_fix + det_lag
            if t_cur >= DAYS:
                break
    total = wait + incident + bug_dmg
    return Result(total, wait, incident, bug_dmg, gov, fcs,
                  (auto_n / dr_n) if dr_n else 0.0, aw)

WORLDS = None
def mc(arm, reprobe, wrong_c, apply_bug_p, reprobe_catch):
    return [run_world(w, arm, reprobe, wrong_c, apply_bug_p, reprobe_catch)
            for w in WORLDS]

def summ(rs):
    return (statistics.mean([r.damage for r in rs]),
            statistics.mean([r.wait for r in rs]),
            statistics.mean([r.incident for r in rs]),
            sum(r.gov_incidents for r in rs),
            statistics.mean([r.false_closures for r in rs]),
            statistics.mean([r.auto_share for r in rs]),
            statistics.mean([r.auto_wrong for r in rs]))

if __name__ == "__main__":
    WORLDS = [build_world(BASE_SEED + s * 7919) for s in range(N_SEEDS)]
    print(f"remediation_authority_sim rev2 | seeds={N_SEEDS} base={BASE_SEED} days={DAYS}")
    print("DECISION RULE (pre-registered, lexicographic per H19):")
    print(" (1) CONSTRAINT: zero governance incidents across all seeds;")
    print(" (2) then total damage must beat A across the ENTIRE sweep.\n")
    hdr = (f"{'wrongC':>6} {'aBug':>5} {'rp':>4} | "
           + " | ".join(f"{a:>26}" for a in ("A", "B_FULL", "B_FENCED", "B_DYNAMIC")))
    print(hdr); print("-" * len(hdr))
    dom = {"B_FULL": True, "B_FENCED": True, "B_DYNAMIC": True}
    gov_tot = {"B_FULL": 0, "B_FENCED": 0, "B_DYNAMIC": 0}
    for wrong_c in WRONG_C_SWEEP:
        for ab in APPLY_BUG_SWEEP:
            for reprobe, rp_catch in [(False, None)] + [(True, c) for c in REPROBE_CATCH_SWEEP]:
                cells, totals = [], {}
                for arm in ("A", "B_FULL", "B_FENCED", "B_DYNAMIC"):
                    m = summ(mc(arm, reprobe, wrong_c, ab, rp_catch or 0.0))
                    totals[arm] = m[0]
                    if arm != "A":
                        gov_tot[arm] += m[3]
                    extra = f" gov{m[3]:4d}" if arm == "B_FULL" else (
                            f" au{m[5]:4.2f}/aw{m[6]:4.1f}" if arm in ("B_FENCED","B_DYNAMIC") else "      ")
                    cells.append(f"dmg{m[0]:7.1f} fc{m[4]:5.1f}{extra}")
                for b in ("B_FULL", "B_FENCED", "B_DYNAMIC"):
                    if totals[b] >= totals["A"]:
                        dom[b] = False
                print(f"{wrong_c:>6} {ab:>5} {rp_catch if reprobe else '--':>4} | "
                      + " | ".join(f"{c:>26}" for c in cells))
    print("\nH39 value (arm A, wrongC=0.5, aBug=0.005):")
    for c in REPROBE_CATCH_SWEEP:
        off = summ(mc("A", False, 0.5, 0.005, 0.0))
        on = summ(mc("A", True, 0.5, 0.005, c))
        print(f"  catch={c}: damage {off[0]:.1f} -> {on[0]:.1f}, "
              f"false closures {off[4]:.1f} -> {on[4]:.1f}")
    print("\nLEXICOGRAPHIC VERDICT:")
    for b in ("B_FULL", "B_FENCED", "B_DYNAMIC"):
        c1 = "PASS" if gov_tot[b] == 0 else f"FAIL ({gov_tot[b]} governance incidents)"
        c2 = "beats A everywhere" if dom[b] else "does NOT beat A everywhere"
        print(f"  {b}: constraint {c1}; damage: {c2}")
