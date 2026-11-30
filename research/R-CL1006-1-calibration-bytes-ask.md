# R-CL1006-1 — a registered cost figure whose calibration bytes moved (F10, CL-1006): the four steps

Session A3, worktree wt-A3, 2026-11-30. Ask id R-CL1006-1. The routing that parked CL-1006 at drill step 6 is
`research/R-CL1005-1006-f10-knowledge-gate.md` section 1 (7cd9cf6a). No code is written before the pre-registration.

**Four-step: step 1 of 4**

## 1. Step 1 — the finding, and each option broken alone on our own records (2026-11-30)

### 1.1 What the records show

All values below are measured on this tree and the live tree, 2026-11-30 (derived from data).

- **The registered figures.** `adaptive_apex/execution/cost_registry.py` `build_default_registry()` holds two
  open-ended schedules, effective 2026-09-22: ATEYY.US `USEQ_ATEYY_IBKR_TIERED_INTERIM_UNMEASURED` with spread 56.0
  bps, and AIQUY.US `USEQ_AIQUY_IBKR_TIERED_INTERIM_UNMEASURED` with spread 14.91.
- **What they stood on.** The gate's committed record (`artifacts/f10_cost_knowledge_and_bounds_2026-10-17_cl311/result.json`,
  c282fa9b) reads I5 *"ATEYY.US@v1 ('THIN_ROLL', 56.0); ... AIQUY.US@v1 ('FLOOR_OR_CONSTANT', None)"*. The rule
  reproduced its own figure then.
- **What the rule derives today, on the live bytes, for the same closed window** [2025-09-22, 2026-09-22):
  ATEYY THIN_ROLL 47.36 (round trip 71.33); AIQUY THIN_ROLL 15.38 (round trip 24.74). AMD and CHRW read
  FLOOR_OR_CONSTANT 11.02, which is unchanged.
- **When it moved.** `data/governance/gate_verdicts.jsonl` for this gate shows GREEN up to the close of 2026-11-13
  (2e8dc1cf) and RED from the release_gate of 2026-11-17 onward. **Commit c1991be5 read GREEN on 2026-11-12 and
  RED at a close on 2026-11-24**: the same code gave two verdicts, so the input moved, not the rule. The window
  of the move is 2026-11-13 to 2026-11-17.
- **What recorded the bytes.** Nothing that survives. `data/cache/ATEYY_US_15m.provenance.json` carries today's
  digests only (`content_digest` 5d1d78846ae08cd8, per-year `content_blocks`, `fetched_on` 2026-11-30). No commit
  on any ref holds `data/cache/*_US_15m.csv`, and `evidence/live-stores` holds no `_15m.csv`. The cache is
  *"disposable cache of an API fetch"* (the sidecar's own `note`) and is re-fetched whole.
- **Who consumes the figures.** T2 holds S-BG-10924 (macd, ATEYY.US) and S-BG-10696 (divergence, AIQUY.US) at
  HOLDING_AT_T1, each with `c_shortfall_contained_in_dial` among its holds. Creation charges both names from the
  registry.
- **A second discrepancy, not caused by the move.** The registry carries AIQUY's spread as 14.91, while the gate's
  `REGISTERED_US` expects AIQUY to be FLOOR_OR_CONSTANT with no spread. The record of 10-17 read FLOOR_OR_CONSTANT
  for AIQUY. So the registered 14.91 and the gate's expectation disagree. R4 (a): a contradiction between two
  owners is a finding. It is named here and carried into step 3.

### 1.2 The options, each broken alone

- **(A) Restate v1 from today's bytes.** A bitemporal correction: ATEYY 56.00 becomes 47.36 and AIQUY moves to
  THIN_ROLL 15.38, known from 2026-11-30.
  - Broken: the new figure stands on bytes that are themselves unpinned. They moved once in four days with
    nothing recording it, and they can move again. A restatement on unrecorded bytes repeats the defect.
  - Broken: ATEYY's charge falls by 8.64 bps of spread, so S-BG-10924's cost dial loosens on a vendor revision
    nobody has examined. That is the money direction.
  - Not broken: the estate has a restated-past rule for the cost registry (`POINTERS.md`, the cost section's
    dated notes), so the act itself has a route.
- **(B) Keep v1 and move I5.** I5 asserts reproduction only where the bytes a figure stood on are pinned and
  readable, and reads UNMEASURED otherwise.
  - Broken: R4 (c), *"a declared gap explains the ABSENCE of a measurement, NEVER THE VALUE of one"*. ATEYY would
    keep charging 56.00 on bytes nobody can read, and the gate would stop asking.
  - Broken: it changes the check, so it can never be taken in a build's act (R3). The gate is not a registered
    46.3 scenario, but precedents CL-218 and CL-551 handled such gate repairs as their own acts.
- **(C) Pin today's bytes.** Record the window's digest for each registered figure, so the next move is caught
  and dated.
  - Broken alone: it does nothing for today's miss. It is a companion to (A) or (B), never an answer.
  - Not broken: the per-year `content_blocks` already exist in every sidecar, so the pin can read what the
    cache writer already computes.
- **(D) Do nothing.**
  - Broken: the release lane reads this gate RED every night with no owner (gate_verdicts since 2026-11-17), and
    a gate that is always RED teaches readers to pass over it.
- **(E) Compare within a tolerance band.**
  - Broken: 47.36 against 56.00 is a 15.4% move. Any band wide enough to pass it is a new number in a check,
    chosen after the miss. That is the move R3 forbids, and it hides a real vendor revision.

**Where step 1 leaves it.** Every option alone is broken. The record makes the money question plain: the charge
for ATEYY stands on bytes that no longer exist. Step 2 researches how point-in-time data and restatement are
governed elsewhere; step 3 recommends.

RULINGS: none yet. This note will carry the ask R-CL1006-1.
