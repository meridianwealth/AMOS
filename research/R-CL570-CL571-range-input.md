# R-CL570-CL571: the range input for rules

F04-SHAPE-MAP-COVERAGE, rows CL-570 and CL-571. Rulings: addendum 1083 (R-CL570-1, crypto) and addendum 1085
(R-CL571-1, listed equities). Handed to prod-49 on Hussain's word, relayed by amos-assistant, 2026-11-06.
No return was read anywhere in this note. The act admits no family.

## 1. Route (R4)

The claim: no rule can read a finished bar's range. File and quote: `scripts/run_specifications.py`
`single_returns`: `pos = fn(s, i, params, pos)`, where `s` is `(date, close)` rows. Step 1 of the routing
answered: the data is held (`data/cache/binance_ohlcv/`, `data/cache/*_ohlcv.csv`) and no reader hands it to a
rule. The claim stands.

A second claim was raised and withdrawn in this build. On first measurement 19 of 210 coins read far from
Binance and I told Hussain so as a finding, then planned a fault. Steps 2 and 3 answer it:
`adaptive_apex/prospecting/sentinel.py` already names the class, *"probable ticker collision, the vendor series
is about a different asset (the JUP/ARB class)"*, and its identity and staleness checks own it. I skipped those
steps before speaking. No fault is logged. What it changes here is the guard in section 7.

## 2. What exists (inventory)

`tools/capability_inventory.py --check range` and `--check load_aux`, 2026-11-06. Used and not rebuilt:
`market_data.companion_path` and `_read_cached` (the data door), `clock_bars._slot` (the bar cut), the sidecars'
`trusted_bars` (R-TB-4), `catalogue_discovery.EXCHANGE_ROUTES` (exchange suffixes), and `family_scope` (the seam
that injects a rule's `symbol` and `interval`). The judge's own carry, `loop_background._session_plan`, is the
formula for the scale. Nothing held a stock's listing venue, so `scripts/fetch_us_listing_venues.py` is new.

## 3. Differential

| Candidate | What separates it | Verdict |
|---|---|---|
| A. An aux column per instrument through `load_aux` (the brief's seam) | `_aux_at` returns the newest point at or before a date, so a no-range bar would read yesterday's range. The store has no interval and no scale, so it would need 4 columns per (name, interval) filled at sweep start | Rejected. Its lookup is the opposite of clause 3 |
| B. Change `s` to carry OHLC rows | Every rule reads `s[i][1]`, plus hundreds of callers, and the file is in prod-2f's F131 claim | Rejected |
| C. A reader the rule calls with `(s, i, p)` | Reads exactly bar `i`, scale taken from the series in hand, no change to any existing rule | **Built** |

## 4. Gap (R3)

Missing: any way for a rule to read a finished bar's open, high or low. Today, in its absence: every range rule
class is unwritable on every market. What the mechanism does that the check does not require: it refuses by
reason (`explain`, `coverage`), so a future admission can read where a rule was silent and why; it honours the
trusted count on the RANGE file itself; it guards a vendor close against another day's or another asset's bar;
and it fails closed on a venue it has no record of.

## 5. Classification, pre-mortem, reconciliation

**Classification.** Not money, not an order, not the universe. No rule reads it, and `RANGE_FAMILIES` is empty.
It contains new numbers (R-CL571-2) that act on nothing until an admission, itself Hussain's act. Not parked.

**Pre-mortem.** Assume it failed in a month. (i) A first range family trades a name whose venue moved: the listing
is today's, not a history. LIMIT, below. (ii) Someone reads the range through the file directly and skips the
scale: the census test catches a rule, not a script. (iii) A stablecoin rule reads 13% of bars: the guard's own
price, measured below. (iv) A new `.US` listing is absent from a stale snapshot and silently reads no signal:
that is the safe direction, and nothing refreshes the snapshot, so it ages: LIMIT.

**Reconciliation.** Code: no reader existed. Vault and ledger: 1083 and 1085 open the input, 1018 and 1035 refused it
on the closing-auction cutoff, which CL-476 and CL-479 removed. Research: R-CL473 section 2 finds grade A support
for range as VOLATILITY information and none for range predicting direction, so this opens an input and promises
no pass. They agree, with one disagreement kept: the brief names `load_aux` as the seam, the code shows its
lookup contradicts clause 3, and the build follows the ruling's clause.

## 5a. Sources, graded

| Grade | Source | What it says here |
|---|---|---|
| A | Parkinson 1980; Garman and Klass 1980; Alizadeh, Brandt and Diebold 2002 (via R-CL473 section 2) | The range estimates variance far more efficiently than closes. Volatility, not direction |
| B | [EODHD methodology](https://eodhd.com/help/methodology) (sells this data) | Open, high, low and close are raw session prices, not adjusted for splits or dividends. Backs clause 2 |
| B | [EODHD EOD API](https://eodhd.com/financial-apis/api-for-historical-data-and-volumes) (sells this data) | Adjusted OHLC is the bar times adjusted close over close, the formula used. Adjusted close is recalculated across history as actions arrive |
| B | [EODHD US exchanges forum](https://forum.eodhd.com/t/us-exchanges-not-included-in-exchanges-list-api-list/663), [supported exchanges](https://eodhd.com/financial-apis/list-supported-exchanges) (sells this data) | The virtual US exchange holds NYSE, NASDAQ, ARCA and OTC names, the per-ticker `Exchange` field says which. `Type` was confirmed by reading the response, not a document |
| A/B against | R-CL473 section 2; Kinlay 2016 and Pagonidis 2013 via that note | Argues the other way: no grade A source says the range predicts direction |

## 6. The gate, as fixed before its first run, and what running it changed

`scripts/mc_cl570_range_input.py`, I1 to I11, in its docstring before the first run, with the plants named there.
Requested plants: mis-scaled range (`raw-scale`, I1), no-range bar (`no-range`, I2), the bar still forming
(`forming`, I3). Result on seeds 20261106, 570, 571 and fresh 42: HEALTHY GREEN; all eleven plants RED on their
own invariant.

Two corrections, both found by running it:
1. **I4 read GREEN against its own look-ahead plant.** The changed future scaled whole bars by one factor, which
   leaves high over close unchanged, so a read of the next bar showed nothing. The future now moves the shape.
   This is the F04 note's I5 shape again: a causality check must reach what the leak changes.
2. **I1's containment test** was a mis-written boolean that could not fail. Corrected before the first full run.

## 7. Own measurement (derived from data, cache as of 2026-11-06)

`artifacts/cl570_range_input/mc_cl570_2026-11-06.json` and `agreement_2026-11-06.json`.

**The reader against the rulings' own break test.** Entry-day differences between the reader and the equity
check's one-scale arm, three range rules, last 3,000 bars, 8 names: **zero on every name and rule**. The same names
on a raw range read against the adjusted close: IBS 2,351 differ over 535 entries on SPY, Keltner 1,282 over 1,378.
The trap reproduces, and AMD's zero is right (it has paid no dividend). NR7 barely moves (1 to 12) because a range
compared with a range keeps one scale except across a split or dividend step.

**Crypto daily, last 720 days.** Read: BTC 687, ETH 700, XRP 710, SOL 707 of 720. **No read on any real series
placed the close outside its range.**

**R-CL570-2's price.** On every coin with both files, 169 are near Binance: median read share 96.9%, minimum 12.6%
(RLUSD). The lowest are stablecoins and fiat tokens (USDC 22%, EUR, GBP, AUD): a flat coin's close is often as near
yesterday's as today's, so the second guard refuses it. Stated, and in the safe direction. Twenty coins are far
from Binance at the median, 7 still current (CYBER, ONE, ACT, ARB, JUP, LAYER, ZKP); they read 0 to 74 bars. A
further 48 have no overlap in their last 250 bars. BTC over its whole history reads 89%, because its early years
disagree more.

**R-CL571-2's cut.** Peak 252-bar no-range share across listed names: 85.3% AZN, 71.8% SAP, 59.5% ISUS, 44.0% NVO,
31.8% UL, 19.0% SHEL, then 4.0% NVS, 3.6% TM, 2.0%, 1.6%. The 5% cut sits in the empty stretch from 4.0% to 19.0%.
Sensitivity: bars skipped of 131,955 on the 17 names with any no-range bar: 11,310 at 2%, 9,477 at 5%, 8,189 at 10%.
A 2% cut adds NVS, TM and SONY stretches; a 10% cut skips the same six names, for fewer bars. AZN: 301 of 3,282 bars
read in all, newest share 3.2%, so it reads now. Its 2023 to 2025 years ran 15% to 19% no-range.

**OTC.** The vendor's list names 7 of our 90 US files on PINK: AIQUY, ATEYY, LRLCY, LVMUY, NTDOY, SIEGY, TCEHY.
The ruling names TCEHY; the rest follow from its clause 4. AZN, UL and SONY read NYSE. ATEYY's no-range share was
0 in 2024 to 2026, so a share test alone would have admitted an OTC name: the listing record is what excludes it.

## 8. Break test, step 14 of the drill

Reused holdout: none, no return read. Hindsight labels: the routine share is causal, read up to the bar, held by I4;
**the listing is today's and is hindsight for a name that moved venue: LIMIT.** Small N: none here; each admission
repeats the venue comparison. Uncounted trials: none, no rule ran on real data except for coverage counts. Cost
differences: none. A settled ruling re-opened: only 1035, only on the terms of 1083 and 1085; FX, volume and
intraday equity stay refused and I6 holds them. Duplication: no second range reader existed, and the crypto read is
Binance's own numbers.

**Agreement:** the code (zero entry differences from the rulings' one-scale arm), the store (no real read outside
its range; all three named traps reproduce) and the research (raw OHLC, adjusted by close ratio) agree. They
DISAGREE in one place, kept above: the brief names `load_aux`, and clause 3 refuses its lookup.

## 9. Self-resolved, PROVISIONAL, researched and break-tested (addendum 718: in force, awaiting presentation)

- **R-CL571-2: what "routine" means.** More than 5% of the name's last 252 bars carry no range, read up to that
  bar. Window chosen a priori (one trading year), share derived from data (section 7). Recommendation: keep.
  Reverts in one constant. Acts on nothing until a range family is admitted.
- **R-CL571-3: which instruments count as listed equities.** Common stocks and ETFs on a named exchange list; non-US
  names by the estate's own exchange routes. The ruling's check included SPY, and measured no warrant, unit or
  fund. A commodity ETF passes this and was not measured separately: LIMIT, each admission repeats the check.
- **R-CL570-2: when a vendor daily close may use a Binance day's range.** Close inside that day's range, and nearer
  that day's close than the day before's. No tolerance to pick. Price: section 7. Alternative rejected: the quarter
  clock, whose newest quarter reads UNMEASURED until 40 days in, so a daily rule would sit silent for about six weeks
  each quarter, and which holds 238 UNRELATED crypto quarters anyway.
- **R-CL570-3: a flat bar on crypto reads no signal.** The ruling states this for equities and is silent on crypto.
  Same reading applied: a bar with no range gives no range. Measured: 143 of 322,804 BTC 15m bars.

## 10. Limits

The listing snapshot is today's, one call, not refreshed by anything. The 4h and 8h reads rest on the clock cut, and
whole slots only. A non-US equity's name-level routine skip was measured on ISUS and one other LSE file only. A
rule's backtest on a stablecoin reads little, by design. No venue comparison was repeated here: each admission owes
it on its own names (R-CL570-1 (iii), R-CL571-1 clause 5).
