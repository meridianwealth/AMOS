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
