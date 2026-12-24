# R-CL1334-1: how long should an order sender wait for the venue account lock a peer sender holds?

Session A3, worktree wt-A3, 2026-12-24. F268 / CL-1334 (owner eng). The fix sets a timing figure
on the live order path (FIX_DRILL step 6), so it goes READY by the four steps. A provisional
build is allowed (dispatch rule), and an ask follows.

**The row.** `adaptive_apex/runtime/account_lock.py`: `ACQUIRE_TIMEOUT_S = 5.0`, chosen for
*"a runner restarted straight after a crash is not refused by its own predecessor's lag"* (its
docstring: force-kill release measured at max 0.380 s, 40 trials). The lock was built for CL-122
(*"Nothing stopped two live runners trading one account"*). Since then the order senders use it as
a **per-order mutex**: `scripts/t2_live_run.py` `_live_order` holds it across the send and
`_await_fill` (up to `FILL_WAIT_S` = 30 s, polling every `FILL_POLL_S` = 2 s), and
`scripts/loop_bars.py` `send` holds it across `bar_orders.send_all_then_poll` (Kraken
`DEADLINE_SECONDS` = 10 s plus `submit_resolution.GRACE_SECONDS` = 2 s). A sender that arrives
while the other holds it waits 5 s and is REFUSED with `AccountLockHeld`.

**Already closed, named:** the row's phantom-position half. CL-1188 (`loop_bars._book`) books
nothing for a REFUSED intent (routed 2026-12-23, progress step 6).

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

**Measured on this tree (2026-12-24, read from the code at 2063f3fb):**

| sender (holder) | lock held across | worst hold | entry points that take the same lock |
|---|---|---|---|
| T2 `_live_order` | send + `_await_fill` | ~32 s (`FILL_WAIT_S` 30 + one `FILL_POLL_S` 2) | `t2_live_run`, `.resolve`, `.settle` |
| bar loop `send` | send + poll to the latest deadline + grace | ~12 s (10 + 2) per batch | `loop_bars` send and reconcile |
| weekly probe | its round trip | (validate-only today) | `crypto_probe_run` |

**What happens on contention today:**
* **T2:** `{"state": "REFUSED", "why": "venue account ... is held by another live runner"}`. T2
  runs once per tester cycle (`scripts/loop_tester.py` station `t2_live_run.py`), so the order is
  lost to the next cycle's decision, a day later on daily strategies.
* **Bar loop:** every intent of the venue batch is REFUSED. The bar's opportunity is lost: the
  next bar re-decides, and an EXIT the bar called for is not sent on this bar.

**Population today:** 0 live T2 orders (`data/tester/live_orders.jsonl` absent, R-CL1331 §8), and
no live bar-loop order. So contention has never happened, and its rate cannot be read from a
store. **Derived from the schedules instead:** a bar-loop batch (every bar close, ~12 s) and a T2
cycle (once a day, ~32 s per order) overlap only if they fall in the same half-minute. That is
rare but certain over time on a shared venue (Kraken carries both).

**The options, each broken alone:**
* **O0: keep 5 s, refuse (today).** Broken on its purpose: 5 s was chosen for a crash-restart
  lag, not for waiting on a live peer's order. Against a peer that holds for 12 to 32 s, a 5 s
  wait refuses almost every collision. Each refusal costs an order: a lost entry, or a missed
  exit. A missed exit is the costly one.
* **O1: one longer timeout for every caller (e.g. 40 s, above T2's worst hold).** Broken: the
  bar loop's IOC carries a venue deadline of decision + 10 s (`bar_orders.DEADLINE_SECONDS`). A
  bar order that waits 40 s for the lock is sent past its own deadline, and Kraken refuses it.
  It also makes the CL-122 refusal (a second LIVE RUNNER, the lock's first purpose) slow to say
  so.
* **O2: each caller waits up to its OWN order's remaining life.** The bar loop waits until its
  intents' deadline minus the submit grace (it cannot send later). T2 waits up to the peer's
  worst hold (`FILL_WAIT_S` + `FILL_POLL_S` + the bar loop's `DEADLINE_SECONDS` +
  `GRACE_SECONDS`), built from constants already ruled, so no new figure is chosen. The CL-122
  start-up check keeps 5 s. Breaks only if a hold outlives its stated worst (a hung venue call),
  and the refusal still fires at the bound.
* **O3: refuse as today, but keep the intent and re-send next pass.** Broken for the bar loop:
  the intent's deadline has passed. For T2 it is a day late. And it adds a retry queue that
  neither sender has.
* **O4: split the lock: one runner lock (CL-122) and a short per-order mutex.** Same
  waiting question at the per-order mutex, so it reduces to O1 or O2 there. It adds a second lock
  file with its own crash semantics.

**What step 1 leaves standing:** O2 (each caller's wait bounded by its own order's life, from
ruled constants), with O0 as the default. Still owed: whether a waiting T2 send is still valid
after up to ~44 s (CL-1510's band re-reads the quote at the send, so a stale decision is refused
there), and how the bar loop's remaining life is read (decision time is on the intent).

## 2. Step 2: the sources, graded and quoted from full text

**Four-step: step 2 of 4**

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | Kraken, "Add Order" (`/private/AddOrder`), https://docs.kraken.com/api-reference/trading/add-order.md (Kraken sells the exchange service), **read in full** 2026-12-24 by this session (21,406 bytes, 585 lines, sha256 42a0c28be861) | `deadline`: *"RFC3339 timestamp (e.g. 2021-04-01T00:18:45Z) after which the matching engine should reject the new order request, in presence of latency or order queueing: min now() + 2 seconds, max now() + 60 seconds."* `timeinforce`: *"IOC (immediate-or-cancel) will immediately execute the amount possible and cancel any remaining balance rather than resting in the book."* | FOR O2's bar-loop bound: the bar loop stamps `deadline_epoch` = decision + `DEADLINE_SECONDS` (10 s) in `bar_orders.order_request` (line 167), and the venue requires it to be at least now + 2 s. So a bar order that waits past decision + 8 s for the lock is rejected by the venue whatever the lock does, and waiting longer than that buys nothing. **ARGUES THE OTHER WAY** on what the deadline is for: Kraken frames it as a guard against *"latency or order queueing"* at the send, allowing up to now + 60 s. It is not a statement that a decision is stale after 10 s. A sender could re-stamp the deadline after the wait, and freshness would then be the price band's job (CL-1510), not the lock's |

**Graded leg: one B source read in full.** No A source was sought on mutex wait policy:
the question is bounded by the two senders' own ruled constants and the venue's deadline rule,
not by a general result. The internal sources are the lock's own docstring (5 s chosen for
crash-restart lag, R-F28 measurement) and R-CL479's ruled IOC with a 10 s deadline (addendum
1065, cited in `scripts/loop_bars.py`'s docstring).

## 3. Step 3: the options refined, and the recommendation

**Four-step: step 3 of 4**

**Recommendation: O2', each sender waits for the lock up to the last moment its own order can
still be sent, from constants already ruled; the start-up refusal of a second live runner
(CL-122) is unchanged.**
* **Bar loop (`loop_bars.send`):** wait until min over the batch of (decision + `DEADLINE_SECONDS`
  - `submit_resolution.GRACE_SECONDS`), i.e. decision + 8 s. Kraken's floor (now + 2 s) equals
  `GRACE_SECONDS` (2 s, *"Kraken's own minimum deadline"* in its docstring), so the bound is the
  venue's own. If the lock is not taken by then, REFUSE as today (nothing booked, CL-1188). The
  deadline is NOT re-stamped: R-CL479 ruled the 10 s IOC, and re-stamping would re-open it.
* **T2 (`_live_order`):** wait up to the peer's worst hold, `FILL_WAIT_S` + `FILL_POLL_S` +
  `DEADLINE_SECONDS` + `GRACE_SECONDS` = 30 + 2 + 10 + 2 = 44 s. A T2 order is a market order
  decided on a daily bar. After the wait, CL-1510's band re-reads the quote at the send, and an
  order whose quote has moved more than 20% from its decision is refused there.
* **The reconcile and settle readers** (`loop_bars.reconcile`, `t2_live_run.settle` and
  `.resolve`) keep 5 s and skip on contention: they send nothing and are read again next pass.
* **`account_lock`:** gains a per-call `timeout`, already a constructor argument (no API change);
  `ACQUIRE_TIMEOUT_S` stays 5 s, the default, and its docstring gains the per-order use.

**Provenance of each figure.** No new number. 10 s (`DEADLINE_SECONDS`) is ruled under R-CL479
(addendum 1065). 2 s (`GRACE_SECONDS`) was chosen a priori as Kraken's own minimum deadline, and
is confirmed by the venue page above. 30 s and 2 s (`FILL_WAIT_S`, `FILL_POLL_S`) are T2's existing
constants. 5 s stays as chosen (crash-restart lag). The two waits are sums of these and are
derived, not chosen.

**What O2' does that the row's check does not require:** each sender's wait ends exactly when its
order stops being sendable. So no collision costs an order that could still have gone, and no
order is sent past its life. The CL-122 guard against a second live runner keeps its fast refusal.

**Why not the others:**
* *O0 (today, the default if unanswered):* safe, and today costs nothing (0 live orders). But
  every future collision drops an order, an exit included.
* *O1 (one long timeout):* sends a bar IOC past its venue deadline.
* *O3 (retry queue):* a bar intent's deadline has passed by the next pass, and it adds a queue.
* *O4 (split locks):* the same question at the new mutex, plus a second lock file.

**The settled rulings, named:** none re-opened. R-CL479's 10 s IOC is kept, not re-stamped.
CL-122's single-runner refusal keeps its 5 s.

**The ask for Hussain (one question):** *"When two of our order senders want the same venue
account at once, the second now gives up after 5 seconds and its order is lost, though the first
holds the account for up to 12 seconds (a bar order) or 32 seconds (a T2 order and its fill
wait). Let each sender wait instead for as long as its own order can still be sent: a bar order
until 8 seconds after its decision (Kraken rejects it after that anyway), a T2 order up to 44
seconds (the longest the other can hold), with the 20% price check still applied at the send.
Nothing new is chosen: every number is one we already use. Adopt it?"*
**Default if unanswered:** O0, today's 5 s refusal.

## 4. Step 4: pre-registration of the R-CL1334-1 gate (before the gate is committed or run)

**Four-step: step 4 of 4, pre-registration.** Written and committed before
**scripts/mc_cl1334_1_lock_wait.py** exists. The gate is committed alone, then run once.

**The world.** One venue account and two senders. A holder takes the lock at time 0 and holds it
for h seconds. A second sender arrives at time a, in (0, h). Its order has a last sendable moment
s, relative to its own arrival. Kinds:
* holder T2: h uniform in [2, 32] (one send, then a fill wait of up to `FILL_WAIT_S` + `FILL_POLL_S`);
* holder bar batch: h uniform in [1, 12] (`DEADLINE_SECONDS` + `GRACE_SECONDS`);
* arriving bar order: decided at a - u, u uniform in [0, 2] (the send follows the decision within
  the bar loop's own pass), so s = decision + 8 s - a;
* arriving T2 order: s = infinity (a market order on a daily decision; its freshness is CL-1510's
  band at the send).

A plant world adds a HUNG holder (h = 300 s, a venue call that never returns).

**The arms**, each a function of (arriving kind, a, h): wait w(kind), then send iff the lock frees
within w (at h - a) AND the order is still sendable at that moment.
* **O2' (recommended):** w = s for a bar order (to decision + 8 s); w = 44 s for T2.
* **O0:** w = 5 s for both.
* **O1:** w = 40 s for both, and a bar order sent past its life is counted SENT-DEAD (the venue
  rejects it).

**Hypotheses, on O2':**
* **H1 (no avoidable loss):** an order is lost only when the lock is not free before its own last
  sendable moment. Zero avoidable losses, over every world.
* **H2 (never past its life):** zero bar orders sent past decision + 8 s.
* **H3 (bounded on a hung holder):** in the hung-holder plants, every arriving order is refused
  by its bound (a bar order by decision + 8 s, T2 by 44 s); none waits unbounded.
* **H4 (CL-122 unchanged):** a second live RUNNER at start-up is still refused within 5 s. The
  start-up path passes no per-order timeout; this is checked on the code, by the gate reading
  that the start-up acquire passes none.

**Competing arms must red their hypothesis:** O0 reds H1 (it drops orders that could still be
sent); O1 reds H2 (SENT-DEAD bar orders).

**Seeds:** 1334 and 20261224, plus one fresh seed recorded at the run; 20,000 worlds per seed per
(holder kind x arriving kind) pair.

**Decision rule, fixed now:** GREEN iff O2' holds H1 to H4 on every seed, AND O0 reds H1, AND O1
reds H2. Any failure is RED, and the recommendation returns to step 3.

**Counted trials:** none before this run (step 1 read code, not data). This is counted run 1.

**What the gate cannot test, stated now:** the real senders' hold times. There have been 0 live
orders, so the holds are the constants' worst cases drawn uniformly, a design assumption, not a
measurement. It also cannot test the OS lock's own fairness between two waiters (the 0.05 s poll).

**Record:** `artifacts/mc_cl1334_1_lock_wait.json`, through `gate_report.write_record`.
