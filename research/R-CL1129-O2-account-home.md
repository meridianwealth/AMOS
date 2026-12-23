# R-CL1129 O2: the live IBKR account id moved out of the tracked config (F280 / CL-1129, session A2, 2026-12-23)

**Authority.** R-CL1129-1 option O2, RULED by Hussain on 2026-12-22, ledger addendum 1863, verbatim: *"yes"*
(to *"O2, ibkr.account_id moved from the tracked config to the environment variable IBKR_ACCOUNT_ID, with
scripts/ibkr_probe_prepare.py writing the untracked home (a kept kind, built on this word)"*). O1 (make the
GitHub mirror private) was ruled the same day, *"make it private"*, and is his act on his account. Neither is
re-asked here (R2). The four-step note is `research/R-CL1129-account-id-public-tree.md` (A11, READY); this
note is the build's own drill note and does not re-research the options.

S11 throughout: the value is never printed. Every measurement below gives counts, line numbers and a sha256
prefix (`df599123ab578e58`, 9 characters).

## Route (R4)

The claim: *the live account id sits in clear text in a tracked file of a publicly mirrored repository.*
FILE `config/system.yaml` line 263, QUOTE `  account_id: "<ID>"` (the value withheld). Step 2 answered (the
failing thing's own docstring): the comment above the key says the id is *"WRITTEN FROM THE LIVE SESSION ...
by scripts/ibkr_probe_prepare.py"*, so the writer, not a person, put it there, and the writer is where the
fix goes. Step 6 (the ledger) gives the ruling: addendum 1863. The claim survives; it is the row's own.

## Differential

1. **The gap is the HOME**: there is no place outside git for the id, so every copy of the tree inherits it.
   Evidence: `secret_env` already reads `.env` for every other credential and nothing reads an account id
   from it; `kraken:` names its variables (`api_key_env_var`) and `ibkr:` does not.
2. **The gap is the READERS**: four readers take the id by config key (`live_factory._build_live_adapter`,
   `tools/ibkr_backfill.py::_account`, `backup.private_values`, and the probe's write). Moving the value
   without them breaks the order path and silently disarms G4.
3. **The gap is the GUARD**: O3's G4 rule is enough. Separated by: G4 refuses ADDITIONS only and runs at
   push; it leaves the canonical occurrence in every tree. Rejected as the whole gap.

(1) and (2) are one build: a home with no readers is a dead file, and readers with no home read nothing.

## Gap (R3)

**Missing:** an untracked home for the live account id and one reader of it. **Today, in its absence:** the
id is a literal in `config/system.yaml`, rewritten there by the probe at every run, read by key by the order
path and the backfill, and the only place G4 learns the value from.

## Classification

A **kept kind**: it changes an input of venue order submission (`live_ibkr_adapter.py` reads
`state.cfg.account_id` before `place_order`). Built **on his word** (addendum 1863, "yes"), not provisionally.
No new number in a decision path; no amendment; no append-only rewrite (records keep their occurrences).

## Pre-mortem

Assume this failed in a month. Why?
1. **The live tree's `.env` never received the id**: the order path reads None and refuses (its own
   `ValueError`), the backfill reads "" and the Flex match fails, and G4 arms only from what is left. Met by
   `--from-commit REV` (no gateway login needed) and by doing the move before landing (Build, below).
2. **G4 disarms silently** because the scheduled backup does not export `IBKR_ACCOUNT_ID`. Met: with `env`
   None, `private_values` now reads the live tree's `.env` as well (plant
   `test_plant_guard_arms_from_the_live_dotenv`); `private_ids_armed` stays in the nightly record.
3. **The `.env` writer damages other credentials** (a prefix key, an `export` line, CRLF). Met: exact-key
   match, every other line byte-identical, line ending kept, read-back check
   (`test_twin_writer_keeps_every_other_line_and_an_exact_key`).
4. **A failing test prints the real id**: on HEAD the backfill reader returns the real value, and a bare
   `assert x == SYN` would print it. Found while proving (one id in HEAD's failure output); the test now
   asserts a bool. Re-measured: 0 non-synthetic ids in the HEAD failure output.
5. **A release cannot find the id**: a release has no `.env`. Met by `secret_env.env_file_path`, which
   resolves the live tree's `.env` from a release (CL-244), unchanged here.

## Research

None new; the four-step note's section 2 stands (graded there, read in full by A11). The pattern is the
estate's own: `secret_env` (G11 CP-ENV-DOTENV, addendum 360) and `kraken.api_key_env_var`. No source was
re-read this session, so none is carried over as used here.

**Graded leg: none read in full**

| Grade | # | Source | Used |
|---|---|---|---|
| B | S1 | GitHub Docs, "Removing sensitive data from a repository" (GitHub sells Secret Protection / push protection; read in full by A11, parent note section 2, graded B there) | NOT USED here (not re-read this session) |
| B | S2 | git-secrets README (AWS, which sells cloud services; graded B in the parent note) | NOT USED (not re-read this session) |

## Reconciliation

Code: four readers by key, one writer into the config. Vault: CL-1129's cell records O2 asked; addendum 1863
records it ruled. Research: the four-step note recommends exactly this home and names the same readers
(1.2, *"`scripts/ibkr_probe_prepare.py` ... must change with it, as must `tools/ibkr_backfill.py`'s
reader"*). They agree. One disagreement found: the note's 1.2 says O3's guard *"couples to O2: if the value
leaves the config, the guard must read the new home"*, and O3 built the coupling on the PROCESS environment
only; the nightly runs without it, so the coupling would have read nothing. Why: a stale assumption that the
variable would be exported. Fixed here (Pre-mortem 2).

## Own measurement

Measured on this tree (wt-A2, HEAD d58b83b22, 2026-12-23 ~19:40Z), counts only, the value read in memory from
`git show d58b83b22:config/system.yaml`:

| | occurrences | tracked files |
|---|---|---|
| HEAD d58b83b22 | 18 | 8 |
| this build's working tree | 17 | 7 (`config/system.yaml` gone) |

The remaining 7 files: `MILESTONE_LEDGER.md`, `STRATEGY_HISTORY.md`, three `artifacts/ibkr_tier_2026-10-05/`
files (append-only, S6), `HANDOVER_2026-09-26_cost_chain.md` (a dated record), and
`research/data/R-FOLDREAD/vault_open_items_blob_over_3f107e248.md`, which is NEW since A11's census
(committed 2026-12-23 18:52Z, CL-1626, session A8). `scripts/run_backup.py --dry-run` the same minute: **both
pushes REFUSED by G4 `private_id`**: the repo at 04a8a99a8d (that blob) and the vault at e16543a64f
(`05-build/open-items.md`, the CL-102 row rewritten by a batch commit). Logged through the door as **CL-1629**
(F280, owned by A2, needs his ruling on acknowledging the two hits). It is not this build's to fix in passing.

## Simulation leg

No figure, threshold or policy moves: the value's home changes, not any number in a decision path. The
precedence (home first, then a caller's explicit value, then None) is a contract pinned by test, not a tuned
policy. No `mc_` gate is owed (FIX_DRILL step 13 applies "where a figure, threshold or policy moves").

**Simulation leg (planted run):** tests/test_cl1129_o2_account_home.py

## Break-test (step 14)

Reused holdout, hindsight labels, small N, uncounted trials, cost differences: not applicable (no
estimate). **A settled ruling it re-opens:** none; it implements 1863 as worded (the variable named there,
the probe writing the home). **An existing module it duplicates:** `secret_env` is REUSED for reading and
gains the one writer it lacked (`set_value`); `capability_inventory.py --check secret` and `--check "env var"`
found no other `.env` writer. `ibkr_account.py` is a 3-function resolver so the four readers share one
precedence instead of four.

## Agreement

**Agreement:** code, vault and research agree on the home, the variable and the readers. They DISAGREE in one
place, O3's guard reading the process environment only, which the research's own coupling sentence says
must follow the value; this build makes it follow. Where the legs cannot speak: whether anything outside the
repository reads `ibkr.account_id` (a hand-written script on Hussain's machine); `git grep` sees only
tracked code.

## Build

- `adaptive_apex/connectors/ibkr_account.py` (new): `ACCOUNT_ENV = "IBKR_ACCOUNT_ID"`, `account_id(section,
  path=)`, `masked`.
- `adaptive_apex/secret_env.py`: `set_value`, the one `.env` writer (exact key, other lines kept, line ending
  kept, read-back, value never in an exception).
- `adaptive_apex/execution/live_factory.py`, `tools/ibkr_backfill.py`: read through `ibkr_account`.
- `adaptive_apex/governance/backup.py`: `private_values` reads the live `.env` when `env` is None;
  `env_file=` for an explicit file.
- `scripts/ibkr_probe_prepare.py`: the id to `.env`, the conid to the config (config first, so a refused
  config edit still writes nothing); `--from-commit REV` moves the id a tracked config carried; an
  ambiguous account list prints a count, not the ids.
- `config/system.yaml`: `account_id: null`, `account_id_env_var: IBKR_ACCOUNT_ID`, comments say why.
- `tests/test_cl1129_o2_account_home.py`: 7 plants, 5 twins.

**What it does that the check does not require (R3):** the check is "the tracked config carries no value".
The build also (a) keeps G4 armed on a scheduled run by reading the live `.env`, (b) gives the estate a
`.env` writer that cannot damage a neighbouring credential, and (c) moves the existing value without a
gateway login, so the order path is not left blind between landing and the next probe.

**Stated limits.** The 17 remaining occurrences (records and CL-1629's blob) and all history stay; O1 is
his. A manual `git push` passes no guard (O3's limit). Twins call APIs that do not exist on HEAD, so on HEAD
they fail by absence, not by behaviour; the 7 plants fail on HEAD by behaviour or absence as each names.

## Tests and the one incident (2026-12-23 ~20:30Z)

- `tests/test_cl1129_o2_account_home.py`: 13 collected, 13 passed (8 plants, 5 twins); on a `git archive`
  export of d58b83b22 the first 12 failed (the 13th, added after the incident below, names an API absent
  there too). 0 non-synthetic ids in either output.
- Focused set (`tools/suite_time.py focused --scanners --run -n 8 --paths <the build's files>`): 2,115
  collected; 2,109 passed, 2 skipped, 3 failed, 1 error. **OWN:** `tests/test_yaml_scalar_edit.py::
  test_the_probe_writes_its_two_values_and_nothing_else` pinned the old write of the id into the config;
  edited by function identity (19 collected before and after) to name its own `.env` and assert the id
  goes there and the config stays null. **PEER:** `test_cost_registry_conformance.py::test_t1c_...`
  (`scripts/mc_cl1530_imputed_charge.py`, not this build's) and `test_cl853_tool_console_utf8.py::
  test_plant_every_tool_sets_utf8_...` (`tools/gate_census.py`, not this build's). **ENV:**
  `test_cl907_import_check_blind_spot.py` setup, *"unable to write file .git/objects/...: Permission
  denied"* in its own scratch repository. Live lane: 18 collected, 18 passed.
- **Incident, found by the focused run and repaired the same hour.** The old probe test called
  `record_probe_values` without a path, so under this build it APPENDED a synthetic id (`U12345678`) to the
  LIVE tree's `.env` (measured: 11 keys, one `IBKR_ACCOUNT_ID` line, equal to the synthetic, other keys
  intact, CRLF kept). Nothing on the live code read that key yet. Repaired: `set_value` now refuses the live
  file under a test (`PYTEST_CURRENT_TEST`; plant `test_plant_a_test_cannot_write_the_live_dotenv`, which
  checks by `stat` only), the old test names its own path, and the migration below replaced the line.
  `suite_store_guard` guards `data/` and `artifacts/` only; the live `.env` is outside it (a stated LIMIT,
  met for the one writer, not for an arbitrary `open`).
- **Migration done before landing.** `py -3.14 scripts/ibkr_probe_prepare.py --from-commit d58b83b22`
  (from wt-A2, writing the live tree's `.env`): printed only the masked form and the length (9). Verified
  in memory against `git show d58b83b22:config/system.yaml`: the home equals that value, one line names
  the key, 11 keys; `ibkr_account.account_id` resolves it; `backup.private_values` arms 1 value from both
  wt-A2 and the live tree.
