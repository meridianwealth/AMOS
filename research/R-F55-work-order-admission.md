# R-F55 — one live work order per condition, as a property of admission (CL-158)

*Cluster `F55-WORK-ORDER-DUPLICATES-REGROW`, 2026-10-08. Library
`adaptive_apex/health/work_orders.py` (`LIVE_STATUSES`, `order_condition`,
`admit_one_per_condition`, applied in `WorkOrderQueue.__init__`); wired in
`adaptive_apex/health/full_assurance.py` `_work_order_machine`; the I25 act
`scripts/supersede_duplicate_orders.py` now runs the same rule; gate
`scripts/mc_f55_order_admission.py`; tests `tests/test_f55_order_admission.py`.*

## 1. The gap (R3), named before the build

**Missing:** any rule that holds *one live work order per condition* at the
moment an order becomes live. **What the estate did in its absence:** H30's
"one work order per root cause" held only at the instant the I25 act ran
(2026-10-03), and only over the orders whose status was then `OPEN`. Every
later transition into the live set — a filing, or I24's freshness rule
re-opening a `BLOCKED_STALE_LOCATOR` order — passed no such rule.

**What the mechanism does that the check does not require.** The pin
(`test_the_live_store_holds_one_open_order_per_condition`) asks only that the
STORE holds one OPEN order per condition today. The mechanism (a) holds over
the LIVE set, BLOCKED included, which is where the regrowth hid; (b) holds at
every queue assembly, so a regrowth tomorrow is superseded the night it
happens and counted on the report (`superseded_tonight`); (c) chooses the
keeper so a condition's fix-loop row and closure-chain row are never orphaned
— a store with one OPEN order per condition and a fix-loop row pointing at a
superseded one would pass the pin and still leave the condition open after
its fix.

## 2. Station 1 — the row re-measured, and its mechanism REFUTED

The row (vault `05-build/open-items.md`, CL-158) says: *"nothing applies the
same rule as new orders are filed, so re-filing under dated ids regrows the
duplicates"*. Measured on the live store (1,511 rows, last row per order id is
its state, read 2026-10-08):

| measurement | value |
|---|---|
| status at the START of the I25 act (rows before index 795) | 654 OPEN, **90 BLOCKED_STALE_LOCATOR**, 1 CLOSED |
| the I25 act's rows | indices 795–1348, 554 rows |
| today's duplicates (`plan()`) | **80 orders over 10 conditions**, 9 orders each |
| their status history | 70 `BLOCKED → OPEN`, 10 `OPEN → BLOCKED → OPEN`; every keeper `BLOCKED → OPEN` |
| where their BLOCKED rows sit / where they re-opened | indices 338–785 (before the act) / 1373–1462 (after it) |
| orders FIRST FILED after the act | 44 — **none shares a condition with any other order** |
| their order dates | 2026-09-18 … 2026-09-25 (all filed before HC-39a made ids stable) |

**The regrowth is not re-filing.** Nothing was filed again under a dated id.
The duplicates are 80 of the 90 orders the act's predicate
(`r.get("status") == "OPEN"`) could not see, and I24's freshness rule
(`WorkOrderQueue.__init__`: *"a BLOCKED order whose locator reads FRESH again
… is re-opened"*), built the same day, brought them back. The row's remedy —
*"Make the one-per-condition rule a property of filing"* — is right in shape
and wrong in where it would have been put: a rule at FILING alone would not
have caught one of these 80. It has to sit at ADMISSION to the live set,
which is where filing and re-opening meet.

**The row's harm is real and is located in code.** `fix_loop.checker_step`
closes a row by appending `CLOSED` for the ONE `order_id` in the row's meta;
the condition's other live orders stay open. That is *"a fix applied to one
leaves its twins open"*, verbatim.

**A second definition of "condition" existed.** `fix_loop.condition_key` /
`row_id` key a fix-loop row on the FIRST finding id with the date stripped;
the I25 script keyed on ALL finding ids plus lenses. Measured: on the live
store the two partitions are IDENTICAL (233 OPEN → 153 conditions either way;
159 over the whole store; 0 groups differ), because every order carries
exactly one finding id. They agree by accident of the data, not by
construction, so the build makes ONE definition (`order_condition`, built on
`fix_loop.condition_key`) and a test pins that the two partitions agree.

**The keeper, measured before it was chosen.** The fix loop attaches a row to
the first OPEN order of its condition in ascending order. On the ten
duplicated conditions every fix-loop row is attached to the NEWEST order
(`WO-2026-09-26-0043` … `-0052`, position 8 of 9) — the others were still
BLOCKED when the rows opened. 0 of 91 fix-loop rows point at a SUPERSEDED
order. So I25's "newest stands" orphans nothing on the first application.

## 3. Research — graded

| Grade | Source | What it says (quoted from source) | What it decides here |
|---|---|---|---|
| A | Bailis, Fekete, Franklin, Ghodsi, Hellerstein & Stoica, *Feral Concurrency Control: An Empirical Investigation of Modern Application Integrity*, SIGMOD 2015, read in full text (AMPLab PDF). Peer-reviewed and measured; no independent replication found, so it is held to its scope | p.6: *"The second most popular invariant, concerning record uniqueness, is not I-confluent … if two users concurrently insert or modify records, they can introduce duplicates."* §5.2 p.8: validations alone left *"249 duplicate records across all 100 keys"*; *"when we added in in-database unique index on the key column … we observed no duplicates"* | Uniqueness holds only where EVERY write lands. Their mechanism is a concurrent check-then-write race; ours is a predicate blind spot plus a write path (re-open) that bypassed the check. Same shape: the rule moves from one act to the one place every transition into the live set passes |
| A | Bettenburg, Premraj, Zimmermann & Kim, *Duplicate Bug Reports Considered Harmful … Really?*, ICSM 2008, read in full text — **the source arguing the other way** | Abstract: *"the additional information provided by duplicates helps to resolve bugs quicker … we therefore propose to merge bug duplicates, rather than treating them separately."* §3.2: Bugzilla resolves a duplicate *"as DUPLICATE and add[s] a reference to the master report"*, and masters are chosen by progress — *"whichever bug is further along in the process of getting fixed should not be made a duplicate"*; *"about 31% of all master reports are newer than one of their duplicate reports"*; chains A→B→C occur (1,880 of 27,838 links) | Against DISCARDING duplicates, and against choosing the keeper by age. Reconciled: SUPERSEDED keeps every row on the record with the order that stands named on it (merge, not discard); chains are measured (0). The progress rule is pre-registered and tested below (E), not adopted on argument |
| B | PagerDuty, *Send an Alert Event* — Alert De-Duplication (vendor documentation; PagerDuty sells incident management, and fewer pages serve it — but this is a behaviour specification, not a performance claim) | *"Submitting subsequent events with the same `dedup_key` will result in those events being applied to an open alert matching that `dedup_key`. Once the alert is resolved, any further events with the same `dedup_key` will create a new alert"* | A repeat for a LIVE record is absorbed by the record already standing (the keeper rule's first half); a CLOSED record absorbs nothing (P4) |
| B | Prometheus Alertmanager, `docs/alerts_api.md` (open-source project documentation; sells nothing) | *"Labels are used to deduplicate identical instances of the same alert"*; a re-sent firing alert updates the existing one | Identity by condition, not by observation time — already the estate's rule for finding ids (`finding.stable_finding_id`); the same identity now governs orders |
| C | Helland, *Idempotence Is Not a Medical Condition*, ACM Queue 2012 — **CITED AND NOT QUOTED** (HTTP 403 from source) | — | shapes nothing |

**What the research does not cover, and the estate decides itself:** whether a
BLOCKED order is live. Neither tool has a state like it. It is live HERE by the
estate's own code: `full_assurance` carries it in the standing set and I24
re-opens it — the 80 duplicates are the measurement that it must count.

## 4. Break test

Gate `scripts/mc_f55_order_admission.py` (R24 declared): 200 worlds × 30
nights per arm, the REAL `WorkOrderQueue` writing a simulated store — a dated
pile with 15% BLOCKED, locators flipping (I24 re-opens), a construction site
still filing conditions again (2% per live condition per night), new
conditions, closed conditions filed again, and the fix loop's own
attach-oldest-OPEN / close-that-one-order rule. Four properties every night:
P1 at most one live order per condition; P2 no fix-loop close lands on a dead
order while a twin stays live; P3 append-only, every earlier row
byte-identical; P4 a closed condition filed again stands.

| arm | P1 nights | P2 | P3 | P4 | supersessions |
|---|---|---|---|---|---|
| the build (seed 20261008) | 0 | 0 | 0 | 0 | 23,192 (13,234 closes; 11,536 P4 re-filings checked) |
| the build, fresh seed 20261009 | 0 | 0 | 0 | 0 | 23,093 |
| plant: I25 as built (one act, OPEN only) | **6,000** | 0 | 0 | 0 | 0 |
| plant: one act over the LIVE set, no admission | **5,568** | 0 | 0 | 0 | 0 |
| plant: admission, tonight's filing wins | 0 | **1,619** | 0 | 0 | 23,288 |
| plant: duplicates deleted, not superseded | 0 | 0 | **200** | 0 | — |

Two fixed runs byte-identical. **Every arm the row's own wording would admit
fails:** a one-off act at the I25 predicate regrows on every night (the
incident, reproduced); an act fixed to the live set still regrows the moment a
condition is filed again, so "run the act again" is not a fix. The
newest-wins keeper keeps P1 and breaks P2 1,619 times — exactly the split
history the row names, in a store that would pass the pin.

**The pre-registered E — Bettenburg's progress rule — measured, not adopted.**
The gate counts every supersession that lands on an order a fix-loop row is
attached to: **0 of 23,192** under the build's keeper, 2,676 under
newest-wins. Under admission at every assembly, two live orders of one
condition never co-exist after the first night, so "furthest along" and
"standing, else newest" cannot disagree except at the first application —
and the live-store leg measures that application directly: 80 to supersede,
**0 fix-loop rows orphaned, 0 chains**. Adopting the progress rule would make
`work_orders` read the fix-loop store for no measured difference; it is
recorded, with its trigger: a fix-loop row attached to a superseded order
(`fix_rows_orphaned > 0` in the gate's live leg).

## 5. The seven checks before adopting

- **Reused holdout / hindsight labels:** none — no statistic is estimated; the
  keeper was chosen before the live leg was read and the leg reads 0.
- **Small N per cell:** the live instance is 10 conditions; the claim rests on
  the simulation's 23,000 supersessions and on the instance's direct
  measurement, not on a rate from ten.
- **Uncounted trials:** the build changed once on measurement — the first gate
  had no counters, so a base arm that never superseded would have read GREEN;
  `exercised` counts and the chain check were added and are now part of the
  verdict. One trial, counted.
- **Cost differences:** none on the money path; the queue sorts ~250 orders.
- **A settled ruling it re-opens:** none. I25's "newest stands" is kept among
  standing orders; H30 is applied, not changed; `LENS_WEIGHT` and the WIP cap
  are untouched.
- **An existing module it duplicates:** the build REMOVES a duplicate — the I25
  script's condition and plan now call the library, and the condition is
  built on the fix loop's canonical key.

**Agreement:** the three legs agree on the mechanism and the place. The
measurement says the regrowth came through re-opening, not filing; Bailis
(A) says uniqueness holds only where every write lands; the simulation says
any act-based remedy regrows (5,568–6,000 violation-nights) and admission
does not (0). They disagree usefully on the keeper: Bettenburg (A) argues
for progress over age, and the simulation and the live leg show that once
admission holds, the two rules cannot diverge — so the simpler rule stands,
with the trigger that would re-open it stated.

## 6. Limits, stated

- **Two concurrent nightly runs** could both supersede the same duplicate:
  two identical SUPERSEDED rows, harmless to every last-row reader. Admission
  is read-decide-write, not one locked transaction — Bailis's own warning,
  measured here as a duplicate ROW at worst, never a duplicate LIVE order.
- **`fix_loop` still closes one order id.** With one live order per condition
  that is the condition's only live order; it is not made condition-wide here.
- **`open_set` on the report** still counts the queue before admission;
  `superseded_tonight` beside it says how many of those were absorbed.
- **Readers that count OPEN over ALL rows** rather than the last row per order
  (I25's own §3 named owner-tasks) are not this mechanism and are untouched.
