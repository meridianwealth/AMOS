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
