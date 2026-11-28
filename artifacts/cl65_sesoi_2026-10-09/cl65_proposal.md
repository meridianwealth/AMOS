# CL-65 decisions 2 and 3: proposal for ratification, break-tested (2026-10-09)

This is research only. No existing file, vault note, ledger entry or git state was touched. New files:
`scripts/mc_cl65_sesoi_v2.py` and `artifacts/cl65_sesoi_2026-10-09/` (`result.json`, `run.log`, `stdout.txt`).
The seed is 20261009. Two runs gave byte-identical output, sha1 `2a087fbbbaad`. Input sha1s are in `result.json`.

Grades: A = peer-reviewed; D = our own measurement or simulation; E = chosen a priori, to be pre-registered.

Settled and not re-opened:
- 619: R-ECON-1 and R-ECON-2, as ratified.
- 624: the SESOI is tied to capital; lean to power; forward is the second filter.
- 642/643: no holdout is re-read for a verdict. The re-judge below reads recorded statistics and analytic power only.
- 651/662: T-R7's dial-crossed demote and T-R14's retire.
- 665: ruling C, £10,000 a venue, L = 30%, MXNZAR VOID.
- T-R12: cost is pooled per family × venue.
- R-B (291): the dial comes from the registry.

---

## 0. The two formulations to ratify (plain words)

**Decision 2: the SESOI.**

> *"The smallest edge worth finding is the smallest edge our economics rule (R-ECON-1) would fund at the size our
> risk framework actually gives that strategy. It is worked out per strategy from four things that are not its
> results: the cost book's all-in price at that size, the instrument's volatility, and how often and how long that
> kind of strategy trades. It is used to label a test as confirmatory or exploratory and to plan how much evidence
> we need. It is never a pass mark: no test kills an edge for being below it. It is re-worked whenever capital,
> L, the cost book or R-ECON-1 changes."*

The figures today, in annualised net Sharpe, at £10,000 and L = 30%:

| Venue / class | Median | Middle half | Old figure (defective) |
|---|---|---|---|
| IBKR US equities | **0.16** | 0.08–0.34 | 0.684 (about 4× too high) |
| IBKR FX crosses | **0.46** | 0.22–0.87 | 0.471 (close by coincidence) |
| Kraken crypto | **0.63** | 0.33–1.11 | 0.145 (about 4× too low) |

The ranges cover the registered instruments × 16 strategy families. The middle-half column is the 25th to 75th percentile. Each cell's own figure is in §2.4.

**One figure per venue is not proposed.** Within one venue the family alone moves the SESOI by more than 100×. For AMD it runs from 0.004 for log_corridor to 0.75 for martingale_dca. A single number per venue would be wrong by more than 10× for most families.

**Decision 3: the cost the forward gate reads.**

> *"Every cost the forward stage judges is the all-in cost (fees, spread, per-order minimums and flat fees, and
> impact where the cost book has it) at the size the risk framework deploys the strategy, from the cost book as of
> the day. That applies to whether costs have overtaken the strategy's edge (T-R7), to whether a dead edge is
> retired (T-R14), and to whether the cost model is right (T2's containment and precision tests). For that last test,
> each fill's fixed fee is restated at the deployed size, because the cost book knows it exactly. The cost at the
> £25 pilot is shown as a label and never decides anything."*

---

## 1. What the SESOI is FOR: consumers, and the unit each reads

R4 routing was used: the code and the record first, with file and quote for each claim.

| Consumer | What it reads today | Unit | Should it read the CL-65 SESOI? |
|---|---|---|---|
| **§18 confirmatory/exploratory label** (CL-41's proposed confirm line; vault `01-architecture/S18-edge-validation.md`: *"detection_power (computed power at the registered effect size and threshold) … below 0.80 … registered only as exploratory"*) | nothing yet: §18's fields have zero code occurrences (CL-41 §4) | annualised net Sharpe; the door's MinTRL is per-bar Sharpe × √bars/yr (`mc_cl41_required_depth.door_power`) | **YES. This is its main use** |
| **CL-140(b) retry block** (643: *"a MinTRL-sized block of genuinely new data"*; CL-41 notes *"the Sharpe the block is sized at is not named"*) | unnamed | calendar years | **NO.** At the SESOI the block is 4 to 900+ years (§2.4): IBKR equities 47–916 years, CHFZAR 26 years. Sizing the block this way would end retries, which loses edges and breaks 624. Size it at CL-41's park ceiling instead. That ruling belongs to CL-41 |
| **T-R14 forward edge check** (`adaptive_apex/research/forward_edge_check.py:57`: *"THE SESOI IS THE STRATEGY'S OWN REGISTERED COST … SESOI = registered round-trip cost … x the rule's own trades per bar"*) | **a different quantity under the same name**: break-even, priced at the RATE dial (`:357 rt = dial.dial_bps`) at the pilot notional | gross bps per bar | **NO.** Keep break-even, which is the lowest edge worth keeping and so the 624 direction, but price it all-in at the deployed size (Decision 3). Using R-ECON-1's bar here would retire 26–36% of null and sub-bar BTC strategies, *and* 13% of profitable ones (§3.3). Two meanings under one name meets R4(a)'s pattern; rename the T-R14 one "break-even floor" |
| **KC2 return floor** (`research/robustness_gate.py:557`, threshold 0.50 of a return ratio against buy-and-hold) | the comparator ratio | a ratio | **NO.** KC2 asks whether the strategy beats holding the instrument, which is a different question. It does not read a SESOI and should not |
| **Sufficiency attribution** (`research/sufficiency_attribution.py`, MinTRL calendar multiple; `minimum_detectable_sharpe` its inverse) | the holdout Sharpe | calendar years | **Report only.** "Detectable at this span" can sit beside the SESOI as context. It never decides |
| **The economics gate** (R-ECON-1, applied at the deployed size by the ratified framework, `mc_portfolio_risk_thresholds.proposed_weights` → `econ`) | backtest gross capture against cost at size | bps per trade | It is the **source** of the SESOI and does not read it |

**Units.** The SESOI is stated in annualised net Sharpe, because that is what the door and §18 consume. It has the same content as R-ECON-1's per-trade net bar, `max(3c, 50 bps)`. The two are linked by `SR = net_bar × √N / (σ_bar × √h)`.

---

## 2. Decision 2: derivation, figures, break-test

### 2.1 Definition and why

The definition follows Lakens 2018 (A, via `research/R-I50-door-rulings.md` §5; **CITED, not re-read at origin**): the smallest effect that would change a decision.

Here the downstream decision is ruled: R-ECON-1 (619) funds a strategy only if its backtest gross capture is at least `max(4c, c + 50 bps)`. The cost `c` is taken at its deployed size (665 C). An edge found below that bar is refused at deployment anyway, so missing it costs nothing. An edge above it is a missed discovery. This is R-I50 §5's method as 624 adopted it, re-pointed from the defective budget floor to the ratified framework.

```
net_bar(c) = max(4c, c + 50) - c        # R-ECON-1 as coded: 2.0 / 0.5 and (gross - c) x 0.5 >= 25
SESOI      = net_bar(c) x sqrt(N) / (sigma_bar x sqrt(h))
```

### 2.2 Provenance of every input (R1)

| Input | Value / source | Basis |
|---|---|---|
| c | all-in round trip from `build_default_registry()` via `cost_dial.resolve_cost_dial` (its `at_notional.total_round_trip_bps`), BUY + SELL_TO_CLOSE, as of 2026-10-09 | primary (the ratified schedules) |
| Size | `prt.proposed_weights` at L = 0.30, **risk-only**: every cell is given an unreachable capture, so R-ECON-1 cannot drop it and the size depends on vol, correlation and gaps alone. **I1: it reproduces the ratified L=30 table to the pound** (AIQUY 2,148; AMD 674 + 674; CHRW 1,695; CHFZAR 4,280). A NEW cell is sized as it would be on joining that book: AMD 516, CHRW 1,163, AIQUY 1,505, ATEYY 802, CHFSGD 4,949, CHFZAR 2,698, BTC 1,232, XRP 669 (GBP) | ratified framework (665) |
| GBP/USD | 1.32287, close of 2026-10-08, `data/cache/GBPUSD_FOREX_daily.csv`. The earlier break-tests used 1.32123; the cache has since been revised. Sensitivity ±5% moves no SESOI by more than 0.002 | derived from data, dated |
| Share price | last cached close (AMD 620.68) | as the capital break-test |
| σ_bar | the instrument's own demeaned daily returns, 2016-10-03 to 2026-10-08, outlier policy applied. **Not edge.** Class census over the cache (5 years) for sensitivity: equities n 711, median 1.91%/day; FX n 157, 0.54%; crypto n 279, 6.5% | derived from data |
| N, h | the family's population profile (`artifacts/cl41_required_depth_2026-10-09/result.json` `family_profiles@1d`, 10 real instruments a family). **Never the cell's own trade record** | D, another session's measurement |
| R-ECON-1 | HAIRCUT 0.5, MIN_E2C 2.0 (ratified, 619); **MIN_NET 25 bps: no ruling found**. `config/system.yaml` carries it from the initial commit `49b3b1c`, and 619's ratified text states only the 4× | primary / **flagged** |
| Bars a year | 252 equities, 260 FX, 365 crypto | E |

### 2.3 Kraken: which rung can the account actually reach?

- **The rule.** The 60 bps rung needs USD 2,500 of trailing 30-day volume before the leg (registry `KRAKEN_SPOT_RETAIL_LADDER`, from the account's own TradeVolume response, grade A).
- **Size of one leg.** At framework size a BTC leg is USD 1,630 and an XRP leg USD 884. No single leg reaches 2,500.
- **Simulated share of legs on 60** (Poisson entries, family holds, 20 years; E):

  | Strategies active | BTC breakout | BTC macd | BTC rsi_reversion |
  |---|---|---|---|
  | 1 | 26% | 49% | 0% |
  | 2 | 65% | 86% | 13% |
  | 4 | 92% | 99% | 42% |

- **Reachable only with several active crypto strategies.** Today none is active: 0 crypto passes.
- **Recommendation.** Price the SESOI at the **measured** rung, 80, as `resolve()` already does. Pricing a rung the account has not reached is self-fulfilling, as the capital break-test found.
- **The 60 rung is a scenario only.** With every leg on 60 it lowers a Kraken SESOI by about 25% (BTC breakout 0.95 → 0.71).

### 2.4 Today's passes, judged again under the SESOI

There are 14 distinct passes. MXNZAR's two are VOID, which leaves 12. Five of those are registry-ABSENT and **UNPRICEABLE**: ABBN.SW, 009150.KO, DPLM.LSE, MCK.US and PSO.US have no SESOI, no economics and no deployment, and there is no silent zero.

| Cell | Size £ (L=30) | All-in c bps | SESOI | Holdout yrs | Door power at SESOI | §18 label (old figure → label) | Holdout net SR at size* | R-ECON-1 at size / at £25 pilot | Retry block if sized at SESOI |
|---|---|---|---|---|---|---|---|---|---|
| AIQUY divergence | 2,148 | 19.3 | 0.241 | 6.1 | 0.15 | EXPLORATORY (0.684 → EXPL) | 0.83 | pass / FAIL | 47 y |
| AMD breakout | 674 | 8.3 | 0.080 | 9.0 | 0.08 | EXPLORATORY (EXPL) | 1.03 | pass / FAIL | 426 y |
| AMD ma_cross | 674 | 8.3 | 0.054 | 9.0 | 0.07 | EXPLORATORY (EXPL) | 0.93 | pass / FAIL | 916 y |
| CHRW rsi_reversion | 1,695 | 4.4 | 0.062 | 7.0 | 0.07 | EXPLORATORY (EXPL) | 0.92 | pass / FAIL | 693 y |
| CHFZAR stretch | 4,280 | 8.8 | 0.324 | 5.5 | 0.19 | EXPLORATORY (0.471 → EXPL) | 0.68 | pass / FAIL | 26 y |
| ATEYY macd (unfunded) | 802 (new) | 63.1 | 0.538 | 6.0 | 0.37 | EXPLORATORY (EXPL) | 1.20 | **FAIL** / FAIL | 9 y |
| CHFSGD stretch (unfunded) | 4,949 (new) | 13.6 | 0.784 | 6.5 | 0.64 | EXPLORATORY (EXPL) | −0.44 | **FAIL** / FAIL | 4 y |

\*The holdout net Sharpe is informational. It is the reused holdout (642), from the joint replay, and is never a verdict.

**What this changes on today's book:**
- **The funded set: nothing.** The ratified framework already judges R-ECON-1 all-in at the deployed size. It funds the same five cells, £9,471 gross if all were open.
- **The §18 labels: nothing.** All 7 priced passes are EXPLORATORY under both the new and the old figures.
- **What does change:**
  - **The figures.** IBKR equities fall about 3–13× per cell (class median 4×), Kraken rises about 4–10×, and FX is per cell.
  - **CL-41's "SESOI@10k" option.** It used the old figures and must be re-run per cell. Its recommended split parks at the 1.5 ceiling, so the SESOI only labels there.
  - **The meaning: the SESOI never decides a pass.**
- R-ECON-1 at the £25 pilot fails every cell, which confirms why ruling C made the pilot a label.

### 2.5 Break-test results

| # | Attack | Result |
|---|---|---|
| I1 | Do the framework's sizes reproduce? | **GREEN.** The risk-only sizes equal the ratified L=30 table to the pound (5/5) |
| I2 / P | Circularity: does a cell's own edge move its SESOI? (Forbidden: CL-41 S2 measured that a SESOI taken from a cell's own Sharpe loses 81% of real s=0.5 edges) | **GREEN.** Multiplying each cell's recorded capture by 0.5 or 2 leaves its SESOI identical to 1e-12. The inputs are registry, risk-only size, the instrument's vol and the family's population N/h. The own-edge comparator moves (RED, as a plant must). Using a cell's OWN trade rate instead of the family's moves the SESOI by at most 0.02 (§2.4 "own N"); the family's is used because it is fixed before the cell runs |
| F1 | **Does it falsely kill real edges?** (planted per-trade worlds: Student-t(4), holdout 1.5 / 2.75 / 5.5 years, dev 3× the holdout, 4,000 worlds a row, edges from null to 3× the bar, six real cell configurations) | **As proposed, a label: 0 added kills by construction.** The funded set is the door as built ∧ R-ECON-1, unchanged. **The rejected use, the SESOI as the door's null hypothesis, loses up to 94% of economic edges relative to today** (BTC macd at the bar, holdout 2.75 years: 0.403 → 0.024). It loses half or more on CHFZAR and AIQUY at 2× the bar (0.347 → 0.176; 0.263 → 0.145). **That is why the SESOI must never be a pass mark (624)** |
| F1b | The old figures used the same way | On IBKR the old 0.684 kills nearly everything (AIQUY at 2× bar: 0.263 → 0.039; AMD → 0.006). On Kraken the old 0.145 is too lax. **Wrong both ways, as suspected** |
| F2 | **Does it let uneconomic edges through?** | Not through the SESOI; it decides nothing. What lets them through is the door ∧ R-ECON-1 on IBKR equities, where costs are tiny. AMD's null is funded 2.0% of the time and an edge at half its cost 2.1%, against 3.7% at the bar: **the door has no power at these Sharpes (0.08) on any span the estate has.** On Kraken, sub-cost edges are funded 0.0–0.2%. The forward stage cannot catch them either: T-R14 at all-in break-even retires a null in 5 years only 0.3–1% of the time (§3.3). **The real guard on IBKR equities is breadth and the forward record, not a hurdle.** This restates CL-65's measured row; it is not new |
| F3 | Small N | Holdout 1.5 years: AIQUY at 2× the bar is funded 20% of the time, CHFZAR 27%, BTC breakout 84%. As a label, the SESOI adds no loss at any N |
| S | **Sensitivity** (six representative cells) | Vol ±25% → SESOI ∓20–33%. Trade rate ×2 (half the hold) → ×2. Size ×0.5 → CHFZAR 0.32 → 0.47 and AIQUY 0.25 → 0.30, with equities and crypto flat. Spread ×2 → AIQUY 0.25 → 0.49 and BTC 0.95 → 1.89, with flat-fee cells unmoved. GBP/USD −5% → ≤ 0.002. **Dropping the unruled MIN_NET 25** (ratified text only) → AMD 0.080 → 0.051, CHRW 0.062 → 0.022, with FX and crypto unmoved where 4c binds. **R-ECON-2's 0.75 haircut, if triggered** → −32% to −45%. Kraken 60 rung → −25%. **The SESOI is most sensitive to the family's trade rate and the instrument's vol, which are both inputs fixed before a cell runs** |
| R | Settled rulings | None changed. R-ECON-1 is used as coded, and the MIN_NET discrepancy is flagged, not resolved. 624's direction is honoured (no pass mark). 643's retry block is NOT sized at the SESOI (that is CL-41's ruling). 665's sizes are reproduced exactly. MXNZAR is excluded |
| D | Duplication (`tools/capability_inventory.py --check sesoi`: 4 modules) | The SESOI should be **one function composing** `cost_dial.resolve_cost_dial` (cost), the framework's sizing (once 665's wiring row builds it) and R-ECON-1's constants. It replaces `scripts/derive_cl65_sesoi.py`. It must NOT reuse `budget_estimator.cost_floor_gbp`, which is measured wrong again today: AMD £34,186 against an all-in of 10.7 bps at £516; CHRW £11,002; CHFZAR £11,703. `forward_edge_check`'s "SESOI" is a different quantity and should be renamed. `cost_surface`, `screen_core.cost_gate` and the judge's `cost_speed_limit` (Carver ⅓ at the loop's toll constant) do not consume it |

---

## 3. Decision 3: all-in at the deployed size vs rate-only at the forward gate

### 3.1 What the forward stage does with cost today (code read)

**1. T2 (c) containment and (d) the CI gate**, in `promotion_judge.t2_promotion_gate`:
- **What they compare.** Each fill's shortfall (`t2_live_run._paper_fills_bps`: *"Per-fill paper shortfall vs decision price"*, explicit + implicit) is set against `cost_dial.dial_bps`, *"the RATE round trip (size-invariant …)"*.
- **Why rate was chosen.** All-in at the £25 pilot would make (c) *"TRIVIALLY TRUE"*.
- **Its status.** The module says itself that the choice is *"CHOSEN ON THE GATE'S OWN CONTRACT, UNRULED"*. So it is open to this decision and not settled by R-B, whose ruled text is only *"the instrument's schedule as of the cycle day, round trip"*.

**2. T-R7's cost channel**, in `forward_feedback.attribute`:
- **What it compares.** `observed_cost_bps` is the paper fills' mean shortfall (`forward_intake`). Paper charges the class constant `asset_access.SIDE_COST_BY_CLASS` per side, with **no minimum** (register row G10). That is compared against the F28 capture.
- **The consequence.** No flat or minimum ever enters the comparison.

**3. T-R14's break-even** is the rate dial × trades per bar, with the dial resolved at `pilot_notional_gbp` passed in as USD (the known G7).

**4. Economics at deployment** is NOT a T2 condition. The ratified framework applies R-ECON-1 at the deployed size when it sizes the book (665).

### 3.2 Why "all-in at the deployed size, with the pilot as a label" is the coherent answer

- **Ruling C (665)** says economics is judged at the capital actually deployed and the pilot's cost is a label. Rate-only judges no size at all. All-in at the pilot is exactly what C removed.
- **The flat and minimum terms are contractual.** The registry knows them exactly at any size. So the like-for-like comparison in (c) and (d) is "fill restated at the deployed size" against "all-in at the deployed size". That leaves the uncertain part (spread and slippage) as the thing measured, without the pilot-size artefact.
- **T-R12 still holds.** It pools what is common to a family × venue: the restated variable part is. Each member's dial is its own all-in. The pool keeps `pool_dial`'s minimum over members, which is the conservative choice already made (AMD members at £500 / £674 / £1,500 / £4,000 read all-in 11.06 / 8.32 / 4.00 / 1.80, against a common rate of 0.585).

### 3.3 Break-test results

All results use the shipped `contain()`, `shortfall_ci_gate()`, `attribute()` and `edge_state()`.

**(c) containment, P(contained) at n = 60, 500 worlds.** Per-fill noise sd is 2 or 5 bps (E, swept, because no real dispersion exists yet).

| Instrument, scenario | rate (today) | all-in @ deployed | all-in @ pilot | **like-for-like (proposed)** |
|---|---|---|---|---|
| AMD, live fills at deployed size, cost model RIGHT (sd 2 / 5) | **0.000 / 0.000** | 1.000 / 0.988 | 1.000 / 1.000 | 1.000 / 0.988 |
| CHFZAR, same | **0.000 / 0.000** | 1.000 / 0.996 | 1.000 / 1.000 | 1.000 / 0.996 |
| CHRW, spread 3× the registry (model WRONG), sd 2 / 5 | 0.000 / 0.000 | 0.062 / 0.004 | **1.000 / 1.000** | 0.062 / 0.004 |
| AIQUY, spread 3× (WRONG) | 0.000 | 0.000 | **1.000** | 0.000 |
| AMD, live fills at the £25 PILOT, model right, sd 2 | 0.000 | 0.000 | 1.000 | **1.000** |
| Paper **as today**, the recorded constant (AMD 5.51; CHRW 5.51; CHFZAR 17.8 per fill) | **AMD, CHRW, CHFZAR: never** | AMD yes; CHRW and CHFZAR no | all yes | — |

**How to read the containment table:**
- **Rate-only fails correctly modelled strategies.** For every instrument with a per-order minimum or flat fee (AMD, CHRW, CHFZAR), a correctly modelled strategy is **never contained**. A real fill at the deployed size pays the minimum, and the rate dial leaves it out. Once fills accrue, those strategies are held at T1 for good: real edges lost, against 624.
- **All-in at the pilot is blind.** It contains a 3× spread error every time, as the module itself warned.
- **The proposed like-for-like reading separates the two cases.** It contains the right model, catches the wrong one where the error is large against the dial, and works on pilot-size fills.
- **A limit the proposal does not fix.** The fill is PER SIDE and the dial is ROUND TRIP, which gives about 2× slack. So a 3× spread error is missed on AMD and CHFZAR, where flats dominate. This is a lead to route (§5), not this decision.

**(d) the CI gate: median fills to meet T-R3's half-width ≤ 25% of the dial** (model right, fills at the deployed size):

| Instrument | rate dial (limit) | sd 2 | sd 5 | all-in @ deployed (limit) | sd 2 | sd 5 |
|---|---|---|---|---|---|---|
| AMD | 0.585 (0.15 bps) | 1,920 | **never ≤ 3,000** | 8.32 (2.08) | 30 | 60 |
| CHRW | 1.82 (0.45) | 120 | 960 | 4.44 (1.11) | 30 | 240 |
| CHFZAR | 1.71 (0.43) | 240 | 960 | 8.77 (2.19) | 30 | 30 |
| AIQUY | 18.71 (4.68) | 30 | 30 | 19.32 (4.83) | 30 | 30 |

On the rate dial, a cheap instrument must know its sub-basis-point rate to ±0.15 bps. That precision does not matter economically and is out of reach: AMD trades about 5 times a year. All-in asks for the cost to within a quarter of what the strategy actually pays, which is T-R3's intent.

**T-R7 cost channel (the shipped `attribute`).** CHFZAR at £1,500 has a planted F28 capture of 11.8 bps, between its rate (1.7) and its all-in (21.9). Under rate it reads *"bad luck only"*; under all-in at the deployed size it reads ***"cost crossed"***. Rate-only never demotes a strategy whose costs, at the size it trades, have overtaken its edge.

**T-R14 (the shipped `edge_state`).** The table gives P(retire within 5 years), 300 worlds a cell, asked at every block (anytime-valid). Columns are the four ways of pricing the break-even:

| Cell, true edge | rate (today) | **all-in @ deployed** | all-in @ pilot | R-ECON bar (rejected) |
|---|---|---|---|---|
| CHFZAR, null | 0.000 | 0.003 | 1.000 | 0.017 |
| CHFZAR, edge at 2× the bar (truly economic) | 0.000 | 0.000 | **1.000** | 0.000 |
| AIQUY, null / 2× the bar | 0.000 / 0.000 | 0.003 / 0.000 | 0.133 / 0.017 | 0.007 / 0.000 |
| BTC breakout, null | 0.010 | 0.003 | 0.003 | 0.363 |
| BTC breakout, 1.5× all-in (profitable, below the bar) | 0.000 | 0.003 | 0.000 | **0.130** |

**How to read the T-R14 table:**
- **The pilot price is unacceptable.** It retires every CHFZAR edge, however good.
- **The R-ECON bar is also unacceptable here.** It retires 13% of profitable BTC edges.
- **All-in at the deployed size never retires a genuine edge** (≤ 0.3%).
- **An honest limit at today's sizes.** T-R14 has almost no power to retire a dead IBKR or Kraken edge within 5 years (≤ 1%). The forward record will be slow, which CL-65's measured row already says.

**Economics under each cost reading, on the real cells** (R-ECON-1 with the recorded capture):

| Cell | rate-only | all-in @ deployed | all-in @ £25 pilot |
|---|---|---|---|
| AIQUY, AMD ×2, CHRW, CHFZAR | pass | pass | **FAIL (all five)** |
| **CHFSGD stretch** (capture 54.2) | **pass** (bar 51.4) | **FAIL** (bar 63.6 at £4,949) | FAIL |
| ATEYY macd | FAIL | FAIL | FAIL |

**CHFSGD is a real case, not a plant.** Rate-only admits a strategy that R-ECON-1 at its real size refuses. The planted version: CHFSGD at £800 with a capture of 179.6 passes rate-only and fails all-in (R-ECON-1's all-in bar is 307.8 bps).

### 3.4 What changes on today's book

**No verdict moves today.** No strategy has the 30 fills (c) and (d) need, and the funded set is the framework's.

**What it would prevent:**
1. **Permanent false holds once fills arrive.** AMD, CHRW and CHFZAR can never be contained against the rate dial. Paper as charged today already reads "never" for those three.
2. **A blind economic channel at T-R7.**
3. **Rate-based economics admitting CHFSGD-type cells.**

**What it changes in numbers.** T-R14's break-even rises:
- CHFZAR: 0.037 → 0.190 bps a bar.
- AMD breakout: 0.012 → 0.172.

That is still far below any genuine edge.

**Its dependency.** Paper must charge the registry at size. Today it charges class constants with no minimum: equity 5.51, FX 6.2 explicit, crypto 80. That is register row **G10 `CP-PAPER-SIG`**, already OPEN and sequenced after Z01. Until G10 lands, paper's (c) reading compares a convention with the cost book, whichever dial is chosen.

---

## 4. Governance questions (his, not engineering's)

1. **Ratify Decision 2's formulation**, i.e. the method, with the figures as derived today. Re-derivation is mechanical when capital, L, the registry or R-ECON-1 change.
2. **R-ECON-1's 25 bps net floor** (`min_net_edge_bps`, config since the initial commit, **no ruling found**; 619's text says only *"four times"*). Is it part of R-ECON-1? It moves IBKR-equity SESOIs by up to about 3× (CHRW 0.062 → 0.022) and decides funding of IBKR cells near cost. **This is a blank bracket for engineering. The figures above use the code as it stands.**
3. **§18 consequence (from CL-41, sharpened here).** At the SESOI, **no single-instrument cell in the estate can ever be confirmatory**: 80% power needs 59 to 2,093 holdout years on the five funded IBKR cells (10 and 21 years on the two unfunded ones), and a median of about 15 holdout years across Kraken families (BTC breakout 7, macd 3). §18 says an exploratory result *"cannot promote an edge through section 19"*. Two questions follow:
   - Should the label apply to new cells only?
   - Is confirmatory weight to come from breadth (pooling, CL-45/51) and the forward stage? That is 624's "forward as the second filter".
4. **CL-140(b)'s retry block must not be sized at the SESOI** (47 to 916 years on IBKR). That ruling belongs to CL-41, where the park-ceiling option exists.
5. **Ratify Decision 3's formulation.** It changes one line in `t2_live_run` (the dial), the T-R7 observed-cost basis, and `forward_edge_check`'s notional and its use of `dial_bps`. All are engineering builds once ruled; **G10 is a dependency, not a blocker.**

## 5. Leads found on the way (routed only as far as stated; to log through `tools/log_fault.py`, since I may not write)

- **The per-fill shortfall is compared with a round-trip dial.** Read at R4 steps 2 and 3:
  - `scripts/t2_live_run.py:177`: *"Per-fill paper shortfall vs decision price, bps"*.
  - `adaptive_apex/testing/cost_dial.py:36`: *"`dial_bps` is the RATE round trip"*.
  - `containment.contain`: *"abs(mean) + hw_uniform <= dial"*.

  This gives containment about 2× slack. **R4(c) applies: the slack is not proven harmless.**
- **"SESOI" has two meanings in the estate.** One is `forward_edge_check`'s break-even; the other is CL-65's R-ECON flip. Rename the first.
- **`budget_estimator.cost_floor_gbp` is still in T2's status rows** (`t2_live_run._budget_for`, `capital_gbp=1000.0`). It is still wrong both ways today, as the capital break-test found (F3 there).
- **624 and R-I50 §5 use "cost ratio" differently.** 624 means the false-pass against missed-edge cost (Harvey–Liu). R-I50 §5 conflates it with the cost-to-edge ratio. That is R4(a): name the one owed before its session.

## 6. Limits

- Per-trade returns are iid Student-t(4). The door is modelled as a one-sided per-trade t-test, which CL-41's I2 shows is within 0.03 of the estate's door; this is not re-proven here.
- There is no regime and no decay.
- Family N and h are population medians, and h is capped so occupancy does not exceed 1.
- Every IBKR and Kraken schedule is interim/UNMEASURED by grade. **Under R4(c), a declared gap places no bound on c.** The spread ×2 sensitivity is the only proxy.
- Fill dispersion for (c) and (d) is a priori (2 and 5 bps), because paper has zero dispersion.
- Sizes are the framework's research implementation (`mc_portfolio_risk_thresholds`); 665's wiring row has not built the live one.
- The Kraken tier simulation is a Poisson process (E).
- Lakens and Harvey–Liu are cited via R-I50 and not re-read at origin.
