# R-CL1085-1 — wiring the ruled exit (E3) and operator door (H3) into the live order path, by the four steps

Session A9, worktree wt-A9, 2026-12-22. F28-LIVE-PATH-RESIDUE, row CL-1085. Kind: a venue order
(drill step 6): **ask only, never built provisionally.**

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

## 2. Step 2 — the sources, fetched, quoted from full text, and graded

Two research legs ran on 2026-12-22 (a first, combined leg failed on an API error before
returning anything and is not used). **How the quotes were taken:** each page was fetched in full
this run; the fetch tool returns text through a summariser, so every quote below is as it
returned it and is **not yet compared with the raw bytes**. Before a passage carries a ruling,
check it against the original (the re-fetch record, R1, does this). Grades follow addendum 411:
A peer-reviewed and replicated; B practitioner or vendor, self-published by someone selling
something (the seller named); C marketing or anecdote; E worth pre-registering. A regulatory
order carries no grade. **No source on this question reaches A.**

### 2.1 Part A — when the wiring may send

| # | Source | Grade | Quote (as fetched) | Bears on |
|---|---|---|---|---|
| G1 | SEC Release No. 34-70694, In re Knight Capital Americas LLC, 2013-10-16; read as Exhibit 10.1 to KCG Holdings' 8-K, https://www.sec.gov/Archives/edgar/data/1569391/000119312513401173/d613486dex101.htm (the sec.gov PDF did not decode) | order, ungraded (settled; neither admitted nor denied) | ¶13: *"The new RLP code also repurposed a flag that was formerly used to activate the Power Peg code."*; ¶13: *"Despite the lack of use, the Power Peg functionality remained present and callable at the time of the RLP deployment."*; ¶15: *"one of Knight's technicians did not copy the new code to one of the eight SMARS computer servers."*; ¶15: *"Knight had no written procedures that required such a review."*; ¶27: *"This action worsened the problem, causing additional incoming parent orders to activate the Power Peg code"*; ¶9(D): controls not *"sufficient to ensure the orderly deployment of new code or to prevent the activation of code no longer intended for use"* | **Against A3 as a bare flag**: a re-used flag over old callable code, a partial deploy never verified, no written review, a rollback that exposed the old path. The order does NOT find shipping new code off and enabling it later to be the defect; its findings are about controls |
| G2 | Mahdavi-Hezaveh, Dremann & Williams, "Software development with feature toggles: practices used by practitioners", Empirical Software Engineering 26(1), 2021, DOI 10.1007/s10664-020-09901-z; arXiv full text https://ar5iv.labs.arxiv.org/html/1907.06157 | peer-reviewed, not replicated (below A); sells nothing; its data are practitioners' own reports, not measured outcomes | §2.2: *"system operators can disable the feature quickly if it performs unexpectedly"*; §5.1 M5: *"permission to change values of feature toggles is granted to team members"*; §5.1 M3: *"the information of who changes which toggle and when is recorded"*; §5.1 C2: *"When a toggle is always on or always off, it should be removed."*; abstract: *"using feature toggles inappropriately may cause problems which can have a severe impact"* | **For A3, with conditions**: an owner, restricted permission, a change log, removal once settled. Names Knight as a toggle mis-managed (re-used, never removed) |
| G3 | Google SRE book ch. 8 "Release Engineering" (McNutt), https://sre.google/sre-book/release-engineering/ | C (practitioner account, nothing measured; Google sells cloud services) | *"a change that implements a new feature can be released with a flag setting that configures that feature."*; *"binary releases and configuration changes are decoupled."*; *"configuration changes are a potential source of instability."* | For decoupling release from enablement; the enabling act is itself a change with its own risk |
| G4 | Google SRE Workbook ch. 16 "Canarying Releases" (Warner, Davidović et al.), https://sre.google/workbook/canarying-releases/ | C (same seller) | feature flags allow you *"to separate feature launches from binary releases."*; *"you can selectively disable those features until the next build/release cycle can deploy a new binary."* | For A3: off is reachable without a rebuild. Canarying needs a population to split; one venue account has none (our reading) |
| G5 | Hodgson, "Feature Toggles (aka Feature Flags)", martinfowler.com, 2016, rev. 2017, https://martinfowler.com/articles/feature-toggles.html | C (essay; author a consultant, site of Thoughtworks, which sells consulting) | *"It's most important to test the toggle configuration which you expect to become live in production"*; *"It's also wise to test the fall-back configuration where those toggles you intend to release are also flipped Off."*; *"Managing toggle configuration via source control and re-deployments is preferable"* | A3's switch must be tested ON and OFF, and its state kept under version control |
| G6 | Prutchi, Campos Junior & Murta, "How the adoption of feature toggles correlates with branch merges and defects in open-source projects?", DOI 10.1002/spe.3034; https://ar5iv.labs.arxiv.org/html/2007.05760 (first 100k of 135k chars read: threats section NOT read) | peer-reviewed, not replicated; sells nothing | ~~§4.3.1: the authors *"could not observe a statistically significant difference"* in normalised defects~~ (struck 2026-12-22: verbatim, but in the paper it is about branch-merge frequency; see §6) (that strike's REASON retracted the same day, §6's last note: the quote is a defects finding, Finding 5, but incomplete: it omits the 400%+ rise) | ~~**Argues against both sides' claims**: no measured defect effect of adopting toggles (open source, n = 79 against 97)~~ (struck 2026-12-22, see §6: it leans AGAINST toggles) |

### 2.2 Part C — where a restart reads the stop's state; and the venue's order fields

| # | Source | Grade | Quote (as fetched) | Bears on |
|---|---|---|---|---|
| V1 | Kraken REST AddOrder, https://docs.kraken.com/api/docs/rest-api/add-order | B (Kraken sells exchange services) | `price`: *"Trigger price for `stop-loss`, `stop-loss-limit`, `take-profit`, `take-profit-limit`"*; `trigger`: *"Price signal used to trigger `stop-loss` ..."* (index or last, default last); `cl_ord_id`: *"Adds an alphanumeric client order identifier which uniquely identifies an open order for each client."*; `validate`: *"If set to `true` the order will be validated only, it will not trade in the matching engine."* | A stop-loss is sendable with our own client id. **The page does not say whether `validate` checks funds** |
| V2 | Kraken WebSocket v1 addOrder, https://docs.kraken.com/api/docs/websocket-v1/addorder | B (Kraken) | `validate`: *"Validate inputs only; do not submit order."* | On the WS surface, validation is inputs only. Not stated for REST: the two Kraken surfaces word it differently (R4 clause (a): named, not settled) |
| V3 | Kraken REST OpenOrders, https://docs.kraken.com/api/docs/rest-api/get-open-orders; QueryOrders, https://docs.kraken.com/api/docs/rest-api/get-orders-info | B (Kraken) | `cl_ord_id`: *"Restrict results to given client order id"*; status values pending, open, closed, canceled, expired; `stopprice`: *"Stop price (quote currency)"*; `misc` flag *"`stopped` triggered by stop price"* | **C2 is possible on Kraken**: a stop can be asked for by our client id. Whether an untriggered stop reads `open` or `pending`, and how long a closed order stays findable by client id, are not stated (E) |
| V4 | Freqtrade, `freqtrade/freqtradebot.py` (develop), https://raw.githubusercontent.com/freqtrade/freqtrade/develop/freqtrade/freqtradebot.py (100k of 123k chars read); docs https://www.freqtrade.io/en/stable/stoploss/ | B (open-source project's own code; sells nothing directly; code paths, not measurements) | `startup_update_open_orders`: *"Updates open orders based on order list kept in the database."*; calls `self.exchange.fetch_order_or_stoploss_order(` per order; docs: *"the stoploss is cancelled manually on the exchange, then the bot will create a new stoploss order."* | **For C2, as a hybrid**: the local record names WHICH orders to ask about, the venue decides their STATE; a stop the venue no longer holds is re-placed |
| V5 | FIX Trading Community forum, "States of orders after system-failure", 2010, https://forum.fixtrading.org/t/states-of-orders-after-system-failure/5097 | C (forum posts) | *"If the system is back up, OrderMassStatusRequest would be available again."*; *"The issue is obviously the gap between the system being up and running again"* | The venue query is the recovery route, and is unavailable while the venue is down: C2's blocked state |
| V6 | PostgreSQL documentation, "Write-Ahead Logging (WAL)", https://www.postgresql.org/docs/current/wal-intro.html | B (vendor's own spec; free software, sells nothing directly) | *"in the event of a crash we will be able to recover the database using the log"*; *"any changes that have not been applied to the data pages can be redone from the WAL records."* | **For C1, the other way**: the local log is the recovery authority, but only where one system owns both the log and the state. A venue changes a stop's state (trigger, fill) without writing our log |

**NOT USED (full text not reached), with DOIs for the literature request (addendum 1833):**
Mohan et al., "ARIES", ACM TODS 17(1) 1992, DOI 10.1145/128765.128770 (ACM 403; the Stanford
copy is a scanned image; Berkeley 404); Rahman, Querel, Rigby & Adams, "Feature toggles:
practitioner practices and a case study", MSR 2016, DOI 10.1145/2901739.2901745 (ACM 403); Rahman,
Rigby & Shihab, "The modular and feature toggle architectures of Google Chrome", EMSE 2019, DOI
10.1007/s10664-018-9639-0 (login). The OnixS FIX 4.4 dictionary (AF) and the 2008 FIX forum
thread were read but carry nothing on which record governs; the SEC press release 2013-222 is
superseded by G1. Already in our stores and not re-read: Kraken K1 (dead-man) and K7
(insufficient funds), `research/R-F268-live-order-path-four-steps.md` §2.1.

### What the full texts change against step 1

* **A3's Knight break is narrower than step 1 said.** G1 does not find enabling-later to be the
  defect. It finds a RE-USED flag over OLD callable code, an unverified partial deploy, no
  written review, and no halt. A3 re-uses no flag and wakes no dead code; its switch is new and
  named. What G1 does require of A3 is what G2 and G5 list: one owner of the switch (Hussain),
  its state under version control with who and when recorded, the code tested with the switch
  OFF and ON, and the switch removed once it is settled ON.
* **A3's validate-only send proves less than step 1 hoped.** V1 and V2 say validation does not
  trade, and V2 says inputs only; neither says funds are checked. A validate-only stop proves the
  venue parses our fields (`price` as trigger, `trigger`, `cl_ord_id`), not that the stop holds
  the balance, triggers or fills. Those stay E-grade, and testing them is a live order.
* **C2 is buildable on Kraken (V3)**, and the practitioner precedent (V4) is C2's hybrid: ask
  about the orders the journal names, take the state from the venue, re-place a stop the venue
  no longer holds. The source arguing the other way (V6) holds only where one system owns the
  state, which a venue stop is not.
* **No source measures** deploy-off-enable-later against enable-at-deploy for a money path
  (~~G6 finds no defect effect either way in open source~~ G6: defects up over 400% after adopting toggles, not significant, on a weak defect classifier; struck and corrected 2026-12-22, §6). Part A is decided on controls and
  authority, not on a measured rate.

## 3. Step 3 — refine, and the recommendation with its reason (BEFORE any pre-registration)

No new option is added. Each recommendation is an option from step 1, with conditions taken from
its own breaks in steps 1 and 2.

### 3.1 Refinements considered

* **A3 joined to A1: OFF means no live entry, never an entry without a stop.** A3's switch, while
  off, must not leave LiveBot entering as today (that is A0, the gap). So while the switch is off
  LiveBot refuses every LIVE entry (validate-only runs are unaffected), and while it is on every
  live entry carries E3. A1's break (a blocked path) costs nothing measurable today: exposure is
  0 and LiveBot has not saved state since 2026-05-01 (§1.0). **Taken.**
* **A3's switch, held to G1, G2 and G5.** One NEW switch, never a re-used flag (G1 ¶13); read in
  ONE place (`exit_plan`), so it cannot be half on; its value in a version-controlled config line
  citing the ruling, so who turned it on and when is in git (G2 M3, G5); its one owner is
  Hussain; the code tested with it OFF and ON (G5); and **removed once it has been ON and
  settled** (G2 C2), by a later dated act. **Taken.**
* **The validate-only send, scoped to what it proves (V1, V2).** It proves the venue parses our
  stop fields (`price` as trigger, `trigger`, `cl_ord_id`), nothing more. It is run before the
  switch is turned on and its answer is journaled; that the stop holds the balance, triggers and
  fills stays E-grade until the first real stop. **Taken, with that scope written on it.**
* **B2 with H3's sell sequenced.** The stop holds the balance (K7), so the operator door's sell
  runs E3's own sequence (cancel the stop, wait for the confirmation, sell), using
  `exit_plan.plan_strategy_exit`. The ability to cancel ALL (RTS 6 Art 12(1), *"any or all"*)
  stays: the door can cancel the stop. **Taken.**
* **The dead-man follows `exit_plan.deadman_timeout`**, not `DeadMan.plan(entry_resting=any open
  order)`: armed while an ENTRY rests, never while a stop rests. This is the ruled rule; today's
  heartbeat contradicts it (§1.0). **Taken.**
* **C2 as V4's hybrid.** The journal names which orders to ask about; the venue, asked by
  `cl_ord_id`, decides their state; while it cannot answer, the bot is blocked as for any unknown
  order (F23 / CL-67, no new state); a held position whose stop the venue no longer holds gets a
  new stop, booked first. **Taken.**
* **D2 refused, and the residual named.** D2 decides which strategies may trade live (a universe
  decision, not wiring). The T2 and bar-loop positions' lack of a venue-held stop is named as its
  own row through the fault door when this is built, beside CL-1181 (their exit held by the T2
  gate). **Taken.**

### 3.2 The recommendation, each with its reason

* **Part A — A3 joined to A1.** One new switch, `exit_plan` reads it, default OFF, value in a
  version-controlled config line citing the ruling. OFF: LiveBot refuses every live entry. ON:
  every live entry carries E3. Turning it on is Hussain's act alone, after a journaled
  validate-only send of a stop order. The switch is removed by a later dated act once settled.
  **Reason:** A0 is the ruled gap; A2 ties a new venue order type to an adopt made for other
  reasons; A1 alone never closes the row. G1's controls (no re-used flag, no dead code, a written
  review, a verified deploy) are met by construction, and the release route already verifies the
  deploy (one release, `tools/release.py verify`). **Kept break:** no source measures this
  against enabling at deploy (G6); the choice rests on controls and authority.
* **Part B — B2.** The kill switch, a suspension and the dead-man spare a resting protective
  stop; they still cancel entries and exits. The H3 door cancels the stop, waits for the
  confirmation, then sells. **Reason:** under B1 every halt, suspension and host outage removes
  protection exactly when something is wrong, and every operator flatten starts bare (§1.2). A
  stop's level is fixed at entry and does not read the stale data a suspension guards against.
  **What overturns it:** step 4 (below).
* **Part C — C2.** **Reason:** the stop is never covered by the dead-man (ruled), so it lives
  through our downtime and can fill or be removed while we are down; only the venue knows (V3,
  V4); C1 sells over a filled stop (refused for funds) and believes a removed stop is protecting.
* **Part D — D1**, with the signal strategies' missing venue stop logged as its own row.
* **Part E — E1**: a separate operator command, run with no live loop alive, under the account
  lock, writing the one order journal, planning through `operator_flatten` and, over a resting
  stop, `exit_plan.plan_strategy_exit`. **Reason:** E2 is unreachable under a global kill (the
  loop exits), which is the state H3 requires.
* **Part F — F1**: `stop_bps` of 0.0 or None is no stop rule, so no live entry. **Reason:** F2
  invents a level (the entry price) nobody chose.

### 3.3 What step 4 must be able to overturn

* **B:** B2 must leave **zero** crossings unprotected and lose less beyond the stop than B1 at
  p95 in every cell; the door run as cancel, confirm, sell must have zero refused sells. If B2 is
  not better than B1 at p95 in some cell, the recommendation falls to B1 with the stop re-sent at
  the end of every episode. Plants: B1 and B3 must leave crossings unprotected; a door sell sent
  over a resting stop must be refused.
* **C:** C2 must have zero refused sells and zero hours believed protected while bare. If not,
  the recommendation falls to C1. Plant: C1 must show refused sells and, where the venue removes
  stops, believed-protected-but-bare hours.
* **A, D, E, F are not simulated**: they move authority, scope and a reading, not a figure. Each
  rests on its breaks in §1 and the sources in §2.

**Pooling, fixed here before any prediction:** each criterion is judged per cell and per seed,
never pooled.

## 4. Step 4a — pre-registration (committed before the gate script and before any code)

**Gate:** `scripts/mc_cl1085_wiring.py`, committed ALONE after this section, then run once for
the record: `py -3.14 scripts/mc_cl1085_wiring.py` (no `--quick`; a quick run is never of
record). Read-only over the live tree's stores, the same three `mc_f268_live_order_path.py`
reads: `data/cache/BTC-USD_CC_1h.csv` (hourly returns, 24-hour block bootstrap),
`data/cache/minutes/BTC-USD_CC_1m.csv` (a venue stop's minute overshoot past its level),
`data/loop_state/bar_ticks.jsonl` (heartbeat gaps: our host's blind windows). **Seeds:** fixed
20261222 and 20261223, and fresh = the run day's ordinal. Worlds: 4,000 per cell per seed.

**Parameters, each with its basis (R1):**
* Stop distances 0.02 and 0.05, a 720-hour world, the strategy exit at hour 240: **F268's own
  a priori values** (`scripts/mc_f268_live_order_path.py`), kept so the two gates compare.
* Halt episodes per 720 h, 1 and 4; episode length 6 and 24 h; each episode a kill or a
  suspension with probability 0.5: **chosen a priori**. No store records kill-switch or
  suspension episodes for a live LiveBot (it has not run since 2026-05-01), so a grid spans a
  rare-and-short to a frequent-and-long regime rather than a fitted rate.
* The operator reaches the H3 door 2 h after a kill starts: **chosen a priori** (a working-hours
  response); it only bounds B1's and B3's bare time on a kill.
* The chance a stop is removed at the venue during one downtime, 0.01 and 0.05; the chance the
  venue cannot answer at a restart, 0.02: **chosen a priori**, no store measures either.
* B1's removal of the stop is READ from the shipped code at run time
  (`tradeability.orders_to_cancel` on a WORKING sell stop; `venue_guard.DeadMan.plan` with a
  booked order resting), and the door's sequence from `exit_plan.plan_strategy_exit`, so a change
  to any of them moves the gate.

**Arm B — cancel paths.** Per world, the first crossing of the stop level before hour 240. B1:
the stop is absent at the crossing if a halt episode or a host blind hour covers it (generous to
B1: the stop is assumed re-sent when both end); the position then goes out at the first hour the
stop is back, or at the door on a kill after the 2 h lag, at that hour's close. B2: the stop
rests; it fills at the level less a minute overshoot drawn from the minute file. B3: absent only
under a suspension. Plant P-door-unseq: on each kill before the crossing, the door's first act
over the resting stop is a sell (refused, K7) against the shipped sequenced plan.

* **CB1 (green):** B2's unprotected crossings = 0; B2's p95 loss beyond the stop < B1's; the
  sequenced door's refused sells = 0. Every cell, every seed.
* **CB2 (plants red):** B1's unprotected crossings > 0, B3's > 0, P-door-unseq refused > 0.
  Every cell, every seed.

**Arm C — restart.** Per world, each host blind window while the stop rests (up to hour 240) is
a restart. At the venue during the window: FILLED if the price crossed the level, else GONE with
the stated chance, else RESTING. C1 (snapshot RESTING): FILLED gives one refused sell (a cancel
the venue does not know, then a sell with no balance); GONE gives the hours from the restart
until the price crosses the level or hour 240, counted as believed protected while bare. C2 (the
venue by client id): reads the true state; refused 0; bare-believed 0; a blocked hour with the
stated chance.

* **CC1 (green):** C2's refused sells = 0 and bare-believed hours = 0. Every cell, every seed.
* **CC2 (plant red):** C1's refused sells > 0 and bare-believed hours > 0. Every cell, every seed.

**Verdict:** GREEN when CB1, CB2, CC1 and CC2 all hold on every cell of every seed; otherwise RED,
and §3.3 is applied as written (B falls to B1 with re-send, C falls to C1). **Reported, not
judged:** B2's fills during a halt (the price B2 pays: a sell the halted bot did not decide), and
C2's blocked hours.

**What this gate cannot show:** that Kraken's stop holds the balance, triggers on our chosen
`trigger`, or survives maintenance (K9); these stay E-grade. The B and C arms are policy logic on
our price and outage data, not a replay of the venue.

## 5. Step 4c — results, against the pre-registration 3caa8926

**Run of record:** `py -3.14 scripts/mc_cl1085_wiring.py` at the gate commit a3263fab, 2026-12-22,
seeds 20261222, 20261223 and 739972 (the run day's ordinal), 4,000 worlds a cell; output
`artifacts/mc_cl1085_wiring/run_20261222.json`. **VERDICT GREEN**: CB1, CB2, CC1 and CC2 hold on
every cell of every seed. B1's removal of the stop was read from the shipped code at run time
(both `orders_to_cancel` and `DeadMan.plan` removed it).

### 5.1 Arm B — the cancel paths (crossings per cell about 3,100 at d = 0.02, 2,200 at 0.05)

| cell (d, episodes, length) | unprotected crossings B1 / B2 / B3 (three seeds) | p95 beyond stop, bps, B1 / B2 / B3 (seed 20261222) | B2 fills during a halt |
|---|---|---|---|
| 0.02, 1, 6 h | 63, 42, 41 / 0 / 16, 8, 10 | 32 / 31 / 32 | 25-28 |
| 0.02, 1, 24 h | 95, 124, 92 / 0 / 32, 44, 28 | 32 / 31 / 32 | 64-85 |
| 0.02, 4, 6 h | 115, 105, 120 / 0 / 43, 47, 54 | 33 / 31 / 32 | 81-98 |
| 0.02, 4, 24 h | 328, 326, 347 / 0 / 163, 169, 182 | 47 / 31 / 33 | 304-324 |
| 0.05, 1, 6 h | 33, 34, 45 / 0 / 8, 8, 5 | 24 / 24 / 25 | 18-19 |
| 0.05, 1, 24 h | 70, 88, 73 / 0 / 22, 33, 29 | 29 / 24 / 26 | 55-71 |
| 0.05, 4, 6 h | 86, 108, 82 / 0 / 38, 54, 33 | 29 / 24 / ~~27~~ 26 | 67-90 |
| 0.05, 4, 24 h | 263, 278, 263 / 0 / 124, 139, 113 | 68 / 24 / 30 | 243-266 |

The sequenced door refused 0 sells in every cell; the P-door-unseq plant was refused 90-550
times a cell.

**Read honestly.** B2 leaves no crossing bare; B1 leaves ~~1-11%~~ 1.3-12.7% bare, more as halts get longer and
more frequent. **The p95 loss advantage is material only in the frequent-and-long cells** (B1
47-75 bps against B2's 24-32 at 4 episodes of 24 h); in the ~~rare~~ other cells the difference is ~~0-2~~ 0-5.4 bps,
because only ~~1-3%~~ 1.3-4.9% of B1's crossings are bare and the p95 sits in the stop's own overshoot. CB1 held
(strictly less) in every cell, but at ~~0-2~~ 0-5.4 bps it would not survive a materiality bar, and none
was pre-registered. So the case for B2 rests on the bare count and the worst case, not on the
p95. **B2's price**, reported not judged: 18-324 stop fills a cell happen while the bot is halted,
i.e. a sell the halted bot did not decide. Each is a risk-reducing sell at the strategy's own
level, the kind FIA §1.5 allows during a halt (F268 note Q3).

### 5.2 Arm C — the restart (452-792 restarts with the stop resting, a cell)

| cell (d, q) | C1 refused sells (three seeds) | C1 believed-protected-but-bare hours | C2 refused / bare | C2 blocked hours |
|---|---|---|---|---|
| 0.02, 0.01 | 20, 25, 31 | 462, 94, 389 | 0 / 0 | 7, 8, 8 |
| 0.02, 0.05 | 20, 14, 33 | 2,338; 1,956; 1,252 | 0 / 0 | 7, 12, 9 |
| 0.05, 0.01 | 23, 27, 25 | 442, 295, 465 | 0 / 0 | 13, 20, 18 |
| 0.05, 0.05 | 24, 25, 19 | 4,189; 3,956; 4,881 | 0 / 0 | 12, 10, 17 |

**Read honestly.** C1's refused sells are the stop that filled while we were down (3-7% of
restarts): each is one refusal, and three in a row halt the bot. Its bare hours scale with the
a-priori removal chance q, which no store measures; the refused sells do not depend on q. C2's
cost is a blocked hour at 2% of restarts, by construction of the stated chance.

### 5.3 What the results do to each recommendation (§3.3, applied as written)

* **B2 stands.** Not overturned: zero bare crossings, p95 below B1 in every cell (materially only
  in the long-halt cells), the sequenced door never refused.
* **C2 stands.** Not overturned.
* **A, D, E, F** were not simulated (§3.3) and stand on §1 and §2.

**Agreement:** the three legs agree on B and C: the code (§1.0) shows today's paths remove a
booked stop and a restart has no stop state to read; the sources (K7, V3, V4) say the stop holds
the balance and the venue can be asked by our id; the simulation shows B2 and C2 remove the bare
and refused cases. They **disagree** on how much B matters: the simulation finds the p95 gain
immaterial unless halts are long and frequent, which no store measures (LiveBot has not run since
2026-05-01: `data/live_state.json` `saved_ts`, measured in `research/cl1085/measure_step1.out.txt` M1). On A the sources disagree with each other (G1 against a bare flag; G2-G5 for a
managed switch; ~~G6 finds no measured effect~~ G6 a non-significant 400%+ rise in defects, §6) and no leg measures it.

### 5.4 Grade index (section 2's B-graded sources, grade first; no source reaches A)

| Grade | Source | Seller named |
|---|---|---|
| B | V1 Kraken REST AddOrder | Kraken sells exchange services |
| B | V2 Kraken WebSocket v1 addOrder | Kraken |
| B | V3 Kraken REST OpenOrders / QueryOrders | Kraken |
| B | V4 Freqtrade code and stop-loss docs | none directly (open-source project) |
| B | V6 PostgreSQL WAL documentation | none directly (free software) |

*Dated note, 2026-12-22 (session A9; found by `tools/verify_claims.py`, record
`research/R-CL1085-1-four-steps.verify.json`):* three figures in §5.1 were wrong and are struck
above. (1) The B1-minus-B2 p95 gap outside the frequent-and-long cells ranges 0.0-5.4 bps across
the three seeds (largest: seed 20261222, d = 0.05, 1 episode of 24 h), not 0-2; inside the
frequent-and-long cells it is 15.4-49.3 bps. Recomputed from the record by reading every
`arm_b` cell's `p95_beyond_stop_bps`. (2) Seed 20261222's B3 p95 at (0.05, 4, 6 h) is 26.3 bps,
not 27: a transcription slip. (3) The LiveBot last-run claim now cites its store. **None changes
a criterion or a recommendation**: CB1 is a strict inequality and held; the reading that the p95
gain is small outside long, frequent halts stands, at up to 5.4 bps.

*Dated note, 2026-12-22, same day (session A9; the second `tools/verify_claims.py` run):* B1's
bare share of crossings is 1.3-4.9% outside the frequent-and-long cells and 10.5-12.7% inside
them (unprotected_crossings.B1 / triggered.B1, every `arm_b` cell of the record), not 1-3% and
1-11%; both struck above. The reading and the recommendation are unchanged.

## 6. Step 2, raw-byte pass — every quote compared with the source's own bytes (2026-12-22)

*Dated addition, 2026-12-22 (session A9; asked by amos-assistant under FIX_DRILL's 2026-12-22
addition, addendum 1833):* §2 said every quote was "as it returned it and is not yet compared
with the raw bytes", and the R1 record read all 12 rows SUMMARY-ONLY. This pass closes that.

**Method.** Each source was fetched raw with curl into a scratch folder of its own (never
committed: untrusted bytes). HTML was stripped with Python's `html.parser` (the raw text was also
searched, for pages that carry their content in a script bundle); the PDF was read with pypdf.
Each quote and its source were normalised the same way (case, runs of whitespace, curly quotes
and dashes, backticks) and the quote looked for as a substring.
Script: `research/cl1085/check_quotes_raw.py`; output: `research/cl1085/check_quotes_raw.out.txt`.
**Result: 30 of 30 quotes VERBATIM.** The paragraph locators of G1 (¶13, ¶15, ¶27, ¶9(D)) were
checked in the PDF's text: each quote follows its paragraph number.

| # | URL fetched raw | bytes | sha256 (16) |
|---|---|---|---|
| G1 | https://web.archive.org/web/2022id_/https://www.sec.gov/litigation/admin/2013/34-70694.pdf (sec.gov refuses an undeclared client; declaring one needs a contact email, not sent) | 98,373 | 40e89727336e4adc |
| G1 | https://web.archive.org/web/2022id_/https://www.sec.gov/Archives/edgar/data/1569391/000119312513401173/d613486dex101.htm | 92,804 | 1793afe4c9982eda |
| G2 | https://ar5iv.labs.arxiv.org/html/1907.06157 | 409,104 | 175c64a0a2983c4b |
| G3 | https://sre.google/sre-book/release-engineering/ | 64,388 | 0b537c19afa5255d |
| G4 | https://sre.google/workbook/canarying-releases/ | 80,800 | 2129ec6fefdb7807 |
| G5 | https://martinfowler.com/articles/feature-toggles.html | 79,854 | d4e1a56d2d8c96cd |
| G6 | https://ar5iv.labs.arxiv.org/html/2007.05760 | 337,098 | 625def4e6e55de3e |
| V1 | https://docs.kraken.com/api/docs/rest-api/add-order | 404,678 | 3a87bd7c7d59577d |
| V1 | https://docs.kraken.com/api-reference/trading/add-order.md | 21,406 | 42a0c28be861c7d4 |
| V2 | https://docs.kraken.com/api/docs/websocket-v1/addorder | 295,974 | 4ff5b1837a1a1ee1 |
| V3 | https://docs.kraken.com/api/docs/rest-api/get-open-orders | 383,596 | 85774c2d802d20e0 |
| V3 | https://docs.kraken.com/api/docs/rest-api/get-orders-info | 382,240 | b6487a069a36c4bc |
| V4 | https://raw.githubusercontent.com/freqtrade/freqtrade/develop/freqtrade/freqtradebot.py | 123,399 | c1b31595d47dde3a |
| V4 | https://www.freqtrade.io/en/stable/stoploss/ | 68,619 | 71d7be50af42c76e |
| V5 | https://forum.fixtrading.org/t/states-of-orders-after-system-failure/5097 | 36,923 | 66a6553d3e6e178d |
| V6 | https://www.postgresql.org/docs/current/wal-intro.html | 16,633 | f2d0e356a5b6e2f0 |

~~**One quote was verbatim but MISATTRIBUTED, and is struck in §2.1 and §2's last list (G6).** In
the paper, *"could not observe a statistically significant difference"* is said of the
**frequency of branch merges**, not of defects.~~ (retracted the same day: see the dated note at the end of this section) What G6 says of defects, read in full this pass
(the threats section included, which §2 had not read):
* Finding 5: *"We could not observe a statistically significant difference in the normalized
  number of defects after adopting feature toggles. However, the mean and median normalized
  number of defects have increased by more than 400%."*
* Finding 7: *"We could not observe a statistically significant increase in the normalized time
  needed to fix defects after adopting feature toggles. However, we could observe a medium effect
  size and an increase of 381% in the median."*
* Threats to validity: the keyword defect classifier, checked on 100 hand-labelled issues, had
  *"an accuracy of 77%"*, *"a precision of 68% and a recall of 53%. These numbers show that our
  conclusions should be considered with care."*
* Related work links the rise to *"inappropriate control of toggle debt"*.

**What this changes.** G6 is no longer neutral: it **argues against toggles**, as a large
point estimate that is not significant, measured with a weak defect classifier, in open source.
It does not overturn Part A's recommendation, which already carries the control G6's authors
name (a single switch, **removed once settled**, §3.1 from G2 C2). It strengthens the kept
break: the one quantitative source leans against shipping behind a switch, and the removal step
is not optional.

**Read in full this pass, as asked.** V4's last 23,399 characters (functions `_notify_exit` to
`get_valid_price`). They add one passage that bears on E3: before an exit Freqtrade runs
`# First cancelling stoploss on exchange ...` then `self.cancel_stoploss_on_exchange(trade, ...)`,
the same cancel-before-sell order E3 rules; and `# Don't cancel stoploss in recovery modes
immediately`. The V4 docs quote holds only when its condition holds: the full sentence begins
*"If stoploss_on_exchange is enabled and the stoploss is cancelled manually on the exchange"*.

**Still NOT USED** (full text not reached; DOIs on Hussain's request file per amos-assistant):
ARIES (10.1145/128765.128770), Rahman et al. MSR 2016 (10.1145/2901739.2901745), Rahman et al.
EMSE 2019 (10.1007/s10664-018-9639-0).

*Dated note, 2026-12-22, same day (session A9; raised by the R1 re-run, `tools/refetch_check.py`,
which read the G6 quote as a defects passage and flagged the strike as conflicting):* **the
"misattributed" finding above is RETRACTED.** The fragment *"could not observe a statistically
significant difference"* occurs in G6 more than once: in the introduction it is said of the
frequency of branch merges, and it also opens Finding 5, *"We could not observe a statistically
significant difference in the normalized number of defects after adopting feature toggles."* My
raw-text search found the introduction's occurrence first and stopped there. §2.1's quote was
correctly placed as a defects finding (its locator "§4.3.1" is the R1 extractor's and is not
re-checked here; Finding 5 is the locator checked in the bytes). **What stands from the raw pass
is the omission, not a misattribution:** §2.1 quoted Finding 5's first sentence without its
second, *"However, the mean and median normalized number of defects have increased by more than
400%"*, and without the threats section's 68% precision and 53% recall. So §2.1's "Bears on" cell
stays struck: G6 leans against toggles as a large, non-significant point estimate on a weak
classifier, and the reading in "What this changes" above is unchanged. The step-of-the-drill
skipped (drill step 23): R4 step 2-3, reading a source's provenance AND ITS SCOPE, applied to my
own correction: one substring hit was taken as the passage.

## 7. Step 1 RETURNED — stop-hunting broken on our own data (2026-12-22, A9)

*Dated return, 2026-12-22. Nothing above is changed or withdrawn; this section adds the break
the first four steps did not test.* **Four-step: step 1 of 4 (returned; steps 2-4 to follow, each
its own dated return).**

**Why it is back.** R-CL1085-1 was NOT ruled. Hussain, verbatim, relayed by amos-assistant
2026-12-22: *"but by the game theory logic, what if the other party is manipulating the market
to hit our stop losses?"* Sections 1-6 broke the wiring (when it sends, what cancels it, where a
restart reads it) and never broke the STOP LEVEL against an adversary. That is the gap.

**Measurement:** `research/cl1085/stop_hunt_step1.py`, output `stop_hunt_step1.out.txt`,
derived from data: `data/cache/binance_ohlcv/BTC-USD_CC_15m.csv` and `XRP-USD_CC_15m.csv`
(Binance public klines, OHLC, to 2026-12-20 and 2026-12-18), read-only. One long entry per day at
the 00:00 UTC hourly close, horizon 240 h (F268's strategy exit), levels E3 would carry: 75 bps
(`trend_breakout_v1`'s floor), 113 bps (`mean_reversion_v2`), the ATR level `trend_breakout_v1`
declares (max(75, ATR20/close)), 1.5×ATR, and F268's 2% and 5%. "Hunted" = the stop is pierced
and the price trades back to the ENTRY within 4 h, the strong form of a stop run. Every parameter
is chosen a priori, stated in the script's header.

**Data gaps, stated (R4 (c): they explain the absence of a measurement, never a value).** (1) The
series is a PROXY: a Binance wick is not a Kraken wick (`testing/proxy_fidelity.py` is the
owner of that distance; not measured here). (2) No minute OHLC is cached (the 1m file holds
closes for five days), so 15 minutes is the finest wick grain. (3) **Kraken's index price is not
cached anywhere**, so the index-trigger option is NOT measured on our data.

### 7.1 What the venue shows, from Kraken's own pages (read 2026-12-22)

- **An untriggered stop is NOT visible to other traders.** support.kraken.com, "Other order
  options" (article 7987518770708, updated 2026-12-14): *"Trigger order types (i.e. stop-loss,
  take-profit and trailing-stop) are not placed into the visible book until their trigger
  conditions are met."* The L3 guide (docs.kraken.com/exchange/guides/general/l3-data.md):
  *"The Level 3 feed shows orders **resting** in the visible order book"*, and its exclusion list
  names *"Untriggered stop-loss and take-profit orders."*
- **The venue holds it** (it is the party that triggers it). No page read says who inside the
  venue can see it. That is silence, not an answer (R4 (b)).
- **The trigger signal.** AddOrder (docs.kraken.com/api/docs/rest-api/add-order): `trigger` is
  `index` or `last`, *"default: last"*; *"the last price will be used as fallback reference price
  during connectivity issues with external index feeds."* The support page's own example (an
  index-triggered ETH stop-limit): *"if any sudden price move was experienced on Kraken only,
  leading the price to fall below 1,650 while the prevailing market price was above, this "index
  based" stop limit order would not be triggered."* Neither page defines the index's composition
  (it points to a "price terminology" article, not read) or says anything on stop slippage.

So an outside party cannot SEE our stop. A stop run against us would have to be a run against
where stops are LIKELY to be (Osler's round-number clustering), or a venue-side act, or a
market-wide sweep that hits everyone.

### 7.2 What our data shows (2023-01-01 on; the full history agrees in sign on every line)

| BTC, 2023 on (1,439 entries) | triggered | hunted (back to entry ≤ 4 h) | NULL, same bars shuffled: hunted | stop vs hold, mean | hunted ones vs hold |
|---|---|---|---|---|---|
| 75 bps | 0.892 | 0.439 | — | 67.4 bps | 149.2 bps |
| 113 bps | 0.849 | 0.299 | 0.642 | 54.7 bps | 155.5 bps |
| ATR (tb_v1) | 0.885 | 0.406 | 0.658 | 66.7 bps | 145.5 bps |
| 1.5×ATR | 0.876 | 0.367 | 0.482 | 77.8 bps | 182.0 bps |
| 200 bps | 0.749 | 0.131 | — | 52.5 bps | 264.8 bps |
| 500 bps | 0.431 | 0.027 | — | 47.4 bps | 818.1 bps |

XRP (2023 on, 1,437 entries) has the same shape and is worse at every tight level: at 113 bps,
triggered 0.916, hunted 0.437 (null 0.744), stop vs hold 110.0 bps; at 75 bps hunted 0.621.

**Each option, broken alone.**

- **The threat itself, against a null.** A protective stop at E3's own levels (75-113 bps) is
  touched on 85-95% of entries within 240 h, and 30-62% of those touches are full reversals within
  4 h. The cost is real: a hunted stop costs 145-310 bps against holding. **But a sequence-free
  null (the same 15m bars in a random order, seed 20261222) is reversed MORE often (0.64-0.76),
  not less.** On our data a pierce is followed by CONTINUATION more often than chance, which is
  Osler's cascade (stops trigger more selling), not a planted reversal. The null is crude (it
  breaks volatility clustering too), so this is a reading against systematic stop runs at our
  grain, not proof that none happen.
- **Round numbers (Osler's clustering).** Stops sitting in the 0.30% just below a round level
  (BTC multiples of 1,000; XRP of 0.10) are hunted LESS, not more: BTC 113 bps 57/214 (0.27)
  inside the band vs 308/1,007 (0.31) outside; XRP 20/62 (0.32) vs 556/1,255 (0.44). On these
  coarse levels at a 15m grain, "avoid round numbers" buys nothing measurable. Finer round levels
  (BTC 100s) were not tested.
- **Market-wide sweeps.** Of 365 BTC hunted triggers at 113 bps, 288 (0.789) fall in a 15m bar
  where XRP also dropped at least 56.5 bps. The base rate for any BTC bar that fell 113 bps or more
  is 0.968. The pierces that hit us are overwhelmingly market-wide moves that hit every holder,
  slightly less so than an ordinary large drop.
- **A volatility-scaled level (1.5×ATR).** Hunted 0.367 against 0.299 for 113 bps (BTC) and
  0.354 against 0.437 (XRP), and the cost against holding is not lower (77.8 vs 54.7 bps BTC; 104.0
  vs 110.0 XRP). Not better on this break.
- **A wider level.** This is the one lever that moves the hunted rate a lot: BTC 0.299 → 0.131 →
  0.027 from 113 to 200 to 500 bps; XRP 0.437 → 0.252 → 0.060. It trades frequency for size: each
  hunted stop at 500 bps costs 818 bps (BTC). The level is the strategy's declared `stop_bps`
  (E3's "no stop rule, no live entry"). Moving it is a strategy change, not a wiring choice.
- **A confirmation rule (1h close beyond the level, bot-managed).** Trigger rate 0.79 vs 0.85
  (BTC, 113 bps). The exit lands a median 25.7 bps beyond the level, p95 156.8 (XRP 31.9 / 207.8).
  Cost against holding is 56.0 vs 54.7 bps for BTC (no gain) and 96.4 vs 110.0 for XRP (14 bps
  gain). **Its break is the one E3 exists for: it needs the bot alive.** A dead bot holds no stop
  at all (section 1.0: the dead-man and the host's blind windows), so it re-opens what E3 closed.
- **Stop-limit instead of stop-market.** It caps the fill. Its break is non-fill when the price
  gaps through the limit. At our 1h grain, the confirmation exits overshoot the level by p95
  157-208 bps at 113 bps, and F268's minute measurement (its note §6.1) put a venue stop's minute
  overshoot at p95 247-352 bps. A stop-limit tight enough to bind would go unfilled exactly in the
  fast moves the stop is for. Measured as a range, not a rate: we hold no order-book data.
- **Index trigger instead of last.** UNMEASURED on our data (no index series). By Kraken's own
  example it ignores a Kraken-only wick, which is the one wick a venue-local hunter could make. It
  falls back to last during index-feed outages. On 7.2's market-wide reading, about 79% of the
  pierces are not Kraken-only, so the index would not have spared most of them.
- **The honest null.** Our stop cannot be seen. Exposure is zero today (section 1.0), and the
  sizes T2 would trade are retail. Nothing here measures a party able to see our order (the
  venue). What the data does show is that the stops which reversed were mostly hit by
  market-wide moves.

**What step 1 hands step 2.** Read in full: Osler (2003, *Journal of Finance*; 2005, *Journal of
International Money and Finance*) on stop clustering and cascades, and the literature on
liquidity sweeps, stop runs, and venue-side order visibility. Then check two things against it:
the cascade reading in 7.2 and the "hunted less at round numbers" result. The paywalled ones go to
amos-assistant by DOI.

## 8. Step 2 RETURNED — the stop-hunting literature, full text, graded, quotes checked raw (2026-12-22, A9)

*Dated return, 2026-12-22.* **Four-step: step 2 of 4 (returned).** Every quote below was compared with its
source's own bytes on 2026-12-22 (`research/cl1085/check_quotes_step2.py` for the HTML sources, fetched raw,
tags stripped, compared verbatim; the Osler .doc's raw bytes compared directly): **21 of 21 verbatim**. The sha256
prefix of the bytes read is given per source.

| Grade | Source (version read; sha256 of bytes) | Verbatim quote | Bears on §7 | Scope |
|---|---|---|---|---|
| A (published JIMF 24(2) 2005; the version read is the March 2003 working paper, not checked against the journal text) | Osler, "Stop-Loss Orders and Price Cascades in Currency Markets", Brandeis working version, https://icmaif.soc.uoc.gr/Year/8conf/docs/Osler-Price%20Cascades-03-03.doc (72a19ecedf1ff53e); journal DOI 10.1016/j.jimonfin.2004.12.002 | §I.A: *"executed stop-loss sell orders tend to cluster at rates just below round numbers"*; Conclusions: *"the response of exchange rates to stop-loss orders is larger, and lasts longer, than the response to take-profit orders"*; §IV.B: *"the average exchange-rate movement upon crossing a round number remains statistically significant for at least two hours"* | SUPPORTS (i): a crossing CONTINUES (a cascade), it does not reverse | USD-DEM, USD-JPY, USD-GBP minute quotes, NY hours, 1996-1998; RBS order book Aug 1999-Apr 2000 (9,655 orders); within 0.01% of round numbers |
| same | Osler, same working version, https://icmaif.soc.uoc.gr/Year/8conf/docs/Osler-Price%20Cascades-03-03.doc (72a19ecedf1ff53e) | §I: it does *"not intend to suggest that these orders are the only cause, or even the primary cause, of large, rapid exchange rate moves"* and *"statistical analysis cannot prove that the connection is causal"*; endnote: *"participants sometimes intentionally trigger a series of stop-loss orders"* (market lore, no evidence given) | ARGUES THE OTHER WAY on its own cause: hunting is reported as lore | as above |
| regulatory, ungraded (settled, neither admitted nor denied) | NYDFS press release, Credit Suisse consent order, 2017-11-13, https://www.dfs.ny.gov/reports_and_publications/press_releases/pr1711131 (145386a7f9653242) | *"approximately 31,000 limit orders and 41,000 stop-loss orders that may have been a source of profit through front running"*; an algorithm *"designed to front-run clients"* | the documented hunting was by the party HOLDING the stops (§7.1's venue-side case) | FX eFX platform, 2010-2013 |
| regulatory, ungraded | FCA press release, five banks fined, 2014-11-12, https://www.fca.org.uk/news/press-releases/fca-fines-five-banks-%C2%A311-billion-fx-failings-and-announces-industry-wide (06b260ba2558a901) | traders *"attempted to manipulate fix rates and trigger client "stop loss" orders"* | same: dealers who could see client stops | G10 spot FX, 2008-2013 |
| E (unreviewed preprint; sells nothing) | Garcia Seuma, arXiv 2608.03616, https://arxiv.org/html/2608.03616 (9de0c616062ca50b) | *"ran deeply subcritical"*; *"not a slow chain reaction but an exogenous front-loaded sweep"* | SUPPORTS (iii): crypto cascades are market-wide, exogenously triggered sweeps | Hyperliquid + Binance perpetual liquidations, 7 events, 2022-2025 |
| E (unreviewed preprint) | Garcia Seuma, arXiv 2607.27070, https://arxiv.org/html/2607.27070 (2c4fee385064c8a7) | *"The proximate trigger was exogenous"* | SUPPORTS (iii) | Binance BTCUSDT perpetuals, 1m klines |
| E (unreviewed preprint) | Jung & Lee, arXiv 2610.34787, https://arxiv.org/html/2610.34787 (b78656cbb28745d3) | round levels *"attract more liquidity but do not exhibit longer depth-adjusted durations"* | ARGUES THE OTHER WAY on round-number lore: round-level effects are mechanical depth | five Nasdaq stocks, 2025, top of book; no stops |
| C (secondary, reproducing GDAX's statement) | TechCrunch, 2017-06-24, GDAX ETH flash crash, https://techcrunch.com/2017/06/24/coinbase-is-reimbursing-losses-caused-by-the-ethereum-flash-crash (119295e6e3e3cbc1) | one sell order *"caused 800 stop loss orders and margin liquidations"*; *"no indication of wrongdoing"* | a VENUE-LOCAL cascade does happen in crypto (the one an index trigger would ignore) | one venue, one event |
| venue's own docs | Kraken support "Other order options", https://support.kraken.com/articles/7987518770708-Other-order-options (0e39f31ecab062db); L3 guide https://docs.kraken.com/exchange/guides/general/l3-data.md (419f55d8f8001315); AddOrder https://docs.kraken.com/api/docs/rest-api/add-order (3a87bd7c7d59577d) | as quoted in §7.1, each re-checked raw | visibility and trigger choice | Kraken spot, read 2026-12-22 |

**NOT USED (full text not reached; DOIs to amos-assistant for request, Crossref-checked before the ask):** Osler
2003, *Journal of Finance* 58(5), 10.1111/1540-6261.00588; Osler 2005, *JIMF* 24(2), 10.1016/j.jimonfin.2004.12.002;
Cong, Li, Tang & Yang, "Crypto wash trading", *Management Science*, 10.1287/mnsc.2021.02709; Griffin & Shams 2020,
*Journal of Finance*, 10.1111/jofi.12903; Urquhart 2017, "Price clustering in Bitcoin", *Economics Letters* 159;
the FCA final notices and the NYDFS consent order (PDFs did not decode).

### What the full texts change against step 1

* **(i) the cascade reading stands, and now has its primary source.** Osler measures continuation after a level
  is crossed, larger and longer for stops than for take-profits, over hours. §7's null (more reversal when
  sequencing is destroyed) is the same finding on our data.
* **(ii) "hunted less at round numbers" is not contradicted.** Osler puts stop-sell clusters just below round
  numbers and predicts CONTINUATION through them, not a reversal back to entry, which is what §7 counted as
  "hunted". Her grain (0.01%, FX) is far finer than ours (0.30% band, BTC 1,000s). No crypto source tests it.
* **(iii) market-wide is supported** by the crypto cascade papers (exogenous, front-loaded sweeps).
* **The one documented form of stop hunting is by a party that SEES the stops** (NYDFS, FCA: dealers holding
  client orders). Kraken does not show an untriggered stop to other traders (§7.1); the venue holds it. So
  the material threat to us is venue-side, not other traders, and no option in §7 changes what the venue
  sees: only NOT resting a stop at the venue does (the confirmation rule, a bot-held stop), which re-opens the
  dead-bot gap E3 closed.
* **Nothing measured compares stop-market with stop-limit, or last with index triggers**, peer-reviewed or
  practitioner (searched; vendor mark-price pages refused fetch). Index vs last is grade E: worth
  pre-registering once a Kraken index series is cached.

## 9. Step 3 RETURNED — the recommendation restated, with the trigger and the level (2026-12-22, A9)

*Dated return, 2026-12-22.* **Four-step: step 3 of 4 (returned).** Sections 3.1-3.3 stand except where this section
says otherwise.

**FIRST, IN PLAIN WORDS.** Other traders cannot see a stop we rest at Kraken (§7.1, Kraken's own pages). Every
documented case of stop hunting was done by someone who COULD see the stops: dealers holding their clients'
orders (§8, NYDFS 2017, FCA 2014). So the real threat to a resting stop is the venue itself, or a market-wide
sweep that hits every holder. No resting-stop option (trigger signal, order type, level) changes what the venue
sees. The only way to hide the stop from the venue is not to rest it there (a bot-held stop), and that removes
the protection exactly when the bot is down, which is the gap E3 was ruled to close. On our data the stops that
reversed were mostly hit by market-wide moves (§7.2), and a pierce is followed by continuation more often than
chance, which is the cascade Osler measured, not a planted reversal (§8).

### 9.1 Two new parts, added to A-F

* **Part G — the trigger signal.** G1 `last` (Kraken's default): the stop triggers on a Kraken-only move,
  including a venue-local cascade like GDAX's 2017 ETH crash (§8, grade C). G2 `index`: a Kraken-only move does
  not trigger it (Kraken's own example, §7.1); it falls back to last during an index-feed outage; the index's
  composition is not stated on the pages read.
* **Part H — the level.** H1 the strategy's declared `stop_bps`, unchanged (E3's "no stop rule, no live entry").
  H2 shift a level that falls just below a coarse round number. H3 a volatility-scaled level. H4 a wider floor.
  H5 a bot-held confirmation (close beyond the level) in place of, or behind, a wider resting stop.

### 9.2 The recommendation, A to H, each with its reason

* **A — A3 + A1, unchanged** (§3.2): the switch OFF refuses every live entry; ON is Hussain's act.
* **B — B2, unchanged** (§3.2; step 4's arm B GREEN, §5.1): a halt, a suspension and the dead-man spare the
  resting stop.
* **C — C2, unchanged**: a restart reads the stop's state from the venue.
* **D — D1, unchanged**, with the signal strategies' missing venue stop as its own row.
* **E — E1, unchanged**; **F — F1, unchanged.**
* **G — G2, `index`, with the stop-loss (market) order type.** **Reason:** it removes the one hunting route
  a venue-local actor controls (a Kraken-only wick) at no cost measurable on our data, because a market-wide
  pierce triggers it either way. Stop-limit is NOT recommended: a limit tight enough to cap the fill goes
  unfilled in the fast moves the stop exists for (§7.2: 1h overshoot p95 157-208 bps at 113 bps; F268 §6.1
  minute p95 247-352). **Kept breaks:** the index's composition is undocumented in what we read; it falls back
  to `last` during an index outage; and an index can lag, triggering later and further through the level.
  What the index spares on Kraken is measured in step 4 (arm G), not assumed.
* **H — H1, the strategy's own level, unchanged by this wiring.** **Reason:** nothing in §7 that is a wiring
  choice lowers the pierce rate. Round-number avoidance (H2) and volatility scaling (H3) did no better on our
  data. Only a wider level (H4) does, and it trades frequency for size (818 bps per hunted stop at 500 bps,
  BTC). The level is a strategy's declared rule, so choosing it is a strategy act. H5 re-opens the dead-bot
  gap. **Logged as its own row, not decided here:** the live strategies' declared levels (75-113 bps) are
  pierced on 85-95% of entries within 240 h on the proxy (§7.2), which their owners should see.

### 9.3 What step 4 must be able to overturn (a FRESH test; step 1's assets and readings are not reused)

* **R1, the cascade reading.** On assets step 1 never looked at (ETH-USD and SOL-USD, Binance 15m OHLC, 2023 on,
  the same entries, level and null as §7), the hunted rate must be BELOW the shuffled-bar null's on both. If it
  is not, "a pierce continues more than chance" falls, and H must be re-asked with the confirmation (H5) and
  the wider level (H4) as live options.
* **R2, round numbers.** On ETH (round 100) and SOL (round 10), the in-band hunted rate is not above the
  out-of-band rate. If it is above on either, H2 is re-opened.
* **R3, market-wide.** Of ETH's and SOL's hunted pierces, at least 70% fall in a 15m bar where BTC also dropped
  at least half the stop distance. If under 70% on either, G2's "costs nothing measurable" is re-examined.
* **G, venue-local pierces, measured on Kraken's own prices.** Over the last 720 Kraken hourly bars (Kraken's
  public OHLC, about 30 days, fetched once and saved) against Binance's 1h bars for the same hours: of the
  hourly entries whose stop at 75 and 113 bps is pierced on Kraken, the share NOT pierced on Binance in the same
  hour (what an index of several venues would likely have spared). Descriptive, with its N stated; a share
  above 20% makes G2 material; at or below, G2 stands as a free guard.

## 10. Step 4a (fresh) — pre-registration, committed before the gate script (2026-12-22, A9)

**Simulation leg:** scripts/mc_cl1085_stop_hunt.py

**Gate:** `scripts/mc_cl1085_stop_hunt.py`, committed ALONE after this section, then run once for the record
(`py -3.14 scripts/mc_cl1085_stop_hunt.py`); its plants once each and seen RED. Read-only over the live tree's
caches, plus ONE fetch of Kraken's public OHLC (`api.kraken.com/0/public/OHLC`, pair XBTUSD and XRPUSD,
interval 60, the latest 720 bars), saved under `research/cl1085/kraken_ohlc_60_<pair>.json` with its sha256 and
fetch date, and committed with the results; a re-run reads the saved file, never the network. Seeds: the
shuffled-bar null at 20261222 (fixed) and 20261223 (fresh). Deterministic otherwise.

**Fresh data (no reuse of step 1's assets or readings):** `data/cache/binance_ohlcv/ETH-USD_CC_15m.csv` and
`SOL-USD_CC_15m.csv`, from 2023-01-01; BTC's 15m file only as the market-wide reference in R3.

**Parameters, each with its basis (R1):** entries, horizon, the "hunted" definition, the 113 bps level and the
null are §7's (step 1's a priori values), kept so the readings compare. Round levels: ETH multiples of 100, SOL
multiples of 10, band 0.30% (chosen a priori: the coarse level at about 2-4% of price, as BTC's 1,000 and XRP's
0.10 were). Market-wide: BTC's same-bar low at or below half the stop distance from its previous close (§7's
rule). G: hourly entries at every Kraken bar close in the saved window, stops at 75 and 113 bps, a 24-bar
horizon (chosen a priori: a day, short enough that 720 bars give hundreds of entries).

**Criteria (each per asset, per seed; never pooled):**
* **R1** hunted rate < the shuffled-bar null's hunted rate, on ETH and on SOL, at both seeds.
* **R2** the in-band hunted rate ≤ the out-of-band hunted rate + 0.05 (a priori tolerance for small in-band N;
  the in-band N is printed), on ETH and on SOL.
* **R3** ≥ 0.70 of hunted pierces coincide with BTC's same-bar drop, on ETH and on SOL.
* **G (descriptive, with N):** of entries pierced on Kraken within 24 h, the share not pierced on Binance in the
  same hours, per pair and level. Above 0.20 makes G2 material; at or below, G2 stands as a free guard. G does
  not decide GREEN/RED.
GREEN = R1, R2 and R3 hold on both assets (exit 0); any failing reads RED (exit 1) and §9.3 says what it overturns.

**Plants, each must read RED:** `--plant-reversal` (a reversal planted after every pierce: the bars following each
first pierce are reflected back to the entry within 4 h, so the hunted rate exceeds the null and R1 fails);
`--plant-round` (the in-band pierces are all made to reverse, so R2 fails); `--plant-local` (ETH's hunted pierce
bars are de-correlated from BTC by pairing each with a random BTC bar, so R3 fails).

## 11. Step 4c (fresh) — results, against the pre-registration ad6033fa (2026-12-22, A9)

*Dated return, 2026-12-22.* **Four-step: step 4 of 4 (returned).** Gate `scripts/mc_cl1085_stop_hunt.py`, committed
alone at 3238e8c8. Record: `artifacts/mc_cl1085_stop_hunt.json` (**RED**); plants: `..._plant_reversal.json`,
`..._plant_round.json`, `..._plant_local.json`, each RED on its own criterion. Kraken OHLC saved once at
`research/cl1085/kraken_ohlc_60_XBTUSD.json` (sha256 4fa69373f333fdf1) and `..._XRPUSD.json` (d30b8f595a40cf0c),
fetched 2026-12-22T17:32:40Z.

**Disclosed, a look before the record.** The gate was first run once before its commit landed: the commit was
refused for a raw `open()` write of the Kraken file, then landed with that write through `write_record`. That
first run's numbers are identical to the record's (deterministic, same saved file). It is counted as a look,
not hidden. The drill step it skipped is 13's order (gate committed alone, THEN run).

| asset (2023 on, 113 bps) | pierced | hunted | null hunted (20261222 / 20261223) | R1 | in-band / out-of-band hunted (in-band N) | R2 | market-wide with BTC | R3 |
|---|---|---|---|---|---|---|---|---|
| ETH-USD | 1,277 | 0.415 | 0.720 / 0.713 | holds | 0.394 / 0.417 (104) | holds | 0.579 (530) | **fails** |
| SOL-USD | 1,296 | 0.515 | 0.793 / 0.793 | holds | 0.553 / 0.514 (38) | holds | 0.382 (668) | **fails** |

**G (descriptive):** of hourly entries pierced on Kraken within 24 h, the share NOT pierced on Binance in the
same hours: XBTUSD 0.034 (21 of 609) at 75 bps, 0.031 (18 of 576) at 113 bps; XRPUSD 0.036 (21 of 580) at 75 bps,
0.071 (38 of 532) at 113 bps. All at or below 0.20: venue-local pierces are rare on Kraken's own prices in this
window (718 overlapping hours).

### What the results do to the recommendation (§9.3, applied as written)

* **R1 holds on fresh assets: the cascade reading stands.** A pierce continues more than chance, so the
  confirmation (H5) and the wider level (H4) are not re-opened by this test.
* **R2 holds: round-number avoidance (H2) stays closed.**
* **R3 FAILS on both: the "mostly market-wide" reading does NOT generalise past BTC and XRP.** On ETH 42%, and on
  SOL 62%, of the reversed pierces fall in bars where BTC did not drop. They are asset-specific moves. Per §9.3,
  G2's "costs nothing measurable" is re-examined: an asset-specific move is still a move on every venue, so an
  index trigger does not spare it either. What an index spares is a VENUE-LOCAL move, and arm G measures that
  directly on Kraken's own prices: 3-7% of pierces. **G2 stands, restated: a small guard (3-7% of pierces in
  this window), not a free one; its costs (index lag, fallback to last in an index outage) are unmeasured.**
* **The plain-words finding is restated, not withdrawn.** Other traders cannot see the stop, and the
  documented hunts were by parties who could. The stops that reverse are hit mostly by moves that also happen
  on another venue (93-97% on Kraken vs Binance), whether market-wide (BTC, XRP) or asset-specific (ETH, SOL).
  Nothing here measures the venue acting on stops it holds.
* **A-F and H unchanged.** G2 (index, stop-loss market) recommended, with its gain measured at 3-7% and its
  costs unmeasured.

## 12. Step 1 RETURNED AGAIN — every asset class, and the levels a crowd can COMPUTE (2026-12-22, A9)

*Dated return, 2026-12-22. Sections 7-11 stand; this adds the two gaps Hussain named.* **Four-step: step 1 of 4
(returned again; steps 2-4 to follow, each its own dated return).**

**Why it is back.** R-CL1085-1 was NOT ruled. Hussain, verbatim, relayed by amos-assistant: *"this isnt just about
kraken but for all asset classes right? secondly, maybe the institutions cannot se our stops but they can calculate
it ... a lot of retail traders combined make up a relatively substantial number and all they need to do is
calculate stop losses of majority of retail and catch it. im not against using stop losses but i need to know we
are taking the necessary steps address te concer raised. we have to be better than a conventional retail trader
used as a bait."* Two gaps: (1) SCOPE: Part D held the note to LiveBot on Kraken. (2) HIDDEN IS NOT UNPREDICTABLE:
§7 asked whether OUR stop can be seen, never whether the CROWD's stop levels can be computed and swept.

### 12.1 Scope: where a stop rests, who can see it, how a gap fills it, per class

Sources fetched raw (`research/cl1085/scope_sources_step1.py`, output beside it; sha256 per page). Gap fills
measured on our daily stores (`research/cl1085/gap_fill_step1.py`, output beside it).

| class | where a stop rests | who can see it before it triggers | how a gap fills it (our stores, 2015 on; crypto 2023 on) |
|---|---|---|---|
| crypto, Kraken spot | at the venue, as a trigger order (§7.1) | not other traders: *"not placed into the visible book until their trigger conditions are met"* (§7.1); the venue holds it | 24/7, no session gap: 0 of 3,640 daily pierces at 2% opened past the level; the fill risk is the intrabar overshoot (§7.2) |
| US equities and ETFs, IBKR | by exchange: native where the exchange offers the type, else SIMULATED by IBKR. IBKR's stop page (interactivebrokers.com.au/en/trading/orders/stop.php, `f1667b657d5c574f`): *"The broker simulates certain order types (for example, stop or conditional orders) ... simulated order types may be used in cases where an exchange does not offer an order type."* Which US venues accept a native stop: NOT verified (the exchange-listing pages were not read) | a simulated stop sits in IBKR's own system, not on the exchange; IBKR sees it; nothing read says any other party does. Its default trigger for stocks is *"the "Last" method"* (IBKR FAQ, `30a938486f4c42da`), and the trigger method *"only apply to stop orders simulated by IB. If a stop-variant is handled natively, the trigger method specified is ignored"* (TWS API docs, `a793f050602aa05e`). IBKR's own warning on simulated orders lists *"market halts and interruptions"* among the causes of non-execution | **18.5% of pierces at a 2% stop open past the level (19.3% at 5%)**: overnight gaps; a stop-market then fills near the open, a median 50 bps (62 at 5%) and a p95 343 bps (387) beyond the level. LULD bands, trading halts and the opening/closing auctions' treatment of stops: NOT verified from a primary page this step (investor.gov, SEC and FINRA pages refused or moved) |
| EU and Asia equities, IBKR | as above: native or IBKR-simulated per exchange | as above | NOT measured: our EU/Asia stores hold no daily OHLC with opens for the names we trade (only intraday closes); owed in step 4 |
| FX | IBKR: default trigger for *"Forex cash pairs ... is single "bid/ask""* (IBKR FAQ); a retail FX stop rests with the dealer or broker, who sees it (the NYDFS and FCA cases in §8 were dealers trading against client stops they held) | the dealer or broker | **2.1% of pierces at 2% open past the level (3.3% at 5%)**, weekend gaps; when they do, the overshoot is large: median 65 bps (252), p95 832 bps (745) |

**What the scope says.** In crypto the venue holds the stop. In equities a stop is usually IBKR-simulated: IBKR
holds it, and it triggers on IBKR's reading of the last price. In FX the dealer holds it. **In every class the
party that holds the stop can see it,** and in no class does a resting stop protect against a gap: equities gap
past a 2% stop on about one pierce in five.

### 12.2 Are sweeps concentrated at the levels a crowd can compute? Measured, per class

`research/cl1085/crowd_levels_step1.py`, output `crowd_levels_step1.out.txt`. For a long stop at each entry: CROWD
levels (the 20-bar swing low; the round number below; 1%, 2% and 5% from entry; 1, 1.5, 2 and 3 ATR; the prior day's
low; the opening-range low, crypto only). Each is compared with a MATCHED CONTROL: the same statistic at 0.75× and
1.25× the crowd level's distance from the same entry, so a smooth distance effect cancels. Given a pierce, **WICK** =
the pierce bar closes back above the level (the sweep signature); **RECLAIM** = the price regains half the way
back to entry soon after. Classes: crypto (BTC, ETH, SOL, 15m, 2023 on), US equities and ETFs (SPY, QQQ, IWM,
AAPL, MSFT, NVDA, JPM, XOM; daily, 2015 on), FX (8 pairs with daily OHLC, 2015 on).

| level | crypto: wick crowd vs control (z) | US equities | FX |
|---|---|---|---|
| 20-bar swing low | **0.517 vs 0.557 (−8.7)** | 0.484 vs 0.495 (−1.8) | 0.581 vs 0.590 (−1.6) |
| round number | **0.485 vs 0.532 (−8.5)** | 0.474 vs 0.481 (−1.3) | 0.533 vs 0.537 (−1.0) |
| prior day's low | **0.511 vs 0.559 (−7.2)** | 0.488 vs 0.486 (+0.4) | 0.561 vs 0.558 (+0.5) |
| opening-range low | 0.537 vs 0.550 (−2.0) | not measured (daily) | not measured (daily) |
| 1% / 2% / 5% from entry | 0.564/0.567/0.616 vs 0.563/0.565/0.612 (all within ±0.4) | within ±0.4 | −0.3 / −0.4 / **+2.3** |
| 1 / 1.5 / 2 / 3 ATR | all within ±0.5 | all within ±1.1 | −2.1 / +0.5 / +0.4 / −0.5 |

**What it says.** **No crowd level, in any class, shows sweep-and-reverse concentrated ABOVE its matched control,
with one exception: FX at 5% from entry, z +2.3, 1 of 33 comparisons, its reclaim rate LOWER than control.** The
levels a crowd computes from STRUCTURE (the swing low, the round number, yesterday's low) show the OPPOSITE in
crypto: a pierce there closes back above the level LESS often than at a nearby non-crowd level (z −7 to −9), and
reclaims less. When price takes out a structural level it tends to CLOSE through it: stops triggering there add to
the move (§8, Osler's cascade). Retail stops ARE computable and DO cluster, but on our data the market goes through
them; it does not dip and reverse. Equities and FX show the same sign at the structural levels, weaker, at a daily
grain that cannot see an intraday sweep. Levels set by distance (a percent or an ATR multiple from the entry) behave
exactly like their controls: a crowd that enters at different times has no common level there.

**Caveats stated with it.** (a) Entries overlap (every 4 h in crypto, every day in equities and FX), so pierces are
not independent and the z values overstate their significance; 33 comparisons carry no multiplicity correction.
Step 4 must use non-overlapping or block-bootstrapped entries. (b) Crypto is a Binance proxy. (c) Equities and FX are
daily: an intraday sweep that reverses inside the day reads as a wick but cannot be timed, and the opening range is
unmeasured there. (d) The "crowd" is assumed to use these heuristics; nothing measures where real retail stops sit.

### 12.3 The "better than the bait" options, each broken alone, and against the dead-bot gap

* **Offset the stop beyond the nearest crowd cluster by a measured buffer.** It moves the stop away from a level
  where, on our data, sweeps are NOT concentrated. Price that pierces a crowd level tends to continue through it,
  so a buffer beyond it is pierced too, a little later and at a worse price. **Broken on 12.2.** Its only real
  effect is a wider stop, which is the frequency-for-size trade of §7.2.
* **Levels from the strategy's own logic, not crowd heuristics.** A distance-defined level (a percent or an ATR
  multiple from OUR entry) is not shared by a crowd that enters at other times, and it measured indistinguishable
  from its control. It stands: it is H1 (§9.2), the strategy's declared `stop_bps`.
* **Exit on a close beyond the level, venue-held where possible.** No venue read offers a close-conditioned stop:
  Kraken's trigger types are last and index (§7.1), and IBKR's triggers are last and bid/ask variants (12.1). So it
  is bot-held, and it re-opens the dead-bot gap. Its measured gain is small: none on BTC, 14 bps on XRP (§7.2). And
  12.2 shows fewer wicks at crowd levels, so it has LESS to filter there, not more.
* **A volatility-and-cluster-aware level.** Volatility scaling measured no better (§7.2). There is no cluster to be
  aware of in the reversal sense (12.2).
* **Size so the stop sits outside the sweep zone at the same risk.** A wider stop at a smaller size keeps the dollar
  loss at the stop equal. The pierce rate falls with distance (crypto 2023 on: 67% of entries pierced at 1%, 13% at
  5%). This one is honest, and it needs no bot. **Its break:** a smaller position earns proportionally less of the
  edge, and an equity gap still fills past any level (12.1). Its net is a strategy simulation for step 4, per
  class. It is a strategy-and-sizing choice, not a wiring one.
* **A sweep detector that does not exit, or re-enter, into a reversal.** It needs the bot alive at the moment of the
  sweep: the dead-bot gap. On 12.2 it would act at levels where reversal is LESS common than at their controls.

**Step 1's reading, in one line.** Our stops cannot be seen by other traders, but the venue, broker or dealer that
holds them can see them in every class. The crowd's levels can be computed, but on our data the market breaks
through them rather than sweeping and reversing. Gaps, not hunts, are what a resting stop cannot handle, mostly in
equities. Of the "better than the bait" options, only sizing to sit wider at equal risk survives without the bot.

**Handed to step 2:** read in full Osler (2003, 2005), Brunnermeier & Pedersen (2005) "Predatory Trading", and
Kavajecz & Odders-White (2004) on technical levels, plus any evidence on stops in equities auctions, and check
12.2's "break through, not reverse" against them. **Owed in step 4, per class:** non-overlapping entries;
EU/Asia equities' daily OHLC; IBKR's native-versus-simulated stop list per exchange; LULD and halt handling from a
primary page.

## 13. Step 2 RETURNED AGAIN — technical-level stops and predatory trading, full text, quotes checked raw (2026-12-22, A9)

*Dated return, 2026-12-22.* **Four-step: step 2 of 4 (returned again).** The PDFs do not decode here, so each was
read as plain text through the r.jina.ai reader. Each quote was then compared with the bytes of that text
(`research/cl1085/check_quotes_step2b.py`, output beside it; sha256 per source): **14 of 15 verbatim; the 15th is
verbatim except a line-break hyphen ("liqui-dation"), stated.**

| Grade | Source, locator (sha256 of the text read) | Verbatim quote | Bears on §12 | Scope |
|---|---|---|---|---|
| A (journal J. Finance 58(5) 2003; read: NY Fed Staff Report 125, 2001) | Osler, "Currency Orders and Exchange-Rate Dynamics", https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr125.pdf (`7cce3aa88f39353d`) | *"stop-loss sell orders tend to cluster at rates just below 00 and 50"*; *"Trends gain momentum once support and resistance levels are crossed"*; *"it is not possible to prove that these patterns are truly representative"* | SUPPORTS: stops cluster at computable levels, and a crossed level CONTINUES. Her other half: take-profit orders cluster AT round numbers and make price reverse there, which §12 does not separate | 9,667 orders at one dealing bank, Sep 1999 to Apr 2000, 3 FX pairs |
| A (journal JIMF 24(2) 2005; read: Staff Report 150, 2002) | Osler, "Stop-Loss Orders and Price Cascades in Currency Markets", https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf (`f578d96e57ef18b8`) | *"The response to stop-loss orders is larger than the response to take-profit orders"*; *"Most results are statistically significant for hours, although not for days"*; *"silent about the existence of any causal connection"* | SUPPORTS "continues"; ARGUES THE OTHER WAY on deliberate hunting (she calls it market lore) | FX minute quotes, 1996-1998 |
| E (unreviewed preprint) | Chung & Bellotti, arXiv 2101.07410v1, https://arxiv.org/html/2101.07410v1 (`a20a18af072fda32`) | *"Our simple approach discovers SR levels which are able to reverse price trends statistically significantly"* | CONTRADICTS: levels found from price history reverse price more often than a shuffled series does. But its event is "entered the band and left on the same side", not a pierce and close-back | EURUSD, LLOY, BRENT minute data, 2018 |
| A (journal J. Finance 60(4) 2005, 10.1111/j.1540-6261.2005.00781.x; read: authors' web version, Oct 2004) | Brunnermeier & Pedersen, "Predatory Trading", https://www.princeton.edu/~markus/research/papers/predatory_trading_own_webversion.pdf (`e47d1fb5105c30e3`) | *"This leads to price overshooting and a reduced liqui-dation value for the distressed trader."*; *"predation is most fierce if there are few predators"* | CONTRADICTS "no reversal" WHERE forced selling is KNOWN and large: the predicted signature is overshoot, then reversal | a model of large, known distressed positions (counterparties privy to the book) |
| A-pending (draft; the published version not read) | Barbon, Di Maggio, Franzoni & Landier, "Brokers and Order Flow Leakage", https://finance.unibocconi.eu/sites/default/files/files/media/attachments/fire_sales_draft_11_20_FF20171122122733.pdf (`683d92691f32e9a5`) | the predatory trades *"generate at least 50 basis points over ten days"* | Empirical overshoot and reversal, by predators who SAW the order flow through their broker | 385 US equity-fund fire sales, 1999-2014; a scale of days |
| A (journal J. Finance 62(5) 2007, 10.1111/j.1540-6261.2007.01274.x; read: Duke version) | Carlin, Lobo & Viswanathan, "Episodic Liquidity Crisis", https://people.duke.edu/~viswanat/liquiditydec.pdf (`6f4533fcb02398cc`) | *"Cooperation breaks down when the stakes are high, leading to predatory trading and episodic illiquidity"*; Brunnermeier and Pedersen's model *"predicts price-overshooting, whereas our model does not"* | ARGUES THE OTHER WAY: predation is episodic, and overshoot is not a necessary signature | theory, complete information |
| regulatory, ungraded | SEC DTM, "Equity Market Volatility on August 24, 2015", https://www.sec.gov/marketstructure/research/equity_market_volatility.pdf (`3966e82df320fc69`) | *"1,278 LULD halts were triggered in 471 securities"* | LULD halts are common on a stress day; the note contains no sentence on stop orders | one day |
| the venue's own filing, ungraded | NYSE MKT, SR-NYSEMKT-2015-103, Federal Register 80(244), https://www.govinfo.gov/content/pkg/FR-2015-12-21/pdf/2015-31926.pdf (`bbd6c79c15cfcabd`) | *"Because Stop Orders, when elected, can exacerbate market volatility"* | SUPPORTS break-through in equities, and is why an exchange stopped taking native stops (§12.1's open question, in part) | the exchange's stated reason, no data |

**NOT USED, to request by DOI (amos-assistant):** Kavajecz & Odders-White 2004, RFS 17(4), 10.1093/rfs/hhg057 (no
working version found); the journal versions of Osler 2003 and 2005, Brunnermeier & Pedersen 2005, and Carlin et
al. 2007 (above; their working versions were read); Kaminski & Lo 2014, *J. Financial Markets* 18 (blocked);
Barbon et al.'s published version.

### What the full texts change against step 1

* **"Break through, not sweep-and-reverse" at crowd levels has its primary source** (Osler: stops cluster below
  round numbers, and a crossed level gains momentum for hours). §12's crypto result is that same effect.
* **What it does NOT cover is take-profit clustering.** Osler finds take-profit orders AT round numbers make price
  reverse there. A stop that sits exactly AT a round number, rather than beyond it, may be hit by a move that
  reverses on take-profits. §12's round level is the round number itself. Step 4 tests "at" against "beyond".
* **Predation with an overshoot and reversal is real, but where the predator KNOWS the forced flow.**
  Brunnermeier & Pedersen model counterparties privy to the book; Barbon et al. measure brokers' best clients
  trading on liquidations they saw, over days. That is the party that HOLDS our stop (§12.1: venue, broker or
  dealer), not a crowd computing our level. No source found measures a predator sweeping retail stops at computed
  levels. Carlin et al. say predation is episodic, and its signature need not be an overshoot.
* **Nothing found measures stop placement or sizing that avoids crowded levels** (searched). The sizing option
  stays a step 4 simulation.

## 14. Step 3 RETURNED AGAIN — the recommendation restated for every class (2026-12-22, A9)

*Dated return, 2026-12-22.* **Four-step: step 3 of 4 (returned again).** §9 and §11 stand except where this says
otherwise.

**FIRST, IN PLAIN WORDS.**
* **Who can see our stop.** In every class we trade, the party that HOLDS our stop can see it: Kraken for crypto,
  IBKR for most equity stops (it simulates them), the dealer for FX (§12.1). Other traders cannot.
* **Where real predation happens.** The documented, measured predation is by parties who KNOW the forced flow
  (§8; §13: Brunnermeier & Pedersen, Barbon et al.).
* **Computed crowd levels.** A crowd's stop levels can be computed, and stops do cluster there (Osler). On our data,
  in crypto, US equities and FX, the market goes THROUGH those levels rather than sweeping them and reversing
  (§12.2, §13).
* **What actually hurts a resting stop: the gap.** In US equities about one pierce in five opens past a 2% stop,
  filling a median 50 bps and a p95 343 bps beyond it (§12.1).
* **What "better than the bait" means on this evidence:**
  - (1) a level from our own entry and the strategy's own rule, never a crowd heuristic;
  - (2) never sit exactly AT a round number, where take-profit orders make price reverse (Osler), but at the strategy's own distance;
  - (3) size each position for the class's measured GAP, not only for the stop distance, so a gap cannot breach the risk budget;
  - (4) none of this needs the bot alive.

### 14.1 Parts A-H, restated with the scope

* **D (scope) — RE-OPENED and replaced:** the stop question is answered for EVERY live sender and every class we
  trade or will trade: LiveBot (crypto, Kraken), T2 and the bar loop (equities and ETFs on IBKR, FX), each resting
  its stop where its venue holds it (§12.1). The signal strategies with no stop level stay their own row (§3.2).
* **A, B, C, E, F — unchanged** (§3.2), applied per sender: the switch per sender, OFF by default (A3+A1); halts
  and the dead-man spare a resting stop (B2); a restart reads the stop's state from the venue or broker (C2); the
  operator door (E1); `stop_bps` 0.0 means no stop rule (F1).
* **G (trigger) — per class.** Crypto: Kraken `index` with a stop-loss market order (G2, §11). US equities: IBKR's
  default `Last` on a simulated stop, market on trigger. Gap fills are the measured risk, and a stop-limit would go
  unfilled on exactly those gaps (§7.2's reasoning, the same in equities). FX: IBKR's default single bid/ask.
* **H (level) — H1, the strategy's own distance from OUR entry** (a percent or an ATR multiple), which measured no
  different from a non-crowd level (§12.2). **NEW, provisional:** where that level falls within 0.1% of a round
  number, it is moved to 0.1% BEYOND it (Osler's take-profit reversals sit AT round numbers). Step 4 tests "at" against
  "beyond" before this is kept.

### 14.2 Two new parts

* **Part I — sizing.** I1: size by the stop distance only (the conventional retail rule). I2: size by the stop
  distance PLUS the class's measured gap overshoot (the p95 of §12.1: equities 343 bps at a 2% stop, FX 832, crypto
  0), so the loss at the stop, gap included, stays inside the risk budget. I3: a wider stop at a smaller size, at
  equal risk (the one §12.3 option that survives without the bot). **Recommend I2 for every class**: it answers
  the measured failure of a resting stop (the gap), needs no bot, and changes no venue order. **I3 is tested in
  step 4** and recommended only if it does not lower expected return per unit risk.
* **Part J — the sweep detector, close-beyond exit and cluster offset: NOT recommended.** Each either needs the bot
  alive (the dead-bot gap E3 closed) or acts on a sweep-and-reverse our data does not show (§12.2, §12.3).

### 14.3 What step 4 must be able to overturn, per class, on NON-OVERLAPPING entries

* **T1** the §12.2 crowd-versus-control result, re-run with one entry per horizon (no overlap) and a block-bootstrap
  interval: if any structural crowd level shows a wick rate ABOVE its control with the interval excluding zero, in
  any class, H1's "no crowd effect" falls for that class.
* **T2** round number AT versus 0.1% BEYOND: if "beyond" is not lower in reversal-after-stop than "at", H's new
  provision is dropped.
* **T3** sizing I1 / I2 / I3: the share of stop-outs whose loss, gap included, exceeds the risk budget (I2 must hold it
  under 5% where I1 does not), and expected return per unit risk (I3 kept only if not lower than I1).

## 15. Step 4a (per class, fresh) — pre-registration, committed before the gate script (2026-12-22, A9)

**Simulation leg:** scripts/mc_cl1085_crowd_levels.py

**Gate:** `scripts/mc_cl1085_crowd_levels.py`, committed ALONE after this section, then run once for the record
(`py -3.14 scripts/mc_cl1085_crowd_levels.py`), and its two plants once each and seen RED. Read-only over the live
tree's caches. Bootstrap seed 20261226, 2,000 resamples (chosen a priori).

**Fresh data per class (none read by §12):**
* crypto: ADA, LTC, DOGE, AVAX, LINK, Binance 15m OHLC, 2023-01-01 on.
* US equities and ETFs: GOOGL, META, KO, PG, UNH, HD, JNJ, EODHD daily OHLC, 2015 on (split windows skipped).
* EU and Asia equities: every `*_{XETRA,LSE,PA,AS,SW,KO,HK}_ohlcv.csv` in the cache, daily, 2015 on (split windows
  skipped). Not read by §12, whose EU/Asia row was unmeasured.
* FX: the 8 pairs of `fx_candles`, **2010-01-01 to 2014-12-31**, a period §12 (2015 on) did not read.

**Non-overlapping entries:** one entry per horizon (crypto: one per UTC day at 00:00, horizon 96 bars; daily
classes: one every 20 bars, horizon 20). The definitions of the crowd levels, the matched control, WICK and RECLAIM
are §12's, restated in the gate.

**Criteria (each per class; never pooled across classes):**
* **T1 (decides GREEN/RED).** For each STRUCTURAL crowd level (20-bar swing low, round number, prior-day low, and the
  opening range in crypto): the bootstrap 95% interval of (wick rate at the crowd level − wick rate at its matched
  control). **T1 holds for a class if no structural level's interval lies entirely above 0.**
* **T2 (decides the provision in H; reported).** Round number AT the level against 0.1% BEYOND it: the reclaim rate
  given a pierce, at and beyond, and the 95% interval of (beyond − at). The provision is KEPT only if that interval
  lies entirely below 0.
* **T3 (sizing).** A long from each entry, stop at 2% (all classes; chosen a priori, the §12.1 measurement's level),
  held to the horizon or the stop. A stop fills at the pierce bar's open if it opened past the level, else at the
  level. Risk budget 1 unit.
  - I1 sizes 1/0.02.
  - I2 sizes 1/(0.02 + g), with g the class's p95 gap overshoot measured by §12.1 (US equities 343 bps, FX 832 bps,
    crypto 0; EU/Asia take the US figure, stated as a borrowed figure).
  - I3 has its stop at 4% and sizes 1/0.04.
  - **Decides GREEN/RED:** I2's share of stop-outs losing more than 1.0 unit is under 0.05 in every class.
  - **Reported (decides whether I3 is recommended):** the 95% interval of mean P&L per unit risk, I3 − I1. I3 is
    recommended only if that interval's lower bound is above −0.05 units.

**GREEN** = T1 holds and I2's breach share < 0.05, in every class (exit 0). Anything else reads **RED** (exit 1), and
§14.3 says what it overturns.

**Plants, each must read RED:**
* `--plant-sweep`: at every crypto 20-bar-swing-low pierce, the pierce bar's close is set back above the level, a
  planted sweep-and-reverse. T1 fails for crypto.
* `--plant-no-gap-size`: I2 sizes with g = 0 in every class. I2's breach share reaches I1's, over 0.05 in US
  equities.

## 16. Step 4c (per class, fresh) — results, against the pre-registration 1f99a51b (gate 8b48b0d8), 2026-12-22

*Dated return.* **Four-step: step 4 of 4 (returned again).**
* Record: `artifacts/mc_cl1085_crowd_levels.json`, **RED** (on T3 crypto; see the defect below).
* Plants: `..._plant_sweep.json` RED (T1 crypto swing-low +0.439, interval 0.428 to 0.449, above 0) and
  `..._plant_no_gap_size.json` RED (I2 equals I1 in every class). Each is RED on its own criterion.
* Assets: crypto 5, US equities 7, EU/Asia equities 29, FX 8 (2010-2014).

| class | T1: wick at crowd level − matched control, 95% interval (swing low / round / prior-day low) | T1 | T2: reclaim BEYOND − AT round | provision kept |
|---|---|---|---|---|
| crypto | −0.023 (−0.042, −0.007) / −0.031 (−0.072, +0.007) / −0.049 (−0.077, −0.021) | holds | −0.016 (−0.057, +0.025) | no |
| US equities | −0.055 (−0.116, +0.009) / −0.015 (−0.089, +0.057) / −0.019 (−0.069, +0.032) | holds | +0.004 (−0.067, +0.078) | no |
| EU/Asia equities | −0.040 (−0.070, −0.009) / −0.044 (−0.075, −0.013) / −0.029 (−0.056, −0.002) | holds | −0.012 (−0.040, +0.017) | no |
| FX 2010-2014 | −0.044 (−0.124, +0.031) / −0.016 (−0.080, +0.048) / −0.004 (−0.076, +0.069) | holds | +0.004 (−0.013, +0.023) | no |

**T1 holds in every class, on non-overlapping entries and fresh data.**
* No structural crowd level has its interval above 0. Every point estimate is BELOW its control.
* The interval lies wholly below 0 for:
  - crypto: swing low and prior-day low;
  - EU/Asia equities: all three levels.
* **Crowd levels are not swept and reversed. Price tends to break through them.** This is the §12 reading,
  replicated per class.

**T2: the "0.1% beyond a round number" provision is DROPPED in every class.** Beyond is not measurably better than at.

**T3, sizing. A DEFECT in the gate, stated.** The breach test `loss < −1.0` counts a stop filled EXACTLY at its
level, a loss of exactly the 1.0-unit budget, as a breach, through floating-point rounding (−1.0000001). That is why
crypto's I2 (g = 0, so I2 = I1) reads 0.486 and fails, and it inflates every I1 and I3 breach share. **The record
stays RED as run.**

A post-hoc READING, not a criterion: `research/cl1085/t3_tolerance_reading.py`, output beside it. It recomputes the
breach share with a 1e-9 tolerance on the gate's own entries and fills:

| class (entries) | breach share I1 / I2 / I3 (tolerance) | as gated | mean P&L per unit of risk budget I1 / I2 / I3 | I3 − I1, 95% interval |
|---|---|---|---|---|
| crypto (7,144) | 0.000 / 0.000 / 0.000 | 0.486 / 0.486 / 0.250 | −0.018 / −0.018 / −0.019 | −0.001 (−0.042, +0.038) |
| US equities (1,035) | **0.085** / **0.007** / 0.060 | 0.592 / 0.007 / 0.386 | 0.224 / 0.083 / 0.158 | −0.066 (−0.241, +0.103) |
| EU/Asia equities (3,848) | **0.120** / **0.008** / 0.083 | 0.682 / 0.008 / 0.513 | 0.146 / 0.054 / 0.149 | +0.003 (−0.117, +0.116) |
| FX 2010-2014 (503) | 0.002 / 0.000 / 0.002 | 0.356 / 0.000 / 0.107 | 0.048 / 0.009 / 0.050 | +0.002 (−0.135, +0.140) |

**What it says.**
* **The conventional sizing (I1) breaches its risk budget through GAPS on 8.5% of US-equity trades and 12.0% of
  EU/Asia-equity trades**: the stop fills past its level at the open.
* **Gap-aware sizing (I2) holds the budget, under 1% in every class.** It does so by holding a smaller position:
  0.02/(0.02 + 0.0343), about 37% of I1's size in equities and 19% in FX. Its expected P&L per unit of budget falls
  in proportion (US equities 0.224 to 0.083). **That is the trade.** A resting stop cannot stop a gap, and the only
  bot-free protection against it is a smaller position.
* **Crypto has no gaps**, so I2 equals I1 there.
* **The wider stop at equal risk (I3)** is no better than I1 in any class, within wide intervals. It meets the
  pre-registered floor only in crypto (lower bound −0.042 > −0.05), where it halves the stop-outs (0.289 against
  0.560 of entries stopped at or past the budget) at the same expected return. **Recommended for crypto only; not
  for equities or FX.**

**What the results do to §14 (as written in §14.3).**
* H1 stands in every class: the strategy's own distance, with no crowd heuristic.
* The round-number provision is dropped.
* I2 is recommended for equities and FX, with its cost stated.
* I3 is recommended for crypto only.
* J (sweep detector, close-beyond exit, cluster offset) stays not recommended.
* The record's RED is the gate's float defect, shown by the tolerance reading. No criterion was changed after the
  run.

**The drill step skipped (drill step 23).** Step 14's break-test of the GATE itself: a plant at exactly the budget,
a stop filled at its level, would have caught the equality case before the run.

*Dated note, 2026-12-23 (A9; the items §12.1 and §16 left owed, read from primary pages after the ask was READY;
nothing above changes).* Sources fetched raw (`research/cl1085/owed_sources_build.py`, output beside it; sha256 per
source):
* **NYSE no longer takes a native stop order.** SEC Release 34-76649 (SR-NYSE-2015-60, 15 Dec 2015),
  https://www.sec.gov/files/rules/sro/nyse/2015/34-76649.pdf (text via r.jina.ai, `45b6f58bccf5bdf0`): the Exchange
  *"proposes to (1) amend Rule 13 to eliminate Good til Cancelled ("GTC") Orders and Stop Orders"*. NYSE MKT filed
  the same (§13, SR-NYSEMKT-2015-103). Nasdaq's treatment was not found on a primary page this pass. So a US-equity
  stop is held off-exchange by the broker: at IBKR, simulated (§12.1). This supports §12.1's reading that IBKR,
  the holder, is the party that sees it.
* **LULD:** Nasdaq's LULD FAQ, https://m.nasdaqtrader.com/content/MarketRegulation/LULD_FAQ.pdf (`d64b22852f8961dc`):
  *"there would be a five-minute trading pause ... only if trading is unable to occur within the specified price band
  after 15 seconds"*, and *"The Primary Listing Exchange then reopens the stock using its established procedures and
  the pause ends when the Primary Listing Exchange reports a reopening price."* investor.gov's bulletin
  (`90a04c2d56d010f3`): *"In general, these price bands are 5%, 10%, 20%"*. **How a broker-held stop is treated
  during a pause or at the reopening: NO primary page read says (R4 (b): silence is not an answer).** IBKR's own
  warning lists *"market halts and interruptions"* among the causes of a simulated order not executing (§12.1). The
  build owes this from IBKR, in writing, before an equity stop is live. The SEC circuit-breaker bulletin refused
  the fetch (403).
