# R-CL77-1: how is the ruled phase-end BHY made able to discover anything at the sweep's real m? Four steps (F08 / CL-77, session A8, 2026-12-04)

*Session A8, worktree wt-A8, base e0d69b6c. The build this question gates is CL-77 component (5): every look's
p-value logged and BHY over the vector at phase end, in `adaptive_apex/research/look_ledger.py` and
`adaptive_apex/research/shape_hunt.py`. Both are built and not wired (CL-190). R-CL22-1, the fold refit's screen,
is HELD by Hussain (ledger addendum 1609) and is not touched here. CL-1065 (F217, A10: the shared held-out
period's wear is unmeasured) is kept in view; this note changes nothing about the holdout.*

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

**Four-step: step 4 of 4 (pre-registration)**

## The question

CL-77 (a) was RULED by Hussain on 2026-10-07 (note under ledger addendum 481). Put to him: *"set the budget as
FULL COVERAGE per phase — every shape on every instrument that passes the cost gate — rather than a fixed count,
with every look's p-value logged and BHY over the vector at phase end."* His answer: **"yes"**. The same note
carries the ruling's own reversal condition: *"full coverage costs more trials than BHY carries at useful
power"*.

Addendum 627 found that the control cannot work as specified at the screen core's default calibration. A
calibrated p cannot fall below 1/(draws+1), and BHY's bar for a lone discovery among m looks is q/(m·c(m)).
`shape_hunt.plan_phase` therefore sizes its draws to `look_ledger.draws_needed(m)`. It reports COMPUTE-BOUND
above `MAX_DRAWS_PER_LOOK = 200_000` and refuses to run with fewer draws. Addendum 627 measured m at 165 to 330
looks per phase. The sweep's real m is now about fifty times that, as M1 below shows. **R-CL77-1: at that m,
how is phase-end BHY made reachable without breaking the ruling or the compute?**

## 1. Step 1 — each option broken alone on the stores

### The options

* **O1, raise the draws to `draws_needed(m)` with a fixed count per look.** This is the planner as built, run
  past its own cap.
* **O2, sequential Monte Carlo p-values** (Besag & Clifford 1991). Draw until h exceedances or the cap, with
  h = 10. Report h/L if stopped at draw L, else (g+1)/(cap+1). The cap is `draws_needed(m)` for the phase's
  forecast m. A null look stops early, and only a look heading for a small p pays the cap. It uses the same
  null, the same seeded stream and the same statistic as `screen_core.calibrated_p`.
* **O3, an analytic p for the tail.** The Pesaran-Timmermann normal z for `direction`, already computed as
  `asymptotic_p` on every direction look. The calibrated p would be kept for the 5% per-look verdict.
* **O4, a shorter family.** BHY over a month, a week or a day of looks instead of the calendar-quarter phase
  (`prospecting/phase_calendar.py`, *"phase = calendar quarter; chosen a priori, UNRULED"*).
* **O5, the ruling's own reversal.** Replace full coverage with a fixed look budget small enough for the
  planner's 200,000-draw cap.

### The measurement

All on the live tree's stores (`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`), read 2026-12-04, by
`research/measure_cl77_bhy_reach.py` (seed 77, 60 judged daily cells, 5 null position paths each). The record is
`research/R-CL77-1-step1-measure.json`.

**M1, the sweep's m** (derived from data: `data/trials/kc4_pool.jsonl`, every `SCREEN-` id by its REGISTERED
date, the phase by `phase_calendar.phase_of`):

| Family | m | c(m) | lone-discovery bar q/(m·c(m)) | draws a fixed count needs |
|---|---|---|---|---|
| 2026-Q3 (one phase) | 8,724 | 9.65 | 5.94e-7 | 1,683,924 |
| 2026-Q4 to date (65 days) | 10,914 | 9.88 | 4.64e-7 | 2,155,528 |
| 2026-Q4 projected pro rata (92 days) | 15,448 | 10.22 | 3.17e-7 | **3,158,338** |
| last 30 days | 8,026 | 9.57 | 6.51e-7 | 1,535,810 |
| busiest calendar month (2026-09) | 7,391 | 9.49 | 7.13e-7 | 1,402,117 |

Screen resolutions in the pool that carry a measured p: **0 of 19,791**. The calibrated sweep (CL-22/76,
7b1b7ae4) is not yet on the live release, so the vector BHY would read does not exist yet. The pool also
carries 153 back-dated SCREEN looks dated 2022 to 2026-Q2. Those are replays, and they do not change the
phase figures above.

From `look_ledger` on the same arithmetic: at the core's 999 draws a lone discovery is reachable only up to
**m = 15**. Within the planner's 200,000-draw cap it is reachable up to **m = 1,291**.

**M2, the price of a draw** (measured on this tree: `screen_core.calibrated_p` at 999 draws on the 60 cells'
real dev frames, 600 looks). The figures are **169 µs per draw for `direction` and 163 µs for
`on_off_calibrated`**. The resample alone (`resample_indices`) is 145 µs, so about 86% of the cost is the
block index build, not the statistic. A 3-cell smoke run on shorter series read 65 to 76 µs. The cost scales
with the dev frame's length.

**M3, O2 on null looks** (the same 600 looks, positions independent of returns, so every look is null; cap
3,158,338):

| Statistic | looks | mean draws | median | p90 | max | ran to cap | sequential p ≤ 0.05 | fixed-999 p ≤ 0.05 | same 5% verdict |
|---|---|---|---|---|---|---|---|---|---|
| direction | 300 | **42.4** | 19 | 81 | 1,957 | 0 | 4 | 5 | 297 / 300 |
| on_off_calibrated | 300 | **41.4** | 18 | 93 | 969 | 0 | 9 | 11 | 296 / 300 |

**M4, O3's tail on real closes** (the 300 direction looks: the spread of the PT z under the estate's own block
null, 999 draws each):

| Read | Value |
|---|---|
| null z standard deviation, p10 / p50 / p90 across cells | 0.923 / 0.975 / 1.027 |
| the z a lone discovery needs at the projected quarter bar | 4.98 |
| implied true tail ÷ nominal at that z, p10 / p50 / p90 | 0.11 / 0.51 / 1.94 |
| analytic p ≤ 0.01 / ≤ 0.001 among 300 null looks | 1 / 0 |

### Each option, broken alone

**O1 breaks on compute.** At the projected quarter m it needs 3,158,338 draws × 166 µs ≈ **525 s per look**.
Over 15,448 looks that is about **2,250 CPU-hours a quarter, about 24 CPU-hours a day**. That is more than the
machine has. Even at the smoke run's 70 µs it is about 10 CPU-hours a day. The planner's own cap refuses it:
`run_phase` raises unless `draws=` is passed, and passing fewer draws makes the control empty (addendum 627's
"power 0.00 in every world"). Vectorising the resample would cut the 86% index build. It would not cut it by
the 50× needed, and it changes the seeded stream that the existing CL-22/76 tests pin.

**O2 survives the compute and leaves three breaks.**
- *The cost is in the edges, not the nulls.* Null looks cost about 42 draws, which is cheaper than today's
  fixed 999. A look whose true p sits below about h/cap runs to the cap at about 525 s. The real look
  distribution is UNMEASURED: no look carries a p (M1). R4 (c) applies: that gap explains the absence of a
  figure and places no bound on it. If 1% of a quarter's looks run to the cap, that is about 22 CPU-hours a
  quarter, about 15 minutes a day. If 10% do, it is 225 CPU-hours a quarter. The figure must come from the
  first calibrated week, not from this note.
- *The cap is fixed before the look; m is known only at phase end.* A look early in a phase is capped at the
  forecast m. If the phase runs larger, its floor sits above the final bar. The planner already reports this
  (`reversal_reading`), but O2 alone cannot cure it.
- *The verdict at 5% moved on 3 to 4 looks in 300 per statistic* against the fixed-999 p. Both are Monte Carlo
  estimates of one p, so neither is "right"; the disagreement is the resampling risk at the 5% line. It does
  not touch BHY's decision, which sits five orders of magnitude lower.

**O3 breaks on what it cannot see.** Only `direction` has an analytic p. `on_off_calibrated` has none, and it
is the statistic of `stretch` and `oscillator_extreme`, 2,900 of the last 30 days' 6,983 looks
(`research/R-F08-screen-wiring-2026-11-20.md` §3). The tail error at the bar cannot be measured from the null
without the very draws O3 avoids. 300 null looks and 999 draws each resolve p to 1e-3; the bar is 3e-7. The
spread that M4 does resolve, a null z standard deviation of 0.92 to 1.03, moves the true tail at z = 4.98 by a
factor of 0.11 to 1.94. Some of that spread is sampling noise in a 999-draw standard deviation, and none of it
is a bound. A p whose relative error at the bar is unknown, fed to a step-up procedure, is the failure Phipson
& Smyth name (step 2).

**O4 breaks on the arithmetic and on the ruling's words.** A month (busiest 7,391) still needs 1.4 million
draws a look, so a shorter family cures nothing until it is about a week long (about 1,873 looks at the last 30 days' rate, 303,904
draws, still over the cap) or a day (about 267 looks, 32,928 draws, about 5.5 s a look). The ruling says
*"BHY over the vector at phase end"*, and the phase is the calendar quarter. The quarter is UNRULED, but five
ruled mechanisms and 495 (d)'s ratchet read the same boundary, and `phase_calendar` exists so they cannot
disagree. Redefining the phase for BHY alone gives the estate two phases. Redefining it for everything moves
the prior ratchet's cadence (ten-phase window, two consecutive phase ends) by a factor of about 90.

**O5 breaks on the ruling.** Fitting the 200,000 cap needs m ≤ 1,291, which is **8% of the projected quarter's
looks**. Addendum 481 measured that *"budget dominates method — 33% at 240 looks, 55–62% at 640"*. O5 is
CL-77 (a)'s own reversal condition firing. It re-opens a settled ruling, so it is Hussain's to rule and not a
build.

**What step 1 leaves standing.** Only O2 keeps the ruling's words, the exact p (no tail model) and a compute
the machine has. It leaves two things open, both named: the edge-side cost, which is unmeasured until a
calibrated week exists, and the gap between the cap and the final m.

## 2. Step 2 — graded sources, full text, at each break

*Sources gathered by a research leg on 2026-12-04, then read against step 1 by A8. PDFs could not be rendered in
this run. "Full text" means an HTML or XML rendering, and locations are section numbers. Every source seen only
as an abstract is marked abstract-only and NOT USED. Three store notes carry earlier full-text reads, cited
where they are used: `research/R-CL136-shuffle-plant-bar.md`, `research/R-CL467-1-arm2-bound.md` and
`research/R-F08-hunt-by-shape.md`.*

| Grade | Source | Read | Quote | Bears on |
|---|---|---|---|---|
| A | Benjamini & Yekutieli 2001, *Ann. Statist.* 29(4), Theorem 1.3 | full text, quoted in `look_ledger.py` and R-F08-hunt-by-shape | *"When the Benjamini Hochberg procedure is conducted with q/(Σ_{i=1}^m 1/i) taking the place of q in (1), it always controls the FDR at level less than or equal to m0/m q."* | the ruled control; arbitrary dependence, so no PRDS assumption is needed for valid inputs |
| A | Phipson & Smyth 2010, *SAGMB* 9(1) | body quoted in R-CL136 | *"the exact Monte Carlo p-value is pu = P(B≤ b) = (b + 1)/(m + 1)"* | O1 and O2's fallback branch; the floor 1/(draws+1) that makes the bar unreachable |
| A | Gandy 2009, *JASA* 104(488), §1 | introduction read in full (R-CL467-1) | resampling risk is *"the probability that p^ and the true p are on different sides of the threshold"*; *"Monte Carlo tests do not satisfy this law"* | M3's 3 to 4 flips in 300 at the 5% line |
| B (preprint; the authors sell nothing) | Stoepker & Castro 2024, arXiv 2409.18908v1, §3.3 | full text (HTML) | *"The ensuing p-value is unconditionally valid"*; *"but the methodology comes with no conditional validity guarantees."*; *"Only the estimate at termination should be used."*; *"If p*(x) is small, then the procedure is likely to keep sampling until its maximum M, whereas for large p*(x) values the threshold h is reached earlier."* | O2's validity, and its cost being in the edges |
| B (preprint; the authors sell nothing) | Fischer, Barry & Ramdas, arXiv 2404.15586v4 (rev. 2025-08-28) | full text (HTML) | §3, Theorem 3.1: a monotone procedure with *"FWER (or FDR) control under arbitrary dependence of the p-values"* keeps that control with their anytime-valid permutation p-values, naming *"the Benjamini-Yekuteli procedure"*. **Against O2**, §2: Besag & Clifford *"only allows to stop at the particular time"* and *"therefore only saves computations under the null hypothesis, but not when the evidence against the null is strong."* | O2's edge-side cost; a candidate refinement for step 3 |
| A (peer-reviewed, not replicated) | Sandve, Ferkingstad & Nygård 2011, *Bioinformatics* 27(23) | full text (Europe PMC XML) | Besag & Clifford *"suggest setting h=10 or 20"*; **against a low cap**: *"a maximum of 10 000 samples for sequential MC missed all significant results"*; **against per-test stopping**: it *"could introduce a bias toward stopping sampling at estimates lower than the underlying P-value"*; FDR control shown empirically only: *"we are not aware of any setting for which the MCFDR scheme would fail to work as intended"* | h = 10; the cap must be the full `draws_needed`, never a convenience number |
| A (peer-reviewed, not replicated) | Knijnenburg et al. 2009, *Bioinformatics* 25(12) | full text (Europe PMC) | *"In general, >N permutations are required to reliably estimate a P-value of 1/N."*; **against its own tail fit**: *"If a good fit is never reached, the GPD cannot be used."*, and *"there is a large variance (or large confidence bounds) on the estimator"* | O1's arithmetic; why a tail model is no cheaper honest route (O3's sibling) |
| B (the authors' own free tool) | Robertson, Liou, Ramdas & Karp, onlineFDR documentation | full text (HTML) | SAFFRON *"controls the FDR for independent p-values, but not in general for positively dependent p-values."*; LORD is *"not guaranteed to control the FDR for positively dependent p-values, even with the default settings"* | O4's online variant |
| A | Besag & Clifford 1991, *Biometrika* 78(2) | abstract-only, NOT USED | — | the estimator is taken from Stoepker & Castro §3.3, second-hand, and stated as such |
| A | Gandy & Hahn 2014 (MMCTest), 2016 (framework), 2017 (QuickMMCTest) | abstract-only, NOT USED | — | — |
| A | Jiang & Salzman 2012, *Biometrika* 99(4) | abstract-only, NOT USED | — | — |
| A | Fan, Hall & Yao 2007, *JASA* 102 | abstract-only, NOT USED | — | — |
| A | Javanmard & Montanari 2018; Ramdas et al. 2018 (SAFFRON) | abstract-only, NOT USED | — | — |

**The source that argues the other way** is Fischer, Barry & Ramdas §2: the Besag & Clifford p saves draws on
nulls only. Sandve et al.'s capped run is the measured case of the same failure, *"missed all significant
results"*. Neither says O2 is invalid. Both say its saving does not reach the looks that matter, and that a cap
below the bar silently empties the control.

### What the full texts change against step 1

* **O2's validity is sourced; its cost bound is not.** Stoepker & Castro give unconditional validity for the
  estimate at termination. Combined with BY's Theorem 1.3 (arbitrary dependence), a vector of valid p-values
  fed to BHY keeps the ruled FDR level. No source measures the draws spent on block-bootstrap nulls of market
  returns. Step 1's M3 (about 42 a null look) is the only figure, and it is our own (D).
* **O2's edge-side cost is confirmed by the source arguing against it**, and is not cured by it. Fischer et al.'s
  anytime-valid p-values stop early on strong evidence too, but only by reading the procedure's threshold. BHY's
  threshold depends on the phase's final m and the whole vector, which exist only at phase end. That route needs
  every look's draw stream to be resumable at phase end, and step 3 must break that before leaning on it.
* **The cap is not a tuning knob.** Sandve et al.'s 10,000 cap lost every discovery. A cap below
  `draws_needed(m_final)` reproduces addendum 627's empty control. Step 1's second O2 break (cap fixed before m is
  known) is therefore the one that decides whether O2 works at all.
* **O3 is not rescued.** Knijnenburg et al.'s own words put a GPD tail at p near 1e-7 outside what a valid p
  can claim. The one paper on normal calibration across many tests (Fan, Hall & Yao) was abstract-only and is
  not used. Step 1's finding stands: the analytic tail's error at the bar is unmeasured, and R4 (c) forbids
  reading that as small.
* **O4's online form breaks on dependence.** SAFFRON and LORD are not guaranteed under positive dependence, and
  the store already simulated LORD on CL-697's worlds and found it dominated (`research/R-CL697-sample-size-and-basket.md`).
  `trend` and `stretch` on one instrument are not even PRDS (look_ledger's docstring). O4 stays broken.

## 3. Step 3 — refine, and the recommendation

### What the refinements had to cure

Step 1 left O2 standing with two named breaks: the edge-side cost was unmeasured, and the cap was fixed before
m was known. Step 2 added a third: Fischer et al.'s point that the saving reaches nulls only, and Sandve et al.'s
measured case that a cap below the bar *"missed all significant results"*. One more break comes from step 1's own
M3: started from draw 1, the sequential p moved the per-look 5% verdict on 3 to 4 looks in 300. That verdict is
the CL-22/76 screen built at 7b1b7ae4. Its fold half, R-CL22-1, is HELD by Hussain until its leak check runs
(addendum 1609). **A refinement that moves the sweep's 5% verdict would move a held thing, so it is out.**

### The edge side, measured

**E1** (derived from data: `research/measure_cl77_edge_side.py`, record `research/R-CL77-1-step3-measure.json`).
The data are the same 60 judged daily cells' real closes and every sweep family whose shape has a declared
statistic. Positions come from the sweep's own `rs.SINGLE` at each family's first grid candidate, on dev rows
only. Each look ran Besag & Clifford with h = 10 to a diagnostic cap of 20,000 draws:

| Shape | looks | mean draws | unstopped at 20,000 (p below about 5e-4) |
|---|---|---|---|
| breakout | 252 | 40.6 | 0 |
| ma_cross | 240 | 43.3 | 0 |
| oscillator_extreme | 180 | 293.6 | 1 |
| calendar | 120 | 754.2 | 3 |
| trend | 186 | 1,214.6 | 7 |
| stretch | 412 | 1,415.3 | 21 |
| **all** | **1,390** | 700.0 (median 21) | **32 (2.3%)** |

The core refused 170 more looks (persistence, or no sample on a side), and each is counted, never given a p.
The first candidate understates the sweep's dev-fitted selection, so 2.3% is a floor on the share of real
looks heading for a small p, not a ceiling. *Reading, not decided here:* `stretch` at 21 of 412 below about
5e-4 is roughly a hundred times the null rate. That is either real reversal edges or a block null that misses
something on that shape. R4 (c) applies: this note measured the count, not its cause.

**Cost, as an upper bound.** Count every unstopped look as running to the projected quarter's full cap,
3,158,338 draws at 166 µs, about 525 s. That gives 2.3% × 15,448 ≈ 355 looks × 525 s ≈ **52 CPU-hours a
quarter, about 34 minutes a day**. O1 would cost 2,250 CPU-hours a quarter.

**E2, a resumed stream equals an uninterrupted one.** Save a `numpy` generator's `bit_generator.state` (175
bytes of JSON) at draw 1,000 and resume it to 3,000. The exceedance count equals a straight 3,000-draw run
(489 and 489).

### The refined options, each broken on the stores

* **O2a, Besag & Clifford from draw 1, cap at the forecast m.** This breaks on the held thing: it replaces the
  999-draw p that the sweep's 5% verdict reads (M3, 3 to 4 flips in 300). Out.
* **O2b, a phase-end top-up that re-reads the cache.** This breaks on the vendor. `adaptive_apex/series/fingerprint.py`
  records it, measured 2026-10-16: *"40 of 74 `.US` pairs fetched on two days differ on their shared history,
  22 by a back-adjustment"*. A stream resumed on restated bytes is a different test, not a continuation. Out.
* **O2c, the recommendation, set out below.** The 999 draws are kept exactly as they run today, the same seeded
  stream is continued sequentially for the phase-end p only, the frame is snapshotted for any look that
  continues, the look is capped at the forecast m, and it is topped up at phase end from the snapshot.
  - *Broken on the 5% verdict:* it cannot move. The first 999 draws, their stream and their `(b+1)/(999+1)`
    p are untouched, so the CL-22/76 screen and the held R-CL22-1 read what they read today, bit for bit.
  - *Broken on validity:* a look whose first 999 draws already hold h = 10 exceedances keeps its fixed p,
    which is valid (Phipson & Smyth). Otherwise the stream continues until the h-th exceedance at draw L,
    reporting h/L, or to the cap, reporting (g+1)/(cap+1). For any t below h/999 (about 0.01), the event
    {p ≤ t} is "fewer than h exceedances in the first ⌈h/t⌉−1 draws". That is exactly plain Besag &
    Clifford's event, whose estimate *"is unconditionally valid"* (Stoepker & Castro §3.3). BHY's bar sits
    below 1e-6, far inside that range. Valid inputs under arbitrary dependence keep BY Theorem 1.3's level.
    This is an argument, not a measurement: the gate must test it.
  - *Broken on the cap:* the cap is `draws_needed(m̂)`, where m̂ is the larger of the last complete phase's m
    and the current phase's pro-rata m, times 1.5. The 1.5 is chosen a priori: Q3 to Q4 grew 1.77× on the
    pro-rata projection, so 1.5 on the larger of the two already covers Q4. **The cap decides nothing.** At
    phase end, every look still unstopped at its cap is resumed from its saved generator state and its
    snapshot to `draws_needed(m_final)`. By E2 that equals Besag & Clifford run straight to the final cap. The
    cap only spreads the compute across the quarter. A top-up that cannot run (a lost snapshot) keeps its
    capped p, counts in m, and is named in the phase control. It is never dropped.
  - *Broken on storage:* the snapshot is the dev frame's returns and positions as float arrays, taken only
    for looks that continue past 999. At about 3,000 bars that is about 48 KB each. 2.3% of 15,448 is about
    17 MB a quarter.
  - *Broken on cost:* each look costs 999 draws as today, plus a continuation only where the first 999 draws
    held fewer than 10 exceedances. The upper bound is the E1 figure above, about 52 CPU-hours a quarter.

### The seven pre-adoption checks, on O2c

| Check | Reading |
|---|---|
| reused holdout | none. The continuation reads the same `DevFrame`, which `dev_frame` builds from dev rows only. CL-1065's held-out wear is untouched: no look reads a held-out bar. |
| hindsight labels | none. The phase-end top-up reads the look's own saved frame and stream, not anything later. |
| small N per cell | the BHY p rests on h = 10 exceedances or the full cap. Its relative error at stopping is about 1/√10. Near the bar a look runs to the cap, where the estimator is Phipson & Smyth's exact one. |
| uncounted trials | none added. The continuation and the top-up are the same look under the same trial id. A failed top-up still counts in m. |
| cost differences | none. This is compute, not trading cost. |
| a settled ruling it re-opens | none. It keeps CL-77 (a)'s full coverage, the per-look calibrated p and BHY at phase end. CL-76's 5% verdict is untouched, and R-CL22-1 stays held. h = 10 has a cited basis (Sandve et al.: *"suggest setting h=10 or 20"*). The ×1.5 headroom decides no verdict. |
| an existing module it duplicates | none. It extends `screen_core.calibrated_p`'s own loop and `shape_hunt`'s draw sizing, and adds no second calibration. |

### The recommendation

**Recommend O2c.** Keep the 999-draw calibrated p and its 5% verdict exactly as built. Continue the same seeded
stream sequentially (Besag & Clifford, h = 10) for the phase-end p only. Cap it at `draws_needed(1.5 × m̂)`,
snapshot the frame of any look that continues, and at phase end resume every capped look to
`draws_needed(m_final)` from its saved state. Feed BHY the continued p, with a failed top-up counted at its
capped p.

The reason in one line: it is the only option that makes the ruled control able to discover anything at the
sweep's real m (O1 needs 24 CPU-hours a day, O5 cuts coverage to 8%). It costs at most about 34 minutes a day,
and it moves nothing that is ruled or held.

What it does NOT settle, stated: the cause of `stretch`'s small-p rate (a reading). Whether the sweep's own
dev-fit selection raises the 2.3% (E1 understates it, so the cost bound is a floor). And BHY's own power at the
real m, which no figure here measures.

## 4. Step 4 — pre-registration

*Committed before any gate or build code is written. The gate, `scripts/mc_cl77_bhy_reach.py`, is committed
ALONE after this section and before any scored run. The build follows the results and is tested for IDENTITY
against the gate's reference implementation on shared seeds.*

**What the gate runs.** O2c's reference implementation is written inside the gate on `screen_core`'s shipped
primitives: `resample_indices` (block null, 20 bars), `direction_statistic` and `on_off`. The control is
`look_ledger.phase_end_control` (BHY at q = 0.05), and the draw sizing is `look_ledger.draws_needed`. The 999-draw
p for each look is ALSO computed by the shipped `screen_core.calibrated_p` on the same seed.

**O2c, as the gate implements it.** Draws 1 to 999 use the seeded stream exactly as `calibrated_p` draws them.
If the exceedances g999 ≥ h = 10, the phase p is (g999 + 1)/1000. Otherwise the same stream continues until the
h-th exceedance at draw L (p = h/L) or the cap N (p = (g + 1)/(N + 1)). A look stopped at its cap saves its
generator state and its frame. At phase end it is resumed to `draws_needed(m_final)` from that state and frame.

**Worlds** (a priori, chosen so a phase's draws fit a gate run):
* a world is one phase of m = 100 looks: 50 `on_off_calibrated` and 50 `direction`;
* each look has n = 500 bars of Student-t(5) returns, sigma 0.01, AR(1) phi = 0.05;
* positions are a Markov on/off chain with mean run 20 bars, taking values +1 and −1;
* 10 looks of the 100 are EDGES, 5 of each statistic. An `on_off` edge adds 0.3 sigma to the return on +1
  bars. A `direction` edge sets the position's sign equal to the next return's sign with probability 0.58;
* the rest are NULL, with positions independent of returns.

**Counts and seeds:** I3 and I4 run 60 worlds per seed (6,000 looks, 600 of them edges). I1 runs 20,000 null
looks. The fixed seed is 20261204 and the fresh seed 20261205.

**Invariants:**
* **I1, validity.** On the 20,000 null looks, the share of O2c phase p ≤ t, at t = 0.01 and t = 0.001.
* **I2, the 5% verdict untouched.** On every I3 look, O2c's first-999 p equals `screen_core.calibrated_p`'s p
  on the same seed, bit for bit.
* **I3, the control.** In each world, BHY over the 100 O2c phase p-values, with the cap at `draws_needed(100)`
  = 10,374, against the ORACLE: a fixed `draws_needed(100)` draws on every look, p = (g+1)/(N+1).
  The readings are FDR (the mean false-discovery proportion over worlds) and power (edges discovered ÷ edges).
* **I4, the top-up.** The same worlds with the cap fixed at an UNDER-forecast, `draws_needed(33)` = 2,698,
  then every capped look resumed to `draws_needed(100)` at phase end. Its discoveries are compared with I3's
  O2c run straight to the full cap.

**Criteria:**
* **C1:** at each t, the I1 share is at most the upper end of the binomial 99% band of t at 20,000 looks.
* **C2:** I2 has 0 mismatches.
* **C3:** I3's O2c FDR is at most 0.05 plus the upper 99% Monte Carlo half-width of the mean FDP, AND either
  the exact two-sided McNemar test on the edge looks discordant between O2c and the oracle gives p > 0.01, or
  O2c discovers at least as many edges.
* **C4:** I4's discovery set equals I3's O2c set in every world: 0 mismatched looks.

GREEN = C1, C2, C3 and C4, on both seeds.

**Plants** (each must turn its own criterion RED, exit 1):
* `--plant-no-continue` stops at 999 draws (today's core), so C3's power must fail.
* `--plant-restated` resumes I4's top-up on a frame whose returns are multiplied by 1.01 and shifted by 1e-5
  (a back-adjustment), so C4 must fail.
* `--plant-from-draw-1` runs Besag & Clifford from draw 1 (O2a), so C2 must fail.

**Deciding inputs:** null_looks_I1, edge_looks_I3
Each is counted from the worlds as generated, before any p is scored, and handed to
`prereg_feasibility.require_inputs` as a `times_entry`. The floor is 1. No higher minimum is declared.

**Prediction, written now:**
* C1 holds. O2c's phase p is Besag & Clifford's below 0.01 and fixed-n above it.
* C2 holds by construction.
* C3 holds, with O2c's power equal to the oracle's to within a few edges. An edge's p near the bar runs to the
  cap, where O2c's estimator is the oracle's.
* C4 holds exactly (E2).
* A wrong prediction is recorded as the finding. The criteria are not changed to meet it.

### 4.1 The amendment to C4, committed before the gate: C4 reads each topped-up p

*Committed before the gate. No run of record exists. The section above (a0d6fa32) stands as written, and this
section supersedes its C4 only.*

**Why.** The gate was written and smoke-run under `--quick`, which is never a verdict of record (4 worlds, 600
I1 looks). `--plant-restated` did NOT go RED: 25 looks were capped and topped up on the back-adjusted frame,
and 0 discovery sets moved. The cause, read from the arithmetic: a frame multiplied by 1.01 and shifted by 1e-5
moves `on_off`'s null draws by 1% and the shift cancels between the two sides; `direction` changes the sign of
only the returns within 1e-5 of zero. Each topped-up p moves a little, and at m = 100 no little move crosses the
BHY line. **A criterion that compares discovery sets cannot see a top-up that ran on the wrong bytes until the
error is large.** The mechanism's claim is stronger: E2 says a resumed stream EQUALS an uninterrupted one. So
the check is tightened to that claim. It is not loosened.

**C4, amended:** in every world,
* every look capped at the under-forecast cap and topped up at phase end has a phase p EQUAL, bit for bit, to
  the same look's O2c p run straight to the full cap; AND
* the discovery sets are equal, as before.

The count read is `mismatched_p` (the first part) beside `mismatched_looks` (the second). Nothing else
changes: worlds, counts, seeds, C1 to C3, the other two plants, the deciding inputs and the prediction.

**Prediction for C4, written now:** 0 mismatched p unplanted. `--plant-restated` gives a positive count of
mismatched p and turns C4 RED.

*Dated note, 2026-12-04, after the results (A8):* `tools/ask_readiness.py` reads this subsection as the pre-registration, so the gate and the deciding inputs that a0d6fa32 registered are restated here. No content changes. The gate this amendment governs is scripts/mc_cl77_bhy_reach.py.

**Deciding inputs:** null_looks_I1, edge_looks_I3

## 6. Step 4 — results, against the pre-registration a0d6fa32 (C4 amended a5079526)

*Gate `scripts/mc_cl77_bhy_reach.py` at 11353cf7, committed alone after both pre-registration commits and not
edited since. Record of the fixed seed: `artifacts/mc_cl77_bhy_reach.json`. Feasibility was read before scoring
on every run: null_looks_I1 20,000 and edge_looks_I3 600, each at or above its floor of 1.*

**Verdict: GREEN on both seeds. All three plants turned their own criterion RED (exit 1).**

| Run | C1 share p ≤ 0.01 / ≤ 0.001 (99% upper band 0.01185 / 0.0016) | C2 mismatches | C3 FDR O2c (oracle), half-width | C3 power O2c / oracle, McNemar | C4 mismatched p / looks (capped looks) | verdict |
|---|---|---|---|---|---|---|
| fixed 20261204 | 0.0091 / 0.0006 | 0 of 6,000 | 0.0052 (0.0052), 0.0093 | 0.470 / 0.470, discordant 0-0 | 0 / 0 (450) | **GREEN** |
| fresh 20261205 | 0.00975 / 0.00085 | 0 of 6,000 | 0.0111 (0.0111), 0.0146 | 0.488 / 0.488, discordant 0-0 | 0 / 0 (459) | **GREEN** |
| `--plant-no-continue` | 0.0091 / 0.00105 | 0 | 0.0 (0.0052) | **0.000** / 0.470, discordant 0-282, p 2.6e-85 | 0 / **284** | **RED** (C3, C4) |
| `--plant-restated` | 0.0091 / 0.0006 | 0 | as fixed | as fixed | **82 / 7** | **RED** (C4) |
| `--plant-from-draw-1` | 0.0091 / 0.0006 | **5,995 of 6,000** | as fixed | as fixed | 0 / 0 | **RED** (C2) |

**Against the prediction.** Every prediction held:
* C1 held. O2c's phase p sat inside the band at both levels on both seeds.
* C2 held by construction: the first 999 draws equal the shipped `screen_core.calibrated_p` on all 6,000 looks
  per seed.
* C3 held. O2c's power equals the oracle's EXACTLY on both seeds, because every edge near the bar runs to the
  cap, where the two estimators are one.
* C4 held at 0 mismatched p.

The no-continue plant shows the defect this note exists to cure, at the gate's own scale: stopping at 999 draws
discovers **nothing** (power 0.000 against 0.470), the addendum 627 reading reproduced. The restated plant was
caught by the amended C4 at 82 mismatched p. At full scale it also moved 7 discovery sets, which the original
C4 would have seen here but did not see in the 4-world smoke run that prompted the amendment.

**What the gate does NOT show, stated.**
* m = 100, not the sweep's 15,448. The gate shows O2c is valid and loses no power against an exact oracle **at
  the same cap**. It does not measure BHY's power at the real m, which falls with m: the bar is 3.2e-7 there
  against 9.6e-5 here. That is BHY's own price, ruled, and not O2c's.
* The worlds are synthetic (Student-t, AR(1) 0.05, block null). The real-close legs are step 1's M3 and step 3's
  E1, both D.
* Compute at the real m stays the step 3 bound (about 52 CPU-hours a quarter, an upper bound from E1), not a
  gate figure.

**Recommendation stands: O2c, to be built PROVISIONAL.** The build is tested for identity against this gate's
`o2c_live` and `top_up` on shared seeds, as the pre-registration requires.

## 7. The build, PROVISIONAL (fda7206a, ledger addendum 1631)

*Dated addition, 2026-12-04 (A8), after the results; nothing above changes.* O2c is built in `screen_core.continued_p` / `top_up`, `look_ledger.continuation_cap` and `shape_hunt` (`run_phase(continuation=True)`, `close_phase` top-up), tested for identity against this gate's `o2c_live` and `top_up` on shared seeds.

**Simulation leg:** scripts/mc_cl77_bhy_reach.py

**Agreement:** the three legs agree on O2c: the code (the 999-draw core, and the O1 sizing that refuses as COMPUTE-BOUND), the vault (CL-77 (a), full coverage with BHY at phase end) and the research (Besag & Clifford, Sandve et al., Phipson & Smyth). They disagree on one point: `shape_hunt.MAX_DRAWS_PER_LOOK` assumes every look runs the full draws, which under the continuation is no longer the cost, so it now guards only the fixed-draws path.
