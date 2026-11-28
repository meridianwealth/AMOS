# R-CL465 — the order-race gate judges the F23 bot on a venue it does not trade on, mid-repair

*2026-11-03, session adaptive-apex-oneclick-prod-8a, fault CL-465 (cluster
F26-ORDER-RACE-CLASSIFIER, the cluster's one open row). A CHECK repair under
R3: never in the same act as a build. Measured on HEAD `d481aa8c` in two
detached, junction-free worktrees (`C:/t/w8h` plain HEAD, `C:/t/w8a` patched);
the live tree was not touched.*

## Station 1 — the row re-verified, and one record that is stale

* **The cluster's own `mechanism` text is CL-116's, not CL-465's.**
  `tools/fold_clusters.py --cluster F26-ORDER-RACE-CLASSIFIER` prints
  *"`_classify` reads `venue.accepted_count >= 2` as DOUBLE_SEND"*. That was
  fixed and folded on 2026-10-07 (addendum 625; `_classify` reads
  `venue.overlapping_accepts` at HEAD). The register row CL-465 describes a
  different defect, and the row is the record (R4 (a): the contradiction is
  the finding; the cluster text is stale).
* **Every figure in the row reproduces exactly** on the live tree:
  `scripts/mc_order_races.py` exits 1, EXHAUSTIVE n=14762 CLEAN=12476
  DIVERGED=406 BLOCKED_FOREVER=1880, SAMPLED n=3000 CLEAN=2353 DIVERGED=269
  BLOCKED_FOREVER=378, first schedules `LOST_SUBMIT TICK` and
  `LOST_SUBMIT TICK FILL`. `account_sync.K_MISSES = 2`;
  `live_kraken_adapter.find_order_by_client_id` at `:622`; `SETTLE` at `:113`.
* **The row's remedy does NOT survive its own break test in the form it is
  written** (station-1 question 5). "Model the venue's client-id echo" makes
  the gate GREEN, and it also makes two of the gate's three existing plants
  read CLEAN (Leg 2). See the Differential.

## Route (R4, in order; the defect claim with its file and quote)

**Claim:** *"the gate reads BLOCKED_FOREVER and DIVERGED on correct code"* —
`scripts/mc_order_races.py`, `VERDICT: RED — BLOCKED_FOREVER, DIVERGED`.

1. **Our own cached data.** The committed records `artifacts/mc_order_races.json`,
   `artifacts/mc_order_races_cl116.json` and `artifacts/mc_order_races_l12.json`
   all read **BLOCKED_FOREVER 0** (and RED on DIVERGED, DOUBLE_SEND, REWOUND,
   then STUCK) before F23 changed the bot. F23's own record,
   `artifacts/mc_f23_testing_engine.json`, measured the harness on both
   venues to length 6: its Kraken arm reads zero BLOCKED_FOREVER and zero
   DIVERGED at both K, and 673 DOUBLE_SEND with zero strict double sends.
   F23's gate run TODAY on plain HEAD (worktree `C:/t/w8h`) reads its Kraken
   arm **132,860 / 132,860 CLEAN at K=1 and at K=2**, so the committed 673 is
   a stale record, not today's behaviour. **Answered here in part.**
2. **The failing thing's docstring.** `order_race_harness.py`: *"A scripted
   venue ... answers the bot's adapter calls in the Kraken adapter's own
   shapes"*. It does not: it has no `find_order_by_client_id` and its
   `list_open_orders` rows carry no `client_order_id`, both of which
   `live_kraken_adapter.list_open_orders` and `find_order_by_client_id` return.
3. **Provenance and its scope.** `SETTLE = (POLL, RECONCILE, POLL)` dates from
   addendum 447 (2026-09-30); `account_sync` and its `K_MISSES = 2` from
   addendum 615 (2026-10-07). The settle's one reconcile was written before
   the K it now runs below.
4. **Who consumes the value.** `LiveBot.reconcile` adopts a venue order whose
   `client_order_id` is in `pending_unknown`, and `_resolve_pending_unknown`
   asks `find_order_by_client_id` first. On a venue with neither, the lost
   order is quarantined as `FOREIGN_ORDER` — *"A venue that does not echo
   client ids leaves it foreign: fail-closed"* (`live_bot.py`, the reconcile
   block). Five other gates import the harness: F23 and F28 SWAP
   `h.ScriptedVenue` at runtime; forward-exposure leg D, F28's S4 tally and
   the exception-handling gate call it with the defaults.
5. **The store of what happened.** Answered by step 1's records.
6. **The ledger.** Addendum 615 already said F4 *"remains pinned because one
   reconcile is below K on the harness's venue"*. CL-179 (folded into L19,
   addendum 672) records the no-echo fail-closed case as known, safe and low
   priority. **R-F118-1 (addendum 939, RATIFIED)** is the estate's test for a
   §46.3 gate repair — it decides the Classification below.
7. External research — Leg 1.

## Differential — three candidate gaps, and what separates them

| Candidate | Predicts | Measured | Verdict |
|---|---|---|---|
| G1 the BOT is wrong: a lost submit is never resolved | RED on a venue the bot trades on | Kraken-faithful venue (echo + lookup) at either settle: 14,762 / 14,762 and 3,000 / 3,000 CLEAN | **refuted** for Kraken |
| G2 the BUILDER drifted from the bot's world: no client-id surface, a settle below K | the RED is confined to lost-submit schedules and leaves when the builder follows | every moved schedule contains LOST_SUBMIT (1,880 + 406 exhaustive, 378 + 269 sampled); echo alone removes both classes, K alone removes DIVERGED only | **supported** |
| G3 the ORACLE is wrong: BLOCKED_FOREVER misnames a correct refusal | the class fires on schedules where the bot is right | on the no-echo venue every one of 1,880 + 378 blocks carries ONE signature — one quarantined order, OPEN at the venue, accepted with its response lost, one pending unknown, the ambiguity latch held — which is CL-179's recorded fail-closed case, and true of the system there | **refuted** as an oracle defect: the oracle reports a true fact the gate's criterion was never told is ruled |

## Gap

**What is missing:** a harness venue that answers the client-id surface the
live bot's Kraken adapter uses, and a settle that reads the bot's own
convergence budget. **What the system does today in its absence:** the only
live-order race gate cannot read GREEN on the code it gates, so every release
build fails it, and a real race would sit hidden inside the same RED.

**What the mechanism does that the check does not require (R3):** the settle
is DERIVED from `account_sync.K_MISSES`, so a future K cannot drift the
harness again; the no-echo venue is KEPT as a gated mode, because the Kraken
venue alone blinds two plants; CL-179's fail-closed case is named by an
exact signature (`fail_closed_foreign`) rather than tolerated as a class;
four new plants each remove one guard the new surface depends on; a pin
holds the harness's Kraken venue and F23's in agreement so the two copies
cannot drift apart silently.

## Classification — a HALT, parked for the sitting

Step 6 of the drill stops on *"a §51/§46.3 amendment"*. §46.3: *"Repair is
permitted only where the verdict is PREDICTED BEFORE the change and is
UNCHANGED after it ... Where the verdict moves, the change is not a repair
... It is raised for ruling under section 51 and the scenario is left as it
stands until that ruling is given."* The gate's verdict moves RED to GREEN.
**R-F118-1** admits such a move as a repair only when all four clauses hold,
and **clause 1 fails**: *"GREEN on the same state at the commit immediately
before the first RED"* — this gate has never read GREEN (addendum 447 built
it RED four ways), and its DIVERGED class was RED before F23 for real reasons
(447 F3). Clause 2 is also not met as written: F23's first-RED commit changed
the SYSTEM's response (the bot gained the lookup and the sync), not the
builder's world. The row's own cell reads *"Needs a ruling: no"*; it was
written 2026-10-29, a day after R-F118-1 was ratified, without applying it —
a contradiction between two owners (R4 (a)). **The gate is therefore left as
it stands, and the prepared change goes to Hussain as R-CL465-1** with its
options. Nothing in the live tree's harness or gate moves in this act.

## Pre-mortem — "this repair landed and failed within a month: why?"

1. A real defect that blocks the gate ON A LOST-SUBMIT SCHEDULE is excused on
   the no-echo venue as CL-179. Measured: under the planted held gate,
   1,564 of 14,762 schedules (10.6%) are excused this way and 13,198 read
   RED; the same defect reads RED on the Kraken venue, which has no exception.
2. Kraken changes `cl_ord_id` semantics, or the adapter stops reading the
   listing row; the harness's venue then lies the other way. Mitigation: the
   F23-agreement pin, and the venue's docstring cites the adapter's own
   method so a reader can re-check it.
3. K changes and nobody notices the gate's settle moved. This is the design
   (the settle follows K by construction); the gate prints `SETTLE` and K on
   its first line so the move is visible in every record.
4. The gate reads GREEN and people stop reading it. The rates remain
   unmeasured (the gate's own docstring) and the lost-REQUEST case (a submit
   the venue never received) is outside the alphabet (LEFTOVERS).

## Leg 1 — graded sources

| Grade | Source | Quote (from source) | What it decides here |
|---|---|---|---|
| A | Kraken REST API, AddOrder (the venue's normative specification, docs.kraken.com, read 2026-11-03) | `cl_ord_id`: *"Adds an alphanumeric client order identifier which uniquely identifies an open order for each client."* | The id the bot sends is the venue's own handle on the order; a venue model without it is not the venue the bot trades on. Uniqueness is stated over OPEN orders; no duplicate-refusal error is documented on this page. |
| A | Kraken REST API, OpenOrders (same source) | request `cl_ord_id`: *"Restrict results to given client order id"*; order object `cl_ord_id`: *"Optional alphanumeric, client identifier associated with the order."* | The listing both FILTERS by and RETURNS the id, which is exactly what `live_kraken_adapter.find_order_by_client_id` and `list_open_orders` read. The patched venue answers both. |
| A | Lu, Park, Seo & Zhou (2008), *Learning from Mistakes*, ASPLOS (local PDF) | *"About 92% of the examined concurrency bugs can be reliably triggered by enforcing certain orders among no more than 4 memory accesses."* | Supports keeping the exhaustive enumeration at a small bound (length 5) as the complete mode, and shaped the new pins at length 4. |
| A | Bailis, Venkataraman, Franklin, Hellerstein & Stoica (2012), *Probabilistically Bounded Staleness*, PVLDB (local PDF) — **the contrary leg** | *"potentially unbounded staleness (as in eventual consistency) poses significant challenges and is undesirable in practice."* | Argues AGAINST judging only after the system settles: a settled check is blind to how long the picture was wrong. Reconciled: the settle here is BOUNDED by a ruled K, the action harm (DOUBLE_SEND) is counted on the history at every accept and never at the end, and the time-in-wrong-picture is `scripts/mc_position_sync.py`'s measurement (addendum 451), not this gate's. |
| B | Spadini, Aniche, Bruntink & Bacchelli (2019), *Mock objects for testing Java systems*, Empirical Software Engineering 24(3) — **CITED AND NOT QUOTED** (two PDF mirrors served HTML; the abstract-level finding was read in search results only) | — | Shapes nothing alone. Its reported main challenge, keeping a test double's behaviour in step with the class it stands in for, is this fault's shape exactly. |
| B | Apple, *FoundationDB: Simulation and Testing* (apple.github.io; Apple sells nothing here but is reporting its own practice) | *"Determinism is crucial in that it allows perfect repeatability of a simulated run"*; tests run by *"failing machines at very short intervals, inducing unusually severe loads"* | Shapes the decision to keep the HARSHER venue (no echo) in the gate rather than replace it, and the run-twice determinism check. |

## Reconciliation — code, vault, research

* **Code** says the bot trades on Kraken through an adapter with the client-id
  surface, and repairs a picture on the second disagreement.
* **Vault / ledger** says the no-echo blocking is CL-179's known fail-closed
  IBKR case (folded L19), and that K=2 is addendum 451's measured policy.
* **Research** says a test double must follow the thing it stands in for (B),
  that the interface the double stands in for documents the id on both the
  request and the listing (A), and that a check judged only at the end is
  blind to transients (A, contrary).
* **Where they disagree, and why:** the harness (code) drifted from the
  adapter (code) because F23 grew the bot without growing the harness —
  unbuilt intent, recorded in addendum 615 and never acted on. The
  contrary research leg is met by the gate's split between history (accepts)
  and settled state, not by widening the settle.

## Leg 2 — own measurement (measured on this tree, HEAD d481aa8c)

Arms, exhaustive to length 5 (14,762) and 3,000 sampled worlds (seed 20260930):

| Arm | Exhaustive | Sampled |
|---|---|---|
| A — HEAD: no-echo venue, one reconcile | CLEAN 12,476 · BLOCKED 1,880 · DIVERGED 406 | CLEAN 2,353 · BLOCKED 378 · DIVERGED 269 |
| B — no-echo venue, K=2 | CLEAN 12,882 · BLOCKED 1,880 | CLEAN 2,622 · BLOCKED 378 |
| C/D — echo + lookup, K=1 or K=2 | CLEAN 14,762 | CLEAN 3,000 |
| E — echo + lookup + Kraken's OPEN-order dedupe, K=2 | CLEAN 14,762 | CLEAN 3,000 |
| F/G — F23's `KrakenVenue` (fault, mode and dead-man surfaces besides), K=1 or 2 | CLEAN 14,762 | CLEAN 3,000 |

* Moves A to D: BLOCKED_FOREVER to CLEAN 1,880 + 378, DIVERGED to CLEAN
  406 + 269; nothing else moved; every moved schedule contains LOST_SUBMIT.
* **The plants on the echo venue (the break test of the row's remedy):**
  `forget_ambiguity` reads CLEAN at K=1 and K=2, and so does
  `count_reconciler`; on the no-echo venue both go RED. The lookup answers
  every lost submit before the latch or the reconciler bear any load. A
  Kraken-only gate would have been blind to two of its three plants.
* **Attribution:** all 1,880 + 378 no-echo blocks carry the one signature
  (quarantined = 1, OPEN at the venue, pending = 1, latch held).
* **Peer blast radius, default settle K-derived:** forward-exposure leg D
  reads the same moves (STUCK to CLEAN 33,618, STUCK to BLOCKED 8) and the
  same ok at K=1 and K=2. The peer tests (`test_f23_testing_engine`,
  `test_cl226_inflight_poll`, `test_live_lifecycle_entry_ended`,
  `test_f63_execution_delay`) read 100 passed on both worktrees. The five
  peer gates are compared in the prediction record.

## Leg 3 — simulation

The patched `scripts/mc_order_races.py` (the prepared repair) in the patched
worktree, exhaustive to length 5 and 3,000 seeded worlds on BOTH venues:
KRAKEN all CLEAN (12 / 14,762 / 3,000); NO_ECHO CLEAN 12 / 12,882 / 2,622
with KNOWN_CL179 1,880 / 378; **VERDICT GREEN, exit 0, identical on a second
run.** `--all-plants`: **8 run, every one RED.** The gate's first run read
`--plant-strip-echo` GREEN: the CL-179 exception keyed on the venue the RUN
ended on, so a stripped Kraken run was excused as CL-179. It now keys on the
MODE being judged. That was a false invariant of the gate's own, found by
running it. The held-gate plant measures the exception's masking at 1,564 of
14,762 schedules (pre-mortem 1).

**Does it miss a scenario the research covered?** The FIX/FIA duplicate-order
case (CL-116's sources) is unchanged: DOUBLE_SEND still counts every accept
on committed exposure, on both venues, and the `no_lifecycle_gate` and
`forget_ambiguity` plants still reach it. The eventual-consistency window
(PENDING_LOOKUP) is unchanged on the poll path and deliberately NOT applied
to the lookup, which reads the listing (CL-226). Not covered, stated: a submit
the venue never RECEIVED (the ABSENT path of `submit_resolution`), and
Kraken's duplicate-id refusal (unreachable by the bot's own ids, and leaving
it out can only over-report).

## Break test (step 14)

* **Reused holdout / hindsight labels:** none — no fitted quantity; outcomes
  are the venue's truth per schedule.
* **Small N per cell:** the exhaustive mode is complete to length 5; the
  attribution signature holds on 2,258 of 2,258 blocks.
* **Uncounted trials:** the arms tried are listed in Leg 2, all seven.
* **Cost differences:** none — the gate measures picture, not money.
* **A settled ruling it re-opens:** R-F118-1 — the change is NOT admitted
  under it, which is why this is parked rather than built. CL-179's
  fail-closed disposition is relied on, not re-opened. CL-116's definition is
  untouched (`_classify` is byte-identical, pinned by sha256).
* **An existing module it duplicates:** F23's `KrakenVenue`. It carries fault,
  mode and dead-man arenas the harness does not model, so it cannot simply be
  imported into a runtime module; the prepared change adds a pin that the two
  agree on every ordering to length 4, and moving F23 onto the harness's
  class is a follow-up outside this diff (LEFTOVERS).

**Agreement:** the three legs agree that the RED is the builder's (Kraken's
own spec, the code's adapter, and every measured move are on lost-submit
schedules only) and that the Kraken venue alone would blind the gate (Leg 2's
plants, Leg 3's eight plants, the FoundationDB source's harsher-world rule).
They DISAGREE with the register row on two counts: its remedy in the form
written blinds two plants, and its "no ruling" is contradicted by the
ratified R-F118-1, under which the change cannot be taken as a repair.
