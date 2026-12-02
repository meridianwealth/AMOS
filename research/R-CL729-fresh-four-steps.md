# R-CL729, fresh: the attention index's terms taken through the four steps again, with a forward test and a new step 4

Session A15, worktree wt-A15, 2026-12-02. Cluster F208-ATTENTION-INDEX-SURROGATE (CL-729), dispatched
from batch B-2026-12-02. CL-729's ruling cell is YES (the index terms are the spec, P-R13/P-R24), so
by amos-assistant's correction of 2026-12-02 the route is: the four steps in order, the ruling solved
here, the recommendation built PROVISIONAL (`tools/fold_claim.py claim --provisional`, Hussain's
direction of 2026-11-20, ledger 0766b79b), and the provisional and its break-test sent to
amos-assistant. Only the live act (the standing loop running the new index from a release) waits.

**Four-step: step 2 of 4**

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
