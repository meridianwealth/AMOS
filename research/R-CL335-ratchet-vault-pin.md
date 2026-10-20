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

## 7. Independent break test and build (session prod-49, 2026-10-20)

*Appended; sections 1 to 6 above are prod-18's and stand as written.* R-CL335-1
was RULED by Hussain on 2026-10-20 (ledger addendum 819, *"adopt e."*, then
*"recommendation ratified"*). F91 moved to prod-49 on his direct hand. Before
building, this session re-ran the break test independently and attacked E.

### 7.1 Sources added (graded)

| Grade | Source | What it says, and how it bears |
|---|---|---|
| A | Luo, Hariri, Eloussi, Marinov, *An empirical analysis of flaky tests*, FSE 2014 (DOI 10.1145/2635868.2635920), 201 fixing commits in 51 projects; replicated and extended by later studies (Android, Mozilla, Microsoft) | a test whose verdict changes without a change to the code under test is FLAKY; test order dependency and dependence on external resources are among the named root causes. The two ratchet tests were flaky in exactly this sense, their verdict a function of another repository's working copy |
| A | Parry, Kapfhammer, Hilton, McMinn, *A Survey of Flaky Tests*, ACM TOSEM 31(1) art. 17, 2021 (DOI 10.1145/3476105), 76 papers | flaky tests "do not give a clear indication of the presence of software bugs and thus limit the reliability of the test suites that contain them"; mitigation by removing the nondeterministic input is the repair class E belongs to |
| A (against) | Kula, German, Ouni, Ishio, Inoue, *Do developers update their library dependencies?*, Empirical Software Engineering 23(1), 2018: 4,600+ GitHub projects, 81.5% keep outdated dependencies | a PIN GOES STALE: pinned versions are updated far less often than they should be. This is the argument against E, and it is E's P5 gap. The reading taken from it: the pin must move as a by-product of the act that already happens (every fold that moves the literal), never as a separate chore, and what the pin does not see must be NAMED every run (the non-gating line), not left to be noticed |
| primary docs | git, gitsubmodules(7), as in section 2 | unchanged |

Reconciled. The code shows the two tests reading the working copy. The vault
and ledger show the ruling (addendum 819) and the door writing rows
uncommitted. The literature names the class: a flaky test, whose repair is to
make the verdict a function of the commit. Kula et al. argue the other way, and
are answered by tying the re-pin to the fold rather than leaving it a chore.
Nothing in the literature disagrees with the mechanism. The disagreement is
only about staleness, and section 7.3 measures it.

### 7.2 Reproduction

- `research/cl335_ratchet_pin/proto.py`, re-run 2026-10-20: P0 to P5 exactly
  as in section 5.
- `research/cl335_ratchet_pin/replay.py`, re-run: now **44 commits, planted RED
  on 31, shrink RED on 1**. The status quo has got worse since section 4's
  20 of 29.

### 7.3 New simulation: concurrent sessions

`research/cl335_ratchet_pin/mc_concurrency.py`, seeded, writes nothing:
200 worlds of 720 hours, run on seeds 335 and 9071.

The rates are DERIVED from our own ids: CL-305 to CL-341 is 36 faults in
about 72 hours, so 0.5 an hour. The door's commit latency has never been
measured, so it is SWEPT at 1, 6 and 24 hours. A fold lands about 24 hours
after its fault; 30% of folds measure on a stale vault view up to 6 hours old;
in 10% of worlds an undone fold is planted.

Both seeds agree to within 0.4 points.

| reading | false-RED hours | verdict moves within one repo commit |
|---|---|---|
| live (status quo) | 38.5% | 39% of commits |
| A, the vault HEAD of the moment | 42% / 80% / 98% (latency 1 / 6 / 24 h) | 1 to 38% |
| D, only the planted test made relative | identical to live | identical |
| **E** | **0.00%** | **0%** |

**Finding 1, not in sections 1 to 6.** E's count ratchet ALONE catches an
undone fold on only about 1% of the hours it persists. The next fold
re-measures the literal and ABSORBS the undone fold into it. The live reading
has the same weakness. The planted world never showed it, because it never
ran a second fold.

The tooth that does hold is the GROW-ONLY folded set the estate already runs:
`FOLDED_CL_IDS` and `test_the_folded_fault_set_may_only_grow`. An id once
folded that loses its disposition stays RED for as long as it stays undone,
whatever the literal says. With it, detection is 100% at 0% false RED.

Stated honestly: that 100% holds by construction in the model, and the real
test carries its own plant (`test_a_planted_undone_fold_is_caught`). What the
simulation measures is that E adds no false RED and leaves that tooth whole.
**The undone-fold protection therefore rests on the grow-only set, not on the
count.** The count's job, after this change, is to keep the literal tight
against a fixed commit (P4).

**Finding 2: a guard dropped, then moved.** A monotone-pin guard written as a
TEST, refusing a pin older than its predecessor, reads 6 to 13% false-RED
hours under stale folds. It also protects nothing the grow-only set does not
already protect: a backward pin only widens the gap for a while. Under
break-test rule 14 ("drop the fix if it cannot be made honest") it is NOT a
test. It lives instead where it costs nothing: `id_registry.measure_pin`
refuses, at measuring time, a pin that does not descend from the current one.

**The gap, measured.** Rows on the working copy the pin does not see: a mean
of 1.3, 2.9 and 6.1 at latencies of 1, 6 and 24 h, at most 21. Each is named
by the non-gating line and held by its FAULT_CLASS entry and its cluster.

### 7.4 What was built (R3: what the mechanism does that the check does not require)

- `adaptive_apex/governance/id_registry.py` gains four things.
  - `build_index_at(vault, commit)`: the same parsers, with git objects as the
    input. An unknown pin RAISES, naming the commit.
  - `unfolded_cl_ids`: ONE definition of the ratchet's quantity, read by the
    tests, the tool and the plants.
  - `cl_ids_since_pin`: the non-gating line.
  - `measure_pin` and `PinRefused`: they measure at a commit; refuse a
    backward pin; and name the ids that LEFT (measured against repo HEAD's
    dispositions) and the ids that ARRIVED.
- `tools/ratchet_pin.py`: `measure` prints the two lines a fold writes;
  `since` prints the non-gating line.
- `tests/test_one_register.py`: `UNFOLDED_CL_VAULT` beside the literal, and a
  module-scoped pinned fixture. The shrink and planted tests read at the pin.
  The shrink test WARNS, never fails, naming the rows logged since the pin. A
  new test requires the pin to be a full 40-hex commit id, because "HEAD" or a
  branch name is option A again.
- Plants and twins, Q12 to Q12g, in `tests/test_f91_session_accountability.py`.
  Each builds its own git vault under tmp_path and reads nothing of the live
  estate:
  - a peer's uncommitted row moves the working copy and not the pin (status
    quo 3 against 2, E 2);
  - a fold undone is caught at the pin;
  - a literal left high fails the equality;
  - an unknown pin is refused by name;
  - the rows since the pin are named;
  - a backward pin is refused, and a forward one names what arrived and left;
  - the two readers read identical issuances on a clean vault.

**Mechanism beyond the check.** The tool's refusal of a backward pin, and
its left/arrived naming, are not required by either ratchet test. They make a
fold's literal comment checkable (which ids are its own and which are a
peer's) and stop a stale fold from re-opening the gap.

**Found by its own twin.** The first draft of `measure_pin` read the old pin
with the fold's NEW dispositions, which hid the fold's own folds from `left`.
Q12f's twin caught it; the fix reads repo HEAD's keys from git.

**Order, stated.** The Q12 plants were written after `build_index_at`, not
before it. On HEAD's code they fail at import, because the reader does not
exist there. The status-quo leg inside Q12 reproduces the defect itself
(3 against 2).

**Not built, and why.** A line in `tools/fold_clusters.py --status`, which
section 3 proposed as optional. Not part of the ruling's four items; the test
warning and `tools/ratchet_pin.py since` carry the line.

**The 22 other live-vault readers** (section 6 said 23, by another pattern)
are logged through the door as CL-342 in their own cluster,
F99-VAULT-READERS-UNPINNED. Needs a ruling: YES, because each is a check
change.

**Agreement:** all four legs agree on the mechanism.
- The A literature names the class (flaky, external state) and its repair
  (make the verdict a function of the commit).
- The replay shows the un-pinned readings flipping on most commits.
- prod-18's planted world and this session's concurrency simulation both show
  E with zero false RED.
- The plants hold the same at HEAD.

They DISAGREE in one place, and it changed the design: the count ratchet's
undone-fold tooth. Section 5's P2 shows it RED; the concurrency simulation
shows the next fold absorbing it. The reconciled reading: P2 is true for the
instant before any re-measure, and the durable tooth is the grow-only set.
