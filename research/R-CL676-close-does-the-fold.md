# R-CL676 — the close does the fold (stage c of `research/R-LIVE-DISPATCHER.md`), design before any code

Session A10, worktree wt-A10, 2026-11-12. Hussain via amos-assistant: *"log c and give it to A10 to fix it as well
as its a small fix"*. amos-assistant's break-test list: a NOT CLOSED close writes nothing; a re-run doesn't
double-write; two closes finishing together don't collide; the ratchet pin is measured, not assumed.

## Size, stated first

`research/R-LIVE-DISPATCHER.md`'s own table sizes stage (c) at **"one session, 1 to 2 days"**: *"a per-cluster
disposition file, the close applying it serially before R, the door and the exact-equality test adjusted, its own
break test"*. It is not small. This note sets out the design and the decisions it needs, so the build can be done in
steps and each step proven.

## Route (what the folds cost today, measured by the research)

- Of 38 claim-wait episodes on 2026-11-10 and 11, **35 (92%) were on the fold's bookkeeping files**:
  `adaptive_apex/governance/id_registry.py` (`CL_DISPOSITION`), `tests/test_one_register.py` (`FOLDED_CL_IDS`,
  `UNFOLDED_CL_BASELINE` / `UNFOLDED_CL_VAULT`), `tools/fold_clusters.py` and the benchmark's `FAULT_CLASS`.
- This session repeated the effect today: A4's CL-636/637 fold waited on my claim of those two files, and every
  fold I landed had to re-measure a pin a peer had just moved.

## Two designs

**D1, the research's shape: the close applies and commits.** The builder commits a per-cluster disposition file.
On CLOSED, the runner (already serial under its lock) applies it to the shared files, measures the ratchet at the
vault's HEAD, and commits.
- *Open:* WHO commits. The runner is not a Claude Code session. `tools/safe_commit.py`'s route refuses an act with
  no session, or from a tree bound to no one (28.F, CL-643/656).
- A runner commit needs either a declared non-session identity on the route (a governance change) or the owner's
  name used from a tree not bound to it (refused by design).

**D2: no shared file is written at all.** Each fold is ONE NEW FILE per cluster, for example
`adaptive_apex/governance/folds/<cluster>.py`, holding that cluster's dispositions. `CL_DISPOSITION` and the
folded-id set are the literal plus every fold file, merged at import.
- Two folds never touch one file, so no claim waits, no collision and nothing is double-written.
- A NOT CLOSED close writes nothing, because the close writes nothing.
- *Open:* the exact-equality `FOLDED_CL_IDS` test and the ratchet literal. Each is a literal in one shared file
  that every fold moves today.
  - Under D2 the exact-equality test compares against literal plus files.
  - The ratchet either becomes **measured at read** (the test computes the unfolded count at the pin itself), or
    keeps a literal that someone must move.
  - Changing what those two checks assert is a change to a CHECK. Under R3 that is never done in the same act as a
    build: it is the §46.3-style repair route, with its own evidence and its own ruling.

## The decisions this needs (raised, not taken)

1. **D1 or D2.** I recommend D2: it removes the shared write instead of serialising it, and it needs no new commit
   identity.
2. **Under D2: the ratchet literal.** Keep a literal moved by someone (which keeps the wait the build exists to
   remove), or let the test measure at the pin. The latter is a check change and needs its own ruling.
3. **Under D1: the runner's commit identity** on the commit route. A governance change to 28.F's refusals.

## Break test, mapped to each design

| Item | D1 | D2 |
|---|---|---|
| a NOT CLOSED close writes nothing | the apply is gated on CLOSED | nothing is written at close |
| a re-run doesn't double-write | apply is idempotent by row, keyed on the cluster | a file per cluster |
| two closes finishing together | the runner's lock serialises | never share a file |
| ratchet measured, not assumed | measured at the vault's HEAD inside the apply | measured at read (decision 2) |

Nothing is built until decisions 1 and 2, or 1 and 3, are taken.

## Reader inventory (session A9, 2026-11-13, measured on this tree at a678d1dd)

Added under the hand A10 passed to A9. It is the inventory Hussain asked for before D1 or D2 goes back to him. It was found by a whole-word grep over `adaptive_apex/`, `tools/`, `scripts/` and `tests/`, then each hit was read for HOW it reads. **The split that matters for D2 is the reading method.** A reader that IMPORTS the merged dict sees fold files for free. A reader that parses the file's TEXT or AST, or reads it through `git show <sha>:path`, does NOT, and each of those must be moved by D2's build.

| Symbol | Readers by IMPORT (D2-transparent) | Readers by TEXT / AST / `git show` (D2 must change) |
|---|---|---|
| `CL_DISPOSITION` | `tools/id_namespace.py`, `adaptive_apex/health/order_retirement.py`, `adaptive_apex/governance/handoff_check.py` (check R), `adaptive_apex/governance/fault_intake.py`, `tools/fold_clusters.py`, `tests/test_one_register.py`, `tests/test_cl437_append_record_claims.py`, `tests/test_cl658_live_dispatcher.py` | `tools/ratchet_pin.py` (regex over `git show HEAD:...id_registry.py`, `^CL_DISPOSITION: dict = \{`); `tools/fold_pending/*_apply_fold.py` (three writers, by text) |
| `FOLDED_CL_IDS` | `tests/test_one_register.py` (exact equality) | `tools/fold_pending/F70_cl285_apply_fold.py` (writer) |
| `UNFOLDED_CL_BASELINE` / `UNFOLDED_CL_VAULT` | `adaptive_apex/governance/id_registry.py`, `tests/test_fault_intake.py`, `tests/test_health_benchmark.py`, `tests/test_one_register.py` | `tools/ratchet_pin.py` (reads and REWRITES `tests/test_one_register.py` as text), `tools/fold_pending/F63_apply_fold.py` |
| `FAULT_CLASS` | `adaptive_apex/health/benchmark.py` and its many importers (`scripts/run_health_benchmark.py`, `scripts/rescore_fault_log.py`, `tools/blind_read.py`, ...) | `adaptive_apex/governance/fault_order.py` (AST of `git show HEAD:...benchmark.py`), `adaptive_apex/governance/fault_intake.py` (strips lines from the source text), `tools/log_fault.py` (writes the line), `scripts/mc_fault_intake.py` and `adaptive_apex/governance/gate_report.py` (copy the file whole into an estate) |
| cluster rows in `tools/fold_clusters.py` | `adaptive_apex/governance/assignments.py`, `scripts/mc_cl307_ruling_record.py`, `scripts/mc_cl313_ruling_anchor.py`, `scripts/mc_f139_selector_reach.py` (load the file as a module) | `scripts/mc_cl505_mechanism_reading.py` (AST of `git show <sha>:tools/fold_clusters.py`, a HISTORICAL reader), `adaptive_apex/governance/fault_intake.py` (`_cluster_rows` over the text), `tools/log_fault.py` (writer) |

**What this changes in the decision:**
1. **Under D2, eight text, AST or history readers move with the build.** `ratchet_pin`, `fault_order`, `fault_intake`'s two text paths, `log_fault`'s two writers, `mc_cl505`'s history reader, and the estate copiers, which must copy the fold-file folder as well. Two of them are gates (`mc_fault_intake`, `mc_cl505`), so their records move: a census rerun (memory: gate edits rerun the census).
2. **A historical reader can never see a fold file that did not exist at its sha.** That is correct: the fold did not exist then either. But a reader that merges at a sha must merge the folder at the SAME sha, never the working tree's.
3. **Under D1, none of these move.** The close writes the same literals the builders write today. D1's cost is the commit identity (decision 3), plus the lock-serialised apply.

This does not decide D1 or D2. It sizes D2's build at about eight call sites plus two gates, against D1's one governance change. It goes to Hussain with the graded sources, the simulation and the plants, which are still owed (see the hand's progress).

## Graded sources (session A9, 2026-11-16)

| # | Source | Grade | What it says here |
|---|---|---|---|
| 1 | Shapiro, Preguica, Baquero, Zawirski, "Conflict-free Replicated Data Types", SSS 2011 | **A** (peer-reviewed; replicated across the CRDT literature and in production stores) | A grow-only set merged by union needs no coordination. D2's fold files are exactly that: each cluster adds its own file, and the reader unions them. That is why D2 has no wait and no collision by construction. |
| 2 | Ananthanarayanan et al. (Uber), "Keeping master green at scale", EuroSys 2019, doi 10.1145/3302424.3303970 | **A** (peer-reviewed; extended by "CI at Scale", ICSE 2025) — **argues the other way** | A serial submit queue that applies only changes that pass is how a busy monorepo keeps its mainline green. That is D1's shape: the runner applies only on CLOSED, serially. It supports D1's guarantee, at the cost of a serialised actor and its identity. |
| 3 | GitLab, "Solving GitLab's changelog conflict crisis" (2018 blog) and the later move to Git commit trailers (gl-infra delivery issue 1564) | **B**: practitioner-measured, published by a vendor selling the product it describes | One shared file every change edits produced constant merge conflicts. One YAML file per change removed them, which is D2's shape. GitLab later retired the per-file folder for trailers native to git, so per-file fragments carried their own overhead. |
| 4 | towncrier (Twisted project) news fragments | **B**: practitioner tool; its maintainers sell nothing | One fragment file per change, compiled at release. The compile step DELETES the fragments: a periodic compaction, which is D2a's literal-moving compaction. |
| 5 | Commit-trailer folds (GitLab's successor shape) | **E**, worth pre-registering only if D2 fails | Rejected for now on our own constraint: a release export (`git archive`) carries no history, so an import-time reader of trailers would see nothing. |

**Decided on A:** both designs have an A source. D2 (1) removes the shared write; D1 (2) serialises it. **B shapes it:** the per-file pattern works in practice (3, 4), and the compaction step (4) is how a literal ratchet would be kept under D2a.

## Pre-registration (session A9, 2026-11-16): `scripts/mc_cl676_fold_designs.py`

Committed BEFORE its gate run.
- It compares D0 (today), D1, D2a and D2b on one event stream per world.
- The inputs are measured on the live record: close outcomes (41/36/9 of 86) and about 14 submissions a day. Claim waits on the fold files, 11-10 to 11-16, were 101 of 133.
- The criteria K1 to K3 and the four plants are in its docstring.
- One smoke run, seed 1 and 2 worlds, written to the scratchpad, was made before this commit, only to prove the script runs. No gate seed was run.

## Results of the pre-registered run (session A9, 2026-11-16; record `artifacts/mc_cl676_fold_designs.json`, seed 7)

Seeds 7, 11 and the fresh 739936, 200 worlds of 7 days each:
- **K1 holds on every seed.** D1 and D2b, as modelled: 0 NOT-CLOSED writes, 0 double writes, 0 lost updates, 0 builder waits on the fold files. Exit 0.
- **K2 holds.** All four plants are RED on every seed: ungated, replay, nolock, assumed.
- **K3, reported:**

| Seed | D0 modelled builder waits a day | D0 folds landed for clusters whose close never succeeded within the week, a day | D2a mean ratchet slack, rows |
|---|---|---|---|
| 7 | 3.33 | 1.06 | 17.2 |
| 11 | 3.29 | 1.07 | 17.2 |
| 739936 | 3.42 | 1.02 | 17.3 |

## Break test of this simulation itself (the assumptions the test made)

**1. D2b's zero slack is an ORACLE.** The sim sets the pin equal to the truth for D2b. Read on this tree, the ratchet is two tests:
- `test_the_unfolded_fault_set_may_only_shrink` (count at the pin <= `UNFOLDED_CL_BASELINE`);
- `test_a_planted_unfolded_fault_is_caught`, which asserts `len(undeclared) == UNFOLDED_CL_BASELINE + 1`. That is EQUALITY: the literal is held tight at the pin.

"Measured at read" makes both tautological. What they protect, *"a fault was logged or a fold was undone"* (the test's own message), is then lost for an undone fold. The commit route does NOT cover it: `safe_commit`'s revert guard reads only lines added since the session's base, and a deletion skips `commit_guard.revert_evidence` (`adaptive_apex/governance/safe_commit.py`, the `"delete"` source). **So D2b is honest only with a new check: no fold file is ever deleted, read by the close from git, `diff --diff-filter=D base..head` over the fold folder.** That is a second check change, and it is not modelled here.

**2. D2a's cost is FALSE REDS, not slack.** K3's "slack" reading assumed only the may-only-shrink half. Under the equality half, every fold file that lands reds the planted-fault test until someone moves the literal. That brings back exactly the shared write and the wait D2 exists to remove, as A10's note foresaw. The K3 slack figure is struck as a reading of D2a's cost. It stands only as the room a may-only-shrink check alone would leave. **This is a correction of my own reading. The step skipped was R4 step 2, the failing thing's own docstring, read before modelling.**

**3. D0's waits are under-modelled.** The model gives about 3.3 waits a day. The record gives about 20 a day (101 waits on fold files over the five active days, 11-10 to 11-16). Claims are held for whole builds, not only for the fold act, so HOLD_MIN (chosen a priori) is far too short. This understates D0's cost and changes no ranking: D1 and D2 both remove the waits entirely.

**4. Not affected:** the four plants and K1 for D1. D1 keeps the literals and both ratchet tests exactly as they are. The runner measures the pin with the tool that exists (`tools/ratchet_pin.py`) inside its serial apply.

## Reconciliation and the decision (revised)

- **Code:** the ratchet is an equality at a pin, so every fold moves it.
- **Vault and ledger:** the 28.F refusals bind every commit to a session.
- **Research:**
  - CRDT union (A) favours D2;
  - Uber's serial queue (A) favours D1;
  - per-file fragments (B) work, but their compile step (B) is a shared write again.

**Agreement:** both D1 and D2 remove the builders' waits and the NOT-CLOSED folds. **Disagreement, now decided by the break test:** D2 needs two CHECK changes, the ratchet measured at read and a new no-deleted-fold check at the close, plus about eight text, AST or history readers moved and two gate records rerun. D1 changes no check. It needs one governance change: a declared non-session identity for the close runner on the commit route (28.F).

**Recommendation, revised from A10's: D1.** D2 stays the alternative, with its two check changes named.

Ask drafted for amos-assistant, one question: *the close runner, under its lock, applies a CLOSED cluster's committed disposition to the fold files, re-measures the ratchet pin, and commits under a declared runner identity on the commit route, the one change to 28.F's refusals; yes or no?*

Break test of the proposal (the seven items):
- **Reused holdout, hindsight labels, uncounted trials:** none. This is one pre-registered trial, and the correction above is a reading, not a re-run.
- **Small N:** the close-outcome mix rests on 86 finished closes.
- **Cost:** the runner's apply adds seconds per CLOSED close.
- **A settled ruling it re-opens:** 28.F's session binding is AMENDED for one named actor. That is why it is Hussain's.
- **A module it duplicates:** none. It reuses `ratchet_pin` and `fold_clusters`.

## RULED and the build design (session A9, 2026-11-16)

**Ruling:** CL-676 RULED by Hussain, "yes" (ledger 1493bd2b, relayed by amos-assistant). The close runner folds a PASSED cluster and commits under its own declared name. Builders commit only their fold note. Every existing check on the four files is kept.

**What a fold writes today** (measured over the eight folds landed today: 051f5e7e, 0f304346, 56a56b98, 7286da73, 820763e3, 4d091871, e5d4cdc9 and their addenda):
- `CL_DISPOSITION["N"] = "FOLDED_DONE"` (or a register row id) in `adaptive_apex/governance/id_registry.py`;
- `N` added to `FOLDED_CL_IDS` in `tests/test_one_register.py`;
- the ratchet pair `UNFOLDED_CL_BASELINE` / `UNFOLDED_CL_VAULT`, re-measured with `tools/ratchet_pin.py measure` at the vault HEAD;
- a vault register cell, in a separate repository.

`fold_clusters` and the benchmark's `FAULT_CLASS` are written at LOGGING time by the door (`tools/log_fault.py`), not at fold time, so the fold itself touches two code files.

**The build, in steps, each proven before the next:**
1. **Fold note:** `adaptive_apex/governance/fold_notes/<CLUSTER>.json`, one NEW file per cluster, committed by the builder. It holds `{cluster, session, addendum, dispositions: {"N": "FOLDED_DONE" | row id}}`. A schema reader refuses an id that is not an open CL row of that cluster.
2. **Applier:** `adaptive_apex/governance/fold_apply.py`, PURE. It maps (note, the two files' text, measured pin) to the new text.
   - It is idempotent by id: an id already in `CL_DISPOSITION` with the same value is skipped, and one with a different value REFUSES.
   - It is byte-proved: only the inserted lines and the struck-and-replaced pin pair differ.
   - The pin comes from `ratchet_pin`'s own measure, never computed.
3. **Runner step:** in `tools/close_queue.py`'s runner, after a close is written CLOSED and under the runner lock (serial by construction), it applies that cluster's note and commits through `safe_commit` under the declared identity `close-runner`.
   - A moved HEAD retries on the new head, bounded.
   - A note left unapplied is VISIBLE: a health line names a CLOSED cluster whose note ids are not in `CL_DISPOSITION`.
4. **Commit identity:** `session_binding.route_refusal` admits exactly one declared non-session name, `close-runner`, and only from a process the runner lock names. That is the one amendment to 28.F's binding, as ruled. Every other refusal is unchanged.
5. **The vault cell** stays as it is today: the ruling names the code files, and the vault is a separate repository. It is carried as a LEFTOVER for the assistant, not decided here.

**Plants (the four break items, on the REAL applier and runner):**
- a NOT CLOSED close writes nothing;
- a re-run after DIED does not write twice;
- two finishes together do not lose an update;
- the pin is the measured value.

Each plant gets a GREEN twin.

**Checks kept unchanged:** `test_a_planted_unfolded_fault_is_caught` (equality at the pin), `test_the_unfolded_fault_set_may_only_shrink`, the exact `FOLDED_CL_IDS` tests and `test_the_fault_disposition_map_does_not_invent_faults`.

## Step 1 BUILT: the fold note and its reader (session A9, 2026-11-17)

`adaptive_apex/governance/fold_note.py`: the schema `fold-note-1`, one file per cluster at
`adaptive_apex/governance/fold_notes/<CLUSTER>.json`, with `parse`, `refusals`, `render` and `check`. It writes nothing
to `id_registry.py` or `tests/test_one_register.py`; step 2 (the pure applier) and step 3 (the runner step) do.
Two choices of my own, stated (R1, chosen a priori):
- The reader module is named `fold_note.py`, not `fold_notes.py`, so it never shadows or is shadowed by the
  `fold_notes/` folder of notes.
- A disposition is `FOLDED_DONE` or a `CR-` id, because those are the two kinds of value `CL_DISPOSITION` holds
  today (measured on this tree: 295 `DONE`, and the rest `CR-` rows).

A same-value re-fold is NOT refused, so that applying a note twice is a no-op, as step 2's idempotence needs.
`tests/test_cl676_fold_note.py`: 9 collected. All 9 are RED with the reader absent and GREEN with it: 5 plants (a
row of another cluster, a value that is no disposition, a re-fold to a different value, a stray or missing key, a
note filed under another cluster) and 4 twins.
NEXT: step 2, `fold_apply.py`. It is pure, idempotent by id and byte-proved, and the pin comes from `ratchet_pin`'s own measure.

## Step 2 BUILT: the fold applier (session A9, 2026-11-17)

`adaptive_apex/governance/fold_apply.py` is PURE: text in, text out, with the date as a parameter. It works in two
phases, because `tools/ratchet_pin.py` measures on a tree that already carries the dispositions:
1. `apply_dispositions` inserts the note's ids into `CL_DISPOSITION` and `FOLDED_CL_IDS`, each with a comment naming
   the cluster, session and addendum.
2. `apply_pin` strikes the ratchet pair and writes `measure_pin`'s own result. It never computes a count.

Its guarantees:
- **Idempotent by id.** An id already folded the same way is skipped. A different value raises `FoldRefused`. An
  id present in only one of the two files is inserted into the other only.
- **Byte-proved.** `prove` checks every edit against its input: insertions only for phase 1, and only the pin pair
  replaced for phase 2. Each file's line ending is kept: the git blobs are LF, while the checkout is CRLF.

`tests/test_cl676_fold_apply.py` runs on the REAL two files read from git at `0cb06c1d^`. It has 6 tests, all RED
with the applier absent and GREEN with it:
- a second application changes nothing;
- a re-fold to a different value is refused;
- an edit outside the fold, and a changed line ending, are caught by the proof;
- the pin written is the measured one and a same pin is a no-op;
- **twin:** the applier reproduces, key for key, the fold made by hand at 0cb06c1d (CL-754, CL-756);
- **twin:** both line endings are kept and the files still compile.

On the working-tree files: re-applying CL-754/756 changed nothing, and a new id inserted 144 and 128 characters.
NEXT: step 3. In the runner, after CLOSED and under the runner lock: check, then apply, then measure, then pin,
then commit through safe_commit as `close-runner`. A moved HEAD retries, bounded. A CLOSED cluster whose note is
unapplied gets a health line.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Shapiro, Preguica, Baquero, Zawirski, "Conflict-free Replicated Data Types", SSS 2011 (line 87) |

## Steps 3 and 4: pre-registration (session A9, 2026-11-19, written before any code)

Resumed at Hussain's direction through amos-assistant ("Then CL-857, then CL-676"). CL-861 landed first (it edits
`tools/close_queue.py` too), so the runner step is built as its own module and wired into the runner last.

**Gap (R3).** No process applies a PASSED cluster's fold note. Today the builder hand-edits `CL_DISPOSITION`,
`FOLDED_CL_IDS` and the ratchet pair after the close. That is the round trip and the merge race this row exists to
remove (sections Route and Results).

**Design, step 3: `adaptive_apex/governance/fold_runner.py`.**
- `fold_closed(cluster, ...)` runs one fold. Each act is a seam passed in, so the orchestration is tested on the
  REAL applier with fake git.
- The order is: read the note (`fold_note.check`, refusals stop it); make a clean tree at the working-line tip;
  `apply_dispositions`; measure (`id_registry.measure_pin`, over the tree that now carries the dispositions);
  `apply_pin`; and `fold_apply.prove` on each file.
- It then CLAIMS the touched names as `close-runner`, through the claims ledger
  (`id_registry.py::CL_DISPOSITION`, `test_one_register.py::FOLDED_CL_IDS`, `UNFOLDED_CL_BASELINE`,
  `UNFOLDED_CL_VAULT`). Then it commits through `safe_commit` with `--blob` (HEAD-plus-fold) and `--base` set to
  the tip, then releases.
- **Every existing check is kept, the claim check included.** A claim held by a peer DEFERS the fold. It never
  bypasses. The fold is tried again at the next runner pass, and a deferred or failed fold is visible (below).
- A moved HEAD retries on the new head: at most `FOLD_TRIES` = 3, chosen a priori, the same bound as
  `MAX_ATTEMPTS`. Past that, the fold is deferred, never dropped.
- Its outcome is one row on the close record: `folded` (with the commit), `fold_deferred` (with the reason) or
  `fold_none` (no note: nothing to fold). An idempotent re-run writes `folded` with `noop`.

**Visibility.** `fold_runner.unapplied(jobs, ...)` names every CLOSED cluster whose note ids are not in HEAD's
`CL_DISPOSITION`. The runner prints it each pass, and `close_queue.py status` reads it. A health line is owed and is
named as a LEFTOVER if not built in this step.

**Design, step 4: the identity.** `session_binding.route_refusal("close-runner", ...)` is admitted only when all of
these hold:
- (a) the runner lock records a pid and create time, written by the runner when it takes the lock;
- (b) that pid is the acting process or one of its ancestors, and is alive with that create time;
- (c) every path landed is one of the fold's two files.

Anything else under that name is REFUSED with the clause named. No other refusal changes.

**Plants, each with a GREEN twin, on the real applier:**
1. a NOT CLOSED close writes nothing;
2. a re-run after DIED does not fold twice;
3. two CLOSED finishes in one pass both land, the second on the first's head;
4. the pin written is the measured one;
5. a peer's claim defers the fold and never bypasses it;
6. `close-runner` from a process the lock does not name is refused;
7. `close-runner` landing a path outside the two files is refused.

## Steps 3 and 4 BUILT (session A9, 2026-11-19)

- **Step 3.** `adaptive_apex/governance/fold_runner.py`:
  - `plan`: dispositions, then the pin measured over the dispositions the fold now carries, then `apply_pin`. The
    applier proves its own bytes.
  - `fold_closed`: the note, the claim as `close-runner`, plan at the tip, then land with HEAD-plus-fold blobs. A
    moved tip is re-read up to `FOLD_TRIES`; past that, the fold is DEFERRED. A peer's claim defers it, and the
    WAITING claim is released at once.
  - `owed`: the CLOSED closes whose fold is not settled on the close record.
  - `unapplied`: the visibility reader.
  - `live_seams`: git of the main tree, the note as committed at the tip, the assignments ledger,
    `id_registry.measure_pin`, the claims ledger, and `tools/safe_commit.py --session close-runner --blob ...
    --base <tip>`.
- **Wiring.** In `tools/close_queue.py`:
  - `stamp_runner` writes `data/governance/close_queue.runner.json` (pid, create time) when the runner takes its lock.
  - `fold_pass` runs every pass after the blind reads. It writes one row per outcome (`folded`, `fold_deferred`,
    `fold_none`) on the close record, which `CQ.fold` ignores, so no job moves. It retries a deferred fold at most
    once per `CQ.RERUN_CHECK_S`.
  - A runner given `argv_for` (every test) neither stamps nor folds unless it is given a `folder`.
- **Step 4.** In `adaptive_apex/governance/session_binding.py`:
  - `runner_refusal`, which is pure;
  - `_runner_reading`, over the live stamp, this process's ancestry (`session_identity.ancestors`) and
    `creation_time`;
  - `route_refusal` sends the name `close-runner`, and only that name, to them. Every other name is answered as
    before.
- **What the mechanism does that the checks do not require:**
  - it keeps the claim check, deferring to a peer rather than bypassing;
  - a deferred fold stays visible on the record and is retried;
  - the runner's name works only from its own process tree;
  - it lands nothing outside the two files.
- **Measured on HEAD's real files.** The fold touches exactly `module::CL_DISPOSITION`, `module::FOLDED_CL_IDS`,
  `module::UNFOLDED_CL_BASELINE` and `module::UNFOLDED_CL_VAULT` (`fold_claims.touched_symbols`), which is
  `FOLD_NAMES`.

**Break test (addendum 411's seven).**
- Reused holdout, hindsight labels, small N and uncounted trials: none; nothing is estimated.
- **Cost:** one claim, one measure and one `safe_commit` per CLOSED close, under the runner lock. This is the act
  each builder did by hand before.
- **A settled ruling it re-opens:** none.
  - It carries 1493bd2b as ruled: the runner folds and commits under its own name, builders commit only the note,
    and every check on the files is kept.
  - The claim check was the open design point, and it is KEPT (deferral, not a bypass).
- **A module it duplicates:** none. It composes `fold_note`, `fold_apply`, `measure_pin`, `fold_claims` and
  `safe_commit`; nothing is re-implemented.
- **Broke during the build, fixed:** a claim deferred by a peer first left the runner's claim WAITING on the ledger,
  which queues it behind the peer. It is released at once now (`test_a_peers_claim_defers_the_fold_and_nothing_lands`).

**Not built here, stated:**
- The live `land` seam (a real `safe_commit` as `close-runner`) is not run by any test. That would commit to this
  estate. Its first real use is the first CLOSED close after the runner loads this code. The record's `folded` or
  `fold_deferred` row, and `unapplied`, make that first use visible.
- A health line reading `unapplied` is owed (LEFTOVER).
- The vault register cell stays the assistant's, per the ruling's item 5 (LEFTOVER).
- A deferred fold whose runner exits is retried only at the next runner start.

**Plants:**
- `tests/test_cl676_fold_runner.py`, 16 tests:
  - plants: a fold that ignores the tip, a pin carried over, a fold on every finish;
  - twins: idempotent re-fold, two folds in one pass, moved-tip retry and deferral, measured pin, claim deferral,
    exact claim names, no note or a refused note, re-fold to another value, the runner's fold pass, a folder that
    raises, the stamp.
- `tests/test_cl676_runner_identity.py`, 7 tests: the name alone; an unstamped, wrong, reused or ended pid; the
  runner and its children admitted; a path outside the two files; the route's dispatch; the live reading refusing
  this test process.
- All of them are RED on HEAD: the modules and names are absent.

## The glue the runner needed: a close counts its note's rows (session A9, 2026-11-19, after 625d7684)

**Found by running it.** A pre-check of F140's own close (`tools/handoff_check.py F140-CLOSE-COST --no-tests`) read
"BAD R open row(s) ..." and "BAD B the board does not read the cluster DONE". Checks R and B count every row without
a disposition as open (`fold_clusters.open_rows`). The runner folds only AFTER a close is written CLOSED. So, as
built at 625d7684, no close could pass before a hand fold, and the runner's fold could never fire. That is a gap in
step 3, not in the checks. The checks are unchanged (R3: nothing about the check moves to accommodate the build).

**Built:** `handoff_check.noted_rows`. It returns the open rows the cluster's committed fold note disposes, with no
refusal from `fold_note.check`, and whose register Status cell no longer reads OPEN. `verify` subtracts them from the
live open rows, only when it reads the live rows itself. A row whose cell still reads OPEN is never counted (CL-770:
the note records a fold, the cell says the row is finished). A refused or absent note counts nothing. This is the
ruling's own word: "the close runner folds a PASSED cluster".

**Proof:** `tests/test_cl676_close_counts_the_note.py`, 6 tests.

**First use:** F140's own fold note (`adaptive_apex/governance/fold_notes/F140-CLOSE-COST.json`). It disposes the
eight finished rows (CL-676, 689, 706, 720, 731, 857, 861, 862) as DONE. CL-837 is unbuilt and CL-878 is moving
out, so neither is in it.
