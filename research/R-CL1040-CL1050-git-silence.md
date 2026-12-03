# R-CL1040-CL1050 — the done index reads git's silence as silence, and a status word between BUILT and its date

Session A5, worktree wt-A5, 2026-12-03. Cluster F22-HARNESS-HYGIENE, rows CL-1040 and CL-1050 (both eng, needs_ruling no; vault rows `05-build/open-items.md`, logged by A7 and amos-assistant). File: `adaptive_apex/governance/done_index.py`.

## Route

**CL-1040.** The claim: `adaptive_apex/governance/done_index.py` `_never_held` at faff6188: *"log = _path_log(rev) / if log is None: return not _git("log", "-1", "--format=%h", rev, "--", rel)"*, and `_git_rc`: *"(None, "") when git could not be run or timed out"*. `_git` drops the return code, so a timeout reads as an empty history. `_held_at` caches its empty `ls-tree` answer in `_TREE_CACHE`. `_blamed_commits` caches an empty blame in `_BLAME_CACHE`, and `_survives` caches an empty `rev-parse` in `_FULL_CACHE`.
- Step 2, the module's own docstring, answers it. CL-101's rule: *"A COMMIT VERIFIES A CLAIM ONLY IF SOMETHING IT WROTE IS STILL IN THE REVISION BEING GRADED"*. CL-160's rule: the never-held test is *"an IMPOSSIBILITY, not a likelihood"*. Both are claims about what git SAID. Reading a silence as "never held" contradicts the module's own stated basis, which is clause (a): two owners disagree.
- Step 5, the store: A7's measurement in the row (HEAD c43f4339, 1 failed / 171 passed under `suite_time.py focused`; it passes alone).

**CL-1050.** The claim: `BUILT_DATE = re.compile(r"\bBUILT\s+(\d{4}-\d{2}-\d{2})\b")`. Step 5, the store: three shared reds (CL-729, L10, CL-813), each cleared by rewriting the cell rather than by a code change (vault cbd4b4a1, 9bcd079, 7f470d7c).

## Differential

CL-1040, three candidates:
1. **Load makes the 30 s timeout fire and the empty answer is read as history.** Chosen: alone the test passes, it fails only under parallel load, and `git log --name-only` takes 0.8 s unloaded.
2. **An index lock error (rc 128) on a concurrent write.** Not separated by the row (its LIMIT). The build treats a non-zero exit as silence only where the question cannot legitimately fail: the graded revision's `ls-tree` and history. Both causes are covered there.
3. **A real history defect (a file truly absent).** Refuted: `scripts/mc_cost_block_symbol_ns.py` is tracked and clean (last commit 948fce99), and the same test passes on the same HEAD unloaded.

What separates 1 and 2 from 3: the result changes between runs on one HEAD, and a real history does not.

CL-1050: either the regex, or a cell outside the reader's grammar. The grammar (`declared_state`) already reads the lead word BUILT. Only the date regex refuses the form, so the gap is the regex.

## Gap

- **CL-1040:** no state for "git did not answer". With none, the grader turned load into a refusal (CLAIMED-UNCOMMITTED, CLAIMED-NOT-VERIFIED) and cached the empty answer for every later row of the index.
- **CL-1050:** no reading of a date with a status word between it and BUILT. With none, the row read as an undated BUILT claim, which is a false done and red for every peer.

## Classification

Engineering. No money, venue, universe or compliance act. No amendment, append-only rewrite or external send. The one new number is none: the 30 s timeout is unchanged. A new verdict STATE is added on the ROW_UNREADABLE precedent (L08 / CL-107), which already excludes an ungraded row from `claimed()`.

## Pre-mortem

- (a) A non-zero exit that is legitimate (blame of a deleted path, rev-parse of a vault commit) gets read as silence. That would downgrade real CL-101 refusals. Guarded: there only a timeout or a failure to run counts.
- (b) A refusal hides as GIT-UNANSWERED forever on a machine where git always times out. The tool prints the count and the rows, never omits them, and a re-grade clears them.
- (c) The regex starts reading prose as a status word. Guarded: only upper-case words; "BUILT by A5 on <date>" still dates nothing (twin).

## Research

No external source changes this. It is the module's own rule applied to a reader that broke it (R4 clause (a)), and a read-only grammar fix. Graded by the build method:

| Grade | Source | Finding |
|---|---|---|
| D | `done_index.py` CL-101 and CL-160 docstrings (our own ruled record) | a refusal rests on git's answer |
| A | git-blame, git-ls-tree, git-rev-parse documentation, exit status (the tool's own specification) | `ls-tree` of a valid revision exits 0; `blame` of a path absent at the revision and `rev-parse --verify --quiet` of an unknown ref exit non-zero by design, so a non-zero exit is not silence there |
| A | Śliwerski, Zimmermann & Zeller 2005, already cited by CL-160 | an impossibility test needs the evidence read, not its absence (the argument the other way: treating unknown as absent is the cheap default the paper's SZZ users take, and it is the source of their false positives) |

## Reconciliation

- **Code** (what runs): silence is read as an answer, and the failure is cached.
- **Vault** (what was ruled): CL-101 and CL-160 say a refusal rests on git's answer.
- **Research:** the exit-status semantics differ per command.

Why they disagree: an unbuilt intent. The CL-101 rule was written for git's answers, and the reader never distinguished the no-answer case. Reconciled: count no-answer per row; refuse only on an answer; never cache a failure.

## Measured on this tree

- Live vault 1662439: the form `BUILT <WORD> <date>` appears 3 times (`BUILT PROVISIONAL 2026-12-03` x2, `BUILT PROVISIONAL 2026-12-02` x1; rows CL-729 and CL-1050's own text). Every one now dates.
- Plants on faff6188's code: 8 of 16 nodes RED. These are the three silence plants, the cache plant, the tool tally plant, the accessor twin (it imports the new names), and the three CL-1050 forms. The cache plant needed a row that verifies when clean ("BUILT 2026-10-05"). On the misdated row both runs graded the same refusal, so the first draft could not go red; this was found by running it.

## Simulation

None: no figure, threshold or policy moves. The 30 s timeout is unchanged. The change is a state and a grammar.

**Simulation leg (planted run):** tests/test_cl1040_cl1050_git_silence.py

## Break test

- **Reused holdout:** none, no data.
- **Hindsight labels:** none.
- **Small N:** the CL-1050 form has 3 live instances, which is enough to show it, not to size anything.
- **Uncounted trials:** none.
- **Cost:** none.
- **A settled ruling it re-opens:** none; it applies CL-101.
- **An existing module it duplicates:** none; `_git_rc` already returned None on a timeout and nothing read it.

## Agreement

**Agreement:** the code's own docstrings, the git documentation and the measurement agree that the refusal must rest on an answer. The only disagreement is the code's behaviour under load, and that is the gap.

## What it does that the check does not require

- Every git read in a row's grading counts as an answer or not, not just `_never_held`: blame, rev-parse, the subject, ref resolution and `git status`.
- No failed answer is cached for later rows.
- The tool's tally and listing name the rows git did not answer.
