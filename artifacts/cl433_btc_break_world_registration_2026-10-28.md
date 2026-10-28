# F10 / CL-433 — BTC-USD's break world, registered BEFORE a re-run could decide P2 for it

Session adaptive-apex-oneclick-prod-e0, 2026-10-28. **RULED by Hussain** (the
dated note of 2026-10-28 under ledger addendum 965, verbatim "yes"): the Kraken
creation charge is decided PER INSTRUMENT from its own pooled clean lower bound
by R-CL216-3's rule; BTC is P3 *"pending a break world above 1.014, which you
register before any re-run that could decide P2 for it"*. This file and the
registration in `scripts/mc_cl216_cost_notional_basis.py` land in one commit
before any run reads the new world at a floor above 0.8814. Git's order is the
record of that, never this file's date.

## Why a world is owed

R-CL216-3's rule adopts P2 only if P2 passes every registered world AND every
break world whose kappa is at or above the floor; P3 only if every P3 world at
or above the floor passes. BTC-USD's own clean lower 95% bound is **1.01417**
(n 290, median 1.0884, run day 2026-10-28, seed 20261015, the clean subset of
`kappa_estimate.clean_subset`; reproduced by this session to the digit of
prod-07's hand-over). Every world registered before this commit (0.5, 0.25,
0.8814, and P3's 1.0) is below it, so the rule at BTC's floor would decide on
"0 of 0" break worlds and "0 of 0" P3 worlds — a vacuous decision, refused.

## What is registered

One break world at **kappa = 1.0142**: BTC's own bound rounded UP at the fourth
decimal place, so it is at or above the bound as the ruling requires. DERIVED
FROM DATA: the harshest kappa BTC's own measurement still admits at its 95%
level. It runs at every sigma (0.56, 1.0, 1.5), every sell-side asymmetry
(0.5, 1, 2) and the three fixed seeds (27 break worlds), and in P3's half-walk
design (9 worlds), exactly as the 0.8814 world does.

## What each reading will mean (fixed before it is read)

| at `--kappa-floor 1.0142` | the rule decides | what is brought back |
|---|---|---|
| P2 passes all 54 registered worlds AND all 27 break worlds at 1.0142 | **P2** for BTC | presented to Hussain with the worst keep-rate; BTC's charge does NOT move until he rules |
| P2 fails any break world and P3 passes all 9 P3 worlds | **P3** for BTC | the ruled P3 is confirmed on a non-vacuous test |
| neither | **P1** for BTC | presented; the ruled P3 then stands against its own test and he is asked |

**Predicted, from the rule's own arithmetic, before running:** a larger kappa
makes the true cost larger, so a charge of the touch plus the walk (or half of
it) keeps economic cells more easily and still funds fewer uneconomic cells
than the touch alone. The prediction is P2 for BTC. That prediction is not a
reading.

## It cannot move any lower floor's decision toward a charge

At floors at or below 0.8814 (SOL at about 0, ETH at 0.662, the pool at 0.832)
the new world is one more world. A world can only ADD a failure, so it can turn
a P2 or P3 decision into a lower one and never a lower one into a higher one.
The predicted direction above says it adds none.

## What it moves today: nothing

BTC-USD is charged at creation by its REGISTRY schedule
(`KRAKEN_BTC_USD_SPOT_TAKER@2`, all-in 180.00 bps at USD 5,000), the order
edge's own oracle, and never reaches the touch-block charge the rule decides.
The decision is recorded for the day a BTC touch block is charged.
