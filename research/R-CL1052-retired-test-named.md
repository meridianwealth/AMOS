# R-CL1052: check T reads a deleted test as a wrong name

Cluster F38-REJUDGE-DIAL-RACE, row CL-1052. Session A2, 2026-12-03.
* Logged through the door: vault 25258015, door lines c6b028d1.
* Moved from F91 into F38 on amos-assistant's word (2026-12-03), because it is the cause of F38's reopen and joining
  F91 would stale A14's queued close.

## Route (R4)

**The claim, with its file and quote:** `adaptive_apex/governance/handoff_check.py`, `_tests_static`:
* the test: *"missing = [t for t in sel if not exists(t)]"*;
* the failure: *"declared test file(s) that do not exist: ... - a wrong name is named, never read as 'no tests
  ran'"*.

Since CL-1000 (c499d622), `_files_line_tests` reads a `FILES.` line too.

**How each step of R4 answered:**
* **Step 1, our cached data:** `data/governance/assignments/assignments.jsonl` holds the nightly's `reopened` event
  for F38 on 2026-12-01 (head fe361e0a). Its T reads: *"declared test file(s) that do not exist:
  ['tests/test_cl135_dial_seed.py']"*.
* **Step 2, the docstring:** it separates a WRONG name from "no tests ran". It has no reading for a name the build
  retired.
* **Step 5, the store of what happened:** `git log --diff-filter=D -- tests/test_cl135_dial_seed.py` returns
  f9f3313c, CL-724's build, which retired the file on purpose. Addendum 1237's FILES line reads
  `tests/test_cl135_dial_seed.py` (deleted).

By clause (a), two owners contradict each other: the addendum records a deletion, and the checker reads the same
name as wrong. That contradiction IS the finding.

## Differential

1. **The checker has no reading of a deliberately retired test.** This is separated by git: the deletion is
   recorded at f9f3313c, and the file existed before it.
2. **The addendum is wrong to name a deleted file.** Ruled out:
   * the line is true;
   * the ledger is append-only, so it cannot be cured;
   * the drill (step 17, R3) asks a build to retire a pinned test by identity and say so.
3. **CL-1000 is wrong to read `FILES.`.** Ruled out: CL-1000 is right (490 addenda use `FILES.`). It exposed the
   gap; it did not create it. A `FILES:` addendum naming a deleted test fails the same way.

## Gap

Check T has no reading of a test file the record deleted on purpose. In its absence:
* every build that retires a test by identity, and names it on its FILES line, fails T at the close;
* the nightly reopens the hand once it has CLOSED;
* the append-only addendum can never cure it.

## Classification

Not a parked class. It is a reader fix in governance tooling: no money, order, universe or compliance, no
amendment, and no new number in a decision path.

## Pre-mortem

Assume the fix failed within a month. Why?
1. **A test deleted by MISTAKE now passes T silently.** Mitigated:
   * it is not silent, because T's detail names each retired file and the commit that deleted it;
   * the deleting commit is itself a landed, reviewed commit (S2's concern is a deletion nobody sees).
2. **A wrong name that git happens to know** (a file deleted long ago, then named by typo-free mistake) reads
   retired. Accepted: the name is real and the deletion is on record and named. The verdict says exactly that.
3. **git fails** (no repo, a shallow clone). `_deleted_at` returns None, so the file stays a wrong name and T fails
   closed, as before.
4. **The selection becomes empty** after dropping retired files. T still reads *"no test reaches"*; a test pins it.

## Research

| Grade | Source | Quote | Scope |
|---|---|---|---|
| A | git-log documentation (primary documentation, sells nothing), `--diff-filter`. git-scm.com/docs/git-log | *"Select only files that are Added (A), Copied (C), Deleted (D) ..."* | git records a deletion as a first-class change, so "retired on purpose" is a fact we can read, not a parse of prose like "(deleted)". |
| A | pytest, exit codes (primary documentation, sells nothing). docs.pytest.org/en/stable/reference/exit-codes.html | *"Exit code 4: pytest command line usage error"*. Naming a missing path is a usage error. | A deleted file must leave the run selection: running it cannot pass or fail a test, it only errors. |
| **Argues the other way:** our own rule | CLAUDE.md S2 | *"A pass count cannot detect a deleted test."* | It argues that a deletion must never pass quietly. The fix keeps it visible: it is named with its commit in T's detail and never counted as a pass. |

**Simulation leg (planted run):** `tests/test_cl1052_retired_test_named.py`.

## Reconciliation

* **Code:** T treats every absent name as wrong.
* **Vault:** CL-724's row and addendum 1237 record the retirement.
* **Research:** git records deletion as a fact, and pytest cannot run a missing path.

**Agreement:** the three agree once T reads git's record of the deletion. The disagreement was a reader written
for typos, which met a retirement after CL-1000 widened what it reads.

## Measured on this tree's stores

The ledger's addenda were read through `_files_line_tests`, read-only, on 2026-12-03:
* 601 name tests on a FILES line;
* 3 name a test absent from disk (1214, 1223, 1237), all `tests/test_cl135_dial_seed.py`;
* only 1237 is a cluster's newest addendum.

F38 is therefore the one live victim. `tools/handoff_check.py F38-REJUDGE-DIAL-RACE --no-tests` at c6b028d1 with
the fix reads: *"T 53 test file(s) selected, NOT RUN; retired on purpose, not run (CL-1052):
tests/test_cl135_dial_seed.py (deleted at f9f3313c)"*.

## Break test (drill step 14)

* **Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences:** none apply. No figure
  is fitted.
* **A settled ruling it re-opens:** none. S2 is kept (see Research) and CL-1000 stands.
* **An existing module it duplicates:** none.
  * `capability_inventory --check "deleted test"` found no module.
  * `backup._deleted` counts deletions between two commits for the backup, not per path in HEAD's history.

## Build

`adaptive_apex/governance/handoff_check.py`:
* `_deleted_at(path)` returns the deleting commit in HEAD's history;
* `retired_tests(sel, exists_f=, deleted_f=)` returns (kept, {retired: sha}). It calls git only for an absent file;
* `verify` drops the retired files from the selection, records `retired_tests`, and appends them to T's detail.

**What the mechanism does that the check does not require:**
* the deleting commit is named, so S2's visibility holds;
* the run selection never hands pytest a deleted path, which would error the run;
* the reading comes from git's record, not from the word "(deleted)", so it holds for any spelling of the line.

**Plants:** `tests/test_cl1052_retired_test_named.py`, 5 tests.
* On HEAD c6b028d1, 4 are RED. Plant 1 fails with the nightly's own words, *"declared test file(s) that do not
  exist: ['tests/test_cl135_dial_seed.py']"*.
* The twin (a name git never knew still fails T) is GREEN on both commits.
* With the fix, 5 passed.
