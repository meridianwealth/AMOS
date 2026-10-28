# R-GIT-4 — one session, one tree: worktrees, junctions and a session-to-tree binding, simulated and attacked

*Session amos-assistant, 2026-10-28. Companion to `research/R-GIT-MULTI-AGENT-AND-LIVE-PROMOTION.md` §4.4, which
this note CORRECTS in one place (§2). Raised on Hussain's instruction after R-GIT-4 was presented: "put it in
simulation and test and research and see if the fix holds". Nothing here is in force; §7 is the ruling re-asked.*

## 0. The short answer

The accountability half of the fix holds: a session bound to one tree on the board, with the commit route refusing a
landing from any other tree, refuses every case tried except impersonation from the right folder, which one
account cannot prevent (§4). The worktree half as first proposed does NOT hold: a worktree whose `data/` and
`artifacts/` are junctions onto the live tree, the release's junction set, lets a `git checkout` in the worktree
rewrite the live tree's tracked records and fixtures, and `git worktree remove`, forced or not, deletes the live
store behind the junction (§1, E1 and E6). The design that holds uses NO junctions: a worktree is a plain checkout;
the one resolver of "where is the live tree" answers the MAIN working tree when asked from a worktree, so the
control stores (claims, board, release acts) stay one copy; the suite runs its hermetic lane in the worktree and the
live lane only through the sealed suite, which already builds its own junctioned export (§3).

## 1. What was measured

Sources read for this note, graded as the parent note grades them (A primary and current, B secondary or read at
second hand):

| Grade | Source | What it says that this note uses |
|---|---|---|
| A | git-worktree(1), git 2.53 | a branch checked out in one worktree cannot be checked out in another; `remove` refuses an unclean tree unless `--force`; `move` re-points the registration; `list --porcelain` prints every registered tree |
| A | git-checkout(1), git-clean(1) | "Silently overwrite ignored files when switching branches. This is the default behavior"; `clean -x` removes ignored files — the CL-167 class, which E1 and E2 reproduce through a junction |
| A | git-rev-parse(1) | `--show-toplevel` and `--git-common-dir` are the two reads the binding stands on |
| B | Anthropic, Claude Code worktrees documentation (read 2026-10-27 for the parent note) | `claude --worktree`, `.worktreeinclude`, and the Windows note on removing a tree that holds junctions |
| B | Xu et al. arXiv 2607.04697; AgenticFlict arXiv 2604.03551 (abstract level) | cross-agent conflict rates double same-agent rates; the reason claims stay (§3 item 5) |

### 1.1 How often two sessions touch one file (the live repository's own log)

`git log --since="30 days ago" --name-only`, sessions by the `Commit-Session` trailer (CL-350); 902 commits, 12
sessions; 681 commits predate the trailer or lack it and count as ONE session, so every figure below is a LOWER bound.
The ledger and `CLAUDE.md` are excluded (every session appends to both by design).

| Window | files touched by two or more sessions | of | cross-session pairs |
|---|---|---|---|
| 1 hour | 15 | 6,430 | 274 |
| 24 hours | 42 | 6,430 | 1,765 |
| 7 days | 148 | 6,430 | 10,995 |

Forty-four files were touched by three or more distinct sessions in 30 days; four by eleven of the twelve:
`adaptive_apex/health/benchmark.py`, `tools/fold_clusters.py`, `adaptive_apex/governance/id_registry.py`,
`tests/test_one_register.py` — the fold registries every close edits. **Reading:** contention is rare by file and
total on four files. Worktrees remove the clobber hazard (a peer's uncommitted lines in the file you are editing)
everywhere; on the four registries the hazard becomes a merge, which the claims ledger already serialises.

### 1.2 The simulation (`scratchpad/rgit4_sim/sim_worktrees.py`, record `measured_092617.json`)

A scratch repository under `C:\t\rgit4\`, never the live one: tracked code, a tracked record under `artifacts/`
(the estate has 3,873), a tracked fixture under `data/` (413), an ignored live store under `data/live/` (the
CL-167 class). git 2.53.0.windows.1, Python 3.14.3. Every line is a measurement; nothing was asserted by hand.

| Exp | What was done | Measured |
|---|---|---|
| E1 | worktree with `data/` and `artifacts/` as junctions onto main (the release's `JUNCTIONS`) | a peer's UNCOMMITTED append to the record in main shows as the worktree's own `M artifacts/a.txt`; `git checkout -- artifacts/a.txt` in the worktree REWROTE main's file (the peer's line gone); `git checkout <older>` in the worktree REWOUND main's tracked fixture v2 → v1 and the record to v1; `git clean -xdf` in the worktree DELETED main's live store |
| E2 | junction only the ignored live folder `data/live/` | `git status --ignored` shows `!! data/live/` only; `git checkout <older>` in the worktree leaves main's tracked files untouched; an append through the junction lands in the ONE store (3 rows); `git clean -xdf` removed the JUNCTION (the store behind it survived), so the next writer would create a second, silent copy |
| E3 | what git refuses by itself | the same branch in two worktrees: REFUSED (`'s/A' is already used by worktree at ...`); two sessions committing from ONE folder: nothing refused, two commits with two `Commit-Session` trailers landed |
| E4 | a reference model of the binding (board: session → tree; route: `rev-parse --show-toplevel` and `--git-common-dir`) | see §4: eight refusals and three allowances, each as designed; one allowance that is the known limit |
| E5 | `git merge-tree --write-tree` of a worktree tip against the working HEAD | two sessions editing DIFFERENT functions of one file: no textual conflict, the check passes what a claim would refuse; the same hunk: conflict named with the path and the peer's `Commit-Session` read from the conflicting commit's trailer |
| E6 | removing a worktree that holds a live junction | `git worktree remove --force`: main's live store DELETED through the junction; `git worktree remove` WITHOUT force (run b092951): the same, rc 0, store gone; unlink the junction first (`rmdir`) then remove: store survives; Python 3.14 `shutil.rmtree` on the worktree: does NOT follow the junction, main untouched |

## 2. What this refutes in the earlier proposal

`R-GIT-MULTI-AGENT-AND-LIVE-PROMOTION.md` §4.4 proposed new sessions in worktrees "with the release's junction set
applied". Its own §9 said that was an inference from eleven loops running from a junctioned EXPORT. The inference
fails for a worktree because an export has no git and a worktree does: through a junction, the worktree's git
indexes files that physically live in the live tree, so every `checkout`, `reset`, `restore` and `clean` in the
worktree acts on the live tree's tracked records and fixtures (E1), which is exactly the CL-167 hazard class
re-opened from a second git. Narrowing the junctions to the ignored folders (E2) removes the tracked-file hazard but
cannot be done cleanly: eight of the live `data/` folders hold BOTH tracked fixtures and ignored stores (`health` 7
tracked / 78 ignored entries, `forward` 10 / 7, `loop_state` 7 / 20, `prospecting` 7 / 16, `tester` 4 / 19,
`compliance` 8 / 3, `runs` 3 / 4, `trials` 1 / 2), the ignore block has 181 entries including two FILES
(`live_state.json`, `kill_switch.json`) a junction cannot link, and `git worktree remove` deletes the store behind
any junction it finds, forced or not (E6). **The junction set is struck from the design.**

## 3. The design that holds

1. **A worktree is a plain checkout.** `git worktree add ..\wt-<session> -b s/<session>` (or `claude --worktree`),
   `.env` carried in, no junction anywhere. Its `data/` holds the tracked fixtures only; its ignored stores are
   absent. Git itself refuses two worktrees on one branch (E3).
2. **One resolver answers "the live tree" for a worktree.** `live_root.live_root()` today returns a git working tree
   as its own live root. Extended: when the tree's `.git` is a FILE (a linked worktree), the live root is the
   parent of `git rev-parse --git-common-dir` — the MAIN working tree. `assignments.store_dir`, `fold_claims`'
   ledger and the release-acts chain resolve through it instead of their own `REPO / data/governance/...`, so the
   board, the claims and the chain are ONE copy for every session with no junction. Measured: from the live
   repository's existing worktree `C:/t/w07`, `--git-common-dir` answers the live `.git` (§1.2 E4's check is the
   same read).
3. **The suite in a worktree runs the hermetic lane** (`AMOS_SUITE_LANE=hermetic`, F106): the tests that read live
   stores are deselected BY NAME from `tests/live_state_tests.json` (134 declared today, 61 of them reading
   `data/cache`). The live lane is the sealed suite's job (`tools/sealed_suite.py`), which builds its own
   junctioned export and tears it down junction-first; a build's close already runs it on the commit.
4. **The binding.** `assignments.py hand` records `tree` (the worktree path, canonicalised as git reports it);
   `fold_claim claim` and `safe_commit` read the declared session's tree from the board and REFUSE when
   `rev-parse --show-toplevel` of the cwd is another tree, when the cwd's `--git-common-dir` is not this
   repository's, or when the session has no hand. `assignments.py rebind` is the one way a session changes tree
   (a `git worktree move` without it refuses, E4). A hand made before this ruling is grandfathered in the shared
   tree by its hand date; after the close date the shared tree takes no engineering commit, and it becomes the
   integration checkout only.
5. **Pre-landing check.** `git merge-tree --write-tree` of the branch tip against the working HEAD; a textual
   conflict refuses the landing and names the peer from the conflicting commit's `Commit-Session` trailer (E5).
   Claims STAY: E5 shows the check passes two sessions in different functions of one file, which is the overlap
   the four fold registries actually see (§1.1).
6. **Worktree removal goes through one tool** (`tools/worktree.py add|remove|rebind|list`), which refuses to remove
   a tree holding any junction or uncommitted work and unlinks nothing it did not make. The CL-167 standing rule is
   extended by one line: never `git worktree remove` by hand in this estate. E6 is the reason: the plain command
   deletes through a junction without a word.

## 4. The attack matrix (E4, the reference model)

| Case | Verdict |
|---|---|
| right session, own tree | ALLOWED |
| own tree from a subfolder; own tree with the path's case changed | ALLOWED (git's `--show-toplevel`, case-folded) |
| grandfathered session in the shared tree, before the close date | ALLOWED |
| right session, a peer's tree | REFUSED — "tree is bound to S-B" |
| a peer sitting in the session's tree | REFUSED — "tree is bound to S-A" |
| a session never handed | REFUSED — "no hand on the board" |
| a new session committing from the shared tree | REFUSED — bound to the grandfathered session |
| the grandfathered session after the close date | REFUSED — "the shared tree takes no engineering commits" |
| a worktree moved without rebind | REFUSED — "tree is unbound" |
| a separate CLONE bound on the board | REFUSED — "not a worktree of THIS repository" (common dir) |
| **a peer declaring the session's name from the session's own folder** | **ALLOWED — the known limit** |

The last row is F109's limit in another place: one Windows account types every command, so the route can check
what is DECLARED and where it is SAID FROM, never who said it. The tree is a second witness (the impersonator must
also sit in that folder), and the trailer, the repository watch and the nightly name it after the fact.

## 5. What stays detection-only, and what is refused

Refused by the route: a landing from the wrong tree, two sessions landing from one tree, a landing by a session with
no hand, a landing from the shared tree after the migration, a moved tree, a foreign clone, a textual conflict with
the working HEAD, an edit outside a claim. Detected only: a plain `git commit` (no trailer; `HC.governance.commit_route`
already names it), impersonation (§4), a `git` run against a peer's worktree (`repo_watch` SUSPECT), a worktree
removed by hand (nothing today; a nightly reader over `git worktree list --porcelain` against the board's `tree`
fields would name a bound tree that vanished — proposed as part of step 3's build).

## 6. Limits

- The binding was run as a reference model in the scratch repository, not as edits to `safe_commit` or
  `fold_claim`; the refusals are the model's, and the build must reproduce each row of §4 as a test.
- §1.1 counts a session by its trailer; 681 of 902 commits carry none, so cross-session overlap is under-counted.
- Addendum NUMBER collisions: in the shared tree a session can grep peers' uncommitted addenda; in a worktree it
  sees only HEAD's. The stager's duplicate-heading refusal still catches a collision at landing; a shared counter
  under the control stores would prevent it and is not proposed here.
- The hermetic lane deselects 134 tests by name in a worktree. A worktree session therefore never sees a live-state
  regression until the sealed suite runs; that is the lane design (F106), stated so no one reads a green worktree
  suite as the live lane.
- Not measured: `claude --worktree` on this machine; the Anthropic note's `.worktreeinclude` for `.env` is read
  from the documentation only.

**Agreement:** the three legs agree on the accountability half — the documentation says git identifies nothing
about who sits in a folder, the live log shows contention concentrated on four fold registries, and the simulation
refuses every wrong-tree case but impersonation — and they DISAGREE with the parent note's junction set: the
documentation's "silently overwrite ignored files" was read there as a hazard of the shared tree only, and the
simulation shows a junctioned worktree carries it into the live tree from a second git (E1, E6). The design in §3
follows the simulation.

## 7. The ruling, re-asked (R-GIT-4, amended)

New sessions start in their own plain worktree (no junctions); the live-tree resolver answers the main tree from a
worktree so the board, the claims and the release chain stay one copy; the suite runs the hermetic lane in a
worktree and the live lane through the sealed suite; each session is bound to its tree on the board at the hand, and
the commit and claim routes refuse a landing from any other tree, from a session with no hand, from a moved tree
without a rebind, or from the shared tree once the running sessions finish; worktree removal goes through one tool
and the standing rule gains "never `git worktree remove` by hand". Running sessions finish where they are.
*Recommend yes.* Known limit: impersonation from the right folder is detected, not prevented, until F109's second
account.
