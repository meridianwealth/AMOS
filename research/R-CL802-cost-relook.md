# R-CL802 — the relook of a cell parked on a cost abstain (G23 CP-RELOOK)

F10-LOOP-COST-INPUT, row CL-802, session A8, worktree wt-A8, 2026-11-18. Handed by the
dispatcher from batch B-5 (Hussain, 2026-11-17: "b5 approved"). Research note under
FIX_DRILL.md; written as the work goes, committed before the build.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/research/cost_abstain.py`, its docstring:
*"Parking a cell and re-judging it when the cost becomes measured is `G23 CP-RELOOK`, which is a
separate row with its own eight pins."* The vault row CL-802 (05-build/open-items.md): *"A cell
parked on a cost abstain is never re-judged when its cost becomes measured."* The park is
`scripts/loop_background.py`, the `if _cost_band is not None:` branch of the cell loop
(`mark(cell, "cost abstain (R6 NOT SURE): ..."); continue`), and the same test on a fold's
training span inside `_fold_select`.

1. **Our own cached data first.** Measured 2026-11-18 ~14:50Z on the live stores, read only
   (full scans; neither timed out): `data/loop_state/bg_progress.jsonl` has **0** rows with
   `cost abstain (R6`; `data/loop_state/bg_parked.jsonl` has **0**. Toll-gate refusals by cost
   source in bg_progress: class_interim 8,581, venue_measurement 2,895, registry 493.
2. **The failing thing's own docstring** says the relook is CP-RELOOK's (above). It is not a
   defect in `cost_abstain`; it is a missing mechanism.
3. **Provenance and scope.** The design is ruled. Hussain ruled (addendum 379) that a cell inside
   its own cost band is PARKED and re-judged when costs are measured. Addendum 380 break-tested
   it, and addendum 381 restated it as item 31 with **eight pins**, two of them added on his catch:
   1. once per RESOLVED re-judgement, never twice;
   2. an inconclusive look leaves the cell parked and the budget intact;
   3. the trigger is a MEASUREMENT, not a revision;
   4. it must UN-PASS on a measured cost INCREASE;
   5. parked means inside the band, not merely refused;
   6. a re-resolved prediction keeps its ORIGINAL sweep baseline, or leaves the skill measure;
   7. a relook pass increments a RELOOK counter, never the family's allocator arm;
   8. the relook row carries a distinct outcome KIND, and every `bg_progress.jsonl` reader is
      checked for a bare row count first.

   Addendum 553 named why there was no park at all: `cost_blocks_for` raised on the loop's
   string `run_on`. That was fixed (`_as_of_date`). The row then *"waits on the loop's first
   parked cell, not on a ruling"*.
4. **Who consumes.** A park is a `mark()` row: the cell enters `progress_done()` and is skipped
   until its base's data moves `reask_min_new_bars` (21) bars (`needs_reask`). Nothing reads
   the park as a park.
5. **The store that records what happened:** step 1, zero parks ever.
6. **The ledger:** 379, 380, 381, 485 (the widths are unresolved: three samples 1.2 s apart),
   497 (G09 built the park), 553 (the park was unreachable; fixed).

**The step that answered: 3.** The mechanism is ruled and unbuilt. Clause (b) applies: the store
says nothing, which leaves the absence of a relook standing as a gap, not answered.

## Check what exists (S3)

`tools/capability_inventory.py --check relook`: `research/cost_abstain.py` (the verdict, no park
store), `scripts/break_creation_relook.py` (the 2026-09-24 break-test, research), and the
remedy-route park store `research/data_gaps.py` / `bg_parked.jsonl`. The last is CL-54's park
for DATA shortfalls, whose knock-again is "ask again every sweep, spend no budget"; it is not
a cost park. No module re-judges a cost-parked cell.

## Own measurement (drill step 10) — derived from data, the store named

The loop's own `loop_background.cost_blocks_for("2026-11-18")` was run against the live tree,
read only. Of its **150** blocks:
- **57** venue-measured blocks can answer R6 (`can_answer_r6`, a measured width);
- 67 are measured but have no width (*"the samples never moved, so no dispersion"*);
- 25 have no source;
- 1 is registry-priced (a registry block never claims R6, by `cost_block`'s design).

Every R6-capable block was measured on **2026-10-01 (37) or 2026-10-03 (20)**, so nothing has
been measured since. Width as a share of the round trip: minimum 0.00001, median **0.0094**,
maximum 0.063. Example: PAXG-USD has a width of 0.07 bps on a round trip of 160.6 bps.

**So both ends of the relook are empty today.** The NOT SURE band is a hairline (median ±0.5%
of the cost), so a capture landing inside it is rare: 0 in 2,895 venue-measured refusals. The
trigger (a new measurement) has not fired in 46 days. This is measured, not assumed.

**The re-ask already exists in another form.** A cell is `SYM|effect|@iv|<data date>`. Once the
base's data moves 21 bars, the hypothesis is asked again at the then-current cost. That is a
new trial on a moved window. A relook therefore adds exactly one thing: **a re-ask before the
21-bar floor, on a new measurement, of a base whose last ask parked on the cost band.**

## Differential (drill step 4)

- **G-A (the row's reading): no relook.** A parked base waits for 21 new bars whatever is
  measured. A new measurement that resolves the band changes nothing until then.
- **G-B (upstream): the park is near-unreachable.** Widths are hairline or absent (addendum
  485's 1.2 s samples), and no cost has been re-measured since 2026-10-03. So the band decides
  almost nothing, and a relook would sit on an empty set.
- **G-C: no separate relook is needed,** because the 21-bar re-ask already re-judges at
  current cost.

**What separates them.** G-C is refuted by the pins: 380/381 rule a relook triggered by a
MEASUREMENT, which the 21-bar floor does not honour (a cost measured on day 2 waits until
day 21). G-B is true on the stores (above), but it does not explain G-A away. Clause (c) of
R4: a declared or observed emptiness explains the ABSENCE of parks, never that the mechanism
is unneeded. G-B is a separate gap with its own owner, the width measurement (addendum 485)
and the measurement cadence. **This row builds G-A and names G-B as a LEFTOVER.**

## Gap (R3)

**Missing:** a cost-parked cell's base is never re-asked on a new cost measurement; it waits
for 21 new bars.

**What the system does today in its absence:** a NOT SURE park is final until the data moves,
however soon its cost is measured.

**What the mechanism must do that a check would not require** (the build):
- record the park's cost basis (the block's `measured_on`, source, band, and the edge);
- re-ask only on a strictly LATER measurement of a measured source (pin 3);
- count the budget only on a look that resolves (pins 1 and 2);
- write a distinct outcome kind (pin 8).

## Classification (drill step 6)

Not money, a venue order, the universe or compliance. No §51 or §46.3 amendment. No
append-only rewrite, no external send. **No new number in a decision path:** the budget (one
resolved look) and the trigger (a later measurement) are ruled (381), and the 21-bar floor is
the existing `reask_min_new_bars`. **Not parked; buildable.**

## Pre-mortem (drill step 7)

"It failed in a month." Why:
1. It never fired, because no park and no new measurement ever arrived (G-B). Mitigation:
   the LEFTOVER names G-B, and the health reading counts parks and relooks, so a dormant
   mechanism is visible as dormant.
2. A re-estimate counted as a measurement, and the budget burnt on noise (pin 3's failure).
   Mitigation: the trigger compares `measured_on` dates of a venue measurement only. A
   `class_interim` or a re-derived estimator never triggers.
3. A relook pass was double-counted by a bg_progress reader that counts rows (pin 8).
   Mitigation: the census of readers.

## Research, graded (drill step 8)

| Source | Grade | Finding | Bearing |
|---|---|---|---|
| White (2000), *Econometrica*, "A Reality Check for Data Snooping" | A | Re-using one data set for many specifications inflates false discovery unless the search is counted | A relook is a second look at the same window, so it is a trial (pin 1) |
| Hansen (2005), *JBES*, "A Test for Superior Predictive Ability" | A | Refines White and is the estate's KC4 | As above |
| Harvey, Liu & Zhu (2016), *RFS*, "...and the Cross-Section of Expected Returns" | A | Every tried test counts; unobserved tries make the true count exceed the visible one | `counts_as_trial` is unconditional; a relook keeps it |
| Bailey & López de Prado (2014), *J. Portfolio Mgmt*, the Deflated Sharpe Ratio | A | Deflate by the number of trials | A relook adds a trial without adding data |
| Pocock (1977), *Biometrika*; O'Brien & Fleming (1979), *Biometrics*: group-sequential designs | A — **argues the other way** | Repeated looks at accumulating data are legitimate when the looks are planned and the error is spent across them | A relook need not be refused. Planned, bounded looks are standard. Its weakness here: their looks see NEW data, and a relook re-prices the SAME window, so their alpha-spending does not transfer. The estate's own arm 3 (addendum 380) measured the inflation directly: 1.44x at one extra look, 1.67x at two. Hence ONE resolved look |
| Bourgon, Gentleman & Huber (2010), *PNAS*, independent filtering | A | A filter independent under the null may divide the hurdle by its survivors | Already settled in `cost_abstain`: an edge-vs-cost filter is not independent, so no relief. The relook grants none either |

Decide on A: one resolved look, counted as a trial, triggered by new information
(a measurement), never by a re-roll of the same estimator.

## Reconciliation (drill step 9)

- **Code:** the park exists (both sites), and the relook does not.
- **Vault:** G23 OPEN, *"waits on the loop's first parked cell"*.
- **Ledger:** 381's eight pins.

**Where they disagree, and why.** The vault's "waits on the first parked cell" is an unbuilt
intent dressed as a dependency. R3 builds the gap whatever the set's size, and the
memory-recorded ruling of 2026-09-19 ("never block a build on evidence") says the same.

Pin 4 ("must UN-PASS on a measured cost increase") is read with arm 2's reason: *"a relook that
only re-judges when costs FALL is biased by construction"*. The relook here fires on ANY later
measurement and re-runs the whole cost door, so a rise FAILS a parked cell as readily as a fall
passes it. Un-passing a cell that already passed the cost door is the survivor re-judge's job
(`scripts/counterfactual_cost_rejudge.py`, re-run at each row's own cost: F12, ab39b642). This
row does not duplicate it; the reading is stated in the addendum.

## Simulation leg (drill step 13)

No figure, threshold or policy moves. The budget and trigger are ruled, and arm 3's inflation
(1.44x at one extra look, against a 1.5x bar) is the ruled basis. ~~**A pre-registered gate
nonetheless checks the pins on planted worlds,** because the mechanism must refuse what the
pins refuse. Written before the build: see section "Pre-registration".~~ *(Struck 2026-11-18, A8, at the build: no "Pre-registration" section was written and no `mc_` gate was built. Nothing here moves a figure, so drill step 13 owes no simulation; the pins are held by RED plants and GREEN twins in `tests/test_cl802_cost_relook.py`, which drive the loop's own `run_cell_pipeline`. See "Build" below.)*

**Agreement:** code, vault and research agree that a relook is owed, and that it is ONE
resolved, measurement-triggered look counted as a trial. They DISAGREE on readiness only: the
vault waits on a first park, while R3 and the 2026-09-19 ruling build now. The stores show
the set is empty, so the build's first effect is visibility, not rescues.


## Build (2026-11-18, session A8; claim at de1a5137, researched at 3e0f37d4)

**The mechanism.** `adaptive_apex/research/cost_relook.py` (new, pure) owns the store
`data/loop_state/bg_cost_relook.jsonl` and its three row kinds: `parked` (the park's cost basis:
`measured_on`, source, band and edge), `looked` and `inconclusive`. `scripts/loop_background.py`:
- `prepare_instrument` sets `InstrumentCell.cost_measured_on` from the block's `measured_on`, ONLY
  beside a band (a venue measurement with a width), so a class interim can never trigger (pin 3);
- `run_cell_pipeline` writes a `parked` row at the `not_sure` park; on a later sweep, an open park
  whose instrument now carries a strictly LATER measurement, and whose base was not asked since the
  park, is re-asked once under `<base>|relook-<park date>~<measured_on>|<data date>`. The `looked`
  row is written when the cell RUNS (spent); a relook that parks again writes `inconclusive`,
  which gives the look back (pins 1, 2). The re-ask gate ignores relook keys, so a relook never
  moves the base's 21-bar cadence. A relook cell registers no prediction (pin 6);
- `mark` stamps `"kind": "relook"` on every row a relook cell writes, from its key (pin 8).

**Pin 8's census** (every non-test reader of `bg_progress.jsonl`, by a read-only census
2026-11-18; `scripts/mc_*`, `measure_*`, `break_*` not analysed). Where a relook row would have
counted as a second observation of the same window, it is now excluded by
`cost_relook.is_relook_row`: `hunt_allocation.fold_arms` (to `relook_looks` / `relook_finds`,
pin 7), `spawn_priors._charged` (the family prior), `creation_feedback.tier_counts`,
`intraday_scope` (looks by class), `cell_prediction.Predictor.fit` (the stage prior), and
`presence_seeding.recut_from_bg_progress`. `exploration_slice` reads only date tokens as days.
Left as they are, and why: `hunt_allocation.spent_on_day` and `budget_per_sweep` (a relook spent a
real slot of the day's budget), `family_coverage` (presence of a key only), `creation_funnel`
(a tail share, reporting), `required_depth.variants_spent` and the `creation_gate` tried set
(deduplicated sets), `cost_sensitivity` and `counterfactual_cost_rejudge` (max per key).

**Found while building, logged through the door:**
- **CL-838** (K14, F176, A3's): the re-ask gate reads the LAST `|` token of a done key as its
  date, so a CL-697 re-judge key (`<cell>|rejudge-<id>`) sorts above every bar date and blocks the
  base's re-asks forever. Latent (no admission on the live store). The relook key keeps the date
  last and the gate ignores relook keys, so this build does not depend on CL-838's fix.
- **CL-839** (K05, F10, fixed here): `presence_seeding.recut_from_bg_progress` raised
  `SeedingMisuse` on `cost abstain (R6 NOT SURE)`, outside its pre-registered vocabulary, so the
  first park would stop the fabric's presence refresh on every later pass. Its own
  `statistic_basis` already reads "cost and data refusals excluded from the denominator"; the park
  sits before the screen, as the toll gate does, so it joins `_EXCLUDED_PREFIXES`.

**Known limits, stated:** a relook cell passes `f04_gate` and the F03 gate under its own key, so a
park those gates write for it carries the relook key; neither withholds a cell its earlier ask
already passed on the same data. Un-passing a cell that already PASSED the cost door is
`counterfactual_cost_rejudge`'s, not the relook's (pin 4, above).

**Grades restated in R-24 (c)'s grade-first form** (2026-11-18, A8; the same sources as the
table under "Research, graded", nothing added or regraded):

| Grade | Source | Bearing |
|---|---|---|
| A | White (2000), *Econometrica* | a relook is a second look at the same window, so it is a trial |
| A | Hansen (2005), *JBES* | as above; the estate's KC4 |
| A | Harvey, Liu & Zhu (2016), *RFS* | every tried test counts; `counts_as_trial` stays unconditional |
| A | Bailey & López de Prado (2014), *JPM* | a relook adds a trial without adding data |
| A | Pocock (1977); O'Brien & Fleming (1979) — argues the other way | planned bounded looks are legitimate, but on NEW data; hence ONE resolved look |
| A | Bourgon, Gentleman & Huber (2010), *PNAS* | no hurdle relief from an edge-vs-cost filter |
