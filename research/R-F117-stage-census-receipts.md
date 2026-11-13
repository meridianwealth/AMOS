# R-F117 — the loop-learning stage census: an excluded live store, and a name read as a read

Cluster F117-STAGE-CENSUS-RECEIPTS (CL-414, CL-419; CL-418 already folded onto
`CR-LIVE-STORES`). Session A2, worktree wt-A2, 2026-11-12.

**Scope of this note: stations 1 to 3 only** (re-verify, cluster, rank). The
hand reads "RESEARCH ONLY to station 3 (held by the build order, not by a
ruling)": F21-GOVERNANCE-TOOLING is ALONE and building under A5, a wave to
itself. Stations 4 to 7 (rulings, graded research, break test, fold) follow
when the hold lifts. Nothing here is a build and no claim was taken
(`tools/fold_claim.py`: research claims nothing).

The measurement is `scripts/measure_f117_stage_census.py`: it reads the LIVE
tree through `live_root` with this tree's code, prints one JSON document and
writes nothing. Every figure below is from its run at 2026-11-12 17:10 UTC on
the live tree, code at 48659099.

## Station 1 — re-verify

### CL-414 — RESTATED, and larger

The row: the census excludes the receipts folder as "not a ledger any loop
fills", so `H32.tester.stage3_filling` cannot see the tester stop filling its
receipt chain.

**What is still true (LIVE):** `EXCLUDED_DATA_DIRS` in
`adaptive_apex/health/loop_stages.py` holds "receipts" beside "cache",
"markets" and "backtests", with the comment "caches, fixtures or the
checker's own — not ledgers any loop fills". As it runs, the chain is in no
loop's census at all (`chain_as_runs` is empty). R4 clause (a) still holds:
`adaptive_apex/governance/live_stores.py` classes `data/receipts/chain.jsonl`
D, a live store appended by three writers, and the census classes its folder
as not a ledger. The chain is live: 32,350 bytes, last written 2026-11-12 12:01.

**What the row's implied remedy would NOT do.** The cluster note reads
"Removing receipts from EXCLUDED_DATA_DIRS moves H32 stage-3 grading for the
tester and executor". Measured: with "receipts" removed, the chain lands in
the tester's **shared** bucket (owner none, named by
`adaptive_apex/reporting/l_emitter.py` and `adaptive_apex/reporting/receipts.py`),
not in its **own** bucket — and stage 3 grades own stores only. Two further
reasons the removal alone grades nothing:

1. **Ownership is a folder convention** (`LOOPS[...]["owns"]`, one data
   directory per loop) and `data/receipts` belongs to no loop. The chain is a
   MULTI-WRITER store — the tester's backfill (`scripts/receipt_events.py`,
   in the tester's closure), the executor daemon
   (`adaptive_apex/runtime/command_executor.py`), and the kill drill
   (`scripts/run_kill_drill.py`) — and the census has no notion of a store
   several loops fill.
2. **The executor is not a census loop.** `LOOPS` in `loop_stages.py` holds
   creation, tester and fabric; the executor is a standing loop in
   `scripts/daemon_manager.py` but no closure the census builds contains
   `command_executor.py`. "The executor fills the chain" is outside the
   census by construction, not by the exclusion.

**What the row did not name (R4 step 4, who consumes the value).** Three
other nightly questions import the same constant:
`adaptive_apex/health/store_liveness.py` (`HC.store_liveness`, store
freshness), `adaptive_apex/health/row_integrity.py` and
`adaptive_apex/health/store_invariants.py`. So the chain is also outside
store freshness: a chain whose writers all stop is seen by no question.
The one alert on the chain, `adaptive_apex/alerts/rules.py`'s
`receipt_chain` (CL-405), pages when an append would be REFUSED, never when
none is attempted. Removing "receipts" from the constant moves four
questions, not one.

**Restated:** the census has no way to place a live, multi-writer store that
sits in a fixture folder; the exclusion hides it from four nightly questions,
and lifting the exclusion alone still grades it under none of the census's
stages. `live_stores.py` already solved the walk half for its own census
under CL-404 (`_fixture_dirs_with_live_stores`: a fixture folder holding a
live store is walked) — an existing mechanism the fold must reuse, not copy.

### CL-419 — LIVE (latent, unchanged)

The row: `derive` counts a module that only NAMES a loop's stores (a
classification table) as a module that READS them.

**Unchanged at 48659099:** `derive` still credits a store to a loop's
`reads_learning` when any non-observer module in its closure spells the
store's path (`stores_named_by` over `path_literals`); nothing asks whether
the store is opened. No governance table is in any loop's closure today
(`in_loop_closures` empty for `live_stores.py`), so it is latent — exactly as
the row says ("the next such import reproduces it").

**Reproduced, sized:** `adaptive_apex/governance/live_stores.py` names 46
loop-owned stores (creation 14, tester 15, fabric 17), and is the only
governance module naming any. Planted into every loop's closure, it raises
the learning reads per loop pair as follows, with no read behind any of the
added ones:

| loop <- other | as it runs | table imported |
|---|---|---|
| creation <- tester | 10 | 20 |
| creation <- fabric | 7 | 17 |
| tester <- creation | 8 | 18 |
| tester <- fabric | 3 | 17 |
| fabric <- creation | 11 | 19 |
| fabric <- tester | 8 | 20 |

Stage 5 reads GREEN for a loop once it has a learning read with rows from
EACH other loop, so today the colour would not move — every pair already
reads at least 3. The
harm is MASKING: a loop that loses every real cross-read keeps reading GREEN
while a table is in its closure. CL-418 was that event in the other
direction (an import removed an observer read).

**Not yet measured, owed at station 5:** how many of the reads as they run
today are themselves names rather than reads. A first pass flagged 24 pairs
whose only spelling is a module-level constant, but a module-level path
constant is also how genuine readers name a store, so that pass separates
nothing and is not reported as a figure.

## Station 2 — cluster

One cluster, kept. Both rows sit in one function, `loop_stages.derive`, and
both are its mapping from a loop's code to the stores it fills or reads:
CL-414 the store side (which stores exist and who owns them), CL-419 the
read side (what counts as reading one). Split, they would be two clusters
holding the same function.

**The exclusive-files list is short.** It names `loop_stages.py` alone. A fold
that edits `EXCLUDED_DATA_DIRS` moves `store_liveness.py`, `row_integrity.py`
and `store_invariants.py` too; a fold that leaves the constant and adds an
ownership declaration beside it does not. Which one is a station-5 decision;
the claim at build start must cover whichever it is.

## Station 3 — rank

- **Constraint:** neither row is on the money path or blocks the first
  live-ready strategy.
- **Frees:** no register row names either fault as a blocker
  (`tools/register_order.py --freed` returns nothing for them).
- **Detection:** both are blind spots of the health estate itself. CL-414: a
  stopped chain is outside stage 3, store freshness and the chain alert
  alike. CL-419: a false stage-5 GREEN is seen by no other question.
- **Tier, a priori:** the stated rule makes "undetectable by the health
  estate" tier 2. The map carries this cluster at tier 3. **Recommended:
  re-tier to 2**, with the detection finding above as the basis. Proposed to
  amos-assistant rather than written into the map, because the map's tier
  orders the dispatcher's hands.

## Owed at stations 4 to 7

4. Rulings: neither row reads YES in Needs-a-ruling; none expected.
5. Research: graded, two legs. Leg 1 includes the names-versus-reads
   measurement above. Leg 2: static reference-versus-use (a name in a
   container literal against a name reaching an open or a path join), with
   a source arguing that static analysis cannot settle a read. Design
   choices: reuse `live_stores` for the walk; ownership of a multi-writer
   store; whether the executor becomes a census loop.
6. Break test: `scripts/mc_f117_stage_census.py`, a plant per row (a live
   store in a fixture folder that stops filling; a table import into a closure
   that has lost its real reads), each with a healthy twin.
7. Fold: the four consumers measured before and after on the live ledgers.

## 5. Dated addition, 2026-11-13 — stations 4 to 6 and the build (amos-assistant: F21 landed, hold lifted)

**Station 4.** Neither row reads YES in Needs-a-ruling; no ruling asked.

**Station 5, the design, measured before choosing.**

- *CL-414: the exclusion is ONE reading of "not a store", consumed by four
  questions.* The tempting rule, "a file that leaves git is a live store, so
  census it", is REFUTED by measurement: under the excluded folders it admits
  3,552 vintage ledgers in `cache` (class E) and 16 pid files in `daemon`
  (class R). The rule built is CL-404's own: a file in one of
  `live_stores.FIXTURE_DIRS` that `live_stores.leaves_git` says is live. On
  the live tree that is exactly one file, `data/receipts/chain.jsonl`. It
  lives as two functions beside the constant, `census_walks(folder)` and
  `census_excludes(rel)`, and all four consumers take them.
- *What the build does NOT do, stated:* the chain lands in the tester's
  SHARED bucket, and stage 3 grades OWN stores, so `H32.tester.stage3_filling`
  still does not grade it per loop. A store several loops fill cannot be
  attributed to one loop by a store-level census. The chain's 57 rows are
  event-gated (lessons, fills, two executor runs, one drill), so stage 3's
  history rule would read it as correctly quiet anyway. What the build adds
  is the chain in store freshness (`HC.store_liveness`), row integrity and
  store invariants, which is where "every writer stopped" and "a row is torn"
  are seen.
- *CL-419: naming versus reading.* A static "a path inside a collection
  literal is a name" rule is not sound, because genuine readers iterate tuples
  of paths. Measured: every module in today's three closures that names
  stores of several loops is a genuine reader (the loop scripts,
  `boundary_learning`, `g3_resolution`, `forward_edge_check`), and none of the
  11 governance modules in the closures names a loop store. The rule built:
  `NOT_LEARNING_PREFIXES`, the observer layers plus `adaptive_apex/governance/`,
  whose modules name stores to govern them. Their names are listed under
  `reads_observer`, never dropped. **Limit:** a classification table outside
  these layers still reads as a read.

**Station 6, plant first.** `tests/test_f117_stage_census.py`: two plants RED
on HEAD (the chain outside all four censuses; a governance table counted as
a learning read), two twins and a premise GREEN. After the fix: 5 of 5.

**Measured on the live tree, before and after.** `discover_stores` gains
`data/receipts/chain.jsonl` and loses nothing. `store_liveness`,
`row_integrity` and `store_invariants` each gain exactly that one file.
Today's learning reads are unchanged (no governance module in any closure
names a loop store). The four functions together take 0.05 s.

**Closure set** (`tools/suite_time.py select` over the four modules, 45
files):
- Before: 524 collected, 521 passed, 3 failed: the two plants, and
  `test_cl134_salted_hash_seeds`, which names `scripts/mc_f21_ninth_fold.py:84`
  (F21's, not this build's).
- After: 524 collected, 522 passed, 2 failed: the same cl134 red, and
  `test_health_nightly_smoke`, which timed out. Rerun alone it timed out
  again after 866 s, against its 840 s limit. The changed functions cost
  0.05 s, and the machine was at 62% CPU with 211 Python processes. Read as
  load (ENV), not this build; the close's bisection will say.

**Break test (addendum 411's seven).** Reused holdout, hindsight labels,
small N, uncounted trials and cost differences do not apply. No settled ruling
is re-opened: CL-404's classification is consumed, not changed. No module is
duplicated: the live-store rule is `live_stores`', read through its own
functions.
