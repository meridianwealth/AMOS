# R-CL910, fresh: the five R-CL99 asks taken through the four steps again, with a new step 4

Session A15, worktree wt-A15, 2026-11-20. Cluster F243-SECTION18-REGISTRATION-UNENFORCED (CL-910).
Research only: CL-910's ruling cell is YES, so nothing a ruling gates is built.

**Four-step: step 3 of 4**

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
