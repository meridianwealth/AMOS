# R-CL1567 — the deploy gate reads a stale index as uncommitted work

Session A15, worktree wt-A15, F119-S28-RELEASE-FLOW, 2026-12-23. Row CL-1567 (K05), logged through
the door by A12 (F347), owner A15.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/deploy_gate.py`, `uncommitted`
(HEAD 630e73d7, lines 91-111): `raw = _git(root, "status", "--porcelain=v1", "-z",
"--untracked-files=all")`, read as *"The watched files whose working-tree state is not HEAD's"*;
`restart_decision` returns `DEFER` on any watched path in it.

1. Our own data: A12's measurement (the row) and A9's addendum 1731 name the live tree's
   `.git/index.lock`, 2026-12-11 14:27:08Z, 1,286,434 bytes, still there at 2026-12-23 (`ls -la`,
   this session).
2. The failing thing's own docstring: it promises the files whose state "is not HEAD's". `git
   status` does not report that: its own documentation (`git-status`, Description) says it
   *"Displays paths that have differences between the index file and the current HEAD commit, paths
   that have differences between the working tree and the index file, and paths in the working tree
   that are not tracked by Git"*. Every answer goes through the index. **A contradiction between
   the docstring and the primitive it calls is the finding (R4 clause a).**
3. Provenance and scope: CL-244's design (2026-10-16) measured `git status` at 0.08 s on a healthy
   index; it never considered an index that cannot be re-synced.
4. Consumers: `restart_decision` and `start_decision` (`scripts/daemon_manager.py` `ensure`, the
   close-queue runner `tools/close_queue.py:219`), `daemon_manager` status (`_DG.uncommitted`,
   line 1189), and `adaptive_apex/governance/run_identity.py` `_not_named` (the loaded files whose
   bytes the named commit does not carry).
5. The store of what happened: the live tree. **Answered here** (measured below): 339 of 354
   status M/MM rows hash to HEAD's blob; over 2131 committed `.py` files, the status reader names 401
   uncommitted and a content reader 0.

## Check what exists (S3, S4)

`capability_inventory.py --check index.lock`: no module; `--check "stale lock"`, `"index drift"`:
none; `--check re-synced`: `tools/safe_commit.py` only (prints the refused re-sync once, line 524).
`adaptive_apex/governance/git_env.py` (CL-1446) removes only a lock git itself named in the same
call's stderr, and refuses any other (CL-550 differential b) — a scratch-git rule, not a reader.
`worktrees.uncommitted` and `done_index.uncommitted` are other questions (a worktree's own dirt,
verdict rows). Nothing compared a watched file's content to HEAD without the index.

## Differential

- **G1 (adopted): the gate asks the index, and the index is stale.** Predicts: files committed
  since 12-11 read MM (index holds the old blob), files added since read `D ` plus `??`, and each
  such file's disk bytes hash to HEAD's blob. All three measured.
- **G2: the files really are uncommitted (sessions editing the live tree).** Predicts: disk bytes
  differ from HEAD. Refuted for 339 of 354 M/MM rows and for all 401 `.py` the gate would list; the
  15 that differ are `.xlsx`, `.json`, `.md` and `.claude/settings.json`, none of them code.
- **G3: line endings, not the index.** Predicts: CRLF/LF-only differences with a healthy index.
  Partly true and separately measured: in a scratch repo with `core.autocrlf=true`, a CRLF rewrite
  of a committed LF file reads ` M` in `git status` while `git hash-object` gives HEAD's blob. A
  second phantom shape, same reader, same fix; it is a plant.

The row's own suggestion, `git diff --quiet HEAD -- <files>`, does NOT close it: measured on the
live tree, it exits 1 for `adaptive_apex/governance/t_three_point.py` (committed since 12-11, absent
from the stale index), because `git diff-index` without `--cached` compares *"the corresponding
tracked files in the working tree"* (git-diff-index, Description): tracked means in the index. The
row's evidence line saying it exited 0 for that file was not reproduced.

## Gap (R3)

**Missing:** a reading of "is this code HEAD's" that does not pass through the index, and any
place the stale lock is named to whoever waits on it. **Today, in its absence:** every standing
process whose watched code changed since 12-11 is DEFERRED onto committed code, for as long as the
lock stands, and the decision row says only "N watched file(s) uncommitted"; the close-queue runner
never hands over to the ruled W3 code (R-CL1463-1, addendum 1905).

## Classification

Not money, not a venue order, not the universe or compliance, not a §51/§46.3 amendment, not an
append-only rewrite, not an external send, and no NEW NUMBER in a decision path: the gate's policy
(DEFER while uncommitted) is unchanged; only its reading of "uncommitted" is corrected to the
docstring's. Engineering; no ruling owed. Removing the lock is the operator's act and is NOT done.

## Pre-mortem

Assume this failed in a month. (1) A clean/smudge filter (LFS) would make `hash-object` disagree
with the blob: none is configured here (`git check-attr filter` on `deploy_gate.py`, `close_queue.py`, `daemon_manager.py`: unspecified, no `.gitattributes`); `--stdin-paths`
applies the path's filters as `git add` would (git-hash-object, `--no-filters`: filters are
implied only for stdin content). (2) A runner restarts onto code that is committed on disk but not
yet the code a session meant: unchanged from CL-244 (commit = release point). (3) Speed: measured
1.39 s for 2131 files against 0.75 s for status; a loop's watched closure is a fraction of that.
(4) An unborn HEAD fails open as NOT_JUDGED: handled ({} from `_head_blobs` inside a work tree).
(5) A mode-only change is no longer read: the code a loop loads is its bytes; stated in the
docstring.

## Research (graded)

| Grade | Source | Used for |
|---|---|---|
| B | (vendor specification of its own free tool; nothing sold) git-status(1), Git for Windows 2.53 local docs (`/mingw64/share/doc/git-doc/git-status.html`), Description, full text | decides with our measurement: status reports index-vs-HEAD and disk-vs-index, never disk-vs-HEAD |
| B | (same) git-diff-index(1), Description, full text | shapes: without `--cached` it compares "tracked files in the working tree"; tracked = in the index, so `git diff HEAD` is not index-free |
| B | (same) git-hash-object(1), `--path` and `--no-filters`, full text | shapes: the path selects the filters applied before hashing, as `git add` would |
| B | (same) git technical/racy-git, full text | **argues the other way**: the index's cached stat data is git's designed shortcut, and git re-compares content only for racily-clean entries; trusting the index is the normal contract. Answered: that contract assumes git can rewrite the index; a lock it cannot take breaks it, and the gate's question (what will the loop load) is about bytes |
| B | (practitioners selling consulting and the book) Humble & Farley 2010, Continuous Delivery, as cited by CL-244 | shapes: release from a revision in version control; the revision's content is the unit |

No A source addresses this; the B rows are the tool's own contract, and our own measurement (D,
below) decides: the reader must compare HEAD's blob with the disk's filtered bytes.

## Reconciliation

Code ran status, the index's view. The vault (CL-244's ruled design, deploy_gate's docstring) intended
"not HEAD's". The research says status cannot answer that alone. Cause of disagreement: an
assumption (a re-syncable index) never stated, so never tested. The reconciled reader is the
docstring's.

## Measured on our stores

Measured on this tree's live store, the live working tree `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`,
2026-12-23 (derived from data, `research/data/R-CL1567/live_measure_2026-12-23.txt`): HEAD 249b4161;
2131 committed `.py` under `adaptive_apex/ scripts/ tools/`; the status reader names 401
uncommitted, the content reader 0; `restart_decision` over the four files the row names: old
`DEFER_UNCOMMITTED`, new `RESTART`; `index_lock` reads `{since 2026-12-11T14:27:08+00:00, bytes
1286434}`. Status M/MM rows over the whole tree: 354, of which 339 equal HEAD by `hash-object`.

## Simulation

No figure, threshold or policy moves (Classification), so no Monte Carlo is owed: the replay on the
live store above is the measurement, and the plants are the measured shapes. The claimed
`scripts/mc_cl1567_content_gate.py` is not written.

**Simulation leg (planted run):** tests/test_cl1567_content_not_index.py — 4 plants (stale index,
lock named, real edit under a stale index listed alone, CRLF rewrite) RED on 630e73d7, 4 twins on a
healthy index GREEN (`research/data/R-CL1567/plants_on_head_630e73d7.txt`); 8/8 on the build.

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell: not a statistical claim; every shape planted.
- Uncounted trials: one alternative tried and dropped (`git diff --quiet HEAD`, refuted above).
- Cost differences: two git calls (`ls-tree -r`, one `hash-object --stdin-paths`) instead of one;
  1.39 s on 2131 files.
- A settled ruling it re-opens: none; CL-244's policy unchanged.
- An existing module it duplicates: none (Check what exists).

## What the mechanism does that the check does not require (R3)

The plants ask that a stale index does not DEFER and that the lock is named. The mechanism also
corrects the other three consumers of `uncommitted` (daemon_manager status, `start_decision`'s
START_UNCOMMITTED patch record, and `run_identity`'s not-named check), reads a CRLF-only rewrite as
committed, carries the lock on every decision ROW (`deploy_decisions.jsonl`, `index_lock`), so the
record says since when, and never touches the lock.

**Agreement:** the three legs agree. The code read the index, the ruled design meant content, and
git's own documentation says status cannot give content against HEAD; the one disagreement is with
the row's own evidence (diff HEAD on t_three_point.py), measured and recorded above.
