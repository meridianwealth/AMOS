# R-CL749: the off-site remote is pushed to and never restored

Session A4, worktree wt-A4, 2026-11-17. Cluster F104-NO-BACKUP, row CL-749
(logged into F104 by the closure check of 2026-11-16; close
F104-20261116T124722Z-138 came back NOT_CLOSED on it).

## Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, row
CL-749: *"A backup that pushes is never test-restored: no check clones the
backup remote and proves the tree and the live stores can be rebuilt from it"*,
evidence *"no restore path in backup.py, run_backup.py or the CL-368 gate"*.

- Step 2, the failing thing's OWN docstring, answers HALF the claim.
  `adaptive_apex/governance/backup.py` names five acts, one of them
  *"`restore_drill` the copy restored into a scratch directory: each bundle
  cloned and every recorded head and tree compared, every store re-hashed
  against the manifest."* So *"no restore path in backup.py"* is wrong for the
  D: copy.
- Step 5, the store: `data/governance/backup/runs.jsonl` (live tree), 21 run
  rows, 2026-10-28 to 2026-11-17. The 2026-10-28 row carries
  `drill_ok: true, drill_checked: 1648, drill_s: 13.74`; the other 20 carry
  `drill_ok: null` (not due: the drill is monthly as ruled, addendum 863,
  `DRILL_EVERY_DAYS = 30`; next due 2026-11-27). Measured on this tree.
- Step 3, provenance and scope: the stores are copied to D: ONLY by design
  (the docstring: *"The stores never leave the machine"*; the evidence branch is
  never pushed). So *"the live stores can be rebuilt from [the remote]"* is not
  a gap: it is a stated, ruled scope (859/863).
- What SURVIVES (clause (b): nothing on record answers it): the GitLab remote.
  `push()` re-reads the remote head with `ls-remote` and compares the sha
  (`PushResult.matches`); nothing reads the remote's OBJECTS back. Clause (a):
  the row (vault) and the module (code) contradict on "no restore path"; the
  finding is that the row was scoped from the push path alone.

## Differential

1. **G-REMOTE: the off-site remote is never cloned back.** Evidence for:
   `run_backup.py` step 3 calls only `B.push`; `push()` ends at `ls-remote`. No
   code path runs `git clone` or `fetch` against `Target.url`.
2. **G-COPY: the D: drill is not a real restore** (it tests the copy against
   its own manifest, not against the live source, and is monthly). Evidence
   against: the manifest is built from the live bytes hashed at copy time and
   re-hashed from the destination before the rename (`copy_estate`); the drill
   clones every bundle and compares every head and HEAD tree; cadence is RULED
   (863, "a monthly restore drill"), with the nightly proposal open as R-CL368-2.
   Re-opening it would re-ask a settled ruling.
3. **G-BOOT: a restore that boots the estate** (suite green on a restored tree).
   Larger than the row; `.env` and `secrets/` are excluded by design, so a boot
   test would need credentials the backup deliberately does not carry.

Separating evidence: G-REMOTE is the only one where code has NO path at all;
G-COPY has a path, a ruled cadence and a passing record; G-BOOT is outside
the row's words. Diagnosis: G-REMOTE. Locus `adaptive_apex/governance/backup.py`.

## Gap (R3)

**Missing:** a restore of the off-site remote. **What the system does today
in its absence:** it proves the remote's ref NAMES the acknowledged sha
(`ls-remote`) and assumes the objects behind it are present, intact and
readable with the credentials the nightly runs under. A remote that lost or
corrupted objects after the push, or whose read access was revoked while the
ref stayed, reads `OK` every night.

**What the mechanism does that the check does not require:** (1) it
re-hashes EVERY object (`git fsck`), not only the head; (2) it accepts a remote
that moved ON past the acknowledged head and fails one rewound or rewritten past
it (ancestry, not equality), so a person's later push is not a false alarm;
(3) it reads `REMOTE_DRILL_OVERDUE` when the remote is pushed to and no remote
drill has passed within the ruled cadence plus two days, so a drill that stops
running is itself seen; (4) it uses the declared URL, not the local remote's
config, so a re-pointed `origin` cannot make it test the wrong place.

## Classification

Not money, not a venue order, not the universe or compliance, not a §51/§46.3
amendment, no append-only rewrite. Not an external SEND: the drill is a read
(a clone) from the estate's own GitLab, on nights the ruled `--push` already
contacts it. No NEW NUMBER in a decision path: the cadence reuses the ruled
`DRILL_EVERY_DAYS` (863) and the existing `+2` day grace. One a-priori choice:
`REMOTE_DRILL_FAILED` is RED, matching `REMOTE_MISMATCH` (both say the off-site
copy does not hold what the record claims). Within the delegation interval.

## Pre-mortem

Assume this failed in a month. Why?
- The scheduled task runs with a deploy key that can push but not clone (a
  write-only key does not exist on GitLab: deploy keys are read or
  read-write; a read-write key reads). Covered: a clone failure is a named
  problem and RED.
- The trunk clone grows past the timeout. Measured 41 s at 167 MB; timeout
  1800 s. A 40x growth would be needed.
- `%TEMP%` on C: fills with a 167 MB clone. It is a `TemporaryDirectory`,
  removed after the run; the copy already reserves 5 GB on D:.
- Someone force-pushes the trunk on GitLab: the drill fails RED by design
  (ancestry). That is the event it exists to report.
- The drill never runs because `--drill never` is set in the task: then
  `REMOTE_DRILL_OVERDUE` fires after 32 days.

## Research (graded)

| Grade | Source | What it says | Seller's interest |
|---|---|---|---|
| A | Bairavasundaram et al., "An Analysis of Data Corruption in the Storage Stack", USENIX FAST 2008 (1.53 M disks, 41 months) | silent corruption occurs on enterprise and nearline storage and is caught only by reading data back and checking it | none (peer-reviewed) |
| A | Schroeder & Gibson, "Disk failures in the real world", USENIX FAST 2007 | replacement rates far above datasheet MTTF; storage loss is routine, not exceptional | none (peer-reviewed) |
| B | GitLab, "Postmortem of database outage of January 31" (2017) | five backup mechanisms, none tested by a restore; the one that worked was incidental | GitLab sells hosting, the remote this estate uses |
| B | git-scm.com, `git-receive-pack` (read 2026-11-17) | receive-pack runs connectivity checks *"that validate the existence of all objects in the transitive closure of reachable objects"* on push | sells nothing (project documentation); **argues the other way**: a successful push proves the remote HAD every object at push time |
| B | docs.gitlab.com, "Repository checks" (read 2026-11-17) | `git fsck` checks are offered for GitLab Self-Managed and Dedicated, opt-in, at most monthly; the page does not cover GitLab.com | GitLab sells it |
| C | the general maxim "a backup is only as good as its last restore" (quoted in the row) | | never leaned on |

Decided on A: storage corrupts silently and only a read-back detects it. The
counter-source (receive-pack) is right that `ls-remote` after a successful push
is strong evidence AT PUSH TIME; it says nothing about the weeks after, which is
the window the A sources measure. The GitLab repository-check page shapes the
build: the host's own fsck is not documented for gitlab.com, so the estate
cannot assume the host checks for it.

## Reconciliation

Code (what runs): a monthly D: drill that passed once, and `ls-remote` for
the remote. Vault (what was ruled and intended): 863 ruled "a monthly restore
drill"; CL-749 says no restore exists. Research: only a read-back detects
silent loss. **Why they disagree:** the vault row is a stale/mis-scoped reading
(it saw the push path, not `restore_drill`); the code carries an unbuilt intent
(863's drill was built for the D: copy and never extended to the remote,
which the docstring's own GitLab-2017 citation argues for). Reconciled picture:
extend the ruled drill, at its ruled cadence, to the remote. No ruling
re-opened.

## Own measurement (measured on this tree, 2026-11-17)

- `runs.jsonl` (live): 21 runs; the copy drill passed 2026-10-28 (1,648 files,
  13.74 s); pushes since 2026-11-15 (vault) and 2026-11-17 (trunk, 1,804
  outgoing after CL-727's acknowledgement), every one `matches: true`.
- Real remotes, cloned back by hand then by the built `remote_drill`: trunk
  `refs/heads/m14/kc4-spa-and-library-backtesting` 15 s clone, 20 s full fsck,
  167 MB, head `a9335a96` = the recorded `remote_head_after`; vault `master`
  4 s, 11 MB, head `9f393aa0` = recorded, HEAD tree `7b0b5f1f` equal to the
  local vault's. Built drill: repo 41.28 s OK, vault 5.01 s OK.
- `reading()` on the live record after the build: `OK` (the first push lies
  inside the 32-day grace), so deploying raises no alarm; the remote drill is
  due (none on record) and runs on the next push night.

## Simulation

`scripts/mc_cl749_remote_restore_drill.py`, on the shipped
`backup.remote_drill`: 8 fault kinds per seed (healthy, moved_on,
corrupt_loose, corrupt_pack, missing_obj, rewound, deleted_ref, unreachable).
Fixed seeds 1-3: GREEN, 24 worlds; the drill passes all 6 healthy/moved_on
worlds and fails all 18 fault worlds. Fresh seeds 11 and 29: GREEN. The plant
`--plant-ls-remote` (the pre-CL-749 proof): RED, it passes all 9 object-level
fault worlds (corrupt_loose, corrupt_pack, missing_obj on every seed).
Scenario check against the research: silent corruption (corrupt_*), loss
(missing_obj), access loss (unreachable) and rewrite (rewound, deleted_ref) are
each a world; host-side rollback to an OLDER intact state is `rewound`.

## Break-test before adopting

- Reused holdout / hindsight labels / small N per cell: no figure is fitted;
  the gate's worlds are synthetic faults, each a separate cell, three fixed and
  two fresh seeds; nothing is tuned to them.
- Uncounted trials: one design, one gate, no variants tried and dropped.
- Cost differences: ~46 s and a transient 178 MB once a month.
- A settled ruling it re-opens: none. 863's cadence is reused, not changed;
  R-CL368-2 (nightly drill) stays open and would move both drills together.
  859's "the stores never leave the machine" is respected (nothing is sent).
- An existing module it duplicates: `restore_drill` restores the D: bundles,
  not the remote; `remote_head` reads a sha, not objects. Checked with
  `tools/capability_inventory.py --check restore` and `--check clone`.

**Agreement:** all three legs agree the remote needs a read-back: the A
sources say only a read detects silent loss, the simulation shows `ls-remote`
passing every object-level fault the drill fails, and our stores show the
remote healthy today (so the drill starts green, not as an alarm). Where they
DISAGREE: the counter-source shows the push itself proves completeness at push
time, so the drill's value is only in the window after; the measurement cannot
show that window ever going wrong here (n = 0 incidents), so the build's value
is insurance, not a measured loss.
