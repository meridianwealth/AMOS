# R-CL1343 — the series the account HOLDS, read by T2 and kept current for T1 (F57 / CL-1343, CL-1250, CL-1361; session A1, 2026-12-10)

**Four-step: step 4 of 4**

**Simulation leg:** scripts/mc_cl1343_held_series_rep.py (the step 4 gate, over scripts/mc_cl1343_held_series.py at blob 423aac61; plants in tests/test_cl1343_held_series.py)

Cluster F57-ISUS-RESEARCH-PROXY, re-opened 2026-12-10 when amos-assistant cancelled close
F57-20261203T015138Z-437 for the new rows CL-1250 and CL-1343 (close queue record, "new open row
CL-1343"). CL-1361 (F47, parked by amos-assistant the same day) is the same defect in
`capital_framework._cache_path` and is named here because this build closes it too.

Earlier research on record, read before this note: `research/R-F57-isus-research-proxy.md`,
`research/R-CL813-isus-proxy-experiments.md` (R-F57-1 option (H), RULED "accepted", ledger addendum
1595).

## Route (R4)

Claim A (CL-1343): `scripts/t2_live_run.py` `_decision_bar` builds the cache path from the registry
name, quote: `safe = instrument.replace("/", "-").replace(".", "_")` then
`path = REPO / "data" / "cache" / f"{safe}_daily.csv"`, so `ISUS` -> `ISUS_daily.csv`, a file that
does not exist. The same line is in `_price_of`, the ADV read builds `f"{safe}_ohlcv.csv"`, and
`adaptive_apex/testing/capital_framework.py` `_cache_path` reads
`stem = {"BTC-USD": "BTC-USD_CC", "XRP-USD": "XRP-USD_CC"}.get(instrument, instrument.replace("/", "-").replace(".", "_"))`.

Claim B (CL-1250): `adaptive_apex/testing/bar_refresh.py` `targets` reads
`spec = series_spec(inst) if interval == "1d" else None`, so it refreshes SPY.US for the ISUS leg,
while `scripts/t1_paper_run.py` steps the leg on `scoring_spec(inst)` (ISUS.LSE); and
`adaptive_apex/health/watcher.py` `data_freshness` reads `symbol, declared = research_symbol(inst)`.

The step that answered: step 2, the failing things' OWN docstrings. `bar_refresh.targets`: *"Every
(symbol, interval) the forward stage reads for `rows` ... read with the spec T1 reads it with"*;
`watcher._cache_last_bar`: *"Newest bar date in the daily cache the tester actually steps on"*;
`_decision_bar`: *"the bar the promotion decision read, the Perold decision price"*. Each promises the
series the leg is stepped or held on, and each keys a different one. Step 4 (who consumes):
`t1_paper_run` is `scoring_spec`'s only caller (grep over adaptive_apex, scripts, tools). Step 5 (the
store): `data/cache/ISUS_LSE_daily.csv` last bar 2026-12-07 at 2026-12-10 (read today, live tree);
`data/tester/t2_status.json` holds BH-ISUS-001 at T1 with "no cached daily series for 'ISUS'" (the
row's own measurement, 2026-12-10). Clause (a): two owners disagree (the declaration names the route;
the readers key the registry name), and that is the finding.

## Differential

1. **A keying defect in each reader** (the readers build a stem from the registry name and never ask
   the declaration). Evidence for: 45 of 46 registry instruments are their own cache stem; ISUS is the
   one with a declaration (row CL-1343's census), and every reader that fails is one that skips it.
2. **A missing file** (the cache should hold `ISUS_daily.csv`, and a writer stopped). Evidence against:
   no writer in adaptive_apex, scripts or tools has ever written `ISUS_daily.csv`
   (`grep -rln ISUS_daily` over adaptive_apex, scripts, tools and tests finds two files, neither a
   writer: `adaptive_apex/health/benchmark.py`, the CL-1361 class comment, and
   `tests/test_f47_held_book_series.py`), and the CL-813 build moved T1 to
   the route on purpose.
3. **The wrong series declared** (T2 should read SPY.US, the research symbol). Separated by step 1
   below: SPY.US is priced in USD, the account holds and is filled in pence; it is not the account's
   risk.

Evidence separating 1 from 2: the registry name never had a file; the route's file exists and is the
one T1 scores. Hypothesis 1 stands.

## Gap

**Missing:** one resolution of a registry instrument to the series the account HOLDS, shared by every
reader that prices, sizes or times what the account holds; and a refresh and freshness watch keyed on
the series T1 actually steps.

**What the system does today in its absence:** T2 holds BH-ISUS-001 at T1 every day on a missing file
(deployment UNMEASURED); a hand send would journal no decision bar, no Perold decision price, and an
order tag stamped with the send time; the ADV read finds nothing (and, keyed by hand to the route,
would read pence as dollars, 100x); T1's leg has stepped no bar after 2026-12-07 and the freshness
watch reads SPY.US fresh, so the stall reads as health.

## Classification

Not money, not a venue order, not the universe, not compliance, not a section 51/46.3 amendment, not
an append-only rewrite, not an external send. It touches T2's sizing inputs and the order intent's
journal fields, which is why CL-1343 carries a ruling (which series T2's readers take). No NEW NUMBER
enters a decision path: the pence-to-pound factor is the venue's unit (1/100, already
`execution/account_conversion._SAME`), and T2's own `GBP_USD_A_PRIORI` is reused, not set. The ruling
is built PROVISIONAL under Hussain's direction of 2026-11-20 (ledger 0766b79b) with this note's four
steps.

## Pre-mortem

Assume this fix failed in a month. Why?
- The route file is refreshed but in the wrong field or unit (close vs adjusted_close, pence vs
  pounds), so the leg steps on a series T1 never scored: guarded by reading through `scoring_spec`'s
  own spec, never a hand-built one.
- A consumer of the order tag or the decision price expected USD: the fills are journalled in the
  venue's unit (pence; `runtime/execution_quality.py` "bought 7681, sold 7668, 13 GBX apart"), so the
  decision price in pence is the same unit; stated, not assumed, and tested.
- The ADV in pence inflates capacity 100x: converted at the venue unit, tested with a plant.
- The correlation on the route understates co-movement with US legs (step 1: by about 0.13), so ISUS
  is sized as more diversifying than it is: carried as a stated limit and logged as its own fault
  (it applies to every non-US leg, not ISUS alone).
- The cost dial is re-keyed by accident (`instrument_of` must stay `ISUS`, the cost registry's key):
  guarded by changing only the series readers, never `instrument_of`.

## Step 1 — each option broken alone on our stores (R-CL1343-1; session A1, 2026-12-10)

The ask: which series T2's four readers (deployment risk, decision bar and price, share price, ADV)
take for a declared instrument. Options, each broken ALONE on the live caches, read-only, in process
(`capital_framework.instrument_risk` with `CACHE` pointed at the live `data/cache`, as of 2026-12-10;
scratch scripts `f57/step1.py`, `f57/step1b.py` in the session scratchpad, recorded here because the
scratchpad does not survive a clear):

- **O0, today** (registry name): `instrument_risk` lists ISUS absent; vol, worst day and every pair
  are missing. Broken: the leg is out of the book on a missing file.
- **O1, the trade route everywhere** (ISUS.LSE, `ISUS_LSE_daily.csv`): vol_annual 0.160854, worst
  day 0.062748, 41 pairs; correlation median 0.214, AMD.US 0.342; highest with ABBN.SW 0.570,
  ASML.AS 0.555, AI.PA 0.494 (European closes).
- **O3, the research symbol everywhere** (SPY.US): vol_annual 0.181632, worst day 0.109424;
  correlation median 0.431, AMD.US 0.636; highest with ADI.US 0.704, AAPL.US 0.699, LRCX.US 0.686.
  Its last close is 724.75 USD (2026-12-09) against the route's 7369.0 pence: a decision price on
  SPY.US is in a different instrument and unit from every fill the venue journals for ISUS (pence).
- **O2, split** (per-member stats, price, decision bar and ADV on the route; correlation on SPY.US):
  O1's vol and worst day with O3's correlations.

**The break that decides between O1, O2 and O3 is the correlation**, since price, decision bar and ADV
can only be the held instrument's (O3 prices a different instrument). Against a weekly (ISO-week last
close) correlation of the ROUTE with each leg, which removes most of a 5.5-hour close gap, over the
risk window (3,653 days to 2026-12-10):

| pairs | route daily: median bias, MAE | SPY.US daily: median bias, MAE | max(route, SPY.US): MAE |
|---|---|---|---|
| 28 US legs | -0.138, 0.137 | +0.155, 0.154 | 0.154 |
| 13 non-US legs | -0.066, 0.075 | -0.113, 0.123 | 0.071 |
| all 41 | -0.128, 0.117 | +0.123, 0.144 | 0.128 |

AMD.US: weekly reference 0.456, route daily 0.320, SPY.US daily 0.575.

- O1 BREAKS on sign: the route's daily correlation reads LOW against US legs (median -0.138), the
  Epps direction, so ISUS would be sized as more diversifying than it is. The same bias applies today
  to every non-US leg against every US leg; it is not ISUS's.
- O3 and O2 BREAK on instrument: SPY.US reads HIGH against US legs (+0.155) and LOW against European
  ones (-0.113). It is a USD instrument with no GBP leg, so it co-moves with US stocks more than the
  GBP-held fund does. It is a different risk, not a better reading of this one. O2 would make ISUS the
  only leg whose correlation is read on another instrument.
- max(route, SPY.US) is no better overall (MAE 0.128 against 0.117).

N is 41 pairs over one window, measured, not sampled; the weekly reference has about 520 returns per
pair. This is a measurement on one window, and step 4 repeats it on data this step did not read.

**Reading of R-CL813 E4, which this does not overturn:** E4 measured the held BOOK's co-movement
(the g4 tail measure, against the research object the book was judged on), where a US-close series is
right. T2 sizes the account's holding, whose risk is the route in GBP. R-F57-1 (H)'s own words,
"split by purpose", fit both: research questions on the research object, money questions on the
held instrument.

## Step 2 — research at each break, full text, graded (R-CL1343-1; session A1, 2026-12-10)

Fetched this session by a research leg, with the estate's earlier full-text reads checked first and
cited where they were read (R4 step 1: our own cached research before any literature).

| Grade | Source | Read | Verbatim | What it shapes here |
|---|---|---|---|---|
| A | Burns, Engle & Mezrich, "Correlations and volatilities of asynchronous data", J. Derivatives 5(4):7-18 (1998), https://doi.org/10.3905/jod.1998.408000 | full text, read for `research/R-CL410-series-clock.md` section 2 (quotes carried from there with its page numbers) | p.1 *"correlations are understated"*; p.9 S&P-Nikkei *".146 in daily data ... .298 synchronized"*; p.12 weekly data *"reduce these biases, though not to zero"* | O1's break is the known direction: the route's daily correlation reads LOW against US closes. Weekly is a reference that shrinks the bias, not one that removes it |
| A | Schotman & Zalewska, J. Empirical Finance 13:462-494 (2006), https://ideas.repec.org/a/eee/empfin/v13y2006i4-5p462-494.html | full text, read for `research/R-CL147-held-book-series-key.md` | *"using weekly frequency does not sidestep the consequences of the time-match problem but leads to significant loss of information"* | ARGUES THE OTHER WAY on step 1's reference: the weekly correlation is itself biased and noisier, so it cannot be treated as truth. Step 4 therefore asks only which DAILY reading is closer to it, and reports both errors |
| A | Martens & Poon, J. Banking & Finance 25:1805-1827 (2001), https://doi.org/10.1016/s0378-4266(00)00159-x, quoted in Schotman & Zalewska (2006) p.466 (the full text read for R-CL147) | full text of the quoting paper | *"The use of close-to-close returns underestimates returns correlation because international stock markets have different trading hours"*; S&P 500 vs FTSE 100 *"increases from 0.37 to 0.63"* on synchronous prices | Our pair is this city pair. The size of the bias is large, consistent with step 1's -0.138 median for US legs |
| A | Campbell, Serfaty-de Medeiros & Viceira, "Global Currency Hedging", J. Finance 65:87-121 (2010), https://econpapers.repec.org/RePEc:bla:jfinan:v:65:y:2010:i:1:p:87-121 | abstract-only, NOT USED | (abstract) currencies co-move with world equity markets | NOT USED to decide. It points the same way as our own measurement below, and nothing rests on it |
| B | Burns, "Asynchrony in market data", Portfolio Probe blog (2011), https://www.r-bloggers.com/2011/11/asynchrony-in-market-data/ (syndicated copy); he sells Portfolio Probe portfolio software | full text | *"correlations appear to be too small"*; *"the diversification of portfolios will look too good"* | Names the sizing consequence of O1's break: ISUS would look more diversifying than it is. Shapes, does not decide |
| D | Our measurement, `research/R-CL147-held-book-series-key.md` (data/cache, 2026-10-08) | our store | SPY(USD) vs ISUS(GBX) weekly since 2008 0.62; with SPY in GBP 0.77 | The FX term is large: SPY.US in USD is not the GBP holding's co-movement. This is O3's and O2's break, measured on our own data |

**Abstract-only and NOT USED** (the research leg could read only these abstracts): Kahya, Multinational
Finance J. 1(2) (1997); Lo & MacKinlay, J. Econometrics 45 (1990); Engle & Rangel, Banco de Mexico
WP 2009-17. Each agrees on the direction (daily close-to-close correlation biased downward), and none
is leaned on. Not reached this run: Epps (1979), Dimson (1979), Scholes & Williams (1977).

**A source arguing that the bias is small or ignorable for risk sizing:** searched for and NOT FOUND
(the leg's searches are recorded in its report). Schotman & Zalewska is the dissent on step 1's method,
and is carried as such.

## Step 3 — refine, and the recommendation (R-CL1343-1; session A1, 2026-12-10)

**Refinement.** O2 was meant to cure O1's low correlation by reading the US-close research object.
Step 1 shows it overcorrects against US legs (+0.155) and undercorrects against European ones (-0.113),
and step 2's D row says why: SPY.US in USD carries none of the GBP leg the account holds. A US-close
reading of the HELD fund does not exist in our stores, since ISUS.LSE trades only on the London
clock. O2 cannot be made honest from what we hold. max(route, SPY.US) does not beat O1 overall (MAE
0.128 vs 0.117).

**Recommendation, PROVISIONAL (R-CL1343-1): O1, the trade route, for all four of T2's readers and
for the capital framework's per-instrument risk and correlation**, resolved through one accessor
(`t0_parity.held_series`), with the venue unit converted where a reader needs the account's unit (the
share price and the ADV, pence to pounds) and kept where the venue journals in it (the decision price,
pence, the unit of every ISUS fill). The cost dial keeps the registry key `ISUS`.

**Why:** every reader prices, sizes or times what the account HOLDS, and only the route is that
instrument. Among the daily readings, the route's has the smallest error against the weekly reference
(step 1: MAE 0.117 vs 0.144). That is the stated default the row names. It also makes ISUS read the
way every other leg already reads: each leg on its own close.

**What O1 leaves, stated and not hidden:** the route's daily correlation with US legs reads about
0.13 low (step 1, step 2's A rows), so the book treats ISUS as more diversifying than it is. That
bias is not ISUS's. The capital framework reads every one of the 13 non-US legs against every US leg
the same way today. It is a separate gap in `capital_framework`'s correlation reader (a close-time
asynchrony correction: weekly, lead-lag summed, or synchronised, the step 2 rows). It is logged as
its own fault through the door, not built here. A build here would make ISUS the only corrected leg.

**What would overturn it:** step 4 (pre-registered) repeats the error comparison on a window step 1
did not read. If the research object's daily reading is the closer one there, the recommendation is
re-opened before any landing.

## Step 4 — pre-registration of the held-out replication (R-CL1343-1; session A1, 2026-12-10, before any gate code)

**Question.** On data step 1 did not read, is the trade route's daily correlation still closer to the
weekly reference than the research object's?

**Gate.** `scripts/mc_cl1343_held_series.py`, committed alone after this section. It reads the live
`data/cache` read-only, through `capital_framework.series_from_path` (the framework's own cleaning).

**Window.** From the first ISUS.LSE daily bar (2008-01-22) up to, not including, 2016-12-10, which is
the first day of step 1's risk window (2026-12-10 less `RISK_WINDOW_DAYS` 3,653). No date in it was
read in step 1.

**Pairs.** ISUS against each equity or ETF leg of `data/tester/registry.jsonl` (as step 1), eligible
where the leg has at least 60 daily returns and 60 weekly returns in common with the route in the window
(60 is `capital_framework.MIN_CORR_RETURNS`, the framework's own floor, reused).

**Measures, per pair, exactly as step 1:** the reference is the Pearson correlation of ISO-week last
closes, the route against the leg; the readings are the Pearson correlations of daily returns, the route
against the leg and SPY.US against the leg, on common dates. Error = |reading - reference|.

Deciding inputs: heldout_pairs

`heldout_pairs` is counted from the eligibility rule above before any correlation is computed. Its
minimum is 10, chosen a priori: step 1 had 41 pairs, and below 10 one or two pairs would set the mean.

**Decision rule.** O1 STANDS if the route's mean error over all eligible pairs is no larger than the
research object's; otherwise O1 is OVERTURNED and the recommendation is re-opened before any landing.
The US and non-US splits and the median biases are reported and decide nothing.

**Plants (R24), on synthetic worlds with known truth, two seeds (fixed 1343, fresh 20261210), 1,500
days each, true correlation 0.5:**
- GREEN: both series close at the same instant; the route's daily bias against the weekly reference
  must lie within +/- 0.05.
- RED: the route closes before part of each day's common shock arrives. 40% of day t's common shock
  reaches it on day t+1. Its daily bias must be below -0.08.
If either plant fails on either seed, the outcome is INCONCLUSIVE and the held-out verdict is not read.

## Reconciliation (code, vault, research)

- **Code** (what runs): every T2 reader and the capital framework key the registry name; T1 scores the
  route (`scoring_spec`); the refresh and the watcher key the research symbol. Three owners, three series.
- **Vault** (what was ruled): R-F57-1 (H), "split by purpose", RULED "accepted" (ledger addendum 1595),
  moved only T1 and left T2 unruled; the CL-1343 row states the default, the trade route.
- **Research** (what is known): daily close-to-close correlation across non-overlapping closes reads low
  (step 2's A rows), and a USD proxy carries a different FX term (step 2's D row).
- **Why they disagree:** an unbuilt intent. CL-813 moved T1 onto the route and named the refresh as not
  wired; no row carried T2's readers, the refresh or the watcher across. The research and the vault
  disagree only on the correlation, which O1 carries as a named, separate, book-wide gap.

**Agreement:** code, vault and research agree that the account holds ISUS.LSE and every pricing,
sizing and timing reader must read it; they DISAGREE on whether its daily correlation is fit for sizing,
and that disagreement is the separate asynchrony gap, not this build. The gate's verdict is recorded
under the results.

## Step 4 — pre-registration of the replication that repairs the gate's R24 (R-CL1343-1; session A1, 2026-12-10, before the wrapper exists)

**Why.** The gate committed in b96bf23b builds its `R24` with f-strings, so it is not a literal, and
R-24 (c) admits only a gate with an R24 literal. It ran once, to
`artifacts/mc_cl1343_held_series/run_20261210.json` (not yet committed). Editing it now would break G1,
so it is not edited. My error: the literal form was not checked before the gate commit.

**Nothing about the test changes.** The pre-registration at 0db3738a applies, by reference: its window,
pairs, measures, deciding input, decision rule and plants. The gate under test is pinned by its git blob:

- `scripts/mc_cl1343_held_series.py` at blob 423aac61e2d18119a4d02931e37bc70e035409fc

This test's own gate, committed alone after this section, carries a literal R24, runs the gate under
test unchanged, and compares its record with the first run's field by field:

- `scripts/mc_cl1343_held_series_rep.py`

Deciding inputs: heldout_pairs

**Decision rule.** The pre-registration at 0db3738a's rule, unchanged. The run must also reproduce the
first record exactly (every field), or the outcome is INCONCLUSIVE.

## Step 4 — results of the replication, against the pre-registration at c8df46ce (R-CL1343-1; session A1, 2026-12-10)

Two runs. The gate under test, `scripts/mc_cl1343_held_series.py`, committed alone in b96bf23b after the
pre-registration 0db3738a, ran once to `artifacts/mc_cl1343_held_series/run_20261210.json`; then the wrapper `scripts/mc_cl1343_held_series_rep.py`, committed alone in ac55ba3c after the pre-registration c8df46ce, ran it unchanged (blob 423aac61) to `artifacts/mc_cl1343_held_series/rep_20261210.json`. **Reproduced exactly: 0 differing fields** (`rep_20261210_verdict.json`). The feasibility block was read
before any correlation: heldout_pairs 41 against a minimum of 10, FEASIBLE.

**Plants:** GREEN bias +0.028 (seed 1343) and -0.039 (seed 20261210), both inside +/- 0.05; RED
bias -0.094 and -0.175, both below -0.08. The plants behaved, so the verdict is read.

**Outcome: O1 STANDS.** Over the window 2008-01-22 to 2016-12-10, against the weekly reference:

| pairs | route daily: MAE, median bias | SPY.US daily: MAE, median bias |
|---|---|---|
| all 41 | 0.030, +0.004 | 0.254, +0.275 |
| 28 US | 0.025, +0.004 | 0.311, +0.316 |
| 13 non-US | 0.040, -0.008 | 0.132, +0.016 |

**Reading, including where it disagrees with step 1.** The research object misreads the held fund's
co-movement in both windows, by more in the held-out one (+0.316 against US legs). The route's daily
reading is close to its weekly one in the held-out window: there, its median bias against US legs is
+0.004, against step 1's -0.138. So the asynchrony bias that step 1 measured and step 2's sources
predict did NOT replicate in 2008-2016. One likely reason, not tested here: a thinly traded line, whose
weekly closes are as stale as its daily ones. The separate correlation-reader gap named in step 3 is
therefore logged with BOTH measurements, and its size is window-dependent. It does not change this
verdict: on both windows the route is the closer reading.

**The recommendation, PROVISIONAL, goes to Hussain via amos-assistant:** O1 as stated in step 3.

**Break-test of the recommendation:**
- Reused holdout: the held-out window was not read before the gate ran; step 1's window was, and that
  is said.
- Hindsight labels: none; no label enters.
- Small N per cell: 41 pairs in the held-out run, 13 in the smallest group, which decides nothing.
- Uncounted trials: one gate run; step 1's two scratch measurements are reported in full.
- Cost differences: the cost dial keeps the registry key `ISUS` and its schedule (verified: the ISUS
  schedule needs no share price, `needs_share_price` false, dial 30.57 bps at any of three prices).
- A settled ruling re-opened: none. R-F57-1 (H) is untouched; T1 still scores on the route and the held
  book still reads the research object.
- An existing module duplicated: none. `held_series` sits beside `trade_route` and reads it.
