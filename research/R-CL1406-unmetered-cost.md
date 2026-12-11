# R-CL1406 — an unmetered cost is written as a measured zero, and no acquisition proposal is costed (F326 / CL-1406)

Session A3, worktree wt-A3, 2026-12-11. Cluster F326-UNMETERED-COST-AS-ZERO, handed by
amos-assistant 2026-12-11 after F217's W6. Row CL-1406 (`eng | no`). Base a3716893.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/prospecting/emission.py` (at a3716893)
wrote every sentinel LOOK with `cost_vector=dict(_ZERO_COST),` where
`_ZERO_COST = {k: 0.0 for k in BUDGET_TYPES}`, beside findings that say *"data fetch 0
measured; compute UNMETERED this phase (envelope draft gap), not a measured zero"*.
`adaptive_apex/prospecting/budget_governor.py` `spend_from_ledger`:
`for k, v in e.cost_vector.items(): totals[k] += float(v)`. The P-R9 proposal was written
with no `cost_vector` and `reason="data absent without a costed fetch"`.

1. **Our own cached data.** The live store `data/prospecting/fabric_ledger.jsonl`, re-measured
   (section 5): every LOOK carries compute 0.0, and every proposal carries a null cost.
2. **The failing thing's own docstring.** `fabric_ledger.FabricEntry._require_look` refuses a
   LOOK whose vector lacks a type, because *"a missing type would read as a measurement of
   zero"*. Then it requires every value to be *"a non-negative number"*. So the schema gives
   a writer no way to say UNMETERED: the only legal entry for an unmetered type is a number.
3. **Provenance and its scope.** The envelope (`data/prospecting/envelope_phase1.json`) says
   compute: *"no ceiling this phase; metered from zero"*, unit `unmetered_units`. "Metered
   from zero" scopes the spend's starting point. It does not license a zero for a type that
   nothing meters.
4. **Who consumes the value.** `BudgetGovernor.spend_from_ledger`, `spend_by_period`,
   `for_tick` and `authorise_look`. `run_prospecting.py` hands the spend to the allocator
   and the pre-screener. `ledger_folds.gate_feedback` counts proposals as not-ready.
5. **The store.** As in 1.
6. **The ledger.** Contract Q9 RULED (research/R-FABRIC-CONTRACT-2026-12-10.md, table row
   Q9): *"'high value' means the patch would rank inside the daily table cut ... but for
   missing data. No new number. Each proposal is costed; the spend is Hussain's call. Below
   the cut the shortfall is recorded, not proposed."*

**Answered at step 2, with clause (c).** The writer's own text declares the gap, and the
schema forces a value onto it. Clause (c): a declared gap explains the absence of a
measurement, never its value. The zero is a value, and the fold reads it as one.

## 2. Check what exists (S3, S4)

`tools/capability_inventory.py --check` for "unmetered", "cost vector" and "acquisition
proposal" names only the modules already read: `fabric_ledger`, `budget_governor`,
`emission`, `handoff` and `focus_allocator`. No module meters compute. The five writers of a
LOOK or proposal cost are `emission.py` (sentinel, refused fetch and fetch), `handoff.py`
(hand_off LOOK), `focus_allocator.py` (the next-level look's default cost) and
`pre_screener.py`. The last defines a `_ZERO_COST` it never uses, and writes no cost.

## 3. Differential (step 4)

- **D1, a writer gap:** the writers write 0.0. *Separating evidence:* fixing only the writers
  leaves 104,491 legacy rows at 0.0, so the fold still reads compute as 0 spent. Not
  sufficient alone.
- **D2, a schema gap:** the ledger's own validation forbids any value but a number, so no
  writer can say UNMETERED. *Evidence:* `_require_look`, quoted in section 1. This is the
  root.
- **D3, a reader gap:** the folds sum whatever is stored. *Evidence:* the fold quote. Even
  with None written, a fold that skipped None would still return 0.0 for an all-unmetered
  type. So the fold must carry UNMEASURED out, not merely skip it.
- **D4, proposal ordering:** proposals are written in node order BEFORE the allocator and
  the cut run, so a proposal cannot know where its patch ranks (Q9). Against **D5**: the
  cost exists on the provider and is simply not passed. *Evidence:* both hold. The governed
  provider computes the fetch's cost inside `provide` and exposes nothing, and `run_tick`
  appends the proposal before `rows[:top_n]`.

The gap is D2 + D3 + D4 + D5. D1 is their symptom. `fix_loop.py diagnose CL-1406`
(K02, locus `adaptive_apex/prospecting/fabric_ledger.py`) REFUSED on 2026-12-11: *"CL-1406 is
not a live row in the queue (state absent); only the checker opens rows"*, as for CL-1370.
The diagnosis is recorded here.

## 4. Gap (R3)

**Missing:** a way to write, store and fold an UNMETERED cost as unmeasured, and a proposal
that carries its own fetch's cost and says whether its patch is inside the daily cut.
**What the system does today in its absence:** every look records compute 0.0, and the
governor reads compute spend as 0 for ever. All 24,874 proposals carry a null cost and the
same reason whatever their patch's rank, so no proposal is a costed spend decision for
Hussain.

## 5. Measured on our stores

Measured on this tree's live store, read only: `data/prospecting/fabric_ledger.jsonl` of the
live tree, by `research/data/R-CL1406/measure_store.py` and `measure_cut.py` (outputs
`store_2026-12-11.json`, `cut_2026-12-11.json`, derived from data):

- LOOK rows: 104,491 (sentinel 94,779, hand_off 9,712). All 104,491 carry 0.0 for all seven
  types. 94,779 carry the "compute UNMETERED" sentence.
- ACQUISITION_PROPOSAL: 24,874, all with `cost_vector` null, 230 a day on each of the last
  five days.
- ACQUISITION_FETCH: 25,421 rows, `data_fetch_cost` summing 775 (most are refusals at 0).
- Tick 2026-12-11: 230 proposals on 7 patches; table 120 rows; 43 indexed patches, all of
  them reaching the table (worst rank on the table is 42). By patch rank against the cut,
  207 proposals are in a patch at or inside it, and 23 are on unindexed patches (sort last;
  below).

## 6. Classification (step 6)

Not money, not a venue order, not the universe, not compliance. Not a §51 or §46.3
amendment. No append-only rewrite: the store is untouched, and the legacy reading is a
reader rule, `fabric_ledger.UNMETERED_TYPES`. No external send. **No new number in a
decision path:** the proposal's cost is envelope Q1's one EODHD call (ruled 2026-09-02,
ratified 2026-09-07). The cut is the existing `top_n` (`table_k`, CL-1392). The new
fail-closed rule (an UNMETERED cost against a ceilinged line raises `EnvelopeBreach`) binds
no live line, since compute has no ceiling. Engineering; no ruling owed, nothing
PROVISIONAL.

## 7. Pre-mortem (step 7)

*Assume it failed in a month. Why?*

- A writer starts metering compute but leaves it in `UNMETERED_TYPES`. Its readings then
  fold as None. That fails safe (unmeasured, never a fake number), and the constant's own
  comment names the cutover duty.
- Someone sets a compute ceiling. Every look then raises `EnvelopeBreach` and the tick
  records refusals. That is intended: a ceiling on an unmetered type cannot be enforced. It
  is loud, not silent.
- A reader string-matched the old reason *"data absent without a costed fetch"*. Grep of
  `adaptive_apex/`, `scripts/` and `tools/`: no reader outside `emission.py`.
- A consumer formats or adds the spend and meets None. Consumers read: `authorise_look` (now
  handles None), `pre_screen_tick` (reads dual prices only, never spend values), and
  `run_prospecting.py` (prints the prices of ceilinged lines only).
- `health/blank_fields.py` (I18) raises a slot carried on 30 or more rows that EVERY row
  leaves blank. `cost_vector.compute` is now null on new rows, but the 104,491 legacy rows
  hold 0.0, so it is not blank on every row and no new AMBER arises.
- The proposal rows move after the allocator's rows in the ledger. The order is still fixed
  (node order after the table save), so the byte-identical rerun contract holds.

## 8. Research (step 8), graded

| Grade | # | Source | Seller / standing | Bears on |
|---|---|---|---|---|
| A | S1 | Rubin, D.B. (1976), "Inference and missing data", *Biometrika* 63(3), 581-592, doi:10.1093/biomet/63.3.581 | academic, the founding and replicated treatment | A missing value is not an observed value: substituting a value for a missing one biases what is inferred, unless the missingness is modelled. A zero for an unmetered cost is such a substitution |
| A | S2 | Codd, E.F. (1979), "Extending the database relational model to capture more meaning", *ACM TODS* 4(4), 397-434, doi:10.1145/320107.320109 | academic, peer-reviewed | Introduces a distinct mark for "value at present unknown", separate from every value of the domain (zero included), and has aggregates treat it apart from values |
| B | S3 | Date, C.J. (2005), *Database in Depth*, O'Reilly, the chapter on missing information | practitioner; sells books and seminars | ARGUES THE OTHER WAY: nulls and three-valued logic spread through every expression and are a design error. Date prefers explicit special values, declared per attribute. Taken as shaping, not deciding: None here means one thing only (UNMETERED), the types that carry it are DECLARED in one tuple, and every reader is enumerated and pinned by test. That is Date's declared-per-attribute discipline, kept inside a numeric field |

Decide on A: S1 and S2 agree that an unknown is not a zero. S3 shapes the form.

## 9. Reconciliation (step 9)

- **Code** (what runs): the schema forces a number, the writers write zeros, and the folds
  sum them. Proposals are written before the cut, uncosted.
- **Vault / ruled** (what was intended): C-G10, *"write the cost vector of every look"*;
  C-O5 and Q9, *"each proposal is costed"*, high value meaning inside the cut; R4 clause
  (c).
- **Research** (what is known): an unknown is not a zero (S1, S2).
- **Why they disagree:** an unbuilt intent plus a schema that overreached. The no-missing-type
  rule was written to stop a missing type reading as zero, and by demanding a number it
  forced the zero it meant to prevent. Q9 was ruled on 2026-12-10, after the proposal
  writer was built.

## 10. Simulation leg (step 13)

**Simulation leg (planted run):** tests/test_cl1406_unmetered_cost.py

No figure or threshold moves (section 6), so there is no Monte Carlo of a parameter. The
policy moves, so the leg is a deterministic planted world through the REAL `run_tick` and
`governed_series_provider`. Three patches: the focused one and the lowest-index one each
hold a node with no data, and `top_n` 4 against 50 puts one of them below the cut and then
inside it. Scenario check against the research: S1's case (an unknown folded into a total)
is the legacy-zero plant; S2's case (an aggregate over a set holding an unknown) is the
fold's None-propagation; S3's objection (None spreading into arithmetic) is the
`authorise_look` plants.

## 11. Contract (step 11)

- **Goes quiet:** new LOOK rows carry compute `null`; new ACQUISITION_PROPOSAL rows carry a
  seven-type cost vector and a reason naming the cut. A fresh tick on the live release
  shows 0 proposals with a null cost.
- **Must NOT move:** the table rows and their order; the count of proposal rows per tick
  (one per unfetched node, so `gate_feedback`'s not-ready counts are unchanged); the
  `data_fetch_cost` spend and its per-day ceiling check; the dual prices (compute has no
  ceiling, so it was never priced).
- **By:** the first nightly tick after the release that carries this commit is adopted.

## 12. Build (step 17)

- `fabric_ledger.py`: `UNMETERED_TYPES = ("compute",)`, `LOOK_COST` and `metered()`. A cost
  value is a non-negative number or None (= UNMETERED). A proposal that carries a vector
  carries all seven types.
- `budget_governor.py`: `spend_from_ledger` and `spend_by_period` read through `metered()`.
  A type UNMETERED anywhere folds to None, never a partial sum. `authorise_look` raises
  `EnvelopeBreach` for an UNMETERED cost, or an UNMEASURED spend, against a ceilinged line.
  `for_tick` does not price an UNMETERED contribution and says so in `dual_basis`.
- `emission.py`: the sentinel LOOK and the refused fetch carry `LOOK_COST`. The governed
  provider's `fetch_cost(node)` is the fetch's own vector (one call, compute UNMETERED),
  exposed as `provide.fetch_cost`. Proposals are written after the cut by
  `_cut_position`: PROPOSED when the patch is pinned, the table has room, or the patch
  ranks inside or at the cut; SHORTFALL RECORDED, not proposed, when it is below the cut,
  PARKED, or screening is PENDING. Each proposal carries the fetch's cost, or
  `data_fetch_cost` None when the provider has no costed fetch route. The tick summary adds
  `p_r9_proposed` and `p_r9_shortfall_recorded`.
- `handoff.py` and `focus_allocator.py`: the hand_off LOOK and the next-level look's default
  cost carry compute UNMETERED.

**What it does that the check does not require (R3):** the check asks for compute not 0.0
on looks and a cost on proposals. The build also makes the GOVERNOR honest: the legacy
zeros fold as unmeasured, and a ceiling can never be enforced against an unmetered cost
without refusing. It also splits Q9's proposals from shortfalls by the same cut order the
table uses (F322's `PatchOrder`), so Hussain is shown only the ones inside the cut.

### 12.1 Stated limits

- **A shortfall is still an ACQUISITION_PROPOSAL row**, its reason saying *"SHORTFALL
  RECORDED, not proposed"*. `FabricEvent`'s own docstring makes an eighth event kind a
  governance act, and `gate_feedback` counts these rows as not-ready, so keeping the kind
  keeps that count unchanged. A separate kind is Hussain's to make (LEFTOVERS, LIMIT).
- **"At the cut"** (a node's patch ties the last kept row's patch) is proposed, because only
  the missing series could place it out. Nothing measures how often that is the case.
- **Compute stays unmetered:** the build records the gap honestly but does not measure it.
  Metering compute deterministically (per-look operation counts rather than CPU time) is
  not built.

### 12.2 Plants and twins

On HEAD a3716893 (`research/data/R-CL1406/plants_on_head.out`): 8 plants RED and 3 twins
GREEN, each RED for the defect itself (compute 0.0; `None > 0` TypeError; cost null; reason
without the cut). On the build: 11 of 11 GREEN.

Focused set with scanners (`tools/suite_time.py focused --scanners --run` over the six
changed paths, base a3716893): **focused: 1,207 collected, 1,203 passed**, 3 failed and 1
error. All four failed inside a git write in a pytest temp repo (*"unable to write file
.git/objects/...: Permission denied"*, *"unable to write new index file"*), and all four
pass when run alone (4 passed in 12.06 s): ENV, not this build. **Live lane: 6 collected,
6 passed** (sealed, read-only).

## 13. Break-test (step 14)

- **Reused holdout / hindsight labels:** none; no fit, no label.
- **Small N per cell:** not a statistic.
- **Uncounted trials:** none; nothing is tuned.
- **Cost differences:** the point of the row. The fetch line is charged exactly as before
  (twin `test_twin_the_spend_fold_still_sums_what_is_metered`).
- **A settled ruling it re-opens:** none. It implements Q9 and C-G10 as ruled, keeps envelope
  Q1's per-call charge, and leaves R-CL1142-1's dual prices untouched (compute has no
  ceiling).
- **An existing module it duplicates:** none. The cut position reads `run_tick`'s own
  sorted rows and `PatchOrder` ranks.

**Agreement:** code (the writer's own text declares compute unmetered), vault (C-G10, Q9, R4
clause c) and research (S1, S2) agree that an unmetered cost is not a zero and that a
proposal must carry its cost. They DISAGREE on form: S3 argues against a null at all. The
build answers that with one declared meaning and one declared set of types, not by
dropping the null. And today's measurement shows the cut separates little: 207 of 230
proposals sit in patches at or inside it, because every indexed patch reaches the table.
So Q9's split mostly labels rather than filters at today's table size.

### Break test F326-UNMETERED-COST-AS-ZERO#1

Claim: an unmetered cost type (compute) is written and folded as UNMETERED, never 0.0; the governor fails closed for an unmetered cost against a ceiling; every acquisition proposal carries its fetch cost and is placed against the daily cut (7b995fcb). Script `research/data/R-CL1406/breaktest.py`, output `research/data/R-CL1406/breaktest.out`.

- attack the check's own claim :: `research/data/R-CL1406/breaktest.py` runs the WHOLE live `fabric_ledger.jsonl` (160,692 rows, read only) through the new folds: compute spend None (was 0.0), `data_fetch_cost` 903.0 equal to the raw sum, tokens 0.0, every dual price unmoved. Survived.
- include files I did not write :: the same run parses all 160,692 live rows written by every past tick through the new validation, legacy 0.0 compute and null proposal costs included (`research/data/R-CL1406/breaktest.out`). Survived.
- vary the world size :: `research/data/R-CL1406/breaktest.py` sweeps the real `run_tick` at top_n 1, 2, 3, 4, 5, 6 and 50: 2 proposals every time, all costed; shortfalls 1 down to 0 and never rising as the cut widens; at top_n 5 the crypto node ties the last kept patch and is proposed AT the cut, as designed. Survived.
- try the obvious fix and show it is wrong :: the obvious fix (write None, fold by skipping None) still reads compute 0.0 over the live store's legacy rows (`research/data/R-CL1406/breaktest.out`, item "obvious fix is wrong"). That is why `UNMETERED_TYPES` is read from every row. Shown wrong.
- run it where I did not write the tests :: `py -3.14 -m pytest tests/test_budget_governor.py tests/test_fabric_ledger.py tests/test_look_make_attention_handoff.py tests/test_cl1403_table_cut_by_index.py`: 42 passed (`research/data/R-CL1406/others_tests.out`). Survived.
- reproduce on the unchanged code first :: `research/data/R-CL1406/plants_on_head.out`: 8 plants RED on HEAD a3716893, each for the defect itself. Reproduced.
- walk it on the AST, not on a string :: `research/data/R-CL1406/breaktest.py` walks every `cost_vector=` keyword in `adaptive_apex/prospecting/*.py` by `ast`; none is built from a zero literal (`pre_screener.py`'s unused `_ZERO_COST` is never passed). Survived.
