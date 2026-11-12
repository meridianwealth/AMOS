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
