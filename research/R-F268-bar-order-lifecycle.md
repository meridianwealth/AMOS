# R-F268 batch 1 — the bar loop's order lifecycle after the send (F268 / CL-1189, CL-1190, CL-1256, CL-1257, CL-1335)

Session A3, worktree wt-A3, 2026-12-21. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). All five rows read `Needs a ruling: no`, owner eng.
Researched at HEAD a3675087. One surface: `adaptive_apex/runtime/bar_orders.py`
`send_all_then_poll`.

## 1. Route (R4)

**The claims, each with its file and quote** (vault `05-build/open-items.md`, re-read today):

* CL-1189 — `bar_orders.py` line 180: `oid = (ack or {}).get("order_id")` then
  `outs.append(OrderOutcome(intent, SENT, cid, oid))` with no check `oid` is present; the SENT
  branch only calls `adapter.get_order_status(o.order_id)` and skips on any exception
  ("a failed read is not an answer"). Only `sr.UNKNOWN` reaches `find_order_by_client_id`.
* CL-1190 — line 148: `req["deadline_epoch"] = intent.decided.timestamp() + DEADLINE_SECONDS`
  for every venue; the IBKR adapter's payload never sends it (Kraken's sends `deadline`,
  `live_kraken_adapter.py` line 421). Line 218 passes `clock_verified=True` unconditionally,
  and `empties` grows on every 2.5 s poll of ONE run. `submit_resolution`'s own docstring:
  absence is proven only when *"the clock is known to agree with the venue's within
  tolerance"*, otherwise `ABSENT_CONFIRMATIONS` empty lookups *"on separate ticks"*;
  `t2_unknown_orders`: *"each in a DIFFERENT T2 run"*.
* CL-1256 — the SENT branch moves an order only on `{"FILLED", "CLOSED", "CANCELED",
  "CANCELLED", "EXPIRED", "REJECTED"}`; `live_ibkr_adapter.get_order_status` answers
  `"status": "NOT_FOUND", "lifecycle": "never_existed"` and its docstring says
  *"`never_existed` and `lookup_failed` ... call for opposite actions"*.
* CL-1257 — the only `journal.append` calls are SUBMIT_INTENT, SUBMIT_ACK, SUBMIT_UNKNOWN;
  `order_event_log` defines `RESOLVED_ADOPTED`, `RESOLVED_ABSENT` (in `ANSWERS`) and
  `ORDER_STATUS`.
* CL-1335 — `except Exception as e:  # the answer is lost: UNKNOWN` journals SUBMIT_UNKNOWN for
  every submit exception; `scripts/t2_live_run.py` (line ~654) and `live_bot.py` (line 586)
  classify the same exception with `venue_errors.refusal_of` and journal SUBMIT_REFUSED when
  the class is PERMANENT or TRANSIENT.

**The step that answered: step 2, the failing thing's own docstring, and step 4, its
consumers.** `send_all_then_poll`'s docstring promises *"a submit whose answer is lost goes to
`submit_resolution` by client id"* and *"A send that raises leaves the order UNKNOWN"*; the
first is not kept for an id-less ACK (1189), and the second is applied to answers that were
not lost (1335). `submit_resolution`'s docstring sets the conditions 1190 breaks. The
consumer (step 4) that reads the record is `order_event_log.unanswered_intents` and the
restart reconcile (CL-1249): it reads only journal rows, so what is not journaled (1257) is
not known. No step returned silence; clause (c) does not arise (no declared gap).

## 2. Differential

* **G1 — the lifecycle is right, only the RECORD is missing** (1257 alone): would explain the
  journal gap but not 1189 (an id-less ACK is never resolved at all), 1190 (a verdict reached
  on conditions the resolver forbids) or 1335 (a refusal recorded as may-exist). Rejected as
  the whole gap.
* **G2 — the bar loop restates the answer classification instead of using its owners.** The
  estate has one owner each for: what a submit exception means (`venue_errors.refusal_of`),
  when an unknown order is absent (`submit_resolution.resolve`, with its separate-ticks and
  verified-clock conditions), and what the venue's status answer means (the adapter's
  `lifecycle`). The bar loop re-decided all three locally and differently. This explains all
  five rows: 1335 (exception class not asked), 1190 (resolver's conditions overridden by the
  caller's arguments), 1256 (`lifecycle` not read), 1189 (ACK shape not classified), 1257 (the
  answers the owners define are not journaled).
* **G3 — the adapters answer wrongly** (e.g. IBKR should send a deadline): the IBKR payload has
  no deadline field in the REST spec used (`R-CL536` A-row, the 2.41.0 OpenAPI), so the adapter
  cannot; the defect is the caller's assumption. Rejected.

Evidence that separates G2 from G1: T2's sender on the same journal already calls
`refusal_of` and counts empties per run (`t2_unknown_orders`), so the owners exist and one
caller uses them; the bar loop does not.

## 3. Gap (R3)

**Missing:** the bar loop's post-send lifecycle does not route through the estate's owners of
answer meaning, and does not journal what it learns. **Today, in its absence:** an id-less
ACK is polled by a None id until the window ends; an IBKR order can be declared ABSENT inside
one run on a deadline the venue never received and a clock nobody checked; a NOT_FOUND answer
is discarded as a failed read; a venue refusal is journaled as a possibly live order; and
every resolution and terminal status lives only in memory.

**What the mechanism does that the check does not require:** it journals every answer the
lifecycle reaches (ORDER_STATUS for a terminal status or a never_existed answer; RESOLVED_*
for a resolution; LOOKUP for each client-id lookup with the run's id), so a restart, the
reconciler and the fill attribution can replay the order without re-asking; and it applies the
deadline proof only for venues whose payload carries the deadline, as a property of the venue,
so a future venue without one is conservative by default.

## 4. Classification

Delegation interval: this changes how a venue's answer is RECORDED and when an unknown order
is taken as absent. It sends no order, moves no money, adds no venue order, changes no
universe or compliance rule, amends nothing under §51/§46.3, rewrites no append-only store.
**New numbers in a decision path: none.** `DEADLINE_SECONDS`, `GRACE_SECONDS`,
`ABSENT_CONFIRMATIONS` and `POLL_EVERY_S` are unchanged; the set of venues whose payload
carries a deadline (`kraken`) is a fact read from the adapters' payload code, not a chosen
figure. Every change is fail-closed: it can only make the loop slower to call an order absent
and quicker to record a refusal as a refusal. **Not parked.** The live bar loop has never sent
an order (§8), so no live behaviour moves today.

## 5. Pre-mortem

"Assume this failed in a month — why?"
* A refusal class read as PERMANENT that actually left an order resting (a misclassified
  venue code). Mitigation: `refusal_of` is the shared owner, so the misclassification would hit
  T2 and the live bot identically and is fixed once; AMBIGUOUS/UNCLASSIFIED still go to
  UNKNOWN.
* An IBKR order acked with an id, answered never_existed (session-list lag), and written off.
  Mitigation: never_existed on a SENT order is recorded and the order goes to client-id
  resolution, never straight to ABSENT; the resolver's own conditions then decide.
* Journal writes in the poll loop raising and aborting the poll. Mitigation: post-send rows
  are written best-effort (an order that exists is never turned into a refusal by a failed
  write; T2's rule, `t2_live_run.py` *"a journal row that fails to write is lost to the
  journal, never turned into a refusal of a sent order"*), and the outcome records it.
* Orders now staying UNKNOWN for good in the bar loop (no cross-run counter yet). This is the
  intended conservative cost; the LOOKUP rows carry the run id so the restart reconcile
  (CL-1249, same cluster) can count runs as T2 does.

## 6. Research, graded

Carried from `research/R-CL536-t2-unknown-order.md` §2's table (the same question: when is an
unknown order absent, and is a resend ever safe), not re-read today:

| Grade | Source | What it carries here |
|---|---|---|
| A | Kraken API, AddOrder `deadline`, Open/ClosedOrders `cl_ord_id` (as quoted in R-CL536) | the deadline is the absence proof, and only for an order that carried it |
| A | IBKR IB REST API 2.41.0 OpenAPI specification (as parsed in R-CL536) | the IBKR order carries `cOID` and no deadline field, so no deadline proof exists for IBKR |
| A | Mohan, Lindsay & Obermarck 1986, *ACM TODS* 11(4) (presumed abort) | "no record" means abort only under the protocol's own conditions |
| A | Gray & Lamport 2006, *ACM TODS* 31(1) | blocking while the coordinator's answer is unknown is the price of safety |
| B | ARGUES THE OTHER WAY: Stripe idempotent requests (Stripe sells payments) | retry with the same key; refuted here as in R-CL536 (Kraken does not deduplicate a closed order) |
| B | NautilusTrader issue #4215 (sells a trading platform and support) | a resend fired although acceptance had arrived: resolution never resends |

No new external claim is leaned on: the build routes to owners whose research is on record.

## 7. Reconciliation

* **Code** (what runs): two senders on one journal disagree — T2 classifies refusals and
  counts empties per run; the bar loop does neither.
* **Vault** (what was ruled): CL-521's ruling (IOC, deadline at 10 s for Kraken) and CL-67 /
  CL-536's resolver, whose conditions the bar loop overrides. The ruling says "Kraken's engine
  deadline"; the bar loop applied it to every venue — an unbuilt intent read too widely.
* **Research**: an absence proof needs the protocol's condition (the deadline the venue
  received), which IBKR never receives. The code's IBKR path contradicts the research; the
  research and the ruling agree.

## 8. Own measurement

Measured on this tree's live root `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`,
2026-12-21: `data/live/order_events.jsonl` does not exist (no live order has ever been
journaled by any sender); `data/loop_state/bar_ticks.jsonl` holds 782 rows, all `heartbeat`
(no shadow decision has yet produced a live order). So the five defects have cost nothing yet;
the stakes are the first `--live` bar-loop order.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_f268_bar_order_lifecycle.py — a fake adapter per
venue and answer shape, a recording journal and a stepped clock (no wall clock, S8). Plants
(RED on HEAD a3675087): an id-less ACK never reaches the client-id lookup (1189); an IBKR
unknown order goes ABSENT inside one run (1190); a Kraken unknown order goes ABSENT on an
unverified clock (1190); a NOT_FOUND answer is never journaled and ends "unanswered" (1256);
an adopted/terminal order leaves no RESOLVED_*/ORDER_STATUS row (1257); a PERMANENT refusal
is journaled SUBMIT_UNKNOWN and polled (1335). Green twins: a normal ACK polled to FILLED; a
Kraken order with the deadline sent and a verified clock is proven ABSENT after the deadline
plus grace (the resolver's own proof still works); an AMBIGUOUS exception still goes UNKNOWN.

## 10. Break-test (drill step 14)

reused holdout — none, no fitted figure; hindsight labels — none; small N per cell — the
change is a routing rule, judged by plants per answer shape, not by a sample; uncounted trials
— none; cost differences — none, no order sent or sized; **a settled ruling it re-opens** —
none: CL-521's IOC and Kraken deadline are kept, CL-536's resolver is used as written;
**an existing module it duplicates** — this build REMOVES duplication (the bar loop's own
answer meanings give way to `refusal_of`, `resolve` and the adapter's `lifecycle`).

**Agreement:** code (T2 already routes through the owners), vault (CL-521 scopes the deadline
to Kraken; CL-536's resolver states its conditions) and research (absence needs the protocol's
own condition) agree on the gap and the fix; they disagree only in the bar loop's code, which
is the defect.
