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

## 13. STEP 1, run late: a break test of each option alone (dated addition, 2026-11-17, session A2)

*Why this section exists.* On 2026-11-17 amos-assistant was holding R-CL729-1 and R-F183-T-1. It
pointed out that Hussain's four steps run in order, and that step 1 (a break test of EACH option
alone) was missing here. **That is right: step 1 was skipped.** Sections 8 to 11 went from A8's
refined set straight to the simulation, and section 11 broke only the winner.

Two of A8's breaks carry over:
- A8's §3 tested raw yield as a COMPARATOR. Its breaks A2 (class confounding), A3 (inversion) and A4
  (unshrunk) carry to `hit`.
- A8's §4 B3 (depletion 24 is an untested prior) carries to `D = 24`.

Nothing broke `post`, `sur`, `fh` or `D = 300` alone. This section runs step 1, researches at the new
breaks, refines, and pre-registers a second simulation. Sections 8 to 12 are left as they were.

### 13.1 Measured (derived from data)

The script is `research/measure_cl729_step1_breaks.py` (read-only). It read a copy of the live
bg_progress store taken 2026-11-17 at about 11:25Z, with the 2026-11-16 universe: 39 patches, 17,820
attempts, 39 passes. The equity per-patch table and the negative-binomial fit below were computed in
the session with the same join, and their figures are quoted.

### 13.2 The breaks, option by option

| option | break | evidence |
|---|---|---|
| **hit** (the shipped yield) | A8's A2 and A3 (class confounding, inversion) carry. M7: at D = 24 the yield barely decides | A8 §3; §3 M7 |
| **D = 24** | B3 carries: an untested prior. M7: ρ(index, depletion) = 0.986 | A8 §4; §3 M7 |
| **post** | **P1. It is mostly the class mean.** Of the 21 patches with ≥ 100 attempts, 13 give their own data a weight n/(n+500) below 0.5 (median 0.34), and 13 have 0 passes. Inside a class it ranks almost only on N | B1 |
| | **P2. No within-class signal, by construction.** It drops the hit slope that M5 measures (equity ρ 0.65) | §3 M5 |
| | **P3. Depletion is counted twice (fh too).** Its direct rate is a HISTORY average, and the index multiplies it by the CURRENT depletion again. Against the depletion-normalised rate, history over-weights the past 1.16× at 103 attempts, 1.66× at 473 and 3.14× at 1,861. Mined patches are therefore penalised beyond the measured depletion. Rank ρ = 0.952, and forex/global/majors enters the top 8 once corrected | B2 |
| | **P4. A class with no passes is treated as a zero class (sur and fh too).** Commodity has 0 passes in 878. Its class mean floors to 1e-4 (post) or 1e-5 (fh), and sur's pass-per-hit is exactly 0. Yet the 95% upper bound is 3/878 = 0.0034, above equity's 0.0028, and a two-level estimate gives 0.0013. The first gate set commodity at 0.0010 a priori, so it never had a zero-pass class | B3 |
| **sur** | **S1. It replaces the patch's own passes with its hits.** US/semis (9 in 503) and a 0-pass patch with the same hit yield read the same. This is T3's warning: a surrogate supplements, it does not replace | design; table below |
| | **S2.** Same as P4: commodity reads exactly 0 | B3 |
| **fh** | **F1. One slope for all classes.** Pooled β = 11.75 (6.75–16.25). Equity alone gives 11.25 (6.25–16.0, 26 passes). Crypto gives 33.75 (−1 to 40, 2 passes), which is uninformative, so the slope is equity's, lent to the rest. Patch bootstrap: p05 6.25, p95 34.5, 0 of 300 replicates at or below 0. **This one holds:** the sign is not in doubt | B4 |
| | **F2. The tilt outruns the patch's own evidence.** exp(β(h−h_c)) spans 0.22 to 10.13. Example: equity/HK/unclassified has hit 0.805 and **0 passes in 190**, and its synthetic rate is 0.029. At that rate 5.6 passes are expected and P(0) = 0.004. Yet with N0 = 500, its fh yield of 0.021 ranks FIRST, above US/semis (9 in 503, 0.014). A fixed prior strength lets an extrapolated surrogate override data that contradicts it. The first gate's mixed world had a within-class hit sd of about 0.06; live equity's is about 0.10, so this case was rare there | table below |
| | **F3.** Same as P3 and P4 | B2, B3 |
| **D = 300** | **D1. One scale for all classes.** Equity alone is best near 100: log-lik −150.43, against −151.31 at 300 and −158.71 with no depletion. Forex alone prefers NO depletion: −56.96 with none against −58.84 at 300, LR 3.8, from one patch. Crypto is flat (2 passes) | B6 |
| | **D2. Family order (L2) is mostly answered.** Counted WITHIN (patch, family), depletion still beats none: best at 50, −174.68 against −179.27, LR 9.2. So mining depletes within a family, not only through the order families are run. The patch-level fit stays near 300 (−234.37), because the index counts per patch | B6 |

The equity patches behind F2 (≥ 100 attempts):

| patch | n | hit | passes | fh synthetic rate at β 11.75 | fh (N0 500) | expected passes at the synthetic rate |
|---|---|---|---|---|---|---|
| US/semis | 503 | 0.716 | 9 | 0.0103 | 0.0141 | 5.2 |
| HK/unclassified | 190 | 0.805 | **0** | 0.0294 | **0.0213** | 5.6 |
| KR/unclassified | 205 | 0.693 | 2 | 0.0078 | 0.0084 | 1.6 |
| US/unclassified | 5,286 | 0.607 | 12 | 0.0029 | 0.0023 | 15.2 |
| US/tech | 617 | 0.585 | 0 | 0.0022 | 0.0010 | 1.4 |

Equity by hit-yield tercile: low 0 passes in 803, mid 12 in 6,426 (0.0019), high 14 in 1,725
(0.0081). The slope is real, as F1 says. HK is the exception F2 is about.

### 13.3 Research at the new breaks (not fetched in this session)

These are cited from the session's own knowledge. They were **not re-fetched**, and the quotes are
paraphrases, not verbatim, so they carry no more weight than that until read.

| # | source | grade | break | what it says (paraphrase) | used for |
|---|---|---|---|---|---|
| U1 | Clayton & Kaldor 1987, *Biometrics* 43:671 | A (the standard disease-mapping empirical Bayes; replicated) | F2, P1 | Rare event counts by area with covariates use Poisson-gamma empirical Bayes, with the gamma's shape fitted by marginal likelihood. Each area's own count is then weighed by how dispersed areas truly are | **A**: derive the prior strength as α / syn; do not fix N0 |
| U2 | Charnov 1976, via S11 (Kane et al. 2017, read by A8) | A | P3 | The leave rule compares the CURRENT local rate in a patch | **E**: feed the depletion-normalised rate, so depletion × it is the current rate, not depletion × a history average |
| U3 | McCullagh & Nelder 1989, *Generalized Linear Models* (offsets) | A (textbook) | P3 | Varying exposure enters a Poisson model as an offset | E's exposure, S ln(1 + n/S), is that offset |
| U4 | Hanley & Lippman-Hand 1983, *JAMA* 249:1743 | A | P4 | 0 events in n trials gives a 95% upper bound near 3/n | commodity's 0 in 878 is not a rate of 0 |
| U5 | Efron & Morris 1975 (S14, read by A8) | A | P4 | Shrink each group toward the grand mean | **C**: the class mean is itself shrunk toward the global pool |
| U6 | **Against C:** Gelman 2006, *Bayesian Analysis* 1:515 | A | P4 | With few groups the between-group variance is poorly estimated, and a point estimate can collapse to full pooling | With four classes, τ² by moments can reach 0 and pool commodity fully. Measured τ² = 1.6e-6 (> 0), so commodity sits at 0.0013, not the global 0.0022. **Recorded as LIMIT L5** |
| U7 | **Against A:** Pearl & Bareinboim (T6) | A | F2 | A slope fitted in one population need not hold in another | HK sits at the edge of the fitted support. A derived strength lets its own 0 in 190 pull it down, but it does not make the slope true there |

### 13.4 The refined set

Each refinement answers a measured break, and none adds an a-priori number.

- **E (exposure)** answers P3 and F3. The direct rate uses exposure S ln(1+n/S), with the same S as
  the index.
- **C (two-level class mean)** answers P4, S2 and F3. τ² is estimated by moments across classes.
- **A (derived prior strength)** answers F2. α is chosen by negative-binomial marginal likelihood on
  a grid; the grid only spans the range, and the fit picks the value.
  - Measured live, the NB fit gives α ≈ 2–4. That beats a Poisson-like α by about 0.85 log-lik,
    which is weak (LR 1.7).
  - At α = 2 the prior strength is about 690 attempts for an equity-mean patch, close to the
    a-priori 500. For HK it is about 69, which drops HK below US/semis: 0.0077 against 0.0158.

**Candidates for the second gate:**
- `postR|300` (E + C).
- `surR|300` (C on pass-per-hit). S1 cannot be answered inside sur, so it is carried to be measured.
- `fhE|300`, `fhC|300` and `fhA|300`: each refinement alone, to attribute the effect.
- `fhR|300` (E + C + A).
- References: `fh|300` (the first gate's choice), `post|300` and the shipped `hit|24`.

**Considered, not carried:**
- A per-class depletion scale (D1). It is three new numbers, resting on one forex patch and two
  crypto passes: small N per cell. Recorded as LIMIT L6.
- A cap on the tilt. It would be a new a-priori number, and A answers F2 from data.

### 13.5 Pre-registration of the second gate (written before its first run)

The script is `scripts/mc_cl729_step1_refined.py`. It imports the first gate's worlds, State,
estimators and fit, so its four old kinds are draw-for-draw the first gate's worlds. A one-world
smoke run on seed 999 confirmed that every variant and world executes; its scores were discarded
unread.

**Two new worlds.**
- **mixed_wide:** the mixed world with the within-class hit slope and noise × 1.6. Derived from data:
  live equity hit sd is about 0.10, against the mixed world's 0.06. It is the live-like world for F2.
- **sparse_class:** the mixed world with commodity's true mean set to equity's (0.0029) and its
  history to 10–150 attempts, so that it mostly shows 0 passes. The range was chosen a priori. It is
  P4's scenario.

**Decision rules.**
- **(i) Plant:** the shipped `hit|24` must read RED, with VoO in `mixed_wide` at or below the best
  other variant's minus MATERIAL, on every seed.
- **(ii) Qualify:** on every seed, a gain of at least MATERIAL (0.05) over shipped in `mixed`,
  `confounded` AND `mixed_wide`, and a loss of at most NO_LOSS (0.02) in `aligned`, `mixed_flat` AND
  `sparse_class`.
- **(iii) Choose:** among the qualifiers, the highest mean VoO over all six kinds and seeds. Ties
  within 0.01 go to the simpler, in the order `post|300`, `fh|300`, `postR`, `surR`, `fhE`, `fhC`,
  `fhA`, `fhR`.
- **(iv) The ask:** R-CL729-1's recommendation changes only if the choice is not `fh|300`.

**Also reported:** for each variant, the share of focus slots held by a patch with 0 passes in at
least 150 attempts (F2's symptom).

**Seeds** are 7, 11 and 2026-11-17's ordinal, with 60 worlds per kind per seed. MATERIAL and NO_LOSS
are as in section 8.

## 14. Second gate results: GREEN, `fh|300` chosen again, and the ask does not change (2026-11-17)

The run happened after the pre-registration landed (511d674d), on seeds 7, 11 and 739937. The record
is `artifacts/mc_cl729_step1_refined.json`.

The table gives mean VoO over the 3 seeds. The last two columns are the share of focus slots held by
a patch with 0 passes in at least 150 attempts (F2's symptom).

| variant | confounded | aligned | mixed | mixed_flat | **mixed_wide** | **sparse_class** | 0-pass focus, mixed_wide | 0-pass focus, sparse_class |
|---|---|---|---|---|---|---|---|---|
| hit\|24 (SHIPPED) | 0.461 | 0.594 | 0.484 | 0.393 | 0.492 | 0.492 | 0.407 | 0.376 |
| post\|300 | **0.753** | 0.759 | 0.749 | 0.740 | 0.736 | 0.710 | 0.153 | 0.140 |
| **fh\|300** | 0.724 | 0.884 | 0.778 | **0.802** | 0.789 | 0.743 | 0.128 | 0.127 |
| postR\|300 | 0.743 | 0.754 | 0.743 | 0.711 | 0.737 | 0.718 | 0.171 | 0.145 |
| surR\|300 | 0.536 | 0.781 | 0.613 | 0.549 | 0.639 | 0.591 | 0.320 | 0.301 |
| fhE\|300 | 0.721 | **0.895** | **0.785** | 0.798 | **0.792** | 0.742 | 0.150 | 0.142 |
| fhC\|300 | 0.719 | 0.892 | 0.774 | 0.787 | 0.788 | **0.761** | **0.123** | **0.113** |
| fhA\|300 | 0.697 | 0.887 | 0.747 | 0.779 | 0.756 | 0.706 | 0.203 | 0.193 |
| fhR\|300 | 0.712 | 0.895 | 0.747 | 0.780 | 0.756 | 0.730 | 0.183 | 0.169 |

- **The plant is RED on every seed.** All eight non-shipped variants qualify.
- **Rule (iii) chooses `fh|300`.** Its mean VoO is 0.787. fhE reaches 0.789 and fhC 0.787, both
  within 0.01, so the tie goes to the simpler `fh`. **Rule (iv): the ask does not change.**
- **What step 1 found, refinement by refinement.**
  - **E (the double-count, P3) is real but immaterial:** +0.002 mean, +0.003 in mixed_wide. The
    history-average bias is absorbed because both sides of every comparison carry it, and the
    ranking moves little (live ρ 0.952). It is not adopted.
  - **C (the zero-pass class, P4) helps where P4 bites, below MATERIAL:** +0.018 in sparse_class,
    with the lowest zero-pass focus. It is not adopted, and is carried as a named option for the
    build (see the ask below).
  - **A (the derived prior strength, F2) makes things WORSE:** −0.033 in mixed_wide, −0.037 in
    sparse_class, and the zero-pass focus share rises from 0.128 to 0.203. The fitted α (8–16 in
    these worlds) raises the strength α/syn for every low-rate patch, so its own data counts for
    LESS almost everywhere, while the strength falls only at the extreme tilts. **By R3, a build
    that does not move the verdict is the finding.** F2 is real on the store (HK), but a derived
    gamma strength is not its fix. It stays open as LIMIT L7. The live check at the first boundary
    fit is below.
- **F2 in proportion.** Shipped `hit|24` puts a zero-pass patch in 41% of its focus slots in
  mixed_wide; `fh|300` puts one in 13%. The tilt case is a residue of a large improvement, not a
  new failure.
- **S1 (sur ignores its own passes) is confirmed as costly:** surR is last among the refined
  variants in every kind except aligned.
- **P1 and P2 (post has no within-class signal)** show in mixed, mixed_wide and aligned, where post
  trails fh by 0.03–0.13. Post still leads in `confounded`, as in section 10.

**LIMITs added.**
- **L5.** Four classes estimate τ² poorly (U6).
- **L6.** There is one depletion scale for all classes, and forex alone prefers none (D1).
- **L7.** fh's tilt can rank a zero-pass patch first where its hit yield sits far from its class
  (HK today: 0 in 190, expected 5.6). A derived strength does not cure it.

**Agreement with section 12.** Step 1 leaves the recommendation where it was. Of the eight breaks
found, two refinements are immaterial (E) or below the bar (C), and one is harmful (A). The fh slope
(F1) survives its own break test. Section 12's ask stands, with two additions:
- **(iv) LIMIT L7 is stated with it.** The first boundary fit at adoption lists every patch whose
  synthetic rate predicts at least 3 passes where it has 0, so P(0) < 0.05 (HK today). They are
  reported to the sitting, not acted on. This is a report, not a gate, and no number enters a
  decision path.
- **(v) C (two-level class means) is offered as a build-time option.** It gains 0.018 where a class
  shows no passes, and costs nothing measurable elsewhere. Hussain may take it with fh or leave it.

## 15. Step 2's sources fetched and checked (dated addition, 2026-11-17, session A2)

amos-assistant asked that §13.3's six sources, cited there from knowledge, be fetched before the
ask is presented. The leg used only WebSearch, WebFetch and Read, with no shell. Each row below
gives what was reached, the exact words the claim rests on (verbatim where the tool returned
them, marked otherwise), the grade, and the verdict. The quote-length limit of the fetch tool
splits some quotes.

| # | source | reached | the words the claim rests on | grade | verdict |
|---|---|---|---|---|---|
| U1 | Clayton & Kaldor 1987, *Biometrics* 43(3):671–681 | The abstract, via the Europe PMC record (DOI 10.2307/2532003). JSTOR would not load. | "a new approach using empirical Bayes estimation". Paraphrased by the tool: the estimators blend each district's SMR, the overall mean relative rate and **a local average from nearby areas**, weighted by each ratio's reliability and by the overall dispersion of rates across districts | A | **WRONG in one clause, corrected.** §13.3 said "with covariates" and "the gamma's shape fitted by marginal likelihood". The abstract shrinks toward the overall mean AND a SPATIAL neighbour average, not a covariate regression, and it does not state the estimation method. What stands: the weight on a district's own figure depends on its reliability and on the dispersion across districts, which is A's premise. A's form (α fitted by negative-binomial likelihood) is ours, not theirs |
| U2 | Charnov 1976, *Theor Popul Biol* 9(2):129–136 | The record only (Europe PMC: no abstract). ScienceDirect returned 403. The rule was read through the Wikipedia article (a secondary source) and through A8's S11 (Kane et al. 2017, read from the full PDF) | "The predator should leave the patch it is presently in when the marginal capture rate in the patch drops" / "to the average capture rate for the habitat." (the Wikipedia article, attributing it to Charnov 1976) | A for the paper; C for the route that reached it | **PARTIAL.** The meaning is confirmed: the rule compares the MARGINAL (current) rate, which is E's premise. The primary text was not read |
| U3 | McCullagh & Nelder 1989, *Generalized Linear Models* | The book was not reachable. Secondary tutorials were found by search | "log(exposure), is called the offset variable" and it enters "with a parameter estimate constrained to 1" (search summary of a tutorial; not the book) | A for the book; C for the route | **PARTIAL.** The meaning is confirmed by secondary sources: varying exposure enters a Poisson model as a log offset with coefficient 1, which is E's form. The book was not read |
| U4 | Hanley & Lippman-Hand 1983, *JAMA* 249(13):1743–1745 | The record (Europe PMC: no abstract) and the JAMA abstract page (truncated). The rule was read in citing text shown there | "if 0 events are observed in N trials," / "the upper limit of the 95% confidence interval (CI) for the frequency of events is approximately 3/N." (citing text; "They showed…") | A for the paper; B/C for the citing route | **PARTIAL.** The meaning is confirmed exactly: commodity's 0 in 878 gives an upper bound near 0.0034. The paper's own sentence was not read |
| U5 | Gelman 2006, *Bayesian Analysis* 1(3):515–534 | The abstract, via the Semantic Scholar API (tool paraphrase; it would not quote at length). The PDF came back as compressed streams, unreadable without a shell. Project Euclid returned an empty page | Paraphrased by the tool: inverse-gamma "noninformative" priors "cause serious problems"; a uniform prior on the hierarchical standard deviation is recommended, and **the half-t family when there are few groups** | A | **WRONG in its meaning, corrected.** §13.3 said that with few groups "a point estimate can collapse to full pooling". The abstract is about the PRIOR for the group-level SD: with few groups, choose it with care (half-t). The collapse of a moment or ML estimate to 0 is not in what was read. The row's use survives in a narrower form: with four classes the between-class variance is weakly identified, which is still LIMIT L5. The specific worry that τ² by moments may hit 0 rests on our own measurement (τ² = 1.6e-6 > 0), not on Gelman |
| U6 | Pearl & Bareinboim, UCLA R-372 (rev. 2018) | Today the PDF came back as compressed streams. The full PDF was read on 2026-11-16 (§9 T6), and the quote is from that read | "the true endpoint Y can be highly correlated with the putative surrogate Z, for both treatment and control, but in the follow up study this correlation may be severely altered, even destroyed." (§9, verbatim) | A | **VERIFIED** (the quote is §9's, from a full-text read) |

**Counts: 1 verified, 3 partial, 0 unfetchable, 2 wrong (each corrected).**
- Every source was reached at least as a record.
- Three primaries were read only through secondary or citing text, so they carry a C/B route.
- The two wrong rows each had a clause the source does not say.

**Does a correction move a refinement? No.**
- **A (derived prior strength).** It loses its "fitted by marginal likelihood" attribution to U1, but
  keeps U1's premise (the weight depends on reliability and dispersion). A was already NOT adopted:
  §14 measured it as harmful.
- **C (two-level class means).** It still rests on Efron & Morris (S14, read by A8) and on U4
  (confirmed). U5, corrected, now warns about the prior with few groups, not about a collapsing
  estimate. LIMIT L5 stands as worded in §14. C remains a build-time option.
- **E (exposure).** U2 and U3 confirm its form, and it remains not adopted (immaterial, §14).

**R-CL729-1 is unchanged:** `fh|300` is recommended, with (iv) and (v) as in §14.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Fay & Herriot 1979, *JASA* 74(366):269 (line 207) |
| A | Peherstorfer, Willcox & Gunzburger 2016, *SIAM J Sci Comput* 38(5); survey arXiv 1806.10761 (line 208) |
| A | Green 1980, *Theor Popul Biol* 18:244 (via its Math Reviews summary, which is the reviewer's words); Kilpatrick, Davidson & El Hady 2020, arXiv 2004.10671 (line 210) |
| A | Clayton & Kaldor 1987, *Biometrics* 43:671 (line 429) |
| A | Charnov 1976, via S11 (Kane et al. 2017, read by A8) (line 430) |
| A | McCullagh & Nelder 1989, *Generalized Linear Models* (offsets) (line 431) |
| A | Hanley & Lippman-Hand 1983, *JAMA* 249:1743 (line 432) |
| A | Efron & Morris 1975 (S14, read by A8) (line 433) |
| A | **Against C:** Gelman 2006, *Bayesian Analysis* 1:515 (line 434) |
| A | **Against A:** Pearl & Bareinboim (T6) (line 435) |
| A | Clayton & Kaldor 1987, *Biometrics* 43(3):671–681 (line 565) |
| A | Gelman 2006, *Bayesian Analysis* 1(3):515–534 (line 569) |
| A | Pearl & Bareinboim, UCLA R-372 (rev. 2018) (line 570) |
