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
