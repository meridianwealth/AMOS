# R-CL936 — `runtime/attribution.py` has never imported, and nothing in the estate reads whether a package module imports at all (F255)

Session A8, worktree wt-A8, 2026-11-20. Researched at d8509846. Cluster F255-RUNTIME-ATTRIBUTION-DEAD-IMPORT
(dispatched from batch B-9, Hussain 2026-11-20: "2. update it because we've got 25 clusters opened up now").
Fault logged through the door by A5 (F21 / CL-907) as CL-936; door lines renumbered to F255 at 28f48035.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/runtime/attribution.py` line 6:
*"from adaptive_apex.runtime.trade_lifecycle import OpenPosition"*; `adaptive_apex/runtime/trade_lifecycle.py`
defines only `ExitDecision` and `TradeLifecycleManager`. Any import raises
`ImportError: cannot import name 'OpenPosition' from 'adaptive_apex.runtime.trade_lifecycle'`.

1. Our own cached data: A5's measurement (research/R-CL865-CL907-route-targets.md, "Measured on our stores")
   lists it among six export import failures, *"A real HEAD break ... unchanged since the initial commit"*.
2. The failing thing's own docstring: the module has none. `trade_lifecycle.TradeLifecycleManager`'s
   docstring says it *"Does not own: fill simulation, portfolio accounting, persistence"*: no position class.
3. Provenance and scope: `git show 49b3b1c1:adaptive_apex/runtime/trade_lifecycle.py` has no `OpenPosition`,
   no `build_open_position_from_intent`, no `should_exit`. The module was written against a lifecycle API that
   never entered the repository (the initial commit already carried the shipped one).
4. Who consumes the value: nothing under `adaptive_apex/`, `scripts/`, `tools/` or `tests/`. **The row's
   grep missed the repository root:** `throwaway_phase_eight.py` imports `build_trade_attribution`, and its
   own first import (`trade_lifecycle.build_open_position_from_intent`) fails the same way. It is the only
   one of the thirteen root `throwaway_*.py` files whose `adaptive_apex` imports do not resolve (measured
   below). `scenarios/decline_staleness.py` lists the file in `VERIFIED_SURFACE` (a filename fingerprint,
   not a consumer).
5. The store that records what happened: the realised-trade record the module was meant to produce
   already exists and is written: `runtime/paper_bot.py` lines 272-291 build `realized_trade_payload`
   (entry and exit price and time, quantity, `model_name`, `expected_net_edge_bps`,
   `expected_edge_to_cost`, `realistic_net_edge_bps`, `exit_reason`, and `realized` from
   `paper_portfolio.on_sell_fill`, which carries `realized_pnl_quote` and `realized_pnl_bps` by FIFO lot)
   and hand it to `trade_recorder.record_realized_trade`.

**Answered at step 5. The defect claim SURVIVES** (a module that cannot import is broken, R4 (b): nothing
explains it), and step 5 changes what it is: the module is a dead DUPLICATE of a delivered capability, not
an unbuilt one.

## Check what exists (S3)

`tools/capability_inventory.py --check attribution` (2026-11-20): 43 modules touch the word, none a
per-trade expected-against-realised record except the paper path above; `--check "trade attribution"`: no
match. Import checks that exist: `governance/landed_imports.py` (CL-533, CL-764, CL-907), run by the commit
route on the LANDED modules and their import-time reverse importers only (`targets`), printing a HEAD failure
as *"inherited (fails at HEAD too, not refused)"*; `tests/test_import_closure.py` walks import EDGES and
imports nothing; `health/checkers/architecture.py` catches `ImportError` around its own optional imports. **No
check imports every package module.** Newest-mtime Glob of `tests/test_*import*` on this tree: only
`test_import_closure.py`.

## Own measurement (drill step 10) — measured on this tree, d8509846

A full census through `landed_imports.run_importer` (its isolated interpreter, batches of 120 because one
command line of 1,685 paths exceeds Windows' limit, WinError 206), every module `landed_imports.is_library`
accepts:

| | count | failing at import |
|---|---|---|
| `adaptive_apex/` | 833 | 4 |
| `scripts/` (guarded) | 725 | 1 |
| `tools/` (guarded) | 127 | 0 |
| all | 1,685, 112.8 s | 5 |

The five: `runtime/attribution.py` (this row); `research/design_sims/{archsim,checker_v6_ext,testsim2}.py`,
`UnicodeEncodeError` (they print `−`, `→` at import into a cp1252 pipe; CL-907's note names them as residue,
*"Not changed here"*); `scripts/mc_cl65_sesoi_v2.py`, `FileNotFoundError` on the untracked
`data/cache/GBPUSD_FOREX_daily.csv` (CL-907's own case, now printed *"not measured"*).

Cost, measured: the `research/design_sims/` modules RUN their simulations at import; two batches of ten of
them took 43.5 s and 19.4 s. Every other batch of 120 took about 1 s. So a census of `adaptive_apex/`
without `design_sims/` costs a few seconds; with it, over a minute.

Root throwaways, each file's `adaptive_apex` from-imports resolved by name (2026-11-20): twelve resolve;
`throwaway_phase_eight.py` does not (`build_open_position_from_intent` absent, `runtime.attribution`
ImportError).

## Differential (drill step 4)

- **D1, an unbuilt seam (S5): the attribution record should be built by giving `trade_lifecycle` the
  `OpenPosition` it names.** Against: the module does not declare itself a placeholder; the record it would
  make is written today by `paper_bot` with the same fields (its `trade_score` aside, which the shipped
  record carries as `expected_edge_to_cost`, and its `realized_return_bps` computed from one entry price
  where `paper_portfolio` computes FIFO by lot). Building it would make a SECOND writer of the realised-trade
  record. **Rejected** (break-test item 7: a module it duplicates).
- **D2, repoint the import to `open_positions.OpenPaperPosition`.** Against: that class has no `state`,
  `exit_price`, `exit_time`, `exit_reason`, `qty` or `trade_score`; the repair would be a rewrite into D1.
  **Rejected.**
- **D3, nothing reads whether a package module imports.** For: the only import reader runs on what a
  landing touches, and prints a HEAD failure as inherited, unowned; the module sat broken for the estate's
  whole life and was found by accident (A5 measuring CL-907). **Holds.**

The gap is D3, and the instance is retired, not repaired.

## Gap (R3)

**Missing:** a standing reading that every module of the `adaptive_apex` package imports. **Today, in its
absence:** a package module no landing touches can be broken at HEAD indefinitely; the commit route prints
it as *inherited* on the landings whose reverse importers reach it and says nothing otherwise, so the
inventory (S3) reports a capability that cannot run, and a session building on it is misled.

**What the mechanism does that the check does not require.** The check (this row) needs only
`attribution.py` gone or importable. The mechanism (a) imports every package module in the commit route's
own isolated interpreter, so the NEXT dead module is named the first night or suite run after it breaks,
whoever broke it; (b) names each failure with its exception, so a module that fails for an environment
reason (an untracked store, a pipe's code page) is told apart from a missing name; (c) declares its one
scope exclusion (`research/design_sims/`, simulations that run at import) by path and reason, in code, so
the limit is read where the census is.

## Classification (drill step 6)

Not a HALT class. It removes two files that have never run (no money, venue, universe or compliance; no
amendment; no append-only record; no external send; no new number in a decision path) and adds a test-side
census. `decline_staleness.VERIFIED_SURFACE` loses one filename: a DEPARTURE, re-read below as its own
docstring requires.

## Pre-mortem (drill step 7)

Assume this failed in a month:
1. The census reds on a peer's uncommitted broken module in the live tree and blocks unrelated landings.
   That is a real break in the tree the suite reads; the same is true of every test. Named, not mitigated.
2. A new package module RUNS work at import (as `design_sims/` does) and the census gets slow. Mitigation:
   the test records its own duration ceiling in its docstring; a slow arrival is visible in
   `tools/suite_time.py`'s durations.
3. A module imports only on one platform or with an optional package absent, and the census reds in a
   sealed run. That is the census working (the release environment is pinned, `governance/environment.py`).
4. Someone wanted `attribution.py` back. It is one `git show 49b3b1c1:` away, and its function is the
   paper realised-trade record.
5. The design_sims exclusion hides a new dead module there. Stated as a limit; `test_design_sim_stations.py`
   and `test_cl134_salted_hash_seeds.py` import the ones the estate reads.

## Research, graded (drill step 8)

Research leg run 2026-11-20 (research-leg agent, external sources only). Depth is stated per row; a row
read only as an abstract or second-hand carries no verbatim quote of its own and decides nothing.

| Grade | Source | Depth | Finding | Bearing |
|---|---|---|---|---|
| A | (caveat: the authors' own four experiments, students; no independent replication found) Romano, Vendome, Scanniello & Poshyvanyk (2020), "A Multi-Study Investigation into Dead Code", *IEEE TSE* 46(1):71-99, doi 10.1109/TSE.2018.2842781 | abstract only, SECOND-HAND wording | dead code harms comprehension and maintenance; developers keep it and manage it poorly | (1) shapes only: its dead code still RUNS; ours cannot import. Decides nothing |
| A | (**argues the other way**, SECOND-HAND here and unreplicated, so it decides nothing; peer-reviewed, the PDF hosted by CQSE, which sells Teamscale) Haas, Niedermayr, Roehm & Apel (2020), "Is Static Analysis Able to Identify Unnecessary Source Code?", *ACM TOSEM* 29(1):6 | abstract and a search summary only | developers confirmed about a third of flagged code as unnecessary | a heuristic's flag is not proof of death. Our case is not a flag: the module raises on import, measured |
| B | (sells nothing) pytest's own suite, `testing/test_meta.py` (github.com/pytest-dev/pytest) | full file | *"Test importing of all internal packages and modules."*; each module imported by `subprocess.check_call((sys.executable, "-W", "error", "-c", f"__import__({module!r})"))`, marked `slow`; no exception list | the census is established practice; import in an isolated interpreter, never the suite's own |
| B | (sells nothing) pyca/cryptography, `tests/test_meta.py` | full file | `def test_no_circular_imports(module):` ... `subprocess.check_call(argv, env=env)` over every module; no exception list | a second independent project, same pattern |
| B | (sells nothing; **argues the other way**) CPython `Lib/test/test___all__.py` | code read | *"# Silent fail here seems the best route since some modules"* may be unavailable in some environments; failures printed only when verbose | import success can depend on the environment. Scope: the stdlib's optional C extensions; ours is a pinned first-party package (`governance/environment.py`) |
| B | (sells nothing; **argues the other way** on cost) Stinner, bpo-40275 (2020) and python-dev 2021-03-22; Storchaka msg366815 | primary, fragments | *"some modules have "side effects" on import."*; *"The goal is to reduce the number of imported modules unneeded for the particular test."* | importing everything in the TEST process changes its state; the census imports in `run_importer`'s separate `-I` interpreter, never in pytest's |
| B | (sells nothing) pdoc `test/test_smoke.py` | primary, partial | *"It mocks some common side effects that may happen upon module import."*; skips *"test: runs too slow"* | the failure modes we measured (printing at import, slowness) are common, and exclusions accrue: ours is one, by path and reason |
| B | (stdlib spec) Python docs, `pkgutil.walk_packages` | primary | *"If no onerror function is supplied, ImportErrors are caught and ignored"* | a census built on it can miss the defect it exists for: ours enumerates FILES (`landed_imports._library_texts`) |
| B | (tool spec) Vulture README; pylint E0611 docs | primary | *"static code analyzers like Vulture are likely to miss some dead code."*; E0611 *"Used when a name cannot be found in a module."* | "nothing imports it" by grep is not proof (it missed the root throwaway here); a static check would name E0611 without importing, but not a module failing at run of its import |
| E | (none found) the cost of a package import census on our tree | — | — | measured on our tree above (Own measurement), not a figure in a decision path |

Decide on what is solid: the census pattern is B, replicated across independent projects, and our own
measurement is D. The opposing rows set the design: an isolated interpreter (side effects), files not
`walk_packages` (silent swallow), and an exclusion that is declared, narrow and reasoned rather than a list
that grows. No source argues for keeping a module that cannot import (searched; blog-grade only, not used).

## Reconciliation (drill step 9)

- **Code:** the module cannot import, nothing imports it, the paper path writes the record it describes.
- **Vault / ledger:** no ARCH-06 or vault section names `runtime/attribution`; CL-907's addendum names it
  as a real HEAD break and logs it. Trade attribution is required in the sense the paper record serves
  (expected against realised edge per trade, ARCH-06's forward evidence), never through this module.
- **Research:** see the table.

**Where they disagree, and why:** a stale document inside the code. `attribution.py` and
`throwaway_phase_eight.py` are the phase-8 scaffold of a lifecycle API that was replaced before the initial
commit; the shipped lifecycle and the paper record superseded them and nobody removed them, because nothing
ran them.

## Simulation leg (drill step 13)

**Simulation leg (planted run):** `tests/test_cl936_package_imports.py`. No figure, threshold or policy
moves; the mechanism is pinned by RED plants (a planted package module importing a missing name, one
raising at import) and GREEN twins (the same modules healthy), plus the real census.

## Break-test (drill step 14)

- Reused holdout / hindsight labels / small N per cell / uncounted trials: no statistical claim is made.
- Cost differences: none.
- A settled ruling it re-opens: none found; `decline_staleness`'s rule *"Re-record this only after
  re-reading the declines"* is honoured by the re-read below.
- An existing module it duplicates: the census REUSES `landed_imports.run_importer` and `is_library`; it
  adds no importer of its own. Retiring `attribution.py` REMOVES a duplicate.

**Agreement:** the code (no `OpenPosition` ever; no importer but a broken throwaway; the paper record
written), the record (CL-907 named it a real HEAD break and nothing in the vault requires the module) and
the research (an import-every-module test is ordinary practice in pytest and cryptography) agree: retire the
module and import every package module standing. They DISAGREE on two things. CPython's `test___all__`
fails silently because import depends on the environment; the census fails loudly, because this package's
environment is pinned and a failure is either a defect or an environment fault worth naming. The sources
use no exception list or a growing one; the census carries ONE exclusion (`research/design_sims/`), declared
in code with its measured reason (63 s of simulation at import), and that limit is stated here.

## Build (2026-11-20, session A8; claim at d8509846, tree synced to dcb80424)

- `adaptive_apex/governance/landed_imports.py`: `census(root, prefix="adaptive_apex/", budget_s=BUDGET_S)`,
  `CENSUS_EXCLUDED` (one path, its reason) and `CENSUS_BATCH = 120` (chosen a priori: CL-907's batch, and
  the Windows command-line limit, WinError 206, measured). It reuses `_library_texts`, `is_library` and
  `run_importer`; a batch with no reading names every module in it with `TIMED_OUT` or `NO_READING`.
- `adaptive_apex/runtime/attribution.py` and `throwaway_phase_eight.py`: RETIRED (git rm). Both are one
  `git show 49b3b1c1:<path>` away.
- `adaptive_apex/scenarios/decline_staleness.py`: `runtime/attribution.py` leaves `VERIFIED_SURFACE`, with
  a dated DEPARTURE note recording the re-read (HARVEST NIL).
- `tests/test_cl936_package_imports.py`, 8 tests: on d8509846 all 8 RED (no `census`; the real census names
  `runtime/attribution.py`); after the build all 8 GREEN, the real census 14.4 s.

Focused (`tools/suite_time.py focused --paths`, the five paths): 46 collected, 45 passed, 1 failed =
`tests/test_decline_staleness.py::test_the_declines_have_been_verified_against_the_current_surface`, RED at
dcb80424 without this build for a different reason: ARRIVED `data_vendors/breadth_pit_feed.py` (5e2e8a5d,
A11) and `execution/postonly_probe_runner.py` (4b6212a2, A7), whose re-reads are owed by those landings.
This build's departure is recorded and does not appear in the drift. Routed to amos-assistant.

Residue, named and not built: the three `design_sims` modules that print into a cp1252 pipe (CL-907's
residue); `scripts/` and `tools/` are not in the standing census (852 guarded modules, about 30 s more, and
the commit route's `check` covers the ones a landing touches); a static E0611 read (name not in module)
would catch the attribution class without importing and is not built.
