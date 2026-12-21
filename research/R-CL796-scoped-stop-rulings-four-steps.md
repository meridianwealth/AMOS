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

**Four-step: step 2 of 4**

## 2. Step 2 — the sources at each break, graded

A `research-leg` subagent fetched these sources on 2026-12-21. Its own caveat is carried with them: the fetch tool
returns a page through a summarising model and splits long sentences into fragments, so "…" marks a join between
fragments. Two quotes could not be re-fetched in this run and come only from our own store,
`research/R-F268-live-order-path-four-steps.md` section 2.3. They are marked SECOND-HAND and NOT USED, so no
decision below rests on them.

### 2.1 R-CL796-1 (exits under a scoped stop)

| Grade | # | Source | Locator | Quote (verbatim, as fetched) | Which way |
|---|---|---|---|---|---|
| A | S1 | NFA Interpretive Notice 9046 (SRO rule, US futures order routing), https://www.nfa.futures.org/rulebook/rules.aspx?RuleID=9046&Section=9 | Post-Execution Controls | *"The system should also allow the Member to block subsequent orders, either in their entirety or by kind"* … *"(e.g., to block orders that create a new position or increase an existing position"* … *"but not orders that liquidate some or all of an existing position)."* | Lets exits through. It PERMITS a by-kind block; it does not require one |
| A | S2 | EU RTS 6, Delegated Reg. 2017/589, Art. 12(1) (UK-onshored text; marked revoked by 2023 c.29), https://www.legislation.gov.uk/eur/2017/589/article/12 | Art. 12(1) | *"An investment firm shall be able to cancel immediately, as an emergency measure, any or all of its unexecuted orders"* … *"('kill functionality')."* | Neutral: orders only, silent on exits and positions |
| A | S3 | RTS 6 Art. 15(5), https://www.legislation.gov.uk/eur/2017/589/article/15 | Art. 15(5) | block or cancel orders that *"risk compromising the investment firm's own risk thresholds."* | Holds by risk, not by side. That an exit compromises no threshold is our inference |
| B | S4 | Cboe CFE Risk Management Specification, Kill Switch Control (the exchange's spec of its own tool; Cboe sells exchange services), https://www.cboe.com/document/tech-spec/content/technical-specifications/cboe-titanium-cboe-futures-exchange-risk-management-specification/risk-controls-summary/kill-switch-control | Risk Controls Summary | *"Activating a Kill Switch for an EFID causes all new orders/quotes on the EFID and product type to be rejected"* | **The other way:** a scoped kill (one EFID, one product type) rejects every new order, exits included |
| B | S5 | Kraken support, trading modes (the venue we trade on; it sells trading), https://support.kraken.com/articles/360055614211 | "Cancel Only" | *"Pending (open) orders can be cancelled but new orders cannot be placed."* | **The other way**, but this is the venue's own market state and not a firm-side switch |
| C | S6 | FIA, "Best Practices for Automated Trading Risk Controls and System Safeguards", July 2024 (FIA is the trade body of clearing firms, exchanges and trading firms) | §1.5 | SECOND-HAND, NOT USED: *"It also may allow for risk-reducing orders while preventing risk-increasing orders."* | Lets exits through; the PDF did not decode in this run |

The leg found no paper or regulator note on positions stranded after a kill.

### 2.2 R-CL796-2 (idle until re-armed, or exit)

| Grade | # | Source | Locator | Quote (verbatim, as fetched) | Which way |
|---|---|---|---|---|---|
| A | S7 | RTS 6 Art. 15(3), https://www.legislation.gov.uk/eur/2017/589/article/15 | Art. 15(3) | *"the trading system shall be automatically disabled until re-enabled by a designated staff member."* | Disabled, and a person re-arms. Silent on whether the process lives |
| A | S8 | RTS 6 Art. 15(6), https://www.legislation.gov.uk/eur/2017/589/article/15 | Art. 15(6) | *"subject to verification by the risk management function and authorisation by a designated individual"* | A held order is released only by a named person |
| A | S9 | SEC Rule 15c3-5, https://www.law.cornell.edu/cfr/text/17/240.15c3-5 | (c)(1)(ii) | *"Prevent the entry of erroneous orders, by rejecting orders that exceed appropriate price or size parameters"* | Prevention at entry implies a gate that is still running |
| B | S10 | Cboe CFE Risk Management Specification, Kill Switch Control (Cboe sells exchange services), https://www.cboe.com/document/tech-spec/content/technical-specifications/cboe-titanium-cboe-futures-exchange-risk-management-specification/risk-controls-summary/kill-switch-control | same | *"Orders and quotes will be rejected until either the associated Kill Switch is reset or the CFE system is restarted"*; *"Kill Switches can only be reset by contacting the CFE Trade Desk."* | The switch latches, and only a person resets it |
| B | S11 | Fowler, "CircuitBreaker" (Fowler sells consulting through Thoughtworks, and books), https://martinfowler.com/bliki/CircuitBreaker.html | body | *"Operations staff should be able to trip or reset breakers."* | The process stays up, and a person resets it |
| A | S12 | Candea & Fox, "Crash-Only Software", USENIX HotOS IX (2003; a workshop paper, not replicated), https://www.usenix.org/conference/hotos-ix/crash-only-software | Abstract (abstract-only, NOT USED for a decision) | *"There is only one way to stop such software—by crashing it—and only one way to bring it up—by initiating recovery."* | **The other way:** stop by exiting and recover by restarting. Its scope is Internet services |
| C | S13 | SEC Rel. 34-70694, Knight Capital (2013) | ¶21 | SECOND-HAND, NOT USED: *"Knight also did not have procedures in place to halt SMARS's operations in response to its own aberrant activity."* | A halt decided in advance; the PDF did not decode |

### 2.3 R-CL796-3 (the unwind leg when a stop lands between legs)

| Grade | # | Source | Locator | Quote (verbatim, as fetched) | Which way |
|---|---|---|---|---|---|
| A | S1 | NFA Interpretive Notice 9046, https://www.nfa.futures.org/rulebook/rules.aspx?RuleID=9046&Section=9 | Post-Execution Controls | *"but not orders that liquidate some or all of an existing position)."* | Lets the unwind through |
| B | S14 | Paradigm, "Watch your legs", Aug 2022 (Paradigm sells atomic multi-leg block execution), https://paradigm.co/blog/watch-your-legs | body | leg risk is *"the risk that the execution of any of the legs of a multi-leg trade fails to achieve its desired objective."* | A first leg left alone is unhedged exposure. Its scope is a spread's partial fill |
| A | S8 | RTS 6 Art. 15(6), https://www.legislation.gov.uk/eur/2017/589/article/15 | Art. 15(6) | *"subject to verification by the risk management function and authorisation by a designated individual"* | **The other way:** a held order goes out only on a person's authorisation, never automatically |
| B | S5 | Kraken support, trading modes (the venue; it sells trading), https://support.kraken.com/articles/360055614211 | "Cancel Only" | *"new orders cannot be placed."* | **The other way**, at the venue: in that state the venue refuses the unwind whatever we decide |

The leg found no exchange or regulator text on a stop that lands between two legs.

### 2.4 R-CL796-4 (what identifies an instrument)

| Grade | # | Source | Locator | Quote (verbatim, as fetched) | Which way |
|---|---|---|---|---|---|
| B | S15 | OpenFIGI API documentation (Bloomberg sells data), https://www.openfigi.com/api/documentation | idType values | BASE_TICKER: *"An indistinct identifier which may be linked to multiple instruments."* | A bare ticker is ambiguous across listings: that is O4a's over-hold, named by the identifier's own issuer |
| A | S16 | ISO 10383 MIC, registration authority page, https://www.iso20022.org/market-identifier-codes | page body | *"a universal method of identifying exchanges, trading platforms, regulated or non-regulated markets"* | The suffix (the venue) is a separate identifier from the instrument |
| B | S17 | IBKR TWS API, Contracts (IBKR sells brokerage), https://interactivebrokers.github.io/tws-api/contracts.html | intro | *"The simplest way to define a contract is by providing its symbol, security type, currency and exchange."* | **The other way, in practice:** symbol plus venue is enough to identify an order's instrument |
| B | S18 | IBKR TWS API, Basic Contracts, https://interactivebrokers.github.io/tws-api/basic_contracts.html | Stocks | *"you would also need to specify the primary exchange attribute to uniquely define the contract."* | Even symbol, currency and exchange can collide |

ISO 6166 (ISIN) could not be fetched (iso.org 403, ANNA 404). No primary listing source was read for SU.PA, SU.TO,
ROP.SW or ROP.US. Step 1's collisions rest on our universe store, and the issuer of each listing is not on it.

### 2.5 Read across the breaks

- **Exits (R-CL796-1).**
  - The only A text that lets exits through, S1, permits a block "by kind". It does not require one.
  - The two venue kill switches read here, S4 and S5, hold every new order, exits included.
  - RTS 6, S2 and S3, is silent on side.
  - So no binding text requires O1b. The firm-side precedent in our own code (GLOBAL holds exits) agrees with the
    venues.
  - S1's "by kind" is the shape of a later per-kind refinement, if one is ever wanted.
- **Idle or exit (R-CL796-2).**
  - S7, S8 and S10 all make the re-arm a person's act, and none requires the process to exit.
  - S12 argues for exiting. It is a workshop paper about Internet services, and our loop's restart would hold again
    at once (step 1, O2b).
- **The unwind (R-CL796-3).**
  - S1 lets it through. S8 holds a blocked order until a person authorises it.
  - S5 means the venue may refuse it regardless.
  - S14 measures the cost of a leg left open.
  - No source addresses a stop between our two legs, so this rests on our own measurement: the 76-711 s window.
- **Identity (R-CL796-4).**
  - S15 names the bare ticker as ambiguous, which is the over-hold.
  - S17 and S18 say symbol plus venue identifies the instrument in practice.
  - No source addresses an UNDER-hold. That direction is CL-1473, and it is measured, not sourced.

**Four-step: step 3 of 4**

## 3. Step 3 — the options refined, and the recommendation for each reading

All four stay PROVISIONAL and self-resolved under addendum 718, routed to Hussain through amos-assistant.

### 3.1 R-CL796-1: RECOMMEND O1a, keep holding exits

**The recommendation:** a scoped stop holds exits as well as entries, as GLOBAL does.

**The reason:**
- No A source requires exits to pass. NFA 9046 (S1) permits a block "by kind" and does not require one.
- Both venue kills read (S4, S5) hold every new order.
- The estate's own GLOBAL switch holds exits, and a scoped stop weaker than GLOBAL in one direction would make "a
  stop holds the order" depend on scope (step 1, O1b break 2).
- O1b also rests on our book agreeing with the venue's (O1b break 3).

**O1c's tell is not dropped. It is already the open LIMIT `scoped_states unobserved`** (addendum 1454) and is not
built here.

**What would change it:** a ruling that a scoped stop is a "no new risk" stop (S1's by-kind block), which is a
policy for Hussain.

### 3.2 R-CL796-2: RECOMMEND O2a, cancel working orders and idle until a person re-arms

**The reason:**
- RTS 6 (S7, S8) and Cboe (S10) make the re-arm a person's act and the stop a latch. Neither requires the process
  to exit.
- O2b's exit is answered by a restart that holds again at once.
- O2c re-opens the CL-64 triangle.
- S12, which argues for exiting, is a workshop paper about Internet services and was read at abstract level only
  (NOT USED).

**Carried limit:** an idle loop is told to no one until `scoped_states` has an observer. That is the same LIMIT as in
3.1.

### 3.3 R-CL796-3: RECOMMEND O3a, the probe holds the BUY and lets the unwind SELL through

**The reason:**
- The probe's position is a test position bounded by its ruling's notional limit (`PROBE_RULINGS`).
- A filled BUY left open on a stopped venue is the larger and unbounded-in-time exposure (S14; the section 32 hazard).
- NFA 9046 (S1) lets a liquidating order through.

**Against it, stated:** RTS 6 Art. 15(6) (S8) releases a held order only on a person's authority. The probe's unwind
is pre-authorised by the probe ruling that authorised the BUY, so it is not a release of a held order. A VENUE stop
written because the venue misbehaves still sends that SELL there, and S5 means the venue may refuse it anyway.

**Carried limit:** whether the probe records a refused unwind as a stranded leg is not read here.

### 3.4 R-CL796-4: RECOMMEND O4d, BUILD it (CL-1473)

**The recommendation:** an INSTRUMENT stop holds an order when the stop's key equals the order's symbol, equals the
order's bare form, or has the order's symbol as its own bare form.

**The reason:**
- O4a under-holds in the measured direction (CL-1473), the unsafe direction for a stop. O4b under-holds for all 556
  `.CC` symbols. O4c needs O4a's fallback.
- O4d keeps O4a's over-hold of a bare stop (S15: a base ticker is *"indistinct"*).
- O4d adds one more over-hold: a full-spelling stop (`SU.PA`) also holds an order carried bare (`SU`). That order
  does not say which listing it is, so holding it is the safe direction.
- O4d never holds an order carried in another full spelling (`SU.TO`).

**The docstring's "never under-holds" becomes true by construction**, and the gate in section 4 checks it over the
whole universe.

**Mechanism:** `order_reading` adds, for an order whose symbol has no dot, every
`kill_switch_INSTRUMENT_<symbol>.<suffix>.json` beside the GLOBAL file. That is one directory listing, and only for a
bare-carried order.

### 3.5 The seven break-test items, against the recommendations

- **Reused holdout:** none. No figure is fitted.
- **Hindsight labels:** none. Truth is the stop file on disk at decision time.
- **Small N per cell:** 0 real scoped events (step 1). The gate plants worlds over the real 1,239-symbol universe,
  every symbol in each spelling.
- **Uncounted trials:** one design per reading. O4d was raised by step 1's own measurement and recorded there before
  this step.
- **Cost differences:** a bare-carried order now costs one directory listing. Today only the live loop's order is
  bare-carried, and that is one listing per cycle.
- **A settled ruling it re-opens:**
  - CL-230 (a missing scoped file never stops): kept, because the glob finds only files that exist.
  - CL-268's re-read: applied to each found file, as to the others.
  - F105 (absolute paths under the root): kept, because the glob runs beside the GLOBAL file.
  - Nothing ruled is re-opened.
- **An existing module it duplicates:** none. `instrument_keys` and `order_reading` are extended in place, and
  `scoped_path` stays the one naming rule.

## 4. Step 4 — pre-registration (committed before the gate script and before any build code)

**Simulation leg:** scripts/mc_rcl796_scoped_readings.py

The gate is committed ALONE after this section and before any build code or scored run. It also runs the EXISTING
gate `scripts/mc_cl796_kill_scope.py` at blob `22bc49867c5eecbb406a609b4efc75354b671639` (last changed bb58804b),
the gate under test for R-CL796-1 to R-CL796-3. That gate is fixed before this pre-registration and is not edited.
The fixed seeds are 796 and 20261221. One fresh seed is drawn at run time and named in the results.

**Materiality.** One under-hold is the defect itself, so its tolerance is 0. The over-hold is predicted exactly, so a
count differing by one is RED.

**The interface the build will expose, named now so the gate is written against it:**
- `kill_switch.instrument_stop_keys(global_path, symbol) -> list[str]`: the keys an INSTRUMENT stop for this order
  may be written under. These are `instrument_keys(symbol)`, plus, for a symbol with no dot, the key of every
  `kill_switch_INSTRUMENT_<symbol>.<suffix>.json` file that exists beside the GLOBAL file, sorted.
- `order_reading` uses `instrument_stop_keys` for the INSTRUMENT scope. Nothing else in `order_reading` changes.

**The rule under test (O4d).** A stop written false under key X holds an order carrying symbol Y exactly when one of
these holds:
- X == Y;
- X == bare(Y);
- bare(X) == Y, where bare(Y) is the part of Y before its last dot, and a symbol without a dot is its own bare
  form.

**The invariants.**
- **M1, the real universe.**
  - The universe is the 1,239 symbols of step 1's census: the live tree read-only, the same three YAML files and
    the tester registry.
  - Each bare group is the bare key plus every listing that shares it. For every group, every ordered pair (X, Y)
    over the group's spellings is read through the shipped `order_reading` on a temp root holding only the GLOBAL
    file (enabled) and X's scoped file (false).
  - PREDICTED, all of them:
    - under-holds 0;
    - pairs where the read holds but the rule does not: 0;
    - pairs of two DIFFERENT full spellings held: 0 (`SU.PA` never holds `SU.TO`);
    - full-spelling stops that hold a bare-carried order: 1,238, one per dotted symbol;
    - bare stops that hold a full spelling: 1,238.
- **M2, the shipped rule before the build (O4a) as a plant.**
  - `instrument_stop_keys` is replaced in memory by `instrument_keys(symbol)`, and M1 is run again.
  - It must be RED. PREDICTED: exactly 1,238 under-holds, each a full-spelling stop against its bare-carried order.
  - If it is not RED, the gate cannot tell the build from the defect.
- **M3, planted universes.**
  - 300 worlds per seed. Each world has 5 to 60 bare keys, each with 0 to 3 full spellings drawn from 8 suffixes, so
    cross-listings collide by construction.
  - For each world and each ordered pair, the read equals the rule exactly.
  - The plant of M2 must be RED in every world that has at least one dotted symbol.
- **M4, fail closed.**
  - A vendor-spelled scoped file holding unreadable bytes stops a bare-carried order after the one CL-268 re-read,
    with status CORRUPTED.
  - TWIN: no scoped file at all leaves a bare-carried order enabled (CL-230: a missing scoped file never stops).
- **M5, the readings R-CL796-1 to R-CL796-3 unchanged.** The existing gate `scripts/mc_cl796_kill_scope.py` (the
  blob above) is run on its fixed seeds and exits 0, with SHIP false pass 0 and false hold 0, as at addendum 1454.
- **M6, the live tree (read-only).** `scoped_states` beside the live GLOBAL file lists 0 files, as step 1 measured.

**Plants and twins in the test file** (`tests/test_cl1473_vendor_stop_holds_bare_order.py`). Each plant is RED on
HEAD before the build.
- P1: a stop under `BTC-USD.CC` holds an order carried `BTC-USD`. TWIN: the same stop never holds `ETH-USD`.
- P2: a stop under `SU.PA` holds a bare `SU` order and never an `SU.TO` order. (The twin is the second half; it is
  green on HEAD too.)
- P3: the live loop's scoped read, `order_reading(..., instrument='BTC-USD', include_global=False)`, reads a
  vendor-spelled stop. TWIN: with no scoped file, it reads OK.

## 5. Step 4c — results, against the pre-registration at f6b073f4

**The gate run.** The gate `scripts/mc_rcl796_scoped_readings.py` was committed at 8fa305dd, after the
pre-registration. That commit also carried its four temp-root write sites, declared in
`gate_report.NON_RECORD_SITES`, the same pattern as 7601cfde. The gate is unchanged since. It was run on the build
d7b43f8f to its record, `artifacts/mc_rcl796_scoped_readings/run_2026-12-21.json`. **Verdict GREEN**, seeds
[796, 20261221, 51221] (51221 fresh), 0 failures.

**A smoke run before the build, at the same gate bytes before they were committed, read RED exactly as
predicted:** M1 1,238 under-holds, M2 1,238, the M3 plant RED in 300 of 300 dotted worlds per seed, and M4 RED. It was
not scored.

- **M1, the real universe** (1,239 symbols, 1,238 dotted, 4,960 ordered pairs). Every count was as predicted:
  - under-holds 0;
  - holds outside the rule 0;
  - cross-listing holds 0;
  - full-spelling stop holds the bare order 1,238;
  - bare stop holds a full spelling 1,238.
- **M2, the O4a plant.** 1,238 under-holds, as predicted. Each is a full-spelling stop against its bare-carried
  order.
- **M3, planted universes.** Per seed, 300 worlds, 300 with a dotted symbol, 0 failures, and the O4a plant RED in all
  300. That held on all three seeds.
- **M4.** A corrupted vendor-spelled file stops a bare order with status CORRUPTED. Twin: with no scoped file, the
  bare order is enabled.
- **M5.** `scripts/mc_cl796_kill_scope.py` (blob 22bc4986, unchanged) exited 0 and printed PASS. SHIP had false pass
  0 and false hold 0 on its seeds. Its plants P1 to P3 still read non-zero, so R-CL796-1 to R-CL796-3 behave as at
  addendum 1454.
- **M6.** `scoped_states` beside the live GLOBAL file lists 0 files.

**Plants in the test file:** 5 RED on the pre-build export of HEAD and 3 twins green. On the build, 8 collected and
8 passed.

**Agreement:** the three legs AGREE that an instrument stop must never under-hold.
- **Code:** O4a under-held the live loop's bare order, which M2 and CL-1473 measured.
- **Vault:** R-CL796-4 as recorded said "never under-holds".
- **Research:** S15 names a bare ticker as indistinct, which is the over-hold O4d keeps.

**Where they DISAGREE:**
- The research's S17 holds that symbol plus venue identifies an instrument in practice. O4d accepts one more
  over-hold than that: a full-spelling stop also holds an order carried bare, because the bare order names no venue.
- R-CL796-1 to R-CL796-3 stand as built and recommended in section 3. RTS 6 Art. 15(6) (S8) is the source against
  R-CL796-3, and it is carried as that reading's stated limit.
- All four readings stay PROVISIONAL with Hussain under addendum 718.

## 6. Step 4a, round 2 — pre-registration re-registered so the gate is committed alone (committed before the round-2 gate commit)

**Simulation leg:** scripts/mc_rcl796_scoped_readings.py

**Why there is a round 2.** ask_readiness G1 read the round-1 gate commit 8fa305dd as not alone: *"also carries
adaptive_apex/governance/gate_report.py"*. That file carried the gate's four temp-root write-site declarations, which
the commit guard requires "in this same commit". The declarations are already landed, so a gate-only commit is now
possible.

**Nothing in section 4 changes.** The rule (O4d), the interface, M1 to M6 with their predicted counts, the
materiality, the fixed seeds 796 and 20261221, and the plants all stand as written. That includes the existing gate
`scripts/mc_cl796_kill_scope.py` pinned at blob `22bc49867c5eecbb406a609b4efc75354b671639` as the gate under test
for R-CL796-1 to R-CL796-3.

**The procedure:**
1. The gate is committed again, ALONE, after this section. Its only change is that its docstring names this
   re-registration. Its logic is not touched.
2. It is then run once on the build d7b43f8f, on the fixed seeds and a new fresh seed named in the round-2 results.
3. The round-2 results are reported against this section, and round 1 (section 5) is kept as it stands.

## 7. Step 4c, round 2 — results against the re-registration at 3b307ac2

**The run.** The gate `scripts/mc_rcl796_scoped_readings.py` was committed ALONE at f471d08a, after the
re-registration 3b307ac2. It is a docstring change only, and it is unchanged since. It was run once on the build
d7b43f8f, on seeds [796, 20261221, 61221] (61221 fresh). Its record is
`artifacts/mc_rcl796_scoped_readings/run_2026-12-21_round2.json`, kept as a new record through `gate_report keep`
because the round-1 record stands. **Verdict GREEN, 0 failures.**

- **M1** (1,239 symbols, 1,238 dotted, 4,960 pairs): under-holds 0, holds outside the rule 0, cross-listing holds 0,
  full-spelling stop holds the bare order 1,238, and bare stop holds a full spelling 1,238. All as pre-registered in
  section 4.
- **M2:** the O4a plant shows 1,238 under-holds, as predicted.
- **M3:** 300 of 300 worlds per seed carried a dotted symbol, with 0 failures. The plant was RED in 300 of 300 on each
  of the three seeds.
- **M4:** a corrupted vendor-spelled stop stops the bare order. Twin: with no file, it is enabled.
- **M5:** `scripts/mc_cl796_kill_scope.py` at blob 22bc4986 PASS, rc 0.
- **M6:** 0 live scoped files.

**Round 1 and round 2 agree to the count.** The round-1 record is kept as it stands.

**Agreement:** the section 5 Agreement line stands unchanged.
- The legs AGREE that an instrument stop must never under-hold, and O4d meets that on the real universe and every
  planted one.
- They DISAGREE where section 5 says: S17's symbol-plus-venue sufficiency against O4d's one extra over-hold, and RTS 6
  Art. 15(6) against R-CL796-3.
- All four readings stay PROVISIONAL with Hussain under addendum 718.
