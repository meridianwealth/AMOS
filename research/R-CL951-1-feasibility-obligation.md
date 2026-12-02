# R-CL951-1 — should a pre-registration owe a feasibility count read before scoring, and from when?

*Session A11, 2026-12-02. F259-PREREG-CRITERION-INFEASIBLE. The build this asks about is da97856b (ledger addendum 1499): `adaptive_apex/governance/prereg_feasibility.py` and obligations F1 and F2 in `adaptive_apex/governance/ask_readiness.py`. F1 (a results record shows an empty deciding input: NOT READY) is live. F2 (a pre-registration from a date owes a `feasibility` block read before scoring) is built and HELD OFF (`FEASIBILITY_FROM = None`) on amos-assistant's word until this note reads READY. The build's own drill note is `research/R-CL951-prereg-feasibility.md`.*

**Four-step: step 1 of 4**

## 1. Step 1 — each option broken alone on our stores

**The question.** F1 sees a foregone verdict only AFTER the trial is spent. The row (CL-951) asks for the check "before the run, where an amendment is still honest". What, if anything, should oblige a gate to count its deciding inputs before it scores?

**Measured on this tree, 2026-12-02.**
- **Method:** `research/measure_r_cl951_1_options.py` reads every `scripts/mc_*.py` source (none is run) and classes it.
- **Record:** `artifacts/cl951_prereg_feasibility/r_cl951_1_step1_2026-12-02.json`.

| | all gates | first committed since 2026-11-01 |
|---|---|---|
| gates | 595 | 273 |
| read one of our stores | 304 | 122 |
| read no store (plant, census or synthetic-only gates) | 291 | 151 |
| name a deciding input | 156 | 69 |
| read a store AND name a deciding input | 93 | 35 |
| already recognise an empty input | 12 | 5 |
| carry the F2 block | 0 | 0 |

**Two live instances of the class.**
- `scripts/mc_cl803_2_tif_fees.py` (the row's own).
- `scripts/mc_cl964_1_tif_fresh_window.py`, committed alone at 9d4867e2 today by A8 for R-CL964-1, the re-test on a fresh window. It carries the same shape: `cells[f"F|{rule}"] = ("NO DECISIONS" if w.get("NO_DECISIONS") ...)` and `"holds": all(v is True for v in cells.values())`.
  - Its deciding world F is one input, so an empty F again yields a foregone FAIL.
  - F1 reads that shape (`prereg_feasibility.empty_deciding`).
  - ~~Nothing counted F before its pre-registration was committed.~~ *(struck 2026-12-02 in step 3's commit: wrong. R-CL964-1 section 3 pre-registers G5, a floor of 1,000 decisions per rule, derived from R1's 474 per rule over 5 days. A run under it reads VOID, not FAIL. Its record, artifacts/mc_cl964_1_tif_fresh_window/run1_seeds_803_1065_80302_96412.json, carries floor 1000 and F's extent, and F held decisions. Checked by reading the gate's source lines 55, 72 and 134, and the record.)*

### Option o0 — F1 only, no F2

- **What it does:** a foregone verdict reads NOT READY after the run. Nothing obliges a count before.
- **Break, on the stores:**
  - The two instances above were both found only by the builder.
  - Under o0 the second gate (9d4867e2) can still spend its scored run on an empty F, and the ask is stopped only afterwards.
  - The row names that as the waste and the temptation ("it invites changing the criterion after the result is seen").
- **Breaks:** the check sits after the run, where the row says an amendment is no longer honest.

### Option o1 — F2 from a date (as built, held off)

- **What it does:** a pre-registration landing on or after `FEASIBILITY_FROM` owes a results record whose `feasibility` block was read before scoring.
- **Break, on the stores:**
  - Of the 273 gates first committed since 2026-11-01, 151 (55%) read no store.
  - Their verdicts are plant invariants, censuses or synthetic worlds, where "decisions held by a deciding input" has no referent.
  - F2 as built does not distinguish them, so a plant-only gate would owe a block it can only fill with an invented count. That is a false NOT READY on more than half the recent gates, or a meaningless block written to pass.
- **Breaks:** reach. It is right for the 35 recent gates that read a store and name a deciding input, and wrong for the 151 that read none.

### Option o2 — F2 on every note, no date

- **Break, on the stores:**
  - 0 of 595 gates carry the block.
  - Every ask on record with a results commit would turn NOT READY at once, including asks Hussain has already ruled on.
  - It re-dates settled readings: the build method's "a settled ruling it re-opens".
- **Breaks:** at once, on the record.

### Option o3 — a census of `scripts/mc_*.py` instead of an ask obligation

- **What it does:** a test that every gate calls `prereg_feasibility.require`, ratcheted like R-24's.
- **Break, on the stores:**
  - Same reach problem as o1: 291 gates read no store.
  - A static census can see the CALL, not whether the counts come from the rule that scores.
  - It also moves the obligation from the ask (where the four steps are read) to every gate, including those no ask cites.
- **Breaks:** reach, and it reads the call rather than the count.

### Option o4 (found while breaking o1) — F2 scoped by the pre-registration's own declaration

- **What it does:**
  - A pre-registration names its deciding inputs on one line (e.g. `Deciding inputs: R1, R2`).
  - Where it does, its results record must carry a `feasibility` block read before scoring, naming the SAME inputs, each at or above its floor.
  - Where a pre-registration names none, F2 asks nothing. A plant-only gate has none to name.
- **Break, on the stores:**
  - It is opt-in, so a pre-registration that omits the line escapes.
  - Counter-measure, to be checked in step 2 and 3: a results record that already shows a deciding key (F1's legacy reading finds 'decid' keys) while the pre-registration declares none is itself a finding.
  - Measured above: 93 gates name a deciding input in code. Those are the gates whose pre-registrations would be held to the line.
- **Not yet broken here:** whether a declaration line is honoured in practice. That is step 4's planted run.

**Where step 1 leaves it:**
- o0 is too late.
- o2 re-opens settled readings.
- o1 and o3 over-reach onto gates that decide on no data.
- o4 is the only option that breaks on no measured row so far, and its gap (opting out) has a counter-measure to test.

Step 2 reads the sources in full text. Step 3 states the recommendation.

**Four-step: step 2 of 4**

## 2. Step 2 — the sources, read in full text and graded

*Added 2026-12-02 in its own commit. Each quote below was checked byte for byte against the raw text fetched on 2026-12-02. The PDFs were converted with `pdftotext`. The research leg's earlier quotes came through a summarising tool; none of them is used here unless re-checked. An abstract-only source is marked NOT USED.*

| Grade | Source | Read | Verbatim quote | What it bears on |
|---|---|---|---|---|
| A | Eldridge SM et al. 2016, CONSORT 2010 statement: extension to randomised pilot and feasibility trials, *BMJ* 355:i5239, https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5076380/fullTextXML | full text (Europe PMC XML) | *"In that framework, a feasibility study for a future definitive RCT asks whether the future trial can be done, should be done, and, if so, how."* and *"In many pilot studies, however, such criteria may be best viewed as guidelines rather than strict thresholds that determine progression."* | Whether a trial CAN be run is a question settled before the definitive trial. The second quote argues against a hard floor beyond the logical one |
| B | Center for Open Science, Registered Reports, https://www.cos.io/initiatives/registered-reports (the format's main advocate, promoting its adoption: the interest named) | full page | *"Stage 1 submissions generally require the inclusion of outcome-neutral conditions for ensuring that the proposed methods are capable of testing the stated hypotheses"* and *"Stage 2 submissions that fail any critical outcome-neutral tests can be rejected for publication"* | The nearest published practice: whether the method CAN test the hypothesis is reviewed before the data (Stage 1), and failing it voids the result (Stage 2). This is F1 and F2's split |
| A | Lakens D 2024, When and How to Deviate From a Preregistration, *Collabra: Psychology* 10(1):117094; preprint read, https://osf.io/ha29k/download (PsyArXiv ha29k) | full text of the preprint (the published version returned 403) | *"Sometimes deviations to the preregistration can be made before the data is available. Updating a preregistration can transparently communicate that these decisions were unlikely to suffer from biasing selection effects, as the data was not available when these decisions were made. Updating the preregistration has no consequences for the severity of a test, as long as the updates are independent of the data that is used to test the hypothesis."* | The amendment F2 makes possible is honest exactly when it is made before the scored data and independent of it |
| A (argues the other way) | Rubin M, Preregistration does not improve the transparent evaluation of severity in Popper's philosophy of science or when deviations are allowed, *Synthese* 206:111; arXiv 2408.12347, https://arxiv.org/pdf/2408.12347 | full text (arXiv v13 PDF) | *"In particular, I argue that a test procedure that permits sample-based validity-enhancing deviations from its preregistered plan will include an unknown number of deviations during a hypothetical long run of its repetitions."* | A deviation triggered by the SAMPLE costs severity by an unknown amount. A feasibility count read from the scored sample is such a trigger |
| — | Button KS et al. 2013, Power failure, *Nat Rev Neurosci* 14:365 | abstract only, NOT USED | — | low N, not N = 0 |
| — | Chambers CD, Tzavella L 2022, *Nat Hum Behav* 6:29; Szollosi A et al. 2020, *Trends Cogn Sci* 24:94 | not fetched (login / 403), NOT USED | — | — |

### What the full texts change against step 1

1. **Lakens and Rubin agree on the condition, and it sharpens o4.**
   - Lakens: an update is free *"as long as the updates are independent of the data that is used to test the hypothesis"*.
   - Rubin: a *"sample-based"* deviation costs severity.
   - The count F2 asks for must therefore come from the deciding input's EXTENT, not its OUTCOMES. Examples: the window's span and the decision rule's look-back and horizon, or the number of decision times the rule finds before any return after them is read.
   - R-CL803-2's R2 was decidable this way: `R2.seconds` = 720.98 against a 75-minute need, read from `data/health/maker_fill_windows.jsonl`'s `collected_from` and `collected_to`.
   - The block as built (da97856b) takes counts and cannot tell where they came from. Step 3 must say how the count is kept outcome-blind, or say that it cannot be.
2. **COS supports the two-stage split, B-grade.** An outcome-neutral check reviewed before the data, and a result voided when it fails. That is F2 before the run and F1 after. The source is the format's advocate, so it shapes the design and does not decide it.
3. **Eldridge argues against any floor above the logical one.** Progression criteria are *"guidelines rather than strict thresholds"*. That supports `FLOOR = 1` (logical, not chosen) and leaves any power floor to a pre-registration that states its own basis, as built.
4. **Rubin is the one that argues the other way.** Read against o0: F1 alone invites exactly the sample-based deviation he warns about. The amendment happens AFTER the empty input is seen in the scored run. o0 is the option his argument breaks hardest.
5. **No source speaks to a deciding input with zero units directly.** The literature is about power and feasibility of whole trials. The zero-unit case is the degenerate end of both, recorded as a gap, not filled.

**Four-step: step 3 of 4**

## 3. Step 3 — the refined options and the recommendation

*Added 2026-12-02 in its own commit, after step 2 (b27611e8).*

### What the breaks removed

- **o0 (F1 only).** It checks after the run. Rubin's full text says an amendment made then is a sample-based deviation, and it costs severity by an unknown amount. The two live gates of the class (9d4867e2 and 483c372b) would each spend their trial first. **Dropped** as the whole answer, kept as F1 (live), which still voids a foregone verdict.
- **o2 (every note, no date).** 0 of 595 gates carry the block, so every ask on record turns NOT READY at once. **Dropped.**
- **o1 (F2 from a date, as built) and o3 (a census of the gates).** Both reach the 151 of 273 recent gates that read no store and decide on no data. **Dropped**, each for over-reach.

### The refined option, o4e: F2 scoped by declaration, counted from the extent

Four parts. Each answers one break.

1. **Scope by declaration.**
   - A pre-registration names its deciding inputs on one line, `Deciding inputs: R1, R2`.
   - F2 asks for a block only where such a line stands.
   - A plant-only or census gate names none and owes nothing. That answers o1's and o3's over-reach.
2. **The same names.**
   - The results record's `feasibility` block must name exactly the declared inputs.
   - A declared input missing from the block is a finding, and so is a block input that was never declared.
   - That stops a block written for some other count.
3. **Counted from the extent, never the outcomes (step 2, Lakens and Rubin).**
   - Each block entry carries the input's extent and the rule's need, and the count is derived from them, not handed in.
   - The extent is the first and last decision-eligible time of the input, from its timestamps or its record's own window fields.
   - The need is the decision rule's look-back plus horizon.
   - `prereg_feasibility` gains one function that turns (extent, step, look-back, horizon) into a count and records all four. A block whose count disagrees with its own extent arithmetic is refused.
   - Limit: the module cannot prove the gate read the extent before the returns. The gate is committed alone (G1), so a reviewer can read that order in its code.
4. **The opt-out closed.**
   - Where the pre-registration declares no deciding input but the results record shows deciding keys (F1's legacy reading finds a 'decid' key), that is a finding.
   - This is the counter-measure step 1 named for o4's one break.

**What stays as built:**
- F1, live.
- `FLOOR = 1`, logical. Eldridge's *"guidelines rather than strict thresholds"* argues against defaulting any higher number.
- A declared minimum may only raise the floor, and only with its stated basis.
- The obligation date: the day after the o4e build lands, chosen a priori as `refetch_record.OBLIGATION_FROM` was, so no pre-registration already committed turns NOT READY.

### o4e broken alone on the stores

**R-CL803-2.**
- R2's extent is in its own record: `R2.seconds` = 720.98.
- The rule's need is 75 minutes (a 15-minute look-back plus 4 bars of 15 minutes).
- Extent arithmetic gives 0 decisions before any return is read, so o4e refuses the run. o4e holds here.

**R-CL964-1 (A8, 1c5aeb93 / 9d4867e2 / 68806b28).**
- Its pre-registration already declares one deciding input (F) and a floor, G5: 1,000 decisions per rule, derived from data.
- Its record carries F's extent: `minutes`, `utc_days`, `coverage`.
- F held decisions, the floor passed, and F1 reads nothing. o4e would have asked for one declaration line and a block it could fill from fields it already writes.
- The break: G5 counts decisions IN the scored run, from the rule over the price path. That is sample-based in Rubin's sense, though it reads no forward return, so it is outcome-blind in Lakens' sense.
- **Refinement:** o4e accepts a count by the rule's decision times, read without any forward return, as well as pure extent arithmetic. Either way the block records which one it used (`count_from`: `extent` or `decision_times`).

**The 35 recent gates that read a store and name a deciding input** are the ones o4e would reach. The 151 store-less ones it would not.
- Not measured: how many of the 35 can fill the block from fields they already write.
- That is step 4's real-data arm. A gate that cannot is a cost of o4e, reported there, not hidden.

### The recommendation

**Build o4e, PROVISIONAL, replacing F2 as built in da97856b, and keep F1 live.**

**The reason:** it is the only option that survives every break on the stores. It holds the count where Lakens places an honest amendment, before the data and independent of the test data. It answers Rubin's objection, because the count comes from the extent, not the sample's outcomes. And it does not reach the gates that decide on no data.

**What it costs:**
- One declaration line per pre-registration that decides on data.
- One `require_extent` call per such gate, before scoring.

**For Hussain, one question:** may a pre-registration that decides on data be held NOT READY when it declares its deciding inputs but its results carry no extent-counted block?

### Criteria for step 4, fixed here

Each criterion is chosen a priori, and none is a new threshold in a decision path.

- **K1, reach.** o4e owes nothing on any planted gate that declares no deciding input. Its false NOT READY rate on the 151 store-less recent gates must be 0, against o1's 151.
- **K2, catch before scoring.** On planted R-CL803-2 and R-CL964-1 shapes, with one deciding input empty by its extent, the gate refuses before any outcome is read, in every planted world.
- **K3, honest count.** A block whose count disagrees with its extent arithmetic is refused, on every plant.
- **K4, opt-out.** A planted record with deciding keys and no declaration reads a finding.
- **K5, green twin.** The same paths, with every declared input holding decisions by its extent, read READY on every planted world.

## 4. Step 4 — pre-registration of the feasibility-scope gate (R-CL951-1)

*Added 2026-12-02 in its own commit, after step 3 (e98c0c6a) and before any gate code. The gate will be `scripts/mc_cl951_1_feasibility_scope.py`. It will be committed ALONE after this section, and run once as committed.*

### The gate

- **What it scores:** two readers, as pure functions inside the gate. Nothing in `adaptive_apex/` changes before the results.
  - **o1:** F2 as built in da97856b. Any pre-registration on or after the date owes a block read before scoring.
  - **o4e:** step 3's four parts.
    - Scope by a `Deciding inputs:` line.
    - The block names the same inputs.
    - Each count is derived from its extent (`count_from: extent`, (span, step, look-back, horizon)) or from the rule's decision times with no forward return read (`count_from: decision_times`). A count that disagrees with its own arithmetic is refused.
    - Deciding keys in the record with no declaration is a finding.
- **What it reads:** each reader reads a planted (pre-registration text, results record) pair.
- **Before scoring:** each planted world's scorer reads its returns through an accessor that RAISES if called before the reader's verdict. So "refused before any outcome is read" is measured, not asserted.

### Worlds

**Planted classes.** Each seed draws 200 planted pairs, 40 per class, from `numpy.random.default_rng([seed, 951])`. Inputs per pair are 1 to 3, spans uniform in [10, 50,000] minutes, look-back plus horizon uniform in [15, 300] minutes, step 1 minute.

| Class | Description | Healthy? |
|---|---|---|
| P1 | plant-only gate: no declaration, no deciding key in the record | yes |
| P2 | declared inputs, one of them empty by its extent (span < look-back + horizon): the R-CL803-2 shape | no |
| P3 | declared inputs, the block's count disagrees with its extent arithmetic | no |
| P4 | a deciding key in the record (a NO DECISIONS cell or a `deciding` map), no declaration | no |
| P5 | declared inputs, all feasible by extent, honest block | yes (the green twin of P2 and P3, on the same path) |

**Real-data arm, read only, deterministic.**
- (a) The 273 gates first committed since 2026-11-01, from the step-1 record `artifacts/cl951_prereg_feasibility/r_cl951_1_step1_2026-12-02.json`. For each: does o1 owe a block (every one), and would o4e (only gates that read a store AND name a deciding input, the proxy for "would declare")?
- (b) Of those, the gates whose source already writes an extent field: any of `minutes`, `seconds`, `utc_days`, `collected_from`, `collected_to`, `first`, `last`, `n_decisions`, `decisions`, as a dict key or attribute, read by regex. These are the gates that can fill the block from fields they already write.
- (c) R-CL803-2's record (131a3e45) and R-CL964-1's record (68806b28), each read through o4e's extent arithmetic from its own fields.
  - R2: `seconds` 720.98 against 75 minutes, so 0.
  - F: `minutes`, against `mc_cl521_tif`'s 75-minute need.

### Criteria, fixed now

Every criterion is all-or-nothing. The readers are deterministic, so one miss is a defect, not noise. None is a new number in a decision path.

| Criterion | Planted classes | Passes when |
|---|---|---|
| K1, reach | P1 | o4e gives 0 findings on every P1 pair, every seed. Reported beside it: o1's finding count on P1, expected 40 per seed |
| K2, catch before scoring | P2 | o4e refuses every P2 pair, and the returns accessor is never called before its verdict |
| K3, honest count | P3 | o4e refuses every P3 pair |
| K4, opt-out | P4 | o4e gives a finding on every P4 pair |
| K5, green twin | P5 | o4e gives 0 findings on every P5 pair, and reads the returns only after a FEASIBLE verdict |
| K6, real data | (c) | o4e reads R2 as 0 decisions (refused) and F at or above 1 (feasible) |

- **Also reported, not deciding:** the real-data arm's counts (a) and (b), and o1's findings on P5.
- **Leg verdict:** o4e PASSES when K1 to K6 all hold on every seed.
- **What a failure does:** the recommendation is not built. A failing criterion is reported and never re-tuned.

### Plants (the gate's own invariants; any failing makes the run VOID)

- **G1.** o1 reads every planted pre-registration as owing a block. This reproduces F2 as built, read against da97856b's `_feasibility` logic.
- **G2.** The returns accessor raises when called early: a planted early call is caught.
- **G3.** P2's empty input is empty by construction: span < look-back + horizon on every P2 pair.

### Seeds and counts

- Fixed seeds 951 and 1951; fresh seed 20261202.
- 200 planted pairs per seed, 40 per class.
- One run, recorded to a NEW file under `artifacts/cl951_prereg_feasibility/`.

### What the gate does not show

- Whether builders will WRITE the declaration line. o4e's opt-out check (K4) catches only records that carry a deciding key.
- Whether a gate's `decision_times` count truly read no forward return. The gate is committed alone (G1 of ask_readiness), so a reviewer reads that in its code.
- Real-data arm (b) is a static read of source text, not a run of each gate.

## 5. Step 4 — results of the feasibility-scope gate (R-CL951-1)

*Added 2026-12-02 in the same commit as the record `artifacts/cl951_prereg_feasibility/run1_seeds_951_1951_20261202.json`. The pre-registration is commit 2b1c7349. The gate is `scripts/mc_cl951_1_feasibility_scope.py`, committed alone at 2a57102c, after the pre-registration. It was run once as committed, on seeds 951, 1951 and 20261202.*

**Simulation leg:** scripts/mc_cl951_1_feasibility_scope.py

### The verdict, as pre-registered: o4e PASSES

| | 951 | 1951 | 20261202 |
|---|---|---|---|
| G1 (o1 reproduces F2 as built) | holds | holds | holds |
| G2 (an early read of the returns is caught) | holds | holds | holds |
| G3 (P2 empty by construction) | holds | holds | holds |
| K1 reach, P1: o4e findings | 0 of 40 | 0 of 40 | 0 of 40 |
| K2 catch before scoring, P2: refused, returns unread | 40 of 40 | 40 of 40 | 40 of 40 |
| K3 honest count, P3: refused | 40 of 40 | 40 of 40 | 40 of 40 |
| K4 opt-out, P4: finding | 40 of 40 | 40 of 40 | 40 of 40 |
| K5 green twin, P5: no finding, returns read once after FEASIBLE | 40 of 40 | 40 of 40 | 40 of 40 |

**K6, real data.** Both are read through o4e's extent arithmetic from each record's own fields, with a need of 75 minutes (`mc_cl521_tif`: a 15-minute look-back plus H = 4 bars of 15 minutes).
- R-CL803-2's R2 is 720.98 s, which gives **0** decisions, so it is refused.
- R-CL964-1's F is 43,200 minutes, which gives **43,126**, so it is feasible.
- K6 holds.

### Reported, not deciding

- **o1 (F2 as built), on the planted classes, every seed:**
  - It flags P1 40 of 40, a false NOT READY on every plant-only gate.
  - It flags P4 40 of 40.
  - It passes P2, P3 and P5. It reads only whether a block is present, so it misses the empty input (P2) and the dishonest count (P3).
  - F1, live, would void P2's verdict only after the run.
- **Real-data arm, the 273 gates first committed since 2026-11-01:**
  - o1 owes a block on all 273, including the 151 that read no store.
  - o4e's reach (gates that read a store and name a deciding input) is 35.
  - Of those 35, **13** already write an extent field by name. **22** would need one added. That is the cost of o4e, stated here as step 3 promised.

### What the reading rests on, and its breaks

- **The planted worlds are built by the same author as o4e.** K1 to K5 show the reader does what step 3 says on its own five shapes. They do not show that builders will write the declaration line. Real-data arm (b) is a static read of source text, not a run of each gate.
- **K2's "before scoring" is measured inside the gate's own order.** The accessor raises on an early read. A gate built on o4e must obey the same order in its own code, which a reviewer reads, because the gate is committed alone.
- **No criterion was changed after the run.** The one development run (seed 7, unregistered, before the gate's commit) read the same verdict and changed nothing.

### Development runs before the gate's commit (named, none scored)

1. Seed 7, not pre-registered: PASS, every criterion and plant as above. No code change followed.

**Agreement:** (results, 2026-12-02) all legs agree on two things.
- The count a pre-registration owes belongs before scoring, read from the input's extent rather than its outcomes: step 1 on the stores, step 2's Lakens with Rubin as the contrary, and this gate's K2 and K6.
- F2 as built over-reaches: o1 flags every plant-only gate. o4e reaches only the 35 recent gates that decide on data.

They disagree on one thing. The research (Eldridge, *"guidelines rather than strict thresholds"*) cautions against hard progression rules, while o4e holds a declared input with zero decisions NOT READY. They are reconciled by the floor being the logical one, 1, not a chosen threshold. None of the legs measures whether builders will write the line. That is the provisional's real test, after the build.

### The ask, from these results

**R-CL951-1:** replace F2 as built (held off since 1499) with o4e, PROVISIONAL. That means:
- the declaration line;
- the same names;
- the count from the extent or from decision times without forward returns;
- the opt-out closed;
- the date, the day after the o4e build lands.

F1 stays live. The cost is a declaration line and one call per data-deciding gate; 22 of the 35 recent such gates would add an extent field.
