# R-CL521-tif — break-testing the time-in-force of a live sub-day order

CL-521, R-CL521-3 (iv). Asked by Hussain through amos-assistant on 2026-11-11:
*"break test all 3 as i think option 2 holds"*.

Session A6 (F153), worktree wt-A6, 2026-11-11. This note measures. It builds
nothing and rules nothing.

Gate: `scripts/mc_cl521_tif.py`, pre-registered in its docstring. Record:
`artifacts/mc_cl521_tif/run2_2026-11-11.json`. Trial 1's record is kept beside
it as `trial1_RED_2026-11-11.json`.

## 1. What was pre-registered

**Data.** Our own 1-minute close stores for BTC-USD.CC, EURUSD.FOREX and SPY.US,
for one week (2026-10-26 to 2026-10-31). The stores hold closes only. The
minute close is read as the mid, and the 15m bars are built from the same
minutes.

**Decisions.** Every 15m bar close opens a position, held for 4 bars.
- The reversal world takes the side against the last 15m return.
- The momentum world takes the side with it.

**Delay.** The twin's delay: BTC 2 s, EURUSD and SPY 60 s. Every option sends
on the next minute.

**Half-spread h, per side.**
- EURUSD: 1.40 bps, from the cost registry.
- SPY: 7.11 bps, from the registry. This is a one-sided UPPER bound. SPY is
  also run at 0.20 bps, chosen a priori, because an upper bound flatters a
  resting limit.
- BTC: 0.5 bps, chosen a priori. The registry carries BTC at 0.0.

Venue commissions are excluded. Kraken's lower maker fee would favour limits;
it is stated, not modelled.

**The options.**
1. **IOC.** Fills at once at mid ± h. It never rests.
2. **DAY limit at the touch.** It rests until the session close: SPY 16:00
   New York, EURUSD 17:00 New York, BTC the UTC day end (GTD). An unfilled
   entry is a miss. An unfilled exit goes out by IOC at the close, and that is
   charged.
   - **Queue, primary:** back of the queue. The order fills only when the
     opposite touch reaches the limit.
   - **Queue, sensitivity "touch":** front of the queue. The order fills on any
     later move to its side. This variant favours limits.
   - Literally read, an entry is NOT cancelled at the strategy's own exit
     decision.
   - **Variant 2c** cancels it there.
3. **GTC.** The same limit, never cancelled. On SPY it fills in regular hours
   only. A fill after a gap fills at the better of the limit and the gap price.

**Criteria.** Each is tested by a block bootstrap by day, at 95%.
- **C1:** shortfall per decision against the ideal, with a miss costing its
  ideal. "Beats" requires the CI of the difference to exclude 0. A tie goes to
  IOC.
- **C2:** adverse selection.
- **C3:** staleness.
- **C4:** the 1% tail.

Option 2 **holds** where C1 beats or ties IOC AND its C4 is not worse than
IOC's with a CI that excludes 0.

## 2. The gate's own invariants

**GREEN on seeds 521, 1065 and 20261111** (fresh), trial 2.
- **G1, the twin.** On a random walk, IOC's shortfall CI contains its expected
  2h.
- **G2, plant P3.** In a momentum world, the limit is worse than IOC (about
  +34 bps).
- **G3, plant P4.** In a mean-reverting world, the limit BEATS IOC (about −1.9
  bps, CI below 0). This is Harris and Hasbrouck's case. So the simulation is
  NOT biased against limits: it lets a limit win where the market rewards
  resting.
- **G4, plant P1.** A miss-dropping evaluator reads differently from the
  honest one, and the missed trades carry above-average ideal returns.
- **G5, plant P2.** In a weekend-gap world, GTC fills after a close on about
  18% of fills and DAY on exactly 0%. GTC's tail is worse than IOC's.

**Amendment 1.** Trial 1 was RED on G4 alone. G4 had assumed a direction: that
the miss-dropping reading would be LOWER. It read HIGHER, because the filled
trades' DAY exits rested until the close and were forced out into the trend.
G4 now checks the fault's two effects in either direction. No criterion that
compares options changed. **Two trials are counted.**

## 3. Results on our own data

C1 diff is option minus IOC, in bps, as a 95% CI. A CI below 0 means the option
is better than IOC.

| Symbol, world | IOC C1 | DAY C1 diff | DAY verdict | DAY C4 diff vs IOC | Option 2 holds? |
|---|---|---|---|---|---|
| BTC, reversal (back of queue) | 0.34 | [+1.9, +6.8] | WORSE | [−79, +1] | no |
| BTC, momentum (back) | 1.66 | [+1.6, +16.6] | WORSE | [−313, −2] | no |
| BTC, either world (front) | | about +1 to +16 | WORSE | | no |
| EURUSD, reversal (back) | 2.80 | [+0.2, +5.4] | WORSE | [−29, −5] | no |
| EURUSD, momentum (back) | 2.80 | [−0.6, +4.1] | TIE | [−27, −10] | no (tail) |
| EURUSD, either world (front) | 2.80 | about [−4.9, −3.2] | BEATS | [−19, +5] | **yes** |
| SPY, h = 7.11 upper bound, reversal (back) | 13.7 | [−13.8, −5.7] | BEATS | [+4, +27] | **yes** |
| SPY, h = 7.11, momentum (back) | 14.7 | [−12.5, +0.9] | TIE | [−10, +17] | **yes** (a tie goes to IOC) |
| SPY, h = 0.20 a priori, reversal | −0.08 | [+0.9, +2.1] | WORSE | [0, +6] | no |
| SPY, h = 0.20, momentum | 0.88 | [−0.4, +7.7] | TIE | [−20, +5] | ties, so IOC by rule |

**C2, adverse selection.** It is negative everywhere for the limits: their
fills are selected on the worse trades.
- DAY: −0.4 to −9 bps.
- 2c: down to −15 bps.

**C3, staleness, back of the queue.**
- **DAY:** 28–34% of fills are more than one bar late on BTC, and 81–89% on
  EURUSD and SPY. None cross a close, by construction.
- **GTC:** 29% of fills cross a close on EURUSD and 40–51% on SPY.

**C4, the 1% tail.**
- **GTC on SPY:** −130 to −177 bps against IOC's −47 to −63, with a CI that
  excludes 0.
- **DAY on BTC momentum:** about −200 against −109.

## 4. What breaks each option, in plain terms

**IOC.**
- It never breaks on staleness or on the tail. It has the best or a tied tail
  in every world.
- It pays the spread every time, so it loses where the spread is wide and the
  market mean-reverts. That loss is real only where the true spread is wide,
  and SPY's registered 7.11 bps is an upper bound, not a measurement.

**DAY limit (option 2).** It is broken by its exits, and by missing the moves
that matter.
- An exit that does not fill rests for hours. On the next bar it is already
  stale, and at the close it is dumped by IOC into whatever happened meanwhile.
- In a trending market it misses the winners and fills the losers.
- **It holds on EURUSD only if our orders sit at the FRONT of the queue.** That
  is an optimistic assumption the minute data cannot check.
- **On SPY it holds only at the registry's upper-bound spread.** At a realistic
  spread it is worse than IOC or tied.
- **On BTC it fails in every view.**

**GTC (option 3).** It is broken by the tail.
- It is filled overnight or across the FX close, at gap prices on SPY.
- That gives the worst 1% outcomes by a wide margin.
- It beats IOC on EURUSD's average only by accepting fills after the 17:00
  close on 29% of trades.

## 5. Limits, named

- **Queue position is unknown.** The front and back variants bracket it, and
  the verdict on EURUSD flips between them.
- **Partial fills are not modelled.**
- **The minute bar hides its path.** Closes only: no high or low. Intra-minute
  touches are missed, which biases against limits. The front variant partly
  offsets that.
- **There is no real order book.** Mid ± h is used, with no depth and no size.
- **There is a single period:** one week, 5 days per symbol, and SPY has only
  n = 110 decisions. With 5 day-blocks the CIs are crude.
- **SPY's spread** is either an upper bound or a priori.
- **BTC's half-spread** is a priori.
- **Maker and taker fees** are not modelled.
- **The ideal** is the decision-instant mid, so the send delay's drift counts as
  shortfall for every option alike.
- **Overlapping trades** are independent orders.

## 6. Reading

Option 2 "holds" only where two unmeasured assumptions both favour it: the
FRONT of the queue (EURUSD), or the registry's UPPER-bound spread (SPY). It
fails on BTC, and on SPY at a realistic spread.

IOC is never dominated in the tail. Whether a DAY limit is worth it on EURUSD is
a question for a measurement of queue position: real resting orders on a paper
account, logging fill rates. A week of minute closes cannot settle it.

## Graded sources, grade first, and the three legs (added 2026-11-11 by A6 for the conformance reader)

| Grade | Source | Used for |
|---|---|---|
| A | Harris & Hasbrouck 1996, *JFQA* | the case FOR resting limits (the mean-reverting plant P4) |
| A | Foucault, Kadan & Kandel 2005, *RFS* (argues the other way) | resting orders are options picked off on gaps |
| B | Kraken AddOrder docs (Kraken documents its own API) | GTC is the default; IOC; the 2-60 s deadline |
| B | IBKR order-type docs (IBKR documents its own API) | every order a DAY order unless specified |

Own measurement: the shortfall, adverse selection and staleness figures are measured on our own stores, the BTC, EURUSD and SPY 1-minute and 15m cache files of one week; the spreads are the cost registry's where registered, else a priori and named.

**Agreement:** the literature (both sides), the venues' own documents and the simulation on our own series agree that a resting order wins only where the market reverts and the queue favours it. They disagree on whether that holds for us: our series reverted on EURUSD only under a front-of-queue assumption nobody has measured. So the measurement decides, IOC, and a paper-account resting log is the honest way to reopen it.
