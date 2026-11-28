# R-F93 build — charging the currency conversion (CL-330, F93)

Session adaptive-apex-oneclick-prod-7a, 2026-10-26, handed by Hussain in session.
This note is the BUILD's research. The rulings' own research is
`research/R-F93-fx-conversion-uncharged.md` (prod-e0), which this does not repeat.

## §0 What is ruled, and what the build had to decide

Ruled (ledger addenda 838, 839, 841 with 844's correction):
- **838:** charge the conversion in creation AND the registry, in one act, sized to the
  order, wherever the listing is not in GBP, on the account's ACTUAL route.
- **839:** hold the proceeds of a non-GBP close, and convert back only to rebalance.
- **841 / 844:** AutoFX is not a switch. The account's field reads `autoFx` false; Hussain,
  after speaking to IBKR, says it is on. A real fill settles it.

Left to the build, and decided here:
- **(1)** what to charge while the route is UNSETTLED (R-F93-1);
- **(2)** where the leg lives so creation and the registry cannot disagree;
- **(3)** what it does to T2's dial;
- **(4)** what an account with no currency record (Kraken) reads;
- **(5)** what a lookup made BEFORE the estate knew reads.

## §1 Sources, graded

| Grade | Source | What it says, and what it shapes |
|---|---|---|
| A | IBKR, `commissions-spot-currencies.php`, saved and hashed by prod-e0 under `artifacts/f93_fx_conversion_2026-10-20/` | explicit conversion *"0.20 basis point * Trade Value"*, *"Minimum per order ... USD 2.00"*. AutoFX: *"IB will typically add or subtract (at its discretion) 0.03% to the exchange rate"*. The contract itself, so the two prices are DECIDED on it. |
| A | Chen & Velikov (2023, JFQA), CARRIED from `research/R-F10-loop-cost-input.md` §3 and not re-read here | a cost set near the cheap mode under-charges exactly what a search selects. DECIDES the direction: under an unresolved route, the error that matters is the under-charge. |
| B | SEC order IC-32151 (2016), BNY Mellon Standing Instruction FX: findings in a settled order, made without admission; nothing sold | the bank represented its automatic FX as *"free of charge"* and priced to *"best execution standards"*. In fact it priced clients *"at or near the worst interbank rates reported during that day"*. Shapes: an automatic conversion's DISCLOSED figure is not a bound, so the AutoFX leg carries a gap and the first AutoFX fill is measured against the mid. |
| B | Osler, Savaser & Nguyen, *Asymmetric Information and the Forex Spreads of Custody Banks*, 2010 workshop slides (unrefereed, nothing sold), read from the PDF | mean custody margin **20.8 bps**. A non-negotiated allocation trade carries **+19.6 bps** over the negotiated baseline (regression with fund dummies). Shapes: scenario B of the simulation (true AutoFX markup up to 20.8 bps). |
| B | Frazzini, Israel & Moskowitz, *Trading Costs* (SSRN 3229719, 2018), AQR's own execution data, quoted from the SSRN abstract (the full text was not read here). **AQR sells the strategies whose implementability it argues** | **THE CONTRARY SOURCE:** real costs are *"an order of magnitude smaller than previous studies suggest"*, so over-stated costs reject real edges. Shapes R-F93-1's bound: the build's over-charge is MEASURED (§3), not assumed small. |
| B | IBKR Campus, "Dual FX Display" (saved by prod-e0) | AutoFX engages *"only for cash accounts and only for buy orders"*. So the close leg is never AutoFX, and AutoFX's coverage of an FX cross or a metal is stated nowhere. |
| C | broker blogs (MatchMyBroker, Remitbee and others) on "auto vs manual at about USD 6,667" | the same crossover the A source gives. Leaned on for nothing. |

## §2 Reconciling code, vault and research

- **The code:** `fx_conversion_bps` was 0.0 on every schedule. Creation computed one conversion a leg and did not charge it (`CHARGE_FX_CONVERSION = False`, R-CL282-2). T2's dial is documented as *"the quantity the paper twin charges"* (`testing/cost_dial.py`). Paper charges a class rate with no conversion (`asset_access.SIDE_COST_BY_CLASS`).
- **The vault and ledger:** CL-330 says the account converts and nothing charges it; 838/839/841/844 rule as above.
- **The research:** the conversion is size-dependent through a fixed minimum (A), and an automatic conversion's disclosed price is not a bound (B).

**Where they disagreed, and why.** The flat-bps field on the schedule is a stale DESIGN: a conversion is a property of the ACCOUNT (its base currency, its route, its proceeds policy), not of a fee schedule. Its minimum also makes it size-dependent, so a schedule rate is right at one size only. So the leg is computed at lookup by ONE function (`adaptive_apex/execution/account_conversion.py`), and a schedule still setting the old field is refused as a second owner.

## §3 Measured on our own stores, and simulated

**Measured** on the account's own records:
- `data/health/ibkr_cost_previews.jsonl`: a cash account, GBP base, 4,987.67 GBP settled; ISUS and SGLN.LSE priced in GBP; AMD.US in USD.
- `data/forward/fills_unattributed.jsonl`: Kraken fills in both GBP and USD pairs, so Kraken's practice is unread.
- The T2 book: 13 non-GBP strategies (`data/tester/t2_status.json`, `registry.jsonl`, `strategy_metrics.json`). Five are REFUSED at T2 and are sized at an ASSUMED GBP 1,000, as prod-e0 labelled them.

**Simulated:** `scripts/mc_f93_fx_conversion.py`, pre-registered (`artifacts/mc_f93_fx_conversion/preregistration.md`, sha1 88dae90f before any code changed; two dated amendments). 4,000 worlds a strategy, seeds 20261026, 7 and fresh 715403. Size is drawn over each strategy's T2 range and GBPUSD over the last 252 closes. The true route is EXPLICIT or AUTOFX at 0.5 each (the contradiction gives no other prior).

| Design (proceeds held) | Scenario A (markup 3 bps): under-charge share | p95 over-charge, bps | p95 drag error, %/yr | Scenario B (markup up to 20.8): under-charge share |
|---|---|---|---|---|
| D0 (today) | 1.000 | — | — | 1.000 |
| D_EXPL | 0.088 | 12.03 | 0.97 | 0.213 |
| D_AUTO | 0.256 | 1.03 | 0.04 | 0.602 |
| **D_MAX (built)** | **0.000** | **12.01** | **0.67** | **0.213** |

(Seed 20261026; seeds 7 and 715403 agree to the second decimal. All three records are under `artifacts/mc_f93_fx_conversion/`.)

**The rule fixed beforehand** (zero under-charge in A, then the smallest p95 over-charge) adopts **D_MAX**. Its over-charge is no worse than D_EXPL's, and its drag error is lower. D_EXPL, the route the 841 text named "until he confirms", under-charges 8.8% of worlds: the large orders where AutoFX's 3 bps exceeds an explicit order's 0.20-bps rate. Scenario B shows what no design can know: if AutoFX's real markup is above its disclosure, every design under-charges about 21% of worlds. **E — the first real non-GBP buy is the experiment**: read the statement for the conversion and measure it against the mid.

**Agreement:** the three legs agree on the mechanism:
- the cost is driven by order SIZE through the USD 2.00 minimum and by the ROUTE, never by a flat rate;
- the account converts every non-GBP buy and holds the proceeds.

They disagree on one point, which stays open as R4 (a) requires: the account field says explicit, and IBKR's word through Hussain says AutoFX. D_MAX charges the larger of the two, and the band on the leg is the gap between them.

## §4 Break test — what the proposal was checked against before adopting

- **Reused holdout, hindsight labels, small N per cell:** none apply. No strategy is selected or judged here; the simulation draws sizes and routes, never returns.
- **Uncounted trials:** four designs, all reported. The two amendments are dated, and each says what running the check refuted.
- **Cost differences:** the design check that mattered. The first build put the conversion's RATE into T2's dial and its minimum into the flat term (pre-registered as I9). Reading the dial's consumers refuted that. The dial is *"the quantity the paper twin charges"*, paper charges no conversion, and T2's containment compares a paper shortfall against the dial, so the leg there would have widened a decision threshold by up to 3 bps. Four readers also take the flat term as a commission minimum. The leg now sits BESIDE the dial (`conversion_round_trip_bps`). Dial, flat and impact are byte-identical with the record known (I9, gate).
- **A settled ruling it re-opens:** R-F93-1 charges the larger route while 841's text said explicit "until he confirms". 844 superseded that clause: Hussain reported AutoFX on, against the field. The build re-opens nothing and names the contradiction. R-CL282-2 is retired by 838 itself.
- **An existing module it duplicates:** none. `cell_cost._fx_conversion_round_trip_bps` now reads the one owner of the explicit price. `t0_parity`'s `account_currency` is a series-currency label, not a cost.
- **A scenario the research covered that the build misses:**
  - the conversion's own FX spread (IdealPro, sub-pip) is uncharged on every route;
  - the settlement lag is not a cost and is F63's;
  - rebalancing conversions under HOLD are uncharged;
  - the live path passes no held balance yet (the registry takes one: `held_listing_usd`).
  Each is a LEFTOVER with its tag.
- **What the build does on its own records:** a leg known before 2026-10-26 is 0 with no gap. Every pre-fold lookup's total is byte-identical on every row, both sides and four sizes (gate I8, against the registry at `63b86a8a`).

## §5 R-F93-1 — the provisional, in ruling form

- **In plain terms:** until a real non-GBP buy shows whether IBKR converts it by AutoFX or by a separate order, the estate charges whichever of the two costs more on that order. Below about GBP 5,000 that is the explicit order's USD 2.00 minimum; above it, AutoFX's 3 bps.
- **Options:** (a) the larger of the two (built); (b) explicit only (841's text); (c) AutoFX only (Hussain's report).
- **Recommendation:** (a). It is the only design with zero under-charge when the disclosure holds. It costs at most 12 bps on the smallest orders when AutoFX is the true route, and its drag error is the lowest of the zero-under-charge-capable designs.
- **Break test:** gate GREEN, 10 of 10 invariants, 10 of 10 plants RED on three seeds.
- **Known gap:** an AutoFX markup above 3 bps under-charges under every design, so the first fill measures it.
- **One word reverts it:** `ACCOUNTS[("ibkr", "retail_spot")].route`.

## §6 Ruling 908 — R-F93-1 ruled against; the rebuild (2026-10-26, same session)

*Dated addition. §5 stands as the record of what was presented.*

- **Ruled (addendum 908, Hussain, *"yes"*):** the IBKR account is a cash account and AutoFX is on automatically in cash accounts, so the route is AutoFX. A non-GBP buy is charged AutoFX's 3 bps, no explicit order is placed, and the larger-of-two rule and its band are retired. This was option (c) in §5, against the recommendation (a).
- **Grade of the route claim:** the owner's statement (in session), consistent with the IBKR Campus page saved by prod-e0 (B: *"clients with a cash account will have the AutoFX functionality automatically engage ... only for cash accounts and only for buy orders"*). It is contrary to the account's own field (`acctProps.autoFx` false). Under R4 (a) the contradiction is recorded, not resolved; the first real non-GBP fill read against the mid is the check (E).
- **The rebuild:** the record's `route` reads AUTOFX (`adaptive_apex/execution/account_conversion.py`). The UNSETTLED branch is kept only as the one-word revert. Nothing else read the route, so the registry, cost dial, `cell_cost` and the creation loop are unchanged in code. An equity buy now pays 3 bps at every size: a GBP 1,000 buy goes from 15.03 to 3.00 bps, and the creation-notional round trip on a US name goes from 4.00 to 3.00 bps.
- **What 908 does not reach, stated, not settled:** the Campus page speaks of "a security". AutoFX's coverage of an FX-cross or spot-metal buy is on no page read, so those buys keep the explicit order (USD 2.00 minimum) as built under 887 (4.00 bps at the creation notional). Logged through the fault door for Hussain.
- **The gate, re-run** (`scripts/mc_f93_fx_conversion.py`, pre-registration amendment 4 written before the code changed; records `run_r908_seed<N>.json`, 887's records untouched). Seeds 20261026, 7 and 715403: GREEN, 11 of 11 invariants and 11 of 11 plants RED; a re-run is byte-identical. The new invariant I11's plant is the one-word revert.

| Route known (908), 4,000 worlds a strategy | under-charge A | p95 over A (bps) | under-charge B (stress 3–20.8 bps) |
|---|---|---|---|
| D_AUTO (built) | 0.000 | 0.00 | 0.692 |
| D_MAX (retired) | 0.000 | 12.12 | 0.431–0.433 |
| D_EXPL | 0.180–0.183 | 12.14 | 0.431–0.433 |
| D0 | 1.000 | — | 1.000 |

- **Reading:** with the route known and the disclosure true, D_AUTO is exact. Under stress it under-charges every equity buy (9 of 13 strategies, so 0.692 exactly), because any markup drawn above 3 bps is above the charge by construction. The retired D_MAX would have under-charged 0.43 under the same stress, through the explicit minimum's headroom on small orders. That is the price 908 accepts, and it is relayed to Hussain as a figure, not as a re-opening. The route-unknown reading reproduces §3's figures on every seed.
- **Agreement:** the owner's statement and the Campus text agree on the route; the account field disagrees (recorded). The simulation agrees with the ruling under the disclosure (A) and states its price under stress (B).

## §7 Ruling 920 — CL-398, the Kraken account holds GBP (2026-10-26, same session)

*Dated addition.*

- **Ruled (addendum 920, Hussain, *"yes"*):** the Kraken account holds GBP and no dollars, so each BUY of a USD-quoted Kraken pair is charged Kraken's FX-pair rate for the GBP-to-USD trade. Proceeds stay in dollars, so a close adds nothing. A convert-back to pounds would be a second order, charged only under the CONVERT_BACK twin.
- **Sources, graded.**
  - **A**: Kraken's live fee schedule, kraken.com/features/fee-schedule, re-read by this session on 2026-10-26. "Stablecoin, Pegged Token & FX Pairs", $0+ tier: *"Maker 0.20%, Taker 0.20%"*; *"trading stablecoin and FX pairs on our order books does not contribute to the fee schedule 30-day volume"*. The same page's Tier 1 spot taker reads 0.80%, the registry's BTC-USD v2 figure.
  - **B, read for contrary evidence**: Kraken's own blog, "Kraken Pro fee tiers now reward what you hold, not just what you trade" (blog.kraken.com/product/pro/new-kraken-pro-fee-tiers). From 2026-07-09 a tier is set by the best of spot volume, futures volume and assets on platform; this sells Kraken's product. It moves a tier, never the FX-pair section, and the live schedule read after it still shows 0.20% and 0.80% at the bottom tier.
  - **D**: the daily venue-fee loop's own reading of this account's tier, `COST DRIFT (measured vs registry): ... kraken: EQUAL=3`, in the nightly report. So no fee drift is found, and nothing is logged for it.
  - **Contrary, not adopted**: amos-assistant's research for 920 names Kraken's GBP-to-USD help page saying "no fees", against the fee schedule. The schedule is the priced document, and 920 rules on it.
- **The build** (`adaptive_apex/execution/account_conversion.py`):
  - the Kraken record reads base GBP, route EXPLICIT and proceeds HOLD, with a venue-specific `explicit_rate_bps` of 20 (flat, no minimum);
  - every leg it prices carries `explicit_gap`, stating the unpublished spread, which is why the charge is a FLOOR;
  - `ROUTE_HELD` is new: the account holds the listing currency, so no buy converts. It is the one-word revert if the account later holds dollars;
  - a held balance still covers part or all of a buy (ruling 839's mechanism, unchanged);
  - IBKR is untouched: its explicit order still prices through the registry's fx builder, with no gap.
- **What it charges:** 20 bps on every BUY of a USD-quoted Kraken pair, at every size (BTC-USD, XRP-USD and every `-USD.CC` creation cell); 0 on a close; 0 on a GBP-quoted pair. At the creation notional a USD crypto cell's round trip rises by 20 bps, against the 160 bps registry fee round trip at Tier 1.
- **Gate** (pre-registration amendment 5, written before any code changed): I10 is redefined to the ruled charge, and its plant (the floor's gap dropped) still turns it RED. GREEN on seeds 20261026, 7 and 715403, 11 of 11 invariants and 11 plants RED; a re-run is byte-identical. Records: `run_r920_seed<N>.json`; 887's and 909's records are untouched. I8 is unchanged: every lookup known before the record is byte-identical to the pre-fold registry, so Kraken's history is unchanged.
- **Agreement:** the owner's statement (920) and Kraken's published schedule agree on the route and the rate. Neither measures the GBP/USD book's spread, so the figure is a floor and is labelled one on every leg. The account's balances were not read (read-only, and not needed for the ruled charge).
