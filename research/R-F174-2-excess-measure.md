# R-F174-2 (2026-11-30) — measuring a timing strategy's excess over an exposure-matched holding, at our window lengths

*2026-11-30, session A15, worktree wt-A15. Cluster `F174-SWING-OVERLAY-SIZING`, row CL-695. This is the second note,
routed by amos-assistant: "(b) first. Write the new measuring note on F174 ... with a fresh pre-registration for excess
over the exposure-matched holding. Hold the overlay half (a) and ask both together once the measuring half reads."*

*The first note, `research/R-F174-swing-overlay-sizing.md` (results 0628f5bc, RED), is cited and not repeated. Its
overlay half stands on C2 and C5. Its measuring half, G2, the daily capture spread with a circular-shift null, was
withdrawn on C3 (type I 0.14-0.15 at T 60) and C4 (power 0.24-0.27 at T 750). Its 5.3 points here: in the same
worlds, the excess over the exposure-matched holding separated the planted edge, +7% a year against -1.5% to -2.8%.*

**Four-step: step 1 of 4**

## 1. Step 1 — each option broken alone on our stores

### 1.1 The statistic, and what already exists

The statistic is x_d = r_strategy,d − ē × r_instrument,d, where ē is the strategy's own mean exposure in the window.
The test reads its mean, one-sided: does the strategy beat holding its instrument at its own average exposure?

What exists (`tools/capability_inventory.py --check hac` matches `adaptive_apex/research/screen_core.py`):
- `hac_t_mean`, the Newey-West Bartlett t of a mean.
- Two declared bandwidth rules: the textbook `floor(4 (n/100)^(2/9))` and LLSW's `1.3 sqrt(n)`.
- The module's own principle: it reads a look's p from *"the statistic's own simulated distribution under a null
  fitted to that cell's own dev returns"*, never from an asymptotic critical value.

Nothing in the estate computes an exposure-matched excess. The checks `exposure_matched`, `random_timing` and
`bootstrap_null` match nothing. This note reuses `hac_t_mean` and builds no second HAC.

| Grade | Source | What it says | Depth |
|---|---|---|---|
| A | Lazarus, Lewis, Stock & Watson (2018), "HAR Inference: Recommendations for Practice", JBES 36(4) | *"If Newey-West tests are used, we recommend the truncation parameter rule S = 1.3T^(1/2) and (nonstandard) fixed-b critical values."* and the textbook rule's size distortions *"range from 0.04 to 0.14, with a mean of 0.077"* | quoted as carried in `screen_core.py`'s docstring; re-fetched in step 2 |

### 1.2 The options

| Option | The null |
|---|---|
| E1 | HAC t on x, textbook bandwidth, normal p (one-sided) |
| E2 | HAC t on x, LLSW bandwidth 1.3√T, normal p. The module has no fixed-b critical values |
| E3 | A model-based null: 199 random timers, Markov chains with the strategy's own time in market and mean spell, run on the SAME instrument returns. p = (1 + #null ≥ observed) / 200. The null is gross of cost and the observed figure is net, so E3 is conservative against the strategy |
| E4 | A circular shift of the exposure. Broken by citation: the first note's C3 measured type I 0.14-0.15 at T 60 |

### 1.3 Measured on this tree's live stores (2026-11-30)

`py -3.14 research/measure_f174_2_excess.py --out artifacts/f174_swing_overlay/excess_step1.json`, seed 1742, K 199.
Same inputs and the same exclusion as the first note (S-BG-7900 VOID). S-BG-10696 and S-BG-15164 never held a
position. 11 strategies, 26 to 67 days each.

| Strategy | n | Time in market | Spell (days) | Excess, annualised | E1 p | E2 p | E3 p |
|---|---|---|---|---|---|---|---|
| S-BG-0238 | 56 | 0.52 | 14.5 | +17.2% | 0.427 | 0.406 | 0.500 |
| S-BG-0239 | 56 | 0.95 | 17.7 | -41.1% | 0.742 | 0.753 | 0.780 |
| S-BG-10385 | 45 | 0.24 | 11.0 | +16.0% | 0.420 | 0.390 | 0.350 |
| S-BG-10924 | 48 | 0.42 | 10.0 | -48.4% | 0.663 | 0.682 | 0.725 |
| S-BG-11265 | 47 | 0.68 | 32.0 | +7.2% | 0.452 | 0.449 | 0.360 |
| S-BG-12567 | 48 | 0.98 | 47.0 | -1.3% | 0.834 | 0.896 | 0.665 |
| S-BG-14325 | 45 | 0.47 | 7.0 | +54.1% | 0.075 | 0.097 | 0.070 |
| S-BG-7669 | 66 | 0.53 | 17.5 | +1.2% | 0.441 | 0.424 | 0.315 |
| S-BG-7685 | 67 | 0.10 | 3.5 | +15.9% | 0.121 | 0.098 | **0.010** |
| S-BG-7903 | 26 | 0.54 | 14.0 | +3.9% | 0.430 | 0.441 | 0.290 |
| S-BG-8878 | 53 | 0.47 | 25.0 | -5.6% | 0.563 | 0.565 | 0.660 |

These are derived from data. Below 0.05: E1 0, E2 0, E3 1. Below 0.10: E1 1, E2 2, E3 2. The mean of E1's p minus
E3's p is +0.040.

### 1.4 Each option broken

- **E1, the textbook HAC.**
  - Its size is distorted at small T by LLSW's own measure (mean 0.077 at 5%).
  - On our stores it is the most conservative of the three and finds nothing.
  - Not broken on the stores, but its size at T = 45-67 is unknown. The gate measures it.
- **E2, the LLSW bandwidth with normal p.**
  - LLSW pair the bandwidth with fixed-b critical values. Using normal ones is half of their rule, so its size at
    small T is also unknown.
  - It agrees with E1 to within 0.04 on every strategy.
- **E3, the Markov-timer null.**
  - **It DISAGREES with E1 and E2 on S-BG-7685 (0.010 against 0.121 and 0.098).**
  - That strategy is in the market 10% of the time, in spells of 3.5 days.
  - Two readings separate here:
    - (i) E3 sees a short-hold edge that the HAC variance, dominated by the 90% of days at zero, dilutes;
    - (ii) E3 is LIBERAL because the true no-edge timer is not Markov. A real rule's holds are not geometric: they
      are often near-fixed lengths, set by exit rules.
  - The gate must plant a no-edge timer that is NOT Markov (fixed-length holds) and read E3's type I there. **This is
    the load-bearing break of this step.**
  - E3 also assumes the exposure is independent of returns under the null. That is the null itself, so it is not a
    defect.
- **E4:** broken, by citation.
- **Uncounted trials:**
  - 11 strategies at 0.05 expect 0.55 false hits. One E3 hit is consistent with chance. No single strategy is called
    skilled on this table.
  - A reading across many strategies needs the family control the estate already has, the BHY of
    `batch_control.py` and `look_ledger.py`. That is a step-3 question.
- **Small N:** 26 to 67 days. The power at these lengths is the gate's to measure, and step 3 must not assume it.

## 2. Step 2 — sources fetched and quoted from full text

*2026-11-30, session A15.* Each source is marked with how it was read: fetched this run, or carried from our own
store. A source read only as an abstract or a snippet is listed at the end, and each line says NOT USED.

### 2.1 Sullivan, Timmermann & White, "Data-Snooping, Technical Trading Rule Performance, and the Bootstrap" — grade A (J. Finance 54, 1999), DISSENT

Read: the LSE discussion paper dp303 (October 1998, "Journal of Finance, Forthcoming"),
https://researchonline.lse.ac.uk/id/eprint/119144/1/dp303.pdf. Fetched this run, with the PDF text extracted locally
(pypdf).

> "They go on to evaluate their results by fitting several models to the raw data and resampling the residuals to create numerous bootstrap samples." (p.1, on Brock, Lakonishok & LeBaron 1992)

> "If enough trading rules are considered over time, some rules are bound by pure luck, even in a very large sample, to produce superior performance even if they do not genuinely possess predictive power over asset returns." (p.2)

> "the probability that the best-performing trading rule did not outperform the benchmark during this period is nearly 12 percent, suggesting that, at conventional levels of significance, there is scant evidence that technical trading rules were of any economic value during the period 1987–1996." (p.3)

**Bearing:**
- **For E3's form.** BLL's model-based null, which fits a model and resamples it, is the precedent for E3's
  fitted-timer null, and STW accept it as a way to test one rule.
- **The dissent.** One rule's p is not the reading across many. Across our paper strategies a per-strategy p must go
  through the family control. One strategy at p < 0.05 out of 11 (1.4) is what STW call luck.
- **Scope:** the DJIA, daily, 100 years, rules against a benchmark. It does not cover single instruments at 60 days.

### 2.2 Lazarus, Lewis, Stock & Watson (2018), "HAR Inference: Recommendations for Practice", JBES 36(4) — grade A

Read: NOT fetched this run. The UCL PDF could not be read as text and Harvard refused the fetch (HTTP 403). The
quotes are carried from our own store, `research/R-CL22-76-screen-core.md` lines 85-124, where they were *"Read from
source (PDF text extracted locally)"* by an earlier session.

> "If Newey-West tests are used, we recommend the truncation parameter rule S = 1.3T^(1/2) and (nonstandard) fixed-b critical values."

> "In the 23 regressions with empirical errors and the unrestricted NW estimator using the textbook rule, the 95th percentile of size distortions ranges from 0.04 to 0.14, with a mean of 0.077."

> "The textbook rule represents an extreme case of low power loss but high size distortion." (the contrary case, in the same paper)

**Bearing:**
- E1, the textbook rule, is expected to over-reject. E2 uses LLSW's bandwidth without their fixed-b critical values,
  so its size is unknown.
- Neither has a published size figure at T = 60. The gate has to measure them.

### 2.3 Belotti, Casini, Catania, Grassi & Perron (2021), arXiv:2103.00060 — not graded A or B (a preprint, peer review not established, sells nothing)

Read: https://arxiv.org/html/2103.00060v1, HTML full text, fetched this run.

> "test statistics normalized by classical HAC estimators may exhibit size distortions and substantial power losses" (§1)

**Bearing:** it agrees in direction with 2.2. It gives Newey-West's empirical size above nominal at T = 200 and 400 on
AR(1) errors. The figure came from the fetcher's transcription of a table, so it is NOT USED as a number. Nothing in it
covers T below 200.

### 2.4 NOT USED (each line, abstract or snippet only, or not reached)

- Brock, Lakonishok & LeBaron (1992), J. Finance 47(5): search snippets only; 2.1 carries its method second-hand. NOT USED.
- Newey & West (1987), Andrews (1991) and Kiefer, Vogelsang & Bunzel (2000): abstract or catalogue only. NOT USED.
- White (2000), "A Reality Check for Data Snooping": not fetched this run. NOT USED.
- Casini, arXiv:2111.14590 (fixed-b "can be conservative"): abstract only. NOT USED.
- FEDS 1997-06, random-timing bootstrap: the PDF could not be read as text. NOT USED.
- Metcalfe, arXiv:1712.05031: fetched, but it does not test against exposure-matched random timers. NOT USED.
- Alpha Architect (2019), Hambuckers & Heuchenne (2016), Park & Irwin (2004): snippets only. NOT USED.
- 2.3's table figures (Newey-West size 0.101 and 0.086): transcribed, not checked. NOT USED.

### 2.5 What step 2 changes

- **No source gives the size of any of E1, E2 or E3 at T = 45-67.** Only the gate can.
- **E3's form has a precedent:** BLL's model-based bootstrap, as described in 2.1.
- **The family view is required.** Across strategies, a per-strategy p is read through the family control, never
  alone (2.1). Step 3 must name where that control lives.
- **E1 is expected to over-reject at small T** (2.2, and 2.3 in direction).

## 3. Step 3 — options refined, and the recommendation

*2026-11-30, session A15. Built on step 1 (ad02e38e) and step 2 (da6b37d5).*

### 3.1 A break found while refining, measured: E3 at K 199 can never pass the family control

The family control across strategies is the estate's BHY step-up: `adaptive_apex/research/look_ledger.py`
`step_up`, `harmonic`, `PHASE_FDR_LEVEL` (0.05). It is needed because 2.1 says a per-strategy p is not read alone.

Its own helper says how many draws a simulated p needs before it can pass. Measured this session:

| m | `draws_needed(m)` | `calibration_can_reach(m, 199)` |
|---|---|---|
| 11 | 664 | False |
| 14 | 910 | — |

E3 as measured in step 1 (K 199, smallest p 0.005) **can never reach a BHY pass across 11 strategies**. Refined:
**E3 runs K = 999** (smallest p 0.001). That covers m up to 14, today's paper count. The draws needed grow with m,
so a reading over more strategies takes `draws_needed(m)` from the helper, never a literal. E1 and E2 give
continuous p-values and are not limited this way.

### 3.2 The options refined, each against its break

| Option | Refined form | What still breaks it | Verdict |
|---|---|---|---|
| E1 | HAC, textbook bandwidth, normal p | over-rejects at small T (2.2: mean 0.077 even at large T); no size known at T 45-67 | survives only if the gate measures its size at or below 0.072 |
| E2 | HAC, LLSW bandwidth, normal p | half of LLSW's rule (no fixed-b critical values); no size known at small T | same |
| E3 | Markov-timer null fitted to the strategy's own time in market and spell, K 999, gross null against net observed | **liberal if the true no-edge timer is not Markov** (1.4, S-BG-7685) | survives only if its type I holds on a planted NON-Markov no-edge timer as well |
| E4 | circular shift | the first note's C3 (0.14-0.15 at T 60) | dropped |

### 3.3 What the mechanism does that the check does not require (R3)

The check asks whether a statistic tells an edge from an exposure cut. Beyond that, the mechanism:
- reads every paper leg and every judged replay, and keeps reading them as the record grows;
- builds its null from the strategy's OWN exposure profile, its time in market and spell, so a timer that holds 10%
  of the time in short spells is compared with timers like itself, not with a coin;
- routes every per-strategy p through the existing BHY family control (`look_ledger.step_up`), with its draw count
  taken from `draws_needed(m)`, so a reading over many strategies cannot call luck skill (2.1);
- states its power at the strategy's own window length (from the gate), so a 60-day record reads "cannot tell" and
  never "no edge".

It stays a READING. A gate on it would be a new number in a decision path, and that is Hussain's.

### 3.4 Recommendation, with its reason

**Recommended: E3, the Markov-timer null at K 999, read through the BHY family control. E2 is the fallback if E3
fails its robustness criterion.**

**The reason:**
- E3 is the estate's own declared principle, *"a null fitted to that cell's own"* data (`screen_core.py`), with a
  published precedent: BLL's model-based bootstrap (2.1).
- E1 and E2 depend on asymptotic critical values, and the literature says those over-reject at small T (2.2).
- E3's one known risk, a non-Markov no-edge timer, is planted in the gate, so the recommendation stands or falls on it.

**This half is joined to the overlay half (the first note: do not adopt the core-plus-overlay form) in ONE ask,
R-CL695-1, once step 4 reads**, as amos-assistant routed.

**Prediction, stated before the gate exists:**
- E3's type I holds (at most 0.072) on the Markov no-edge timer at every T, and is somewhat liberal (up to about
  0.10) on the fixed-hold no-edge timer at T 60.
- E1 over-rejects at T 60.
- The power of every option at T 60 is below 0.4.

## 4. Step 4 — pre-registration

*2026-11-30, session A15.* This section is committed BEFORE the gate script `scripts/mc_f174_excess_null.py` exists.
Every number the gate uses is set here with its basis (R1). Each criterion says what a miss means.

**What the gate tests:**
- whether E3, the recommendation, holds its type I on no-edge timers, including two that are NOT Markov;
- whether E3 finds a planted edge in three years;
- whether E2, the fallback, holds its type I.

**What it does not test:** whether any live strategy has an edge.

### 4.1 The world and the timers

| Figure | Value | Basis |
|---|---|---|
| Instrument | the first note's world: two-state Markov regime, P(stay) 0.975, mu ±0.002, sd 0.02, daily | carried from the first note's pre-registration fc14dec3, a priori there |
| Timer N1, no edge, Markov | exposure a Markov chain, time in market 0.45, mean spell 10, independent of the regime | E3's exact null; 0.45 is derived from data (first note 1.5) |
| Timer N2, no edge, fixed holds | holds of exactly 20 days, gaps geometric with mean 24 days (time in market about 0.45), independent of the regime | chosen a priori: a rule whose exits are set by a time stop, so the spells are not geometric |
| Timer N3, no edge, sparse short holds | holds of exactly 4 days, gaps geometric with mean 36 days (time in market about 0.10), independent of the regime | derived from data: the shape of S-BG-7685 (time in market 0.10, spell 3.5; 1.3) |
| Timer EDGE | held = (regime is bull) XOR noise, noise a Markov chain with P(1) 0.30 and spell 10 | carried from fc14dec3: accuracy 0.70 |
| Timer EDGE-weak (reported only) | the same with noise P(1) 0.40 | chosen a priori: accuracy 0.60 |
| Cost | 10 bps per side on every change of exposure; the observed strategy is net of it, and the E3 null is gross | carried from fc14dec3; the conservative pairing recommended in 1.2 |
| Statistic | x_d = r_d − ē × r_instrument,d, its mean, one-sided | 1.1 |
| E1 / E2 | `screen_core.hac_t_mean`, the textbook and LLSW rules, normal p | 1.2 |
| E3 | K = 999 Markov timers fitted to the window's own time in market and mean held spell, run on the same returns; p = (1 + #null ≥ observed) / 1000 | 3.1 |
| Windows | T = 60, 250, 750 | carried from fc14dec3 |
| Worlds | 400 per timer and window | a priori; the Monte-Carlo SE on a 0.05 rate is 0.011 |
| Level | alpha 0.05, one-sided | a priori |
| Seeds | fixed 17421 and 174212; fresh 202611302, run once after both fixed seeds pass | a priori |

A window with no held day is not testable. It is counted as a non-rejection and reported.

### 4.2 The criteria (every fixed seed must meet every one)

| # | Criterion | Threshold | What a miss means |
|---|---|---|---|
| C1 | E3's type I on N1 at T 60, 250 and 750 | at most 0.072 each | E3 fails on its own exact null: unsound, and the recommendation is withdrawn |
| C2 | E3's type I on N2 and N3 at T 60 and 750 | at most 0.072 each | E3 is liberal for a non-Markov no-edge timer: E3 is withdrawn, and the fallback is judged by C4 |
| C3 | E3's power on EDGE at T 750 | at least 0.80 | E3 cannot show a real edge in three years: the recommendation is withdrawn |
| C4 | E2's type I on N1, N2 and N3 at T 60 and 750 | at most 0.072 each | the fallback is not admissible. If C2 also missed, neither option stands and the whole measuring recommendation is withdrawn |

**The decision rule, stated now:**
- C1, C2 and C3 pass: **E3 stands**.
- C1 and C3 pass but C2 misses: **E2 stands if C4 passes and its power on EDGE at T 750 is at least 0.80** (reported
  under C4's row). Otherwise nothing stands.
- C1 or C3 misses: **nothing stands**.

**Reported, and read for nothing:**
- E1's type I on all three no-edge timers.
- Every option's power on EDGE and EDGE-weak at T 60, 250 and 750. The prediction is below 0.4 at T 60.
- The count of untestable windows.

**If the rule says nothing stands on a fixed seed, the recommendation is withdrawn.** Nothing here is changed after the
gate runs (R3).

**Limits declared now:**
- Gaussian returns.
- Planted timers, not rules run on prices.
- One instrument; the family control is not simulated. Its draw-count need is settled analytically in 3.1.
- E3 fits a Markov chain. A real timer of some other shape outside N2 and N3 is not covered.

## 5. Step 4 — results, against the pre-registration 96aefe6a

*2026-11-30, session A15.* The gate is `scripts/mc_f174_excess_null.py`, committed alone at a90d6491 after
96aefe6a and not edited since. Before that commit it had one mechanics dry run: an unregistered seed (1), 4 worlds,
written to the scratchpad. Records: `artifacts/f174_swing_overlay/excess_gate_seed17421.json` and
`excess_gate_seed174212.json`. The fresh seed was **not run**, because neither fixed seed stood.

### 5.1 The criteria

| # | Seed 17421 | Seed 174212 | Verdict |
|---|---|---|---|
| C1 E3 type I, N1, T 60/250/750 (at most 0.072) | 0.0425 / 0.040 / 0.0425 | 0.040 / 0.040 / 0.025 | pass |
| C2 E3 type I, N2 and N3, T 60 and 750 (at most 0.072) | N2 0.0425, 0.0375; N3 0.035, 0.035 | N2 0.040, 0.0425; N3 0.0325, 0.030 | pass |
| C3 E3 power, EDGE, T 750 (at least 0.80) | **0.19** | **0.2625** | **MISS** |
| C4 E2 type I, N1-N3, T 60 and 750 (at most 0.072) | **0.075** (N2, T 60), the rest at most 0.055 | at most 0.0675 | MISS / pass |

**VERDICT by the registered rule: NOTHING STANDS on either seed.** C3 misses, and the rule says *"C1 or C3 misses:
nothing stands"*. **The measuring recommendation (E3) is withdrawn as registered.**

**Disclosed and read for nothing:**
- **Untestable windows** (no held day, counted as non-rejections by the pre-registration): N2 at T 60, 85 and 112 of
  400; N3 at T 60, 144 and 137.
- On testable windows only, E3's type I at T 60 is about 0.054 (N2) and 0.055 (N3) on seed 17421, still under 0.072.
  This arithmetic is derived from the record.

**Reported:**
- E1's type I at most 0.0525 everywhere. The prediction that "E1 over-rejects at T 60" is refuted.
- **Power on EDGE**: about 0.07-0.12 at T 60 for every option, 0.13-0.17 at T 250 and 0.19-0.29 at T 750. On
  EDGE-weak it sits at about the level of the test (0.03-0.11).
- The prediction "below 0.4 at T 60" holds.
- The prediction "E3 somewhat liberal on fixed holds" is refuted: E3 is at or under nominal on N2 and N3.

### 5.2 What the result means

- **E3's null is SOUND.** It holds its type I on its own null and on both non-Markov no-edge timers, at every
  window. Step 1's worry that S-BG-7685's 0.010 might be an artefact of a non-geometric hold is answered on N3, which
  copies that shape, at 0.030-0.035.
- **No option has power, and that is a limit of information, not of the test.** All three options sit within 0.03
  of each other at every window.
- Approximate arithmetic, derived and a priori:
  - the EDGE timer's excess is about +7% a year (the first note's 5.2);
  - the daily sd of x is about 0.5 × 0.02, so about 16% a year;
  - the excess's Sharpe is therefore about 0.45, and t after three years is about 0.45 × √3 ≈ 0.78;
  - one-sided power at 5% is Φ(0.78 − 1.645) ≈ 0.19, which is what the gate measured;
  - 80% power would need about (2.49 / 0.45)² ≈ 31 years.
- **C3's 0.80 was unattainable for this planted edge by any test.** That is recorded, not amended (R3): the criterion
  stands as registered, and the miss is the finding.
- **What this says about CL-695:**
  - A timing edge as strong as a 0.70-accurate regime call cannot be told from an exposure cut on one strategy's
    record in 60 days, or in three years.
  - The paper record cannot answer CL-695's question for any single strategy, and neither can a better statistic.
  - What can answer it: pooling across strategies (power grows with the count, under the BHY control of 3.1), or
    the long replay history the creation loop already judges, not the paper window.

### 5.3 What goes to Hussain (amos-assistant's to route, as one ask with the first note)

- **The overlay half** (first note, C2 and C5 pass): do not adopt the core-plus-overlay form. It cannot add excess
  without an edge, and it keeps only (1 − w_c) of an edge.
- **The measuring half:** no per-strategy reading is recommended, because nothing stood.
  - The positive finding is E3's sound null and the information limit.
  - A pooled reading across strategies is the next design. It would be a new note with its own four steps, not
    built here.
- **CL-695's diagnosis**, "an exposure cut, not yet an edge", **cannot be supported or refuted** by any
  per-strategy statistic on the paper record. That itself is the answer to the row's question.
- No recommendation stands on the measuring half, so the joint ask is the assistant's to frame or hold.

**Agreement:**
- The gate and the arithmetic agree on the information limit: measured power 0.19-0.26 against about 0.19 derived.
- The literature agrees that single-rule significance is weak, and STW put the best rule out of sample at p ≈ 0.12.
- Step 3 DISAGREED: it expected E3 to clear power at three years. The reason is the error corrected in the first
  note's dated correction. A mean across 400 worlds is not the power of a test inside one world.

RULINGS: none asked. R-CL695-1 is the assistant's to frame. Nothing stands on the measuring half.
