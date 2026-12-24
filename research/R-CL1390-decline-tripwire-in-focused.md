# R-CL1390 — the builder's focused set never selects the decline tripwire for a module arriving on its surface

Session A7, 2026-12-24, F140-CLOSE-COST / CL-1390 ([GOVERNANCE], logged 2026-12-10 from A6's draft, eng, no
ruling) and CL-1687 ([TESTS], logged by A7 today through the door: the fourth arrival, red at HEAD). Base
74959e90d. Earlier rounds: `research/R-CL1103-1104-estate-census-selection.md` (A12) and
`research/R-CL1103-2-close-culprit-selector.md` (A7) carried CL-1390 beside CL-1103 and left its builder-side
gap open: R-CL1103-2 section 4 says C1 "does not close CL-1390 by itself: the builder's set still misses
`test_decline_staleness`". This note closes that gap alone. It decides nothing of R-CL1103-1 or R-CL1103-2,
which stay with the sitting unbuilt.

## Route (R4)

Claim: `tools/suite_time.py` `focused`, at 74959e90, "if scanners:" — the only branch that could reach
`tests/test_decline_staleness.py` for a changed module under `runtime/`, `execution/` or `data_vendors/`, and
`--scanners` is off by default (the module docstring: "it is off by default, as the ruled set does not name
it").

- Step 1 (own cached data) ANSWERED: measured on this tree, `focused([p], reach=set())` for
  `runtime/account_cash.py`, `execution/cost_registry.py`, `data_vendors/market_data.py` selects the tripwire 0 of
  3 times; with `scanners=True` 1 of 1, at 61 tests against 2 (`research/data/cl1390_plants_on_head.out`, the
  RED plant). The register row's own measurement (A6, e2ac9265) is the same.
- Step 2 (the failing thing's docstring): `test_decline_staleness.py`'s control, "It fails when a module arrives
  in `runtime/` or `execution/` after the scenario declines were last checked against them" — the test reads a
  folder listing, so no import edge (`test_select.direct`) can ever select it.
- Step 5 (the store of what happened): git. Since 2026-11-13, when the focused set became the builder's set, 14
  commits added a module under the watched folders; 9 landed without a same-commit re-read
  (`git log --since=2026-11-13 --diff-filter=A`; every one a direct child, so every one moved the surface):
  e7e17af6, 93347e49, b1cd1006, 6c25a946, 4f1eff47, 20bcb62f, 690b0b60 (mine, F206), a20cfd60, 7d58d6fc. Four of
  them red-ed peers' closes on the record (CL-904, CL-1380, CL-1599, and today CL-1687, red at HEAD 74959e90:
  `drift()` = `added=('runtime/pilot_quantity.py',)`).
- Step 6 (the ledger): CL-904's addendum 1370 learn step said a build adding such a module runs the test
  "whatever the selector returns" — a rule in prose no tool enforces, and the 9 above are its measured miss rate.

Clause (b) does not apply; the claim SURVIVES as a defect.

## Differential (FIX_DRILL step 4)

- G1, the focused set lacks a trigger for a test whose input is a FOLDER LISTING: separated by the plant/twin
  pair. CL-1091 already built exactly this shape for a different walk (`STORE_CENSUS`: a census is added "whenever
  its walk reads a changed path"); the tripwire's walk is `decline_staleness.surface()`.
- G2, scanners should be on by default: rejected. Measured, `--scanners` adds 59 tests for one runtime module
  where the tripwire needs 1; the default-off is the CL-706 ruling's set ("the ruled set does not name it"), and
  turning it on is a ruled-set change (a re-opened ruling, step 14).
- G3, the arriving builder forgets to re-read: true but not a gap a tool can close by exhortation (CL-904's prose
  rule, 9 misses after it). What a tool CAN do is put the red in the builder's own run, before landing.

## Gap (FIX_DRILL step 5, R3)

Missing: any route by which a build that adds, changes or deletes a module on the decline surface sees the
tripwire before landing. Today it lands green on its focused set, the tripwire first fires on another
cluster's close as BAD T with no owner, and every queued close fails on it until someone re-reads the declines.

What the mechanism does that the check does not require: the trigger is the tripwire's OWN walk (`WATCHED`
folders, the same glob), so a fourth watched folder, or a change to the rule, moves the selector with it; a
DELETION selects it too (the tripwire also fires on a removed module, and a deleted path has no file to walk, so
it is matched by folder); and it is a registry (`SURFACE_CENSUS`), so the next folder-listing tripwire is one line.

## Classification (FIX_DRILL step 6)

Harness: the builder's test selector adds one test file for paths on a named surface; plus the decline re-read
CL-1687 owes (VERIFIED_SURFACE gains one module, VERIFIED_ON moves, HARVEST NIL). No money, order, universe,
compliance, amendment, append-only rewrite, external send or new number. Within the delegation interval. The
close's closure set (`select`) and its check T are untouched; `STORE_CENSUS` and its gate
(`scripts/mc_r_cl1091_1_census_trigger.py`) are byte-identical (kept apart deliberately: that gate's `shape_ok`
arm asserts the built set exceeds the census-less set by the F200 census only).

## Pre-mortem (FIX_DRILL step 7)

Assume it failed in a month: (1) a builder runs `select` or a hand-picked set rather than `focused`: the route
is still the close (unchanged); (2) the tripwire gains a nested-folder rule (`rglob`) and `surface_paths` is not
moved with it: `test_the_walk_is_the_tripwire_own_surface` pins `surface_paths(REPO)` to `surface()`, so the two
cannot drift silently; (3) a builder sees the red in focused and re-records VERIFIED_SURFACE without re-reading:
the tripwire's own docstring forbids it and nothing here makes it easier; (4) over-selection: every change to
any of the 180 surface modules now runs 8 tests (1.2 s measured) — accepted, stated.

## Research (FIX_DRILL step 8)

| Source | Grade | Finding |
|---|---|---|
| `tools/suite_time.py` `STORE_CENSUS` and CL-1091's note `research/R-CL1091-focused-store-census.md` | own code / own record | the walk-triggered census shape, built and gated |
| `tests/test_decline_staleness.py`, `decline_staleness.surface` | own code | the tripwire reads a folder listing, not an import |
| A | Gligoric, Eloussi, Marinov, "Practical Regression Test Selection with Dynamic File Dependencies" (Ekstazi), ISSTA 2015 (DOI not checked against Crossref). NOT USED: not read in full | would bear on file-level (not import-level) dependencies as the safe selection unit; nothing here rests on it |

Arguing the other way: G2 (turn scanners on) above, rejected on cost and on the CL-706 ruled set.

**Graded leg: none read in full** (the mechanism is an application of the estate's own CL-1091 shape; no external
claim is leaned on).

**Simulation leg (planted run):** tests/test_cl1390_decline_census_selected.py

## Reconciliation (FIX_DRILL step 9)

Code (focused never selects it) against the vault (CL-1390 OPEN; CL-904's prose rule) and the record (9 misses,
4 close-breaking reds): they agree on what happens. Cause: an unbuilt intent — CL-980 built folder scanners for
the close, CL-706 ruled the builder's set without them, CL-1091 added walk-triggered censuses for store writes
only; nobody registered the one tripwire that reads a folder.

## Measured on this tree (FIX_DRILL step 10)

Measured on this tree at 74959e90 (derived from data: git history and the live selector): pre-build 0 of 3 live
paths and 0 of 9 recorded arrivals select the tripwire; built 3 of 3 and 9 of 9
(`research/data/cl1390_replay_arrivals.out`). Cost of the addition: 8 tests, 1.16 s. CL-1687: `drift()` True at
HEAD on `runtime/pilot_quantity.py`; after the re-read, `tests/test_decline_staleness.py` 8 of 8.

## Contract (FIX_DRILL step 11)

Quiet: `tests/test_decline_staleness.py` red on a peer's close check T for an arrival the arriving build could
have seen. Unmoved: `select` (the closure set), `STORE_CENSUS` hits, `mc_r_cl1091_1`'s verdict, the default
`scanners=False`. By 2027-01-31 (an arrival is roughly weekly: 14 in six weeks).

## Plants (FIX_DRILL step 12)

RED plant: `tests/test_cl1390_decline_census_selected.py::test_plant_an_arriving_runtime_module_is_not_selected_without_the_surface_walk`
(the pre-build verb, `SURFACE_CENSUS` emptied: an arrival under runtime/ is not selected). GREEN twin:
`tests/test_cl1390_decline_census_selected.py::test_twin_an_arriving_runtime_module_selects_the_decline_tripwire`.
On HEAD: 1 passed (the plant), 6 failed (`research/data/cl1390_plants_on_head.out`); after: 7 passed.

## Simulation (FIX_DRILL step 13)

None: no figure, threshold or policy number moves. The replay of the 9 recorded arrivals above is the
measurement leg.

## Break-test before adopting (FIX_DRILL step 14)

Reused holdout, hindsight labels, small N, uncounted trials, cost differences: no figure is fitted; the 9-arrival
replay is a census of every arrival since the ruled date, not a sample, and it was not used to design the rule
(the rule is the tripwire's own walk). Settled ruling re-opened: none — CL-706's set keeps scanners off;
CL-1091's mechanism is applied, its dict and gate untouched. Module duplicated: none — `test_scanners` maps
folders to many scanners (the cost G2 rejects); `SURFACE_CENSUS` reuses `_walker`.

## Triangulation (FIX_DRILL step 15)

**Agreement:** the store (9 of 14 arrivals unread, 4 close-breaking reds), the code (no branch reaches the
tripwire without scanners) and the vault rows (CL-1390, CL-1687) agree. The one disagreement was CL-904's prose
rule against the record of its misses; the selector now carries what the prose asked.
