# R-CL1403 — the targeting table's cut ranks unfocused patches by volatility, not by the index (F322 / CL-1403)

Session A3, worktree wt-A3, 2026-12-11. Handed by amos-assistant, batch
B-2026-12-11 (fabric first). Built on 1fbc6563: the tree could not sync to
52c98704 because of A3's parked, uncommitted CL-1154 edits (see 12.3). None
of this build's files changed between the two commits (`git diff --stat
1fbc6563 52c98704` on them is empty).

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/prospecting/emission.py`
(HEAD 1fbc6563) lines 497-502:
*"rows.sort(key=lambda r: (not r[3], patch_rank.get(r[0].patch_id, 10 ** 6), -(r[2].daily_vol or 0.0)))"*
then *"rows = rows[:top_n]"*; line 529 *"index_value=reading.daily_vol,"*;
line 517 *"allocator focus order across patches (attention index v1, grade E), "*
on every row. `scripts/run_prospecting.py` line 426:
*"ranks = {p: i for i, p in enumerate(result.focus)}"*.

Steps, in order:
1. **Our own cached data.** A6's step 3 (`research/R-FABRIC-CONTRACT-2026-12-10.md`
   section 5.2 (a)) measured the 2026-12-10 table: 120 rows, equity 47, crypto 73,
   no forex, no commodity. Re-measured here on the live stores for 2026-12-10
   and 2026-12-11 (section 5). The claim stands.
2. **The failing thing's own docstring.** The sort's comment says *"The
   allocator's focus order governs across patches; volatility only breaks
   ties inside one patch. Unfocused patches sort last."* The code does what
   the comment says, but the comment's premise, that unfocused patches are
   few or rank-less by design, is not what the allocator supplies:
   `focus_allocator.allocate_attention` computes an index for EVERY patch
   (43 INDEX_VALUE rows on 2026-12-11) and returns only the focus.
3. **The provenance and its scope.** The row's `rank_basis` claims
   *"allocator focus order across patches"* on all 120 rows; 73 of them
   were placed by volatility. Grade E stated for the index, never for the
   volatility tie-break across patches. The scope of the stated basis does
   not cover the applied one.
4. **Who consumes the value.** `creation_universe_sync.attention_order`
   ranks creation's hunt queue by the row's `index_value` (*"ranked by the
   table's own index_value (descending, the fabric's ranking, not a new
   one)"*). It reads volatility as the index.
5. **The store that records what happened.** `data/prospecting/fabric_ledger.jsonl`:
   the INDEX_VALUE rows of 2026-12-11 give forex/global/majors 0.2192 and
   commodity/global/spot-metals 0.1142, above crypto/global/board-admitted
   0.0714 and spot-route 0.0301, which took 65 of the table's rows.
6. **The ledger.** No ruling makes volatility the cross-patch order. Q20
   (R-FABRIC-CONTRACT 4.1) rules *"entry to the list stays on merit"*.
   C-O7 (5.1) grades the volatility order as a breach.

**Answered at step 5**: the store holds the index for every patch; the cut
never reads it. Clause (a) applies: the code's order and the design's order
are two owners that disagree, and that disagreement is the finding.

## 2. Check what exists (S3, S4)

`tools/capability_inventory.py --check` on "attention index", "cut order",
"patch order", "frontier": the index exists (`attention_index.py`), the
allocator exists (`focus_allocator.py`), and the frontier (`frontier.py`)
already holds each unfocused patch's `last_index`. Nothing orders the cut by
it. The build reuses the allocator's own values; it adds no index, no
estimator and no store.

## 3. Differential (step 4)

- **G1 (taken): the index never reaches the cut.** The allocator returns a
  rank for 8 patches; 35 indexed patches tie at 10**6. Evidence: 43 INDEX_VALUE
  rows on 2026-12-11 against 8 ranks; the replay (section 5) with the index
  in place of the tie reproduces a different, index-ordered table.
- **G2: the table is meant to hold the focus only, and the volatile tail is
  a filler the design tolerates.** Rejected: Q9 (C-O5) defines "high value"
  as *"the patch would rank inside the daily table cut (top-k, 120)"*, which
  needs a ranking of patches beyond the focus; C-O7 requires index ordering;
  `table_k` is measured to 120, not to the focus's row count.
- **G3: FX and commodity are missing because of a class filter or the
  screen.** Rejected by A6's step 3 (5.2 a): all 76 forex and 21 commodity
  nodes are screened, and 73 forex and 21 commodity reach the cut as
  candidates on 2026-12-11 (section 5).
- **G4: the index itself under-rates forex** (cold start maps `"fx"` while
  patch ids say `"forex"`, so forex is never seeded, A6's defect 4). True
  and separate: it changes the index VALUE, not whether the cut reads it.
  Recorded in 12.2 as what this build does not move.

## 4. Gap (R3)

**Missing:** a patch order across every indexed patch reaching the cut, and
the index reaching the row. **What the system does without it:** the cut
places every unfocused patch by its instruments' raw daily volatility, so
the slots past the focus go to the most volatile crypto whatever the index
says; each row writes that volatility as `index_value`, and creation reads
it as the index.

## 5. Measured on our stores

Derived from data: `research/data/R-CL1403/measure_cut.py` over the live
tree's `data/prospecting/` (fabric_ledger.jsonl, screen_buckets.json,
universe_u-<day>.json, targeting_table.json; written 2026-12-11 00:37 by the
release). Outputs `research/data/R-CL1403/measure_2026-12-10.txt` and
`measure_2026-12-11.txt`.

| Day | Order | Equity | Crypto | Forex | Commodity | First forex row | First commodity row |
|---|---|---|---|---|---|---|---|
| 2026-12-10 | shipped (vol) | 47 | 73 | 0 | 0 | 712 | 488 |
| 2026-12-10 | built (index) | 81 | 39 | 0 | 0 | 136 | 253 |
| 2026-12-11 | shipped (vol) | 47 | 73 | 0 | 0 | 711 | 487 |
| 2026-12-11 | built (index) | 81 | 39 | 0 | 0 | 136 | 253 |

The shipped reconstruction matches A6's 2026-12-10 count (47/73) and
today's live table (120 rows). Under the build, the 73 unfocused slots go to
15 equity patches with index 0.30 to 1.12, crypto/global/commodity-gold
(0.7362, 2 rows) and crypto/global/lookthrough-admitted (0.3627, 37 rows).
crypto/global/board-admitted (0.0714) leaves the table. Forex (0.2192, 73
candidates) is the 23rd unfocused patch by index and starts at row 136,
16 rows past the cut; spot metals (0.1142) start at row 253.

## 6. Classification (step 6)

No money, no venue order, no compliance verdict, no amendment, no
append-only rewrite, no external send, and **no new number in a decision
path**: the order uses the allocator's own index, already written to the
ledger each tick, and `table_k` is untouched. It does change what the
fabric hands creation as attention, which is the fabric's ruled job (C-O7)
and under Q20's "entry stays on merit". Not parked. Built under the reading
that C-O7 and Q20 require the index order; that reading is stated as
**PROVISIONAL R-CL1403-1** (section 12.1) for amos-assistant to confirm.

## 7. Pre-mortem (step 7)

Assume it failed in a month:
- **The index is wrong, so the table is wrong in a new way.** Likely in
  part: the index is grade E and provisional (R-CL729-1), and forex is
  never seeded (G4). The build makes the table as good as the index and no
  better; before, it was as good as volatility. Stated limit 12.2.
- **One large patch takes the whole tail.** forex/global/majors has 73
  candidates; were it to rank first among unfocused patches it would fill
  73 slots. That is the patch-level index doing what it says. Recorded, not
  capped: a per-patch cap would be a new number (step 6).
- **Creation's within-patch order changes.** All rows of a patch now carry
  one `index_value`, so `attention_order` keeps creation's own catalogue
  order inside a patch rather than the volatility order. Stated limit 12.2.
- **A reader keyed on the old basis string.** Searched (section 2's grep):
  no code reads `rank_basis` text or the old note.
- **The freeze path.** `run_prospecting.py` line 386, inside the allocator,
  `return 0` on a `level_moves` freeze: `run_tick` takes 0 as a rank map and
  the cut raises. Pre-existing and separate; logged as a fault (12.4).

## 8. Research (step 8), graded

| Grade | # | Source | Seller / standing | Bears on |
|---|---|---|---|---|
| A | S1 | Gittins, J.C. (1979), "Bandit processes and dynamic allocation indices", *JRSS B* 41(2), doi:10.1111/j.2517-6161.1979.tb01068.x | academic, replicated theory | Effort goes to the arm with the highest index; arms are ranked by their own index, never by a proxy outside it. The cut is an allocation of slots across patches, so the index orders all of them |
| A | S2 | Whittle, P. (1988), "Restless bandits: activity allocation in a changing world", *J. Appl. Prob.* 25A, doi:10.2307/3214163 | academic, replicated theory | With k of n arms active each period, the index policy ranks every arm, active or not; the passive arms are ordered by the same index for the next choice. Supports ranking unfocused patches by their index |
| A | S3 | Barber, B. & Odean, T. (2008), "All that glitters: the effect of attention and news on the buying behavior of individual and institutional investors", *RFS* 21(2), doi:10.1093/rfs/hhm079 | academic | ARGUES THE OTHER WAY: extreme moves and volume are where attention goes, so volatility is a defensible attention proxy. Scope: it describes where investors' attention goes, not where research finds edge, and the fabric's own index already includes the anomaly (6σ) find rate. Taken as the reason the a-priori v1 order was volatility, not as a reason to keep volatility over a computed index |

Decide on A: S1 and S2 agree; S3 is outside the question's scope.

## 9. Reconciliation (step 9)

- **Code** (what runs): the allocator indexes all patches; the cut reads
  ranks for the focus only and volatility for the rest.
- **Vault / ruled** (what was intended): C-O7, index ordering; Q20, entry
  on merit; Q9, a patch can "rank inside the cut".
- **Research** (what is known): index policies rank every arm by its index
  (S1, S2).
- **Why they disagree:** an unbuilt intent. The v1 cut predates the index
  (the module docstring: *"stage 2's attention index does not exist yet"*);
  when the allocator arrived it was wired for the focus only, and the
  volatility key stayed as the tail's order.

## 10. Simulation leg (step 13)

**Simulation leg (planted run):** tests/test_cl1403_table_cut_by_index.py

No figure or threshold moves, so there is no Monte Carlo of a parameter.
The policy moves, so the leg is a deterministic replay on the fabric's own
stores for two ticks (section 5), and the plant world in
`tests/test_cl1403_table_cut_by_index.py` (three patches where the most
volatile has the lowest index). Scenario check against the research: S2's
case of a passive arm with a higher index than an active one is the twin
`test_twin_focus_order_leads_the_cut_order_even_against_a_higher_index`
(a promotion can focus a lower index and keeps its slot); ties are broken
by patch id, never dict order.

## 11. Contract (step 11)

- Goes quiet: C-O7's breach (the table orders by volatility); a row whose
  `index_value` equals its own daily vol.
- Must not move: the focus decision and its order, the shadow promotion,
  `table_k`, the PIN/PARK lane, the Q5 and P-R30 table edge, the
  pre-screener's patch order (still the focus ranks), condition stamps.
- By: the first fabric tick after the release that carries this build.

## 12. Build (step 17)

`focus_allocator.AllocationResult` gains `index_values` (every patch's index
this tick, the INDEX_VALUE row's own figure) and `cut_order()` (focus in
focus order, then the rest by index, ties by patch id).
`emission.PatchOrder` carries the ranks, the index and the focused set;
`run_tick` accepts it (a bare rank mapping still works), writes the patch
index as `index_value` (None where no index exists, including the a-priori
path), and writes a per-row basis naming the order that placed it.
`run_prospecting.py`'s allocator returns `PatchOrder.from_allocation(result)`
and keeps the focus ranks for the pre-screener.

**What it does that the check does not require (R3):** creation's attention
order reads the fabric's index instead of a volatility labelled as one; a
patch with no index is named on its row and placed last; and the basis
text is per row, so a reader can tell a focused row from an index-placed one.

### 12.1 PROVISIONAL R-CL1403-1

Reading: C-O7 (index ordering) and Q20 ("entry stays on merit") require the
cut to order every patch by the attention index, with no reserved slots for
any class. **Recommendation: confirm.** Break-test: reserving the ~10 FX and
~10 commodity floor as table rows would read Q20's watch floor as a hand-off
floor, which his answer rules out ("a FLOOR on what the fabric WATCHES ...
not on what it hands to creation").

### 12.2 Stated limits

- **The build does not put FX or commodity on today's table.** On both days
  forex starts at row 136 and spot metals at 253, by the index. Where the
  verdict does not move, that is the finding (R3): FX and commodity are now
  kept out by the index's own ranking, which A6's G4 (forex never seeded,
  `cold_start.py` `"fx"` against `"forex"`, already its own cluster
  F324-COLD-START-CLASS-KEY / CL-1404) and the provisional index terms
  (R-CL729-1) still shape. The watch floor (C-G20) was already met: 73 FX
  and 21 commodity watched daily.
- Within one patch creation keeps its own order, since all rows of a patch
  share one `index_value` (the table's own order inside the patch is still
  by volatility). `creation_universe_sync.py` is held by A5 (F325); reading
  the table position there is LEFTOVERS.
- The plants are RED on HEAD at import (`PatchOrder` absent), so the twins
  are too; their GREEN-ness is on the build.

### 12.3 The worktree

wt-A3 was not synced: `tools/worktree.py sync` refused because
`market_data.py` carries A3's parked CL-1154 edits, which amos-assistant
holds for Hussain's word. This build's files are identical at 1fbc6563 and
52c98704.

*Dated note, 2026-12-11, same day:* Hussain said "yes to both the blocked
ones" (relayed by amos-assistant). The parked set was saved byte-exact to
`C:/dev/AdaptiveApex/_drafts/A3_CL1154_parked/` (binary patch, whole copies
of all 10 files, SHA256SUMS.txt; the patch reverses cleanly), the 9 tracked
files were restored to HEAD by path, the untracked test removed, and the
tree synced to 5d8a723b. The CL-1426 door lines were saved, restored and
re-applied over the newer FAULT_CLASS rows by a 3-way apply, keeping every
upstream row. F324 / CL-1404 (forex seeding) landed upstream meanwhile; it
changes future forex index values, not the replay in section 5, which reads
the recorded INDEX_VALUE rows.

### 12.4 Fault found on the way

`scripts/run_prospecting.py` line 386, inside the allocator, returns 0 on a
`level_moves` freeze; `run_tick` treats any non-None return as a rank map,
so a freeze crashes the cut instead of skipping the allocation the comment
promises (*"a freeze skips the allocation this tick, recorded, and the
tick's other work ... stands"*). Logged through the door as **CL-1426**
(K05, joined to F322: the same allocator-to-cut hand-off) and fixed in this
build: the freeze branch returns None, and `run_tick` names any other
non-order return as a TypeError instead of an AttributeError in the sort.
Plant `test_plant_cl1426_the_freeze_branch_skips_with_none_not_a_number`
(RED on the HEAD script, GREEN on the build); twins
`test_twin_cl1426_an_allocator_returning_none_still_writes_the_table` and
`test_twin_cl1426_a_non_order_return_is_named_not_an_attribute_error`.

### 12.5 Plants and twins

Plants (RED on HEAD): `test_plant_the_cut_order_ranks_unfocused_patches_by_their_index`,
`test_plant_a_higher_index_quieter_patch_beats_a_volatile_lower_index_one`,
`test_plant_index_value_is_the_patch_index_not_the_daily_vol`,
`test_plant_rank_basis_names_the_order_that_was_applied`,
`test_plant_the_detection_prober_reads_a_row_with_no_index` (RED on the HEAD
`stage_probers.py`: a None `index_value`, which the build writes where no
index exists, would have raised in `:.3f`), and the CL-1426 plant above.
All in `tests/test_cl1403_table_cut_by_index.py`.

## 13. Break-test (step 14)

- **Reused holdout / hindsight labels:** none; no fit, no label. The index
  is computed before the cut each tick.
- **Small N per cell:** the index's own (grade E) issue, not the cut's.
- **Uncounted trials:** none; the order is not tuned.
- **Cost differences:** none; nothing is charged differently.
- **A settled ruling it re-opens:** none. It implements C-O7 and Q20; the
  focus allocation, shadow promotion and `table_k` are untouched.
- **An existing module it duplicates:** none; it reads `allocate_attention`'s
  own values and the frontier's order equals `cut_order()`'s tail.

**Agreement:** code (the allocator already indexes every patch), vault (C-O7,
Q9, Q20) and research (S1, S2) agree the cut should read the index across
all patches. They DISAGREE with the hand-off's framing that this cut is what
keeps FX and commodity out: measured, the index itself ranks 22 patches above
forex today, so the cut fix alone does not bring FX or commodity onto the
table (12.2).

### Break test F322-TABLE-CUT-BY-VOLATILITY#1

Claim: the cut orders every patch by the attention index (the focus first, then by index, vol only inside a patch), `index_value` is the patch index, and a `level_moves` freeze no longer crashes the cut (bb3a9cf9).

- attack the check's own claim :: `research/data/R-CL1403/breaktest_integration.py` runs the REAL `allocate_attention` (live `envelope_phase1.json`, read only) into `run_tick` and asserts the saved table against the ledger's own INDEX_VALUE rows, not against the plants' fixed numbers. Survived.
- include files I did not write :: the same script feeds the saved rows to `creation_universe_sync.attention_order` (A5's held file, read only) and asserts creation's queue follows the patch index order. Survived.
- vary the world size :: `research/data/R-CL1403/breaktest_integration.py` runs 40 seeded worlds, 3 to 40 patches, top_k 1 to n/2, top_n 1 to 4n: "OK: 40 worlds ... every claim held".
- try the obvious fix and show it is wrong :: the obvious fixes are a reserved FX/commodity floor and class quotas; `research/R-CL1403-1-index-order-no-floor.md` step 1 (3d239990) shows each admits rows at index 0.059-0.219 over displaced rows at 0.30-0.36, against Q20's "on merit".
- run it where I did not write the tests :: focused with scanners on 5d8a723b, 2,088 collected, 2,088 passed, including `tests/test_prospecting_sentinel_and_emission.py`, `tests/test_futures_screener_and_parallel_tick.py`, `tests/test_look_make_attention_handoff.py` and `tests/test_health_stage_probers.py`.
- reproduce on the unchanged code first :: the six plants in `tests/test_cl1403_table_cut_by_index.py` RED on 1fbc6563 (import refused; HEAD `stage_probers.py`; HEAD `scripts/run_prospecting.py`), section 12.5.
- walk it on the AST, not on a string :: `test_plant_cl1426_the_freeze_branch_skips_with_none_not_a_number` walks `ast.parse` of `scripts/run_prospecting.py` for every `Return` inside `allocator`.
