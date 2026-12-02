# R-CL729, fresh: the attention index's terms taken through the four steps again, with a forward test and a new step 4

Session A15, worktree wt-A15, 2026-12-02. Cluster F208-ATTENTION-INDEX-SURROGATE (CL-729), dispatched
from batch B-2026-12-02. CL-729's ruling cell is YES (the index terms are the spec, P-R13/P-R24), so
by amos-assistant's correction of 2026-12-02 the route is: the four steps in order, the ruling solved
here, the recommendation built PROVISIONAL (`tools/fold_claim.py claim --provisional`, Hussain's
direction of 2026-11-20, ledger 0766b79b), and the provisional and its break-test sent to
amos-assistant. Only the live act (the standing loop running the new index from a release) waits.

**Simulation leg:** scripts/mc_cl729_fresh_step4.py

**Why this note exists.** A2's note, `research/R-CL729-index-terms.md`, did the research and asks
R-CL729-1 (adopt `fh|300`), but `tools/ask_readiness.py` reads it NOT READY, and that cannot be
repaired after the fact: its step 1 landed after its pre-registration (511d674d after 0f0204de, O1
and O4), its first gate was committed with the note rather than alone (G1), and its results cite no
pre-registration commit (C1). Its findings are sound and are carried here by citation. This note:

1. cites steps 1 to 3 from A2's note by section and commit, re-measures each break on today's store,
   and adds the one test A2's note could not run: a FORWARD one, on the attempts made after its
   store copy was taken;
2. restates the recommendation in step 3, before anything is pre-registered;
3. runs a fresh step 4: a new pre-registration, a new gate committed alone, new seeds, new results.

Each step is its own commit, and `tools/ask_readiness.py` is run on this note before each one.

## 1. Step 1 — every option broken alone on our stores

### 1.1 What is carried, and from where

The options are A2's: the yield term Y ∈ {`hit` (shipped, addendum 194), `post` (CL-718's d
posterior as an index yield), `sur` (A8's surrogate index), `fh` (each patch's judged-pass rate
shrunk, N0 = 500, toward class mean × exp(β(h_p − h_c)), β fitted within class at the phase
boundary)} and the depletion scale D ∈ {24 (shipped, a priori), 300 (derived from data)}. Their
breaks, measured on the 2026-11-17 store, are A2's §13.2 (commit 511d674d): `hit` A2/A3 (class
confounding, inversion; A8 §3), `D = 24` B3 (an untested prior; M7 ρ 0.986), `post` P1 to P4, `sur`
S1 and S2, `fh` F1 to F3, `D = 300` D1 and D2. A2's M5 to M7 (§3, 0f0204de) are the reconciliation's
measurements.

### 1.2 Re-measured on today's store (derived from data)

Copies taken 2026-12-02 11:01Z of the live `bg_progress.jsonl` (sha256 908c9432c287090b) and the
2026-12-02 universe snapshot (sha256 367ae0019d60d1c6), read by A2's two read-only scripts unchanged
(`research/measure_cl729_index_terms.py`, `research/measure_cl729_step1_breaks.py`). Records:
`artifacts/cl729_fresh/step1_breaks_rerun.json` (the breaks; M5 to M7 printed in session and quoted).
39 mapped patches, 19,920 attempts, 39 judged passes.

| measure | A2 (11-16/17) | today (12-02) | moved? |
|---|---|---|---|
| M7 ρ(index, depletion) on the tick's INDEX_VALUE rows | 0.986 | **0.982** (tick 2026-12-02) | no: the index still ranks "least mined first"; its top four are again never-attempted patches (depletion 1.000, bonus ≈ 0.46) |
| M7 ρ(index, shrunk rung-1 yield) | −0.28 | −0.253 | no |
| M5 equity within-class ρ(hit, pass rate), ≥ 100 attempts | 0.648 (14 patches) | 0.594 (16) | slightly down, same sign |
| P1 patches ≥ 100 attempts whose own weight n/(n+500) < 0.5 | 13 of 21, median 0.34 | 14 of 23, median 0.368 | no |
| P3 history-over-current factor at the most-mined patch | 3.14 at 1,861 | 4.1 at 2,918 | grows with mining, as P3 says |
| P4 commodity | 0 in 878; 3/n 0.0034 | 0 in 964; 3/n 0.0031; two-level 0.00123 | no |
| F1 pooled β (1.92-unit interval); patch bootstrap p05/p95, share ≤ 0 | 11.75 (6.75–16.25); 6.25/34.5, 0 | **11.0 (6.25–15.5)**; 6.0/40.0, 0 | no: the sign holds |
| F2 tilt max | 10.13 (HK, 0 in 190) | 9.33 (HK, **0 in 233**) | the conflict deepens: see 1.3 F5 |
| D1/D2 patch-order profile, best S | ≈ 300 | 300 (−236.62; 24 −240.98; none −244.99) | no |
| D2 within (patch, family), best S | 50 | 24 (−176.48; 300 −179.55; none −182.93) | steeper within a family |

### 1.3 New: the forward test the first note could not run

Script `research/measure_cl729_fresh_step1.py` (new, read-only; argv the same two copies and the cut).
Record `artifacts/cl729_fresh/step1_forward_run1.json`. **The cut is chosen a priori**: the moment
A2's step-1 copy was taken, 2026-11-17T11:25 (A2 §13.1). Everything before it in file order is the
fit side (17,811 attempts, 39 passes); everything after is the forward side.

- **F1, the forward side:** 36 patches, **2,109 attempts, 0 judged passes** (equity 1,473, crypto
  339, forex 211, commodity 86).
- **F2, calibration of each depletion reading** (per-patch v0 profiled on the fit side, A2's
  Appendix A model, predicted forward; Poisson):

  | reading | expected forward passes | P(0 observed) |
  |---|---|---|
  | no depletion | 4.85 | **0.008** |
  | the class mean, no depletion (a history average) | 5.28 | **0.005** |
  | D = 300 | 2.33 | 0.098 |
  | D = 100 | 1.73 | 0.178 |
  | D = 50 | 1.43 | 0.239 |
  | D = 24 | 1.19 | 0.306 |

  **No depletion is rejected forward** (p 0.008), out of sample: the first forward confirmation of
  M6. Forward, the steeper scales fit better than 300 (likelihood ratio 24 against 300: e^(2.33−1.19)
  ≈ 3.1, weak). On the whole store the profile prefers 300 to 24 by e^4.36 ≈ 78. Summed, 100 and 300
  are level (−238.81, −238.95) and 24 is behind (−242.17): **300 stands, its interval does not move
  to exclude 100, and the forward side pulls toward the steep end.**
- **F3, does the cheap rung transfer forward?** On the 16 patches with ≥ 30 attempts each side, the
  fit-side hit yield ranks the forward hit yield at **ρ 0.90**. Rung 1 is stable; a pass-rate ranking
  cannot be tested forward at 0 passes.
- **F4, the judged pass rate across the same cut, family-adjusted:** 412 judged rows forward; at the
  fit side's per-family pass rates 2.74 passes were expected; 0 seen, **P(0) 0.065**. Not a measured
  break in the judge at the a-priori cut. (Descriptively the last recorded pass is 2026-11-06; a cut
  chosen there would be hindsight and is not used.)
- **F5, the tilt break on the whole store** (pooled within-class β by A2's Poisson profile, **11.0,
  interval 6.25–15.5**): `fh` ranks **equity/HK/unclassified FIRST** (fh 0.0157) above US/semis (9 in
  569, 0.0117). HK's synthetic rate 0.0230 predicts **5.36 passes in its 233 attempts; it has 0; P(0
  or fewer) 0.0047**. It is the only patch where the prior-predictive probability of its own count is
  below 0.05 with a synthetic rate above its class mean. A2's L7, which rested on 0 in 190
  (P 0.004), now rests on 0 in 233, and the patch still leads.

### 1.4 The breaks, option by option, as they stand today

| option | break | today's evidence |
|---|---|---|
| `hit` | A8's A2/A3 carry; at D = 24 it barely decides | M7 ρ −0.253 |
| `D = 24` | an untested prior that dominates the ranking | M7 ρ 0.982 |
| `D = none` | **NEW: rejected forward** | F2 p 0.008 |
| `post` | P1 (mostly the class mean), P2 (no within-class signal), P3 (depletion counted twice), P4 (zero-pass class) | 1.2 |
| `sur` | S1 (replaces the patch's own passes), S2 (= P4) | A2 §13.2, unchanged by design |
| `fh` | F1 holds (sign sure); **F2, the tilt, is the live break: the store's top-ranked patch under `fh` is a 0-pass patch its own prior calls improbable (P 0.0047)**; F3 (= P3, P4) | 1.2, 1.3 F5 |
| `D = 300` | D1 (one scale for all classes); forward it is the shallow end of what fits | 1.2, 1.3 F2 |

**What step 1 leaves for step 2:** the F2 break is no longer a hypothetical in a wide world; it
decides today's top slot. A2's refinement for it (A, a derived prior strength) was measured harmful
(A2 §14). Step 2 researches other remedies at that break: a per-patch prior-data conflict check, a
heavy-tailed prior, and limited translation.

## 2. Step 2 — research at each break

### 2.1 Carried by citation

A2's graded sources stand for every break they were read for, with the corrections A2's §15
(dc3f059e) made: T1 Fay & Herriot 1979 (A; shrink a rare direct rate toward a covariate regression,
`fh`), T2 Peherstorfer et al. (A; weight the cheap rung by its measured relation to the costly one),
T3 Kallus & Mao 2020 (A−; a surrogate supplements scarce outcomes, never replaces them: against `hit`
and `sur`), T4 Green 1980 / Kilpatrick et al. 2020 (A / preprint; depletion inferred from the
forager's finds: against `D = 24`), T5 VanderWeele 2013 and T6 Pearl & Bareinboim (A, against: a
pooled surrogate relation can reverse; fit within class and re-fit each boundary), T7 Athey et al.
(A, conditional; fit the surrogate where both rungs are seen) — A2 §9, 0f0204de. U1 to U6 for P3, P4
and F2 — A2 §13.3 (511d674d) as corrected in §15 (U1 and U5 each lost a clause; U2 to U4 partial,
U6 verified). Nothing in today's re-measure (§1.2) reverses any of them.

### 2.2 New: remedies at the live break, F2 (the tilt outruns the patch's own evidence)

Read 2026-12-02 by a delegated research leg (WebSearch, WebFetch). Several primary PDFs came back
unreadable (Evans & Moshonov, Box, Bayarri & Berger, O'Hagan & Pericchi, Efron & Morris's JASA text);
the depth reached is stated per row, and the fetch tool cut quotes at 125 characters.

| Grade | Source | Reached | Verbatim | For the F2 remedy |
|---|---|---|---|---|
| A | Evans & Moshonov 2006, *Bayesian Analysis* 1(4):893, doi 10.1214/06-BA129 | abstract; the check's definition second-hand via Nott et al. | "the prior may place most of its mass on parameter values that are not feasible in light of the data"; "prior-data conflict can be overcome if sufficient data is available" | DETECTS conflict by the prior-predictive tail of a sufficient statistic (HK: P 0.0047). Prescribes no fallback in what was read |
| A | Box 1980, *JRSS A* 143(4):383 | not read (scan unreadable); via Nott et al. | (Nott et al.:) "a prior-data conflict check is a prior predictive check" | the origin of the tail check; no content used beyond that |
| A | Evans & Jang 2011, *Statistical Science* 26(3), doi 10.1214/11-STS357 | primary, 100k of 123k characters | "a substitute prior that is weakly informative relative to the base prior"; "Of course, we must still report the original conflict and how this was resolved."; "While selecting the prior based on the observed data is not ideal" | the sanctioned fallback is a WEAKER version of the same prior, from a hierarchy set before the data, and the conflict is reported. Falling to the class mean (β = 0) is a weaker prior in the regression part only |
| A | Nott et al. 2020, *Bayesian Analysis*, doi 10.1214/20-BA1204 | primary, 100k characters | "how to handle a conflict depends on why the conflict occurred"; "It may seem problematic from a Bayesian point of view to change the prior after looking at the data."; "it is desirable to check the different parts of the prior separately" | **against a hard switch** (double use of the data). For a hierarchical prior, check the regression level apart from the class mean: HK's conflict is with the tilt, not the class mean |
| A | O'Hagan & Pericchi 2012, *Braz J Prob Stat* 26(4):372, doi 10.1214/11-BJPS164 | abstract | "Bayesian modelling with heavy-tailed distributions has been shown to produce more reasonable conflict resolution"; "The less favoured source is ultimately wholly or partially rejected as the conflict becomes increasingly extreme." | **argues the other way**: a heavy-tailed prior discounts itself smoothly, with no data-dependent switch. Its formal results "do not begin to address" complex models; Poisson-gamma not seen |
| E | Egidi, Pauli & Torelli, arXiv 1708.00099 | abstract; unrefereed | a mixture of informative and diffuse priors weighted to favour "the first component if a prior-data conflict arises" | a smooth middle between switch and heavy tail; worth pre-registering |
| A | Efron & Morris 1971/1972, RAND R-647 / *JASA* 67:130 (limited translation) | abstract of the RAND report | "do nearly as well as their prototypes when the assumptions about the a priori information are valid"; "not subject to the gross errors of their prototypes when a priori information is misleading" | cap how far any patch's estimate moves from its own direct estimate; no trigger. Already cited in this repo (R-F07 line 94) |
| A (venue; abstract not reached) | Sinha & Rao 2009, *Can J Stat* 37:381 | secondary snippets only | (not quoted: snippets only) | an outlying area can distort the fitted β itself: HK enters the β fit |
| E | Kurisu, Ishihara & Sugasawa, arXiv 2108.11551; Chakraborty, Datta & Mandal, arXiv 1510.04482 | abstracts | (Chakraborty et al.:) "a two-component normal mixture model" | Fay-Herriot EB is unreliable with outlying areas; robust fits exist, each with a tuned constant |

**Not covered by any source:** our scale (0 to 12 events, prior strength 500), and how any remedy
behaves on a RANKING rather than on estimation error. Both are for the simulation.

### 2.3 What step 2 settles and what it leaves

- **Settled (A, both ways):** a fixed-strength regression prior can override contradicting data at
  the edge of the covariate's support, and the literature treats this as a known failure with known
  remedies (Evans & Moshonov detect it; Efron & Morris and O'Hagan & Pericchi bound it).
- **Open, for step 3 to choose among and step 4 to test:** (K) a conflict check on the regression
  level that drops that patch's tilt (β → 0, its class mean) and REPORTS it (Evans & Jang's form,
  Nott et al.'s level-wise check; at the cost Nott et al. name); (L) limited translation, capping
  the tilt's move (no trigger; one new constant); (H) a heavy-tailed prior (no trigger; no
  Poisson-gamma form read). A2's (A), a derived prior strength, stays rejected (A2 §14, harmful).
- **F2's scope, from Sinha & Rao:** the edge patch also moves β. Measured in step 3.

## 3. Step 3 — the refined set and the recommendation

### 3.1 Each step-2 remedy broken on the store before it is carried

Measured in session on step 1's record (`artifacts/cl729_fresh/step1_forward_run1.json`, F5 rows: the
23 patches with ≥ 100 attempts; hit yields rounded there to three places, so the pooled β reads 11.25
here against F5's 11.0).

| remedy | on today's store | break | carried? |
|---|---|---|---|
| **K** — a patch whose own count is improbable under its synthetic prior (prior-predictive P(≤ own count) < 0.05, synthetic above its class mean) loses its tilt: its prior becomes the class mean (β → 0 for that patch alone), β itself is unchanged, and the patch is REPORTED | HK falls from 1st (0.0157) to 0.0017; the top five become US/semis 0.0117 (9 in 569), KR 0.0064, CH 0.0057, UK 0.0045, forex 0.0043, each with passes of its own | uses the data twice (Nott et al. 2020); 0.05 is a conventional level, chosen a priori, not fitted; it is a one-sided switch (only a prior ABOVE the class mean is dropped) | **yes**, as `fhK` |
| **K2** — K, and β re-fitted without the conflicted patches | β moves from 11.25 (6.25–15.75) to **26.25 (17.5–35.25)**: the two intervals do not overlap. One patch holds β down (Sinha & Rao's point, measured) | a re-fit on one exclusion doubles every other patch's tilt: F2 moves to the next edge patch instead of being cured; small N (one patch decides β) | **no** (breaks on the store) |
| **L** — limited translation: no patch's yield above the one-sided 95% Poisson upper bound of its own rate (3/n at 0 passes) | HK capped at 3/233 = 0.0129, **still first** above US/semis 0.0117 | the cap binds (0.0129 < 0.0157) but does not cure the measured case: at 0 passes, 3/n falls below US/semis's 0.0117 only past n ≈ 257 | **no** (does not move the verdict on the store: by R3 that is the finding) |
| **H** — a heavy-tailed prior | not built: no Poisson-gamma form was read (O'Hagan & Pericchi's formal results "do not begin to address" such models) | an unread construction would be an a-priori model | **no**; recorded as LIMIT L8 |
| A2's **A** (derived prior strength) | — | measured harmful (A2 §14) | no |
| A2's **C** (two-level class means) | commodity's prior 0.00123 instead of the floor | +0.018 where a class shows no passes, below MATERIAL (A2 §14) | carried as a build-time option, as A2 offered |

### 3.2 The recommendation, stated before anything is pre-registered

**R-CL729-1, restated: adopt `fhK|300`** — A2's `fh|300` with remedy K:

1. the index's yield is each patch's judged-pass rate shrunk (N0 = 500, A2's a-priori strength)
   toward its class mean × exp(β(h_p − h_c)); β and the class means fitted within class by Poisson
   ML at each phase boundary and frozen for the phase; the first fit at the adoption tick;
2. **K**: at the same boundary fit, a patch whose own count has prior-predictive probability < 0.05
   under its synthetic rate, where that rate exceeds its class mean, takes the class mean as its
   prior for the phase, and the fit record lists it by name with its expected and observed passes
   (A2's report (iv) becomes the rule's own record);
3. the yield rescaled to rung-1 units (its attempt-weighted pool mean equals the pool hit yield), so
   the exploration bonus (P-R15) and the cost step keep their units;
4. P-R24's depletion scale moves 24 → 300 (derived from data, A2 M6, confirmed forward at §1.3 F2);
5. a boundary fit whose β interval covers 0 is recorded and the index then behaves as `post`;
6. C (two-level class means) is NOT taken in the provisional build (below MATERIAL); it stays an
   option for Hussain.

**What decides between `fhK` and A2's `fh` in step 4:** K must not lose more than NO_LOSS anywhere
and must cut the zero-pass focus share where F2 bites. If `fhK` does not qualify, or ties `fh` within
0.01 (the simpler wins), the recommendation reverts to A2's `fh|300` with report (iv), and that is the
finding.

**Alternatives carried for the ask:** B `post|300` (no slope; best only where the store had no
within-class signal); C status quo (the index ranks least-mined first, §1.2).

### 3.3 What step 4 must test, and the worlds it needs

- A2's six worlds (confounded, aligned, mixed, mixed_flat, mixed_wide, sparse_class), draw for draw
  (imported), and one new world **edge**: mixed_wide with one equity patch per world moved to the
  top of its class's hit range with its true rate at the class mean (the HK case, derived from data:
  HK's hit 0.815 against equity's 0.61, its observed 0 in 233). It is F2's scenario, which A2's
  worlds made rare.
- Variants: `hit|24` (shipped, the plant), `post|300`, `fh|300`, `fhK|300`.
- New seeds; MATERIAL and NO_LOSS as A2 §8.

## 4. Step 4 — Pre-registration

Written and committed before the gate script is committed. The gate is
`scripts/mc_cl729_fresh_step4.py`; it is committed ALONE in the next commit and not edited between
that commit and its run. A one-world smoke run (seed label 00000999, 1 world per kind) was made only
to confirm every variant and world executes; its output went to /dev/null unread and its record was
deleted.

**What is reused, stated.** A2's two gates are imported unchanged (`scripts/mc_cl729_index_terms.py`,
`scripts/mc_cl729_step1_refined.py`): the State, the depletion truth (300), the fh fit, the yields,
and the six worlds. A2's `fh|300`, `post|300` and `hit|24` figures were measured there on seeds 7, 11,
739936 and 739937; re-measuring them on new seeds is a confirmation, not an independent test. What is
new is `fhK` and the `edge` world.

**Variants:** `hit|24` (SHIPPED; the plant), `post|300`, `fh|300`, `fhK|300` (section 3.2).

**Worlds:** A2's confounded, aligned, mixed, mixed_flat, mixed_wide, sparse_class, and `edge`
(mixed_wide with one equity patch moved to its class's mean hit + 0.20, capped 0.95, true base rate
the class parameter 0.0029; drawn after the world from the equity patches with ≥ 150 prior
attempts). EDGE_LIFT 0.20 derived from data (HK 0.815 against equity 0.61); the 150 floor chosen a
priori (A2's zero-pass report floor). 60 worlds per kind per seed; T = 90; K = 8.

**Constants:** K_LEVEL 0.05 (chosen a priori, the conventional prior-predictive level); N0 500,
MATERIAL 0.05, NO_LOSS 0.02 (A2 section 8, a priori).

**Seeds:** fixed **1729** and **2208** (new, chosen a priori from the row and cluster numbers); fresh =
int(the first 8 hex characters of THIS commit's sha, 16), passed as `--prereg <sha>`.

**Score:** value over oracle (VoO), A2's.

**Decision rule.**
- (i) **Plant:** shipped `hit|24` in mixed_wide at or below the best other variant's VoO − MATERIAL
  on every seed. If it does not read RED, the gate is not evidence and RESULT is RED.
- (ii) **Twin:** a second run with `--k-level 0` (K never fires) must give `fhK|300` exactly `fh|300`'s
  VoO in every kind and seed. If not, the K arm is not fh plus K, and no figure of fhK is used.
- (iii) **Qualify:** on every seed, gain ≥ MATERIAL over shipped in mixed, confounded AND mixed_wide;
  loss ≤ NO_LOSS against shipped in aligned, mixed_flat, sparse_class AND edge.
- (iv) **Choose:** among qualifiers, the highest mean VoO over the seven kinds and three seeds; ties
  within 0.01 go to the simpler, in the order `post|300`, `fh|300`, `fhK|300`.
- (v) **What it changes:** R-CL729-1 recommends the chosen variant. If `fhK|300` is not chosen, the
  provisional build is A2's `fh|300` (or the chosen one) with A2's report (iv), and K is dropped
  as a finding (R3).

**Reported whichever way it goes:** per variant, kind and seed, VoO, the zero-pass focus share, the
edge patch's focus share (edge world), fhK's mean flagged count per world (a flag in `aligned` or
`mixed_flat` is a false fire by construction of those worlds' slope) and the share of edge worlds
whose edge patch K flags; and fhK − fh per kind and seed.

**What would change the recommendation, named now:** a fhK loss against fh above NO_LOSS in any kind
on any seed is reported as K's cost even where rule (iv) chooses fhK.

## 5. Step 4 — Results, against the pre-registration at 76daaf4c

Run 2026-12-02 after the gate was committed alone at 25a1ad0b, unedited. Seeds 1729, 2208 and
1994043212 = int("76daaf4c", 16); 60 worlds per kind per seed. Records
`artifacts/cl729_fresh/gate_step4.json` (with `.log`) and the twin run
`artifacts/cl729_fresh/gate_step4_twin.json` (with `.log`). **RESULT GREEN. Rule (iv) chooses
`fh|300`, not `fhK|300`, so by rule (v) the recommendation reverts to A2's `fh|300` with A2's report
(iv), and K is dropped as a finding.**

- **(i) Plant: RED on every seed** (shipped `hit|24` in mixed_wide 0.49 against the best ≥ 0.80).
- **(ii) Twin: holds.** With `--k-level 0`, fhK equals fh in every kind and seed ("twin fhK == fh:
  True"), so the K arm is fh plus K and nothing else.
- **(iii) Qualifying on every seed:** `post|300`, `fh|300`, `fhK|300`.
- **(iv) Chosen: `fh|300`.** Mean VoO over seven kinds and three seeds: fhK 0.7807, fh 0.7805, post
  0.7350, shipped 0.4852. fhK leads fh by 0.0002, inside 0.01, so the simpler `fh` wins.

Mean VoO over the three seeds:

| variant | confounded | aligned | mixed | mixed_flat | mixed_wide | sparse_class | **edge** |
|---|---|---|---|---|---|---|---|
| hit\|24 (SHIPPED) | 0.467 | 0.578 | 0.486 | 0.379 | 0.493 | 0.497 | 0.497 |
| post\|300 | **0.739** | 0.757 | 0.743 | 0.718 | 0.746 | 0.697 | 0.746 |
| fh\|300 | 0.708 | **0.885** | **0.781** | **0.792** | **0.800** | **0.731** | 0.767 |
| fhK\|300 | 0.708 | 0.885 | 0.780 | 0.792 | 0.800 | 0.731 | **0.768** |

**Reported whichever way it went.**
- **fhK − fh** per kind and seed lies in −0.0008 to +0.0015; the largest gain is edge's (+0.0007 to
  +0.0013). No loss approaches NO_LOSS. **K costs nothing and buys nothing material.**
- **K fires rarely where it should and sometimes where it should not.** Mean flagged patches per
  world 0.22 to 0.33 in edge, but **0.07 to 0.45 in aligned and mixed_flat**, where a flag is a false
  fire by construction. **The edge patch is flagged in only 15 to 18% of edge worlds**: with ≥ 150
  prior attempts at the class rate, its own count is seldom improbable enough at the 0.05 level
  before the phase starts.
- **F2's symptom is real in the edge world, and costs little value.** The planted patch is in the focus
  on 33% of ticks under fh (30% under fhK, 8.5% under shipped), but edge VoO is 0.767 for fh
  against 0.800 in mixed_wide without the plant: about 0.03, inside what fh gains over shipped (+0.27).
- **Zero-pass focus share** in mixed_wide: shipped 0.41, post 0.15, fh 0.13, fhK 0.13 (A2's 0.41 /
  0.15 / 0.13 confirmed on new seeds).
- **The edge patch moves β, as Sinha & Rao warn and step 3 measured:** fh's median β is 4.1 to 5.1 in
  edge against 7.4 to 8.2 in mixed_wide.
- **A2's figures confirmed on new seeds** (a confirmation, not an independent test): fh|300 against
  shipped, post leading only in confounded (by 0.03).

**What step 4 changes.** By R3, a remedy that does not move the verdict is the finding: K is right
about the store's HK (P 0.0047), but across worlds it fires on as many healthy patches as conflicted
ones and the conflict it targets costs ≈ 0.03 of value. **R-CL729-1 stands as A2 asked it: adopt
`fh|300`**, with A2's (i) to (v), and report (iv) — the boundary fit lists every patch whose synthetic
rate predicts ≥ 3 passes where it has 0 (HK today) — as a report, not a rule. Remedy H (a heavy-tailed
prior) stays LIMIT L8, unbuilt.

**Agreement:** the store (step 1: the index ranks least-mined first, ρ 0.982; no depletion rejected
forward, p 0.008; the within-class slope's sign holds, β 11.0), the research (A2's T1–T7 and U1–U6:
fit the cheap rung to the costly one within class, keep the costly rung in the estimate, infer
depletion from the forager's own finds; step 2: conflict remedies exist and each has a cost) and the
simulation (fh|300 chosen on new seeds, GREEN, plant RED, twin holds) agree that `fh|300` replaces the
shipped index. They DISAGREE on HK: the store calls it a conflict, the literature names remedies, and
the simulation shows the remedy immaterial across worlds and noisy in the coverage twins. The
recommendation follows the simulation and keeps the store's case as report (iv), where a sitting can
see it.
