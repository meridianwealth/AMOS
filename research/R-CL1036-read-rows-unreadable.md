# R-CL1036 — the execution record says UNREADABLE, never [], and the DEFERRED list prints each occasion's reading (F72 / CL-1036 and CL-1017's wiring, session A1, worktree wt-A1, 2026-12-04)

The hand: F72-FILL-CAPTURE-UNSCHEDULED, unpooled by Hussain under ledger addendum 1612 (*"recommendation taken"*), handed to A1 by amos-assistant the same day. Two jobs: CL-1036 (a buildable defect, no ruling) and the wiring of `adaptive_apex/governance/occasion_readers.py` onto `tools/rulings_tickets.py`'s DEFERRED list, owed under R-CL1017-1. CL-1017 is DEFERRED by addendum 1549 (Hussain, *"ys"*), and this note does not re-ask it (R2).

Measured at HEAD 914ee1c8. The claim `fold_claim.py claim F72-FILL-CAPTURE-UNSCHEDULED --session A1` was GRANTED at 914ee1c80. The kept-kind refusal addendum 1524 hit, and amos-assistant warned of, did not recur: CL-1017 now reads DEFERRED, so F72 is not ruling-blocked and the provisional gate is not read. No gate fault was logged, because none was met.

## 1. Route (R4, the defect claim with its file and quote)

**Claim:** `adaptive_apex/runtime/execution_record.py` `read_rows` reads a store that EXISTS and cannot be read as an EMPTY store.

- **File and quote (at 914ee1c8):** `if not p.is_file():` / `return []`, under the docstring *"Every row of the store, in file order; [] when the store is absent."*
- **Step 2, the failing thing's own docstring, answered:** the docstring promises `[]` for ABSENT, and `Path.is_file()` is also false for a path that exists and is not a regular file. CPython 3.14.3's own docstring for it: *"Whether this path is a regular file (also True for symlinks pointing to regular files)."* The code does more than its contract allows. Under clause (a), a contradiction between two owners IS the finding.
- **Step 4, who consumes the value:**
  - `read_executions` feeds `scenarios/apex_harness.py` `e2_4`. With `[]`, E2-4 scores §32's two historical legs as if no fill had been recorded.
  - `append_executions` is fed by `runtime/live_bot.py` `_journal_fill`. With `[]`, the duplicate set is built from nothing, and the failure surfaces only at `open_append`, under the next layer's name.
  - `governance/occasion_readers.py` `read_execution_record` had to carry its own directory guard (addendum 1524) because the owner could not say UNREADABLE.
- Steps 5-7 were not needed: step 2 answered.

## 2. Differential

- **(G1) the owner conflates absent and unreadable** (K05, locus `execution_record.read_rows`). Evidence for it: the quote above. A directory at the store path returns `[]` on HEAD (plant `test_plant_a_directory_at_the_store_path_reads_unreadable_not_empty`, RED on 914ee1c8).
- **(G2) the consumers should each guard**, as the occasion reader did. Evidence against it: three consumers would carry the same guard, and the first reader already had to write it (addendum 1524: *"the reader guards against it"*). A guard per caller is the shape that drifted in F05 / CL-80 (research/R-CL80-spawn-origin-owner.md §9, O1).
- **(G3) not a defect, because the live store is never a directory.** Clause (b) applies: silence is not an explanation. The live store is absent today (§8), so nothing on the store shows the state either way. The defect is in the contract, and the gate's directory fault reached it in a scratch world.

The evidence separates G1 from G2: the defect sits in one owner and is copied to every reader. G3 is refused by clause (b).

## 3. Gap (R3)

**What is missing:** a distinction, at the one owner of the execution record, between a store that is ABSENT (no fill recorded yet; `[]` is true) and a store that EXISTS and cannot be read (unknown; `[]` is false).

**What the system does today in its absence:** an unreadable store reads as "no fill recorded". E2-4 scores the historical legs and says nothing. The live bot journals `execution_record_write_failed` with the open error, not the read error. The occasion reader is the only consumer that says UNREADABLE, and only because it re-implements the check.

**What the mechanism does that the check does not require:** the plant needs only a directory to raise. The build also:
- raises on a refused stat or read and on bytes that are not UTF-8;
- makes the new error a subclass of `ExecutionRecordInvalid`, so every caller that already stops on an invalid row stops on this;
- removes the reader's private guard, leaving one owner;
- makes `append_executions` refuse before writing, so a live fill's journal now names the read fault.

**The second gap (CL-1017's wiring, R-CL1017-1):** `occasion_readers` (fca29cb8) is built, gated (`scripts/mc_cl1017_occasion_reader.py`, ADOPT) and called by nothing (addendum 1524, K03). The DEFERRED list prints each row's occasion as free text. So the first real fill would be silent until a person read the store.
- **What the wiring does that the ruling's words do not require:**
  - it reads the LIVE tree's store (`live_root`), not the code root, so a worktree or a release prints the store that exists;
  - it prints UNREADABLE, never NOT_YET, for a store it cannot read;
  - it prints NO_READER for a free-text occasion (CL-221);
  - it prints any registered reader whose row is no longer on the list, so a reader that outlives its deferral is seen;
  - an unresolvable live tree is said, never silent.

## 4. Classification

- No money, no venue order, no universe or compliance change, no §51 or §46.3 amendment, no append-only rewrite, no external send, and no new number in a decision path.
- `read_rows` sits on the live bot's fill journal path, but `_journal_fill` catches every exception and journals it: *"the record is evidence, not control"* (`runtime/live_bot.py`). What changes there is the NAME of the journaled reason, not the handling of the fill.
- The wiring is a printed list. It lifts no deferral and hands no cluster (CL-703).

So: build it, no stop.

## 5. Pre-mortem

Assume this fix failed in a month. Why?

- **(a) A transient lock raises.** A Windows sharing violation on read raises `PermissionError`, which now reads UNREADABLE where it used to read `[]` for a moment.
  - Accepted. A failed read must not read as empty.
  - The live bot catches it and journals it.
  - E2-4 raising is the honest outcome: no verdict from a store that cannot be read.
- **(b) E2-4's harness stops on the raise. MEASURED, and it does.** `scenarios/apex_harness.py` `run_scenario` calls `record = builder()` with no containment (line 2347). So an unreadable execution record stops `run_all`, not only E2-4.
  - It is a visible fault, never a silent verdict, which is the point of the row.
  - It is unreachable on today's stores: the live store is absent (§8).
  - Containing one scenario's raise as an ERROR outcome is the harness's design, not this row's. It is stated as a limit (§10), not built here.
- **(c) The watch reads the wrong tree.** If `live_root` resolves wrongly, the reading is of the wrong store. This is pinned by `test_plant_the_watch_reads_the_live_tree_not_the_code_root`, and the printed header names the root it read.
- **(d) The occasion arrives and nobody reads the list.** The wiring prints. It does not alert. Pushing an ARRIVED to the assistant's wake or the alert rules is not owed by R-CL1017-1's words (*"its wiring onto the DEFERRED list"*). It is stated as a limit (§10), not built.

## 6. Research, graded

The placement question (one strict owner or a tolerant reader with per-caller guards) was read and graded on 2026-12-04 for F05 / CL-80. It is carried, not redone: research/R-CL80-spawn-origin-owner.md §6.
- **B:** RFC 9413, *"Tolerating unexpected input instead conceals problems, making it harder, if not impossible, to fix them later."*
- **B, ARGUES THE OTHER WAY:** RFC 1122 §1.2.2, the robustness principle, *"Be liberal in what you accept"*. Its scope is peers you do not control. Here the reader and the store are both the estate's own.

New for this row:

| Grade | Source | Depth | Quote, as read | Scope |
|---|---|---|---|---|
| B | CPython 3.14.3 (primary: the interpreter's own docstring; sells nothing), `pathlib.Path.is_file.__doc__`, read on this machine | read | *"Whether this path is a regular file (also True for symlinks pointing to regular files)."* | the exact call at the defect: one boolean for two states. It is False for absent AND for exists-but-not-a-regular-file, so it cannot tell them apart |
| B | CPython 3.14.3 (primary, same), `FileNotFoundError.__doc__` and `os.stat.__doc__`, read on this machine | read | `FileNotFoundError`: *"File not found."*; `os.stat`: *"Perform a stat system call on the given path."* | the one error that means absent; every other `OSError` from the stat is a different state. The online library reference was NOT read for this row |

**Decision basis:** nothing graded A bears on it. The decision rests on the owner's own contract (step 2 of §1) and on the estate's measured history of per-caller guards (F05 / CL-80 §9). The B sources shape it.

## 7. Reconciliation

- **Code (what runs):** `read_rows` folds every non-file into `[]`. The occasion reader alone guards against it.
- **Vault (what was intended):** CL-1036's row, in vault `05-build/open-items.md`, says the docstring promises `[]` when absent. The module docstring of `execution_record.py` says a silently skipped measurement *"is the defect this module exists to close"*.
- **Research:** strict at the owner, B.

All three agree on the intent. The code disagrees with its own docstring. The cause is the first of the three named in addendum 411's reconciliation rule, an unbuilt intent: the docstring stated a contract (`[]` only when absent) that the `is_file` shortcut did not build.

## 8. Own measurement (measured on this tree's live store, 2026-12-04)

- **Live store:** `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\forward\execution_quotes.jsonl` is ABSENT. `ls` says *"No such file or directory"*.
- **Live readings:** `occasion_readers.reading("CL-1017", root=<live tree>)` reads `NOT_YET`, 0, *"(absent)"*. `py -3.14 tools/rulings_tickets.py` now prints:
  - `CL-221 occasion NO_READER: no reader: the occasion is free text`
  - `CL-1017 occasion NOT_YET: C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\forward\execution_quotes.jsonl: no measurable live or probe execution (absent)`
- **Journal:** no `execution_record_write_failed` event exists anywhere under the live `data/` (a recursive grep over `*.jsonl`, 0 files). So no live run has hit the defect. It is latent.
- **Consumers of `read_rows`:** 3, all named in §1.
  - The other `read_rows` hits under `adaptive_apex/` belong to other modules (`fill_capture`, `jsonl_rows`, `ibkr_session`, `storage`).
  - A grep for `execution_record` and `read_executions(` over `adaptive_apex/`, `scripts/` and `tools/` finds no other caller.
- **Rows the wiring prints:** the DEFERRED list holds 2 rows (CL-221, CL-1017), read by `RL.deferred_watch()` against the live vault. `READERS` holds 1 entry (CL-1017).

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1036_read_rows_unreadable.py

No figure, threshold or policy moves: the change is a raise in place of a `[]`, and a printed line. No new `mc_` gate is owed under drill step 13. The existing gate `scripts/mc_cl1017_occasion_reader.py` covers the reader this build changes, which drops its private guard. It was re-run on the build to the scratchpad (not a run of record):
- verdict **ADOPT**;
- C1 to C3 true;
- C4 `NOT_YET`, 0, on the live tree.

So the guard removal did not move the reader's verdict, and its plant P2 (unreadable read as NOT_YET) is still caught, now through the owner.

**Agreement:** code, vault and research agree that an unreadable store must not read as empty. The disagreement was inside the code: the docstring against the `is_file` branch. The vault and the reader both relied on the docstring. The owner's own words decide it, and the plants prove it.

## 10. Stated limits, carried

- **Who sees the reading:** the wiring prints on the DEFERRED list only. No alert rule or assistant wake fires on ARRIVED. A person or the assistant must read `tools/rulings_tickets.py`, as for every DEFERRED row (CL-703).
- **E2-4 on an unreadable store:** E2-4 now raises, and `run_scenario` does not contain it (`apex_harness.py:2347`), so the whole `run_all` stops loudly. No current store reaches that state. Containing a scenario's raise as its own ERROR outcome is left to the harness's owner.
- **Readers:** `READERS` still holds one entry. CL-221's occasion stays free text (NO_READER).

## 11. Contract (drill step 11)

- **Goes quiet:** no consumer of the execution record reads `[]` from a store that exists. Measured by the RED plants in `tests/test_cl1036_read_rows_unreadable.py`.
- **Goes quiet:** `occasion_readers` is no longer called by nothing. `tools/rulings_tickets.py` prints CL-1017's reading.
- **Must not move:**
  - an absent store still reads `[]`, and E2-4 on an absent store reads exactly §32's two legs (twin `test_twin_an_absent_store_still_reads_empty`);
  - the CL-1017 gate's verdict (ADOPT).
- **By:** the landing commit.

## 12. Build and proof (2026-12-04)

- `adaptive_apex/runtime/execution_record.py`:
  - `ExecutionRecordUnreadable(ExecutionRecordInvalid)`;
  - `read_rows` stats the path. Only `FileNotFoundError` reads `[]`. Any other `OSError`, a non-regular file, or an undecodable read raises.
- `adaptive_apex/governance/occasion_readers.py`: the private directory guard is removed. UNREADABLE now comes from the owner.
- `tools/rulings_tickets.py`: `_occasion_root` (`live_root(ROOT)`) and `_print_occasion_readings`, called from `_print_deferred`.
- `tests/test_cl1036_read_rows_unreadable.py`, 9 tests. On HEAD 914ee1c8, 6 plants FAIL and 3 twins pass.
- `tests/test_cl1017_occasion_wiring.py`, 9 tests. On HEAD 914ee1c8, 8 plants FAIL and 1 twin passes.
- With the build, all 18 pass.

## 13. Dated correction, 2026-12-04 (session A1, after the landing)

§8 says the execution record has **3** consumers. That is wrong. It counted text hits from `grep`. An AST walk over `adaptive_apex/`, `scripts/` and `tools/` (`scratchpad/f72/ast_walk.py`, kept outside the repo) finds **4**:
- `adaptive_apex/governance/occasion_readers.py:58` `read_rows`;
- `adaptive_apex/runtime/live_bot.py:1249` `append_executions`;
- `adaptive_apex/scenarios/apex_harness.py:1264` `read_executions`;
- `scripts/run_execution_probe.py:45` `append_executions`, missed by the grep. It is called at `scripts/run_execution_probe.py:120` inside `try: ... except Exception`, which prints `*** NOT RECORDED: ... Record it by hand. ***`.

So the fourth consumer also contains the new raise and says it loudly. The build is unchanged by the correction. The skipped step was R4 step 4 (who consumes the value), which was answered by text search alone.

### Break test F72-FILL-CAPTURE-UNSCHEDULED#1
- attack the check's own claim :: `py -3.14 tools/rulings_tickets.py` on the live tree prints `CL-1017 occasion NOT_YET ... (absent)` and `CL-221 occasion NO_READER`, the real list over the real vault: `research/R-CL1036-read-rows-unreadable.md` section 8
- include files I did not write :: the shipped E2-4 run through the real harness, `py -3.14 -c "from adaptive_apex.scenarios.apex_harness import run_scenario; run_scenario('E2-4')"`, returns its ScenarioOutcome on the absent store unchanged; the AST walk found the probe consumer I had not read: `scripts/run_execution_probe.py:120`
- vary the world size :: the R-CL1017-1 gate rerun on the build, 2,000 worlds by 2 seeds, ADOPT: `scripts/mc_cl1017_occasion_reader.py`
- try the obvious fix and show it is wrong :: the obvious fix is the reader's own guard (`p.exists() and not p.is_file()`), copied per caller; it reads undecodable bytes past the owner and leaves three callers unguarded, caught by `tests/test_cl1036_read_rows_unreadable.py` (`test_plant_undecodable_bytes_read_unreadable`)
- run it where I did not write the tests :: the focused set over the changed files' consumers, 930 collected, 928 passed (cl853 PEER CL-1064, cl907 ENV): `py -3.14 tools/suite_time.py focused --paths adaptive_apex/runtime/execution_record.py adaptive_apex/governance/occasion_readers.py tools/rulings_tickets.py --scanners --run`
- reproduce on the unchanged code first :: the 14 plants run on 914ee1c8 FAIL and the 4 twins pass, before the build: `914ee1c8`
- walk it on the AST, not on a string :: every attribute call to `read_rows`, `read_executions` or `append_executions` on an imported `execution_record`, over three trees, 4 found where the grep found 3: section 13 above
