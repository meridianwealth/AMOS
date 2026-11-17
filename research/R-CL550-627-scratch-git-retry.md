# R-CL550-627: a harness's own scratch git, retried on a held file, and read as HARNESS when it cannot finish (built)

*Session A7, worktree wt-A7, F118-RELEASE-GATE-CLEARING, 2026-11-17. Rows CL-550 and CL-627, both [HARNESS], eng, no
ruling. Earlier legs: `research/R-F118-station3-2026-11-16.md` section 4 (differential and proposal) and
`research/R-CL550-627-defender-prereg.md` (the pre-registered experiment, NOT REPRODUCED).*

## Route

The claim: four gates and two tests read a git failure in their OWN scratch repository as a code RED or a crash.
Files and quotes (vault `05-build/open-items.md`, rows CL-550 and CL-627, R4 step 5, the stores):
`mc_cl368_nightly_backup` *"git ('add', '-A'): error: unable to write file .git/objects/de/f61085...: Permission
denied"*; `mc_f66_artifact_records` *"Command ['git', 'add', '-A'] returned non-zero exit status 128"*;
`mc_f21_commit_route` *"git add CLAUDE.md returned non-zero exit status 128"*; `mc_git_promotion` *"git tag ...
exit status 128"*; `test_backup` and `test_commit_guard` *"Permission denied" writing objects* (carried-set history,
`config/promotion_carried.json`). Step 2, the failing things' own code: each helper (`_g`, `git`, `World.g`) is the
harness's, and called `subprocess.run(..., check=True)` or raised `RuntimeError` on any non-zero exit. Step 4, the
consumer: `release_gates.read_run` reads any exit but 0 and `HARNESS_ERROR_RC` (70) as RED, and `red_cause` labels a
gate RED by commit, where an ERROR is labelled ENV. Only `mc_cl244_release_model.py` and `mc_f100_vault_readers.py`
exit 70 today.

## Differential

On the CAUSE (from the station-3 note; still not located): (a) on-access scanning holding a fresh file, (b) two git
processes in one scratch repository, (c) a peer holding files under the temp folder. The pre-registered experiment
(14,432 commands at about 17% load) failed zero times in either arm, so it does not separate them.

On the GAP, which is what this build needs:
- (i) the gates mis-READ a harness failure (they report it as RED): supported, by the code above.
- (ii) the gates cannot FINISH under a transient hold, because git's own retry is short: supported. Git for Windows
  retries a rename refused for `ERROR_ACCESS_DENIED` or `ERROR_SHARING_VIOLATION` with `delay[] = { 0, 1, 10, 20, 40 }`
  ms (compat/mingw.c, `retry_ask_yes_no`, read 2026-11-17), about 71 ms in all, then asks "Should I try again?",
  and with no terminal and no `GIT_ASK_YESNO` the answer is no.
- (iii) the code under test is at fault: refuted for these six. The failing calls are all the harness's helper calls
  (`World.g`, `_g`, `git`), never `commit_guard`, `safe_commit`, `promotion` or the backup module's own git.

(i) and (ii) both hold, and they need different mechanisms.

## Gap

Missing: (1) any tolerance in a harness's own scratch git for a held file beyond git's 71 ms, and (2) any way for a
gate to say "my harness failed, no check was decided". Today a held file anywhere in a run of thousands of git calls
turns the whole gate RED or into a crash, on code that is correct, and the close and the promotion read that as a code
regression; the promotion can only carry the node by name, forever, because nothing ever turns it green.

What the mechanism does that the check does not require: the retry lets the gate REACH its verdict under load (the
check only requires that a failure is not read RED), and the retry is limited to the four texts of a held file, so a
second git in the same repository (`index.lock': File exists`, differential (b)) and every other failure still fail
as before. Every retry is printed, so a retried run is never silent.

## Classification

Eng, no ruling. No money, venue, universe or compliance path. No section 46.3 or 51 act: no gate's check, threshold,
plant or verdict rule changes; only how the harness's own git is run and how a harness failure is reported, through
the code CL-449 already ruled (`HARNESS_ERROR_RC`). The new numbers (`SCRATCH_RETRY_DELAYS_S`) are in a test harness,
not a decision path.

## Pre-mortem

1. The hold lasts longer than 7.5 s. The gate then exits 70 and reads ERROR, attributed ENV: still FAIL on the close,
   but named correctly. Stated as a LIMIT; the carries stay until a promotion under load reads the gates GREEN.
2. A real defect in the code under test produces one of the four texts. Not possible through this path: only harness
   helpers call `run_scratch`, and `test_twin_the_code_under_tests_own_git_failure_is_not_converted` holds a plain
   `CalledProcessError` unconverted for every gate.
3. The retry hides (b), two gits in one repository. `index.lock': File exists` is not a mark, pinned by
   `test_a_second_git_in_the_same_repository_is_not_retried`.
4. A retried `git commit` or `push` half-landed before failing. git's ref update is the last, atomic step, so a
   failed attempt left no ref; a second attempt that finds nothing to commit exits 1, which is not a mark, and fails
   loudly rather than being read as success.
5. The cause is (c), a peer deleting files. A retry does not help, and the gate reads ERROR (the honest name).

## Graded sources

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A (primary code) | Git for Windows, `compat/mingw.c` (`retry_ask_yes_no`, `mingw_rename`, `is_file_in_use_error`), read 2026-11-17 | git itself treats access-denied and sharing-violation on rename as "file in use", retries for about 71 ms, and gives up when no one can answer | A held file is a known, transient failure class, and git's own budget is short |
| B | Atlassian knowledge base articles on antivirus and git on Windows (a vendor documenting failures of its own git products) | On-access scanners lock fresh files and break git writes | Shapes (a); not a cause here (station-3 note) |
| B | Microsoft's Dev Drive and Defender performance-mode documentation (Microsoft documenting its own scanner) | On-access scanning of developer write paths delays file operations enough that Microsoft ships a mode to defer it | Shapes the delay budget being seconds, not milliseconds |
| A (the other way) | Luo, Hariri, Eloussi and Marinov (2014), FSE, "An Empirical Analysis of Flaky Tests"; Parry, Kapfhammer, Hilton and McMinn (2021), TOSEM, "A Survey of Flaky Tests" | Rerunning failures masks real faults, and retries hide concurrency bugs | Accepted as the binding constraint: the retry is per git call in the harness only, never a re-run of a check, a failure outside the four texts is never retried, and (b)'s text is excluded |

Decided on A: git's own design names the failure class and its retry; the flaky-test literature bounds where a retry
may sit. B shaped the budget.

## Reconciliation

The code ran a harness's git with no tolerance and read every failure RED. The vault (CL-449's ruling) already says a
gate whose own harness failed exits 70 and reads ERROR, and only two gates did. The research says the failure class
is transient and git's own budget is short, and that retries must never wrap a check. They disagree only on the cause,
which no leg locates; the build does not need the cause, and the note does not pick one.

## Measured

Measured on this tree (Git for Windows 2.53.0.windows.1). Holding `.git/index` open during `git add` gave exit 128,
*"fatal: unable to write new index file"*; holding `.git/refs/heads/main` open during `git commit` gave exit 128,
*"fatal: couldn't set 'refs/heads/main'"*. Those two texts and the two the CL-550 record quotes are
`TRANSIENT_MARKS`. `tests/test_cl550_scratch_git.py`, 13 tests: the plant holds a REAL `.git/index` and shows a plain
call exit 128 with a mark and `run_scratch` finish after one retry; the twin runs once with no retry and no log line.
On a `git archive` export of HEAD ebd07830 all 13 fail (no mechanism), and with the build all 13 pass. With
`test_backup`, `test_commit_guard` and `test_git_env_census`: 69 passed (47 collected in the first two before and
after their helper edits).

The four gates with the build, run AT THE SAME TIME on this tree (2026-11-17, so each ran beside three git-heavy
peers): `mc_git_promotion` GREEN 6 of 6 invariants in 598 s; `mc_cl368_nightly_backup` GREEN 7 of 7 in 851 s;
`mc_f66_artifact_records` GREEN, 5 of 5 plants with every twin GREEN, in 891 s; `mc_f21_commit_route` GREEN, 5 of 5
plants RED, in 1,034 s. Each printed zero `SCRATCH GIT RETRY` lines: no hold occurred, so these runs show the build
breaks nothing and do NOT show the retry rescuing a live run; that is the plant's job, and the promotion's under load.
`mc_s28f_worktree_tool`, carried under CL-627 for a TIMEOUT only, is not touched: a timeout is load, under addendum
984's budgets, and this build does not claim it.

## Simulation

A policy moves (the retry series), so a simulation was considered. The hold-duration distribution is not measured:
the pre-registered experiment produced zero holds in 14,432 commands, so a Monte Carlo over hold lengths would rest on
an invented distribution and could only restate its own assumption. The simulation leg is instead the real-git plant
above, on the real failure signature, and the four gates re-run with the build (results below). Scenario coverage
against the research: the held-file class (git's and the vendors' sources) is covered by the plant, the
concurrency class (the flaky-test literature) by the `index.lock` test, and masking a real fault by the twins.

## Break-test

Reused holdout: none, no data is fitted. Hindsight labels: the marks were chosen from failures already seen; a new
held-file text would not be retried and would read RED as today, the old behaviour, never worse. Small N per cell: the
cause is unlocated (N = 0 holds measured), which is why the build does not depend on it. Uncounted trials: one
experiment (pre-registered), one hold measurement, one plant run on HEAD, one with the build. Cost differences: up to
7.5 s per held call, inside every gate's budget. A settled ruling re-opened: none; CL-449's `HARNESS_ERROR_RC` is used
as ruled. An existing module duplicated: none; `git_env` is the one git environment (CL-358), and the retry lives
there, beside `scratch_env`. `mc_f100` and `mc_cl244` keep their own exits.

**Agreement:** the three legs agree on the gap and on both mechanisms, and disagree only on the cause, which stays
not located and is not needed by the build. The carries stay until a promotion under load reads these nodes GREEN.
