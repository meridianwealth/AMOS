# R-CL1497 — the bar loop's pending marks are reconciled across runs (F268 / CL-1497)

Session A3, worktree wt-A3, 2026-12-21. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). CL-1497 was logged through the door by A3 on 2026-12-21,
reading the batch-2 build 392e9afe; `Needs a ruling: no`, owner eng. Researched at HEAD
f0649d10. Companion notes: `research/R-F268-bar-order-lifecycle.md` (batch 1) and
`research/R-F268-bar-loop-position.md` (batch 2).

## 1. Route (R4)

**The claim, with its file and quote.** `scripts/loop_bars.py` `_pending_on_record` (392e9afe):
*"A mark whose client id has no SUBMIT_INTENT was never sent ... one the venue REFUSED or that
was proven ABSENT is dropped; every other mark stays"*. Nothing else in the bar loop touches a
mark across runs: `grep find_order_by_client_id\|t2_unknown_orders scripts/loop_bars.py` is
empty. `adaptive_apex/runtime/t2_unknown_orders.py` `resolve_one` builds its journal keys with
`sender=SENDER` (`"t2_live_run"`) and `resolve_all` calls `pending(rows, ...)` with T2's default
sender, so the one cross-run resolver in the estate cannot be pointed at the bar loop's intents
as written.

**The step that answered: step 2 (the failing thing's own docstring) and step 4 (who consumes
the mark).** Batch 1's own pre-mortem (`R-F268-bar-order-lifecycle.md` §5) named it: *"Orders now
staying UNKNOWN for good in the bar loop (no cross-run counter yet) ... the LOOKUP rows carry the
run id so the restart reconcile (CL-1249, same cluster) can count runs as T2 does."* Batch 2
built the mark and the hold, not the counter. The consumer of the mark is `order_step`, which
HOLDS every later order of a strategy with a mark. Clause (c) does not arise (no declared gap
places a value).

## 2. Differential

* **G1 — the hold is right and only an ALERT is missing.** Would leave a filled order out of
  `live_qty` after a crash (the journal shows FILLED and nothing books it) and an absent order
  holding its strategy for good. An alert names the problem and fixes neither. Rejected as the
  whole gap.
* **G2 — the bar loop has no cross-run reconcile of its own marks.** The estate owns the
  verdict (`submit_resolution.resolve`), the cross-run count (`t2_unknown_orders`, a LOOKUP row
  per run, CL-536) and the record (`order_event_log`). The bar loop uses the record to drop
  marks, never the resolver, and never books what the record says ended. Explains the
  permanent hold and the unbooked fill. **Chosen.**
* **G3 — the mark itself is wrong (batch 2 should not hold).** Without the hold a restart
  re-fires a sent bar (CL-1249, ARCH-06 §30: *"An order in flight at restart is marked UNKNOWN
  and reconciled before any further order is sent"*). §30 asks for the reconcile, not for
  dropping the hold. Rejected.

## 3. Gap (R3)

**Missing:** a reconcile of each pending mark at the start of a live pass that asks the venue
when the journal cannot answer, and books what ended. **Today:** a mark is dropped only on
never-sent, REFUSED or RESOLVED_ABSENT, so an order unanswered at its deadline, or a fill landed
before a crash, keeps its strategy HELD with no lookup, no booking and no alert.

**What the mechanism does that the check does not require:** an order the journal shows ended
before a crash is booked without asking anyone (a crash after the fill loses nothing); an ACKed
order is read back by its venue order id rather than by client id, so a venue whose client-id
lookup is weak (IBKR's session list, `LookupUndecidable`) still settles it; every answer is
journaled with the bar loop's own sender, so T2's `pending` never reads a bar-loop intent and a
later reader sees which sender asked.

## 4. Classification

Delegation interval: this decides when a held mark is released and books a venue's fill into
the live position; it sends no order, and every release rests on an answer CL-536's resolver or
the venue gives. No money, universe, compliance, §51/§46.3 or append-only change. **New numbers
in a decision path: none.** `ABSENT_CONFIRMATIONS`, `GRACE_SECONDS` and the deadline are
`submit_resolution`'s; the run id per pass is the resolver's own *"separate ticks"*. **Not
parked.** The bar loop has never sent a live order (§8).

## 5. Pre-mortem

"Assume this failed in a month — why?"
* An order adopted as OPEN at the venue and never polled again: the mark stays SENT and the
  next pass reads it by venue order id (the ADOPTED row carries it), so each pass asks once.
* A venue answering `never_existed` to a status read on an ACKed order: kept SENT (held), not
  released. Conservative; the cost is a held strategy, the same as today, with the reason on
  record. Not routed to client-id resolution, because the intent is answered (ACK) and CL-536's
  resolver reads only unanswered intents.
* Absence by deadline never available here: the journal's SUBMIT_INTENT carries no deadline,
  so ABSENT comes only from three empty lookups in three passes. Slower, never faster.
* The account lock held by T2 at every pass: that venue's marks are not asked; they stay.

## 6. Research, graded

Carried from `research/R-CL536-t2-unknown-order.md` §2, the same question (when is an unknown
order absent, and is a resend ever safe), not re-read today:

| Grade | Source | What it carries here |
|---|---|---|
| A | Mohan, Lindsay & Obermarck 1986, *ACM TODS* 11(4) (presumed abort) | "no record" means abort only under the protocol's own conditions |
| A | Gray & Lamport 2006, *ACM TODS* 31(1) | blocking while the coordinator's answer is unknown is the price of safety; recovery re-asks |
| A | Kraken API, AddOrder `deadline`, Open/ClosedOrders `cl_ord_id` (as quoted in R-CL536) | a client id lookup is the venue's own route to an order whose answer was lost |
| B | ARGUES THE OTHER WAY: Stripe idempotent requests (Stripe sells payments) | retry with the same key; refuted in R-CL536 (Kraken does not deduplicate a closed order), so the reconcile never resends |
| B | NautilusTrader issue #4215 (sells a trading platform and support) | a resend fired although acceptance had arrived: resolution never resends |

No new external claim is leaned on: the build routes to CL-536's resolver, whose research is on
record.

## 7. Reconciliation

* **Code** (what runs): T2 re-asks its unanswered intents once per run (`t2_unknown_orders`);
  the live bot keeps its own in memory; the bar loop, after batch 2, holds and never re-asks.
* **Vault** (what was ruled): ARCH-06 §30, *"marked UNKNOWN and reconciled before any further
  order is sent"*; CL-536's resolver and its confirmation count.
* **Research**: blocking is correct while the answer is unknown; recovery must re-ask, never
  resend. All three agree; the bar loop's code is the one that disagrees (an unbuilt intent:
  batch 2 built the hold, the reconcile was named in its pre-mortem and not built).

## 8. Own measurement

Measured on the live root `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, 2026-12-21 (as in
batch 1 §8): `data/live/order_events.jsonl` does not exist and `data/loop_state/bar_ticks.jsonl`
holds heartbeats only. No bar-loop mark exists to reconcile; the stakes are the first `--live`
order whose answer is lost.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1497_bar_pending_reconcile.py — a real
`OrderEventLog` on a tmp path, fake venues answering by client id and by venue order id, and no
wall clock (S8). Plants (RED on HEAD f0649d10, `research/data/R-CL1497/plants_on_head_f0649d10.txt`):
an unanswered mark is asked by client id in a later pass with this pass's run id and the bar
loop's sender; three empty lookups in three passes prove absence and drop the mark; an adopted
filled order is booked and recorded ended; a fill on record before a crash is booked with no
venue; an ACKed order is read by venue order id and an unfilled end frees it; a filled exit
sells down the held quantity; the resolver writes the caller's sender; a live pass reconciles
and saves before anything is sent. Twins: a failed lookup keeps the mark through four passes;
an open ACKed order keeps the mark; T2's resolver is unchanged and never reads a bar-loop
intent (GREEN on HEAD too); never-sent, refused and absent marks drop without asking. No
figure, threshold or policy moves, so no `scripts/mc_` gate is owed.

## 10. Break-test (drill step 14)

reused holdout, hindsight labels, small N per cell, uncounted trials — none: no fitted figure,
a routing rule judged per answer shape; cost differences — none, nothing sized or sent; **a
settled ruling it re-opens** — none: CL-536's resolver and count are used as written, CL-521's
IOC untouched, nothing resends; **an existing module it duplicates** — none: it REUSES
`t2_unknown_orders.resolve_one`, adding only a `sender` parameter (T2's default unchanged,
pinned by a twin).

**Agreement:** code (T2 already re-asks per run), vault (ARCH-06 §30, CL-536) and research
(block, then re-ask, never resend) agree on the gap and the fix; they disagree only with the
bar loop's code after batch 2, which is the defect.
