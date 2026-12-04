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

**Four-step: step 1 of 4**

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
