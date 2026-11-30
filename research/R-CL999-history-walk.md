# R-CL999 — record_ruling's history walk shows every vault version before reading any (F35-SITTING-RULING-ROUTE)

Session A9, worktree wt-A9, 2026-11-30. Row CL-999 (logged by amos-assistant 2026-11-30, K00:design,
[GOVERNANCE], owner eng, needs a ruling: no), handed at Hussain's word as a priority before R-CL880-1.
FIX_DRILL steps 2 to 18 are in this note; the build lands with it.

**Simulation leg (planted run):** tests/test_cl999_history_walk.py (counted apart; CL-888). No Monte Carlo is owed. No figure, threshold or policy moves: the walk reads the same window
(HISTORY_DEPTH 300, unchanged), in the same order, and returns or refuses exactly as before. The
equivalence on the live vault is measured instead (section "Own measurement").

**Agreement:** code, vault row and the git manual AGREE that only a commit whose diff touches the row's
own line can change the row's cell, so a walk over those commits (plus the window's oldest version)
reads every distinct version the old walk read, in the same order. They DISAGREE in one place, recorded
as a limit: the manual says a merge commit matches no search option unless `--diff-merges` is given, so a
row changed ONLY in a merge's resolution is read at its side commits; the vault's newest 300 commits of
the file carry no merge (measured).

## Route (R4)

The claim, with its file and quote: `adaptive_apex/governance/ruling_record.py`, `history_cells`, as
shipped at bee20dfa:

> `hs = _git(vault, "log", f"-n{depth}", "--format=%H", "--", OPEN_ITEMS_GIT).decode().split()`
> `for h in hs:` ... `t = _git(vault, "show", f"{h}:{OPEN_ITEMS_GIT}").decode("utf-8")`

and `recover_lead` reads the list only after `walk()` has returned it whole.

1. Our own cached data: the assistant's cProfile (row CL-999, Measured cell): 132.7 s, 123.5 s in the
   walk, 303 `_git` calls, 0.31 s a spawn. Reproduced here (section "Own measurement"): 364 s.
2. The docstring of `recover_lead`: *"from the newest historical version (`history` yields cells, newest
   first)"*. It intends the NEWEST version holding the lead; nothing in it needs the older ones read.
   **This step answers:** the walk is eager where its consumer needs only a prefix, and reads unchanged
   versions it cannot learn from.
3. Provenance and scope: HISTORY_DEPTH 300 (`#: vault commits walked to recover a lead`), a window, not a
   cost budget. Kept.
4. Consumer: `build_cell` only (one caller, `plan`, line 1133). It iterates.
5. The store: the vault's open-items log, 300 commits in the window, 0 merges among them (measured).
6. The ledger: no ruling on the walk; the row needs none.

## Check what exists (S3, S4)

`tools/capability_inventory.py --check "history walk"` and `--check "pickaxe"`: no module. A grep of
`adaptive_apex`, `tools` and `scripts` for a per-version `git show` walker or a `-G` search: only
`ruling_record.py`. Nothing is duplicated.

## Differential

- **G-a: the walk is eager.** It builds the whole list before `recover_lead` reads it. Evidence: a row
  whose lead is one commit back still costs 300 shows. Fixing only this (a generator) cures a row with a
  recent lead and leaves a row with NO lead at 300 shows.
- **G-b: the walk reads versions that cannot differ.** A version where the row's line is unchanged
  repeats the previous one. Evidence: CL-972's row changed in 1 of the window's 300 commits (`git log -G`,
  measured). Fixing only this cures the no-lead row and still reads every changed version before the
  first.
- The row names both (*"stop at the first version that holds the lead, and find the lead's last version
  with one git call"*); the measurement shows each alone leaves a case at minutes. Both are built.

## Gap (R3)

**Missing:** a walk that reads only the versions that can carry a different cell, newest first, and
stops at the first that holds the lead. **What the system does today:** shows all 300 versions of a
2.6 MB file (one process each) before reading any; a dry run on a row without a lead takes minutes and
stalls the sitting, and grows with vault history.

## Classification (step 6)

Not money, a venue order, the universe or compliance, an amendment, an append-only rewrite or an external
send. No new number in a decision path: the window (300) is unchanged. **Not parked.**

## Pre-mortem

Assume it failed in a month. Why?
1. **The regex matched another row** (`CL-1` reading `CL-10`'s changes): more versions read, never fewer;
   pinned by `test_a_row_id_is_matched_whole_not_as_a_prefix`.
2. **The regex missed the row** (a different spacing of the row's opening cells): then only the window's
   oldest version is read and a lead in between is lost. The pattern is the one `find_row` itself uses
   (`| **ROW** |` at line start), so any row `find_row` can find, the search finds.
3. **A merge carried the only change**: the limit above; 0 merges in the window today.
4. **BRE/ERE differences** (`\|` is alternation in GNU basic regex): the pattern uses bracket classes
   (`[|]`, `[*]`), which read the same in both.
5. **The window boundary moved**: the oldest version is always read, as before;
   `test_the_depth_window_is_kept`.

## Research (graded)

| Grade | Source | What it says, quoted from full text | Used |
|---|---|---|---|
| A | git-log(1), git 2.53.0 manual, `-G<regex>` (the project's own reference; sells nothing) | *"Look for differences whose patch text contains added/removed lines that match <regex>."* | the search: a change to any cell of the row removes and adds the row's line |
| A | git-log(1), same, `-S<string>` (argues the other way: the cheaper, documented "scripter's" search) | *"Look for differences that change the number of occurrences of the specified <string> (i.e. addition/deletion) in a file."* | NOT used: a cell edit keeps the count, so `-S` would miss it |
| A | git-log(1), same, diff-merges | *"merge commits will not show a diff, even if a diff format like --patch is selected, nor will they match search options like -S."* | the stated limit |

Graded A as the tool's own normative reference for its own behaviour, not as research; no external
literature bears on a git walk.

## Reconciliation

Code (what runs): an eager walk over every version. Vault (what was intended): the row asks for an early
stop and one git call. Research: `-G` names exactly the commits that touch the row's line; `-S` does not.
They agree; the one disagreement (merges) is a limit, measured absent today.

## Own measurement (step 10)

Measured on this tree against the live vault, read-only (`research/measure_cl999_history_walk.py`,
vault HEAD at the run; records `artifacts/cl999_history_walk/before_2026-11-30.json` and
`after_2026-11-30.json`):
- **Before** (bee20dfa code): CL-972, no lead, **364.25 s**, refused (the machine was also running a
  read-only forward-record build).
- **After**: CL-972 **8.6 s**, the same refusal word for word.
- **Equivalence census**: 40 rows sampled evenly from the fault log, 7 with a lead somewhere in the
  window; the old walk's first lead (from one cached copy of all 300 versions) against the new walk's:
  **0 mismatches**. New walk median 9.6 s, max 29.5 s a row.
- `git log -G` over the window: 7 to 12 s under load (one call); the window list: 3.3 s; 0 merges.

## Contract (step 11)

- **Goes quiet:** a `record_ruling` dry run on a row with no lead finishes in seconds, not minutes.
- **Must NOT move:** the refusal text; the recovered lead on every row (census 0 mismatches); the window.

## Plant and twin (step 12)

`tests/test_cl999_history_walk.py` (9 nodes), each on a throwaway git vault, counting `git show` spawns.
RED on HEAD (bee20dfa code): 4 of 9 — `test_plant_a_row_with_no_lead_does_not_show_every_version`,
`test_plant_a_lead_three_commits_back_is_recovered` (its spawn bound), `test_the_walk_stops_at_the_first_
version_holding_the_lead`, `test_a_row_id_is_matched_whole_not_as_a_prefix`; the 5 twins (refusal text,
newest lead wins, a carried lead never walks, a row absent from older versions, the window) green on
HEAD. 9 of 9 with the build.

## Break-test before adopting (step 14)

Reused holdout, hindsight labels, small N, uncounted trials, cost differences: not applicable (no
measurement or selection). A settled ruling re-opened: none (CL-641's lead predicate untouched). An
existing module duplicated: none (section "Check what exists").

## The build (step 17)

`history_cells` returns a lazy walk: one `git log -n300` for the window, one `git log -G` over it for the
commits touching the row's line, then `git show` only on those (and the window's oldest), newest first,
yielding each cell; `recover_lead` stops at the first with a lead. **What it does that the check does not
require (R3):** the early stop also cuts a row WITH a lead to the shows before it, not only the no-lead
case the row measured.
