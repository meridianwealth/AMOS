# R-INTRADAY-SWING-RULE-COVERAGE — which intraday and swing rules have no family, and which structures have no shape

Session amos-assistant, 2026-11-06. Asked for by Hussain in the assistant session, verbatim:
*"research intraday rules across all the families we have thoroughly and see if there are
any rules which dont have a place in the family so we can then put those families in and
give those rules a place and then i also need you to check if all shapes are registered or
are there rules which capture shapes we haven't yet registered for our spot contracts. I
need a thorough research done in the same manner for swing as well. don't limit the scope
of your research to what we have as we are very open to registering new shapes and
families if it helps us accommodate more strategies for swing and day trading."*

This note is research. It admits nothing, registers nothing and rules nothing. Every
family and shape named as a candidate below is a PROPOSAL for Hussain; admission is
addendum 533 R2's breadth test at build time, and a change to the shape map is a
governance act (a new map version).

**Corrected the same day by section 8, the break test Hussain asked for: where section 8
disagrees with sections 0, 5 and the Agreement block, section 8 governs.**

## 0. The answer in short

1. **The shape vocabulary is nearly complete for long-only spot.** Of some sixty rule
   classes swept, two structures have no honest shape today, and a third only matters for
   placing library strategies:
   - **Lead-lag** (the sign of ANOTHER series' past move). The map files `lead_lag` and
     `aux_trend` under `trend`, whose own definition is *"sign of the asset's own past
     return"*. Both sit there provisionally (R-F04-2). This misfit exists already.
     *(2026-11-06, section 8.1: real in the words, no measured consequence; the proposal
     to register a shape for it is withdrawn.)*
   - **A clock or session window** (a position keyed to the time of day). It fits
     `calendar` only if "calendar" may mean the clock; the map's words say *"position
     keyed to the calendar"*.
   - **A bar pattern** (a multi-bar open/high/low/close geometry: candlesticks, harmonics,
     pivots). Nothing fits. The peer-reviewed evidence is against it.
2. **The gap is families, not shapes.** Nine rule classes with a registered shape have no
   family: five for swing, four for intraday (section 4). They need a rule each, and three
   rule ELEMENTS the engine half-has: a session anchor, a second-series gate, and calendar
   keys beyond the turn of the month.
3. **Speed was never limited to the two new families.** Measured here: three older
   families already hold 2 to 10 bars on daily data, and on hourly bars four families
   hold 3 to 7 bars and close 47% to 79% of their trades inside one date (section 3). What the swing and
   intraday families added is rule STRUCTURE, not speed.
4. **Data and cost block more than the map does.** Rules read closes only; the open, the
   range and volume exist for 149 daily names ~~and for no intraday series~~ *(struck 2026-11-06, same day: false. The Binance companion folder under the series cache holds open, high, low and volume for 269 crypto pairs at 15m and at 1h, Bitcoin from 2017, refreshed 2026-11-05. Found when Hussain asked whether the check was thorough; ledger addendum 1083)*; every published
   intraday effect swept is 3 to 10 basis points a trade gross, at or under the registered
   round trips.

## 1. The three sources, reconciled

- **Code.** `adaptive_apex/research/shape_family_map.py` (`shape-family-map-2`): eleven
  shapes, twenty-nine families in `FAMILY_SHAPE`. `adaptive_apex/research/family_scope.py`:
  the F04 families run at 1d only, `SWING_FAMILIES` holds `rsi2_trend` (daily equities),
  `INTRADAY_FAMILIES` holds `intraday_momentum` (15m). `config/theme_variants.yaml`: the
  momentum theme is at its cap of 8 on the first pass, so any further momentum variant runs
  only by a dated admission. `scripts/run_specifications.py`: every rule is
  `r_x(s, i, p, pos)` over `(date, close)`; a second series reaches a rule through
  `load_aux()` (volume, a leader's price, a named series), which is the seam an open or a
  range would use. `r_seasonality` reads only "the first d trading days of the month".
  The `event` family's rule (`event_window`) reads index changes only.
- **Record.** The library (`data/specifications/section_e_library_2026-08-25.json`) holds
  244 strategies; 106 carry no family. By my reading of their names ~~about twenty~~ about forty-four *(corrected 2026-11-06, section 8.6)* of those
  are swing or intraday RULES; the rest are allocation holds, fundamentals or data the
  estate does not hold. The judged record carries 2,666 intraday judgements (15m 318, 1h
  788, 4h 913, 8h 647) from the older families and no intraday pass.
- **Prior research.** `research/R-CL473-swing-horizon.md` admitted one of seven swing
  candidates and refused the day's range as a directional input (R-CL473-2) and Turtle
  Soup (an intraday stop). `research/R-CL517-intraday-horizon.md` admitted the first
  sub-day family and recorded that the published intraday edge is below every registered
  round trip at the creation notional.
- **Where they disagree.** R-CL473 section 3 says the existing REVERSAL candidates hold 9.3
  to 50.6 bars. That is true of the reversal side and was read, by me on 2026-11-06, as
  true of every family. It is not: section 3 below measures three momentum-theme families
  inside the swing band. The admission stands; the generalisation is withdrawn.

## 2. Literature, graded

Two research passes on 2026-11-06, one intraday and one swing. Grade A is peer-reviewed,
B is a practitioner who sells something (named), WP is a working paper. **Most figures
come from abstracts or third-party summaries, not full text**; the passes opened four
papers directly (Zarattini, Barbon and Aziz 2024; Baltussen, Da and Soebhag 2025;
Baltussen, van Bekkum and Da 2019; Etula et al. 2020). Books were CITED AND NOT QUOTED.

| Grade | Source | What it says | What it implies here |
|---|---|---|---|
| A | Lehmann 1990 QJE; de Groot, Huij and Zhou 2012 JBF; Cheng et al. 2017 JFQA | Last week's losers rebound; 30 to 50 bps a week net in large caps; the loser leg is the stronger leg. | A weekly loser RANK is a long-only swing rule with no family. |
| A | Avramov, Chordia and Goyal 2006 JF; Novy-Marx and Velikov 2016 RFS | Contrarian profits are "smaller than the likely transactions costs"; few strategies above 50% monthly turnover survive costs. | CONTRARY to the row above. No net long-only loser portfolio was found in any source. |
| A | Blitz, Huij, Lansdorp and Verbeek 2013 JFM | Reversal on the residual return survives costs in large caps after 1990. | A grid arm of the same rank. |
| A | Baltussen, van Bekkum and Da 2019 JFE (opened) | Index daily autocorrelation turned negative in the 2000s; trading against the last five days earns Sharpe 0.63 to 0.67, long/short, no cost treatment seen. | An index short-lag reversal rule; `rsi2_trend` exploits its long half. |
| B | AQR 2025, "Hold the Dip" (sells funds) | Over 60% of 196 dip-buying rules on the S&P 500 trail holding. | CONTRARY, at one-month and longer holds, so not a clean test of 1 to 5 days. |
| A | Bremer and Sweeney 1991 JF; Cox and Peterson 1994 JF | Stocks rebound for about two days after an extreme one-day fall. | A shock-rebound rule; `dead_cat` is not it (section 4). |
| A | Atkins and Dyl 1990 (via secondary) | The rebound is not significant after the bid-ask bounce. | CONTRARY. |
| A | Medhat and Schmeling 2022 RFS; Conrad, Hameed and Niden 1994 JF; Llorente et al. 2002 RFS | Past winners on high turnover keep winning for a month, strongest in the largest stocks, net of costs; at a week, high-volume moves reverse. | The sign depends on volume and horizon. Feasible with daily volume. |
| A | Stivers and Sun 2013 JBF; Ariel 1990 JF; Cieslak, Morse and Vissing-Jorgensen 2019 JF | Option-expiration weeks, pre-holiday days and even FOMC-cycle weeks carry the excess return. | Calendar rules the seasonality rule cannot express. |
| A | Ko and Yang 2021 CFR; Schwert 2003 | The pre-holiday effect is insignificant after 1990; the weekend effect weakened after publication. | CONTRARY. |
| A | Lucca and Moench 2015 JF; Savor and Wilson 2013 JFQA | 49 bps before scheduled FOMC announcements; 11.4 bps on macro announcement days against 1.1. | Dated-event rules with a public calendar. |
| A | Kurov, Wolfe and Gilbert 2021 FRL | The pre-FOMC drift "essentially disappeared after 2015". | CONTRARY. |
| A | Gao, Han, Li and Zhou 2018 JFE; Baltussen, Da, Lammers and Martens 2021 JFE | The first half-hour, and the day up to 15:30, predict the last half-hour. | Built (`intraday_momentum`); the second is a grid arm. |
| B | Zarattini, Aziz and Barbon 2024, SSRN 4824172 (Aziz runs a prop firm and a trading school) | A break of a volatility band around the open, checked each half-hour: 19.6% a year net on SPY 2007 to 2024, in sample, leverage in the headline. | Decides at bar closes; the best engine fit of the session-anchored rules. |
| B | Zarattini, Barbon and Aziz 2024, SSRN 4729284 (opened) | Opening-range breakout on high relative-volume stocks: Sharpe 2.81; the unfiltered rule 0.48; the word "slippage" does not appear. | Needs an intrabar stop, intraday volume and leverage. |
| B | Krueger, mql5 replication (sells trading tools) | The opening-range rule's gross is reproduced; "net of costs no market is distinguishable from zero". | CONTRARY. |
| A | Marshall, Cahan and Cahan 2008 JEF; Neely and Weller 2003 JIMF | 7,846 technical rules on 5-minute SPY: none significant after snooping correction; no excess return to intraday FX rules after costs. | CONTRARY to running the older families on sub-day bars, which the estate does. |
| WP | Baltussen, Da and Soebhag 2025 (opened) | The day's losers to 15:00 rebound from 15:30 to 16:00: 3.8 to 6.9 bps a day gross; the long leg carries it; the authors doubt it survives costs. | A cross-sectional intraday rule with no family. |
| A | Ranaldo 2009 JBF; Breedon and Ranaldo 2013 JMCB; Krohn, Mueller and Whelan 2024 JF | A currency depreciates in its own working hours; the dollar rises into the fixes and falls after. | Clock-window rules. |
| A | Heston, Korajczyk and Sadka 2010 JF | A stock's return in a half-hour repeats in the same half-hour on later days, about 3 bps. | A structure of its own; a co-author calls it useless to retail. |
| A | Lo and MacKinlay 1990 RFS; Hong, Torous and Valkanov 2007 JFE; Rapach, Strauss and Zhou 2013 JF | Large caps lead small; industries lead the market; the US leads other countries. | Lead-lag is a published structure, not one family's quirk. |
| A | Marshall, Young and Rose 2006 JBF; Duvinage, Mazza and Petitjean 2013 QF | Candlesticks do not beat holding, daily or at 5 minutes. | CONTRARY to registering a pattern shape for its edge. |
| A | Lou, Polk and Skouras 2019 JFE; Kelly and Clark 2011 JAM | Equity returns accrue overnight. | Needs the closing and opening auctions every day. |
| A | McLean and Pontiff 2016 JF; Hou, Xue and Zhang 2020 RFS | Predictors lose about a third to a half after publication; 96% of trading-friction anomalies fail replication. | CONTRARY to every row above, in general. |

What the passes could NOT find, stated because it bears on the ranking: a net-of-cost
long-only loser portfolio; a peer-reviewed test of volume-confirmed breakouts, of
gap-and-hold or gap-fade held for days, of NR7 with a close entry, or of Connors' pullback
and VIX rules; a long-only split for any Zarattini rule; any intraday crypto test near a
160 bps round trip.

## 3. Our own data, measured (grade D)

All read-only. No return is computed in any of the three scripts, so no holdout is
touched. Artifacts: the folder `artifacts/intraday_swing_rule_coverage_2026-11-06/`
(`placement_measure.py` and its json, `grid_holds.json`, `intraday_holds.py` and its
json).

**3.1 How long the shipped families hold, across each family's WHOLE grid** (13 US daily
series, last 3,000 bars, the shipped rule functions; price-only families):

| Family | Grid points | Shortest mean hold (bars) | Longest | Points holding 2 to 10 bars |
|---|---|---|---|---|
| vcp | 4 | 2.8 | 9.6 | 4 |
| rsi2_trend | 4 | 3.6 | 4.0 | 4 |
| hull_ma | 4 | 5.3 | 21.7 | 2 |
| macd | 4 | 6.7 | 11.8 | 3 |
| seasonality | 3 | 1.0 | 5.0 | 2 |
| divergence | 4 | 11.0 | 21.2 | 0 |
| rsi_reversion | 9 | 11.1 | 171.5 | 0 |
| stretch_reversion | 9 | 11.4 | 48.5 | 0 |
| bollinger_squeeze | 8 | 13.4 | 44.2 | 0 |
| stoch_rsi | 4 | 13.7 | 22.5 | 0 |
| ma_cross | 5 | 18.8 | 71.6 | 0 |
| breakout | 11 | 19.2 | 86.9 | 0 |
| ma_crossover | 8 | 23.9 | 318.0 | 0 |
| ts_momentum | 4 | 27.9 | 74.2 | 0 |
| dead_cat | 4 | 58.2 | 88.9 | 0 |
| log_corridor | 6 | 151.8 | 442.7 | 0 |

Reading: before `rsi2_trend`, the swing band was reached by three momentum-theme
families (vcp, macd, hull_ma) and by NO reversal family. Eleven price families have no
grid point in it.

**3.2 The same families on hourly bars** (seven series: four US equities, EURUSD, BTC,
ETH; each family at its fastest grid point):

| Family | Median mean hold (1h bars) | Trades opened and closed on one date |
|---|---|---|
| vcp | 3.1 | 79% |
| rsi2_trend | 4.5 | 78% |
| hull_ma | 5.1 | 48% |
| macd | 6.9 | 47% |
| every other price family | 11 to 20 | 0% to 51% |

Reading: the older families already make day-length trades on a sub-day bar. None is
anchored to the session or made flat at its close, and `rsi2_trend` is scoped to daily
bars although it makes them too. The medians mix a 7-bar equity day with 24-hour venues.

**3.3 Do twelve candidate swing rules already sit inside a shipped family?** Each
candidate was written as a descriptive prototype before any return was read, run on the
same 13 series, and its long/flat positions compared (phi) with every shipped family at
its first grid point. The null leg is section 4's.

| Candidate | Trades a year | Mean hold | Nearest family | phi, real | phi, null |
|---|---|---|---|---|---|
| 5-day momentum | 25.1 | 5.6 | hull_ma | 0.65 | 0.64 |
| 5-day loser, own-history decile | 8.3 | 5.9 | stretch_reversion | 0.46 | 0.36 |
| gap up and hold | 20.1 | 3.4 | hull_ma | 0.39 | 0.34 |
| three down closes | 13.5 | 1.8 | hull_ma (rsi2_trend reads 0.34 against a null 0.29) | -0.34 | -0.36 |
| one down close | 64.6 | 1.8 | hull_ma | -0.29 | -0.30 |
| volume-confirmed 20-day high | 3.6 | 5.2 | breakout | 0.27 | 0.30 |
| entry near the 52-week high | 6.8 | 5.4 | ma_cross | 0.26 | 0.30 |
| gap down, fade | 18.4 | 2.2 | hull_ma | -0.15 | -0.07 |
| NR7 with an up close | 17.6 | 3.2 | hull_ma | 0.13 | 0.08 |
| engulfing at a 10-day low | 0.8 | 3.0 | breakout | -0.08 | -0.10 |
| weekday (Monday, Tuesday) | 52.3 | 1.9 | seasonality | 0.08 | 0.06 |
| pre-holiday | 9.5 | 1.0 | hull_ma | 0.03 | n/a |

Reading: 5-day momentum is a copy of a family already run. No other candidate overlaps a
shipped family by more than 0.46, and almost all of that overlap is mechanical (next
section).

**3.4 What was not measured.** No intraday candidate was prototyped. The 15m files hold
closes only, and files cut before CL-518 are positional until refetched (the 946-file
refetch waits on Hussain's order), so a session-anchored prototype would be read off bars
whose clock is not yet trusted.

## 4. Simulation — is an overlap structure or mechanics?

`placement_measure.py` repeats section 3.3 on 12 random-walk worlds of 1,500 bars (seed
20261106), each with an open, a range and a volume and no structure at all. Two rules
that read the same closes overlap on a random walk; that overlap is mechanical.

- In every row of 3.3 that has a null, the real phi is within 0.10 of the null phi. The simulation says
  the measured overlaps are how the rules are BUILT, not something the market adds.
- So a low overlap is not evidence of a distinct edge. It says only that the candidate's
  positions are not a shipped family's positions under another name. Whether a candidate
  is a distinct BET is addendum 533 R2's breadth test (the effective rank raised by at
  least 0.5), which reads returns and was deliberately not run here.
- Twelve worlds is a small simulation. It is enough to show the direction (real equals
  null) and not enough to put an interval on any single cell.

## 5. The map: every rule class, its shape, its family

### 5.1 Swing (holds of two to about twenty daily bars)

**No family today, shape registered, feasible on held data:**

| # | Rule class | Shape | Candidate family | Evidence | What it needs |
|---|---|---|---|---|---|
| S1 | Weekly loser rank (short-term reversal across a universe), with a residual arm | cross_sectional | `xs_reversal` | A, disputed on costs; long leg is the stronger | Closes; a ranking membership feed, as `low_vol_rank` has |
| S2 | Index short-lag reversal (N down closes, or against the last five days) | stretch | `short_lag_reversal` | A gross; B contrary | Closes. Risk: Double 7s, the same hypothesis, failed the breadth test in R-CL473 |
| S3 | Rebound after an extreme one-bar fall | stretch | `shock_rebound` | A; A contrary on costs | Closes. Also runs on 1h (Bitcoin after a negative hourly shock, grade A) |
| S4 | One-month winners on high turnover | cross_sectional | `turnover_momentum` | A, net of costs, largest stocks | Daily volume across a universe; the theme is at its cap, so a dated admission |
| S5 | Calendar windows beyond the turn of the month: option-expiration week, pre-holiday, weekday, FOMC-cycle weeks, and the days BEFORE month end | calendar | widen `seasonality`'s keys, or `calendar_window` | A each; A contrary on two | A calendar; `r_seasonality` holds days 1 to d only |

**No family today, shape registered, blocked on data or weak:**

| Rule class | Shape | Why it waits |
|---|---|---|
| Scheduled macro days (FOMC day, CPI, employment) | dated_event | The `event` rule reads index changes only; needs a public macro calendar feed. Decayed after 2015. |
| Gap and hold, gap fade, held for days | stretch or trend, anchored on the gap | Needs the daily open (149 names). No peer-reviewed test; the long side is the weaker side. |
| Range-contraction day (NR7, inside day), close entry | breakout | Needs the daily range, refused as a directional input for now (R-CL473-2). Grade B only. |
| Volume-flow oscillators (Chaikin money flow, up/down volume) | oscillator_extreme | Need range and volume. No test found. |
| Earnings, dividend-month, buyback, index-add windows | dated_event | Need dates the estate does not hold; the index effect is gone (Greenwood and Sammon 2025). |
| Closed-end discount, ETF premium, peg dislocation | ratio, with a published reference as the second leg | Needs NAV or a peg reference. |
| Attention and search-volume shocks | threshold | Needs a feed. |

**Already has a family (a grid, a universe or a leader, not a new family):**
one-month industry or currency momentum and weekly crypto momentum (`xs_momentum`, whose
grid reads 126 and 252 bars only); fast channel and average rules (`breakout`,
`ma_cross`); 5-day momentum (`hull_ma`, measured); a volume-confirmed breakout
(`breakout` plus a gate); a VIX-spike entry (`aux_extreme` or `vrp_timing`); other
leaders (`lead_lag`); pullbacks in a trend (`rsi2_trend`; Double 7s, cumulative RSI, %b
and TD setups were refused in R-CL473).

**Not reachable long-only at a bar close:** pairs (the short leg is the trade; no
long-leg evidence found); lock-up and limit-hit fades (short-only); overnight persistence
(both auctions, every day); Turtle Soup and Crabel's entries (intrabar stops).

### 5.2 Intraday (flat by the session's close, or a hold of hours)

**No family today, shape registered, feasible in form:**

| # | Rule class | Shape | Candidate family | Evidence | What it needs |
|---|---|---|---|---|---|
| I1 | Break of a volatility band around the session open, checked each half-hour | breakout, session-anchored | `session_band_breakout` | B, in sample, long-only split unpublished | 15m closes and the session clock (`intraday_session.py` has it). An opening-range arm is the same family |
| I2 | The day's losers to 15:00, held 15:30 to the close | cross_sectional, in a clock window | `eod_reversal` | WP; long leg carries it; 3.8 to 6.9 bps gross | A 15m universe scan; expected to fail on cost |
| I3 | Clock windows: a currency outside its own hours, the hours after a fix, a crypto hour-of-day | calendar, if it may mean the clock | `clock_window` | A for FX; B for crypto; A contrary | 1h closes. A few bps against 4 to 20 bps (FX) and 160 bps (crypto) |
| I4 | Price against the session's own running average (the VWAP rule without volume) | ma_cross, session-anchored | `session_average_trend` | B, and B contrary; the close-only form is untested | 15m closes. True VWAP needs intraday volume, not held |

**Has a family already:** the whole-day-to-15:30 signal (`intraday_momentum`, a grid
arm); an hourly shock rebound (S3 on 1h); a gap rule on the first bars (the gap family on
15m); every generic technical rule (the older families on 15m to 8h, 2,666 judged, none
passed, as Marshall et al. would predict).

**Not reachable:** opening-range rules as published (intrabar stop entry and stop-loss,
leverage); the stocks-in-play scan (intraday volume across thousands of names); the
opening-print reversal and closing-auction pressure (auction orders); the European-open
drift (futures); same-clock continuation (3 bps); minute-scale lead-lag (a lead of about
a minute); intraday pairs (dies with a one-bar delay); market making, grids and scalping
(resting orders, the spread the estate pays).

### 5.3 Structures against the eleven shapes

| Structure | Members | Fits a registered shape? | Proposal |
|---|---|---|---|
| The sign of another series' past move | `lead_lag`, `aux_trend`; large-lead-small, industry-lead, US-lead | NO. `trend` is defined on the asset's OWN return | Register a twelfth shape, `lead_lag`, and move the two families to it |
| A position keyed to the time of day or a session window | I3; overnight; day-of-week by hour | Only if `calendar` includes the clock | Widen `calendar`'s definition in the next map version; a separate shape adds nothing a family cannot |
| A multi-bar open/high/low/close geometry | Candlesticks, Gartley, Wolfe wave, pitchfork, Fibonacci, Gann, pivots: ~~about nine~~ eight library strategies | NO | A shape `bar_pattern` would place them; the grade A evidence is that they do not pay. Register only to place the library |
| A price rule whose reference resets each session | I1, I4, gap rules | YES: breakout, ma_cross, stretch, with a session anchor | No shape. One rule element: the anchor and the flat-at-close |
| The sign switched by a second state (volume, news, liquidity, VIX) | Llorente et al., Chan, Zaremba et al., Nagel | YES, in a long-or-flat engine: each sign is its own rule with a gate | No shape. The gate is an element, on R-CL473-1's precedent (the trend filter) |
| A calendar window whose direction a prior return sets | Month-end rebalancing flows (Harvey et al., WP) | YES: calendar plus a gate | No shape |
| Price against a published fair value | Fund discounts, ETF premia, pegs | YES: ratio, the reference as the second leg | No shape; data |
| Overnight and intraday returns as two series | Lou et al. | Not registered | Not reachable: both auctions |
| Same-clock periodicity | Heston et al. | Not registered | Not usable at any retail cost |
| Resting-order liquidity provision | Market making, grids, flash-crash limits | Not registered | Excluded: the engine decides at a close and sizes full or flat |
| Fractional ladders | DCA, martingale, scale-in | A sizing rule, not a shape | Parked under R-F67-1 |

## 6. Break-testing the reading, and what changed because of it

- **"A new family per horizon" was the wrong frame, and the measurement broke it.** I
  expected every older family to be slower than the swing band. Three are inside it and
  four make same-day trades on hourly bars. So the test for a new family is whether its
  RULE is one no family expresses, not whether it is fast.
- **Low overlap was nearly read as distinctness.** The null leg stopped that: the real and
  null overlaps match, so the table in 3.3 can show a copy (5-day momentum) and cannot
  show a distinct bet.
- **The agents' "forbidden data" was corrected to "not held".** Earnings and ex-dividend
  dates are not excluded by a ruling I can find; the library marks those strategies
  blocked on data. The hard exclusions are the checklist's: no shorting, leverage, margin,
  derivatives, resting orders or fractional ladders.
- **The range refusal was not reopened.** R-CL473-2 refused the day's range for a
  directional entry on the closing-auction cutoff. CL-476 has since put session venues'
  fills at the next open, where the whole range is known. That may change the ground; it
  is Hussain's to reopen and is only noted.
- **A check that could not be made:** whether any intraday candidate is distinct from the
  older families on 15m bars (section 3.4).

## 7. Limits

- Most literature figures are from abstracts and summaries. The four papers opened are
  named in section 2. Anything marked unverified by the passes is not relied on for a
  ranking.
- The placement measurement uses 13 US names and one grid point per family; the grid-hold
  table uses the same names. Non-US, FX and crypto daily series were not measured.
- Prototypes are my descriptive forms, not any author's exact rule.
- The count "~~about twenty~~ about forty-four of the 106" is my reading of strategy names, not a classifier.
- Nothing here estimates an edge. Every candidate is expected to face the same doors as
  any trial, and the intraday ones are expected to fail on cost until cheaper costs exist.

**Agreement:**

- **Where the legs agree:** the literature, the measured holds and the simulation agree
  that the shortage is of rule structures, not of speed and mostly not of shapes. Five
  swing classes and four intraday classes have a registered shape and no family. Lead-lag
  has two families and no honest shape.
- **Where they disagree:** the literature offers grade A support for S1 to S5 and grade A
  or B contrary evidence for each on costs or decay; our own record (2,666 intraday
  judgements, no pass) sides with the contrary evidence for anything sub-day. The
  simulation cannot settle distinctness, which waits for the breadth test at build time.
- ~~**What was recommended, for Hussain:** in order, S1 and S3, then S5, then I1, then S4, S2, I3, I2, I4; register a lead-lag shape and widen calendar to the clock in one map version; leave a bar-pattern shape unregistered unless the library must be fully placed.~~ *(Struck 2026-11-06, same day: this was presented before it was break-tested. Section 8 is the break test and replaces it.)*

## 8. Break test of the recommendations (2026-11-06, same day, after Hussain asked "have you break tested this?")

**The honest status before this section:** sections 3, 4 and 6 tested my READING of the
measurements. They did not test the recommendations, which the standing rule requires
before a recommendation is presented. This section does that, read-only, and **where it
disagrees with sections 0, 5 and the Agreement block above, this section governs.**

**Result:** of nine candidate families, three are broken, two are weakened, three fail on
cost as section 5 already said, and one reduces to a fault the estate had already logged.
Both shape recommendations are withdrawn.

### 8.1 The shape recommendations

| Recommendation | Attack | Result |
|---|---|---|
| Register a twelfth shape for lead-lag and move two families to it | (1) Disposition: R-F04-2 and R-F04-3 were break-tested on 2026-10-13 (the dated note under the F04 addendum, `scripts/mc_f04_provisional.py`): *"lead_lag and aux_trend CONFIRMED as momentum by their positions"*. (2) A shape is not a label: `adaptive_apex/research/screen_core.py` gives each shape *"its own statistic and bar"*, and `SHAPE_BREAK_EVEN_BPS` carries a measured break-even for three shapes only, so a twelfth shape owes a screen statistic with measured power and false pass. (3) A route for new shapes already exists and I bypassed it: the unknown-unknowns finder's NONE lead, then `adaptive_apex/research/mechanism_proposer.py` (its NEW-SHAPE proposal), then governance, after two independent looks (`research/R-CL34-uu-new-shapes.md` section 7). (4) That note's contrary source: every new shape needs a HIGHER bar, not the same one. | **BROKEN as proposed.** The misfit is real in the definition's words and has no measured consequence: the two families behave as momentum. Withdrawn. |
| Widen `calendar` to include the clock | The calendar rule already runs on sub-day bars, and there it is wrong (8.4). A clock meaning cannot be widened onto a rule that counts bars as days. | **WITHDRAWN** until 8.4 is fixed. |
| Leave a bar-pattern shape unregistered | Count re-checked. | Stands. The library holds EIGHT such strategies with no family (S010, S104, S108, S119, S173, S189, S243, S259), not about nine. |

### 8.2 The swing candidates

| # | Attack | Result |
|---|---|---|
| S1 weekly loser rank | The de Groot abstract's 30 to 50 bps a week net is confirmed. What the abstract leaves out, from a grade B summary (CXO, sells research): the strategy is a long/short decile hedge rebalanced DAILY, net profit is limited to the largest 100 stocks, and the cost model assumes trades of about USD 1 million. No source reports a long-only net figure. Our registered all-in round trip at USD 5,000 reads 11.8 to 23.6 bps on four US names (8.5). The judge fills at the next open and the paper twin at the next close, and the first day after formation is where a reversal is largest. | **WEAKENED.** Still the one reversal structure with no family. The support is narrower than section 2 says, and it is not ready to hand: it owes a pre-registered admission simulation, as R-CL473's I6 was. |
| S2 index short-lag reversal | R-CL473 already ruled on this hypothesis. Its source (Baltussen et al. 2019) is the admitted family's own mechanism; Double 7s, the same idea, was built and refused at breadth +0.18 against the 0.5 bar; R-CL473 section 1 says the literature treats these rules as ONE hypothesis. | **BROKEN.** A re-proposal of a refused candidate. Dropped. |
| S3 rebound after an extreme fall | Cox and Peterson (secondary summary): the three-day rebound was 1.87% in 1963 to 1967 and 0.06% in 1987 to 1991, and it disappears after October 1987. The effect sits in the first days, which the estate's fills give up: R-CL473-2 says *"a one-day edge cannot survive the paper twin's next-close fill"*. The hourly Bitcoin arm contradicts R-CL473-3 (crypto excluded on grade A evidence) and faces a 180 bps round trip. | **BROKEN.** Dropped. |
| S4 winners on high turnover | The published sort is TURNOVER, volume over shares outstanding. The constituent volume feed holds volume and price (2.8 million rows from 2010) and no shares outstanding. A volume proxy is not the published rule. The hold is a month, and the momentum theme already runs eleven variants. | **WEAKENED.** Blocked on a data field or on being a different rule. |
| S5 calendar keys | The month-end and first-day leg is fault CL-299, logged 2026-10-16 and not yet folded: the rule earns trading days 2 to 4 where its form cites the last day plus the first three. I found the same thing independently and it is not new. Option-expiration week: 0.45% against 0.12% a week on 28 large caps, 1996 to 2008 (working version, secondary), against a 12 to 24 bps round trip, once a month; positive on paper, no test after 2008 found. Pre-holiday is insignificant after 1990. My pre-holiday prototype in 3.3 read the NEXT bar's date; that is harmless for an overlap count and would be a look-ahead in a rule (`us_market_holidays` exists for a real one). | **REDUCED** to: fold CL-299, and at most one option-expiration key by a dated admission. |

### 8.3 The intraday candidates

| # | Attack | Result |
|---|---|---|
| I1 session band breakout | Cost: the paper charges USD 0.0045 a share a side, which is under 1 bp a round trip at any SPY price above USD 90 (own arithmetic). Our registered SPY round trip is 11.83 bps at USD 5,000, more than ten times that. Data: the session's opening print is not held; SPY's 15m bars are stamped 13:35, 13:50 and so on, with no 13:30 print. Scope: a sub-day US equity cell is admitted only on a MEASURED spread, and none is measured (CL-286, Hussain's act). No long-only split is published. | **BROKEN today** on cost, and blocked on the measured-spread feed whatever the cost. |
| I2, I3, I4 | Unchanged: each fails on its own published figures against EURUSD at 12.4 bps and Bitcoin at 180 bps a round trip. | **FAIL ON COST**, as section 5 said. |

### 8.4 A fault the break test found

**File and quote:** `scripts/run_specifications.py`, `r_seasonality`:
`day = sum(1 for j in range(max(0, i - 25), i + 1) if s[j][0][:7] == month)` then
`return 1 if day <= d else 0`. The count is of BARS in the month. On a sub-day series
the rule is long for the first d bars of each month. Measured on SPY's cached 15m and 1h
files with d = 3: exactly 3 bars a month in every month read (45 minutes, 3 hours), of
about 553 and 168 bars a month. The judged record carries 107 sub-day seasonality
judgements (15m 37, 1h 4, 4h 26, 8h 40), each a test of that. CL-299's row covers the
daily off-by-one and does not name sub-day bars. Routed (R4): the rule has no docstring;
the scope file bounds the F04, swing and intraday families and not this one; the ledger's
only record is CL-299. Not yet logged through the door at the time of writing.

### 8.5 Attacks that broke nothing

- **"More families raise the bar for everything."** Refuted. The programme count reads
  11,017 effective trials (`pool_deflation.read_pool` over the KC4 pool, 2026-11-06).
  Adding 2,000 trials moves the expected-maximum scale by 0.9% and 10,000 by 3.4%, and
  that score gates nothing (addendum 621). The cost of a new family is inside its theme's
  cross-rule door, whose false pass was measured at eight variants; each admission owes
  its own simulation.
- **Registered round trips at USD 5,000, read from the registry on 2026-11-06** (the
  figures the cost attacks above use): SPY.US 11.83, AMD.US 14.19, CHRW.US 21.27, MCK.US
  23.63, EURUSD 12.40, CHFZAR 12.31, BTC-USD 180.00, ISUS 30.57 bps. Read the registry,
  not this list, for any decision.
- **R-CL473's "fastest daily settings hold 9 to 50 bars".** Its own measurement file reads
  the three reversal candidates only; section 3.1 here reads every grid. Both are right
  about what they measured. The sentence was wider than its measurement, and that is all.
- **Calendar data.** The US holiday rules exist; an option-expiration week is arithmetic.

### 8.6 What survives, and what is still untested

- **Survives:** (1) folding CL-299, which is owned work and not a new family; (2) one
  option-expiration key in the seasonality theme, which runs one variant today, on grade
  A evidence that stops in 2008; (3) the weekly loser rank as a RESEARCH candidate, not a
  build. Nothing intraday survives until measured US spreads exist.
- **Still untested, and said so:** no candidate's returns were read, deliberately, so no
  holdout is touched; the breadth test was not run; whether a weekly reversal survives a
  skipped day is unverified; most literature figures remain abstracts and summaries; the
  section 4 null is twelve worlds.
- **My own counts corrected:** about forty-four of the library's 106 no-family strategies
  read as trading rules by name, not about twenty; eight are bar patterns, not nine.

**Agreement after the break test:** the literature, the estate's own prior rulings and
the cost registry agree against seven of the nine candidates and against both shape
changes. They leave one owned fault to fold, one calendar key, and one research
candidate. Section 0's "nine rule classes have no family" stays true as a description of
the map; as a list of things worth building it did not survive.
