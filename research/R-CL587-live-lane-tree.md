# R-CL587: four live-lane tests that assumed their tree IS the live tree, and test_a reading a command as a path (CL-819) (built)

Session A7, worktree wt-A7, F118 (CL-587) and F164 (CL-819), 2026-11-17. Build dfdac2f1.

## Route

The claim (register row CL-587, vault `05-build/open-items.md`): *"Four tests in the sealed suite's LIVE lane fail there and pass in the live tree, because each assumes the tree it runs in IS the live tree"*. R4, in order:

1. **Our own cached data.** This step answered it. The sealed live lane at 6ae57594 (`tools/sealed_suite.py --lanes live`, record C:/t/sl587b/sealed_suite.json) gave 180 passed and 5 failed. Four of the failures are CL-587's carried nodes; the fifth is CL-823 below. The messages, verbatim:
   - test_a: `CLAUDE.md names paths that do not exist: /build-method, legend/, py -3.14 tools/where.py <words or a path>, ...`
   - f58: `startswith(...) ('C:\t\sl587b\live\r19700101-6ae5759')` False
   - chaos: `vault unchanged with its ONLY source Documents/AMOS-vault/01-architecture/00-ARCH-06-index.md dead`
   - metamorphic: the write fence refused `open` of `...\data\health\watcher_cadence.jsonl`
2. **The failing tests' own docstrings.** test_a says an absent grant makes a path *"UNVERIFIABLE, not missing"* (open item #49); it was not extended to an export's declared exclusions. `tests/frozen_stores.py` says the freeze *"does not touch writes"*.
3. **Provenance.** The export is `release.export`, and its stamp records `"excluded": ["data", "legend"]` (`adaptive_apex/governance/release.py` `EXCLUDE_TREES`). The emitter reads the vault at `l_emitter.VAULT_ROOT`, the resolver's answer. Its `SECTION_SOURCES` label is a *"DISPLAY label ... nothing opens it"* (`tests/test_vault_path.py` EXEMPT).

**A second cause, found by routing step 1 in the live tree itself.** `AMOS_SUITE_LANE=live` test_a in the live tree at 6ae57594 fails with the five command tokens only: `/build-method`, `py -3.14 tools/where.py <words or a path>`, `python tools/sectiongraph.py ... backlinks <N>`, `tools/claude_md_split.py check` and `tools/suite_time.py select --base <your base> --run`. So this cause is not environmental. The F164 split (243d1fb3, my own build) wrote these commands into CLAUDE.md, and test_a is live-lane only, so the hermetic focused set never ran it. Logged as **CL-819** (F164; door ca3f142f, vault 1889faf8).

## Differential

| Candidate | Evidence that separates it | Verdict |
|---|---|---|
| (a) The export is defective: it should carry `legend/`, a `.git` and the default vault path | the stamp DECLARES the exclusions, release.py says why (legend is dead, data is reached by junction), and CL-244 rules that a release answers for its live tree | rejected: the export is as ruled |
| (b) Each test asks "where am I" of the wrong owner (cwd, `~`, its own folder's git, a display label) | each of the four messages names exactly that owner's answer | **the gap** |
| (c) The live-lane tests should be skipped in an export | skipping would make the live lane, the only lane that reads live content, blind to these four properties | rejected |
| (d) test_a's command misreads are part of CL-587 | they fail in the live tree too, so they are not environment | split off as CL-819 |

## Gap

**What is missing:** these tests have no way to ask which tree, which vault and which exclusions apply to the place they run. In the live lane's export they answer from the process (cwd, `~`, the export's own folder), not from the stamp and the resolvers the code under test uses. One test also *writes* a live store to perturb it, then restores it from a copy.

**What happens today without it:** every promotion's live lane reads four reds that are not code defects, and the carry hides them. In the live tree, the metamorphic test's restore (`open(store, "wb").write(before)`) would erase any row the 5-minute watcher appended during the test. test_a is red in every tree for CL-819's reason, so a real stale path added to CLAUDE.md would sit inside an already-red test.

## Classification

Tests only. No money, venue order, universe or compliance change; no §51 or §46.3 amendment; no append-only rewrite; no external send; no new number in a decision path. Inside the delegation interval.

## Pre-mortem

*Assume this failed in a month.*
- An export starts excluding a tree that CLAUDE.md names live. The stamp's `excluded` would then excuse it as UNVERIFIABLE there. This is bounded: the excuse is read from the stamp and applies only in an export. The live tree has no stamp, so the same path is still checked (twin `test_cl587_twin_without_a_stamp_legend_absent_is_missing`).
- A command adds a path word that is really an argument (a store, say). It is checked as a path, which is the safe direction: a false red, not a false green.
- The emitter gains a second vault source with a different label shape. `_opened_path` maps only labels declared under `SECTION_SOURCES["vault"]` (home/vault-folder/rest); another shape is killed by its label as before, and the chaos drill would show it.
- `frozen_stores.DATA` stops being read at call time. The metamorphic plant (unfrozen, `alive` moves) would still pass while the frozen test silently stopped freezing the estate. Mitigation: the frozen test asserts an EMPTY move list on a write the plant proves is visible.

## Graded sources

| Source | Grade | Finding |
|---|---|---|
| Python `pathlib` docs: `Path.expanduser` reads `HOME`/`USERPROFILE`; a relative `Path.exists` resolves against the process cwd | A (the language's own reference) | why `~/Documents/AMOS-vault` and a bare `legend/` resolved somewhere else in the sealed lane and in a pytest started from another tree |
| git-archive documentation: an archive carries tracked files only, never `.git` | A | the export has no git dir, so `git rev-parse --git-common-dir` from it is not the live tree's answer |
| Meszaros, *xUnit Test Patterns* (2007): "Shared Fixture" and "Fresh Fixture" | B (practitioner book, the author's consulting) | a test that mutates a shared fixture and restores it is the "Interacting Tests" smell; a fresh fixture per test is the remedy. Applied to the metamorphic test |
| The argument the other way: skip environment-sensitive tests outside their home (pytest `skipif` idiom, common practice) | C | rejected: a skip in the only lane that reads live content is silence, not a check (differential row c) |

## Reconciliation

- **Code** (what runs): release.py excludes `data`, `legend` and stamps it; live_tree answers for the stamped live root; the emitter reads `VAULT_ROOT`.
- **Vault** (what was ruled): CL-244 (a release answers for its live tree), F100 (every vault path through the resolver), open item #49 (absent means unverifiable).
- **Research:** a test's fixture must be its own.

The tests disagreed with the code and the vault, and the cause is **an unbuilt intent**. F100 and CL-244 were built in the code, and the four tests were never brought onto them. CL-819 is a **stale document** of a different kind: CLAUDE.md's new form (commands) outran the audit's token model.

## Measured

Measured on this tree and the live stores, read-only:
- Sealed live lane at 6ae57594 (before the fix): 185 collected, 180 passed, 5 failed, fence refusals 6 (two on `watcher_cadence.jsonl`).
- Sealed live lane at dfdac2f1 (after the fix): 186 collected, 185 passed, 1 failed (CL-823, not this build), fence refusals 4, none on `watcher_cadence.jsonl`; all four CL-587 nodes passed.
- Prototype on a copy of the live `watcher_cadence.jsonl` (288 rows): frozen, no key moved; unfrozen, `alive` moved.
- Focused set: 72 collected, 72 passed (`tools/suite_time.py focused`). With `test_suite_lanes`, `test_vault_path`, `test_frozen_stores` and `test_suite_store_guard`: 133 passed.

## Simulation

None owed. No figure, threshold or policy moves; this is a change to tests only.

## Break-test

- **Reused holdout, hindsight labels, small N, uncounted trials, cost differences:** not applicable, no statistic.
- **A settled ruling it re-opens:** none. It applies CL-244 and F100 as ruled. The vault-path census (`test_vault_path`) caught three hand spellings in the first draft, and they were routed through the existing constant and the emitter's own declaration.
- **An existing module it duplicates:** none. It uses `live_root.stamp`, `live_tree.home`, `vault_path.vault_root` (via `EXTERNAL_ROOTS`) and `l_emitter.VAULT_ROOT`, and adds no resolver.

## What the mechanism does that the check does not require (R3)

- test_a checks a command's script and a slash command's skill file, so a renamed tool or skill now reads red. Before CL-819 such a command could never be checked.
- A relative token is no longer resolved against the process cwd, which made the old test pass or fail by where pytest was started.
- The metamorphic test no longer writes a live store at all, which closes a data-loss hazard in the live tree that no lane reported.

**Agreement:** the three legs agree on the gap (tests answering "where am I" from the process instead of the stamp and resolvers) and on the remedy. They disagree only on the legend exclusion. The code calls `legend/` dead and drops it; CLAUDE.md still names it in a standing rule. The reconciliation is that both stand: the rule is true and checkable in the live tree, and unverifiable in an export by the export's own declaration.

## Found on the way

**CL-823** (F128, owner A4; vault c1f55274): `test_cost_coverage` DISJOINT pins 18 registered schedules, and d6118f40 (CL-694) made it 50. Red in the live tree and the sealed live lane; live-lane only, like CL-819.

The lesson for step 23: a live-lane-only test never runs in a hermetic focused set. A change to CLAUDE.md or to the registry owes a sealed live-lane run on its commit. That is drill step 18's focused rule as it applies to live-lane tests, and the step both CL-819 and CL-823 skipped.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Python `pathlib` docs: `Path.expanduser` reads `HOME`/`USERPROFILE`; a relative `Path.exists` resolves against the process cwd (line 50) |
| A | git-archive documentation: an archive carries tracked files only, never `.git` (line 51) |
| B | Meszaros, *xUnit Test Patterns* (2007): "Shared Fixture" and "Fresh Fixture" (line 52) |
