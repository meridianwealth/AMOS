# R-CL1416-1 Q2 — is the cutover pre-registration re-ruled for power? By the four steps (F336 / CL-1416)

Session A11, worktree wt-A11, 2026-12-18. Cluster F336-CREATION-OFF-TABLE-SOURCE, row CL-1416. Handed by
amos-assistant on 2026-12-18: *"Do Q2's four steps as research. Bring me the Q2 ask only once ask_readiness
reads READY."* The same day, relaying Hussain: *"Q2 doesn't block the build. Build the O-B reader, then build
Q2's recommendation PROVISIONAL once its four steps read READY, then submit the F336 close."*

**The question, as the record leaves it (addendum 1757).** *"Still open: Q2, whether the cutover
pre-registration is re-ruled (the gate failed power criterion C2: a table 20% better cuts over only 0.53-0.55
of the time), which comes to him only with its own four-step note."*

**R2 check, before raising anything.** Q1 is ruled (B, addendum 1757) and is not re-asked. The pre-registration,
`data/prospecting/cutover_preregistration.md` (written 2026-09-01), says *"changing it after the phase starts is
a KC4-countable re-ruling, not an edit"*. No ruling on Q2 exists in the ledger (grep `R-CL1416` after addendum
1757: none).

**Route (R4), the defect claim with its file and quote.** The claim: the pre-registered rule is underpowered on
criterion (b). Its file: `research/R-CL1416-creation-sole-source.md` section 5, *"(a) is well powered (4,539
cells, 425 on the table), so it is (b) that fails C2"*, from gate `scripts/mc_r_cl1416_1_cutover_rule.py`
(d4d10c95).
- Step 1 (our own cached data) and step 3 (the provenance and its scope) answer it. The pre-registration words
  (b) as *"Edge-screen episodes on each source's candidates that found edge concentration meeting the screen's
  own recorded threshold, divided by episodes run. Measured from the trial registry + edge-screen records."* Gate
  d4d10c95 measured (b) as the timing judge's `final_pass` over judged strategies (its docstring: *"the timing
  judge's BG batches (`judgement_record.reconcile`) for strategies spawned in the window, final_pass over
  judged"*). That is the end of the pipeline, not the edge screen. The loop runs toll gate, then the screen, then
  pilot, holdout and judge (`scripts/loop_background.py` `run_cell_pipeline`: `toll gate` at line 5134, `screen:
  absent` at 5257, `pilot` at 5407, `holdout discipline` at 5451, `judged` at 5618).
- Clause (a) applies: two owners disagree on what (b) is, the pre-registration's words and the gate's
  operationalisation, and that disagreement is the finding. The gate is mine (A11, 2026-12-11). Its step-4
  pre-registration called the inputs a *"Stated proxy"* for the table, but it did not flag the (b) reading as a
  departure from the pre-registration's words. That was a miss, and it is named here.

**Four-step: step 1 of 4**

## 1. Step 1 — break EVERY option alone, on our stores

Measurement: `research/data/R-CL1416/q2_step1_measure.py`, read-only over the live stores
`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/` (`trials/kc4_pool.jsonl`, `loop_state/` judge stores,
`prospecting/targeting_table.json`), window 2026-10-01 to 2026-12-18. Output:
`research/data/R-CL1416/q2_step1_2026-12-18.txt`. Every figure below is quoted from it (derived from data, store
named). Stated proxy (R1): today's table (101 rows, 2026-12-18) stands in for each tick's, as in gate d4d10c95.

### 1.0 Criterion (b), read two ways

| Reading | Incumbent | Table | Per-source N to tell a table 20% better (one-sided, α 0.05, power 0.80) |
|---|---|---|---|
| b_judge, the gate's: timing-judge `final_pass` over judged strategies | 7 of 2,055 (0.0034) | 0 of 180 | **99,346** |
| b_screen, the words: RESOLVED `SCREEN-` episodes, edge present over run, both screen versions | 8,927 of 12,717 (0.702) | 935 of 1,184 (0.790) | **109** |
| b_screen, sign-rule screen only | 8,643 of 11,461 (0.754) | 918 of 1,099 (0.835) | — |
| b_screen, calibrated screen only (CL-22 / R-CL22-1, `p=... edge present at level 0.050`) | 284 of 1,256 (0.226) | 17 of 85 (0.200) | 1,129 |

0 screen episodes in the window are unclassified. The N column uses the normal-approximation two-proportion
formula (Fleiss, Levin and Paik, *Statistical Methods for Rates and Proportions*, 3rd ed. 2003, ch. 4; chosen a
priori as the textbook sample-size formula). It sizes the problem and is not the gate.

**What this shows.** Under the pre-registration's own words, (b) is a high-rate event and the table's N over 79
days (1,184) is about ten times what a 20% difference needs. The power failure of gate d4d10c95 belongs to the
judge reading. At 2,055 judged strategies in 79 days, that reading needs about 99,000 per source, decades of the
loop's current rate.

**A second finding on the way: the screen changed mid-phase.** The calibrated screen (CL-22, R-CL22-1) resolves
its first episodes in December (1,256 in the window, all dated 2026-12). Its present rate is about a third of the
sign rule's (0.226 against 0.754). Both sources ran under both versions on the same days, so the comparison is
within-period. But the version mix differs slightly by source: the calibrated screen is 7.2% of the table's
episodes (85 of 1,184) and 9.9% of the incumbent's (1,256 of 12,717). A pooled rate therefore carries a small mix
effect in the table's favour. Its size is measured in step 4.

### 1.1 Each option, broken alone

**Q-0 — no re-ruling: the pre-registration stands as written, and (b) is measured by its words (screen
episodes), correcting gate d4d10c95's reading.**
- Holds: it changes nothing the pre-registration says, so it is not a KC4-counted re-ruling. It re-opens no
  ruling (Q3, addendum 163; Q1 = B, addendum 1757). Under the words, (b) is powered at our N (1.0).
- Breaks: (i) **Hindsight.** The reading is being chosen after seeing that the table is ABOVE the incumbent
  under it (0.790 against 0.702) and that the judge reading would be uninformative. The defence is structural:
  the words were written on 2026-09-01, and the judge reading was never pre-registered anywhere. It was this
  gate's own operationalisation. Even so, a successor must be able to see that the switch was made AFTER the
  look, so this is stated here and in the ask. (ii) **The mid-phase screen change** (1.0) means "the screen's own
  recorded threshold" is two thresholds within one phase. The words do not say how to pool across a version
  change. (iii) The earlier C2 FAIL result was put to Hussain (addendum 1757). It must be corrected in place by a
  dated note in the earlier note (S6), not dropped silently. (iv) (a)'s measure also moved mid-phase (contract
  note 5.2 (b), release r20261207). That is not Q2's question, but it rides on the same boundary read.

**Q-1 — re-rule: keep the judge reading of (b) and lengthen its window (pool (b) over several phases).**
- Holds: the judge's `final_pass` is closer to "what creation is for" than a screen pass.
- Breaks: (i) At 99,346 per source and about 26 judged strategies a day (2,055 in 79 days), the table's share
  (180 in 79 days) reaches 99,346 in over a century. No window length rescues it. (ii) It is a KC4-counted
  re-ruling of a rule whose words were never the problem.

**Q-2 — re-rule: replace the bare `>=` on (b) with a non-inferiority interval (cut over unless the table is
credibly worse by a margin).**
- Holds: it is S5's and S7-S9's direction (an interval, not two point estimates).
- Breaks: (i) It needs a NEW NUMBER, the margin, in a decision path that moves creation's universe. That is a
  drill step-6 STOP class, and a governance call (S10). (ii) Under the judge reading, an interval around 0 of 180
  is so wide that it passes almost any table, so C1 would fail instead of C2. (iii) Under the screen reading it is
  not needed for power (1.0).

**Q-3 — re-rule: drop (b) and cut over on (a) alone.**
- Breaks: (i) It removes half of Q3's ruled comparison (addendum 163 names both criteria), so it re-opens a
  settled ruling. (ii) (a) alone is the measure the table is currently WORSE on (0.565 against 0.738 at
  2026-12-11, `research/R-CL1416-creation-sole-source.md` section 5).

**Q-4 — Q-0 plus a version-stratified read of (b): each source's (b) is pooled across screen versions with
weights common to both sources (the incumbent's version mix), so a version change cannot favour either source.**
- Holds: it closes Q-0's break (ii) without a new number. The weights are the phase's own episode counts. It
  stays inside the words: "the screen's own recorded threshold" is applied per episode, by the version that ran
  it.
- Breaks: (i) It is an interpretation of "divided by episodes run". A pooled rate is the literal reading, and
  standardising is an addition, so it would be a KC4-counted clarification. It must be put to Hussain as such,
  not slipped in. (ii) Where one source has very few episodes of a version (the table's 85 calibrated), the
  stratified rate leans on a small cell. N per cell is reported.

### 1.2 Step-1 summary (no recommendation yet; that is step 3)

The power failure that Q2 asks about is not a property of the pre-registered rule. It belongs to the reading of
(b) that gate d4d10c95 used, which the pre-registration does not contain. Q-1, Q-2 and Q-3 each break on our
stores, Q-1 fatally. Q-0 and Q-4 survive with stated breaks: hindsight (Q-0 (i)), and the mid-phase screen
change, which Q-4 closes at the cost of a stated clarification.

**Four-step: step 2 of 4**

## 2. Step 2 — research at each break, graded, quoted

One research leg (2026-12-18) fetched the sources below. **Depth is stated per row.** Its quotes came through the
fetch tool's extractor (at most 125 characters each). Rows marked NOT READ carry no quote and are NOT USED.
Earlier graded sources on this row (S1-S9 of `research/R-CL1416-creation-sole-source.md` section 2) stand, and
are cited where they bear.

| Grade | # | Source | Seller / funder | Depth | Verbatim | Bears on |
|---|---|---|---|---|---|---|
| A | T1 | Goldacre B, Drysdale H, Dale A, et al., "COMPare: a prospective cohort study correcting and monitoring 58 misreported trials in real time", Trials 2019;20:118, https://pmc.ncbi.nlm.nih.gov/articles/PMC6375128/ | Laura and John Arnold Foundation; BG earns from writing on the misuse of science | full text (PMC XML) | an openly declared switch counts as correct: *"these outcomes were classified as correctly reported"*; abstract: *"mean 76% correctly reported, journal range 25-96%"* (primary outcomes) | Q-0 (i), Q-0 (iii): the defect is the UNDECLARED switch. Gate d4d10c95's (b) was an undeclared departure from the pre-registered words. Returning to the words, and declaring both the departure and the return, is the reporting this study scores as correct |
| A, ARGUES THE OTHER WAY | T2 | Baker SG, Kramer BS, "A perfect correlate does not a surrogate make", BMC Med Res Methodol 2003;3:16, https://pmc.ncbi.nlm.nih.gov/articles/PMC212489/ | none stated | full text | *"Thus the potential surrogate endpoints give the wrong inference."*; *"one cannot rely on the potential surrogate endpoint for valid inference about the true endpoint"* | Against Q-0 and Q-4: a screen pass is an upstream measure, and a table that wins on screen passes need not win on the judge's final pass. Scope: a constructed counter-example, not a failure rate |
| B | T3 | SAS Institute, SAS/STAT User's Guide, "The STDRATE Procedure: Direct Standardization", https://support.sas.com/documentation/cdl/en/statug/66859/HTML/default/statug_stdrate_details14.htm | SAS Institute, documenting the software it sells | full text (vendor specification) | *"the standardized rate of a study group as the weighted average of stratum-specific rates in the study population"* | Q-4: direct standardisation, one shared mix weighting both groups. A method definition, with no evidence of performance |
| — | T4 | Fleming TR, DeMets DL, "Surrogate end points in clinical trials: are we being misled?", Ann Intern Med 1996;125:605-13 | — | NOT READ (paywalled, 403) | — | NOT USED. T2 stands in for the opposing view |
| — | T5 | Mantel N, Haenszel W, JNCI 1959;22:719-48 | — | NOT READ | — | NOT USED |
| A | T6 | Nosek BA, Ebersole CR, DeHaven AC, Mellor DT, "The preregistration revolution", PNAS 2018, https://pmc.ncbi.nlm.nih.gov/articles/PMC5856500/ (S1 of research/R-CL1416-creation-sole-source.md) | Center for Open Science | full text, read for the earlier note (its re-fetch record R-CL1416-creation-sole-source.refetch.json) | S1, earlier note: preregistration *"does not eliminate the possibility of poor statistical practices, but it does make them detectable."* | Q-0 (i): the switch-after-look is made detectable by stating it, not removed |

**At each break:**
- **Q-0 (i), hindsight.** T1 (A) puts the defect in the undeclared switch. The judge reading was never
  pre-registered: it was this gate's undeclared operationalisation. Q-0 is a return to the declared outcome,
  stated with the look that preceded it. T6/S1 (A): stating the switch makes it detectable. Neither source makes
  the return free of hindsight. The record must show the order: look, then switch.
- **Q-0 and Q-4 against T2, the surrogate objection (A, argues the other way).** This is the strongest point
  against. A screen pass is upstream of what creation exists to produce. But the objection lands on the 2026-09-01
  pre-registration's choice of (b), ruled under Q3 in addendum 163, not on Q2. Q2 asks about power, not about
  whether (b) is the right end point. Re-ruling (b) to the judge's pass would fail on power (step 1, Q-1). The
  surrogate risk is therefore carried to the ask as a stated limit and is not resolved here: a screen-pass win is
  not evidence of a final-pass win.
- **Q-4, standardisation.** T3 (B, a vendor) defines the method. It gives the shape, not the decision. N per cell
  is the stated cost (step 1, Q-4 (ii)).
- **Q-2, an interval.** S5, S7-S9 of the earlier note support intervals over two point estimates in general.
  Under the words, step 1 shows (b) does not need one for power. Step 4 tests whether the point-estimate rule
  holds C1 and C2 under the words.

**Nothing found supports Q-1 or Q-3.** No source here bears on them beyond step 1's measurements, which break
both.

**Four-step: step 3 of 4**

## 3. Step 3 — refine, and the recommendation

**Refinement.** No option is added. Q-1 and Q-3 break on our stores (step 1), and Q-2 adds a new number that step
1 shows (b) does not need under its words. Q-0 and Q-4 remain. Q-4 is Q-0 with one stated clarification, so the
choice is whether the clarification is needed. Step 4's C4 measures that.

**Pooling, fixed before any prediction.** Each criterion is computed over the full phase per source, as the
pre-registration says. For Q-4, the weights are the incumbent's own version counts over the phase, applied to
both sources. No other stratum is added: not class, not interval, not tier.

**RECOMMENDATION: Q-4. Do not re-rule the cutover pre-registration for power.**
1. Measure (b) by its 2026-09-01 words: RESOLVED edge-screen episodes, present over run, from the trial registry.
   Gate d4d10c95's judge reading is withdrawn as an undeclared departure, corrected in place in
   `research/R-CL1416-creation-sole-source.md` by a dated note (S6).
2. Because the screen changed mid-phase (CL-22, R-CL22-1), each source's (b) is standardised to the incumbent's
   screen-version mix. This is a KC4-counted clarification of "divided by episodes run", put to Hussain as such.
   It is not a change to the rule, the criteria or the tie policy.

Reasons, each from steps 1 and 2:
- Under its words, (b) is powered at our N: about 109 per source is needed and the table has 1,184 in the window
  (step 1, 1.0). Under the judge reading, no window rescues it (Q-1 (i)).
- It re-opens nothing. Q3 (addendum 163), Q1 = B (addendum 1757) and the pre-registered rule stand.
- It is the reporting T1 (A) scores as correct: the departure and the return are both declared.
- The stratification removes a version-mix effect that would otherwise favour the table (step 1, 1.0), with no
  new number.

**Stated limits, carried into the ask:**
- **Hindsight** (Q-0 (i)): the reading was chosen after the look. The look and the switch are both on the record
  with their order.
- **Surrogate** (T2, A, argues the other way): a table that wins on screen passes is not shown to win on final
  passes. That is a property of the ruled (b), not of Q2. It is named, not solved.
- **What the proxy read says now:** under the words, the table is above the incumbent on (b) (0.790 against
  0.702 pooled, step 1). It was below on (a) at 2026-12-11 (0.565 against 0.738). If (a) holds, the rule holds
  the table in shadow at the 2027-01-01 boundary whatever Q2's answer. Q2 changes what a future boundary can
  detect. On today's proxy, it does not change the first boundary's outcome.

**What would be built PROVISIONAL on this recommendation (no build before step 4 reads):** the comparison's (b)
reader, which counts screen episodes, classifies them by the verdict each version records, and standardises to
the incumbent's mix. It lives beside the O-B reader, so the boundary comparison (G3 of
`research/R-CL1416-ob-reader.md`) has a ruled-shape input when it is built.

**Four-step: step 4 of 4**

## 4. Step 4 — pre-registration

Written and committed BEFORE the gate is written into the tree or run. The gate,
`scripts/mc_r_cl1416_2_b_reading.py`, is committed alone after this, then run, and the results cite this commit.
Nothing here changes the 2026-09-01 rule or C1-C3 of the earlier gate. This step tests the recommended READING
of (b) against them.

**Question.** At our scale, with (b) read by the pre-registration's words (edge-screen episodes, present over
run), does the 2026-09-01 rule tell a better table from a worse one? And does the mid-phase screen change bias
the pooled read toward either source?

**Inputs, measured by the gate at run time from the live stores, read-only (derived from data):**
- (a) exactly as gate d4d10c95 measured it: `data/loop_state/bg_data_gate.json` records.
- (b) `data/trials/kc4_pool.jsonl` RESOLVED `SCREEN-` episodes, 2026-10-01 to the run day, classified by
  `q2_step1_measure.verdict`, per screen version (sign, calibrated). Incumbent = every episode, table = episodes
  whose instrument is on today's table (`row_symbols` / `lookup`).
- **Stated proxy (R1):** today's table stands in for each tick's, as before. The inputs SIZE the simulation (N,
  base rate and version mix). They are not the cutover read.

**Simulation (chosen a priori, the earlier gate's design kept).** One phase is 92 days. N for (b) is the
window's N per source and version, scaled by 92 over the window's days. N for (a) is the record count. The
table's true rate is the incumbent's measured rate × (1 + d), per criterion and per version, for d in {-0.20,
-0.10, 0, +0.10, +0.20}. Binomial draws, with overlap counted for both sources. 2,000 phases per (seed, d).
Seeds: fixed 1416 and 1712, plus a fresh seed, the run day as YYYYMMDD. Two reads of (b) are scored on the same
draws:
- **R-pooled (Q-0):** present over run, pooled across versions per source.
- **R-std (Q-4):** each source's per-version rate, weighted by the INCUMBENT's version mix (direct
  standardisation, the weights being the phase's own counts).

**Criteria, fixed now (C1-C3 as before, chosen a priori in 6081706c; C4 new, chosen a priori):**
- **C1, discrimination:** P(cutover | table 20% worse on both) <= 0.05, on every seed.
- **C2, power:** P(cutover | table 20% better on both) >= 0.80, on every seed.
- **C3, the equal case:** P(cutover | equal) is REPORTED with no threshold.
- **C4, mix bias:** with the table EQUAL to the incumbent on both criteria within each version, but carrying its
  own measured version mix, P(the (b) leg alone passes) is REPORTED for each read. The stratified read must
  land within 0.05 of 0.5, the tie policy's own value for one criterion. The pooled read's departure from it is
  the mix effect, reported and not thresholded.
- **PASS** for a read means C1 and C2 hold on every seed (and, for R-std, C4). **RED plant** `--plant-judge`
  scores the earlier judge reading of (b) on the same harness: it must FAIL C2 on every seed, reproducing gate
  d4d10c95. If it does not, the harness is not the one that failed, and its result is void.

**What each outcome means for the ask, stated before the run.**
- **R-pooled and R-std both PASS:** the recommendation is taken as in step 3, and the pre-registration needs no
  power re-ruling. The C4 report decides whether the stratified clarification is worth his ruling, or whether
  the pooled words suffice.
- **Only R-std passes:** the ask carries the clarification as necessary, not optional.
- **Neither passes:** (b) under its words is also underpowered. Q2 goes to him as a genuine re-ruling question,
  with Q-2 (an interval) as the live option and its margin as a new number to rule.
- **The RED plant passes C2:** the harness is wrong. Fix it before any read.

## 5. Results of the pre-registered gate (pre-registration fca84d24, gate 41e118d1)

Run 2026-12-18. Commands: `py -3.14 scripts/mc_r_cl1416_2_b_reading.py --live <live root> --fresh 20261218`,
and the same with `--plant-judge`. Records: `artifacts/gates/r_cl1416_2_b_reading_2026-12-18.json` and
`artifacts/gates/r_cl1416_2_b_reading_2026-12-18_plant_judge.json`. Window 2026-10-01 to 2026-12-18, 79 days.

**Measured inputs (derived from data, the live stores, 2026-12-18):**
- (a): incumbent 0.709 of 4,540 cells, table 0.639 of 360.
- (b), sign-rule screen: incumbent 8,643 of 11,461 (0.754), table 918 of 1,099 (0.835).
- (b), calibrated screen: incumbent 284 of 1,256 (0.226), table 17 of 85 (0.200).

**Outcome: R-pooled PASS, R-std PASS. RED plant RED-AS-EXPECTED.**

| Seed | Read | P(cut), d = -0.20 (C1 ≤ 0.05) | P(cut), d = 0 (C3, reported) | P(cut), d = +0.20 (C2 ≥ 0.80) | C4: (b) leg passes at equal |
|---|---|---|---|---|---|
| 1416 | R-pooled | 0.000 | 0.468 | 1.000 | 0.910 |
| 1416 | R-std | 0.000 | 0.266 | 1.000 | 0.519 |
| 1712 | R-pooled | 0.000 | 0.458 | 1.000 | 0.895 |
| 1712 | R-std | 0.000 | 0.261 | 1.000 | 0.508 |
| 20261218 | R-pooled | 0.000 | 0.470 | 1.000 | 0.908 |
| 20261218 | R-std | 0.000 | 0.263 | 1.000 | 0.494 |

**RED plant (b read as the judge's final_pass):** P(cut | +0.20) is 0.532, 0.526 and 0.535, failing C2 on every
seed. That reproduces gate d4d10c95 (0.53-0.55), so the harness is the one that failed.

**What this does to the recommendation, as section 4 said before the run.** Both reads pass, so the
pre-registration needs no power re-ruling. Under its words, (b) tells a 20%-better table from a 20%-worse one on
every seed. **C4 decides the clarification.** Pooled, an EQUAL table passes the (b) leg about 0.90 of the time,
because its episodes ran less under the stricter calibrated screen. That is a version-mix effect, not the table
being better. Standardised, it passes 0.49-0.52, the tie policy's own value. The clarification is therefore
needed in substance, not just tidy: without it, the screen change hands the table its (b) leg.
**RECOMMENDATION Q-4 stands.**

**The proxy read today, stated because it was measured (NOT the cutover read):** the table is below on (a)
(0.639 against 0.709) and, standardised, about level on (b). On this proxy the 2027-01-01 boundary holds the table
in shadow under either read.

**The ask (R-CL1416-1 Q2), for Hussain through amos-assistant:** should the 2026-09-01 cutover pre-registration be
re-ruled for power? Recommendation: no. Measure (b) by its words, edge-screen episodes present over run.
Standardise each source's (b) to the incumbent's screen-version mix, a KC4-counted clarification of "divided by
episodes run". Stated limits: hindsight, since the reading was chosen after the look (section 1, Q-0 (i)); and
the surrogate objection (T2), since a screen-pass win is not a final-pass win.

The ask rests on these files:
- research/data/R-CL1416/q2_step1_2026-12-18.txt
- artifacts/gates/r_cl1416_2_b_reading_2026-12-18.json
- artifacts/gates/r_cl1416_2_b_reading_2026-12-18_plant_judge.json

**Simulation leg:** scripts/mc_r_cl1416_2_b_reading.py

**Agreement:** the store measurement (step 1), the gate (section 5) and the pre-registration's own words agree:
(b) read by its words is powered at our N, and the earlier C2 failure belongs to the judge reading. They DISAGREE
in one place, carried as a stated limit: the research (T2, A) says an upstream screen pass need not predict the
end point, and nothing in our stores yet measures whether the table's screen-pass lead carries to final passes
(the table's judge record is 0 of 180, which no test at this N can read).
