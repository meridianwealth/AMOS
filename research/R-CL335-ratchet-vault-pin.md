# R-CL335 — the register ratchet reads a vault no close can pin

Session adaptive-apex-oneclick-prod-18, 2026-10-19. Fault CL-335 (F91,
logged through the door by this session). This note was asked for by
amos-assistant ("research it solved for Hussain, since it is the cause of most
of today's red closes") and is the evidence for a proposal. Changing what a
check reads is a check change (R3), so it is HIS ruling, routed by addendum
718. Nothing here is built.

## 1. The defect, from the code

`tests/test_one_register.py`'s fixture is `build_index()` with no argument.
`adaptive_apex/governance/id_registry.py` resolves that to `DEFAULT_VAULT`,
the vault WORKING COPY (and it does not read `AMOS_VAULT`). Two tests compare
that reading with the repo:

- `test_the_unfolded_fault_set_may_only_shrink` asserts the number of active
  fault ids with no `CL_DISPOSITION` is at most `UNFOLDED_CL_BASELINE`.
- `test_a_planted_unfolded_fault_is_caught` asserts that number plus one
  EQUALS `UNFOLDED_CL_BASELINE + 1` once CL-37's disposition is removed. This
  is an exact equality on the literal.

The door (`tools/log_fault.py`) writes a new row into the vault working copy,
plus `FAULT_CLASS` and the cluster in the repo working copy. It never touches
the literal. So **every fault logged anywhere turns both tests RED for every
session, at every repo commit, until some fold raises or folds it.**
**Every disposition a peer holds uncommitted also moves the count.** The
verifier's T check (CL-325, addenda 4 to 6) reruns the reds in a worktree of
repo HEAD. The vault is a second repository the worktree cannot hold, so T
inherits the flip.

## 2. Sources (graded)

| Grade | Source | What it says |
|---|---|---|
| A | git, `gitsubmodules(7)` (git-scm.com/docs/gitsubmodules, read 2026-10-19) | *"The gitlink entry contains the object name of the commit that the superproject expects the submodule's working directory to be at."* And: *"since submodules are fixed to an arbitrary version, the other project can be independently developed without affecting the superproject, allowing the superproject project to fix itself to new versions only when desired."* |
| B | this estate's own rule, `CLAUDE.md` CL-167 extension and addendum 776 (`safe_commit` pins the bytes a dry run showed) | a reading taken for a decision names the exact bytes it stood on, and a reading of moving bytes is refused |

git's own answer to "one repository depends on another that moves
independently" is to record the other's COMMIT in the depending repository and
move it only by a deliberate act. That is option E below.

## 3. The options

- **(A) The verifier pins the vault at its HEAD** (a vault worktree) for the
  ratchet, and the test reads the vault HEAD.
- **(B) Move the ratchet's inputs into the repo** (a copy of the fault log's
  ids).
- **(C) Read both, and name which.**
- **(D) Keep reading live, and make only the planted test relative**
  (`n_planted == n + 1`, no literal).
- **(E) Pin the vault commit beside the literal.** `UNFOLDED_CL_VAULT = "<sha>"`
  sits next to `UNFOLDED_CL_BASELINE` in the test file. Both tests read the
  registers AT THAT VAULT COMMIT through `git show`, parsed by the same
  functions `build_index` uses. A fold that moves the literal measures against
  a committed vault and moves the pin in the same act. A non-gating line
  reports the fault rows logged in the vault since the pin.

## 4. Measurement on our own stores

**Option A, replayed on history.** `research/cl335_ratchet_pin/replay.py`
takes every repo commit since 2026-10-16 that changed the ratchet's inputs
(29 commits). Each is paired with the vault commit current at that instant
(the newest vault commit with an earlier committer time), and both tests'
quantities are read with HEAD's parser.
- The planted test reads **RED on 20 of 29**.
- The shrink test reads **RED on 1 of 29**.
- The cause is in the rows: literals were measured against the working copy,
  and door rows sit uncommitted in the vault for hours. Example: at f272f27 the
  literal is 50 and vault HEAD 893f545 reads 41.

Pinning "whatever the vault HEAD is" therefore moves the flip from working-copy
time to commit time; it does not remove it.

**The status quo, live, now.** Measured at 18:2x on 2026-10-19:
- At repo HEAD 0531819 against the live vault, the count reads **37 against
  the literal 35**, so both tests are RED in every session.
- The cause: this session logged CL-337 and CL-338 through the door; their
  fold is built but not yet landed.
- The same repo commit against vault HEAD 2d4e2a9 also reads 37, because those
  door rows' Status cells were written since.
- Earlier the same day, F86's close (twice, prod-8a), F21's (prod-07) and
  F20's (prod-2f) were each refused on these two tests, for rows none of them
  owned (addendum 785's dated notes, prod-8a's report).

**(B)** would put a second copy of the fault log's ids in the repo. That is
the R-002 shape this programme exists to remove, and addendum 416 makes the
vault's `open-items.md` the ONE register. It is rejected on the record, with
no measurement needed.

**(C)** still gates on the live half, so its verdict still flips. The naming
it adds is what CL-337 already does for T. Rejected as a fix; its naming
survives inside E as the non-gating report.

**(D)** In the planted world below, an uncommitted peer row still turns
the shrink test RED (36 > 35). Dropping the equality also lets the literal go
slack: after a fold lowers the count, nothing forces the literal down, and the
shrink test loses that many faults of teeth. It fixes neither half.

## 5. Simulation (break test of E)

`research/cl335_ratchet_pin/proto.py` builds a real git vault from the
committed register, measures the literal at the pin, then plants. Run on
2026-10-19 against HEAD-plus-the-F91-fold:

| Plant | Status quo (working copy) | E (pinned commit) |
|---|---|---|
| P0 measured at the pin | 35, both GREEN | 35, both GREEN |
| P1 a peer's door row, uncommitted | **36, both RED** (the flip) | 35, both GREEN |
| P2 a fold undone (CL-01's disposition removed) | — | **36, both RED** (teeth kept) |
| P4 a disposition added, literal not lowered | — | planted **RED** (the literal must stay tight) |
| P3 a pin the vault does not have | — | **REFUSED**, naming the commit |
| P5 the row COMMITTED after the pin | — | 35, GREEN: not seen until the pin moves (the gap) |

**Known gap (P5).** Under E a fault logged after the pin does not move the
ratchet until the next fold re-pins. Two things already catch such a row the
day it is logged, and neither depends on the ratchet:
- the door writes its `FAULT_CLASS` entry and its cluster in the same act,
  held by `test_every_logged_fault_has_a_class_and_no_class_is_invented`;
- `tools/fold_clusters.py --status` lists every open row by cluster.

E adds one non-gating line: the rows logged in the vault since the pin, by id,
printed by the ratchet test's module and by `tools/fold_clusters.py --status`.
The ratchet's own job, "a fault was logged or a fold was undone", narrows to
"a fold was undone, or the literal is not the count at its pin". That part is
deterministic.

**Agreement:** the three legs agree on the mechanism and the choice.
- The A source says pin the other repository's commit and move it
  deliberately.
- The replay on our own history shows the two un-pinned readings (live, and
  HEAD at the time) flip on most commits.
- The simulation shows E removes the flip while keeping both teeth (P2, P4).
- They disagree on nothing measured. E's price is the P5 gap, which the
  simulation shows and the door's own record covers.

## 6. Proposal for Hussain (R-CL335-1, solved, not built)

**Recommendation: E.**
1. `tests/test_one_register.py` gains `UNFOLDED_CL_VAULT`, the vault commit
   the literal was measured at.
2. `id_registry.build_index_at(vault, commit)` reads every declared register
   at that commit through git, parsed by the existing functions.
3. The shrink and planted tests read `build_index_at` at the pin.
4. A fold that moves the literal moves the pin in the same act, measured
   against its own committed vault rows.
5. A non-gating line names the rows logged since the pin.

Every other vault-reading test (23 more files read `build_index()` or the
vault path) is unchanged by this ruling. They carry the same class and are
named for a later act, not folded in here.

**Break-tested:** P0–P5 above.

**Known gap:** P5, as stated.

**What re-opens it:** a ratchet verdict that differs between two runs on one
repo commit, or a fold undone that the pinned test does not catch.

**The question:** adopt E, yes or no?
