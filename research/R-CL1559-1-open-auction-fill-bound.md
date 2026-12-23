# R-CL1559-1: should T2's market-on-open entry be bounded at the opening cross, and how?

Session A3, worktree wt-A3, 2026-12-23. F268 / CL-1559 (`Needs a ruling: YES`, owner eng). The
row asks whether the live path should send a limit-on-open (LOO) in place of a market-on-open
(MOO), and at what band. That is a venue order-type change and possibly a NEW NUMBER (FIX_DRILL
step 6), so it goes to Hussain READY by the four steps. Nothing is built before he answers.

**The row.** `adaptive_apex/execution/order_session.py` `resolve`: *"`return
OrderSession(NEXT_OPEN_AUCTION, "MKT", "OPG", f"{listing.calendar} closed at send: market-on-open
at the next opening auction")`; the router builds every entry `"order_type": "MKT"`. Size is
bounded by CL-1372 and the order is journalled, but the price the open cross fills at is
unbounded."* It was named in R-CL1510-1 (research/R-CL1510-1-order-edge-refusal.md, section 1 O5
and section 5) as the one harm a send-time refusal cannot see: CL-1510's band compares the quote
with the decision price BEFORE the cross, and the cross prints later.

**A settled ruling this row stands next to.** R-CL479-2 (ledger addendum 1028, Hussain "yes" to
research/R-CL479-equity-order-session.md as amended by its section 11) ruled: *"US exchange-listed
names: market-on-open, unchanged"* and *"No gap logic in the order path"*, and left *"The
capped-limit route is designed, not built"* (its W7: a buy capped at last close x (1 + c), measured
at c = 0.5%, 1% and 2% on ISUS). Any option below that changes MOO re-opens item 1 of that ruling,
and is named as doing so.

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

**Measured on our stores** (live tree, 2026-12-23; script and output
`research/data/R-CL1559-1/measure_step1.py`, `step1_run.txt`). Derived from data: the cached daily
OHLCV (`data/cache/<name>_ohlcv.csv`) of
* T2's equity roster (R-CL1510-1's 35 names less BTC-USD.CC): 27 of 34 have an OHLCV cache. The
  seven without one (005930.KO, 1308.HK, AI.PA, BHP.AU, DOL.TO, DPLM.LSE, IMO.TO) carry closes only,
  so their open gap cannot be read; named, not imputed;
* the five instruments `order_session.LISTINGS` declares with an opening auction (ISUS.LSE,
  SGLN.LSE, AMD.US, CHRW.US, SPY.US; read 2026-12-23). **These are the only names a
  NEXT_OPEN_AUCTION order can be sent for today**: the 34 HOLD-* names have no declared listing, so
  `resolve` REFUSES them before a session is chosen.

The decision price is the bar's close; the MOO fill is the next session's open. Both are put on
the adjusted basis (open x adjusted/close against the previous adjusted close) so a split or a
dividend is not read as a gap. W = the last 500 gaps per roster series, H = the 500 before W; the
declared set is read over its last 1,000.

| set | gaps | median abs gap | p99.9 | max |
|---|---|---|---|---|
| roster W | 13,500 | 0.45% | 10.80% | +26.1% (LRCX.US 2026-07-30) |
| roster H | 13,500 | 0.36% | 6.95% | +18.4% (AVGO.US 2024-12-13) |
| declared | 5,000 | 0.40% | 12.36% | +37.5% (AMD.US 2025-10-06) |

**What a gap at the cross can and cannot do.** The quantity was fixed before the send (CL-1372
sizes by the higher of the quote and the decision price), so a gap moves the PRICE paid, not the
size. CL-1510 refuses a wrong-instrument or wrong-unit order at the send, because the quote is read
from the very venue symbol the order goes to. What is left is a true market move between the close
and the open: news, earnings, a deal. AMD's +37.5% on 2025-10-06 is that kind, a real event.

**The options, each broken alone:**

* **O0: keep MOO (today; R-CL479-2).** Broken in principle: nothing bounds the fill, and AMD's
  +37.5% shows a declared name gapping beyond any band. Measured in practice: a buy pays beyond 20%
  of the decision price on 1 of 13,500 roster gaps in W, 0 in H, and 1 of 5,000 on the declared
  set. The expected cost beyond 20% is 0.045 bp per entry on the roster (W) and 0.35 bp on the
  declared set. The size is bounded, so the loss on that one fill is the excess times a pilot
  notional.
* **O1: a buy LOO at a WIDE band, the ruled 20% (`QUOTE_DECISION_BAND`, R-CL1510-1); exits stay
  MOO.** The limit is decision price x 1.20. The buy misses only when the open is above it.

  | band k | buy-LOO misses, roster W | roster H | declared |
  |---|---|---|---|
  | 20% | 1 (0.007%) | 0 | 1 (0.020%) |

  It needs no new number: 0.20 is ruled. Broken in three ways. It changes the venue order type
  (re-opens R-CL479-2 item 1). It needs a path the adapter does not have today: `orderType` LMT with
  a `price` on an OPG order, the contract's `tifTypes` read for OPG/LIMIT (today `opg_permitted`
  reads MARKET only), and the price on the contract's tick grid. And the miss it adds is exactly
  the largest up-gap (AMD +37.5% was a continuing move, so the missed entry may have been a
  winner). A miss is recorded, not dropped: CL-493's settlement re-read already writes a MISS with
  the venue's word for an order the cross did not fill.
* **O2: a buy LOO at a TIGHT band (R-CL479's W7 design, 2% to 5%).** Broken: misses 4.5% (2%) or
  0.6% (5%) of roster entries in W, 2.0% / 0.24% in H, 3.8% / 0.56% on the declared set. At those
  rates it is the gap logic R-CL479-2 ruled out: it removes a selected slice of the strategy's
  entries (the up-gaps), which changes what the strategy trades, and it needs a new number.
* **O3: LOO on both sides (exits as sell LOO at decision x (1 - k)).** Broken: a sell that does
  not fill leaves a held position open through the move it was meant to exit. At 20% it would have
  missed 0 exits here, but an exit's job is to fill. The protective stop (CL-1085, STP GTC) is a
  separate order and does not replace a missed exit. Rejected for exits at any band.
* **O4: wait for the open, then send in-session (MKT DAY or IOC) behind CL-1510's band.**
  Broken: it needs a scheduler that does not exist, sends in the widest-spread minutes R-CL479
  moved away from, and re-opens R-CL479-2's choice of the auction itself (its route (ii)).
* **O5: refuse the entry the evening before when the pre-market indicates a gap.** Broken: no
  pre-market feed is read on any live path (R-CL286-1: the realtime feed is Hussain's act), and
  R-CL479-2 ruled "no gap logic in the order path".

**What step 1 leaves standing:** O0 (today) and O1 (buy LOO at the ruled 20% band, exits MOO).
They differ on 1 entry in 13,500 to 5,000. The choice between them is not decided by frequency;
it is whether a bound that almost never binds is worth a new order type on every US and LSE entry.
