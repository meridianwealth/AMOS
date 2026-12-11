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
