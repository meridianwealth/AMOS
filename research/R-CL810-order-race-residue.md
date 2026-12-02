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
