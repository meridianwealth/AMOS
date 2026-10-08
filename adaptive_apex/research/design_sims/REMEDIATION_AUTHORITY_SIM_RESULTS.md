# remediation_authority_sim — RESULTS AND RULING TEXT
2026-09-08 · rev 2 · seeds 0–199, base 20260908 · 24-week worlds · grade D (own sim)
Reproduce on Hussain's machine before ratification. Decision rule pre-registered
(lexicographic per H19): (1) zero governance incidents; (2) beat A across the sweep.

## Correction record (break-your-own-fix, rev 1 → rev 2, same day)
D1 ramp deadlock (B_FENCED silently ran as A) — supervised successes now count
human-applied fenced-class fixes. D2 unfair worlds — common random numbers; all
arms face identical finding streams and draw vectors. D3 weighted-sum scoring —
rev 1 traded governance incidents as damage-days, exactly the mistake H19
forbids; rev 1's "B_FULL wins" headline is VOID.

## Headline figures (means over 200 seeds)
- B_FULL: FAILS the constraint in every configuration — mean 1.4 wrong
  auto-applied governance inputs (fix class I) per 24 weeks. Damage advantage
  irrelevant; lexicographically dead.
- B_FENCED: constraint PASS by construction (never touches I). Beats A in all
  24 swept configurations, margins +3.3% to +7% damage; auto share of D/R 0.50
  after the 20-success supervised ramp.
- H39 fresh-seed re-probe at close (arm-independent): at catch 0.9, false
  closures 19.4 → 2.0 per 24 weeks and total damage −31% (562.6 → 389.6 at
  wrongC=0.5). The largest single effect in the whole sim.

## Adversarial sensitivity (worst-case margin of B_FENCED over A)
baseline +3.3% · human check 2x stronger +4.4% · owner page latency 0.1–0.5d
+0.5% · R/D wrong-rate 3x +3.7% · rollback worthless +2.3% · ALL FOUR combined
−7.9% (flips in 15/18 configs). The load-bearing prior is OWNER PAGE LATENCY:
below ~0.5 days the auto-apply advantage vanishes and residual auto risk tips
the direction. Page latency is measurable live (ALIVE checker) — this is a
re-rule-from-measurement quantity, not a guess to make now.

## Register-ready ruling text
H38a (resolves the parked 2026-09-08 authority question). The Remediation
Controller is ORCHESTRATE-ONLY. B_FULL is REJECTED: auto-applying governance
inputs violates the mandate constraint by construction (sim: wrong auto-applied
I-class in every configuration; grade D, seeds named; research grade A/B on
file). B_FENCED is DEFERRED, not rejected: direction favors it everywhere under
baseline and single-adversarial priors, constraint-clean, but the margin is
one-tenth of H39's effect and collapses when owner page latency is under ~0.5
days — an unmeasured quantity. Re-examine when ALIVE has measured page-response
latency over one full phase (H16 pattern). H39 is RATIFIED on its own basis:
the fresh-seed false-closure re-probe at close is the highest-value change
tested (false closures 19.4 → 2.0 per 24 weeks; damage −31% at catch 0.9;
arm-independent; grade D).

## Honesty notes
All parameters are declared priors (grade E) except the wrongC shape (APR
literature, grade A, rates non-transferable) and the apply-bug basis (incident
record, grade B, qualitative). Absolute day-counts are not estate-transferable;
only directions and orderings carry. Fresh seeds per estate law; worlds
regenerate identically from the named base seed.

---
# REV 3 ADDENDUM — B_DYNAMIC (Hussain's proposal, 2026-09-08)

## Design tested
Per-symptom-type earned auto-apply, built entirely from existing estate
machinery: only D/R classes, deterministic share, severity <= cap ("small
bugs"); each runbook-entry type earns auto rights with 3 supervised successes;
FIRST auto failure demotes the type to propose-only (demote-fast), re-earn at
2x; C and I permanently diagnostic-only. World upgraded: heterogeneous
per-type wrong-rates (15% rotten types at 6x; stress: 40% at 10x) — the
mechanism dynamic exploits and a static fence cannot.
Research basis (grade A): Parasuraman-Sheridan-Wickens 2000 levels of
automation; performance-based adaptive automation beats static allocation
(Calhoun et al. 2011); adjustable autonomy (Scerri et al., JAIR 2002).
Correction record: rev 3 first ran with 12 types x 5 successes — unearnable
inside 24 weeks at the estate finding rate; the arm silently collapsed into A
(auto share 0.02). rev 3b matches granularity to the ~18-runbook scale
(6 types/class, 3 to earn, 6 to re-earn).

## Results (200 seeds, CRN, lexicographic)
- Constraint: PASS by construction (never touches I).
- Baseline: beats A in all 24 configs but thinly (worst +0.3%); auto share
  0.11 of D/R; auto-applied wrong fixes 0.9/24wk vs the static fence's 4.7.
- Adversarial ALL-FOUR (fast owner + strong human check + 3x R/D errors + no
  rollback) — where the static fence COLLAPSES (worst -22.6%, 22.4 auto-wrong
  /24wk) — dynamic degrades gracefully: worst -2.7%, auto-wrong 2.4.
- Rotten-world stress (40% types at 10x): fence keeps its damage edge only by
  eating 16.7 auto-wrong fixes/24wk; dynamic caps auto-wrong at 2.0 and sits
  at A-level damage.

## Direction-level conclusion
B_DYNAMIC's value is not speed — it is BOUNDED AUTO-RISK WITH GRACEFUL
DEGRADATION: auto-caused wrong fixes capped ~1-2.5/24wk under every stress
tested, never losing badly anywhere, while the static fence wins more on
calm priors and fails hard on adversarial ones. For an estate whose
constitution prices false actions above waiting, dynamic is the right SHAPE;
H39's re-probe remains the dominant lever regardless of arm.

## Register-ready ruling text
H38b (proposal, subject to Hussain's ruling). H38a stands: the controller
remains orchestrate-only today. B_DYNAMIC is adopted as the DESIGNATED
EVOLUTION PATH, entering as a SHADOW capability per the H43 shadow-first
rule: from day one the controller computes, for every I/D/R work order, what
it WOULD have auto-applied under the dynamic policy and records the
counterfactual vindication per runbook entry — earning nothing, touching
nothing. Real auto-apply authority per entry is a future ruling, taken only
on (a) measured shadow vindication per entry, (b) measured owner page
latency (the load-bearing prior), and (c) the H12 ladder applied to the
apply path. Demote-fast is permanent: one live auto failure de-authorises
the entry. C and I are diagnostic-only in perpetuity. Provenance: this sim
rev 3b (grade D, seeds named), research grade A on file.

---
# REV 4 ADDENDUM — B_COMBINED (H38a + H38b as one policy, ruled 2026-09-08)

## Design tested
Orchestrate-only with H39 re-probe live from day one; 28-day pure-shadow
measuring phase; the shadow ledger scores the would-be auto outcome of EVERY
D/R work order (eligibility gates application, never learning — rev 4b
correction: rev 4 gated learning on eligibility, starving entries to ~1.5
counterfactuals per 24 weeks; the arm silently collapsed into A, auto 0.01);
an entry graduates to live auto only on 3 CONSECUTIVE correct counterfactuals
(any wrong counterfactual resets to zero); severity-capped, D/R only, C and I
never; first live auto failure demotes back to shadow re-earn at 2x.

## Results vs A+H39 (200 seeds, CRN, all three worlds)
- Baseline: worst +0.5%, 0/12 flips, auto share 0.09, auto-wrong 0.5/24wk
  (dynamic-alone: +0.6%, 0.9).
- Adversarial ALL-FOUR: worst -0.7% (dynamic-alone -1.7%), auto-wrong 0.9
  (dynamic 2.5).
- Rotten world (40% types at 10x): worst +0.3%, auto-wrong 0.5 vs dynamic's
  2.0 — the consecutive-reset shadow earning acts as a NATURAL ROTTEN-TYPE
  FILTER: bad types cannot string 3 consecutive correct counterfactuals and
  never graduate. This filtering is the combined arm's discovered mechanism.

## Direction-level conclusion
B_COMBINED dominates dynamic-alone on auto-risk in every world at no material
damage cost, and never loses more than -0.7% against pure orchestrate+re-probe
anywhere. The ratified H38a+H38b package is confirmed, with two sim-backed
refinements to write into H38b's text: (1) the shadow ledger scores every
I/D/R work order, with eligibility gating application only; (2) graduation
requires CONSECUTIVE shadow vindications, reset on any wrong counterfactual.
Grade D, seeds named, reproduce on Hussain's machine before landing.

# CL-134 NOTE (2026-10-08, appended; nothing above is edited)

The figures above were each ONE draw of the per-type multipliers, not a
reproducible result: the multiplier stream was seeded from Python's builtin
hash() of ("types", seed), which is salted per interpreter. Measured over 32
interpreters (PYTHONHASHSEED 0-31) with the script as it then stood: every
VERDICT and every direction held, 32 of 32 - B_FULL fails the constraint,
B_FENCED and B_DYNAMIC pass it and beat A in every swept configuration. The
magnitudes moved: governance incidents 12,756-15,192 (addendum 219 recorded
14,940), B_DYNAMIC worst margin over A +0.26% to +0.40% (a band about half
the margin), B_FENCED worst margin +3.13% to +3.36%, H39 false closures at
catch 0.9 from 24.5-25.9 down to 2.5-2.8.

The stream is now seeded by types_seed(seed) (a str seed, deterministic in
every interpreter) and the script's whole output is byte-identical under any
salt. Its run, saved as artifacts/remediation_authority_sim_cl134.txt: B_FULL
14,952 governance incidents; B_FENCED worst +3.27%, auto 0.52, auto-wrong
4.9-5.0; B_DYNAMIC worst +0.34%, auto 0.11, auto-wrong 0.9; H39 at catch 0.9
25.6 -> 2.7 false closures, damage 631.5 -> 408.5 (-35.3%). The decision rule
and the ruled package are unchanged.

NOT re-derivable from the repo: the REV 4 B_COMBINED figures (+0.5%, -0.7%,
+0.3%, auto-wrong 0.5-0.9). They came from a driver over run_world that was
never committed, in worlds whose changed constants were not recorded.
Research note: research/R-CL134-salted-hash-seeds.md.
