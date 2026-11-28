# R-CL803-2 — the time-in-force of a live KRAKEN order, with the venue's fees counted. STEP 1: each option broken alone on our stores (F206, session A7, 2026-11-20)

*The four steps, in order, one commit each. This commit is step 1 only: every candidate option broken on its
own, measured on our stores. No source is quoted here (step 2), no recommendation is made (step 3) and
nothing is pre-registered or simulated (step 4). Nothing is asked of Hussain by this commit, and the ruling
of 2026-11-11 stands as ruled.*

**Four-step: step 4 of 4**

## The question, and why it is open

Hussain ruled on 2026-11-11 (the dated note under ledger addendum 1065, "recommendation taken") that a live
sub-day order is a marketable IOC and nothing ever rests on the book. The break test behind it,
`research/R-CL521-tif.md`, states its own limit: *"Maker and taker fees are not modelled"* and *"Kraken's
lower maker fee would favour limits; it is stated, not modelled."* Ledger addendum 476 measured that fee
gap at 40 bps a side. The two records disagree on the Kraken case only (ledger addendum 1372, finding 1).
The question to be prepared is whether the Kraken case is re-tested with fees. Step 1 breaks each option
with the fees in.

## Measured (derived from data, 2026-11-20; `research/measure_cl803_2_tif_fees.py`)

**The store.** The same one the 2026-11-11 test read: `data/cache/minutes/BTC-USD_CC_1m.csv` in the live
tree, 7,200 one-minute closes over 6 UTC days. Closes only; the close is read as the mid.

**The method.** `scripts/mc_cl521_tif.py` is imported unchanged and owns the loader, the decisions (every
15-minute close, held 4 bars, a reversal world and a momentum world), the resting-fill rule and the
day-block bootstrap. The script adds two things. A fill that rested pays the maker fee and a fill that
crossed pays the taker fee. And one option the 2026-11-11 test did not carry: post at the touch for T
minutes, then cancel and cross. **With both fees at zero the script's rows equal the gate's own rows
exactly, on all twelve worlds; that is asserted before anything is printed.**

**The figures passed in.** Fees 80 taker and 40 maker bps, then 60 and 30: the first two rungs of the
registry's Kraken ladder (`adaptive_apex/execution/cost_registry.py`, measured 2026-09-26). Half-spread 0.5
bps, the gate's a priori figure, and 0.006 bps, half the BTC-USD spread addendum 476 measured (derived from
data). T of 1, 5 and 15 minutes, chosen a priori: the store's bar, the longest horizon addendum 476's
window supports, and the strategy's bar.

**Cost per decision, round trip, in bps: shortfall against the decision-instant mid plus both fees. A
missed entry costs its ideal return. Bottom rung, 80 and 40.** Each cell is the range of the point
estimate across the four worlds of that row (two half-spreads, back and front of the queue).

| Option | Reversal world | Momentum world | Legs that rested | Entries taken | Worst 1% outcome, momentum |
|---|---|---|---|---|---|
| IOC (as ruled) | 159.4 to 160.3 | 160.7 to 161.7 | 0% | 100% | −107.5 to −108.5 |
| Rest to the day end | 82.5 to 83.9 | 87.4 to 88.8 | 99% | 97.9 to 98.5% | −193 to −198 |
| Rest, entry cancelled at the exit decision | 76.3 to 77.6 | 82.4 to 83.3 | 99% | 89.7 to 91.8% | −219 to −227 |
| Post 1 minute, then take | 121.4 to 130.3 | 127.3 to 134.0 | 40 to 53% | 100% | −121.6 to −122.3 |
| Post 5 minutes, then take | 103.7 to 109.2 | 108.9 to 113.8 | 67 to 76% | 100% | −128.4 |
| Post 15 minutes, then take | 95.2 to 99.5 | 99.5 to 103.9 | 79 to 87% | 100% | −139.1 to −139.8 |

**Difference from IOC**, 95% interval by day blocks, seed 803: every resting option is cheaper than IOC in
every one of the eight worlds at each rung, and no interval contains zero. The narrowest gap is post 1
minute in the momentum world at the back of the queue, −27.6 bps [−31.9, −24.0]. The widest is the entry
cancelled at the exit decision in the reversal world, −84.0 bps [−86.9, −81.8]. At the second rung (60
and 30) the gaps are about three-quarters as large and keep their sign in every world printed.

**With the fees at zero** the script returns what the 2026-11-11 test found: every resting option is WORSE
than IOC, by 2.3 to 8.7 bps, in every world. The ruling's evidence is reproduced; the fee is what moves it.

## Each option, broken alone

**P1. IOC, as ruled.**
- Break: it pays the taker fee on both legs, about 160 bps a round trip at the bottom rung. On this store
  the largest execution penalty any resting option carries with the fees at zero is 8.7 bps a decision, so
  the fee is about 18 times the thing the 2026-11-11 test measured.
- What it keeps: the best 1% outcome in every world, no missed entry, nothing resting, no stale fill.

**P2. Rest to the day end.**
- Break 1, the tail. Its worst 1% in the momentum world is −193 to −198 bps against IOC's −108. The fee
  does not touch this.
- Break 2, staleness. 28% of its fills come more than a bar late (the 2026-11-11 record, unchanged by a
  fee).
- Break 3, it holds an exit resting for hours; a position that should be closed is open until a fill or
  the day end.
- Break 4, 1.5 to 2.1% of entries never fill.

**P3. Rest, the entry cancelled at the exit decision.**
- Break 1, it misses 8 to 10% of entries, and the 2026-11-11 record found those are the better trades.
- Break 2, the worst tail of all: −219 to −227 bps in the momentum world.
- Break 3, the exit still rests to the day end, so P2's break 3 holds.

**P4. Post at the touch for T minutes, then take.**
- Break 1, it is new. It was not among the three options broken on 2026-11-11, and it has been measured
  only here and on the one recorded window of 2026-10-01.
- Break 2, its saving depends on T through the share of legs that rest: 40 to 53% at 1 minute, 79 to 87%
  at 15. The minute closes hide every touch inside a minute, which understates resting fills at T = 1 and
  cannot be checked on this store.
- Break 3, the unfilled order crosses after the price has moved away. With the fees at zero this costs 3.1
  to 6.4 bps a decision more than IOC. It is paid on every decision, in exchange for the fee.
- Break 4, the tail is worse than IOC's by 14 to 32 bps at the 1% point in the momentum world, and close
  to it in the reversal world.
- Break 5, a cancel and a re-send per unfilled leg: the venue's rate counter charges a cancel by the
  order's age, and nothing here prices it.

## Breaks that hold for every resting option, P2 to P4

- **No latency.** A post-only order whose level is gone on arrival is accepted and then cancelled by the
  venue. On the recorded window of 2026-10-01 that is 4 to 6% of posts at a 0.5 second send delay and 16%
  at 2 seconds (`research/R-CL803-maker-live-probe.md`). Such a leg would then cross and pay the taker fee.
  At 16% of legs that is 6.4 bps a leg at the bottom rung (derived, 0.16 × 40), which narrows every gap
  above and reverses none.
- **Queue position is not known.** The back and front variants bracket it, as on 2026-11-11.
- **One store, six days, six day-blocks.** The intervals are crude. A single period.
- **The decisions are a toy.** Every 15-minute close, sign by the last return. No held strategy is replayed.
- **No real order has ever rested.** Every figure is a replay (grade D). The maker flag, the fee on a real
  fill and the venue's answers at expiry and cancel are unmeasured: that is CL-803's own open half.
- **The fee rung is the account's, and it moves.** The saving is 40 bps a side at the bottom rung and 30
  at the next; the registry holds the ladder, and which rung the account stands on is its 30-day volume.

## What step 1 leaves for the later steps

- Step 2 owes every source in full text: the venue's fee and post-only pages, and the literature on
  resting against crossing. The earlier notes read most of their literature at abstract depth.
- Step 3 owes the recommendation and its reason, before any pre-registration.
- Step 4, if a re-test is what is put forward, pre-registers it before any gate code exists. The worlds it
  owes that this step lacks: a latency arm, a world in which the unfilled orders run away further than the
  fee gap, and a held strategy's own decisions in place of the toy.

---

# STEP 2 — every source in full text, graded (added 2026-11-20, its own commit)

*Read on 2026-11-20 by a research leg briefed for full text only. No recommendation is made here: that is
step 3. Limits that apply to every row: each quote was relayed by a fetch tool in pieces of about 115
characters and rejoined, so it must be re-read at its URL before it is pinned; PDFs were read through a
public text proxy; four published papers were reachable only as working-paper DRAFTS and are labelled so;
replication was verified for no paper, so each grade A means peer-reviewed, replication unchecked.*

## A finding that contradicts step 1

Step 1 says *"which rung the account stands on is its 30-day volume"*. **That is wrong since 2026-07-09.**
Kraken's support article "Cross-platform fee tier changes", full text: *"On July 9, 2026, we changed how
your fee tier is determined on Kraken."* and *"Your tier reflects the most favorable of the three
measures."* The three are spot 30-day volume, futures 30-day volume, and assets on platform, which is
*"assessed point-in-time — it reflects your current balance, not a 30-day rolling average."* So a rung can
be reached by a balance, with no trading. The third rung is 0.22% maker and 0.38% taker, a gap of 16 bps a
side, and step 1 measured only the first two rungs. Both go back to step 1 in their own commit.

## Sources used: the fee side

| Grade | Source (all FULL TEXT; Kraken sells trading) | What it says | Scope, and what it does not say |
|---|---|---|---|
| B | Kraken Pro fees page, spot table. kraken.com/pro/fees | 17 tiers. $0+: maker 0.40%, taker 0.80%. $2.5K+: 0.30 / 0.60. $10K+: 0.22 / 0.38. $25K+: 0.20 / 0.35. $50K+: 0.15 / 0.30. The maker fee reaches 0.00% at $10M+ | The maker fee is a LOWER POSITIVE FEE, never a rebate. The gap is 40, 30, 16, 15 and 15 bps a side on the first five rungs (derived from the table) |
| B | Same page, second table | "Symmetric maker and taker fees for FX, stablecoin-base and pegged-token pairs": 0.20% / 0.20% at $0+ | No maker-taker gap on those pairs. Which pairs they are was not listed in what was read |
| B | Kraken support, "What are maker and taker fees?" | "A trade order gets the maker fee if the trade order is not matched immediately with an opposing order already on the order book." "Limit orders can also execute immediately, thus, incurring a taker fee." | Nothing on IOC, nothing on a partly filled order |
| B | Kraken Exchange Trading Rules, as numbered by the reader | "A client can ensure that a maker fee is applied by placing limit orders as post-only." "Clients have the ability to cancel any order that is placed and not yet filled without incurring fees." "if the limit price is amended the order is placed at the back of the new price queue." | The rules name IOC and do not say which fee it pays. "Without incurring fees" is about money; the rate counter is a separate charge |
| B | Kraken REST Get Trades History | field `maker`: "`true` if trade was executed with user as the maker, `false` if taker" | The maker flag is on each TRADE, not on the order |
| B | Gemini ActiveTrader fee schedule (Gemini sells trading). Comparison only | $0: maker 0.60%, taker 1.20% | One other venue. Its bottom gap is 60 bps, also a lower positive maker fee. Coinbase's, Binance's and Bitstamp's own pages could not be read |
| E | Can an IOC limit ever earn the maker fee, and what does a partly filled resting order pay | no Kraken page read states either | The per-trade maker flag suggests a mixed order is charged per fill. That is an inference |

## Sources used: the literature

| Grade | Source | What it says | Scope, and what it does not say |
|---|---|---|---|
| A | Colliard & Foucault, "Trading Fees and Efficiency in Limit Order Markets" (RFS 2012). DRAFT of September 2011 read in full. Theory | "...the breakdown of trading platforms' total trading fee between makers and takers is irrelevant... any change in the make/take fee breakdown is neutralized by changes in bid and ask quotes set by makers." | A market-level result with no informed traders. It says a fee gap is priced into the QUOTES. It does not say what one small account at a fixed gap earns |
| A | Malinova & Park, "Subsidizing Liquidity" (JF 2015). DRAFT of April 2011 read in full. Empirical | After Toronto introduced a maker rebate in 2005: "...the time weighted quoted spread declines by 12.09 basis points..." and "...the liquidity providers share some portion of the rebate by lowering their revenue and also that adverse selection declines." | Equities, a true rebate, professional makers. Evidence that quotes absorb part of a fee gap |
| A | Brolley & Malinova, maker-taker fees and informed trading. Preliminary DRAFT of October 2012 read in full. Theory | "In our benchmark setting, the maker-taker fees are passed through to all traders, and only the net fee (the amount that the exchange receives) has an economic impact..." | A model. The benchmark is our case: we face the venue's fees directly |
| B | R. Battalio, written testimony to the US Senate, June 2014 (sworn testimony restating his own paper; the journal article could not be opened). **Argues the maker advantage is offset.** | "...limit orders sent to venues with high take fees will have lower fill rates and suffer greater adverse selection costs – they are more likely to trade when the price moves against them and less likely to trade when prices move in their favor." And: "investors whose orders go unfilled cannot be made whole through lower commissions, because their orders do not trade." | US equities, 2012. The mechanism is takers routing to the cheaper of SEVERAL venues showing one price. It compares a limit order on one venue with a limit order on another, not resting with crossing. No numbers in the testimony |
| A | Anand, Samadi, Sokobin & Venkataraman, "Retail Limit Orders" (reported as Review of Finance 2026; that record was not opened). DRAFT of December 2024 read in full. **Argues patient limit orders win for small traders.** | "The IS for limit orders is approximately nine basis points lower than the marketable orders IS, which averages 1.1 basis points." "limit orders have lower averages, with a fill rate of 65%." Unfilled shares are charged: "The IS approach assumes that the trader is committed to filling the entire submitted quantity..." | US equities, May 2020, 19 retail brokers, median order 25 shares. No exchange fee is in the cost. For orders at or inside the quote the advantage is under 1 bp (the reader's paraphrase) |
| A | Peterson & Sirri 2002, JFQA, read in full | "the average relative effective spread for market orders is 0.240%; for marketable limit orders it is 0.260%." | NYSE, 1997. Market against marketable limit, the nearest thing to market against IOC |
| B | Cont & Kukanov, "Optimal order placement in limit order markets", arXiv 1210.1625v4 (preprint), read in full. Model | "At time T if the total executed quantity is less than S the trader also submits a market order to execute the remaining amount." "The optimal limit order size decreases with λu as it becomes more expensive not to fulfill the target, and increases with f as market orders become more expensive." "When it is costly to catch up on the unfilled portion of the order, we find that the optimal allocation shifts from limit to market orders." | This IS the post-then-take structure, with the fee in it. Its fill input is a queue-outflow distribution we have not measured. The formula was transcribed from rendered mathematics and is not relied on symbol by symbol |
| B | Guéant, Lehalle & Fernandez-Tapia, arXiv 1106.3279v6 (preprint), read in full | "...since the broker does not know when his orders are going to be executed – if at all –, a new risk is borne: (non-)execution risk." | No fee anywhere in the model. Its backtest assumes a full fill whenever a trade prints at the quote |
| B | Fabre & Ragel, arXiv 2307.04863v2 (preprint; one author's firm not characterised), read in full | "...the fee policy that sets a significant difference between the maker fee and the taker fee." | Coinbase spot BTC-USD and ETH-USD, one month of 2022: the one crypto SPOT source. Fill probabilities from a model, not from real orders |
| B | Albers, Cucuringu, Howison & Shestopaloff, arXiv 2502.18625 (preprint), read in full | "...maker orders are either likely to fill but with a negative short-term return (loss-making) or unlikely to fill and having a positive return (failing to realize a profit)." "the average markout return is −0.296 bp for front-of-queue fills and −1.157 bp for back-of-queue fills." | Binance BTC PERPETUAL, real minimum-size orders, one week of 2024, a fee gap of 2 bps. The only real-order crypto measurement found, and it is not spot. Latency ignored by its own footnote |
| B | Hasbrouck & Saar, the Island ECN working paper, DRAFT of September 2001 read in full | "The cumulative execution probability rises fairly slowly, reaching approximately 70% at two hours." | All limit orders at all price levels, Nasdaq 1999, no fees |
| E | Whether the adverse selection of a touch fill on Kraken BTC-USD spot comes anywhere near the fee gap | no source read measures maker against taker cost on a crypto spot venue with real orders | The only real-order figures are under 2 bp, on a perpetual |

## NOT USED (not read in full text; nothing above relies on them)

Battalio, Corwin & Jennings 2016, JF (the article itself; only the testimony above was read). Harris &
Hasbrouck 1996, JFQA (paywalled; reached only second-hand through Peterson & Sirri). Foucault, Kadan &
Kandel 2005, RFS. Handa & Schwartz 1996 (a scan with no text). The published versions of Colliard-Foucault,
Malinova-Park and Anand et al. Foucault, Kadan & Kandel's 2013 make/take draft (read, and not on point: no
trader in it chooses between resting and crossing). Coinbase's, Binance's and Bitstamp's fee pages. Perold
1988; Lo, MacKinlay & Zhang; Cartea & Jaimungal; Makarov & Schoar: not attempted.

**What this does to `research/R-CL521-tif.md`.** That note grades Harris & Hasbrouck 1996 and Foucault,
Kadan & Kandel 2005 as A. Neither could be read in full text here, and nothing read confirms the sentence
it draws from the second. This note rests on neither. That is a statement about this note's sources, not a
correction of the 2026-11-11 ruling, whose evidence was its measurement.

## What step 2 changes in step 1

1. **The rung is not set by spot volume alone** (above). Step 1's sentence is struck by this section, and
   the third rung, 38 and 22, is owed its measurement.
2. **The literature's main objection is not in step 1's worlds.** Three sources say a fee gap is absorbed
   into quoted prices. If Kraken's BTC-USD touch is set by accounts on high rungs, whose gap is 10 bps or
   less, then a bottom-rung account keeps most of its 40 bps: that would favour resting. If it is not, the
   spread itself already carries the gap. Our stores hold one number on this: addendum 476 measured the
   BTC-USD spread at 0.0119 bps, far below any rung's gap.
3. **The cross-venue offset (Battalio) needs a second venue showing the same price.** Nothing on our
   stores measures whether takers route around Kraken's taker fee.
4. **The one real-order measurement of adverse selection is under 2 bp**, on a perpetual. Step 1's own
   zero-fee penalties are 2.3 to 8.7 bps a decision, from a replay. Neither is a Kraken spot measurement.
5. **Cont & Kukanov's result runs in step 1's direction and names its limit:** resting gains as the taker
   fee rises, and loses as the cost of catching up an unfilled order rises. Step 4's run-away world is that
   limit.

---

# RETURN TO STEP 1 — the rungs step 2 added, measured (added 2026-11-20, its own commit)

*Step 2 found that the fee rung is not set by spot volume alone and that the third rung was unmeasured. The
same script, the same store and seed, with two rungs added from Kraken's own spot table as read in full
text on 2026-11-20: the third (38 taker, 22 maker; gap 16 bps a side) and the fifth (30 and 15; gap 15).
Derived from data. No recommendation.*

Cost per decision, round trip, in bps; each cell is the range of the point estimate across all eight
worlds. The last column is the least favourable 95% upper bound of the difference from IOC in any world.

| Option | Third rung, 38 and 22 | Least favourable upper bound vs IOC | Fifth rung, 30 and 15 | Least favourable upper bound vs IOC |
|---|---|---|---|---|
| IOC (as ruled) | 75.4 to 77.7 | | 59.4 to 61.7 | |
| Rest to the day end | 46.6 to 52.9 | −15.5 | 32.8 to 39.1 | −13.1 |
| Rest, entry cancelled at the exit decision | 43.2 to 49.8 | −19.1 | 30.4 to 37.0 | −15.6 |
| Post 1 minute, then take | 62.7 to 69.0 | −6.5 | 47.7 to 53.8 | −5.7 |
| Post 5 minutes, then take | 56.4 to 61.8 | −13.2 | 41.9 to 47.2 | −11.9 |
| Post 15 minutes, then take | 52.8 to 57.9 | −17.7 | 38.6 to 43.4 | −16.1 |

What it shows: at a gap of 15 to 16 bps a side every resting option is still cheaper than IOC in every
world, and no interval contains zero. The margin is far thinner than at the bottom rung: post 1 minute
then take is ahead by 7.8 to 13.7 bps a decision, and its least favourable bound is 5.7 bps.

Break that this adds to every resting option, P2 to P4: **the saving is the rung's, and the rung can change
without a trade.** Since 2026-07-09 a balance alone can move the account to the third rung, where the
latency cost step 1 derived (16% of legs bounced and taken instead) is 2.6 bps a leg at this gap (derived,
0.16 × 16) and takes a visible share of the thinnest margin. Which rung this account stands on today is
not on our stores: the registry holds the ladder, and the last measured fee is its 2026-09-26 reading.

Step 1's sentence *"which rung the account stands on is its 30-day volume"* is wrong and is corrected by
step 2 above; it is left in place, as this note is corrected by addition.

---

# STEP 3 — the refined set and the recommendation (added 2026-11-20, its own commit)

*From steps 1 and 2 and the return to step 1. Stated before any pre-registration, as the four steps
require. The ruling of 2026-11-11 is Hussain's and stays in force until he rules otherwise; nothing here
changes what a live order does.*

## What the breaks removed

- **P2 (rest to the day end) and P3 (rest, the entry cancelled at the exit decision) are not put forward.**
  The fee makes both the cheapest on average, and it does not touch the grounds they were refused on:
  the worst 1% outcome of −193 to −227 bps in the momentum world against IOC's −108, an exit that rests for
  hours, 28% of fills more than a bar late, and 1.5 to 10% of entries missed. A fee does not repair a tail.
- **P1 (IOC, as ruled) is not shown wrong.** It is shown expensive on one venue: about 160 bps a round
  trip at the bottom rung against 2.3 to 8.7 bps of execution penalty for resting. It keeps the best tail
  and no missed entry in every world.
- **P4 (post at the touch for T minutes, then take) survives its breaks better than P2 and P3.** It always
  trades, its worst 1% is within 14 to 32 bps of IOC's, nothing rests past T, and it is cheaper than IOC in
  every world at all four rungs measured. Its margin is thin at the third rung and above (5.7 bps at the
  least favourable bound for T = 1), and it has never been simulated with latency or traded.

## The recommendation

**Put to Hussain: that the Kraken case of the 2026-11-11 ruling may be reopened, by a stated route, and
that IOC stays the rule until that route is walked.** The ruling's own reopening route names EURUSD and a
paper account only. The route proposed for Kraken has two legs, and both must come back before any change
is asked for:

1. **A pre-registered gate with the fees in**, on P1 against P4 at T of 1, 5 and 15 minutes, carrying the
   worlds step 1 lacks: a latency arm in which a post whose level is gone on arrival pays the taker fee; a
   world in which unfilled orders run away further than the fee gap; a held strategy's own decisions in
   place of the toy; and every rung of the venue's table up to the fifth.
2. **The venue's own answers from R-CL803-1's probe**: that a post-only order on this account fills as
   maker and is charged the maker fee, and what a timeout and a cancel return.

**Why this and not a change now.** Three reasons, each from the steps. The measurement is one store of six
days with toy decisions and no latency (step 1). Three full-text sources say a fee gap is absorbed into
quoted prices, and the one real-order crypto measurement of a touch fill's adverse selection is on a
perpetual with a 2 bp gap, so nothing read tells us what a bottom-rung account keeps on Kraken spot (step
2). And the saving is the rung's: at the third rung, which a balance alone can now reach, the margin of
the candidate is a few bps (the return to step 1).

**Why not leave it.** The fee the 2026-11-11 test left out is, at the bottom rung, about 18 times the
largest penalty that test measured. A ruling whose evidence excludes the largest term on one venue is
worth one pre-registered re-test on that venue.

**The candidate's parameter, with its basis.** T = 5 minutes is the primary candidate, chosen a priori as
the longest horizon addendum 476's recorded window supports; 1 and 15 minutes are tested beside it and
none is preferred until the gate has run. No figure enters a decision path by this step.

**What would change the recommendation.** If the probe finds a post-only fill is not charged the maker fee
on this account, the question closes with IOC standing. If the account's rung is found to be the third or
higher, the gate is still run, on that rung, and its margin decides.

## What step 4 owes

The pre-registration of that gate, committed before any gate code exists: its worlds, its plants (a world
where resting must lose, a world where it must win, and the zero-fee world that must reproduce the
2026-11-11 result), its criteria and their directions, its seeds, and the count of trials. Then the gate
script alone, then its results, each its own commit.

---

*Re-headed sections, added 2026-11-20 at amos-assistant's word (cure (a)). The steps above are headed at level 1, which `adaptive_apex/governance/ask_readiness.py` does not read (CL-938, CL-923). Each section below is its own commit, in the order the steps were first committed, and carries the level-1 text it names forward UNCHANGED. Nothing new enters a step here without a fresh break.*

## 100. Step 1 (re-headed): each option broken alone on our stores

Carries forward, unchanged, the title line and everything under it to the next level-1 heading (line 1, "STEP 1: each option broken alone on our stores"), first committed at 477e3973. No content is added or changed by this heading.

## 101. Step 2 (re-headed): every source in full text, graded

Carries forward, unchanged, the level-1 section "# STEP 2 — every source in full text, graded", first committed at a9a22416. No content is added or changed by this heading.

## 102. Step 1 (re-headed, the return after step 2)

Carries forward, unchanged, the level-1 section "# RETURN TO STEP 1 — the rungs step 2 added, measured", first committed at 3555fe5f. No content is added or changed by this heading.

## 103. Step 3 (re-headed): the refined set and the recommendation

Carries forward, unchanged, the level-1 section "# STEP 3 — the refined set and the recommendation", first committed at 09e79225. No content is added or changed by this heading.

## 104. Step 3, amended by a measurement made while writing step 4: the held-strategy world does not exist

*Added 2026-11-20 by session A7, its own commit, before the pre-registration. Step 3 owed the gate "a
held strategy's own decisions in place of the toy". Measured on the live held book
(`data/tester/t2_status.json`, read-only, as of today):*
- 49 status rows;
- exactly ONE is a Kraken or crypto strategy, `HOLD-BTC-USD.CC-1d`, state `HOLDING_AT_T1`, a daily hold;
- no held strategy trades BTC, or anything on Kraken, at a sub-day bar.

A daily hold enters once and holds, so its decisions say nothing about a 15-minute order's time in force.

**What changes.** The world cannot be carried, and the gate keeps the 2026-11-11 toy rules (reversal and
momentum, 15-minute bars, H = 4), exactly as `scripts/mc_cl521_tif.py` defines them. This is a stated
LIMIT of the gate, not a substitute.

**What does not change.**
- The recommendation: reopen the Kraken case by the two-leg route; IOC stays the rule until both legs
  return.
- What the route can conclude is narrower. It can show whether post-then-take beats IOC on the toy
  decisions with fees and latency. It cannot show it for a strategy we hold, because we hold none that
  this applies to.
- A change of rule for a strategy that does not yet exist should wait for one. That condition goes into
  the ask itself.

No option is added and no break is changed, so this does not send the note back to step 1.

## 105. Step 4 — pre-registration of the fee-counted time-in-force gate (R-CL803-2, leg 1 of the route)

*Committed 2026-11-20 by session A7 before any gate code exists; the gate script gets its own commit,
then the results. It measures; nothing is built on time in force, and the 2026-11-11 ruling (IOC) stands
whatever it reads.*

### The gate

The gate is `scripts/mc_cl803_2_tif_fees.py`.
- It imports `scripts/mc_cl521_tif.py` UNCHANGED, for the loader, the decisions, the resting-fill rule
  and the day-block bootstrap.
- It carries the step-1 fee and post-then-take arithmetic of `research/measure_cl803_2_tif_fees.py`,
  moved into the gate unchanged in meaning.
- It writes only through `gate_report` and carries an `R24` literal.

### Arms (the counted trials)

- The baseline is IOC.
- The candidates are post-then-take with T = 1, 5 and 15 minutes: rest at the touch for T, then cancel
  and cross.
- Three candidates are counted. No other T, and no other option, is scored. DAY and DAY-cancelled are
  not re-run: step 3 put them aside on their tails.

### Fee rungs (taker, maker, bps per side), each with its basis

- (80, 40) and (60, 30): `adaptive_apex/execution/cost_registry.py`, Kraken's first two rungs.
- (38, 22) and (30, 15): Kraken's own spot table, read in full text in step 2.
- (0, 0): the plant that must reproduce the 2026-11-11 gate.
- **The fourth rung is NOT run.** Its figures were not read in step 2. Step 3 asked for every rung up to
  the fifth, so this is stated as a gap, not filled by guessing.

### Worlds

- **R1.** The 2026-10-26 to 2026-10-31 week of BTC-USD 1-minute closes that `scripts/mc_cl521_tif.py`
  reads.
- **R2.** The 2026-10-01 window step 1 used. Each window is read as it stands at the run, and its days
  are printed.
- **S-twin, S-mom, S-rev.** `mc_cl521_tif`'s synthetic random-walk, momentum and mean-reverting worlds,
  60 days each, unchanged.
- **S-run, the runaway (new).** The momentum world with a drift per minute of 2 × (taker − maker) / T in
  the signal's direction. That drift is chosen so that an unfilled post's move away exceeds the fee it
  saved: resting MUST lose here.
- **Latency arm (new), on every world.** A post sent at a minute close is "gone on arrival" with
  probability q when the next minute's mid has traded through its level. A gone post crosses at that
  minute's touch and pays the taker fee.
  - q is 0, 0.5 or 1, chosen a priori as a bracket. Our minute closes cannot resolve the 2 s
    publication lag addendum 476 measured, so q brackets it rather than estimating it.
- **The decisions** are `mc_cl521_tif`'s reversal and momentum rules, 15-minute bars, H = 4. The
  held-strategy world is unavailable (section 104).

### Criteria and their directions (fixed now)

- **C1.** Shortfall per decision, in bps, after fees, as `mc_cl521_tif` defines it, with every fill
  charged its fee: a rested fill pays maker, a crossed one pays taker.
  - A candidate BEATS IOC on a world, rule, rung and q when the CI of the mean difference
    (candidate − IOC) lies BELOW 0.
  - CIs are from a day-block bootstrap with 2,000 resamples, at 1 − 0.05/3 (Bonferroni over the three
    T values). The basis is chosen a priori: three candidates are compared.
- **C4.** The 1st percentile of round-trip returns. A candidate's tail is NOT WORSE when the CI of
  (candidate − IOC) at the 1st percentile has its lower bound above −S, where S is that cell's mean C1
  saving.
  - The materiality is derived: a tail loss is accepted only up to the mean gain it buys.
- **HOLDS.** A candidate HOLDS in a cell when it BEATS on C1 and is NOT WORSE on C4.
- **Leg 1 PASSES for a T** when T HOLDS on R1 and R2, under both rules, at rung (80, 40) and at
  q = 0.5, and all four plants pass. The other rungs and q values are reported and do not decide.
  - Basis: rung 1 is the account's registered rung today, and q = 0.5 is the bracket's middle.
- **No T is preferred** before the results. If more than one passes, the ask names all of them, with
  their margins.

### Plants (the gate's own invariants; any failing makes the run RED and void)

- **G1. Zero-fee reproduction.** At (0, 0) with q = 0, IOC's rows equal `mc_cl521_tif.simulate`'s rows
  exactly, on every world.
- **G2. Must win.** On S-rev at rung (80, 40) with q = 0, T = 5 BEATS IOC. If not, the gate is biased
  against resting.
- **G3. Must lose.** On S-run at rung (80, 40), every T reads WORSE than IOC: the CI of
  (candidate − IOC) lies above 0.
- **G4. Fee omission is caught (red twin).** A twin that charges every candidate fill the maker fee,
  forgetting the taker leg, must read better than the honest candidate on S-run, with a CI excluding 0.
  If it does not, the gate cannot see the fee it exists to count.

### Seeds and counts

- Seeds 803, 1065 (the 2026-11-11 gate's) and 80302 (fresh, drawn now).
- Bootstrap 2,000 resamples per cell.
- Cells: 3 T × 5 fee sets × 3 q × 2 rules over 2 real and 4 synthetic worlds. Every cell is reported;
  only the cells named under PASSES decide.

### What the gate does not show

- Whether Kraken charges this account's post-only fill as maker. That is leg 2, R-CL803-1's probe.
- Any strategy we hold (section 104).
- The fourth fee rung.
- Queue position beyond `mc_cl521_tif`'s back-of-queue rule.

**Agreement:** (added 2026-11-20 with no change to the pre-registration above; the results will add their own) our store and the step-2 sources agree that, at the bottom fee rung, resting is cheaper than IOC on average. They disagree on what a bottom-rung account keeps after adverse selection, which no source measured on Kraken spot, and the held book has no sub-day strategy to measure it on (section 104).

## 106. Step 4 — results of the fee-counted time-in-force gate (R-CL803-2, leg 1)

*Added 2026-11-20 by session A7, in the same commit as the record `artifacts/mc_cl803_2_tif_fees/run1_seeds_803_1065_80302.json`. The gate is `scripts/mc_cl803_2_tif_fees.py`, committed alone at 483c372b after the pre-registration d8f39c18, and run once as committed on seeds 803, 1065 and 80302. It measures only: the 2026-11-11 ruling (IOC) stands whatever it reads, and nothing is built on time in force.*

**Simulation leg:** scripts/mc_cl803_2_tif_fees.py

### The verdict, as pre-registered: leg 1 FAILS for every T

The cause is a defect in the pre-registration itself, found while building the gate and stated in the gate's commit (483c372b) before any scored run:
- **R2**, the 2026-10-01 window, holds 12 minutes (720.98 s).
- A decision needs 75 minutes: a 15-minute look-back and H = 4 bars of 15 minutes.
- So **R2 has 0 decisions under both rules**. The pre-registered rule requires HOLDS on R1 **and** R2, so no T can pass, whatever the data show.

This is reported, not repaired. The criterion was not changed. Whether to amend it (drop R2, or replace it with a window long enough to hold decisions) is a §46.3-shaped question for the ask; it is not for this note to settle.

### The plants: all four pass on every seed

- **G1:** IOC's rows equal `mc_cl521_tif.simulate`'s exactly at (0,0), q = 0, on every world.
- **G2:** on S-rev at (80,40), q = 0, T = 5 BEATS IOC.
- **G3:** on S-run at (80,40), every T reads WORSE than IOC.
- **G4:** the fee-omission twin reads better than the honest candidate, by −40.0 bps at T = 1, −40.0 at T = 5 and −36.4 at T = 15 (seed 803), with CIs excluding 0.

The gate can therefore see the fee it counts, and is not biased against resting.

### The R1-only reading (printed by the gate; it DOES NOT DECIDE)

R1 is the BTC-USD minute week of 2026-10-26 to 2026-10-31 (7,200 minutes), with 474 decisions per rule over 5 decision days. The cells are at rung (80,40), q = 0.5, seed 803. The figure is candidate minus IOC, in bps after fees, with its CI at 1 − 0.05/3.

| T | Reversal C1 | Momentum C1 | C4 (net, 1% tail) | HOLDS (both rules, every seed) |
|---|---|---|---|---|
| 1 | −14.1 [−17.3, −11.3] | −12.0 [−14.3, −9.8] | momentum NOT within the saving, on every seed | no |
| 5 | −36.9 [−41.6, −30.6] | −33.4 [−36.4, −28.9] | within the saving | yes, on 803, 1065 and 80302 |
| 15 | −46.3 [−50.5, −40.6] | −43.6 [−45.9, −41.9] | within the saving | yes, on 803, 1065 and 80302 |

### What the reading rests on, and its breaks

- **Most of the saving is the fee spread.** At (80,40) every leg that rests saves 40 bps.
  - At q = 0.5, about half the legs rest at T = 5 and about 60% at T = 15.
  - At the top rung read, (30,15) with q = 1, the saving narrows to −5.6 to −10.5 bps at T = 5 and 15, and T = 1 TIES.
  - The figure is therefore the fee ladder's, much more than any timing skill.
- **Small N per cell.** R1 is 5 decision days, so the day-block bootstrap resamples 5 blocks. Its CIs are narrow because the blocks are few, not because the estimate is sure. This is the break item "small N per cell", and it is not fixed by this run.
- **Minute closes hide the touch inside a minute.** The resting-fill and latency rules can only see whether the next minute's mid crossed a level. Adverse selection inside a minute is not measured, and the synthetic worlds cannot supply it (they BEAT in every rule, S-mom included).
- **The maker fee itself is unverified.** Whether Kraken charges this account's post-only fill as maker is leg 2, R-CL803-1's probe, and has not been run.
- **Not run:** the fourth fee rung, and any strategy we hold (section 104).

### Development runs before the gate's commit (named, none scored)

All three were on seed 7, which is not pre-registered:

1. S-run overflowed `exp` at T = 1, where the drift is 80 bps a minute for 60 days. Fixed by one constant rescale of the path, which leaves every ratio unchanged.
2. The G4 twin was compared with IOC's shortfall, not with the honest candidate's. Fixed: same fills, only the fee differs.
3. G1-G4 all pass.

The scored run is the first and only run of the committed gate.

**Agreement:** (results, 2026-11-20) the simulation leg and step 1's arithmetic agree that, on our one real week, a post held 5 or 15 minutes then crossed costs less than IOC after fees. They also agree that the gap is mostly the maker-taker spread, and that it shrinks to single bps at the higher rungs. They disagree with the pre-registration's own decision rule, which cannot be met, because the 2026-10-01 window it names is too short to hold one decision. None of the legs measures adverse selection inside a minute, or whether this account is charged maker; the second is the probe's job (R-CL803-1).
