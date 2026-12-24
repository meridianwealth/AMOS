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

## 3. Step 3: the options refined, and the recommendation (step 3 re-committed apart from step 2)

*(Dated note, 2026-12-24, session A3: steps 2 and 3 first landed together in 8cda77c8; this heading is re-committed alone so each step is its own commit (ask_readiness O3). The text below is unchanged.)*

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

## 5. Step 4: results of the R-CL1334-1 gate against the pre-registration at a34018f9 (gate d68725be)

**Four-step: step 4 of 4, results.** One run of `scripts/mc_cl1334_1_lock_wait.py` (counted run 1),
seeds 1334, 20261224 and the fresh 1823009569, 20,000 worlds per seed per (holder x arrival)
pair, plus 2,000 hung-holder plants per pair per seed. Record `artifacts/mc_cl1334_1_lock_wait.json`;
output `research/data/R-CL1334-1/gate_run_1.txt`. **Verdict GREEN.**

| arm | avoidable losses (of 240,000 collisions) | bar orders sent past their life | hung holder not bounded | holds |
|---|---|---|---|---|
| O2' (recommended) | **0** | **0** | 0 | H1 H2 H3 H4 |
| O0 (today, 5 s) | **63,857 (26.6%), RED as registered** | 0 | 0 | H2 H3 H4 |
| O1 (40 s for all) | 0 | **35,661, RED as registered** | 0 | H1 H3 H4 |

By pair, under O2' (sent / lost of 60,000): bar behind bar 53,112 / 6,888; T2 behind bar 60,000 / 0;
bar behind T2 31,227 / 28,773; T2 behind T2 60,000 / 0. Every O2' loss is one whose lock stayed
held past the order's own last sendable moment. H4: none of `adaptive_apex/run_live_bot.py`,
`run_live_loop.py` or `run_paper_live_loop.py` passes a `timeout` to `AccountLock`, so CL-122's
start-up refusal keeps its 5 s.

**Decision, by the rule of section 4:** O2' is presented as recommended.

**The finding the gate surfaced, named:** a bar order that arrives while T2 holds the lock is lost
48% of the time (28,773 of 60,000) under ANY arm that does not send it dead. T2 holds the lock
for its whole fill wait (up to 32 s), longer than a bar order lives (8 s). O2' does not cure that,
and no wait can. The cure is a narrower hold: T2 releasing the lock after the send, before its
fill wait. That is a different mechanism, with its own question (whether the fill wait needs
exclusivity, CL-1501's cash check at the send says not), and it is not tested here. Recorded as a
LEFTOVER for its own row rather than built on this reading.

**Break-test, the method's seven items (addendum 411):**
* **Reused holdout / hindsight labels:** none. The world is synthetic, built from ruled constants.
* **Small N per cell:** 60,000 worlds per pair. The figures are exact consequences of the rule
  under the drawn holds, not estimates of a rate.
* **Uncounted trials:** none before run 1. During writing, before the gate was committed or
  run, the H3 check was corrected from "every hung-holder arrival is LOST" to the registered
  "refused exactly when the lock outlasts the finite wait" (a late arrival legitimately gets the
  lock), as section 4 states H3.
* **Cost differences:** a lost order costs its trade; a SENT-DEAD order costs a venue rejection
  and a journal entry, no fill.
* **A settled ruling it re-opens:** none. R-CL479's 10 s IOC is kept and not re-stamped; CL-122's
  5 s start-up refusal is unchanged (H4).
* **An existing module it duplicates:** none. `AccountLock` already takes a per-instance
  `timeout`; the build passes one at the two sender sites.
* **The holds are assumptions, named:** uniform up to each constant's worst case, because there
  have been 0 live orders.

**Simulation leg (planted run):** scripts/mc_cl1334_1_lock_wait.py. The hung-holder plants (300 s)
are bounded on every arm. Collisions RED O0 (63,857 avoidable losses) and O1 (35,661 dead
sends), and GREEN O2'.

**Own measurement:** measured on this tree, the code at 2063f3fb: the hold windows and constants
of `scripts/t2_live_run.py`, `scripts/loop_bars.py`, `adaptive_apex/runtime/bar_orders.py`,
`submit_resolution.py` and `account_lock.py` (step 1). Store population: 0 live orders.

**Agreement:** the venue page (a Kraken order is dead after its deadline, which must be at least
now + 2 s), the code (the senders hold the lock per order, for 12 s and 32 s) and the simulation
(O2' loses nothing avoidable and sends nothing dead) agree on O2'. **They disagree on the real
cost:** the venue treats the deadline as a latency guard that could be re-stamped, and the gate
shows the larger loss (bar behind T2) is the hold's length, not the wait's. That is why the
narrower hold is named as its own row and not folded into this ask.

## 6. Step 2 (restated): the sources, as graded in section 2

**Four-step: step 2 of 4, restated.** *(Dated note, 2026-12-24, session A3: steps 2 and 3 first
landed in one commit, 8cda77c8, which ask_readiness O3 refuses. Each is restated in its own commit
here, a re-registration follows, and the gate runs again as counted run 2. Nothing in either step
changes.)* The graded source is section 2's: B, Kraken "Add Order", read in full (sha256
42a0c28be861). `deadline`: *"after which the matching engine should reject the new order request,
in presence of latency or order queueing: min now() + 2 seconds, max now() + 60 seconds."* It
bounds a bar order's life at decision + 8 s, and argues the other way that the deadline is a send
latency guard, not a freshness bound.

## 7. Step 3 (restated): the recommendation, as in section 3

**Four-step: step 3 of 4, restated.** The recommendation is section 3's, unchanged: **O2'.** The
bar loop waits for the account lock until decision + `DEADLINE_SECONDS` - `GRACE_SECONDS`
(8 s). T2 waits up to `FILL_WAIT_S` + `FILL_POLL_S` + `DEADLINE_SECONDS` + `GRACE_SECONDS` (44 s),
and CL-1510's band re-reads the quote at the send. The readers keep 5 s and skip, and CL-122's
start-up refusal keeps 5 s. No new number: each wait is a sum of ruled or existing constants. The
ask and the default (O0) are section 3's.

## 8. Step 4: pre-registration of the R-CL1334-1 gate, scripts/mc_cl1334_1_lock_wait.py, for run 2 (section 4 re-registered unchanged)

**Four-step: step 4 of 4, pre-registration (re-registered).** Section 4 is re-registered
WITHOUT change: the same world, arms, hypotheses H1 to H4, competing reds, decision rule and
record path, on the gate at d68725be. Run 2 uses seeds 1334 and 20261224 plus a new fresh seed.
**Counted trials:** run 1 (GREEN, section 5) and run 2. The reason is procedural only (steps 2
and 3 restated in their own commits, sections 6 and 7), and a different run-2 verdict would be
reported as a disagreement with run 1, not chosen between.

## 9. Step 4: results of the R-CL1334-1 gate, run 2, against the pre-registration at 9f479371 (gate d68725be)

**Four-step: step 4 of 4, results.** Counted run 2, seeds 1334, 20261224 and the fresh 3319335441.
Record `artifacts/mc_cl1334_1_lock_wait_run2.json` (run 1's record kept); output
`research/data/R-CL1334-1/gate_run_2.txt`. **Verdict GREEN, agreeing with run 1.**

| arm | avoidable losses (of 240,000) | bar orders sent past their life | hung not bounded | holds |
|---|---|---|---|---|
| O2' (recommended) | **0** | **0** | 0 | H1 H2 H3 H4 |
| O0 (5 s) | 64,033, RED as registered | 0 | 0 | H2 H3 H4 |
| O1 (40 s) | 0 | 35,474, RED as registered | 0 | H1 H3 H4 |

Bar behind T2 under O2': 31,281 sent and 28,719 lost of 60,000 (47.9%; run 1 48.0%), the hold's
length named in section 5 as its own row. **Decision:** O2' is presented as recommended. Section
5's break-test, scenario check and agreement stand unchanged for run 2. **Simulation leg (planted
run):** as section 5. **Own measurement:** as section 5.

**Agreement:** runs 1 and 2 agree within sampling, and the venue page, the code and the simulation
agree on O2'. They disagree only on the larger cost (a bar order behind a T2 fill wait), which
belongs to the hold's length, not the wait, and is named as its own row.

## 10. Step 4: results of the R-CL1334-1 gate, run 3, against the pre-registration at 9f479371 (gate 216bdecc)

**Four-step: step 4 of 4, results.** Counted run 3, on the gate re-committed after its
re-registration (216bdecc: one docstring line, logic unchanged from d68725be, for ask_readiness
G1). Seeds 1334, 20261224 and the fresh 55210467. Record
`artifacts/mc_cl1334_1_lock_wait_run3.json` (runs 1 and 2 kept); output
`research/data/R-CL1334-1/gate_run_3.txt`. **Verdict GREEN, agreeing with runs 1 and 2.**

| arm | avoidable losses (of 240,000) | bar orders sent past their life | hung not bounded |
|---|---|---|---|
| O2' (recommended) | **0** | **0** | 0 |
| O0 (5 s) | 63,786, RED as registered | 0 | 0 |
| O1 (40 s) | 0 | 35,576, RED as registered | 0 |

Bar behind T2 under O2': 31,296 sent, 28,704 lost of 60,000 (47.8%). **Decision:** O2' is presented
as recommended. Section 5's break-test, scenario check, own measurement and simulation leg stand
for run 3. **Counted trials:** runs 1, 2 and 3, all GREEN. Runs 2 and 3 were procedural re-runs
with no change to the question.

**Agreement:** three runs agree within sampling, and the venue page, the code and the simulation
agree on O2'. They disagree only on the larger cost (a bar order behind a T2 fill wait), which
belongs to the hold's length and is named as its own row.
