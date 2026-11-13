# R-CL575 — retiring the 244-strategy library without lowering the bar (CL-575)

*Session prod-55, 2026-11-06. Cluster F141-LIBRARY-RETIRED, handed by amos-assistant on Hussain's word ("give it to prod
55"). Ruling: R-CL575-1, ledger addendum 1089, verbatim *"mark this file as legend and retire it"*. Module
`adaptive_apex/research/library_retired.py`; gate `scripts/mc_cl575_library_looks.py`; tests
`tests/test_cl575_library_retired.py`.*

## Route (R4)

**Claim, file and quote.** `adaptive_apex/research/family_scope.py` at base 491956ca, `prior_library_looks`:
`except (OSError, ValueError, KeyError): return {}`. `scripts/loop_background.py` `f04_prior_looks`: *"An unreadable
record counts nothing here and is logged, never guessed."* CL-11's ruled clause: *"every earlier look counts toward the
multiple-testing bar"*. Step 2, the failing thing's own docstring, answered: the silent zero is declared there. Under R4
clause (c), declaring it explains that it exists and does not make it right.

## Check what exists

`tools/capability_inventory.py --check "strategy library"`, then a search of `.py`, `.yaml`, `.json`, `.ps1`, `.bat`,
`.toml` and `.ini` for eleven names, not the three the hand searched.

| Reader | What it did | Now |
|---|---|---|
| `research/family_scope.py` `prior_library_looks` | read the JSON at run time for CL-11 | reads the frozen record, and raises on a lost one |
| `scripts/loop_background.py` `f04_prior_looks`, `_f04_build` | read a failure as no looks | a lost record withholds the F04 families |
| `research/strategy_library.py`, and the 9 one-off scripts importing it | read the workbook | `_load` refuses by name, wherever the file sits |
| `scripts/run_specifications.py` `main` | **the library backtest entry; the hand did not list it** | refuses by name; the rules and helpers stay live |
| `scripts/audit_data_blockers.py`, `scripts/reclassify_misfamilied.py`, `scripts/record_kc4_decomposition.py` | **read the JSON; not listed.** The second also WRITES it | refuse by name |
| `tools/scorecard_rank.py` `main` | ranked the workbook, `--write` wrote it | refuses by name |
| `scripts/mc_f04_rulings.py` `p2_prior_looks` | **read the JSON; not listed** | reads `route_mentions` on the frozen record; the routes read equal |
| `tests/test_spec_parameters_govern.py`, `tests/test_f92_candidate_basis.py` | read the JSON | read a 12-spec subset under `tests/fixtures/` |
| `adaptive_apex/alpha/base.py`, `loop_background`'s stoch_rsi provenance | citations | unchanged, true as history |
| `amos_creation_loop_v21.yaml` `idea_inventory_file` | names the workbook; no code reads it | **not edited: see Open** |

## Differential

1. **Freeze only today's F04 families' looks.** Refuted by reading the reader: its filter is `F04_FAMILIES`, which grows.
   A family admitted later would lose the library's looks on it, in silence. So the record keeps all 244 rows.
2. **Repoint the reader at the file's new home in the legend folder.** Refuted: the standing rule says that folder is not
   a reference, and it would keep a retired file as a live input.
3. **Keep the silent zero and rely on the record always being there.** Refuted: that is how this hazard arose.

## Gap (R3)

**Missing:** a home for the looks that outlives the library, and any failure mode other than zero. **Today in its
absence:** moving the JSON would read as no earlier looks on every cell. **What the mechanism does that the check does not
require:** it keeps every family's looks for later admissions, detects a lowered count by digest, and stops every retired
entry point by name.

## Classification

The bar's count is not changed: the proof below reads identical. A lost record now withholds the F04 families, where
before it read as zero; that is what CL-11's clause requires and it moves no threshold. Retiring is ruled. **The move into
the legend folder touches a standing rule, so it waits on Hussain's own word at this terminal** (the assistant has said the
lift was its reading).

## Pre-mortem

Assume it failed in a month. (a) **The move ran while the loops were on an older release.** Measured and real: the current
release is r20261028-c10a975, its reader is the base's, and `data/` is a junction onto the live tree, so moving the JSON
under it reads NO LOOKS on every F04 cell, silently, until a new release is adopted. **So the JSON must not move until a
release carrying this reader is adopted.** (b) A later post-test row raises a count: the library is retired, so nothing
should write one, and the record is frozen by design. (c) A test skipped itself out of coverage: counted below.

## Research

No external source bears on this; it is a record-keeping change. The ruling, CL-11 and addendum 1089 are the primary
sources. Grade: not applicable, stated rather than padded.

## Reconciliation

Code: read the JSON and failed to zero. Ruling: retire, and clause (ii) keeps the looks. They disagreed on the failure mode,
and the code changed. `research/strategy_library.py`'s comment said `known_knowns_inventory` routes the 244 rows back as new
spawns; `research/known_knowns.py` holds its own list and reads no workbook, so that comment is struck.

## Own measurement (derived from data, 2026-11-06)

`scripts/freeze_library_looks.py --prove 491956ca` loads the reader from the base commit and compares its table with the
new reader's. Record: `artifacts/cl575_library_looks_proof_2026-11-06.json`.

| Case | Families | Cells | Looks | Identical |
|---|---|---|---|---|
| today's F04 | 8 | 8 | 65 | yes, digest 88f9b569 |
| every family, filter widened on both sides | 28 | 217 | 2,944 | yes, digest f765d42a |

244 rows. The cell totals exceed the rows' 874 because a strategy counts once per instrument it names. CL-11's measured
cells read as before: lead_lag on ETH-USD 6, aux_trend on BTC-USD 3, aux_extreme on GLD 6. `mc_f04_rulings`'s routes read
equal from the record and from the source.

## Simulation

No figure or policy moves, so the gate is plants and twins and no Monte Carlo: `scripts/mc_cl575_library_looks.py`, GREEN.
Deleted, emptied, row-edited and truncated records each raise. The old habit reads short. With the record gone an F04
family is withheld and its count raises, while a family outside F04 counts 0 and keeps running.

## Break test

| Attack | Result |
|---|---|
| Lower a count and keep the file parsing | refused by the rows digest |
| Lower a count and recompute the digest | **not detected by the reader**; the gate's pinned digests catch it. A person editing the record can only be caught by the gate and by git |
| The move before adoption | real, see the pre-mortem: the move is blocked on adoption |
| A family admitted later | keeps its looks (test by name) |
| A non-F04 family when the record is lost | unaffected, by design: it has no entry to mis-count |
| An existing module duplicated | none; the inventory shows none |
| A settled ruling reopened | none |

## Test coverage, stated

`tests/test_strategy_library.py` skips whole since `available()` is False (21 functions, 22 collected), and one
`tests/test_conviction_calibration.py` test skips, because each compares against a library that now refuses. Those are
retired on purpose, not lost by accident. **While the workbook stays at the root the `tools/scorecard_rank.py` tests still
run. Once it moves, the ones that open it skip** (`test_scorecard_ranking`, `test_dissent_shadow_excluded`,
`test_counterparty_column_excluded`, one in `test_scorecard_traceability`). They guard a retired tool. Ledger addendum 97
once kept those tests alive on the ground that the data were live; R-CL575-1 ends that ground.

## F67

CL-206 and CL-297 are NOT moot. Both are defects in rule code the creation loop still hunts (`r_martingale_dca`, `_ema`
behind `macd` and `hull_ma`). They were found through the library's names, but the code is live.

**Agreement:** the ruling, the code's own reading of CL-11 and the measured proof all say the looks must survive. They
disagree only with the old failure mode, which is what changed.

## Dated addition, 2026-11-13 — the move (R-CL575-1 clause iv; session A6, F141#3)

**Route.** The claim: the move could lower CL-11's multiple-testing bar in silence. Addendum 1099 recorded the
hazard: release r20261028-c10a975's reader *"returns an empty table on OSError"*. Step 5 (the store of what
happened) answered it: `releases/current` is a junction onto r20261111-b88fad4 (adopted 2026-11-11 12:40), and that
release's `family_scope.prior_library_looks` calls `library_retired.read_rows`, which raises `LibraryLooksLost` on
a lost record. The release names the old JSON path only in the five runners that refuse by name and in a
comment. The hazard that held the move is gone.

**Differential.** (a) A running reader still opens the JSON: rejected by a grep of the release's
`adaptive_apex/`, `scripts/` and `tools/`. (b) A reader at the working head fails, not skips: the workbook tests
skip on `WORKBOOK.exists()`, and the one reader that would FAIL is `scripts/freeze_library_looks.py`, whose
`--write` and `--prove` open the source (FileNotFoundError, measured on HEAD d931b7e7). That is the gap.

**Gap.** The freezer was the last entry point that read the retired source, and it named no ruling. It failed
on a missing path, or it would read the legend folder as a reference if repointed.

**Classification.** No money, venue, universe or compliance act, and no new number in a decision path. The
legend rule is lifted for this one move on Hussain's "yes" at the prod-55 terminal (addendum 1099).

**Pre-mortem.** A month on, the likeliest failure is a new release cut from a tree whose `data/` lacks the
frozen record. That fails closed by design: the F04 families are withheld with the reason on the record.

**Own measurement.** On this tree, with both files moved: the F04 table hashes to the gate's pin (88f9b569); the
gate reads GREEN with all five plants fired; 19 workbook tests newly skip (8 + 5 + 5 + 1, by reason
"strategy scorecard workbook not present"), against addendum 1099's estimate of about 26.

**Simulation leg.** None owed: no figure, threshold or policy moves. The gate re-ran on the moved tree.

**Agreement:** the release (what runs), the ruling (what was ruled) and the gate (what was measured) agree that
the move costs no look. Where they disagreed was the estimate of 26 skips; 19 were measured.
