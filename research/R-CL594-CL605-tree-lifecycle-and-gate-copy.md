# R-CL594-CL605 — every session branch has an exit through the one tool; one gate runs in an estate copy from a session tree

F119-S28-RELEASE-FLOW, session adaptive-apex-oneclick-prod-8a, 2026-11-10. Companion to
`research/R-F119-s28-release-flow.md` part 4 (CL-429) and `research/R-CL378-sealed-suite.md`.

## Part 1 — CL-594, the branch a tree leaves behind

### Route (R4)

The claim: *"`tools/worktree.py` cannot clear a landed session branch with no tree"* (fault row CL-594,
`05-build/open-items.md`). Step 2 (the failing thing's own docstring): `adaptive_apex/governance/worktrees.py`
said `remove` "deletes it with `shutil.rmtree` ... runs `git worktree prune`, and records `unbound`" — and
nothing about the branch. Step 4 (who consumes): `add` refused "branch s/<session> already exists ... rebind or
remove it first"; `rebind` refused "is not a worktree git knows"; `remove` refused "is not a worktree of this
repository". **The fault is not an edge case: it is what `remove` leaves EVERY time.** A clean removal kept
`s/<session>`, so the same session's next `add` was refused for good. Measured on the live repository on
2026-11-10: the shared tree's `git branch --list 's/*'` is the record (§Measured below).

A second dead end, found by reading the route (step 2 again, `adaptive_apex/governance/safe_commit.py`
`worktree_landing_reasons`): a tree whose branch carries a commit made past the route is refused landing
outright, and told *"read them, move them onto the working line by the route, and re-create the tree"*. But
`remove` refuses a tree with unlanded commits ("land them first"), and re-landing the same change by the route
from another tree does not make the branch an ancestor of the line. **The route's own advice could not be
followed with the tool.** Same class as CL-594 (a state only a hand git act can leave), so it is built here
under R3 ("build what the gap needs") and not logged as a separate row.

### Gap (named before the build)

Missing: any tool act that removes or re-homes a session branch. What the system did in its absence: the
session deleted the branch with a bare `git branch -d` (ledger addendum of 2026-11-09, F144, "recorded here as
the act it was"), outside 28.F(iv)'s one tool.

### Research, graded

| Grade | Source | What it says that this build uses |
|---|---|---|
| A | git-branch(1), git 2.x manual (local copy, `git-doc/git-branch.html`) | `-d`: "The branch must be fully merged in its upstream branch, or in HEAD if no upstream was set"; "If the branch has a reflog then the reflog will also be deleted" — **the argument the other way**: deletion destroys the branch's reflog, so every clear is written, with the sha, on the board row the act already writes. `-d`'s merged test is against HEAD, which in a linked worktree is the session branch itself; the tool tests against the WORKING LINE explicitly instead |
| A | git-update-ref(1) | `<ref> <new> <old>` / `-d <ref> <old>`: verified against the old value; `--stdin` with `start ... prepare ... commit`: "If all <ref>s can be locked with matching <old-oid>s simultaneously, all modifications are performed. Otherwise, no modifications are performed" — the park is ONE transaction (create `refs/parked/...`, delete the branch) |
| A | git-cherry(1) | "-" marks a commit with an equivalent change upstream (patch-id); merges are not compared — so a merge off the line is counted unlanded |
| A | git-worktree(1) | `add <path> <branch>` refuses a branch "checked out anywhere else"; a worktree whose folder is deleted stays listed (prunable) until `prune` |
| A | git-gc(1) / gitglossary(7) "reachable" | an object reachable from any ref is never pruned — so a ref under `refs/parked/` keeps every commit, unlike a deleted branch whose commits go after `gc.pruneExpire` |
| B | Anthropic, Claude Code worktree documentation (via R-GIT-4 and R-F119 part 4; the vendor sells the product) | `claude --worktree` removes the branch with the tree it made; the contrary design keeps nothing. Shapes the default (a LANDED branch goes with its tree); never applied to unlanded work |

### Reconciliation

Code vs vault: 28.F(iv) says a worktree is "made, synced, moved and removed ONLY" with the tool; the code made
that impossible for the second tree of any session. Not a stale document, not an overturned assumption: an
UNBUILT half — `remove` was written for the tree, and the branch was nobody's. Research vs code: git's own `-d`
answers "merged" against HEAD, wrong for a linked worktree; the tool answers against the working line and adds
patch equivalence, which is what the route's "move them onto the working line" produces.

### Design, and what it does that the check does not require

- **LANDED** (every commit an ancestor of the line or patch-equivalent there): `remove` deletes the branch after
  the tree goes; `add` deletes it before making the new tree; a new `clear` verb deletes it with no tree made.
  Each is `update-ref -d <ref> <sha-read>`: a branch that moved since it was read is left alone.
- **UNLANDED**: refused as before, unless the act says `--park`: the branch moves to
  `refs/parked/s/<session>/<date>-<sha12>` in one transaction. Nothing is deleted; the route's advice becomes
  followable (park, take a fresh tree, `git show` the parked commits, land them by the route).
- **A tree whose folder was deleted by hand**: `remove` now KEEPS its unlanded branch and says so, where before
  it pruned the record and left the branch silently.
- **`list`** prints every branch no tree holds and every parked ref, each with the tool act that leaves it — as
  lines, never findings, so the nightly `HC.governance.bound_trees` grade does not move (gate T5).

What the mechanism does that the check does not require: the CL-594 row asks for a landed branch to be
clearable; the build also gives the unlanded and prunable states an exit, makes every clear compare-and-swap,
and names every orphan in `list`.

### Classification

Not a HALT class: tooling; no store, threshold, scenario, money path or gate check moves. Self-resolved
readings, PROVISIONAL, each break-tested (below):

- **R-CL594-1** — "landed" means ancestor of the working line OR patch-equivalent there (`git cherry`), never
  git's `-d` test against HEAD.
- **R-CL594-2** — an unlanded session branch is never deleted by the tool; `--park` MOVES it under
  `refs/parked/`, kept indefinitely (no expiry is built: an expiry would be a deletion, which is a ruling).
- **R-CL594-3** — orphan branches and parked refs are listed by `list` and are NOT findings of the nightly's
  bound-trees question.

## Part 2 — CL-605, one gate in an estate copy from a session tree

### Route (R4)

Step 1 (our data): ledger addendum 1108 — *"A worktree carries no live store, so a gate that samples the live
cache (mc_f04 samples 60 files of `data/cache`) cannot run in a worktree at all. Such a gate is measured only in
an estate-copy export."* Step 5 (the store of what happened): prod-21 measured mc_f04 GREEN "in a hermetic
estate-copy export of 117b3378 with history carried" — built by hand. Step 4 (who consumes the primitive):
`adaptive_apex/governance/handoff_check.py` `run_fold_gates` already does exactly this for a close —
`tools/release.py` `_hermetic_release(commit, with_artifacts=True)`, `sealed_suite.carry_history`,
`release_gates.run_gates`, under `repo_watch.watched`. **The primitive existed; only a session-facing entry, and
a way to run it on UNLANDED work, were missing.**

### Differential (the brief's lead, tested)

1. `handoff_check.HeadWorktree` (link=True): a worktree of HEAD with `data/` and `artifacts/` JUNCTIONED onto
   the live stores. Rejected: a gate run there WRITES the live stores, and `tools/worktree.py list` already
   reads every such tree as a 28.F finding ("no link of any kind onto the live stores"); it also cannot carry
   a session's uncommitted work.
2. `sealed_suite`'s live lane: junctions onto live under a write guard. Rejected for gates: almost every gate
   writes its record under `artifacts/`, which the guard refuses, so the gate dies before its verdict.
3. **The close's own harness on an estate COPY** (chosen): the gate reads a copy of the live stores and writes
   into the copy; the verdict is the close's reading of the same bytes.

### Gap (named before the build)

Missing: a session-facing way to run a named gate against the live cache from a worktree, on the session's
unlanded work. In its absence: hand-built exports (addendum 1108) or no measurement before the close.

### Research, graded

| Grade | Source | What it says that this build uses |
|---|---|---|
| A | Gyori, Shi, Hariri, Marinov, *Reliable Testing: Detecting State-Polluting Tests*, ISSTA 2015 (via R-CL378, graded there) | tests that write shared file-system state pollute later runs — the gate runs against a COPY, never the live stores |
| A | Gruber et al., *An Empirical Study of Flaky Tests in Python*, ICST 2021 (via R-CL378) | order dependency on shared state is the leading cause of flakiness — the same reason |
| A | git-worktree(1) | linked worktrees share the repository's object store and refs — an unreferenced commit made in a worktree resolves from the main tree |
| A | git-clone(1) `--local` | the objects directory is copied or hard-linked whole — so `carry_history`'s private clone carries the unreferenced snapshot (and a missing object fails loudly at `update-ref HEAD`) |
| B | Winters, Manshreck, Wright, *Software Engineering at Google* ch. 14 (practitioners; the publisher sells the book) | **the argument the other way**: a hermetic copy trades fidelity for safety — what passes on a copy can fail on production data. Answered by making the copy FRESH at each run and by matching the close, which is the authority, rather than the live stores |
| C | "test in production" practitioner writing (e.g. Sridharan 2018, a blog, unmeasured) | argues for testing against live state; not leaned on |

### Reconciliation

Code vs vault: 28.F rules no link onto the live stores (vault, R-GIT-4 E1); the code had built the safe
primitive for closes only. Research vs code: the copy's fidelity gap is real (B) and stated as a limit; the
close reads a copy too, so a session's pre-check and the close agree by construction.

### Design

`adaptive_apex/governance/gate_copy.py`: `snapshot(tree)` builds the tree's working state (tracked edits and
every untracked file `.gitignore` admits) as one commit on the tree's HEAD in a PRIVATE index — no ref moves,
the tree's own index is untouched, a clean tree reads its HEAD. `run(commit, gates)` is the close's harness;
`remove_copy` deletes the copy junctions first and only when every one points inside it. CLI:
`tools/worktree.py gate GATE ... [--path TREE | --commit SHA] [--keep]`.

What it does that the check does not require: any gate (not only cache readers), on UNLANDED work, with the
CLOSE's reading. What it never does: write a `gate_verdicts` row (a reading on an unlanded snapshot must never be
reused by a close's closure-key lookup), write a live store, or move a ref.

Self-resolved readings, PROVISIONAL, break-tested below:

- **R-CL605-1** — a session-run gate reading is REPORT-ONLY: it is not written to the gate-verdict record.
- **R-CL605-2** — the snapshot includes untracked, non-ignored files (what `git add -A` would commit), and the
  copy is removed after each run unless `--keep`.

## Simulation

`scripts/mc_cl594_cl605_tree_lifecycle.py`, invariants T1–T8 fixed in its docstring before the first run.
Results: §Measured.

## Break-test

Checked against the brief's list: **reused holdout** — none (no selection on data); **hindsight labels** — the
walks draw acts from a fixed list by seed, the exit policy is fixed before the run; **small N per cell** — per
act counts are printed with the record; **uncounted trials** — every run of the gate is counted below;
**cost differences** — none (no cost path); **a settled ruling it re-opens** — R-F119-3 (the strict landing
refusal) is untouched, 28.F(iv) is strengthened; **an existing module it duplicates** — none: the gate runner is
the close's, the copy is `_hermetic_release`, the clone is `carry_history`.

## Measured

**Every trial is counted here, the failed ones included.**

CL-594 gate, `scripts/mc_cl594_cl605_tree_lifecycle.py`, seeds 20261110 and 594, 24 worlds each, walks of 7:

1. Trial 1 (pre-registered form): GREEN 8 of 8 in 12 min. P1 reached the goal on 48 of 48 worlds and P0 on
   0 of 48. Not recorded, because the break-test below showed it was weak.
2. Break-test mutations, run through the gate's own worlds (12 worlds, one seed):
   - (m1) a clear that DELETES an unlanded branch: T2 RED, two commits' changes lost.
   - (m2) `remove` keeping the branch, the original bug: GREEN. This mutant is EQUIVALENT at the gate's level,
     because `add` now clears a landed branch itself. `remove`'s own behaviour is pinned by
     `test_the_cl594_state_remove_then_add_again_for_the_same_session`.
   - (m3) `add` refusing an existing branch, the pre-CL-594 behaviour: **GREEN, a miss**. The random walks
     almost never ENDED in CL-594's state, because the exit's `remove` cleared the branch first.
3. The gate was amended before any record (dated in its docstring), and T9 was added. A first amendment, which
   forced only the deletion, reached the state on 2 of 12 worlds, none of them unlanded. It was replaced:
   two worlds in three now end with the measured 2026-11-09 history. m3 re-run: T1 RED (stuck on 2 of 12).
4. Trial 2 (recorded, `artifacts/mc_cl594_cl605_tree_lifecycle/run_2026-11-10.json`): **GREEN, 9 of 9**.
   - P1 reached the goal on 48 of 48 worlds and lost no commit's change (47 commits made past the route).
   - P1 ended in CL-594's own state on 33 worlds, 19 of them unlanded.
   - P1's 49 refusals moved nothing.
   - P0 was stuck on 48 of 48 worlds.
   - The nightly audit's findings are the same under both arms on every final state.

CL-605 end-to-end (`--e2e`, a REAL estate copy):

1. Trial 1, RED (`e2e_2026-11-10.json`). The plant had no `sys.exit(main())`, so the close's runner read it as
   NO_SIGNAL and never ran it. That is a property every real gate already has, and the plant now has it too.
   The twin claim "a worktree sees no cache" was false: the worktree sees the 1 TRACKED cache file. The twin was
   restated as "fewer than the 60 files mc_f04 samples". Even on this RED run, no live file was written, the
   refs were unchanged and the copy was removed.
2. Trial 2, **GREEN** (`e2e_2026-11-10_trial2.json`), 87 s.
   - The plant, carried only by the snapshot (untracked in the tree), saw 8,276 cache files through the copy,
     and 1 run directly in the worktree, where it read RED.
   - Neither planted write reached the live tree, the live refs were unchanged, and the copy was removed.
3. The row's own case: `scripts/mc_f04_shape_map.py`, run from this worktree with `tools/worktree.py gate`,
   read **GREEN, 8 of 8 invariants**. The estate copy took 27 s, the export 17 s and the gate 568 s, for 10 min 46 s
   in all.

Live repository, 2026-11-10: five `s/*` branches, every one held by a tree, so no orphan exists today. The
state arises at each removal, as it did on 2026-11-09.

**Agreement:** the three legs agree on both mechanisms.
- CL-594: git's documentation (A) says a deleted branch takes its reflog and its unreachable commits with it, and that a ref keeps every commit it reaches. The simulation shows the clear-and-park design losing no commit on 48 of 48 worlds, and the deleting mutant losing two. The live repository showed the state arising at each removal.
- CL-605: the flaky-test literature (A) says a test must not write shared state. The e2e measurement shows the copy-run leaving the live tree untouched, and mc_f04 running there at all.
- Where they disagree: on fidelity. The B source warns that a copy can pass where production fails, and the measurement cannot rule that out, because the copy is the stores as copied. That disagreement is stated as a limit and answered by matching the close, which reads a copy too, never by claiming parity with the live stores.
