# R-CL1108 — the IBKR UK crypto route: what it would cost us, and whose question it is

Session A3, worktree wt-A3, F212-KRAKEN-TIER-ROUTE (rows CL-778, CL-1108, CL-1110),
dispatched 2026-12-11 (batch B-2026-12-11c, Hussain "yes"). Four steps for the ask
R-CL1108-1. Synced tree 0d140b5d. Written 2026-12-14.

**Four-step: step 1 of 4**

## 1. Step 1 — the finding, and each option broken alone on our own records (2026-12-14)

### 1.1 The row, re-verified (R4 steps 1-6)

CL-1108 (vault `05-build/open-items.md`, the row as logged 2026-12-09 from audit
V-104): *"Crypto routes only to Kraken at Tier 1 (160 bps taker round trip); the IBKR
UK crypto route has never been costed or compared"*, and its consequence cell: *"a
venue with a materially lower rate was never evaluated, so crypto strategies may be
judged against a cost the estate need not pay."* Ruling cell: *"YES — whether the IBKR
crypto custody route (Paxos / Zero Hash) is acceptable under Sharia screening is an
owner ruling"*.

- **Step 1, our cached data.** Re-read at 0d140b5d: `build_default_registry()`'s
  Kraken crypto schedules are BTC-USD v1 (to 2026-07-31), BTC-USD v2 (open) and
  XRP-USD v1 (open from 2026-09-26), each with `spread_bps` 0.0 and `slippage_bps` 0.0.
  None is on `ibkr`. The row's claim stands as measured.
- **Step 2, the owner's docstring.** `adaptive_apex/compliance/crypto_screening.py`
  lines 24-36: §8's Group A is *"Eligible for S3 CONDITIONAL spot-route registration
  where the recognised national ruling and exact venue route are"* stored, and
  *"membership of Group A does not confer S3"*. `assess(..., venue_route_ref=...)`
  (line 319) takes the venue route as one of §8's two conditions. **So a crypto venue
  route is a §8 compliance input by construction, not a cost detail.**
- **Step 3, the provenance and its scope.** The audit's IBKR figure (0.12-0.18%, USD
  1.75 minimum) was not re-fetched by the row's logger. It is taken up in step 2 (a
  research leg is running on it).
- **Step 4, who consumes the value.** Every Kraken crypto cost lookup, through
  `CostModel` and the registry. There is no IBKR crypto consumer:
  `testing/asset_access.asset_class_of` declares no crypto secType. The ledger records
  why, at line 52354: *"crypto is deliberately absent, because Kraken is the spot
  route under §8 and asking IBKR for a crypto conid is a question the estate should
  not be asking."*
- **Step 6, the ledger.** No disposition exists. `grep -i "paxos|zero ?hash"` over
  `MILESTONE_LEDGER.md` and `STRATEGY_HISTORY.md` returns 0 lines. There is no IBKR
  crypto ruling, so R2 does not bar the ask.

### 1.2 What our own records say the comparison IS (measured, derived from data)

**The store.** `data/forward/fills_unattributed.jsonl` (live tree) holds every real
crypto fill the estate has: 14 Kraken fills, 2026-08-28 to 2026-11-20. Their notional
ranges from **USD 0.94 to USD 19.69**, and 13 of the 14 are at or below USD 13.48.
The fee is 20-80 bps, as Kraken charged it on each fill.

**The formula, from the audit's figures pending step 2.** IBKR per side is
`max(1.75, r x N) / N`, with r from 0.12% to 0.18%. Kraken per side is a flat 80 bps
today, and 38 bps on the AoP rung after the ruled USD deposit (addendum 1596; the
deposit needs CL-1454 to land first).

| notional per order (USD) | IBKR bps/side (r 0.18% / 0.12%) | Kraken today | Kraken after the deposit |
|---|---|---|---|
| 0.94 (smallest real fill) | 18,617 | 80 | 38 |
| 10.00 (the modal real fill) | 1,750 | 80 | 38 |
| 19.69 (largest real fill) | 889 | 80 | 38 |
| 100 | 175 | 80 | 38 |
| 250 | 70 | 80 | 38 |
| 500 | 35 | 80 | 38 |
| 1,000 (`placeholder_notional_usd`, config/system.yaml:168) | 18.0 / 17.5 | 80 | 38 |
| 5,000 | 18.0 / 12.0 | 80 | 38 |

**Break-even** (derived): IBKR is cheaper above **USD 218.75 per order** against 80
bps, and above **USD 460.53** against 38 bps. At every size the estate has actually
traded, IBKR would cost **11 to 233 times** what Kraken charged. **The row's premise,
"a materially lower rate", is true only above about USD 219 an order, and the estate
has never placed one that large.** Neither venue's spread is in the comparison: both
are registered at 0.0, unmeasured (R4 clause (c): that is the absence of a
measurement, not a bound).

### 1.3 The options, each broken alone

- **O0. Keep Kraken as the only crypto route (today).**
  - Breaks on: above USD 219 per order the estate would pay up to about 62 bps a side
    more than it needs to (80 against 18). That is the row's consequence, real only at
    that size.
  - Survives on: every real fill to date, and the 1596 deposit takes Kraken to 38 bps.
- **O1. Register an IBKR crypto schedule and route crypto by cost.**
  - Breaks on §8: the venue route is a compliance input (`crypto_screening.py`
    lines 24-36), and the Paxos / Zero Hash custody question is the row's own
    ruling. It breaks on the ledger's ruled stance at line 52354. It breaks on
    `asset_access`: there is no crypto secType, and adding one is the act that
    line forbids.
  - Kept kinds: Sharia, venue and universe. The claim tool refused even a provisional
    build (fold_claim, 2026-12-14: *"Sharia, live-order-or-money and F203 rows still
    wait for him"*).
- **O2. Register an IBKR schedule as a NON-routable comparison only.**
  - Breaks on: the registry has no routable/non-routable flag. `grep -i
    "routable|research_only"` over `cost_registry.py` returns 0 lines.
  - A registered schedule is a NEW NUMBER that any consumer can resolve, so it is a
    decision-path number by the drill's step 6. It would also be built on an
    unmeasured fee page.
- **O3. Route by size: Kraken below the break-even, IBKR above.**
  - Breaks on: everything O1 breaks on, because it needs O1's route.
  - Adds: a sizing-dependent venue choice, so two venues' fills would land in one
    strategy's record. That brings in the proxy-fidelity question
    (`adaptive_apex/testing/proxy_fidelity.py`): which series is the account holding?
- **O4. Measure first: cost IBKR crypto on the broker's own what-if preview
  (`scripts/ibkr_cost_preview.py`), with no order placed.**
  - Breaks on: it needs a crypto conid, which is the act ledger line 52354 says the
    estate should not take.
  - It is not an order, but it is still a question the estate decided not to ask.
    Whether a preview counts as "asking" is his to say.

### 1.4 Classification (drill step 6)

Every option except O0 touches a venue route and Sharia custody (§8, `crypto_screening.py`),
and O1-O3 add a new number to a decision path. **Hussain's.** Nothing is built
provisionally: the claim is refused by `provisional_build` for a Sharia row, and this
note is the ask's research only. CL-778 (money) shares the cluster. Its engineering
precondition was split out on 2026-12-14 as CL-1454 / F269-KRAKEN-AOP-RUNG (owner A8,
vault dd442434, door lines 56c06c72).

### 1.5 Pre-mortem: "assume this was decided wrongly, and a month on we know why"

1. IBKR was adopted for its headline 0.18%, and every pilot-size order paid the USD
   1.75 minimum: 1,750 bps a side at USD 10, which is twenty-two times Kraken.
2. The custody route was assumed equivalent to Kraken's. Coins held in the
   custodian's omnibus name, with no withdrawal, failed a possession condition that
   the Kraken route meets.
3. The comparison left out spread. IBKR's crypto price includes a spread that its
   commission page does not state, while Kraken's book spread is visible.
4. The decision was taken before the 1596 deposit, against Kraken's 80, when the
   like-for-like after the deposit is 38. That moves the break-even from USD 219 to
   USD 461.

RULINGS: none yet. This note will carry the ask R-CL1108-1.

## 2. Step 2 — research at each break, graded (2026-12-14)

Two research legs were run, one on cost and one on custody, each told to quote primary text and to read one source that argues the other way. All pages were read 2026-12-14. **Limit, stated first:** every IBKR-owned page (interactivebrokers.co.uk commission page, UK FAQs, UK cost example PDF, .com pages, businesswire releases) returned HTTP 403 to this run. No IBKR UK commission schedule or client agreement was read at primary depth. AAOIFI SS 18's operative clauses are members-only and were not read.

### 2.1 Cost and availability (breaks O1, O3, O4)

| grade | source | verbatim | scope |
|---|---|---|---|
| B | IBKR UK launch release (sells brokerage), reprinted: fxnewsgroup 2024-05-15, https://fxnewsgroup.com/forex-news/cryptocurrency/interactive-brokers-launches-crypto-trading-in-the-uk ; Mondo Visione 2024-05-16 | "Cryptocurrency commissions for IBUK clients are a low 0.12% – 0.18% of trade value"; "with a USD 1.75 minimum per order"; "clients are not charged any added spreads, markups, or custody fees"; "All exchange and custody services for clients of IBUK ... are provided by Paxos Trust Company" | IBUK, 2024; second-hand |
| C | The Fintech Times 2026-07-24, https://thefintechtimes.com/interactive-brokers-adds-tokens-and-stablecoin-withdrawals/ | "commissions starting at 0.12% to 0.18% of trade value with a USD 1.75 minimum"; "UK and EU clients therefore receive a materially narrower version of this expansion" | newest dated fee statement; article says it could not verify |
| B | Paxos's IBKR page (sells execution and custody), https://ibkr.paxos.com/ | "USD 1.75 minimum commission per order"; "held in an account in your name outside of IB"; "Digital asset trading with Paxos is limited to U.S. residents with individual or joint accounts." | US (IB LLC) by its own words; contradicts IBUK-via-Paxos on its face (R4 (a): recorded, not resolved) |
| C | The Block 2025-03-27, https://www.theblock.co/news/business/2025-03-27-interactive-brokers-expands-crypto-trading-sol-xrp-ada-doge-348420 | "SOL, ADA, XRP and DOGE are available to its clients with an account at Zero Hash"; "Eligible clients of Interactive Brokers' U.S. and UK entities can now trade these cryptocurrencies 24/7" | XRP is a Zero Hash route, not Paxos |
| A | FCA register, IBUK FRN 208159, https://www.fca.org.uk/consumers/fca-firm-checker/firm-10821-208159 | "this crypto firm is registered with us for anti-money laundering purposes." | registration only; no conduct regime |
| A | FCA cryptoasset regime overview (2026-06-30), https://www.fca.org.uk/publications/policy-statements/cryptoasset-regime | "The full scope of regulated activities under the regime will expand from 25 October 2027." | PS26/11, PS26/13 not read |
| C (other way) | Mustachian Post forum 2022, https://forum.mustachianpost.com/t/crypto-at-paxos-through-ib/7664 | "they have 1.75 USD minimum per trade, which means you have to trade more than 1000 USD to get the 0.12/0.18% fee." | Swiss residents, 2022 |

**What it settles for the breaks.** The minimum is corroborated by every source that states a fee (B and C, none primary), so section 1.2's break-even stands on it. The 1% cap is US-scoped only, and it binds only below USD 175 (1.75 / 0.01). Below that it would LOWER IBKR's cost, so the table in 1.2 is an upper bound under 175. That changes no conclusion, because IBKR at the cap is 100 bps against Kraken's 80 and 38. "No added spread" is the vendor's statement, not a measurement: the book spread on Paxos's or Zero Hash's venue is still paid and is UNMEASURED (grade E, a quote capture worth pre-registering). Under R4 (c) that places no bound on it.

### 2.2 Custody and possession (breaks O1; the row's own ruling)

| grade | source | verbatim | scope |
|---|---|---|---|
| A | IIFA Res. 53 (4/6), Qabd, 1990, https://iifa-aifi.org/en/32405.html | possession "may also be an implied or constructive possession which takes place by leaving the commodity at one's disposal"; "it may vary from commodity to commodity, according to its nature and pursuant to the different customs prevalent" | commodities, currencies, bank credit; not crypto |
| A (scope line only) | AAOIFI SS 18 Possession, https://cis.aaoifi.com/ar/?p=1711 | "This standard covers possession in contracts and what acts as a constructive substitute for it (constructive possession)." | operative clauses NOT READ |
| A via B | AAOIFI SS 57 Gold, through the World Gold Council (promotes gold), https://www.gold.org/gold-standards/shariah-gold | "In the case of constructive possession, the gold has to be fully allocated;" | gold, a ribawi item; carrying it to pooled crypto is analogy only |
| A | SC Malaysia SAC, 233rd/234th meetings 2020, https://www.sc.com.my/development/icm/shariah/resolutions-of-the-shariah-advisory-council-of-the-sc | "Digital currency is recognised as mal from Shariah perspective."; "This resolution is not applicable to any Digital Assets which are outside the jurisdiction of SC." | Malaysia; possession and custody appear nowhere |
| A | IIFA Res. 237 (8/24), 2019, https://iifa-aifi.org/en/5980.html | "the Council of the Academy recommends pursuing research and studies on issues affecting its ruling" | defers on crypto |
| A (other way) | Dar al-Ifta Egypt, fatwa 4205, 2017, https://dar-alifta.org/ar/fatwa/details/14139/ | trading bitcoin is not permitted, for "الغررِ والجهالةِ والغشِّ" (gharar, jahala, deception) | prohibits on every route |
| C (other way) | Darul Uloom Karachi fatwa, 2026-06-10, as reported by Dawn, https://www.dawn.com/news/2014389 | "cryptocurrency is not considered 'maal' (wealth) in Sharia" | press report; fatwa text not fetched |
| C (other way on route) | SeekersGuidance, 2025-10-08, https://seekersguidance.org/uncategorized/is-the-custodianship-of-shares-permissible-in-the-shafii-school/ | "Broker custodianship is permissible and is a type of agency (wakala)." | shares, one scholar |

**What it settles.** Nothing rules on the route. No standard-setter text, national ruling or peer-reviewed paper reached by this run addresses pooled or custodial crypto as against withdrawable exchange crypto. The general test is IIFA 53's "at one's disposal", judged by custom. The nearest analogy (SS 57's "fully allocated") cuts against an unallocated pool, but it is an analogy. The custody FACTS for IBUK are themselves UNKNOWN:
- whether IBUK clients hold in their own name or in an omnibus account;
- whether IBUK clients can withdraw coins on-chain. A 2023 report (C) says US Paxos clients can, capped at USD 5,000 a transaction.

So the Sharia question cannot even be put to a scholar in its exact form yet: the route's facts come first. **This is a finding about the ask's order, not a ruling.**

**Graded verdict for the decision:** decide on A, let B shape, never lean on C.
- **A settles** only that possession may be constructive, by custom, and that the asset class itself is disputed: Malaysia counts it as mal, Egypt prohibits it.
- **B shapes the cost:** the USD 1.75 minimum and Paxos/Zero Hash custody.
- **Nothing graded A or B makes the IBKR route cheaper at our sizes or settles its custody.**

## 3. Step 1 again — the refined options, broken on our records (2026-12-14)

Step 2 changes the options in two ways. The cost comparison turns on order size, which is ours to measure. The Sharia question cannot be asked in its exact form until the IBUK custody facts are known, and those are not ours to fetch: the pages refuse automated reads and the account terms sit behind his login.

- **R0. Kraken stays the only crypto route. No IBKR crypto schedule and no route. CL-1108 is disposed as costed and compared, with dated re-raise conditions.**
  - Broken on the fills store: every real order (USD 0.94-19.69) is 11-233x cheaper on Kraken.
  - Broken on `placeholder_notional_usd` 1,000: IBKR's fee (18 bps) is below Kraken's (80, or 38 after the deposit). So R0 is only right while orders stay below the break-even. It must carry the condition that re-opens it: an order at or above **USD 461 a side** once the AoP rung holds, or USD 219 before it (derived, section 1.2).
  - The UK regime from **2027-10-25** may change IBUK's routing (A, FCA).
  - What R0 does NOT say: that IBKR is Sharia-unacceptable. The question is not put, because the route does not pay at our sizes.
  - Survives the seven checks: no settled ruling is re-opened (379 and 1596 stand). No module is duplicated. No new number enters a decision path, because the triggers are re-raise conditions recorded in the LEFTOVERS, not code.
- **R1. Facts first.**
  - The act: he reads, in his logged-in IBUK portal, (a) the current crypto commission page (flat 18 bps or tiered; cap), (b) whether coins sit in his name or an omnibus account, and (c) whether on-chain withdrawal exists, for BTC (Paxos) and XRP (Zero Hash).
  - No order is placed and no conid is requested.
  - Broken on cost: his time spent on a route that pays nothing at any size we trade.
  - Survives as the precondition of any later Sharia ask. It is the right first act **if** R0's trigger ever fires.
- **R2. Put the full Sharia question now** (is the IBKR custody route acceptable?).
  - Broken on section 2.2: the question has no exact form while the custody facts are unknown. No standard-setter has ruled on the route, so an answer now would be a ruling on a hypothetical.
  - It also spends a Sharia ruling on a route that is dearer at every real order size. Dropped, because it cannot be made honest yet, not because it lost a comparison.
- **O1 and O3** (register IBKR and route by cost or size) stay broken as in section 1.3. Both need R1's facts and then R2's ruling first.
- **O4** (a what-if preview on a crypto conid) is folded into R1: the facts he needs are account terms, not a price, and a preview would be the conid request ledger line 52354 declines.

**The one thing our own records cannot settle:** the order size the estate will trade crypto at once evidence supports a pilot. The fills store says USD 1-20. The config's placeholder says 1,000. These sit on opposite sides of the break-even, and that is the reason R0 carries a size trigger rather than a verdict for all time.

## 4. Step 3 — the recommendation, stated before any pre-registration (2026-12-14)

**Recommend R0, with R1 as the act that follows a re-raise:**

1. **No IBKR crypto schedule and no IBKR crypto route.** Kraken stays the only crypto spot route, as §8's stored venue route (`crypto_screening.py`) and ledger line 52354 have it.
2. **CL-1108 is disposed as costed and compared.** IBKR UK costs `max(USD 1.75, 0.12-0.18% x N)` per order plus an unmeasured book spread. It is dearer than Kraken below USD 218.75 an order at 80 bps and below USD 460.53 at the 38 bps AoP rung. The estate's real orders are USD 0.94-19.69.
3. **The Sharia question is NOT put now.** Its exact form needs the IBUK custody facts (own name or omnibus; on-chain withdrawal; BTC at Paxos, XRP at Zero Hash), which are unknown (section 2.2). No standard-setter has ruled on the route, so it would be a ruling on a hypothetical, spent on a route that is dearer at every size we trade.
4. **Re-raise conditions, recorded as LEFTOVERS and not as code:**
   - any crypto order sized at or above USD 461 a side (USD 219 if the AoP deposit has not been made);
   - the FCA regime taking effect on 2027-10-25;
   - IBKR's UK fee page, read at primary depth, showing a lower minimum.

   On a re-raise the first act is R1: his portal read of the IBUK crypto terms, with no order placed. Only after that comes the Sharia question, in its exact form.

**What his ruling decides:** R0 as stated, or R1 now (the facts read regardless of size), or something else. This note builds nothing either way: the cluster is ruling-held on a Sharia row, and R0 needs no code.

### 4.1 What step 4 will pre-register (fixed here, before any code or run)

- **Question:** under the stated uncertainties, is IBKR ever cheaper per side than Kraken at the estate's real order sizes? And how often at pilot-like sizes?
- **Inputs, each with its basis:**
  - real order sizes: the 14 fills, resampled (derived from data);
  - pilot sizes: log-uniform on USD 100-5,000 (chosen a priori, bracketing the 1,000 placeholder by about 10x below and 5x above);
  - IBKR rate: uniform on {12, 15, 18} bps (the B source's range);
  - the 1% cap: applied in half the draws (US-scoped only, so uncertain);
  - book spread per side: uniform on 0-20 bps at each venue, independently (chosen a priori: both unmeasured, and no source bounds either);
  - Kraken taker: 80 and 38, reported separately.
- **Invariants:**
  - I1: at real sizes, P(IBKR cheaper) = 0 at both Kraken rungs;
  - I2: with spreads at 0 and the cap off, the simulated crossing equals the analytic ~~1.75/(k - r)~~ 1.75e4/k (USD; struck and corrected 2026-12-14, the same correction as section 5's dated note, a80126bc) to within 1%.
- **Plants:**
  - P1: drop the minimum. I1 must go RED;
  - P2: compute the crossing against 80 while charging 38. I2 must go RED.
- **Decision rule:** R0 stands if I1 holds. The pilot-size probability informs the size trigger only and never reverses R0.

## 5. Step 4 — pre-registration (2026-12-14; committed before any gate code is written or run)

**Gate:** `scripts/mc_cl1108_ibkr_breakeven.py`, committed alone after this section. **Draws:** 200,000 per scenario per seed. **Seeds:** fixed 1108 and 20261214, plus one fresh seed from `--seed`.

**Per-side cost of a draw** (bps), with N the notional, r the IBKR rate, c the cap switch, and s_ib, s_k the book spreads:
- IBKR = `min(max(1.75, r/1e4 x N), 0.01 x N if c else inf) / N x 1e4 + s_ib`
- Kraken = `k + s_k`, with k in {80, 38}

The inputs are exactly those of section 4.1.

**Bars, fixed now:**
- **I1 (RED arm, must hold):** at real sizes, the share of draws where IBKR < Kraken is exactly 0 at k = 80 and at k = 38.
  - Analytic check: the cheapest IBKR draw at the largest fill (USD 19.69) is 1.75/19.69 = 888.8 bps, or 100 bps with the cap. Both exceed 80 + 20. So I1 is reachable by arithmetic: the arm's ceiling was computed before the gate, which is A15's lesson in R-CL778 section 15.
- **I2 (must hold):** with spreads 0 and the cap off, the simulated crossing (the smallest N on a 1-cent grid where IBKR <= Kraken) equals ~~1.75 / ((k - r)/1e4)~~ 1.75e4 / k (USD; corrected, see the dated note below) to within 1%, at each r and k.
- **Plant P1 (must go RED):** the minimum set to 0. Then I1 fails, because IBKR at 12-18 bps undercuts both rungs.
- **Plant P2 (must go RED):** the crossing for k = 38 computed against 80. Then I2 fails, at 218.75 against 460.53.
- **Reported, no bar:** at pilot sizes, the share of draws where IBKR < Kraken, at k = 80 and k = 38. It informs the size trigger only.

**Decision rule:** GATE PASS = I1 and I2 hold on every seed, and P1 and P2 are RED on every seed. On PASS, the R0 recommendation stands as written. On a RED, the recommendation is restated with the failure beside it, and no bar is moved in the same act (R3).

*Dated correction, 2026-12-14 (session A3), made BEFORE any gate code was written or run and before any draw was seen:* I2's analytic crossing was mis-stated as 1.75 / ((k - r)/1e4). It is wrong. While the minimum binds (N < 1.75 / (r/1e4), i.e. below USD 972 at r = 18 bps and USD 1,458 at r = 12), IBKR's per-side cost is 1.75e4 / N bps, so IBKR <= k exactly when N >= 1.75e4 / k: USD 218.75 at k = 80 and USD 460.53 at k = 38. Both are below 972, so the minimum binds at the crossing for every r in {12, 15, 18}, and the crossing does not depend on r. These are the figures section 1.2 derived and plant P2 already names (218.75 against 460.53). The struck formula would have given 282.3 at k = 80, r = 18. The bar itself (within 1%) and every other bar, plant and the decision rule are unchanged. Caught by re-deriving the crossing before writing the gate. The failure is the one A15 recorded in R-CL778 section 15: a pre-registered figure not checked against its own arithmetic before committing.

## 6. Step 4 results (2026-12-14; these answer the pre-registration committed at b6d18d08, corrected at a80126bc before any code, gate alone at 4d77e9cf)

**Simulation leg:** scripts/mc_cl1108_ibkr_breakeven.py

`py -3.14 scripts/mc_cl1108_ibkr_breakeven.py --seed 1108 --seed 20261214 --seed 1702671158` (fresh seed drawn by `secrets.randbelow`), 200,000 draws per scenario per seed. The record is `artifacts/cl1108_ibkr_breakeven_2026-12-14/result.txt`.

| seed | I1: P(IBKR < Kraken) at real sizes, k=80 / 38 | I2 worst rel. err | P1 (no minimum) at real sizes | P2 worst rel. err | pilot sizes, k=80 / 38 (reported) |
|---|---|---|---|---|---|
| 1108 | 0.0 / 0.0 | 8.0e-06 | 1.0 / 1.0 (RED) | 1.105 (RED) | 0.7987 / 0.6030 |
| 20261214 | 0.0 / 0.0 | 8.0e-06 | 1.0 / 1.0 (RED) | 1.105 (RED) | 0.7979 / 0.6027 |
| 1702671158 (fresh) | 0.0 / 0.0 | 8.0e-06 | 1.0 / 1.0 (RED) | 1.105 (RED) | 0.7984 / 0.6032 |

Crossings: USD 218.75 at k = 80 and USD 460.53 at k = 38, for every r in {12, 15, 18}.

**Verdict, by the pre-registered rule: GATE PASS.** I1 and I2 hold on every seed, and P1 and P2 are RED on every seed. R0 stands as written in section 4.

**What the reported figure says, and its limit.** At pilot-like sizes (log-uniform USD 100-5,000, a priori), IBKR's fee plus an unmeasured spread of up to 20 bps undercuts Kraken in about 80% of draws at 80 bps and about 60% at 38. That is the size trigger's reason, measured. It is NOT a finding that IBKR is cheaper for the estate. The share is set by the a priori size range, and no strategy has evidence for an order that size. Both spreads are unmeasured (R4 (c)).

**Did it miss a scenario the research covered?**
- The 1% cap (US-scoped) is drawn half the time, and it only lowers IBKR's cost below USD 175, where it is still 100 bps.
- A flat 18 bps UK fee (the 403 snippet, not cited) is inside the r range.
- A monthly custody fee (USD 0.15, C, US) is not modelled. It only raises IBKR's cost, so it cannot reverse I1.
- The 2027-10-25 regime is not a cost and is carried as a re-raise condition.
- Withdrawal and omnibus holding are not costs. They are the Sharia facts R1 reads.

### 6.1 Break test before adopting (the seven checks)

1. **Reused holdout:** none. No strategy data is judged; the fills are cost observations.
2. **Hindsight labels:** none. The sizes are what was traded, and no outcome is labelled.
3. **Small N per cell:** 14 fills is small. I1 does not lean on N: the arithmetic bound (cheapest IBKR draw at the largest fill is 100 bps, above Kraken's 80 + 20) holds for any fill below USD 175. The fills fix only that the estate trades there.
4. **Uncounted trials:** none. No creation or judge trial was opened.
5. **Cost differences:** this IS the cost comparison. Kraken's figures are the registry's (80) and the ruled rung (38). IBKR's are B, second-hand, and the 403 limit is stated in section 2.
6. **A settled ruling it re-opens:** none. Addenda 379 and 1596 (Kraken AoP, USD) stand, and §8's stored venue route stands. R0 keeps both.
7. **An existing module it duplicates:** none. R0 builds nothing. The gate prices IBKR by formula because no estate path exists (`cell_cost.py` line 1004 routes crypto to kraken only), which is the finding.

**Agreement:** the code (no IBKR crypto schedule; `cell_cost.py` routes crypto to kraken; §8's venue route in `crypto_screening.py`), the record (ledger line 52354's "a question the estate should not be asking"; addenda 379 and 1596) and the research agree on every point below:
- at every size the estate has traded, Kraken is cheaper by 11-233x;
- the IBKR route pays only above USD 219, or USD 461 on the AoP rung;
- no standard-setter rules on the custody route.

They **disagree** in two places, both recorded rather than resolved (R4 (a)):
- CL-1108's premise ("a venue with a materially lower rate") against the fills store: true only above the crossing.
- Paxos's own page ("limited to U.S. residents") against IBKR UK's 2024 release (UK custody "provided by Paxos Trust Company").

**Four-step: step 4 of 4**

RULINGS: R-CL1108-1 to Hussain via amos-assistant. The recommendation is R0:
- no IBKR crypto schedule or route;
- CL-1108 disposed as costed and compared;
- the Sharia question on the IBKR custody route NOT put now;
- re-raise at an order of USD 461 a side or more (USD 219 before the AoP deposit), at 2027-10-25, or on a primary fee read showing a lower minimum. A re-raise starts with R1, his portal read of the IBUK custody facts.

The alternative is R1 now. Nothing is built on either answer.

### 6.2 LEFTOVERS

- RULING R-CL1108-1: R0 (recommended) or R1 now.
- RE-RAISE CL-1108: a crypto order at or above USD 461 a side (USD 219 before the AoP deposit), or 2027-10-25, or a primary IBUK fee read with a lower minimum.
- UNMEASURED: the book spread at Kraken and at Paxos / Zero Hash (grade E, a quote capture worth pre-registering); the IBUK custody form and withdrawal right (his portal, R1).

## 7. The provisional build: R0, with CL-1110 in the same hand (2026-12-18, session A3)

**Direction.** On 2026-12-18 Hussain, relayed by amos-assistant, said *"can we make sure all the rulings are solved provisionally using the four step method and no build blocks on a ruling and the closes get submitted"*. amos-assistant added, to A3: *"R-CL1108-1 is READY with rec R0. Build R0 PROVISIONAL now"*. R-CL1108-1 stays his to rule. This build is PROVISIONAL under ledger 0766b79b.

**The claim.** CL-1108's keep was on words only ("sharia, screening, compliance", from its ruling cell; structure_of empty: tag [COST], and the Where cell names no kept locus). amos-assistant CLEARED it on 2026-12-18 (cells bef2a1266729), under R-CL1083-1. CL-778, a genuine money row, is RULED (addendum 1596) and needs only Hussain's acts. It moved to F344-KRAKEN-AOP-DEPOSIT under the standing split rule (2e335c1a) at 036f1eaf. The claim F212 --provisional on this note was GRANTED at 036f1eaf.

**Route (R4).** The claim, with its file and quote:
- CL-1108: `cost_registry.build_default_registry()` holds no IBKR crypto schedule. The row says *"a venue with a materially lower rate was never evaluated"*. Answered at step 1, our own data: sections 1-6 cost and compare the route.
- CL-1110: `adaptive_apex/execution/cost_registry.py` line 641 says *"Kraken's PUBLIC retail schedule is refuted for this account by addendum 360"*. The same claim is in the ladder's `basis` string and in `fee_ladder.py`'s docstring (*"a public source that is refuted for this account"*). Answered at step 3, the provenance AND ITS SCOPE: addendum 360 (2026-09-23) refuted a *guessed* public rung (*"the generally published retail schedule at 26 bps a side. It is 60."*). The scope was that date, and the text dropped it.

**Differential.**
- CL-1110, (a) the public schedule changed after 2026-09-23, so the comment is stale. (b) The comment was wrong at its date. 360's own text separates them: on 2026-09-23 the public figure it read was 26 bps, and the account read 60. So (a) holds.
- CL-1108, (a) the route was never priced (the row's reading). (b) The route was priced and lost. Sections 1 and 6 separate them: it is priced now and loses at every size the estate has traded.

**Gap (R3).**
- CL-1108: nothing pinned the disposition. An IBKR crypto schedule could have been registered with no re-raise, and with the Sharia question unput, and nothing would have said so.
- CL-1110: a reader corroborating a Kraken figure was steered away from a public page that now agrees.

What the build does that the check does not require: the R0 test names the whole re-raise route in its failure message. That is the size trigger, the FCA date and a primary fee read, then R1, then the Sharia ask to Hussain. A future IBKR crypto schedule therefore meets the route rather than a bare red.

**Classification.** No money, no venue order, no universe or compliance change, no amendment, no append-only rewrite, no external send, and no new number in a decision path. The R0 test reads the registry and changes nothing it prices. CL-1110 changes comment and basis text only. No rate moves.

**Pre-mortem.** If this failed in a month, the likely reasons:
- (1) A session registers an IBKR crypto schedule and retires the test without the re-raise. The test's docstring says to retire it by dated note, on a ruled re-raise.
- (2) Kraken changes its public page, and the CL-1110 text goes stale again. The text now carries its read dates, so the staleness is visible.
- (3) Hussain rules R1 instead of R0. The test then stays true, because R1 places no order and registers no schedule, until a later ruling routes crypto through IBKR.

**Own measurement (derived from data).**
- Kraken's public page, https://www.kraken.com/pro/fees, read 2026-12-18 through WebFetch. It shows Tier 1 *"$0+ ... 0.40% | 0.80%"*, Tier 2 *"$2.5K+ ... 0.30% | 0.60%"*, and Tier 3 *"$10K+ ... $20K+ | 0.22% | 0.38%"*. No effective date is shown for spot.
- This agrees with `data/health/venue_fee_measurements.jsonl` (80/40, next 60/30 at 2,500) and with addendum 379's 38 bps AoP rung.
- `build_default_registry()` on 1b271d29: 70 rows, 67 ibkr and 3 kraken. The kraken rows are BTC-USD and XRP-USD. No ibkr row is a screened crypto base.

**Plants (step 12), run on HEAD 1b271d29 before the fix.** The tests are in `tests/test_cl1108_crypto_route_disposition.py`:
- `test_cl1110_public_schedule_status_is_dated_not_refuted_for_all_time`: RED (*"The PUBLIC retail schedule is refuted for this account by addendum 360"*);
- `test_r0_plant_an_ibkr_btc_schedule_is_caught`: the planted IBKR BTC-USD row is found;
- `test_r0_no_ibkr_crypto_schedule_in_the_default_registry`: GREEN twin.

After the fix: 3 passed.

**Simulation leg.** The gate for R0 is `scripts/mc_cl1108_ibkr_breakeven.py`, which is sections 5-6's (PASS, seeds 1108, 20261214 and fresh 1702671158). Nothing here moves a figure, threshold or policy, so no new gate is owed.

**Break-test (step 14).** Reused holdout, hindsight labels, small N and uncounted trials: none, since nothing is judged. Cost differences: none, since no rate moves. A settled ruling re-opened: none. Addenda 360, 379 and 1596 stand, and 360 is scoped to its date, not struck. A duplicated module: none. `capability_inventory --check` on "crypto route" and "ibkr_crypto" matches no module, and a Grep of adaptive_apex/ for an IBKR crypto venue check found `cell_cost.py`'s kraken mappings (lines 1004 and 1374) and `order_session.py` line 96 (*"crypto through IBKR trades 24/7, like Kraken"*: a session-hours rule, not a route or a schedule), and no guard. The reader lives in the test, with no new production code.

**Agreement:** the code (the default registry routes crypto to kraken only, and the `cell_cost.py` conversion routes crypto to kraken), the record (addenda 360, 379, 1596) and the venue's own page (2026-12-18) agree on the rungs. They disagreed only in the CL-1110 text, which is the defect corrected here. R0 stays PROVISIONAL until Hussain rules R-CL1108-1.
