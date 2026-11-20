# R-CL910: ARCH-06 §18's registration discipline, recorded and neither complete nor enforced

Session A15, worktree wt-A15, 2026-11-20. Cluster F243-SECTION18-REGISTRATION-UNENFORCED (CL-910).
The residue of F24 / CL-99: read `research/R-CL99-section18-registration-record.md` (A5) and ledger
addendum 1373 first. This note does not repeat them.

The hand is research only. CL-910's ruling cell reads YES, so the cluster holds no claim and nothing a
ruling gates is built. Five asks go to Hussain through amos-assistant: R-CL99-1 to R-CL99-5. Each owes
the four steps in strict order, one commit each. **This commit is step 1: every option, broken alone on
our stores.** Steps 2 to 4 are appended below it in later commits.

**Four-step: step 1 of 4**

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

## 1. R-CL99-1: which effect size is registered for a creation batch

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
