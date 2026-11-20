# R-CL803-2 — the time-in-force of a live KRAKEN order, with the venue's fees counted. STEP 1: each option broken alone on our stores (F206, session A7, 2026-11-20)

*The four steps, in order, one commit each. This commit is step 1 only: every candidate option broken on its
own, measured on our stores. No source is quoted here (step 2), no recommendation is made (step 3) and
nothing is pre-registered or simulated (step 4). Nothing is asked of Hussain by this commit, and the ruling
of 2026-11-11 stands as ruled.*

**Four-step: step 1 of 4**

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
