# R-F93 — currency conversion is charged nowhere (CL-330, R-CL282-2)

Session adaptive-apex-oneclick-prod-e0, 2026-10-20. A proposal for three of
Hussain's rulings, presented through amos-assistant. **Nothing is built.**

## §0 The defect and the fact that settles its size

**CL-330 (F93, K02 CONSTANT-FIELD):** `fx_conversion_bps` reads 0.0 on every
schedule in `adaptive_apex/execution/cost_registry.py`. Creation computes one
conversion a leg for a non-US equity, prints it, and does NOT charge it
(`adaptive_apex/research/cell_cost.py` `CHARGE_FX_CONVERSION = False`,
provisional R-CL282-2, so that creation and the registry never disagree).

**The account, read 2026-10-20 by prod-7a (read-only, `GET /iserver/accounts`,
account …019):** a CASH account (`tradingType` STKCASH), base currency GBP,
cash GBP 4,987.67, no foreign-currency balance. `acctProps.autoFx` = **false**,
`noFXConv` = false and `allowFeatures.allowFXConv` = **true**. A SELL what-if
returned *"Short stock positions can only be held in a margin account (you are
using a cash account)."* The AMD.US BUY what-if was accepted with no USD cash
and showed no conversion line, so **a what-if does not enforce the conversion**.

**What that means today:** every non-GBP buy needs a separate, explicit FX
order first (manual conversion is allowed, automatic is off), and the stock
order can only go in once the converted cash settles. Every non-GBP close
leaves the proceeds in that currency until someone converts them back.

## §1 Sources, graded

| Grade | Source | What it says |
|---|---|---|
| A | IBKR, `commissions-spot-currencies.php` (fetched 2026-10-20) | explicit conversion *"0.20 basis point * Trade Value"*, *"Minimum per order Tier I - USD 2.00"*; auto-conversion *"IB will typically add or subtract (at its discretion) 0.03% to the exchange rate ... IB does not separately charge a commission on these auto-conversion trades"* |
| A | IBKR UK press release, 2024-05-15 (`mediaRelations/5-15-24.php`) | *"clients with cash accounts can also take advantage of FX auto-conversion of their GBP or other currency balances"*; footnote: *"IBUK is currently in the process of completing the rollout of FX auto-conversion to all cash-account clients"* |
| B | IBKR Campus, "Dual FX Display" (lesson page) | cash accounts *"will have the AutoFX functionality automatically engage ... only for cash accounts and only for buy orders"* |
| B | IBKR Campus, "Mechanics of an Overseas Trade", a STAFF REPLY in the comments | *"you must deposit or convert funds to the desired security's currency, and the trade can be placed once the funds settle ... forex settlement generally takes place one business day following the transaction"* |

The two IBKR statements about cash accounts CONTRADICT each other (convert
first and wait, against AutoFX at the buy). Under R4(a) the contradiction is
the finding, and the account read in §0 settles which applies to THIS account
today: AutoFX is off, so the staff reply describes it. All four pages are
saved, with hashes, under `artifacts/f93_fx_conversion_2026-10-20/`.

## §2 Measured on our own stores, and the simulation

Measured on the T2 book (`data/tester/t2_status.json`,
`data/tester/strategy_metrics.json`, `data/tester/registry.jsonl`, GBPUSD from
the cached daily closes) and simulated by `research/f93_fx_conversion/simulate.py`:
4,000 worlds a strategy, seed 20261020. Each world draws the deployed size
uniformly over the strategy's own T2 budget range and GBPUSD from the last
252 closes (1.3164 to 1.3655 USD per GBP). The explicit price comes from the
registry's own fx builder on its minimum form, so no figure is re-typed.

**How the per-trade sizing works.** A T2 row carries a budget range, floor to
ceiling in GBP (`budget.floor_gbp`, `budget.ceiling_gbp`). Below the ruled
30-observation floor nothing is sized and capital falls back to the
pre-framework GBP 1,000. The conversion's USD 2.00 minimum is a FIXED fee, so
its cost in bps is 2.00 divided by the order's USD value: about 15 bps a
conversion at GBP 1,000 (USD 1,331), 1.5 bps at GBP 10,000 (USD 13,309). A
flat bps field (what `fx_conversion_bps` is) is right at one size only.

**Correction to the earlier table (v2):** five strategies (S-BG-10385,
S-BG-12567, S-BG-14325, S-BG-15164, S-BG-8878) are REFUSED at T2 and carry no
budget at all. v2 priced them at GBP 1,000 without saying so; here that
assumption is labelled. The fx crosses' floors exceed their ceilings
(S-BG-7669 59,163 against 10,000), so their size is the ceiling.

Median round trip in bps and median drag in %/yr, by route:
EXPLICIT (an FX order each way, today's route) / AUTO_BACK (AutoFX on the buy,
explicit back) / AUTO_HOLD (AutoFX on the buy, proceeds held) / EXPL_HOLD (an
explicit order on the buy, proceeds held). The last column is the share of
worlds where AUTO_HOLD costs less than EXPL_HOLD, the fair comparison of the
two routes when both hold.

| Strategy | Instrument | T2 state, size GBP | Trades/yr | RT bps | Drag %/yr | AUTO beats EXPL (held) |
|---|---|---|---|---|---|---|
| BH-ISUS-001 | ISUS (GBP) | held, 487-1,000 | 0.0 | 0 / 0 / 0 / 0 | 0 | — |
| S-BG-12567 | DPLM.LSE (GBP) | REFUSED, 1,000 assumed | 0.5 | 0 / 0 / 0 / 0 | 0 | — |
| S-BG-0238 | AMD.US | held, 720-10,000 | 5.1 | 5.7 / 5.9 / 3.0 / 2.9 | 0.29 / 0.30 / 0.15 / 0.15 | 0.47 |
| S-BG-0239 | AMD.US | held, 720-10,000 | 3.0 | 5.5 / 5.8 / 3.0 / 2.8 | 0.17 / 0.17 / 0.09 / 0.08 | 0.46 |
| S-BG-10696 | AIQUY.US | held, 343-9,181 | 4.4 | 6.1 / 6.1 / 3.0 / 3.1 | 0.27 / 0.26 / 0.13 / 0.13 | 0.51 |
| S-BG-10924 | ATEYY.US | held, 123-6,807 | 9.4 | 8.5 / 7.3 / 3.0 / 4.3 | 0.80 / 0.68 / 0.28 / 0.40 | 0.72 |
| S-BG-11265 | CHRW.US | held, 394-10,000 | 3.0 | 5.8 / 5.9 / 3.0 / 2.9 | 0.17 / 0.18 / 0.09 / 0.09 | 0.48 |
| S-BG-7669 | CHFSGD.FOREX | held, 10,000 | 5.0 | 3.0 / 4.5 / 3.0 / 1.5 | 0.15 / 0.22 / 0.15 / 0.07 | 0.00 |
| S-BG-7685 | CHFZAR.FOREX | held, 10,000 | 5.4 | 3.0 / 4.5 / 3.0 / 1.5 | 0.16 / 0.24 / 0.16 / 0.08 | 0.00 |
| S-BG-7900 | MXNZAR.FOREX | held, 1,000 | 2.0 | 29.8 / 17.9 / 3.0 / 14.9 | 0.60 / 0.36 / 0.06 / 0.30 | 1.00 |
| S-BG-7903 | MXNZAR.FOREX | held, 1,000 | 4.6 | 29.8 / 17.9 / 3.0 / 14.9 | 1.36 / 0.82 / 0.14 / 0.68 | 1.00 |
| S-BG-10385 | 009150.KO | REFUSED, 1,000 assumed | 5.0 | 29.8 / 17.9 / 3.0 / 14.9 | 1.50 / 0.90 / 0.15 / 0.75 | 1.00 |
| S-BG-14325 | MCK.US | REFUSED, 1,000 assumed | 9.5 | 29.8 / 17.9 / 3.0 / 14.9 | 2.82 / 1.70 / 0.28 / 1.41 | 1.00 |
| S-BG-15164 | PSO.US | REFUSED, 1,000 assumed | 5.1 | 29.8 / 17.9 / 3.0 / 14.9 | 1.52 / 0.92 / 0.15 / 0.76 | 1.00 |
| S-BG-8878 | ABBN.SW | REFUSED, 1,000 assumed | 3.0 | 29.8 / 17.9 / 3.0 / 14.9 | 0.90 / 0.54 / 0.09 / 0.45 | 1.00 |

The crossover between the routes is at about USD 6,667 a conversion (GBP
5,000): below it AutoFX's 3 bps beats the USD 2.00 minimum, above it the
explicit order is cheaper. The held routes are themselves an UPPER bound when
proceeds are reused, because a held balance needs no conversion at all on the
next buy in that currency.

**Agreement:** the three legs agree on the mechanism. The A-graded commission
page gives both prices. The measurement on our stores gives each strategy's
size and turnover. The simulation shows the cost is driven by order SIZE
through the fixed minimum, not by the rate. They disagree on one point, which
stays open: the press release says cash accounts get AutoFX, while the
account reads `autoFx` false. The account read is what governs today.

## §3 Ruling 1 — charge the conversion

**In plain terms.** Today the estate counts a non-GBP trade as if no currency
conversion happened. On this account one always does, by an explicit FX order.
Should creation and the registry charge it?

**Options.**
- (a) Charge it, in creation AND the registry in the same act, as a SIZE-AWARE
  leg: the registry's own fx builder on its minimum form, resolved at the
  order's size, wherever the listing currency differs from the account's
  (GBP). Price the route the account is actually on: explicit today, AutoFX's
  figure only once the account reads `autoFx` true.
- (b) As (a), but charge the AutoFX 3 bps figure now.
- (c) Leave it uncharged.

**Recommendation: (a).** (b) charges a route the account does not use. (c)
understates every non-GBP cost by up to 29.8 bps a round trip at GBP 1,000,
which is the permissive direction.

**What a cash account with autoFx off and allowFXConv true means here:** the
charge is the explicit order's max(USD 2.00, 0.20 bps) on the buy, plus the
same on the way back unless ruling 2 holds proceeds. There is no AutoFX markup
and no margin loan (a cash account cannot borrow the currency).

**Break-test, designed to be built with (a).** These plants must go RED:
- a GBP-listed name charged a conversion;
- a non-GBP name left uncharged;
- a flat bps across sizes (it must read 29.8 at GBP 1,000 and 3.0 at GBP
  10,000 on the explicit route);
- creation and the registry disagreeing on the same instrument;
- the AutoFX figure charged while the account reads `autoFx` false.

Twin: every GBP-listed name byte-identical before and after.
`CHARGE_FX_CONVERSION` flips with the registry leg in one act, never alone.

## §4 Ruling 2 — convert proceeds back, or hold them

**In plain terms.** When a non-GBP position closes, should the money be
converted back to GBP every time, or left in that currency for the next trade?

**Options.**
- (a) Hold a standing balance in each traded currency and convert back only to
  rebalance.
- (b) Convert back to GBP after every close.

**Recommendation: (a).** It halves the per-trade conversion cost at once
(EXPLICIT to EXPL_HOLD in §2: 29.8 to 14.9 bps at GBP 1,000, 5.7 to 2.9 at
AMD's range). It drops toward nothing once a balance is reused. And it removes
the one-day settlement wait from every later entry in that currency.

**The price:** idle cash in USD, CHF, ZAR, SGD or KRW carries currency
exposure that a GBP account otherwise would not have. A cash account cannot
hold a NEGATIVE balance, so a held balance is only ever long the currency.

**Break-test, if built.** Plants:
- a buy charged a conversion while the held balance covers it;
- a close charged a conversion back under (a).
Twin: under (b) every close pays the explicit leg.

## §5 Ruling 3 — turn AutoFX on (his account act alone)

**In plain terms.** ~~The portal has a switch (Account Settings, Trading
Configuration, Currency Conversion) that makes IBKR convert at the moment of a
buy, for about 0.03% and with no minimum, instead of a separate order and a
day's wait. Should it be on?~~

*Dated correction, 2026-10-21 (prod-e0).* The portal path above is struck. It
had no source: it came from a relayed message and appears in none of the four
pages under `artifacts/f93_fx_conversion_2026-10-20/`, and Hussain's portal
has no such entry. Hussain, after speaking to IBKR, in session: *"iv spoken
with ibkr and autofx is turned on automatically for cash accounts. ours is a
cash account so it is on"*. That agrees with the Campus page and the IBUK
release (§1), and it CONTRADICTS prod-7a's read of `acctProps.autoFx` =
false (§0). Under R4(a) the contradiction is the finding: neither owner is
assumed right. **This ruling is therefore moot as a choice.** There is no
switch to turn on. What remains open is which route the account actually
takes, and a real fill settles it: a small buy of a US name with no USD
balance, then the statement read for a GBP to USD conversion at the fill. If
AutoFX is live, ruling 1's "actual route" is the AutoFX figure on the buy and
the explicit order on any return leg. Ruling 2 stands either way. The text
below is kept as written on 2026-10-20.

**For:**
- no settlement wait on any entry, so a daily signal enters the same day and a
  sub-hour non-GBP cell is not ruled out by a one-day conversion lag under F63;
- at the small sizes most of the book sits at (six strategies at GBP 1,000)
  it is cheaper, 3.0 against 14.9 bps held.

**Against, and unverified:**
- above about GBP 5,000 an order it costs MORE than an explicit order (the fx
  crosses at GBP 10,000: AUTO_HOLD never beats EXPL_HOLD in §2), and for the
  USD names sized up to GBP 10,000 it is a coin toss (0.46 to 0.51);
- 0.03% is *"typical, at its discretion"* in IBKR's own words: a figure, not a
  bound, and nothing caps it;
- it engages *"only for buy orders"*, so the return leg is still explicit
  unless proceeds are held;
- its markup is inside the rate, not a fill, so it can only be measured
  against the mid at the time;
- whether it applies to buying an FX CROSS itself (the three fx strategies)
  is stated in nothing read here, so the crosses are treated as explicit until
  a what-if or a fill shows otherwise;
- the release said the rollout to cash accounts was *"in process"* in May
  2024, and the account's terms for the switch have not been read.

**Recommendation: ON, together with ruling 2's hold.** The deciding reason is
the settlement wait, which no explicit route can remove for a first entry in
a currency. The cost case alone is a wash above GBP 5,000 and a clear win
below it. If he prefers to keep it off, ruling 1 (a) charges the explicit
route and ruling 2's hold carries most of the saving.

**Break-test, if he switches it on.** Plants:
- the explicit price charged after the account reads `autoFx` true;
- AutoFX charged on a SELL.
Then the first real AutoFX buy is measured against the mid at the time,
replacing the 3 bps declared interim.

## §6 Settlement, F63 and what can trade live

**Settlement and F63.** On today's explicit route every non-GBP entry lags its
signal by about one business day, so no sub-hour non-GBP cell can ever read
FAST under F63 (p90 under 300 s). A held balance or AutoFX removes the lag.
Neither the explicit FX order nor AutoFX's conversion is on the order-event
journal today, so F63 cannot see the conversion leg.

**What GBP-only cash funding allows.** Long-only, full or flat. GBP-listed
names pay no conversion. Every other name pays a conversion or uses a held
balance. The fx-cross strategies need the QUOTE currency first (GBP to SGD or
ZAR, then the cross) and can never be short the base. Kraken is a separate
account and outside CL-330.

## §7 Known gaps

- The conversion's own FX spread (IdealPro, about 0.1 pip) is not charged on
  any route here.
- The one-day settlement lag rests on one staff reply, not a rule page.
- AutoFX's terms beyond the 0.03% figure are unread.
- Whether the account can trade KRX at all (S-BG-10385) is unknown.
- A what-if accepted a USD buy with no USD cash, so only a real or paper fill
  can prove the conversion requirement.
- Five strategies are REFUSED at T2 and have no deployed size, so their rows
  in §2 rest on an assumed GBP 1,000, labelled as such.

## §8 Separate issues, not in these rulings

- F63's journal records no FX order, so the execution-delay measurement
  cannot see a conversion leg on any route.
- The fx crosses' T2 floors exceed their ceilings (S-BG-7669 floor GBP 59,163
  against a GBP 10,000 ceiling). That is sizing's question, not this one's.
