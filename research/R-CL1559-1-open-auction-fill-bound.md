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

## 2. Step 2: the sources, graded and quoted from full text

**Four-step: step 2 of 4**

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | Interactive Brokers, "Order Types" page, sections "Limit on Open" and "Market on Open", https://www.interactivebrokers.com/en/trading/orders/loo.php, fetched 2026-12-23 (IBKR sells the brokerage that would carry the order) | LOO: *"A Limit-on-Open (LOO) order combines a limit order with the OPG time in force to create an order that is submitted at the market's open, and that will only execute at the specified limit price or better."* Regions: *"US and Non-US Products"*. *"Nasdaq LOO (and MOO) orders generally must be submitted prior to 09:28 ET."* Example: *"If the order does not execute the next morning at the limit price or better, the order is canceled."* MOO: *"combines a market order with the OPG time in force to create an order that is automatically submitted at the market's open and fills at the market price."* | O1 exists at the venue as LMT + OPG, for US and non-US stocks and ETFs, with the same pre-09:28 ET cutoff our `LAST_SUBMIT` (09:20 ET) already meets; an unfilled LOO is CANCELLED, which is the MISS CL-493's re-read records |
| B | NYSE Rules, the CCH / Wolters Kluwer compilation (copyright 2019), https://www.nyse.com/publicdocs/nyse/regulation/nyse/NYSE_Rules.pdf (the exchange sells the auction) | Rule 13(c)(3): *"A LOO Order, or part thereof, will be immediately and automatically cancelled if by its terms it is not marketable at the opening price, it is not executed on the opening trade of the security on the Exchange, or if the security opens on a quote."* Rule 13(c)(5): *"A MOO Order is a Market Order in a security that is to be executed in its entirety on the opening or reopening trade."* Rule 15(b)(1): a DMM *"will publish a pre-opening indication ... if the opening transaction on the Exchange is anticipated to be at a price that represents a change of more than the 'Applicable Price Range'"*; 15(d)(1): *"5% for securities with a Reference Price over $3.00"*; 15(c)(1)(A): the Reference Price is *"the security's Official Closing Price on the Exchange, adjusted as applicable based on the publicly disclosed terms of a corporate action"*; 15(e)(4)(A): *"a minimum of three minutes must elapse between publication of the first indication and a security's opening"* | ARGUES THE OTHER WAY. The exchange does not bound the opening price: a move beyond 5% of the prior close is PUBLISHED and DELAYED so that orders can respond, then the open prints wherever it clears. A gap at the cross is therefore a discovered price, not an error to refuse; and a LOO can simply not trade (13(c)(3)). It also shows the venue already treats >5% as unusual, so a 20% bound is far outside the venue's own normal range |
| — | IBKR "precautionary settings" / market-order price caps; IBKR Client Portal API order reference (cpapi-v1) | not read: interactivebrokers.com/campus returns 403 to automated fetches (as for CL-1202 and CL-1510) | **NOT USED.** Whether IBKR caps a MOO itself, and the exact Web API fields for an LMT + OPG order, are unknown here. The fields the adapter would send (`orderType` "LMT", `price`, `tif` "OPG") are the same fields it already sends for its STP order (CL-1085: `orderType` and `price`) and its OPG order (CL-479: `tif`), with one new value, "LMT", so the build would not rest on an unread field name; the contract's `tifTypes` answer (`"OPG/LIMIT,MARKET,a"`, quoted in `ibkr_adapter.contract_info_and_rules`'s docstring) is the live check |
| — | London Stock Exchange auction rules (ISUS, SGLN) | not read | **NOT USED.** Whether the LSE's opening auction carries a price-monitoring extension is not established here; nothing below rests on it |

**Read depth (addendum 1833).** IBKR page: the page is every order type on one page (818,989
bytes of HTML, sha256 prefix `4d837a0c4529`, 4,909 text lines). **Read in PART:** the two sections
"Limit on Open" and "Market on Open" whole (text lines 2803-3010), and the "At Auction" section
(lines 1509-1521). The rest of the page (other order types) was not read, and nothing rests on it.
NYSE Rules PDF (27,898,206 bytes, `b57592941c62`; text `274c48f69d21`, 416,375 lines): **read in
PART:** Rule 13(c) (the auction-only order definitions, lines 9080-9105), Rule 7.31(c) (lines
3290-3305) and Rule 15 whole (lines 9520-9660). The compilation is dated 2019, before NYSE's move
of its auctions to the Pillar rule 7.35A; whether the current 7.35A adds an opening collar is NOT
established here, and a stale document is named as the risk.

**Graded leg: the two B rows above were read in the parts stated; no A source was read in full.**
R-CL479's A-grade literature on the open (McInish & Wood 1992; Berkman et al. 2012; Gao et al.
2018) was read by a research agent at abstract or summary depth on 2026-11-02; under addendum 1833
it is NOT USED here and nothing below rests on it.

**What the sources change in step 1.**
* O1 is a standard venue order (B, IBKR), with the cutoff our session code already meets, and its
  non-fill is a cancellation the estate already records (CL-493).
* They argue the other way on WHY to bound: the exchange's own open does not refuse a gap. It
  publishes and delays it, then prints (B, NYSE Rule 15). A gap at the cross is the market's
  price, so a LOO's only job here is a catastrophe bound, not a better price.
* Neither source supplies a band. NYSE's 5% is an indication trigger, not a refusal, and on our
  roster 5% would miss 0.6% of entries (step 1, O2), which is the gap logic R-CL479-2 ruled out.

## 3. Step 3: the options refined, and the recommendation

**Four-step: step 3 of 4**

**Recommendation: O1', a buy limit-on-open at the RULED 20% band, exits unchanged.** When
`order_session.resolve` returns NEXT_OPEN_AUCTION for an ENTRY (a BUY), the order goes as
`order_type` LMT with `tif` OPG and a limit of the decision price x (1 + `QUOTE_DECISION_BAND`),
rounded DOWN to the contract's price increment. Then:
* an open at or below the limit fills at the opening price, as a MOO would (the limit only binds
  above it);
* an open above the limit is cancelled by the venue (B, NYSE Rule 13(c)(3); B, IBKR), and CL-493's
  re-read records it as a MISS with the venue's word, never a dropped signal;
* **exits stay MOO** (an exit's job is to fill; O3 rejected), and so do IN_SESSION and CONTINUOUS
  orders: those fill at a live price that CL-1510's band already checked at the send;
* the adapter sends LMT + OPG only when the contract's `tifTypes` list OPG for LIMIT, and only
  with a positive finite limit on the contract's increment; anything unreadable REFUSES the send
  (no order), as the OPG/MARKET check already does.

**Provenance of the band:** no new number. 0.20 is `QUOTE_DECISION_BAND`, RULED under R-CL1510-1
(addendum 1949) for the same object, the distance between a T2 entry's price and its decision
price. Its fit to this use is derived from data: on the open, it binds on 1 of 13,500 roster gaps
in W, 0 of 13,500 in H, and 1 of 5,000 on the five declared auction listings (step 1).

**What O1' does that the row's check does not require:**
* It makes ONE invariant hold on the whole T2 entry path: no entry executes more than 20% from its
  decision price, whether the price is read at the send (CL-1510) or printed at the cross (here).
  The live record can be checked against that invariant from the order and fill rows alone.
* It leaves the trade set as R-CL479-2 ruled it: at this band the strategy's entries are the same
  on 13,499 of 13,500 days, so it is a catastrophe bound, not the gap logic that ruling excluded.

**Why not O0 (today), the honest case for it:** the exchange itself does not refuse a gap (B, NYSE
Rule 15); the expected cost beyond 20% is 0.045 to 0.35 bp per entry; the size is already bounded
(CL-1372); and the one missed entry in the store (AMD +37.5%) was a continuing move. O0 is the
default if the ruling is not given. **O1' is recommended over it** because the bound costs one
order-type field on auction entries only, fails closed, re-uses a ruled number, and turns the one
unbounded price on T2's entry path into a bounded one; O0's case rests on the tail being rare,
which bounds its expected cost but not its worst case.

**The settled ruling, named:** O1' changes item 1 of R-CL479-2 (*"market-on-open, unchanged"*) for
BUY entries. It does not re-open that ruling's question: R-CL479-2 asked whether gap logic at
0.5-2% improves execution and found no evidence; this asks for a bound that binds once in
thousands of entries. Hussain is asked the question below; nothing is built before he answers.

**The ask for Hussain (one question):** *"A T2 entry sent after the close goes to the opening
auction as a market-on-open order, which fills at whatever the open prints. Send it instead as a
limit-on-open at 20% above the decision price, the band you ruled for the send (CL-1510), so an
entry never fills more than 20% above the price it was decided at; exits stay market-on-open?
On the last 500 days of T2's names that limit binds on 1 entry in 13,500 (AMD's +37.5% open on
2025-10-06 on the declared names); an unfilled entry is recorded as a miss."*
**Default if unanswered:** O0, today's market-on-open, unchanged.

## 4. Step 4: pre-registration of the R-CL1559-1 gate (before the gate is committed or run)

**Four-step: step 4 of 4, pre-registration.** Written and committed before
**scripts/mc_cl1559_1_loo_band.py** exists. The gate is committed alone after this section and run
once.

**The arms, each a pure function of (side, decision price d, opening price o, tick t):**
* O1' (recommended): a BUY fills at o iff o <= L, where L = floor(d x 1.20 / t) x t; a SELL fills
  at o always (MOO).
* O0: every order fills at o (MOO both sides).
* O2-5: as O1' at 5%.
* O3-20: as O1' for buys, and a SELL fills iff o >= ceil(d x 0.80 / t) x t.

**The store:** the cached daily OHLCV of T2's roster (the 34 equity names of step 1; those with an
OHLCV cache are used, the rest named) and of the five declared auction listings, in the live
tree, on the adjusted basis of step 1. W = the last 500 gaps per roster series (step 1 read it,
so the fit was SEEN); H = the 500 before W (step 1 printed its totals, so H is not unseen either,
and is not called a holdout); D = the declared set's last 1,000.

**Plants, on seeds 1559, 20261223 and one fresh seed recorded at the run:** 3,000 rows drawn per
seed from W; each row's open replaced by d x (1 + p) for p in {+25%, +50%, +100%} (catastrophe
up-gaps) and {-25%, -50%} (crashes), on ticks t in {0.01, 0.005, 0.0001}.

**Hypotheses, on O1':**
* **H1 (missed entries):** O1' misses at most 0.05% of real BUY entries in W, in H and in D,
  each. **Materiality, chosen a priori:** the same one-in-2,000 bar as R-CL1510-1's H1, so the two
  halves of the invariant are held to one false-refusal bar.
* **H2 (the bound):** on every real row and every plant, no O1' BUY fills above d x 1.20, and
  every +25%, +50% and +100% plant is a miss; the limit L lies in (d x 1.20 - t, d x 1.20] on every
  tick.
* **H3 (exits fill):** O1' fills 100% of SELLs, real and planted (-25%, -50% included).
* **H4 (same trade set):** on the real rows, O1' and O0 fill the same BUY rows at the same price
  on at least 99.95% of rows in W, H and D (the complement of H1, stated as the claim "it does not
  change what the strategy trades").

**Each competing arm must turn ITS hypothesis red:** O0 reds H2 (it fills the plants); O2-5 reds
H1 (step 1 read 0.59% in W); O3-20 reds H3 (it misses the -25% and -50% plants).

**Decision rule, fixed now:** GREEN iff O1' holds H1 (W, H and D), H2 (every seed and tick), H3
and H4, AND each competing arm reds its named hypothesis. Then O1' is presented as recommended.
Any failure: RED, and the recommendation returns to step 3 with the failing figure.

**Counted trials:** step 1's measurement (5 bands x 2 sides, read once on W, H and D) was
exploratory and is counted as those 10 trials. This gate's run is its counted run 1.

**What the gate cannot test, stated now:** whether IBKR accepts LMT + OPG on each contract, and
on which increment, is a live-venue fact (the `tifTypes` and increment reads at the send, which
refuse when unread); the gate models the venue's documented rule (B, NYSE 13(c)(3); B, IBKR) and
not the venue. The opening price is the vendor's daily open, a proxy for the official opening
cross print (B, IBKR: *"The Official Market Center Opening price may differ from the 09:30:00 EST
opening print"*).

**Record:** `artifacts/mc_cl1559_1_loo_band.json`, through `gate_report.write_record`.

## 5. Step 4: results of the R-CL1559-1 gate against the pre-registration at d772b46d (gate a8bfa91a)

**Four-step: step 4 of 4, results.** One run of `scripts/mc_cl1559_1_loo_band.py` (the gate's
counted run 1), seeds 1559, 20261223 and the fresh 166920756, on the live tree's store. Record
`artifacts/mc_cl1559_1_loo_band.json`; output `research/data/R-CL1559-1/gate_run_1.txt`. Legs:
W 13,500 and H 13,500 gaps (27 of 34 roster series; the seven without an OHLCV cache named in
step 1), D 5,000. **Verdict GREEN.**

| arm | H1 buys missed, W / H / D (tick 0.01) | H2: real buys filled above 1.20 d; +25/50/100% plants filled (of 81,000) | H3 sells missed (of 150,000) | holds |
|---|---|---|---|---|
| O1' (recommended) | 1 / 0 / 1 (0.007% / 0 / 0.020%) | 0; 0 | 0 | H1 H2 H3 H4 |
| O0 | 0 / 0 / 0 | **6; 81,000, RED as registered** | 0 | H1 H3 H4 |
| O2-5 | **80 / 32 / 28 (0.59% / 0.24% / 0.56%), RED as registered** | 0; 0 | 0 | H2 H3 |
| O3-20 | 1 / 0 / 1 | 0; 0 | **54,000, RED as registered** | H1 H2 H4 |

The same counts hold on ticks 0.005 and 0.0001 (the record carries each). No O1' limit lay off the
grid (L in (1.20 d - t, 1.20 d] on all ~~27,000 plant rows x 3 ticks~~ 9,000 plant rows (3 seeds x 3,000) x 3 ticks, 27,000 limits). *(Corrected 2026-12-23, session A3, after V1 read it WRONG: "9,000 plant rows (3 seeds x 3000); 27,000 is rows x ticks".)* H4: O1' fills the same real
buys at the same price as O0 on 99.993% (W), 100% (H) and 99.98% (D).

O0's 6 real buys filled above the band are the ~~3~~ 2 gaps above 20% *(corrected 2026-12-23, session A3, on re-reading the record: W 1, H 0, D 1, so two gaps x three ticks)* (LRCX.US +26.1% in W; AMD.US
+37.5% in D) counted once per tick.

**Decision, by the rule of §4:** O1' is presented as recommended.

**Break-test, the method's seven items (addendum 411):**
* **Reused holdout:** W and H were both totalled in step 1 before the band was confirmed, and
  §4 says so: neither is called a holdout. The band was not fitted here; it was ruled under
  R-CL1510-1 on a different object (the close-to-close move), and this gate only checks it on the
  open.
* **Hindsight labels:** none. A gap is two prices on two dates.
* **Small N per cell:** the misses are 1, 0 and 1. The rate is uncertain in its digits, but the
  bar is 7 in 13,500 (W, H) and 2.5 in 5,000 (D). The thin cell is named: no LSE name gapped
  beyond 8.6% in D, so the LSE side of the bound is untested by a binding case.
* **Uncounted trials:** step 1's 10 exploratory reads are counted (§4). This is the gate's run 1.
* **Cost differences:** a missed LOO costs no fee (the venue cancels it). Its cost is the
  forgone entry on a gap above 20%; the one in W (LRCX +26.1%) and the one in D (AMD +37.5%) were
  real news opens. Against that, O0 paid 6.1 and 17.5 points above the band on those two fills.
* **A settled ruling it re-opens:** R-CL479-2 item 1 (*"market-on-open, unchanged"*), for BUY
  entries only. Named in §3 and in the ask; not resolved here. R-CL1510-1's band is re-used, not
  re-opened. R-CL286-1 (the realtime feed) is untouched: O1' reads no pre-market price.
* **An existing module it duplicates:** none. `order_session` decides the session and
  `auction_capacity` the size; nothing bounds the auction price (`resolve` returns MKT/OPG, the
  router builds MKT). CL-493's re-read already records a venue cancellation as a MISS, so the
  build re-uses it rather than adding a resolver.

**Does it miss a scenario the research covered?**
* NYSE Rule 15's delayed open (indication beyond 5%): a LOO waits for the open like a MOO, so a
  delayed open changes nothing.
* NYSE 13(c)(3)'s *"opens on a quote"*: both a LOO and a MOO are cancelled; CL-493 records the MISS
  either way. Not new.
* IBKR's Nasdaq 09:28 ET cutoff: `LAST_SUBMIT` is 09:20 ET; unchanged.
* A halted open: CL-492's INACTIVE as terminal applies to both.
* Not covered, named: whether IBKR accepts LMT + OPG on an LSE contract. The send reads the
  contract's `tifTypes` and refuses unless OPG lists LIMIT, so an unaccepted contract sends
  nothing (no order), and the miss is visible.

**Simulation leg (planted run):** scripts/mc_cl1559_1_loo_band.py. Plants +25%, +50% and +100%
opens RED O0 (all 81,000 filled above the band); -25% and -50% opens RED O3-20 (54,000 exits
missed); the real gaps of W, H and D GREEN on O1' (1, 0 and 1 missed).

**Own measurement:** derived from data on the live tree's `data/cache/*_ohlcv.csv` for T2's
roster as `data/tester/t2_status.json` names it and for the five instruments
`order_session.LISTINGS` declares with an opening auction (§1, and this run).

**Agreement:** the store (1 binding open in 13,500 roster gaps, 0 in 13,500, 1 in 5,000), the
venue's documented rule (B, IBKR and NYSE: a LOO executes at the limit or better or is cancelled)
and the code (the session is decided in one place; a cancellation is already recorded as a MISS)
agree that O1' bounds the entry's fill at almost no cost to the trade set. **They disagree on
whether a bound is wanted.** NYSE Rule 15 treats a large gap as a price to be discovered and
published, not refused, and R-CL479-2 ruled market-on-open for US names; the store says the bound
almost never binds, which is the case for it (it costs little) and against it (it protects
little). That disagreement is the ruling Hussain is asked for.
