# R-CL796: the four scoped-stop readings A9 self-resolved in building CL-796 (F204), four steps for R-CL796-1, R-CL796-2, R-CL796-3 and R-CL796-4

Session A6, worktree wt-A6, 2026-12-21, base 26d5ab34. Hand F204-KILL-SCOPE-UNCONSULTED#3 (batch B-2026-11-30,
Hussain "approved"). The build is A9's: bb58804b (addendum 1364) and 0db18dcd (addendum 1366), with its note
`research/R-CL796-kill-scope-consumers.md`. That note states the four readings as PROVISIONAL under addendum 718, but
it predates F272 / CL-1043 and never ran the four steps on them. F204's close F204-20261130T164444Z-368 came back
NOT_CLOSED on check A: *"R-CL796-1: self-resolved, and no note the build cites carries it, so its four steps are not
shown"*, and the same for R-CL796-4. The check read the range "R-CL796-1 to R-CL796-4" in addendum 1454 by its two
ends. All four readings are owed the same steps, so all four are carried here.

The readings, as built (quoted from addendum 1364):
- **R-CL796-1:** *"a scoped stop holds EXITS as well as entries, as the GLOBAL switch does in bar_orders."*
- **R-CL796-2:** *"a scoped stop in the single-instrument live loop cancels its working orders and keeps it reading,
  so a person's re-arm resumes it. A GLOBAL stop still ends it."*
- **R-CL796-3:** *"the probe's reading holds the BUY, never the SELL that unwinds a filled BUY (the §32 stranding
  hazard)."*
- **R-CL796-4:** *"an INSTRUMENT stop matches the symbol or its bare form. This over-holds a dotted share class
  carried bare, and never under-holds."*

**Four-step: step 1 of 4**

## 1. Step 1 — the readings routed, then every option broken alone on our stores

### 1.0 Route (R4)

The claim is not a defect claim in the code. It is that four readings, each a choice the build made, are shown to no
one as researched. Routed in order:
1. Our cached data: section 1.1 below. No scoped switch file has ever been written in the live tree.
2. The docstrings:
   - `adaptive_apex/runtime/kill_switch.py` `instrument_keys` states R-CL796-4: *"A dotted share class carried bare
     (`BRK.B`) also reads `BRK`: that over-holds, never under-holds, and is a stated limit."*
   - `adaptive_apex/runtime/execution_probe.py` (`__init__`) states R-CL796-3: *"The SELL that unwinds a filled BUY
     is NOT held by it: a stop between the two legs would strand a real position (the section 32 hazard) —
     PROVISIONAL"*.
3. Provenance and its scope: addendum 1364's RULINGS line, *"R-CL796-1, R-CL796-2, R-CL796-3 and R-CL796-4,
   PROVISIONAL under addendum 718, routed to Hussain via amos-assistant"*.
4. Consumers:
   - `adaptive_apex/runtime/bar_orders.py` `preflight` refuses any intent, entry or exit, when the reading is not
     enabled (`kill_switch.get("enabled") is not True`). That is R-CL796-1.
   - `adaptive_apex/run_live_loop.py` maps `HOLD_SCOPE` to `bot.halt_and_cancel(...)` and `continue`, and `STOP`
     to `break`. That is R-CL796-2.
   - `scripts/crypto_probe_run.py` and `adaptive_apex/runtime/execution_probe.py` read before the BUY. That is
     R-CL796-3.
   - `adaptive_apex/run_live_bot.py` and `scripts/loop_bars.py` read `order_reading` per order.
5. The store of what happened: 1.1.
6. The ledger: addenda 1364, 1366 and 1454. No ruling on any of the four is recorded after addendum 1366; the ledger
   was searched for "R-CL796" to its end on 2026-12-21.

### 1.1 Measured on this tree (26d5ab34, live tree read-only)

Script `research/data/R-CL796-four-steps/step1_measure.py`, output `research/data/R-CL796-four-steps/step1_measure.json`.
- **Kill-switch files under `data/`, every depth: 1.** It is `data/kill_switch.json`, the GLOBAL file. **Scoped
  files ever written: 0.** None of the four readings has yet governed a real event. Each is a choice about the first
  one.
- **`data/tester/live_orders.jsonl` (T2's live journal) does not exist: 0 rows.** No live bar-loop or T2 order has
  been sent, entry or exit.
- **The instrument universe: 1,239 symbols.** It is the tester registry (46) plus
  `data/prospecting/instrument_universe_synced.yaml`, `instrument_universe_discovered.yaml` and
  `config/instrument_universe.yaml` (1,238 `symbol:` lines). 1,238 are dotted. Suffixes: CC 556, US 408, FOREX 154,
  HK 26, TO 25, TSE 22, SW 12, KO 11, AU 10, LSE 4, AS 3, PA 2, CO 2, XETRA 2, SG 1.
- **R-CL796-4's over-hold, measured with the shipped `instrument_keys`.** On this universe, **7 bare keys hold
  more than one listing:** ASML (AS, US), AZN (LSE, US), BHP (AU, US), RIO (AU, US), ROP (SW, US), SAP (US, XETRA)
  and SU (PA, TO). Each pair is in two regions. The store carries no issuer field, so whether a pair is one company
  is not on our stores. SU.PA (FR) and SU.TO (CA) are two different companies, by general knowledge and not from a
  store. **One-letter share classes (the `BRK.B` shape the docstring names): 0.** The stated limit names a shape
  this universe does not carry. Its real instances are cross-listings.
- **R-CL796-3's window, the probe store `data/live/postonly_probe/P803A.jsonl`:** 4 BUY intents and 1 SELL intent.
  The gap from each BUY to the next SELL was 710.5, 408.1, 91.3 and 76.0 s. A stop written in that window meets the
  unwind leg.

### 1.2 R-CL796-1 (exits under a scoped stop), the options, each broken alone

- **O1a — hold exits as well as entries (as built; GLOBAL's semantics in `bar_orders.preflight`).**
  - Break: a position on the stopped scope stays open until a person re-arms. Nothing tells anyone it is held,
    because `scoped_states` has no observer (addendum 1454 LEFTOVER `LIMIT — scoped_states unobserved`).
  - On our stores the stranded exposure today is 0: 0 scoped files and 0 live bar-loop orders.
- **O1b — pass an order that only reduces the position (the NFA 9046 shape cited in A9's note).**
  - Break 1: a scope is stopped because something about it is wrong, such as a bad feed, a misbehaving venue or a
    rule firing in error. An exit priced on that same wrong input is still sent. Knight's errant orders were sells
    as well as buys.
  - Break 2: GLOBAL holds exits (`preflight`), so a scoped stop would be weaker than GLOBAL in one direction. The
    operator's one rule, "a stop holds the order", would then depend on scope.
  - Break 3: `bar_orders` knows an intent's kind (`ENTRY` or exit), not whether the exit reduces a position the
    venue holds. "Reduce-only" would rest on our book agreeing with the venue's, which is CL-64's triangle.
- **O1c — hold exits, and tell a person the moment one is held.**
  - Break: it needs the observer the LEFTOVER names, which is a new alert. O1a does not need one.
  - On the stores the alert would have fired 0 times.

### 1.3 R-CL796-2 (the single-instrument live loop under a scoped stop), the options, each broken alone

- **O2a — cancel working orders, keep the loop reading, and resume on a person's re-arm (as built).**
  - Break: the loop idles, polling every 5 s with a no-trade body. A forgotten stop holds it silently, because
    `scoped_states` is unobserved, the same break as O1a.
- **O2b — end the loop, as GLOBAL does.**
  - Break: a re-arm alone does not resume it, so it needs a restart. If the Loop Manager restarts it while the
    scoped file still reads false, it holds again on its first cycle, which is restart churn.
  - The GLOBAL file is the loop's own whole scope, and the loop trades exactly one instrument on one venue. So for
    this loop a VENUE or INSTRUMENT stop on its own pair means the same as GLOBAL, except for what the other loops
    do.
- **O2c — keep running and leave working orders working.**
  - Break: a working order fills after the stop. The CL-64 triangle that `halt_and_cancel` exists for (F23) would
    reopen. Rejected on the code's own settled rule.

### 1.4 R-CL796-3 (the probe's unwind SELL), the options, each broken alone

- **O3a — hold the BUY, never the unwinding SELL (as built).**
  - Break: if the stop is a VENUE stop written because the venue misbehaves, the SELL still goes to that venue.
  - The window measured on P803A is 76 to 711 s between legs, long enough for a stop to land inside it.
- **O3b — hold both.**
  - Break: a filled BUY is left as a real open position on a stopped venue. That is the section 32 stranding hazard
    the probe's docstring names, and nothing in the probe owes an unwind later.
- **O3c — hold the SELL only on a VENUE stop, and pass it on an INSTRUMENT or STRATEGY stop.**
  - Break: it adds a per-scope exception that no other sender has, so the probe's rule would differ from every
    other sender's.

### 1.5 R-CL796-4 (how an INSTRUMENT stop matches a symbol), the options, each broken alone

- **O4a — match the symbol or its bare form (as built).**
  - Break, measured: a stop written bare holds every listing with that bare form. On our universe that is 7 bare
    keys over 14 listings, and at least one pair (SU) is two different companies.
  - A stop written on the full spelling (`SU.PA`) holds only orders carrying `SU.PA`. ~~Every order carrying
    `SU.PA` also reads the bare `SU` file, so O4a never under-holds.~~
  - *(Dated correction, 2026-12-21, same session, before step 2. The struck sentence is wrong. It was checked by
    running the shipped `order_reading` on a temp root: a stop written false under `BTC-USD.CC` reads
    `enabled` False for an order carrying `BTC-USD.CC`, and `enabled` True for an order carrying `BTC-USD`. The live
    loop carries that bare spelling. `instrument_keys` adds the bare form of the ORDER, never of the STOP.)*
  - **So O4a UNDER-holds in one direction:** a stop written in the vendor spelling does not hold an order carried
    bare. This is logged as CL-1473 (F204, K14; vault 59477c02, door lines 70a7036b). The 556 `.CC` crypto symbols
    are the exposed set: their vendor spelling is the bar loop's, and their bare spelling is the live loop's
    (`trade_via`).
- **O4d, raised by that measurement: hold when the stop key equals the order key, equals the order's bare form, or
  has the order key as ITS bare form.**
  - A stop on `BTC-USD.CC` then holds a bare `BTC-USD` order.
  - A stop on `SU.PA` would also hold an order carried bare `SU`. That over-holds, because a bare `SU` does not say
    which listing it is.
  - A stop on `SU.PA` would still never hold an order carried `SU.TO`.
  - Break: a bare order now has to find every scoped file whose bare form is its key. That is a directory read per
    order instead of a fixed set of paths, and it needs its own plant.
- **O4b — exact symbol only.**
  - Break, measured: the bar loop's orders carry the vendor spelling (`BTC-USD.CC`) and the live loop the bare one
    (`BTC-USD`) (`instrument_keys` docstring). A stop written in one spelling misses the other sender. That is an
    UNDER-hold, the unsafe direction, for all 556 `.CC` crypto symbols.
- **O4c — match by a canonical instrument id (the vendor symbol mapped to the venue pair, `trade_via`, or an
  ISIN).**
  - Break: the universe YAML carries `trade_via` for crypto only and no ISIN field (read 1.1). A mapping miss has to
    fail closed (hold), so O4c still needs O4a's fallback.

**What step 1 leaves to step 2:**
- whether any binding or SRO text lets exits through a firm's own scoped stop, or holds them;
- whether a stopped process should idle or exit;
- what the literature says about a stop between two legs;
- what identifies an instrument across venues.
