# R-CL1408-1 — CL-1408: which of the fabric's six learners may reach the index, and on what figures? (F327, session A15, 2026-12-11)

Ruling ask R-CL1408-1, four steps. Row CL-1408 (vault `05-build/open-items.md`): *"Six fabric learners are built
and never reach the index"*: the forgetting rate (C-L3), the change detector (C-D14), the effective patch count
(C-L5), the tier grid (C-D11), the data-gate ready rate (C-L13) and the Sharia screening yield (C-G4), and the
crowding weight (C-L4, C-O13). Each that enters the index changes how attention is allocated, and the screening
yield touches Sharia screening, so the cluster's provisional claim is refused (F272 / CL-1043) and this is an
ask. Measured data and scripts: `research/data/R-CL1408/`. Tree e1c7246f; live stores read 2026-12-11 ~19:15Z.

## 1. Route (R4)

Claim: the index never forgets, never learns crowding, readiness or screening yield. FILE and QUOTE: every
INDEX_VALUE basis says *"SW-UCB form, grade E until routed"* (`attention_index.py`), yet `derived_discount` has
no caller (row CL-1408's grep), and `run_prospecting.py` says of the ready rate *"feeding the ready-rate into the
index is a change to a ruled formula and is NOT taken here"*. Step 1 (our data) answered, and went further than
the row: run on the live ledger, **the learner that would set the forgetting rate is itself uncalibrated** (§6).
Step 3 (provenance and its scope) applies with R4 clause (c): the detector's parameters are declared *"a priori,
grade E"* (`change_detector.py`), which explains the absence of a calibration, never the value it produces.

## 2. Differential

- **G-A: the learners are unwired** (the row's finding): no caller of `derived_discount`, `page_hinkley_flags`,
  `breakpoint_counts`; `tier_grid` never read; ready rate and screening yield in no index term; crowding 0.0.
- **G-B: the forgetting chain is wired to a detector that alarms on noise.** If G-A were fixed as the design
  reads, the index would forget almost everything daily (§6: γ 0.33, window 1.6 days).
- **G-C: parts are already met.** The effective patch count IS computed and printed every tick since CL-1409
  part 1 (2a1879a4: `taxonomy.effective_patch_count`), but at the module's linkage 0.85 against a strongest
  measured link of 0.787 it equals the patch count, so it is computed and vacuous.
Evidence that separates them: G-A is the row's grep, re-checked on e1c7246f. G-B is measured in §6 by running
the shipped functions on the live ledger. G-C is the CL-1409 part 1 record (`research/R-CL1409-taxonomy-importer.md`).

## 3. Gap (R3)

Missing: a forgetting rate derived from a detector whose alarm rate on the fabric's own yields is calibrated
(not a priori); the ready rate, screening yield and crowding as index terms, each with a stated weight basis;
and a stored tier-grid report. Today, in their absence, the index weights a September find like today's, ranks
patches the data gate or the screen will reject, and reads crowding as 0.0 on 4,724 of 4,731 rows (row's count).

## 4. Classification (drill step 6)

Allocation (every term moves the index, hence focus) and, for the screening yield, Sharia screening: kept
kinds, an ask. The detector's δ and λ and any term weight are new numbers in a decision path. The
exploration-bonus cap (C-L5, Q10) and the hysteresis band are CL-1392's, not asked here.

## 5. Pre-mortem

Assume in a month this failed. Why? (i) The forgetting rate was wired on the shipped detector and the index
forgot every find within two days, so focus chased each day's noise; (ii) the ready rate entered the index and
penalised patches whose data was short for reasons the acquisition route would have fixed; (iii) the screening
yield entered and the index learned to prefer patches the screen passes, which is a Sharia-screening signal
used as an edge signal; (iv) crowding was learned from a comovement proxy that measures sector membership, not
arbitrage crowding (the tick's own note, 2026-09-02d); (v) the effective patch count was used in shrinkage
while vacuous, so nothing changed and the record said it had.

## 6. Step 1: the shipped learners run on our stores

**The forgetting chain** (`research/data/R-CL1408/measure_detector.py`, output `measure_detector_2026-12-11.txt`;
derived from data, the live `data/prospecting/fabric_ledger.jsonl`, sentinel LOOK rows, per patch per day the
share of looks that are quality-passed anomaly flags):
- 102 days (2026-09-01 to 2026-12-11), 43 patches.
- The shipped Page-Hinkley (δ 0.005, λ 0.05, a priori) alarms **741 times**: up to 88 on one patch
  (equity/US/discretionary, 88 alarms in 102 days), none on 26 patches, 9 patches alarming on the last day.
- `derived_discount(breakpoints=741, horizon=102)`: **γ 0.326, window 1.6 days**. Wired as the design reads, the
  index would keep about a third of yesterday's evidence and nothing older than two days.
- An alarm on most days of a patch's life is the signature of a threshold below the series' daily noise, not of
  regime change: the yields are shares in [0, 1] over a median 3 members a patch, so one member's flag moves a
  patch's daily yield by a third.

**Each learner's options, broken alone** (`measure_terms.py`, output `measure_terms_2026-12-11.txt`, the live
`gate_feedback.json` and the ledger's last tick, 2026-12-11):

- **Forgetting (C-L3, C-D14).** *F-a* wire as shipped: γ 0.326, window 1.6 days (above); breaks, the index
  forgets daily. *F-b* defer (today): γ 1, the index weights a September find like today's, and every basis
  says "SW-UCB form" of a window that does not exist. *F-c* calibrate the detector's λ on the fabric's own
  yields before any γ is derived: a new number, taken to steps 3 and 4.
- **Ready rate (C-L13).** The store holds a rate for 28 of 43 indexed patches over 33,297 verdicts; 11 are
  exactly 0, 11 exactly 1, 6 between. *R-a* multiply the index by the rate: 11 patches go to exactly zero,
  including a focused one (equity/US/payments, 0.0), and the top 8 changes by 2 of 8. It breaks on its own
  store's basis: *"P-R9 proposals count as not-ready"*, so a patch whose data is merely unfetched is zeroed,
  and the acquisition route that would fetch it reads the index (pre-mortem ii). *R-b* a rate shrunk toward
  the pool with the proposals kept apart from refusals: new numbers (prior strength), steps 3 and 4. *R-c*
  record only (today).
- **Screening yield (C-G4).** *S-a* feed it to the index: the index then prefers patches the Sharia screen
  passes, a compliance signal used as an attention signal (pre-mortem iii); the screen already removes every
  non-APPROVED node before the cut. *S-b* record it per patch beside the index, feeding nothing: meets the
  routing half of C-G4 (a FAIL never ends a tick, already true) and not its "feeds the index" half. Compliance
  kind: his.
- **Crowding (C-L4, C-O13).** `crowding_gate.json` (2026-09-02) passed its planted worlds, yet the tick holds
  crowding UNMEASURED because the comovement proxy *"semantic patches comove by construction"* (the tick's own
  note, 2026-09-02d); 4,724 of 4,731 rows read 0.0. *C-a* feed the proxy: breaks on that artifact. *C-b* keep
  it unmeasured and declared (today), the router's weight path left unbuilt: the term stays absent.
- **Effective patch count (C-L5).** Computed every tick since 2a1879a4 and vacuous at linkage 0.85 (43 blocs
  of 43). *E-a* use it in shrinkage: changes nothing while vacuous. The linkage itself is the ask's question.
- **Tier grid (C-D11).** Computed each tick and discarded. *T-a* store one grid report per phase: no number,
  no allocation change; a record build, not an ask, and listed here only so the cluster's six are complete.

**Four-step: step 1 of 4**

*Dated addition to step 1, 2026-12-11 (session A15), from source S1 below:* Garivier and Moulines count
breakpoints as TIME INSTANTS (*"the number of abrupt changes in the reward distributions that occur before time
T"*), so the 741 above, a SUM of per-patch alarms, is not their Υ_T. Counted as instants
(`measure_detector.py`, re-run, same output file): the detector alarms on **95 of 102 days**, and
`derived_discount(95, 102)` gives **γ 0.759, window 4.5 days**. The step-1 conclusion stands in kind (the index
would forget within days) and the figure is corrected; the step-1 text is left as written.

## 7. Step 2: sources, fetched and quoted

A research leg fetched these on 2026-12-11. Grades on addendum 411's scale. Not obtained, so not cited: Page
(1954, paywalled), Basseville & Nikiforov (1993, 403 and a failed certificate), Efron & Morris (1975, unreadable
scan), Lorden (1971, empty page).

| # | Source | Depth / grade | Locator and verbatim quote | What it says about this ask | Scope limit |
|---|---|---|---|---|---|
| S1 | Garivier & Moulines, "On upper-confidence bound policies for switching bandit problems", ALT 2011, arXiv 0805.3415, https://ar5iv.labs.arxiv.org/html/0805.3415 | primary / **A** | §1.2: *"we denote by ΥT the number of abrupt changes in the reward distributions that occur before time T"*; Remark 4: *"if the breakpoints have a positive density over time (say, if ΥT≤rT for a small positive constant r)"* … *"Theorem 1 gives a linear, non-trivial bound on the regret"*; §5: *"The parameters are tuned to obtain roughly optimal performance for the chosen horizon T and the number of breakpoints."* | Υ_T counts true changes as instants. Alarms on 95 of 102 days (r 0.93) are far outside "small r", where the tuning gives only a linear bound: the formula cannot be fed alarms of this density. | counts TRUE changes, not detector alarms; no rule for an unknown Υ_T beyond a doubling trick |
| S2 | Veeravalli & Banerjee, "Quickest Change Detection", arXiv 1210.5552, https://ar5iv.labs.arxiv.org/html/1210.5552 | primary (first 100k characters) / **A** (survey; venue not confirmed in the run) | §I: *"minimizing the average detection delay under a false alarm constraint"*; §IV: *"the mean time to false alarm, or its reciprocal, which is the false alarm rate"* | A detector's threshold is set by a target mean time to false alarm (ARL0). λ 0.05 was set a priori with no ARL0 stated: the calibration this ask needs. | likelihood-ratio procedures with known densities; Page-Hinkley on raw yields is not that statistic |
| S3 | Sokolov, Spivak & Tartakovsky, arXiv 2210.17342, https://ar5iv.labs.arxiv.org/html/2210.17342 | primary (first 100k characters) / A- (preprint) | §2.4: *"Lorden proved that Page's CUSUM detection procedure is asymptotically first-order minimax optimal as γ→∞"*; §4.1: ARL0 grows as e^b in the threshold b | The false-alarm interval grows exponentially with the threshold, so a modest λ change moves ARL0 a lot; it must be measured on our yields, not assumed. | asymptotic, likelihood-ratio CUSUM |
| S4 | Efron, "The Future of Indirect Evidence", Statistical Science 25(2), 2010, https://ar5iv.labs.arxiv.org/html/1012.1161 | primary / **A** | §5: *"James–Stein wins handsomely: its total squared prediction error was less than one-third of that for the observed averages"*; **against**: *"Low total squared error can conceal poor performance on genuinely unusual cases"* | Shrinking each patch's ready rate toward the pool cuts total error (R-b), and pulls a genuinely different patch wrongly toward the pool. | normal approximation on 18 groups; not beta-binomial |
| S5 | Besbes, Gur & Zeevi, arXiv 1405.3316 (Stochastic Systems, 2019), https://arxiv.org/html/1405.3316v2 | primary (first 100k characters) / **A** | §1: *"if the variation budget is such that V_T is of the same order as the time horizon T, then the regret is linear (and no policy can achieve sublinear regret)"*; §5: a policy tuned for more variation than the environment has *"ends up 'over exploring'"* | **Argues the other way** on forgetting: overstating the change rate (as false alarms do) costs over-exploration; if change really is of order T, no tuning helps. Supports deferring forgetting until the change rate is MEASURED. | V_T is a drift budget, not a breakpoint count; minimax |
| S6 | Cao, Wen, Kveton & Xie, "Nearly optimal adaptive procedure with change detection for piecewise-stationary bandit", arXiv 1802.03692, https://ar5iv.labs.arxiv.org/html/1802.03692 | primary / A- (venue not confirmed in the run) | Remark 3: *"it is expected to raise at most only one false alarm in a stationary scenario"*; Thm 1: a cost *"incurred by the unsuccessful and incorrect detections"* | Active detection helps only when calibrated to about one false alarm under no change; each false alarm discards history. Our detector is at 95 alarm days of 102. | authors' own tests only |

No source sets λ for Page-Hinkley on a share-valued yield of three members; the calibration has to be
measured on our yields (an ARL0 on change-free shuffles), which is grade E, pre-registered in step 4.

**Four-step: step 2 of 4**

## 8. Step 3: options refined, and the recommendation

Refinements tried and kept or dropped:
- **Breakpoints counted as instants** (S1): the number of distinct ticks on which any patch alarms, never the
  sum of per-patch alarms. Kept: the sum (741) exceeds T and has no meaning in the formula.
- **λ calibrated on our own yields** (S2, S3, S6): the smallest λ at which the detector, run on each patch's
  yields SHUFFLED (change removed, same values), raises at most one alarm per patch over the horizon, the
  stationary false-alarm rate S6 calibrates to. Derived from data each phase, not chosen. Kept.
- **γ and the window recorded each tick, AMBER only, fed to nothing this phase** (S5: overstated change costs
  over-exploration; the design's own words *"re-ruled at boundaries"*): the phase boundary reads the recorded
  instant density and his ruling decides whether γ enters. Kept. Feeding a derived γ mid-phase is dropped.
- **The basis text stops implying a window**: every INDEX_VALUE basis says "SW-UCB form"; it will say "no window
  (forgetting deferred: γ 1, recorded γ x on the calibrated detector)". Kept: a reader of "SW-UCB form" believes
  a window exists (the row's own consequence).
- **Ready rate recorded beside the index, proposals kept apart from refusals, shrunk toward the pool** (S4),
  feeding nothing this phase. Kept: R-a zeroes 11 patches, some only unfetched. Feeding it at once is dropped:
  S4's warning (a genuinely different patch pulled to the pool) and the proposals' mixing both need a phase of
  record first.
- **Screening yield recorded per patch, feeding nothing** (S-b). Kept: feeding it uses a compliance screen as an
  attention signal (pre-mortem iii); his.
- **Crowding stays declared unmeasured** (C-b). Kept: no proxy on the record measures arbitrage crowding rather
  than sector membership.
- **The effective patch count is left as computed** (2a1879a4), its vacuity printed each tick with the strongest
  link; whether the linkage moves is not asked here (a new number with its own measurement:
  `research/R-CL1409-taxonomy-importer.md`, 39 blocs at 0.70).
- **The tier grid stored as one report per phase** (T-a): a record build, no ruling.

**RECOMMENDATION: record every learner this phase, feed none, calibrate the detector.** Each tick: (1) the
change detector on each patch's yields with λ calibrated on that patch-set's shuffled yields at one false alarm
per patch per horizon, its alarm instants, and γ and the window from `derived_discount` on the instant count,
written to a learner report and the tick's output, AMBER only; (2) the ready rate per patch, shrunk toward the
pool, with P-R9 proposals counted apart; (3) the screening yield per patch; (4) the tier grid, one row per
phase; (5) the index basis says plainly that no window applies. At the phase boundary the report is read and
each feed (γ, ready rate, screening yield) is a ruling on its recorded figure.
**ALTERNATIVE:** feed the shrunk ready rate now (C-L13 met at once), everything else as recommended.

What the mechanism does that the check does not require (R3): it makes every learner's figure visible each tick
on calibrated inputs, so the boundary ruling decides on a phase of record, and it stops the index basis from
claiming a window it does not have. The contract rows ask for the feeds; the recommendation defers them on the
evidence, which is the departure he rules.

**Break-test (addendum 411's seven items):** *reused holdout / hindsight labels:* λ is calibrated on shuffled
yields (change removed), never on outcomes. *Small N per cell:* about 3 members a patch makes each daily yield a
coarse share; the calibration is per patch-set, not per patch. *Uncounted trials:* 14 options and refinements
above; the detector and the report are zero KC4. *Cost differences:* one ledger fold a tick (measured ~1 s).
*A settled ruling it re-opens:* none: the design rules the detector AMBER-only and γ "re-ruled at boundaries";
the hysteresis band and exploration cap stay CL-1392's. *An existing module it duplicates:* `change_detector`,
`derived_discount`, `gate_feedback`, `taxonomy` reused; the report is a report, the ledger stays the record.
*The other way (S5, S6):* forgetting on uncalibrated alarms is worse than none, which is why nothing is fed.

**Four-step: step 3 of 4**

*Dated correction to step 3, 2026-12-11 (session A15), before the pre-registration:* the calibration target
*"at most one alarm per patch over the horizon"* is wrong for the count it feeds: 43 patches each allowed one
false alarm give up to 43 alarm INSTANTS in a world with no change, and `derived_discount(43, 102)` would forget
(γ 0.84) where nothing changed. S1 counts instants across all arms and S6 calibrates to *"one false alarm in a
stationary scenario"* for the whole bandit, so the target is **at most one false-alarm instant across the patch
set over the horizon**, on the shuffled yields. The recommendation is otherwise unchanged.

## 9. Step 4: pre-registration (committed alone, before the gate)

Gate `scripts/mc_r_cl1408_1_detector.py`, committed ALONE after this section. It imports
`change_detector.page_hinkley_flags` with its shipped δ and `attention_index.derived_discount`; λ is passed in by
monkey-free re-implementation of the same statistic with λ as an argument (the shipped function fixes λ), and the
gate checks the two agree at λ 0.05 on every world before scoring.

**World** (one per draw; 43 patches; T = 102 ticks, step 1's counts). Members per patch m = 1 + a geometric draw
with mean 4 (chosen a priori to give step 1's median of 3; capped at 331, step 1's maximum). Each patch has a
true flag rate q drawn uniform on [0.05, 0.6] (chosen a priori), which at each tick jumps to a fresh draw with
probability ρ, swept {0, 0.005, 0.02} (chosen a priori: none, about one change per patch per 2 horizons, two per
horizon). The daily yield is Binomial(m, q)/m. True breakpoint instants = ticks on which any patch's q jumped.

**Policies.**
- **CAL (the recommendation, the twin):** λ = the smallest of 0.05 x 2^k, k = 0..10 (a priori grid) at which the
  detector run on each patch's yields SHUFFLED (a seeded permutation per patch) raises at most one alarm instant
  across the patch set; then run on the unshuffled yields; count alarm instants; γ from `derived_discount`.
- **SHIP:** λ 0.05 as shipped, alarm instants counted.
**Plants (R24), each must RED:**
- **P-SHIPPED** (CAL without the calibration, i.e. SHIP): at ρ = 0, mean alarm-instant density above 0.5.
- **P-SUM** (CAL counting the SUM of per-patch alarms instead of instants): at ρ = 0.02, mean |γ − γ_true|
  greater than CAL's, where γ_true = `derived_discount` on the true instants (γ 1 when none).
**Healthy twin:** CAL on the same worlds.

**Criteria, fixed now:**
- **K1** CAL at ρ = 0: mean alarm instants per world at most 2.
- **K2** both plants RED on every seed.
- **K3** at ρ = 0 and at ρ = 0.005, CAL's mean |γ − γ_true| is below SHIP's on every seed.
- **K4** the re-implemented statistic equals the shipped `page_hinkley_flags` at λ 0.05 in every world.
- **K5** reported, not judged: the share of true jumps of size at least 0.3 that CAL alarms on within 10 ticks,
  per ρ; the distribution of calibrated λ; CAL's mean γ per ρ.
Seeds 1408 and 20261211, and a fresh seed from the OS, printed; 200 worlds per seed and ρ.
**Prediction, fixed now:** K1-K4 hold. SHIP alarms on most ticks at every ρ (step 1 reproduced). CAL's
detection rate of real jumps is low (one false instant per horizon forces a high λ on coarse shares), so the
gate will show forgetting can be made honest but not sensitive on this data: the reason nothing is fed now.
A K1-K4 failure is recorded as found, and the recommendation is revisited in a new step 3, not tuned here.

## 10. Step 4: results (against the pre-registration 8f49324c)

Gate `scripts/mc_r_cl1408_1_detector.py` (a447ec8c, committed alone, unedited since; smoke-run on one world per
ρ for crashes before its commit, no criterion read), run 2026-12-11. Record
`artifacts/mc_r_cl1408_1/run_2026-12-11.txt` (stdout, with the full JSON). **RED: K2 failed on every seed**
(P-SUM did not RED); K1, K3 and K4 held on seeds 1408, 20261211 and fresh 2063853445.

| Seed | K1 | K2 | K3 | K4 | CAL alarm instants ρ 0 / .005 / .02 | SHIP alarm density | γ error CAL / SHIP at ρ 0 | CAL detects jumps ≥ 0.3 within 10 ticks, ρ .005 / .02 |
|---|---|---|---|---|---|---|---|---|
| 1408 | pass | **fail** | pass | pass | 0.16 / 1.99 / 4.03 | 0.990 | 0.004 / 0.249 | 0.1% / 0.3% |
| 20261211 | pass | **fail** | pass | pass | 0.18 / 1.88 / 4.29 | 0.990 | 0.003 / 0.249 | 0.5% / 0.4% |
| 2063853445 | pass | **fail** | pass | pass | 0.30 / 1.81 / 4.13 | 0.990 | 0.004 / 0.249 | 0.2% / 0.3% |

**Why K2 failed (found, not tuned).** P-SUM removes one guard, counting alarm instants instead of their sum.
At the calibrated λ (median 12.8, maximum 25.6, against the shipped 0.05) each patch alarms at most about once
in a horizon, so the sum and the instant count nearly coincide (γ error 0.1395 against 0.1414 at ρ 0.02, seed
20261211): the guard is immaterial once λ is calibrated, and only matters on an uncalibrated detector (step
1's 741 against 95). The plant tested a guard the recommendation does not need.

**What the gate does show, as predicted:** the shipped detector alarms on 99% of ticks in every world, with or
without change (P-SHIPPED RED; step 1 reproduced). Calibrated to one false alarm per horizon, it is honest under
no change (γ within 0.004 of the truth) but nearly blind: it catches 0.1-0.5% of real jumps of 0.3 or more
within ten ticks, because a coarse share of about three members leaves a high λ. At ρ 0.02 it under-reports
change (γ error 0.14 against the uncalibrated detector's 0.06, the uncalibrated one right by accident because
it alarms on every tick). **Forgetting can be made honest or sensitive on these yields, not both.**

**New step 3 (revisiting the recommendation, as the pre-registration requires):** the recommendation stands with
one change and one reason added. Change: "breakpoints counted as instants" stays as the correct reading of S1
but is no longer claimed as a guard. Reason: the gate shows the calibrated detector cannot see changes of
realistic size on yields of this coarseness, so a γ fed from it would be ~1 (no forgetting) whatever happens,
and an uncalibrated γ forgets on noise. The phase-boundary ruling on feeding γ should therefore also consider a
detector on a less coarse signal (the patch's recut pass rate or a pooled class yield), which this ask does not
build. Nothing else moves: record every learner, feed none, calibrate λ.

**Simulation leg:** scripts/mc_r_cl1408_1_detector.py (R24 literal: RED plants P-SHIPPED and P-SUM, P-SUM found
not to RED; GREEN twin CAL; the same seeded world per draw; fixed seeds 1408 and 20261211 and a fresh seed). It
covers the scenarios the sources raised: S1's count of instants (P-SUM), S2 and S3's calibration to a false-alarm
rate (CAL), S5's cost of overstated change (SHIP's γ error under no change), S6's one false alarm in a stationary
scenario (K1).

**Agreement:** the three legs agree that the shipped detector cannot feed the forgetting rate. On the store it
alarms on 95 of 102 days; in the gate it alarms on 99% of ticks with or without change. S2, S3 and S6 say a
threshold must be set by a false-alarm rate, and S5 says overstated change costs exploration. They DISAGREE on
whether calibration rescues it. S6 reports active detection helping when calibrated, but the gate finds the
calibrated detector blind to real jumps on three-member shares. S6's setting has richer per-arm signals, which is
the WHY, and it is why feeding γ is left to a boundary ruling on a less coarse signal.

## 11. Reconciliation (code, vault, research)

- **Code:** the six learners built and unwired; the detector's λ a priori; the ready rate recorded with
  proposals counted as not-ready; crowding held unmeasured by the tick's own note.
- **Vault:** the design's `forgetting_rate` (derived, AMBER-only detector, re-ruled at boundaries),
  `data_gate_feedback`, `screening_gate.loop_property`, `crowding_term`, `grid_with_tier_budget`; contract rows
  C-L3, C-L4, C-L5, C-L13, C-G4, C-O13, C-D11, C-D14.
- **Research:** S1 (instants, small density), S2/S3 (calibrate to a false-alarm rate), S4 (shrinkage and its
  cost), S5/S6 (overstated change costs; calibration needed).
- **Where they disagreed, and why:** an UNBUILT intent (the learners), and an assumption the measurement
  overturned: the design treats "derive γ from measured rotations" as available once the detector runs, and on
  these yields the detector measures noise or nothing.

Own measurement: derived from data, the live `data/prospecting/fabric_ledger.jsonl` and `gate_feedback.json`
(`research/data/R-CL1408/measure_detector_2026-12-11.txt`, `measure_terms_2026-12-11.txt`).

**Four-step: step 4 of 4**
