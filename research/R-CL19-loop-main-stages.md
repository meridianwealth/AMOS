# R-CL19 — the creation sweep's stages, and which refactoring the evidence actually supports

*Cluster `F19-LOOP-MAIN-REFACTOR`, fault row `CL-19`. Written 2026-10-07.
Station 5 of the fault-build order. Station 1 was done 2026-10-06 by the L09
session (`artifacts/measure_loop_main_stages.json`); every figure below was
**re-measured on 2026-10-07** by `scripts/measure_loop_main_stages.py
--as-of 2026-10-07`, because the file grows daily.*

---

## 0. THE GAP, NAMED BEFORE THE BUILD (R3)

**What is missing.** No stage of the creation sweep can be invoked, tested or
measured alone. Universe merge, budgeting, cost routing, data gates, cell
feasibility, screening, spawn, pilot and judgement share one 777-line frame.

**What the system does today in its absence.** The only way to exercise any of
those stages is to run the whole loop with `--run-on`, which fetches vendor
data, writes nine ledgers and spawns strategies into the live pool. There is
no way to ask *"what would the per-instrument prologue decide for this spec?"*
without that. Three consequences, each measured rather than argued:

* **17 of 25 fault clusters must edit this one file** (`tools/fold_clusters.py`;
  `M5` in the measurement artifact). It is the scheduling bottleneck of the
  whole fold programme — `--waves` puts the queue at 18 waves with F19 last
  and 5 with it first.
* The live mean-comparison screen `CL-22` names sits at `:1689`, **inside the
  353-line inner loop**, so `L09`'s built-and-gated `screen_core` cannot be
  wired without editing a 353-line loop body.
* `HC.structure` has named this function nightly since 2026-10-04 (I38e,
  addendum 566) and **nothing can act on what it names.**

**What the mechanism does that the check does not require.** `HC.structure`
asks only for length under 200 and distinct locals under 40. Four private
helpers nested inside `main()` would satisfy that and free nobody — no stage
would become importable, and the 17 clusters would still queue. What the gap
needs, and the check does not ask for: stages **separately callable from a test
process**, a **named context object** whose fields *are* the declaration of
what a stage depends on (K18's definition is shared locals, so the locals are
the defect, not a symptom), and a **no-op proof** on real inputs.

---

## 1. LEG ONE — WHAT THE CODE DOES, MEASURED

`scripts/loop_background.py`, measured 2026-10-07:

| Figure | Value | How |
|---|---|---|
| file | 1,955 lines | parser |
| `main()` | **777 lines**, 40% of the file | parser, def to last body line |
| `main()` per the `CL-19` row | 1,496 | — |
| `main()` max in 25 revisions read | **777** — never 1,496 | git log walk |
| the file was exactly 1,496 at | `7cad574`, 2026-09-26 | revision walk |
| growth | **264 (2026-08-30) to 777 = +513 lines in 38 days** | revision walk |
| top-level statements in `main()` | 42 | parser |
| biggest single statement | **580 lines at `:1273`** — 75% of `main()` | parser |
| locals crossing a seam in `main()` | 29 | parser |
| locals crossing a seam **inside the sweep** | **19** | parser |
| clusters that must touch the file | **17 of 25** | `fold_clusters.py` |

**THE ROW'S FIGURE IS RESTATED, AND THE ROW ALREADY SAID SO.** `CL-19` reads
*"main() is 1,496 lines with no separable stages"* and carries, in its own
Notes cell, a *dated correction of 2026-10-02 (addendum 496)*: *"main() is
615 lines (871-1485 on 2026-10-02); 1,496 is the length of the file."* So the
restatement was on the record five days before station 1 re-derived it. What
station 1 added, and the row still does not carry, is the **growth rate** —
+513 lines in 38 days while 17 clusters queued behind it. That, not the
absolute size, is what justifies acting now. *(Station 1 has restated a row's
figure in nine clusters of nine. This is the first where the row had already
restated itself, and the transferable lesson is to read the Notes cell before
re-deriving: `tools/id_namespace.py --check CL-19` prints the claim and not the
correction.)*

**"NO SEPARABLE STAGES" IS ALSO WRONG — THERE ARE FOUR, AND ONE SEAM MATTERS.**

```
main() 777
  SETUP                                   82   args, universe, config, queues, stamp priors,
                                               hunt_plan, _PRED_SEAM
  while -> for cls in classes            580   33 statements at the branching level
    per-INSTRUMENT prologue       :1275-1498   cost route, cost band, series fetch,
                                        ~224   truncation, bar floor, staleness, identity,
                                               labels, gate records, hand-off rows
                                               -- 7 mark(); continue exits
    for eff_name, family in EFFECTS      353   THE PER-CELL PIPELINE, :1499-1851
  TEARDOWN                                64   six try blocks
```

`main()`'s own seams are clean — one statement is 75% of it. **The K18 instance
is the sweep body, and the seam that frees the 17 clusters is PER-INSTRUMENT vs
PER-CELL**, not setup vs sweep. A refactor extracting setup and teardown would
move 146 lines, feel like progress, and free nobody.

**THE FILE CARRIES ITS OWN PRECEDENT FOR THE SHAPE.** `judge_survivor` (`:899`)
is already a module-level function lifted out of this very sweep, taking its
inputs as explicit parameters. The extraction below is the same operation
applied to the two stages above it, not a new pattern.

**WHAT CROSSES THE INNER SEAM — the stage signature, measured.** 19 locals,
and the shape of the dependency is the finding: of the 19, **15 are written in
the prologue and read in the per-cell loop and nowhere else.** Nine (`sym`,
`iv_key`, `series`, `hunt_iv`, `spec`, `labels`, `_route`, `_blk`, `data_date`)
are read in 2 or more other statements; `cost`, `cost_source`, `cost_basis`,
`_cost_band`, `screening_note`, `cell_run_on` are each read in exactly one —
statement 31, the per-cell loop. **That is a one-way data flow across a single
seam**, which is what makes a frozen context object the right carrier rather
than a mutable namespace.

---

## 2. LEG TWO — WHAT THE VAULT INTENDED AND RULED

* **`CL-19`'s own Impact cell:** *"Every other row on this table is harder to
  fix than it needs to be."* The row is not about length; it is about blocking.
  Confirmed by the 17-of-25 measurement.
* **`I38e` / `HC.structure` is DONE (BUILT 2026-10-04, addendum 566).** The
  metric exists; `LENGTH = 200` and `LOCALS = 40` are *"chosen a priori"* at
  roughly 1.5x the measured p99 of 127 over 5,896 functions, and the docstring
  states *"neither is a ruling; both are in the record so a ruling can replace
  them."* The checker records a standing backlog of 17 and raises only on a
  JOINER. **So the metric cannot reward this build** — leaving the backlog is
  silent under its own reading rule. The verdict has to come from the no-op
  proof and from `main()`'s re-measured length, not from a receipt.
* **`L07 CR-SPAWN-PROVENANCE` (addendum 595) named this as open work** in its
  own "three things are named and NOT done": *"(c) The four remaining owners of
  the tier rule live in main()'s 1,496 lines (CL-19), which this cluster did
  not re-verify."* **Re-verified here: that is now stale.** `tier` is assigned
  at exactly ONE line in the whole file, and `tests/test_spawn_provenance.py`'s
  `test_the_tier_rule_has_one_derivation_in_the_sweep` pins it by AST at
  `len(binds) == 1`. L07's strike closed it; the note over-reported what it had
  left behind.
* **No ruling is open on `CL-19`.** `tools/rulings_tickets.py` reports no open
  tickets (2026-10-07); the row's Ruling cell reads `no`. **A refactor that
  moves no verdict needs no ruling**, and §46.3 / §51 are not engaged because
  nothing about any check changes.

---

## 3. LEG THREE — WHAT THE RESEARCH KNOWS, GRADED

Primary sources read from source. One argues the other way and it is cited on
both sides of my own decision.

| Grade | Source | What it says, quoted | What I take from it |
|---|---|---|---|
| A | Di Penta, Bavota and Zampetti, *On the Relationship between Refactoring Actions and Bugs: A Differentiated Replication*, ESEC/FSE 2020 (arXiv 2009.11685) — 103 systems, commit-level | *"Most of the refactoring types having a high odd to induce fixes are those involving refactoring big chunks of code (extract class/subclass, move and inline method /extract and move methods), as well as those involving inheritance."* And from its own table: **Extract Method OR = 0.86, p < 0.001**; Extract And Move Method OR = 1.52. *"Surprisingly, extract method, another very frequent refactoring has an OR (0.86) smaller than similar refactoring types ( e.g., extract and move method , 1.52). It is possible that extracting a method within the same class creates fewer problems than an extract and move method"* | **DECIDES THE DESIGN.** Extract WITHIN the module is measurably safer than extract-and-move. See section 4 |
| A | Bavota, De Carlo, Di Penta, Oliveto and De Lucia, *When Does a Refactoring Induce Bugs?*, IEEE SCAM 2012 — 3 systems, 12,922 validated refactorings, release-level | Baseline: *"1,616 refactored classes out of the 10,969 identified (15%) have been subject to bug fixing."* Table V: **Extract Method 79/374 = 21%** — ABOVE baseline. Replace Method With Method Object 147/580 = **25%**. Introduce Parameter Object 0/16 = 0%. RQ1: *"In general, there is no significant difference in the proportion of classes involved in bug-fix inducing changes between classes involved or not in refactorings. Such differences occur in some specific cases, and in all of them classes involved in refactorings have a higher chance of being involved in bug-inducing changes"*, and those cases are where volume was highest — *"this happened for releases—such as 1.7.0 or 1.7.1—where the number of performed refactorings is particularly high"*, with ORs *"from 3.5 to 6.6 times higher"* | **THE SOURCE ARGUING THE OTHER WAY.** It puts Extract Method above baseline and Replace Method With Method Object — what I first intended — higher still. Its volume finding is adopted outright: section 4's step rule |
| A | Di Penta et al. 2020, qualitative arm (384 manually inspected fix-inducing commits) | *"For 147 (38%) of the analyzed fix-inducing commits, we classified the refactoring as responsible for triggering the bug-fixing activity"*; of those, *"this category accounts for 71% of the true positive cases. Most of the bugs in this category are related to application logic bugs, to the handling of exceptions, and to wrong initialization of variables."* Its worked example is an extracted method whose caller then needed a null guard added | **The failure mode to defend against is a LOST GUARD at the new call boundary**, not a renaming slip. Drives break test B2 |
| A | Jin, Orso and Xie, *BERT: a tool for behavioral regression testing*, FSE 2010 | *"it runs the generated test inputs on the old and new versions of the code and identifies differences in the tests' behavior"*; phase 2 *"compares states, return values of corresponding calls, and outputs collected for the two versions of the class"* | **THE PROOF TECHNIQUE, and it names THREE things to compare, not one**: state, return values, outputs. `mc_loop_stage_noop.py` compares all three |
| B | Fowler, *Refactoring* (2nd ed., 2018) — practitioner book; **he sells the book, the catalogue site and consulting**, so B and it shapes only | Extract Function and Introduce Parameter Object are the named operations for a long function whose locals cross stage seams | Shapes the naming and the parameter-object carrier. **Decides nothing**: where it and Di Penta 2020 could disagree, the A source governs |
| — | Weissgerber and Diehl, MSR 2006, *"finding no strong correlation"* between refactoring and subsequent bug reports | **CITED AND NOT QUOTED** — read only through Di Penta et al.'s summary of it | Shapes nothing. Recorded so the next session knows the weakest-claim end of this literature exists and has not been read here |

**Agreement:** all three legs agree the sweep has a real seam and that crossing
it is where the risk lives — the code shows 19 locals crossing one boundary
one-way, the vault's `HC.structure` names shared locals as the defect's own
definition, and the literature's riskiest operations are precisely those that
move code *across* a boundary (Extract And Move Method 1.52) rather than
within one (Extract Method 0.86). **They disagree on one thing and it is
load-bearing:** Bavota 2012 puts Extract Method at 21% against a 15%
baseline, and the 2020 replication puts it at OR 0.86, significantly BELOW
baseline. The disagreement is resolved in favour of the replication on its own
stated grounds — *"(i) overcome some of the weaknesses that affect their
experimental design, (ii) answer the same research questions of the original
study on a much larger dataset (3 vs 103 systems)"* — and specifically because
the 2012 design compared *releases*, so *"the exact refactoring-related commit
was unknown"*, which loads every per-kind cell with whatever else shipped in
that release. N also differs by 73x (374 against 27,371). **Where the two
cannot be reconciled the later, larger, commit-level study governs; where they
agree — volume is the risk — both are taken.**

---

## 4. THE DECISION, AND WHAT THE RESEARCH CHANGED

**My first design was the one the evidence says is riskiest, and I dropped it.**
The instinct was to lift the two stages into a new module
(`adaptive_apex/creation/sweep_stages.py`) with a `SweepContext` object. In the
replication's taxonomy that is **Extract And Move Method (OR 1.52)** plus
**Replace Method With Method Object (25% in Bavota 2012, N=580)** — the two
operations both A-grade sources rank above baseline, chosen together.

**ADOPTED INSTEAD — three rules, each traced to a source:**

1. **EXTRACT WITHIN THE FILE.** Both stages become module-level functions in
   `scripts/loop_background.py`, beside the `judge_survivor` precedent already
   there. Python's analogue of the replication's *"within the same class"* is
   within the same module, so this is Extract Method (OR 0.86), not Extract
   And Move Method (1.52). **It costs nothing**: the file is already imported
   by 59 tests, so a module-level function in it is as separately callable as
   one in a new package — which is the whole gap. *(Checked, not assumed:
   `importlib.util.spec_from_file_location` on this path is the existing
   pattern in `tests/test_loop_background_run_on_advances.py`.)*
2. **TWO STEPS, EACH PROVEN ALONE.** Bavota 2012's RQ1 found the significant
   odds ratios — 3.5 to 6.6 — in exactly the releases carrying the most
   refactoring. So: extract the per-cell pipeline, prove it, land it; then the
   per-instrument prologue, prove it, land it. Never one act.
3. **A FROZEN CONTEXT, AND THE GUARDS TRAVEL WITH IT.** The carrier is a frozen
   dataclass because the measurement says the flow is one-way across one seam;
   freezing it means a stage cannot reach back. And because the replication's
   dominant true-positive cause is a bug in the refactored code, 71% of it
   logic / exception / initialisation — its own example a guard needed at the
   new boundary — **every mark-and-continue exit and every try/except must be
   accounted for one-for-one.** That is break test B2 and it is the one check
   that would have caught the literature's own worst case.

**NOT ADOPTED, with the reason stated:** Introduce Parameter Object scores
0% in Bavota 2012 — but N = 16 and that is the cell I would most like to lean
on, so **it is not evidence, it is noise, and it is recorded as E (worth
pre-registering) rather than counted.** The design uses a parameter object
because the 19-local measurement says to, not because of that cell.

---

## 5. WHAT COULD MAKE THIS DISHONEST — the adoption checklist, run

| Risk | Reading |
|---|---|
| reused holdout | **N/A.** No statistical claim is made; the claim is behavioural identity |
| hindsight labels | **N/A.** No labels |
| small N per cell | **REAL, and it is why Introduce Parameter Object's 0% is refused above (N=16).** The two cells that decide the design are N=27,371 and N=374 |
| uncounted trials | **N/A** for the design; for the proof, the no-op harness must state how many worlds actually RAN, after a gate in this estate once claimed GREEN with zero plants run |
| cost differences | **N/A.** No cost figure moves; `cost`, `cost_source`, `cost_basis` and `_cost_band` cross the seam as values and are not recomputed |
| a settled ruling it re-opens | **NONE.** `R-CL-05` (tier derived and unsuppliable) is obeyed — the extraction adds no tier parameter anywhere and `tier` stays assigned at one line. `R-7`'s freeze gate, `R-A` / `P-R37`'s budget, `X18` / `R7`'s interval-aware floor and `CP-VENDOR-4`'s refusal key all travel verbatim as text |
| an existing module it duplicates | **CHECKED.** `tools/capability_inventory.py --check` on sweep, cell and no-op; the no-op precedent is `scripts/mc_boundary_owner.py`'s I1 (L03, 18 sites, 84 combinations) and this harness is built in its shape rather than beside it. No creation-stage module exists |

**THE CONSTRAINT THE ESTATE'S OWN CHECKS IMPOSE, measured before writing a
line** (the L09 lesson: an estate-wide check reads your artefact — ask what it
requires first). 18 files read this file's source as TEXT. Fifteen assert
whole-file substrings and survive any within-file move. **Three do not, and
they bound where the extracted functions may be placed:**

* `tests/test_cell_prediction.py`'s
  `test_the_loop_registers_after_the_budget_check_and_before_the_first_computation`
  asserts the file-text order
  `_PRED_SEAM = cp.CellPredictionSeam(` then `cells_run += 1` then
  `_PRED_SEAM.register(` then `candidate = rs.GRIDS[family][1]`.
  The seam is fitted in `main()`'s setup. **So the extracted per-cell function
  must sit BELOW `main()` in the file**, and the three inner literals must stay
  in that order inside it.
* `tests/test_hunt_allocation_planted_arm.py`'s
  `test_the_cap_defers_and_never_marks_and_the_sweep_records_it` takes a
  400-character window from the cap comparison and requires a `continue` in it
  with no `mark(` before. **So the per-cell extraction must take the whole
  `for eff_name, family in EFFECTS:` statement including its header** —
  extracting the body alone would turn 14 continues into returns and this
  check would read a defect that is not there.
* `tests/test_shadow_proposals.py` requires the shadow-proposals line to appear
  after the cell-predictions sweep-end line; both are in teardown and
  unaffected.

**Nothing about any of those three changes** (R3: not the scenario, not the
threshold, not the criterion). They are constraints on the build, which is the
right direction.

---

## 6. THE BREAK TESTS, AND WHAT EACH WOULD REFUTE

Written before the build. `scripts/mc_loop_stage_noop.py`; invariants and
plants are declared in its `R24` literal. Eighteen of this programme's checks
have come back false when attacked, so each of these states what refuting it
would mean.

* **B1 — NO-OP ON STATE, RETURNS AND OUTPUTS** (BERT's three). Drive the sweep
  on seeded synthetic worlds against HEAD's module and the working tree's,
  loaded side by side by path, and compare: the eight sweep accumulators
  (`done`, `pool_ids`, `n_next`, `cells_run`, `_run_by_arm`,
  `_deferred_by_arm`, `_quota_pending`, `_quota_spent`), every `mark()` call in
  order with its arguments, and every ledger write byte-for-byte. **Refuted
  means the extraction is not a no-op and does not ship.**
* **B2 — EVERY EXIT AND EVERY GUARD IS ACCOUNTED FOR, ONE-FOR-ONE.** ~~The
  prologue has 7 mark-and-continue exits~~ **SIX** *(struck 2026-10-07: the
  apply script asserts the count before converting and REFUSED at six. The
  seventh was the success path, counted as an exit by the hand that wrote
  this line. The figure was wrong in this note and right in the code, which
  is why the script asserts rather than trusts.)* and 3 try/except blocks;
  the per-cell loop has 14 continues. Counted by AST before and after. **This
  is the literature's own dominant failure mode** (71% of true positives, the
  worked example a guard needed at a new call boundary). **Refuted means a
  path was dropped, which a passing suite would not notice.**

  **B2's FIRST TWO FORMS WERE BOTH REFUTED BY THE BUILD, 2026-10-07, and the
  final form is weaker and honest rather than strong and false.** Form one
  asserted every count "preserved" and went RED on step A, because an
  extracted function must `return`. Form two asserted exits grow by exactly
  the functions added and went RED on step B, because a stage that can REFUSE
  converts each guard's `continue` to `return None` and then needs one
  `continue` in the caller. The surviving form: `mark()` calls, `try` blocks
  and `except` handlers EXACTLY equal; exits never DECREASE. **And it leaves a
  hole, named rather than papered over:** a dropped bare `continue` that
  leaves its `mark()` in place is admitted by that form, and is caught by
  B1 only if a world reaches the path. The gate therefore PRINTS which paths
  it reached (10 of 19) and names the other nine. Closing the nine is open
  work, not a claim.
* **B3 — THE HARNESS IS DETERMINISTIC.** Run it twice and diff the figures. The
  L09 session's gate seeded worlds from `hash(world_name)`, which Python
  randomises per process, so its numbers moved between runs — unseeded
  randomness inside the gate meant to forbid it. **Refuted means the harness
  proves nothing.**
* **B4 — THE HARNESS CAN DETECT A REAL BREAK (it is not vacuous).** Plant
  defects a careless extraction would really make and require RED on each:
  threading `run_on` where `cell_run_on` was meant (`:1498`'s `--continuous`
  divergence — a silent determinism break); dropping one mark-and-continue;
  mutating the context object; reordering the per-cell loop. **A gate that
  cannot go RED is not a gate** — and one in this estate once claimed *"GREEN
  with every plant RED"* having run zero plants, so the verdict string must
  name how many plants actually ran.
* **B5 — `main()`'s MEASURED LENGTH ACTUALLY FALLS, and `HC.structure` reads
  it.** Re-run `measure_loop_main_stages.py` and `structure.py` after. **Where
  the build does not move the figure, that is the finding** (R3) — the gap was
  misidentified or is larger than the build — and it gets recorded rather than
  rebuilt on the same reading.

---

*Three legs: the graded sources above, the measurement on our own stores
(`scripts/measure_loop_main_stages.py`, `artifacts/measure_loop_main_stages.json`),
and the simulation (`scripts/mc_loop_stage_noop.py`, seeded worlds).*


---

## 7. WHAT THE BUILD MEASURED — appended 2026-10-07, after the fact

The note above was written BEFORE the build. This section records what the
build actually produced, so the note is not read as a plan that was assumed to
have worked.

| Figure | Before | After | How |
|---|---|---|---|
| `main()` | 777 lines | **220** | `measure_loop_main_stages.py --as-of 2026-10-07` |
| biggest single statement in `main()` | 580 (`:1273`) | **23** | same |
| statements in the sweep body | 33 | **7** | same |
| locals crossing the inner seam | 19 | **2** | same |
| file | 1,955 | 2,111 | same — the file GREW; the stages did not vanish, they moved out of one frame |

**THE NO-OP, PROVED AND NOT ASSERTED.** `scripts/mc_loop_stage_noop.py`:
**167 recorded calls and 20 ledgers IDENTICAL** between HEAD's `main()` and
the refactored one, over the same seeded estate in **both one-shot and
`--continuous`** mode, with the call-trace digest unchanged at `707b67c5b6017ecb`
across runs (B3). **4 of 4 plants RED.**

**B5's ANSWER, AND IT IS NOT A CLEAN PASS.** `main()` fell 72% but is **220
lines — still 20 above `HC.structure`'s a priori 200**, so it does not leave
the standing backlog of 17. Extracting `main()`'s SETUP (82) and TEARDOWN (64)
would cross the threshold and is **deliberately NOT done**: §1 measured that
those two stages free none of the seventeen blocked clusters, and R3 says build
what the gap needs rather than the narrowest thing that turns a check green —
which cuts both ways. The threshold's own docstring says it is *"not a ruling"*.
**Recorded as a figure that did not cross, not as a build that failed.**

**THREE THINGS THE BUILD FOUND THAT THE RESEARCH DID NOT PREDICT**, each
measured:

1. **A frozen `dataclass` is unusable in this file.** It carries
   `from __future__ import annotations`, and 19 estate tests load it with
   `spec_from_file_location` + `exec_module` without registering it in
   `sys.modules`; under exactly that combination `@dataclass` raises
   `AttributeError: 'NoneType' object has no attribute '__dict__'`. The first
   carrier WAS a frozen dataclass and it took 19 tests red. Four carriers were
   then measured against that loader; `NamedTuple` loads, is immutable and
   still declares its fields. Pinned by `tests/test_sweep_stages.py`.
2. **The gate's own first baseline was a FALSE POSITIVE**, and two of its four
   plants were riding it. HEAD against a byte-identical working tree read
   DIFFERS, because the estate's refusal messages are truncated to a fixed
   width and the two temp roots (`before` / `after`) differ in length, so the
   trailing prose cut at a different point. Equal-length roots plus a root
   normalisation fixed it. **Had this not been checked, the gate would have
   reported four plants caught with two of them caught by scaffolding.**
3. **The first world reached 2 of 16 paths.** Every cell died at *"infeasible
   window ex ante"* and not one reached the screen, spawn, pilot or judge — the
   whole stage being extracted. The cause was arithmetic (the window gate needs
   `30 / trips_per_bar <= dev_n`), and the fix was a longer, oscillating series.
   **A GREEN on that world would have proved nothing**, which is why the gate
   now prints its path coverage beside its verdict.

*The honest limit of the whole cluster: the proof covers the 10 paths the world
reaches. The other nine — cost abstain, the freeze gate, screen-absent, the
continuous seeded path, the trips cap, identity mismatch, vendor-blocked, no
data, no labels — are listed by the gate on every run and are not proved by it.*
