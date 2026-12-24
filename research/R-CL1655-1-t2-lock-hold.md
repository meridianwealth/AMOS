# R-CL1655-1: should T2 release the venue account lock right after its send, instead of holding it through the fill wait?

Session A3, worktree wt-A3, 2026-12-24. F268 / CL-1655 (K00:venue, owner A3, **ruling: YES**, a
live-order kind). Hussain directed the four steps at the amos-assistant terminal on 2026-12-24.
His concern is the latency of an intraday bar order queued behind the daily sender's hold. Nothing
is built before he rules. R-CL1334-1 (O2', how long a sender WAITS for the lock) is its own ruling
and is not answered here. This note asks how long T2 HOLDS the lock.

**The row.** `scripts/t2_live_run.py` `_live_order` takes `account_lock.AccountLock(venue)` and
holds it across `_live_order_held`. That covers the quote, the cash check, the journal intent, the
send, and then `_await_fill`, up to `FILL_WAIT_S` 30 s polling every `FILL_POLL_S` 2 s, followed by
the FILL row and the `live_orders.jsonl` append. R-CL1334-1's run 3 measured a bar order arriving
behind a T2 hold lost 47.8% of the time (28,704 of 60,000), under ANY wait rule that does not send
it dead. A bar order lives 8 s (decision + `DEADLINE_SECONDS` 10 - `GRACE_SECONDS` 2), and T2
holds for up to 32 s.

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

**Measured on this tree (2026-12-24, code read at 80d56fa4).**

*Every entry point that takes a venue account lock:*

| entry point | holds across | file |
|---|---|---|
| `t2_live_run` (`_live_order`) | pre-send reads, intent, send, **fill wait (<= 32 s)**, fill rows | `scripts/t2_live_run.py` 719-747 |
| `t2_live_run.resolve` (`_resolve_queued`) | read-only status lookups of UNKNOWN orders, per venue | 653-670 |
| `t2_live_run.settle` (`_settle_queued`) | read-only re-reads of unsettled rows, then settlement rows | 1125-1140 |
| `loop_bars` send | the batch send, polled to its deadline + grace (<= 12 s) | `scripts/loop_bars.py` 560 |
| `loop_bars` reconcile | read-only lookups of ITS OWN client ids | 664 |
| CL-122 start-up (`account_lock` 5 s default) | a second live runner refused at start | `adaptive_apex/runtime/account_lock.py` |
| probes, `operator_flatten` | their own round trips (validate-only or by hand today) | `scripts/crypto_probe_run.py`, `postonly_probe_*.py`, `operator_flatten.py` |

Only `t2_live_run`'s order path holds the lock while it WAITS on the market. The others hold it
while they act or read.

*What the fill wait would need exclusivity for, checked one consumer at a time.* The fill wait is
read-only at the venue (`_await_fill` polls `get_order_status(order_id)`). The question is whether
a PEER, sending or reading in those 32 s, could misread the account because T2's order is in
flight.

1. **The pilot book (CL-1187, CL-1168).** Both senders refuse an entry by
   `runtime/pilot_book.refusal` over the ONE journal. An order is WORKING from its
   `SUBMIT_INTENT`, which T2 writes fsynced BEFORE the send, under the lock. So a peer reading the
   book during T2's wait already sees T2's order as working. **Needs no hold.** (Read: `pilot_book.py`
   lines 99-126, 141-155.)
2. **Journal writes.** Every append goes through `OrderEventLog`, which takes
   `governance/locked_append.pair_lock` and re-reads the tail sequence under it
   (`order_event_log.py` line 189). **Needs no hold.** `live_orders.jsonl` is written only by T2.
3. **The cash check at the send (CL-1501), the claim to TEST.** `runtime/account_cash.entry_refusals`
   reads, on Kraken, `BalanceEx` `balance - hold_trade` (`account_cash.py` lines 19-23, quoting
   Kraken: *"available balance = balance + credit - credit_used - hold_trade"*). If `hold_trade`
   carries the cash an open order reserves, a peer's check made during T2's wait sees T2's
   order. If it does not, the peer over-reads cash by T2's order until the fill lands. On IBKR
   the module says its figure is *"not net open orders; CL-1168's pilot book bounds those"*.
   **Not settled by the code.** It is the venue's own claim, with 0 live orders on our stores to
   test it (`data/tester/live_orders.jsonl` absent). Step 2 reads the venue's text, and the gate
   tests both readings.
4. **The bar loop's reconcile.** It looks up only its own marks' client ids
   (`loop_bars.py` 655-672), with no account-wide position compare. **Needs no hold.**
5. **The exit bound.** `account_cash.held_quantity` bounds an exit by the venue's holding. A T2
   BUY that fills during a peer's exit can only RAISE the holding. **Needs no hold.**
6. **A second T2 runner's settle or resolve.** A settle reads `live_orders.jsonl` rows, and T2's
   row is written after the wait. A resolve reads UNKNOWN orders, and T2's acknowledged order is
   not unknown. **Needs no hold.**

**The decisive fact for item 3:** whatever a peer can misread DURING T2's wait, it can misread just
as well AFTER the wait ends unfilled. An IBKR opening-auction order rests for hours after T2's 30 s
wait times out and the lock is released today. So the full hold protects at most the first 32 s
of an exposure that lasts until the fill. The guard that covers the whole exposure is the pilot
book, plus `hold_trade` where the venue nets it.

**Population.** There have been 0 live T2 orders and 0 live bar orders, so contention has never
happened and no hold time has been measured. No send latency is on the stores either:
`data/tester/probe_runs.jsonl` records validate-only outcomes without timings. The Kraken adapter's
REST timeout is `timeout_s` 10.0 (`live_kraken_adapter.py` line 79), so one send holds at most
about 10 s if the venue stalls.

**The options, each broken alone:**
* **K0: keep the full hold (today).** It costs 47.8% of the bar orders that arrive behind a T2
  order (R-CL1334-1 run 3). What it protects, by items 1 to 6: at most item 3's first 32 s, which
  stays exposed after the wait in any case.
* **K1: release right after the send's answer.** The lock is released once SUBMIT_ACK,
  SUBMIT_REFUSED or SUBMIT_UNKNOWN is journaled. The fill wait, the FILL row and the
  `live_orders.jsonl` append run unlocked, under their own locks (item 2). Breaks only if item 3
  fails, that is, if a venue's cash read does not net T2's open order. Then a peer entry sized in
  those seconds could overdraw. That exposure exists under K0 too once the wait ends. The hold
  shrinks to the pre-send reads plus one send (bounded by the 10 s timeout; typically seconds,
  NOT MEASURED).
* **K2: K1, then re-take the lock briefly to write the fill rows.** It adds a second acquire, which
  can be refused, for writes that already carry their own lock. A refused re-take would leave a
  known fill unwritten. Broken: it adds a failure point to protect nothing.
* **K3: keep the hold, shorten `FILL_WAIT_S` (e.g. to 8 s).** It moves CL-276's figure, and still
  blocks a bar order for up to 10 s, longer than its 8 s life. More fills fall to the next
  cycle's settle (a day later on daily strategies). Broken: it trades fill records for a smaller
  loss and does not remove it.
* **K4: drop the in-run fill wait; settle reads the fill next cycle.** The hold matches K1's. But
  `exchange_rate_wire.live_costs` and the twin-vs-live comparison lose the same-run fill for
  every order, a day's lag on every cost reading. Broken: it costs CL-276's purpose for nothing
  that K1 does not already give.

**What step 1 leaves standing:** K1, with K0 as the default. Still owed:
* (step 2) whether Kraken's `hold_trade` nets the cash an open order reserves, from the venue's
  full text, and a source on lock-scope practice (hold a lock across I/O waits or not);
* (step 4) the bar-behind-T2 loss under K1 against K0, and a world where the cash read does NOT
  net open orders, to measure what K0's hold buys there.
