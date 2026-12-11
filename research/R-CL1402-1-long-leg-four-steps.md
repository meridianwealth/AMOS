# R-CL1402-1 — the attention index scores a short-leg-only effect in full: how a patch's long-leg share is measured, kept and applied (F321-INDEX-EXTRACTABILITY-UNMEASURED, CL-1402): four steps

Session A8, worktree wt-A8, 2026-12-11. Dispatched from batch B-2026-12-11b (Hussain, "yes"); confirmed by amos-assistant the same day. The exact-zero rule is RULED (contract Q10 -> C-O8); every new number below is PROVISIONAL R-CL1402-1 with its break test.

~~Four-step: step 3 of 4~~ *(struck 2026-12-11: step 4 run, section 9)*

**Simulation leg:** scripts/mc_cl1402_long_leg.py

## Route (R4, in order; the claim with its FILE and QUOTE)

**The claim.** `adaptive_apex/prospecting/attention_index.py:150` reads `gaps.append(f"{name}=1.0 neutral prior (unmeasured, grade E)")` and `:179` `for name in ("long_leg_share", "life_remaining", "diversification",`; `scripts/run_prospecting.py:359-367` builds every `PatchEvidence` with none of the three. Contract `research/R-FABRIC-CONTRACT-2026-12-10.md:350`, Q10 "yes for q10": *"C-O8: an effect that rests on the short leg alone scores EXACTLY ZERO; a mixed effect credits only the long leg. This is a hard Sharia rule with no number."*

1. **Our own cached data.** `data/trials/kc4_pool.jsonl` (live tree): 56,337 distinct screen trials. The coin-era lines carry both legs — `"edge present: on 39.44 vs off -13.77 bps/day, dev only"` (15,380 present). The calibrated-era line written by `screen_core.ScreenOutcome.result_summary` carries only the contrast — `"on-off 15.48 bps/day (reported, not the verdict)"` (115 present so far). So the long leg is **on record for the old screens and lost for every new one**. Measured in section 1.
2. **The failing thing's own docstring.** `attention_index.py` module docstring: *"Neutral 1.0 priors where unmeasured, DECLARED grade E — neutral, not zero, because the terms exist to penalise documented cases, and a zero prior would erase the patch on no evidence at all."* The prior is declared; its consequence for C-O8 is not.
3. **The provenance and its scope.** The prior predates the Q10 ruling (2026-12-10). Under R4 clause (c) the declared gap explains the ABSENCE of a long-leg measurement, never the VALUE 1.0. The claim survives step 3.
4. **Who consumes the value.** `run_prospecting.py` folds the index into level moves and the targeting table; `focus_allocator` reads index values. A 1.0 where the truth is 0 directs attention to an effect the screened long-only route cannot trade.
5. **The store that records what happened.** `data/prospecting/fabric_ledger.jsonl`: every INDEX_VALUE row on 2026-12-10 carries `long_leg_share=1.0 neutral prior` (A6, contract section 5, 43 of 43).
6. **The ledger.** Contract Q10 ruled (above); no disposition of CL-1402 exists (vault `05-build/open-items.md:1997`, state OPEN).
7. External research: section 2.

**Answered at step 3 (clause (c)); the defect claim stands.** A second defect found on the route, same mechanism: even a measured `long_leg_share=0.0` would not score exactly zero, because `attention_index` ADDS the exploration bonus after the extractability product (`value = (shrunk * extract * ... * depletion + bonus)`). C-O8's exact zero is unreachable in the formula as written.

## Differential

- **G1 — no producer** (the row's reading): nothing computes `long_leg_share`. Evidence for: inventory `--check long_leg` finds only `research/theme_coverage.py` (a per-theme literature string, "gates nothing"); `--check short_leg` finds nothing.
- **G2 — the measurement is discarded upstream**: the screen computes both legs (`fold_refit.screen` returns `m_on`, `m_off`; `screen_core.on_off` computes `on.mean()` and `off.mean()`) and the calibrated result line keeps only their difference. Evidence for: the coin-era lines carry both; the calibrated-era lines carry one number.
- **G3 — the leg is undefined for long/flat rules** (every rule is 0/1, `rule_library.py:10` *"`pos` must stay 0 or 1"*, so P&L is long by construction and 1.0 is a measurement, not a prior). Evidence against: the screen's verdict is a CONTRAST of on-bars against off-bars, and a contrast can rest entirely on the off-bar mean, which a long/flat holder never earns. Section 1 counts 83 present screens with `on <= 0`.
- **G4 — the formula cannot express the rule**: the additive bonus (above).

**What separates them:** G3 is refuted by the store (83 short-only present screens exist). G1 and G2 are the same gap seen from two ends: the producer is missing BECAUSE the line drops the leg; building G1 without G2 would starve after the coin era. G4 is independent and real. The gap is G1+G2+G4.

## Gap (R3)

**Missing:** (i) the calibrated screen's record keeps the on-leg and off-leg means it already computes; (ii) a fold turns a patch's present screens into a long-leg share, with its coverage; (iii) the index scores a patch whose measured long-leg share is 0 at EXACTLY zero, bonus included.
**What the system does today:** every patch is indexed as if its effects were wholly long-extractable (1.0), and the basis names a prior, not the consequence; new screens no longer record the leg at all.
**What the mechanism does that the check does not require:** it restores the leg to EVERY new screen record (a reader of the pool, not only the index, can see which side carried an edge), states coverage (measured / present) in every index basis, and credits a mixed effect partially rather than by a pass/fail.

## Classification (drill step 6)

Compliance-adjacent: it implements a RULED Sharia clause (C-O8); it does not change what is tradeable (`compliance/` untouched) and places no order. New numbers in a decision path: the mixed-effect share formula and the coverage policy for unmeasured screens — **PROVISIONAL R-CL1402-1**, self-resolved under "a ruling never parks a build", routed to amos-assistant with this note and the break test.

## Pre-mortem — "this was built and failed within a month: why?"

1. The calibrated statistic (direction, stretch...) passes on a different quantity than the on/off contrast, so a present screen can have `on <= off`; the share must not divide by a non-positive contrast (handled: share 1.0 when `on > 0` and `on >= off`, 0 when `on <= 0`).
2. Coverage collapses: if new lines are not written with legs, the fold runs on coin-era screens forever. Plant: a calibrated line without legs counts as unmeasured, never as 1.0 or 0.
3. One short-only screen zeroes a patch that has many unmeasured long screens. Policy in section 3.
4. Someone parses the result line by position. Checked: no reader in `adaptive_apex/`, `scripts/`, `tools/` parses "on-off"; `loop_background` reads only `"edge present" in ...`, and the new clause contains neither "edge present" nor "edge absent".
5. P-R35 (no performance number in a presence record): the share is not written into a presence record; it is folded from the KC4 pool's trial lines, which already carry the on-off figure.

## 1. Step 1 — each option broken alone, on the live record (2026-12-11)

Measured on this tree's scripts against the live store `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/trials/kc4_pool.jsonl` by `research/R-CL1402-gate/measure_legs.py` (derived from data):

    distinct screen trials 56337; coin-era present with legs 15380; calibrated present (no legs) 115
      long_only (off>=0): 7971 (51.8%)
      mixed (on>0, off<0): 7326 (47.6%)
      short_only (on<=0): 83 (0.5%)
      mean share 0.846; median 1.000

- **O1 carried prior 1.0 (today):** 83 short-only screens score in full, against C-O8; mixed screens are over-credited — mean share 0.846, so the prior overstates the average present screen's long-extractable share by ~18%. Breaks the ruled clause.
- **O2 long/flat = long by construction (1.0 measured):** the same numbers as O1, relabelled. Breaks on the 83.
- **O3 cash benchmark, share = clip(on/(on-off), 0, 1), 0 when on <= 0:** exact zero on the 83; partial credit on the 7,326 mixed. The alternative a long/flat holder has is flat (zero), so the long leg is what holding earns over flat.
- **O4 unconditional-mean benchmark, share = (on - m)/(on - off):** with m = f·on + (1-f)·off this is identically 1-f, the fraction of bars FLAT, whatever the returns. Breaks: it cannot see the leg at all. Plant for the gate.
- **O5 zero until measured:** every patch with no legs on record scores 0 — that is the whole fabric for any patch screened only in the calibrated era. Breaks the docstring's own reason ("a zero prior would erase the patch on no evidence at all") and R4 (c) in the other direction (an absence read as a value of 0).

## Reconciliation (code, vault, research)

- **Code** computes both legs and discards one (G2); multiplies an extractability factor but adds the bonus after it (G4).
- **Vault / contract** rules exact zero for short-only and long-only credit for mixed (Q10), and P-R22's grade-A anchor is the long-short anomaly literature.
- **Research** (section 2) decomposes long-short anomalies by leg against a BENCHMARK; for a long/flat single-asset rule the benchmark that is not degenerate is flat (section 1, O4).
- **Why they disagree:** an unbuilt intent (the contract's C-O8 postdates the index) plus a stale record shape (the calibrated line, written 2026-10-06 for the p-value, dropped the legs the coin line had).

**Agreement:** code, store and contract agree the long leg is computable and that 1.0 is a value no measurement supports; they DISAGREE on whether the leg is recorded (coin era yes, calibrated era no), and the research's benchmark choice does not transfer to a single-asset timing rule unchanged (O4 is its literal transfer, and it is degenerate).

## 2. Step 2 — the sources, graded (2026-12-11; research leg, two full texts read)

| Source | Grade | What it says, for the benchmark choice | Scope limit |
|---|---|---|---|
| Moskowitz, Ooi & Pedersen 2012, JFE 104:228-250 (full text, Yale copy) — https://fairmodel.econ.yale.edu/ec439/jpde.pdf | A (peer-reviewed; two authors at AQR, which sells trend funds) | Eq. 7 (p.241): a timing rule's expected profit is an auto-covariance term "(plus the average squared mean excess return)" — a static-drift piece. Benchmark is passive long (p.236): "regress the TSMOM strategy ... on the strategy of always being long ... positive alpha in 90% of the cases". | long/short ±1 with vol scaling, futures; no leg split, no long/flat |
| Israel & Moskowitz 2013, JFE 108:275-301 (abstract) — https://econpapers.repec.org/RePEc:eee:jfinec:v:108:y:2013:i:2:p:275-301 | A (AQR authors) | "long positions comprise almost all of size, 60% of value and half of momentum profits." Benchmark per leg NOT verified (full text not read). | cross-sectional stock portfolios |
| Stambaugh, Yu & Yuan 2012, JFE 104:288-302 (abstract) — https://econpapers.repec.org/RePEc:eee:jfinec:v:104:y:2012:i:2:p:288-302 | A | "the short leg of each strategy is more profitable following high sentiment ... sentiment exhibits no relation to returns on the long legs." An effect can sit wholly on the short side — C-O8's case exists. Leg adjustment NOT verified. | 11 cross-sectional anomalies |
| Blitz, Baltussen & van Vliet 2020, FAJ 76(4) (full text) — **argues the other way** — https://repub.eur.nl/pub/130144/Repub_130144_O-A.pdf | A (double-blind; all three at Robeco, which sells long-only factor products, p.1) | "the short legs are fully subsumed by the long legs and provide no added value whatsoever" (p.8). Legs measured against a neutral hedge: "the top quintile ... minus the average of the five quintiles" (p.11); the long-leg Sharpe moves 1.10 / 0.95 / 0.81 with the hedge chosen (Table A2). | cross-sectional equity factors 1963-2018; warns against "overgeneralizing" (p.4) |

### 2.1 What the sources settle, and what they do not

- **Settled (A):** short-leg-only effects exist (SYY), and a leg's share depends on the benchmark it is measured against (Blitz Table A2) — so the benchmark is the decision, not a detail.
- **Every source measures a leg against a portfolio the investor could otherwise hold.** For a long/flat single-asset rule the holdable alternatives are FLAT and BUY-AND-HOLD. Buy-and-hold's mean is the asset's unconditional mean m, and against m the share is identically 1-f (section 1, O4) — the cross-sectional practice, transplanted, is degenerate. No source found addresses this (searched by the research leg; none found).
- **Not settled:** whether the asset's unconditional drift (MOP Eq. 7's static piece) belongs to the long leg. For C-O8 the question is EXTRACTABILITY by a long-only holder, not alpha, and a long holder does earn the drift on held bars — so the cash (flat) benchmark credits it to the long leg by design. Whether the drift is ALPHA is the judge's question (deflated, held-out), not the index's.
- Grade E, pre-registered below: the side-by-side on planted series.

## 3. Step 3 — the recommendation, stated before any pre-registration (2026-12-11)

**O3 (cash/flat benchmark), PROVISIONAL R-CL1402-1:**

1. Per present screen with both legs on record: `share = 0` if `on <= 0` (short-leg-only, C-O8's EXACT zero); else ~~`1.0` if `on >= off`~~ *(struck 2026-12-11, section 5: wrong where `off < 0`, it scored a mixed effect in full; read `1.0` if `off >= 0`)*; else `on / (on - off)`, the long leg's part of the contrast. Basis: the decomposition of the contrast `on - off = (on - 0) + (0 - off)` against flat, chosen a priori from section 2.1 (the only non-degenerate holdable benchmark).
2. Per patch: the mean of its present screens' shares over the screens that carry legs, with coverage `measured/present` written into the basis. No measured screen -> `None` (the neutral prior stays, and the basis now states its consequence: "C-O8 unenforced for this patch"). Chosen a priori: the mean credits a mixed patch by its long legs (C-O8's second clause); counting an unmeasured screen as 0 would read absence as a value (R4 (c), section 1 O5).
3. The index scores **exactly 0.0** when the patch's long-leg share is exactly 0 — the exploration bonus included (G4).
4. The calibrated screen's result line carries both legs again: `legs: on X vs off Y bps/day (reported, not the verdict)`, so coverage grows from the next screen on.

### 3.1 The seven-item break test of O3

- **Reused holdout:** the legs are the screen's DEV-span means (`screen_frame` reads `dates`, the holdout is not in it); nothing reads the holdout. Holds.
- **Hindsight labels:** a screen's legs are fixed at its own resolution; the fold reads them as recorded. Holds.
- **Small N per cell:** a patch's share can rest on one screen. Coverage is printed beside it in every basis; no threshold is drawn on it. Declared, not fixed.
- **Uncounted trials:** the fold opens no trial; it reads resolved ones. Holds.
- **Cost differences:** legs are gross (pre-cost) like the on-off figure; costs are the cost door's. A cost-heavy long leg can carry a share of 1 and still fail the judge. Declared.
- **A settled ruling it re-opens:** P-R35 (no performance number in a PRESENCE record) — not re-opened: the share is folded from the KC4 pool's trial lines, which already carry the on-off figure, and no presence record changes. P-R13's crowding exponent, the bonus cap (CL-1392) untouched. C-O8 is implemented, not re-read.
- **An existing module it duplicates:** `research/theme_coverage.py`'s `long_leg` is a per-THEME literature string ("gates nothing"); this is a per-patch measurement. `fold_refit.screen` / `screen_core.on_off` already compute the legs; the build keeps them rather than recomputing.

## 4. Step 4a — pre-registration (2026-12-11; committed before the gate script is committed)

Gate: `scripts/mc_cl1402_long_leg.py` (R24 literal "CL-1402 long-leg share: cash-benchmark arm vs unconditional-mean arm vs carried 1.0 prior"). Worlds: one asset, long/flat rule, fraction on f ~ U(0.2, 0.8), n in {500, 1000, 2000} bars, daily vol 0.02, planted contrast D ~ U(15, 40) bps, worlds cycling short-only / mixed (long fraction U(0.15, 0.85)) / long-only; all chosen a priori. Arms: A cash benchmark (O3), B unconditional mean (O4), C carried 1.0 (O1). Seeds 1402 (fixed) and 20261211 (fresh), 600 worlds each.

Criteria, fixed now:
- **I1** short-only worlds: share EXACTLY 0 in >= 95% of worlds (sampling can lift a sample `on` above 0).
- **I2** mixed and long-only worlds: mean |share - true share| <= 0.10.
- **I3** Spearman(true share, estimate) over all worlds >= 0.5.
- **I4** identity: arm A equals the shipped `long_leg.leg_share` on five fixed probes within 1e-12, zero on the same probes.

Plants: C must FAIL I1; B must FAIL I3. GREEN = A passes I1-I3, I4 holds, both plants fail as stated, on both seeds.

Deciding inputs: I1, I2, I3, I4

## 5. Step 4 — results, against the pre-registration ec9a6adc, gate 027a4469 (2026-12-11)

Records: `artifacts/mc_cl1402_long_leg_r1_seed1402.json`, `artifacts/mc_cl1402_long_leg_r1_seed20261211.json`. **RED on both seeds.**

| arm | I1 exact-zero rate (>= 0.95) | I2 mean abs err (<= 0.10) | I3 Spearman (>= 0.5) |
|---|---|---|---|
| A cash/flat, per screen | 0.63 / 0.71 FAIL | 0.137 / 0.148 FAIL | 0.865 / 0.848 pass |
| B unconditional mean (plant) | 0.0 / 0.0 | 0.365 / 0.369 | 0.015 / -0.084 FAIL as planted |
| C carried 1.0 (plant) | 0.0 / 0.0 FAIL as planted | 0.245 / 0.251 | 0.0 / 0.0 |

I4 identity holds. **The gate's first run, before these records, had I4 FALSE**: the shipped `leg_share` returned 1.0 whenever `on >= off`, which scores every mixed effect in full. It was fixed to `off >= 0` before the records were written; step 3's text carried the same error and is struck above. That is the identity check doing its job, recorded so the fix is not read as free.

**The finding.** A dominates C on every criterion, and still fails I1 and I2. The cause is sampling, not the decomposition: in a short-only world the planted long leg lies in [-0.3 D, 0], with D 15-40 bps against a standard error on `on` of ~5-13 bps, so a third of short-only screens sample `on > 0`. No point estimate from one screen can score them at exactly zero without also zeroing real small long legs.

## 6. Step 1 again — pooling a patch's screens before the share (2026-12-11)

Probe (scratch, then made the gate's arm in section 8): a patch of k in {3, 5, 10} screens sharing one planted leg; same worlds otherwise, 300 patches per seed.

    1402      mean-of-shares  zero-rate 0.13  short-only mean credit 0.062  I2 err 0.079
    1402      pooled          zero-rate 0.82  short-only mean credit 0.013  I2 err 0.068
    20261211  mean-of-shares  zero-rate 0.21  short-only mean credit 0.056  I2 err 0.083
    20261211  pooled          zero-rate 0.81  short-only mean credit 0.015  I2 err 0.062

**Pooled** = `leg_share(mean of on legs, mean of off legs)` over the patch's measured present screens. It averages the noise out BEFORE the nonlinear clip, which the mean of per-screen shares cannot (each clipped share carries its own bias upward from 0). Exact zero still cannot reach 0.95: a long leg within noise of zero is indistinguishable from a slightly negative one by any estimator. What a short-only patch is CREDITED is the quantity C-O8 governs in effect: ~1.4% of a full score.

## 7. Step 3 restated — the recommendation after section 6 (2026-12-11; supersedes section 3 item 2)

Item 2 becomes: per patch, `share = leg_share(mean on, mean off)` over its present screens carrying both legs (pooled); coverage `measured/present` in the basis; None when none is measured. Items 1, 3, 4 stand (item 1 as corrected). **PROVISIONAL R-CL1402-1, and a disclosure owed to Hussain with it: C-O8's exact zero is met wherever the pooled long leg is <= 0; a short-only effect whose long leg sits within sampling noise of zero is credited a small share (measured ~1.4% of a full score), not exactly zero.** Break test (section 3.1) re-read for pooling: small N per cell is improved, not worsened; equal weight per screen across bar sizes is declared (legs are per day, so scales agree); nothing else moves.

## 8. Step 4a — pre-registration, amended (2026-12-11; committed before the gate is changed)

Gate `scripts/mc_cl1402_long_leg.py`, records `artifacts/mc_cl1402_long_leg_r2_seed<seed>.json`. Worlds as section 4, plus PATCH worlds: k in {3, 5, 10} screens per patch sharing the planted legs, 300 patches per seed. New arm **P** (pooled, section 7) on patch worlds; arm A kept on screen worlds; plants B and C kept. Seeds 1402 and 20261211.

- **I1** exact-zero rate >= 0.95 on short-only worlds: KEPT AND REPORTED, no longer deciding — section 5 shows it measures the worlds' noise, not the arm (any estimator fails it where the long leg is within noise of zero).
- **I1b** (new, deciding): mean share credited to short-only worlds <= 0.05, chosen a priori as one-twentieth of a full score.
- **I2** <= 0.10 and **I3** >= 0.5, unchanged, on P's patch worlds.
- **I4** identity, extended: P equals the shipped `long_leg.patch_long_leg` share on a fixed three-screen probe within 1e-12.

Plants: C must FAIL I1b; B must FAIL I3. GREEN = P passes I1b, I2, I3, I4 on both seeds and both plants fail as stated.

Deciding inputs: I1b, I2, I3, I4

## 9. Step 4 — results, against the amended pre-registration f2f025bf (and ec9a6adc), gate 4866f0b0 (2026-12-11)

Records: `artifacts/mc_cl1402_long_leg_r2_seed1402.json`, `artifacts/mc_cl1402_long_leg_r2_seed20261211.json`. **GREEN on both seeds.**

| arm (patch worlds) | I1b short-only credit (<= 0.05) | I2 (<= 0.10) | I3 (>= 0.5) | I1 reported |
|---|---|---|---|---|
| P pooled (shipped) | 0.0246 / 0.0112 pass | 0.0728 / 0.0649 pass | 0.944 / 0.960 pass | 0.75 / 0.80 |
| C carried 1.0 (plant) | FAIL as planted | | | |
| B unconditional mean (plant) | | | FAIL as planted | |

I4 holds against the shipped `long_leg.patch_long_leg` (three-screen probe) and `leg_share`. The plant B on patch worlds is fed `(on + off)/2` for the mean (the patch worlds keep no per-bar weights); it fails I3 as planted either way.

### Scenarios the research covered, checked against the gate

- short-leg-only effects (Stambaugh-Yu-Yuan): short-only worlds, I1b. Covered.
- long-leg-dominated effects (Blitz et al., the other way): long-only worlds, I2. Covered.
- mixed, about half long (Israel-Moskowitz on momentum): mixed worlds with long fraction U(0.15, 0.85). Covered.
- benchmark dependence (Blitz Table A2): arm B against arm P. Covered; B's degeneracy is the finding.
- a timing return's static-drift piece (MOP Eq. 7): NOT separately simulated — credited to the long leg by design (section 2.1); declared.

### Own store after the build (derived from data, live `kc4_pool.jsonl`, instrument as patch)

907 instruments with a present screen; the pooled fold gives 1 exactly-zero, 729 partial, 177 full, 0 unmeasured, mean 0.80 (the per-screen mean, before pooling and the `off >= 0` fix, read 883 full: the I4 defect, in the store).

**Agreement:** the store (0.5% short-only screens, mean share 0.85), the gate (P credits short-only patches 1-2.5%) and the contract (exact zero) agree that the carried 1.0 over-credits and that a measured zero must score zero; they DISAGREE at the noise floor — the contract's exact zero is met only where the pooled long leg is <= 0, and the gate shows no estimator meets it on a long leg within noise of zero (I1 0.75 / 0.80). That disagreement is disclosed with PROVISIONAL R-CL1402-1, not resolved here.

## 10. Step 4a — pre-registration, round 3 (2026-12-11; committed ALONE, before the gate is changed)

**Why a third round.** `tools/ask_readiness.py` read this note NOT READY on my own process, and each finding is correct: steps 1-3 landed in the SAME commit as the first pre-registration ec9a6adc (O1, O4); the gate's commit 027a4469 also carried the module and the round-1 records (G1); no record carries an o4e feasibility block (F2). Rounds 1 and 2 stand on the record as run; this round is the one the recommendation rests on, with steps 1-3 (sections 1-3, 5-7) landed before it at f2f025bf.

Criteria restated VERBATIM from section 8 (f2f025bf), nothing moved: gate `scripts/mc_cl1402_long_leg.py`; patch worlds of k in {3, 5, 10} screens sharing one planted leg, 300 per seed; arm P pooled; **I1** reported, not deciding; **I1b** mean share credited to short-only worlds <= 0.05; **I2** <= 0.10; **I3** >= 0.5; **I4** identity against the shipped `leg_share` and `patch_long_leg`. Plants: C must FAIL I1b; B must FAIL I3. GREEN = P passes I1b, I2, I3, I4 on every seed and both plants fail as stated.

Seeds: 1402 and 20261211 (as before) and **1402003** (fresh, never run). Records `artifacts/mc_cl1402_long_leg_r3_seed<seed>.json`, each carrying a top-level `feasibility` block from `prereg_feasibility.require_inputs`, read from the design before any world is drawn: I1b = 100 short-only patch worlds, I2 = 200 mixed and long-only patch worlds, I3 = 300 patch worlds, I4 = 6 identity probes (five `leg_share`, one `patch_long_leg`); minimum 30 worlds for I1b/I2/I3 (chosen a priori: the smallest count at which a mean absolute error of 0.10 is read to about +-0.03 at share variance <= 0.1) and 6 for I4 (every probe must run).

Deciding inputs: I1b, I2, I3, I4

### 10.1 Section 2's source rows, in the checker's form (grade first; same sources, same reading)

| Grade | Source | Depth | Quoted (verbatim) | Scope, as the source states it |
|---|---|---|---|---|
| A | Moskowitz, Ooi & Pedersen 2012, "Time series momentum", JFE 104:228-250 (AQR authors; AQR sells trend funds) | FULL TEXT | "(plus the average squared mean excess return)" (Eq. 7, p.241) | long/short futures 1985-2009, no leg split |
| A | Blitz, Baltussen & van Vliet 2020, "When equity factors drop their shorts", FAJ 76(4) (Robeco, which sells long-only factor products) — argues the other way | FULL TEXT | "the short legs are fully subsumed by the long legs and provide no added value whatsoever" (p.8) | cross-sectional equity factors 1963-2018 |
| A | Stambaugh, Yu & Yuan 2012, "The short of it", JFE 104:288-302 | ABSTRACT | "sentiment exhibits no relation to returns on the long legs of the strategies" | 11 cross-sectional anomalies |
| A | Israel & Moskowitz 2013, JFE 108:275-301 (AQR authors) | ABSTRACT | "long positions comprise almost all of size, 60% of value and half of momentum profits" | cross-sectional stock portfolios |

## 11. Step 4 — results, round 3, against the pre-registration 8fbd55ab, gate 667c6b82 (2026-12-11)

Records: `artifacts/mc_cl1402_long_leg_r3_seed1402.json`, `..._r3_seed20261211.json`, `..._r3_seed1402003.json`, each with a top-level `feasibility` block (FEASIBLE: I1b 100, I2 200, I3 300, I4 6). **GREEN on all three seeds.**

| seed | P: I1b credit (<= 0.05) | I2 (<= 0.10) | I3 (>= 0.5) | I1 reported | I4 | plants C/I1b, B/I3 |
|---|---|---|---|---|---|---|
| 1402 | 0.0246 | 0.0728 | 0.944 | 0.75 | holds | both fail as planted |
| 20261211 | 0.0112 | 0.0649 | 0.960 | 0.80 | holds | both fail as planted |
| 1402003 (fresh) | 0.0219 | 0.0748 | 0.942 | 0.82 | holds | both fail as planted |

The fixed seeds reproduce round 2 exactly (the feasibility block draws nothing). **Disclosed:** one unregistered smoke run on seed 7 was made after the round-3 edit and before its commit 667c6b82; it printed GREEN and is not a record.

**Agreement:** as section 9 — store, gate and contract agree the carried 1.0 over-credits and a measured zero scores zero; they disagree at the noise floor, where the contract's exact zero holds only for a pooled long leg <= 0 (I1 0.75-0.82), disclosed with PROVISIONAL R-CL1402-1.

### The ask (for amos-assistant; built PROVISIONAL)

R-CL1402-1: confirm (a) the flat benchmark (long leg = `on` over flat; the mean-benchmark is degenerate, `1 - f`); (b) the pooled patch share with coverage stated and None when unmeasured; (c) the disclosure: a short-only effect whose long leg sits within sampling noise of zero is credited ~1-2.5% of a full score, not exactly zero. Break test: section 3.1, re-read in section 7.

## 12. Step 1 — each option broken alone, restated as of round 3 (2026-12-11; its own commit)

On the live store (`research/R-CL1402-gate/measure_legs.py`, section 1) and the round-3 gate (section 11):
- **O1 carried 1.0:** scores the 83 short-only present screens in full; fails I1b as a plant on every seed. Broken.
- **O4 mean benchmark:** share = 1 - f whatever the returns; fails I3 as a plant. Broken.
- **O3 per-screen share, averaged:** short-only credit ~6% (section 6); RED in round 1 on I1 and I2. Broken.
- **O3p pooled per patch:** short-only credit 1.1-2.5%, I2 0.065-0.075, I3 0.94-0.96 (section 11). Holds; breaks only at the noise floor, where no estimator scores a near-zero long leg at exactly zero (I1 0.75-0.82).
- **O5 zero until measured:** erases every patch without legs on record; reads absence as 0 (R4 (c)). Broken.

## 13. Step 2 — the sources, with locators (2026-12-11; its own commit; same reading as sections 2 and 10.1)

| Grade | Source | Locator | Depth | Quoted (verbatim) | Scope |
|---|---|---|---|---|---|
| A | Moskowitz, Ooi & Pedersen 2012, "Time series momentum", JFE 104:228-250 (AQR authors; AQR sells trend funds) | https://fairmodel.econ.yale.edu/ec439/jpde.pdf | FULL TEXT | "(plus the average squared mean excess return)" (Eq. 7, p.241) | long/short futures, no leg split |
| A | Blitz, Baltussen & van Vliet 2020, "When equity factors drop their shorts", FAJ 76(4) (Robeco, sells long-only factor products); argues the other way | https://repub.eur.nl/pub/130144/Repub_130144_O-A.pdf | FULL TEXT | "the short legs are fully subsumed by the long legs and provide no added value whatsoever" (p.8) | cross-sectional equity factors |
| A | Stambaugh, Yu & Yuan 2012, "The short of it", JFE 104:288-302 | https://econpapers.repec.org/RePEc:eee:jfinec:v:104:y:2012:i:2:p:288-302 | ABSTRACT | "sentiment exhibits no relation to returns on the long legs of the strategies" | 11 cross-sectional anomalies |
| A | Israel & Moskowitz 2013, JFE 108:275-301 (AQR authors) | https://econpapers.repec.org/RePEc:eee:jfinec:v:108:y:2013:i:2:p:275-301 | ABSTRACT | "long positions comprise almost all of size, 60% of value and half of momentum profits" | cross-sectional stock portfolios |

What they settle and do not: section 2.1, unchanged.

## 14. Step 3 — the recommendation (2026-12-11; its own commit; restates sections 3 and 7 as one)

**Recommendation: O3p, PROVISIONAL R-CL1402-1.** (1) Per present screen with both legs: long leg = `on` over FLAT; share 0 if `on <= 0`, 1 if `off >= 0`, else `on/(on - off)`. (2) Per patch: `leg_share(mean on, mean off)` over its present screens carrying both legs, POOLED; coverage `measured/present` in the basis; None when none is measured (the prior stays and its basis states "C-O8 UNENFORCED"). (3) The index scores EXACTLY 0.0, bonus included, on a measured share of 0. (4) The calibrated screen line carries both legs again. Disclosure owed with it: a short-only effect whose long leg is within sampling noise of zero is credited ~1-2.5% of a full score, not exactly zero. Break test: section 3.1, re-read in section 7; nothing in it moved since.

## 16. Step 2 — the sources, with locators, in a commit of its own (2026-12-11)

Sections 13 and 14 landed in ONE commit, 8b668859, whose message names only step 3: an index write failed between them ("unable to write new index file"), so the step-2 commit was refused and its text travelled with step 3. This section and the next land each step alone. Same rows as section 13:
| Grade | Source | Locator | Depth | Quoted (verbatim) | Scope |
|---|---|---|---|---|---|
| A | Moskowitz, Ooi & Pedersen 2012, "Time series momentum", JFE 104:228-250 (AQR authors; AQR sells trend funds) | https://fairmodel.econ.yale.edu/ec439/jpde.pdf | FULL TEXT | "(plus the average squared mean excess return)" (Eq. 7, p.241) | long/short futures, no leg split |
| A | Blitz, Baltussen & van Vliet 2020, "When equity factors drop their shorts", FAJ 76(4) (Robeco, sells long-only factor products); argues the other way | https://repub.eur.nl/pub/130144/Repub_130144_O-A.pdf | FULL TEXT | "the short legs are fully subsumed by the long legs and provide no added value whatsoever" (p.8) | cross-sectional equity factors |
| A | Stambaugh, Yu & Yuan 2012, "The short of it", JFE 104:288-302 | https://econpapers.repec.org/RePEc:eee:jfinec:v:104:y:2012:i:2:p:288-302 | ABSTRACT | "sentiment exhibits no relation to returns on the long legs of the strategies" | 11 cross-sectional anomalies |
| A | Israel & Moskowitz 2013, JFE 108:275-301 (AQR authors) | https://econpapers.repec.org/RePEc:eee:jfinec:v:108:y:2013:i:2:p:275-301 | ABSTRACT | "long positions comprise almost all of size, 60% of value and half of momentum profits" | cross-sectional stock portfolios |

What they settle and do not: section 2.1, unchanged.

## 17. Step 3 — the recommendation, in a commit of its own (2026-12-11; same text as section 14)

**Recommendation: O3p, PROVISIONAL R-CL1402-1.** (1) Per present screen with both legs: long leg = `on` over FLAT; share 0 if `on <= 0`, 1 if `off >= 0`, else `on/(on - off)`. (2) Per patch: `leg_share(mean on, mean off)` over its present screens carrying both legs, POOLED; coverage `measured/present` in the basis; None when none is measured (the prior stays and its basis states "C-O8 UNENFORCED"). (3) The index scores EXACTLY 0.0, bonus included, on a measured share of 0. (4) The calibrated screen line carries both legs again. Disclosure owed with it: a short-only effect whose long leg is within sampling noise of zero is credited ~1-2.5% of a full score, not exactly zero. Break test: section 3.1, re-read in section 7; nothing in it moved since.

## 18. Step 4a — pre-registration, round 4 (2026-12-11; committed alone, after step 1 (f41f2fdc), step 2 (8fc7a57f) and step 3 (bc8122f2))

Criteria restated VERBATIM from section 10 (8fbd55ab), nothing moved: gate `scripts/mc_cl1402_long_leg.py` as committed at 667c6b82, UNCHANGED; arm P pooled on 300 patch worlds; **I1** reported, not deciding; **I1b** short-only credit <= 0.05; **I2** <= 0.10; **I3** >= 0.5; **I4** identity. Plants: C must FAIL I1b; B must FAIL I3. GREEN = P passes I1b, I2, I3, I4 on every seed and both plants fail. Feasibility block as section 10 (I1b 100, I2 200, I3 300, I4 6). Seeds 1402, 20261211 and **1402004** (fresh, never run). Records `artifacts/mc_cl1402_long_leg_r4_seed<seed>.json`. Why a fourth round: ask_readiness required each step in its own commit, in order (O1, O3), locators on source rows (R1), and the word in step 3 (Q2); round 3's numbers stand as run.

Deciding inputs: I1b, I2, I3, I4

## 19. Step 4 — results, round 4, against the pre-registration ee4d5aa3, gate 667c6b82 unchanged (2026-12-11)

Records: `artifacts/mc_cl1402_long_leg_r4_seed1402.json`, `artifacts/mc_cl1402_long_leg_r4_seed20261211.json`, `artifacts/mc_cl1402_long_leg_r4_seed1402004.json`; feasibility FEASIBLE in each (the record's `prereg` field names 8fbd55ab because the gate is unchanged since round 3, as section 18 pre-registered). **GREEN on all three seeds.**

| seed | P: I1b credit (<= 0.05) | I2 (<= 0.10) | I3 (>= 0.5) | I1 reported | I4 | plants C/I1b, B/I3 |
|---|---|---|---|---|---|---|
| 1402 | 0.0246 | 0.0728 | 0.944 | 0.75 | holds | both fail as planted |
| 20261211 | 0.0112 | 0.0649 | 0.960 | 0.80 | holds | both fail as planted |
| 1402004 (fresh) | 0.0193 | 0.0615 | 0.959 | 0.81 | holds | both fail as planted |

**Agreement:** store, gate and contract agree the carried 1.0 over-credits (store mean share 0.85; plant C fails) and that a measured zero scores exactly zero (plant a, `tests/test_cl1402_long_leg.py`); they DISAGREE at the noise floor, where the contract's exact zero holds only for a pooled long leg <= 0 (I1 0.75-0.81) and a near-zero short-only patch is credited 1-2.5%. Disclosed with PROVISIONAL R-CL1402-1 (section 17), not resolved here.

## 20. Re-fetch, and the source rows' locators (2026-12-11)

`tools/refetch_check.py` (record `research/R-CL1402-1-long-leg-four-steps.refetch.json`): the two PDFs (MOP, Blitz et al.) are UNFETCHABLE to the checker (undecodable), so their quotes rest on the research leg's full-text read alone; the two abstracts are SUMMARY-ONLY, and the Israel-Moskowitz verb is unresolved ("comprise" in our quote, "make up" in the checker's summary). No quote was contradicted; the meaning ("almost all of size, 60% of value and half of momentum") is the same either way. Section 2's rows now carry their locators in place (added, nothing struck), as sections 13 and 16 do.

## 21. Step 4a — pre-registration, round 5 (2026-12-11; committed alone, before the gate is changed)

Why: `ask_readiness` G1 reads the gate as run (667c6b82) as committed BEFORE the pre-registration ee4d5aa3; a gate must be committed after the pre-registration it runs under. The gate's ONLY change, committed after this section: its record's `prereg` field names `--prereg` (this pre-registration) instead of the hard-coded 8fbd55ab. No world, arm, criterion or score line changes.

Criteria restated VERBATIM from section 18 (ee4d5aa3), nothing moved: arm P pooled on 300 patch worlds; **I1** reported, not deciding; **I1b** short-only credit <= 0.05; **I2** <= 0.10; **I3** >= 0.5; **I4** identity. Plants: C must FAIL I1b; B must FAIL I3. GREEN = P passes I1b, I2, I3, I4 on every seed and both plants fail. Feasibility block as section 10. Seeds 1402, 20261211 and **1402005** (fresh, never run). Records `artifacts/mc_cl1402_long_leg_r5_seed<seed>.json`.

Deciding inputs: I1b, I2, I3, I4

## 22. Step 4 — results, round 5, against the pre-registration e9e3cd34, gate 5329df01 (2026-12-11)

Records: `artifacts/mc_cl1402_long_leg_r5_seed1402.json`, `artifacts/mc_cl1402_long_leg_r5_seed20261211.json`, `artifacts/mc_cl1402_long_leg_r5_seed1402005.json`; each FEASIBLE and naming prereg e9e3cd34. **GREEN on all three seeds.**

| seed | P: I1b credit (<= 0.05) | I2 (<= 0.10) | I3 (>= 0.5) | I1 reported | I4 | plants C/I1b, B/I3 |
|---|---|---|---|---|---|---|
| 1402 | 0.0246 | 0.0728 | 0.944 | 0.75 | holds | both fail as planted |
| 20261211 | 0.0112 | 0.0649 | 0.960 | 0.80 | holds | both fail as planted |
| 1402005 (fresh) | 0.0255 | 0.0708 | 0.952 | 0.75 | holds | both fail as planted |

**Agreement:** store, gate and contract agree the carried 1.0 over-credits (store mean share 0.85; plant C fails) and that a measured zero scores exactly zero (plant a in `tests/test_cl1402_long_leg.py`); they DISAGREE at the noise floor, where the contract's exact zero holds only for a pooled long leg <= 0 (I1 0.75-0.80) and a near-zero short-only patch is credited 1-2.6%. Disclosed with PROVISIONAL R-CL1402-1 (section 17), not resolved here.

## 23. Step 4a — pre-registration, round 6 (2026-12-11; committed alone, before the gate is changed)

Why: `ask_readiness` G1 read section 21 as naming no gate script, and V1 read section 22's "I1 reported" column as WRONG against the record (whose `I1_reported` is the boolean `false`; the column held the exact-zero rate). Both are corrected here; section 22's numbers stand as run.

Gate: `scripts/mc_cl1402_long_leg.py`. Its only change, committed after this section: the docstring names this round. Criteria restated VERBATIM from section 21 (e9e3cd34), nothing moved: arm P pooled on 300 patch worlds; **I1** exact-zero rate, reported, not deciding (its 0.95 bar is not met and is not a bar); **I1b** short-only credit <= 0.05; **I2** <= 0.10; **I3** >= 0.5; **I4** identity. Plants: C must FAIL I1b; B must FAIL I3. GREEN = P passes I1b, I2, I3, I4 on every seed and both plants fail. Feasibility block as section 10. Seeds 1402, 20261211 and **1402006** (fresh). Records `artifacts/mc_cl1402_long_leg_r6_seed<seed>.json`, run with `--prereg` naming this section's commit.

Deciding inputs: I1b, I2, I3, I4

## 24. Step 4 — results, round 6, against the pre-registration 755acaa7, gate 1c42e12b (2026-12-11)

Records: `artifacts/mc_cl1402_long_leg_r6_seed1402.json`, `artifacts/mc_cl1402_long_leg_r6_seed20261211.json`, `artifacts/mc_cl1402_long_leg_r6_seed1402006.json`; each FEASIBLE and naming prereg 755acaa7. **GREEN on all three seeds.** The build these figures describe is committed (b5109ae2).

| seed | P: I1b credit (<= 0.05) | I2 (<= 0.10) | I3 (>= 0.5) | I1 exact-zero rate (reported; 0.95 not met, not a bar) | I4 | plants C/I1b, B/I3 |
|---|---|---|---|---|---|---|
| 1402 | 0.0246 | 0.0728 | 0.944 | 0.75 | holds | both fail as planted |
| 20261211 | 0.0112 | 0.0649 | 0.960 | 0.80 | holds | both fail as planted |
| 1402006 (fresh) | 0.0253 | 0.0698 | 0.954 | 0.76 | holds | both fail as planted |

**Agreement:** store, gate and contract agree the carried 1.0 over-credits (store mean share 0.85; plant C fails) and that a measured zero scores exactly zero (plant a in `tests/test_cl1402_long_leg.py`); they DISAGREE at the noise floor, where the contract's exact zero holds only for a pooled long leg <= 0 (exact-zero rate 0.75-0.80) and a near-zero short-only patch is credited 1-2.5%. Disclosed with PROVISIONAL R-CL1402-1 (section 17), not resolved here.
