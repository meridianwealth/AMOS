# R-CL910: ARCH-06 §18's registration discipline, recorded and neither complete nor enforced

Session A15, worktree wt-A15, 2026-11-20. Cluster F243-SECTION18-REGISTRATION-UNENFORCED (CL-910).
The residue of F24 / CL-99: read `research/R-CL99-section18-registration-record.md` (A5) and ledger
addendum 1373 first. This note does not repeat them.

The hand is research only. CL-910's ruling cell reads YES, so the cluster holds no claim and nothing a
ruling gates is built. Five asks go to Hussain through amos-assistant: R-CL99-1 to R-CL99-5. Each owes
the four steps in strict order, one commit each. **Step 1 is every option, broken alone on
our stores** (sections 0 to 6, commit d275dcca). Step 2, the research at each break, follows it
(sections 7 to 11). The options the research and the refining added are broken on the stores in
sections 12 and 13. Step 3, the refined set and the recommendation, is sections 14 and 15. Step 4 is the
pre-registration (section 16), the gate committed alone, and its results (section 17).

All four steps are done. The recommendation after step 4, and each ask as it would be put, are in
section 19. Section 18 corrects an error in step 1 that step 4 found.

Measured by `research/measure_cl910_options.py`, read-only, on the live stores at
`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`. The record is
`artifacts/cl910_options/step1_run1.json`. Every figure below is **derived from data** and names its
store, unless it says otherwise.

## 0. Dispositions already on the record (R2)

Checked before any option was written, so that nothing settled is re-asked.

| Ask | What the record already holds | Effect on the ask |
|---|---|---|
| R-CL99-1 | Addendum 665, CL-65 decision 2, Hussain: *"ratified."* The SESOI *"labels a test as confirmatory or exploratory and plans how much evidence we need. It is never a pass mark."* | The effect size for §18's power is ruled for a strategy. It is not ruled for a creation batch. The ask stands, narrowed to that. |
| R-CL99-3 | `adaptive_apex/governance/ruling_register.py`, R-KILL-2's answer, IN_FORCE: *"Significance level ALPHA = 0.05. The comparison pool `k` is EVERY CONFIGURATION COMPARED IN THE RUN"*. | A scalar fixed before the result exists and is ruled. A5's note said none does. See section 3. |
| R-CL99-5 | Addendum 665, same note: *"no single-instrument strategy can reach confirmatory power at the SESOI (59 to 2,093 holdout years), so whether §18's label applies to new strategies only is owed a ruling."* No later entry answers it (searched `MILESTONE_LEDGER.md` and the vault register for the phrase and for §18's promotion clause, 2026-11-20). | The ask is not new. It is the ruling owed since 2026-10-09, and R-CL99-5 must be put as that question. |
| R-CL99-2, R-CL99-4 | Nothing found. | Stand as asked. |

`adaptive_apex/research/sesoi.py` records the same conflict in its own docstring: *"§18 also says an
exploratory result 'cannot promote an edge through section 19'; the ruling says the SESOI label is
'never a pass mark'. Read together, every single-instrument strategy is exploratory at the SESOI ...
so wiring §18's clause would close promotion for the whole book. That is an architecture question
(§51's route), not a build"*.

## 1. Step 1, R-CL99-1: which effect size is registered for a creation batch

**The stores.** `data/trials/kc4_pool.jsonl` holds 237,064 rows and 7,188 registered held-out batches
(4,254 daily, 2,925 intraday, 9 with no series named). `data/tester/t2_status.json` (as of 2026-11-20)
holds 49 strategies, 46 with a SESOI block. `data/loop_state/bg_passes.jsonl` holds 57 passes, 34 of
them with a dated holdout window (median 8.91 calendar years).

| Option | What it is | Broken on the stores |
|---|---|---|
| **1a. None (in force)** | Power is unknowable. The row states the Sharpe the window detects. Label UNMEASURED. | Every one of the 7,188 batches would read UNMEASURED, so the label never separates one batch from another. It is honest and it carries no information beyond the window's length. |
| **1b. The SESOI at the pilot size** (A5's untested recommendation) | `sesoi.sesoi_annual` with the all-in cost at the £25 pilot. | Breaks three ways. (i) The ruling forbids the basis: addendum 665 decision 3, *"The £25 pilot cost is a label that never decides"*, and its break-test found the pilot *"blind to a 3x spread error"*. (ii) No trade profile: `sesoi.family_profile` reads `<family>@1d` only, and 19 of 35 ruled families have none. 444 of 7,188 batches sit in a family with no profile, and all 2,925 intraday batches would be handed a daily profile. (iii) At T2 today 35 of 46 strategies read UNMEASURED and all 35 name *"a measured trade profile"* as missing. |
| **1c. The SESOI at the framework's size** (as T2 computes it) | The ratified formula, unchanged, computed at registration. | The same profile break as 1b (ii) and (iii). Where it does compute it says one thing: of the 11 strategies T2 measures, power runs from 0.005 to 0.72 and none reaches 0.80. They need 3.3 to 337 years. Applied to the 34 dated passes at addendum 665's medians, the highest power is 0.34 at one hypothesis and 0.03 at the judge's own count. So every batch reads EXPLORATORY or UNMEASURED. The option is computable for about half the book and its answer is known in advance. |
| **1d. The window's sensitivity only** (Lakens's fallback, what `detectable_effect` already writes) | No effect size is registered. The row states the smallest Sharpe detectable at 0.80 power. | Already built in 35a9a676. On the 34 dated passes the median detectable annual Sharpe is 0.83 at one hypothesis. It is the same state as 1a with one more number, and §18's `detection_power` stays unpopulated, so §18's *"not registered until all four are populated"* is not met. |
| **1e. One estate-wide effect size, fixed a priori** | A single registered Sharpe for every batch. | No such figure is ruled. Any value chosen now is chosen after 237,064 pool rows were seen. The 11 measured SESOIs span 0.21 to 2.16, a factor of ten, so one figure is wrong for most of the book by construction. |

**What step 1 shows for this ask.** No option makes a creation batch CONFIRMATORY. The choice is
between a label that always reads UNMEASURED (1a, 1d) and one that always reads EXPLORATORY where it
computes (1c). That is why R-CL99-5 cannot be put separately from this ask.

## 2. R-CL99-2: dating and marking a mechanism ruled after its family's first trial

**The stores carry three dates and only one is a clock.**

| Source | What its date is | Evidence |
|---|---|---|
| The pool's `date` | The data's date for a replayed or intraday trial. | First `date` of `breakout` is `2022-01-16 20:00`. The loop began in 2026. |
| The prediction ledger's `run_on` | The data's date in continuous mode. | `scripts/loop_background.py`: `cell_run_on = data_date if args.continuous else run_on`. 16 rows carry `2026-08-28 15:30`, the last bar of an 8h series. |
| The progress ledger's `t` | A wall clock, minted by the run (`adaptive_apex/research/loop_record.py` `stamp`). | 212,705 of 490,730 rows carry it. The first is 2026-10-13T00:50:31Z, at line 278,023. Earlier rows have file order and no time. |

**A defect in the new record, found here.** `registration_record.build` takes `registered_on=run_on`,
and `judge_survivor` is handed the cell's `run_on`. In continuous mode that is the data's date. So the
record 35a9a676 writes is not dated by a clock either, and it cannot date a registration against a
ruling. It is not yet live, so no row is wrong today. Logged with this note's hand-off, not fixed here.

**The 35 ruled families, each family's ruling dated by the first commit of
`adaptive_apex/research/family_mechanism.py` that holds its key:**

| Reading | Families |
|---|---|
| Ruled before its first trial, by the wall clock | 5 (`abnormal_drop`, `abnormal_fall_fx`, `aux_extreme`, `opex_week`, `rsi2_trend`) |
| Ruled AFTER its first trial, by the wall clock | 3 (`lead_lag`, `low_vol_rank`, `volume_spike`) |
| Ruled AFTER its first trial: the trial predates the clock and the ruling is later than the clock's start | 5 (`rsi_reversion`, `stoch_rsi`, `stretch_reversion`, `ts_momentum`, `vcp`) |
| UNDATED: the first trial and the ruling both predate the clock | 15 |
| UNDATED: on the pool only, no progress row | 1 (`buy_and_hold`) |
| No trial on any store | 6 |

So 8 of 35 are ruled after on the record, 5 before, and 16 cannot be dated by anything the stores
hold. A5's range was 6 to 22 ruled after, read from the pool's `date`. The clock narrows the proven
part and shows the rest is not recoverable from the stores.

| Option | What it is | Broken on the stores |
|---|---|---|
| **2a. Nothing (in force)** | No mark. | P1.2 stays ABSENT. 8 families are provably ex post and nothing says so. `buy_and_hold` holds 34 of the 57 passes and is one of the undated. |
| **2b. A wall-clock field on the pool row** (A5's suggestion) | `Trial` gains a time. | The pool is the deflation count's source and its row has a closed set of columns (`trial_registry`: *"Closed: a field absent from a row is a question never asked"*). A new column is a schema version for 237,064 rows that will never carry it. It dates nothing before the day it lands. It also duplicates a clock the estate already mints. |
| **2c. The run's own stamp on the registration row** | `_registration_record` already sits under `loop_record`'s journal. The row carries `stamp()`: `t`, `run_id`, `seq`. | Reuses the estate's one clock owner. No pool change. Fixes the defect above. Like 2b it dates nothing before it lands. |
| **2d. Ruling dates as data in `family_mechanism.py`** | Each family's entry carries its ruling date and the commit. | The dates exist only in comments and in git today. 35 keys resolve to 8 distinct commits, all recoverable (measured). A date typed by hand can drift from git, so the build needs a test that reads git. |
| **2e. Mark the past from the record, once** | A dated table: each family RULED_BEFORE, RULED_AFTER or UNDATED, with its evidence. | 16 families must be written UNDATED. R4 clause (c) applies: an undated family is not a family ruled before. The mark for those 16 is a ruling: treat as ex post (conservative), or leave undated. |
| **2f. Mark on the judged row at judgement** | The pass row says whether its family's mechanism preceded its first trial. | Needs 2c or 2d and 2e to exist first. Alone it has nothing to read. |

## 3. R-CL99-3: the deflated threshold

A5's reading, in force: recorded as unknowable, because *"R-KILL-1's test has no scalar bar before the
result"*. **That reading does not survive the record.** Two scalars are fixed before any result.

| Option | What it is | Broken on the stores |
|---|---|---|
| **3a. Unknowable (in force)** | The field stays a blocking null. | The null BLOCKS a claim, so `fully_populated` is false on every row for ever and §18's *"not registered until all four are populated"* can never be met. And its stated reason is contradicted by R-KILL-2's ruled level. |
| **3b. FIX4 §3.1's own threshold** | The decision record that wrote §18's amendment defines it: *"The significance threshold applied to any hypothesis shall be deflated for k_eff"*, with a table. The table is a two-sided Bonferroni z: this script reproduces its 3.8, 6.6, 9.1 and 12.1 years at k = 1, 5, 20, 100 exactly. | Computable at registration from the count alone. At today's counts it reads z = 4.50 over the 7,188 batches and z = 5.19 over the 237,064 pool rows. It is NOT the bar the judge applies, which is the SPA. A reader could take it for the judge's bar. It uses the nominal count, which FIX4 itself calls *"conservative, and wrong in the safe direction"*. |
| **3c. The ruled SPA level** | `deflated_threshold` = the SPA's level 0.05, with the pool rule and the count at registration. The deflation is inside the test's null. | Ruled, scalar, fixed before the result, and it is the bar the judge really applies. It is the same 0.05 on every row, so it never moves with the count. §18's words are *"after multiple-testing deflation for k_eff"*, and a constant does not show a deflation. |
| **3d. Both, each named** | The row carries the SPA level as the bar in force and FIX4's z as the deflation the count implies. | Two figures in one field invite averaging. Each must carry its basis text, as `k_eff_at_registration` already does. |
| **3e. Amend §18's wording under §51** | The field becomes "the test, its level and the count at registration". | An architecture amendment for a field that 3c or 3d already satisfies in the section's present words. Slowest route, and it changes the check rather than building to it. |

## 4. R-CL99-4: protocol items P1.1 and P1.2

`config/protocol_reference.yaml` today: P1.1 names `governance/hypothesis_registry.py` and
`research/family_mechanism.py`. P1.2 names `governance/hypothesis_registry.py` and
`research/trial_registry.py`. Both have `exercise: null`. The live reach census (2026-11-20, 123
unreached) still lists `hypothesis_registry.py`, because 35a9a676 is not adopted. The record's store
does not exist on the live tree yet.

| Option | What it is | Broken on the stores |
|---|---|---|
| **4a. Leave the map (in force)** | P1.1 and P1.2 unchanged. | Both read without an exercise, so neither can grade PRESENT whatever is built. P1.1's note still says the registry is unreached, which stops being true at adoption. |
| **4b. P1.1 names the record and a planted exercise** | As asked. | P1.1's own words are a mechanism *"registered and dated BEFORE its first backtest, that the judge reads"*. The record is not read by the judge (`"gates": False`) and is not dated by a clock (section 2). Naming it today would grade PRESENT on a record that meets neither clause. The exercise must plant both. |
| **4c. P1.1 and P1.2 together, after the builds** | P1.2 names the ex-post mark. Both change in one act, after R-CL99-2 is built. | Nothing to name for P1.2 until 2c to 2e exist. Correct order, and it waits. |
| **4d. Correct the stale note only, now** | P1.1's note is dated; nothing else moves. | A map edit is a check repair and its own act (R3). It grades nothing. Smallest honest step. |

## 5. R-CL99-5: may an exploratory label refuse a promotion through §19

This is the ruling owed since 2026-10-09 (section 0).

| Option | What it is | Broken on the stores |
|---|---|---|
| **5a. No refusal (in force)** | The label is carried and read by nothing. Ratified: *"It is never a pass mark."* | §18's clause *"cannot promote an edge through section 19"* is unbuilt. Every result still carries confirmatory weight by omission, which is the fault. |
| **5b. Refuse every exploratory hypothesis** | §18 as written. | Refuses the whole book. T2 today: 0 CONFIRMATORY of 46 (11 EXPLORATORY, 35 UNMEASURED). Of the 57 recorded passes, 0 would be confirmatory: 34 EXPLORATORY and 23 with no dated window. It also re-opens a ratified ruling (*"never a pass mark"*). |
| **5c. New strategies only** | The question addendum 665 left owed. Existing strategies keep their route. | Every new batch is EXPLORATORY or UNMEASURED too (section 1), so "new only" closes creation instead of the book. It does not differ from 5b for anything spawned after the ruling. |
| **5d. Refuse UNMEASURED too** | A label that could not be computed blocks. | 35 of 46 at T2 are UNMEASURED for a missing family profile, which is a gap in our artifact and says nothing about the strategy. R4 clause (c) cuts both ways: the absence of a measurement is not a failed one. |
| **5e. Carry the label onto the promotion record and require it to be shown** | No refusal. A §19 promotion states the label and the years its window would need, and a promotion of an exploratory edge is recorded as such permanently. | Meets §18's *"cannot be reclassified as confirmatory after the result is observed"* and FIX4 §5.2's *"the record carries that classification permanently"*. Does not meet *"cannot promote"*. Needs a reader on the §19 route, which does not exist for a creation batch. |
| **5f. Amend §18 under §51** | §18's promotion clause is re-worded to what the estate can meet: the label governs the weight a result carries, and promotion needs forward evidence. | The architecture's own route for a clause the book cannot satisfy. FIX4 §6 foresaw the cost: *"fewer hypotheses become testable, not more."* It is slow and it is Hussain's act alone. |

## 6. What step 1 changes, before any research

1. R-CL99-5 is an owed ruling from 2026-10-09 and is put as that.
2. R-CL99-1 and R-CL99-5 are one decision in two parts: no effect size on record makes a batch confirmatory.
3. R-CL99-3's premise is wrong: the SPA level is ruled and scalar, and FIX4 defines the threshold.
4. R-CL99-2 has a clock the estate already owns, and a defect in the new record's date.
5. 16 of 35 families cannot be dated from the stores at all.

Limits of this step. The power figures for the passes use addendum 665's class medians, cited, not a
per-strategy SESOI. 23 of 57 pass rows carry no holdout date. Ruling dates are committer dates of the
first commit holding the key, so a mechanism ruled in session and committed later reads later than it
was. The progress ledger's rows before 2026-10-13 are ordered and untimed.

---

# Step 2: research at each break

## 7. How the sources were read

Fetched 2026-11-20 by three research-leg agents. No PDF reader is installed, so each source was read as
text through the fetch tool, most through the public reader proxy `r.jina.ai` over the original PDF.
The tool caps a quote at about 125 characters, so the quotes below are exact fragments, not whole
sentences, and none was checked against a page image. Equations were garbled and none is quoted. "Full
text" means the whole document was walked. A source read at abstract depth, or second-hand, is listed
**NOT USED** and nothing is decided on it. Where the published typeset version refused, the version
read is named.

Grades: **A** peer-reviewed and established; **B** practitioner-measured and self-published by someone
selling something (named); **C** marketing, documentation or anecdote; **E** worth pre-registering as
our own experiment. Decide on A, let B shape, never lean on C.

## 8. Sources for R-CL99-1 and R-CL99-5 (the effect size, and what an underpowered result may do)

| Grade | Source | Depth read | What it says (verbatim fragments) | Scope limit |
|---|---|---|---|---|
| A (tutorial, normative) | Lakens (2022), "Sample Size Justification", Collabra 8(1); published PDF on a course site, cross-read against the author's book chapter | full text | *"an a-priori power based on a smallest effect size of interest is generally preferred"*. *"A sensitivity power analysis fixes the sample size, desired power, and alpha level"*; *"the sensitivity curve should be compared against a smallest effect size of interest"*. *"the default recommendation to aim for 80% power lacks a solid justification"*. *"If a decision or claim is made, a compromise power analysis is worthwhile to consider"*. *"Having data always provides more knowledge about the research question than not having data"*. And: *"it is not worthwhile to collect the data, because the study does not have sufficient informational value"* | One designed study in psychology, where n is a choice. No multiple-testing count. |
| A (tutorial; preprint read) | Lakens, Scheel & Isager (2018), "Equivalence Testing for Psychological Research: A Tutorial" | full text of the preprint | *"the SESOI should ideally be based on a cost-benefit analysis."* *"The SESOI is thus independent of the outcome of the study, and should be determined before looking at the data."* *"Third, the SESOI can be determined based on a resource question."* | Single studies. Our ratified SESOI has exactly the endorsed form: cost-benefit, fixed before the data, independent of the result. |
| A | Gelman & Carlin (2014), "Beyond Power Calculations: Assessing Type S (Sign) and Type M (Magnitude) Errors", Perspectives on Psychological Science; author-hosted | full text | *"Design calculations, whether prospective or retrospective, should be based on realistic external estimates of effect sizes."* Of an importance-based effect: it *"can also lead to specifying effect sizes that are larger than what is likely to be the true effect"*. *"statistically significant results in a noisy setting are highly likely to be in the wrong direction"*. *"or else reporting design calculations that clarify the limitations of the data"* | Single studies, normal approximation. Needs a credible external estimate, which a machine-generated family may not have. **Conflicts with Lakens on which effect size.** |
| A | Button et al. (2013), "Power failure: why small sample size undermines the reliability of neuroscience", Nat Rev Neurosci 14 | full text | *"the lower the power and the higher the type I error, the lower the PPV"*. *"Effect inflation is worst for small, low-powered studies, which can only detect effects that happen to be large."* *"Pre-registration clarifies whether analyses are confirmatory or exploratory"*. *"Combining data increases the total sample size (and therefore power)"* | Neuroscience, with publication bias. Sets no numeric gate and does not say an underpowered result must be discarded. |
| A (arXiv text of the JF paper) | Harvey & Liu (2020), "False (and Missed) Discoveries in Financial Economics", JF 75(5) | full text | *"Evaluating current methods, we find that they lack power to detect outperforming managers."* *"an odds ratio that weighs the number of false discoveries against the number of misses"*. *"The Type II error rates (i.e., the probability of failing to reject the null hypothesis) are very high."* *"We recommend a user-specific simulation study that resembles ours"* | The nearest setting to ours. Funds and published anomalies. The threshold is chosen by weighing misses against false discoveries, not by a power floor. No 0.80 gate appears. |
| A (NBER w20592 read) | Harvey, Liu & Zhu (2016), "...and the Cross-Section of Expected Returns", RFS | full text | *"When feasible, out-of-sample testing is the cleanest way to rule out spurious factors."* *"it cannot be used in real time."* *"Type II errors — the mistake of missing true factors — are also important in multiple hypothesis testing."* *"A factor derived from a theory should have a lower hurdle than a factor discovered from a purely empirical exercise."* *"the power of the test is improved as we have more observations but this should not change the cutoff value."* | Published cross-sectional factors. Sets no power requirement. |
| A | McLean & Pontiff (2016), "Does Academic Research Destroy Stock Return Predictability?", JF 71(1) | full text | *"Portfolio returns are 26% lower out-of-sample and 58% lower post-publication."* *"We can reject the hypothesis that return predictability disappears entirely"*. *"Post-publication declines are greater for predictors with higher in-sample returns"* | 97 published predictors that had already passed a human filter. The 26% does not transfer to a machine loop. It measures what later evidence does to an earlier result. |
| A (practitioner authors) | Bailey & López de Prado (2012), "The Sharpe Ratio Efficient Frontier"; (2014), "The Deflated Sharpe Ratio", JPM | full text, each | 2012: *"a longer track record will be required the smaller"* the gap from the benchmark. 2014: *"Holdout assesses the generality of a model as if a single trial had taken place"*. *"Investment theory, not computational power, should motivate what experiments are worth conducting."* | Single track record. The finance form of a sensitivity analysis: state the length needed, not a pass or fail. |
| A (normative) | Nosek et al. (2018), "The preregistration revolution", PNAS | full text | *"Preregistration distinguishes analyses and outcomes that result from predictions from those that result from postdictions."* *"Some discoveries will result in predictions worth testing."* *"One part is used for exploratory analysis to develop the models and predictions"*. *"Preregistration does not eliminate the challenge of multiple comparisons or selective reporting across studies"* | Human-designed studies. What makes a result confirmatory is that the prediction was fixed before the data. Power is not a condition of the label in the text read. The route from exploratory to confirmed is a test on data not used for discovery. |
| A (debate article). **Argues the other way on the 0.80 gate.** | Bacchetti (2010), "Current sample size conventions: flaws, harms, and alternatives", BMC Medicine 8:17 | full text | *"The lack of any threshold undercuts the foundation of current standards: they guard against a non-existent danger."* A study's value has *"a concave shape that continually flattens, reflecting diminishing marginal returns"*. *"a two-fold increase in the assumed standard deviation produces a four-fold increase in sample size"*. *"even a small amount of inconclusive information may contribute to a later systematic review"* | Clinical single studies. Says nothing about multiple testing, which drives most of our measured power loss. |
| A (normative, contested). **Argues the other way on the label.** | Rubin (2020), "Does preregistration improve the credibility of research findings?", TQMP 16(4) | full text | *"the distinction between confirmatory and exploratory analyses is problematic, and preregistration does not clarify it"*. *"multiple testing is only problematic if a researcher makes a claim based on multiple tests of the same joint hypothesis"* | Theory-driven psychology. Picking the best of many cells is the joint-hypothesis case in which Rubin's own text says the familywise rate *"is relevant"*. |
| A (opinion; preprint read). **Argues the other way.** | Szollosi et al. (2020), "Is preregistration worthwhile?", TiCS 24(2) | full text of the preprint | *"Preregistration is not diagnostic of, nor does it necessitate, good science."* *"Researchers can preregister bad theories, the predictions of which are barely better than randomly picking an outcome"* | Cognitive science. A machine-generated grid is the atheoretical case the authors criticise. |
| E | Whether power should be read per trial, per family or per pooled book, and what share of true edges a refusal at 0.80 would miss on our own pool. | none found: no source covers thousands of machine trials, each with a registered holdout, all below 0.80 at a cost-derived effect size | Harvey & Liu's own advice: *"a user-specific simulation study that resembles ours"*. | This is step 4's simulation. |

**NOT USED** (not read in the authors' full text): Halpern, Karlawish & Berlin (2002), "The continuing
unethical conduct of underpowered clinical trials", JAMA (a class-notes summary only; it is the one
position found that treats low power as disqualifying, with an exception for pre-planned pooling);
Wagenmakers et al. (2012); Edwards et al. (1997); Schulz & Grimes (2005); Bacchetti et al. (2005).

**What these sources settle.**
- Low power damages what a significant result means: it is less likely true and its size is inflated (Button, Gelman & Carlin, McLean & Pontiff, all A).
- Where the sample is fixed, the sources converge on reporting what the data can detect: the minimal detectable effect and a sensitivity curve read against the SESOI (Lakens), a track-record length (Bailey & López de Prado), or wrong-sign and exaggeration figures (Gelman & Carlin). None of these is a pass or fail.
- No source read in full defends 0.80 as a gate. Lakens: it *"lacks a solid justification"*. Bacchetti calls the threshold a myth.
- An exploratory finding is converted by a prediction fixed in advance and tested on data not used for discovery (Nosek; Harvey, Liu & Zhu). In finance that means later data, which takes years.

**What they leave open.** Which effect size. Lakens says the SESOI. Gelman & Carlin say a realistic
external estimate of the true effect, and warn that an importance-based figure can exceed the truth and
overstate power. No source covers our setting.

**Where they conflict.** Lakens against Gelman & Carlin on the effect size. Nosek against Rubin and
Szollosi on whether the confirmatory label is what makes a finding credible. Lakens against himself, in
one paper: low-power data keep value, and some studies are not worth running.

## 9. Sources for R-CL99-2 and R-CL99-4 (dating, and the mark for a mechanism stated after results)

| Grade | Source | Depth read | What it says (verbatim fragments) | Scope limit |
|---|---|---|---|---|
| B (Arnott is at Research Affiliates, which sells index and investment strategies) | Arnott, Harvey & Markowitz (2019), "A Backtesting Protocol in the Era of Machine Learning"; SSRN 3275654 working paper, third-party mirror | full text | Exhibit 2: *"Did the economic foundation or hypothesis exist before the research was conducted?"* 1(b): *"Any suspicion that the hypothesis was developed after looking at the data is an obvious red flag."* 2(a): *"Keeping track of the number of strategies tried is crucial as well as is measuring their correlations"* | A checklist with no measurement. Working paper, not the journal text. No label scheme, no dating mechanism, no rule for an undatable case. This is the source of protocol items P1.1 and P1.2. |
| A venue; an address's prescriptions | Harvey (2017), "Presidential Address: The Scientific Outlook in Financial Economics", JF 72(4); Duke copy | full text | *"One danger is HARKing (Hypothesizing After the Results are Known) (Kerr (1998))."* *"An effect that results from a theoretical prediction should be treated differently from an effect that arises from data mining."* *"Theories are more convincing if they have a new testable implication (in addition to explaining known patterns in the data)."* | No rule for labelling or dating. An after-the-fact theory earns weight through a NEW testable implication. |
| A (standards body) | ICMJE Recommendations, "Clinical Trial Registration", current page; and the ICMJE registration FAQ | full page, full FAQ | *"Retrospective registration, for example at the time of manuscript submission, meets none of these purposes."* *"Editors should publish a statement indicating why an exception was allowed."* *"ICMJE uses the date trial registration materials were first submitted to a registry as the date of registration."* FAQ: *"The ICMJE journals will accept "retrospective registration" of trials that began before July 1, 2005"* | A two-state policy. The date that counts is the registry's, never the investigator's. The grandfather class is keyed to a KNOWN start before the policy date. Nothing addresses a date that cannot be established. |
| A | Dechartres et al. (2016), "Association between trial registration and treatment effect estimates", BMC Medicine | full text | Trials whose status was not reported were pooled with the non-prospective arm (the reader's description). A sensitivity analysis *"assumed that trials not reporting the primary completion date were registered after"*. *"combined ROR = 0.81, 95 % CI 0.65–1.02"*. *"we could only observe a trend but no statistically significant results."* | 322 trials. The only fetched measurement of what prospective status is worth, and its interval includes 1. |
| A (single study) | Pscheidl et al. (2025), research-integrity assessment of RCTs in COVID-19 evidence syntheses, BMJ Open | full text | *"Retrospectively registered or non-registered RCTs were rated as 'exclude'"*. Unclear cases were *"considered ineligible for evidence synthesis until clarification"*. *"15% were 'awaiting classification' due to inconsistent or missing information"* | 188 trials. UNKNOWN is its own third label, with the same practical effect as retrospective until resolved. |
| A | Harriman & Patel (2016), Trials; Hunter, Seidler & Askie (2018), BMJ Open; Loder, Loder & Cook (2018), BMJ Open | full text, each | Harriman: a record that could not be located *"was therefore categorised as not registered."* Hunter: *"Any missing data were excluded from analyses."* Loder: with only a month reported, *"we assumed the trial had been registered prospectively."* And: *"The registration problem was disclosed in only 2 (2.9%)."* | The lenient readings are all month-level imprecision, never a wholly undated record. Loder measures that the retrospective label is rarely carried forward unless something forces it. |
| A | Nosek et al. (2018), as above | full text | *"The extent to which testing predictions is possible on preexisting data depends on whether decisions about the analysis plan are blind to the data."* *"Partial blinding creates a gray area between prediction and postdiction."* *"Users can keep their completed forms private forever and selectively report preregistrations."* | What matters is blindness to the data, not the calendar alone. Names the weakness of a registration its owner controls. |
| A (standards specification) | RFC 3161, Time-Stamp Protocol | full | *"The TSA's role is to time-stamp a datum to establish evidence indicating that a datum existed before a particular time."* | A protocol, not research practice. Defines a trustworthy date: a party other than the author attests it over a hash. |
| C (tool documentation, one fact) | git-commit documentation | full page | *"Override the author date used in the commit."* Author and committer dates are taken from environment variables if set. | A commit date is self-recorded unless a third party saw the commit. This qualifies the ruling dates step 1 took from git. |
| B (arXiv v7; no product seen). **Argues the other way.** | Chen, Lopez-Lira & Zimmermann, "Does Peer-Reviewed Research Help Predict Stock Returns?", arXiv 2212.10317 | most of the text (387,000 of 487,000 characters) | *"Research that takes a stand on the theoretical origin of predictability shows little, if any, outperformance."* *"published predictors retain 60% of their original-sample performance, compared to 52% for data-mined benchmarks"* | US cross-sectional equity predictors. It does not date the theory against the mining, so it tests "theory attached", not "theory attached first". |
| E | Whether, on our own records, families whose mechanism was provably recorded first retain more out of sample than those provably recorded after. | no source measures it | Chen et al. is the nearest analogue and points to little difference, undated and in another asset class. | Answerable from our own log once a registration carries a clock. |

**NOT USED:** Kerr (1998), "HARKing" (second-hand only); Rubin (2017) and Rubin (2022) (bot walls; only
the author's blog summary was read, which argues that timing does not change the evidential relation);
De Angelis et al. (2004) (partial read); the OSF help page (a vendor describing its own tool).

**What these sources settle.** The mechanism must exist before the research. A date counts when someone
other than the author recorded it. Registries carry a named retrospective class and still accept the
work, under that name and with the reason published.
**What they leave open.** No policy defines the undated case. Practice splits three ways: pooled with
retrospective (Dechartres), a third label that is ineligible until resolved (Pscheidl), or read
leniently where only the day of the month is missing (Loder, Harriman). No fetched source treats a
wholly undated record as prospective.
**Where they conflict.** Harvey and Arnott-Harvey-Markowitz hold that an ex-ante foundation should
raise weight. Chen, Lopez-Lira & Zimmermann measure little out-of-sample difference for theory-backed
predictors. The two do not measure the same thing, because Chen et al. do not date the theory.

## 10. Sources for R-CL99-3 (the deflated threshold)

| Grade | Source | Depth read | What it says (verbatim fragments) | Scope limit |
|---|---|---|---|---|
| A | White (2000), "A Reality Check for Data Snooping", Econometrica | full text | *"so the appropriate null is that the best model is no better than the benchmark."* *"We next specify the number of resamples, N, and the smoothing parameter"*. *"the p-value drops each time a new best performance is observed"* | One benchmark, forecasting models. The p-value moves as models are added. |
| A (working paper read) | Romano & Wolf (2005), "Stepwise Multiple Testing as Formalized Data Snooping", Econometrica; UPF working paper 712 | full text of the working paper | *"The problem is that P is unknown in practice and therefore the ideal quantiles cannot be computed."* On Bonferroni and Holm: *"they achieve control of the FWE by assuming a worst-case dependence structure."* | Asymptotic control. The level is fixed and the critical value is an estimated quantile. |
| A (RFS; 2009 working paper read) | Hsu, Hsu & Kuan, "Testing the Predictive Ability of Technical Analysis Using a New Stepwise Test without Data Snooping Bias" | full text | *"Given the pre-specified level α0, the bootstrapped SPA critical value is determined as"*. *"the RC test may lose power dramatically when many poor models are included in the same test."* | Second-hand on Hansen. The nearest setting to ours: thousands of technical rules on time series. The cleanest statement found: the level is pre-specified and the critical value is bootstrapped. |
| The author's own manual; unrefereed; nothing sold | Hansen, Kim & Lunde (2003), "Testing for Superior Predictive Ability using Ox" | full text | The user sets the benchmark, the model set, the resample count and the dependence parameter. *"The upper bound is the p-value of a conservative test"*. *"While the conservative test is sensitive to including poor and irrelevant models in the comparison."* | The 2001 version of the test. It states no critical value in advance: the level is applied to a p-value. |
| A (JBES 2012; working paper read) | Song, "Testing Predictive Ability and Power Robustification" | full text | *"in computing critical values, SPA weeds out candidates that perform poorly"*. *"power reduction due to many bad forecasting methods that survive the truncation in SPA"* | Its own simulation designs. SPA still loses power when many bad models survive its screen. |
| A, contested (NBER w20592 read) | Harvey, Liu & Zhu (2016), as above | full text | *"the benchmark t-ratio starts at 1.96 and increases to 3.78 by 2012"* (Bonferroni). *"in the extreme case where all tests are the same (i.e., correlation = 1.0), we do not need to adjust at all"*. *"there is no consensus on how to systematically handle dependence."* *"Should a t-ratio of 3.0 be used for every factor proposed in the future? Probably not."* | 316 published factors, the count of tries estimated at 1,297. Our count is complete and 5 to 180 times larger. |
| A | Harvey & Liu (2015), "Backtesting", JPM; Harvey & Liu (2020), as above | full text, each | 2015: *"Correlation affects multiple testing, in that it effectively reduces the number of independent tests."* 2020, on Bonferroni: *"But this type of correction does not take the covariance structure into account."* And: *"we view it important to generate data-specific statistical cutoffs"* | The authors of the 3.0 hurdle moved to data-specific bootstrap cut-offs. |
| B (López de Prado: Guggenheim Partners, then AQR Capital Management, both asset managers) | Bailey & López de Prado (2014), as above; López de Prado & Lewis (2018), "Detection of False Investment Strategies Using Unsupervised Learning Methods", working paper, third-party host | full text, each | 2014: *"It is critical to understand that the N used to compute"* the expected maximum *"corresponds to the number of independent trials."* *"Then the estimate of average correlation may itself be overfit."* 2018: *"The number of independent trials 𝐾 is less or equal to the number of trials N."* | Shapes, does not decide. An effective count needs every trial's return series and a clustering choice. |
| Draft of an A paper | Chordia, Goyal & Saretto, May 2018 conference draft of "Anomalies and False Rejections" (RFS 2020) | first 100,000 of 167,140 characters; marked preliminary | *"We obtain a total of 2,385,778 possible signals."* *"the biggest disadvantage of the Bonferroni method is that it is very conservative"*. *"the MHT threshold for alpha t-statistic ( tα) is 3.79"*. *"we show through simulation that bootstrap-based methods tend to substantially over-reject the null hypothesis"* | Cross-sectional stock signals. The nearest setting to ours in scale. Its hurdle near 3.8 came from the data's cross-correlation: a result, not a formula. Partial read of a draft, so it shapes and does not decide. |
| A. **Argues the other way.** | Jensen, Kelly & Pedersen, "Is There a Replication Crisis in Finance?", NBER w28432 (JF 2023) | full text | Bonferroni is *"an unnecessarily crude solution to the multiple testing problem."* *"Much of the discussion around MT adjustments in the finance literature fails to consider the loss of power"* | 153 published factors with economic priors. The authors' affiliations did not appear in the text fetched. |
| A. **Argues the other way.** | Chen (2021), "The Limits of p-Hacking", FEDS 2019-016; Chen & Zimmermann (2020), "Publication Bias and the Cross-Section of Stock Returns", FEDS 2018-033 | full text; first 100,000 of 153,327 characters | *"These results show that p-hacking alone cannot explain the factor zoo."* *"a low t-stat hurdle of 1.8 controls for multiple testing"*. Their caveats: *"One might argue that factors can be mined at a much faster rate"*; *"our results do not imply that a randomly data-mined portfolio"* | Published factors. Each paper's own caveat sets aside fast machine mining, which is our case. |

**NOT USED:** Hansen (2005), "A Test for Superior Predictive Ability", JBES. Only its abstract could be
read: the open copy is a scanned image. What is said of SPA's mechanics above rests on Hansen's own
manual and three full-text secondary sources. The `arch` package's SPA page is documentation and decides
nothing; it says the same, that its `critical_values` method *"Returns data-dependent critical values"*.

**What these sources settle.** For a max-statistic bootstrap test, the level, the null, the model set
and the bootstrap design are fixed before the data. The critical value is not: it is a quantile
estimated from the sample. So both readings are true, of different objects. "No scalar critical value
exists before the result" is supported, and so is "a scalar level exists before the result". Bonferroni
is valid and conservative under positive correlation. No source endorses a Bonferroni hurdle at a
nominal count of 7,000 to 237,000, and the one study at that scale reports a hurdle near 3.8 from
methods that use the dependence.
**What they leave open.** How a registered scalar should relate to a test whose adjustment lives inside
its bootstrap null. Whether SPA's own p-value is well calibrated on thousands of collinear rule
variants.
**Where they conflict.** Harvey-Liu-Zhu's hurdle near 3.0 against Chen-Zimmermann's 1.8 for the same
literature. Jensen-Kelly-Pedersen against per-test corrections of any kind. Chordia-Goyal-Saretto's
simulations against bootstrap methods, which they find over-reject.

## 11. What the research does to each break of step 1

| Break found in step 1 | What the sources say about it |
|---|---|
| No option makes a creation batch confirmatory (sections 1 and 5) | Expected, and not a reason to refuse. No source read in full defends 0.80 as a gate (Lakens, Bacchetti, both A). The damage low power does is to the meaning of a pass, and the remedy the A sources give is later evidence on data not used for discovery. FIX4 foresaw it: *"fewer hypotheses become testable, not more."* |
| The label always reads the same (1a, 1c, 1d) | The sources converge on reporting what the window can detect, read against the SESOI (Lakens's sensitivity curve). That is a figure that differs by batch: the ratio of the detectable effect to the SESOI, or the years the window is short. A new option, 1f. It must go back to the stores before step 3 uses it. |
| The SESOI needs a size and a profile that creation lacks (1b, 1c) | Lakens against Gelman & Carlin: a SESOI may overstate power if it exceeds the true effect. Either way the effect size must come from outside the trial's own results, which the ratified SESOI does. The missing profile is our artifact's gap, not a property of the method. |
| 16 of 35 families cannot be dated (2e) | Not settled by any policy. No source reads an undated record as prospective. Two A precedents: pool it with the retrospective class, or give it a third label that is ineligible until resolved. |
| Ruling dates come from git (2d) | A commit date is self-recorded (git documentation, RFC 3161's definition). The estate's own clock, minted by the run, has the same limit. A date a third party attests is the standard the registries use. Stated as a limit, not solved here. |
| "No scalar exists before the result" (3a) | Half right. The critical value is data-dependent (Romano & Wolf, Hsu-Hsu-Kuan, both A). The level is pre-specified (the same sources). A5's reading and the ruled SPA level describe different objects. |
| FIX4's Bonferroni z at the pool's count (3b) | Valid and, at our count, far above anything the literature uses: an upper bound on a hurdle, not an estimate of one (Harvey-Liu-Zhu; Chordia-Goyal-Saretto at 2.4 million signals report about 3.8). |
| Refusing every exploratory hypothesis closes the book (5b, 5c) | The one source that treats low power as disqualifying could not be read in full and is NOT USED. The A sources name a route instead: carry the label, and convert it with forward evidence. |

Options added by the research, each owed a break on the stores before step 3 may use it:
**1f** (the detectable effect read against the SESOI, as a ratio and as years short),
**2g** (a third label, UNDATED, that carries the retrospective class's consequences until resolved), and
**5g** (an exploratory result may promote only to a forward stage, where the forward block is the
confirmatory test).

---

# Step 1 again, for the options added after it

## 12. Options 1f, 2g, 5g and 5h, each broken alone on the stores

The method sends any option that first appears after step 1 back to the stores, in its own commit,
before step 3 may use it. Section 11 added 1f, 2g and 5g. Writing this section added 5h, from the
sources' pooling remedy (Button: *"Combining data increases the total sample size (and therefore
power)"*) and FIX4's own section 1, which separates the power of one test from the count of tests.

Measured by `research/measure_cl910_options_b.py`, read-only, on the same live stores, over the step-1
record. The record is `artifacts/cl910_options/step1b_run1.json`. **Derived from data** throughout: the
SESOIs are T2's own (`data/tester/t2_status.json`, as of 2026-11-20), the class medians are addendum
665's (cited), the correlations are `g4_correlation_to_book` on the pass rows.

| Option | What it is | Broken on the stores |
|---|---|---|
| **1f. The detectable effect read against the SESOI** | The row states the ratio of the Sharpe its window can detect to the SESOI, and the years the window is short of 0.80 power. | It does separate one batch from another, which 1a, 1c and 1d do not. On T2's 11 measured strategies the ratio runs 1.07 to 8.06 (median 3.28), eleven distinct values, and the shortfall runs 0.4 to 331 years. On the 34 dated passes at the class medians it runs 2.0 to 8.0 (median 5.2). No ratio is at or below 1, so the label is still never CONFIRMATORY. **Its break is 1c's:** it needs a SESOI, and 35 of 46 T2 strategies have none because their family has no trade profile. For those it falls back to 1d's bare detectable effect. It is information, and it populates `detection_power` only where a SESOI exists. |
| **2g. A third label, UNDATED** | A family whose first trial and ruling cannot be ordered is marked UNDATED and carries the retrospective class's consequences until resolved. | It touches almost everything. Families: 5 RULED_BEFORE, 8 RULED_AFTER, 16 UNDATED, 6 with no trial. **None of the 57 recorded passes is in a RULED_BEFORE family:** 47 are UNDATED and 10 RULED_AFTER. T2's book: 41 UNDATED, 5 RULED_AFTER, 0 RULED_BEFORE. Held-out batches: 3,575 UNDATED, 3,236 RULED_AFTER, 368 RULED_BEFORE. So if the mark carried any refusal it would refuse the whole passed book, and as a label it reads the same on every pass today. It separates only batches registered from now on, in the five families ruled first and in any family ruled before its first trial in future. |
| **5g. An exploratory result may promote only to a forward stage, whose block is the confirmatory test** | Creation passes stay exploratory. The forward block, fixed before it is observed, confirms. | The forward block is underpowered too. At T2's own count of 46, the years needed for 0.80 power at each strategy's SESOI are 3.3, 6.3, 14.9, 16.8, 23.7, 32.2, 62.3, 71.8, 154, 173 and 337. One of 11 is confirmable within 5 years and two within 10. At one hypothesis: two within 5 years, five within 10. So 5g names the right test and that test cannot finish for most strategies. Taken alone it moves the refusal from creation to the forward stage. |
| **5h. The confirmatory test is the pooled forward book** | The registered hypothesis that can reach 0.80 is "the book earns its pooled SESOI", one test, not each strategy. | Computable and reachable, with a wide dependence on correlation. Eleven strategies each earning its own SESOI, equal risk: at the measured median correlation to the book (0.416, nine pass rows, range 0.18 to 0.70) the book's Sharpe is 1.19 and 0.80 power takes 4.4 years (0.66 at 3 years, 0.84 at 5). At the highest measured correlation it takes 6.8 years. With independence it would take 0.85, which the stores rule out. **Its breaks:** two strategies carry it (SESOIs 2.16 and 1.55); the weaker five alone need 26 years. Nine correlations is a small sample. And a book-level pass says nothing about which member has an edge, so it cannot promote a single strategy by name. FIX4's own ceiling applies: effective count tends to 1/rho, about 2.4 at 0.416. |

**What step 1b shows.** Per strategy, nothing on record can be confirmed at 0.80 inside a usable
horizon, at creation or forward. One hypothesis can: the pooled book's. That is a different unit from
the one §18 names, and choosing it is Hussain's.

Limits. The pooled figures assume every member earns exactly its SESOI and equal risk weights; they
size a test and predict nothing. 35 of T2's 46 strategies have no SESOI and are outside every figure
in this section. The dating classes rest on step 1's reading, with its limits.

## 13. Option 5i, found while refining, broken on the stores before step 3 uses it

Reading §19 to word R-CL99-5 produced one more option. §19's text: *"Edge states: PROPOSED,
RESEARCHING, VALIDATING, QUALIFIED, ACTIVE, CONSTRAINED, SUSPENDED, RETIRED."* and *"The portfolio
contains exploitation, challenger, exploratory and evidence-acquisition allocations."* So §19 itself
holds a place for an exploratory edge. §18's *"cannot promote an edge through section 19"* and
addendum 665's *"never a pass mark"* can both stand if an exploratory result may hold only an
exploratory or evidence-acquisition allocation, and the step to QUALIFIED is what needs confirmatory
evidence.

| Option | What it is | Broken on the stores |
|---|---|---|
| **5i. An exploratory result may enter §19 only as an exploratory or evidence-acquisition allocation; QUALIFIED needs a confirmatory test** | The label is not a pass mark at creation and does not stop forward testing. It stops the step from forward testing to an exploitation allocation. | **Nothing on the estate records §19's states or allocation kinds.** Searched 2026-11-20: `tools/capability_inventory.py --check "edge state"` and `--check lifecycle` match no owner, and no module under `adaptive_apex/` holds the state names. The forward stage's own states stand in for them: `data/tester/t2_status.json` reads 46 of 49 strategies HOLDING_AT_T1, 2 VOID, 1 DEMOTED. None has passed T2. So 5i would refuse nothing today, and its refusal point, the step out of forward testing, has not yet been reached by any strategy. Its breaks: it needs a mapping from the estate's stages to §19's states, which is a reading Hussain must rule; and by section 12 the confirmatory test it waits for is reachable per strategy for one of 11 within five years, so alone it holds the book in forward testing for years. It is workable only with 5h, the pooled test, or with a stated horizon. |

Searched and not found is recorded as that, not as proof of absence (S4): a §19 state owner may exist
under a name these searches do not reach.

---

# Step 3: the refined set and the recommendation

## 14. Each ask, refined, with its recommendation

Each recommendation is stated here, from steps 1 and 2, before anything is pre-registered or simulated.
Step 4 can overturn one. It cannot be used to choose one afterwards. Every option named below has its
break on the stores in sections 1 to 5, 12 or 13.

### R-CL99-3, the deflated threshold. Recommendation: 3d.

Record both scalars, each named. `deflated_threshold` is POPULATED with the bar in force: the SPA's
ruled level 0.05, its pool rule and the count at registration. Beside it the row carries FIX4 §3.1's
Bonferroni z at that count, named as the deflation the count implies and as an upper bound.

- **Why.** The level is fixed before the data and the critical value is not (Romano & Wolf; Hsu, Hsu & Kuan; both A). A5's reading was true of the critical value and the field asks for the threshold. R-KILL-2 already rules the level. FIX4 defines the z, and at our count no source uses it as a hurdle (Harvey, Liu & Zhu; Chordia, Goyal & Saretto), so it is recorded and never applied.
- **Dropped.** 3a (its stated reason is contradicted by the record). 3e (an amendment the section's present words do not need). 3b and 3c alone (each invites the misreading the other corrects).
- **What changes.** One field of a record that gates nothing. No number enters a decision path. This is inside the delegation interval once Hussain has seen it: it is put to him because A5's provisional said the opposite and is in force.

### R-CL99-1, the effect size at creation. Recommendation: 1c with 1f.

The effect size registered for a creation batch is the ratified SESOI, by its ratified formula, at the
framework's size. Where it computes, the row records it, the power at one hypothesis and at the count,
and the reading against the window: the ratio of the detectable effect to the SESOI and the years the
window is short. Where it cannot compute, power stays unknowable and the row names the missing input.

- **Why.** It is the estate's ruled effect size (addendum 665) and it has the form the A sources endorse: set by cost and benefit, before the data, independent of the result (Lakens, Scheel & Isager). Lakens prefers power at a SESOI and, for a fixed sample, a sensitivity reading against it. 1f is that reading and is the only option that separates one batch from another (section 12).
- **The caveat carried with it.** Gelman & Carlin (A) warn that an importance-based effect can exceed the true one and overstate power. Ours understates nothing: every measured power is already below 0.80. The row says the SESOI is the smallest edge worth funding, not an estimate of the edge.
- **Dropped.** 1b (the pilot cost is ruled a label that never decides). 1e (no such figure is ruled, and any chosen now is chosen after the pool was seen). 1a and 1d (in force today; they leave §18's field unpopulated for ever).
- **What it needs before it can be built.** A trade profile for the 19 ruled families that have none, and for intraday bar sizes. That is a measurement the estate has made before (`scripts/mc_cl41_required_depth.py`) and is an engineering row, not a ruling. Until it exists the option computes for about half the book.
- **What it does not do.** It makes no batch CONFIRMATORY. That is R-CL99-5.

### R-CL99-5, what an exploratory label may stop. Recommendation: 5i with 5h, and 5e's permanence.

Put to Hussain as the ruling owed since 2026-10-09, in three parts.

1. **The label applies to every strategy, old and new.** "New strategies only" does not differ from refusing everything spawned from now on (section 5, 5c).
2. **The label stops one step: from forward testing to an exploitation allocation.** It is not a pass mark at creation and does not stop a strategy entering forward testing as an exploratory or evidence-acquisition allocation, which §19 names. The label is carried on the strategy's record permanently and is never rewritten after a result (FIX4 §5.2).
3. **The confirmatory test is registered before its data, and is the pooled forward book where no single strategy can reach 0.80 power.** A strategy that can reach it alone is tested alone.

- **Why.** Refusing at creation or at entry to forward testing refuses the whole book today (0 CONFIRMATORY of 46; none of 57 passes) and re-opens *"never a pass mark"*. No source read in full defends 0.80 as a gate (Lakens, Bacchetti). The A sources agree on what low power damages, the meaning of a pass, and on the remedy: a prediction fixed in advance and tested on data not used for discovery (Nosek; Harvey, Liu & Zhu). Forward data is that. Per strategy it cannot finish (one of 11 within five years). Pooled, it can (4.4 years at the measured median correlation).
- **Its known weak points, stated with it.** The pooled test cannot name which member has the edge. It is carried by its strongest members. It rests on nine measured correlations. And mapping the estate's stages onto §19's states is a reading only Hussain can give.
- **Dropped.** 5b and 5c (close the book). 5d (an unmeasured label is our artifact's gap, not a failed test). 5g alone (moves the refusal to a test that cannot finish). 5f (an amendment is not needed if §19's own allocation kinds are read as above; if Hussain reads §19 otherwise, 5f is the route and it is his).
- **What is NOT built on a yes.** Any refusal. A yes rules the reading. The gate at the step out of forward testing is a build with its own break-test, and the pooled test's registration (members, weights, horizon, level) is its own pre-registration.

### R-CL99-2, dating and marking an ex-post mechanism. Recommendation: 2c, 2d and 2e, with 2g as a label.

- **Going forward:** the registration row carries the run's own stamp (2c), which also repairs the date defect logged as CL-916. A family's ruling date becomes data beside its mechanism, checked against git by a test (2d).
- **The past:** one dated table marks each ruled family RULED_BEFORE, RULED_AFTER or UNDATED, with its evidence (2e). The mark is written on the registration row and the judged row (2f).
- **UNDATED is its own label and is read as not ex ante** (2g). It refuses nothing.

- **Why.** P1.2 asks for the mark, and nothing in the stores can date 16 families. No source reads an undated record as prospective. The two A precedents either pool it with retrospective (Dechartres) or give it a third label with the same effect (Pscheidl). The mark must not refuse: none of the 57 passes sits in a RULED_BEFORE family, so a refusing mark closes the book for a reason that says nothing about any strategy. The measured value of a prospective date is small (Dechartres: an interval including 1; Chen, Lopez-Lira & Zimmermann: little out-of-sample difference), which supports a label and not a gate.
- **Dropped.** 2b (a new column on the pool, the deflation count's source, for a clock the estate already mints). 2a (in force; leaves 8 provably ex-post families unmarked).
- **Stated limit.** Both clocks are self-recorded: the run's stamp and git's commit date. A third party attests neither (RFC 3161). The record says so.
- **What is Hussain's.** Only the reading of UNDATED. The rest is a record that gates nothing.

### R-CL99-4, protocol items P1.1 and P1.2. Recommendation: 4d now, 4c after the builds.

- **Now (4d):** correct P1.1's dated note, which says the registry is unreached. That stops being true when 35a9a676 is adopted with CL-916 fixed. It is a check repair and its own act.
- **After R-CL99-2 is built (4c):** P1.1 and P1.2 name the registration record and the mechanism table, each with a planted exercise. P1.1's exercise must plant both of its clauses: dated before the first backtest, by the clock; and read at judgement. P1.2's must plant a family ruled after its first trial and see it marked.
- **Dropped.** 4b: naming the record today would grade P1.1 PRESENT on a record that is neither clock-dated nor read. 4a: leaves both items unable to grade whatever is built.
- **Why it is asked at all.** The map is a check, and R3 forbids changing a check in the same act as a build. The ask is for leave to make the two map edits as their own acts, in that order.

## 15. What step 4 must test, and what would overturn a recommendation

The pre-registration follows in its own commit, before any code is written or run. It will state, for
each clause, the figure that counts as material. In outline:

| Recommendation | The claim a simulation can break | Worlds it must contain (each is a break from sections 1 to 13) |
|---|---|---|
| R-CL99-5: 5i with 5h | Against refusing at creation (5b), the recommended route promotes far more true edges for a bounded rise in false ones. Against no refusal at all (5a), it promotes fewer false ones. The pooled test holds its level when no member has an edge. | No true edge at all. A book carried by two members. Correlation at the measured low, median and high. Members with no SESOI. A pool where every strategy is underpowered alone. |
| R-CL99-1: 1c with 1f | The ratio read at registration orders batches by how far a pass can be trusted: a pass at a low ratio is true more often than one at a high ratio. If it does not, 1f is decoration and 1d would do. | Windows from 1.4 to 19 years. SESOIs from 0.2 to 2.2. Families with no profile. |
| R-CL99-3: 3d | Applied as a hurdle, the Bonferroni z at the nominal count would reject almost every true edge that the SPA level passes. That is the reason it is recorded and never applied. | Counts of 7,188 and 237,064. Correlated rule variants. |
| R-CL99-2: 2g | Reading UNDATED as not ex ante mislabels few families compared with reading it as ex ante, under the mix the stores show. | The measured mix: 5 before, 8 after, 16 undated. |

R-CL99-4 moves no figure, threshold or policy, so it has no simulation: its test is the planted exercise.

---

# STEP 4 — PRE-REGISTRATION

## 16. What is simulated, fixed before any code is written or run

Session A15, 2026-11-20. **Committed before the gate script exists.** The script,
`scripts/mc_cl910_registration_options.py`, is then committed alone, before any scored run, and its
blob is cited in the results. The results are a third commit. Nothing here is built in the estate.

**The shipped path.** Every power, label and detectable effect is computed by the shipped
`adaptive_apex.research.sesoi` (`power_at`, `label`, `years_for_power`, `ALPHA`, `POWER_BAR`) and
`adaptive_apex.research.registration_record.detectable_effect`. The script wraps them and re-derives
none.

**What is NOT simulated, said now.** Hansen's SPA itself is not run. A creation pass is a one-sided
test at the ruled level 0.05 on the holdout statistic, standing in for the judge. Returns are not
generated bar by bar: a strategy with true annual Sharpe S over Y years has the statistic
S·√Y + a standard normal draw. Costs enter only through the SESOI. So the simulation sizes the
policies' error rates under stated worlds. It does not predict any strategy.

### Inputs, pinned

Derived from data, read from the two step-1 records at their committed blobs:
`artifacts/cl910_options/step1_run1.json` (blob f929e6b3) and
`artifacts/cl910_options/step1b_run1.json` (blob 26594f12).

| Input | Value | Basis |
|---|---|---|
| SESOIs | T2's eleven measured: 0.213, 0.2971, 0.3144, 0.4611, 0.4949, 0.6883, 0.8021, 0.9533, 1.0131, 1.5541, 2.1603 | derived from data (`t2_status.json`, 2026-11-20) |
| Holdout windows | the 34 dated passes' windows, 3.75 to 9.07 years, median 8.94 | derived from data (`bg_passes.jsonl`) |
| Forward correlation | 0.177, 0.416, 0.704: the lowest, median and highest of nine measured correlations to the book | derived from data (`bg_passes.jsonl`) |
| Share of true edges, p0 | 0, 0.05, 0.10, 0.30 | chosen a priori. The stores cannot give it. 0 is the null world; 0.30 is deliberately generous |
| A true edge's size | 1 or 2 times the strategy's own SESOI, equally likely | chosen a priori. 1 is the smallest edge worth funding; 2 is the kinder case |
| Forward horizon | 3, 5 and 10 years | chosen a priori: the horizons section 12 reads |
| Candidates a world | 500 | chosen a priori: enough for about 25 null passes at the 0.05 level |
| Worlds a cell | 2,000 | chosen a priori: a Monte Carlo standard error near 0.005 on a 0.05 rate |
| Level | `sesoi.ALPHA` (0.05, one-sided) and `sesoi.POWER_BAR` (0.80) | the estate's own, read from the module |

A second world family, **INDEPENDENT**, draws a true edge's size from the same eleven SESOI values
without regard to the strategy's own SESOI. It exists because the first family, **TIED**, assumes that
edges scale with the SESOI, and nothing on the stores supports or refutes that.

### The policies (leg S, R-CL99-5)

Each world: 500 candidates, each with a SESOI and a holdout window drawn from the inputs; a share p0
are true. A candidate passes creation when its holdout statistic exceeds the one-sided 0.05 bar. Then:

- **5a** promotes every creation pass.
- **5b-k1** promotes a creation pass only if its label at registration is CONFIRMATORY, power computed at its SESOI over its window at one hypothesis.
- **5b-kN** is the same at the candidate count, 500.
- **5g** sends every creation pass forward and promotes a strategy when its own forward statistic clears the 0.05 bar divided by the number sent forward.
- **5i+5h** sends every creation pass forward and promotes the whole forward book when the equal-weight book's own forward statistic clears the 0.05 bar. The book's variance is its own realised one, so the test needs no assumed correlation.

Forward statistics are drawn with pairwise correlation rho between strategies (one common factor).

### What is scored, and what counts as material

| Id | Invariant | Material threshold | If it fails |
|---|---|---|---|
| **I1** | 5b-kN closes the book: it promotes almost no true edge. | at most 5% of true edges promoted, in every TIED cell | Step 1's reading of 5b is wrong. R-CL99-5 is re-opened from section 5. |
| **I2** | The pooled test holds its level with no true edge. | at p0 = 0 the book is promoted in at most 0.05 + 3 standard errors of worlds, at each correlation and horizon | 5h is not a valid test. The recommendation loses its second half. |
| **I3** | The recommended route promotes materially more true edges than 5b-kN. | at least 30 percentage points more of the true edges that passed creation, at rho 0.416, horizon 5, for p0 0.10 and 0.30 | The recommendation has no advantage over refusing. |
| **I4** | The recommended route promotes a book with no true edge far less often than 5a. | 5a promotes it in every world by construction; 5i+5h at most 0.05 + 3 standard errors (I2). Reported as the pair | as I2 |
| **I5** | The per-strategy forward test cannot finish: 5g alone does not make 5h unnecessary. | 5g promotes fewer than 50% of true edges of size 1 x SESOI that passed creation, at horizon 5, rho 0.416, p0 0.10 | **The recommendation changes:** 5i with 5g, and 5h is dropped. |
| **I6** | (leg T, R-CL99-1) The ratio read at registration orders passes: a creation pass in the lowest third of detectable-over-SESOI is a true edge more often than one in the highest third. | at least 10 percentage points, TIED, p0 0.10 | **The recommendation changes:** 1f is decoration and 1d would do. |
| **I7** | (leg U, R-CL99-3) Applied as a hurdle, the Bonferroni z at the count rejects almost every true edge the 0.05 level passes. | at the count 7,188, fewer than 20% of the true edges that clear the 0.05 bar also clear the z, TIED | **The recommendation changes:** 3b is usable as a hurdle and 3d's "never applied" is wrong. |
| **I8** | (leg V, R-CL99-2) Reading UNDATED as not ex ante mislabels fewer families than reading it as ex ante. | at the share of ex-ante families among the dated ones, 5 of 13, at least 2 fewer of the 16. Deterministic arithmetic, no draw | **The recommendation changes:** UNDATED is read leniently or left unread. |

**Reported and not a bar** (each is a known weak point, and the figure is stated whichever way it goes):

- **R1.** The share of nulls inside a book that 5i+5h promotes. The pooled test cannot name a member, so this is expected to be high. It is the cost of the recommendation.
- **R2.** I6 in the INDEPENDENT worlds, and whether the bare detectable effect (1d) orders passes there better than the ratio (1f). If it does, 1f's value rests on the TIED assumption and the note says so.
- **R3.** 5b-k1: how many true edges a label at one hypothesis would let through.
- **R4.** I3 and I5 at every correlation and horizon, not only the cell that carries the bar.
- **R5.** The pooled test's power when only the two strongest SESOIs are true edges and when only the weakest five are.

### Plants, each of which must turn its own invariant RED

- `--plant-independence`: the pooled test divides by the variance independence would give. **I2 must fail** at rho 0.416 and 0.704.
- `--plant-hindsight`: the label's power is computed at the observed holdout Sharpe, not the SESOI. **I1 must fail.**
- `--plant-shuffle`: the ratio is shuffled across candidates before it is read. **I6 must fail.**

With no plant, I1 to I8 are evaluated as above. A plant that does not fail its invariant means the
invariant cannot see the fault it exists for, and the gate is not evidence.

### Seeds

Fixed: 243 and 910. Fresh: 20261120, run once, after the fixed seeds, by `--seed`. All three are
reported. An invariant holds only if it holds on all three.

### What this cannot settle

p0 and the size of a true edge are chosen, not measured. The pooled test's reach depends on both. The
simulation can show that a recommendation fails under these worlds. It cannot show that the worlds
are ours. Two own-experiments remain for the log, both grade E: whether families ruled first retain
more out of sample, and how the SPA's p-value behaves on thousands of collinear rule variants.

## 17. Results, as registered

Gate `scripts/mc_cl910_registration_options.py`, committed alone at 55f8d03c (blob f75146c2) after
the pre-registration 4e7372ee and before any world was drawn. Not edited since. Run 2026-11-20 on
seeds 243 and 910 (fixed) and 20261120 (fresh). Records, each published once through
`gate_report.write_record`: `artifacts/cl910_options/gate_fixed_seeds.json`,
`gate_fresh_seed_20261120.json`, `gate_plant_independence.json`, `gate_plant_hindsight.json` and
`gate_plant_shuffle.json`. **The gate exits FAIL on every seed. Two invariants fail and six hold.**

| Id | Invariant | Bar | Seed 243 | Seed 910 | Fresh 20261120 | Verdict |
|---|---|---|---|---|---|---|
| I1 | 5b-kN promotes almost no true edge | at most 0.05 | 0.131 | 0.132 | 0.132 | **FAILS** |
| I2 | pooled test's level with no true edge (worst cell) | at most 0.0646 | 0.049 | 0.056 | 0.054 | holds |
| I3 | 5i+5h minus 5b-kN, share of true edges past creation (p0 0.10; 0.30) | at least 0.30 | 0.73; 0.81 | 0.74; 0.81 | 0.74; 0.81 | holds |
| I4 | a book with no true edge: 5a promotes it always, 5i+5h as I2 | as I2 | 0.049 | 0.056 | 0.054 | holds |
| I5 | 5g promotes true edges of 1 x SESOI, horizon 5 | below 0.50 | 0.315 | 0.315 | 0.313 | holds |
| I6 | lowest ratio third minus highest, share true | at least 0.10 | 0.200 | 0.199 | 0.202 | holds |
| I7 | true edges past the 0.05 bar that also clear the Bonferroni z at 7,188 | below 0.20 | 0.386 | 0.384 | 0.387 | **FAILS** |
| I8 | UNDATED read as not ex ante mislabels fewer (6.15 against 9.85 of 16) | at least 2 fewer | 3.69 | 3.69 | 3.69 | holds |

**The plants.**

- `--plant-independence`: I2 (and I4, the same figure) turns RED on both fixed seeds, the pooled test promoting a no-edge book in up to 0.36 of worlds. The invariant sees its fault.
- `--plant-shuffle`: I6 turns RED on both, the gap falling to 0.002 and 0.001. The invariant sees its fault.
- `--plant-hindsight`: I1 moves from 0.13 to 0.265. **As a proof it is void**, because I1 is already RED with no plant. It shows the figure moves the right way and nothing more.

**The figures reported whichever way they went** (seed 243; the other two seeds agree to the second decimal):

- **R1, nulls inside a promoted book.** 0.56 at p0 0.05, 0.39 at p0 0.10 and 0.14 at p0 0.30 (TIED, rho 0.416, horizon 5). The pooled test promotes its null members with the true ones, as expected. At a tenth of candidates true, four in ten of what it promotes has no edge.
- **R2, the INDEPENDENT worlds.** The ratio's gap falls to 0.00 to 0.01, and the bare detectable effect's is 0.02 to 0.04. Neither orders passes there. **1f's value rests wholly on the assumption that edges scale with the SESOI.**
- **R3, a label at one hypothesis.** 5b-k1 promotes 0.33 of all true edges in the TIED worlds and 0.20 in the INDEPENDENT ones.
- **R4, every cell.** 5i+5h promotes 0.78, 0.92 and 0.99 of true edges at horizons 3, 5 and 10 (rho 0.416, TIED, p0 0.10); at rho 0.704, 0.61, 0.78 and 0.95. In the INDEPENDENT worlds the bar cell reads 0.68, and at p0 0.05 it reads 0.72. 5g promotes 0.20, 0.32 and 0.50 of true edges of 1 x SESOI at horizons 3, 5 and 10: at ten years it sits on I5's bar.
- **R5, who carries the book** (the eleven measured strategies, rho 0.416, horizons 3, 5, 10). All eleven true: 0.64, 0.85, 0.98. Only the two strongest true: 0.23, 0.30, 0.47. Only the weakest five true: 0.10, 0.15, 0.18. None true: 0.05.
- **Beside I7.** With the one-sided z the share is 0.41; at the pool's 237,064 rows it is 0.30.

### What the two failures do, as pre-registered

**I7 fails, so the recommendation for R-CL99-3 changes.** The pre-registration says: *"3b is usable as
a hurdle and 3d's 'never applied' is wrong."* In these worlds the Bonferroni z at the count still
passes almost four in ten of the true edges the 0.05 level passes, because the holdout windows are
long (median 8.9 years) and a funded edge is large. Section 14 called the z *"an upper bound"* that is
*"recorded and never applied"*. The first half stands on the sources. The second half was this note's
own claim and the simulation refutes it. Revised in section 19.

**I1 fails, so R-CL99-5 is re-opened from section 5.** The pre-registration says: *"Step 1's reading of
5b is wrong."* Refusing every batch that is not CONFIRMATORY does not close the book in these worlds:
13% of true edges are promoted even at a count of 500, and a third at one hypothesis. The cause is the
pairing of inputs. Step 1 read power for the T2 strategies over T2's planned forward years (1.4 to 19),
and for the passes at class medians. The simulation pairs T2's own SESOIs with the creation holdout
windows, which are far longer. Whether that pairing is ours is a question for the stores, and it is
measured next, in its own commit, before any recommendation is revised.

**I6 holds and R2 qualifies it.** The ratio orders passes only if edges scale with the SESOI. That is
carried into the recommendation as a stated condition.

## 18. Back to the stores after I1: step 1's reading is corrected

*(Dated correction, 2026-11-20, session A15. Sections 1, 5, 6 and 12 say that no effect size on record
makes a creation batch CONFIRMATORY. **That is wrong, and this section replaces it.** Those sections
are left as written so the error can be read. What was checked: each measured strategy's power at its
own SESOI over its own creation holdout, by `research/measure_cl910_own_holdout.py`, record
`artifacts/cl910_options/own_holdout_run1.json`.)*

**How the error was made.** Step 1 read power for T2's eleven strategies over T2's planned FORWARD
years, 1.4 to 19, and for the recorded passes at addendum 665's class medians. Neither is the window a
creation batch is registered with. That window is the instrument's reserved holdout, and it is long.
The pre-registered gate paired the SESOIs with those windows, I1 failed, and the stores confirm it.

**Measured, derived from data** (`data/trials/holdout_reservations.jsonl`, 203 daily reservations;
`data/tester/t2_status.json`; `data/loop_state/bg_passes.jsonl`):

- A reserved daily holdout runs 1.0 to 10.5 years, median 8.95.
- For 0.80 power at one hypothesis the median instrument needs a SESOI of 0.83. At the count of 7,188 held-out batches it needs 1.73.
- Only 4 of T2's 11 measured strategies have a reservation on record. Their power at their own SESOI:

| Strategy | SESOI | Creation holdout | Power at one hypothesis | At the judge's count | At 7,188 batches | At 237,064 pool rows | T2's figure, forward plan |
|---|---|---|---|---|---|---|---|
| CHFSGD stretch_reversion | 2.16 | 7.06 y | 1.00 | 1.00 (k 5) | 0.92 | 0.75 | 0.72 |
| CHFZAR stretch_reversion | 0.95 | 6.05 y | 0.76 | 0.65 (k 2) | 0.02 | 0.00 | 0.07 |
| AMD breakout | 0.46 | 9.16 y | 0.40 | 0.29 (k 2) | 0.00 | 0.00 | 0.01 |
| AMD ma_cross | 0.31 | 9.16 y | 0.24 | 0.16 (k 2) | 0.00 | 0.00 | 0.01 |

- So **one of four is CONFIRMATORY** at one hypothesis, at the judge's count and at the batch count, and none at the pool's row count.
- Across the 203 reserved instruments, a SESOI of 0.80 is confirmatory at one hypothesis on 7, a SESOI of 0.95 on 149, and 2.16 on 194. At the batch count only 2.16 is, on 161. The class medians (0.16, 0.46, 0.63) are confirmatory on none.

**What this changes.**

1. The label is not constant. Under 1c it reads CONFIRMATORY for a batch whose SESOI is high against its holdout, which in practice means an instrument that is costly to trade at our size, since the SESOI is the smallest edge worth funding. That is what the label is for, and it is information.
2. **Which count the label's power uses decides almost everything**, and step 1 did not see it as a choice. One hypothesis, the judge's own count, the count at registration, or the pool's rows give 1, 1, 1 and 0 of 4 here, and 149, n/a, 0 and 0 of 203 instruments at a SESOI of 0.95. This is now part of R-CL99-1.
3. Refusing every non-confirmatory batch (5b) does not close the book. It keeps the few high-SESOI batches and refuses the rest. The simulation puts it at 13% of true edges promoted, against 92% for the recommended route.
4. Seven of the eleven measured strategies have no reservation on record, and 35 of T2's 46 have no SESOI. The correction rests on four strategies. That is stated, not hidden.

---

# The recommendation after step 4, and each ask as it would be put

## 19. What stands, what changed, and the five asks

**Agreement:** code, vault and research agree that §18's four fields are owed at registration, that the
level of the judge's test is fixed before the result and its critical value is not, and that a date
recorded by the author is weaker than one a third party attests. The pre-registered simulation agrees
with the recommendation on six of eight invariants. They **DISAGREE** in two places, both found by the
simulation against this note's own earlier text and both carried through: refusing every
non-confirmatory batch does not close the book (I1; corrected on the stores in section 18), and the
Bonferroni z at the count is a usable hurdle, not a figure too strict to apply (I7). The vault also
disagrees with itself: §18 says an exploratory result *"cannot promote an edge through section 19"*
and addendum 665 says the label is *"never a pass mark"*. That one is Hussain's, as R-CL99-5.

| Ask | Step 3's recommendation | After step 4 |
|---|---|---|
| R-CL99-3 | Record both scalars; the z is an upper bound, *"never applied"* | **Changed.** Record both scalars. The words *"never applied"* are withdrawn: the z would still pass about four in ten true edges the level passes. Whether to apply it is a new number in a decision path and is not asked here. |
| R-CL99-1 | The ratified SESOI at the framework's size, with the ratio; it makes no batch confirmatory | **Changed.** The same effect size. It does make some batches confirmatory (section 18). A second question is added: which count the label's power uses. |
| R-CL99-5 | The label stops one step, from forward testing to an exploitation allocation; the confirmatory test is the pooled forward book where no strategy reaches 0.80 alone | **Stands, on a different reason.** Not because refusal closes the book: because refusal keeps 13% of true edges and the recommended route 92% (I3, a gap of 0.73). Its cost is now measured: at a tenth of candidates true, four in ten members of a promoted book have no edge (R1). |
| R-CL99-2 | The run's stamp, ruling dates as data, one dated table, UNDATED as its own label read as not ex ante | **Stands** (I8). A5's 385e4066 already dates new rows by the run's day. |
| R-CL99-4 | Correct the stale note now; name the record with planted exercises after the builds | **Stands.** No simulation applies. |

The five asks follow in the order they depend on each other. Each is written to be read alone.

### Ask 1 of 5. R-CL99-3, in plain terms

Before a strategy's held-back test is run, the architecture wants the pass mark written down. Today
that box says "cannot be known", on the ground that our significance test has no pass mark until it
has run. That ground is half right. The test's cut-off is worked out from the data. Its level, 5%, was
ruled by you long ago and is fixed beforehand.

**The harm of leaving it:**
- **The record can never be complete**, because one of its four boxes is permanently empty for a reason the record contradicts.
- A reader is told there is no pass mark when there is one.

**Proposal:**
1. The box records the pass mark in force: the 5% level, and how many strategies it is being compared against at that moment.
2. Beside it, the record shows the stricter figure the count alone would imply, labelled as a second, stricter yardstick.
3. Nothing about how a strategy is judged changes. Both figures are records.

**Break-tested:** yes, on our stores and by a pre-registered simulation. Today: an empty box on every row. Under the proposal: two figures, each named. My first draft called the stricter figure too strict ever to use; the simulation showed it would still pass about four in ten real edges, so I withdrew that claim.

**One known gap:** two figures in one place can be confused. Each carries its meaning in words on the row.

**Separate issue (not part of this decision):** whether the stricter figure should ever be used to judge. That would change which strategies pass and is not proposed.

**Recommendation: yes.** Shall the pass-mark box record the 5% level in force, with the stricter count-based figure shown beside it as a record only?

### Ask 2 of 5. R-CL99-1, in plain terms

To say whether a test could have found an edge, you must first say how big an edge you were looking
for. You ratified that size in October: the smallest edge worth funding, worked out from costs, not
from the strategy's own results. It is used once a strategy is in forward testing. It is not written
down when a strategy is first tested, so every new test is recorded as "unmeasured".

**The harm of leaving it:**
- **Every result carries the same weight on the record**, whether the test could plainly have seen a fundable edge or had almost no chance.
- One measured case: a currency-cross strategy whose test could detect its fundable edge with near certainty is recorded the same as an equity strategy whose test had a one-in-four chance.

**Proposal:**
1. When a strategy is first tested, record the smallest edge worth funding for it, by your ratified formula, and how likely the test was to detect an edge that size.
2. Record how far short the test's length is, in years, where it falls short.
3. Where the figure cannot be worked out, say which input is missing. Today that is a trading profile for 19 of 35 strategy families; measuring those is engineering work that follows a yes.
4. The label's chance-of-detection is worked out against the number of tests on the record at that moment. The kinder figure, as if this were the only test, is shown beside it.
5. Nothing is refused. This is a label.

**Break-tested:** yes. On our stores, of four strategies that can be measured, one is clearly detectable and three are not, so the label does tell tests apart. In simulation, tests labelled as better able to see their edge were real edges 20 points more often.

**One known gap:** that 20-point result holds only if real edges tend to be larger where the fundable edge is larger. Where they are unrelated, the label tells you about the test's reach and nothing about the strategy. It also rests on four measurable strategies today.

**Separate issue (not part of this decision):** whether a low label may block anything. That is the next ask.

**Recommendation: yes.** Shall the smallest edge worth funding be recorded at a strategy's first test, with its chance of detection worked out against the tests on the record so far?

### Ask 3 of 5. R-CL99-5, in plain terms

This is the question left open on 9 October. The architecture says a test too weak to detect its edge
is "exploratory" and cannot promote a strategy. You also ruled that the label is never a pass mark.
Both cannot be applied as written: almost every strategy we have is exploratory by that measure.

**The harm of leaving it:**
- **A weak test's pass is read exactly like a strong test's pass**, which is the fault the architecture's rule exists to stop.
- If the rule were applied as written, nearly the whole book would be refused: no strategy in forward testing is labelled confirmatory today.

**Proposal:**
1. The label applies to every strategy, old and new alike.
2. An exploratory strategy may still go into forward testing. What it may not do, on its own exploratory result, is move from forward testing to a full allocation.
3. That step needs a test fixed before its data arrives. Where one strategy cannot supply enough evidence alone, the test is of the forward book taken together.
4. A strategy's label is permanent and is never rewritten after a result.
5. Nothing is built by a yes. The check at that step, and the exact terms of the pooled test, each come back to you with their own evidence.

**Break-tested:** yes. In simulation, refusing at the first test keeps about 13% of real edges; this proposal keeps about 92% within five years, and promotes a book with no real edge about 5% of the time, as designed. Testing each strategy alone in forward keeps under a third in five years.

**One known gap:** the pooled test cannot say which members are real. When one candidate in ten is real, about four in ten members of a book that passes have no edge. It is also carried by its strongest members: with only the two strongest real it passes less than a third of the time in five years. Position sizing and the existing retirement rules are what cover the passengers; the pooled test does not.

**Separate issue (not part of this decision):** nothing on the system records the architecture's lifecycle stages by name. Mapping our stages to them is your reading to give.

**Recommendation: yes.** Shall an exploratory strategy be allowed into forward testing but need a test fixed in advance, of the forward book where it cannot stand alone, before it moves to a full allocation?

### Ask 4 of 5. R-CL99-2, in plain terms

A strategy family should have its reason for working written down before it is first tested. A reason
written afterwards may be a story fitted to the result. Our checklist asks that a reason added
afterwards be marked. Nothing marks it, and our early records carry no clock.

**The harm of leaving it:**
- **Eight of 35 families provably had their reason recorded after their first test, and nothing says so.**
- Sixteen more cannot be dated at all. They hold 47 of our 57 recorded passes.

**Proposal:**
1. From now on, each first test is stamped by the system's own clock, and each family's reason carries its date.
2. For the past, one table marks each family: recorded first, recorded after, or cannot be dated.
3. "Cannot be dated" is its own mark and is not read as "recorded first".
4. The mark is shown on the strategy's record. It refuses nothing.

**Break-tested:** yes. If the undated families resemble the dated ones, reading them as "recorded first" would be wrong for about ten of sixteen, and reading them as not so for about six. If the mark refused anything it would refuse every recorded pass, which is why it must stay a label.

**One known gap:** both clocks are our own. Nobody outside attests them. The record says so.

**Recommendation: yes.** Shall each family be marked as recorded first, recorded after or cannot be dated, as a label that refuses nothing?

### Ask 5 of 5. R-CL99-4, in plain terms

Our checklist of good practice names, for each item, the part of the system that satisfies it. Two
items about having a reason before testing still name an old part that was never used, and one carries
a note that will soon be untrue.

**The harm of leaving it:**
- **Those two items can never read as satisfied, whatever is built.**

**Proposal:**
1. Now: correct the one outdated note.
2. After ask 4 is built: point both items at the new record, each with a planted test that fails if the record stops doing its job.
3. Each edit is made on its own, never in the same change as the thing it checks.

**Break-tested:** yes. Pointing the items at the new record today would mark them satisfied while the record is not yet read by the judge, which is what the order above avoids.

**One known gap:** none beyond the order.

**Recommendation: yes.** May the two checklist items be corrected now and re-pointed after the build, each as its own change?

## 20. What is owed after the answers, and what is not asked

- **Engineering, no ruling needed:** trade profiles for the 19 families without one, and for intraday bar sizes.
- **Comes back with its own evidence if ask 3 is a yes:** the check at the step out of forward testing, and the pooled test's registration.
- **Not asked:** applying the stricter count-based figure as a bar; any refusal on the ex-post mark.
- **Two experiments for our own log, grade E:** whether families whose reason was recorded first hold up better out of sample; how the judge's test behaves on thousands of near-identical rule variants.
- **Logged while doing this:** CL-916 (the judge's journal displaced by build 35a9a676), found here, fixed by A5 at d7b752fa and 385e4066, and re-checked.

## 21. Why the ask-readiness check reads this note NOT READY, and why that cannot be repaired after the fact

*(Dated note, 2026-11-20, session A15, at amos-assistant's ask. Nothing above is rewritten.)*

`tools/ask_readiness.py` on this note reads: *"C1: the results (89a25e86) cite no pre-registration
commit; pre-registrations on record: none"* and *"UNREADABLE: no pre-registration heading before the
results"*.

**What the checker cannot read.** It reads headings at levels 2 to 4 only
(`adaptive_apex/governance/ask_readiness.py`: `_HEADING = re.compile(r"^(#{2,4})\s+(.*\S)\s*$")`), and
it dates each heading by the commit that INTRODUCED it (its `introductions`). In this note the step
headings are level 1: "Step 2: research at each break", "Step 3: the refined set and the
recommendation", "STEP 4 — PRE-REGISTRATION". Step 1 has no heading that says "Step 1" at all. So the
checker sees one classed heading in the whole history that matters, the level-2 "17. Results, as
registered", and no step and no pre-registration before it. That was my error of form, made at the
first commit: I did not run the checker before step 1, and I did not know it existed. The capability
inventory was not asked for it (S3).

**Why it cannot be repaired now.** A heading added or re-levelled today is introduced by today's
commit, which is after the results commit. The checker would then date the pre-registration after its
own results. Re-committing the headings one by one to manufacture an order would be writing the
evidence the checker exists to read from git, and its gate rule would still fail, because the gate
script was first committed at 55f8d03c, before any such new heading. So no dated note can turn this
reading READY, and none is attempted.

**What the order actually was, shown by the shipped checker itself.**
`research/check_cl910_readiness_counterfactual.py` runs the shipped `ask_readiness.judge` over the
note's real commits three times, changing nothing on disk:

| Run | What differs from the committed text | The shipped checker's verdict |
|---|---|---|
| AS COMMITTED | nothing | NOT READY: the two findings above |
| LEVELS | the four step headings at level 2, and a "Step 1" heading over the step-1 sections | NOT READY on Q1, Q2 and G1 only: every ORDER obligation (O1 to O4) and C1 pass. Q1, Q2 and G1 fail because a level-2 step heading followed by level-2 numbered sections has an empty body |
| NESTED | LEVELS, with each numbered section one level under its step heading | **READY**, pre-registration 4e7372ee, results 89a25e86, gate `scripts/mc_cl910_registration_options.py` |

So on the real commits, with the real words, the order the method rules is met: steps 1, 2 and 3 each
landed in their own commit before the pre-registration 4e7372ee; the gate was committed alone at
55f8d03c, after it and before the results 89a25e86, and was not edited; section 17 cites 4e7372ee;
step 2 carries verbatim quotes and marks every abstract-only source NOT USED; step 3 states its
recommendations. What fails is the heading form.

**Two things the reader should still weigh, which the checker does not test.** The recommendation was
revised AFTER the results (sections 18 and 19), because two pre-registered invariants failed. And the
options added after step 1 were broken on the stores in c9af6bf4 and 62833c8f, before step 3.

**For the next note.** Run `tools/ask_readiness.py` on the note at its first commit. Use level-2
headings that begin "Step 1", "Step 2", "Step 3" and "Step 4 — Pre-registration", and put each step's
sections one level below its heading.

## 22. CL-910's door lines, kept here so a cleared session can land them

*(Dated note, 2026-11-20, session A15. Nothing above is rewritten.)* CL-910 was logged through the
door with its vault row committed (ad8ac7f1). Its two repo lines are NOT landed: cluster F243 is
ruling-blocked by its own row, so `tools/fold_claim.py` gives it no claim on the two hub files and
`tools/safe_commit.py` refuses the edit. The override is Hussain's to type, from this worktree
(amos-assistant has given him the line):

    py -3.14 tools/fold_claim.py claim F243-SECTION18-REGISTRATION-UNENFORCED --session A15 --fn adaptive_apex/health/benchmark.py::FAULT_CLASS --fn tools/fold_clusters.py::CLUSTERS --no-ruling-check

Once he has typed it: sync, insert the lines below, dry-run with both paths, commit, release the
claim at once, tell amos-assistant. They are the door's own output for this row, byte for byte.

In `adaptive_apex/health/benchmark.py`, inside `FAULT_CLASS`, in id order (after the CL-909 entry
and before the next higher id present):

```python
    # K09: section 18's exploratory rule and protocol P1.2's ex-post mark are
    # ruled and built nowhere (residue of F24 / CL-99, addendum 1373)
    "CL-910": "K09",
```

In `tools/fold_clusters.py`, inside `CLUSTERS`, in key order (after F242's entry and before the next
higher key present):

```python
    Cluster(
        key="F243-SECTION18-REGISTRATION-UNENFORCED",
        mechanism="ARCH-06 section 18's registration discipline is recorded per held-out batch and nothing completes or reads it: no effect size is registered at creation so power is unknowable, a mechanism ruled after its family's first trial carries no mark and the pool has no wall-clock date to date it, and the exploratory label refuses no promotion",
        rows=("910",),
        founded_on=("910",),
        files=("adaptive_apex/research/registration_record.py", "adaptive_apex/research/family_mechanism.py", "adaptive_apex/research/trial_registry.py", "config/protocol_reference.yaml"),
        tier=2,
        note="the residue of F24 / CL-99 (A5, addendum 1373, build 35a9a676, research/R-CL99-section18-registration-record.md), handed to A15 by amos-assistant on 2026-11-20. Research first: asks R-CL99-1, R-CL99-2, R-CL99-3, R-CL99-4 and R-CL99-5 each owe the four-step method before Hussain sees them, and nothing a ruling gates is built DECLINED PROPOSALS at intake — F05-SPAWN-ROUTE-AND-EDGE-MAP: its mechanism is the route by which a candidate is spawned and the edge map it reads; its rows (CL-42, CL-43, CL-47, CL-56, CL-143) ask for no registration field, as addendum 1373 measured; F06-TRIAL-REGISTRY-BLANK-SLOTS: its mechanism is slots the trial registry leaves blank on a registered try; this row asks for a wall-clock date and a section 18 record the registry was never designed to carry, and for a label that refuses, which is not a blank slot; F24-EVIDENCE-NOT-IN-THE-TREE: its mechanism is evidence a row cites not being re-runnable from the tree, and A5 built that part (CL-60, CL-99, CL-898); this residue is a ruled discipline no code enforces and is handed as its own cluster by amos-assistant; F74-STANDING-REDS-UNOWNED: its mechanism is a standing red test that no owner is routed; nothing here is red, and this row is a ruled registration discipline that no code completes or reads.",
    ),
```
