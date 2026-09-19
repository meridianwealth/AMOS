# R-C9 — what the learning loop learned from its failures, from the loops' OWN records

*2026-09-19, fifth session. Research → break-test → MC → build. Closes B-060 (2)
("what the learning loop is learning from its failures"), the item held behind
C3. Distinct from A10 (which door fails) and from `learned`/`lessons` (which
lessons are filed): this says, per loop, what the loop DID with a failure and
whether anything measurably changed.*

## 1. What exists (measured, not recalled)

**Failure records, five stores:** `data/loop_state/bg_failures.jsonl` (3,235
judged failures; the top failing doors over the last 3,000: sample_sufficiency
2,865, cost_speed_limit 2,195, kc3_fragility 2,055 — A10's aggregate);
`data/forward/lessons.jsonl` (951 REAL lessons — intake_mismatch 746,
data_revision 203, one decay lesson with a response route); `data/health/
findings.jsonl` (400, classes G7 210 · G5 60 · G12 52 …) and `work_orders.jsonl`
(403: OPEN 383, BLOCKED_STALE_LOCATOR 20, closed 0); `data/loop_state/
bg_data_gate.json` (126 instruments, 20 not ready, every hard fail
`tradeable`, four remedy routes LISTED per record, no route chosen on the
record); the fabric ledger's 40 SHADOW_CHALLENGE rows.

**Response mechanisms, each with a record of its own:**
- the hunt allocator (`bg_hunt_allocation.jsonl`, newest plan): an arm's index
  is DEPLETED by fruitless looks (`index_basis`: shrunk yield × … × depletion
  0.001 + exploration; SW-UCB) — crypto@15m 31,732 looks, 0 finds, index
  0.0096, out of focus; focus is equity@1d / forex@1d (16 finds on 8,912 looks);
  a 10 % shadow slice keeps exploring the failed arms (P-R5);
- the fabric's shadow challenge: 8 promotions in 40 challenges — the learned
  index lost and the shadow patch was promoted over the one it displaced (the
  ledger row names both); the frontier remembers 35 passed-over patches;
- the judge's failure row carries `family_fade` (scored / fell /
  whole_family_fade — 387 rows carry it, report-only: the route to convention
  re-validation is the forward router's) and `regime_weights_forward` (empty:
  no forward data for a strategy judged this sweep);
- the forward router (R-CL-12) names a route per cause; the lessons ledger has
  `resolved` / `resolution` fields — **0 of 951 resolved**;
- H33 escalation (`learning_health.escalate`, PROCESS_ROOTS) names a process
  root for a class recurring past 3 in 28 days — its roots are named by
  process class (stale_locator, chasing_update …), the findings by gap class
  (G7 …): no root maps to a live class; 0 H33 receipts on the ledger;
- the tier budget re-rules its split from survival counts at a phase boundary
  (quarters; first boundary this ledger sees: 2026-10-01).

**What the page shows instead.** `L.remedy` and `L.effects` are CURATED
literal rows inside the emitter (*"a remedies store does not exist yet … these
rows never gain a fourth entry until one does"*, reviewed 2026-09-13). They are
record restatements of three ledger addenda, not a reading of any loop.

## 2. The gap, named

Nothing joins a failure record to the response its loop's own mechanism made
and to a measured effect. In its absence the operator can see WHICH door fails
(A10) and WHICH lessons were filed (D2), but not whether the loop did anything
with them — and the two places that answer "what changed" are hand-typed rows.
The measured answer today is uncomfortable and therefore worth showing: two
mechanisms demonstrably learn (arm depletion; shadow promotion); the rest
record and do not act (0 lessons resolved, 0 work orders closed, no route
chosen on a parked instrument).

## 3. Alternatives weighed

1. **Grow the curated `remedy` / `effects` rows.** Hand-typed state (R-002's
   shape). **Rejected.** They stay as they are (contract keys); the new key
   reads stores.
2. **Count failures per class and call the count "learning".** A10 already
   counts; a count is not a response. **Rejected** — every line carries a
   RESPONSE read from the mechanism's own record and an EFFECT that is either
   measured or named as waiting.
3. **Infer a response from a later change in a store** (e.g. "focus moved,
   therefore it learned"). Post hoc. **Rejected** — the response field is
   the mechanism's own record of what it did (the plan row's depletion and
   focus; the promotion row; the failure row's fade block; the lesson's
   `resolved`), never a diff the projection computed.
4. **Grade the lines.** No estate rule exists for grading a response.
   **Rejected** — three plain statuses: *learned* (a response AND a measured
   effect), *recorded only* (a failure recorded, no response or no closure
   on the record), *waiting* (the mechanism's next act has a named date or
   precondition). No colour beyond those words.

## 4. Proposal (built)

**OneClick `adaptive_apex/reporting/failure_learning.py`** — `lines(root)`
returns `{on, lines: [{loop, crew, key, failed, response, effect, status, src}],
absent: [...], counts: {learned, recorded_only, waiting}}` from: the newest hunt
plan (allocator), the fabric ledger (shadow), `frontier.json`, `bg_failures`
(family fade), `bg_data_gate.json`, `lessons.jsonl`, `findings` +
`work_orders`, `phase_calendar` (tier budget). Each line's `src` names its
file; an absent store puts the line's key under `absent` and never a line.
Emitted as `L.failureLearning` (**CR-042 PROPOSED**), stated absence when every
store is absent.

**MC gate `scripts/mc_failure_learning.py`:** random stores; I1 *learned* only
when the effect field is measured (focus finds > 0; challenges > 0); I2 zero
resolved lessons ⇒ the tester line is never *learned*; I3 an absent store ⇒
no line, the key under `absent`; I4 counts sum to the lines. Plant
`--plant-recorded-as-learned` must go RED on I2.

**Charter:** a shelf on the strategies page beside A10's failing-gate
aggregate: each line as *failed → response → effect* with its status word and
source; badge from `counts`; absence stated. Sweep +5; mc_render PR22 +
`--plant-fl`; CR-042.

## 5. What the mechanism does that no check requires (R3)

The operator sees, per loop, the mechanism's own account of its response and
whether the effect is measured — and, today, that most failure records have no
response on record: that is the finding the surface exists to make visible.
Each line names its source file, so any figure can be checked against the row
that carries it. The tier-budget line carries its first boundary date, so a
"waiting" reads as a date, not a shrug.

## 6. Recorded, not built

- No lessons-resolution mechanism exists (0 of 951): a build of its own.
- H33's PROCESS_ROOTS are keyed by process class, the findings by gap class;
  mapping them is a ruling, not a projection.
- `remedy` / `effects` remain curated (contract keys); their retirement is a
  CR.
