# R-CL729 — what the attention index should rank on (F183-SHADOW-COMPARATOR-DEPLETION, CL-729)

Session A2, worktree wt-A2, 2026-11-16. Base bdd3f28b. RESEARCH ONLY: CL-729 is unruled and
was sent to research by Hussain (ledger dated note under addendum 1250, 9bc02334: *"Send CL-729
for research under your four steps?"* — *"yes"*). The index terms are the spec
(`amos_edge_prospecting_v4.yaml`), so this note ends in one ask and nothing is built before it.
CL-718 (adopt d) is ruled (addendum 1248) and is built after this ask, by amos-assistant's order.

**The method is Hussain's four steps** (ledger a1a58fce, carried in A8's
`research/R-F183-shadow-comparator.md`): (1) break-test the candidate index terms; (2) research
at the breaks, sources re-read; (3) refine; (4) a pre-registered simulation in the confounded and
aligned worlds. The candidates the sending note names: raw yield (shipped), a conversion-to-pass
term (as CL-718's d), a surrogate index (as A8's e).

## 1. Route (R4)

**The claim** (A8, door row CL-729): the index ranks on the rung-1 surrogate.
`adaptive_apex/prospecting/attention_index.py`: *"index = shrunk_yield_per_cost x
extractability x (1 - crowding)^1 x depletion + exploration_bonus"*; `scripts/run_prospecting.py`
feeds it *"presence HITS are "edge concentration found" (rung 1) and every attempt is spend"*.

1. **Cached data** — measured, §3 (M5–M7). It answers, and it changes the claim's shape: on the
   live tick the index's rank follows DEPLETION (ρ 0.986), not the rung-1 yield (ρ −0.28).
2. **The docstring** — depletion is *"Scale a priori"*; the yield is *"discounted find-yield"*,
   with no rung named.
3. **Provenance and its scope** — `DEPLETION_SCALE = 24.0`, *"A priori (P-R24, foraging
   analogue); grade E until measured"*. By clause (c) this declares the ABSENCE of a measurement,
   never the value; M6 measures it.
4. **Consumers** — `focus_allocator.allocate_attention` (top-K focus, the shadow's weakest
   incumbent), `level_move` (cost step), the creation loop's attention hand-off, the
   pre-screener's `patch_rank`.
5. **The store** — `data/loop_state/bg_progress.jsonl` (outcomes), `data/prospecting/fabric_ledger.jsonl`
   (INDEX_VALUE rows), the 2026-11-16 universe snapshot; all live, read-only, 2026-11-16.
6. **The ledger** — addendum 194 (2026-09-04) wired *"presence HITS as finds, ATTEMPTS as spend,
   and the patch's own KC4 attempt count as P-R24's trials_in_cluster"*; addendum 289 (R-A) ruled
   for the CREATION loop's arm budget *"yield is passes per cell, cost is cells scored"*. No
   disposition on CL-729 exists (grep of the ledger for CL-729 and R-CL729: the two dated notes
   of 2026-11-16 only).

**What answered:** step 1, and by clause (a) two contradictions are the finding: the spec's P-R1
ladder against the code's single rung (§2), and P-R24's prior against the measured depletion (M6).

## 2. Reconciliation: code, spec, ledger

| source | says | |
|---|---|---|
| spec, `objective_function` | *"a proxy ladder carries the early signal — edge concentration found -> strategies passed -> live vindicated contribution — with DYNAMIC weights that shift toward realized P&L as verdicts mature. Weights re-ruled at phase boundaries only, shrunk toward priors"* | the INTENT: three rungs, weighted |
| code, `run_prospecting.py` | finds = presence hits; nothing else | rung 1 only, weight 1 |
| code, `return_router.py` / `boundary_learning.py` | rung 3 is routed at boundaries into `router_credits.jsonl` | one row (2026-10-01): 0 matured of 1,890; **no index reads it** |
| ledger 289 (R-A), `hunt_allocation.fold_arms` | *"finds = FINAL PASS rows; looks = spend = ALL rows"* | the SAME `attention_index`, on rung 2, in the creation loop |

**Why they disagree** (the three named causes): an **unbuilt intent**. Addendum 194 wired the
first rung of P-R1's ladder and called the router *"the slow, confirmatory one"*; rung 2 was
never wired into the fabric's index, though R-A wired it into the creation loop's three weeks
later. The two allocators now rank on different rungs with one function. The depletion prior is
the second cause, **an assumption the data have since overturned** (M6).

## 3. Own measurements (derived from data)

Script `research/measure_cl729_index_terms.py` (read-only; argv: bg_progress, the 2026-11-16
universe, the fabric ledger). The M6 bucket and likelihood figures were computed inline in
session with the same join and are reproduced by the snippet in Appendix A.

**M5 — inside a class, the hit yield DOES rank the pass rate.** Patches with ≥ 100 attempts:

| class | patches | attempts | passes | within-class Spearman(hit yield, pass rate) | τ² beyond binomial noise |
|---|---|---|---|---|---|
| equity | 14 | 9,682 | 28 | **0.648** | 1.39e-5 (sd 0.0037 on mean 0.0029: CV ≈ 1.3) |
| crypto | 4 | 5,054 | 2 | 0.738 (n = 4) | 4.6e-7 |
| forex | 1 | 1,855 | 9 | — | — |
| commodity | 2 | 871 | 0 | — | — |
| all, pooled | 21 | | | 0.363 | |

A8's M4 (across classes, the surrogate paradox) stands. M5 adds the other half: within a class
the cheap rung points the right way. The live world is neither A8's `measured` (h independent of
v within class) nor `aligned`; it is **mixed** — confounded across classes, aligned within.
Small N: 14 equity patches, many with 0 passes; the Spearman is ties-heavy.

**M6 — the PASS rate falls with mining; the hit rate did not (A8's M2).**

| attempts already spent in the patch | attempts | passes | rate |
|---|---|---|---|
| 0–49 | 1,903 | 9 | 0.00473 |
| 50–149 | 2,255 | 6 | 0.00266 |
| 150–399 | 3,031 | 6 | 0.00198 |
| 400–999 | 3,230 | 8 | 0.00248 |
| ≥ 1,000 | 7,043 | 10 | 0.00142 |

- **Time is not the explanation.** Within the first half of the store by file order: a patch's
  early attempts 24 passes in 6,472, its late attempts 1 in 2,259; within the second half: 7 in
  2,249 against 7 in 6,482. Global quarters: 7, 18, 9, 5 passes (not monotone).
- **The scale.** Profile likelihood of v_p(n) = v_p / (1 + n/S), v_p profiled per patch: maximum
  at **S ≈ 300** (log-lik −233.98); S = 24 gives −239.62 and no depletion −239.50, so each is
  rejected against 300 by a likelihood ratio of about 11 (1 df, p ≈ 0.001). The 1.92-unit
  interval runs roughly **60 to 2,000**.
- **A rival reading kept open:** the hunt opens a patch's best-known families first, so "late"
  attempts are also "worse families". In MVT's terms that IS depletion (the best prey go first);
  for a future family mix it may not transfer. Recorded as LIMIT L2.

**M7 — what the live index ranks on.** The 43 INDEX_VALUE rows of tick 2026-11-16:

| Spearman of the index with | ρ |
|---|---|
| depletion | **0.986** |
| exploration bonus | 0.985 |
| shrunk (rung-1) yield | −0.28 |
| the patch's measured pass rate | −0.28 |

The top four have depletion 1.000 and bonus ≈ 0.45: **never-attempted patches**. Every patch with
a measured pass (US/semis 9 in 493, KR 2/205, UK 1/103, CH 2/244, forex 9/1,855, US/unclassified
12/5,006) ranks below them. At scale 24, depletion is 0.005–0.05 for every mined patch, so the
yield term, whichever rung it measures, is multiplied toward zero and the ranking is "least
mined first". **CL-729's lever is two terms, not one.**

## 4. Differential (drill step 4)

| candidate gap | predicts | the evidence that separates |
|---|---|---|
| G1 the yield term measures rung 1 (CL-729 as logged) | the index ranks hit yield | M7: ρ(index, yield) = −0.28. **Partial**: it would bite once depletion stops dominating; M5 says it is right within class and wrong across |
| G2 the depletion prior (24) dominates the ranking | the index ranks mining depth | M7: ρ 0.986. **Confirmed** |
| G3 P-R1's ladder is unbuilt: rung 2 never reaches the fabric's index | G1 exists because of it | spec text against addendum 194; R-A shows rung 2 wired elsewhere. **Confirmed (cause of G1)** |

## 5. The gap (R3)

**Missing:** the fabric's index has no term on the costly rung (P-R1's ladder stops at rung 1),
and its depletion term is an unmeasured prior six times steeper than the depletion the store
shows. **What the system does in its absence:** focus goes to the least-mined patches regardless
of what any rung says (M7), and when the yield term does decide, it ranks screen permissiveness
across classes (A8's M4).

## 6. Classification (drill step 6)

Both changes are NEW NUMBERS / new terms in a decision path (the focus) and amend the spec's
P-R1 implementation and P-R24's constant: **STOP, park for the sitting**. One ask (§12).

## 7. Pre-mortem — "the fix failed in a month: why?"

1. The fitted surrogate's slope rests on 40 passes; at a phase boundary it could fit a wrong sign
   and invert the within-class ranking.
2. Depletion at 300 was fitted on a store where the best families went first (L2); a new family
   mix could make 300 wrong.
3. Rescaling a pass-rate term to rung-1 units changes nothing on average, but `level_move` and
   the cost step read the index's absolute value; a skewed pool could move levels.
4. The class mapping drifts (S4's Comparability): a class whose passes come late reads as barren.
5. The judge itself changes (CL-719, CL-721 this week), so rung-2 rates are not stationary.
6. Two allocators (fabric and R-A's hunt arms) then rank on rung 2 with different shrinkage and
   could disagree for no reason a reader can see.

## 8. Simulation: pre-registration

Written before the first run. Script `scripts/mc_cl729_index_terms.py`; its header and `R24`
literal carry this text. **Disclosure (break-test item 4):** before the run, one calibration was
made of the mixed WORLD only (seed `cal|1`, 200 worlds, no index, no score): H_SLOPE 0.06 gave a
within-class Spearman of 0.80, 0.04 gave 0.68, which was chosen to match M5. No outcome metric
was computed.

**Variants** = yield term Y × depletion scale D; all else the shipped `attention_index`. Each Y is
rescaled so its attempt-weighted pool mean equals the rung-1 pool hit yield (chosen a priori:
keeps the bonus's ruled relative weight, P-R15, and the cost step's units).

| Y | what it is | basis |
|---|---|---|
| hit | raw presence hit yield — SHIPPED | addendum 194 |
| post | class-shrunk posterior pass rate, N0 = 500 | CL-718's d posterior (A8) |
| sur | shrunk hit yield × class pooled pass-per-hit | A8's e (S4's surrogate index, class-calibrated) |
| fh | each patch's direct pass rate shrunk (N0 = 500) toward m_c·exp(β(h_p − h_c)); m_c, β fitted by Poisson ML on the history at the phase boundary and FROZEN for the phase | P-R1 (phase-frozen ladder weights) in small-area form (Fay & Herriot 1979) |

D ∈ {24 (shipped, a priori), 300 (M6, derived from data)}.

**Worlds** (30 patches, 4 classes; s_c, m_c from A8's M4; SIGMA 1.0 checked against M5's CV ≈ 1.3):
true v depletes as v0/(1 + n/300) (M6) in every kind except `mixed_flat`.

| kind | h (hit rate) | role |
|---|---|---|
| confounded | Beta around s_c, independent of v in a class | A8's `measured` |
| aligned | rises with v's global rank | A8's coverage twin |
| mixed | s_c across classes; within a class s_c + 0.04·z(log v) + N(0, 0.04) | **the live world by M5** |
| mixed_flat | mixed, no true depletion | coverage twin for D = 300 |

Other constants as A8: K 8, 6 attempts per focused patch per tick, history 10–2,000 log-uniform,
N0 500. T = 90 = one phase (a calendar quarter, `phase_calendar.PHASE_BASIS`). Exploration outside
the focus is one seeded rotating patch per tick, identical for every variant; the shadow
challenge is CL-718's object and is left out.

**Score:** value over oracle (VoO) = Σ true v over the focus / Σ true v over the top-K by true v.

**Decision rule.**
- (i) **Plant:** shipped (hit, 24) VoO in `mixed` ≤ the best other variant's − MATERIAL, every seed → RED.
- (ii) **A variant qualifies** if on every seed: VoO gain ≥ MATERIAL = 0.05 over shipped in
  `mixed` AND `confounded`; loss ≤ NO_LOSS = 0.02 in `aligned` AND `mixed_flat`. Both a priori,
  as F87, F170 and A8.
- (iii) Among qualifiers, the highest mean VoO over all kinds and seeds; ties within 0.01 go to
  the simpler, in the order hit|300, post, sur, fh.
- **Seeds:** 7, 11 and 739936 (2026-11-16's ordinal); 60 worlds per kind per seed.

## 9. Research at the breaks

Read in this session (2026-11-16) by a delegated reader; quotes are verbatim from the fetched
text, and a source that could not be read carries no quote. A8's S1–S16
(`research/R-F183-shadow-comparator.md` §5) are carried, not re-fetched: S3 (surrogate paradox),
S4 (surrogate index), S8 (multi-fidelity bandit), S11 (MVT: depletion is a MEASURED local rate),
S14 (Efron–Morris). Grades: **A** peer-reviewed and replicated · **B** practitioner, self-published,
selling something (named) · **C** anecdote or conceptual.

| # | source | grade | break | read? | verbatim | for the index |
|---|---|---|---|---|---|---|
| T1 | Fay & Herriot 1979, *JASA* 74(366):269 | A | G1, G3 | abstract (OpenAlex); T&F 403 | "The adaptation incorporates linear regression in the context of unequal variances."; "the resulting estimates have smaller average error than either the sample estimates or an alternate procedure of using county averages." | shrink each patch's direct rare rate toward a regression on its covariates, by its sampling variance: `fh`. "County averages" is `post` |
| T2 | Peherstorfer, Willcox & Gunzburger 2016, *SIAM J Sci Comput* 38(5); survey arXiv 1806.10761 | A | G1 | journal NOT READ; survey read | "the contribution of a low-fidelity model to the variance reduction of the multifidelity estimator cannot be determined by the properties of that low-fidelity model alone"; "both correlation and costs of the models are critical" | weight the cheap rung by its MEASURED relation to the costly one, and keep the costly rung in the estimate |
| T3 | Kallus & Mao 2020, arXiv 2003.12408 | A− (preprint; venue not checked) | G1 | abstract | "We refrain from imposing stringent surrogacy conditions, which permit surrogates as perfect replacements for the target outcome."; "we supplement the available, albeit limited, observations of the target outcome with abundant observations of surrogate outcomes" | the surrogate SUPPLEMENTS scarce outcomes and never replaces them: against `hit` and `sur`, for `fh` |
| T4 | Green 1980, *Theor Popul Biol* 18:244 (via its Math Reviews summary, which is the reviewer's words); Kilpatrick, Davidson & El Hady 2020, arXiv 2004.10671 | A (Green); preprint (Kilpatrick) | G2 | MR summary; abstract | "After searching each bit the predator decides whether to leave the patch or not according to how many prey it has found." (MR); "we treat patch leaving behavior as a statistical inference problem" (Kilpatrick) | depletion is INFERRED from the forager's own finds. M6 infers it; the scale 24 is assumed |
| T5 | VanderWeele 2013, *Biometrics* 69:561 (a 2026 correction exists, not read) | A, **against** | G1 | abstract | "the effect of the treatment on the surrogate is positive, the surrogate and outcome are strongly positively correlated, but the effect of the treatment on the outcome is negative"; one cause, "(ii) confounding for the effect of the surrogate on the outcome" | a pooled hit→pass relation can reverse: fit WITHIN class (M4 against M5 is exactly this case) |
| T6 | Pearl & Bareinboim, UCLA R-372 (rev. 2018) | A (the work is widely published), **against** | G1 | full PDF | "the true endpoint Y can be highly correlated with the putative surrogate Z, for both treatment and control, but in the follow up study this correlation may be severely altered, even destroyed." | a fitted slope does not transport by assumption: re-fit it at each boundary and watch its sign (pre-mortem 1) |
| T7 | Athey, Chetty, Imbens & Kang, arXiv 1603.09326v3 | A, conditional | G1 | full text | "Comparability requires that the conditional distribution of the primary outcome given the surrogates is the same in the observational and experimental samples." | the surrogate index is fitted where both rungs are seen. `fh` fits on the store's own patches, the population it ranks |

McNamara 1982, Stephens & Krebs 1986 and the full MFMC paper were sought and **not read**.

**Patterns at the breaks.**
- **G1 (which rung).** Every source that keeps a cheap signal (T1, T2, T3, T7) fits it to the
  costly outcome where both are seen, and keeps the direct costly data in the estimate. None
  ranks on the cheap signal alone.
- The two sources against (T5, T6) argue against POOLING across populations, and M4 against M5
  is the case they describe. The answer is a within-class fit, re-fitted at each boundary. That
  is `fh`, and it is P-R1's own design: a ladder, with weights phase-frozen and shrunk.
- **G2 (depletion).** Foraging theory infers depletion from the forager's own finds (T4, S11).
  M6 is that inference, and it rejects 24.

## 10. Simulation results: GREEN, `fh|300` chosen

The run: 2026-11-16, after the pre-registration landed (0f0204de). Seeds 7, 11 and 739936; 60
worlds per kind per seed; 6 s. Record: `artifacts/mc_cl729_index_terms.json`.

| VoO, mean over 3 seeds | confounded | aligned | mixed (live) | mixed_flat |
|---|---|---|---|---|
| hit\|24 (SHIPPED) | 0.46 | 0.59 | 0.49 | 0.39 |
| hit\|300 | 0.42 | 0.76 | 0.48 | 0.39 |
| post\|24 | 0.70 | 0.71 | 0.69 | 0.60 |
| post\|300 | **0.75** | 0.76 | 0.74 | 0.73 |
| sur\|24 | 0.56 | 0.65 | 0.59 | 0.49 |
| sur\|300 | 0.57 | 0.76 | 0.64 | 0.56 |
| fh\|24 | 0.69 | 0.81 | 0.73 | 0.64 |
| fh\|300 | 0.72 | **0.88** | **0.78** | **0.80** |

The per-seed figures are in the artifact, and every seed agrees in sign and order.

- **Plant RED on every seed.** Shipped VoO in `mixed` is 0.24–0.30 below `fh|300`.
- **Qualifying on every seed:** post, sur and fh, at either scale.
  - No candidate loses in a coverage twin. Each GAINS in `aligned` and `mixed_flat`, because
    the shipped depletion at 24 distorts the ranking even where the hit rate is the right signal.
- **hit|300 does not qualify** (−0.04 to −0.05 in `confounded`). Rescaling depletion alone hands
  the ranking back to the confounded rung-1 yield. **The two terms go together or not at all.**
- **Chosen by rule (iii): `fh|300`.** Its mean VoO is 0.792, against post|300 0.744 and shipped 0.483.
- **Where `fh` is not best.**
  - In `confounded` (no within-class signal), `post|300` leads by 0.03–0.04. There `fh`'s fitted
    slope is noise (median β 1.2).
  - In `mixed` and `aligned`, `fh` leads by 0.04–0.12.

**The live boundary fit** (`fh`'s Poisson profile on the M5 patches of today's store):
- β̂ = **11.5**, approximate 95% interval **7–16**.
- Log-lik 22.45 against 13.25 at β = 0: a likelihood ratio of 18.4 on 1 df.
- The `mixed` world's median fitted β is 10.2.
- So the store is in the world where `fh` leads, not the one where `post` does.

**Against A8's RED.** The two gates do not conflict.
- A8's comparators lost in `aligned` on the PRECISION of a one-tick promotion.
- This gate scores the FOCUS's value. It adds the depletion the store measures (M6) and the
  within-class alignment it measures (M5).
- A8's own §8 named the index as the larger lever, and this run measures that lever.

## 11. Break test (seven items), on `fh|300`

1. **Reused holdout.** β and m_c are fitted at the boundary on the store the index then ranks.
   The fit is in-sample, frozen for the phase, and gates nothing.
   - **The echo, found here.** CL-718's ruled d compares class-shrunk pass posteriors. If the
     index ranks on pass posteriors too, the shadow challenge partly asks the incumbent's own
     question (A8's break B2).
   - The two differ in one place: d's prior is the class mean, and `fh`'s is the class mean
     tilted by the hit slope. So the challenge becomes a standing test of the slope, which is
     what T6 asks for.
   - This is a finding for the ask, not a re-ruling of CL-718.
2. **Hindsight labels.** None. The boundary fit reads rows written before it, and the sim fits at
   t = 0 on prior history only.
3. **Small N per cell.**
   - 40 passes; 21 patches with ≥ 100 attempts.
   - β's interval (7–16) excludes 0 but is wide.
   - N0 = 500 keeps a patch's own rate subordinate until about 500 attempts.
   - M6's scale interval is 60–2,000.
4. **Uncounted trials.** One world-only calibration (disclosed in §8) and one pre-registered run.
   No constant moved between them. Adoption is a spec change in a decision path, counted as one
   trial if ruled.
5. **Cost differences.** None. Attention is unmetered this phase, and the fold reads bg_progress,
   which the recut already reads.
6. **A settled ruling it re-opens.**
   - P-R24's scale: a priori, grade E, so the change is a new number and needs a ruling.
   - Addendum 194's rung-1-only evidence fold is superseded by P-R1's own ladder, which it
     implements rather than re-opens.
   - Untouched: P-R13's exponent, P-R15's bonus (kept in its units by the rescale), the shadow
     pre-registration, and CL-718's d.
7. **An existing module it duplicates.**
   - `capability_inventory --check` was run for "empirical bayes", "fay", "small area" and
     "poisson". No small-area estimator exists.
   - Reuse: `presence_seeding.recut_from_bg_progress` gains pass counts (A8 §9 named the same
     extension).
   - `attention_index` is unchanged in form; its fed yield and one constant change.
   - `hunt_allocation.fold_arms` (R-A) already ranks arms on passes. A build shares its pass fold
     and does not write a second one (pre-mortem 6).

**LIMITs.**
- **L1.** The class constants are this store's; commodity's rate is a priori (A8 L3).
- **L2.** M6's depletion may be family ordering, not mining, and may not transfer to a new family
  mix. The coverage twin `mixed_flat` shows that D = 300 does no harm even with no true
  depletion (0.80 against 0.39 shipped).
- **L3.** The horizon is one phase (T = 90). The sim does not re-fit across boundaries.
- **L4.** The judge changed this week (CL-719, CL-721), so rung-2 rates are not stationary
  (pre-mortem 5). That is a reason to re-fit at every boundary, not to stay on rung 1.

## 12. Triangulation, and the one ask

**Agreement:** M5, M6 and M7, sources T1–T4 and T7, and the simulation agree on three things.
- The shipped index ranks on neither rung. It ranks on mining depth (M7, ρ 0.986).
- The yield should be the costly rung, estimated with the cheap rung as a FITTED within-class
  covariate (`fh`).
- Depletion at 24 is rejected by the store (M6), and it costs value in every simulated world.

**Disagreement:**
- T5 and T6 warn that a fitted slope can reverse in a new population. The simulation cannot test
  that beyond one phase (L3).
- In the `confounded` world, `post` beats `fh`.

**Reconciliation:**
- The live fit says the slope is real today (β 11.5, interval 7–16).
- The slope is re-fitted at every boundary.
- CL-718's d, with its class-only prior, is the slope's standing test (§11 item 1).
- If a boundary fit's interval covers 0, `fh` becomes `post` by construction: β ≈ 0 makes the
  synthetic rate the class mean.

**The ask (one, to Hussain through amos-assistant): R-CL729-1.**
- **Recommended: adopt `fh|300` as ONE phase re-ruling.**
  - The fabric index's yield becomes each patch's judged-pass rate, shrunk (N0 = 500) toward
    class mean × exp(β·(hit yield − class hit yield)).
  - β and the class means are fitted at each phase boundary and frozen within the phase. The
    first fit is made at the adoption tick.
  - The yield is rescaled to rung-1 units, so the bonus and the cost step are unchanged.
  - P-R24's scale moves from 24 to 300 (derived from data, M6).
  - The two changes go together: the depletion change alone does not qualify.
  - The gate is GREEN on every seed (mean VoO 0.79 against 0.48 shipped). Adoption counts as one
    KC4 trial.
- **Alternative B: `post|300`.** No fitted slope, so it is simpler. It is best only if the store
  had no within-class signal, and it loses 0.04 in the live-like world.
- **Alternative C: status quo.** The index keeps ranking the least-mined patches first (M7).
- **Stated with the recommendation:**
  - (i) The echo with CL-718's d is accepted as the slope's standing test, not re-ruled.
  - (ii) The build shares R-A's pass fold.
  - (iii) A boundary fit whose β interval covers 0 is recorded, and `fh` then behaves as `post`.

## Appendix A — M6 reproduction

The join is the one in `research/measure_cl729_index_terms.py`, applied in three steps:
1. Number each patch's attempts in file order (n = 0, 1, …).
2. Bucket the passes by n.
3. Maximise Σ log Bernoulli(k | v_p/(1 + n/S)) over S, with v_p profiled per patch as
   passes_p / Σ_n 1/(1 + n/S), over the patches with at least one pass.

The resulting log-likelihoods:

| S | 24 | 50 | 100 | 200 | 300 | 500 | 800 | 1,200 | 2,000 | 5,000 | 1e5 | 1e9 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| log-lik | −239.62 | −236.86 | −235.10 | −234.17 | **−233.98** | −234.07 | −234.44 | −234.94 | −235.72 | −237.20 | −239.33 | −239.50 |
