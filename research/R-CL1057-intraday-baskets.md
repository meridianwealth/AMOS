# R-CL1057 — baskets on sub-day bars (F176, CL-1057): the four steps

Session A3, worktree wt-A3, 2026-12-04. Hand: F176-MULTI-INSTRUMENT-LANE, dispatched by amos-assistant. The row was
logged on Hussain's word, "yes to both" (ledger addendum 1588, item 2): *"Intraday baskets are logged through the door
as a research row, to go through the four steps (costs measured first, one class and one session per basket)."* This
is a research row. Nothing is built before the four steps are READY, and the build is provisional after that.

**Four-step: step 1 of 4**

## 1. Step 1 — the finding, and each option broken alone on our own records (2026-12-04)

### 1.1 The owners, quoted

- **The row (vault CL-1057):** *"No basket has ever been studied on sub-day bars: both basket paths (the basket lane,
  CL-697, and the bucket basket hold, CL-401) were designed and measured on 1d bars only."*
- **The basket lane** (`adaptive_apex/research/basket_lane.py`, module docstring):
  - its purpose: *"A daily rule then has about 2,250 holdout bars and fails the sample-sufficiency door, which MinTRL
    says is reached by years or by BREADTH, never by more bars of the same span."*;
  - what it is ruled to hold: *"US: a basket of 3 ... AMD, LIN, COST. fx: a basket of 2, EURUSD and CHFZAR ... No
    basket for commodity or other non-US equities; no crypto lane."* (ledger note c4fe9d04).
- **The basket lane's state** (the same module, PART 2b): *"both ruled baskets are refused at KC because no
  kill-criteria reading is admissible for a basket yet ... The lane judges no basket until a basket KC is designed"*
  (ledger note c1703b0e).
- **The bucket hold:** `bucket_verdict.MIN_BARS` is 750. R-CL401-1 is ruled for daily bars only (addendum 1588).
- **The cost door** (`scripts/loop_background.py` judge_survivor, lines 2755 and 2777-2779):
  `vol_ann = math.sqrt(v_dev) * math.sqrt(252)`, `sr_g = sharpe(gdev) * math.sqrt(bars_per_year)`,
  `cost_sr = (trips * bars_per_year * cost) / vol_ann`, `ceiling = sr_g / 3.0`.

### 1.2 What the records show

All figures come from `research/cl1057/measure_step1.py` on the live stores, 2026-12-04, with its output
`measure_step1.out.json` beside it. They are derived from data (`data/loop_state/bg_failures.jsonl`, 7,049 judged
cells; `bg_passes.jsonl`, 57 passes).

**Costs first.** The cost door, as recorded, for every judged sub-day cell:

| Class | 15m pass / read | 1h | 4h | 8h | 1d (for scale) |
|---|---|---|---|---|---|
| US equity | 0 / 173 | 0 / 177 | 32 / 155 | 15 / 34 | 1,236 / 1,673 |
| fx | 0 / 23 | 0 / 54 | 2 / 142 | 12 / 120 | 66 / 298 |
| crypto | 0 / 70 | 10 / 109 | 15 / 66 | 19 / 61 | 12 / 72 |
| non-US equity | 0 / 13 | 0 / 34 | 6 / 62 | 5 / 24 | 230 / 312 |

- **No 15m cell in any class has ever passed the cost door** (0 of 279 read). No sub-day cell is among the 57
  passes.
- At 15m the recorded median cost is 16x (crypto) to 43x (fx) its ceiling.

**A defect inside the cost door, found here and logged as CL-1061** (F10-LOOP-COST-INPUT, owner A13; vault dfc91d76,
door lines f928c5aa). The door annualises the strategy's volatility with sqrt(252) at every bar size, and the cost
and the ceiling with `BARS_PER_YEAR`. So the recorded ratio of cost to ceiling is
`3 * trips * cost * sqrt(BARS_PER_YEAR) / (mean * sqrt(252))`, where the honest ratio is `3 * trips * cost / mean`
(cost per bar against a third of the gross mean return per bar). The overstatement is sqrt(BARS_PER_YEAR / 252):
11.8x at 15m, 5.9x at 1h, 2.95x at 4h and 2.08x at 8h. Each recorded ratio divided by that factor:

| Class | 15m pass / read, corrected (median ratio) | 1h | 4h | 8h |
|---|---|---|---|---|
| US equity | 14 / 172 (3.06) | 26 / 172 (1.96) | 107 / 150 (0.59) | 25 / 34 (0.49) |
| fx | 0 / 23 (3.68) | 8 / 54 (2.20) | 35 / 141 (1.66) | 40 / 115 (1.35) |
| crypto | 18 / 70 (1.35) | 44 / 109 (1.06) | 37 / 66 (0.50) | 27 / 60 (1.25) |
| non-US equity | 0 / 13 (3.18) | 5 / 34 (2.63) | 37 / 61 (0.73) | 12 / 22 (0.89) |

- Corrected, cost still refuses most 15m and 1h cells (median ratio 1.1 to 3.7) and passes about half of 4h and 8h.
- Measured, not assumed: the corrected ratio depends on no annualisation, so `BARS_PER_YEAR`'s 24-hour count for an
  equity session does not enter it.

**What a basket does to the cost door.** The honest ratio is cost per bar over a third of the gross mean per bar,
and volatility cancels out of it. An equal-weight basket's gross mean is its members' mean, and its cost per bar is
its members' mean of `trips * cost`, each at N/B (`basket_lane.member_cost`). So **a basket's cost ratio is its
members' average ratio, made worse by any member whose fee is flat** (a smaller notional pays a larger rate:
CL-765's mechanism). Diversification lowers the basket's volatility and raises its Sharpe, but it moves the cost
door not at all. A basket buys breadth for sample sufficiency. It does not buy cost.

**Sample sufficiency at sub-day.** It passes 19 of 173 US 15m cells and 20 of 177 US 1h cells, against 111 of
1,673 at 1d: about one in ten at every bar size. So the sub-day cells do not fail sufficiency more often than the
daily ones. Their failing door is cost.

**The basket lane's own record.** `data/loop_state/bg_basket_refusals.jsonl` does not exist in the live tree.
CL-697 part 2b's refusal writer is on HEAD, but no refusal row has reached the live store. Not checked: whether the
running release carries part 2b.

### 1.3 The options, each broken alone

| Option | What it studies | Cost door (corrected medians) | Reachable today |
|---|---|---|---|
| (A) No sub-day basket; record why | nothing | — | yes |
| (B) 15m or 1h baskets, one class and one session each | the ruled US 3 and fx 2 on 15m and 1h | 1.96 to 3.68: fails | no: refused at KC like every basket |
| (C) 4h and 8h baskets only, one class and one session each | the ruled US 3 and fx 2 on 4h and 8h | 0.49 to 1.66 | no: refused at KC |
| (D) The study waits for CL-1061's fix and a basket KC | — | — | — |
| (E) A sub-day crypto or non-US basket | a new lane | 0.50 to 3.18 | no: no crypto lane, no non-US basket (c4fe9d04) |

- **(A) No sub-day basket.**
  - Broken: it closes the question on a door that CL-1061 shows is wrong for every sub-day cell. Recorded passes
    would understate the corrected ones about 4x (116 against 435 of 1,296).
  - Not broken: even corrected, a basket cannot pass a cost door its members fail on average (1.2), and 15m/1h
    members fail it at the median in every class.
- **(B) 15m and 1h baskets.**
  - Broken on cost: the corrected median ratio is 3.06 (US 15m), 1.96 (US 1h), 3.68 (fx 15m), 2.20 (fx 1h). A basket
    keeps that ratio, or worsens it at N/B.
  - Broken on reach: the ruled baskets are refused at KC (c1703b0e), so a 15m basket would be refused at KC too.
    Studying it does not make it judgeable.
  - Not broken: data. The 15m series are held (bg_data_gate.json, 634 of 657 on eodhd).
- **(C) 4h and 8h baskets.**
  - Not broken on cost for US: corrected medians 0.59 (4h) and 0.49 (8h), below 1. For fx it is still broken: 1.66
    and 1.35.
  - Broken on reach: as (B), refused at KC.
  - Broken on session: a US equity 4h bar on a 6.5-hour session is not a 4-hour bar. How the vendor cuts it is not
    measured here; step 1 again owes it.
  - **Broken on its premise:** at 4h and 8h, sufficiency already passes 10 of 155 and 2 of 64 US cells. Whether
    breadth is what those cells lack is not shown. The row's premise, that sub-day bars of one span cannot buy
    sufficiency, holds for daily cells by the lane's own basis. It is untested at 4h.
- **(D) Wait.**
  - Broken: R2 and the 2026-12-01 standing rule, "a ruling never parks a build". The study can run now on corrected
    figures; only a judged basket waits on a basket KC.
  - Not broken: a basket judge cannot exist before a basket KC. That is c1703b0e's own route.
- **(E) A sub-day crypto or non-US basket.**
  - Broken: it re-opens c4fe9d04 (no crypto lane, no non-US basket), a settled ruling.
  - Not broken: crypto 4h corrected is 0.50, the lowest of any class at 4h.

**Where step 1 leaves it.**
- What decides whether a sub-day basket is worth studying is cost, and a basket does not change cost.
- The cost door itself is wrong at sub-day (CL-1061). Until it is fixed, every recorded sub-day verdict on cost is
  overstated 2x to 12x.
- Even corrected, 15m and 1h fail cost at the median in every class, and a basket cannot fix that.
- 4h and 8h are the only bar sizes where a US basket could clear cost.
- Every basket, daily or not, is refused at KC until a basket KC exists.
- So the live choice is between (A), recording "no sub-day basket" with these reasons, and (C), a pre-registered
  4h/8h US study whose output is a measurement and not a judged basket. Step 2 researches intraday trading costs
  and whether breadth helps sub-day rules, with at least one source arguing the other way. Step 1 again measures:
  - the US 4h bar's session cut;
  - the ruled US members' sub-day correlation;
  - whether the 4h US cells that pass sufficiency differ from those that fail it.

**Four-step: step 2 of 4**

## 2. Step 2 — research at each break, graded, quoted from full text (2026-12-04)

The leg was run on 2026-12-04 by a research-leg agent. Every source marked "full text" was fetched and read in full
in that run, and the quotes are verbatim from it. A source read only at its abstract is marked **ABSTRACT ONLY —
NOT USED** and shapes nothing below. Already on our record: `research/R-CL697-sample-size-and-basket.md` section 6
cites Grinold (1989) for sqrt(B / (1 + (B - 1) rho)), cited there but not quoted.

| # | Grade | Source | Depth | Quoted (verbatim) | Bears on |
|---|---|---|---|---|---|
| 1 | A | Novy-Marx & Velikov, "A Taxonomy of Anomalies and their Trading Costs", *RFS* 2016 (read as NBER WP 20721, 2014; Novy-Marx discloses consulting for Dimensional Fund Advisors) | full text (WP) | p.20: *"The cost of trading the high-turnover strategies, at least when designed with complete disregard for trading costs, always exceeds 1% per month."* p.3: *"only two of the strategies that have more than 50% one-sided monthly turnover have significant net spreads"*. Table 3C, short-run reversals: gross 0.37, costs 1.65, net -1.28 (% a month). p.5: the spread *"does not account for the price impact of large trades"* | costs: high turnover turns a gross spread into a net loss |
| 2 | A (argues the other way, narrowly) | Baltussen, Da, Lammers & Martens, "Hedging demand and market intraday momentum", *JFE* 142 (2021); replicates Gao et al. 2018 across 60+ futures | full text | p.386: *"Note that we do not consider transaction costs. Given that trading on market intraday momentum requires frequent rebalancing, the strategy as presented might not be exploitable to many investors"*; same page: *"exploiting the effect in the S&P 500 futures yields a positive net Sharpe ratio when we assume transaction cost equal to a tick"*; p.395: *"Sharpe ratios between 0.87 and 1.73"* | costs (an intraday edge can survive, in the most liquid futures at a tick); sessions (each class has its own common hours) |
| 3 | A | Lo, "The Statistics of Sharpe Ratios", *FAJ* 58(4) (2002); Lo discloses AlphaSimplex | full text | p.40: *"in some cases, it is possible to derive a more precise estimator of an annual quantity by using monthly or daily data"*. p.42: *"Even with a monthly Sharpe ratio of only 1.00, the annualized (q = 12) robust Sharpe ratio estimator has an asymptotic variance that is 334 percent of VIID(q)."* Abstract: the Sharpe ratio *"can be overstated by as much as 65 percent because of the presence of serial correlation"* | breadth versus bars: sampling one span more often does not buy precision when returns are serially correlated |
| 4 | B (seller: the CFA Institute, which sells the curriculum and exam; a derivation, not a measurement) | CFA Institute, "Technical Appendix to Analysis of Active Portfolio Management" | full text | p.3, eq. A14: *"BR = N / (1+(N−1)ρ) … so that for positive values of ρ, breadth is lower than the number of assets"*. Eq. A15: *"for positive values of ρ, the IC is adjusted upward."* | breadth: correlated members buy less than their count (A15 partly argues the other way) |
| 5 | E (arXiv preprint v2, 2008; journal publication not verified) | Tóth & Kertész, "The Epps effect revisited", arXiv:0704.1099 | full text | Fig. 1, p.5: *"Several hours are needed for the correlation to reach its asymptotic value."* p.7: *"explaining the Epps effect merely as a result of the asynchronicity of ticks is not satisfactory."* Table 1: characteristic times of 420-1,320 s for NYSE pairs, 1993-2003 | sessions: intraday correlation is depressed below about 1.5-2.5 hours |
| — | ABSTRACT ONLY — NOT USED | Polakow & Gebbie 2006; Sneddon 2020 (*JAM*); Buckle 2004 (*JAM*); Bailey & López de Prado 2012 (*J. Risk*) | abstract | — | — |
| — | Not read | Gao et al. 2018; Lesmond, Schill & Zhou 2004; Frazzini, Israel & Moskowitz 2018; Epps 1979; Clarke et al. 2002 | — | — | — |

Lesmond et al. and Frazzini et al. are quoted only second-hand inside #1 and are not used here.

**What the sources settle, and what they do not.**

- **Decided on A (#1).** In US equities, high-turnover rules usually turn a gross spread into a net loss. The
  conditions were monthly rebalancing, 1963-2013, value-weighted deciles, and spread only, with no impact cost. A
  sub-day rule turns over far more often. Applying the result to it is our extrapolation, not the source's. Our own
  stores say the same at sub-day (section 1.2: corrected median cost ratios of 1.1 to 3.7 at 15m and 1h).
- **The other way (#2, and #1 p.34).** Costs do not always win. An intraday momentum edge in S&P 500 futures keeps a
  positive net Sharpe at a one-tick cost, and #1 reports net Sharpes of 0.74 and 0.58 for two high-turnover designs
  after cost mitigation. The survivors are cost-aware designs in the most liquid instruments. Neither describes 3
  single stocks or 2 FX crosses at our notionals.
- **Decided on A (#3), shaped by B (#4).** More bars of the same span do not buy the precision of more years when
  returns are serially correlated, which is the basket lane's own basis. Breadth from N correlated members is
  N / (1 + (N - 1) rho). At our measured rho, that makes 3 US members worth about 2 (section 3).
- **E (#5).** Intraday correlation is depressed at short bars and needs hours to settle. That matters at 15m and
  1h, and much less at 4h and 8h. No source measures the bias of a basket that crosses sessions.
- **Unsourced:** a cost-to-gross ratio for 15m-8h rules on 3 stocks or 2 FX pairs at our sizes. Our own section 1.2
  is the only measurement.

**Four-step: step 1 again**

## 3. Step 1 again — the refined options, broken on our records (2026-12-04)

`research/cl1057/measure_step1b.py` reads the held caches for the ruled members, with output beside it. It is
derived from data. The 4h and 8h series are cut from the 1h cache by `clock_bars.cut_for`, the path
`market_data._clock_cut_hours` takes (CL-518).

### 3.1 What the records add

| Lane | Bar | Span held | Bars per session day (mode) | Common stamps | Mean pairwise rho | Effective members B/(1+(B-1)rho) |
|---|---|---|---|---|---|---|
| US (AMD, LIN, COST) | 15m | 2020-10-12 .. 2026-12-02 | 26 | 99.8% | 0.229 | 2.06 of 3 |
| US | 1h | 2020-10-12 .. 2026-12-03 | 8 (7 on 348 days) | 99.7% | 0.235 | 2.04 |
| US | 4h | same | **2** | 99.6% | 0.251 | 2.00 |
| US | 8h | same | **1** | 99.5% | 0.278 | 1.93 |
| US | 1d | from 1990 (LIN 1992) | 1 | 93.3% | 0.249 | 2.00 |
| fx (EURUSD, CHFZAR) | 15m | 2020-10-11 .. 2026-12 | 96 | 97.0% | -0.090 | 2.20 of 2 |
| fx | 1h | same | 23-25 | 92.7% | -0.090 | 2.20 |
| fx | 4h | same | **6 or 7, by member** | **84.4%** | -0.092 | 2.20 |
| fx | 8h | same | 3 | 96.8% | -0.087 | 2.19 |
| fx | 1d | from 1990 (CHFZAR 2003) | 1 | 60.4% (vendor stamps; CL-962) | -0.004 | 2.01 |

- **Every sub-day series starts on 2020-10-12**, about 6.1 years, against 35 years of daily bars for the same
  members. The vendor's own intraday start explains it (`market_data._EODHD_INTRADAY_START`, *"2020-10-01"*). A
  sub-day basket therefore has fewer years than a daily single cell. The lane's basis is that sufficiency comes
  *"by years or by BREADTH"*, and the breadth on offer is about 2 effective members. Lo (#3) says the extra bars do
  not make up the years.
- **A US 8h bar is one bar per session day**: a daily bar under another name, on 6 years instead of 35. A US 4h bar
  is two bars a day, the 6.5-hour session cut 4 + 2.5.
- **The fx 4h clock differs by member**: EURUSD's mode is 6 bars a day, CHFZAR's 7, and only 84% of their stamps
  coincide. That is the "one session per basket" risk the ruling names, measured. `basket_lane.align` would drop
  16% of bars. A fix would need the own-candle calendar CL-962 built for daily FX.
- **Correlation does not fall at short bars here.** US rho is 0.23 at 15m and 0.25 daily. The Epps depression (#5)
  is not visible at 15m for these names. So breadth is about 2 effective members at every bar size.

### 3.2 The options, refined and broken again

- **(A) No sub-day basket now. Record why, and when to re-open.**
  - Not broken on the records: cost fails at the median at 15m and 1h in every class, even corrected (1.2), and a
    basket keeps that ratio. The sub-day span is 6 years with about 2 effective members, so the breadth bought is
    smaller than the years lost. Every basket is refused at KC anyway (c1703b0e).
  - Broken: it rests on cost readings CL-1061 shows are wrong. The corrected readings (1.2) carry the argument, so
    it must not be re-stated on the recorded ones.
- **(C′) A US 4h basket of the ruled 3, as a pre-registered measurement only**, once CL-1061 is fixed and a basket KC
  exists.
  - Not broken on cost: US 4h corrected median is 0.59.
  - Broken on sufficiency: 6 years and about 2 effective members against a daily cell's holdout of about 9 years.
    Whether a 4h rule gains sufficiency from 2 effective members over 6 years is untested, and nothing argues it
    would.
  - Broken on overlap with the daily lane: at 4h a US member has 2 bars a day, so the study is close to a daily
    basket on a shorter span.
- **(C) as first stated, fx 4h and 8h**: broken. Fx corrected cost medians are 1.66 and 1.35, and the 4h clocks
  disagree by member.
- **(B) 15m and 1h**: step 1's breaks stand, on cost.
- **(E) crypto or non-US**: step 1's break stands. It re-opens c4fe9d04.

**Where step 1 again leaves it.** On our records no sub-day basket clears all of cost, sufficiency and clock today:
- 15m and 1h fail cost;
- fx 4h fails cost and clock;
- US 8h is a daily bar on 6 years;
- US 4h clears cost, but buys about 2 effective members over 6 years.

The honest answer is (A), with re-open conditions that name a measurement. The step 4 gate must test that the
load-bearing claim of (A) holds on real rule runs, not only on the recorded door: no ruled-member sub-day basket
clears the corrected cost door at 15m or 1h for the intraday families on record.

**Four-step: step 3 of 4**

## 4. Step 3 — the recommendation, stated before any pre-registration (2026-12-04)

**Recommendation: (A). No sub-day basket is studied further or built now.** The row closes as studied, with its
reasons and its re-open conditions on record.

1. **Why not 15m or 1h.** Cost decides it, and a basket does not change cost. Once the door is read honestly
   (CL-1061 corrected), its ratio is cost per bar over a third of the gross mean per bar, so volatility, and with
   it diversification, drops out. A basket's ratio is its members' ratio of sums, which lies between their ratios,
   and is worse where a flat fee meets the smaller notional N/B. The corrected medians at 15m and 1h are 1.1 to 3.7
   in every class (1.2). Novy-Marx & Velikov (#1, A) find the same shape in US equities at monthly turnover. The
   counter-case (#2, A) is a cost-aware design in S&P 500 futures at one tick, which is not our instrument set.
2. **Why not 4h or 8h.**
   - US 8h is one bar per session day (3.1): a daily basket on 6 years instead of 35, which the daily lane already
     covers better.
   - Fx 4h and 8h fail cost (1.66, 1.35), and fx 4h's members disagree on the clock (84% common stamps).
   - US 4h clears cost (0.59), but buys about 2 effective members over 6.1 years. The daily lane's premise, *"years
     or BREADTH"*, is met worse by that than by the daily basket the lane already defines (Lo #3: the bars of one
     span do not stand in for years).
3. **Why not now, whatever the bar size.** Every basket, daily included, is refused at KC until a basket KC is
   designed (c1703b0e). A studied sub-day basket could not be judged either.
4. **The re-open conditions, each a measurement, never a date:**
   - CL-1061 is fixed, so the cost door reads sub-day cells honestly;
   - a basket KC is designed and ruled (c1703b0e's own route);
   - at that point a US 4h basket of the ruled 3 may be pre-registered as a measurement. That is (C′), offered to
     Hussain as the one sub-day study worth its cost, and not built here.
   - Crypto and non-US baskets stay out, as ruled (c4fe9d04). This recommendation re-opens nothing.

**What would make (A) wrong, and therefore what the gate must test.**
- (A)'s load-bearing claim is that no sub-day basket of the ruled members clears the corrected cost door at 15m or
  1h. The recorded door was wrong, so the gate cannot read it. It must recompute the ratio from real rule runs on
  the ruled members, through `basket_lane.basket_returns`, at each member's own cost at N/B.
- If the median basket clears at 15m or 1h for either lane, (A) is wrong and (B) becomes the study.

**Break-test of the recommendation (the seven items):**
- **Reused holdout:** none. The gate reads cost and gross on the members' full held sub-day span as a measurement.
  It judges nothing and selects nothing.
- **Hindsight labels:** none. No label is read.
- **Small N per cell:** 3 US and 2 fx members, 6.1 years. That is stated; it is the reason (C′) is not built.
- **Uncounted trials:** the gate runs every family and every grid candidate the record judged at sub-day, all of
  them, and reports the distribution. Nothing is picked from it, and no candidate becomes a trial of a strategy.
- **Cost differences:** the point of the row. Each member pays its own all-in cost at N/B (`member_cost`).
- **A settled ruling it re-opens:** none. c4fe9d04 (no crypto or non-US basket) and c1703b0e (refused at KC) are
  kept, and R-CL401-1 stays daily (1588).
- **An existing module it duplicates:** none. The gate calls `basket_lane.basket_returns`, `member_cost` and
  `run_specifications.single_returns`, and writes no new judge.

**Four-step: step 4 of 4, pre-registration**

## 5. Step 4 — pre-registration (2026-12-04; committed before any gate code is written or run)

**The gate.** `scripts/mc_cl1057_subday_basket_cost.py`. It is committed ALONE after this section and before any
scored run, and its blob is named in the results. It reads the live tree's held caches and stores, and writes only
its own run record under `research/cl1057/`.

**What it computes, for each lane, bar and family.**
- **Lanes.** US: AMD.US, LIN.US, COST.US (the ruled R-a basket, c4fe9d04). fx: EURUSD.FOREX, CHFZAR.FOREX (ruled
  fixed).
- **Bars.** 15m, 1h and 4h. The 15m and 1h series are read from the held cache. The 4h series is cut from 1h by
  `clock_bars.cut_for`, the path `market_data._clock_cut_hours` takes (CL-518).
- **Families.** Every family that `bg_failures.jsonl` holds at least one judged cell of, in that lane's class and
  at that bar, and that `run_specifications.SINGLE` and `GRIDS` both carry. Each runs at its GRIDS default
  candidate. The default alone, not the grid, keeps the run bounded (15m series hold about 40,000 bars). The object
  measured is the distribution across families. No candidate is picked from it.
- **Member cost.** Each member's `basket_lane.member_cost(symbol, basket_size=B, on=2026-12-04)` round trip, at N/B.
  A member the registry cannot price stops that lane, and the gate records it UNPRICED, never a default.
- **Per member `i`.** `gross_i = single_returns({i: series}, family, params, 0.0)` and `net_i` the same at its cost.
  `cost_i` is the mean of `gross_i - net_i` per bar, and `mu_i` the mean of `gross_i`. The member ratio is
  `R_i = 3 * cost_i / mu_i` (the corrected door, section 1.2). It is +inf when `mu_i <= 0`: no gross edge cannot
  clear cost.
- **The basket.** Members on their common stamps (`basket_lane.align`). The US basket runs through
  `basket_lane.basket_returns`. The fx basket runs through the same arithmetic, align and then the mean of each
  member's `single_returns`, because `basket_returns` refuses a plain FX mapping by design (CL-962: its own candle
  is daily). `R_B = 3 * mean_i(cost_i) / mean_i(mu_i)`, +inf when the mean gross is at most 0.
- **Span.** Each member's full held sub-day span. This is a measurement of cost against gross, not a judgement, and
  section 4's break-test states why that is no reused holdout.

**The invariants.**
- **H1, the mediant.** For every lane, bar and family where every member's `mu_i > 0`,
  `min_i R_i - 1e-9 <= R_B <= max_i R_i + 1e-9`. This tests step 3's reason 1, *"a basket's ratio is its members'
  ratio of sums, which lies between their ratios"*, on the code path a basket would take.
- **H2, (A)'s load-bearing claim.** At 15m and at 1h, for each lane, the median `R_B` across families is
  **greater than 1.0**. 1.0 is the door's own line, not a new number: cost equal to a third of the gross mean. A
  family whose basket has no gross edge counts as +inf, not clearing.

**Recorded, not judged:**
- the 4h figures (they bear on (C′));
- the share of families clearing (`R_B <= 1`) per lane and bar;
- each member's `R_i`;
- each member's cost at N/B;
- how many families ran at each lane and bar.

**The plants.** Each must turn its invariant RED.

| Plant | What it is | Must fail |
|---|---|---|
| PLANT_ZERO_COST | every member cost set to 0 | H2, at every lane and bar (every ratio is 0) |
| PLANT_DIVERSIFIED | `R_B` replaced by the mean member ratio divided by sqrt(B / (1 + (B - 1) rho)), with rho each lane's measured mean (section 3.1): the "a basket diversifies its cost away" fallacy | H1, on at least one family |

**The green twin** is the real costs through the real code path. That is the scored run.

**The seeds.** None. The gate draws no random number: every figure is a deterministic function of the held caches.
This is stated rather than hidden. The drill's fixed-and-fresh-seed rule applies where a simulation draws.

**PASS** needs all of:
- H1 and H2 hold on the real run;
- each plant fails its invariant;
- every member is priced.

Anything else is RED, and the RED is kept in the results.

**Materiality.**
- **H2 RED in a lane at 15m or 1h:** the median basket clears the corrected cost door there. (A)'s first reason is
  then false for that lane and bar, and the recommendation is restated: (B) becomes the study for that lane and bar,
  offered to Hussain, while every basket stays refused at KC.
- **H1 RED:** a basket's ratio can leave its members' range on the real code path. Step 3's reason 1 is then false
  as stated, and (A) is restated on the measured ratios alone.
- **A member UNPRICED:** that lane's figures are UNMEASURED, and the ask says so.

**Amendment to section 5 (2026-12-04, before any gate code is written or run).**
- **What was found.** An API check of `member_cost` (no scored run) found that US members are priced per share
  (IBKR tiered). With no share price, the registry answers *"a per-share fee at an unknown price is not a number"*,
  so the US lane would read UNPRICED.
- **Amended.** Each US member is priced with `share_price_usd` set to its last held daily close on or before
  2026-12-04 (`data/cache/<SYM>_US_daily.csv`), the price it would trade at. The cost at R-a's fixed USD 100
  (`RANK_SHARE_PRICE_USD`) is recorded beside it, not judged. FX members are unchanged.
- **Unchanged:** the invariants, the bars, the plants and the materiality.

## 6. Step 4 results (2026-12-04; these answer the pre-registration committed at 42e18657, amended at 4dfb409e, gate alone at 41fdf291)

**Simulation leg:** scripts/mc_cl1057_subday_basket_cost.py. It was committed alone at 41fdf291 and has not changed
since. It was run once, on the live tree's held caches and stores, and is deterministic, with no seed drawn. The
run record is `research/cl1057/gate_run_subday_cost.json`, written by the gate and committed as it stood.

**Verdict: RED.** The RED is one plant, and it is kept. H1 and H2 hold on the real run, and every member is priced.

**Member costs at N/B** (amended pricing; R-a's USD 100 figure recorded beside it):
- AMD 0.167% round trip (at USD 490.43; 0.172% at USD 100);
- LIN 0.182% (USD 528.14; 0.187%);
- COST 0.191% (USD 1,095.26; 0.197%);
- EURUSD 0.204%;
- CHFZAR 0.203%.

| Lane, bar | Families | Median basket ratio R_B | Families clearing (R_B <= 1) | H2 (median > 1.0) |
|---|---|---|---|---|
| US 15m | 13 | **4.35** | 1 of 13 (log_corridor 0.38) | holds |
| US 1h | 13 | **2.85** | 2 of 13 (ma_crossover 0.18, ma_cross 0.97) | holds |
| fx 15m | 5 | **18.0** | 0 of 5 | holds |
| fx 1h | 5 | **+inf**: no family has a positive gross mean | 0 of 5 | holds |
| US 4h (recorded, not judged) | 10 | 0.91 | 6 of 10 | — |
| fx 4h (recorded, not judged) | 13 | +inf (9 of 13 have no gross edge) | 0 of 13 | — |

- **H1 holds.** In every lane, bar and family where every member's gross mean is positive, the basket's ratio lies
  within its members' range. No break.
- **H2 holds** at all four judged lane-and-bar pairs.

| Plant | Fails as required | Figures |
|---|---|---|
| PLANT_DIVERSIFIED | **yes** | H1 breaks at us 15m ma_crossover, us 15m macd and fx 4h divergence: the "diversification divides cost" reading puts a basket below its cheapest member |
| PLANT_ZERO_COST | **no, at fx 1h** | H2 goes RED at us 15m, us 1h and fx 15m, as required. At fx 1h it stays "holds": every family's basket has a non-positive gross mean, so even at zero cost its ratio is +inf |

**What the RED means.** The pre-registration set no materiality for a plant that does not fail, so none is invented
here. The plant shows what H2 at fx 1h actually measured: **fx 1h baskets fail for want of a gross edge, not
because of cost.** At fx 1h, H2 cannot tell cost from no edge. Read honestly, that splits (A)'s reason 1 by lane:
- **US 15m and 1h, and fx 15m:** the cost reason stands. Zero cost would clear them, the real cost does not, and
  the medians are 2.85 to 18.0.
- **fx 1h:** the reason is no gross edge in any of the 5 families. A basket would fail there at any cost. (A)'s
  conclusion stands; its reason for fx 1h is replaced by this one.

**What the run adds beyond the bars (recorded, not judged).**
- **US 4h clears at the median (0.91, 6 of 10 families).** This is the measured basis for offering (C′) once a
  basket KC exists and CL-1061 is fixed. It is a full-span gross reading, not a judgement, and it is not a reason
  to build now.
- **A few sub-day US families do clear** (log_corridor 15m 0.38, ma_crossover 1h 0.18). (A) does not say no sub-day
  rule can pay its cost. It says a basket does not change whether it does: each of those clears in its members too
  (log_corridor 0.24 to 0.53; ma_crossover 0.10 to 0.77). Those are single-cell findings for the creation loop,
  not basket findings, and the loop already judges single cells at those bars.
- **The basket keeps its members' cost-to-gross.** The PLANT_DIVERSIFIED breaks confirm that the arithmetic
  that would have made a basket look cheaper is false on the real code path.

**What this does not show.**
1. **Full-span gross means are in-sample.** No family here is judged. A family clearing here has not passed
   anything.
2. **Each family ran at its default only.** Other grid points were not measured, so the distribution is across
   families, not across candidates.
3. **N is small:** 3 and 2 members, 6.1 years.
4. **fx at 15m and 1h** had only 5 judged families each.

**The recommendation, after the results: (A), unchanged in conclusion.**
- No sub-day basket is studied further or built now.
- For US 15m and 1h and fx 15m the reason is cost, which a basket does not change.
- For fx 1h and fx 4h the reason is no gross edge.
- US 8h is a daily bar on 6 years.
- Every basket is refused at KC (c1703b0e).
- **Re-open conditions:** CL-1061 fixed and a basket KC ruled. Then (C′), a pre-registered US 4h measurement, is
  offered to Hussain. Its full-span median of 0.91 is the reason to offer it.

**Agreement:**
- Code, records and research agree that a basket does not change the cost door: the arithmetic (1.2), the real
  code path (H1, and PLANT_DIVERSIFIED's breaks) and Novy-Marx & Velikov (#1, A) on high-turnover costs.
- They agree that 15m and 1h fail cost on our members (H2; the corrected door, 1.2).
- **They disagree in two places, and both are stated:**
  - Baltussen et al. (#2, A) find a net-positive intraday edge in S&P 500 futures at one tick. Our members are
    single stocks and FX crosses at 0.17-0.20% a round trip, not a future at a tick.
  - At fx 1h, the gate's own plant shows the failure is no gross edge, not cost.
- The re-open conditions are measurements, and the gap is Hussain's to rule.

## 7. The fold's break test (2026-12-04, after the fold 03d4e808)

### Break test F176-MULTI-INSTRUMENT-LANE#1
- attack the check's own claim :: `research/cl1057/gate_run_subday_cost.json` (PLANT_ZERO_COST did NOT fail at fx 1h: the gate's H2 there reads "no gross edge", not cost, and the RED is kept in section 6; PLANT_DIVERSIFIED broke H1 at three families, so H1 can fail)
- include files I did not write :: `adaptive_apex/research/basket_lane.py` (A3's CL-697 lane, its `basket_returns` and `member_cost` run unchanged by the gate) and `scripts/loop_background.py:2755` (the judge's cost door, whose sqrt(252) annualisation is CL-1061)
- vary the world size :: `research/cl1057/measure_step1.out.json` (all 7,049 judged cells across four classes and five bar sizes) and `research/cl1057/gate_run_subday_cost.json` (two lanes of 3 and 2 members, three bar sizes, 5 to 13 families each)
- try the obvious fix and show it is wrong :: `research/cl1057/gate_run_subday_cost.json` (the obvious fix, "a basket diversifies its cost away", is PLANT_DIVERSIFIED, and it puts a basket below its cheapest member on the real code path)
- find the dated entry; never a draft, never chat :: `b08508b1` (ledger addendum 1609, the ruling "recommendation taken") and `619f427f` (ledger addendum 1610)
