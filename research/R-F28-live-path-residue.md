# R-F28 — the live order path's residue: a short fill, and two runners on one account

*Cluster `F28-LIVE-PATH-RESIDUE` (logged by F23's triangle, addendum 615), two
fault rows: CL-121, CL-122. Folded as `L23 CR-LIVE-PATH-RESIDUE`. Written
2026-10-07. Gate: `scripts/mc_f28_live_path.py`. Tests:
`tests/test_f28_live_path_residue.py`. Model: Opus 5.5.*

Three legs, each a different provenance class: graded external sources (§2),
our own code and machine measured (§3), and simulation through the REAL bot
and real processes (§4). Where they disagree, §5 says why. **Nothing here
trades:** `config/system.yaml` reads `live.enabled: false` and
`run_live_loop.py` hard-codes `validate_only=True`; both are untouched.

---

## 1. Station 1 — both rows re-measured; both rows were narrower than the defect

| Row | The row says | Measured 2026-10-07 |
|---|---|---|
| CL-121 | a SHORT fill latches ERROR at two call sites; "NO measurement exists" | **Measured first (R4 c):** on F23's Kraken-faithful venue, production K=2 settle, every ordering to length 5 holding a short fill — **4,749 of 17,448 (27.2%) latched ERROR** with the venue's quantity recorded as zero: 3,982 at `sync_order_into_lifecycle`, 767 at `on_entry_ended`. A **third** path the row does not name, found by the gate: a FULL fill applied, then a lagged read reporting it short, latched ERROR over a correct position. A **fourth**, smaller: a re-read overwrote a named DUST reason with the generic one. |
| CL-121 | "how a partial is completed or unwound may touch the exit ruling" | `LiveBot` submits **no exit at all** (no `evaluate_exit` / `on_exit_submitted` call) — the exit half of "any short fill" is unreachable in production and is NOT built here; it is inherited by whoever builds 447's OCO. |
| CL-122 | names `run_live_loop.py` | **Two** order-sending runners build `LiveBot` on the configured broker: `run_live_loop.py` and **`run_live_bot.py`**, which the row does not name — it passes no `validate_only` and gates only on `live.enabled`. `run_paper_live_loop.py`, `scripts/t2_live_run.py`, `scripts/run_execution_probe.py` build adapters but no order-sending bot. |
| CL-122 | "the estate has paid for the shape twice" | Held. Kraken itself offers no guard: a second client fails only at random on the nonce (§2). |

**An existing module, found late and reconciled:** `runtime/partial_position.py`
(B3-3, M14) already owns the judgement of a partial fill (`assess_fill`,
`FILL_TOLERANCE`) and states that "complete it, unwind it, or hold — ... is a
sizing and governance question this module has no standing to answer". The
inventory's `--check partial` listed it among 21 modules and this session read
the first three; the scenario harness's citation of `observe_remainder`
surfaced it. The build now uses `assess_fill` as the live bot's ONE definition
of "short" (§6), and `R-F28-1` names the question it answers.

## 2. Leg one — graded sources (primary first; the contrary leg read)

*Quote provenance:* Kraken, FIX and Microsoft quotes were read through a
summarising fetch and may carry small wording drift — **verify before any
ruling leans on the exact words**. freqtrade, Hummingbot and NautilusTrader
were read as raw source at pinned commits; FIA 2024 and the SEC Knight order
by PDF text extraction; RTS 6 from legislation.gov.uk (UK-retained text).

| Grade | Source | What it says (quoted) | Bears on |
|---|---|---|---|
| A | FIX Latest, CumQty(14), AvgPx(6), LeavesQty(151) — normative standard | CumQty: "Total quantity (e.g. number of shares) filled." AvgPx: "Calculated average price of all fills on this order." LeavesQty: "If the OrdStatus (39) is Canceled ... then LeavesQty could be 0, otherwise LeavesQty = OrderQty (38) - CumQty (14)." OrdStatus Canceled: "Canceled order with or without executions". | CL-121: the position is what FILLED, at its average price; a cancel with executions is a normal end |
| A | The Open Group Base Specifications, `fcntl()` | "All process-owned locks ... shall be removed when any file descriptor for that file is closed by that process ... or the process holding that file descriptor terminates." | CL-122: the OS releases on death |
| A | Commission Delegated Regulation (EU) 2017/589 (RTS 6), Art. 16(5), Art. 17(3) — **contrary leg** | "real-time alerts to assist staff in identifying unanticipated trading activities ... a process in place to take remedial action as soon as possible"; "reconcile its own electronic trading logs with information about its outstanding orders and risk exposures as provided by the trading venues" | CL-121: exposure the venue reports must be reconciled and alerted — argues for escalation |
| A | SEC, In the Matter of Knight Capital, Release 34-70694 (2013), ¶23 — **contrary leg** | the "33 Account" held "positions resulting from executions that Knight received back from the markets that its systems could not match to the unfilled quantity of a parent order ... it did not link this account to any automated controls" | CL-121: unmatched fills nobody watched — the harm of an unmanaged held quantity |
| A | Lo, MacKinlay & Zhang (2002), J. Financial Economics 65:31–71 | "Limit orders incur no price impact, however, their execution time is uncertain"; models "time-to-first-fill and time-to-completion" separately. DOI **cited and not quoted**. | CL-121: partial execution is a normal, modelled state |
| A | Albers, Cucuringu, Howison & Shestopaloff, Quantitative Finance (2025), DOI 10.1080/14697688.2025.2515933 | "discrepancies between the actual and expected outcomes are due to intermittent LOB updates during a time span resulting from delays on the exchange" (abstract) | CL-121: on crypto venues the fill a taker gets differs from the one expected |
| B | Kraken support, "Market price protection" (Kraken sells the exchange service) | "If the full order cannot be executed within this limit, it will be partially filled, and any remaining quantity will be canceled." | CL-121: short fills are ROUTINE at our venue, not exotic |
| B | Kraken support, partially filled orders | "Orders partially filled before March 2021 would display as 'Cancelled' due to being 'Out of funds'." The NEW status is not named in any Kraken source read. | CL-121: closed-vs-canceled is undocumented → both call sites go to one transition |
| B | Kraken API, `AssetPairs` / support, minimum order size | `ordermin`: "Minimum order size (in terms of base currency)"; "There is no way for us to make exceptions to the minimums" | CL-121: below the floor no order can exit — DUST is a person's |
| B | Kraken support, small balances | "You can only convert small balances once every 24 hours" (app/web; no API named) | CL-121: dust leaves only by a manual, rate-limited act |
| B | Kraken support, invalid nonce; API auth guide | "Create multiple API keys and use a different key for each ... trading bot"; "Problems can arise from requests arriving out of order due to API keys being shared across processes" | CL-122: the venue does not exclude a second client; a per-KEY lock would miss the case |
| B | freqtrade, `freqtradebot.py` (volunteer project, sells nothing) | on an entry cancelled after a partial fill, the trade keeps the filled amount ("Partial ... order timeout ... Filled: {filled_amount}"); refuses to cancel where it "would result in an unexitable trade" | CL-121: adopt the filled amount; dust is the edge |
| B | NautilusTrader `docs/concepts/positions.md` (Nautech Systems; a commercial offering is believed, not verified) | "The execution engine creates positions when orders fill"; "The system opens a position on the first fill" | CL-121: position from fills, not from the order |
| B | Hummingbot `position_executor.py` (Hummingbot Foundation, funded by exchange partnerships) | `if self.amount_to_close >= self.trading_rules.min_order_size` — otherwise no close order and the executor shuts down | CL-121: **the counter-example refused** — dust silently abandoned |
| B | FIA, "Best Practices for Automated Trading Risk Controls" (2024; trade association) — **contrary leg** | "In the event of a discrepancy, the responsible party may take action immediately to address trading risk"; "After a configurable number of repeated executions, the strategy should be disabled until an authorized person re-enables it." | CL-121, CL-122: escalate discrepancies; disable on repetition |
| B | Microsoft Learn, `LockFileEx` (Microsoft sells Windows) | "If a process terminates with a portion of a file locked ... the locks are unlocked by the operating system. However, the time it takes for the operating system to unlock these locks depends upon available system resources." | CL-122: release on death, timing variable → bounded retry |
| B | Linux man-pages, `fcntl_locking(2)`, `flock(2)` | fcntl: "If a process closes any file descriptor referring to a file, then all of the process's locks on that file are released"; flock: released "when all such file descriptors have been closed" | CL-122: flock, never fcntl record locks |
| B | systemd project, `daemon(7)` | "This must be implemented in race-free fashion so that the PID file is only updated when it is verified at the same time that the PID previously stored in the PID file no longer exists" | CL-122: the race a pid file must solve; a lock avoids it |
| C | M. Kleppmann, "How to do distributed locking" (2016, blog) | "if the GC pause lasts longer than the lease expiry period ... it may go ahead and make some unsafe change" | CL-122: why no LEASE — read, and shaping nothing |
| E | Pre-registered here and run (§3): Windows lock release time after a force-kill | hypothesis: under 1 s in ≥ 95% of 40 trials | CL-122: `ACQUIRE_TIMEOUT_S` |
| E | Worth pre-registering, NOT measurable today: the share of our own Kraken entries ending `vol_exec < vol`, and how many below `ordermin` | no live entry has filled; one real ISUS fill exists (2026-08-05) | CL-121: how often the adoption path will run |

## 3. Leg two — our own code and machine, measured

* **CL-121 BEFORE (derived from data — the real `LiveBot`, F23's
  `KrakenVenue`, K=2 settle, exhaustive to length 5):** 4,749 of 17,448
  short-fill orderings latched ERROR (27.2%). On the harness's own venue
  (which cannot be asked by client id): 4,118 of 17,448. In both, 1,838 /
  1,392 more were a partial still WORKING at settle — in flight, not this
  defect, though the harness classes them DIVERGED (§7).
* **CL-122 (measured, 40 trials each, this machine, 2026-10-07):** after a
  force-kill the lock was takeable in **median 0.306 s, p95 0.349 s, max
  0.380 s** (`taskkill`'s own start-up included); after a clean exit with no
  explicit unlock, median 0.004 s. Hypothesis (< 1 s in ≥ 95%) held.
  `ACQUIRE_TIMEOUT_S = 5.0` is chosen a priori as more than ten times that
  maximum.
* **CL-122, the real runners (measured):** with the lock held, starting
  `python -m adaptive_apex.run_live_loop` and `python -m adaptive_apex.run_live_bot`
  — each refused in 5.3 s, before any adapter was built, naming the holder's
  pid and entry point.

## 4. Leg three — simulation through the real code

`scripts/mc_f28_live_path.py`, seeds 20261007 and 20260930, exhaustive to
length 5 over the alphabet extended by PARTIAL, CLOSE_SHORT and STALE_POLL
(23,020 short-fill orderings) plus 3,000 sampled worlds: the headline figures
are in addendum 628 and the artifact `artifacts/mc_f28_live_path.json`.
Plants: policy ERROR, no confirmation, no dust guard, no re-read rule, no
lock, a pid-file guard — each must go RED, each twin on the same path quiet.

## 5. Where the legs disagree, and why

* **The contrary leg (RTS 6, Knight, FIA) against the practitioners
  (adopt).** Reconciled, not ranked: the contrary leg's harm is exposure
  NOBODY WATCHES. Today's ERROR records the held quantity as ZERO and manages
  nothing — that is Knight's "33 Account" shape, not a defence against it.
  Adopting the CONFIRMED filled quantity puts the exposure in the book the
  reconciler and the kill switch already watch, and every adoption is recorded
  (`last_entry_outcome`). Where no automated act CAN manage it — below the
  venue's minimum — the contrary leg wins outright: DUST is ERROR, a person's.
* **freqtrade against Hummingbot on dust.** freqtrade refuses to create dust
  (it leaves the entry working); Hummingbot abandons it silently. Our entry is
  ended by the VENUE, so freqtrade's option does not exist for us; Hummingbot's
  is the silence the contrary leg forbids. Hence: name it and stop.
* **The vault (R-F16-2, RATIFIED) against the code's new behaviour.** R-F16-2
  ruled "goes to ERROR on any fill" on the stated ground that "the bot already
  refuses partial fills" (`live_lifecycle`'s own docstring) — a declared gap.
  Clause (c) of R4 cuts both ways: the gap explained the absence of an
  adoption path, not the rightness of ERROR. Building the path re-opens the
  clause, so it goes in as a provisional self-resolution, not silently (§6).
* **`partial_position` (B3-3) against the bot.** The module defined "partial"
  with a tolerance; the bot compared `filled < requested` bare. Two answers to
  one question is the defect shape the estate forbids — the bot now asks
  `assess_fill`.

**Agreement:** the three legs agree that the position is what FILLED (FIX, the
engines, the measurement), that a residue below the venue's minimum cannot be
managed automatically (Kraken, freqtrade, the gate's dust world), and that a
process-lifetime OS lock is the honest single-instance guard (POSIX, Microsoft,
daemon(7), the measurement). They disagree only on whether an automated system
may hold an unexpected fill at all — the contrary leg is reconciled above, by
the observation that ERROR is the unwatched state, not the watched one.

## 6. What was decided, and the ruling it needs

* **R-F28-1 — SELF-RESOLVED PROVISIONALLY**, under the delegation of addendum
  477 and this session's instruction: a confirmed short entry (two identical
  reads) at or above the venue's minimum OPENS at its filled quantity and
  average price; below the minimum it is DUST (ERROR, a person's); a short
  entry is a fill for the unfilled-run counter. It **amends the fill clause of
  the RATIFIED `R-F16-2`** (addendum 625) and **answers `partial_position`'s
  declined question with "hold"** — never "complete", never "unwind". B3-3's
  two limbs hold: the filled quantity is recorded, never the intended one, and
  nothing completes it. **Revert is one word:** `PARTIAL_ENTRY_POLICY = "ERROR"`
  restores R-F16-2's clause exactly, pinned by a test. Nothing trades before
  Hussain confirms.
* **The re-read rule (no ruling needed — it applies an existing one):**
  executed volume only grows (FIX CumQty; `live_order_state`'s forward-only
  rule, 447 F2), so a lower read of the applied entry changes nothing and a
  higher one raises it.
* **CL-122 — no ruling:** one live runner per VENUE account, a process-lifetime
  OS lock, keyed on the venue (over-exclusion of a second account at one venue
  fails closed and is separable by an explicit `account_label`).

## 7. Limits, stated

* **K=2 confirmation's own limit:** two consecutive stale reads adopt an
  understated quantity; the next truthful read raises it (the gate measures
  both, `S5`). F23's picture repair is the second layer.
* **An unknown minimum is recorded UNKNOWN and does not refuse**; the exit's
  venue refusal would then be the classed PERMANENT path. No exit exists today.
* **The lock does not cover** a process that never asks (pinned by a static
  test over every order-sending entry point), a second machine or profile, a
  synced folder, a second API key used elsewhere (F23's foreign-order
  quarantine is that backstop), or a hung holder.
* **The harness classes a partial still WORKING at settle as DIVERGED.** That
  is a classifier question about an order in flight; changing it is a CHECK
  act and is not taken here (R3).
* **F23's triangle (`scripts/f23_race_triangle.py`) detects a single-instance
  guard by literal strings inside `run_live_loop.py`**, so it reads False for a
  guard that lives in its own module. A CHECK repair, recorded, not taken.
* **OVERFILLED** (`assess_fill`: more than requested) still passes to the
  full-fill path unchanged — a venue fault this cluster does not own.
