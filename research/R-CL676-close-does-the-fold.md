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
