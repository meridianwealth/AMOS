# R-CL1200-1 — when is a daily bar FINAL? A per-class finalisation rule for R-TB-4's trusted prefix (F43-TRUSTED-PREFIX-UNENFORCED, CL-1200): four steps

**Four-step: step 1 of 4**

Session A8, worktree wt-A8, from 2026-12-10. Handed by amos-assistant from batch B-2026-12-10
(Hussain "yes", 2026-12-10), judge cluster B3 (`audit/handbacks/depth_judge/R10 judge scope 3 of 6.txt`):
*"(i) a per-class finalisation rule whose lag is measured from the vintage ledgers (crypto, fx, equity,
LSE), not chosen"*. The rule puts a NEW NUMBER in a decision path (drill step 6), so the four steps are
run and the recommendation is built PROVISIONAL, with its break-test sent to amos-assistant.

## Route (R4, in order; the claim with its FILE and QUOTE)

**The claim.** `adaptive_apex/data_vendors/bar_completeness.py` `completeness`: a bar is trusted iff
*"its stated close is at or before the observation moment"* (the module docstring, basis
`VENDOR_CLOSE_TIME`), and likewise for `SESSION_CALENDAR` and `UTC_GRID`: `if last_close <= moment:`
trusts it. Nothing allows for the vendor still writing the bar after its nominal close.

1. *Our own cached data:* the vintage ledgers (`data/cache/vintages/*_daily.jsonl`, F29) and, since
   R-F14L-1, the year blocks each restating publish replaced (`vintages/kept/`, first kept row
   2026-12-03T22:16Z). Measured in section 1.1: bars ARE rewritten after their nominal close, in every
   class with data except LSE. The claim survives step 1.
2. *The docstring:* `completeness` answers *"How many bars from the start had closed"*. "Closed" is
   about the market's session. Whether the VENDOR has finished writing the bar is a second question the
   module never asks. Its docstring's own word for the bar it trusts is "complete".
3. *Provenance and scope:* R-TB-4 (2026-08-14), *"Completeness is declared, not inferred"*. R-TB-3:
   *"A bar still open at `t` does not exist for that decision"*. Neither says whether a closed bar the
   vendor will still rewrite is "complete". The scope of the ruling is silent, and by clause (b) silence
   is not an explanation.
4. *Who consumes it:* `series/trusted_series.trusted_reading` slices by the sidecar's count for the
   sweep, and `testing/forward_series.py` (R-CL482, "enforce") for T1. The audit (R09 challenge,
   group 3) re-measured on `data/tester/consumed_bars.jsonl` against the cache: 61 consumed returns
   differ by more than 1 bp, 59 of them the newest bar at consumption. For BTC, 22 of 40 differ (median
   139.5 bp, max 1,279).
5. *The store of what happened:* section 1.1.
- **Answered at step 5.** The defect claim stands. The open question is the RULE.

## Differential

- **(a) The rule lacks a finalisation allowance (the claim).** Evidence: own-bar revisions are seen
  after the nominal close in crypto (121 of 374 bars), US equity (75 of 1,055) and fx (148 of 403,
  most of them before close; see 1.1). None of them is a back-adjustment by the measure's test.
- **(b) The nominal close is wrong, so the bar is still OPEN when trusted** (a calendar defect, which
  is CL-1115's shape for LSE). Evidence against it as the whole story: crypto's close is the UTC grid's
  midnight, which is not in doubt, and its revisions run to 25.5 h after it. For fx, most revisions are
  seen BEFORE the declared close (median lower bound -13.6 h), so they are open-bar updates the
  existing rule already withholds. They are not this gap.
- **(c) The revisions are back-adjustments of history (dividends and splits), CL-1266's restatement,
  not finalisation.** Evidence against it: the measure classifies a revision as an adjustment when the
  bar before it moved by the same ratio in the same transition, and counts 0 in every class. The
  revised bars are the bar's own value changing.

(a) holds for crypto and US equity. (b) explains most fx revisions and is not this row's. (c) is
ruled out on this window.

## Gap (R3)

**What is missing:** a statement, per asset class, of how long after its nominal close the vendor
still rewrites a daily bar, and a completeness rule that reads it. **What the system does today
without it:** a crypto daily bar is trusted from 00:00 UTC, and a US bar from the session close.
T1 and the sweep then consume a value the vendor rewrites hours later, in 121 of 374 crypto bars
seen twice, by a median 131.6 bp.

## Classification (drill step 6)

A NEW NUMBER in a decision path: a lag that moves which bar T1 and the sweep may consume. That is a
STOP for the sitting, built PROVISIONAL under the standing direction (addendum 1095 and ledger
0766b79b: READY ruling-held asks are built provisionally). This is not a kept kind: no Sharia question,
no live order or money (T1 is paper), not F203. **R-CL1200-1** is the ask.

## Pre-mortem — "this was built and failed within a month: why?"

- **The lag was read off one week.** The kept blocks begin 2026-12-03, so the window holds one weekly
  cycle, one month-end and no quarter-end. A vendor behaviour that runs monthly is invisible.
- **The tail sets the number.** A max-observed rule lets one late correction (US: one bar at 119 h)
  withhold every US bar for five days. A rule that ignores the tail consumes that correction silently,
  unless CL-1266's flag catches it.
- **The fetch cadence is the resolution.** A revision is seen only at the next fetch, so the measured
  lag is an upper bound on when the bar settled and a lower bound on when it was LAST changed. A change
  of fetch schedule moves the measured number.
- **A delay costs signal.** Every hour of lag is an hour of later decisions on every series of the
  class. The cost is unmeasured until step 3's gate.

## 1. Step 1 — each option broken alone, on the live record (2026-12-10)

### 1.1 The record (derived from data)

`py -3.14 research/R-CL1200-gate/measure_finalisation_lag.py <live data/cache>`, run 2026-12-10 ~20:40Z
on the live store, read-only. Output: `research/R-CL1200-gate/measure_run_1.log`. Method in the
script's docstring: walk each daily file's vintages BACKWARD from the live CSV through the kept blocks.
A bar is REVISED if a recovered vintage differs from the live value by more than 1 bp (the audit's
threshold). Its lag is bounded below by the last differing vintage's `observed_at` minus the nominal
close, and above by the next vintage's. Only bars first seen within 4 days of their close are counted,
so each one's early life is visible.

| Class | Files | Bars seen ≥2 times | Own-bar revisions | Back-adjustments | Lag lower bound, h (median / p90 / max) | Upper bound, h (median / max) | Size, bp (median / max) | Revisions at ≥ close + 24 h / 48 h / 96 h |
|---|---|---|---|---|---|---|---|---|
| crypto | 45 | 374 | 121 | 0 | 5.3 / 24.1 / 25.5 | 26.5 / 37.5 | 131.6 / 2,682.5 | 14 / 0 / 0 |
| fx | 77 | 403 | 148 | 0 | -13.6 / 3.7 / 114.1 | 5.1 / 131.9 | 19.8 / 393.1 | 3 / 2 / 2 |
| US equity | 78 | 1,055 | 75 | 0 | 21.7 / 23.4 / 119.3 | 31.1 / 128.7 | 14.4 / 302.4 | 6 / 3 / 2 |
| other equity | 12 | 374 | 1 | 0 | 120.8 (n = 1) | 121.9 | 29.1 | 1 / 1 / 1 |
| LSE | 2 | 85 | 0 | 0 | — | — | — | 0 |

Two shapes are visible, and the step-1 breaks below turn on them:

- **A BULK with a class-specific timing.** US equity revises 74 of its 75 bars between close + 12 h and
  close + 24 h, which looks like the vendor's next-day end-of-day pass. Crypto revisions run to 25.5 h,
  14 of them at or after close + 24 h. Fx revises almost entirely before its declared close.
- **A thin TAIL** at 114-121 h: fx 2, US 2, other equity 1. These are five bars in about 2,300.

### 1.2 Each option, broken alone

- **O1 — lag = the MAX observed lower bound per class** (crypto 25.5 h, fx 114.1 h, US 119.3 h, other
  equity 120.8 h, LSE none). **Broken:** the tail sets it. Five bars out of about 2,300 would withhold
  every US and fx bar for nearly five days. LSE gets no number at all (2 files, 0 revisions, which is
  an absence and not a measurement, by clause (c)). It is "measured", but it is a measurement of the
  worst case of one week.
- **O2 — lag = a quantile of the lags per class** (for example p90). **Broken:** the quantile is a
  CHOSEN number, which is the thing the judge's "measured, not chosen" refuses. It also consumes, by
  construction, the revisions above it, silently, unless something flags them.
- **O3 — no lag; consume and FLAG what the vendor later rewrites** (CL-1266's mechanism alone).
  **Broken:** T1 still decides on provisional values. 121 of 374 crypto bars move by a median 131.6
  bp after being trusted, and a flag after the decision does not undo the decision. This is the defect
  the row names.
- **O4 — a two-fetch STABILITY rule:** a bar is final once two fetches at least Δ apart, both after
  its close, read the same value. **Broken in part:** Δ is a number, and the cadence of fetches varies
  by loop and by day. A bar fetched once a day would wait a day whatever its class. It does adapt to
  vendor behaviour without a per-class table, and it is the only option that needs no lag table.
- **O5 — lag = the upper edge of the BULK per class, the tail FLAGGED** (O1 on the bulk, and O3 on
  the tail). The bulk's edge is read from the data by a stated rule (the largest gap in the sorted
  lags, which separates US's 12-24 h cluster from its 119 h outliers), not by a chosen quantile.
  **Broken in part:** the gap rule is itself chosen a priori, even if the number it yields is derived.
  On one week, the split between bulk and tail rests on five bars. It needs CL-1266's flag to exist,
  or the tail is consumed silently. It survives step 1, with these breaks carried.

### 1.3 What is left for the research

1. Is there a published finalisation or late-revision schedule for EODHD end-of-day data, by class?
   This would be a B source, and the vendor sells the data, so the interest must be named.
2. The literature on real-time versus revised data ("vintages", Croushore and Stark), on whether to
   decide on first releases or wait, and what that costs.
3. Crypto "daily close": which UTC cut each venue and aggregator uses, and when the aggregate
   settles.
4. A source that argues the other way: that deciding on the first print is right, because the revision
   is noise the strategy should be robust to.

The cost side (how much a one-day delay costs a T1 decision, against the provisional error it avoids)
is step 3's gate, not step 1's.

### 1.4 Dated correction, 2026-12-10 ~21:00Z: the measure re-run (runs 2-4); section 1.1's table is superseded where it differs

Section 1.1 stands as committed and is corrected here, not rewritten (S6). **What was wrong:** run 1's
walk treated only a `CORRECTED` publish as a history change. A `BACK_ADJUSTED` or `RESPANNED` publish
was walked as unchanged history, so vintages before a back-adjustment were reconstructed with the
ADJUSTED values. That understated revisions and counted 0 back-adjustments. **How it was checked:** the
kinds were read from the ledgers (`SAME` 122,234; `EXTENDED` 47,287; `CORRECTED` 14,511 + 350 kept;
`BACK_ADJUSTED` 2,845 + 77 kept; `RESPANNED` 330 + 1 kept). The kind set was then taken from
`series/fingerprint.py` `history_differs`. Run 2 surfaced 23 OXY.US bars at a uniform 51.7 bp that the
adjustment test missed: the vendor prints 4 decimals, so one factor reads as ratios about 1e-6 apart,
and run 4 tests the ratio at 1 bp. Run 3 applied the "first seen within 4 days of close" filter to
every bar, which moved nothing. Logs: `measure_run_2.log`, `measure_run_3.log`, `measure_run_4.log`.

**Run 4, the figures of record:**

| Class | Bars seen ≥2 times | Own-bar revisions | Back-adjustments (excluded) | Lag lower bound, h (median / p90 / max) | Upper bound, h (median / max) | Size, bp (median / max) | Revisions at ≥ close + 24 h / 48 h / 96 h |
|---|---|---|---|---|---|---|---|
| crypto | 270 | 126 | 0 | 5.3 / 24.0 / 25.5 | 26.5 / 37.5 | 141.0 / 2,682.5 | 14 / 0 / 0 |
| fx | 401 | 148 | 0 | -13.6 / 3.7 / 114.1 | 5.1 / 131.9 | 19.8 / 393.1 | 3 / 2 / 2 |
| US equity | 888 | 75 | 376 | 21.7 / 23.4 / 119.3 | 31.1 / 128.7 | 14.4 / 302.4 | 6 / 3 / 2 |
| other equity | 31 | 1 | 0 | 120.8 (n = 1) | 121.9 | 29.1 | 1 / 1 / 1 |
| LSE | 47 | 0 | 28 | — | — | — | 0 |

**What changes for step 1:** nothing in the breaks. The bulk-and-tail shape and the per-class timing
are the same. **What is new:** back-adjustments are the larger population in equities (US: 376
back-adjusted against 75 own-bar revisions; LSE: 28 against 0). They are CL-1266's shape, and no
finalisation lag measured on own-bar revisions covers them. A rule that waits for the bar to settle
does not wait for the ex-date restatement of the bar BEFORE it. CL-1266 needs its own mechanism, and
this note does not claim that CL-1200's lag closes it.

## 2. Step 2 — the sources, fetched and graded (2026-12-10)

Fetched by a research-leg agent in this session (the WebFetch tool returns verbatim quotes of about
125 characters at most, so the quotes are short). Where a page was not fetched, this says so, and
nothing is filled in from memory.

| # | Source | Depth | Grade | Finding (quote) | Scope: what it does NOT cover |
|---|---|---|---|---|---|
| S1 | EODHD, "Data Update Times", https://eodhd.com/llms-full.txt | primary, vendor text | **B: EODHD sells this data and its subscriptions** | "US EOD (NYSE/NASDAQ) \| 16:15 EST \| 15 min after close"; "Crypto EOD \| Every 4 hours from 00:00 GMT"; "Forex EOD \| Every 4 hours from 00:00 GMT"; "International EOD \| 2-3 hours after close" | No statement on corrections, revisions or finality anywhere in the file. These are first-availability times, not settle times. |
| S2 | EODHD EOD API page, https://eodhd.com/financial-apis/api-for-historical-data-and-volumes | primary | **B (same interest)** | "We update each stock exchange 2-3 hours after the market closes."; crypto and fx "trade around the clock, so their last bar is the current UTC day" | No corrections policy, and no crypto cut beyond "current UTC day". |
| S3 | CoinGecko API docs, coins/{id}/market_chart and /ohlc, https://docs.coingecko.com/reference/coins-id-ohlc.md | primary | **B: CoinGecko sells API plans** | "The last completed UTC day (00:00) is available after 00:35 UTC the next day."; **"Values may be revised for up to 2 days after the date as later data settles."** | Not EODHD. Its own compliance page calls the close "a snapshot at 00:00:00 UTC" with no settling caveat, so the vendor's two pages disagree. |
| S4 | Kaiko REST docs, market open and close, https://docs.kaiko.com/rest-api/general/getting-started/api-output/market-open-and-close | primary | **B: Kaiko sells institutional crypto data** | "The closing price is calculated as the last trade prior to 00:00:00 UTC." | Silent on late trades and revisions. |
| S5 | Stark & Croushore 2002, J. Macroeconomics 24(4) 507-31 (abstract); locator added 2026-12-18 from correction 2.1: https://scholarship.richmond.edu/economics-faculty-publications/2 | abstract | A on venue (replication not checked) | accuracy "can be deceptively lower when using latest-available data rather than real-time data" | Quarterly macro aggregates revised over months, not bars revised over hours. Only the abstract was read. |
| S6 | **Argues the other way:** Mankiw & Shapiro 1986, "News or Noise?", NBER WP 1939 (abstract, RePEc); locator added 2026-12-18 from correction 2.1: https://ideas.repec.org/p/nbr/nberwo/1939.html | abstract | not A as fetched (a working paper) | "the revisions in GNP data are not forecastable": the first print is an efficient estimate, so deciding on it is rational. | It does NOT say the error is small. GNP, not market bars. |
| S7 | Cboe Titanium US Equities, Official Closing Price spec; locator added 2026-12-21 (session A8): https://www.cboe.com/document/tech-spec/content/technical-specifications/cboe-titanium-u.s.-equities-auction-process/openingclosing-auction/official-closing-price | primary | **B: Cboe sells market data** | the official close is "disseminated to the consolidated tape during the post market trading session", with updates through 20:00 ET | Cboe-listed only. Covers up to close + 4 h, so it does NOT explain the close+12-24 h rewrites measured in 1.4. |
| S8 | Croushore & Stark 2001; Croushore 2011 (JEL); locator added 2026-12-18 from correction 2.1: https://econpapers.repec.org/RePEc:eee:econom:v:105:y:2001:i:1:p:111-130 | citation and abstract only; **NOT USED** (correction 2.1) | not graded on content | (the full texts came back undecodable; nothing quoted) | A gap, stated. |
| E | Our own question: does a decision on the first-seen bar differ from one on the settled bar, per class and lag? (added 2026-12-21: our own pre-registered experiment, prereg 06048f78, with no external locator; NOT USED as an external source) | — | **E** | no external source measures EODHD's settle time | Only a replay on our vintage ledgers answers it. That is step 4's gate. |

**What step 2 hands to step 3.**

1. **No source states when an EODHD bar is final.** The vendor states availability (S1, S2), and its
   4-hourly crypto and fx refresh from 00:00 GMT is consistent with rewrites running through the
   following UTC day, which is section 1.4's crypto bulk (lag lower bound max 25.5 h, upper bound
   median 26.5 h). The vendor does not state it. **The lag must come from our own ledgers (a D
   figure), as the judge's "measured, not chosen" requires.** No outside number exists to choose
   instead.
2. **The one aggregator that states a settle window, CoinGecko, says "up to 2 days" (S3).** That is
   the same order as our crypto upper bound of 37.5 h. It is B evidence that a day-scale crypto
   settle is a market-wide property, not an EODHD defect.
3. **The US rewrites at close+12-24 h have no source** (S7 reaches close+4 h). By R4 clause (b),
   silence does not explain them, so they are measured and carried as measured, with no cause
   asserted.
4. **The other way (S6) is a real argument with a narrow reach:** the first print may be the best
   estimate at the time, and still be wrong by 141 bp (crypto median). Whether waiting pays is a COST
   question, deciding on a worse-but-sooner value against a better-but-later one. S5 says only that
   a backtest scored on revised data flatters itself, which is the T0/T1 parity concern. **Step 3's
   gate must therefore price the delay, not only the error.**

#### 2.1 Dated correction, 2026-12-10 ~23:40Z: locators for S5, S6 and S8, and S8 marked NOT USED

The rows above stand as committed and are corrected here, not rewritten (S6). `tools/ask_readiness.py`
read three rows with no locator a checker can fetch, and S8 at abstract depth with no NOT USED mark.
The rows' content is unchanged. Only the locator and the mark are added:

| # | Source | Locator |
|---|---|---|
| S5 | Stark & Croushore 2002, J. Macroeconomics 24(4) 507-31 (abstract) | https://scholarship.richmond.edu/economics-faculty-publications/2 |
| S6 | Mankiw & Shapiro 1986, "News or Noise?", NBER WP 1939 (abstract) | https://ideas.repec.org/p/nbr/nberwo/1939.html |
| S8 | Croushore & Stark 2001; Croushore 2011 (JEL). **NOT USED**: nothing in this note rests on it | https://econpapers.repec.org/RePEc:eee:econom:v:105:y:2001:i:1:p:111-130 |
| S7 | Cboe Titanium US Equities Auction Process, Official Closing Price (locator added 2026-12-21, session A8, after Hussain approved the R1/V1 spend, addendum 1798) | https://www.cboe.com/document/tech-spec/content/technical-specifications/cboe-titanium-u.s.-equities-auction-process/openingclosing-auction/official-closing-price |

## 3. Step 3 — the recommendation, stated before any pre-registration (2026-12-10)

**Recommendation: O5, stated as a rule and not as a number.** For each class c (crypto, fx, US
equity, other equity, LSE), a daily bar counts as COMPLETE only at its nominal close plus **L_c**.
L_c is computed by a fixed procedure from the vintage ledgers (section 1.4's measure); nobody picks it:

1. Take the own-bar revisions of class c (back-adjustments excluded, which are CL-1266's), with
   their lag lower bounds lo > 0. Revisions before the close are already withheld as open bars.
2. Sort the lo values and split them at their LARGEST GAP. Below the gap is the BULK, the vendor's
   routine settling. Above it is the TAIL, late corrections.
3. **L_c = the largest lag UPPER bound (hi) in the bulk**, the first fetch that saw each bulk bar
   final. Rounding goes up to the whole hour.
4. A class with fewer than **10** post-close own-bar revisions gets **no L_c**. Its bars stay on
   today's rule, and the record says "UNMEASURED". The 10 is chosen a priori: below it the largest
   gap is undefined in practice. Clause (c) applies: the absence of a measurement is not a zero.
   On section 1.4's figures this leaves LSE and other equity unmeasured.
5. The TAIL is not waited for. It is FLAGGED after consumption by CL-1266's mechanism (a consumed
   return restated by the vendor is flagged, never silently kept). So O5 needs CL-1266's flag, and
   the two are built together.

`bar_completeness` reads L_c from one registered table, with the basis `MEASURED_SETTLE` and the
procedure's run named beside each figure (R1: derived from data, store named). A new run of the
procedure is a new version of the table. It is never an edit in place.

**What this does that the check does not require:** it states the class's settle lag beside its
evidence, so a vendor change shows up as a moved figure in the next run rather than as silent
provisional consumption. It also leaves the rare corrections to a flag instead of letting them
set a five-day wait.

**Step-1 options, carried:** O1 (the max) loses to the tail. O2 (a quantile) is a chosen number.
O3 (flag only) leaves the defect. O4 (two-fetch stability) is kept as the gate's COMPARATOR, because
it is the one option that needs no table.

### 3.1 What the gate must answer (designed here, pre-registered next, committed alone)

It replays the vintage ledgers, deterministically, with no clock:

- **Held out.** L_c is fitted by the procedure on the FIRST half of each class's vintage window and
  scored on the SECOND. A lag fitted and scored on the same week is the reused-holdout failure.
- **Error leg.** On the scored half, count the share of consumable returns that differ from the
  live (final) value by more than 1 bp: today's rule (L = 0), O5 (L_c), and O4. Report the size
  distribution too.
- **Delay leg (the cost, from step 2's finding 4).** For each rule, the hours by which each bar's
  first consumption is deferred, and the number of T1 steps (one per run day, from
  `data/tester/consumed_bars.jsonl`'s consumed_on cadence) that would have consumed one bar fewer.
  A strategy-level price of delay is NOT claimed: the T1 legs' signal horizons are not in this
  ledger. The delay is reported in bars and steps, and the ask says so.
- **Plants.** A planted vendor that rewrites every bar at close + 40 h must move crypto's L_c past
  40 h (the procedure must SEE it). A planted vendor that never rewrites must give L_c = none
  (UNMEASURED), never 0. A healthy twin is today's ledgers unchanged.
- **Stability.** The procedure is run on a fixed and a second split (first half against odd days)
  and must give the same bulk/tail split per class.

The deciding inputs, the criteria and their materiality are fixed in the pre-registration, not here.

## 4. Step 4 — pre-registration

*Committed before the gate is written. The gate, `scripts/mc_cl1200_settle_lag.py`, is committed ALONE
after this section and before any scored run. The build follows the results.*

**What the gate runs.** It is a deterministic replay with no randomness and no clock, so "fixed" and
"fresh" are two SPLITS of the record, not two seeds. It reads the live vintage ledgers and kept blocks
read-only, with the walk of `research/R-CL1200-gate/measure_finalisation_lag.py` (run 4's rules:
`history_differs`'s three kinds, adjustments at 1 bp, newborn bars only).

**Splits.** For each class, its vintage rows are ordered by `observed_at`, and the median `observed_at`
over the class's files is the CUT.
* **Fixed split:** fit on bars whose close is before the cut, score on bars whose close is at or after it.
* **Fresh split:** fit on bars whose close falls on an odd UTC day-of-month, score on even.

**The procedure under test (section 3, unchanged):** the post-close own-bar lags (lo > 0) of the fit
half; the largest gap; L_c = the bulk's largest hi, rounded up to the hour; fewer than 10 such
revisions gives UNMEASURED.

**Rules scored on the score half,** for every bar first seen within 4 days of its close:
* R0, today's rule: consumable at the first vintage at or after the close;
* R5, O5: consumable at the first vintage at or after close + L_c (R0 where UNMEASURED);
* R4, O4: consumable at the first vintage after the close whose value equals the previous vintage's,
  both after the close.
A bar's CONSUMED value is its value in that vintage. It is REVISED if it differs from the live value by
more than 1 bp.

**Deciding inputs:** settle_lag_fit_half

**Readings (reported, not criteria):** per class and rule, the revised share, the median and max size
in bp, the median hours of deferral against R0, and the bars not yet consumable at the record's end.

**Plants** (built inside the gate on copies of the crypto ledgers' values; nothing is written to the
store):
* P1: every crypto bar's last rewrite moved to close + 40 h (its value before then perturbed by 50 bp);
* P2: every crypto bar made final at its first post-close vintage (no rewrites);
* the healthy twin is the record unchanged.

**Criteria** (materiality chosen a priori, the reason given):
* **C1, the procedure sees.** P1 gives crypto L_c > 40 h. P2 gives crypto UNMEASURED, never 0. Anything
  else means the procedure cannot read the record, which is BLIND.
* **C2, it pays on held-out data.** For every class the fit half MEASURES, on BOTH splits, R5's revised
  share is at most HALF of R0's. Half is chosen a priori: a rule that waits up to a day and a half
  must remove most of the provisional consumption, or flagging alone (O3) is the cheaper answer.
* **C3, it is stable.** For every measured class, L_c on the two splits differs by at most 4 h. 4 h is
  EODHD's stated crypto and fx refresh interval (S1): two fits closer than one refresh cannot be told
  apart by the record.

**Verdict.** GREEN if C1, C2 and C3 all hold. RED otherwise. BLIND if C1 fails. **On RED, O5 is not
built.** The results then report R4 against R0 on the same readings, and the ask goes back with O4 or O3
and its measured cost. A class that is UNMEASURED on either split is reported as such, and no lag is
built for it.

**Deciding inputs:** settle_lag_fit_half

## 5. Step 4 — results, against the pre-registration d9a79991, gate 03a26699 (2026-12-10)

Run of record: `py -3.14 scripts/mc_cl1200_settle_lag.py <live data/cache> --out artifacts/mc_cl1200_settle_lag.json`,
2026-12-10 ~23:00Z, read-only on the live store, exit code 1. The record is `artifacts/mc_cl1200_settle_lag.json`.

**Verdict: BLIND.** C1 FAILS. C2 and C3 hold vacuously or partly (below). **By the pre-registration, O5 is
NOT built.**

**C1, the procedure sees: FAILS.** Plant P1 (every crypto bar rewritten until close + 40 h) gives crypto
**L = 15 h**, not > 40 h. The fit read 180 revisions and split them at a 11.3 h gap into a bulk of 45
(lo max 14.2 h) and a tail of 135. P2 (no rewrites) gives UNMEASURED, as required. **Why it is blind:**
a planted last-rewrite at 40 h is SEEN at whatever fetch comes last before 40 h, so the lags spread
continuously between the close and 40 h with the fetch schedule. The largest gap in a continuous spread
is an accident of that schedule, not a boundary. The procedure splits it anywhere. The step-1 break of
O5 ("the gap rule is itself chosen a priori") is the one that broke it.

**The record is too short for the fixed split.** Kept blocks begin 2026-12-03, so the first half of
each class's window holds almost no recoverable revisions. On the fixed split every class is
UNMEASURED (crypto 0 revisions, US 0, fx 2). Only the odd/even split measured anything (crypto
L = 30 h on 53 revisions; US L = 55 h on 41). C3 could therefore not be scored on any class, and C2
was vacuous on the fixed split.

**The readings (reported, not criteria):** the held-out revised share of consumed returns, by rule.

| Class | Split | R0 today | R5 (O5) | R4 two-fetch | R4 median deferral h | R4 not yet consumable |
|---|---|---|---|---|---|---|
| crypto | fixed | 0.704 (135) | 0.704 (UNMEASURED) | 0.291 | 21.8 | 32 |
| crypto | fresh | 0.311 (135) | 0.000 (L 30 h) | 0.087 | 17.6 | 9 |
| fx | fixed | 0.131 (229) | 0.131 (UNMEASURED) | 0.005 | 11.9 | 28 |
| fx | fresh | 0.135 (222) | 0.135 (UNMEASURED) | 0.009 | 17.1 | 11 |
| US equity | fixed | 0.311 (444) | 0.311 (UNMEASURED) | 0.278 | 9.4 | 9 |
| US equity | fresh | 0.501 (445) | 0.493 (L 55 h; deferral 48.1 h) | 0.484 | 10.6 | 9 |
| LSE | both | 0.208 / 0.625 (24) | UNMEASURED | same as R0 | 8.5 | 0 |
| other equity | both | 0.000 (16 / 15) | UNMEASURED | 0.000 | 9.8 / 7.7 | 0 |

### What the results say

1. **The defect is larger on held-out bars than section 1.4 suggested.** Under today's rule, 31-70% of
   crypto returns and 31-50% of US returns consumed on newborn bars were later rewritten by more than 1
   bp. A finalisation rule is owed. That part of the claim survives the gate.
2. **O5 as specified cannot be adopted.** It is BLIND (C1), and on a one-week record it cannot even fit
   a lag on the fixed split. It is dropped, as addendum 411 requires (*"drop the fix if it can't be
   made honest"*).
3. **O4 (two-fetch stability) is the strongest rule the readings show, and it was NOT pre-registered as
   the candidate.** It cuts fx from 13% to about 1% and crypto from 70% / 31% to 29% / 9%, at a median
   deferral of 10-22 h. It does little for US equity (31% to 28%, 50% to 48%). That means the US rewrites
   arrive AFTER two agreeing fetches, so stability is not finality there. Adopting O4 on these readings
   would select a rule on the data that scored it. **It needs its own pre-registration and a longer
   record**, which is the next loop's.
4. **US equity has no rule here that works.** Neither O4 nor a 55 h lag brings its rate down materially.
   This is the same finding as section 1.4 and step 2's finding 3 (no source explains the
   close+12-24 h rewrites). It is carried as measured, with no cause asserted.

### Scenarios the research covered, checked against the gate

- **S3 (CoinGecko, "up to 2 days")** is consistent with the fresh split's crypto L of 30 h and R4's
  21.8 h deferral. The gate covers it.
- **S6 (the first print is efficient)** is the R0 arm. The gate shows the first print is wrong more
  often than not for crypto, which answers it on our data.
- **The cost of delay** is reported in hours and in bars not yet consumable. It is not priced against
  strategy returns, as section 3.1 said in advance.

### The ask as it now stands (for amos-assistant)

**R-CL1200-1 (gate BLIND; nothing built):** what should T1 and the sweep do about provisional daily
closes?
(a) build O4 (two agreeing post-close fetches) PROVISIONAL now, on these readings. This is not
recommended, because it is a rule chosen on the data that scored it;
(b) pre-register O4 against R0 on a record of at least 4 weeks of kept blocks (kept since
2026-12-03, so from about 2026-12-31), with C1 plants that O4 must see. Meanwhile build only CL-1266's
FLAG, which marks a consumed return the vendor later rewrote, so nothing provisional is silently
kept;
(c) stop T1 consuming crypto daily bars until (b) reads.
**Recommendation: (b).** Break-test: this gate's BLIND verdict and the readings table above. The flag
in (b) is the mechanism the judge's "Fixed means (ii)" already asks for.

### 5.1 Source S8 marked, and the readiness this ask has (2026-12-10)

**S8 (Croushore & Stark 2001; Croushore 2011): NOT USED.** Only the citation and abstract were read. No
finding, criterion or reading in this note rests on it. S5, at abstract depth, carries the one
real-time-data point used, and is marked as abstract-only in its row.

**F2 is not met, and only a replication repairs it.** The gate wrote no `o4e` record of its deciding
input (`settle_lag_fit_half`) read before scoring. The recommended route (b) is a NEW pre-registration,
of O4, and it will carry that block from its first run. This ask therefore goes to amos-assistant
marked NOT READY on F2, with the BLIND verdict, which stands either way, because a BLIND gate builds
nothing.

## 6. Step 4 — pre-registration of O4 against R0, route (b) (2026-12-18)

*Session A8, worktree wt-A8. F43 was handed back to A8 by amos-assistant on 2026-12-18 under Hussain's direction of that day, verbatim: "can we make sure all the rulings are solved provisionally using the four step method and no build blocks on a ruling and the closes get submitted". This section takes step 3's standing recommendation for the ask, (b) of section 5, and builds it PROVISIONAL: a NEW pre-registration of O4, committed ALONE before its gate. The gate, `scripts/mc_cl1200_o4_two_fetch.py`, is committed ALONE after this section and before any run. It carries the `o4e` block that section 5.1 said only a new pre-registration could carry (F2).*

**Why a new pre-registration and not O4 built now (option (a)).** Gate 03a26699 scored R4 on bars closing up to 2026-12-10. Adopting O4 on those readings would select a rule on the data that scored it, which is the reused-holdout break of addendum 411. This pre-registration scores R4 only on bars that gate never saw.

**What the record holds (derived from data, measured 2026-12-18 on the live vintage ledgers `data/cache/vintages/*_daily.jsonl` and their kept blocks, read-only, with gate 03a26699's walk; script `count1200.py` in the session scratchpad, its figures copied here):** the record ends at 2026-12-18 16:49Z. Newborn bars closing on or after 2026-12-11 00:00Z, with at least two post-close sightings: crypto 317 of 360, fx 484 of 551, US equity 716 of 716, other equity 48 of 48, LSE 10 of 10.

**The rule under test, R4 (O4, unchanged from section 4):** a bar is consumable at the first post-close vintage whose value equals the previous post-close vintage's within 1 bp. **R0** (today's rule) is the comparator: the first vintage at or after the close. R4 has no fitted parameter, so there is no fit half.

**The walk.** The gate imports `walk`, `bars_of`, `consumed`, `score` and `klass` from `scripts/mc_cl1200_settle_lag.py` (gate 03a26699), unchanged. A bar's CONSUMED value is its value in the chosen vintage. The bar is REVISED if that value differs from the live value by more than 1 bp.

**Held out.** The SCORE set is every newborn bar closing on or after **2026-12-11 00:00Z**, the day after the last bar gate 03a26699 scored. **Fresh split (direction check):** the same score set, divided into odd and even UTC days of the month.

**Admission (chosen a priori, the reason given).** The score set is scored only when the record's last `observed_at` is on or after **2026-12-31 00:00Z**. That date is 28 days after the first kept block (2026-12-03), the "at least 4 weeks" of ask (b). On that date the score set spans 20 days, which is at least 14 trading days for every weekday class. **Before admission, the gate writes the `o4e` block and the C1 plants, gives the verdict WAITING, and scores no real bar.** The run of record is the first run on or after 2026-12-31, read-only on the live store, written to `artifacts/mc_cl1200_o4_two_fetch.json`.

**Deciding inputs:** o4_score_bars

`o4_score_bars` is the smallest, over crypto, fx and US equity, of the score-set bars with at least two post-close sightings. These are the decision times R4 can act on, counted with no outcome read. **Minimum 50, chosen a priori:** at n = 50 the 95% half-width on a revised share near 0.30 is about 0.13. That is the smallest n at which "R4 at most half of R0" (0.15 against 0.30) is separable from sampling noise. Today's count is 317 (crypto).

**Plants** (built inside the gate on copies of the score-set crypto bars, keeping their real sighting times; nothing is written to the store):
* P3, an unstable vendor: every post-close sighting before close + 40 h is perturbed by alternately +50 bp and -50 bp, so no two consecutive sightings agree. The value is final from close + 40 h.
* P2, no rewrites: every post-close sighting carries the final value.
* P1, stale then corrected (a LIMIT, reported, not a criterion): every post-close sighting before close + 40 h carries final x 1.005, and the final value after that. R4 is expected to be blind to P1, because two stale sightings agree. A stale-then-corrected bar is the case CL-1266's flag covers (built, addendum 1674).

**Criteria** (materiality chosen a priori, the reason given):
* **C1, R4 sees (scored at every run, admission or not).** On P3, R4 consumes no bar earlier than close + 40 h, and its revised share is 0. On P2, R4's revised share is 0. Anything else means R4 cannot read the record, which is BLIND.
* **C2, it pays on held-out bars.** For crypto and fx, R4's revised share is at most HALF of R0's on the score set. On the fresh split, R4's share is at most R0's on both the odd half and the even half, for each of crypto and fx. Half is section 4's C2 materiality, for the same reason: a rule that defers consumption must remove most of the provisional consumption, or flagging alone (O3, CL-1266) is the cheaper answer.
* **C3, its cost is bounded.** For crypto and fx, R4's median deferral against R0 is at most 24 h. 24 h is one T1 run day (`data/tester/consumed_bars.jsonl`'s consumed_on cadence is daily). A rule that defers past one run day costs a full step on every bar.

**US equity, other equity and LSE are reported, never decided.** The 2026-12-10 readings showed R4 near R0 for US equity (section 5, finding 4). No claim is made for those classes, and no rule is built for them.

**Verdict.** WAITING before admission. BLIND if C1 fails. GREEN if C1, C2 and C3 all hold. RED otherwise.
* **On GREEN:** O4 is proposed for crypto and fx as the finalisation rule in `bar_completeness`. That proposal comes back to the record with these results. It is a rule in a decision path, so it is not built by this pre-registration.
* **On RED:** O3 stands. That is CL-1266's flag, already built, with no finalisation rule, and the measured cost is reported.

**Deciding inputs:** o4_score_bars

## 7. Step 4 — results, against the pre-registration 06048f78, gate 7d906e6a (2026-12-18): the admission run

Run: `py -3.14 scripts/mc_cl1200_o4_two_fetch.py <live data/cache> --out artifacts/mc_cl1200_o4_two_fetch_admission_20261218.json`, 2026-12-18, read-only on the live store, exit code 3. The record is `artifacts/mc_cl1200_o4_two_fetch_admission_20261218.json`.

**Verdict: WAITING, as pre-registered.** The record ends at 2026-12-18 16:49Z, before the admission date of 2026-12-31, so no real bar was scored. That is the gate's pre-registered state, not a failure.

**The o4e block, written before anything was scored:** `o4_score_bars` = 317 (crypto 317, fx 484, US equity 716), against a minimum of 50. FEASIBLE, `read_before_scoring` true.

**C1, R4 sees: HOLDS.**

| Plant | R4 consumed before close + 40 h | R4 consumed | R4 revised share | R0 revised share | R4 not yet consumable |
|---|---|---|---|---|---|
| P3 (unstable to 40 h) | 0 | 269 | 0.000 | 0.753 | 91 |
| P2 (no rewrites) | ~~n/a~~ 197 | 317 | 0.000 | 0.000 | 43 |
| P1 (stale then corrected; the LIMIT) | 197 | 317 | 0.622 | 0.753 | 43 |

* P3: R4 waits out an unstable vendor and consumes only final values.
* P1 shows R4's known blind spot, as section 6 expected. Two agreeing stale fetches are taken as final, and R4 removes little of R0's error. **CL-1266's flag is what covers this case** (built, addenda 1671 and 1674). The two mechanisms are complements, and neither replaces the other.

**What is owed.** The run of record is the first run on or after **2026-12-31**, with `--out artifacts/mc_cl1200_o4_two_fetch.json`, scored against C2 and C3 for crypto and fx. It is carried as a LEFTOVERS OWED line in this build's addendum. On GREEN, O4 for crypto and fx comes back as a proposal. It is not built by this note.

### 7.1 The ask, as it now stands (for amos-assistant)

**R-CL1200-1: what should T1 and the sweep do about provisional daily closes?**

Options: (a) build O4 now, on the readings that scored it; (b) pre-register O4 on held-out bars and score it once the record has 4 weeks of kept blocks, with CL-1266's flag meanwhile; (c) stop T1 consuming crypto daily bars until (b) reads.

**Recommendation: (b), taken and built PROVISIONAL under Hussain's 2026-12-18 direction.** Built:
* CL-1266's flag (addenda 1671 and 1674);
* this pre-registration (06048f78);
* its gate (7d906e6a), whose admission run reads WAITING with C1 holding.

**Break-test:**
* gate 03a26699's BLIND verdict on O5 (section 5);
* the reused-holdout break, which is why (a) was not taken: the score set begins after every bar 03a26699 scored;
* plant P1, which shows what O4 cannot see and why the flag stays.

Nothing in a decision path changes until the run of record reads.

**Simulation leg:** scripts/mc_cl1200_o4_two_fetch.py

**Agreement:** the code, the vault and the research agree that the trusted prefix consumes provisional daily closes:
* the code, `bar_completeness.py` ~~line 353~~ line 429 (`if last_close <= moment:`, which returns every bar trusted);
* the vault, CL-1200's row;
* the research, CoinGecko's "may be revised for up to 2 days" (S3) and our held-out readings (section 5).

They disagree on the cure, and that is why nothing enters the decision path yet. The literature has no source stating when an EODHD bar is final (step 2). Our 2026-12-10 readings favour O4 for crypto and fx, but they are not held out. US equity rewrites arrive after two agreeing fetches, so no rule here cures them. The run of record on held-out bars, on or after 2026-12-31, decides between O4 and O3.

*Dated correction, 2026-12-21 (session A8, from the approved V1 checker run, addendum 1798):* two cells above are corrected in place. (1) P2's "R4 consumed before close + 40 h" read `n/a`, but the record `artifacts/mc_cl1200_o4_two_fetch_admission_20261218.json` carries `/C1/plants/P2/R4_consumed_before_40h` = 197. The verifier marked it WRONG. C1 reads that column for P3 only, so the verdict (C1 HOLDS) does not move. (2) The code citation drifted: `bar_completeness.py` line 353 is now a comment, and the cited behaviour (the trusted prefix takes every bar once the last close has passed) is at line 429. The verifier marked it STALE.
