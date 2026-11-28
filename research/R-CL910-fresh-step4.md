# R-CL910, fresh: the five R-CL99 asks taken through the four steps again, with a new step 4

Session A15, worktree wt-A15, 2026-11-20. Cluster F243-SECTION18-REGISTRATION-UNENFORCED (CL-910).
Research only: CL-910's ruling cell is YES, so nothing a ruling gates is built.

**Simulation leg:** scripts/mc_cl910_fresh_step4.py

**Why this note exists.** Hussain sent the five asks back on 2026-11-20 (ledger note 6d451fde, *"ones
which are not please send them back to finish the four step method"*). The first note,
`research/R-CL910-section18-registration.md`, ran the four steps in order, but its step headings could
not be read by `tools/ask_readiness.py` (its section 21), and that cannot be repaired after the fact.
Its recommendation was also revised after its own step 4 (its sections 18 and 19), so the revised set
was never pre-registered and simulated. This note:

1. cites steps 1 to 3 from the first note by section and commit, and adds what is new in each step;
2. restates the recommendation as it now stands, in step 3, before anything is pre-registered;
3. runs a fresh step 4: a new pre-registration, a new gate committed alone, new seeds, new results.

Each step is its own commit, and `tools/ask_readiness.py` is run on this note before each one.

## 1. Step 1 — every option broken alone on our stores

### 1.1 Carried by citation from the first note

Each option below was broken alone on the live stores in the first note, read-only, in the commit
named. Nothing is re-argued here; the figures are read there.

| Ask | Options | Where broken | Commit |
|---|---|---|---|
| R-CL99-1, the effect size at creation | 1a to 1e | section 1 | d275dcca |
| R-CL99-1 | 1f, the detectable effect read against the SESOI | section 12 | c9af6bf4 |
| R-CL99-2, dating an ex-post mechanism | 2a to 2f | section 2 | d275dcca |
| R-CL99-2 | 2g, UNDATED as its own label | section 12 | c9af6bf4 |
| R-CL99-3, the deflated threshold | 3a to 3e | section 3 | d275dcca |
| R-CL99-4, protocol items P1.1 and P1.2 | 4a to 4d | section 4 | d275dcca |
| R-CL99-5, what an exploratory label may stop | 5a to 5f | section 5 | d275dcca |
| R-CL99-5 | 5g, 5h | section 12 | c9af6bf4 |
| R-CL99-5 | 5i | section 13 | 62833c8f |
| All | power at each strategy's own SESOI over its own creation holdout (the correction after the first step 4's I1) | section 18 | 5d402583 |

The first note's section 18 is a correction of its own sections 1, 5, 6 and 12. It is carried as a
correction, and the claim it corrects is not carried: **some creation batches ARE confirmatory at their
own SESOI over their own reserved holdout.**

### 1.2 New: the count the label's power uses, each option broken alone

Section 18 of the first note found that the count decides almost everything, and added it to R-CL99-1
without breaking each count as an option of its own. That is done here.

Measured by `research/measure_cl910_count_options.py`, read-only, on the live stores at
`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`, 2026-11-20. Record
`artifacts/cl910_fresh/step1_count_run1.json`. **Derived from data**: the 203 daily holdout
reservations (`data/trials/holdout_reservations.jsonl`), T2's eleven measured SESOIs (through the first
note's record `artifacts/cl910_options/own_holdout_run1.json`), the pool
(`data/trials/kc4_pool.jsonl`) and the pass rows (`data/loop_state/bg_passes.jsonl`). The grid is the
eleven SESOIs against the 203 holdouts: 2,310 cells.

Two facts from the stores bear on every option:

- **Each held-out batch registers exactly one trial.** 7,194 batches, every one of size 1. So a batch is
  one hypothesis at registration, and the multiplicity is across batches, not inside one.
- **The judge's own count is large and is known only at judgement.** The 57 passes carry
  `effective_trials` from 2 to 694, median 79. Twenty passes read 2. The count is the judge's clustered
  count, read after the development result.

| Option | What it is | Broken on the stores |
|---|---|---|
| **c1. One hypothesis** | Power at the ruled level 0.05 with no count. | 692 of 2,310 cells CONFIRMATORY: none at a SESOI below 0.80, 7 instruments at 0.80, 149 at 0.95, 199 at 2.16. So it separates batches. **Its break:** it ignores that the batch is one of thousands. A pass at c1-CONFIRMATORY is judged by a test whose bar is set over many comparisons, so c1 overstates the power that test has. |
| **c2. The judge's count** | Power at `effective_trials`. | Not available at registration: it is read at judgement, after the result (median 79, range 2 to 694). A label computed from it is computed after the data, which is what §18's *"cannot be reclassified as confirmatory after the result is observed"* forbids. At the median it reads 321 cells CONFIRMATORY (148 instruments at 1.55, 173 at 2.16). **Breaks on timing**, whatever its values. |
| **c3. The held-out batches registered** | Power at the count of batches on record, 7,188. | 161 of 2,310 cells CONFIRMATORY, all at the highest SESOI, 2.16. Every other SESOI reads EXPLORATORY on every instrument. So it separates only "very costly to trade" from the rest. Known at registration. |
| **c4. The pool's rows** (what the shipped record writes) | Power at 237,064. `registration_record.py`: *"the number of trials the pool held before this batch"*. | 121 of 2,310 cells CONFIRMATORY, all at 2.16. Every other SESOI reads EXPLORATORY everywhere. Known at registration. **It is also the count the first note's ask 2 named** (*"worked out against the number of tests on the record at that moment"*), while the same ask's evidence (*"one of four is clearly detectable"*) was read at c1 and c3. The ask as written contradicted its own evidence: at c4 none of the four measured strategies is CONFIRMATORY (CHFSGD reads 0.75). |

**What this step finds.**

1. Every count separates batches; none gives a constant label. The first note's step 1 said otherwise
   (corrected in its section 18).
2. Only c1 separates across more than one SESOI. c3 and c4 mark only the single costliest SESOI.
3. c2 is unusable at registration.
4. The first note's ask 2 named c4 and argued from c1. That is an error in the ask, found here, and step
   3 must choose.

**Limits.** The grid pairs every SESOI with every holdout. A real batch has one of each, and 35 of T2's
46 strategies have no SESOI. The counts at c1 differ by one or five instruments from the first note's
section 18 (179 against 178 at 1.55, 199 against 194 at 2.16): that record rounded each holdout to two
decimals before reading it, and this one reads four. No conclusion moves.

## 2. Step 2 — research at each break

### 2.1 Carried by citation from the first note

The sources for every break of 1a to 5i were fetched on 2026-11-20 for this same ask, read in full
text, graded, and the abstract-only ones marked NOT USED, in the first note's sections 7 to 11 (commit
871ab5ee). Their verdicts are carried, not re-argued. The quotes each verdict stands on, verbatim from
that commit:

| Break | Verdict carried | Quote it stands on (first note, section) |
|---|---|---|
| No source defends 0.80 power as a gate (R-CL99-1, R-CL99-5) | A: Lakens 2022; Bacchetti 2010 | Lakens: *"the default recommendation to aim for 80% power lacks a solid justification"* (section 8) |
| The SESOI has the endorsed form | A: Lakens, Scheel & Isager 2018 | *"The SESOI is thus independent of the outcome of the study, and should be determined before looking at the data."* (section 8) |
| Exploratory converts by later evidence on data not used for discovery (R-CL99-5) | A: Nosek et al. 2018; Harvey, Liu & Zhu 2016 | Harvey, Liu & Zhu: *"When feasible, out-of-sample testing is the cleanest way to rule out spurious factors."* (section 8) |
| Pooling raises power (5h) | A: Button et al. 2013 | *"Combining data increases the total sample size (and therefore power)"* (section 8) |
| No policy reads an undated record as prospective (R-CL99-2) | A: Dechartres 2016; Pscheidl 2025 | Pscheidl: *"Retrospectively registered or non-registered RCTs were rated as 'exclude'"* (section 9) |
| A date counts when a third party attests it (R-CL99-2, R-CL99-4) | A (standard): RFC 3161; ICMJE | ICMJE: *"Retrospective registration, for example at the time of manuscript submission, meets none of these purposes."* (section 9) |
| The level is fixed before the data, the critical value is not (R-CL99-3) | A: Romano & Wolf 2005; Hsu, Hsu & Kuan | Hsu, Hsu & Kuan: *"Given the pre-specified level α0, the bootstrapped SPA critical value is determined as"* (section 10) |
| No source uses a Bonferroni hurdle at a nominal count of thousands (R-CL99-3) | A: Harvey, Liu & Zhu 2016; Chordia, Goyal & Saretto (a draft, shapes only) | Harvey, Liu & Zhu: *"Should a t-ratio of 3.0 be used for every factor proposed in the future? Probably not."* (section 10) |

NOT USED there, and not used here: Hansen 2005, Kerr 1998, Rubin 2017 and 2022, Halpern 2002,
Wagenmakers 2012 and the others that note's sections 8 to 10 list.

### 2.2 New: sources on the count the label's power uses (c1 to c4)

Fetched 2026-11-20 for this note by one research-leg agent, read as text through the fetch tool. The
tool caps a quote at about 125 characters, so the quotes are exact fragments. No PDF could be rendered.

| Grade | Source | Depth read | What it says (verbatim fragments) | Scope limit |
|---|---|---|---|---|
| A | Lakens (2022), "Sample Size Justification", Collabra 8(1); the author's own revision-1 manuscript source (the publisher refused the fetch) | full text, two passes; NOT the version of record | *"If researchers correct the alpha level when testing multiple hypotheses,"* *"the a-priori power analysis should be based on this corrected alpha level."* Example: *"and a Bonferroni correction is used, the a-priori power analysis should be based on a corrected alpha level of .0125."* And: *"Make sure to correct for multiple comparisons where needed."* | Its k is the tests planned in one study (four, in the example). It says nothing on counting every test ever run, and it leaves "where needed" open. |
| A | Harvey & Liu (2020), "False (and Missed) Discoveries in Financial Economics", JF 75(5); arXiv 2006.04269 | full text of the preprint, two passes | *"the price we have to pay for making fewer Type I errors is a higher Type II error rate."* *"thresholds need to be higher when more strategies are tested."* *"we set the Type I error rate at α and find the corresponding Type II error rate."* | Their Type II rate is computed at the threshold that meets the multiple-testing target. Its denominator is the declared negatives, so it is not classical per-test power. Their k is the strategies in the data set evaluated (484 managers; 18,113 anomalies). |
| A | Vickerstaff, Omar & Ambler (2019), BMC Med Res Methodol 19:129; Europe PMC full-text XML | full text, two passes | *"To account for multiplicity in the sample size calculation, we recommend that the Bonferroni adjustment is used."* *"The power requirements of a trial should match the clinical objective."* *"It is not necessary to control the FWER for all types of trial designs"* *"it is generally accepted that adjustments to control the FWER are required in confirmatory studies"* | k is one trial's primary outcomes. It ties the need for a familywise correction to confirmatory designs. |
| C (an unrefereed preprint; nothing sold). **Argues the other way.** | Pawitan & Sjölander (2020), "Dealing with multiple testing: To adjust or not to adjust", arXiv 2010.02205 | full text, one pass | *"Strict adherence to multiple-testing adjustment protects against inflation of type-I errors and increases type-II errors."* *"any test can legitimately belong to distinct collections"* | The family has no principled boundary. That cuts against both "the tests in this study" and "every test ever run". It gives no power rule. Shapes only. |

**NOT USED** (not read in full text): Rothman (1990), "No adjustments are needed for multiple
comparisons" (the scan was unreadable, and it was seen only second-hand through Pawitan & Sjölander);
Rubin (2021), "When to adjust alpha during multiple testing", Synthese (abstract only; the most direct
source on which k, owed a re-fetch with a PDF reader); Perneger (1998), BMJ (a captcha); FDA (2022),
"Multiple Endpoints in Clinical Trials" (the PDF was unreadable).

**What these settle.** Three A sources agree that where a correction is part of the test that will be
applied, power is computed at the corrected level. So c1, power at no count, overstates the power of a
test whose bar is set over many comparisons, and step 1's break of c1 stands.

**What they leave open: which k.** Every A source takes k from the test actually performed: the tests
in the planned study, the trial's outcomes, the strategies in the data set evaluated. None read in full
text sets k at "every test ever run". On our record the test actually performed is the judge's SPA
over *"EVERY CONFIGURATION COMPARED IN THE RUN"* (R-KILL-2, `adaptive_apex/governance/ruling_register.py`).
R-KILL-2's own basis measured that the SPA barely moves with that count: *"growing S207's pool from its
own 3 configurations to all 30 swept moved its p-value 0.0140 -> 0.0190"*. The judge's count is read
at judgement (c2), so it cannot date a label. The counts on record at registration, c3 and c4, are
estate-wide counts, and no A source uses one as k.

**Where they conflict.** Lakens and Vickerstaff tie the correction to a planned family; Pawitan and
Sjölander say no family is principled. Harvey and Liu's power is a declared-negatives rate and cannot be
swapped for a per-test Bonferroni power.

### 2.3 What the research does to the count options

| Option | What the sources say |
|---|---|
| c1, one hypothesis | It overstates the power of the test actually applied wherever that test corrects (three A sources). It is kept only as the kinder figure shown beside. |
| c2, the judge's count | The k the sources would choose, because it is the test actually performed. But it is read after the result, and it breaks on timing (step 1), which no source overrides. |
| c3, held-out batches | An estate-wide count. No A source uses one as k. |
| c4, pool rows (shipped) | The same, and larger. No A source uses one. |

The research adds one option, **c5: the count of configurations the run will compare, fixed when the
run is set up**. That is the judge's k, known before the data. It is owed a break on the stores before
step 3 may use it.

## 3. Step 1 again, for the count options added after it

### 3.1 c5 and c6, each broken alone on the stores

Breaking c5 turned up a sixth option, c6, so both are broken here, in this commit, before step 3 may
use either. Measured by `research/measure_cl910_count_options_b.py`, read-only, on the live stores,
2026-11-20. Record `artifacts/cl910_fresh/step1_count_run2.json`. **Derived from data**: the pass rows
(`data/loop_state/bg_passes.jsonl`) and the pool (`data/trials/kc4_pool.jsonl`), read through the
shipped `trial_registry.read` and `pool_deflation.read_pool`.

| Option | What it is | Broken on the stores |
|---|---|---|
| **c5. The run's configuration count, fixed at set-up** | Power at the count the SPA compares, R-KILL-2's *"EVERY CONFIGURATION COMPARED IN THE RUN"*. | **The test it models was applied to no recorded pass.** Of the 57 passes, 34 carry `kc4_spa` *"not run: the SPA needs the instrument's swept timing pool"*, and 23 carry none. No pool field records a configuration count: the pool row has 15 fields, and none names a count, a grid or a comparison set. So c5 has no value on the record at registration, and it describes a test the record shows was not run. |
| **c6. The programme's clustered count at registration** | Power at the shipped `pool_deflation.read_pool(...).effective_trials`, read as of the registration day. This is the count the creation score deflates against (R-CL-23), and the creation score is what the judge applied on every recorded pass. | Computable before the batch's data: `read_pool` is *"a pure function of the trials and `as_of`"*, and a trial dated after `as_of` *"does not exist yet"*. Daily, it reads **8,239** on 2026-10-13, **10,671** on 2026-11-01 and **16,972** on 2026-11-20. So it doubled in five weeks, and a label read at registration falls as the programme grows: two identical batches registered a month apart get different labels. §18 wants that: the count is *"monotonic across the programme, never reset"*. At 16,972, **150 of 2,310 cells read CONFIRMATORY, all at SESOI 2.16**, between c3 (161) and c4 (121). Its own docstring calls it an overcount (*"The sum treats cells as independent, an overcount"*). |

**Two facts this corrects in step 1.**

- c2's measured values (2 to 694, median 79) are the judge's counts as written on the pass rows, and
  `pool_deflation`'s own docstring says how most of them arose: *"The judge passed the cluster count of
  ONE cell's grid, 2 on most rows"*, and *"34 holds judged in one sweep read 11 up to 694"*. That was
  CL-07's defect. So c2's values on the record are not the programme count the judge now uses, and c2
  breaks on its values as well as on timing.
- Section 2.2 took the SPA to be "the test actually performed". On the record it is not: the creation
  score at the programme's clustered count is what was applied. The sources' rule, k from the test
  actually performed, therefore points at c6, not c5.

**What this step finds for the count.** Four counts are known at registration: c1, c3, c4 and c6. Of
these, c6 alone is the count of the test the judge actually applies. At today's size it labels only the
costliest SESOI CONFIRMATORY, as c3 and c4 do. c1 labels five SESOIs.

### 3.2 Which test DECIDED each recorded pass, and what that breaks

Writing 3.1 raised a question it did not answer: the creation score is applied, but does it decide?
Measured by `research/measure_cl910_applied_test.py`, read-only, record
`artifacts/cl910_fresh/step1_applied_test_run1.json`, **derived from data**
(`data/loop_state/bg_passes.jsonl`, 57 rows).

- **34 passes (October 2026, route `hold-premium`, `premium-stage-1`)** were nominated by `psr-dev`: a
  dev PSR(0) against **0.95**, a one-hypothesis bar, on all 34. Each `judgement_reason` says the creation
  score *"is a RANKING score and gated nothing"*. Each `kc4_spa` reads *"not run: the SPA needs the
  instrument's swept timing pool"*.
- **23 passes (August to October)** carry no route, no nominator and no `kc4_spa`. The row does not
  say what decided them.

So on the record the statistic that decided a pass is a one-hypothesis bar for 34 of 57, and unknown
for 23. The SPA at R-KILL-2's level, and the creation score at the programme's count, each decided
none. This note does not claim that is a defect: the pass row declares the SPA's absence and its
reason, and whether the premium stage's nomination meets R-KILL-1 is outside these five asks.
Routed by R4: step 2 (the row's own words) gives the reason, and step 5 (the store) gives the count.

**What it breaks.**

| Option | The break, on this record |
|---|---|
| **3c**, the ruled SPA level as `deflated_threshold` (and 3d's first half) | Section 3 of the first note said it *"is the bar the judge really applies"*. On the record it decided no recorded pass. It is still the ruled level for the test R-KILL-1 names, so a row may carry it, but as the RULED bar, not as the applied one. |
| **c6**, the programme's clustered count | It is the count the creation score uses, and the creation score gated nothing (addendum 621, and the row's own words). So c6 is the count of a test that is applied and does not decide. |
| **c1**, one hypothesis | The decisive bar on 34 of 57 passes is a one-hypothesis bar. So c1 is the count of the test that decides today, which is the weakness section 2.2 names: a pass the count does not deflate. |

**What this step finds.** No count is both "the test that decides" and "a test that corrects for the
programme". Today's deciding test does not correct, and today's correcting test does not decide. A
label read at c1 describes the deciding test truthfully. A label read at c6 describes the deflation
§18 asks for (*"after multiple-testing deflation for k_eff"*), which on the record decides nothing.
Step 3 must choose, and say which it describes.

## 4. Step 3 — the refined set and the recommendation for each ask

Each recommendation is stated here, from steps 1 and 2 (sections 1 to 3, and the first note's sections
1 to 13 and 18), before anything is pre-registered or simulated. Step 4 can overturn one. It cannot be
used to choose one afterwards.

**A dated note on this note's opening paragraph (2026-11-20).** It says the first note's heading form
*"cannot be repaired after the fact"*. That stopped being true at F249 (b0bf728c): the heading-only
rename f8d0f18c turned the first note READY. This note is still owed, because the revised asks were
never pre-registered or simulated, which a READY reading does not cover.

### 4.1 R-CL99-1, the effect size and the count. Recommendation: 1c with 1f, power read at c6, c1 beside.

- **Effect size: unchanged from the first note's step 3 (its section 14).** It is the ratified SESOI,
  by its ratified formula, at the framework's size. Where the SESOI computes, the row records the
  ratio of the detectable effect to it, and the years the window falls short (1f). Where it cannot
  compute, the row names the missing input.
- **The count: c6**, the programme's clustered count as of the registration day, read through the
  shipped `pool_deflation.read_pool`. Beside it the row records the power at one hypothesis (c1),
  named as *"the power of a one-hypothesis bar"*.
- **Why c6.** Three A sources compute power at the corrected level wherever the test corrects
  (section 2.2), and §18 asks for the label after deflation for k_eff. c6 is the estate's own
  programme count. It is ruled (R-CL-23), monotonic and never reset as §18 requires, known before the
  batch's data, and it already has its owner, so nothing is duplicated. It is closer to an effective
  count than c3 or c4. c2 breaks on timing and on its values (3.1). c5 has no value on the record and
  describes a test that was not run. c3 and c4 are nominal counts that no A source uses.
- **Why c1 is kept beside it.** On the record, the bar that decides a pass is a one-hypothesis bar (34
  of 57, section 3.2). Without c1 the row would hide what the deciding test can see.
- **Its stated weaknesses.** At today's size c6 labels only the costliest SESOI CONFIRMATORY (150 of
  2,310 cells). It falls as the programme grows: it doubled in five weeks. And the deflation it
  describes decides nothing on the record today. The label is still information, and it is the
  information §18 names.
- **Corrects the first note's ask 2, item 4**, which said *"worked out against the number of tests on
  the record at that moment"*. That reads as the pool's 237,064 rows (c4, which the shipped
  `registration_record` writes as `k_eff_at_registration`), while the ask's evidence was read at one
  hypothesis and at 7,188 batches. The ask now names its count, c6, and the field
  `k_eff_at_registration` stays the nominal count that `hypothesis_registry` rules for it: two fields,
  two counts, each named.
- **Dropped:** c2, c3, c4 and c5 for the label; 1a, 1b, 1d and 1e, as in the first note.

### 4.2 R-CL99-3, the deflated threshold. Recommendation: 3d revised.

Record both scalars, each named. `deflated_threshold` carries the SPA's level 0.05, **named as the
RULED bar** of the test R-KILL-1 names, with the pool rule and the count at registration. Beside it the
row carries FIX4 §3.1's Bonferroni z at the nominal count `k_eff_at_registration`, named as the
deflation that count implies.

- **What changed from the first note.** Its words *"never applied"* are withdrawn (its I7). The words
  *"the bar the judge really applies"* are also withdrawn (section 3.2): the SPA decided no recorded
  pass. The row says "ruled", not "applied".
- **Why.** The level is fixed before the data and the critical value is not (Romano & Wolf; Hsu, Hsu
  & Kuan; A). R-KILL-2 rules the level. FIX4 defines the z.
- **Separate, not asked.** Whether either figure should decide a pass, and whether the premium stage's
  one-hypothesis nomination meets R-KILL-1. Each would change which strategies pass.
- **Dropped:** 3a, 3b alone, 3c alone and 3e, as in the first note.

### 4.3 R-CL99-5, what an exploratory label may stop. Recommendation: 5i with 5h, and 5e's permanence.

Unchanged in substance from the first note's section 19:

1. The label applies to every strategy, old and new.
2. It stops one step, from forward testing to an exploitation allocation. It does not stop entry to
   forward testing as an exploratory or evidence-acquisition allocation (§19).
3. The confirmatory test is registered before its data. Where no single strategy can reach 0.80 power
   alone, it is the pooled forward book. A strategy that can reach it alone is tested alone.
4. The label is permanent and is never rewritten after a result.

- **Why.** Refusing at creation keeps few true edges, while the recommended route keeps most. The
  first note measured that at the passes' windows. Step 4 re-tests it at the reserved holdouts and at
  c6.
- **Dropped:** 5b, 5c, 5d, 5f and 5g alone, as in the first note.

### 4.4 R-CL99-2, dating an ex-post mechanism. Recommendation: 2c, 2d and 2e, with 2g as a label.

This is unchanged from the first note. Going forward, the run's own stamp goes on the registration row
and the ruling dates are kept as data. For the past, one dated table classes each ruled family
RULED_BEFORE, RULED_AFTER or UNDATED. UNDATED is its own label, read as not ex ante, and it refuses
nothing.

### 4.5 R-CL99-4, protocol items P1.1 and P1.2. Recommendation: 4d now, 4c after the builds.

This is unchanged from the first note. No figure, threshold or policy moves, so no simulation applies.

### 4.6 What step 4 must test, and what would overturn a recommendation

| Recommendation | The claim a simulation can break | Worlds it must contain (new in this note, against the first) |
|---|---|---|
| R-CL99-1, the count c6 | A CONFIRMATORY label at c6 marks passes that are true edges more often than EXPLORATORY ones. If it does not, the label is decoration, and c1 alone (or 1d) would do. | The 203 reserved holdouts (section 1.2), not the 34 pass windows. c6 at its measured values. |
| R-CL99-1, the label is fixed before the data | Among null candidates, the label is independent of whether the candidate passes. | A plant that computes the label from the observed result. |
| R-CL99-1, 1f | The ratio still orders passes on the reserved holdouts. | As above. |
| R-CL99-5 | The recommended route promotes far more true edges than refusing at the c6 label, and the pooled test holds its level with no true edge. | The reserved holdouts; refusal read at c6, not at a candidate count. |
| R-CL99-3 | The two scalars carry different information: the z at the nominal count is neither vacuous nor a near copy of the level. | The reserved holdouts; the nominal count at registration. |
| R-CL99-2 | Reading UNDATED as not ex ante mislabels fewer families. | Deterministic, with no draw. It is reported, not barred, because its value is computable before any gate. |

## 5. Step 4 — Pre-registration

Session A15, 2026-11-20. **Committed before the gate script exists.** The gate,
`scripts/mc_cl910_fresh_step4.py`, is then committed ALONE, before any scored run, and the results
cite this commit and the gate's blob in a third commit. Nothing in the estate is built.

**What is reused, said now (break-test: reused holdout).** The world design follows the first note's
gate (its section 16). Its results are known to this author: the first note's I1, I3 and I7 figures in
particular. So where an invariant below re-tests a figure that note already reported, a pass is a
confirmation on new inputs, not an independent test. What is new: the windows (203 reserved holdouts in
place of 34 pass windows), the count (c6 in place of a candidate count of 500), the seeds, and three
invariants (J3, J4 and J7's two-sided bar) that no earlier run scored.

**The shipped path.** Every power and label is computed by the shipped `adaptive_apex.research.sesoi`
(`power_at`, `label`, `ALPHA`, `POWER_BAR`, `CONFIRMATORY`). The detectable effect comes from
`adaptive_apex.research.registration_record.detectable_effect`. The script wraps them and re-derives
neither.

**Not simulated.** Not the SPA, and not PSR's skew and kurtosis terms. Returns are not generated bar by
bar. A candidate with true annual Sharpe S over Y years has holdout statistic S·√Y plus a standard
normal draw. A creation pass is that statistic above the one-sided 0.05 bar, the same standard as the
one-hypothesis bar that decided 34 of the 57 recorded passes (section 3.2). Costs enter only through
the SESOI.

### 5.1 Inputs, pinned

| Input | Value | Basis |
|---|---|---|
| SESOIs | T2's eleven measured: 0.213, 0.2971, 0.3144, 0.4611, 0.4949, 0.6883, 0.8021, 0.9533, 1.0131, 1.5541, 2.1603 | derived from data; record `artifacts/cl910_fresh/step1_count_run1.json`, blob 18f35e66 |
| Holdout windows | the 203 daily reservations' holdout years, 1.02 to 10.51, median 8.95 | derived from data; the same record, blob 18f35e66 |
| c6, the label's count | 16,972, the daily programme count on 2026-11-20 | derived from data; `artifacts/cl910_fresh/step1_count_run2.json`, blob 958cd35b |
| c6 at other days (reported only) | 8,239 (2026-10-13), and twice 16,972 (33,944) | 8,239 is derived from data (the same record); the doubling is chosen a priori, because the count doubled in the five weeks measured |
| Nominal count for the z | 237,064 pool rows (`k_eff_at_registration`) | derived from data; first note's `artifacts/cl910_options/step1_run1.json`, blob f929e6b3 |
| Forward correlation | 0.177, 0.416, 0.704 | derived from data; first note's `artifacts/cl910_options/step1b_run1.json`, blob 26594f12 |
| Dating mix | 5 before, 8 after, 16 undated | derived from data; blob f929e6b3 |
| Share of true edges, p0 | 0, 0.05, 0.10, 0.30 | chosen a priori: the stores cannot give it. 0 is the null world, and 0.30 is deliberately generous |
| A true edge's size | TIED: 1 or 2 times the candidate's own SESOI, equally likely. INDEPENDENT: one of the eleven SESOIs, drawn without regard to the candidate's own | chosen a priori. TIED assumes edges scale with the SESOI, which nothing on the stores supports or refutes, so INDEPENDENT is run beside it |
| Forward horizons | 3, 5 and 10 years | chosen a priori: the horizons the first note read |
| Candidates a world; worlds a cell | 500; 2,000 | chosen a priori: a Monte Carlo standard error near 0.005 on a 0.05 rate |

The gate reads both fresh records from disk and refuses to run if any literal differs.

### 5.2 Policies

Every world draws 500 candidates, each with a SESOI and a holdout from the inputs. A share p0 of them
are true edges. A candidate passes creation when its holdout statistic clears the one-sided 0.05 bar.
Then each policy acts:

- **5a** promotes every creation pass.
- **5b-c6** promotes a creation pass only if its label at registration is CONFIRMATORY at c6.
- **5b-c1** is the same at one hypothesis. It is reported only.
- **5g** promotes a strategy when its own forward statistic clears 0.05 divided by the number sent forward.
- **5i+5h** promotes the whole forward book when the equal-weight book's forward statistic clears the one-sided 0.05 bar. The book's variance is its own (n + n(n−1)ρ), at the world's true ρ.

Forward statistics are drawn with pairwise correlation ρ through one common factor.

### 5.3 Invariants, each with its material bar and what failing it does

| Id | Invariant | Material bar | If it fails |
|---|---|---|---|
| **J1** | The recommended route (5i+5h) promotes materially more of the true edges that passed creation than refusing at the c6 label (5b-c6). | 5i+5h minus 5b-c6 ≥ 0.30, at ρ 0.416 and horizon 5, for p0 0.10 and 0.30, in TIED and INDEPENDENT both | **R-CL99-5 changes:** refusing at the label is competitive, and the ask is re-opened from the first note's section 5 |
| **J2** | The pooled test holds its level with no true edge. | at p0 = 0, the book is promoted in at most 0.05 + 3 standard errors of worlds, at every ρ and horizon (TIED) | 5h is not a valid test. R-CL99-5 loses its second half |
| **J3** | The c6 label carries information: a creation pass labelled CONFIRMATORY at c6 is a true edge more often than one labelled EXPLORATORY. | share true among CONFIRMATORY passes minus share true among EXPLORATORY passes ≥ 0.10, TIED, p0 0.10 | **R-CL99-1 changes:** the c6 label is decoration, and the row records the c1 power and the ratio only |
| **J4** | The label is fixed before the data: among null candidates, being labelled CONFIRMATORY at c6 does not depend on passing. | the absolute difference between the CONFIRMATORY share among null passes and among null non-passes ≤ 0.02, TIED, p0 0.10 | the gate cannot be trusted to read the label from registration inputs. It is a fault of the gate, and the run is void |
| **J5** | The per-strategy forward test cannot finish, so 5g alone does not make 5h unnecessary. | 5g promotes fewer than 0.50 of the true edges of 1 × SESOI that passed creation, at horizon 5, ρ 0.416, p0 0.10, TIED | **R-CL99-5 changes:** 5i with 5g, and 5h is dropped |
| **J6** | 1f still orders passes on the reserved holdouts: a pass in the lowest third of detectable-over-SESOI is a true edge more often than one in the highest third. | gap ≥ 0.10, TIED, p0 0.10 | **R-CL99-1 changes:** 1f is dropped and 1d would do |
| **J7** | The two scalars of R-CL99-3 differ: among the true edges that clear the 0.05 level, the share that also clears FIX4's two-sided Bonferroni z at the nominal count 237,064 is neither near 0 nor near 1. | between 0.10 and 0.90, at p0 0.10, in TIED and INDEPENDENT both | below 0.10: the z is vacuous as a yardstick, and the row names it so. Above 0.90: the z duplicates the level, and **R-CL99-3 changes** to recording the level only |

**Reported whichever way they go, and not bars:**

- **R1**, the share of nulls inside a book that 5i+5h promotes, at every cell.
- **R2**, J3 and J6 in the INDEPENDENT worlds.
- **R3**, J3's gap read at c1 instead of c6, and 5b-c1's share of true edges promoted.
- **R4**, J1 and J5 at every ρ and horizon.
- **R5**, J3's gap, and the share of creation passes labelled CONFIRMATORY, at c6 = 8,239, 16,972 and 33,944: what the label's fall with the programme's growth does.
- **R6**, J7's share at c6 and at 7,188 batches, beside the nominal count.
- **R7**, for R-CL99-2, by arithmetic: misclassified families out of 16 under each reading at q = 5/13, and the probability that q < 0.5 under a Jeffreys Beta(5.5, 8.5).

### 5.4 Plants: each must turn its own invariant RED on both fixed seeds

- `--plant-independence`: the book's statistic is divided by √n. **J2 must fail.**
- `--plant-hindsight`: the c6 label's power is computed at the candidate's observed holdout Sharpe, not at its SESOI. **J4 must fail.**
- `--plant-shuffle`: the c6 label and the ratio are each permuted across candidates before they are read. **J3 and J6 must fail.**
- `--plant-level-as-z`: the z is replaced by the level's own one-sided cut. **J7 must fail (above 0.90).**

A plant that does not turn its invariant red means that invariant cannot see the fault it exists for.
The gate is then not evidence for it, and the results say so.

### 5.5 Seeds

Fixed: **1243** and **1910**. They are new: the first note's gate used 243 and 910. Fresh: **the
integer value, base 16, of the first eight hex characters of this pre-registration's own commit
sha**. Nobody can know it before this commit exists, and nobody can choose it after. It is run once,
after the fixed seeds, by `--seed`. An invariant holds only if it holds on all three seeds.

### 5.6 What this cannot settle

p0 and a true edge's size are chosen, not measured. The simulation can show that a recommendation
fails under these worlds. It cannot show that these worlds are ours. The 203 reservations pair with
the eleven SESOIs by draw, not by the strategy that would trade them.

## 6. Step 4 — Results, against the pre-registration at 57b7fb02

Gate `scripts/mc_cl910_fresh_step4.py`, committed alone at 8e1e13db (blob dcd89eed) after the
pre-registration 57b7fb02 and before any world was drawn, and not edited since. Run 2026-11-20 on the
fixed seeds 1243 and 1910 and the fresh seed 1471675138 (= int("57b7fb02", 16)). Records, each
published once through `gate_report.write_record`, under `artifacts/cl910_fresh/`:
`gate_fixed_seeds.json` (30797d38), `gate_fresh_seed_1471675138.json` (77836a13),
`gate_plant_independence.json` (08e716d5), `gate_plant_hindsight.json` (7f8e9606),
`gate_plant_shuffle.json` (77714b95) and `gate_plant_level_as_z.json` (24fcd001).

**A dated correction of this note (2026-11-20), found when the gate checked its inputs.** Sections
1.2, 4.6, 5.1 and 5.6 say "203" reserved holdouts. The record they cite, and that the pre-registration
pins by blob (18f35e66), holds **210**: the grid of 2,310 cells is 11 × 210. "203" was the first note's
count, from before the store grew, carried over unchecked. The gate ran on the 210, as the pinned blob
says, and its docstring states the discrepancy. Nothing in sections 1 to 5 is rewritten.

**Five invariants hold on all three seeds, J3 fails on one, and J4 is not evidence.**

| Id | Invariant | Bar | 1243 | 1910 | Fresh | Verdict |
|---|---|---|---|---|---|---|
| J1 | 5i+5h minus 5b-c6, of true edges past creation (TIED 0.10; 0.30; INDEPENDENT 0.10; 0.30) | ≥ 0.30 | 0.82; 0.90; 0.60; 0.86 | 0.82; 0.90; 0.58; 0.85 | 0.83; 0.90; 0.58; 0.86 | holds |
| J2 | the pooled test's level with no true edge, worst cell minus its bound | ≤ 0 | −0.015 | −0.003 | −0.010 | holds |
| J3 | share true, c6-CONFIRMATORY passes minus c6-EXPLORATORY passes | ≥ 0.10 | 0.1037 | **0.0988** | 0.1002 | **FAILS** (on 1910) |
| J4 | null candidates, CONFIRMATORY share among passes minus among non-passes | ≤ 0.02 | 0.0004 | 0.0014 | 0.0008 | holds, **but its plant failed: not evidence** |
| J5 | 5g, true edges of 1 × SESOI, horizon 5 | < 0.50 | 0.326 | 0.317 | 0.319 | holds |
| J6 | 1f, lowest ratio third minus highest | ≥ 0.10 | 0.229 | 0.230 | 0.227 | holds |
| J7 | true edges past the level that also clear the z at 237,064 (TIED; INDEPENDENT) | 0.10 to 0.90 | 0.286; 0.152 | 0.286; 0.155 | 0.283; 0.153 | holds |

**The plants.**

- `--plant-independence` turns J2 RED on both fixed seeds (worst cell 0.28 above its bound). J2 sees its fault.
- `--plant-shuffle` turns J3 and J6 RED on both (J3 0.001 and −0.008; J6 0.003 and −0.002). Both see their fault.
- `--plant-level-as-z` turns J7 RED on both (1.00 in TIED and INDEPENDENT). J7 sees its fault.
- `--plant-hindsight` **does not turn J4 red** (0.000 on both seeds). Read at a null's observed Sharpe, the power at c6 = 16,972 never reaches 0.80, so no null is labelled CONFIRMATORY whether it passed or not, and J4's difference is zero. **J4 was the wrong invariant for this fault, and the gate is not evidence that the label is fixed before the data.** The fault does show elsewhere: J3 jumps from 0.10 to 0.48 and 5b-c6 from 0.10 to 0.27 of true edges past creation. That is a reading after the run, not a pre-registered test. The claim that the label is fixed before the data rests on its construction, not on this gate: the label is computed from the SESOI, the holdout's length and the count, none of them a result.

**Reported whichever way they went** (seed 1243; the other two seeds agree to the second decimal unless shown):

- **R1, nulls inside a book 5i+5h promotes** (TIED, ρ 0.416, horizon 5): 0.57 at p0 0.05, 0.40 at 0.10, 0.15 at 0.30. As in the first note: at a tenth true, four in ten members of a promoted book have no edge.
- **R2, INDEPENDENT worlds.** J3's gap is 0.01 to 0.04, and J6's is 0.02 to 0.04. Neither the c6 label nor 1f orders passes when edges do not scale with the SESOI.
- **R3, the c1 label.** J3's gap read at c1 is **0.14** (TIED, all three seeds, against c6's 0.10) and 0.03 in INDEPENDENT. Refusing at c1 keeps 0.44 of true edges past creation, and refusing at c6 keeps 0.10.
- **R4, every cell.** 5i+5h promotes 0.80, 0.92 and 0.99 of true edges at horizons 3, 5 and 10 (ρ 0.416), and 0.62, 0.80 and 0.96 at ρ 0.704. 5g promotes 0.20, 0.33 and 0.50 of 1 × SESOI edges at horizons 3, 5 and 10: at ten years it sits on J5's bar (0.505, 0.495, 0.494).
- **R5, the label as the programme grows.** At c6 = 8,239, 16,972 and 33,944 the share of passes labelled CONFIRMATORY is 0.091, 0.086 and 0.085, and J3's gap is 0.106, 0.104 and 0.103. Doubling the count barely moves the label, because only the costliest SESOI is ever CONFIRMATORY at any of these counts.
- **R6, the z at other counts** (TIED, 0.10): 0.37 at 7,188, 0.35 at 16,972 and 0.29 at 237,064. INDEPENDENT: 0.22, 0.20 and 0.15.
- **R7, dating (arithmetic).** At q = 5/13, reading UNDATED as not ex ante misclassifies 6.15 of 16 families against 9.85 for reading it as ex ante. Under a Jeffreys Beta(5.5, 8.5), the probability that q < 0.5 is 0.80. So the reading is the better bet, and one in five times it is not.

### 6.1 What the results do, as pre-registered

- **J3 fails, so R-CL99-1 changes, as pre-registered:** *"the c6 label is decoration, and the row records the c1 power and the ratio only."* The miss is narrow, 0.0988 against 0.10, but the rule was set before the run, so it stands. R3 and R5 show why: at every programme count measured, c6 labels only the single costliest SESOI, so it says little that the SESOI itself does not. **What this leaves in conflict:** step 2's three A sources compute power at the corrected level, and the recommended row now reads power at no count. The row must therefore name the c1 power as *"the power of a one-hypothesis bar"*, which is the bar that decided 34 of the 57 recorded passes (section 3.2), and must not present it as power after deflation. The deflation is carried by the row's other fields: `k_eff_at_registration` and R-CL99-3's z.
- **J1, J2 and J5 hold, so R-CL99-5 stands** at the reserved holdouts and against refusal at c6, with the measured cost R1.
- **J6 holds, so 1f stays**, under the condition R2 states: it orders passes only if edges scale with the SESOI.
- **J7 holds, so R-CL99-3's revised 3d stands.** The z at the nominal count passes about three in ten true edges the level passes (TIED) and one and a half in ten (INDEPENDENT). It is neither vacuous nor a copy of the level.
- **J4 is not evidence** (its plant failed). This changes no recommendation, because no recommendation rested on J4 alone.

**Agreement:** code, vault and research agree that §18's four fields are owed at registration, that the
level of the judge's test is fixed before the result and its critical value is not, and that a date
the author records is weaker than one a third party attests. The pre-registered simulation agrees with
R-CL99-5, R-CL99-3 and R-CL99-2 as recommended. They **DISAGREE** in three places, each carried through:
the A sources want power at the corrected count, while the simulation finds the label at the
programme's count adds too little to keep (J3), so the row reads power at one hypothesis and says so; the
store shows the bar that decides a pass today is a one-hypothesis bar while R-KILL-1 names the SPA
(section 3.2; not asked here); and the pre-registration's J4 could not see the fault it was written for.

## 7. The five asks after this step 4

Each is stated as it would be put, in the order they depend on each other. The first note's section 19
is superseded where it differs.

- **R-CL99-3 (the pass-mark box). Recommendation: yes, as revised.** The box records the 5% level, named as the RULED bar of the test R-KILL-1 names, with the count at registration. Beside it the row records FIX4's stricter count-based figure, named as the deflation that count implies. Neither decides anything. In simulation the stricter figure passes about three in ten of the real edges the 5% level passes (J7). The first note's words "never applied" and "the bar the judge really applies" are both withdrawn. The SPA decided none of the 57 recorded passes.
- **R-CL99-1 (the effect size). Recommendation: yes, changed by step 4.** At a strategy's first test, record the smallest edge worth funding (the ratified SESOI), the power to detect it at **one hypothesis**, named as the power of a one-hypothesis bar, and how far short the window falls (the ratio). Do not record a label at the programme count. In simulation that label separated real edges from null ones by just under the 10-point bar set in advance (J3). The one-hypothesis label separated them by 14 points, but only if real edges are larger where the fundable edge is larger. Where the figure cannot be worked out, name the missing input.
- **R-CL99-5 (what an exploratory label may stop). Recommendation: yes, unchanged.** The label applies to every strategy. An exploratory strategy may enter forward testing, but may not move to a full allocation without a test fixed before its data. Where no strategy can supply that alone, the test is the pooled forward book. The label is permanent. In simulation, on our reserved holdouts, this keeps 0.92 of real edges within five years, against 0.10 for refusing at the label. It promotes a book with no real edge at about the 5% level. The cost: at one candidate in ten real, four in ten members of a promoted book have no edge.
- **R-CL99-2 (dating). Recommendation: yes, unchanged.** Mark each family as recorded first, recorded after, or cannot be dated. "Cannot be dated" is its own mark, read as not recorded first, and refuses nothing. That reading misclassifies about 6 of 16 families against about 10 the other way, and it is the better bet with probability 0.80.
- **R-CL99-4 (the checklist items). Recommendation: yes, unchanged.** Correct the stale note now, and point both items at the new record after it is built, each as its own change.
