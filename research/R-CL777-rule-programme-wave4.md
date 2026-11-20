# R-CL777 wave 4: the rule programme's seven short cells (F216-RULE-PROGRAMME, register row L98 CR-RULE-PROGRAMME)

Session A3, worktree wt-A3, begun 2026-11-20 at 6d2b44ea. RESEARCH ONLY until a pre-registration is committed; no rule
return is read anywhere in this note. Builds on `research/R-CL577-rule-programme.md` (addendum 1100) and
`research/R-CL777-rule-programme-wave3.md` (addendum 1305), which are read first and not repeated.

## Route (R4)

**The claim:** seven (interval, market) cells are short of designed rules and no candidate is open.
FILE `tools/rule_programme.py`, run `owed` on 2026-11-20 at 6d2b44ea, QUOTE: *"RESEARCH 1h   fx      short by 2; no open
candidate; refused so far: RP-clock-window"* (and six lines like it: fx 15m by 1, fx 4h by 2, fx 8h by 1, fx 1d by 1,
crypto 4h by 2, crypto 8h by 2). Step 2 (the owner's own docstring, `config/rule_programme.yaml`) answers that it is OWED
WORK, not a defect: a REFUSED entry *"carries its reason, its evidence and what would reopen it"*, and a cell that cannot
hold a rule is closed under `closed_cells` with a `reopen_when`. Step 6 (the ledger): R-CL577-1 (addendum 1091) puts rule
entry with engineering through FIX_DRILL and the admission bar; addendum 1305 left these seven cells as the row's remaining
work. The hand is real: CL-777 reads OPEN in the vault working copy AND at the vault's HEAD (checked 2026-11-20, no diff on
the row), unlike the F29 hand of 2026-11-19.

## Check what exists

`tools/capability_inventory.py --check rule_programme` (2026-11-20): six modules, all reused whole: the reader
(`adaptive_apex/research/rule_programme.py`), the bench (`adaptive_apex/research/rule_bench.py`), the runner
(`scripts/run_rule_bench.py`), the library (`adaptive_apex/research/rule_library.py`), the tool (`tools/rule_programme.py`)
and the wave gates. A candidate is a pure function and a grid entry in `CANDIDATES`; a closure is an entry under
`closed_cells`. Nothing new is needed to measure or to close.

Settled facts that bound the search, each read at its owner on 2026-11-20:
- **The engine is long or flat.** `rule_bench.positions`: *"The rule's long/flat path from `warmup`: 1 held, 0 flat"*. A
  rule that sells after an abnormal RISE has no form here.
- **Seasonality is off FX as a theme**: `family_scope.OUT_OF_CLASS == {'seasonality': ('fx',)}` (R-CL576-1).
- **Range input on FX is refused as ratified** (addenda 1083, 1085; `adaptive_apex/series/range_input.py`).
- **No interest-rate or macro series is cached.** `data/cache` in the live tree holds daily, 1h and 15m closes, ohlcv
  companions, Binance ranges, fundamentals and catalogues (listed 2026-11-20); a carry rule would need a new feed, and whether a
  rule paid by an interest differential may run here at all is a compliance question (S13), not engineering's. Out of this
  wave and not researched; nothing here asserts either answer.
- **A one-point grid can never pass gate 1's plateau door** (`rule_library.PAUSED`, CL-614). Every candidate carries two
  grid points, each with a stated basis.
- **Wave 2's rule stands:** a move made after a reading is final for that structure on those cells
  (`config/rule_programme.yaml`, RP-filter and RP-chandelier). No refused structure returns at another setting.
- **The book each short cell already holds** (`run_rule_bench.book_for`, 2026-11-20): `ts_momentum`, `stretch_reversion`,
  `rsi_reversion`, `breakout`, `ma_cross`, `ma_crossover`, `stoch_rsi`, `bollinger_squeeze`, `macd`, `hull_ma`,
  `log_corridor`, `vcp`, `divergence`, `dead_cat` on every one of the seven, plus `abnormal_fall_fx` on fx 1d and 8h. Trend,
  breakout, oscillator reversal and the squeeze are all in it already.

## Differential

- **(D1) A sourced structure exists that no wave has benched.** Predicts: a candidate that clears the cost door on the
  cell and reads under the duplicate door. Evidence for: only two structures were ever benched on fx 1d (the filter and
  the abnormal fall); none on fx 15m.
- **(D2) The cell cannot hold a distinct rule at the registered cost.** Predicts: the set of (trades a year, mean hold)
  pairs that pass the cost door on the cell is either empty of sub-day structures or too rare for the bench's tail to
  read. Evidence for: every sub-day refusal so far was cost or phi with the daily form.
- **(D3) The bench cannot read the cell at all.** Predicts: the tail of 6,000 bars spans too little time for a rule slow
  enough to pass the cost door to make even three trades. Separates from D2 because it is a property of the bench's
  window, not of the market: the reopen condition is a longer tail, not a cheaper venue.
- **What separates them:** the cost-door frontier below (measured before any research was read back), against the trade
  rate and hold each sourced structure states.

## Gap (R3)

**Missing:** designed rules on seven cells, or a dated closure that says why a cell cannot hold one and what reopens it.
**What the system does today in their absence:** the loops hunt nothing designed on six of the cells' open slots, `owed`
prints seven RESEARCH lines with no candidate, CL-777 and register row L98 stay OPEN with no next act named, and a session
is handed the row again each wave. **What the build does that no check requires:** each cell ends with either a benched
candidate and its recorded verdict, or a closure whose reason is a measurement a later session can recompute and whose
`reopen_when` names the registry figure or the bench window that would change it.

## Classification

Rule entry, settings and cell closure: engineering's, R-CL577-1 (closing crypto 15m and 1h was prod-53's act under the same
ruling, addendum 1100). No gate, threshold or bar moves: COST_SHARPE_LIMIT, DUPLICATE_PHI, MIN_TRADES_PER_YEAR,
SUBDAY_SAME_BET_PHI, ADMISSION_BAR, TAIL and CL-254's 0.05 are read, never changed. No money, order, universe or compliance
path. Not parked.

## Pre-mortem

Assume wave 4 failed in a month. (i) A cell was closed on an argument, and a rule nobody thought of fits it: guarded by
closing only on a recomputable inequality with the structures tried named, and by a `reopen_when` that a registry change
trips. (ii) A candidate was shaped to land inside the cost window: guarded by taking every setting from its source or
stating it a priori BEFORE the bench, and by wave 2's finality. (iii) A closure hid owed research: guarded by the
differential, which separates "cannot pay" (D2) from "the bench cannot see" (D3) and gives each its own reopen condition.
(iv) An FX rule was admitted where the literature has no edge after costs: the counter-sources ride on the hypothesis, and
an admission is a look, never a claim.

## Own measurement: the cost door as a frontier (derived from data, live cache read shared, registry as of 2026-11-20)

`rule_bench.cost_sharpe` is `f * rt / (vol * sqrt(e))` with `e = f * h / B` (f trades a year, h mean hold in bars, B bars
a year), so the door `<= 1.0` is exactly **f <= c * h, with c = (vol / rt)^2 / B**. Vol is the median of the four reference
series' own close-to-close vol over the bench's tail (`run_rule_bench.read_rows`, `rule_bench.annual_vol`); the round trip
is the bench's own `_round_trip`. No rule was run and no return of a rule read.

| Cell | Median vol | Round trip (bps) | Tail (years) | Bars a year | c: trades a year per bar of mean hold | Mean hold needed at 3 trades a year | Trades the tail holds at 3 a year |
|---|---|---|---|---|---|---|---|
| fx 15m | 0.065 | 12.4 | 0.24 | 24,132 | 0.115 | 26.1 bars (6.5 h) | 0.7 |
| fx 1h | 0.069 | 12.4 | 0.95 | 6,024 | 0.518 | 5.8 bars | 2.9 |
| fx 4h | 0.081 | 12.4 | 3.51 | 1,638 | 2.628 | 1.1 bars | 10.5 |
| fx 8h | 0.090 | 12.4 | 5.79 | 781 | 6.767 | 0.4 bars | 17.4 |
| fx 1d | 0.105 | 12.4 | 21.79 | 264 | 27.217 | 0.1 bars | 65.4 |
| crypto 4h | 0.696 | 180.0 | 2.62 | 2,192 | 0.682 | 4.4 bars | 7.9 |
| crypto 8h | 0.712 | 180.0 | 5.24 | 1,096 | 1.429 | 2.1 bars | 15.7 |

Read:
- **fx 15m is D3.** A rule that passes the cost door there at the 3-a-year floor makes 0.7 trades in the bench's tail. To
  make ten trades in the tail (42 a year) it must hold 365 bars a trade, 3.8 days: a multi-day hold, read on 15m bars.
- **fx 1h:** an intraday hold (at most 12 bars) may trade 3 to 6.2 times a year, and the tail holds about three to six of
  them. A one-day hold may trade 12.4 times a year.
- **fx 4h:** a one-day hold (6 bars) may trade 15.8 times a year. Wave 3's abnormal fall made 33.8.
- **crypto 4h and 8h:** a one-day hold may trade 4.1 and 4.3 times a year; a week's hold 28.6 and 30. Every passing rule
  there holds for days per trade, which is the span of a daily rule.
- **fx 8h and 1d** are wide: a one-day hold may trade 20 and 27 times a year.

## Research, graded (three passes on 2026-11-20 by the `research-leg` agent, one question each; access stated; quotes as fetched)

Every full-text PDF failed to decode or was refused in this session; only the JES 2020 paper was read in full (HTML).
A parameter not read from its source is marked UNVERIFIED. Passes were asked for sources arguing the other way.

| Grade | Source | Access | What it says, quoted | Scope | Used for |
|---|---|---|---|---|---|
| A- | Caporale & Plastun 2020, "Daily abnormal price changes and trading strategies in the FOREX", J. Economic Studies 48(1) 211-222 | full-text HTML, appendix not read | Strategy 1: *"when it becomes clear that the current day is a day with abnormal price change"* ... *"a position in the direction of abnormal price change should be opened."* *"This position should then be closed at the end of the day."* *"(specifically, k = 2)"*. The method *"does not incorporate transaction costs (spread, fees to the broker or bank, swaps, etc.)"* | EURUSD, USDJPY, USDCAD, AUDUSD, EURJPY, 2008-2018, in sample, a broker's hourly feed. Long side: 55 to 76 trades a pair in 11 years (5.0 to 6.9 a year), summed gross 31.6% to 47.8%. Averaging period not stated; entry hour possibly fitted (UNVERIFIED) | `abnormal_day_momentum`, k 2.0 |
| A- (E for our use) | Caporale, Gil-Alana & Plastun, "Short-term price overreactions: identification, testing, exploitation", Computational Economics | abstract (Brunel repository) | counter-movement *"does not generate profits in the FOREX and the commodity markets"*; the "inertia" rule (same direction) is the one reported profitable there | k, window, entry, exit, pairs, years all UNVERIFIED | `abnormal_rise_fx` |
| A- | Raza, Marshall & Visaltanachoti 2014, JIMF 45:38-60 | abstract, plus a secondary summary | *"buying (selling) the fifth of available currencies that have appreciated (depreciated) the most"* | 63 currencies, weekly, 1997-2011, CROSS-SECTIONAL, gross (second-hand) | not usable: a rank across pairs, no single-pair result |
| A (E for our use) | Moskowitz, Ooi & Pedersen 2012, JFE 104(2) | abstract | *"the past 12-month excess return of each instrument is a positive predictor of its future return"* | 58 futures and forwards 1985-2009; the signal is a forward's EXCESS return, which carries the interest differential | not benched: `ts_momentum` is already in every cell's book |
| A- | Elaut, Frommel & Lampaert 2018, J. Financial Markets 37 | abstract | first half-hour predicts the last, *"in a foreign exchange market with explicit trading hours"* | RUB-USD only | the structure `intraday_momentum` already holds on fx 15m |
| A-, **against** | Neely & Weller 2003, JIMF 22(2) (WP abstract) | abstract | *"When realistic transaction costs and trading hours are taken into account, we find no evidence of excess returns"* | intraday FX, break-even UNVERIFIED | why an intraday FX admission promises nothing |
| A-, **against** | Zarrabi, Snaith & Coakley 2017, IRFA 49 | abstract | *"they are not consistently profitable"* | 7,650 rules, six pairs, 1994-2014, costs and FDR | carried on both FX hypotheses |
| A-, **against** | Hutchinson, Kyziropoulos, O'Brien, O'Reilly & Sharma 2022, RIBAF 63 | abstract | *"the mean Sharpe Ratio of our sample of portfolios falling from 0.66 in our in-sample period to 0.06 out-of-sample"* | replicated technical rules in currencies | carried on both FX hypotheses |
| A-, **against** | Caporale, Gil-Alana & Plastun 2018, "Long-term price overreactions", J. Economics and Finance | abstract | *"cannot be seen as inconsistent with the EMH"* | weekly and monthly overreactions | why no weekly form is proposed |
| B/E | Mroziewicz & Slepaczuk 2026, arXiv 2602.10785 (working paper) | most of the HTML | *"The strategy becomes unprofitable at a cost level of around 0.4% per transaction"* | EMA crossover, long/short, 60-minute BTC, to Aug 2021; did not beat holding on unseen data | the highest crypto break-even read: 30 to 40 bps a transaction against our 90 |
| E | Bysik & Slepaczuk 2026, arXiv 2606.00060 | abstract | *"naive sign-based strategies fail once transaction costs of ten basis points are imposed"* | hourly BTC-USDT 2018-2026, ML forecasts | crypto sub-day: fails at a ninth of our cost |
| A- | De Nicola 2021, Ledger | abstract | negative autocorrelation at *"medium-frequency timeframes, such as one, two and four hours"* | a statistic, no cost | the only source naming 4h; its trade is the reversal wave 3 already benched and refused |
| A-, **against** | Mueller 2024, Finance Research Letters 64 | abstract | *"The evidence on seasonality in cryptocurrency returns is not robust."* | BTC and about 500 coins | no weekend or session rule proposed on crypto |
| B | Quantpedia (sells strategy subscriptions), Bitcoin overnight sessions | page text | no cost charged; the filter *"performed better during the first sub-period"* | hourly BTC 2015-2024 | context only |

**What the passes did not find, said plainly:** no cost-tested single-pair FX rule on closes outside the classes already
in the book; no intraday FX rule net of about 10 bps and no break-even figure for one; no 4h or 8h crypto rule tested at
any stated cost. The search terms are in the agents' reports and are not a proof of absence.

**A correction to wave 3's table, found by this pass:** wave 3 carried Caporale, Gil-Alana & Plastun as "against" on its
counter-movement sentence alone. The same abstract reports the inertia rule profitable in FOREX. Wave 3's row is not
wrong, it is half the abstract; this note carries the other half as a candidate.

## Simulation

`scripts/mc_cl777_wave4.py` (R24 literal), seeded random walks, no store read, run BEFORE the pre-registration was
committed: I1 both rules causal; I2 the rise holds exactly where the fall holds on the walk turned upside down, at 1d, 8h
and 4h; I3 the day-momentum rule never holds over a day's end; I4 its entry rate at k 2.0 sits in the band its k states
(2.24% of days on seed 20261120, band 1.0% to 4.8%); I5 no FX range reader and every cell fits the bench's tail; I6 on the
register; I7 the frontier `f <= c * h` agrees with the shipped `rule_bench.cost_sharpe` door on 4,000 drawn rules. GREEN on
fixed seeds 20261120 and 216 and fresh 739940. Each plant reads RED on its own invariant: leak (I1 to I4), bars (I2),
overnight (I3), nok (I4), fxrange (I5), fifteen (I5), noentry (I6), frontier (I7). The bench's own door simulation is the
second leg and is recorded under Results.

**Agreement:** (written at the pre-registration, before any bench run) the frontier measured on our stores and the gate
agree exactly, by I7: the inequality the closures stand on is the shipped cost door. The frontier and the research agree
on crypto 4h and 8h: the best break-even read is 30 to 40 bps a transaction against a registered 90. They DISAGREE with
nothing yet on FX, because no FX rule has been run; the pre-registration's predictions are the test, and the Results
section records whether the bench agreed.

