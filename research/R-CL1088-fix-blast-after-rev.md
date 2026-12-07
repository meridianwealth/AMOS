# R-CL1088: fix_blast cannot isolate one landed commit, and its revision copy reads the wrong tree's names (F20 / CL-1088, CL-1101, session A10, 2026-12-07)

Hand: F20-HEALTH-ESTATE, rows CL-1088 (dispatched from batch B-2026-12-05a, Hussain "yes"; moved from A8) and
CL-1101 (logged by A10 through the door 2026-12-07, from A8's code read relayed by amos-assistant, reproduced
before logging). Claim: A10 / F20 on `scripts/fix_blast.py`, `tests/test_fix_blast.py`, at 0ba5bb7e.

## Route (R4, in order)

**The claim, with its file and quote.** Vault `05-build/open-items.md` row CL-1088: *"`scripts/fix_blast.py`
cannot isolate ONE commit on the shared trunk: its AFTER tree is always an estate copy of the working tree
(bm.make_estate_copy(REPO, ...)), never a named revision"*.

- Step 1 (our own data). The row's evidence: A6's blast `--base 8157d7a5` run after build a3a080b5 landed
  (`artifacts/fix_blast/cl1073_2026-12-04.json` in wt-A6, untracked) listed peer modules as differing code.
  Measured on this tree, 2026-12-07: `git rev-list --count 8157d7a5..a3a080b5` = **24** commits, and
  `changed_files('8157d7a5', 'a3a080b5')` = **27** code files; the build's own `a3a080b5^..a3a080b5` = **4**.
- Step 2 (the failing thing's own docstring). `scripts/fix_blast.py` lines 10-13 at 0ba5bb7e: *"BEFORE the
  tracked files as they are at a git revision ... AFTER the working tree as it is now."* The tool says what it
  does; the defect is that nothing else is offered. **The step that answers: 2.** The code's `main()` reads
  `make_before(REPO, before_dir, args.base, ...)` and `bm.make_estate_copy(REPO, after_dir)`, no `--after`.
- Step 4 (who consumes it). FIX_DRILL step 18 asks a builder for `scripts/fix_blast.py` ("nothing else
  moved"); `tests/test_fix_blast.py` reads the newest artifact's moved questions against the newest addendum.
  Neither can attribute a move to one commit when AFTER is the tip.

**CL-1101, routed the same way.** A8's read (relayed 2026-12-05): `tracked_at` *"lists root *.py, *.yaml and
*.txt with git ls-files on the WORKING TREE, then git archive REV over those names"*. Step 2's code at
0ba5bb7e: `subprocess.run(["git", "ls-files", "-z", "--", "*.py", "*.yaml", "*.yml", "*.txt"], cwd=REPO, ...)`,
then `["git", "archive", "--format=tar", rev, *roots]`. Reproduced on this tree before logging:
`tracked_at('b0ee3059^', scratch, False)` printed *"fatal: pathspec 'amos_health_checker_v10.yaml' did not
match any files"* and raised CalledProcessError, exit 128. Its mirror: `throwaway_phase_eight.py` is a root
file at `b0ee3059^` deleted since (`git diff --name-status --diff-filter=D b0ee3059^ HEAD`), so a copy at that
revision silently lacked it. **A third instance found by the plants:** `CODE_DIRS` are archived by name
whether or not the revision has them; a revision without `scripts/` fails the same way.

## Check what exists

`tools/capability_inventory.py --check` was not needed beyond the file itself: the AFTER builder already
exists. `make_before(live, dest, rev)` builds a copy whose code is any revision's over tonight's stores (A8's
note 1); the AFTER side reuses it. No second builder is written.

## Differential

1. **The AFTER side has no revision option** (CL-1088's reading). Predicts: a blast with `--base build^` run
   on the tip still lists peers' files. Measured: 27 files over 24 commits vs 4 for the commit alone.
2. **The base is merely chosen badly** (a builder error, no code gap). Predicts: a well-chosen `--base` fixes
   it. Refuted: after safe_commit fast-forwards the worktree to the tip, no `--base` excludes the peers'
   commits that sit between the build and the tip, because AFTER is the tip.
3. **The noise floor (CL-1068).** Predicts the same 111 moves whatever the base. Distinct: CL-1068 is closed
   in code (3cef024a) and is about the copies' stores; this is about which code each side carries.

Separating evidence: (2) cannot isolate because the AFTER tree is fixed; only (1) predicts the measured 27 vs 4.

## Gap (R3)

**Missing:** a way to name the AFTER side of a blast as a revision, built exactly as the BEFORE side is, and a
revision copy whose file list is that revision's. **What the system does today:** a blast compares a base with
whatever the working tree holds, so a landed commit's blast on a moving trunk carries every peer commit after
it; and a base older than a root file's birth cannot be blasted at all.

**What the mechanism does that the check does not require:** the artifact records `after` and `after_sha`, so
a reader of any blast, old or new, can tell a pinned comparison from a working-tree one (null = working tree),
and `code_files_differing` for a pinned pair is the commit's own list, with no untracked files mixed in.

## Classification

Tooling of the health estate. No money, venue order, universe, compliance, §51/§46.3 amendment, append-only
rewrite, external send, or new number in a decision path. Engineering; no ruling.

## Pre-mortem

Assume it failed in a month. (a) Builders keep running the bare default and cite the tip: the default is
unchanged by design, so the fix only helps those who pass `--commit`; the addendum and this note say how.
(b) A merge commit's `^` is its first parent, so `--commit MERGE` blasts the whole merged branch; recorded
here as a limit (the trunk is linear under safe_commit's fast-forward, so it has not arisen). (c) The pinned
AFTER omits a builder's uncommitted edits; that is the point, and the working-tree default remains for a
pre-landing blast. (d) An interaction effect between the commit and peers' later commits is not seen by a
commit-alone blast (the contrary source below); the nightly on the tip still sees it.

## Research, graded

| Grade | Source | Read | What it settles here |
|---|---|---|---|
| A | Zeller 1999, "Yesterday, my program worked. Today, it does not. Why?", ESEC/FSE 1999 | CITED, NOT QUOTED (not re-read this session) | a failure-inducing change is isolated by comparing two pinned program versions, not a version against a moving one; the method behind `--base SHA^ --after SHA` |
| B | git's own manual (git-archive, git-ls-tree, git-diff), git-scm.com; the project sells nothing | behaviour confirmed by our own runs below rather than by quotation | `git ls-tree --name-only REV` lists a revision's own top-level entries; `git archive REV <path>` fails on a path the revision lacks (our run: exit 128, "pathspec did not match") |
| E | the contrary case: a commit can pass alone and still move a question only in combination with later commits (an interaction, "semantic merge conflict") | chosen a priori, not measured | a commit-alone blast is not the whole story; the working-tree and tip blasts stay available, and the nightly runs on the tip |
| D | this tree, 2026-12-07: 8157d7a5..a3a080b5 = 24 commits, 27 code files; a3a080b5 alone = 4 | derived from data | the size of the misattribution the row describes |

## Reconciliation

Code (what runs): AFTER is always the working tree; the revision copy takes root names from the working tree's
index. Vault (what was ruled): CL-1088 asks for `--after <rev>` (batch B-2026-12-05a, Hussain "yes"); CL-1101
logged from A8's read. Research: comparing two pinned versions isolates a change (Zeller). They agree. Where
they disagree: the docstring said BEFORE is "the tracked files as they are at a git revision", which the code
did not keep for root files (an unbuilt intent: the CL-1068 root-file list was written against the working
tree only, and no test used a base older than a root file).

## Own measurement (measured on this tree)

Measured 2026-12-07 on wt-A10 (trunk cb2348b8) with the build: `changed_files('8157d7a5', 'a3a080b5')` = 27
files; `changed_files('a3a080b5^', 'a3a080b5')` = 4 (`adaptive_apex/alerts/rules.py`,
`adaptive_apex/governance/backup.py`, `adaptive_apex/governance/backup_verdict.py`,
`tests/test_cl1073_backup_refusal_told.py`); `sides(None, None, 'a3a080b5')` = (`a3a080b5^`, `a3a080b5`);
`tracked_at('b0ee3059^')` succeeds with 784 files, `throwaway_phase_eight.py` among them (HEAD: exit 128).

## Built

`scripts/fix_blast.py`:
* `tracked_at`: names from `git ls-tree -z --name-only REV` (CODE_DIRS only where the revision has them, root
  `*.py/*.yaml/*.yml/*.txt` from the revision), never the working tree's index (CL-1101).
* `--after REV` builds AFTER with `make_before` from that revision; `--commit SHA` = `--base SHA^ --after SHA`,
  refused with `--base` or `--after`; an unresolvable revision exits 2 before any copy (`sides`, `rev_sha`).
* `changed_files(rev, after)`: with a pinned AFTER, `git diff --name-only rev after` only, no untracked list.
* the artifact carries `after` ("working tree" or the revision) and `after_sha` (null for the working tree);
  the headline prints `base -> after_sha`; `basis` names which.

## Planted run

**Simulation leg (planted run):** tests/test_cl1088_fix_blast_after_rev.py

9 tests on a throwaway git repository (four commits: base, the build, a peer commit adding a root file and
deleting another, then an uncommitted edit and an untracked file). On HEAD 0ba5bb7e (trunk cb2348b8): 8 failed,
1 passed (the working-tree twin of `changed_files`, unchanged by design). Failure reasons on HEAD: git archive
exit 128 on a root file or a CODE_DIR the revision lacks; `changed_files` takes no AFTER; `sides` absent;
`KeyError: 'after'` (the artifact records no after side). On the build: 9 passed. No figure, threshold or policy
moves, so no `scripts/mc_` gate is owed (FIX_DRILL step 13 applies where one does).

Focused set (`tools/suite_time.py focused`, 6 files: test_cl1068_fix_blast_copies, test_cl1088_fix_blast_after_rev,
test_cl993_benchmark_live_stores, test_f105_money_path_root, test_fix_blast, test_shell_law): before (HEAD's
fix_blast, the 5 existing files) 116 collected, 116 passed; after 125 collected, 125 passed.

## Break-test before adopting

reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none apply (no
statistical selection, no cost). A settled ruling it re-opens: none; CL-1068's one-builder rule is kept (AFTER
is built by the same `make_before`). An existing module it duplicates: none; `make_before` is reused, not cloned.

**Agreement:** the store reading (27 files over 24 commits vs the commit's own 4), the code reading (AFTER fixed
to `make_estate_copy`; root names from `git ls-files`) and the planted run (8 RED on HEAD for the reasons named,
9 green on the build) agree. They disagree with the docstring's "BEFORE: the tracked files as they are at a git
revision", which the code did not keep for root files; recorded above. Not yet measured: a real `--commit`
blast (about 5.8 hours); per Hussain's 2026-12-04 word (CL-1068) nothing waits on it.
