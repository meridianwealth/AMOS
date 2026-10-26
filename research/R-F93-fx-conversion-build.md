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
