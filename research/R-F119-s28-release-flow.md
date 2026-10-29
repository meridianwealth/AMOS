# R-F119 — ARCH-06 §28 v1.7 built: the live-ready line, the tree binding, the worktree tool, the nightly readers

*Session adaptive-apex-oneclick-prod-2f, 2026-10-28. Cluster F119-S28-RELEASE-FLOW, rows CL-426 to CL-429,
opened through the door from ledger addenda 929–932 (all Hussain's "yes" or "recommendation taken").
The design is the parent notes' — `research/R-GIT-MULTI-AGENT-AND-LIVE-PROMOTION.md` §4–§5 and
`research/R-GIT-4-WORKTREE-SESSION-BINDING.md` §3–§4. This note records what BUILDING it found: where the
code disagreed with the design, what was measured, and what each gate proves. One part per row, appended as
each row lands.*

## Part 1 — CL-426, the live-ready line (28.A–28.C)

### Route (R4)

The claim: *"nothing names a commit fit to run"*. Step 1 (our own data): the release stamps under
`C:\dev\AdaptiveApex\releases` and the release-acts chain, read 2026-10-28 — no ref, tag or record marks a
commit as tested before export; three stamps read FAIL after export (`r20261020-0f2d6e1`,
`r20261020-2cda514`, `r20261027-21e165f`). Step 2 (the docstring): `tools/release.py` says of `build`
*"Then ruling 1's GATE, recorded on the stamp"* — the gate follows the export by design. Answered at step 2:
the absence is the design as built before 929, not a defect in it.

### Differential

1. **The gap is a missing marker** (no ref/tag/record of "tested"): a marker alone would close it.
2. **The gap is ordering** (the gate runs after export): re-ordering `build` alone would close it.

Separated by the ruling's text: 28.A(ii) needs BOTH — a ref moved only on a pass, and the export refusing
anything else. A marker without the refusal is advisory; a re-ordered build without a marker cannot tell a
later session which commit passed. Both are built.

### Gap

Missing: a reference moved only by a tested fast-forward, an immutable per-promotion record, and an export
that refuses what the reference does not hold. Today: `build` exports any commit and records its gate after.

### Classification

Not a HALT class: no money, order, universe, compliance, threshold or scenario moves; no append-only record is
rewritten (a NEW chain is created); no external send. A new constant enters a GOVERNANCE path only
(`MESSAGE_CHARS`, chosen a priori, stated in the module). Adoption is untouched (F109).

### Pre-mortem — "this failed within a month: why?"

- *The line never moves*: the gate cannot pass while HEAD has hermetic failures. Mitigated, not removed:
  the carried set takes a logged failure by name for the FIRST promotion; after that, only shrink.
- *A session moves the ref by hand*: one account cannot prevent it (28.G). `is_promoted` reads the CHAIN and
  the TAG, never the ref alone, so a hand-moved ref exports nothing (gate P1, `hand_moved`); the nightly
  reader (CL-427) names it.
- *The carried set becomes a dumping ground*: refused structurally — a node the last promotion did not carry
  cannot be added (gate P1, `carried_grew`).
- *A vacuous PASS*: a FAIL record that names no failing gate read as "all carried" in the first draft —
  found by the parametrised test, fixed before landing (see Break-test).

### Research, graded

| Grade | Source | What it says that this build uses |
|---|---|---|
| A | git-update-ref(1) | `update-ref <ref> <new> <old>` verifies the old value before writing: a compare-and-swap; an all-zero old value requires the ref not to exist |
| A | git-tag(1) | an annotated tag is an object; re-tagging an existing name needs `-f`, which the tool never passes |
| A | git-merge-base(1) | `--is-ancestor` exits 0 iff the first commit is an ancestor of the second: the fast-forward test |
| B | Graydon Hoare, "The Not Rocket Science Rule" (second hand, via the parent note §2.2) | promote only what was tested at its exact commit — the parent note's argument for the rule |
| B | Hammant, trunk-based development (parent note §2.3) | argues AGAINST a branch per environment: here `live-ready` is a pointer moved only forward, never a branch anyone commits to, which is the shape that argument allows |

### Reconciliation

Code vs ruling: the ruling says the line moves to a commit *"whose PROMOTION GATE passed on that exact
commit"*; the code's gate before this build (`tools/release.py` `gate`) compared against the PREVIOUS
RELEASE's failing set, by count. 28.B wants carried failures BY NAME with a fault id, shrink-only. The
promotion verdict therefore reads absolute failures minus a named carried set, not the release gate's
relative comparison; the release gate is unchanged (`_gate_body` is CL-421/CL-422's, held by F118).
Research vs code: the research note §4.2 says *"The gate it records is the promotion record it reads, so the
suite is not run twice"*; this build records the promotion on the stamp but still runs `build`'s own gate.
That is a cost, not a defect — logged as a LEFTOVER `LIMIT`.

### Measured on our stores

Measured 2026-10-28 on the live release state and the release-acts chain, at amos-assistant's request to
measure before seeding the line at `556c49d7`: the current release `r20261017-556c49d` reads gate PASS against
baseline *"self (first release)"*, its stamp has NO `mc_gates` result, its replay reads NONE, and the
release-acts chain (VALID, 2 rows: genesis and the `r20261027-21e165f` build) has NO build row for it. It
therefore did not pass 28.B, and the line is NOT seeded there: a PROMOTE row for it would claim a gate that
never ran. The anchor rule (descend from the live-ready tip, or from the current release's commit while the
line is ABSENT) gives the same no-rewind property without the claim. `556c49d7` is an ancestor of HEAD
`620ab833` (measured).

### Simulation

`scripts/mc_git_promotion.py`, seeds 20261028 and 426, 30 worlds each over 15 scenarios: nine act plants
(an uncarried test, a failing gate, an absent lane, an unrecorded replay, a rewind, a side branch, a record
for other bytes, a grown carried set, a taken tag name), four export plants (a hand-moved ref, a deleted tag,
a re-pointed tag, a never-promoted commit) and two twins. GREEN, 5 of 5 invariants, on the first run.

### Break-test

A first-run GREEN is a claim to attack (the gate's own invariant must be tested). Three mutations of the
library, each run through the gate on seed 20261028: lineage disabled — RED on `rewind` and `side_branch`;
the verdict always PASS — RED on the six record plants; the export reading the ref alone — RED on all four
export plants. Each mutation is caught by exactly the scenarios that exercise it. The parametrised unit test
found one real defect before landing: `all([])` is vacuously true, so an mc FAIL naming no failing gate was
excused as "all carried"; the excuse now requires a non-empty failing list.

**Agreement:** the three legs agree that the line must be read from the chain AND the tag, never the ref —
the git documentation says a ref can be moved by anyone with the account, the measurement shows the one
current release carries no record that would justify seeding, and the simulation's `hand_moved` plant is
caught only because `is_promoted` ignores the ref. They DISAGREE with the parent note on one point: §4.2
expected the export to reuse the promotion's gate; built, the export still runs its own (LIMIT, above).

## Part 2 — CL-427, the daily attempt and `HC.release.promotion` (28.B, 28.C, 28.E)

### Route (R4)

The claim: *"a promotion is attempted daily by the nightly"* (addendum 931) is unbuilt. Step 2, the parent
note's own text: §4.3 says *"the nightly already runs the suite; it runs the promotion gate on the committed
HEAD instead of on the tree"*. Step 5, the store that records what happened: `data/health/runner.log` and
`scripts/run_health_checker.py` — **the nightly does not run the suite**; it runs planted acceptance nodes
only (`scripts/run_full_assurance.py` with its acceptance flag). The parent note's premise was false when
written; the attempt needs its own runner. A contradiction between two owners (R4 clause (a)): recorded here.

### Differential

1. **Run the gate inside the nightly**, synchronously. 2. **Start it from the nightly, detached**, and read
it the next night. 3. **A standing loop** in `scripts/daemon_manager.py`. 4. **A new scheduled task.**

Separated by measurement on this machine, 2026-10-28: the scheduled task "AMOS Health Checker Nightly" has
an ExecutionTimeLimit of PT1H and its last result is 267014 (0x41306, terminated), while `runner.log` was
written until 04:13 for a 02:30 start — **the nightly already outruns its own limit**, so (1) adds an hour to
a run that is already cut. The task "AMOS Loop Manager" runs `releases\current`, so (3) would not run until a
release carrying it is adopted — and no release can be exported unpromoted without `--unpromoted`: (3) waits
on Hussain's adoption. (4) is an operator act, as `scripts/register_backup_task.ps1` was left for him. (2)
runs from the working tree the nightly already runs from, needs no new authority, and is chosen.

### Gap

Missing: anything that attempts a promotion without a session asking, and anything that reads the ref, the
tags and the chain against each other. Today: the line moves only when a session runs the tool, and a hand
edit of any of the three is read by nothing.

### Classification

Not a HALT class. The attempt changes no store but the promotion chain (a new record), moves no money, no
order, no threshold; the nightly gains one SHADOW question, which may not alarm until the detector gate
adopts it (H68). The window constant (`ATTEMPT_WINDOW_DAYS = 2`) is derived from the ordering, not tuned:
tonight's attempt starts after tonight's receipt, so the newest attempt a night can see is the previous
night's.

### Pre-mortem

- *The detached attempt dies with the task*: the scheduler's documentation does not say whether its time
  limit kills a child; the child is started outside the task's job (`CREATE_BREAKAWAY_FROM_JOB`, falling back
  to a plain detached start when the job forbids breakaway). If it still dies, the next night reads a missed
  day — RED — and says so. The failure is visible, not silent.
- *Two attempts overlap* (the nightly's and a build's close): `attempt_lock` takes an exclusive file with the
  pid; a second attempt does not start; a dead pid's file is replaced.
- *An estate copy starts an hour-long attempt*: the smoke test and the health benchmark run the real nightly
  in copies; `live_tree.is_live_tree` refuses every copy and worktree (tested).
- *The reader cries wolf every night until the first pass*: true, by design — R-GIT-3's own known gap says
  the RED-day line reads RED until F118 clears the gate. It is born in shadow.

### Research, graded

| Grade | Source | What it says that this build uses |
|---|---|---|
| A | Microsoft Learn, Job Objects (procthread) | a child is in its parent's job unless created with `CREATE_BREAKAWAY_FROM_JOB`, which works only where the job allows breakaway |
| A | Microsoft Learn, TaskSettings.ExecutionTimeLimit | the limit stops the task; the page does not say what happens to its children — the gap the detached start closes |
| B | McConnell, "Daily Build and Smoke Test", IEEE Software 13(4), 1996 (an editor's column; he sells books and consulting) | a daily build of the whole system catches integration breaks while they are small — the cadence 28.E rules |
| B | ServerFault 47389 (anecdote, two operating systems disagree) | a scheduler-killed cmd.exe left its children running on one OS and not on another: never rely on either |
| B | Wikipedia, Daily build (argues the other way) | daily builds are "superseded" by per-commit integration; per-commit promotion here would cost an hour per commit at about 200 commits a week, so the ruled daily cadence plus an on-demand attempt at a build's close is kept |

### Reconciliation

Code and research disagree on the nightly (above). Vault and code agree on shadow-first (H68). The parent
note's §4.3 *"RED day, named in the nightly"* is built as the receipt's RED outcome, capped in shadow.

### Measured on our stores

Measured 2026-10-28: the live reading of `HC.release.promotion` is SKIPPED — the chain is empty and no ref or
tag exists. `repo_watch` was measured on a scratch repository: creating the ref and a tag reads CLEAN, a
fast-forward reads COMMIT_ROUTED (EXPECTED), a rewind reads REF_REWOUND (SUSPECT), and **a re-pointed promotion
tag reads CLEAN** — a second-witness gap handed to prod-18's one protected-ref table (CL-431), with this
cluster's two prefixes and rules.

### Simulation

`scripts/mc_git_promotion.py` gains arm R before its first run with it: the nightly reader read on every
world the night of the act. Seeds 20261028 and 426, 30 worlds each: GREEN, 6 of 6 invariants — every act
plant RED (its refused or failed attempt is the newest row), the hand-moved ref and the deleted or re-pointed
tag AMBER, the never-promoted export and both twins GREEN.

**Agreement:** the three legs agree that the attempt must not depend on the task surviving — the scheduler's
documentation is silent, the anecdote shows two operating systems disagreeing, and our own nightly measurably
outlives its limit, which is evidence about cmd.exe and python, not a promise. They disagree with the parent
note on whether the nightly runs the suite; the code is right and the note is stale.

## Part 3 — CL-428, one session one tree: the binding, the route refusals, the live root (28.D, 28.F(i), (ii), (v))

### Route (R4)

The claim: *"any session may land or claim from any folder"*. Step 2 (the route's docstrings,
`tools/safe_commit.py` and `tools/fold_claim.py`): both take `--session` as declared text and never read a
tree. Step 3 (provenance): the parent R-GIT-4 note §3 item 2 says *"`live_root.live_root()` today returns a
git working tree as its own live root"* — measured 2026-10-28 from the live repository's existing worktree
`C:/t/w07`: it answered `C:\t\w07`. Both claims hold; the gap is real.

### Differential

1. **Bind by the board** (the session's hand records its tree; the route reads the board) — R-GIT-4's design.
2. **Bind by the branch** (a session may land only from a branch named for it): git already refuses one branch
   in two worktrees (R-GIT-4 E3), so this looks free.

Separated by R-GIT-4 E3 itself: two sessions committing from ONE folder were not refused by git at all, and a
branch name is as declarable as a session name. A branch rule refuses nothing the board rule does not, and
misses the shared-tree case. (1) is built.

### Gap

Missing: a binding of session to tree, read at the act; a resolver that sends a worktree's control records to
the one copy; a hermetic default in a worktree. Today: the route accepts every folder, and a worktree's board,
claims and chains would be its own second copy.

### Classification

Not a HALT class. It refuses governance acts only (a landing, a claim), changes no money path, store contents,
threshold or scenario. Two readings were self-resolved and PROVISIONAL, sent to amos-assistant, and both RATIFIED by Hussain on 2026-10-28 ("yes", ledger addenda 960 and 961):
**R-F119-1** — the assistant session's governance records land from the integration checkout under a `bound`
row with role `assistant`, confined to `MILESTONE_LEDGER.md`, `research/`, `FIX_DRILL.md` and `CLAUDE.md`
(measured: its 14 days of route commits touched only those), because 28.F(v)'s "takes no engineering commit"
does not name the governance record and the role must not carry code. **R-F119-2** — a hand dated ON the
amendment's day (2026-10-28) with no tree is a pre-amendment hand: the amendment and that day's hands were
one act (prod-2f's own F119 hand was made that day and the assistant briefed it to "work in the shared tree").

### Pre-mortem

- *The rollout blocks working sessions*: measured before wiring — all ten sessions that committed through the
  route in the last seven days read ALLOWED from the shared tree on the live board (each holds an open hand
  dated before the amendment). Nobody's current work stops.
- *The assistant is locked out when its last pre-amendment hand closes*: R-F119-1's `bind` row is the remedy,
  written by `tools/assignments.py bind`; until then it is grandfathered like every other session.
- *Tests of the route itself are refused* (their scratch repositories have no hand): the rule binds only a
  repository whose common git dir is THIS estate's (`route_refusal`'s scope); measured, 380 route, board, lane
  and guard tests pass with it in place.
- *A worktree test writes the live board through the new resolver*: the conftest guard now covers the MAIN
  tree's stores as well as the worktree's own when it runs in a linked worktree.

### Research, graded

| Grade | Source | What it says that this build uses |
|---|---|---|
| A | git-worktree(1), DETAILS | a linked worktree's `.git` is a file naming its private git dir, whose `commondir` names the shared one — read from files, with no git process |
| A | git-rev-parse(1) | `--show-toplevel` and `--git-common-dir`, the two reads the check stands on |
| B | R-GIT-4 note's own simulation (E3, E4; scratch record measured_092617.json, copied to this cluster's artifacts) | the binding refuses every wrong-tree case but impersonation from the right folder |
| B | Xu et al. arXiv 2607.04697 (abstract level; via the parent note) | argues the other way for the CLAIMS: worktrees stop clobbering, not conflicts, so the claim route is kept and gets the same refusal |

### Reconciliation

Vault vs code: 28.F(ii) lists "a landing that conflicts textually with the working head, which is refused and
names the peer" — the merge-tree pre-landing check. **Not built in this row, and the reason is larger than
the check**: `safe_commit` lands on the CURRENT branch of the tree it runs in, so a session in a worktree
today would land on its own branch, never on the working line — there is no landing FROM a worktree at all
(measured by reading `safe_commit.plan`: `p.branch` is the repository's own HEAD ref). Landing onto the working
line, with the merge-tree refusal naming the peer, is built with the worktree tool in CL-429 (Part 4), where
it belongs: no session can use a worktree until both exist, and every current session is grandfathered in the
shared tree meanwhile (measured above). Research vs code: R-GIT-4 §3 item 4 said the hand "records `tree` (the worktree
path, canonicalised as git reports it)" — built as the toplevel git reports, compared through one canonical
spelling (normpath and case-fold, never `Path.resolve()`, which escapes junctions).

### Measured on our stores

Measured 2026-10-28: the live board's bindings for the ten route-committing sessions (all `migration`, hands
dated 2026-10-17 to 2026-10-27); the 14-day path set of amos-assistant's commits (ledger 59, `research/` 63,
`FIX_DRILL.md` 1, `CLAUDE.md` 1); `C:/t/w07`'s `.git` file and `commondir` (`../..`), from which
`main_tree_of` answers the main tree.

### Simulation

`scripts/mc_s28f_tree_binding.py`: an oracle written from 28.F's text against the real `check` on a scratch
repository with four linked worktrees and a clone; seeds 20261028 and 428, 1,000 worlds each. GREEN, 5 of 5.
Every refusal class occurs on every seed (the smallest cell after rebalancing: 6 worlds, bound-elsewhere).

### Break-test

Three mutations, each run through the gate: the migration removed — RED (allowed acts refused); the assistant's
paths ignored — RED; **the common-dir rule removed — GREEN on the first version**, because no world bound a
session to the clone, so another rule always refused first. The worlds now include R-GIT-4's own "clone bound
on the board" row, and the mutation reads RED. Small N per cell: the first version had 3 to 8 worlds in two
classes; half the acts are now drawn from the actor's own tree and the default is 1,000 worlds.

**Agreement:** the legs agree that the tree is a second witness and never an identity — git's documentation
says the common dir names the repository and nothing names the person, the board measurement shows every
current session is bound only by its hand's date, and the simulation allows the impersonation row by design.
They disagree on the merge-tree refusal: the vault rules it and the simulation shows it adds nothing a claim
does not already refuse on the four contended registries; it is built with the worktree landing (Part 4).

## Part 4 — CL-429, the one worktree tool, landing FROM a worktree, and the bound-tree reader (28.F(ii)-(iv))

### Route (R4)

The claim: *"the only way to remove a worktree is git's own command"*. Step 1 (our own data): R-GIT-4 E6,
measured — `git worktree remove`, forced or not, deleted the store behind a junction. Step 3 (scope): the
earlier finding of part 3 — **there was no landing FROM a worktree at all**, because `safe_commit.plan` takes
`p.branch` from the repository's own HEAD, which in a linked worktree is the session's `s/<session>` branch.
Both are real gaps; the second is the one that makes 28.F usable at all.

### Differential

1. **Land from a worktree onto the working line** (the route builds the commit over the working line's tip
   from the tree's files, and the tree fast-forwards behind it).
2. **Push and merge** (the session commits on its own branch and the integration checkout merges it).

Separated by the estate's own rule: every landing goes through ONE writer that proves the bytes (F21's
guards, the census, the ledger stager); (2) would make a merge commit the route never proved, and a second
writer. (1) keeps the one writer and is built.

### Gap

Missing: removal that cannot delete through a link; landing from a tree onto the working line; a refusal that
names the peer whose change a landing would overwrite; a reader of the board's trees against git's.

### Classification

Not a HALT class: tooling and a SHADOW question; no store, threshold, scenario or money path moves. One
reading self-resolved and PROVISIONAL, **R-F119-3**: 28.F(ii)'s "a landing that conflicts TEXTUALLY with the
working head" is built STRICTER — any landed path the working line changed since the tree's base is refused
until the tree is synced — because git itself refuses the sync's fast-forward over ANY uncommitted change to a
path the target changes (measured, below), so a textual merge the route would accept could not then be brought
into the tree. The cost: two sessions editing different functions of one file must sync once more.

### Pre-mortem

- *The tree cannot follow its own landing*: measured — git refuses `merge --ff-only` over an UNSTAGED file
  even when it already holds the exact landed bytes, and allows it once the landed paths are STAGED, keeping
  every other uncommitted edit. The route stages exactly the landed paths, then fast-forwards.
- *The shared tree lags a landing made from a worktree*: the landed paths are merged forward into the shared
  tree's working copy (`commit_guard.sync_worktree`, the blob route's own merge) and its index re-pointed.
- *A junction hides behind the dirty-tree rule*: found by mutating the link rule — git reports a junction onto
  a non-empty folder as untracked, so the dirty rule refused first and the link rule stood alone nowhere; a
  junction onto an EMPTY folder (git lists no empty folder) is now a plant, and only the link rule refuses it.
- *A session's ignored output is deleted with its tree*: ignored files other than caches count as work.

### Research, graded

| Grade | Source | What it says that this build uses |
|---|---|---|
| A | git-worktree(1) | `add -b`, `move`, `prune`, `list --porcelain` (prunable trees named); `remove` refuses an unclean tree unless forced — and says nothing of links, which E6 measured |
| A | git-merge(1), `--ff-only` | refuses unless the merge is a fast-forward; with local changes it aborts naming the files ("would be overwritten") |
| A | Python 3.14 `shutil.rmtree` and `os.path.isjunction` (docs; measured in R-GIT-4 E6) | rmtree does not follow a junction on 3.12+; `isjunction` names one |
| B | Anthropic, Claude Code worktrees documentation (via R-GIT-4; it argues the other way on removal) | `claude --worktree` cleans up a tree it made by itself; this estate removes a tree only through its own tool, which refuses links and work first |

### Reconciliation

Vault vs code: 28.F(iv)'s "removed only through the estate's one tool" — built. 28.F(ii)'s textual-conflict
refusal — built stricter (R-F119-3, above) and naming the peer from the `Commit-Session` trailers, as
amos-assistant asked. 28.F(iii)'s "a bound tree removed by hand ... named by the nightly against the board" —
`HC.governance.bound_trees`, shadow. The research note §3 item 1 said `.env` is "carried in" to a worktree:
**not built, deliberately** — the live root answers the main tree from a worktree (part 3), so `.env` stays
ONE copy and no secret is duplicated into a second folder.

### Measured on our stores

Measured 2026-10-28 on the live repository: `tools/worktree.py list` reads 23 trees — the main tree bound to
the ten grandfathered sessions, twenty detached proof trees and two other branches, all UNBOUND and none a
finding (only session trees, `s/*`, must be bound) — and **two findings: `C:/t/w07` and `C:/t/w07L` each hold a
`data` junction onto `C:\t\e07\data`**, an estate copy, not the live stores; their owner (prod-07) was told,
and the plain removal command would delete that copy's data. Git's fast-forward behaviour above was measured on
a scratch repository: unstaged identical bytes refused, staged allowed, other edits kept.

### Simulation

`scripts/mc_s28f_worktree_tool.py`, seeds 20261028 and 429, 60 worlds each over ten scenarios, the real tool
and the real route run inside each worktree: GREEN, 4 of 4. Arm D0 (git's own forced removal; a whole-file
write onto the working line) deleted the store behind the junction and dropped the peer's line on every such
world — the harm the tool refuses is real, not modelled.

### Break-test

Four mutations, each run through the gate: the dirty-tree rule ignored — RED; the landing refusal removed —
RED; the staging before the fast-forward removed — RED **only after W2 learned to check the fast-forward**;
the link rule ignored — RED **only after the empty-folder junction world was added**. Two of the gate's own
invariants were too weak on their first run; both were amended before the record, and the amendment is dated
in the gate's docstring.

**Agreement:** the legs agree that removal must refuse any link outright — git's documentation does not
mention links, the measurement on the live repository found two trees holding one, and the simulation shows
git's own command deleting through one on every world. They disagree with the vault on the strength of the
landing refusal: the ruling says "textually"; git's own fast-forward rule is per path; the built rule follows
git (R-F119-3, provisional).

*Dated note, 2026-10-29 (prod-2f):* R-F119-3, provisional above, is RATIFIED by Hussain (ledger addendum 968): the
landing refusal stays stricter than textual conflict. A landing from a worktree is refused for any landed path the
working line changed since the tree's base, until the session syncs its tree, and the refusal names every peer from
the Commit-Session trailers. It stands as built, with no code change. Where this note calls R-F119-3 provisional (three
places above), read it as RATIFIED from that date. The clause's own words ("conflicts textually") are carried into
the 28.H draft, which is no earlier than 2026-11-04.
