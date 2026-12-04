# R-CL695-3 (2026-12-04): does a strategy catch more of the rises than of the falls? Answered on the point-in-time replays

Session A15, worktree wt-A15, F174-SWING-OVERLAY-SIZING / CL-695. This is a four-step note.

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Why this note exists.** Hussain ruled R-CL695-1 in ledger addendum 1609, item 5: *"dont adopt it, so your recommendation basically"*, then *"that is clear yes and thats why we created point in time(relay testing to answer questions like these and test tests like these)"*. The question is now answered on the long history through point-in-time replay, in a new four-step note: *"the up-share against the down-share, with held-out and multiple-testing corrections, pooled across strategies where single ones fall short. This replaces the note's ask (c)."* The earlier notes are `research/R-F174-swing-overlay-sizing.md` and `research/R-F174-2-excess-measure.md`. Their findings are carried here by section, not repeated.

**The statistic.** This is the shape CL-695 read on the paper record, made exact. For a long/flat position p (0 to 1) and the instrument's bar returns r, over one window:

- U = sum(p r : r > 0) / sum(r : r > 0), the share of the rises caught;
- D = sum(p r : r < 0) / sum(r : r < 0), the share of the falls taken;
- S = U - D.

An exposure cut with no timing has E[U] = E[D] = its mean exposure, so S = 0. Timing skill is S > 0. CL-695's own shape on paper was 0.55 and 0.55 (R-F174 section 1.5), on 45-67 days, which cannot tell the two apart.

## 1. Step 1: each option broken alone, on our stores

### 1.1 What exists (S3), and the stores read first (R4's first routing step)

- `adaptive_apex/research/pit_replay.py` (CL-57/58/59, CL-721) is the point-in-time replay. The creation judge runs the SHIPPED paper engine over each judged cell's held-out window in the same act as it reads the holdout. It records one row per look in `data/trials/pit_replays.jsonl`, labelled `ADMISSIBLE` (the window was reserved before the family's first look) or `WINDOW-CONTAMINATED`. The candidate basis is always `pre-registered`; `full-series` is refused.
- `pit_replay.timing_skill` already reports Masters' signal permutation p on the replayed positions, record-only. Every one of the 244 rows has `timing: null`, so no p has ever been recorded.
- `pit_replay.judged_positions` rebuilds a judged object's position at every bar: the station's p-bar, or the point's 0/1 walk.
- `capability_inventory.py --check up_capture`: no module. `--check capture` returns only fill capture (`connectors/fill_capture.py`). No module computes the up-share against the down-share.

**Measured on this tree's live stores, 2026-12-04** (derived from data). `research/measure_cl695_pit_capture.py`, read-only:

- It reads each series through the cache door, `market_data.get_bars` (the only sanctioned reader, POINTERS.md 2026-10-22), with every vendor fetch patched to raise.
- It rebuilds positions with `judged_positions` from each row's own candidate.
- It measures U, D and S over the row's window only.
- Null: 999 circular shifts of the window's position path (seed 695 with the strategy id's crc32), which keeps exposure and the path's autocorrelation.
- It also reports a Henriksson-Merton gamma with a Newey-West t.

Inputs: `data/trials/pit_replays.jsonl` (244 rows, replay_on 2026-11-18 to 2026-12-04), `data/trials/kc4_pool.jsonl` (`instrument_bar_size`), `data/cache/`.

**Reconstruction fidelity.**
- 243 of 244 measured. One, S-BG-30939, was not served from the cache, and it was not fetched.
- The rebuilt window's bar count equals the recorded `window_bars` on all 243.
- The rebuilt position changes equal the engine's recorded `paper_trades` on 124 rows and fall within ±1 on 218. The ±1 is the opening or closing trade at the window's edge. 9 rows are off by 2 or more, and 3 by 72-200: averaged-engine rebalances that a 0/1 count does not see.
- **Repeat runs.**
  - The figures above are from the door-read run, which is the version committed here.
  - An earlier run of the same script read a scratch copy of the cache, and a second copy-read run reproduced it exactly (S identical on 244 of 244).
  - The door run agrees with the copy runs on 242 of 244 rows (S, p and state).
  - The two that differ are both WINDOW-CONTAMINATED rsi_reversion stations on 1h bars: S-BG-29955 (PPLT.US, copy -0.0370 against door +0.0253) and S-BG-30087 (KLAC.US, +0.0283 against -0.0039).
  - Both cache files' bytes are unchanged since 12:13Z and 12:19Z.
  - Read through the door again in two separate processes, S-BG-29955 gives +0.0253 every time, and the series the door serves from the live cache and from the copy are identical, bar for bar, today.
  - **The cause is NOT established.** The hypothesis: a publish was still pending when the copy was taken at 14:44Z. The pending pair was copied, and the copy's first read was served the other vintage.
  - The ADMISSIBLE set is unaffected (115 of 115 identical). The contaminated means move by +0.0003.

**The book, measured.** Lag 2 is the paper engine's convention (decide at t-1, fill at t's close). Lag 1 is the judge's same-bar convention. 16 rows never held a position (volume_spike 9, lead_lag 7), so their S is 0 by construction and they are left out.

| Set | n | mean exposure | mean U | mean D | mean S | t (rules independent) | t (per instrument) | S > 0 |
|---|---|---|---|---|---|---|---|---|
| ADMISSIBLE, lag 2 | 115 (86 instruments) | 0.279 | 0.290 | 0.283 | +0.0065 | 2.02 | 1.59 | 66 |
| ADMISSIBLE, lag 1 | 115 | 0.279 | 0.289 | 0.285 | +0.0039 | 1.15 | 0.77 | 69 |
| WINDOW-CONTAMINATED, lag 2 | 112 (92 instruments) | 0.368 | 0.380 | 0.367 | +0.0132 | 3.27 | 3.92 | 71 |
| WINDOW-CONTAMINATED, lag 1 | 112 | 0.368 | 0.380 | 0.369 | +0.0115 | 2.92 | 3.42 | 75 |

The per-instrument t averages S within each instrument first.

**The shape, in CL-695's words.** On held-out, uncontaminated windows (median 1,145 bars, up to 2,899), a selected rule catches on average 29.0% of the rises and takes 28.3% of the falls, at 27.9% time in market. A pure exposure cut would catch the same share of both.

### 1.2 The options

- **O1 Per strategy:** each rule's S against its own circular-shift null, then a multiple-testing control across the rules: BH (FDR), BY (FDR under any dependence), Holm, or Romano-Wolf (FWE).
- **O2 Pooled mean:** the mean S over the rules, tested against zero.
- **O3 Henriksson-Merton:** each rule's gamma in y = a + b r + g max(r, 0), y = p r.
- **O4 pi0:** the share of rules with no timing (Barras, Scaillet & Wermers' estimator over the p-values), read as the pooled answer.
- **O5 The whole history:** S over development span plus window ("decades"), not the window alone.
- **O6 The 14 paper strategies themselves,** replayed over their own history.
- **O7 Every replay pooled,** contaminated windows included, for n.

### 1.3 Each option broken alone (measured where a store can say it)

| Option | Break | Measured |
|---|---|---|
| O1 | **Power.** No single rule's S survives any control. | ADMISSIBLE lag 2: 8 of 115 p < 0.05 against 5.75 expected under no skill; minimum p 0.002; BH q 0.05 finds 0, Holm 0. Lag 1: 12 of 115, still 0 and 0. The answer per rule is "cannot tell", which is what R-F174-2 found on paper, now on windows 20x longer. |
| O1 | **The null keeps exposure but assumes the shift is exchangeable.** A rule whose position tracks a trend in r gets a shifted null that is not a no-skill world. | Not measured here. Step 4 owes a plant: an exposure cut built from a trend filter, which must read S about 0. |
| O2 | **Dependence.** Rules share instruments (115 rules on 86 instruments) and calendar time, so a t that treats them as independent overstates. | t falls from 2.02 to 1.59 when S is averaged per instrument first. Calendar overlap is not yet corrected. |
| O2 | **Convention sensitivity.** | Lag 2 gives +0.0065 (t 2.02), lag 1 gives +0.0039 (t 1.15). The answer moves with a convention choice, so the convention must be fixed before the scored run: lag 2, the engine the money would trade. |
| O2 | **Selection.** The 244 are cells the screen PASSED on their development span, so the pooled mean is over survivors. | Held-out windows are the cure only where the window took no part in selection (ADMISSIBLE). See O7. |
| O3 | **Same information, a different parameterisation.** For y = p r with p in [0, 1], gamma is close to the slope gap U - D. It adds an intercept that a long/flat rule's p r does not need. Jagannathan & Korajczyk (1986, abstract only) warn that option-like payoffs give spurious timing. | ADMISSIBLE lag 2: HM t > 1.96 on 9, t < -1.96 on 5, of 115. That is the O1 picture, not more power. |
| O4 | **pi0 is an estimate over p-values, and its consistency rests on low cross-dependence.** Its power is disputed (A&P 2019, abstract depth). | ADMISSIBLE lag 2: pi0 = 0.89 / 0.85 / 0.84 at lambda 0.3 / 0.5 / 0.7. Lag 1: 0.89 / 0.80 / 1.10, so lambda 0.7 is unstable at n 115. "About 85% have no timing" is a soft number with a wide error. |
| O5 | **In-sample.** The development span is where the screen chose the rule, so S there is selected upward. "Decades" exist only as development history: the median window is 4.5 years. | See section 1.4 (the development-span run). |
| O6 | **No held-out history exists for them.** | The 14 paper strategies (`data/tester/telemetry.jsonl` bucket_fields) have 0 rows in `pit_replays.jsonl`. They were registered 2026-08-30 to 2026-09-24 (`kc4_pool.jsonl` REGISTERED), before CL-721's replay began (first replay_on 2026-11-18). Their screen read their whole history up to registration, so the only bars they were not chosen on are the paper bars. By name, they cannot be answered on long history. The population the creation loop selects can be. |
| O7 | **Contaminated windows inflate S.** | Lag 2: contaminated +0.0132 against admissible +0.0065, about 2x. Lag 1: +0.0115 against +0.0039, about 3x. A window the family had already looked at carries the look. Pooling them would make a selection effect read as timing. |

### 1.4 O5 measured: the development span

`research/measure_cl695_pit_capture.py --span dev`, lag 2, same seed and the same rows (derived from data). This run read the scratch copy of the cache. Window columns are from the door run. Rules that held in both spans:

| Set | n | development bars, median | development mean S (t) | window mean S | corr(development S, window S) | development p < 0.05 |
|---|---|---|---|---|---|---|
| ADMISSIBLE | 115 | 3,504 (about 14 years daily) | +0.0132 (6.83) | +0.0065 | +0.243 | 24 |
| WINDOW-CONTAMINATED | 112 | 2,117 | +0.0161 (7.90) | +0.0132 | -0.195 | 19 |

**The break, sized.** On the span the screen chose them on, the admissible rules read twice the held-out spread, at a t that would pass any hurdle (Harvey, Liu & Zhu's 3.0 included). Half of it does not survive out of the window.

The correlation of +0.24 between a rule's development S and its window S is the part that persists. It is positive, so not all of it is luck. O5 reads "decades" and would report the in-sample +0.0132 as the answer. It is refused as the answer, and kept only as the measure of the selection effect.

### 1.5 What step 1 says before any research

- Per rule, held out: no rule's timing can be told from an exposure cut after any multiple-testing control.
- Pooled, held out and admissible: a small positive spread of +0.4 to +0.65 points of share, on exposure about 28% (U/D 1.014 to 1.023). Its significance depends on the convention and on dependence: t 0.77 to 2.02.
- Contaminated windows read 2-3x larger, which is the selection leak sized on our own stores.

## 2. Step 2: sources read in full, graded, at each break

**How the sources were read.** The research leg ran 2026-12-04 in session A15. Each PDF was read in full text through a PDF-to-text proxy (r.jina.ai). The quotes are what that extraction returned, and page numbers come from its page markers, so they may be off by one. A source reached only at abstract or snippet depth is listed in 2.9 as NOT USED and carries no weight here.

| # | Source | Grade | Bears on |
|---|---|---|---|
| 2.1 | Barras, Scaillet & Wermers (2010), "False Discoveries in Mutual Fund Performance", J. Finance 65(1) | A | O4 (pi0), O1 (FDR) |
| 2.2 | Fama & French (2010), "Luck versus Skill in the Cross-Section of Mutual Fund Returns", J. Finance 65(5) | A | O2 (pooled, dependence) |
| 2.3 | Harvey & Liu (2022), "Luck versus Skill in the Cross Section of Mutual Fund Returns: Reexamining the Evidence", J. Finance 77(3). DISSENT on 2.2 | A | O2 (power) |
| 2.4 | Harvey, Liu & Zhu (2016), "... and the Cross-Section of Expected Returns", RFS 29(1) | A | O1 (BHY), O5 (out of sample) |
| 2.5 | Benjamini & Yekutieli (2001), "The control of the false discovery rate in multiple testing under dependency", Ann. Statist. 29(4) | A | O1 (BH under dependence) |
| 2.6 | Romano & Wolf (2005), "Stepwise Multiple Testing as Formalized Data Snooping", Econometrica 73(4) | A | O1 (stepdown FWE with a time-series bootstrap) |
| 2.7 | Goetzmann, Ingersoll & Ivkovic (2000), "Monthly Measurement of Daily Timers", JFQA 35(3) | A | O3, the bar frequency of S |
| 2.8 | Harvey & Liu (2015), "Backtesting", J. Portfolio Management | B. Peer-reviewed, but in a practitioner journal; the authors sell nothing in it | O5, O7 (what out of sample means) |

### 2.1 Barras, Scaillet & Wermers (2010), grade A

- *"we use a bootstrap procedure (instead of asymptotic theory) to compute fund p-values"* (section II.A, p. 194)
- *"high cross-sectional dependencies could potentially bias our estimators."* (section I.C, p. 192)
- *"we believe that cross-sectional dependencies are sufficiently low to allow consistent estimators."* (p. 193)

**Scope.** 2,076 funds, monthly alphas, 1975-2006. Their low-dependence claim is a finding about their own funds.

**What it says to O4.** It is a finding about their funds, not a property of ours: 115 rules on 86 instruments, with overlapping windows. pi0 here is an estimate whose consistency on our book is unshown, and it cannot be the answer alone.

### 2.2 Fama & French (2010), grade A

- *"Because a simulation run is the same random sample of months for all funds, the simulations capture the cross-correlation of fund returns"* (section III.A, p. 1925)
- *"we lose any effects of autocorrelation."* (p. 1925)
- *"our tests are a bit biased toward finding false evidence of performance in the tails"* (p. 1925)

**What it says to O2.** The pooled null must resample calendar time JOINTLY across rules, so rules on the same instrument and dates stay correlated. Their own caveat is that iid months lose autocorrelation. A long/flat position path is strongly autocorrelated, so the joint resample must move blocks or shift circularly, not draw iid dates.

**Scope.** Funds over a common span. Our windows overlap only partly, and none of the sources read here covers that case.

### 2.3 Harvey & Liu (2022), grade A, the dissent on 2.2

- *"the Fama-French method suffers from an undersampling problem"* (abstract, p. 1921)
- *"the FF technique has little or no power to detect the truly outperforming funds in our simulation."* (conclusion, p. 1946)

**What it says.** A joint-date resample that fails to reject is weak evidence of "no skill". A null result from O2 must be stated as "not detected at this power", with the power computed in step 4. It is never "no timing".

### 2.4 Harvey, Liu & Zhu (2016), grade A

- *"With our choice of c(M), BHY is valid under any form of dependence among the p-values."* (section 4.4.3, p. 17)
- *"When feasible, out-of-sample testing is the cleanest way to rule out spurious factors."* (section 4.1, p. 5)

**What it says to O1.** BHY is the dependence-free control, at a cost in power. To O5: the held-out window, not the development span, is the test.

**Scope.** Their t > 3.0 is calibrated to the factor literature's count and does not transfer as a number.

### 2.5 Benjamini & Yekutieli (2001), grade A

- BH *"controls the FDR at level less than or equal to m0/m q"* under positive regression dependence (Theorem 1.2, section 1.4, p. 1168).
- *"The situation with two-sided tests is more complicated, as Case 3 requires a stronger assumption."* (section 3.2, p. 1176)

**What it says to O1.** Plain BH stays valid for ONE-SIDED tests (S > 0) on statistics that are non-negatively correlated, which is plausible for rules sharing an instrument. Under arbitrary dependence the level shrinks by sum 1/i, about 5.3 at m = 115 (derived: sum to 115 of 1/i = 5.33).

**Scope.** Exact for normal statistics. S is a ratio, so PRDS is an assumption here.

### 2.6 Romano & Wolf (2005), grade A

- The stepdown *"implicitly captures the joint dependence structure of the test statistics"* (abstract, p. 1237).
- For time series it *"requires a time series bootstrap"* (Scenario 3.2, p. 1250); the simulations use the circular block bootstrap (section 8.2).

**What it says to O1.** A joint circular resample plus a stepdown is the direct template for asking WHICH rules time.

**Scope.** It assumes the statistics are observed over a common stationary sample, which ours are not (partly overlapping windows).

### 2.7 Goetzmann, Ingersoll & Ivkovic (2000), grade A

- *"the HM test for daily timers using monthly data is extraordinarily weak."* (section I.2)
- *"test results based on monthly sampled data exhibit a strong downward bias in the timing coefficient."* (section III.3.A)

**What it says.** Measure S at the bar the rule trades: our measurement does, per replay's own interval. Never aggregate to a coarser bar to pool, since that biases S toward 0. To O3: HM at the rule's own bar carries no power advantage over S, as step 1 measured.

### 2.8 Harvey & Liu (2015), grade B

- *"given that the researcher has experienced the data, there is no true OOS that uses historical data."* (p. 17)
- *"Correlation affects multiple testing, in that it effectively reduces the number of independent tests."* (p. 16)

**What it says to O5 and O7.** A held-out window is out of sample only if nothing about it fed the selection. That is exactly the ADMISSIBLE / WINDOW-CONTAMINATED line, and our store measures it: S doubles on contaminated windows (step 1, O7).

### 2.9 NOT USED (abstract or snippet depth only, or not reached)

- **Jagannathan & Korajczyk (1986), J. Business 59(2), the main dissent.** NOT USED: abstract only: option-like payoffs show *"spurious market timing"*. The concern is carried into step 3 as a plant (a convex exposure with no forecast), not as a source.
- **Bollen & Busse (2001), J. Finance 56(3).** NOT USED: abstract only.
- **Henriksson & Merton (1981); Treynor & Mazuy (1966).** Not retrieved.
- **Politis & Romano (1994).** Not retrieved: the report returned a 404.
- **Andrikogiannopoulou & Papakonstantinou (2019), J. Finance 74(5)** (dissent on 2.1). Snippet only.
- **Masters, *Testing and Tuning Market Trading Systems* (2018).** Not read. If read it would be grade B: he sells the books and their software.
- **Sullivan, Timmermann & White (1999).** Not fetched in this leg. R-F174-2 section 2.1 read it, but it is not carried over unread.

### 2.10 What step 2 changes

1. **O2's null must be joint, in calendar time, and keep autocorrelation** (2.2, 2.6). One shift per calendar date, applied to every rule's position path at once, keeps both the cross-rule correlation and each path's autocorrelation. Step 1's independent per-rule shifts do neither jointly.
2. **A null result is "not detected at power P"** (2.3), so power at the effect sizes we care about is owed in step 4.
3. **The control for "which rules" is one-sided BH**, valid under positive dependence (2.5). BY and a Romano-Wolf stepdown (2.6) are reported beside it.
4. **Only ADMISSIBLE windows count** (2.8, 2.4). O5 and O7 are kept only as measures of selection.
5. **A convexity plant** stands in for the unread dissent (2.9).

**Agreement (so far):** the code (`pit_replay` records admissibility; no up-share and down-share measure exists), the vault (R-CL695-1 asks for held-out, multiple-tested and pooled) and the research (2.4, 2.8: out of sample is the test; 2.2, 2.6: a joint, dependence-keeping null) agree on the shape of the test. They disagree on one thing: the research's pooled methods assume a common sample span, and ours is ragged. Step 3 has to say how the joint null handles windows that do not overlap.

## 3. Step 1, returned to: the options step 2 added, each broken alone on the stores

**Four-step: step 1 of 4** (returned to, for the options step 2 added)

Step 2 added two options:

- **O8, the pooled mean S against a JOINT calendar-time null.** One calendar offset D, in days, is drawn per replicate and applied to EVERY rule's position path. Each path is shifted by D within its own window and wrapped there. Rules on the same instrument and dates therefore shift together, keeping their cross-correlation, and each path keeps its own autocorrelation (2.2, 2.6).
- **O9, per-rule p-values read off the same joint replicates,** with one-sided BH, BY and a Romano-Wolf max-z stepdown (2.5, 2.6).

**How they were measured** (on this tree's live stores, 2026-12-04, derived from data):

- `research/measure_cl695_pit_capture.py --paths` dumps each measured rule's dated (p, r) window path. Its run reproduced the door run's S on 244 of 244.
- The joint null was computed by a scratch script, 999 replicates, D uniform on 0.05-0.95 of 3,650 days.
- Its logic moves into the step 4 gate, which is the one that will be pinned.

| Set | rules (instruments) | mean S | joint pooled p, seed 695 / seed 20261204 | independent-shift pooled p | joint null sd / independent sd | per rule: p < 0.05, BH, BY, Romano-Wolf |
|---|---|---|---|---|---|---|
| ADMISSIBLE | 115 (86) | +0.00655 | 0.049 / 0.059 | 0.030 / 0.031 | 1.26 / 1.31 | 10, 0, 0, 0 / 9, 0, 0, 0 |
| WINDOW-CONTAMINATED | 112 (92) | +0.01316 | 0.005 (seed 695) | 0.002 | 1.63 | 11, 0, 0, 0 |

**Breaks, each measured:**

- **O8a. The dependence is real, and the independent null understates it.** Holding the joint null fixed, the null sd of the pooled mean is 1.26-1.31x the independent one (1.63x on contaminated). Every rule pair's windows overlap in calendar time: 1.000 of pairs, because the windows all end at their replay date, 2026-11-18 to 2026-12-04. Step 1's O2 t of 2.02 is therefore too large, and the joint p of about 0.05 is the honest one. **O8 survives this break. It is the reason O8 exists.**
- **O8b. The answer is ON the line, so Monte Carlo error decides it at 999 replicates.** p = 0.049 on one seed and 0.059 on another. The binomial sd at p 0.05 with 999 replicates is about 0.007. **Fix:** the scored run uses 9,999 replicates, two pre-declared seeds, and a pre-declared reading of a split (both seeds must agree).
- **O8c. Unequal windows wrap at different points.** A common D wrapped modulo each window's own span is a near-identity shift (under 2% of the window) for 3.7% of (offset, rule) pairs (measured over 5,000 offsets on the 115 spans). A near-identity shift returns the observed S, so the null's right tail is pushed up: conservative, by an amount the step 4 plant must size.
- **O8d. REUSED HOLDOUT: this look is now taken.** The pooled p on these 115 rules has been read here, so a step 4 "scored run" on the same 115 is not a fresh test, whatever it pre-registers. It can only re-read this figure with more replicates. **Fix:** the 115 are frozen as the look already taken (ledger rows with replay_on up to 2026-12-04). The confirmatory test is the ADMISSIBLE replays the creation judge appends AFTER this note's pre-registration commit, and nobody can have seen those. ~~The store grows by about 11 a day (244 rows in 17 days, 2026-11-18 to 2026-12-04; 130 of 244 ADMISSIBLE)~~ (about 14 a day, 6.6).
- **O8e. Power is unknown.** A null at 115 rules is "not detected at power P" (2.3). Step 4 owes P at the observed effect (+0.0065 at exposure 0.28) and at multiples of it.
- **O9. Power, per rule.** 0 of 115 survive BH, BY or Romano-Wolf on either seed. The smallest joint p is 0.002-0.003, which BH at m = 115 needs to be 0.05/115 = 0.00043 to pass. No rule's timing is distinguishable from an exposure cut. The finding is identical to O1's: the joint null changes the pooled answer, not the per-rule one.

## 4. Step 3: the options refined, and the recommendation

~~Four-step: step 3 of 4~~ (the note has since reached step 4: pre-registration 248826e2, results 7c634f3d)

### 4.1 The options refined, each against its break

| Option | Kept as | Why |
|---|---|---|
| O1 / O9 per rule, joint replicates, one-sided BH (BY and Romano-Wolf beside) | **the per-strategy answer** | Its break is power, measured: 0 of 115 under every control. That IS the answer per strategy, stated with its power (step 4). |
| O2 pooled mean, independent rules | dropped | O8a measured that its null is too narrow (sd ratio 1.26-1.31). |
| O3 Henriksson-Merton | dropped | Same information as S, no power gained (step 1: 9 vs 5 at abs t > 1.96). Kept only as a column in the record. |
| O4 pi0 | reported, not decided on | Unstable at n 115 (0.80-1.10 across lambda and lag). Its consistency on our dependence is unshown (2.1). |
| O5 development span, O7 contaminated windows | **the selection measure**, never the answer | Each reads about 2x the admissible window (+0.0132, +0.0132 against +0.0065). |
| O6 the 14 paper strategies by name | **unanswerable on long history**, said so | They have no held-out history: they were chosen on all of it before CL-721's replays existed. |
| O8 pooled mean S, joint calendar-time circular-shift null | ~~the pooled answer, in two parts~~ WITHDRAWN by the gate (6.3, item 1) | Exploratory on the 115 whose look is taken (O8d). Confirmatory on the ADMISSIBLE replays appended after step 4's pre-registration commit, at a size step 4's power fixes, with 9,999 replicates and two seeds (O8b). |

**Pooling fixed here, before any prediction** (the CL-922 lesson):

- Equal weight per RULE, over ADMISSIBLE windows of rules that held at least one bar.
- Lag 2 (the paper engine), the window only.
- No averaging per instrument first. The joint null already carries the shared-instrument dependence, which is what averaging was standing in for.
- One-sided (S > 0), at 0.05, cited not chosen: KC4's ruled level, which `pit_replay.PERMUTATION_LEVEL` carries.

### 4.2 What goes to Hussain, as the answer to CL-695

1. **Per strategy: no.** On held-out, uncontaminated windows (median 1,145 bars, about 4.5 years on daily bars), no single strategy's up-share can be told from its down-share once the 115 tests are corrected (0 of 115 under BH, BY or Romano-Wolf; ~~the smallest p is 0.002~~ the smallest p is 0.0012 at B = 9,999, 6.2). Even on long history, one strategy's timing cannot be separated from an exposure cut. This is R-F174-2's paper-record finding, at 20x the window.
2. **Pooled, on the look already taken: on the line.** Across the 115, a selected rule catches 29.0% of the rises and takes 28.3% of the falls, at 27.9% time in market: S = +0.0065, up/down 1.023. ~~Against the joint null, p = 0.049 / 0.059 on two seeds.~~ Superseded: 0.054 / 0.055 at B = 9,999 (6.2). That is exploratory: this note has looked at it.
3. **Selection is the larger effect, and it is measured.** The same rules read +0.0132 on the development span they were chosen on (t 6.83), and +0.0132 on contaminated windows. Half of what the screen sees does not survive into a window it did not see. Development and window S correlate +0.24 on the admissible set, so the half that survives is not all luck.
4. **The confirmation is pre-registered on replays nobody has seen.** The creation judge appends ~~about 11 replays a day~~ about 14 replays a day (244 over the 17 days 2026-11-18 to 2026-12-04; 6.6), about half of them ADMISSIBLE. Step 4 fixes the number to wait for, from the power the simulation measures, and the test is read once.
5. **The 14 paper strategies cannot be answered by name on long history** (O6). Only their paper record exists for them, and it is too short (R-F174-2).
6. **Size, for the decision R-CL695-1 already took.** If the pooled effect is real it is 0.65 points of share at 28% exposure. That does not change "do not adopt the overlay". Nothing here touches sizing, money or a venue.

### 4.3 The reason, from steps 1 and 2

- The held-out window is the test, and only where nothing about it fed selection: 2.4, 2.8, and our own O7 measurement (contaminated windows read 2x).
- The pooled null must be joint in calendar time and keep autocorrelation: 2.2 and 2.6, and our own O8a measurement (the independent null is 1.26-1.31x too narrow).
- A null result is "not detected at power P" (2.3), so P is owed.
- The look on the 115 is spent (O8d, the reused-holdout break), so a confirmatory reading needs fresh windows, and the store supplies them at a known rate.

### 4.4 What the mechanism does that the check does not require (R3)

- CL-695's check asked whether the strategies catch more rises than falls. ~~The mechanism answers it on every future ADMISSIBLE replay, not only on the 115.~~ (Superseded by 6.3: the confirmatory read on future replays is withdrawn with O8. It is owed only under a new pre-registration, R-CL695-3 (B).)
- ~~It reads the selection effect (development and contaminated S) beside the answer every time, so a later "pooled S is positive" cannot hide the half that selection explains.~~ (Superseded by 6.3: no standing reading exists. The selection effect is measured once, in 1.3, 1.4 and W4.)
- It says per strategy, with the power, why "no" is the answer rather than "not yet".
- The one change it asks of the system is recorded as CL-1070, logged 2026-12-04 into F199: the replay ledger never writes the timing p its docstring promises. Fixed so the row carries the window's U, D, S and its shift p, the confirmation accrues without rebuilding positions. That fix is F199's (owner A1) and is not built here.

### 4.5 Seven-item break of the recommendation (FIX_DRILL step 14)

| Item | Reading |
|---|---|
| Reused holdout | The 115 are spent (O8d). ~~Confirmation uses only replays appended after the step 4 pre-registration commit, by `replay_on` after that commit's date and look_number 1.~~ (Superseded by 6.3: that confirmation is withdrawn with O8. A new pre-registration would use replays from its own commit date.) |
| Hindsight labels | ADMISSIBLE is `pit_replay.admissibility`'s label, written at replay time from the reservation and first-look records, not chosen here. |
| Small N per cell | Per rule: the reason the per-rule answer is "no". Pooled: step 4 sets N from power. |
| Uncounted trials | Counted, all of them: S at two lags, the development span, two null designs, four controls, the HM t and pi0, each on the record in sections 1 and 3. The confirmatory test is one, pre-registered. |
| Cost differences | S is a share of gross bar returns and does not move with cost. Edge after cost is R-F174-2's statistic and is not re-asked. |
| A settled ruling it re-opens | None. R-CL695-1's "dont adopt it" stands. This note answers its "that is clear yes" (the point-in-time question) and adopts nothing. |
| An existing module it duplicates | `pit_replay.timing_skill` / `monte_carlo.signal_permutation` test realised return against iid-permuted positions. S's circular-shift null keeps autocorrelation, and the joint null keeps cross-rule dependence, which neither does. The measurement script uses `judged_positions` and the cache door rather than re-implementing either. |

**Prediction, declared before step 4** (the confirmatory data does not exist yet): selection explains half of the development S, and the contaminated windows read 2x. I predict the confirmatory pooled S comes in below the exploratory +0.0065, and that at the N step 4 fixes it does NOT reject. Probability about 0.6 (chosen a priori from the shrinkage pattern; not a measured figure).

## 5. Step 4: pre-registration (committed alone, before any gate code is written or run)

**Four-step: step 4 of 4** (pre-registration; results follow in their own commit)

**Simulation leg:** `scripts/mc_cl695_pit_capture.py`

The gate is committed ALONE after this commit and before any scored run. Its blob is pinned in the results.

### 5.1 The worlds (all synthetic; the R24 literal carries every number)

**Panel.**
- K = 86 instruments and M = 115 rules. Rule i sits on instrument i mod 86, so 29 instruments carry two rules: the measured 115 on 86.
- Returns: r_kt = 0.5 f_t + sqrt(1 - 0.25) e_kt, scaled to daily sd 0.02, with f and e Student-t on 4 degrees of freedom. The factor loading 0.5 is chosen a priori, a cross-correlation of 0.25.
- Every window ends on the same last bar (measured: calendar overlap 1.000). Its length is drawn uniformly from 300 to 2,900 bars (the measured span: 298 to 2,899).

**Positions.** A two-state Markov chain, long (1) or flat (0), with stationary exposure 0.28 (measured 0.279) and mean long spell 10 bars (chosen a priori: the same order as the replays' median position changes per bar).

**The worlds:**
- **W0, no skill.** Positions independent of returns.
- **W1, no skill, strong dependence.** Factor loading 0.8 (correlation 0.64), and the two rules on a shared instrument share one Markov path, plus 10% independent flips.
- **W2, convexity with no forecast** (Jagannathan & Korajczyk's concern, 2.9). The position is 1 when the instrument's price is above its 50-bar moving average, on returns with no predictability.
- **W3(q), skill.** On each bar, with probability q, the position is 1 if that bar's return is positive and 0 otherwise (foresight); else the W0 chain. q = 0.009, 0.018 and 0.027. The first is chosen so that E[S] ≈ q (1 - 0.28) ≈ +0.0065, the measured exploratory effect; the others are 2x and 3x. Each world reports its realised mean S.
- **W4, selection.** For each rule, 10 W0 candidates are drawn over the whole series. The one with the highest S on a development span of 1,500 bars before the window is kept, and only its window is tested.

**Test,** identical to section 4.1's fixed form:
- the mean S over rules with exposure > 0;
- a joint calendar-time circular shift (one offset per replicate for every rule, wrapped within each window);
- one-sided p at 0.05;
- per rule, the joint replicates' p with BH at 0.05.

The independent-shift null runs beside it on W0 and W1 only.

**Sizes.**
- N = 200 worlds per world and seed. B = 199 replicates inside the simulation (computational; the confirmatory read uses 9,999).
- Fixed seeds 695 and 20261204, and one fresh seed drawn at run time and recorded.
- Monte Carlo se of a rejection rate at 0.05 with N = 200 is 0.0154, so the size bound is 0.05 + 2 x 0.0154 = 0.081 (derived).

### 5.2 The criteria (every fixed seed must meet every one; the fresh seed is reported)

| # | Criterion | Bound | If it fails |
|---|---|---|---|
| C1 | W0: joint test rejection rate | at most 0.081 | the joint null over-rejects; O8 withdrawn |
| C2 | W1: joint rejection rate at most 0.081, AND the independent null's rate above the joint's | both | dependence breaks the joint null, or the independent null is not shown to fail where the joint holds, and O8's reason (O8a) falls |
| C3 | W2 convexity: joint rejection rate | at most 0.081 | a forecast-free trend exposure reads as timing; the answer cannot be read as skill |
| C4 | W4 selection: window rejection rate at most 0.081, AND development mean S above window mean S on at least 0.9 of worlds | both | holding the window out does not cure selection; ADMISSIBLE-only is not enough |
| C5 | W3(0.027) power at M = 115 | at least 0.80 | the test is dead at the sizes we have; the per-rule and pooled "no" become uninformative |
| C6 | W0: share of worlds with ANY BH discovery among the 115 | at most 0.10 | the per-rule answer (0 discoveries) cannot be read as "none survives" |

**Reported, not criteria:** power at M = 115, 230, 345 and 460 for each q. **N\*** is the smallest M where W3(0.009) power reaches 0.80, or "above 460" if none does.

### 5.3 The confirmatory read (declared now, run later, once)

- **Data:**
  - `data/trials/pit_replays.jsonl` rows with replay_on on or after 2026-12-05 (the day after this commit), look_number 1, `ADMISSIBLE`;
  - measured by `research/measure_cl695_pit_capture.py` at lag 2, `MEASURED`, exposure > 0;
  - rules are dropped only by those filters.
- **When:** once, on the first day their count reaches N\* (from C5's report). If N\* is "above 460", on the day it reaches 460, and the read is then labelled under-powered before it is made.
- **Test:** section 4.1's form, B = 9,999, seeds 695 and 20261205. It REJECTS only if both seeds give p ≤ 0.05.
- **Mapping:**
  - Rejects: "the selected rules, pooled, catch more rises than falls on windows nobody had seen: S = x".
  - Does not reject: "not detected; power 0.80 at S = +0.0065 (or the power C5 measured at that N)".
  - Per rule: the BH count, whatever it is.
- **The 115** (look taken, replay_on up to 2026-12-04) are re-read by the gate at B = 9,999 with both seeds and reported as EXPLORATORY. Nothing is decided on them.

## 6. Step 4: results, against the pre-registration 248826e2

**Gate.** `scripts/mc_cl695_pit_capture.py`, committed alone at d0753c3f (blob df5204de208e), and run after that commit:

- **Simulation:** fixed seeds 695 and 20261204, plus fresh seed 641794957 (drawn at run time with `secrets.randbelow`, recorded). Record: `artifacts/cl695_pit_capture/sim.json`.
- **Real re-read:** the 115 at B = 9,999, seeds 695 and 20261205. Record: `artifacts/cl695_pit_capture/real_exploratory.json`.
- **The first simulation run died** on a 5.8 MiB allocation (`numpy._ArrayMemoryError` in `panel`, seed 695's W3 block) while the machine was under memory pressure. 70 GB was free minutes later. It wrote no record. It was re-run unchanged with the same three seeds; the run is deterministic per seed, so this is the same look, not a second one.

### 6.1 The criteria

| # | Bound | seed 695 | seed 20261204 | fresh 641794957 | Verdict |
|---|---|---|---|---|---|
| C1 W0 joint rejection | at most 0.081 | 0.050 | **0.085** | 0.030 | **FAIL** (one fixed seed, 2.3 se above 0.05) |
| C2 W1 joint at most 0.081, AND independent above joint | both | 0.080; 0.070 | 0.065; 0.065 | **0.105**; 0.110 | ~~FAIL on every seed (second half)~~ **FAIL on every seed**: the fixed seeds fail the second half, the fresh seed the first (6.5, item 1) |
| C3 W2 convexity joint rejection | at most 0.081 | 0.040 | 0.040 | 0.045 | pass |
| C4 W4 selection: window rejection at most 0.081; development S above window S on at least 0.9 | both | 0.050; 1.00 | 0.070; 1.00 | 0.030; 1.00 | pass (the record prints C4 as the string "True": a numpy bool serialised by `default=str`; the value is true) |
| C5 W3(0.027) power at M = 115 | at least 0.80 | 1.00 | 1.00 | 1.00 | pass |
| C6 W0 any BH discovery | at most 0.10 | 0.00 | 0.00 | 0.00 | pass |

**C2 in full** (joint against independent rejection in W1): seed 695 0.080 against 0.070; seed 20261204 0.065 against 0.065; fresh 0.105 against 0.110. On W0 they read 0.050 / 0.055, 0.085 / 0.085 and 0.030 / 0.050.

**fixed_seeds_all_pass: false.**

**Power (W3), reported** (fixed seeds; M = 115 on 200 worlds, larger M on 100):

| q | realised mean S | power at M = 115 | 230 | 345 | 460 |
|---|---|---|---|---|---|
| 0.009 | +0.0089 to +0.0094 | 0.875 / 0.820 | 0.99 / 0.99 | 1.00 / 0.99 | 1.00 / 1.00 |
| 0.018 | +0.0178 to +0.0183 | 1.00 | 1.00 | 1.00 | 1.00 |
| 0.027 | +0.0266 to +0.0271 | 1.00 | 1.00 | 1.00 | 1.00 |

**N\* = 115 on every seed**, by the pre-registered rule. **But the plant did not hit its target.** The pre-registration's E[S] ≈ q (1 - 0.28) was wrong: the realised S is about q (+0.009 at q = 0.009), so N\* is measured at S ≈ +0.009, not at the exploratory +0.0065. At +0.0065 and M = 115 the power is NOT measured.

A normal approximation from the measured cell puts it near 0.6. The basis: power 0.85 means z about 2.68; times 0.0065 / 0.009 gives 1.94; P(Z > 1.645 - 1.94) is about 0.62. That figure is derived, not simulated.

### 6.2 The real re-read (EXPLORATORY: the look was taken in section 3)

| | seed 695 | seed 20261205 |
|---|---|---|
| held rules / measured / rows | 115 / 130 / 130 | same |
| mean S | +0.00655 | +0.00655 |
| pooled joint p (B = 9,999) | 0.0541 | 0.0547 |
| per rule: BH survivors; smallest p | 0; 0.0012 | 0; 0.0015 |

It does not reject on either seed. Section 3's 0.049, at 999 replicates and with D mapped date by date, was Monte Carlo noise on the line (O8b).

### 6.3 What the result means

1. **The pooled test FAILED its own gate**, on the consequences the pre-registration wrote:
   - C1 failed on one fixed seed: *"the joint null over-rejects; O8 withdrawn"*.
   - C2 failed on all three: the simulation did not show the independent null failing where the joint one holds, so O8a's reason is not shown by the simulation.
   - **Why C2 failed, read from the worlds rather than argued** (a finding for any new pre-registration):
     - W1 planted correlation in RETURNS and in a shared position path per instrument. With positions independent ACROSS instruments, S is nearly independent across instruments under the null, so the two nulls read alike.
     - Rules sharing an instrument have different window lengths, so the gate's proportional mapping (k_i = (D mod span_i) / span_i x n_i) shifts them by different bars. That breaks the pairing the joint null was built to keep. It is also how W1's fresh seed over-rejects (0.105).
     - The store's measured dependence (joint sd 1.26-1.31x independent, section 3) comes from positions that co-move across instruments, which no world planted.
   - **O8 is withdrawn as pre-registered**, and the confirmatory read declared in 5.3 is NOT run on this design. A repaired design is:
     - one bar offset shared by rules on the same instrument;
     - a world with positions correlated across instruments;
     - the skill plant calibrated to the realised S.

     That is a NEW pre-registration, not an edit of this one (R3: nothing about the check changes to accommodate a result).
2. **The per-strategy answer STANDS: no.**
   - C6 passes (no false BH discovery among 115 in any null world), and C5 shows the test is not dead.
   - At 115 rules it detects a pooled S of about +0.009 with power 0.82-0.875 and +0.018 with power 1.00.
   - On the real 115, no single strategy survives BH (0 of 115, both seeds). Per-strategy timing on held-out windows is not detectable.
3. **The pooled answer is: not detected, on the one look there is.**
   - The selected rules catch 29.0% of the rises and take 28.3% of the falls at 27.9% exposure (S = +0.0065, p 0.054 / 0.055).
   - The test that read it did not pass its own size gate, so the p carries that caveat as well.
   - A pooled S of +0.009 or more would have been detected with power above 0.8 (C5's measured cell). An effect of +0.0065 could be there, undetected: about 0.6 power, derived.
4. **Selection is measured, and it is the larger effect.** In W4 the development S exceeded the window S on 100% of worlds, and the window test kept its size (0.03-0.07): holding the window out cures selection in the test. On our stores the development S (+0.0132) is twice the window's.
5. **The 14 paper strategies cannot be answered by name on long history** (O6, unchanged).

**Agreement:** the three legs agree that **no single strategy's timing can be told from an exposure cut**:

- the code: 0 of 115 BH survivors on the real replays;
- the vault: R-CL695-1, *"dont adopt it"*, and the question it left;
- the research: power at the per-rule level, 2.3; the BH control, 2.5.

They agree that **selection inflates what the screen sees**: the store reads 2x, W4 reads development above window on 100% of worlds, and 2.8 says the same.

They **DISAGREE on the pooled question.**

- The store shows cross-rule dependence (sd ratio 1.26-1.31).
- The research says a joint null is the cure (2.2, 2.6).
- The gate's simulation planted the wrong dependence, and its proportional offset broke same-instrument pairing, so it could not show the joint null's advantage. It also failed size once in W0 (0.085).

**Why they disagree: an assumption in my world design, not the literature.** The pooled answer therefore stands as "not detected, on a test that did not pass its own gate". It is not "no pooled timing".

### 6.4 What goes to Hussain (amos-assistant's to route, as one ask)

**R-CL695-3**, answering R-CL695-1's *"that is clear yes"* on point-in-time replay:

- **Per strategy: no.** On held-out windows ~~nobody had looked at~~ reserved before the family touched them (115 strategies, median 4.5 years each; 6.5, item 2), not one strategy catches a share of rises that can be told from its share of falls (0 of 115 after correction).
- **Pooled: not detected.** Selected rules catch 29.0% of rises and 28.3% of falls. The difference, 0.7 points, is not significant (p 0.054). It sits below the +0.009 the test can see reliably, and the pooled test itself failed one of its size checks.
- **What the screen sees is about half selection:** the same rules read twice the spread on the history they were chosen on.
- **The 14 paper strategies cannot be checked by name on long history:** they were chosen on all of it.

**Recommendation (A): close CL-695 as studied, on the per-strategy "no".** Re-open it when CL-1070 (the replay ledger records its timing) is fixed AND a new pre-registration of a repaired pooled test is wanted. That new pre-registration would be:

- a joint null sharing bar offsets per instrument;
- a world with cross-instrument position dependence;
- the skill plant calibrated to S +0.0065;
- the confirmatory read on ADMISSIBLE replays from its own commit date.

**(B), the alternative:** pre-register the repaired pooled test now, under F174, and read it on fresh replays. ~~About 11 replays a day arrive~~ About 14 replays a day arrive (6.6), half of them ADMISSIBLE.

**(A) is recommended because:**
- nothing about sizing, overlays or money waits on the pooled answer (R-CL695-1 already took *"dont adopt it"*);
- the largest effect a pooled reading could find is 0.7 points of share;
- CL-1070 has to land before a confirmatory read can come from the ledger without rebuilding positions.

**Break-test of the recommendation:** section 4.5's seven items, unchanged. The settled-ruling item is the one to watch, and (A) re-opens nothing.

### 6.5 Corrections after the verify record (2026-12-04, `tools/verify_claims.py run`, record `research/R-CL695-3-pit-capture.verify.json`)

The checker read 109 claims: 43 VERIFIED, the rest LEAD or UNVERIFIABLE, plus two WRONG and two STALE. Each is corrected here, and the lines above stand as written.

1. **WRONG, the C2 row in 6.1** ("FAIL on every seed (second half)"). Read against `sim.json`:
   - **Fixed seeds:** fail C2's SECOND half. The independent null is not above the joint: 0.070 against 0.080 on seed 695, and 0.065 against 0.065 on seed 20261204. Both pass its first half.
   - **Fresh seed:** fails C2's FIRST half (joint 0.105 against the 0.081 bound). Its second half passes (0.110 against 0.105).
   - C2 still fails on all three seeds and the verdict does not move. The reason differs by seed.
2. **WRONG, 6.4's "On held-out windows nobody had looked at".** The windows are ADMISSIBLE: each was reserved before its family's first registered look (`pit_replay.admissibility`). This note has since looked at them (section 3, O8d), which is why 6.2 is labelled EXPLORATORY. Read it as: *"on held-out windows reserved before the family touched them (115 strategies, median 4.5 years each)"*.
3. **STALE, 4.1's O8 row and 4.2's "p = 0.049 / 0.059".** Both were step 3's, before the gate:
   - O8 is withdrawn (6.3, 1).
   - The pooled p on the 115 is 0.054 / 0.055 at B = 9,999 (6.2).
   - The 0.049 / 0.059 were 999-replicate readings of the date-by-date scratch mapping (section 3).

### Break test F174-SWING-OVERLAY-SIZING#1
- attack the check's own claim :: the pre-registered pooled test was run against its own criteria and FAILED C1 and C2, recorded in `artifacts/cl695_pit_capture/sim.json` (fixed_seeds_all_pass false); the note's claims were re-derived by a checker, `research/R-CL695-3-pit-capture.verify.json` (2 WRONG and 2 STALE corrected in 6.5, then none)
- include files I did not write :: `adaptive_apex/research/pit_replay.py:829` and `adaptive_apex/research/pit_replay.py:863` (the ledger never receives the timing p: CL-1070, logged); positions rebuilt with `pit_replay.judged_positions`, not a copy; series read through `market_data.get_bars` with fetches refused (`research/measure_cl695_pit_capture.py`)
- vary the world size :: power at M = 115, 230, 345 and 460 for q = 0.009, 0.018 and 0.027, in `artifacts/cl695_pit_capture/sim.json` (W3 block); window length varied 300 to 2,900 bars inside every world
- try the obvious fix and show it is wrong :: the obvious way to get n and power is to pool contaminated windows (O7) or read the whole history (O5). Measured at commit `dcac4642` (sections 1.3 and 1.4): both read about 2x the admissible window (+0.0132 against +0.0065), which is selection, not timing
- find the dated entry; never a draft, never chat :: `MILESTONE_LEDGER.md:119377` (addendum 1609 item 5, R-CL695-1 as ruled, "dont adopt it" and "that is clear yes")

### 6.6 Correction, the replay rate (2026-12-04, third verify run)

The checker read *"About 11 replays a day"* WRONG against `data/trials/pit_replays.jsonl`. 244 rows over the 17 days 2026-11-18 to 2026-12-04 is 14.4 a day (derived from data). "11" was an arithmetic slip of mine, carried into sections 3, 4.2 and 6.4. Each is struck with the figure beside it. The ADMISSIBLE share (130 of 244, 0.53) stands. No verdict moves.
