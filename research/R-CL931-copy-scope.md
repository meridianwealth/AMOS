# R-CL931 — an estate copy's own repository read everything the copier did not take as deleted, and took another branch's HEAD (F251 / CL-931, CL-950)

Session A12, worktree wt-A12, 2026-11-20. Handed as F251-COPY-ARTIFACTS-UNCOPIED by amos-assistant (batch B-9, Hussain: "2. update it because we've got 25 clusters opened up now"). CL-950 was found during this build's measurement, logged through the door (vault f38d0d98, door lines abcd91b5) and joined to this cluster.

## Route (R4)

**The claim, with its file and quote.** CL-931: in every estate copy `HC.arch.artifact_records` reads each committed record the copier did not take as DELETED. `adaptive_apex/health/benchmark.py`: `EXTRA_DIRS = ("artifacts/counterfactual", "artifacts/health_benchmark")`; `adaptive_apex/governance/git_env.py` `private_clone`: `_git(["read-tree", "HEAD"], work, env)`; `adaptive_apex/health/artifact_records.py` `working_changes`: *"Every committed record under `folder` that differs on disk from HEAD."*

1. Our own cached data: reproduced on this tree (below), 2,577 records read DELETED.
2. The failing thing's own docstring: `working_changes` promises exactly what it does; the question is right about a tree whose index claims files.
3. The provenance and its scope: `private_clone`'s docstring, *"its index read from HEAD"*, was written for CL-358 (git isolation), where the copy only needed a repository, not one that matches what was copied. **Step 3 answered**: the clone's index has the scope of the whole repository, the copy has the scope of the copier. Cause: an unbuilt intent. The copier never declared what it took, so nothing could tell git.
4. Consumers: the benchmark (`scripts/run_health_benchmark.py`), aimed plants (`scripts/run_aimed_plants.py`), `scripts/fix_blast.py`, `tests/test_health_nightly_smoke.py`. Only one nightly question reads the working tree against HEAD over an uncopied path (`artifact_records.working_changes`, the only `git diff ... HEAD` under `adaptive_apex/health/`); `backup._deleted` compares two commits, `live_stores.nightly_drift` reads `data/`, which is copied.
5. The store of what happened: the copy itself, measured.

Clause (a): no contradiction between owners. The contradiction is between the copy and its own index.

## Differential

- **G1, the question's locus**: `working_changes` cannot tell a copy's designed absence from a deletion. Fixing it there (skip absent files) would hide a real deletion in the live tree, and every other git reader of a copy keeps the defect.
- **G2, the copier's locus**: the copier takes too little. Copying every tracked artifact record costs 190 MB more per copy (4,593 tracked files, 241.8 MB, of which the two copied folders hold about 52 MB), times about 75 copies per benchmark run, and leaves research/, legend/ and the rest (1,256 more tracked paths) still reading deleted.
- **G3, the clone's locus**: the copy's repository claims files the copy was never meant to hold, and nothing declares the difference. The estate already solved this shape once: `adaptive_apex/governance/sealed_suite.py` `carry_history` marks the paths an export excluded skip-worktree, *"so their absence is declared rather than read as a deletion"*.

Separating evidence, measured: the deletions are not specific to the question's folder (3,833 tracked paths read deleted, across 15 top-level folders), and none lies inside a folder the copier takes. So the gap is the copy's index, not the question and not only the copier's reach. **G3.**

## Gap (R3)

**What is missing:** a declaration, made by the copier and honoured by the copy's repository, of what the copy took. **What the system does today in its absence:** the copy's index is the whole repository, so 3,833 tracked paths read deleted in a fresh copy of this tree, 2,577 of them committed artifact records that `HC.arch.artifact_records` reads as lost, planted or not. Its plant and its control read the same, so the question cannot be benchmarked; it is in shadow, so nothing shows.

CL-950, the same mechanism: the copy's repository does not describe the copy's code. `private_clone` clones the COMMON git dir bare, so its HEAD is the main checkout's. A copy of a worktree is judged against another branch's tree.

## Classification

Not money, not a venue order, not the universe or compliance, no §51 or §46.3 amendment, no append-only rewrite, no external send. **No new number in a decision path**: the build declares paths, and the one constant is a file name. A harness-and-health fix the engineering lane owns.

## Pre-mortem — "this failed in a month: why?"

1. A planter writes an uncopied path AFTER the clone, and git, seeing the bit, ignores it. Measured, it happened: without sparse checkout on, the reappearing twin failed (`{}.get('artifacts/other/r.json')` read None). Fixed: sparse checkout on with an every-path pattern, so git clears the bit from a present file when it reads the index. Pinned by `test_twin_an_uncopied_record_that_reappears_after_the_clone_is_read`.
2. A live record lost inside a copied folder is hidden in the copy. Avoided by DECLARING scope instead of inferring it from absence. Pinned by `test_twin_a_live_deletion_inside_the_copied_folders_still_reads_deleted`.
3. A caller that copies more than the declaration (the release gate's `_copy_artifacts`) has its extra files hidden. Avoided: only paths absent on disk are marked. Pinned by `test_twin_an_uncopied_record_present_on_disk_is_never_hidden`.
4. A later checkout or reset in a copy acts on sparse-checkout patterns. The pattern is every path (`/*`, non-cone), so a checkout restores files, never hides them.
5. A torn scope file. It declares nothing, so every absence reads deleted again: seen, never hidden.
6. A worktree's branch moves between reading the source HEAD and the clone. The clone's branch must equal the commit read; otherwise HEAD is set to the commit, detached.

## Research (graded)

| Grade | Who, and what they sell | Source | Quote | Scope |
|---|---|---|---|---|
| B | the git project, sells nothing | git-update-index, "SKIP-WORKTREE BIT", git-scm.com/docs/git-update-index | *"The primary purpose of the skip-worktree bit is to enable sparse checkouts, i.e. to have working directories with only a subset of paths present."* *"Git commands will also avoid treating the lack of such files as an intentional deletion"*. *"Note that not all git commands will pay attention to this bit, and some only partially support it."* | Our use is the bit's stated purpose. `diff HEAD` is not named, so it was measured |
| B | the git project | git-sparse-checkout, git-scm.com/docs/git-sparse-checkout | *"If the skip-worktree bit is set, and the file is not present in the working tree, then its absence is ignored."* | Same reading |
| B | the git project, maintainer Elijah Newren; the source arguing the other way | "[PATCH v2 3/5] repo_read_index: clear SKIP_WORKTREE bit from files present in worktree", 2022-01-14, public-inbox.org/git | *"there is nothing in Git that users can use to discover such files (status, diff, grep, etc. all ignore it)"*; *"any modifications users make to these files will be ignored"* | The bit hides a marked path that comes back. The fix clears the bit in sparse checkouts only, which is why sparse checkout is turned on |
| B | the git project; arguing the other way | gitfaq, "How do I ignore changes to a tracked file?", git-scm.com/docs/gitfaq | *"these don't work properly for this purpose and shouldn't be used this way."* | About hiding changes to PRESENT files, which is not this use. Only absent paths are marked |
| A | academic, ICST 2021; replicated in kind by Luo et al., FSE 2014 (read second-hand only) | Gruber, Lukasczyk, Kroiß, Fraser, "An Empirical Study of Flaky Tests in Python", arxiv 2101.09077 | *"Another 28 % were caused by test infrastructure problems"*, flaky *"due to reasons outside the project's code but inside the test execution environment"* | A test's verdict set by its environment, not its code, is a measured failure class. It covers run-to-run variation, not a check that reads the same in plant and control |
| B | Google, sells Google Cloud | Bazel, "Sandboxing", bazel.build/docs/sandboxing | *"Without action sandboxing, Bazel doesn't know if a tool uses undeclared input files"* | The nearest analogue: a partial environment declares its inputs up front |
| E | our own | what `git diff HEAD` prints for a marked absent path, and for one that reappears | no source states it | Measured below |

## Reconciliation

The code ran a whole-repository index under a partial copy. The vault (CL-931's row, and CL-358's ruling that a copy carries its own repository) intended a copy whose repository serves the nightly. The research says skip-worktree is git's own way to declare a subset, and warns that it hides a marked path that comes back. They disagree in one place: the git FAQ warns against the bit, and the update-index page recommends it. The FAQ is about hiding changes to files that are present, a different use, so the disagreement is one of scope. The maintainer's warning is real, and it was measured here and fixed with sparse checkout. The estate's own precedent (`carry_history`) used the bit without sparse checkout; its lane never writes an excluded path, so the warning does not bite there.

## Measured (own stores, this tree)

Derived from data: `research/measure_r_cl931_copy_scope.py`, a real `make_estate_copy` and `private_clone` of wt-A12.
- Before (HEAD a48124c7): `git status` in the copy read **3,833 deleted**: artifacts 2,577, research 766, BTC_DATA 212, governance 118, legend 76, legacy 36, logs 16, and 32 more. `working_changes`: **2,577, all DELETED**. Tracked paths inside the copier's folders missing: **0**. The copy's HEAD was **9b5b236a**, the main checkout's, not the worktree's a48124c7 (CL-950).
- After (this build, worktree at abcd91b5): **0 deleted**, `working_changes` **0**, **3,837** paths declared, HEAD **abcd91b5**. The 2 modified files are this build's uncommitted edits, which the copy holds. Plants after the clone: a rewrite reads REWRITE, a deletion reads DELETED, an append reads APPEND (kept), and an uncopied record written after the clone reads REWRITE.
- Cost: the copy took 16 to 19 s, the clone 12 to 19 s before and after. Option G2 would have added 190 MB to every copy.

## Simulation

No figure, threshold or policy moves, so no gate is owed. The plants are a planted run on scratch repositories, and the real-copy measurement above repeats them on this tree.

**Simulation leg (planted run):** tests/test_cl931_copy_scope.py

## Break-test (seven items)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** no fitted figure. Ten plants and twins over one fixture, and one real copy.
- **Cost differences:** none; no cost figure is read.
- **A settled ruling it re-opens:** CL-358's ruling stands: the copy still carries its own repository and the live repository is only read. `carry_history` is unchanged: an export declares no scope, so nothing is marked (`test_twin_a_folder_that_declares_no_scope_marks_nothing`).
- **An existing module it duplicates:** none. The skip-worktree act follows `carry_history`'s, and the copier's list is the one `make_estate_copy` already holds.

## Left open, stated

- `HC.arch.artifact_records` has no planter in the benchmark. The question is now benchmarkable in a copy, but no planter plants an artifact-record loss; one is a separate build.
- A tracked path the copier's `_ignore` drops inside a copied folder would still read deleted. Measured: 0 today.
- A worktree-sourced copy's HISTORY questions now read the worktree's branch. Which verdicts that moves was not measured run by run.

**Agreement:** all three legs agree on the gap: the copy's repository claims what the copy does not hold, and the remedy is a declaration, not a wider copy or a blinder question. The code had the precedent, the research names the bit's purpose, and the measurement shows 3,833 false deletions go to 0 while every planted loss still reads. They DISAGREE once: the git FAQ warns against the bit, and the maintainer's patch shows it hides a path that comes back. The measurement confirmed that hazard in our setup, and sparse checkout closes it.
