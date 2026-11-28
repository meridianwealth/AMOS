# Pre-registration — F93 / CL-330, the conversion leg's BUILD (session adaptive-apex-oneclick-prod-7a, 2026-10-26)

Written BEFORE any code in `adaptive_apex/` changed for this build. Its sha1 is
recorded beside it in `prereg_sha1.txt`. Any change after that is a dated
amendment at the foot of this file, never an edit above it.

## What is settled, and what this gate decides

Settled by Hussain:
- (838) charge the conversion in creation AND the registry, in one act, sized to the order,
  wherever the listing is not in GBP, on the account's ACTUAL route;
- (839) proceeds of a non-GBP close are HELD and converted back only to rebalance;
- (841, corrected by 844) AutoFX is not a switch. Whether the account converts by
  AutoFX or by an explicit order is a contradiction between owners: the account's
  `autoFx` field reads false; Hussain, after speaking to IBKR, says it is on. A real
  fill settles it.

This gate decides ONE thing the rulings leave to the build: **what to charge on a
buy while the route is UNSETTLED.** Candidates, all with proceeds held (839):

| Design | Buy leg (non-GBP) | Close leg |
|---|---|---|
| D0 | 0 (today) | 0 |
| D_EXPL | explicit order: max(USD 2.00, 0.20 bps x value), via the registry's fx builder on the minimum form | 0 |
| D_AUTO | AutoFX 3.0 bps (IBKR: "typical", "at its discretion"), equity buys only; explicit elsewhere | 0 |
| D_MAX (proposed) | the LARGER of D_EXPL and D_AUTO where AutoFX could apply (equity); explicit elsewhere | 0 |

## The worlds

For every strategy in `data/tester/t2_status.json` whose instrument
(`data/tester/registry.jsonl`) is not GBP-listed, 4,000 worlds a seed:
- size: uniform over the strategy's own T2 budget range [floor, ceiling] in GBP
  (the ceiling where floor > ceiling; GBP 1,000 where T2 holds no budget, labelled
  ASSUMED), converted at a GBPUSD close drawn from the last 252 cached daily closes
  before 2026-10-26;
- the TRUE route: EXPLICIT or AUTOFX, each with probability 0.5 (the contradiction
  gives no basis for any other prior); AutoFX applies to equity buys only (IBKR
  Campus: "only for cash accounts and only for buy orders"; its coverage of an FX
  cross or a metal is stated nowhere, so those are always EXPLICIT);
- the TRUE AutoFX markup, two scenarios:
  - A: 3.0 bps exactly (as disclosed);
  - B (stress): uniform on [3.0, 20.8] bps. 20.8 is the mean custody margin on
    non-negotiated FX in Osler, Savaser & Nguyen (2010 slides) — a discretionary
    automatic conversion priced above its disclosure.

## Metrics, per design and scenario

- UNDER-CHARGE share: worlds where the charged buy leg < the true conversion cost;
- OVER-CHARGE: charged minus true, in bps of the order, median and p95 (only where >= 0);
- the same as %/yr drag at each strategy's own trades a year (`strategy_metrics.json`).

## Decision rule, fixed now

Adopt the design with ZERO under-charge share in scenario A that has the smallest p95
over-charge. If no design has zero under-charge in scenario A, adopt the smallest
under-charge share and record the design as refuted. Scenario B is REPORTED and
decides nothing: it states what the first real fill must measure (grade E).

Refutation clause: D_MAX is refuted if it under-charges in ANY scenario-A world.

## Invariants the build must hold (each with a plant that must go RED)

- I1  a GBP-listed name is charged 0 on both legs, at every size and date (plant: charge it);
- I2  every non-GBP IBKR schedule in `build_default_registry()` is charged > 0 on the
      buy at known_by >= the record date (plant: leave one uncharged);
- I3  size-aware: the explicit buy leg equals max(2.00 / value_usd x 1e4, 0.20) exactly at
      every size on a grid from USD 100 to 10,000,000 (plant: a flat bps across sizes);
- I4  creation's conversion equals the registry's for every registered IBKR instrument at
      the creation notional (plant: creation and registry disagree);
- I5  with the route declared EXPLICIT, the AutoFX figure is never charged (plant: charge it);
- I6  ruling 2: a buy whose held balance covers it is charged 0; a close is charged 0
      under HOLD (plants: charge either); twin: under CONVERT_BACK every close pays the
      explicit leg;
- I7  AutoFX is never charged on a SELL (plant: charge it);
- I8  bitemporal: every lookup whose known_by precedes the record date is byte-identical
      to HEAD's (plant: charge from valid time alone);
- I9  T2's rate dial stays EXACTLY size-invariant with the leg (plant: leave the
      minimum in the rate);
- I10 an account whose currency practice is unread (Kraken) is charged 0 WITH a stated
      gap, never a bare zero (plant: drop the gap).

Seeds: 20261026 and 7, fixed. One fresh seed is drawn after the fixed runs and recorded.
The verdict string names how many plants RAN and how many went RED.

## Amendment 1 (2026-10-26, before the recorded runs)

I8 as first written compared every pre-record lookup's stated gaps exactly, and
its first trial run read RED on the BUILT code. Cause: this diff also fixes a
leftover (the ISUS measured gaps were one parenthesised STRING, split by
`tuple()` into 1,025 one-character gaps), and that fix changes the gaps of ISUS
v3 and of the 2c row restating v2 with v3's terms. Totals were equal on every
row. I8 now compares gaps after re-joining any run of one-character entries,
so the leftover's shape is read as the sentence it always was and ANY other
gap change still reads RED; its plant (valid time alone) still goes RED.
Found by running the check, not by reading it.

## Amendment 2 (2026-10-26, after the first recorded runs, before commit)

I9 as registered ("T2's rate dial stays EXACTLY size-invariant with the leg")
was met by putting the conversion's rate IN the dial and its minimum in the
flat term. Reading the dial's consumers then refuted that design: the dial is,
by `testing/cost_dial.py`'s own contract, "the quantity the paper twin
charges", the paper twin's class rate charges no conversion, and T2's
containment test compares a paper shortfall against the dial - so the leg
inside it would widen a decision threshold by up to 3 bps a round trip. And
four readers (budget floor, cost parity, containment, the benchmark) read the
flat term as a commission minimum. I9 now reads: with the record known, the
dial and its flat and impact terms are EXACTLY what they were, at every size;
the conversion sits beside them (`conversion_round_trip_bps`) and the all-in
total carries it. Its plant puts the conversion back into the dial. The three
runs recorded under the old I9 (same decision, same figures) were never
committed and are replaced by re-runs on the same three seeds.

## Amendment 3 (2026-10-26, before commit)

The leftover named in amendment 1 is WITHDRAWN from this diff. Its fix (one
trailing comma, making the ISUS measured gaps a tuple) turned
`tests/test_cost_registry_isus_measured.py`
`test_the_row_DECLARES_that_the_sell_side_is_unmeasured` red, because that test
reads the gaps by SUBSTRING - it encodes the string shape. Fixing it would
change a check, which the leftovers rule (addendum 700) puts outside an
in-session fix, so the defect is logged as its own fault through the door.
I8's re-joining of one-character runs stays: it is inert while the gaps are
unchanged, and it keeps a later fix of that shape from reading as this build's.

## Amendment 4 (2026-10-26, after ruling 908, before any code changed for it)

Hussain RULED against R-F93-1 (ledger addendum 908, *"yes"*): the IBKR
account is a cash account, AutoFX is on automatically in cash accounts, so
the route is AutoFX. A non-GBP buy is charged AutoFX's 3 bps, no explicit
order is placed, and the larger-of-two rule and its band are retired. The
account's `autoFx` field still reads false; that contradiction is recorded,
not resolved, and the first real non-GBP fill read against the mid is the
check.

What changes in this gate, fixed before it is run:

- **The decision gains a ROUTE-KNOWN mode.** Same four designs, same sizes,
  same two scenarios, same seeds. The true route is no longer drawn 50/50:
  every buy whose asset class AutoFX covers (the record's `autofx_classes`)
  converts by AutoFX, and every other buy by an explicit order. In
  scenario A AutoFX's markup is the disclosed 3 bps; in scenario B it is
  drawn from 3 to 20.8 bps, as before.
- **The rule is unchanged**: zero under-charge in scenario A, then the
  smallest p95 over-charge. Expected: D_AUTO, with 0 under-charge and 0
  over-charge in A. Anything else is a finding, recorded either way.
- **The verdict now requires** the route-known decision to adopt the design
  the RECORD's route builds (AUTOFX means D_AUTO, EXPLICIT means D_EXPL,
  UNSETTLED means D_MAX). The route-unknown decision is still run on the same
  seeds and printed as a reading of the retired question; it no longer gates.
- **Invariant I11** (new): the IBKR record's route is AUTOFX, and a default
  equity buy with no held balance is charged exactly 3 bps with no band, at
  every size. Its plant is the one-word revert (the record's route back to
  UNSETTLED), which must turn it RED.
- **Unchanged and stated, not settled here:** AutoFX's coverage of an FX-cross
  or spot-metal buy is unread (the IBKR Campus page speaks of "a security").
  Those buys keep the explicit order, as built under addendum 887. Whether
  ruling 908 reaches them is a question for Hussain, logged through the
  fault door.

Stress expectation, stated before the run: in scenario B, D_AUTO under-charges
nearly every equity buy, because a markup drawn above 3 bps is above the charge
by construction. That is the price of charging the disclosed figure, which 908
accepts. The first real fill is the measurement.

## Amendment 5 (2026-10-26, after ruling 920, before any code changed for it)

Hussain RULED CL-398 (ledger addendum 920, *"yes"*): the Kraken account
holds GBP and no dollars, so each BUY of a USD-quoted Kraken pair is charged
Kraken's FX-pair rate for the GBP-to-USD conversion, 0.20%. Proceeds stay in
dollars, so a close adds nothing. The figure is a FLOOR, because the pair's
spread is unpublished. Re-read by this session on 2026-10-26 from Kraken's
live fee schedule (kraken.com/features/fee-schedule): "Stablecoin, Pegged
Token & FX Pairs", $0+ tier, Maker 0.20%, Taker 0.20%; "trading stablecoin
and FX pairs on our order books does not contribute to the fee schedule
30-day volume".

What changes in this gate, fixed before it is run:

- **I10 is redefined.** It used to require Kraken to read 0 with an
  "unread" gap. It now requires that a BTC-USD BUY resolved through the
  registry, known by the record date, carries exactly 20 bps at four sizes
  (USD 100, 5,000, 13,309 and 1,000,000: a flat rate, no minimum). A
  BTC-USD close carries 0. The leg's stated gap names the unpublished spread
  (the floor). Its plant still drops the gap and must turn it RED.
- **No decision is run for Kraken.** The ruling fixes the route and the rate,
  so there is no design to choose. The IBKR decision is unchanged.
- **The one-word revert** is the Kraken record's `route` set to HELD (the
  account holds the listing currency, so a buy converts nothing). It is
  pinned by the pytest file, not by a gate plant.
- I8 is unchanged: a lookup known before the record still charges nothing,
  so every pre-fold Kraken lookup stays byte-identical.
