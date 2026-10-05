# R-CL36-79 — a door record that states its own decision

*Opened 2026-10-05 by the fault-log fold's fifth cluster (`L05`
`CR-DOOR-SELF-STATING`). Faults CL-36 and CL-79, both in
`adaptive_apex/research/robustness_gate.py`'s door assembler, at lines 257 and
259–265 — the same construction site, one gap.*

Grades, per the standing method: **A** peer-reviewed and replicated · **B**
practitioner-measured, self-published by someone selling something (said) ·
**C** marketing or anecdote · **E** worth pre-registering.

---

## 1. Route (R4), run today, in order

| step | what it says | outcome |
|---|---|---|
| 1 own cached data | the two judged-row stores | 2,192 rows carry the C8b `g1_door_values` block (2,185 in `bg_failures.jsonl`, 7 in `bg_passes.jsonl`). The claim survives and the figures move — section 2 |
| 2 the failing thing's own docstring | `door_records()`: *"so a judged row persists what each trial FACED and not only the verdict word — the ±1-step replay the C8 ruling asked for is computable from the record alone"* | the record's OWN stated purpose is the thing it fails at. The claim survives |
| 3 provenance AND ITS SCOPE | addendum 126 (2026-08-26) graded the fallback reason text **"cosmetic"**: *"The doors' default reason text reads 'not evaluated' when the caller passes no reason — cosmetic; the ratios above are the evaluations."* | SCOPE-LIMITED, not stale. On that date the door verdicts lived in prose in a calibration report. C8b made them a machine-read artefact on 2026-09-19 (addendum 328) and I17 gave them a consumer on 2026-10-02 (addendum 503). The grading was true of its object and its object changed. R4 clause (c)'s shape: a declared disposition bounds what it was given, never what came after |
| 4 who CONSUMES the value | `l_emitter.door_replay` (`DOOR_STEP`) reads `value` and `threshold` and publishes `pass_now` / `pass_looser` / `pass_tighter` on the strat page; `health/door_records.py` (I17) reads `state`, `value`, `threshold`; `health/store_invariants.py` (addendum 509) reads the ROW fields `kc1_ratio` / `kc1_benchmark_met`. **No consumer anywhere reads a G1 door's `reason`** — grep over `adaptive_apex/` and `scripts/` | CL-36's own step-4 claim HOLDS today, and it is the smaller half. The larger half is that a live consumer PUBLISHES a figure derived from the pair CL-79 says is wrong |
| 5 the store that records what happened | the same two stores, replayed | section 2 |
| 6 the ledger | **addendum 238 (2026-09-09), ITEM 7** | the question is ALREADY DISPOSITIONED, twice over: the verdicts are *"REJECTED_AS_INVALID, no defect"* with a branch proof, AND the route for the record is ruled. Section 3 |
| 7 external research | section 4 | reached only after 1–6 |

**No step returned silence, and no step closed the claim.** Step 6 changed what
the claim IS: not a wrong verdict, a record that cannot state a right one.

---

## 2. Leg 1 — MEASURED on this tree, 2026-10-05 (`scripts/measure_door_record.py`, artefact `artifacts/measure_door_record.json`)

Inputs: `data/loop_state/bg_failures.jsonl` and `data/loop_state/bg_passes.jsonl`,
the `g1_door_values` block only. The comparison is **imported from the consumer
that publishes it** (`l_emitter.DOOR_STEP`), not written here, so the
measurement is of the estate's own reading and not of mine.

| door | rows | PASSED | FAILED | CE | replays | DOES NOT | uncomputable | FAILED, reason says "not evaluated" | PASSED, reason blank |
|---|---|---|---|---|---|---|---|---|---|
| `kc1_risk_gate` | 2,192 | 838 | 1,354 | 0 | 1,838 | **354** | 0 | **1,334** | 838 |
| `kc2_return_floor` | 2,192 | 948 | 1,244 | 0 | 1,850 | **342** | 0 | **1,233** | 948 |
| `kc3_fragility` | 2,192 | 438 | 1,731 | 23 | 0 | 0 | **2,169** | **1,731** | 438 |
| `parameter_plateau` | 2,192 | 1,416 | 776 | 0 | 0 | 0 | 2,192 | 0 | 1,416 |
| `sample_sufficiency` | 2,192 | 170 | 2,022 | 0 | 1,347 | 0 | 845 | 0 | 170 |
| `regime_lag` | 2,192 | 2,192 | 0 | 0 | 2,192 | 0 | 0 | 0 | 2,192 |
| `drawdown_envelope` | 2,192 | 1,089 | 0 | 1,103 | 1,089 | 0 | 0 | 0 | 1,089 |
| `cost_speed_limit` | 2,192 | 1,036 | 1,156 | 0 | 2,192 | 0 | 0 | 0 | 1,036 |

### 2.1 Both rows are RESTATED, and station 1 pays for the fifth time in five clusters

**CL-79's central figure.** The row says *"about 316 KC1 and 305 KC2 rows"*.
The register row `I17`'s own Source cell says *"323 and 312"*. The detector's
docstring says *"321 and 310"*. Today it is **354 and 342**. Four records, four
numbers, one quantity — and nothing says which comparison each counted under,
which is the fault reproducing itself in the accounts of the fault. Restated
to 354 KC1 and 342 KC2 of 2,192 (16.2% and 15.6%), with the comparison named.

**CL-36's central figure.** The row says KC1 887, KC2 817, KC3 1,153,
*"2,857 records whose reason contradicts their state"*. Today: **1,334 /
1,233 / 1,731 = 4,298**. The store grew; the writer did not change. Restated.

**CL-36's 2026-10-02 correction is not contradicted, it is a different scope.**
That note reads KC3 *"FAILED 3,773, PASSED 1,373, CANNOT_EVALUATE 28 of
5,174"* — the verdict-word `g1_doors` block over the whole store. This table is
the 2,192 rows carrying the C8b `g1_door_values` block, which is the only block
with a pair to replay. Both are true of their own object.

### 2.2 The mechanism, proved rather than argued

Every one of the 354 KC1 disagreements carries `kc1_benchmark_met = null`; every
one of the 1,838 that replay carries a boolean. That is addendum 238's own
branch proof, reproduced independently today: *"null-benchmark-with-recorded-ratio
is producible ONLY by that branch"*. **So the verdicts are right and the pairs
are the wrong pairs** — `kill_criteria.evaluate_kill_criteria` compares by
DIFFERENCE when the comparator's return-per-maxDD is non-positive, and the
record stores the RATIO against 1.0, a threshold the verdict never used.

**The naive marker fails, and the failure is the finding.** My first reading
took a negative stored value as the branch marker: it catches 340 of 354. The
other 14 are the same branch with both legs negative, where ratio = neg/neg is
POSITIVE — e.g. `S-BG-18891`, PASSED at 0.9517 against 1.0, and `S-BG-17719`,
FAILED at 12.6500 against 1.0. A record you must infer a branch from is a
record you can infer the branch WRONG from, at 4%.

**And borrowing KC1's field to read KC2 is wrong on 12 rows.** `kc1_benchmark_met`
discriminates KC1 perfectly (354/354) and KC2 imperfectly: 342 disagree with it
null, but **12 rows AGREE with it null**. KC2's branch is not recoverable from
the record at all. R4 clause (a): that is the finding, not a question about
which field to trust.

### 2.3 Three things neither row names

1. **A live consumer publishes a figure from the wrong pair.** `door_replay`
   applies `value > threshold` for both KC doors and publishes the ±1-step
   sensitivity at a step of *"0.05 of the risk ratio"*. On those 696 records
   the verdict was made on a DIFFERENCE and the step is being taken on a RATIO
   scale. The metric gate's own rule (`reporting/metric_gate.py`, R-A1) is that
   a figure derived from a series the estate distrusts may not be published;
   this is a figure derived from a pair the estate's own detector has named.
2. **KC3 throws away a pair it holds.** `kc3_pass` is
   `kc3_stats.return_over_max_dd >= bh.return_over_max_dd` — a real pair — and
   `assemble` records `value=None, threshold=None`. 2,169 records are
   uncomputable by construction, not by absence of data.
3. **Two non-finite thresholds are on disk**, both on 2026-09-18, under
   `sample_sufficiency` — before `door_records`'s own `_num` guard landed.
   LEGACY, named so it is not restated as live. No row after 2026-09-18 carries
   one.

---

## 3. THE ROUTE IS ALREADY RULED — station 4, and R2's search-before-raising

Both fault rows read `Needs a ruling: no`, and `tools/rulings_tickets.py`
reports no open ticket. The record goes further than that. Addendum 238
(2026-09-09), ITEM 7, closed the verdict question AND set the route for the
record, verbatim:

> RESIDUAL, recorded not acted on (R3: the check does not change in this act):
> the raw ratio surfaces in watcher events without its branch marker — the same
> reading hazard that raised this item; if it recurs, **the fix is a branch note
> on the EMITTER's row (creation loop, its own act), never on the gate.**

It has recurred twice since: in the C8b door records ten days later (addendum
328) and in the published ±1-step replay (addendum 503). **Addendum 238's own
condition for acting is met, and its route is binding on this build:** the
branch note goes on the record the emitter writes; `kill_criteria`'s decision
is not touched. No ruling is raised, because one exists.

---

## 4. Leg 2 — the literature, graded, quotes read from the source

| Grade | Source | Read | What it says |
|---|---|---|---|
| A | Polyzotis, Zinkevich, Roy, Breck & Whang, *Data Validation for Machine Learning*, **MLSys 2019** | quoted, text extracted from the conference PDF | **ARGUES THE OTHER WAY.** Validation ALERTS, it does not block |
| B | Eiffel Software, *Design by Contract and Assertions* (the Eiffel documentation; Eiffel Software sells the Eiffel compiler and EiffelStudio — that is what they sell) | quoted | a routine either satisfies its postcondition or raises |
| B | PCAOB **AS 1215** *Audit Documentation* ¶.06 (authoritative regulation, not peer-reviewed) | quoted, text extracted from the PCAOB standards PDF | a record must let a stranger re-derive the conclusion |
| B | W3C **PROV-DM** (a W3C Recommendation; a standard, not a replicated result) | quoted | provenance exists to let someone else assess a value |
| A | Meyer, *Applying "Design by Contract"*, **IEEE Computer 25(10), 1992** | **CITED AND NOT QUOTED** — paywalled at IEEE (DOI 10.1109/2.161279); the Eiffel page above is the same author's doctrine, self-published, and graded B accordingly | — |
| C | the schema-on-read vs schema-on-write trade blogs (LinkedIn, Medium, vendor glossaries) | skimmed | NOT LEANED ON. Listed so it is on record that the industry position on write-path enforcement was looked at and graded C |

### 4.1 The source that argues the other way, and what it changed

MLSys 2019, section 3, on what the validator does with a disagreement:

> "Any disagreement is flagged as an anomaly and triggers an alert to the
> on-call for further investigation."

On refusing the batch:

> "in some cases a reasonable course of action is to let the anomalous batch
> slide out of the pipeline's rolling window, e.g., in the case of a
> data-missing anomaly where regenerating the data is impossible."

And the failure mode of an over-tight write-path check:

> "an overfitted schema is more likely to cause spurious alerts when validating
> a new batch of data, which in turn increases the cognitive overhead for the
> on-call engineers, reduces their trust in the system, and may even lead them
> to switch off data validation altogether."

**This overturned the first design.** I had the writer RAISE on a record that
cannot replay. A raise in `assemble` loses a judged row — a sweep cell that
cost a backtest — for a defect in its own bookkeeping, and under this estate's
own history the first noisy night of it is the night someone wraps the call in
a `try`. The design became: the writer **DECLARES** in the record
(`replays: false` with the reason) and never raises; the alarm stays where the
estate already put it, in I17 and the watcher. The contrary source did not
merely shape the design, it reversed a decision.

The paper also supplies the asset discipline, section 3:

> "We expect owners of pipelines to treat the schema as a production asset at
> par with source code and adopt best practices for reviewing, versioning, and
> maintaining the schema."

— which is the argument for the comparison living in the record and in ONE
owner, not in a table in a reporting module.

### 4.2 The sources that argue for it

Eiffel Software, *Design by Contract and Assertions*:

> "The precondition and postcondition ensure for use that the routine will only
> execute if called in a state in which the precondition is true, and then will
> either complete in a state in which the postcondition is true, or cause a
> postcondition violation exception."

The postcondition of a record-writer is exactly *the record replays*. Graded B
and used only for the shape, not for the enforcement — section 4.1 decides the
enforcement, and decides it against the raise.

PCAOB AS 1215 ¶.06 (quoted from the PCAOB standards PDF):

> "Audit documentation must clearly demonstrate that the work was in fact
> performed. ... Audit documentation must contain sufficient information to
> enable an experienced auditor, having no previous connection with the
> engagement: a. To understand the nature, timing, extent, and results of the
> procedures performed, evidence obtained, and conclusions reached"

*The nature of the procedure performed* is precisely the field this record
lacks. A regulated audit file may not record a conclusion without recording the
test that produced it; our door record does, 2,192 times.

W3C PROV-DM §1:

> "Provenance is information about entities, activities, and people involved in
> producing a piece of data or thing, which can be used to form assessments
> about its quality, reliability or trustworthiness."

> "deciding whether information is to be trusted"

The ACTIVITY is the missing part. We record the entity (value, threshold) and
the outcome (state) and omit the activity that joins them.

### 4.3 Honest limits of leg 2

- There is **no A-grade source arguing for a hard write-refusal on a telemetry
  record.** The only A-grade source on the question argues against it. I am not
  going to manufacture one: the write-refusal is dropped on that basis, which
  is the method working rather than a gap in it.
- Meyer 1992 is the A citation for design-by-contract and it is CITED AND NOT
  QUOTED. Nothing in this note rests on it that the quoted B source does not
  carry.
- AS 1215 and PROV-DM are standards. They are authoritative and they are not
  replicated empirical results, so they are B. The decision rests on the A
  source (section 4.1) and on leg 1.

---

## 5. Reconcile — code, vault, research, and WHY they differ

| | says | why it differs |
|---|---|---|
| **code** | `_door` blanks the reason on PASS and takes a pre-computed boolean; `assemble` has no access to the comparator legs, so it CANNOT know the branch | it was written as a recorder for doors that each had ONE comparison. KC1 and KC2 acquired a second and third branch by amendment (addendum 130, repairing 128, 2026-08-28) — **the dependency landed after the recorder was written**, which is this estate's own repeatedly-measured reason for a mismatch, not staleness |
| **vault / ledger** | addendum 126 graded the reason text cosmetic; addendum 238 ruled the route and recorded the residual; addendum 328 made the record machine-read; addendum 503 and 509 built DETECTORS for it | not a contradiction: a sequence. Each act was right about its own object. What no act did was change the WRITER — the check has now been built four times (I16, I17, addendum 509's boundary form, the benchmark's record-cannot-replay class) while the writer kept emitting records that cannot replay. **That is R3's own failure mode, at estate scale: the check, four times; the gap, never** |
| **research** | record the activity, not only the outcome; alert, do not block | agrees with the ledger's ruled route (a note on the emitter's record) and against my first design (a raise) |

Where all three agree: the record must carry the comparison. Where the research
corrects the code: the comparison belongs in the record, not in a consumer's
table. Where the research corrects ME: no raise.

---

## 6. Before adopting — the standing checklist

| check | verdict |
|---|---|
| reused holdout | not applicable: no holdout is read, no strategy is re-judged |
| hindsight labels | none. The branch is a function of the legs at decision time |
| small N per cell | 2,192 records, the smallest named cell 23 (`kc3` CANNOT_EVALUATE), reported as counts not rates |
| uncounted trials | none: nothing is selected |
| cost differences | none: no cost figure moves |
| **a settled ruling it re-opens** | **it re-opens NOTHING and it OBEYS one.** Addendum 130's KC1 amendment stands; addendum 238's "never on the gate" is binding and obeyed — the branch is derived at the EMITTER from legs it already holds on `KillCriteriaResult`. Addendum 126's cosmetic grading is SCOPE-LIMITED, not overturned |
| **an existing module it duplicates** | `tools/capability_inventory.py --check "door record"` returns two modules: `health/door_records.py` (the DETECTOR — I16/I17) and this cluster's own measurement script. **No writer-side module exists.** The branch predicate is put in ONE place (`kill_criteria`, which owns §6's rule) and read by the emitter — it is not re-implemented in `robustness_gate`, which stays a pure recorder with no estate imports |
| the published figure it moves | NAMED: the ±1-step sensitivity for 696 KC records becomes ABSENT-with-a-reason instead of a number computed on the wrong scale. Section 8 |

---

## 7. Leg 3 — simulation

`scripts/mc_door_record.py` over planted worlds: the two-way ratchet of
addendum 495's shape — a RED plant per invariant and a GREEN twin on the same
path, one fixed seed for the ratchet and a fresh seed accepted. Nine
invariants, eight plants, 400 worlds; the invariants and the plants are in that
script's own `R24` literal and the results are in
`artifacts/mc_door_record.json`, stable on a fresh seed (777333, 300 worlds).

Written BEFORE the fix and **run on HEAD first**, where it reported
`I1 x60: the shipped path does not carry it: assemble() got an unexpected
keyword argument 'kc1_record'` — the seam did not exist.

**THREE OF THE NINE INVARIANTS WERE FALSE, and the attack pass is what found
them.** Recorded here because the programme's count is now five across five
clusters (L02's I2, L03's first span check, L04's docstring substring, and two
of these):

1. **I7** counted every foreign-scale record (104 of 150) against the 70 the
   publisher withheld. A foreign scale is only a withholding where there was a
   figure to withhold; the 34 difference carry no pair at all.
2. **I6 was VACUOUS.** It compared the record-carrying `assemble` call with the
   record-free one, and both read the same verdict off the same result — so a
   plant that RE-GRADED KC1 moved both identically and I6 saw nothing. It is
   now HEAD's own three `if` blocks written out and compared value by value,
   which is what makes it a no-op proof rather than an assertion.
3. **I1 forbade a numeric pair with no comparison everywhere**, which would
   have filed a breach against an honest `regime_lag` record whose caller
   supplied the verdict — the identical shape as L03's span check against a
   gapless series. Narrowed to the KC doors as I9, with a plant of its own,
   because an invariant no plant can trip is unproven.

**Two plants were also too weak:** `--plant-blank-pass-reason` was swallowed by
the fix's own fallback, and `--plant-trust-label` forced a label to the value
it already had. A plant the fix can absorb tests nothing.

---

## 8. The verdict-moving part, named and NOT taken

A build may not move a verdict it was not authorised to move.

**Taken:** the ±1-step sensitivity published for the 696 KC records whose
comparison is not `DOOR_STEP`'s becomes ABSENT with the reason. That is the
withdrawal of a figure with no valid basis, under the estate's own
"ABSENT with the reason, never a zero" rule, and it re-judges no strategy.

**NOT taken, and surfaced on the register row:** a ±1-step for the DIFFERENCE
branch. The step *"0.05 of the risk ratio"* has no meaning on a difference of
return-per-maxDD, and choosing one is a NEW NUMBER in a path that reports
sensitivity — Hussain's, by the delegation interval's own list. Measured so the
decision has a basis: 354 KC1 and 342 KC2 records, 16.2% and 15.6% of the
block, would carry a difference-scale step if one were ruled.

**NOT taken:** anything in `kill_criteria`'s decision. The 2,192 verdicts on
disk are correct and stay byte-identical; the no-op is proven, not asserted.

---

**Agreement:** all three legs agree that a decision record must carry the
comparison that produced it, and leg 1 shows ours does not on 696 of 2,192
records while a live consumer publishes a figure derived from the missing
field. The legs DISAGREE on enforcement, and the disagreement decided the
build: the B-grade contract doctrine says raise, the A-grade production
evidence says a blocking validator gets switched off, and the A source wins —
the writer declares `replays: false` in the record and never refuses a row.
They disagree a second time on WHERE: the research would put the comparison in
the record and in one owner, the code has it in a reporting module's table, and
the ledger's own ruled route (addendum 238) settles it on the emitter's record.
Leg 1 is also the only leg that could have told us the naive branch marker is
wrong on 4% of rows and absent for KC2 entirely; no amount of reading would
have.
