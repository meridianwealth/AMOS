# R-CL173 — the stager's evidence check reads the shared index: wrong tree, or wrong verdict? (F48-CITED-EVIDENCE-UNSTAGED)

Session A8, worktree wt-A8, 2026-11-13. Base f31478c2. Row CL-173 (vault
`05-build/open-items.md`), cluster F48-CITED-EVIDENCE-UNSTAGED
(`tools/fold_clusters.py`, rows 148 and 173). CL-148 was built in addendum
658; this note is CL-173 alone.

## 1. Route — R4, in order

**The claim, with its file and quote.** CL-173: *"The ledger stager's
cited-evidence check asks the SHARED INDEX whether a cited file is held by a
commit, never HEAD, so a file ALREADY COMMITTED refuses the whole ledger
commit whenever the index lacks its entry"* and *"Both are false where the
basis is in HEAD"*. The code it names is
`adaptive_apex/governance/ledger_stage.py` `evidence_not_in_commit`:
`ignored, in_commit = set(ignored), set(index)` and the skip test
`if rel in ignored or rel in in_commit or (number, rel) in seen:`, where
`in_head` is used only for `debt`.

1. **Our own cached data.** Read at f31478c2: the quoted lines are still
   there, unchanged since 03991734 (2026-10-08). The claim's mechanism stands.
2. **The failing thing's own docstring.** `ledger_stage.py`'s F48 section:
   *"judges each against the INDEX plus the paths about to be staged"*. It
   names the index as the tree on purpose, and gives no reason.
3. **Provenance and its scope.** The index was chosen by F48 for
   `tools/stage_ledger.py`, whose docstring says *"It never commits"*. It
   stages the shared index, and the commit after it is a plain `git commit`
   of that index.
4. **Who consumes the value. THIS STEP ANSWERS, and it contradicts the row.**
   Two consumers:
   - `tools/stage_ledger.py` feeds a plain commit, and git commits the index
     (§3, source 1). A cited file that HEAD holds and the index lacks is a
     staged DELETION, and the commit WOULD NOT HOLD IT: it would remove it.
     For this consumer the index is the right tree and refusing is right.
     What is false is the reason (*"its owner commits them first"*) and the
     remedy (*"--allow-unstaged-evidence"*). For a named peer, the code put
     the citation in `allowed` and PASSED, so the commit deleted the basis
     while recording it as merely uncommitted. That is the defect in the
     direction that damages the record.
   - `tools/safe_commit.py` `ledger_reasons` commits HEAD plus its own paths
     from a private index, and already passes `index=in_head` (built in
     5ddcc9b, which names CL-173 in its docstring). A stale shared index
     cannot decide its verdict. It never met the defect.
5. **The store that records what happened.** Git history, read now (§8):
   843 of 843 first-parent ledger commits since the route's adoption carry
   `Commit-Route: safe_commit`.
6. **The ledger.** The addendum that adopted the route (5ddcc9b) says
   *"CL-173's shared-index defect does not arise on this route"*. It settles
   the route and leaves the stager and the library default as they were.

R4 clause (a) applies: the row's reading ("wrong tree") and the consumer's
reading ("right tree, wrong class") contradict each other, and that
contradiction IS the finding.

## 2. Differential

- **D1 — wrong tree** (the row's reading). The check should judge
  HEAD ∪ index ∪ paths, so a cited HEAD file is always "held".
- **D2 — right tree for an index commit, wrong verdict CLASS.** A cited HEAD
  file absent from the index is one the commit would delete. It must be
  refused for everyone, named or not, with the restore as its remedy.

**The evidence that separates them** is what a plain commit from that index
produces. Reproduced in a temporary repository
(`tests/test_f48_cited_evidence_unstaged.py`
`test_cl173_plant_a_named_peer_cannot_carry_a_cited_file_the_index_deletes`):
after `git rm --cached`, the commit's tree lacks the file. On 2026-10-09 the
row itself says *"a plain git commit by any of fourteen live sessions would
have DELETED those 20 committed files"*. Under D1 that commit passes. The
sim's plant `--plant-head-skip` is D1, and it is RED (§8). **D2 holds.**

## 3. Gap (R3)

**Missing:** a verdict class for "this commit would delete committed
evidence", distinct from "this evidence was never committed", with its own
remedy and no `--allow-unstaged-evidence` exemption. Also missing: the
stager naming the OTHER staged deletions a plain commit would carry, which
is the larger hazard the row records (20 files).

**What the system does today without it:**
- An own addendum is refused with the wrong remedy (*"pass them as paths"*,
  which happens to restore it).
- A peer's addendum is refused with a false reason (*"its owner commits them
  first"*).
- A NAMED peer's addendum PASSES, and the plain commit deletes the cited file.

The library's `index=None` default reads the shared index for any future
caller without saying it is only right for index commits.

**What the mechanism does that the check does not require:**
- it names every uncited staged deletion too, as advice;
- it documents the `index` parameter as "the tree the commit will have", so
  a caller committing HEAD plus paths knows to pass HEAD's tree;
- it re-proves the deletion class after the add, beside the existing
  `allowed` comparison.

## 4. Classification

Governance tooling: one refusal class in a staging proof. No money, no venue
order, no universe or compliance change. No §51 or §46.3 amendment, no
append-only rewrite, no external send. No NEW NUMBER in a decision path: the
sim's weight for the new kind is a test-world parameter (R1, chosen a
priori, §8). **Within the delegation interval. Not parked.**

## 5. Pre-mortem — "this fix failed in a month: why?"

1. **A caller passes `index=None` while committing HEAD plus paths.** It
   would then refuse a stale-index deletion the commit does not make: a
   false refusal, never a false pass. The docstring names the rule;
   `safe_commit` already conforms, pinned by
   `test_cl173_the_commit_routes_tree_cannot_be_refused_by_a_stale_index`.
2. **A deliberate deletion of a cited file** (a file retired in the same
   commit as the addendum that says so). The stager refuses it unless the
   path is passed. A passed path is in `also_staged`, so it counts as "in the
   commit" and is not refused. That is the existing F48 semantics: the
   caller has declared it. Not made worse.
3. **The foreign-deletion advisory is ignored.** It is advice, not a
   refusal (§9 item 6), and the plain-commit route is itself forbidden
   (CLAUDE.md W4). Its residual exposure is measured at zero (§8).
4. **`git diff --cached` fails** (no HEAD yet). The advisory says so and
   points to the command; it never passes silently.

## 6. Sources, graded (build method, addendum 411)

| # | Source | Grade | What it says | Used for |
|---|---|---|---|---|
| 1 | git-commit(1), git project documentation, "DESCRIPTION": the new commit holds *"the current contents of the index"*, and `git rm` removes from the index what the next commit carries | A for this question: the tool's own normative specification, nobody selling anything, replicated by our own repro (§8) | the index IS the plain commit's tree | D2 |
| 2 | git-read-tree(1) and the `GIT_INDEX_FILE` environment variable (git(1)): a commit can be built from a private index seeded from HEAD | A (same grounds) | a route that commits HEAD plus paths has HEAD's tree as its base | why `safe_commit` is immune |
| 3 | Bishop, M. and Dilger, M. (1996), "Checking for Race Conditions in File Accesses", *Computing Systems* 9(2) | A (peer-reviewed; the TOCTTOU class is widely replicated) | a check must bind to the object actually used, not a name for it | judge the tree the commit will have; the stager's re-proof after the add |
| 4 | Chacon, S. and Straub, B., *Pro Git*, 2nd ed., §2.2 "Removing Files", `git rm --cached` | B: a practitioner book, Chacon a GitHub co-founder (selling GitHub hosting) | `--cached` keeps the working copy and stages the removal: the exact state CL-173 found | shapes the reproduction |
| 5 | **Argues the other way:** the row CL-173 itself and session -5b's independent reading (vault `05-build/open-items.md`): judge HEAD, so a committed file is always held | own record (D), not graded A–E | if true for every consumer, D1 is the repair | refuted for the index consumer by §8's plant; true for `safe_commit`, which already does it |
| 6 | Momot, F. et al. (2016), "The Seven Turrets of Babel", IEEE SecDev, already cited by this module | A | two readers of one fact diverge | the single class is decided in one function, read by both consumers |

## 7. Reconciliation — code, vault, research

- **Code** (what runs): the shared index for the stager, HEAD's tree for the
  route.
- **Vault** (what was intended): the row asks for HEAD.
- **Research** (what is known): git commits the index (A).

The disagreement is the vault's. **Why: an assumption the row did not test.**
It measured that clearing the stale entries "cleared the refusal with HEAD
UNCHANGED", and read that as "the refusal was false". It did not ask what
the commit would have been without the clear. The row's own last clause,
that a plain commit would have DELETED the 20 files, is the evidence for D2.
It was written down, but not applied to the evidence check. The code is
half right (the tree), the vault is half right (the reason and remedy are
false), and the reconciled picture is D2.

## 8. Own measurement and simulation

**Measured on this tree, 2026-11-13** (git, read-only):
- First-parent commits touching `MILESTONE_LEDGER.md` since 5ddcc9b: **843**,
  all **843** carrying `Commit-Route: safe_commit`. None used the stager and
  a plain commit.
- Staged deletions in the shared tree and all ten worktrees (wt-A1..A10):
  **0** in each (`git diff --cached --name-only --diff-filter=D`).
- So the defect's live exposure since the route's adoption is zero. This
  build closes the stager and the library default, which stay reachable.

**Simulation: `scripts/mc_f48_cited_evidence.py`, extended.**
- It gains a citation kind `index_deleted`: HEAD holds the file and the
  index has its staged deletion. Weight 2 of 102, chosen a priori (R1) to be
  as rare as one offending kind.
- Its truth is REFUSE, whoever wrote the addendum and named or not.
- It gains a seventh rule, `--plant-head-skip`: D1, the row's own repair.
- The `R24` literal carries the new plant.

| run | code | f48 errors | plants RED | head-skip false passes |
|---|---|---|---|---|
| fixed seed 20261008, 200 worlds | HEAD f31478c2 (git archive) | **5 false passes** — RED | 6 of 6 | 14 |
| fixed seed 20261008, 200 worlds | this build | **0** — GREEN | 6 of 6 | 14 |
| ~~fresh seed 739568 (2026-11-13's ordinal)~~ seed 739568 (an unused seed; it is 2025-11-13's ordinal, see the correction below), 200 worlds | this build | **0** — GREEN | 6 of 6 | 12 |
| fresh seed 739933 (2026-11-13's ordinal, checked with `datetime.date.toordinal`), 200 worlds | this build | **0** — GREEN | 6 of 6 | 11 |

*Dated correction, 2026-11-13 (session A8):* the seed first run as "fresh" was labelled 2026-11-13's ordinal and is not: 739568 is 2025-11-13's. 2026-11-13's is 739933, the seed F87's gate used. 739568 was still unused before its run, so its result stands as a third seed. The true day-ordinal seed was run afterwards: GREEN, head-skip 11 false passes. Found while reading F87's gate, which derives the seed in code; this gate takes it by hand. Checked with `py -3.14 -c "import datetime; print(datetime.date(2026,11,13).toordinal())"`.

HEAD's 5 false passes are all named-peer citations of an index-deleted
file: the `allowed` path. The new kind also moves the old plants'
`mine-only` false passes from 35 to 45, and they stay RED.

**Scenarios the research covers that the sim must not miss.** Each is
present in the worlds or pinned by a test:
- a passed path that is a deletion: `also_staged`, existing semantics;
- an ignored cited file: the existing `ignored` kind;
- a route commit from a private index:
  `test_cl173_the_commit_routes_tree_cannot_be_refused_by_a_stale_index`;
- uncited staged deletions:
  `test_cl173_the_stager_names_the_deletion_and_every_uncited_one`.

### 8.1 The recorded run

The fixed-seed run with the live tree's real leg is written to a NEW file,
`artifacts/mc_f48_cited_evidence_cl173_2026-11-13.json`. `artifacts/` is
append-only (S6), so F48's own `artifacts/mc_f48_cited_evidence.json` is
left as CL-148 recorded it. Each run takes over ten minutes on this machine,
because every world is a real git repository.

## 9. Break-test before adopting

1. **Reused holdout.** None. The fixed seed is the gate's own since F48;
   the fresh seed is new.
2. **Hindsight labels.** The truth is constructed per world before any rule
   reads it, and `index_deleted`'s truth was written before HEAD's code was
   run on it.
3. **Small N per cell.** About 2% of citations are `index_deleted`. Over 200
   worlds that is about 25 citations. HEAD's 5 errors all land there, and
   the fix's 0 holds across both seeds.
4. **Uncounted trials.** One sim design, run on HEAD's code and the build's,
   both recorded. No variant was tried and dropped.
5. **Cost differences.** None: a staging proof, no money path.
6. **A settled ruling it re-opens.** Ruling 3 under addendum 665 makes
   `safe_commit` the only commit route. This build does not re-open it: the
   stager stays a staging tool, and the new class is a REFUSAL in it, never
   a widening. **Considered and not built:** refusing every foreign staged
   deletion. That would turn the stager into a guard of the whole index,
   which no ruling gave it, so foreign deletions are named, not refused.
7. **An existing module it duplicates.** `safe_commit.ledger_reasons`
   already judges HEAD's tree. This build reuses the one function for both
   consumers; it adds no second reader (source 6).
   `tools/capability_inventory.py --check "staged deletion"`: no module.

**Agreement:** all three legs agree that a plain commit's tree is the index
and that a cited HEAD file the index lacks would be deleted: code (the
stager's re-proof reads the index), research (git-commit(1), A) and our own
reproduction plus the sim (HEAD 5 false passes, build 0). They DISAGREE with
the vault row's repair (D1). The sim shows that repair passes 14 commits
that delete their own cited evidence, so the row's reason and remedy are
corrected here and its repair is not built.

## 10. Provisionals, known gaps, LEFTOVERS

- No ruling asked. Nothing is self-resolved that needs Hussain: the class
  split is engineering's (addendum 1134 routing, "rules are engineering").
- LIMIT: the foreign-deletion line is advice, not a refusal (§9 item 6).
  It moves only if a ruling gives the stager the whole index.
- LIMIT: the stager has had no live use since 5ddcc9b (§8). The build
  closes a reachable path, not an active one.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | git-read-tree(1) and the `GIT_INDEX_FILE` environment variable (git(1)): a commit can be built from a private index seeded from HEAD (line 128) |
| A | Bishop, M. and Dilger, M. (1996), "Checking for Race Conditions in File Accesses", *Computing Systems* 9(2) (line 129) |
| A | Momot, F. et al. (2016), "The Seven Turrets of Babel", IEEE SecDev, already cited by this module (line 132) |
