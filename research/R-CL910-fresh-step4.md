# R-CL910, fresh: the five R-CL99 asks taken through the four steps again, with a new step 4

Session A15, worktree wt-A15, 2026-11-20. Cluster F243-SECTION18-REGISTRATION-UNENFORCED (CL-910).
Research only: CL-910's ruling cell is YES, so nothing a ruling gates is built.

**Four-step: step 1 of 4**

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
