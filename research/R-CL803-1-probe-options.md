# R-CL803-1 — may a live post-only probe run, and in what shape. STEP 1: each option broken alone on our stores (F206, session A7, 2026-11-20)

*The four steps, in order, one commit each. This commit is step 1 only: every candidate option broken on its
own, measured on our stores. No source is quoted here (step 2), no recommendation is made (step 3) and
nothing is pre-registered or simulated (step 4). Nothing is asked of Hussain by this commit. The earlier
note is `research/R-CL803-maker-live-probe.md`; the build is 4b25b213; the record is ledger addendum 1372.*

**Four-step: step 1 of 4**

## The question

A live resting order on Kraken is a venue order and spends money, so it is Hussain's. The question to be
put to him is whether a live post-only probe runs, and which one. The options below are every shape named
so far. An option added later goes back through this step in its own commit.

## A correction of my own, found by this step

`research/R-CL803-maker-live-probe.md` says a rate *"cannot be made honest at any size the authority
covers"*, and ledger addendum 1372 says *"No affordable number settles a RATE"*. **The second sentence is
wrong as written, and the first rests on a count nobody has recorded.** Measured below: a rate probe of 49
to 196 orders of GBP 7 costs GBP 3.50 to GBP 13.99 in fees. That is affordable. What a rate probe costs is
venue orders (49 to 196 of them), hours of resting time, and independence between orders, and the GBP 7
authority's number of orders is not on the record. The step skipped was step 10 of the drill: I argued the
cost of a rate from a bound and did not compute it. A dated note under addendum 1372 carries this
correction.

## Measured (derived from data, 2026-11-20; `research/measure_cl803_probe_options.py`)

Stores, read-only, in the live tree: `data/cache/BTC-USD_CC_15m.csv` (323,625 closes, 2017-08-17 to
2026-11-15) and `data/tester/probe_runs.jsonl` (19 validate-only rows, 2026-10-17 to 2026-11-20). Fees are
the registry's bottom Kraken rung, taker 80 and maker 40 bps (`adaptive_apex/execution/cost_registry.py`,
measured 2026-09-26). The order size is the GBP 7 addendum 476 names. `ordermin` 0.00006 BTC is Kraken's
AssetPairs answer for XBTGBP as served 2026-11-20.

**How often a resting order d percent from the touch is reached.** Close-to-close moves, so a spike that
came back inside the bar is not seen: each figure is a FLOOR on the reach rate.

| Distance d | 15 minutes, whole store | 30 minutes, whole store | 15 minutes, last two years | 30 minutes, last two years |
|---|---|---|---|---|
| 0.5% | 4.85% | 8.28% | 2.16% | 4.60% |
| 1% | 1.30% | 2.69% | 0.31% | 0.96% |
| 2% | 0.24% | 0.58% | 0.024% | 0.10% |
| 3% | 0.074% | 0.20% | 0.0071% | 0.019% |
| 5% | 0.012% | 0.036% | 0 of 70,079 | 0.0029% |

Drops are shown; rises are within a fifth of them at every cell. Worst 15-minute drop: 13.17% in the whole
store, 4.49% in the last two years.

**The book and the account.** Cash GBP 48.65 on all 19 rows. BTC-GBP spread: median 0.5 bps, maximum 2.8
bps. Last ask GBP 47,100.4, so GBP 7 is 0.00014862 BTC, the venue minimum is GBP 2.83, and the adapter's
0.001 BTC cap is GBP 47.10.

**Money, per GBP 7 order.** Maker fee 2.8p. Taker fee 5.6p. A maker fill unwound by a taker order 8.4p. A
taker fill unwound by a taker order 11.2p. Each plus the move while the position is held.

**Orders a rate needs** (normal approximation, n = 1.96² p(1 − p) / w², chosen a priori as the usual 95%
form; fees assume 85% of orders fill, the 60-second figure of addendum 476, and a taker unwind):

| True rate | Half-width wanted | Orders | Fees | Notional passed through |
|---|---|---|---|---|
| 5% | ±10 points | 19 | GBP 1.36 | GBP 113 |
| 5% | ±5 points | 73 | GBP 5.21 | GBP 434 |
| 15% | ±10 points | 49 | GBP 3.50 | GBP 292 |
| 15% | ±5 points | 196 | GBP 13.99 | GBP 1,166 |

Zero events in n independent orders bounds the rate at 1 − 0.05^(1/n) (derived): n = 4, 53%; n = 5, 45%;
n = 30, 9.5%; n = 60, 4.9%.

From the earlier note, the same recorded window (2026-10-01, grade D): a post at the touch fills 82 to 85%
inside 60 seconds; its level is traded through before arrival on 4 to 6% of posts at a 0.5 second send
delay and 16% at 2 seconds.

## Each option, broken alone

**O1. No live order. Replay only.**
- What it leaves unknown: the three venue answers Kraken's pages do not state (the reason of a post-only
  order that would match; whether GTD combines with the post flag; what CancelOrder returns when it loses
  to a fill). The adapter's new path (4b25b213) is then first exercised by whichever strategy order uses
  it first.
- Break on the stores: the probe store holds 19 validate-only rows and no resting order; validate-only
  cannot answer any of the three, because Kraken does not say what validation checks. So O1 leaves the row
  CL-803 open for good, by the row's own wording.
- Cost: none. Venue orders: none.

**O2. Three acts that should not fill.** A post-only limit far from the touch left to expire; the same
cancelled after 300 seconds; a post-only limit priced to match on arrival.
- Break 1, the far order is reached. At 2% from the touch and up to 15 minutes of resting, the floor is
  0.24% of bars on the whole store and 0.024% on the last two years. At 5% it is 0.012% and none in two
  years. A reached order fills as maker for 2.8p and leaves GBP 7 of BTC to unwind (8.4p round trip, plus
  the move). So "should not fill" is a rate, not a guarantee, and the distance is a parameter with a
  measured trade: at 5% the worst two-year 15-minute drop (4.49%) does not reach it.
- Break 2, the matching order fills. If the post flag were ignored, the order would fill as taker: 5.6p,
  and 11.2p with its unwind. Nothing on our stores says the flag is honoured for this account; that is one
  of the facts the act exists to learn.
- Break 3, a resting order outlives its process. A cancel-after-300-seconds act that dies at second 10
  leaves a GTC order on the book. The adapter has the dead-man's switch (`cancel_all_orders_after`), which
  cancels ALL the account's orders, and no live strategy order rests today, so it is usable; a GTD expiry
  on the same order is a second backstop, if GTD combines with post, which is unknown until act 1 answers.
- Break 4, the rate counter. Worst case 1 + 1 + 9 = 11 points on the pair, against the tightest published
  threshold of 60. Holds. The REST call counter is the tighter one: the adapter's own model takes the
  tightest tier, ceiling 15 with decay 0.33 a second, and a status poll costs 1, so polling must be spaced.
- What it leaves unknown: the maker flag and the fee of a real fill.
- Cost: expected pence. Venue orders: 3.

**O3. O2 plus one order at the touch, left to fill or to a stated timeout.**
- Carries every break of O2.
- Break 5, the at-touch order's outcome is not controllable. On the recorded window it fills 82 to 85% of
  the time in 60 seconds, so one order most likely shows a maker fill and does NOT show a timeout; a
  second window in a rising market has never been recorded.
- Break 6, the fill leaves a position. GBP 7 of BTC must be unwound: 8.4p with a taker order, and the
  2026-09-03 probes recorded the stranding hazard this estate already handles by three sell attempts and a
  loud record.
- Break 7, the pair. The account's cash is GBP and the recorded window is BTC-USD. BTC-GBP's spread is a
  median 0.5 bps against 0.012 bps measured on BTC-USD in addendum 476, so the 476 fill figures do not
  transfer to BTC-GBP without their own window.
- Cost: under 12p. Venue orders: 4, and up to 2 more to unwind.

**O4. A rate probe: N orders at the touch.**
- Break 8, the count. ±10 points on a 15% timeout rate needs 49 orders; ±5 points needs 196. Fees are GBP
  3.50 and GBP 13.99: affordable. The authority's number of orders is not recorded anywhere.
- Break 9, independence. Orders minutes apart in one session share one market state. Addendum 476's one
  window drifted 16.9 bps and its two sides read 14.6% and 17.9% timeouts at 60 seconds; a rate from one
  session is a rate for that session.
- Break 10, the rate counter and time. 196 orders, each cancelled or filled inside 60 seconds, cost up to
  1 + 4 points each when cancelled between 15 and 45 seconds; the tightest tier decays 1 point a second, so
  the pace is bounded by resting time, not by the counter: about 3.3 hours at one a minute.
- Break 11, cash. Each filled order must be unwound before the next, or GBP 48.65 holds six.
- Cost: GBP 3.50 to GBP 14 in fees. Venue orders: 49 to 196, plus an unwind for each fill.

**O5. A rate from more replay windows, no order.**
- Break 12, it is the method the literature calls a poor proxy for a real order, and it carries no
  latency. It cannot be checked against a real order while none exists.
- Break 13, it cannot see a cancel that lost to a fill at all.
- Cost: wall time only. Venue orders: none.

## What step 1 leaves for the later steps

- Step 2 owes every source in full text. The earlier note read most of its literature at abstract depth;
  each is re-read in full or marked NOT USED.
- The distance of a far order, the timeout of the at-touch order, the backstop, and the pair are
  parameters that step 3 must fix with their basis.
- O3 and O4 are not exclusive: O4's first orders are O3's fourth act repeated.
