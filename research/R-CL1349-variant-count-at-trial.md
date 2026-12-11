# R-CL1349 — the MinBTL variant cap counts a cell when it is TRIED, not when it passes the gate

F03 `DATA-GATE-GATES-NOTHING`, row **CL-1349** (K05), session A1, worktree
wt-A1, 2026-12-11. Row logged from audit depth R02 (session A2, W06.07),
measured 2026-12-10. Engineering, no ruling (the row's own "Needs a ruling"
cell: `no`).

*Dated note, 2026-12-11:* CL-1349 was split out of F03 into its own cluster
**F339-VARIANT-CAP-COUNTS-UNTRIED** (fold_clusters fb169dcd, Hussain's yes
relayed by amos-assistant) so it could be claimed apart from F03's
ruling-held rows; the build was claimed under F339 at fbdb8707c.

## 1. Route (R4, the defect claim with its file and quote)

**The claim** (vault `05-build/open-items.md`, CL-1349): *"The MinBTL variant
cap counts a cell as a variant TRIED the moment it passes the gate, before any
look"*. File and quote: `adaptive_apex/research/creation_gate.py`,
`_gate_cell`, on a pass: `ctx.note_tried(symbol, effect, interval)` then
`return None`; `SweepContext.note_tried` does
`self.spent[sym] = self.spent.get(sym, 0) + 1`.

1. **Our own cached data.** A2's measurement on the live stores (the row's
   evidence cell), re-run on this tree (section 8): 7,779 keys on 1,022
   instruments carry only post-gate non-trial marks; each one passed the gate
   and was counted.
2. **The failing thing's own docstring answered it.**
   `required_depth.variants_spent`: *"one per distinct (symbol, effect,
   interval) that reached a trial outcome"*. `TRIAL_OUTCOMES`' comment: *"a
   data gate or an ex-ante infeasible window is not a look"*. The loop's own
   comments at the two deferral sites: *"deferred, NOT marked: next pass"*.
   The count `_gate_cell` keeps is not the count its owner defines.
3. Provenance and scope: CL-41 (ii), ruled in addendum 665, caps the variants
   TRIED. Scope: the instrument, across families and bar sizes.
4. Who consumes the value: `_gate_instrument` reads `ctx.spent` into
   `rdp.assess`, whose `park_cap` decides `variant_cap` in
   `data_gate.cell_findings`, and a breach parks the cell in `bg_parked.jsonl`.
   That park also feeds CL-212's MORE_HISTORY fold.

**The step that answered: 2.** Clause (a) applies: the two owners of one
count disagree. The context's in-memory `spent` counts gate passes. The next
date's rebuild (`creation_gate.context`) counts trial outcomes. That
contradiction IS the finding.

## 2. Differential

| Candidate gap | Evidence for | Evidence against | Verdict |
|---|---|---|---|
| G1: the count is raised at gate pass, not at trial (the row) | `_gate_cell` calls `note_tried` on a pass; the plant reproduces A2's false park (cap 17, 16 tried, a deferred sibling parks the next pass) | — | **confirmed** |
| G2: the MinBTL arithmetic is wrong | — | A2's independent MinBTL matches the recorded cap on 36,407 of 36,407 rows; `test_minbtl_reproduces_the_paper_and_the_ruled_figures` | refuted |
| G3: the cap is read at a count frozen at instrument-gate time, so a sibling tried in the SAME pass is not seen (the opposite direction: over-admission) | `_gate_cell` passed `gate.depth` (built once in `_gate_instrument`) to `cell_findings` | without G1's early count the frozen read under-counts; with it, the early count masked this | **confirmed, found by this route** (plant `test_plant_a_trial_in_this_pass_is_seen_by_its_sibling`) |
| G4: the trial predicate itself over-matches | `"screen refused before the look"` starts with `"screen"` | 2 keys on the live store | **confirmed, negligible size**; fixed by the same single predicate |

## 3. Gap (R3)

**What is missing:** one owner for "how many variants this instrument has
tried". Today the gate keeps a private count, raised when a cell passes, and
the store's rebuild keeps another, raised when a trial outcome is written.
**What the system does today in its absence:** within a run date, a cell that
passes and is then deferred or refused ex ante still counts. Its siblings
park VARIANT_CAP on a count the store never holds. In the same pass the cap
is read at the instrument's count from before the pass, so a variant tried a
moment earlier is not seen.

**What the mechanism does that the check does not require:** the count is
raised at the loop's ONE progress writer (`loop_background.mark` →
`creation_gate.note_outcome`), using the SAME predicate (`rdp.is_trial`) that
the store rebuild and `variants_spent` read. That makes the in-memory and
rebuilt counts agree by construction, whichever site writes the trial
(relook, re-judge and every future mark site included). The cap is read at
the live count at every cell, which also closes G3, the over-admission no
check asked about. The fix unparks nothing: a standing park is re-asked by
the existing knock-again on the cell's next visit (D04: *"no unsupported
unpark"*).

## 4. Classification

Engineering. Against the delegation interval:
- no money, venue order, universe or compliance change;
- no §51/§46.3 amendment, append-only rewrite or external send;
- **no new number**: the cap and its MinBTL figures are unchanged (CL-41 (ii)
  as ruled), and only the count's timing is corrected to the ruled
  definition.

Exposure is research yield, not capital (the row's own cell).

## 5. Pre-mortem

Assume this failed in a month. Why?
- **A trial is written by a path other than `mark`.** Bounded: `mark` is
  the only writer of `bg_progress.jsonl` (grep, 2026-12-11: three
  `open_append(PROGRESS` sites, and the other two, `loop_fabric.py` and
  `loop_tester.py`, write their own stores under `data/prospecting/` and
  `data/tester/`), and the store rebuild reads the same rows the
  next day. A second writer would be missed until the next date, exactly as
  before, never more.
- **G3's fix parks a sibling the old code admitted the same day.** Intended:
  that sibling was the variant over the cap. Twin
  `test_twin_a_tried_cell_parks_its_sibling_at_the_cap`.
- **A context for another root counts the loop's marks.** `_CTX` holds one
  context at a time (`context()` clears it), and the loop gates at root '.'.
- **`note_outcome` raises inside the writer.** It cannot: the whole body is
  guarded, and a plant covers no context.

## 6. Research, graded

### 6a. Graded source table

Research leg run 2026-12-11 (research-leg agent). Every quote was re-fetched
in that run. Full texts were read through the r.jina.ai text mirror (a third
party, flagged). `research/R-CL994-1-nested-trial-count-ask.md` section 2
already graded the same papers, and the grades are kept consistent with it.

| Grade | Source | Finding (verbatim) | Scope / depth |
|---|---|---|---|
| B | (López de Prado sold investment management, Guggenheim, as graded in R-CL994-1; a theorem, not replicated) Bailey, Borwein, López de Prado & Zhu (2014), "Pseudo-mathematics and financial charlatanism", *Notices AMS* | §3: *"MinBTL must grow as the researcher tries more independent model configurations (N)"*; §7: *"Not reporting the number of trials (N) involved in identifying a successful backtest is a similar kind of fraud."* | primary, full text; N = configurations TRIED; silent on one enumerated and never computed |
| B | (same seller interest) Bailey & López de Prado (2014), "The Deflated Sharpe Ratio", *JPM* | p.8: *"Consider a set of N independent backtests or track records associated with a particular strategy class"*, *"Each element of the set is called a trial"* | primary, full text; a trial is a backtest that was RUN |
| A | (peer-reviewed; the haircut program is given away free, as graded in R-CL994-1) Harvey & Liu (2015), "Backtesting", *JPM* | p.14: *"we assume that researchers have tried N strategies and present the most profitable one"*; p.22: *"we need to use judgment on an important input—the number of tests"* | primary, full text; the count is judgement, reduced by correlation, widened by other researchers' tries |
| C | **argues the other way** (unrefereed manuscript; sells nothing): Gelman & Loken (2013), "The garden of forking paths" | Abstract: *"Researcher degrees of freedom can lead to a multiple comparisons problem, even in settings where researchers perform only a single analysis on their data."* §4.2: *"Had the observed data come out differently, the exact same rules would have been used to keep or discard data"* | primary, full text; paths count whether computed or not, IF they depend on the data; a fixed rule acting the same under any data makes no fork |
| E | whether the ex-ante refusals (no completed round trip; infeasible window) read data that also feeds the performance figure | — | worth pre-registering; see 6b |

Not used: Harvey, Liu & Zhu (2016), and López de Prado (2018) *AFML*, which
was not retrieved, so no quote is given from either.

### 6b. What the sources settle, and what they leave

Decide on A and let B shape it. The A source (Harvey & Liu) and both B
sources count strategies *tried*, *run* or *involved in the selection*. A
cell that passed the gate and was deferred by the arm or tier budget was
never computed, so it is outside N on every graded wording. A cell refused ex
ante is outside N for the same reason. The C source, which argues the other
way, counts a path that was not computed only where whether it ran depends on
the data. On this tree:
- the arm cap and the tier share defer by budget and tier, never by the cell's
  own returns (`loop_background.py`, `_run_by_arm` and `ha.tier_admit`);
- the round-trip refusal reads development-span POSITIONS
  (`pilot_test.trade_unit`), and the window refusal reads trips per bar. They
  are position counts, not returns, and the holdout is not read.

So even on the C reading the build's count holds for the deferrals. For the
ex-ante refusals a residue remains: the positions come from the same prices
whose returns the trial would later read. That is the grade-E item, a stated
limit and not a reason to count. The ruled rule (CL-41 (ii)) counts looks,
and no source supports counting a gate pass.

## 7. Reconciliation

- **Code (what runs):** two counts, one raised at gate pass (in-memory) and
  one at trial outcome (store rebuild); the cap read once per instrument per
  pass.
- **Vault (what was ruled):** CL-41 (ii), addendum 665, caps variants TRIED.
  Addendum 642 says re-reads are not trials. Addendum 643 says an allowed
  retry is a counted look. Book C D04 says to challenge parks by
  information value, with no unsupported unpark.
- **Research:** every graded source counts strategies run (6a); the one that argues the other way counts uncomputed paths only where running depended on the data, which the deferrals do not (6b).
- **Where they disagree, and why:** the code's in-memory count is an
  **unbuilt intent**. The store definition was written (the docstring and
  `TRIAL_OUTCOMES`), but the in-sweep shortcut counted at the gate,
  presumably so a sibling would see a trial made the same pass. It did not
  achieve even that, because the cell reads the frozen `gate.depth`. The
  reconciled picture: count at trial and read live.

## 8. Own measurement (measured on this tree, 2026-12-11)

`research/measure_cl1349_variant_count.py` over the live stores
(`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/loop_state`, read
through `durable_replace.read_shared_bytes`, never written). Output:
`artifacts/cl1349_variant_count/measure_20261211.json`.

- 538,517 progress rows, 7,104 failure rows.
- Trial keys under the old prefix predicate: 31,959. Under `is_trial`:
  31,957. The 2 dropped are `BSX.US|short_term_reversal|1h` and
  `BSX.US|stoch_rsi|1h`, both 'screen refused before the look'. This matches
  A2's (5).
- Keys carrying only the post-gate non-trial marks: **7,779 on 1,022
  instruments**, matching A2's (3).
- Cells whose latest park is variant_cap: 34,720. At today's store count,
  **0 of them would be admitted** on their next visit (store count + 1 <=
  recorded cap): every such instrument already holds at least its cap in true
  trials. 1,658 record more variants than the store holds. Their recorded
  figure is wrong, but their verdict is not.

So the standing parks need no re-ask and no unpark: the false parks A2
measured (84,281 at the time) are false at their moment and are now correct
in verdict. The fix's yield is forward: newly admitted instruments near
their cap (catalogue discovery keeps adding them), which since 2026-12-01
park on the inflated count on the day it happens.

## 9. Simulation

**Simulation leg (planted run):** tests/test_cl1349_variant_count.py

No figure, threshold or policy moves: the cap, MinBTL and PARK_SHARPE are
unchanged, and the build corrects WHEN the ruled count is taken. So no MC is
owed (drill step 13, "where a figure, threshold or policy moves"). The
whole-store census in section 8 stands in its place: it shows the change's
effect on every standing park (0 verdicts move), which is a census, not a
sample. Scenario coverage, the research's cases (6a), against the plants:
- deferred, never computed: `test_plant_a_deferred_cell_does_not_park_its_sibling_next_pass`;
- refused ex ante: `test_plant_a_trial_outcome_counts_once_and_a_non_trial_none`;
- re-read of a tried cell: `test_twin_a_reask_of_a_tried_cell_never_parks`;
- a true trial at the cap: `test_twin_a_tried_cell_parks_its_sibling_at_the_cap`.

## 10. Break-test, the seven items

- Reused holdout: none read.
- Hindsight labels: none; the count is read from outcomes already written.
- Small N per cell: N/A; the count is a census.
- Uncounted trials: the risk this row is about, in the other direction. The
  build counts every written trial outcome at the moment it is written, and
  G3's live read stops a same-pass trial from going uncounted at the cap.
- Cost differences: none.
- A settled ruling it re-opens: none. CL-41 (ii)'s cap and definition, 642
  and 643 are kept, and the RETRY_ALLOWED count still comes from failures at
  rebuild.
- An existing module it duplicates: none. `variants_spent` and the context
  rebuild now share `is_trial`, so one predicate replaces two spellings.

**Agreement:** the three legs agree that a variant is a configuration whose
performance was read, so a cell deferred or refused ex ante is not one. The
code's in-memory count was the only owner that disagreed, and it is now the
store's. Where the legs part: the forking-paths reading (6a, C) would count an
uncomputed path when whether it ran depended on the data. The deferrals do not
depend on the data. The ex-ante refusals read development-span positions, which
leaves a residue carried as the grade-E item (6b). The ruled rule counts looks,
and the build keeps the ruled rule.

## 11. Stated limits, carried

- A trial written outside `mark` is counted only at the next date's rebuild,
  as before.
- 1,658 standing park rows carry a variant figure above the store's. Their
  verdicts hold, and the figure is corrected on the cell's next visit.
- Arm and tier deferrals leave no row, so they remain unmeasurable in the
  store (A2's limit).

### Break test F339-VARIANT-CAP-COUNTS-UNTRIED#1
- attack the check's own claim :: `tests/test_cl1349_variant_count.py::test_plant_a_trial_in_this_pass_is_seen_by_its_sibling` (the cap's own read attacked: it found the frozen-count over-admission, G3)
- include files I did not write :: `artifacts/cl1349_variant_count/measure_20261211.json` (the loop's own live stores, 538,517 progress rows, read only)
- vary the world size :: `research/measure_cl1349_variant_count.py` (whole live store, 34,720 parked cells, against the cap-17 fixture of the plants)
- try the obvious fix and show it is wrong :: NOT PERFORMED (the obvious fix, deleting the gate-pass count alone, leaves G3; argued in section 2, not executed)
- run it where I did not write the tests :: `tools/suite_time.py focused --scanners` (181 test files, ledger addendum 1721, commit fdc34a19)
- reproduce on the unchanged code first :: commit 1fbc6563 (plants 8 RED on HEAD before the build)
- walk it on the AST, not on a string :: `tests/test_cl1349_variant_count.py::test_plant_mark_is_where_a_trial_is_counted` (executes loop_background.mark; no source-string match)
