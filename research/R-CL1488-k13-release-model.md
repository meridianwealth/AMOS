# R-CL1488 — the health benchmark's K13 planter under the release model (F20 / CL-1488, session A12, 2026-12-21)

The row: vault `05-build/open-items.md` CL-1488, logged by A5 (F22 / CL-1297, `research/R-CL1297-CL1336-loop-identity.md`
pre-mortem item 4). Base: wt-A12 at ac061e63.

## 1. Route (R4)

The claim, with its file and quote: `adaptive_apex/health/benchmark.py` `plant_k13` *"The logged one (CL-86) is
changed CODE: a file in the loop's own import closure, written after the loop started"*; it edits that file under
the estate COPY's root, while every start record the copy carries names a release folder outside the copy.

1. Our own cached data: `artifacts/health_benchmark/history.jsonl` (28 rows) carries K13 only on 2026-10-02 (caught
   0 of 2 four times, 2 of 2 once), before the first adoption (2026-10-19, `data/governance/releases.json`). Answers
   that K13 has not been scored under the release model; does not answer why.
2. The planter's own docstring: planter v2, 2026-10-02, describes the TREE-mode fault (CL-86). Silent on releases.
3. Provenance and scope: v2 was written when loops ran the tree; its scope ended at the first adoption. Clause (c):
   the planter's silence about releases places no bound on whether its plant is still an instance.
4. Who consumes the value: `adaptive_apex/health/daemon_code.py` `daemon_code_receipt` (since CL-1297) compares a
   record naming another root with THAT root's own fingerprint (`foreign_fingerprints`), so a copy-tree edit is
   correctly not seen. The step answers: the plant is not an instance, so the defect claim SURVIVES.
5. The store that records what happened: every live start record under `data/daemon` names root
   `C:\dev\AdaptiveApex\releases\r20261207-0ba5bb7` (15 of 15); `releases.json` carries an absolute `releases_dir`,
   so a copy resolves the same current release folder as the live tree.
6. The ledger: addendum 1808 (CL-1297 built) names CL-1488 as its residual. No disposition exists for CL-1488.

Stopped at step 4: the consumer shows the plant is no longer the fault. Defect confirmed.

A SECOND defect in the same locus, found on the route (step 4, same consumer): `_rebase_daemon_fingerprints`
(called by `plant` for every non-K13 class that writes a `.py`) overwrites EVERY start record's `source_fp` with the
copy's tree fingerprint, including records naming a release root. Quote: *"rec['source_fp'] =
dm._source_fingerprint(name)"*. Since CL-1297 the checker compares that with the release's own fingerprint, so every
loop would read *"a frozen release folder changed on disk"* after such a plant: a planting artefact the control run
does not carry. Measured 2026-12-21 on this tree: `_source_fingerprint('alerts')` from wt-A12 = 00b4aaf1a179e9cf,
the live record's = 3d450bc9e4286ea5; `tester` 02bba4dfb533ec3c vs 4ca342fe6bb562bf. Built here, same mechanism
(a planter's view of a copy that predates the release model); not logged separately.

## 2. Differential

- **G1 (taken): the planter is stale against the fault's present shape.** Under the release model a loop on old code
  is a process of a SUPERSEDED release that outlived its RESTART_RELEASE: the start record names the current release
  while the old process keeps writing (CL-1238 notifier, CL-1281 fourteen interleaved stores, CL-1354 the survivor
  invisible to the ghost sweep). The plant should be that trace.
- **G2: the copy is wrong — re-root the copy's start records onto the copy's tree** so the tree-mode plant is an
  instance again. Rejected: it fabricates a world the estate is not in (no loop runs a working tree since 2026-10-19)
  and would score the checker on a shape no longer logged. Evidence separating G1/G2: the logged K13 rows since
  2026-10-19 are all release-model survivors (CL-1238, CL-1270, CL-1281, CL-1336, CL-1354; FAULT_CLASS).
- **G3: plant the RECORD shape** (a start record naming a superseded release while current is newer), which
  HC.daemon_code's current-release branch (CL-1297) catches. Rejected as the primary plant: no logged K13 instance
  has that shape (in CL-1238/1281/1354 the record names the NEW release), so planting it would score the checker on
  the shape it was built for, not on the next one the log names (R3: build the gap, not the check).

## 3. Gap (R3)

Missing: a K13 planter that plants the release-model fault. Today, in any copy naming a current release, the
planter appends a byte to a copy-tree file nothing runs; HC.daemon_code correctly ignores it, the twin is the same,
and K13's figure carries no information (it has not been scored since 2026-10-02). Also missing: a fingerprint
re-base that respects a record's own root; today every non-K13 `.py` plant would make HC.daemon_code fire on all
loops in the copy.

What the mechanism does that the check does not require: it reads the copy's OWN release state (current,
previous, history) through the one reader (`live_root.release_state`), keeps the tree-mode plant where no release is
current, refuses (NOT PLANTED) where no superseded release is on record rather than inventing one, and keeps the
logged stores off-limits so the measurement is the NEXT instance, not hindsight.

## 4. Classification

Health benchmark planter and its copy hygiene: none of money, a venue order, the universe or compliance, a §51 /
§46.3 amendment, an append-only rewrite, an external send. One new number, `K13_SURVIVOR_ROWS = 2`, sits in a test
harness, not a decision path; chosen a priori from CL-1281's measured run (two b88fad4 rows between 9af1181 rows).
Health-checker upgrades need no ruling (Hussain, 2026-10-05). Not a kept kind; built, not parked.

## 5. Pre-mortem

Assume this failed in a month:

1. K13 now reads MISSED every run and someone "fixes" the planter to be caught. That is the finding, not a defect:
   no checker reads the per-row release stamp (CL-1281 says so). Recorded in section 11 so a MISS is read right.
2. A copy has no store whose newest row carries the current release: PlantUnavailable, reported NOT PLANTED, never
   a miss. Measured: 7 candidates on the live tree today.
3. The copy's `previous` is not the release the current one replaced (the live state reads previous
   r20261118-9af1181 after a rollback history). Any superseded release is an instance of the fault; the plant
   names the one the record names.
4. A copy made from a session worktree whose stamp differs: `release_state` reads the copy's own
   `data/governance/releases.json`, which `make_estate_copy` takes from the live stores (CL-993).
5. The re-base skip misses a record whose `root` is the copy under another spelling: compared by
   `normcase(realpath())` on both sides, as `daemon_code._norm` does.

## 6. Measurement on our stores

Measured on this tree, 2026-12-21, read-only:
- `artifacts/health_benchmark/history.jsonl`: K13 rows only on 2026-10-02 (derived from data).
- live `data/daemon/*.pid.json`: 15 of 15 name root `releases\r20261207-0ba5bb7`.
- live `data/governance/releases.json`: current r20261207-0ba5bb7, previous r20261118-9af1181, `releases_dir`
  absolute.
- stores whose recent rows carry a string `release` stamp: 22 under live `data/` (scratchpad `stamped_stores.py`);
  after the eleven logged stores are excluded, 7 are candidates whose newest row is stamped with the current release
  (ibkr_session, shared_watch ledger index, register-open-items index, kraken_kappa_summaries, bar_ticks,
  cross_asset_regime_calls, runs).
- fingerprints: wt-A12 tree vs live record differ for alerts and tester (section 1).

## 7. Sources, graded (A/B/C/E scale, addendum 411)

| Grade | Source | What it says | Use here |
|---|---|---|---|
| A | Andrews, Briand & Labiche, "Is mutation an appropriate tool for testing experiments?", ICSE 2005 | detection rates on generated mutants track those on real faults when the mutants resemble them | an injected fault is evidence only as far as it is coupled to the real faults' shape |
| A | Just, Jalali, Inozemtseva, Ernst, Holmes & Fraser, "Are mutants a valid substitute for real faults in software testing?", FSE 2014 | mutant detection correlates with real-fault detection; some real faults are coupled to no mutant | plant the shape the log holds now; a shape no logged fault has (G3) does not stand in for one |
| A | Papadakis, Shin, Yoo & Bae, "Are mutation scores correlated with real fault detection?", ICSE 2018 (argues the other way) | once suite size is controlled, the correlation is weak | a benchmark score is weak evidence even for a faithful plant; the per-class, per-question, twin-judged design (addendum 505) is what keeps it honest, and this build does not lean on the figure |
| A | Gopinath, Jensen & Groce, "Mutations: how close are they to real faults?", ISSRE 2014 (argues the other way) | common mutation operators differ in shape from real fixes | the planter is re-derived from the logged instances, not from a generic operator |

Decided on A: the plant must take the shape of the logged instances (G1), and its catch rate is read per class, not
as proof of the checker.

## 8. Reconciliation

- Code (what runs): planter v2 plants tree-mode; the checker since CL-1297 reads each record's own root.
- Vault (what was ruled / logged): K13's logged instances since 2026-10-19 are release-model survivors; CL-1488 open.
- Research: a plant must resemble the faults it stands for.
Disagreement: code vs vault. Why: an unbuilt intent — the planter was never revisited when the release model
landed (2026-10-19), and CL-1297's fix to the consumer is what made the staleness visible.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1488_k13_release_model.py

The planted runs are the plants: `tests/test_cl1488_k13_release_model.py`, 30 nodes over a release-mode copy, a
tree-mode copy and the re-base. On HEAD ac061e63: 28 failed, 2 passed (the two twins: tree-mode plant and the
re-base of a tree-rooted record), saved to the scratchpad `cl1488_red_on_head.txt`. On the build: 30 passed. Seeds
1-24 for the logged-store exclusion (fixed seeds; the planter is seeded by `plant`'s `random.Random(f"{klass}:{seed}")`).
No figure or threshold in a decision path moves, so no `scripts/mc_` gate is owed. Scenario coverage against the
research: the survivor shape covers CL-1238 (a second writer of one store), CL-1281 (rows of two releases
interleaved), CL-1354 (the record names the new release); the tree-mode shape (CL-86) still plants in a copy with no
current release.

## 10. Break-test (the seven items)

- Reused holdout: none; no data is fitted.
- Hindsight labels: the eleven stores the logged instances name are excluded (`LOGGED["K13"]`, whole paths), pinned
  by a test over 24 seeds.
- Small N per cell: K13 plants one instance per seed, as every class; the figure is per class and says so.
- Uncounted trials: none; one design built.
- Cost differences: none.
- A settled ruling it re-opens: none found; R-12 (AMBER only) and addendum 505 (per-question discrimination) stand.
- An existing module it duplicates: none; the release state is read through `live_root.release_state`, the one reader.
Nothing broke; nothing dropped.

## 11. Triangulation

**Agreement:** code, vault and research agree that the K13 plant must be a release-model survivor under the release
model and that the copy-tree edit is not an instance; the disagreement was code against vault (an unbuilt intent),
closed by this build. Expected consequence, stated in advance: the survivor plant is likely MISSED, because no
checker reads the per-row `release` stamp (CL-1281, CL-1354). A K13 miss after this build is a true measurement of
that gap, not a planter defect; it is not to be "fixed" by changing the plant to the record shape (G3).

## 12. Built (session A12, 2026-12-21, base ac061e63)

`adaptive_apex/health/benchmark.py`: `plant_k13` reads the copy's release state and, where a release is current,
plants `_plant_k13_survivor` (two rows stamped with the superseded release appended to a non-logged store whose
newest row carries the current release; the twin the same rows stamped current; start records and release folders
untouched; NOT PLANTED when no superseded release is on record); the tree-mode plant stands otherwise.
`LOGGED["K13"]` gains the eleven logged stores. `_rebase_daemon_fingerprints` re-bases only a record whose root is
the copy (or absent). Tests: `tests/test_cl1488_k13_release_model.py` 30/30; `tests/test_health_benchmark.py`
128/128, unchanged file.

Corrected before landing (same session, 2026-12-21): the first focused run (572 collected, 570 passed) failed
two loop-census tests on this build's own lines, OWN: `test_f98_store_writes::test_no_standing_loop_rewrites_a_store_in_place`
(the survivor append wrote with `path.write_bytes`) and
`test_cl544_nul_tail_readers::test_no_standing_loop_reads_a_row_store_unguarded` (the tail parse did not loop over
`jsonl_rows.lines`). Fixed by writing through the copy's one declared plant writer `_write_keeping_time` and parsing
through `jsonl_rows.lines`; both pass, no census declaration added. That run also overlapped a working-copy swap
during the sync, so it is not counted; the focused set was re-run on the synced tree (073e9222 plus door lines
f48f6200). Drill step skipped: step 18's focused set was started before the loop-census tests had been read for a
new reader and writer in a standing loop's reach.
