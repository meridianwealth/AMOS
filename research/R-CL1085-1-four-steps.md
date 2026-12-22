# R-CL1085-1 — wiring the ruled exit (E3) and operator door (H3) into the live order path, by the four steps

Session A9, worktree wt-A9, 2026-12-22. F28-LIVE-PATH-RESIDUE, row CL-1085. Kind: a venue order
(drill step 6): **ask only, never built provisionally.**

**Four-step: step 1 of 4**

**Simulation leg:** scripts/mc_cl1085_wiring.py (pre-registered in section 4 before it exists)

**What is already ruled, and is not re-opened here.** R-CL809-1, "yes for e3" (ledger addendum
1629): E3 sequenced, the planner `adaptive_apex/runtime/exit_plan.py` as built. R-CL809-3, "yes"
(same addendum): H3, the planner `adaptive_apex/runtime/operator_flatten.py` as built. Both were
ruled "the planner only, with wiring into LiveBot a later build". The E3 rule *"No stop rule, no
live entry"* is part of what was ruled (`research/R-F268-live-order-path-four-steps.md` §3.2, §13).

**The question R-CL1085-1 asks.** How the two ruled planners are wired into the live order path,
and when the wiring may send. Six parts, each with its options:

- **Part A — when the wiring may send.** A0 leave unwired (today). A1 refuse every LiveBot live
  entry until wired. A2 wire it, and it sends from the first adopted release that carries it.
  A3 wire it behind one switch read as permission; it sends only after Hussain turns the switch
  on, following a validate-only send of the stop order to the venue.
- **Part B — the cancel-everything paths over a resting protective stop** (the kill switch's
  `halt_and_cancel`, the suspension response `cancel_orders_for_suspended`, the dead-man switch).
  B1 cancel the stop with everything else (today's code). B2 spare the protective stop on all
  three. B3 spare it on the kill switch and the dead-man, cancel it on a suspension.
- **Part C — where a restart reads the stop's state.** C1 from the bot's own snapshot. C2 from the
  venue's own record of the order, asked by our client id (the venue wins); while the venue
  cannot answer, the bot is blocked as for any unknown order.
- **Part D — which senders carry E3.** D1 LiveBot only (its alphas declare `stop_bps`). D2 every
  live sender: LiveBot, T2 (`scripts/t2_live_run.py`) and the bar loop (`runtime/bar_orders.py`).
- **Part E — the operator command H3 runs through.** E1 a separate command, run while no live
  loop runs, taking the account lock. E2 a command file the running LiveBot reads each tick.
- **Part F — how `stop_bps = 0.0` is read.** F1 as no stop rule (no live entry). F2 as a stop at
  the entry price.

The consumer is the live order path: `adaptive_apex/run_live_loop.py` → `runtime/live_bot.py` →
`execution/live_kraken_adapter.py`.

## 1. Step 1 — break EVERY option alone, on our stores

**The stores.** The live tree, read-only, 2026-12-22, at HEAD 79915398. **Method:** derived from
data and from the shipped code by `research/cl1085/measure_step1.py`, committed with this step;
its output is `research/cl1085/measure_step1.out.txt`. Every function named below was RUN, not
read: `tradeability.orders_to_cancel`, `venue_guard.DeadMan.plan`, `exit_plan.entry_permitted`,
`exit_plan.deadman_timeout`, `operator_flatten.plan_operator_flatten` and the Kraken adapter's
order-type map.

### 1.0 What the stores say about the stakes today (measured)

- **Exposure is zero.** `data/live/order_events.jsonl` does not exist: no live order has ever been
  journaled. LiveBot's own state (`data/live_state.json`) was last saved 2026-05-01 and reads
  FLAT, quantity 0. T2 (`data/tester/t2_status.json`, as of 2026-12-22): 46 HOLDING_AT_T1,
  1 DEMOTED, 2 VOID, **0 ready** (n = 49).
- **What would run.** `config/system.yaml` `strategy.active` is `trend_breakout_v1`, whose trade
  branch declares `stop_bps = max(min_stop_bps 75, ATR20/close)`; its no-trade branch returns 0.0.
  `mean_reversion_v2` declares a fixed `stop_bps` (113). `ema_regime_v3` returns 0.0 always, and
  its docstring says stops are *"not meaningful"* for it.
- **What the live code does with a stop today: nothing.** `live_bot.py:1915` calls
  `lifecycle.on_entry_filled` with `entry_price`, `entry_ts`, `quantity`: **no `stop_bps`**, so the
  lifecycle's `stop_price` stays None. Nothing in `adaptive_apex/`, `scripts/` or `tools/` imports
  `exit_plan` or `operator_flatten`. The Kraken adapter **refuses** any order type but MKT and LIMIT
  (`_to_kraken_order_type`, CL-901): a stop-loss order cannot be sent today.
- **The cancel-everything paths pull a stop.** `tradeability.orders_to_cancel`, run on a book
  holding a WORKING sell stop and a WORKING entry, returns **both**. It is the function behind
  `halt_and_cancel` (the kill switch, called on every non-RUN verdict by `run_live_loop.py`) and
  behind the suspension response.
- **The dead-man switch arms over a stop.** `LiveBot.venue_heartbeat` computes
  `resting = bool(self.order_book.open_orders())` and passes it to `DeadMan.plan`, which returns
  60 (arm). A stop that is booked (as E3 requires) is an open order in the book, so today's
  heartbeat arms the switch over it. `exit_plan.deadman_timeout(stop_resting=True)` returns None
  (never arm): the ruled rule and the running rule disagree.
- **The H3 door's precondition is the kill switch engaged** (`plan_operator_flatten` refuses with
  *"the bot is not halted: engage the kill switch first"*). On today's code that is the state in
  which `halt_and_cancel` has already pulled the protective stop.

### 1.1 Part A — when the wiring may send

- **A0, leave unwired.** Breaks: it is the E0 gap R-CL809-1 was ruled to close. A held live
  position has no venue stop and no client exit; on F268's worlds a client-side hourly stop
  overshoots by p95 247-352 bps against E3's 25-31 (F268 note §6.1, our D-grade simulation), and
  with no exit at all the loss is unbounded until a person acts. **Its one strength is that
  exposure is zero today** (§1.0), so the gap costs nothing until a live entry happens.
- **A1, refuse every LiveBot live entry until wired.** Breaks: (i) it does not close CL-1085, it
  converts the gap into a permanent block, so the row stays open and the ruled design is never
  exercised; (ii) it adds a refusal to a path that already refuses on many gates, and a blocked
  path is not a tested one. Its strength: no venue order, no new number, fully reversible.
- **A2, wire and send from the first adopted release.** Breaks: (i) the first stop-loss order
  this estate ever sends would be a live one: the adapter has never sent the type (§1.0), so the
  field mapping (which field is the trigger, which price index) has never met the venue;
  (ii) it binds two acts into one: adopting a release for any other reason would also switch on
  a new venue order type. Mitigation already in place: adopting a release is Hussain's act
  (`governance/adopt_authority.py`), so A2 does not send without him, but his act would be about
  the release, not about this.
- **A3, wire behind one switch read as permission; on after a validate-only send.** Breaks:
  (i) code that ships off and is turned on later is the pattern of the Knight Capital loss
  (a flag re-used over dead code; step 2 reads the order in full); (ii) a switch read in more
  than one place can be half on. (iii) a validate-only send proves the venue parses the order,
  not that the stop triggers or fills (whether Kraken's `validate` checks funds is step 2's).
  Its strength: the one new venue order type is turned on by an act that is about it alone, and
  the switch already exists as a stated fact (`exit_plan.ENABLED_ON_LIVE_BOT = False`).

### 1.2 Part B — the cancel-everything paths over a resting stop

- **B1, cancel the stop with everything (today).** Breaks, measured: the kill switch, a
  suspension and the dead-man each remove the protective stop (§1.0). The kill switch is engaged
  exactly when something is wrong, and H3's door requires it engaged, so **under B1 every
  operator flatten starts from an unprotected position**, and a halted bot with a held position
  is the E0 gap again for as long as the halt lasts. Its strength: RTS 6 Art 12(1) asks that a
  firm *"be able to cancel ... any or all of its unexecuted orders"* (F268 note Q2), and B1 is the
  plain reading.
- **B2, spare the protective stop on all three paths.** Breaks: (i) a suspension means the data
  went stale after approval; a stop is not priced from that data (its level is fixed at entry),
  so the suspension's own reason (*"an approved order is not a licence to execute on data that
  went stale"*, `cancel_orders_for_suspended`) does not reach it; (ii) **the stop holds the
  balance** (Kraken K7, F268 note: *"Open orders may prevent more orders from being placed."*),
  so H3's sell over a resting stop would be refused: the door's sell must itself run E3's
  sequence (cancel the stop, confirm, sell). That is a refinement, not a fatal break. (iii) RTS 6
  Art 12(1) says *"any or all"*: the ability to cancel all must remain (the operator can still
  cancel the stop through the door).
- **B3, spare on the kill switch and dead-man, cancel on a suspension.** Breaks: a suspension
  (stale data, a halted instrument) is when a protective stop matters most, and the stop does not
  depend on the stale data (B2 (i)). Cancelling it then is B1's break on one of three paths.

### 1.3 Part C — where a restart reads the stop's state

- **C1, from the snapshot.** Breaks: the venue's dead-man is never armed over a stop (ruled), so
  the stop **survives our downtime and can trigger while we are down**. The snapshot then says
  RESTING for a stop that FILLED. E3's exit would send a cancel the venue answers "unknown
  order", and a SELL on a balance that is gone: spot cannot go short, so the sell is refused for
  funds, and three refusals halt the bot (`live_bot.py`, the refusal halt). The other way round:
  a stop cancelled at the venue by anything but the bot (a person at the venue's website, or a
  venue action) reads RESTING with nothing at the venue: **an unprotected position the bot
  believes protected.**
- **C2, from the venue, by client id.** Breaks: (i) it needs the venue to answer a query for a
  stop order by our id; Kraken's QueryOrders/OpenOrders text on stop orders is step 2's; (ii)
  while the venue cannot answer, the bot is blocked, which is the existing unknown-order rule
  (`pending_unknown`, F23 / CL-67), so this adds no new state. Its strength: the venue is the only
  record that knows what happened while we were down.

### 1.4 Part D — which senders carry E3

- **D1, LiveBot only.** Breaks: T2 pilots and bar-loop positions get no venue-held stop. Their
  exit is the bar loop's EXIT intent, which CL-1181 shows is held by the T2 gate and then
  forgotten; T2 itself sends no exit (`t2_live_run.py`: 0 calls to `build_exit_order`, measured).
  **This leaves a named residual, not a silent one.**
- **D2, every live sender.** Breaks, measured: the T2 and bar-loop order path has no field for a
  stop level (`bar_orders.Intent`: strategy_id, symbol, venue, kind, decided, bar_close;
  `t2_live_run.py` mentions `stop_bps` 0 times). Under the ruled *"No stop rule, no live entry"*,
  D2 refuses **every** T2 and bar-loop entry (49 of 49 strategies on the board), and giving them a
  level would invent a number in a decision path (drill step 6), which E3's own text forbids. D2
  is a change to which strategies may trade live: a universe decision, not wiring.

### 1.5 Part E — the operator command

- **E1, a separate command, while no live loop runs, under the account lock.** Breaks: (i) it
  needs the loop gone, not only halted; measured in `run_live_loop.py`, a global kill reads STOP
  (loop exits) or FAIL_CLOSED (raises), so the loop is gone, and the account lock
  (`runtime/account_lock.py`, CL-122) refuses a second runner while any is alive; (ii) it builds
  its own adapter and journal writer, which must be the same journal LiveBot writes, or its sell
  is UNATTRIBUTED to the next LiveBot (the H3 rule it would break).
- **E2, a command file read by the running LiveBot.** Breaks, measured: under a global kill the
  loop does not run (STOP breaks out, FAIL_CLOSED raises; only a scoped HOLD keeps looping), so
  the door would be unreachable in exactly the state H3 requires. It would also put an
  operator-written file on the order path every tick.

### 1.6 Part F — reading `stop_bps = 0.0`

- **F1, no stop rule.** Breaks: `ema_regime_v3` can never trade live on LiveBot. That is the
  ruled consequence of *"No stop rule, no live entry"*, not a new one.
- **F2, a stop at the entry price.** Breaks, measured: `live_lifecycle.on_entry_filled` turns
  0.0 into `stop_price` = the entry price, a positive level that `exit_plan.entry_permitted`
  accepts (`entry_permitted(0.0)` is False only because it reads 0.0 as a price; the lifecycle
  passes the converted level). A stop at the entry price is triggered by the first tick below the
  fill plus fees: a level nobody chose, which is a new number in a decision path.

### 1.7 Step-1 summary (no recommendation yet; that is step 3)

Two findings change what "wiring" means. **(1) Today's cancel-everything paths and today's
dead-man rule would each remove a booked stop** (B1 is not neutral: it is the running code).
**(2) No T2 or bar-loop strategy carries a stop rule**, so extending E3 past LiveBot is a universe
decision. Parts B and C move a policy and are measured in step 4; parts A, D, E and F are
authority, scope and reading, broken here on the record.
