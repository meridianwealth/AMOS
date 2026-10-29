# R-CL421 — the fold's close reruns the gates its changed paths select, base-relative

Session adaptive-apex-oneclick-prod-07, 2026-10-28. Cluster
F118-RELEASE-GATE-CLEARING. **RULED by Hussain, "yes"** (ledger addendum 937):
*"the fold's close reruns release_gates.select's selection for the fold's
changed paths on the fold's commit and on its base; RED on both is NAMED with
its fault id and never blocks; RED on the fold and GREEN on the base blocks the
close as the fold's own regression."* Station 3 is written before the build.

## 0. The gap, named before the build (R3)

**What is missing.** `adaptive_apex/governance/handoff_check.py` `verify` runs
six checks (`CHECKS = ("R", "B", "T", "A", "L", "H")`). T reruns TESTS at HEAD.
No check runs a simulation gate. `release_gates.select` exists and only the
release build calls it.

**What the system does today in its absence.** Six gates read RED at
r20261027-21e165f, each bisected on identical state to a LATER fold that updated
its own suite test and never the earlier gate (fault CL-421's row): mc_barclose
2c2c6f8e, mc_cl207_cost_block_unit 81d65f15, mc_cl88_pool_witness e23404c2,
mc_f04_shape_map 7fc530fc, mc_f50_forward_judge db63e001,
mc_f59_regime_proposals 48fe2413. This session found a seventh the same way:
mc_f10_cost_knowledge_and_bounds I1, first RED db4617f9 (repaired c7deaa31).
Each was found at a release, by bisection, days after the fold that caused it
had closed.

**What the mechanism does that the check does not require.** It reads the
gate at the fold's BASE as well as at its head, so a gate RED before the fold
is named with the fault that owns it rather than charged to the fold. The base
reading is what lets a close pass while the estate carries known REDs (F118 has
two at the time of writing: mc_f10 I9, fault CL-433, and mc_f46, fault CL-432).

## 1. Route (R4), each claim with its file and its quote

1. Our own data: the bisection record of 2026-10-27 (CL-421's row) and this
   session's mc_f10 bisection (`artifacts/f118_f10_repair_prediction_2026-10-28.md`).
2. The owner's docstring: `verify`, *"The six checks for `cluster`'s CURRENT
   assignment"*. It is silent on gates (clause (b): silence is not an
   explanation).
3. Provenance and scope: `release_gates.gate_release`, *"Ruling 1's clause for
   one candidate"*. Its scope is a RELEASE (the previous release to the
   candidate). The fold's close needs the same selection over a different
   range: the fold's own commits.
4. Consumers: `tools/handoff_check.py` (`--close`, `--closed`) and the nightly
   `adaptive_apex/health/assignment_health.py`, which calls `verify` for EVERY
   open cluster with `run_tests`.
5. The record of what happened: every commit through the commit route carries a
   `Commit-Session:` trailer (read from 4516d55d), so a fold's own commits are
   recoverable from git without a second record.
6. The ledger: addendum 937 (the ruling).
7. External: not needed. The selection and the runner are the release gate's
   own (`select`, `run_gates`, `reading`), and the hermetic export is
   `tools/release.py` `_hermetic_release`, carrying history since CL-425
   (e180eff8).

## 2. Design

- **The fold's commits:** every commit since the assignment's `handed_on` whose
  `Commit-Session` trailer names the assignment's session. **Changed paths:**
  their union. **Base:** the first parent of the oldest of them. **Head:** HEAD
  at the close.
- **Selection:** `release_gates.select(changed, gate_index(head export))`.
- **Two runs:** each side in its OWN hermetic export over its OWN estate copy,
  so a gate that writes its record cannot cross-contaminate the other side.
  Both use `run_gates` (so CL-423's budgets apply) and `read_run`.
- **The reading, per gate:** RED or TIMEOUT or ERROR at head and GREEN at base
  BLOCKS (the fold's own regression); failing on both sides is NAMED, with the
  OPEN fault row that names the gate's path, or "no fault row names it"; a gate
  absent at base (new in the fold) is read at head alone (failing BLOCKS).
- **Where it runs:** at `--close` only, as ruled. `verify` takes `run_gates`
  (default False) and a `gates_f` seam. With `run_gates` False, check G reads
  `None` ("not run: the gate rerun runs at --close only") and is excluded from
  `missing`, the same `None` semantics T already uses. So the nightly and
  `--closed` (read-only re-verifies) never spawn gate runs, and every existing
  caller is unchanged.
- **Cost, measured:** F118's own fold, 14 commits, selects 10 gates.

## 3. What would refute the design (fixed before measuring)

- D1. On F118's own fold, a selected gate that is GREEN at both sides reads
  anything but pass. Threshold: one.
- D2. A gate RED at base and RED at head (mc_f10, I9, CL-433) blocks the close.
  Threshold: one.
- D3. A gate RED at head and GREEN at base does NOT block. Threshold: one.
- D4. The nightly or `--closed` spawns a gate run. Threshold: one.
- D5. The live repository's fingerprint differs across a close
  (`repo_watch` SUSPECT). Threshold: one.

Plants (each must read RED, that is, block): P1, a fold commit that re-breaks a
repaired gate (mc_cl207's covering filter reverted at head only); P2, the base
side's result substituted for the head's (an implementation that reads one side
twice); P3, a gate selected at head and missing from the run.

## 4. CL-441 (dated 2026-10-29, F118, session adaptive-apex-oneclick-prod-07): who turned a gate failing

**The gap.** G compares HEAD with the parent of the fold's OLDEST commit, so
every peer commit landed in that window is graded as the fold's own. F91's
close read five peer gates as its own (ledger addendum 971), F67's close at
7eaab0dc read thirteen across a ten-day window, and F119's close at ab9a913c read
five. What the system did in the gap's absence: the closing session bisected by
hand in a scratch clone, or the cluster stayed open.

**Design 1, REFUTED before landing.** The row's first form: HEAD with the fold's
commits reverted, as one base. Break-test on five real folds at HEAD 0df82c6a,
in a scratch clone of the live repository (scratch scripts bt441.py and bt441b.py, outside the tree):

| fold | fold commits | window commits | commits that conflict on revert |
|---|---|---|---|
| F119 prod-2f | 20 | 129 | 9 |
| F67 prod-7a | 12 | 284 | 6 |
| F118 prod-07 | 33 | 128 | 8 |
| F03 prod-c5 | 8 | 89 | 4 |
| F14 prod-8a | 6 | 109 | 3 |

5 of 5 conflict. Most conflicts are in the shared registries the estate appends to
(`MILESTONE_LEDGER.md`, `adaptive_apex/health/benchmark.py`, `tools/fold_clusters.py`,
`adaptive_apex/governance/id_registry.py`, `tests/test_one_register.py`, `CLAUDE.md`), where a
peer appended next to the fold's lines. Some are in code
(`adaptive_apex/governance/release_gates.py`, `adaptive_apex/governance/gate_report.py`). Under
design 1 every close would read INCOMPARABLE.

**Design 2, built.** The window comparison stays and FINDS candidates. Only a
gate the window reads as BAD (failing at HEAD, passing at the base, not accepted
under CL-444) is ATTRIBUTED. It is rerun on each fold commit whose OWN changed
paths select it, and on that commit's parent, each in its own hermetic export
with history carried:

- FOLD: some pair reads passing at the parent and failing at the commit. It blocks.
- NOT_FOLD: every pair read a verdict and none turns it failing. It is named
  under `peer` and does not block.
- UNATTRIBUTED: a pair timed out or errored, or no pair ran. It blocks.

Cost on F119's five BAD gates: 8 pairs (one fold commit each, four for mc_f44),
so 16 gate runs, against 156 selected gates for the whole fold. That is the
row's second form ("each against its own parent"), run only where the window
is BAD.

**Known gap, stated.** A fold commit that is GREEN on its own parent and RED
only together with a LATER peer commit reads NOT_FOLD. An interaction between
two sessions' commits has no single owner.

**Pins.** `tests/test_fold_close_gates.py`: the plant (a peer regression in the
window is named, the close passes), its twin (a fold commit turning the gate RED
blocks and says which), D5 (the three verdicts) and D6 (each gate is rerun only on
the commits that select it). The three gates `release_gates.select` picks for
`adaptive_apex/governance/handoff_check.py` read GREEN on the change: mc_cl388_row_move,
mc_cl400_live_store_head, mc_f91_session_accountability.

PROVISIONAL (CL-105), sent to amos-assistant with this break-test.

*Dated note, 2026-10-29 (session prod-07): the CL-441 design of section 4 is RATIFIED by Hussain as R-CL441-1 ("yes", ledger addendum 990, commit 30c09c49). It is no longer provisional; no code changed. The known gap stated in section 4 stands as the ruling's LEFTOVERS.*

*Dated note, 2026-10-29 (session prod-07): CL-423 option (C) was built under ledger addendum 989 (commit 911d81a8): budgets at three times each recorded measurement, and a cross-session cap of two budgeted gates (`adaptive_apex/governance/gate_slots.py`). Its one provisional reading, that the budgeted gates run BESIDE the default pool and not after it, with the total kept at four workers, was KEPT by Hussain ("keep", ledger addendum 992, commit 0cd12541). No code changed.*
