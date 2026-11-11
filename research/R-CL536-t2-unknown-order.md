# R-CL536 — resolving a T2 order whose existence is unknown

*Session A8, worktree wt-A8, 2026-11-11. F135-T2-UNKNOWN-ORDER, row CL-536. Hussain handed the cluster at this terminal ("Take cluster F135-T2-UNKNOWN-ORDER"), and amos-assistant recorded the hand. Code read at 48ae51a3. Every figure names its basis (R1).*

## 1. Route (R4)

**The defect claim, with its file and quote.** `scripts/t2_live_run.py`, `_live_order_held` at 48ae51a3: *"Nothing here resolves it by client id yet (fault CL-536); it is read, and refused by name."* `adaptive_apex/execution/live_ibkr_adapter.py` `submit_order` builds its payload from `conid`, `orderType`, `side`, `quantity` and `tif` only, so an IBKR order carries no client id.

1. **Our own data.** `data/live/` holds no `order_events.jsonl`, and `data/tester/` holds no `live_orders.jsonl` (read on the live tree, 2026-11-11). No T2 order has ever been sent, so the fault is latent. `--live` is the operator's act (`scripts/loop_tester.py` never passes it).
2. **The failing thing's own docstring.** It names the gap and this row.
3. **The provenance and its scope.** CL-524 (addendum 1074) added the hold under the leftovers rule and logged this row. R-CL521-1 (iii) (addendum 1063) ruled that *"a timed-out SUBMIT goes to `submit_resolution` (lookup by client id), never dropped or re-sent"*. The ruling covers the T2 path, and T2 never received the mechanism.
4. **Who consumes the value.** The hold refuses the strategy's next order. An order that reached the venue is read by nothing until settlement (`_settle_held`), which reads only `live_orders.jsonl` rows that carry a venue order id, and an unknown order has none. So an existing order is invisible to T2's book and to its cost reader (`exchange_rate_wire.live_costs`).
5. **The store of what happened.** It is empty (1.).
6. **The ledger.** Addenda 1063 and 1074. CL-67 / F23 built the resolver for the live bot (`runtime/submit_resolution.py`, `live_bot._resolve_pending_unknown`).
7. **External research.** §4.

The claim survives every step: nothing explains the absence away. Clause (b), silence is not an explanation, applies.

## 2. Check what exists

`tools/capability_inventory.py` with `--check` on "client order id" and "unknown order" names `runtime/submit_resolution.py` (the verdict), `runtime/order_event_log.py` (the journal and `unanswered_intents`), `execution/live_kraken_adapter.py` (`find_order_by_client_id`, the deadline), `execution/venue_errors.py` and the F23 / CL-226 gates. `runtime/venue_guard.ClockCheck` is the live bot's clock rule. **Reused, not restated:** the verdict, the clock rule, the journal and the Kraken lookup. **Absent:** any resolution step in T2, any persistence of empty lookups across processes (the live bot keeps them in memory, and T2 exits every cycle), an IBKR client id on the order, and an IBKR lookup.

The resolver is a new small module (`runtime/t2_unknown_orders.py`) and not a call into `live_bot`. Importing the live bot brings its `RuntimePipeline` into the tester loop's import closure, which `tests/test_f98_store_writes.py` reads as the tester's own. That was measured by F132 and is recorded at `t2_live_run._epoch`. The one thing restated is the set of venue words for "ended unfilled", which is noted at the definition.

## 3. Differential, gap, classification, pre-mortem

**Differential.** Three readings:

- **(a) A resolution step is missing from T2.** The live bot has one.
- **(b) Nothing is missing, because the hold is the intended end state and a person resolves it.** Refuted by R-CL521-1 (iii), which ruled the lookup.
- **(c) The resolution exists but cannot work on IBKR,** because the order carries no id to look up.

(a) and (c) are both true: T2 has no step, and IBKR has nothing for the step to ask with. The evidence that separates them is the IBKR payload (no `cOID`) and the Kraken payload (`cl_ord_id` is sent). Kraken needs only (a); IBKR needs both.

**Gap (R3).** What is missing: a step that asks the venue, by client id, about every T2 order whose existence is unknown, and turns the answer into a booked order or a lifted hold. Also missing: an IBKR order that carries the id. What the system does in its absence: it refuses that strategy's next order indefinitely, names no alarm, and leaves an order that did reach the venue out of T2's book and cost reader.

**What the mechanism does that the check does not require.** It books an adopted order so that settlement and the cost reader see it. It resolves every venue's unknown T2 orders each live cycle, whether or not their strategy sends again, because an order that reached the venue is a position even after the strategy stops passing. It keeps a sign-of-life record of each lookup on the journal. And it sends Kraken's engine deadline where the clock is verified, so absence is proven rather than taken.

**Classification.** This is the venue-order path, which is the delegation interval's first class. It is not parked, for three reasons. R-CL521-1 (iii) ruled this exact mechanism. No order is sent by the resolver, and nothing is ever re-sent. No new number enters a decision path: the deadline, grace and confirmation count are `submit_resolution`'s, and the clock tolerance is `venue_guard`'s. **One choice is raised as a provisional, R-CL536-1 (§8):** T2 now sends Kraken's 10-second engine deadline on its own orders when its clock is verified, as the live bot already does.

**Pre-mortem: assume it failed in a month.**

1. IBKR's real session list carries no `order_ref`, and the account always holds some unreferenced order of the instrument, so every IBKR unknown waits for a session roll. This fails safe (held, never doubled). §6 measures it: a median of 3 runs and a maximum of 11 under the world model.
2. A stale lookup reads empty for an order that exists. Three confirmations in three runs cover a visibility lag of up to two hours. The deadline proof assumes visibility within an hour, and Kraken's measured consistency window is seconds (CL-226). The plant `unverified-deadline` shows what happens if the proof is taken on a bad clock.
3. The deadline makes Kraken reject an order whose request took more than 10 s. The pilot then misses one cycle. The answer, if it comes, is a venue error, which `venue_errors` classifies, and an ambiguous one goes back through this resolver.
4. A run dies between the booked row and the journal's RESOLVED row. Booking is keyed on the venue order id, so the re-run books nothing twice (a test pins this).

## 4. Research, graded

| Grade | Source | What it says | What it does here |
|---|---|---|---|
| A | Kraken API: Spot Client Order Identifiers, Open/ClosedOrders `cl_ord_id`, AddOrder `deadline`, as read and quoted in `research/R-F23-testing-engine-log.md` §2 (not re-read today) | "Kraken verifies `cl_ord_id` uniqueness across open orders for each client"; the listings filter by it; the deadline is the time "after which the matching engine should reject the new order request" | the lookup; no resend, because a FILLED order is closed and is not deduplicated; the deadline is the absence proof |
| A | IBKR, IB REST API 2.41.0 OpenAPI specification, fetched from api.ibkr.com on 2026-11-11 and parsed field by field | `cOID`: "must be unique for a 24 hour span ... no longer than 64 characters"; trades' `order_ref`: "the client-provided customer order identifier. Specified via cOID"; the orders list holds orders "currently working, or ... filled/cancelled in the current brokerage session", **and its schema declares no `order_ref`**; a `force` parameter clears a cached list; the order-status read "will 503" for an earlier session | the cOID on every order; the lookup reads the executions first (they carry the reference), then the session list; an unreferenced session order of the instrument is undecidable; an execution found after a session roll is booked from the executions |
| B | IBKR's Web API v1.0 "Live Orders" page, seen only as a search excerpt (the page returned 404 to a direct fetch; IBKR sells brokerage) | `order_ref`, "set using 'cOID' field while placing an order", on live orders | **contradicts the schema above.** The two owners disagree, which is clause (a). The lookup reads the field where it is present and refuses to guess where it is absent |
| A | Mohan, Lindsay & Obermarck (1986), "Transaction management in the R* distributed database management system", *ACM TODS* 11(4) | an in-doubt participant resolves by asking the coordinator; presumed abort lets "no record" mean abort only under the protocol's own conditions | the T2 intent is an in-doubt action and the venue is its coordinator; "no record" means ABSENT only after the deadline (the protocol's condition) or on confirmations |
| A | Gray & Lamport (2006), "Consensus on transaction commit", *ACM TODS* 31(1) | two-phase commit BLOCKS while the coordinator's decision is unknown; that is its cost and its safety | the hold is kept until the venue answers, rather than guessing |
| A | Akkoyunlu, Ekanadham & Huber (1975), "Some constraints and tradeoffs in the design of network communications", *SOSP* | over a lossy channel no finite exchange gives the sender certainty (the two-generals result) | a lost answer cannot be settled by the sender alone; only a later read of the venue's state can settle it |
| B | Helland (2012), "Idempotence is not a medical condition", *ACM Queue* 10(4) (editor-reviewed practitioner magazine; the author sells nothing here) | a retry is safe only if the receiver deduplicates on a unique request id | the client id; and since Kraken deduplicates only open orders, this build never retries |
| B | ARGUES THE OTHER WAY: Stripe's idempotent-requests documentation (Stripe sells payments) | the recommended pattern is to RETRY with the same key, and the server deduplicates for 24 h | refuted for this estate: Kraken does not deduplicate a closed order, and no IBKR rejection of a duplicate cOID was found documented (the search found only the TWS socket API's unrelated error 103). A retry could double a filled order |
| B | ARGUES THE OTHER WAY: NautilusTrader issue #4215 (NautilusTrader sells a trading platform and support), carried from `submit_resolution` | a retry fired although the first order's acceptance arrived first | the same conclusion from the other side: resolution never sends |
| C | practitioner forum advice on IBKR's orders call | it needs a second call or `force` before it is current | not leaned on; it is the stale-cache risk, covered by confirmations in separate runs an hour apart |
| E | this account's own IBKR session list | whether it carries `order_ref` | pre-registered as the first real IBKR order's reading: the next live run's LOOKUP row says found or undecidable, and that settles it |

## 5. Reconciliation (code, vault, research)

- **Code against vault.** The vault (R-CL521-1 (iii)) rules the lookup for every order path. The code had it only in the live bot. This is unbuilt intent, which is the row itself.
- **Code against research, IBKR.** The adapter has read `order_ref` off executions since CL-228 (`normalize_ibkr_order`) but never sent the `cOID` that fills it. So a read existed with no write. The research (the spec) supplies the write and its 64-character limit.
- **Research against research.** IBKR's schema and IBKR's page disagree on whether the session list carries `order_ref`. The likely cause is a stale document: the page is v1.0 and the schema is 2.41.0, and neither says the other changed. That is not decidable from here, so the design reads both and treats absence as undecidable. The E row settles it on the first real order.
- **Code against code.** Giving IBKR a finder would have silently made the live bot's whole-picture fallback unreachable on IBKR, because that fallback runs only when the adapter has no finder. The build keeps it reachable: an undecidable lookup is remembered, and the picture still answers it.
- **Code against research, process model.** `submit_resolution` counts "empty lookups on separate ticks" in memory, which suits a long-running bot. T2 exits every cycle, so the count is persisted as `LOOKUP` rows and counted once per T2 run.

## 6. Simulation (pre-registered in the gate's docstring)

`scripts/mc_cl536_t2_unknown_order.py`. Each world is one strategy on one venue over 12 hourly T2 runs. It drives the real `_live_order_held`, `_resolve_unknown`, `_book_adopted`, `t2_unknown_orders`, `submit_resolution` and, on IBKR worlds, the real `LiveIBKRAdapter.find_order_by_client_id` over a stub of its two reads. Worlds draw the venue, a lost or never-sent first order, existence, state, clock skew, lookup failures, visibility, the IBKR list's reference and an unreferenced session order. Five invariants: U1 no double send, U2 no false verdict, U3 an existing order is booked, U4 the hold lifts once the rule allows, and U5 an undecidable IBKR answer is never absent.

**Result (fixed seeds 135, 536 and 1135, 450 worlds): GREEN on U1 to U5. The fresh seed 20261111 (150 more worlds) is also GREEN.** Runs to a verdict:

| venue, deadline | worlds with a verdict | median runs | max | in one run |
|---|---|---|---|---|
| kraken, deadline sent | 165 | 1 | 2 | 158 |
| kraken, no deadline (unverified clock) | 61 | 3 | 5 | — |
| ibkr (no deadline) | 187 | 3 | 11 | 79 |

10 worlds still hold at the horizon, and none of them is a violation (U4 reads the rule's own liveness). Five worlds' venues were asked and never answered. **Each plant turns its clause RED:**

- `per-lookup-count` → U2
- `undecidable-empty` → U5
- `no-book` → U3
- `unverified-deadline` → U2
- `resend-unknown` → U1
- `ended-adopted` → U2

**The `before` arm, which is the build with its lookup removed (the outcome of the code at 48ae51a3), reads RED on the fault itself:** in 132 worlds an existing order was never booked, and in 318 a hold never lifted.

**Scenarios the research covered, checked against the worlds.** The two-generals case (lost answer, order reached or not) is drawn. In-doubt blocking is U4's horizon count. The coordinator's stale view is the visibility and session-cache model. The duplicate-retry case is the `resend-unknown` plant. The presumed-abort condition is the deadline, with its unverified-clock plant. **Not covered by the worlds:** a venue that answers a lookup with a different order's id. No source reported it, and the finder checks the reference equals the client id on both venues.

## 7. Found by running, recorded because a clean table would hide them

1. **The first run was GREEN and tested no IBKR order at all.** IBKR worlds used EURUSD.FOREX, which has no declared listing at ibkr, so CL-479's session resolver refused every first send before the venue. It was found by reading the 178 "unresolvable" worlds, not the verdict. The worlds now use AMD.US inside US regular hours, and the gate reports `first_send_refused_before_venue` (0).
2. **The second run read U1 and U3 RED, from a defect of the gate.** The stub's IBKR `orderId` dropped the world's id prefix, so booked ids never matched. Ids are now numeric.
3. **The pre-registered IBKR session roll had not been coded.** Unreferenced orders never cleared, which left 34 worlds permanently undecidable. It is now coded as pre-registered (p 0.25 a run), together with the spec's 503 for an earlier session's status.
4. **U4 was mis-stated.** It read RED on 5 worlds that were the rule working: one or two empty answers by the twelfth run, after a late session roll. It now reads the rule's liveness: the hold lifts once three runs have answered empty.
5. **The `before` arm first read NOT FIRED,** because U3's and U4's exceptions excused a world in which nothing was ever asked, and nothing asking is the fault. Both now excuse only a venue that was asked and never answered.

All five were defects of the gate and are amended in its docstring. None tuned a parameter of the build.

## 8. Break test before adopting (the seven items), and the provisional

- **Reused holdout.** None: nothing is fitted. The invariants were stated before the first run, and every amendment is recorded (§7).
- **Hindsight labels.** The verdict uses only what the venue shows at each run. The world's truth is read only by the oracle.
- **Small N per cell.** The thinnest cell is IBKR with an unreferenced order and no list reference, about 34 of 450 worlds. Its safety clause (U5) is a zero-tolerance invariant, and the fresh seed adds about 11.
- **Uncounted trials.** Five gate runs before GREEN, each a gate defect (§7). No build figure was moved between runs.
- **Cost differences.** The resolver sends no order. An adopted order's cost flows through the existing reader from its booked row. The deadline adds one public `Time` call per Kraken send.
- **A settled ruling it re-opens.** None. It implements R-CL521-1 (iii) and keeps R-CL524-1's hold. A resend is still never made.
- **An existing module it duplicates.** None: it reuses `submit_resolution`, `ClockCheck` and `order_event_log`, and the reason the T2 module exists apart from the live bot is measured (§2).

**R-CL536-1 (self-resolved, PROVISIONAL, in force and awaiting presentation).** T2 sends Kraken's engine deadline (`submit_resolution.DEADLINE_SECONDS`, 10 s, a priori, recorded there) on its own orders, only when its clock is verified against the venue's within `venue_guard`'s 1 s.

- **Options:**
  - (a) keep it (recommended): an unknown Kraken order is proven absent at the next run, in 158 of 165 worlds;
  - (b) drop it: absence is taken on three empty runs (median 3 hours of hold).
- **Break test:** no false absence in 600 worlds, and the `unverified-deadline` plant goes RED if the proof is taken on a bad clock.
- **Harm if wrong:** a Kraken pilot order whose request takes more than 10 s is rejected and the pilot waits a cycle.

## 9. Agreement

**Agreement:**
- **Agreed.** Code, vault and research agree on the mechanism: ask the coordinator by the request's id, block until it answers, and never resend.
- **Disagreed, and resolved by the design.** IBKR's schema and IBKR's page disagree on `order_ref`, and the design does not depend on either being right. The live bot's fallback and IBKR's new finder were on a collision course, and the build keeps both.
- **Disagreed, and refused.** The practitioner sources (Stripe) recommend a retry, which the venue docs refute for this estate.
