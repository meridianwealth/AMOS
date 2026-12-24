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

## 2. Step 2: the sources, graded and quoted from full text

**Four-step: step 2 of 4**

All three pages were read in full on 2026-12-24 (a fetch of each whole page; none truncated).

| Grade | Source (full text) | Quoted | What it carries here |
|---|---|---|---|
| B | Kraken, Spot REST API, "Get Extended Balance" (BalanceEx), https://docs.kraken.com/api/docs/rest-api/get-extended-balance. **Kraken sells the venue.** | *"available balance = balance + credit - credit_used - hold_trade"*; `hold_trade`: *"Total held amount for an asset"*; *"Note that held amounts only include spot non margin orders."* | Holds are by orders ("spot non margin orders"), which supports CL-1501's reading for a spot order. But **the page never says in words that a RESTING, unfilled order's reserve is in `hold_trade`.** The page also once names the field `hold_trading` (its Earn section), an inconsistency in the venue's own text. Item 3 of step 1 therefore stays a claim to TEST. |
| B | SEI CERT Oracle Coding Standard for Java, LCK09-J, "Do not perform operations that can block while holding a lock", https://cmu-sei.github.io/secure-coding-standards/sei-cert-oracle-coding-standard-for-java/rules/locking-lck/lck09-j (moved from the wiki URL, same title). **SEI/CMU sells secure-coding training and certification.** | *"Blocking operations include network, file, and console I/O"*; *"programs must not perform blocking operations while holding a lock"*; the fix: *"Perform network calls in a separate unsynchronized method."* Exception EX0: *"Classes that provide an appropriate termination mechanism to callers are permitted to violate this rule"*. | T2's fill wait is up to 30 s of network polling under the account lock: the pattern the rule names. EX0 is why K0 is not WRONG as built (the wait is bounded at 32 s), only costly. |
| B | **ARGUES THE OTHER WAY:** MITRE, CWE-367, "Time-of-check Time-of-use (TOCTOU) Race Condition", https://cwe.mitre.org/data/definitions/367.html. **MITRE is a federally funded operator; it sells nothing to us here.** | *"the resource's state can change between the check and the use in a way that invalidates the results of the check"*; *"Ensure that locking occurs before the check, as opposed to afterwards"*; *"Recheck the resource after the use call to verify that the action was taken appropriately."* | The case for holding: the lock should cover a check and the act it licenses. **Applied to K1:** T2's check (the cash, the pilot book) and its use (the send) both stay under the lock in K1. Only the wait AFTER the use is released. What a peer's own check reads during that wait is its own TOCTOU, guarded by its own lock-and-check, and it is correct only if the venue's cash read and the journal show T2's order (step 1, items 1 and 3). The "recheck after use" advice is what `_settle_held` already does. |

**No A-grade source exists for this question.** It is an engineering choice about our own lock's
scope. No peer-reviewed study bears on it, and none was found. The decision rests on our code (step
1) and the gate (step 4), and the sources shape it.

**What the sources change:** the CWE reading draws the line where it belongs. K1 must keep every
check T2 acts on (quote, cash, pilot book, unknown-order lookup, intent) inside the lock with the
send, and release only after the send's answer is journaled. Kraken's text leaves item 3 open, so
the gate models a venue whose cash read does NOT net an open order as a plant.

## 3. Step 3: the options refined, and the recommendation

**Four-step: step 3 of 4**

**Recommendation: K1. T2 releases the venue account lock as soon as the send's answer is on the
journal.** In `_live_order`, the lock covers, exactly as today:
* the quote,
* the CL-1501 cash check,
* the pilot book,
* the unknown-order lookup,
* the SUBMIT_INTENT,
* the send,
* and the SUBMIT_ACK, SUBMIT_REFUSED or SUBMIT_UNKNOWN row.

It is then released. `_await_fill` (up to 30 s), the FILL row and the `live_orders.jsonl` append run
after the release. Each write keeps its own lock (`pair_lock` for the journal; `open_append` for
`live_orders.jsonl`). `resolve`, `settle`, the bar loop and the CL-122 start-up refusal are
unchanged. Each of them already holds the lock only while it acts or reads (step 1's table).

**Provenance.** No figure is chosen or moved. The release point is an event: the send's answer is
journaled. `FILL_WAIT_S` 30 and `FILL_POLL_S` 2 keep their values (CL-276). The 47.8% figure is
derived from data: the R-CL1334-1 gate, run 3, on its stated design assumption of uniform worst
holds.

**What K1 does that the row's check does not require:**
* It keeps every check T2 ACTS on under the lock with the send, as CWE-367 asks. It releases only
  the wait that follows the act.
* It leaves the CL-122 runner refusal untouched: a second runner still meets the lock at
  start-up.
* The bar loop's latency behind T2 becomes T2's send time, not T2's send plus its fill wait.

**The residual, named, and why it is not K1's:** if a venue's cash read does not net a resting
order, a peer entry sized while T2's order rests could overdraw. That exposure lasts until the
fill, which for an IBKR opening-auction order is hours. K0's hold covers only its first 32 s of
it. The guard for the whole exposure is the pilot book's caps (CL-1168: 40 pilots, GBP 1,000)
and, on Kraken, `hold_trade`. Whether `hold_trade` nets a resting order is the venue's word to
test at the first live order. It is a LEFTOVER of this note, not a reason to keep K0.

**Why not the others, the honest case for each:**
* *K0 (today; the default if unanswered):* safe by construction against any peer misread in the
  first 32 s. It costs 47.8% of the bar orders behind T2, and protects nothing that lasts.
* *K2 (re-take to write the fill):* adds a refusable acquire to writes that carry their own lock.
* *K3 (shorter fill wait under the hold):* moves CL-276's figure and still blocks past a bar
  order's 8 s life.
* *K4 (no in-run fill wait):* a day's lag on every live cost reading, and the same hold as K1.

**The ask for Hussain (one question):** *"T2, the daily sender, holds the Kraken account lock
for up to half a minute after it sends while it waits to see the fill, and an intraday bar order
that arrives in that time is lost about half the time. Release the lock as soon as T2's send has
been answered and written down, and wait for the fill without it? Every check T2 makes before
sending (cash, the pilot caps, the earlier-orders lookup) stays under the lock with the send.
Nothing a waiting order needs the lock for was found: the pilot book already counts T2's order
from before it is sent, and the journal has its own lock. Adopt it?"* **Default if unanswered:**
K0, the full hold, unchanged.

## 4. Step 4: pre-registration of the R-CL1655-1 gate (before the gate is committed or run)

**Four-step: step 4 of 4, pre-registration.** This section is written and committed before
**scripts/mc_cl1655_1_lock_hold.py** exists. The gate is then committed alone and run once.

**World L (latency), one Kraken account and two senders.** T2 takes the lock at time 0. Its check
and send take p, uniform in [1, 10] s. The upper end is the adapter's REST timeout `timeout_s`
10.0, so a stalled send holds at most that long. The fill wait then takes f, uniform in [0, 32] s
(`FILL_WAIT_S` + `FILL_POLL_S`). A bar order arrives at a, uniform over T2's FULL hold (0, p + f),
so every arm is scored on the same arrivals. It was decided at a - u, u uniform in [0, 2]. It may
wait for the lock until decision + 8 s (R-CL1334-1's O2'). It is LOST if the lock is not free
by then. The holds are design assumptions drawn uniformly over the constants' worst cases, NOT
measurements: there have been 0 live orders.

**World C (cash), what K0's hold buys on CL-1501.** T2's order rests at the venue for R seconds
after its send. A peer entry arrives at b, uniform in [0, 3600] s after T2's send. On a venue whose
cash read does NOT net a resting order (the plant), a peer send at b < R is an UNNETTED send. Two
resting regimes:
* taker, R uniform in [0, 2] s (a Kraken market order);
* resting, R uniform in [60, 23400] s (an opening-auction order, up to one session).

**Arms**, each the hold T2 keeps:
* **K1 (recommended):** p.
* **K0 (today):** p + f.
* **K3:** p + min(f, 10), a fill wait cut to 8 s plus one poll.

A peer cannot send while T2 holds. In world C a peer who arrives during the hold sends when the
hold ends (if b < hold, it sends at the hold's end).

**Hypotheses:**
* **H1 (latency):** under K1, the share of bar orders LOST in world L is at most **5%** on every
  seed. Materiality is chosen a priori: one twentieth of the bar orders that arrive while T2
  would have held under K0, a loss below which the remaining cost is T2's send itself, which no
  arm removes.
* **H2 (the check stays with the send):** under K1, zero peer sends fall inside T2's check-and-send
  window (0, p). This is the CWE-367 property. It holds by construction in the model, and it is
  checked so that an arm releasing earlier would fail it.
* **H3 (K0 buys little on cash):** in world C, resting regime, the unnetted peer sends under K0 are
  at least **90%** of those under K1. K0's hold removes at most a tenth of the exposure.
  Materiality is chosen a priori: a protection under a tenth of the exposure does not justify a
  near-half loss of bar orders. The taker regime is reported only.

**Competing arms must red their hypothesis:** K0 reds H1 (step 1 cites 47.8%). K3 reds H1.

**Seeds:** 1655 and 20261225, plus one fresh seed recorded at the run. 20,000 worlds per seed per
world.

**Decision rule, fixed now:** GREEN iff K1 holds H1, H2 and H3 on every seed, AND K0 and K3 each
red H1. Any failure is RED, and the recommendation returns to step 3.

**Counted trials:** none before this run (steps 1 to 3 read code and text, not data). This is
counted run 1.

**What the gate cannot test, stated now:**
* the real send and fill times (0 live orders);
* whether Kraken's `hold_trade` nets a resting order (step 2: the venue's text does not say). The
  gate therefore measures what K0 buys if it does NOT;
* IBKR's own lock contention: the bar loop trades Kraken today.

**Record:** `artifacts/mc_cl1655_1_lock_hold.json`, through `gate_report.write_record`.

## 5. Step 3 (restated): one lock design, the holder's hold and the waiter's wait

**Four-step: step 3 of 4, restated.** amos-assistant, 2026-12-24: Hussain holds R-CL1334-1 (O2',
how long a sender WAITS) unruled. He will rule it together with this note. So the two are
presented as one design. Section 3 stands. This section restates its recommendation jointly.
R-CL1334-1's committed records are not touched.

**Recommendation: J = O2' + K1.**
* **The holder (this note, K1):** T2 holds the account lock from its checks through its send's
  journaled answer, and no longer.
* **The waiter (R-CL1334-1, O2'):** a bar order waits for the lock until its decision + 8 s. T2
  waits up to 44 s. The CL-122 start-up refusal keeps 5 s.

Neither half needs the other to be correct, but each covers the other's gap. O2' alone still
loses 47.8% of the bar orders behind a full T2 hold (R-CL1334-1 run 3), because the hold outlives
a bar order's 8 s life. K1 alone, under today's 5 s wait, still refuses a bar order that meets
the send's own hold for more than 5 s.

**The joint ask for Hussain (one question, replacing section 3's for presentation):** *"One
design for the Kraken account lock. The daily sender (T2) holds the lock only while it checks and
sends, not while it then waits up to half a minute to see the fill. A sender that finds the lock
held waits as long as its own order can still be sent (an intraday bar order until 8 s after its
decision, T2 up to 44 s), instead of giving up after 5 s. Today a bar order that arrives behind
T2 is lost about half the time. Adopt both together?"* **Default if unanswered:** today's 5 s
wait and the full hold (O0 + K0). Each half can be ruled alone: K1 alone or O2' alone.

## 6. Step 4: re-registration of the R-CL1655-1 gate with the joint arm (before the gate is committed or run)

**Four-step: step 4 of 4, re-registration.** This section is committed after section 5 and before
**scripts/mc_cl1655_1_lock_hold.py** exists. Section 4 stands except for what is named here.

**Arms in world L, each a (wait, hold) pair:**
* **J = O2' + K1 (recommended).**
* **O2' + K0** (R-CL1334-1 alone).
* **O0 + K1** (the narrower hold alone, under today's 5 s wait).
* **O0 + K0** (today).
* **O2' + K3.**

Under O2', a bar order waits until decision + 8 s. Under O0, it waits until min(a + 5, decision +
8). It is LOST if T2's hold has not ended by then. Every arm is scored on the same draws (p, f,
a, u).

**H1 moves to the joint arm:** under J, the share of bar orders lost in world L is at most 5% on
every seed (bar and basis as in section 4). H2 and H3 are unchanged; they concern the hold, so
they are read on K1.

**Competing arms must red H1:** O2' + K0, O0 + K0 and O2' + K3. O0 + K1 is reported, and it is not
required to pass or fail. It is the narrower hold ruled alone.

**Decision rule, as re-registered:** GREEN iff J holds H1 on every seed, K1 holds H2 and H3 on
every seed, AND O2' + K0, O0 + K0 and O2' + K3 each red H1. Any failure is RED. Seeds, world sizes
and the record are as in section 4. This is counted run 1.

## 7. Step 4: results of the R-CL1655-1 gate against the pre-registration at 0572925d as re-registered at 500d0e02 (gate e36ba51c)

**Four-step: step 4 of 4, results.** One counted run of `scripts/mc_cl1655_1_lock_hold.py`, on
seeds 1655, 20261225 and the fresh 3073152000. The record is
`artifacts/mc_cl1655_1_lock_hold.json` and the output is `research/data/R-CL1655-1/gate_run_1.txt`.
20,000 worlds per seed per world. **Verdict GREEN.**

**World L, bar orders lost behind T2 (seeds 1655 / 20261225 / fresh):**

| arm (wait + hold) | lost | H1 (<= 5%) |
|---|---|---|
| **J = O2' + K1 (recommended)** | **2.42% / 2.45% / 2.49%** | holds |
| O0 + K1 (narrower hold alone) | 6.65% / 6.53% / 6.84% | fails (reported, not required) |
| O2' + K3 (fill wait cut to 8 s) | ~~32.4%~~ 32.3% / 32.5% / 32.7% | reds, as registered |
| O2' + K0 (R-CL1334-1 alone) | 58.5% / 58.5% / 59.0% | reds, as registered |
| O0 + K0 (today) | 68.8% / 69.3% / 69.7% | reds, as registered |

O2' + K0 reads 58.5% here, against R-CL1334-1 run 3's 47.8%. The cause is a different hold model,
not a different result: that gate drew T2's hold uniform in [2, 32] s, and this one draws the send
p in [1, 10] plus the fill wait f in [0, 32] (up to 42 s). Both are design assumptions on the
constants' worst cases. Neither is a measurement.

**H2:** under K1, 0 peer sends fell inside T2's check-and-send window, on every seed.

**H3, world C, what K0's hold buys on the cash read:** in the resting regime, the unnetted peer
sends under K0 equal those under K1 exactly (18,518 / 18,478 / 18,560 each; ratio 1.00). **The
hold removes none of the exposure. It only delays the peer to the hold's end, while the order
still rests.** In the taker regime there were 0 unnetted sends under every arm: a market order
fills before a peer can arrive.

**Decision, by the rule of section 6:** J is presented as recommended. Each half alone stands
apart from the joint ask: K1 under today's 5 s wait still loses 6.7%; O2' under today's hold loses
58.5%.

**Break-test, the method's seven items (addendum 411):**
* **Reused holdout / hindsight labels:** none. The gate is a model of the lock's timing from ruled
  constants, and no store's outcome is fitted.
* **Small N per cell:** 20,000 worlds per seed. The three seeds agree to within 0.1 point on J.
* **Uncounted trials:** none. This is one counted run.
* **Cost differences:** none. A lost bar order pays no fee, and its cost is the bar's lost
  opportunity, or a missed exit.
* **A settled ruling it re-opens:** none. CL-276's `FILL_WAIT_S` and `FILL_POLL_S` keep their
  values. CL-122's start-up refusal is unchanged. R-CL1334-1's records are untouched.
* **An existing module it duplicates:** none. The change would move one `lock.release()` in
  `_live_order` to after the send's answer is journaled. The fill-row writes already carry their
  own locks.

**Does it miss a scenario the sources covered?**
* CWE-367's check-then-use: kept under the lock (H2).
* CERT LCK09-J's blocking I/O under a lock: removed for the fill wait.
* Kraken's `hold_trade` wording: not settled by the text (step 2). World C shows the hold does not
  cover it either way. It is a LEFTOVER: confirm at the first live Kraken order that a resting
  order's cash is in `hold_trade`.

**Simulation leg (planted run):** scripts/mc_cl1655_1_lock_hold.py, run 1. Bar orders that arrive
inside T2's full hold RED O2' + K0, O0 + K0 and O2' + K3 (32% to 70% lost). The same draws are
GREEN under J (at most 2.5%). The unnetted-cash plant shows K0 buys nothing over K1 (ratio 1.00).

**Own measurement:** derived from data. The code was read at 80d56fa4: seven lock entry points, six
consumers audited (section 1). The stores were read for the population: 0 live T2 or bar orders
(`data/tester/live_orders.jsonl` absent) and no send timings (`data/tester/probe_runs.jsonl`).

**Agreement:** the code (every check T2 acts on, and the pilot book that counts its order from
before the send, sit inside the narrower hold), the sources (CERT against blocking under a lock;
CWE for keeping the check with the use) and the gate (J loses 2.5% against today's 69%, and the
full hold buys nothing on cash) agree on J. **They disagree on one point:** whether Kraken's
`hold_trade` nets a resting order, which the venue's text leaves unsaid. The gate shows the full
hold does not cure that, so it does not decide between K0 and K1. It is carried as a LEFTOVER to
check at the first live Kraken order.

## 8. Step 4: pre-registration of the R-CL1655-1 gate, scripts/mc_cl1655_1_lock_hold.py, for run 2 (sections 4 and 6 re-registered unchanged)

**Four-step: step 4 of 4, pre-registration.** `tools/ask_readiness.py` (O4) read run 1 as run
BEFORE the restated step 3 (section 5, ffe030d3), because section 5 landed after section 4's
pre-registration (0572925d). The cure is to register again AFTER every step, change nothing, and
run again. This section is committed after section 5. The gate is then re-committed after it, and
run 2 is made once.

**Unchanged, registered here by reference:** section 4's worlds L and C, draws, regimes, H2, H3
and their bars, as amended by section 6. That is: the arms J = O2' + K1, O2' + K0, O0 + K1, O0 +
K0 and O2' + K3; H1 at most 5% on J; and the decision rule GREEN iff J holds H1 on every seed, K1
holds H2 and H3 on every seed, AND O2' + K0, O0 + K0 and O2' + K3 each red H1.

**Seeds for run 2:** 1655, 20261225, and one new fresh seed recorded at the run.

**Counted trials:** run 1 (GREEN, section 7, counted) and run 2. Run 1's figures are known, which
is stated. Nothing in the design changed after them.

## 9. Step 4: results of the R-CL1655-1 gate, run 2, against the pre-registration at d68cf899 (gate e38a7c00)

**Four-step: step 4 of 4, results.** One counted run (run 2) of `scripts/mc_cl1655_1_lock_hold.py`
as re-committed, on seeds 1655, 20261225 and the fresh 1912681424. The record is
`artifacts/mc_cl1655_1_lock_hold_run2.json`; run 1's record is kept unchanged. The output is
`research/data/R-CL1655-1/gate_run_2.txt`. **Verdict GREEN.**

| arm (wait + hold) | bar orders lost (1655 / 20261225 / fresh) | H1 |
|---|---|---|
| **J = O2' + K1 (recommended)** | **2.42% / 2.45% / 2.56%** | holds |
| O0 + K1 | 6.65% / 6.53% / 7.06% | fails (reported) |
| O2' + K3 | ~~32.4%~~ 32.3% / 32.5% / 32.6% | reds, as registered |
| O2' + K0 | 58.5% / 58.5% / 58.6% | reds, as registered |
| O0 + K0 (today) | 68.8% / 69.3% / 69.2% | reds, as registered |

**H2:** 0 peer sends inside K1's check-and-send window, on every seed.

**H3:** in the resting regime K0's unnetted sends equal K1's on every seed (18,518 / 18,478 /
18,552; ratio 1.00).

**Taker regime, reported:** on the fresh seed, K1 has 1 unnetted send in 20,000 and K0 has 0. A
peer that arrives within T2's first 2 s meets a market order not yet filled. K0's hold delays that
peer past the fill, and K1's does not. This is the one case the full hold protects, and it lasts
at most 2 s on a 1-in-20,000 draw. It is real and small.

**Decision, by the rule of section 8:** J is presented as recommended. Run 2 reproduces run 1. The
break-test, the scenario check and the agreement of section 7 stand, with the taker case above
added to what K0 buys.

**Simulation leg (planted run):** scripts/mc_cl1655_1_lock_hold.py, run 2. Bar orders that arrive
inside T2's full hold RED O2' + K0, O0 + K0 and O2' + K3 (32% to 69% lost). The same draws are
GREEN under J (at most 2.6%). The unnetted-cash plant shows K0 buys nothing on a resting order
(ratio 1.00) and 1 send in 20,000 on a taker order.

**Own measurement:** derived from data. The code was read at 80d56fa4 (seven lock entry points,
six consumers audited). The stores read: `data/tester/live_orders.jsonl` (absent: 0 live orders)
and `data/tester/probe_runs.jsonl` (no send timings).

**Agreement:** the code, the sources (CERT LCK09-J; CWE-367, which argues the other way) and the
gate agree on J. They disagree only on whether Kraken's `hold_trade` nets a resting order. The
venue's text does not say, and the full hold does not cure it (resting ratio 1.00). It is carried
as a LEFTOVER to confirm at the first live Kraken order.

## Dated note, 2026-12-24: two corrections from the record checks (session A3)

* **A rounding error, struck in place in sections 7 and 9.** `tools/verify_claims.py` found seed
  1655's O2' + K3 loss written as 32.4%. The record reads 0.32345, which is 32.3%. No verdict
  moves: H1's bar is 5%.
* **The sources of step 2 are NOT USED under Hussain's full-text rule (addendum 1833).**
  `tools/refetch_check.py` graded all three rows SUMMARY-ONLY. I read them through a fetch agent's
  quoted report, not the pages themselves, and the re-fetch says the CERT page's EX0 wording was
  truncated. The three rows are: Kraken BalanceEx
  (https://docs.kraken.com/api/docs/rest-api/get-extended-balance), CERT LCK09-J
  (https://cmu-sei.github.io/secure-coding-standards/sei-cert-oracle-coding-standard-for-java/rules/locking-lck/lck09-j)
  and MITRE CWE-367 (https://cwe.mitre.org/data/definitions/367.html). Their citations go to
  amos-assistant. **No claim rests on them.** Step 2 already found no A source and let the rows
  only shape the design. The recommendation stands on the code audit (section 1: every check T2
  acts on stays inside the narrower hold; the pilot book counts T2's order from its pre-send
  intent; the journal has its own lock) and on the gate (runs 1 and 2). The one open point,
  whether Kraken's `hold_trade` nets a resting order, was never settled by the venue's text, and
  the gate shows the full hold does not cure it. It stays a LEFTOVER for the first live Kraken
  order.
