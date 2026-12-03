# R-CL810 — the live-path residue of L23: a working partial graded DIVERGED, a triangle on stale literals, OVERFILLED unowned, and R-F28-1 still provisional (F26 / CL-810, register L23 CR-LIVE-PATH-RESIDUE)

**Four-step: step 1 of 4**

Session A13, worktree wt-A13, 2026-12-02. Handed by the dispatcher (F160 / CL-658) from batch B-2026-12-02
(Hussain, 2026-12-02: "batch approved and sessions cleared with build order called"), labelled RESEARCH ONLY
to station 3 because the row's (a) needs a ruling. R-F28-1 decides what the live bot does with a real
position at a venue: a live-order-or-money ruling, which `adaptive_apex/governance/provisional_build.py`
excludes from a provisional build. It is ALREADY built provisionally (addendum 628,
`live_lifecycle.PARTIAL_ENTRY_POLICY = "ADOPT"`); this note prepares its confirm and builds nothing.

**The row, quoted** (vault `05-build/open-items.md`, CL-810): *"The race harness grades a WORKING partial as
DIVERGED, the race triangle still probes stale code literals, OVERFILLED has no owner, and R-F28-1 is still
provisional. Carries register row L23 (a), (c)-(g) (`CR-LIVE-PATH-RESIDUE`), whose Status reads OPEN."*
Its ruling cell: *"YES — (a) R-F28-1 only"*. Its notes cell: *"(b) is L19 (c); (c) is partly done by F105's
lock (a second machine or key stays a stated limit); (g) is grade E."*

**Earlier rows carrying the same items, read (R2):** CL-180 (OVERFILLED) and CL-181 (the harness and the
triangle), both *"FOLDED 2026-10-09 as `CR-LIVE-PATH-RESIDUE` (row L23, reopened; addendum 672)"*. CL-810
gives L23's remaining work an id (CL-771, `research/R-CL771-unowned-open-items.md`). No disposition of
R-F28-1 exists: addendum 628 self-resolved it; addendum 718's backlog and
`research/R-ASSISTANT-PRESENTATION-LIST.md` line 48 (*"L23 / R-F28-1: short live fill HOLD. Recommendation:
confirm."*) list it as unpresented.

**Settled rulings this note does not re-open** (R2): R-F16-2 (addendum 625, RATIFIED; R-F28-1 amends its
fill clause only); CL-521 (ledger note under addendum 1065, *"A live sub-day order is a MARKETABLE IOC: it
fills now or the rest is cancelled, with Kraken's `deadline` at 10 s ... nothing ever rests on the book"*);
R-CL521-4 (RATIFIED, note under addendum 1182); R-CL465-1 (addendum 1039: the gate runs both venue shapes
at the bot's own K); F105's account lock (addendum 628 §6 (c)).

## 1. Step 1 — the measurement, and every option broken alone on our stores

Every figure here is **derived from data** on this tree at 125c8317, by scratch drivers that import
`scripts/mc_f28_live_path.py`'s arena unchanged (`run_short`, `_kind`, `_short_orderings`, `ShortVenue`) and
read only. The arena is F28's: the real `LiveBot`, F23's Kraken-faithful venue, the production K=2 settle,
every ordering to length 5 that contains a short fill: **23,020 orderings**.

### 1.1 (d) What a "WORKING partial graded DIVERGED" actually holds

On HEAD, **2,678 of 23,020** orderings end WORKING:DIVERGED (the same count as the October artifact
`artifacts/mc_f28_live_path.json` `S_exhaustive`). Every one of the 2,678 carries the SAME seven features,
none otherwise:

| feature at the end of settle | value in all 2,678 |
|---|---|
| the wired reconciler's last report | **mismatch reported** (not clean) |
| `bot.reconciliation_required` (the entry gate) | **held** |
| lifecycle state | `ENTRY_SUBMITTED` |
| the lifecycle's entry order | **still OPEN at the venue with executions** |
| venue quantity | **equals that order's executed quantity**, nothing else |
| local quantity | 0.0 |
| accepts on top of committed exposure | 0 |

**The twin (the same 2,678, then the venue ENDS the order — a `VENUE_CANCEL` of a partial, which is an IOC's
remainder cancel — then the K=2 settle):** with no floor, **2,678 of 2,678 end CLEAN, lifecycle OPEN at the
venue's executed quantity, gate released** (2,277 at 0.0005, 370 at 0.00075, 30 at 0.000875, 1 at
0.0009375). With a floor above the fill, every one ends a named `DUST` with the gate held. None ends
DIVERGED.

So the DIVERGED grade is an order **in flight**, seen by the reconciler, behind a held gate, that reaches a
correct end once the venue ends it. The harness's own asymmetry shows it is the classifier: an UNFILLED
order still OPEN at settle reads CLEAN (venue 0 = local 0), the same order one execution later reads
DIVERGED.

**What can reach that state live.** `run_schedule`'s venue has no expiry: an OPEN order stays OPEN until a
FILL or VENUE_CANCEL event. The live venue does expire it: every sub-day order is IOC with a 10 s engine
`deadline` (`adaptive_apex/runtime/bar_orders.py:48` `ORDER_TIF = "IOC"  # RULED, CL-521`), and `LiveBot`
sends a market order with `deadline_epoch` (`adaptive_apex/runtime/live_bot.py:541-544`). So a working
partial is live for seconds, and the harness holds it open forever because its alphabet has no deadline.
The window is real and short; the classifier is the defect. (Not reproduced live: no LiveBot order has
filled — see 1.4.)

### 1.2 (e) What F23's triangle reads on HEAD

`scripts/f23_race_triangle.py` `measure_code()`, run on HEAD:

`{'partial_fill_marks_lifecycle_error': True, 'live_runner_single_instance_guard': False, 'kraken_nonce_from_wall_clock_ms': False, 'kill_switch_cancels_working_orders': True}`

* `live_runner_single_instance_guard` reads **False**; the probe is `any(k in loop for k in ("pid_lock",
  "single_instance", "already running", "msvcrt.locking"))` over `run_live_loop.py`, which holds the guard
  through `account_lock` (`run_live_loop.py:16` imports it, `:68` constructs `AccountLock`). **Wrong.**
* `partial_fill_marks_lifecycle_error` reads **True** from the literal at `live_bot.py:1726`, which is now
  reached only by a short report for an order that is NOT the entry in flight (its own dated note at
  `:1716-1719`). The entry path adopts (`PARTIAL_ENTRY_POLICY = "ADOPT"`, `live_lifecycle.py:107`).
  **Wrong.**
* The repair's existing seam: `scripts/mc_f28_live_path.py` `order_sending_entry_points()` (L4) reads the
  lock from the AST. On HEAD it finds `{'adaptive_apex/run_live_bot.py': True,
  'adaptive_apex/run_live_loop.py': True}` — **2 senders**. Its net is "calls both `build_live_adapter(`
  and `LiveBot(`". A grep of every non-test module that builds a live adapter and submits finds **four more
  senders that L4 cannot see**: `scripts/loop_bars.py` (the CL-521 bar loop), `scripts/t2_live_run.py`,
  `scripts/crypto_probe_run.py`, `scripts/postonly_probe_live.py`. All four hold `AccountLock` today (grep
  counts 3, 9, 3, 3). So the guard holds on 6 of 6, and the check that would notice a seventh sees 2 of 6.
* The triangle has no scheduled caller (CL-181's cell; on HEAD its importers are `gate_report.py`,
  `fingerprint.py`, `fold_clusters.py` and one fold script, none a schedule).

### 1.3 (f) What the bot does on an OVERFILLED report

A Kraken-faithful venue (F23's `KrakenVenue`) that reports `vol_exec = 1.5 × vol` on FILL, run through the
real bot with the K=2 settle:

| ordering | outcome | venue | local | state |
|---|---|---|---|---|
| TICK FILL | CLEAN | 0.0015 | 0.0015 | OPEN |
| TICK FILL POLL TICK | CLEAN | 0.0015 | 0.0015 | OPEN |
| LOST_SUBMIT TICK FILL | (same class) | | | |

The reconciler reports `MATCHED qty 0.0015`; its only non-clean verdict is `CASH_UNOBSERVED`, identical in
the healthy twin (`TICK FILL` on the honest venue). `assess_fill("x", 0.001, 0.0015)` is
`FillState.OVERFILLED`; `live_bot.py:1691` asks only `.is_partial`, so the report takes the full-fill path,
which books `quantity=filled_quantity` (`live_bot.py:1749-1753`).

**R4 clause (a), a contradiction between two owners:** CL-180's cell says *"The position is held at the
ordered quantity while the venue holds more"*. On HEAD the position is held at the **venue's** quantity and
the book agrees with the venue. CL-180's stated harm is stale (or never was); the gap is a different one:
**1.5× the sized exposure is adopted silently** — no event, no journal kind, no alert, no gate — and every
size the risk path computed was computed on the requested quantity. `partial_position.py:140-142`: *"Not on
OVERFILLED, which is a different fault ... left for whoever owns venue faults."* `capability_inventory
--check` "overfill", "venue fault", "fill anomaly": no module. `execution/venue_errors.py` classifies
REFUSALS, not fills.

### 1.4 (g) How often our own entries end short — what the stores hold

The only real orders on the live root are the post-only probe's (`data/live/postonly_probe/P803A.jsonl`,
F206 / CL-803, 2026-11-20): **5 Kraken orders, 2 filled, 0 short, 0 over** (touch: 0.0001547 filled of
0.0001547; unwind: 0.0001547 of 0.0001547). Post-only GTD/GTC limits, not the IOC market entry R-F28-1
governs. `data/live/` holds no `order_events.jsonl`: no LiveBot order has been sent. **N = 2, of the wrong
order type: (g) stays grade E**, unmeasurable until the bar loop or LiveBot fills.

**What the store does measure: the dust boundary at our size.** Kraken's public `AssetPairs` (read
2026-12-02 17:09Z): `XXBTZGBP ordermin 0.00006, costmin 0.43`; `XXBTZUSD ordermin 0.00006, costmin 0.5`.
At the probe's size (0.0001547 BTC, about GBP 7), a short fill **below 38.8%** of the order is DUST, and a
remainder after a fill **above 61.2%** is below the minimum and cannot be sent. (`dust_floor` reads
`ordermin` only, not `costmin`; at this size `ordermin` binds: 0.00006 BTC is about GBP 2.7 > 0.43.)

**A defect found on the way (R4 clause (a)):** `live_kraken_adapter.py:834` `return float(info.get("ordermin",
0.0) or 0.0)` returns **0.0** when the pair row carries no `ordermin` or the response is empty; its consumer
`live_bot.py:1552-1554` says *"or None when the adapter cannot say — recorded by the lifecycle as UNKNOWN,
never read as zero"*. A floor the adapter could not read is recorded as a measured 0.0, and every short fill
then adopts as OPEN. Logged through the door as **CL-1034** (K05, cluster F26-ORDER-RACE-CLASSIFIER,
owned by A13), 2026-12-02.

### 1.5 Every option for (a) R-F28-1, broken alone on our stores

The same 23,020 orderings, the floor scaled to the harness quantity at the live ratio (0.00006 / 0.0001547
of `QTY`), each policy patched in by `mc_f28_live_path._patched`:

| option | what it does with a short entry | arena classes (of 23,020) | venue ≠ book AND gate released | break, measured |
|---|---|---|---|---|
| **ERROR** (R-F16-2's clause, `PARTIAL_ENTRY_POLICY="ERROR"`) | latch ERROR, book 0 | CLEAN 13,931 · **LATCHED 6,411** · WORKING 2,678 | 0 | every short fill is a person's act; the book reads 0 while the venue holds the fill. The gate is HELD, so it is not unwatched in the Knight sense (1.5 corrects addendum 628's "watches nothing": it stops trading, it does not manage the position). 27.8% of short orderings stop the bot. |
| **HOLD** (R-F28-1, `"ADOPT"`, in force) | OPEN at the filled quantity; below the floor DUST | CLEAN 20,298 · **DUST 44** · WORKING 2,678 | 0 | rests on the floor being READ: a silent 0.0 floor (1.4) turns every DUST into an OPEN the exit cannot sell. The exit half is L19 (c) (no exit built). Sizes the position below the strategy's intent. |
| **COMPLETE** (send the remainder) | a second order for `vol − vol_exec` | not in the arena (no harness verb) | — | at live size a remainder is below `ordermin` whenever the fill exceeds 61.2% (1.4): the venue refuses it, PERMANENT. A second marketable order seconds later, at a price the decision did not see, is a decision the strategy never made. |
| **UNWIND** (sell the filled part) | a sell of `vol_exec` | not in the arena | — | below 38.8% the sell is below `ordermin` and refused; above it, the round trip pays the registry's taker fee twice for no exposure (registry figure: read `execution/cost_registry.py`, never this note). |

**What all four share, measured:** none leaves venue ≠ book with the gate released, in any ordering. The
choice between them is not a safety choice in this arena; it is what the bot holds afterwards and whose act
ends it.

## 2. Step 2 — graded sources, quoted from full text, at each break

Read 2026-12-02 by a research leg of this session (read-only; it decides nothing). **Depth is stated per
source; fragments are as the page extractor returned them.** The SEC order and RTS 6 were read through a
text proxy with sentences truncated; the FIX "with or without executions" wording was read only on a
third-party host (B2BITS). No source read at less than full depth carries a recommendation alone.

| # | grade | source (depth) | quote | scope | bears on |
|---|---|---|---|---|---|
| K1 | A (venue's own spec) | Kraken, docs.kraken.com/exchange/guides/general/order-lifecycle.md (full) | IOC: *"the unfilled remainder is instantly canceled with `reason: "Immediate or cancel"`"*; partially_filled is *"One or more partial fills have occurred; remainder is still open"* | does not name spot vs derivatives; nothing on market orders | (d): the live window of a working partial |
| K2 | A | Kraken REST AddOrder (full) | IOC *"will immediately execute the amount possible and cancel any remaining balance rather than resting in the book"* | no status values | (d) |
| K3 | A | Kraken REST ClosedOrders (full) | *"closed = closed order"*, *"canceled = order canceled"*; `vol_exec` *"Volume executed (base currency)"*; misc *"`partial` partial fill"* | does not say which status an IOC partial ends in | (a), (d) |
| K6 | A | Kraken REST AssetPairs schema (full) | `ordermin` *"Minimum order size (in terms of base currency)"*; `costmin` *"Minimum order cost (in terms of quote currency)"* | whether required is not shown | (a) DUST arm, CL-1034 |
| K8 | A | support.kraken.com article 205893708 (full) | *"There is no way for us to make exceptions to the minimums"*; *"If you are trading BTC, the volume of the order must be 0.0001 BTC or larger."* | **disagrees with the API**: AssetPairs read 2026-12-02 says 0.00006 (1.4) | (a) |
| K5 | A | Kraken unified FIX ExecutionReport (full) | *"It can happen in some scenario that trades are not reported in time through the FIX API."* ... *"send a ExecType=Restated execution report"* | FIX API only | (f): a fill report can change after the fact |
| K9 | A | Kraken exchange trading rules (full) | *"Market orders do not have time-in-force options."*; *"All executed trades are final and binding."* | nothing on a market order's remainder | (d) |
| F5 | A content, B host (B2BITS sells FIX engines) | FIX Latest ExecutionReport, B2BITS Fixopaedia (full, two passes) | Canceled: *"Canceled order with or without executions"*; *"The general rule is: OrderQty(38) = CumQty(14) + LeavesQty."*; Trade Correct *"is used to modify an incorrectly reported fill."* | precedence numbers vary by version | (a), (f): an overfill breaks FIX's own invariant |
| F3 | A | FIX Latest ExecType code set, orchimate (full) | G *"Trade Correct"*, H *"Trade Cancel"* | defined only for executions reported in error | (f) |
| F7 | A for Bybit's own behaviour | Bybit FIX cancel-order (full) | *"`4` (Canceled) if the order had no fills;"* / *"`F` (PartiallyFilledCanceled) if it had partial fills."* | **against** F5; a venue extension | (a): "canceled" alone does not say whether anything filled |
| T1 | B (freqtrade: volunteer project, sells nothing) | freqtradebot.py, develop (read to 100k of 122k chars; the function whole) | *"Partial {trade.entry_side} order timeout for {trade}. Filled: {filled_amount}"*; refuses a cancel *"as the filled amount of {filled_val} would result in an unexitable trade."* | no exits | (a): HOLD, and refuse dust |
| T2 | B | freqtrade strategy callbacks (full) | *"If the order has been partially filled, the order will not be replaced."*; resizing only through opt-in `adjust_trade_position()` | strategy opt-in | (a): COMPLETE is no default read |
| H1 | B (Hummingbot: funded by exchange partnerships) | condor.hummingbot.org position-executor (full) | *"keep_position=false (the default) cancels the open orders and closes the filled amount at market."* | an executor's stop/time limit, not a partial-entry rule | (a): **against HOLD, UNWIND by default** |
| L2 | B (QuantConnect sells hosted backtesting and live trading) | QuantConnect order-events docs (full) | *"If an order is only partially filled, we cancel the rest to avoid trade on non-updated information."* | an example algorithm, not a default | (a): hold the filled part, never complete |
| N2 | B (Nautech Systems; commercial offering believed, not verified) | nautilus_execution engine `config.rs` (full) | *"If order fills exceeding order quantity are allowed (logs warning instead of raising)."* / *"Useful when position reconciliation races with exchange fill events."* (default false) | one engine flag | (f): an overfill RAISES by default |
| R1 | A (the regulator's finding; one settled case) | SEC Release 34-70694 (proxy, truncated) | ¶25 *"PMON relied entirely on human monitoring and did not generate automated alerts regarding the firm's financial exposure."*; ¶24 the 33 Account *"began accumulating an unusually large position"* | US Rule 15c3-5; **limits its weight** (press release 2013-222): *"Without admitting or denying the findings"* | (a): exposure outside the controls |
| R3 | A (legislative text) | Delegated Regulation (EU) 2017/589, Art. 15-17 (proxy, truncated) | Art. 17: *"The investment firm shall reconcile its own electronic trading logs with information about its outstanding orders"* ... *"shall have the capability to calculate in real time its outstanding exposure"*; Art. 16: *"Real-time alerts shall be generated within five seconds after the relevant event."* | binds MiFID II algorithmic firms; whether it binds this system is not established and not mine; read as practice | (a), (f) |
| J3 | B (Jepsen sells analyses and training) | Jepsen tutorial, 03-client (full) | *"`:info` if we're not sure."*; *"allow that it might or might not have taken place."* | distributed databases | (d): an in-flight op is indeterminate, never failed |
| S3 | A | Alpern & Schneider 1985, "Defining Liveness" (proxy; formal definitions partly paraphrased) | *"a safety property stipulates that some 'bad thing' does not happen"*; liveness *"cannot stipulate that some 'good thing' always happens, only that it eventually happens."* | | (d) |
| S1 | A | Lamport 1977, "Proving the Correctness of Multiprocess Programs" (proxy) | *"A safety property is one which states that something will not happen."* / *"A liveness property is one which states that something must happen."* | Lamport does not say "bad"/"good" here | (d) |
| Q1 | B (Jepsen) | Jepsen, Hazelcast 3.8.3 analysis (full) | *"At the end of the test, we heal all network partitions, wait 500 seconds to allow the cluster time to recover"* | **against** a bare in-flight grade: judge after recovery | (d) |
| Q2 | B (Jepsen) | Jepsen, NATS 2.12.1 analysis (full) | *"we waited 10,000 seconds for the cluster to recover, but the stream never returned."* | the limit of waiting | (d) |

**Not used:** the FIX Order-State-Changes PDF (binary, not rendered); two fixtrading.org pages (404); an
Altrady summary (not fetched); FIX forum thread 5652 (C, second-hand; shapes nothing). **No source found**
says what Kraken does with a SPOT MARKET order's remainder, or what FIX or Kraken say of CumQty > OrderQty.
**Two owners in the estate grade Knight differently** (R-CL230: the order, A; R-CL616 line 167 and
R-CL808 line 144: the press release, B). They grade different documents, so both stand; this note cites
the order.

### 2.1 What the sources change against step 1

* **(d)** Jepsen's practice (J3, Q1, Q2) does two things at once: an in-flight op is `:info`, never a
  failure, and the final judgement is taken after the faults heal. S1 and S3 give the split. The bad thing
  that must not have happened (exposure behind a released gate, a second send) is a SAFETY property,
  graded at settle. The good thing (the order ends and the book agrees) is a LIVENESS property, graded only
  after the venue ends the order. Today's harness grades a liveness property as a safety failure. Q2 is
  the counter-weight: a wait can be endless, so the liveness leg needs a defined end, the IOC remainder
  cancel (K1, K2), not "wait longer".
* **(a)** No engine read REFUSES and stops for a human (ERROR). Two hold (freqtrade; QuantConnect's
  example), one unwinds by default (Hummingbot), none completes by default. R3 Art. 17's *"calculate in
  real time its outstanding exposure"* separates HOLD from ERROR on our own measurement: under ERROR the
  book records 0 while the venue holds the fill (1.5), so any exposure read from the book is wrong until a
  person acts; R1 ¶25 is that failure's shape. Step 1 corrected addendum 628's "watches nothing" (the gate
  IS held); the Art. 17 ground stands without it.
* **(a) DUST.** K8 and K6 disagree on BTC's minimum (0.0001 vs the API's 0.00006). The engine's own field
  is what refuses an order, so the code is right to read the API and right never to guess: which makes
  CL-1034's silent 0.0 the arm's one real break.
* **(f)** FIX's invariant `OrderQty = CumQty + LeavesQty` (F5) has no overfill branch; Kraken restates late
  reports (K5); Nautilus raises by default and names the cause (N2). An overfill is most likely a REPORT
  fault (a double-counted or restated execution), sometimes a venue error. Either way the venue's executed
  quantity is the truth to book (CumQty; K3 `vol_exec`), and it is an event a person must see. Silent
  adoption (1.3) is the one answer no source gives.

## 3. Step 3 — the options refined, and the recommendation

No option is added in this step that step 1 did not break on the stores. Hummingbot's UNWIND-after-a-time
(H1) is UNWIND with a delay, broken in 1.5 (below 38.8% filled the sell is under `ordermin` and refused;
above it the round trip is paid for no exposure). Freqtrade's "refuse an unexitable trade" (T1) is not open
to us: our entry is ended by the VENUE (K1, K2), so there is no cancel to refuse; its intent is our DUST
arm.

### 3.1 (a) R-F28-1 — RECOMMENDATION: CONFIRM HOLD (in force since addendum 628), on two conditions

**Recommended to Hussain: confirm R-F28-1 as built** — a confirmed short entry at or above the venue's
`ordermin` opens at its filled quantity and average price; below it, DUST, a person's to clear.

* **Why HOLD over ERROR** (1.5, R3 Art. 17, R1 ¶25): ERROR stops the bot on 6,411 of 23,020 short
  orderings and books 0 while the venue holds the fill, so every exposure figure read from the book is wrong
  until a person acts. HOLD books what filled (FIX CumQty, F5; Kraken `vol_exec`, K3), and the bar loop's
  own next decision exits it (`bar_orders.intents`: a 1 -> 0 is an exit). Neither leaves venue ≠ book
  behind a released gate (1.5), so the choice is who ends the position, not whether it is watched.
* **Why not COMPLETE:** at live size the remainder is under `ordermin` whenever more than 61.2% filled
  (1.4), and a second marketable order seconds later is a decision on a price the strategy never saw
  (L2: *"to avoid trade on non-updated information"*). No engine read completes by default (T2).
* **Why not UNWIND:** below 38.8% the sell is refused (1.4); above, it pays the registry's taker fee twice
  for nothing. Hummingbot (H1) is the one source for it, B-grade, and about an executor's time limit.
* **Condition 1 — the DUST arm must read its floor.** CL-1034: an unread `ordermin` becomes 0.0 and every
  short fill adopts. The fix (return None, so the lifecycle records UNKNOWN as its docstring says) is
  engineering and needs no ruling; it should land before this ruling is presented as safe.
* **Condition 2 — the ground is restated.** Addendum 628's *"today's ERROR records the held quantity as
  zero and watches nothing"* is half right: the gate IS held (1.5). The ground that survives is Art. 17's
  exposure, not Knight's unwatched account.
* **What would overturn it:** a real short fill on our own entries (g, grade E) that the exit could not sell
  above `ordermin` — which is the DUST arm working — or a measured rate of short fills high enough that
  HOLD's under-sized positions distort the strategy's evidence. Neither is measurable today (N = 2 fills,
  0 short).

**Revert remains one word**: `PARTIAL_ENTRY_POLICY = "ERROR"` (`live_lifecycle.py:107`), pinned by
`tests/test_f28_live_path_residue.py`. A live-order ruling: no provisional build beyond what is in force.

### 3.2 (d) the harness — split the grade into safety now and liveness after (engineering, no ruling)

Add one outcome, `IN_FLIGHT`, to `order_race_harness._classify`, granted ONLY when every feature measured
in 1.1 holds: the lifecycle's entry is still OPEN at the venue; venue quantity equals that order's executed
quantity; the last reconcile reported the mismatch; the gate is held; no accept on committed exposure. Any
one missing stays DIVERGED (or RECONCILER_BLIND, which already outranks it). **Then the liveness leg**
(S1, S3; Jepsen's heal-then-judge, Q1): the harness ends the order (an IOC's remainder cancel, K1) and
settles again, and IN_FLIGHT stands only if the continuation is CLEAN at the executed quantity or a named
DUST; otherwise it is DIVERGED with the continuation's detail. The defined end answers Q2's endless wait.

**What it does that the check does not require (R3):** it fails a partial whose reconciler goes blind, or
whose gate is released mid-flight, both of which today's DIVERGED would also have hidden inside one count;
and it proves convergence instead of asserting it. Plants for step 4: a released gate on a working partial
(must not be IN_FLIGHT), a lifecycle that never adopts after the cancel (continuation must red).

### 3.3 (e) the triangle — probe behaviour, not literals (engineering, no ruling)

* The lock probe becomes `mc_f28_live_path.order_sending_entry_points()`, WIDENED from "calls
  `build_live_adapter(` and `LiveBot(`" to every non-test module that builds a live adapter and sends an
  order (1.2: 6 senders, L4 sees 2). The existing module is reused, not duplicated (checklist item 7).
* The partial probe reads `live_lifecycle.PARTIAL_ENTRY_POLICY` itself instead of grepping a refusal
  string that now serves only a non-entry report.
* The triangle has no scheduled caller (CL-181); this note does not give it one. Stated, not taken.

### 3.4 (f) OVERFILLED — book the venue's truth, journal it, hold the gate (engineering, no ruling)

Owner: `LiveBot.sync_order_into_lifecycle`, the one transition every fill passes (`live_bot.py:1691` already
calls `assess_fill`). On `FillState.OVERFILLED`: book the venue's executed quantity (unchanged, it is
CumQty), journal a fill-anomaly row naming requested and executed, and set `reconciliation_required` so
no new entry is sent until a person or a clean reconcile with the trade ledger
(`fill_executions`, F16 / CL-808) clears it. Not clamped: booking less than the venue holds is exactly
CL-180's stated harm. Follows N2's default (raise) without crashing the loop, and R3 Art. 16's alert.
**Classification:** it sends no order and moves no money; it can only hold the gate. Not a HALT class.

### 3.5 (g) stays grade E

Pre-registered as worth measuring: the share of our own IOC entries ending `vol_exec < vol`, and of those
below `ordermin`, from the bar loop's journal once it fills. Nothing is measurable today (1.4).

## 4. The drill's sections, for the build that follows

* **Route** (R4): the claims, with file and quote, are in 1.1-1.4; (d) answered at step 4 (who consumes:
  the reconciler and gate see it), (e) at step 2 (the probe's own text), (f) at step 4 and clause (a)
  (CL-180's cell vs the code), CL-1034 at clause (a) (adapter vs `_dust_floor`'s docstring).
* **Differential:** (d) G1 the classifier grades an in-flight order (evidence: all 2,678 share the seven
  features and converge when ended) vs G2 the bot leaves executed exposure unbooked and unwatched
  (evidence against: the gate is held and the reconciler reports it in all 2,678; live window bounded by
  IOC). G1 holds. (f) G1 the book disagrees with the venue (CL-180's cell; refuted, MATCHED in 1.3) vs G2
  the excess is adopted silently (measured). G2 holds.
* **Gap:** (d) the harness has no in-flight grade and no liveness leg; today it counts every working
  partial as a divergence. (e) the triangle answers from literals; today it reads both probes wrongly.
  (f) nothing records or gates an overfill; today it is booked and forgotten.
* **Classification:** (a) is a live-order ruling, Hussain's. (d), (e) are CHECK repairs; (f) and CL-1034
  change the live bot's handling of a fill but send no order, move no money and add no number to a
  decision path. None is a HALT class.
* **Pre-mortem:** (d) IN_FLIGHT becomes a hiding place: a later change makes a real divergence look in
  flight; the plants in 3.2 are the guard. (f) a benign venue rounding reads OVERFILLED and holds the gate
  every fill: `FILL_TOLERANCE = 1e-9` is the existing judgement, and step 4 must measure it against
  Kraken's `lot_decimals` 8.
* **Reconciliation:** code (1.1-1.4) vs vault (CL-180's cell: stale; L23's (d)-(f): accurate) vs research
  (2.1). The one three-way disagreement: CL-180's harm, which the code refutes.
* **Agreement:** all three legs agree that a short fill's position is what filled (FIX F5, Kraken K3, the
  arena), that an in-flight order is graded only after it ends (S1/S3, J3, the twin in 1.1), and that an
  overfill must be seen (N2, R3, 1.3). They DISAGREE on the remedy for a short entry (Hummingbot unwinds;
  freqtrade and QuantConnect hold), and that is the ruling.

## 5. Step 4 — pre-registration of the R-F28-1 gate (`scripts/mc_rf28_1_short_entry.py`)

Session A13, worktree wt-A13, 2026-12-03, on addendum 1551 (Hussain: *"send all the remaining rulings to finish th
four step methods"*). Committed ALONE, before the gate exists and before any scored run. The gate is then committed
alone; the results cite this commit. Nothing below is changed after a scored run.

**What this gate adds beyond step 1's full enumeration.** Step 1 (1.5) enumerated all 23,020 short orderings of
F28's arena, so ORDERINGS are not sampled here and the gate does not re-run them: the enumeration already answers
the safety question (no option leaves venue != book with the gate released). The enumeration holds ONE order
quantity and ONE partial size. What it cannot say, and this gate measures, is the **fill-fraction x order-size
plane at the venue's real minimum**: for each option, what share of short entries ends in a person's act, leaves
book and venue apart beyond the reconciler's tolerance, leaves an OPEN position no order can exit, how far the
held size falls from the intended one, and what it costs. It also measures **CL-1034's interaction with HOLD**
(an unread floor read as 0.0), which the enumeration ran with the floor read. The question it answers is the
recommendation's: does any measured cell contradict CONFIRM HOLD (3.1)?

**World (every figure with its basis, R1).**
* `ordermin` = 0.00006 BTC: Kraken public `AssetPairs`, read 2026-12-02 17:09Z (primary; 1.4).
* Order sizes q: 0.0001547 BTC (the only real orders, `data/live/postonly_probe/P803A.jsonl`, 1.4); 0.001 BTC
  (`config/system.yaml` `live.quantity`, read 2026-12-02); and q = k x ordermin for k in {1.25, 5, 50}
  (chosen a priori: just above the minimum, mid, and far above, so the plane is covered on both sides of the two
  real sizes). Five sizes.
* Fill fraction f of a short entry, f in (0, 1) open: four families, **chosen a priori, grade E** because our own
  stores hold N = 2 fills, 0 short (1.4): Uniform(0,1); Beta(0.5,0.5) (fills cluster near nothing or nearly
  all); Beta(5,1) (mostly nearly full, a marketable IOC on a thin book); Beta(1,5) (mostly small). No family is
  fitted and none is weighted; every criterion must hold in EVERY cell.
* N = 20,000 short entries per (size, family) cell per seed. Twenty cells.
* Taker fees: read at run time from `execution/cost_registry.py` `build_default_registry().resolve` for
  BTC-USD / kraken / retail_spot, BUY and SELL_TO_CLOSE, as of the run date (2026-12-03; never copied from this note).
* The reconciler's tolerance: the venue's `ordermin` (`runtime/account_sync.py` docstring: *"the tolerance is the
  venue's own dust floor (`ordermin`) when the adapter can say it"*).

**Arms.** HOLD and ERROR run THROUGH THE REAL CODE: a fresh `LiveLifecycleManager` per entry,
`on_entry_submitted`, then `on_entry_short` twice (the K=2 confirmation) with the arm's floor, under
`live_lifecycle.PARTIAL_ENTRY_POLICY` patched per arm as `mc_f28_live_path._patched` does. COMPLETE and UNWIND
have no verb in the code (1.5): they are modelled arithmetically, stated as such.
* **HOLD-read** (the recommendation): policy "ADOPT", floor = `ordermin`.
* **ERROR** (R-F16-2's clause): policy "ERROR", floor = `ordermin`.
* **COMPLETE** (modelled): the remainder (1-f)q is sent if >= `ordermin`, assumed to fill whole (the most
  favourable reading for COMPLETE); below it the venue refuses it and fq is held as HOLD-read would hold it.
* **UNWIND** (modelled): fq is sold if >= `ordermin` (extra cost: the BUY and SELL_TO_CLOSE taker bps on fq, for
  no exposure); below it the sell is refused and fq is DUST, a person's.

**Plants (each changes one rule; each must read RED).**
* **P1 — CL-1034, the floor read as 0.0:** HOLD with floor 0.0 (`live_kraken_adapter.dust_floor`'s
  `float(info.get("ordermin", 0.0) or 0.0)` on an answer without `ordermin`). Must show M3 > 0.
* **P2 — ERROR in HOLD's place:** the recommendation's arm with the policy word set to "ERROR". Must show M2 > 0.
* **P3 — the floor UNKNOWN (None):** HOLD with floor None, the state CL-1034's fix leads to on an unread answer.
  Must show M3' > 0 and M3 = 0 (the residue is adopted, but declared UNKNOWN rather than recorded as measured).
  P3 is a plant of the guard, not of the fix: it states what the fix still leaves to the exit's PERMANENT path (F23).

**Measures, per arm, per cell (fractions of the cell's short entries unless named).**
* **M1 person-act share:** the entry ends in a state only a person clears (ENDED_ERROR, ENDED_DUST, a refused UNWIND).
* **M2 book-error share:** |book quantity - venue quantity| > `ordermin` after the entry settles.
* **M3 unexitable-as-measured share:** OPEN at a quantity in (0, `ordermin`) with the outcome's `dust_floor`
  recorded as a NUMBER. **M3'**: OPEN in (0, `ordermin`), whatever was recorded.
* **M4 mean size shortfall:** mean of (q - held)/q, held = the book's quantity after settling (0 when not adopted).
* **M5 extra cost:** mean bps of the intended notional paid for no exposure (UNWIND only; 0 for the rest).
* **M6 second-decision share** (COMPLETE only): a second marketable order sent on a price the decision did not see.

**Criteria — the recommendation is SUPPORTED only if all hold on the fixed seeds AND the fresh seed.**
* **H1** HOLD-read: M2 = 0, M3 = 0 and M3' = 0 in every cell.
* **H2** HOLD-read M1 <= ERROR M1 and HOLD-read M1 <= UNWIND M1, in every cell.
* **H3** HOLD-read M5 = 0, and UNWIND M5 > 0 in every cell where UNWIND sells at all.
* **Plants:** P1 M3 > 0, P2 M2 > 0, P3 M3' > 0 with M3 = 0, each in at least the q = 0.0001547 and q = 0.001
  cells under Uniform(0,1).
* **COMPLETE is not a criterion.** It is excluded by CL-521 (settled, ledger note under addendum 1065: *"it
  fills now or the rest is cancelled"*); re-opening that is not this ask's (R2, break-test item 6). Its M1, M4 and
  M6 are REPORTED so the ask can state what the exclusion costs.
* **Reported, never a criterion:** M4 per arm (HOLD's under-sizing, the step-3 "what would overturn it" quantity:
  its effect on a strategy's evidence is the short-fill RATE times M4, and that rate is grade E, N = 0 short).

**Verdict rule.** SUPPORTED: CONFIRM HOLD goes to amos-assistant as R-F28-1, with condition 1 (CL-1034) still
stated. NOT SUPPORTED on any criterion or plant: the failure is recorded as it falls, and step 3 is restated in a
new cycle before any ask. No criterion, family, size or N is changed after a scored run.

**Seeds and records.** Fixed seeds 810 and 20261203 (chosen a priori: the row's number and this pre-registration's date), then
ONE fresh OS-drawn seed, printed. Records: `artifacts/mc_rf28_1_short_entry/run1_fixed_seeds.json`,
`artifacts/mc_rf28_1_short_entry/run2_fresh_seed.json`. A smoke run to make the script work, if any, is unscored
and said so in the results.

**R24 literal** (the gate carries it): red = P1, P2, P3 as above; green = H1, H2, H3; same path = every arm and
plant runs the same entries (same f and q draws) through the same lifecycle, each plant changing one rule; seeds as
above.

## 6. Step 4 — results of the R-F28-1 gate (scored after the pre-registration bd5adaff; gate 0c57891d, unchanged since)

Run 2026-12-03, session A13. Records: `artifacts/mc_rf28_1_short_entry/run1_fixed_seeds.json` (seeds 810 and
20261203) and `artifacts/mc_rf28_1_short_entry/run2_fresh_seed.json` (fresh OS-drawn seed 1573210754), 20,000 short
entries per cell, twenty cells per seed. One unscored smoke run (seed 1, n 50) preceded the gate commit, to make the
script work. Fees read from the registry at run time: `KRAKEN_BTC_USD_SPOT_TAKER v2`, BUY 100.0 bps total,
SELL_TO_CLOSE 80.0 bps (the registry's figures as of 2026-12-03, not this note's).

**GATE GREEN on all three seeds**: H1, H2, H3 hold in all twenty cells; P1, P2, P3 each fire in every required cell
and in all twenty. **By the pre-registered rule, CONFIRM HOLD is SUPPORTED.**

Selected cells, seed 810 (the other two seeds agree to within 0.01 in every figure shown; all cells in the records):

| cell (q, f family) | HOLD M1 person | HOLD M4 short | ERROR M2 book-error | UNWIND M5 bps | COMPLETE M1 / M6 | P1 M3 (floor 0.0) | P3 M3' (UNKNOWN) |
|---|---|---|---|---|---|---|---|
| 0.0001547, uniform | 0.387 | 0.575 | 0.613 | 76.4 | 0.000 / 0.613 | 0.387 | 0.387 |
| 0.001, uniform | 0.060 | 0.502 | 0.940 | 89.6 | 0.000 / 0.941 | 0.060 | 0.060 |
| 0.001, Beta(1,5) | 0.267 | 0.842 | 0.733 | 28.5 | 0.000 / 1.000 | 0.267 | 0.267 |
| 0.0001547, Beta(1,5) | 0.915 | 0.958 | 0.085 | 7.5 | 0.000 / 0.992 | 0.915 | 0.915 |
| 1.25 x ordermin, Beta(.5,.5) | 0.702 | 0.723 | 0.298 | 49.9 | 0.407 / 0.295 | 0.702 | 0.702 |

In every cell HOLD-read leaves M2, M3 and M3' at exactly 0. HOLD's M1 equals UNWIND's M1 in every cell (both are
the DUST share, f q < ordermin), and both are below ERROR's 1.0. HOLD's M5 is 0, UNWIND's is positive wherever it sells.

**What the simulation adds beyond the full enumeration** (step 1 held one size and one partial):
1. **HOLD's person-act share is a function of size, and at small sizes it is large.** Step 1's enumeration had
   DUST in 44 of 23,020 orderings. At the two real sizes the DUST share runs from 0.06 (live size, uniform fills)
   to 0.92 (probe size, mostly-small fills), and it reaches 0.9999 at 1.25 x ordermin with mostly-small fills. At the probe's size, most short entries under HOLD are a person's act.
   It is still never MORE than UNWIND's and always less than ERROR's, so it does not move the recommendation, but
   the ask must say that HOLD's "a person's to clear" is common near the minimum, not rare.
2. **The cost of excluding COMPLETE, measured:** COMPLETE ends with no person act at both real sizes and
   under-sizes by at most 0.08, against HOLD's 0.50 to 0.96. It buys that with a second marketable order on an
   unseen price in 61 to 100 per cent of short entries. CL-521 (settled) excludes it; this is what that exclusion
   costs, stated, not a criterion.
3. **CL-1034's fix makes the record honest, not the position exitable.** P1 (floor 0.0) and P3 (floor UNKNOWN)
   adopt the same share of unexitable positions (M3' equal in every cell); the fix moves them from "recorded as
   measured" (M3) to "declared UNKNOWN" (M3 = 0). Below the minimum, an UNKNOWN floor still opens a position the
   exit will be refused for, and the PERMANENT path (F23) is then what stops it. So condition 1 of 3.1 is
   necessary but not sufficient: HOLD's DUST arm protects only when the floor is actually READ. Stated for the
   ask; changing the UNKNOWN branch is not this cycle's recommendation (no option was broken for it in step 1)
   and would be a new step 1 if raised.
4. **HOLD's under-sizing (M4) is 0.50 to 0.96 of the intended size per short entry.** Its effect on a strategy's
   evidence is that times the short-fill RATE, which is still grade E (N = 0 short fills on our stores, 1.4).
   No overturn reading is possible today, as 3.1 said.

**Limits, stated.** The f families are chosen a priori (grade E); COMPLETE and UNWIND are modelled, not run through
code; COMPLETE is credited a whole fill on its remainder (its most favourable reading); person latency is counted in
entries, not hours.

**Agreement (final):** all three legs agree that HOLD books what filled and never leaves book and venue apart: the
enumeration (step 1, 0 of 23,020), the graded sources (FIX F5, Kraken K3) and this gate (M2 = M3 = M3' = 0 in all
sixty cell-seeds). They DISAGREE on how often HOLD hands the position to a person: step 1's arena (44 of 23,020) is
one size; this gate shows it rising toward 0.9 near the minimum. That disagreement changes what the ask must say,
not the recommendation. **Recommendation unchanged: CONFIRM HOLD (R-F28-1) on 3.1's two conditions**, with this
section's findings 1 and 3 stated in the ask.

## 7. The build — CL-1034, then CL-810 (d), (e), (f), as R-F28-1's ruling (addendum 1580) ordered (session A13, 2026-12-03)

Built in the order the ruling's condition 1 set: CL-1034 first. Every claim here was run on this tree at
b3917f88 plus the build; the stores read are the F28 arena's own (derived from data, `scripts/mc_f28_live_path.py`'s
`short_arena`, 23,020 orderings to length 5).

**CL-1034 (condition 1).** `LiveKrakenAdapter.dust_floor` returns None (UNKNOWN) when the AssetPairs answer has no
usable `ordermin`: the pair or key absent, empty, null, unparseable, not finite, zero or negative. `LiveBot._dust_floor`
already recorded None as UNKNOWN; the lifecycle now sees UNKNOWN instead of a measured 0.0, which is the gate's plant P1
(section 5). `scripts/postonly_probe_run.plan_acts` refuses a floor it was not given (ProbePlanRefused), where a None
raised a TypeError and a 0.0 planned. Plants: 13 RED on HEAD, twins 2 GREEN on HEAD; 15 of 15 GREEN built
(`tests/test_cl1034_dust_floor_unread.py`).

**(d) IN_FLIGHT and the liveness leg (3.2).** `order_race_harness._in_flight` grants the grade only on all of 1.1's
features; it is read in `run_schedule` OUTSIDE `_classify`, whose text is pinned byte-identical
(`tests/test_order_race_harness.py` `test_the_oracle_is_byte_identical_to_its_text_before_cl465`; CL-465's own
precedent, `fail_closed_foreign`). The liveness leg ends the entry (the remainder cancelled, executions kept) and runs
the bot's own K settle again; the grade stands only on CLEAN at the executed quantity or a named DUST with the gate held,
else the run is DIVERGED with `RunResult.continuation` named. **Measured on the arena after the build**
(`artifacts/cl810_build/f28_arena_classes_after.json`): no floor, CLEAN 20,342 and IN_FLIGHT 2,678 (HEAD's artifact:
WORKING:DIVERGED 2,678); dust floor 0.6 x qty, CLEAN 14,746, DUST 7,873, IN_FLIGHT 401, DIVERGED 0 (HEAD: DUST 5,596,
WORKING:DIVERGED 2,678). The 2,277 that became DUST are exactly 1.1's fills at 0.0005, below the 0.0006 floor; the 401
are the fills above it (370 + 30 + 1). The prediction of 1.1 held to the ordering.

**(e) the triangle (3.3).** `mc_f28_live_path.order_sending_entry_points` is widened from "calls `build_live_adapter`
and `LiveBot`" to "builds a live adapter AND sends an order" (`LIVE_ADAPTER_BUILDERS`, `ORDER_SENDERS`). It now sees 7
senders, all holding `AccountLock`: the 6 of 1.2 and `scripts/postonly_probe_run.py`, the validate-only probe, which is
gated as a sender by its own docstring (F105; CL-919). `f23_race_triangle.measure_code` reads
`live_lifecycle.PARTIAL_ENTRY_POLICY` and that net, and on this tree answers
`partial_fill_marks_lifecycle_error` False and `live_runner_single_instance_guard` True, both now right. The triangle
still has no scheduled caller (CL-181), as 3.3 stated.

**(f) OVERFILLED (3.4).** `LiveBot._hold_on_overfill`, called on the entry full fill, the OPEN re-read and the exit
fill: on `FillState.OVERFILLED` the venue's executed quantity stays booked, a `VENUE_GUARD` row `fill_overfilled` is
journalled, the anomaly is kept on the position's metadata, and the entry gate is held until a reconcile finds book
and venue agree. **Pre-mortem measured:** `FILL_TOLERANCE` 1e-9 (relative) against Kraken's 8 lot decimals: both
quantities are the venue's own (`vol`, `vol_exec`, `live_kraken_adapter.get_order_status`), so equal values on one grid
never read OVERFILLED, and one lot over a 0.001 request does. **Stated limit:** the gate is released by the next
agreeing reconcile, which reads the venue's position and orders, not its trade ledger (`fill_executions`); the anomaly
stays on the position's metadata after the release.

**Gates and tests.** `scripts/mc_f28_live_path.py --no-write` on the build: GREEN, 9 of 9 invariants, 6 of 6 plants
RED. `tests/test_cl810_live_path_residue_def.py`: 12 tests; on HEAD 10 RED and 2 GREEN (the (f) exact-fill and
tolerance twins); the (d) plants are RED on HEAD only because the grade does not exist there, so their guard value is
forward: a later change that hides a released gate or a non-converging end under IN_FLIGHT reds them. 12 of 12 GREEN
built. Focused (`tools/suite_time.py focused --run`, 8 paths): 491 collected, 491 passed.

**Agreement (build):** the three legs agree on what was built: the arena's after-count matches 1.1's prediction to the
ordering, the sources' heal-then-judge (S1, S3, J3) is the liveness leg, and the code now records an unread floor as
UNKNOWN as its consumer's docstring said. They DISAGREE on one point left open: 3.4 asked for a reconcile "with the
trade ledger" to clear an overfill's gate, and the bot's reconcile does not read the ledger. Stated as a limit, not
built.
