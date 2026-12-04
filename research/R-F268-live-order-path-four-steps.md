# R-F268 — the live order path's three open questions, by the four steps (F268 / CL-809)

Session A11, worktree wt-A11, 2026-12-04. Handed by amos-assistant from batch
B-2026-12-04c. Hussain, ledger addendum 1612 item 5, verbatim: *"build it provisionally
as well but make sure it goes through the two way ratchet and the four step method. unpool
it"*. Enabling any of it on the live bot waits for his ruling on each recommendation.

CL-809's ruling cell (vault `05-build/open-items.md`, row CL-809) reads: **"CL-174's exit
design; R-F23-1; hand-trading a quarantined book"**. Three asks, named here:

* **R-CL809-1** — CL-174's exit design: how a held live position is protected and exited
  (CL-174's own cell: *"a venue-held stop or OCO on every position, a client-side stop, or
  both"*).
* **R-F23-1** — the precision gate's stopping coefficient, self-resolved PROVISIONALLY at
  z = 2.576 under addendum 615 §7 and never ratified (`adaptive_apex/testing/promotion_judge.py`
  `STOP_Z`, line 131: *"provisional until Hussain's confirm"*).
* **R-CL809-3** — CL-71's own ruling cell, left with Hussain by addendum 615 §7: *"whether a
  quarantined book may be traded out of by hand"*.

CL-809's other legs ((b) the cash ledger, (d) the outage classifier's caller and probe, (e)
IBKR's resting-order echo) carry no ruling (`eng | no` on CL-175, CL-176, CL-179) and are
not asked here.

R2 check, before raising anything: `grep R-F23-1` over the ledger finds it only as
provisional (addenda 615, 718's backlog, 83583's "None is RATIFIED by this act"); no
disposition of CL-174's exit design or CL-71's hand-trading cell exists on the ledger or the
vault rows. None of the three is a re-ask.

**Four-step: step 4 of 4**

Measurements: `research/measure_f268_exit_options.py`, read-only over the live tree
`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod` on 2026-12-04 (output quoted below).

## 1. Step 1 — break EVERY option alone, on our stores

### 1.0 What the stores say about the stakes today (measured 2026-12-04)

* **No live order has ever been sent by the T2 station**: `data/tester/live_orders.jsonl`
  does not exist. `data/tester/t2_status.json` (as_of 2026-12-04): 49 strategies, 46
  HOLDING_AT_T1, 1 DEMOTED, 2 VOID; the most fills any strategy holds is **7** against the
  **30** floor (top five: 7, 5, 5, 4, 4).
* **`LiveBot` has not decided since 2026-05-01** (`artifacts/live/decisions.jsonl` mtime
  2026-05-01T16:51). Its two entry points (`adaptive_apex/run_live_loop.py`,
  `adaptive_apex/run_live_bot.py`) are not standing loops.
* So every option below protects **zero positions today**. The stakes are the first live
  position, and every figure is the exposure of that position.

### 1.1 R-CL809-1 — the exit design

Measured on our stores (M1-M4 of the script):

* **M1, our own watch cadence** (the bar loop's hourly heartbeat,
  `data/loop_state/bar_ticks.jsonl`): 366 heartbeats over 371.9 h (2026-11-19 to
  2026-12-04); p95 gap 1.0 h; **one gap of 7.59 h**; 6.6 blind hours beyond cadence =
  **1.77%** of the span.
* **M2, a stop read once an hour** (BTC-USD hourly closes, `data/cache/BTC-USD_CC_1h.csv`,
  81,357 bars from 2017-08; CryptoCompare aggregate, NOT Kraken's own tape): the first close
  past a stop overshoots it by, at d = 2% / 5% / 10%: **p50 42.0 / 47.2 / 56.4 bps, p95 241.4 /
  269.6 / 365.9 bps, p99 433.2 / 550.3 / 713.8 bps, max 1,734 / 1,512 / 1,591 bps** (2,964 /
  2,621 / 2,166 triggers).
* **M3, the same at one-minute resolution** (`data/cache/minutes/BTC-USD_CC_1m.csv`, 7,200
  bars, **five days only**, 2026-10-26 to 2026-10-31): p95 **29.1 / 21.4 bps**, max **36.4 /
  36.9 bps** at d = 2% / 5% (270 / 93 triggers; none at 10%). Small N, one calm week: a
  floor on a venue stop's slippage, not its tail.
* **M4, a blind window the length of the longest gap** (8 h, 13,559 windows on the hourly
  series): worst adverse move p50 **47.9 bps**, p99 **691.9 bps**, max **3,244.6 bps**.
* Cost: a triggered Kraken stop and a client market sell are both taker orders; the registry
  charges 80 bps/side taker on BTC-USD (`execution/cost_registry.py`, schedule v2). No cost
  difference between E1 and E2 at the order; the difference is slippage (M2 vs M3).

**E0 — no exit (what runs).** `live_bot.py:1738` *"it cannot arise while LiveBot submits no
exit (447's OCO)"*; `live_lifecycle.evaluate_exit` has no live caller (grep: `paper_bot.py:66`
only). Breaks: a filled position is held with **no exit of any kind**, so the loss is bounded
only by the position; in one blind window as long as M1's longest, p99 691.9 bps and max
3,244.6 bps (M4) with nothing able to act afterwards either. L23's exit half of a short fill
is unreachable. **Broken outright**: it is not a design, it is the gap.

**E1 — a client-side stop only** (the bot reads price each tick and sends a market sell).
Breaks: (i) **cadence**: read hourly, the fill lands past the stop by p95 241–366 bps and p99
433–714 bps (M2), i.e. a 2% stop loses about 2.4% at p95 and 4.3% at p99 before the 80 bps
fee; (ii) **blind time**: our own loop was blind 1.77% of the span, once for 7.59 h, in which
the p99 move is 692 bps (M1, M4); (iii) **quarantine blocks it**: `reconcile()` sets
`reconciliation_required` whenever the picture disagrees (`live_bot.py:1014`), and that gate
holds every submission — the exit is blocked exactly while the bot's picture is suspect, which
is when protection matters most; (iv) protection depends on our host, our network and the
venue's REST answering, the three CL-73 measured (`scripts/mc_connectivity.py`, addendum 452:
**16.3% of held ticks unprotected** without a venue-held stop).

**E2 — a venue-held stop on every position.** Breaks: (i) **our own dead-man switch removes
it**: addendum 615 §4 quotes Kraken's switch as cancelling *"all client orders"*, also *"when
the trading engine comes back from downtime"*; 615 arms it only while an ENTRY rests, so a
stop must never arm it, and a stop resting while the switch fires is gone; (ii) **the stop
level is a NEW NUMBER in a decision path** (drill step 6): a strategy with no stop rule of its
own has no honest level, and one invented here would be a figure without provenance (R1);
(iii) **it is an open order the book must know**: `account_sync` treats a venue open order
our book does not carry as FOREIGN and quarantines (`live_bot.py:994`), so a stop placed
outside the order book would quarantine our own bot; (iv) slippage at a minute's resolution is
small on our one measured week (p95 21–29 bps, max 37 bps, M3) but that week is calm and
five days long, and a stop-market order in a cascade fills at whatever is there (step 2
carries the cascade sources); (v) a triggered stop is a taker sell (80 bps), the same as E1.

**E3 — both: a venue-held catastrophe stop plus the client-side strategy exit.** Breaks:
every E2 break, plus (vi) **a double sell**: the client exit fills and the stop still rests;
on spot a second sell finds no balance and Kraken refuses it — `venue_errors.py` classes the
refusal, and three consecutive permanents halt the bot (addendum 615 §4); cancel-then-sell
leaves a window unprotected, sell-then-cancel leaves a race; (vii) two exits on one position
double the lifecycle states the bot must journal (EXIT_SUBMITTED for which order?).
`live_bot.py:1805` already refuses a fill that is *"not the current exit order"*, so a stop
fill while a client exit is current would be refused into a hold.

### 1.2 R-F23-1 — the precision gate's stopping coefficient

Carried by section, not re-run: addendum 615 §5, `scripts/mc_f23_testing_engine.py`, seeds
20261007 and 20260930: the certified 95% claim held **0.944 / 0.950 / 0.912** (normal, t3,
skew) stopping at z = 1.96 and **0.990 / 0.990 / 0.977** at z = 2.576, at **1.44–1.73x** the
fills; the anytime-valid width (`testing/containment.py`) needed **2.1–2.4x**.

Measured today (M5): **the gate has decided nothing yet**. No strategy is within reach of the
n >= 30 floor (top 7 fills); `scripts/t2_live_run.py` reports every HOLDING row on
*"c_shortfall_contained_in_dial, d_ci_gate; n=… below the 30 floor (T-R3)"*. Condition (c)
already uses the anytime-valid half-width (`promotion_judge.t2_promotion_gate`, docstring:
*"anytime-valid half-width (item 12, `testing/containment.py`)"*); (d) uses `STOP_Z`.

**Z1 — z = 1.96 at every look.** Breaks: the claim it certifies held 0.912 under skewed
slippage, below its own 95%; it stopped before the data supported it in 52–77% of worlds
(615 §5). Broken on our own arithmetic.

**Z2 — z = 2.576 to stop, 95% reported (built).** Breaks: (i) a fixed coefficient is
calibrated for the looks the simulation made; the T2 station re-reads hourly for as long as
a strategy holds, so the number of looks is unbounded and no fixed z holds coverage for all
of them (step 2 must say how fast it decays); (ii) it slows admission by 1.44–1.73x fills,
at a fill rate where nothing has reached 30 since T2 began; (iii) (c) is already anytime-valid
over the same shortfalls, so (d) at a fixed z may be the weaker of two gates on one sample.

**Z3 — the anytime-valid half-width for (d) as well.** Breaks: (i) 2.1–2.4x the fills
(615 §5); at today's rates that pushes the first possible promotion out by that factor;
(ii) it would make (c) and (d) the same interval against two different bounds, so one of
them may be redundant, which a reader must not mistake for two independent checks.

### 1.3 R-CL809-3 — trading a quarantined book by hand

Measured: on the harness's own venue (no client-id echo) **17,849 scripted schedules end
BLOCKED_FOREVER** after a LOST_SUBMIT (`artifacts/mc_f23_testing_engine.json`,
`races/scripted/*/counts/BLOCKED_FOREVER`); on the Kraken-faithful venue K2, **0**
(invariant I2). IBKR's resting-order echo is undecidable today (CL-809 (e); CL-536). Fill
capture holds **3 Kraken fills unattributed** (addendum 1612 item 3) — the shape a hand trade
takes in our records today. `data/kill_switch.json` exists; the kill switch cancels working
orders before it stops (615 FILES, `run_live_loop.py`). The quarantine blocks entries and
never sends an order (`_apply_repairs` docstring: *"Never sends an order"*).

**H1 — forbidden: the book stays frozen until reconcile agrees.** Breaks: the
BLOCKED_FOREVER class never self-resolves (17,849 harness schedules); a frozen book with an
open position and no exit (E0) is held indefinitely, at M4's p99 692 bps per 8 h of
unwatched time; on a venue without echo (IBKR) the class is common, since IBKR's orders
persist across a disconnect (CL-179's cell).

**H2 — allowed by hand at the venue (exchange UI), the bot adopting the result.** Breaks:
(i) **a race with a running bot**: nothing stops the bot sending while a person trades;
(ii) **unattributed**: the record gains a fill nobody wrote a reason for — exactly the 3
unattributed fills fill capture holds today; (iii) adoption works only if the venue's answer
shows the hand trade (Kraken REST `Balance`/`OpenOrders`; step 2 must confirm a UI trade is
visible to the API, and to which IBKR client id); (iv) `_apply_repairs` moves the picture
toward the venue (`DROP_LOCAL_POSITION`, `TAKE_VENUE_QTY`), so a completed flatten IS
adopted — but a half-done one is adopted as a new position size the bot then owns.

**H3 — allowed only through an operator command of the bot** (named operator, the bot halted
first, a reduce-only sell no larger than the venue-held quantity, journaled write-ahead,
then a reconcile). Breaks: (i) **it is a new order-sending path**, i.e. a live act, and the
riskiest code to get wrong; (ii) it needs the venue's quantity, which is the very thing the
quarantine says we do not agree on — it must size from the venue's answer, never the
picture; (iii) a person may still bypass it at the UI, so H3 does not remove H2's race, it
only offers a better door.

**H4 — the bot auto-flattens on quarantine.** Breaks: (i) quarantine fires when the bot's
picture is suspect, and the bot's own rule is *"repairs the PICTURE toward the venue — never
an order toward the picture"* (`live_bot.py:965`); an automatic sell on a suspect picture is
that rule broken; (ii) false quarantines are not rare: `scripts/mc_position_sync.py`
(addendum 451) measured **19.6 false alarms a world** at zero tolerance on fee-in-base
residue; each would sell a healthy position at 80 bps taker plus slippage.

### 1.4 Step-1 summary (no recommendation yet; that is step 3)

E0 and Z1 are broken outright on our own figures. E1's breaks are cadence (p95 241–366 bps
past the stop), blind time and the quarantine block; E2's are the dead-man switch, the
stop-level provenance and the book; E3 adds the double sell. Z2's open break is unbounded
looks; Z3's is fills. H1 freezes the BLOCKED_FOREVER class forever; H2 races and is
unattributed; H3 is a new order path; H4 sells on a suspect picture. No option of any of the
three questions is free of a break.

## 2. Step 2 — the sources, fetched, quoted from full text, and graded

Three research legs ran on 2026-12-04, one for each ask. **How the quotes were taken:** PDFs
and some pages were read through a text proxy (`r.jina.ai`) or an ar5iv rendering, and the
fetch tool's summariser returned each quote cut to about 125 characters. Each quote is the
verbatim fragment it returned. **Before a passage carries a ruling, check it against the
original.** Grades follow addendum 411: A peer-reviewed and replicated; B practitioner or
vendor, self-published by someone selling something (the seller named); C marketing or
anecdote; E worth pre-registering. Law text carries no grade, because it governs and does not
measure.

### 2.1 R-CL809-1 — the exit design

| # | Source | Grade | Quote (full text) | Bears on |
|---|---|---|---|---|
| K1 | Kraken REST `CancelAllOrdersAfter`, docs.kraken.com/api/docs/rest-api/cancel-all-orders-after | B (Kraken sells exchange services) | *"which will cancel \*all\* client orders when the timer expires"*; *"(if the timer is enabled, all orders will be cancelled when the trading engine comes back from downtime - planned or otherwise)"* | E2, E3: whether a resting stop survives the switch. The text never names stop or trigger orders |
| K4 | Kraken WS v2 `add_order`, docs.kraken.com/api/docs/websocket-v2/add_order | B (Kraken) | stop-loss: *"A market order is triggered when the reference price reaches the stop price (from an unfavourable direction)."*; reduce_only: *"Reduces an existing margin position without opening an opposite long or short position"* | A triggered stop is a market (taker) order. reduce_only is written for margin |
| K5 | Kraken Support, "Stop loss orders", support.kraken.com/articles/7699391647892 | B (Kraken) | *"will execute immediately as a market order and will incur taker fees upon execution"*; *"your fill price will be significantly lower or higher than your stop price"*; *"is an independent order and if you exit a position in an alternate way the stop loss must also be manually cancelled"* | E2: gap-through, stated by the venue. E3: an orphaned stop |
| K6 | Kraken Support, "Conditional Close", support.kraken.com/articles/360038640052 | B (Kraken) | *"Conditional Close orders must be programmed at the same time as their primary order."*; *"The Conditional Close cannot be used to set both a profit target and stop loss target at the same time."* | OTO, not OCO: no linked stop-plus-exit at Kraken |
| K7 | Kraken Support, "Insufficient Funds error", support.kraken.com/gb/articles/115006599467 | B (Kraken) | *"Open orders may prevent more orders from being placed."*; *"Cancel open orders (even stop orders) and try again."* | E3: a resting stop can **block the client's own exit sell** |
| K9 | Kraken Support, "What are the possible trading modes?", support.kraken.com/ms/articles/360055614211 | B (Kraken) | Maintenance: *"New orders cannot be placed and existing orders cannot be cancelled. No order matching (trades) will occur."* | No stop of any kind executes during maintenance |
| N1 | GDAX ETH-USD flash crash, 2017-06-21, GDAX's statement quoted by Finance Magnates | C (one event, second-hand) | *"This slippage started a cascade of approximately 800 stop loss orders and margin funding liquidations,"*; *"causing ETH to temporarily trade as low as $0.10."* | **Argues against E2**: resting market stops cascade on a thin book |
| D1 | Donier & Bouchaud, arXiv 1503.06704 (ar5iv) | C (preprint; peer review not verified this run) | *"what caused the crash was not the selling pressure per se, but rather the dearth of buyers that stoked the panic."* | A market stop fills into whatever buy side is left. Does not discuss stops |
| X1 | Cboe CFE FIX specification, "Automatic Cancel on Disconnect" | B (Cboe sells exchange access) | GTC and GTD are included only when *"the Cancel On Disconnect port setting is configured to include GTC and GTD orders"* | A contrast: a venue CAN exempt long-lived orders. No such setting is found in Kraken's text |

NOT USED (abstract depth only): Kaminski & Lo 2014, J. Financial Markets 18 (full text refused
by MIT DSpace with HTTP 429 and by core.ac.uk with 403); Osler 2002/2005 (stop-loss cascades in
FX); FIA 2024 for this ask (read in full by the R-CL809-3 leg, §2.3); CME Cancel on Disconnect.

**What the full texts change against step 1.**
* **E3's double sell is worse than step 1 said.** K7: a resting stop can make the client's own
  exit sell fail with "Insufficient funds", so it does not merely race. A second sell is refused,
  and on our classifier three refusals in a row halt the bot.
* **E2's dead-man break stands, and the vendor is silent on it.** K1 says *"all client orders"*
  and names no exception. Under R4 clause (b), silence is not an answer. Whether a stop survives
  the switch is E-grade: worth pre-registering. That test would be a venue order, a live act, and
  is not taken here.
* **The cascade source (N1) argues against E2's tail, not its median.** M3's minute overshoot of
  at most 37 bps was one calm week.
* **Grading contradiction (R4 clause (a)).** Our own notes grade Kraken's CancelAllOrdersAfter page
  A (`research/R-F23-testing-engine-log.md`:128) and B (`research/R-CL803-1-probe-options.md`:164).
  Under 411's scale a vendor's page on its own service is B, with the seller named. This note
  grades it B. The contradiction is named, not settled here.

### 2.2 R-F23-1 — the stopping coefficient

| # | Source | Grade | Quote (full text) | Bears on |
|---|---|---|---|---|
| S1 | Howard, Ramdas, McAuliffe & Sekhon, "Time-uniform, nonparametric, nonasymptotic confidence sequences", arXiv 1810.08240 (ar5iv; Ann. Statist. 2021) | A | *"these four properties come at a numerical cost of less than doubling the fixed-sample, asymptotic interval width"*; Fig. 5: *"about twice as wide as the fixed-sample CLT bound"* | Z3's price: about 2x the width, which agrees with 615's measured 2.1–2.4x fills |
| S2 | Demortier & Lyons, "Testing Hypotheses in Particle Physics: Plots of p0 Versus p1", arXiv 1408.6123, §6.1 | C (venue not confirmed this run; the law of the iterated logarithm it rests on is standard probability) | procedure: *"If p₀≤α₀, reject H₀, claim discovery, and stop; otherwise go back to step 2."*; *"The answer, perhaps surprisingly, is 100%"* | **Argues against Z2 (and Z1) under unbounded looks**: any constant threshold is crossed with probability 1 if looking never stops |
| S3 | Waudby-Smith, Arbour, Sinha, Kennedy & Ramdas, "Time-uniform central limit theory and asymptotic confidence sequences", arXiv 2103.06476 | A (as fetched a preprint: treat as unreplicated) | *"Nonasymptotic inference for means of random variables requires strong assumptions on the distribution of the data."*; *"AsympCSs trade finite sample validity for versatility."* | **Argues against Z3** as a nonasymptotic sequence on unbounded per-fill returns |
| S4 | Johari, Pekelis & Walsh, "Always Valid Inference", arXiv 1512.04922 | A | *"Type I error can easily increase fivefold"* | Z1 inflation, in a significance-stopping setting, not precision stopping |
| S5 | Lakens, *Improving Your Statistical Inferences*, ch. 10 | C (secondary, repeats Armitage 1969 and Pocock 1977) | *"the alpha level inflates to 0.142 after 5 looks, 0.374 after 100 looks, and 0.530 after 1000 looks."*; Pocock boundaries *"require a pre-specified number of looks"* | Z1 inflation (second-hand). A fixed boundary assumes a fixed number of looks |
| S6 | Micheloud, *Clinical Biostatistics* ch. 11 | C (secondary) | for 10 interim analyses α̃ = 0.0106, *"which corresponds to a z-value of 2.56"* | **z = 2.576 is about Pocock's constant for ten planned, equally spaced looks** (second-hand) |

NOT USED, full text not reached this run: **Singham & Schruben 2012 (INFORMS J. Computing)**, the
source R-F23-1 rests on (core.ac.uk and the publisher returned 403; the WSC 2009 PDF and the 2010
thesis were unreadable); Armitage, McPherson & Rowe 1969; McPherson 1974; Pocock 1977; O'Brien &
Fleming 1979; Lan & DeMets 1983; Robbins 1970.

**What the full texts change against step 1.**
* **R-F23-1's own grade-A basis could not be re-read in full text.** The Singham quote at
  `promotion_judge.py:136-139` comes from an earlier session (`R-F23-testing-engine-log.md`) and is
  not re-verified here. What 2.576 rests on today is our own simulation (615 §5, a D-grade figure)
  and the second-hand Pocock reading (S6): 2.576 is calibrated for about ten looks.
* **Z2's unbounded-looks break is confirmed in principle (S2).** The T2 station re-reads hourly
  for as long as a strategy holds, so the looks do not stop at ten. How much coverage is lost over
  a realistic number of looks is not in any source: it is step 4's to measure.
* **Z3 is about 2x the width (S1) and is valid only under assumptions (S3).** The estate already
  ships a normal-mixture sequence for condition (c) (`testing/containment.py`), so Z3 would
  duplicate nothing new; it would put (d) on the same interval as (c).

### 2.3 R-CL809-3 — trading a quarantined book by hand

| # | Source | Grade | Quote (full text) | Bears on |
|---|---|---|---|---|
| Q1 | SEC Release No. 34-70694, In re Knight Capital Americas LLC, 2013 (sec.gov PDF via proxy) | C (one incident; settled order, findings neither admitted nor denied) | ¶27: *"Knight did not have supervisory procedures to guide its relevant personnel when significant issues developed."*; *"This action worsened the problem, causing additional incoming parent orders to activate the Power Peg code..."*; ¶21: *"Knight also did not have procedures in place to halt SMARS's operations in response to its own aberrant activity."* | **Argues against H2**: improvised human action in an incident made it worse. Supports a scripted, halt-first door |
| Q2 | Commission Delegated Regulation (EU) 2017/589 (RTS 6), eur-lex | law, ungraded | Art 12(1): *"An investment firm shall be able to cancel immediately, as an emergency measure, any or all of its unexecuted orders"*; Art 12(3): *"...shall be able to identify which trading algorithm and which trader, trading desk or, where applicable, which client is responsible for each order"*; Art 15(6): *"subject to verification by the risk management function and authorisation by a designated individual"*; Art 17(1): *"or an orderly withdrawal from the market."* | The kill only cancels. Every order must be attributable (against H2). A blocked order may be released by a designated individual (the H3 shape). Scope: EU investment firms, which we are not shown to be |
| Q3 | FIA, "Best Practices for Automated Trading Risk Controls and System Safeguards", July 2024 | C (industry-association consensus, nothing measured; FIA's members sell brokerage, clearing and exchange services) | §1.5: *"It also may allow for risk-reducing orders while preventing risk-increasing orders."*; p.8: *"only invoked based on a qualitative decision taken as a last resort"*; p.9: *"requires market participants and brokers to specify which staff have authorization to use the functionality."*; §3.2: *"the strategy should be disabled until an authorized person re-enables it"* | H3's shape: halted, risk-reducing orders only, named staff. *"Last resort"* argues against H4 |
| Q4 | Interactive Brokers TWS API, "Open Orders", interactivebrokers.github.io/tws-api/open_orders.html | B (IBKR sells brokerage) | *"only those applications connecting with client Id 0 will be able to take over manually submitted orders"*; *"manually placed orders can be given a negative order Id which can serve to easily tell manual from API submitted orders."* | H2 on IBKR: a hand order is visible to the bot only as client 0. A negative id could attribute it |
| Q5 | Kraken WS v2 `executions`, docs.kraken.com/api/docs/websocket-v2/executions | B (Kraken) | *"The `executions` channel streams order status and execution events for this account."* | Account scope suggests a UI trade is visible to the API. Not stated outright, and no field names an order's origin (E) |
| Q6 | Bainbridge, "Ironies of Automation", Automatica 19(6), 1983 | A by venue (an argument paper: nothing measured, nothing replicated) | *"When manual take-over is needed there is likely to be something wrong with the process."*; *"The straightforward solution when shut-down is simple and low-cost is to shut down automatically."* | **Argues the other way**, against hand takeover (H2, H3). Its "shut down" means stopping a plant, not selling at 80 bps taker into a suspect picture |
| Q7 | Freqtrade docs, FAQ and Telegram usage | C (open-source project documentation; nothing measured) | *"Freqtrade assumes that the trades it opens are managed only though the bot."*; its recovery after outside trades *"will not work in all cases"*; `/stopentry`: *"Do not enter new positions."*; `/forceexit`: *"Instantly exits the given trade"* | Against H2. Its operator door (pause entries, then a bot-issued exit) is H3's shape |

NOT USED (snippet or abstract only): the SEC press release 2013-222; the FIA 2010 and 2012
papers; the CME Globex Kill Switch page (timed out); Cboe CFE kill switch.

**What the full texts change against step 1.**
* **No source asks for an automatic flatten on a kill or a mismatch** (Q2, Q3; FCA 2018 says the
  same). H4 is unsupported, and FIA's *"last resort"* and *"judgment"* argue against it.
* **H3 has a regulatory shape** (Q2 Art 15(6), Q3 §1.5 and p.9): a designated, authorised person,
  risk-reducing orders only, the strategy disabled until an authorised re-enable.
* **H2's attribution break is a requirement elsewhere** (Q2 Art 12(3)), and the visibility it
  needs is venue-dependent: IBKR shows a hand order to client 0 only (Q4), and Kraken's docs imply
  but do not state it (Q5, E).
* **Bainbridge (Q6) is the honest opposite**: a person takes over at the worst moment, with
  degraded skill. That argues for H3's narrow, scripted door over H2's open one. It does not
  argue for H4, because selling on a suspect picture is neither simple nor cheap.

## 3. Step 3 — refine, and the recommendation with its reason (BEFORE any pre-registration)

No new option is added here. Each recommendation is an option from step 1, with conditions
taken from that option's own breaks in step 1 and step 2. Every condition below was already
broken in step 1: E3's cancel-then-sell window is in §1.1 (vi), H3's sizing from the venue in
§1.3 (ii), and Z2's unbounded looks in §1.2 (i).

### 3.1 Refinements considered

* **E3 sequenced.** E3's two breaks are the double sell (step 1 (vi)) and the stop blocking the
  client's own exit (K7). Both disappear if the strategy exit is **cancel the stop, wait for the
  venue's confirmation, then sell**. What remains is the cancel-then-sell window, which step 1
  named. That window is open only while the bot is up and acting, so it lasts seconds; E1's
  blind time is hours (M1).
* **E2/E3's stop-level provenance (step 6 of the drill).** The level comes only from the
  strategy's own declared stop rule. **A strategy with no stop rule gets no live entry**: the
  entry is refused, and no level is invented. That is fail-closed, and it creates no new number.
* **E2/E3 and the book.** The stop is entered into the order book before it is sent, as any
  order is (write-ahead journal, 615), so `account_sync` sees it as ours and never as FOREIGN.
* **E2/E3 and the dead-man switch.** The switch stays armed **only while an entry rests**, as
  615 built it. It is never armed while a stop rests, because K1 says it cancels *"all client
  orders"*. Whether Kraken's switch spares a trigger order is E-grade and is not relied on.
* **Z2 and the looks.** The statistic changes only when a fill arrives. An hourly re-read with
  the same n is the same look, not a new one. So the number of distinct looks is the number of
  fills between the 30 floor and the stop, not the number of hours. Whether that number stays
  near the ten that 2.576 roughly covers (S6) is measurable, and step 4 measures it.
* **H3's door.** It sizes the sell from the **venue's** quantity, never the picture's. It refuses
  unless the bot is halted (kill switch engaged), an operator is named, and the reason is
  journaled before the order. It allows a sell only, never a buy (risk-reducing only, Q3 §1.5).
* **H2 stays possible at the UI and cannot be prevented.** So a venue fill that has no journal
  row is named UNATTRIBUTED and alarms, rather than being silently adopted.

### 3.2 The recommendation, each with its reason

* **R-CL809-1 — E3 sequenced.** A venue-held stop on every live position, at the level of the
  strategy's own stop rule, entered in the book before it is sent. The strategy's own exit runs
  client-side as **cancel, confirm, then sell**. No stop rule, no live entry. The dead-man switch
  is never armed over a stop.
  **Reason:** E0 is the gap. E1 overshoots by p95 241–366 bps on an hourly read, is blind for
  hours when our host is (M1, M4), and is blocked while the book is quarantined. E2 alone has no
  way for the strategy to exit except at the stop. E3 unsequenced fails at K7. Sequenced E3 keeps
  E2's protection through blind time and quarantine, and keeps the strategy's own exit. The cost
  is the same taker fee (K5) and an unprotected window of seconds, while we are watching.
  **Kept breaks:** the stop's tail in a cascade (N1); maintenance mode (K9), where no stop of any
  kind works; and the dead-man question (K1), which stays an experiment.
* **R-F23-1 — Z2 stands (z = 2.576 to stop, 95% reported), confirmed only if step 4 shows it
  holds coverage over the distinct looks the station actually makes.**
  **Reason:** Z1 is broken on our own figures (0.912 under skew). Z3 costs about 2x the width
  (S1), which is 2.1–2.4x the fills (615), at a fill rate where nothing has yet reached 30. Z2's
  one open break, unbounded looks, applies to fills, not hours (§3.1), and is measurable.
  **What overturns it:** if step 4 finds Z2's coverage below 0.95 at the look counts the station
  reaches, the recommendation falls to Z3, which is already shipped as `testing/containment.py`.
  Its own basis is not re-verified: Singham & Schruben is NOT USED this run, so Z2 rests on our D
  measurement and the second-hand Pocock reading.
* **R-CL809-3 — H3: trade out of a quarantined book only through the bot's operator door.** The
  bot must be halted, an operator named, the reason journaled write-ahead, the order a sell only,
  sized at no more than the venue's own quantity. A reconcile follows. A hand trade at the venue
  UI (H2) cannot be prevented, so it is **detected and named UNATTRIBUTED**, never silently
  adopted. H1 and H4 are refused.
  **Reason:** H1 freezes the BLOCKED_FOREVER class for good (17,849 harness schedules). H4 sells on
  a suspect picture, against the bot's own rule (`live_bot.py:965`), and fires about 19.6 times a
  world on false alarms (451). H2 is the Knight pattern (Q1 ¶27) and leaves the order
  unattributed (Q2 Art 12(3)). H3 is the shape both RTS 6 (Art 15(6)) and FIA (§1.5, p.9)
  describe. Bainbridge (Q6) argues against any hand takeover. That is answered by making the door
  narrow and scripted, not by removing it, because a frozen position with no exit is the worse
  case.

### 3.3 What step 4 must be able to overturn

* **Exit:** sequenced E3 must lose less beyond its stop than E1 at p95 on the same worlds, across
  blind windows and quarantine episodes, with **zero refused exit sells**. The unsequenced plant
  (sell before cancel) must produce refusals. If sequenced E3 does not beat E1 at p95, the
  recommendation falls to E1.
* **Z2:** coverage of 0.95 or more at every distinct-look horizon the station reaches, on normal,
  t3 and skewed shortfalls. If it fails, the recommendation falls to Z3.
* **H3:** over quarantine episodes, H3 must leave no position frozen at the end, make no sell
  larger than the venue's quantity, and produce no unattributed fill. The H4 plant must sell on
  false alarms, and the H2 plant must leave unattributed fills.

**Pooling, fixed here before any prediction:** each criterion is judged per distribution and per
seed, never pooled across them.

## 4. Step 4a — pre-registration (committed before the gate script and before any code)

**Simulation leg:** scripts/mc_f268_live_order_path.py (a gate with an R24 literal). It is
committed ALONE after this section and before any run of record. Seeds: fixed **20261204** and
**20261205**; fresh, **the run day's ordinal** (`date.toordinal()`), printed in the results. Every
criterion is judged **per seed and per distribution or stop distance**, never pooled (§3.3).
Inputs are read-only from the live tree: `data/cache/BTC-USD_CC_1h.csv`,
`data/cache/minutes/BTC-USD_CC_1m.csv` and `data/loop_state/bar_ticks.jsonl`.

### Arm X — the exit design (R-CL809-1)

* **Worlds:** 2,000 per seed. Each is a 720-hour path, block-bootstrapped in 24-hour blocks from
  the hourly BTC log returns. There is a long entry at hour 0 and a stop at d = 2% and 5%
  (step 1's distances, chosen a priori). The strategy's own exit is at hour 240 if not stopped
  (a priori; it only needs to exist).
* **Our watch:** hourly, with blind windows drawn from the gaps measured in `bar_ticks.jsonl` (M1),
  resampled with replacement.
* **Quarantine episodes:** cover 1.6% of hours and last 3 hours each, at a constant rate. This is
  the "proposed" picture-error rate of `scripts/mc_position_sync.py` (addendum 451: 1.6% / 1.9% of
  ticks, median 3 ticks), taken as a floor. While a world is in quarantine, client orders are
  blocked.
* **Venue-stop fill:** the stop level less a minute overshoot, drawn from M3's empirical minute
  overshoots at the same d. Where M3 has none at that d, the d = 2% draws are used. The cascade
  tail (N1) is **not modelled**, and that is stated as a kept break.
* **Client-stop fill (E1):** the close at the first watched, unquarantined hour at or after the
  path crosses the stop.
* **Arms:** E0 (no exit: the loss to hour 720), E1, E3 sequenced (the stop rests; the strategy exit
  cancels, confirms, then sells).
* **Plants, each changing one thing on E3's path:**
  * **P-unseq:** the sell is sent while the stop rests. Every such sell is refused (K7), so
    refusals must be **> 0**.
  * **P-book:** the stop is not entered in the book. Every reconcile while it rests reads a FOREIGN
    order, so self-quarantines must be **> 0**.
  * **P-deadman:** the switch is armed over the stop. Every blind window cancels the stop (K1), so
    from then on the world is protected by E1 only, and its p95 loss beyond the stop must be
    **> E3's**.
* **Metric:** loss beyond the stop, in bps of entry, over the worlds that triggered.
* **Criteria:**
  * **CX1:** E3 sequenced's p95 loss beyond the stop is **< E1's**, for each seed and each d.
  * **CX2:** E3 sequenced has **0** refused exit sells and **0** self-quarantines.
  * **CX3:** each plant reads RED as stated. The healthy E3 twin reads quiet, i.e. CX2 holds on it.

### Arm Z — the stopping coefficient (R-F23-1)

* **Worlds:** 20,000 per seed per distribution. Shortfall distributions: normal, t with 3 degrees
  of freedom, and a skewed one (lognormal with sigma 0.75, centred). Each has unit standard
  deviation and a known mean of 0. The limit is set so that the expected fixed-n stop falls at
  n* = 60 (`limit = 2.576 / sqrt(60)`, a priori).
* **Looks:** one per fill, from n = 30 up to a horizon H of 40, 80, 230 or 1,030 fills (10, 50,
  200 and 1,000 distinct looks; looks between fills are the same look, §3.1). A world stops the
  first time its stopping half-width is at or below the limit.
* **Coverage:** the share of stopped worlds whose **reported** 95% interval (1.96, as T-R3 reports)
  contains the true mean.
* **Arms:** Z1 (stop at 1.96), Z2 (stop at 2.576, the shipped `STOP_Z`), and Z3 (stop on
  `containment.uniform_half_width`, the shipped sequence, with its own interval reported).
* **Criteria:**
  * **CZ1:** Z2's coverage is **>= 0.95** at every horizon, for every distribution and seed. If
    it fails anywhere, the recommendation falls to Z3 (§3.3).
  * **CZ2 (plant):** Z1's coverage is **< 0.95** on at least one distribution at H = 40 for each
    seed. The healthy twin is Z3, and its coverage must be **>= 0.95** at every horizon.
* **Also reported, not judged:** the stopping n distribution, and the fills each arm needs, as
  ratios to Z1.

### Arm H — the quarantined book (R-CL809-3)

**This arm checks policy logic on stated episode rates, not the market.**

* **Episodes:** 5,000 per seed. Each holds a venue quantity of 1.0. Half are true divergences
  (the picture's quantity is drawn uniformly from 0.5 to 1.5 times the venue's) and half are
  false alarms (the picture equals the venue; fee residue). The half-and-half split is a priori.
  30% are BLOCKED_FOREVER (no echo, a priori), and the rest self-resolve after a reconcile.
* **Policies:** H1 (frozen), H2 (a person sells the picture's quantity at the UI, with no journal
  row), H3 (the bot is halted, the operator is named, the reason journaled, and a sell of
  min(venue quantity) is made only on a BLOCKED_FOREVER episode), and H4 (the bot sells the
  picture's quantity on every quarantine).
* **Counts:** frozen at the end; sells larger than the venue quantity; unattributed fills; sells
  made on false alarms.
* **Criteria:**
  * **CH1:** H3 has frozen = 0, oversell = 0 and unattributed = 0.
  * **CH2 (plants):** H1 frozen > 0; H2 unattributed > 0 and oversell > 0; H4 false-alarm sells > 0.

### Overall verdict

**GREEN** only if CX1-CX3, CZ1-CZ2 and CH1-CH2 hold for both fixed seeds **and** the fresh seed.
Any failure is reported with the arm, seed and cell that failed. A failed CX1 or CZ1 turns that
recommendation over as §3.3 states; it is not re-tuned.

## 5. Step 4a, amended pre-registration (before the gate is committed; after a smoke run)

**Disclosure.** A `--quick` smoke of the uncommitted gate was run. It is not a run of record. At
4,000 worlds, seed 20261204, arm Z read as follows:
* **Z2** covered the mean **0.858** (normal) and **0.787** (skew) at 10 looks, and **0.94** (normal)
  and **0.896** (skew) by 1,000 looks.
* **Z3 (the shipped sequence)** covered **0.787** on skew at 10 looks, though only 370 worlds had
  stopped by then, and **0.966-0.980** from 50 looks on.
* **Z1** covered **0.880-0.900** on skew.

Arms X and H read as pre-registered. **The smoke shows that §4's arm Z metric is not the gate's
own claim.** `promotion_judge.shortfall_ci_gate` is a PRECISION criterion (`scripts/mc_anytime_valid_gate.py`,
docstring: *"not a significance test but a PRECISION criterion"*). It certifies that the 95%
half-width is within 0.25 of the dial, and 615 §5's 0.990 measured that claim. Mean coverage at
a data-dependent stop is a different claim: the one T-R3 REPORTS.

**What changes, and what does not.**
* **CZ1 and CZ2 stand exactly as registered**, are judged, and enter the verdict. Nothing about
  them is relaxed.
* **One criterion is ADDED, and it was added after the smoke:**
  * **CZ3 (the gate's own claim):** for each arm, the share of stopped worlds whose **true**
    95% half-width at the stop (1.96 times sigma over root n, sigma = 1 known) is at or below the
    limit. For Z2 it must be **>= 0.95** at every horizon, for every distribution and seed. It is
    reported for all three arms.
* **Z1 under CZ3 is reported, not judged as a plant.** Its role as the plant stays with CZ2.
* The verdict line reports CZ1, CZ2 and CZ3 each on its own. **Where CZ1 fails and CZ3 holds,
  that is reported as the finding: the stopping rule certifies precision, and the interval it
  reports does not cover the mean at 95% at a data-dependent stop.** It is not resolved by
  choosing the passing metric.
* The overall GREEN still needs CZ1 and CZ2, as registered. CZ3 is added to that requirement, and
  removes nothing from it.
* A numerical fix with no effect on any figure: n = 1's sequence width is set to infinity before
  it is multiplied by a zero sd. Under the n >= 30 floor no world could stop there.

## 6. Step 4c — results, against the pre-registration c1d71a18 as amended by f7a442bd

Gate `scripts/mc_f268_live_order_path.py` at b14b1212 (blob 4f1e57a1), committed alone and not
edited since. Run of record 2026-12-04. Seeds **20261204**, **20261205**, and fresh **739954** (the
run day's ordinal). **VERDICT RED**, from arm Z alone. Arms X and H are GREEN on every seed.

### 6.1 Arm X — the exit design: GREEN, CX1-CX3 hold on all three seeds and both distances

p95 loss beyond the stop, in bps of entry (worlds triggered in brackets):

| seed | d | E1 client stop | E3 sequenced | P-deadman | E0, loss at 720 h, p95 |
|---|---|---|---|---|---|
| 20261204 | 2% | 251.6 (1,568) | **31.1** (1,570) | 76.3 | 2,660 |
| 20261204 | 5% | 316.5 (1,064) | **25.2** (1,069) | 135.6 | 2,622 |
| 20261205 | 2% | 273.7 (1,547) | **30.9** (1,550) | 55.1 | 2,591 |
| 20261205 | 5% | 335.0 (1,075) | **26.3** (1,079) | 121.0 | 2,563 |
| 739954 | 2% | 247.1 (1,537) | **31.1** (1,538) | 66.7 | 2,619 |
| 739954 | 5% | 352.4 (1,081) | **27.0** (1,089) | 135.1 | 2,420 |

E3 sequenced had **0** refused sells and **0** self-quarantines on every seed. The plants read RED:
* **P-unseq:** 430-931 refused sells per cell.
* **P-book:** 176,057-309,051 self-quarantine reconciles.
* **P-deadman:** p95 above E3's in every cell.

**Read with its limit:** E3's figure is M3's five-day minute overshoot, and the cascade tail
(N1) is not in the worlds. The ordering E3 below E1 is robust, at about 8 to 13 times. E3's
absolute tail is not established.

### 6.2 Arm Z — the stopping coefficient: RED; CZ1, CZ2 and CZ3 all fail

Coverage of the reported 95% interval, and (after the slash) the share of stops whose true 95%
half-width is within the limit (CZ3). Seed 20261204; the other two seeds agree to within 0.02.

| dist | arm | 10 looks | 50 looks | 1,000 looks | median stop n |
|---|---|---|---|---|---|
| normal | Z1 | 0.928 / 0.327 | 0.938 / 0.471 | 0.938 / 0.471 | 34 |
| normal | **Z2** | 0.858 / 0.596 | 0.938 / **0.972** | 0.939 / **0.973** | 59 |
| normal | Z3 | 1.000 / 0.667 | 0.994 / 1.000 | 0.997 / 1.000 | 89 |
| t3 | Z1 | 0.942 / 0.123 | 0.945 / 0.251 | 0.946 / 0.261 | 30 |
| t3 | **Z2** | 0.929 / 0.303 | 0.940 / 0.657 | 0.942 / 0.683 | 42 |
| t3 | Z3 | 0.996 / 0.588 | 0.998 / 0.967 | 0.999 / 0.978 | 70 |
| skew | Z1 | 0.889 / 0.142 | 0.907 / 0.316 | 0.908 / 0.325 | 30 |
| skew | **Z2** | 0.794 / 0.264 | 0.898 / 0.648 | 0.904 / 0.687 | 45 |
| skew | Z3 | 0.821 / 0.492 | 0.974 / 0.929 | 0.985 / 0.958 | 74 |

* **CZ1 fails:** Z2's mean coverage is 0.78-0.94, below 0.95 in every cell on every seed.
* **CZ3 fails:** Z2 holds the precision claim only on normal shortfalls from 50 looks on (0.97).
  On t3 and skew it holds it at 0.63-0.69. It stops on a sample sd that happened to come in
  low, which is exactly the selection 615 named.
* **CZ2 fails on its twin half:** Z1 reads RED as planted. Z3, the healthy twin, falls below
  0.95 at 10 looks on skew, at **0.808-0.827** on few stops (370-ish of 20,000).
* **Magnitude, derived and not judged:** no world stops below n = 30. At n = 30 the true
  half-width is 1.96/sqrt(30) = 0.358 against a limit of 0.333, so **a stop that breaks the
  precision claim misses it by at most about 7.6%** in this design.

**A contradiction with 615, named (R4 clause (a)).** Addendum 615 §5 measured Z2's claim at
**0.990 / 0.990 / 0.977**, and this gate measures **0.97 / 0.68 / 0.69** (normal / t3 / skew).
These are two owners measuring one constant. The likely cause is design: here the limit puts the
expected stop at n* = 60, near the 30 floor, so early low-sd stops are common, and 615's arena set
its own limit. That cause is a reading, not a measurement. **This note does not choose between
the two; the contradiction itself is the finding**, and it goes to the ask.

### 6.3 Arm H — the quarantined book: GREEN, CH1 and CH2 hold on all three seeds

* **H3:** frozen 0, oversell 0, unattributed 0 on every seed.
* **H1:** frozen 1,487-1,515.
* **H2:** unattributed 1,487-1,515, oversell 344-400, false-alarm sells 742-791.
* **H4:** false-alarm sells 2,501-2,524, oversell 1,207-1,261.

These check the policy's logic on a priori episode rates (§4). They say nothing about the market.

### 6.4 What the results do to each recommendation (§3.3, applied as written)

* **R-CL809-1: E3 sequenced STANDS.** CX1-CX3 hold, with the kept breaks of §3.2 (cascade tail,
  maintenance, the dead-man experiment).
* **R-F23-1: Z2 is OVERTURNED by CZ1, as §3.3 said it would be if CZ1 failed.** The
  recommendation falls to **Z3**: the shipped `containment.uniform_half_width` for condition (d),
  as it already serves (c). Z3 is not clean: on skewed shortfalls it under-covers at 10 looks.
  Because Z3 moves a NEW figure into a promotion decision path (drill step 6), **no change to
  `promotion_judge` is built**. The finding is pinned by a planted test, and the switch waits on
  his ruling. Nothing has reached the 30 floor (M5), so no promotion has been decided on Z2.
* **R-CL809-3: H3 STANDS.**

**Agreement:** the three legs agree on the exit design and the quarantined book: our stores
(M1-M4, 17,849 BLOCKED_FOREVER), the sources (K5/K7, RTS 6, FIA) and the gate (arms X, H). They
**disagree** on R-F23-1: 615's own simulation reads Z2 as holding the claim at 0.98-0.99, while
this gate reads it as failing on heavy and skewed shortfalls. The source that grounded Z2
(Singham & Schruben) could not be re-read in full text. Where the legs disagree, the
recommendation is the conservative one (Z3), held for the ruling.

The sources that carry weight, grade first (the same rows as §2, restated so that R-24's reader can read them):

| Grade | Source | What it carries here |
|---|---|---|
| A | S1 Howard, Ramdas, McAuliffe & Sekhon 2021 | Z3 costs less than twice the fixed-n width |
| A | S3 Waudby-Smith et al. (preprint as fetched) | nonasymptotic sequences need distributional assumptions; borne out by Z3 on skew at 10 looks |
| A | S4 Johari, Pekelis & Walsh | peeking inflates error (significance setting) |
| B | K5 / K7 Kraken Support (Kraken sells exchange services) | a stop is a taker market order; a resting stop can block the client's exit sell |
| B | Q4 IBKR TWS API (IBKR sells brokerage) | a hand order is visible to client 0 only |

## 7. Step 4a, amended pre-registration (2): the gate pinned by blob, nothing else changes

**Why this exists.** `tools/ask_readiness.py` reads, as the gate of an ask, the gate that both
the newest pre-registration and the results name. §5, the newest pre-registration, quoted
another script's docstring as context and **did not name this ask's gate**. So the reader took
the quoted script as the gate (G1). That was my form error in §5, not a fault of the reader.
§6's figures are not withdrawn. Its run stands as evidence. The run of record is re-taken after
this section, so the order reads true.

**The pin.** The gate under test is scripts/mc_f268_live_order_path.py at blob 4f1e57a1, as
committed alone at b14b1212.

**What is unchanged:** every arm, criterion, seed and amendment of §4 and §5. The fixed seeds are
20261204 and 20261205. The fresh seed is again the run day's ordinal, and if the run falls on
2026-12-04 it equals §6's 739954. The gate is deterministic in its seeds, so §6's figures are
predicted to repeat exactly. Any difference is reported, not reconciled.

## 8. Step 4c — results of record, against the pre-registration e91d586d (amending c1d71a18 and f7a442bd)

The gate is scripts/mc_f268_live_order_path.py at blob 4f1e57a1, as pinned by e91d586d. It was
run on 2026-12-04 with seeds 20261204, 20261205 and 739954. **Its output is byte-identical to §6's
run** (a diff of the two outputs is empty). §6.1-§6.4 are therefore the results of record,
unchanged, and so is the `**Agreement:**` line. **VERDICT RED, from arm Z alone.**

* **R-CL809-1:** E3 sequenced STANDS. CX1-CX3 hold on every seed.
* **R-F23-1:** Z2 is OVERTURNED by CZ1 and CZ3. The recommendation falls to Z3, which itself fails
  at 10 looks on skewed shortfalls. The contradiction with addendum 615's measurement is named.
  `promotion_judge` is not changed, and the switch waits on the ruling.
* **R-CL809-3:** H3 STANDS. CH1 and CH2 hold on every seed.

## 9. Step 4c — results of record through the test's own gate, against the pre-registration e91d586d

The run was made through scripts/mc_f268_record_run.py, committed alone at cfc3ae7f after
e91d586d. It runs the gate under test, scripts/mc_f268_live_order_path.py, only at its pinned
blob 4f1e57a1. Run on 2026-12-04, seeds 20261204, 20261205 and 739954: exit 1, **VERDICT RED,
output byte-identical to §6 and §8**. The results of record are §6.1-§6.4 unchanged, and so is
the `**Agreement:**` line. **E3 sequenced and H3 stand. R-F23-1's Z2 is overturned, and the
recommendation falls to Z3, held for the ruling.**

## 10. Step 4a, amended pre-registration (3): the test's own gate named

**Why this exists.** §7 pinned the gate under test but named no gate of the test's own. The
wrapper (§9) was committed before any pre-registration named it, so the order cannot be read as
true from §7 and §9. That is my form error again. §8 and §9 stand as evidence, and the run of
record is re-taken after this section.

* **The gate under test**, unchanged: scripts/mc_f268_live_order_path.py at blob 4f1e57a1.
* **The test's own gate** is the wrapper, scripts/mc_f268_record_run.py. It is re-committed
  ALONE after this section, its docstring citing this section, and nothing else in it changes.
  It runs the gate under test only at that gate's pinned blob.
* **Unchanged:** every arm, criterion, seed and amendment of §4, §5 and §7. Same-day seeds are
  20261204, 20261205 and 739954. The output is predicted byte-identical to §6, §8 and §9, and any
  difference is reported.

## 11. Step 4c — results of record, against the pre-registration 0bc6bfed

The test's own gate is scripts/mc_f268_record_run.py, re-committed alone at b21ed873 after
0bc6bfed. It runs the gate under test, scripts/mc_f268_live_order_path.py, at its pinned blob.
Run on 2026-12-04, seeds 20261204, 20261205 and 739954: exit 1, **VERDICT RED, output
byte-identical to §6**. The results of record are §6.1-§6.4, and so is the `**Agreement:**`
line. **E3 sequenced (R-CL809-1) and H3 (R-CL809-3) stand. R-F23-1's Z2 is overturned and the
recommendation falls to Z3, held for the ruling.**

## 12. Step 2, second leg — R-CL809-1 sent back for A-grade sources on stop-loss design and stop cascades (2026-12-04)

**Why this exists.** Hussain sent R-CL809-1 back ("yes", relayed by amos-assistant, 2026-12-04)
for an A-grade research step before he rules: full-text, peer-reviewed sources on stop-loss
design and stop cascades (Kaminski & Lo 2014, Osler 2002/2005 and newer), each quote checked
against the original, not the summariser's 125-character cut, with full https:// URLs (CL-1077).
R-F23-1 and R-CL809-3 are not touched here.

**How the quotes were taken this time.** Two research legs located the copies. The fetch tool
could not read PDF text, so I extracted every PDF myself with `pypdf` 6.16.1 and took each quote
below from that extracted text, by page. These are verbatim, whole sentences unless marked. HTML
pages were fetched and their markup stripped. Grades follow addendum 411.

### 12.1 Sources read in FULL TEXT this leg

| # | Source | Grade | Quote (verbatim, from the full text) | Bears on |
|---|---|---|---|---|
| O1 | Osler, C. L., "Stop-Loss Orders and Price Cascades in Currency Markets", FRBNY Staff Report 150 (2002); published J. International Money and Finance 24 (2005). Landing page https://www.newyorkfed.org/research/staff_reports/sr150.html; the PDF the research leg saved from that series was the copy read | A (peer-reviewed in its JIMF form; the text read is the staff-report version) | p1: *"In this paper, I provide evidence that currency stop-loss orders contribute to rapid, self- reinforcing price movements, which I call "price cascades.""*; p1: *"Most results are statistically significant for hours, although not for days."*; p6: *"While arguing that stop-loss orders may contribute to price cascades, this paper does not intend to suggest that these orders are the only cause, or even the primary cause, of large, rapid exchange rate moves."*; p10: *"Instead, stop-loss propagated cascades, of varying sizes, might happen as frequently as once per week if rates are particularly volatile."*; p17: *"For example, dollar-yen moves by 0.0130 percent more after crossing a round number than after reversing course at a round number."* | Stops DO propagate moves, but the measured average is about 1 bp at 15 minutes and fades within days. A cascade is a tail, not the median |
| O2 | Osler, C. L., "Currency Orders and Exchange-Rate Dynamics: Explaining the Success of Technical Analysis", FRBNY Staff Report 125 (2001); published J. Finance 58(5) (2003). Read: https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr125.pdf | A (J. Finance form; staff-report text read) | p5: *"I note that stop-loss orders have a pronounced tendency to be placed at rates just beyond the round numbers."*; p5: *"In particular, stop-loss buy orders tend to be clustered just above round numbers (for example, a stop-loss buy order might be placed at 1.6605, rather than 1.6600 or 1.6595), and stop-loss sell orders tend to be clustered just below round ..."* (cut at the page edge) | **New against step 1:** where OTHER people's stops cluster, just below a round number, is where a sell stop is most likely to fill inside an acceleration |
| A1 | Arratia, A. & Dorador, A., "On the efficacy of stop-loss rules in the presence of overnight gaps", Quantitative Finance 19(11) (2019). Accepted manuscript read: https://upcommons.upc.edu/bitstream/handle/2117/169672/stop-loss%20rules.pdf?sequence=3 | A (peer-reviewed; replication not checked) | p2: *"As a general conclusion we find that, even when includ- ing overnight gaps and flash crashes in our price models, in rising markets stop-loss rules improve the expected risk-adjusted return according to most metrics, while improving absolute expected return in falling markets."*; p2: *"Furthermore, we find that in general the simple fixed percentage stop-loss rule may be, in risk-adjusted terms, the most powerful among the popular rules that this work considers."*; p3, of Lo & Remorov: *"They conclude that the stop-loss strategy may outperform buy-and-hold, provided there is suﬃcient serial correlation in returns with some impact on downside risk, although this can be overturned due to the high trading costs that a stop-loss-re-entry strategy (unlike ours) entails."* | **For E3's stop-market:** a stop that executes through gaps and flash crashes still helps, and a fixed level (the strategy's own) ranks first. **Against, via Lo & Remorov:** costs can overturn it for a re-entering strategy |
| K10 | Kirilenko, A., Kyle, A. S., Samadi, M. & Tuzun, T., "The Flash Crash: High-Frequency Trading in an Electronic Market", J. Finance 72(3) (2017). Accepted manuscript read: https://api.repository.cam.ac.uk/server/api/core/bitstreams/c867f7d2-73c9-40d6-a2b3-554bea7af718/content | A (peer-reviewed). The p2-p3 passage QUOTES the CFTC-SEC joint report, an official record | p2-3: *"Even though after 2:45 p.m. prices in the E-mini and SPY were recovering from their severe declines, sell orders placed for some individual securities and ETFs (including many retail stop-loss orders, triggered by declines in prices of those securities) found reduced buying interest, which led to further price declines in those securities."*; p3: *"[B]etween 2:40 p.m. and 3:00 p.m., over 20,000 trades (many based on retail-customer orders) across more than 300 separate securities, including many ETFs, were executed at prices 60% or more away from their 2:40 p.m. prices."*; p2, note 1: *"The CME's Globex Stop Logic Functionality is an automated pre-trade safeguard procedure de- signed to prevent the execution of cascading stop orders that would cause "excessive" declines or in- creases in prices due to lack of suﬃcient depth in the central limit order book."* | **The tail against E2/E3's stop-market:** a triggered market stop can fill 60%+ from fair value in a transient crash that reverted within about 20 minutes. Some venues guard stops (CME Stop Logic); Kraken's text names no such guard (K1-K9) |
| D1' | Donier, J. & Bouchaud, J.-P., "Why Do Markets Crash? Bitcoin Data Offers Unprecedented Insights", PLoS ONE 10(10): e0139356 (2015). Read: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0139356 | A (peer-reviewed). **Corrects §2.1 D1**, graded C there as a preprint whose review was not verified | *"We find that what caused the crash was not the selling pressure per se, but rather the dearth of buyers that stoked the panic."*; *"Therefore, the liquidity cannot in principle be directly inferred from the information on the publicly available order book."* | A crypto spot crash is a buyer shortage: a market stop fills into whatever buy side remains. The paper never mentions stop orders (searched "stop-loss", "stop loss": absent) |

### 12.2 Read at ABSTRACT depth only, so NOT USED to decide

* **Kaminski, K. & Lo, A. W. (2014)**, "When do stop-loss rules stop losses?", J. Financial
  Markets 18:234-254. https://econpapers.repec.org/RePEc:eee:finmar:v:18:y:2014:i:c:p:234-254 (abstract).
  The full text at https://dspace.mit.edu/bitstream/handle/1721.1/114876/Lo_When%20Do%20Stop-Loss.pdf
  answered HTTP 429 on every try on 2026-12-04 (twice from this session, once from the research leg). Abstract fragments only: *"At longer sampling
  frequencies, certain stop-loss policies can increase expected return"*. Its random-walk result
  (a stop lowers expected return) reached us only second-hand. **It remains owed in full text;**
  `research/R-RISKFIT-per-strategy-throttles.md`:15 claims a full-text read, and that claim is
  unchecked here.
* **Lo, A. W. & Remorov, A. (2017)**, J. Financial Markets 34. Not reached; carried only through
  A1's p3 sentence above, which is A1's reading of it.
* **Białkowski (2020)**, Economics Letters 191,
  https://ideas.repec.org/a/eee/ecolet/v191y2020ics0165176519304227.html, and **Sadaqat & Butt
  (2023)**, J. Behavioral and Experimental Finance 39,
  https://ideas.repec.org/a/eee/beexfi/v39y2023ics2214635023000473.html: crypto stop rules, abstracts
  only. No figures are carried.
* **Garcia Seuma (2026)**, arXiv:2608.03616, https://arxiv.org/html/2608.03616: a preprint (E) on
  crypto perpetual liquidation cascades. Its leg's quotes were not checked by me, and perps are
  not spot. Listed, not used.

### 12.3 What the full texts change against step 1 and step 3

* **For a stop at all (A1, A-grade, full text):** stops help in risk-adjusted terms even with
  gaps and flash crashes modelled, and a FIXED level ranks first. This supports E3's stop at the
  strategy's own fixed level. It is simulated equity-style data, so the transfer to 24/7 crypto
  is unshown.
* **Against the stop-market's tail (K10, D1', N1):** a triggered market stop fills into a thin
  book. The worst case is fills 60% or more away in a crash that reverts within minutes (K10;
  GDAX ETH to $0.10, N1). This is the cascade break §3.2 already kept. It is now A-graded, not C.
* **A placement rule that step 3 lacked (O2, O1):** others' sell stops cluster just below round
  numbers, and crossing those levels accelerates moves for hours (O1, about 1 bp average). A stop
  placed there fills inside the acceleration.
* **Magnitude (O1):** the average cascade effect is basis points over hours, against M3's p95
  overshoot of 25-31 bps for E3 (§6.1). The cascade matters in the TAIL, not the median.
* **No source addresses venue-held against client-side execution**, or the cancel-confirm-sell
  race. Both legs searched. That stays our own measurement (§6.1) plus Kraken's own pages
  (K1-K9).

## 13. Step 3, restated for R-CL809-1 after the second leg (§12)

**Refinements the second leg raises, each broken before it is taken:**

* **R1: keep a sell stop out of the zone just below a round number (O2).** Breaks:
  (i) it moves the stop off the strategy's own rule level, which is the rule E3 rests on, and
  which A1 finds is the strongest form (a fixed level); (ii) materiality: O1's measured effect of
  crossing a round number is about 1 bp at 15 minutes (*"0.0130 percent"*, dollar-yen), against
  E3's p95 overshoot of 25-31 bps (§6.1). It would add a rule to buy roughly 1 bp, on FX evidence
  that has not been shown to transfer. **Not taken.** It is recorded as a candidate to measure
  once live stops exist.
* **R2: a stop-LIMIT instead of a stop-market (bounds the K10 tail).** Breaks: (i) a limit that
  does not fill in a real decline leaves an unprotected spot position, which is the exact E0 gap
  E3 closes, with no bound on the loss; (ii) A1, the one A-grade full-text study that models
  flash crashes explicitly, finds the stop still helps with gap-through execution; (iii) K10's
  60% fills reverted within about 20 minutes, which is a loss for a stop-market but nothing a
  stop-limit can tell apart from a real move at trigger time. **Not taken.** The K10 tail stays
  a kept break, now A-graded.
* **R3: a venue-side cascade guard, CME Stop Logic style (K10 note 1).** Kraken's own pages
  (K1-K9) name none, and building one is the venue's act, not ours. **Not available.**

**The recommendation is UNCHANGED: R-CL809-1 — E3 sequenced** (§3.2, as written). A venue-held
stop-market at the strategy's own stop level, booked before it is sent. Exit runs cancel,
confirm, sell. No stop rule, no live entry. The dead-man switch is never armed over a stop.

**Reason, with the second leg's evidence added:**
* A stop at a fixed level helps in risk-adjusted terms even through gaps and flash crashes (A1,
  A-grade, full text).
* The stop-market's cost is a tail, not the median. Stop cascades are real (O1, A) and average
  basis points over hours, while the worst cases fill 60% or more away (K10, A, quoting the
  CFTC-SEC record) and into buyer shortages (D1', A).
* No A-grade source compares a venue-held stop with a client-side one. That leg stays our own
  measurement: §6.1, an hourly client stop p95 247-352 bps against E3's 25-31.

**Kept breaks, restated:**
* The cascade tail (K10, N1, D1'), now A-graded.
* Maintenance mode (K9).
* Whether the dead-man spares a trigger order (K1), which stays an experiment.
* Kaminski & Lo 2014's random-walk result, which is still unread in full text. If a strategy's
  returns have no serial correlation, any stop lowers expected return. That bears on whether a
  strategy should HAVE a stop rule, not on how a rule it has is executed.

**Step 4 is NOT re-run:** the recommendation did not change, as the send-back allows. The
results of record stay §11 (pre-registration 0bc6bfed). The planner stays PROVISIONAL and
unwired (`adaptive_apex/runtime/exit_plan.py`, `ENABLED_ON_LIVE_BOT` False).
