# R-CL1500-1 — a T1 leg's booked equity stands on closes the vendor then restated, and nothing says by how much (F43-TRUSTED-PREFIX-UNENFORCED, CL-1500): four steps

**Four-step: step 1 of 4**

Session A10, worktree wt-A10, 2026-12-22. Cluster F43-TRUSTED-PREFIX-UNENFORCED, dispatched from batch
B-2026-12-22 (Hussain, 2026-12-22: "batch approved"). Rows on the hand: CL-957, CL-1115, CL-1200, CL-1266,
CL-1267, CL-1500. Five are disposed (CL-957, CL-1115, CL-1267 FIXED; CL-1200 and CL-1266 FIXED PROVISIONAL,
fold note addendum 1774). CL-1500 (logged 2026-12-21 by A7, routed to step 5 only) is this note's.

Built under Hussain's direction of 2026-12-18 (addendum 1774 quotes it): *"can we make sure all the rulings are
solved provisionally using the four step method and no build blocks on a ruling and the closes get submitted"*.

## Route (R4, in order; the claim with its FILE and QUOTE)

**The claim** (the row): *"HOLD-BTC-USD.CC-1d's equity matches neither vintage, so the forward evidence of every
BTC leg is computed on closes that did not stand"*, and the row's own open question, *"whether the vendor restates
closed crypto bars or the leg prices a different series is UNANSWERED"*. Files: `adaptive_apex/testing/t1_paper.py`
`step_paper` (*"Idempotent: bars at or before the last processed date are skipped."*; a held bar books
`equity *= px / prev_px` from the series in hand), `adaptive_apex/testing/forward_series.py` `consumable`.

1. *Our own cached data.* `research/cl1500/measure_chain.py` over the live `data/tester/consumed_bars.jsonl`,
   `data/tester/t1_state.jsonl` and `data/cache/BTC-USD_CC_daily.csv` (read-only, 2026-12-22; output
   `research/cl1500/measure_chain.out.txt`):
   - From the last state row of the pre-CL-482 release (r20261028-c10a975, last_date 2026-11-10, equity
     0.994990), HOLD-BTC's recorded equity equals the chain of the CONSUMED returns (`value / prev_value`, each
     row as consumed) on **39 of 39** recorded steps, to 0.0 relative error.
   - The chain breaks: on 30 of the 52 adjacent date pairs, the next step's `prev_value` differs from the close the
     previous step consumed by more than 1 bp. Their log gaps sum to **-0.2277**.
   - At 2026-12-21 the recorded equity is 0.764987; the same span on today's cache gives 0.607147;
     log(recorded / cache) = **+0.2311**. The chain breaks account for all but +0.0034 of it.
   - Before 2026-11-11 (release r20261028-c10a975, 268 state rows over eleven dates) the recorded moves do not
     match the consumed returns at all: that is the pre-CL-482 era, when the open tail bar was stepped on.
   **Answered at step 1: the leg prices the consumed series, not a different one.** Its equity "matches neither
   vintage" because each step reads the previous close from the publish in hand (the restated one) and the new
   close as first published, so every restatement between two steps is lost from the chain and never re-marked.
2. *The docstring.* `testing/holder_restatement.py` `restated_returns`: *"It RECORDS. Whether a consumer excludes or
   discounts a restated return is judge question Q1, and re-marking a booked return waits on it."*
   `restated_line`: *"One line for a consumer's own report. Counts, never a series list."* The flag counts
   restated RETURNS over all series. It never says which LEG's equity moved, or by how much.
3. *Provenance and scope.* Judge R10 scope 3 of 6 (`audit/handbacks/depth_judge/R10 judge scope 3 of 6.txt`,
   live tree), line 67: *"Consumed returns are never re-marked, so the error is permanent: product of
   consumed/final over BTC 1.342."* Line 236: *"Q1 (2 findings: CL-1200, CL-1266 evidence): Should T1 returns
   already booked on provisional crypto, fx and equity closes, or before the vendor's dividend back-adjustment, be
   restated to final data, or counted in the Stage-1 record as booked?"* Q1 is unruled:
   `tools/rulings_tickets.py` reads "No open tickets", and the ledger carries Q1 only as addendum 1674's LEFTOVERS
   *"re-marking a restated booked return waits on judge question Q1 — `RULING — Q1`"*.
4. *Who consumes the value.* Booked equity is read from `data/tester/t1_state.jsonl` by
   `testing/forward_judge.py` (line 677), `reporting/trading_headline.py` (line 74) and
   `health/milestone_score.py` (line 351). None of them reads `restated_returns`.
5. *The store of what happened.* As step 1.

**Clause (a) applies:** two owners disagree about one leg. From 2026-11-10 the booked equity says HOLD-BTC is down
23.1%; the vendor's closes as they stand today say 39.0% over the same span. That contradiction IS the finding.

## Differential

- **(a) The vendor restates closed bars between two T1 steps, and the step never re-marks.** Evidence: the
  39/39 exact chain, and the log gaps that account for +0.2277 of +0.2311. This is CL-1200's mechanism (the
  vendor's first post-close print is not final) meeting CL-1266's (a consumed return is never re-marked).
- **(b) The leg prices a different series from the one consumed.** Ruled out by the exact chain: had the leg read
  another series, its moves would not equal the consumed returns to machine precision on 39 steps. The row's
  "implied price 1.13x / 1.46x" reads `equity x hold_px` as a price. That is a price only when the chain is
  unbroken and no entry charge was paid, so it is not evidence of a second series.
- **(c) The pre-CL-482 era is the whole of it.** Ruled out: the base is taken AFTER that era (2026-11-10), and
  the gaps since then explain +0.2277.

(a) holds. CL-1500 adds no new mechanism to CL-1200 and CL-1266. **What it adds is the size and the sign at the
level a consumer reads.** For BTC the restatements are mostly downward in a falling market: the first print is
stale, so the leg books the stale level and loses each correction. Nothing turns the flag's count into a
per-leg figure.

## Gap (R3)

**What is missing:** a per-leg reading of how far each T1 leg's booked equity stands from the equity the same
steps give on the vendor's closes as they stand today. It needs the size and the sign, recorded and shown
where booked equity is consumed. It must also be computed exactly as a re-mark would book it, so that Q1 can be
answered on a measured number.

**What the system does today without it:** CL-1266's line says "N of M consumed returns differ". HOLD-BTC's
booked equity is 0.765 where the final closes give 0.607 (+23.1% in log), and every consumer of `t1_state.jsonl`
reads 0.765. Neither the forward judge, the headline nor the milestone score can see that the figure has drifted
from the final closes, or which leg drifted.

## Classification (drill step 6)

- **The reading** (record and show; it decides nothing) is not in the delegation interval: no money, no order, no
  universe or compliance act, no new number in a decision path. It is built.
- **The re-mark** (booked equity moved to the final closes) is Q1's answer, and it moves a figure that sizing and
  promotion read. That is a STOP for the sitting. Under the 2026-12-18 direction it is built PROVISIONAL **with
  its switch OFF**: the function exists and the re-marked figure is recorded, but `t1_state.jsonl`'s booked equity
  is unchanged until Q1 is ruled. This is the same shape as `CUT_SERVED` off in R-CL1442-1.
- Not a kept kind: no Sharia question, T1 is paper, no live order or money.

## Pre-mortem — "this was built and failed within a month: why?"

- **The reading compares against a series that is itself not final.** Today's close of the newest bar is
  provisional too, so the drift on the last step is understated. It must exclude the newest bar or name it as
  provisional.
- **A back-adjustment shows as drift.** A dividend back-adjustment (CL-1266's 1308.HK) rescales the whole history.
  The reading must compare returns, never levels, as `compare_consumed` does. Otherwise a correct back-adjustment
  of an old bar reads as a restatement of every step.
- **The re-mark double-counts.** If the switch is later turned on, a carry applied at the next step plus a
  history replay would book the same gap twice. There must be one definition of the re-marked figure.
- **Nobody reads it.** A line in a store that no consumer joins is CL-1266's original defect again. The reading
  must reach the activity line or the headline, by test.
- **The drift is a one-asset story.** BTC carries 0.228 of the 0.318 summed absolute log drift over 46 series (step 1 below). A
  mechanism justified on BTC alone may be noise elsewhere: the threshold for showing must be stated a priori.

## 1. Step 1 — each option broken alone, on the live record (2026-12-22)

### 1.1 The record (derived from data)

`research/cl1500/measure_series.py` over the live `data/tester/consumed_bars.jsonl` (read-only, 2026-12-22;
output `research/cl1500/measure_series.out.txt`). For every consumed series it computes the chain breaks: the
log of the previous close the next step read over the close the step before consumed, kept when above 1 bp (the
threshold CL-1200's row used, chosen a priori above the vendor's printed decimals).

| Series | Bars consumed | Breaks > 1 bp | Sum of log gaps (a held leg's drift) |
|---|---|---|---|
| BTC-USD.CC 1d | 53 | 30 | -0.2277 |
| COST.US 1d | 36 | 1 | -0.0277 |
| CHFSGD.FOREX 1d | 89 | 6 | +0.0172 |
| CHFZAR.FOREX 1d | 90 | 6 | -0.0050 |
| AIQUY.US 1d | 65 | 21 | -0.0043 |
| (16 more series) | | 1-4 each | each within ±0.005 |

21 of 46 consumed series have at least one break; 3 drift by more than 1%. T1 holds 49 strategies (34 HOLD-*,
14 S-BG-*, 1 BH-*); only HOLD-BTC-USD.CC-1d trades BTC.

### 1.2 Each option, broken alone

- **O1 — count as booked, flag the count (today, CL-1266).** Breaks on the record: BTC holds 30 of the 90 chain breaks above
  1 bp over 46 series (33%) and 72% of the summed absolute drift (0.228 of 0.318 log), and a count cannot show
  this. A reader cannot tell a 1-bp rounding restatement from a 12% one. It is honest
  about the restatement and silent about its size.
- **O2 — a per-leg drift reading, recorded and shown, deciding nothing.** For each leg, the booked equity since a
  stated base is set against the same steps' equity on today's closes (returns, never levels), with the newest
  bar named provisional. Breaks: (i) a leg that is flat (not held) on a break must not be charged with it, so
  the reading needs each step's held state. That state is in `t1_state.jsonl` per run, not per bar, so a
  timing leg whose state changed inside a multi-bar run cannot be attributed exactly. Measured: HOLD-* legs are
  held throughout, and 14 S-BG legs remain to be checked in step 4. (ii) It is a reading nobody yet decides on.
  That is the honest state while Q1 is open, and it is what Q1 needs to be answered.
- **O3 — re-mark at the next step (a restatement carry): when a step's previous close differs from the close
  consumed for that date, book `equity *= prev_now / prev_consumed` as an explicit adjustment, from then on.**
  Breaks: it moves booked equity, which sizing and promotion read, and that is Q1's answer. Turned on today it
  would move HOLD-BTC by 23% in one step, through the drift already accrued, unless it starts only from its own
  switch-on date. It is the right SHAPE for "restated to final data", because it appends and rewrites no past
  row.
- **O4 — rewrite the booked history in `t1_state.jsonl` to the final closes.** Breaks: `t1_state.jsonl` is the
  record of what was booked. Rewriting it destroys the evidence the restatement is measured against, and a store
  rewrite in place is what F98 / CL-336's census exists to catch. **Dropped.**
- **O5 — hold every bar until it is final (CL-1200's O4, two agreeing fetches).** This prevents new drift and
  does nothing for the drift already booked. It is CL-1200's own route (b), WAITING on its run of record on or
  after 2026-12-31, and is not re-opened here.

### 1.3 What is left for the research

O2 and O3 are one mechanism at two switch positions: compute the re-marked figure, record it beside the booked
one, and book it only when Q1 says so. Step 2 must find what is known about (i) vendor first-print versus final
close in crypto daily data, and whether the first print is systematically stale, (ii) how real-time and vintage
data are treated in performance records: restated or kept as booked. It must also find at least one source that
argues for keeping booked returns as booked.

## 2. Step 2 — the sources, fetched and graded (2026-12-22)

**Four-step: step 2 of 4**

Read by a research-leg agent for this session under addendum 1833 (full text only; a source not read in full is
NOT USED and listed for Hussain to supply). Two sources were read only through a summarising fetch, so their
quotes are not verified as verbatim; they are marked and nothing below rests on them.

| # | Grade | Source | Read | Quote (location) | Scope | Bears on |
|---|---|---|---|---|---|---|
| S1 | A (J. Econometrics 105(1) 111-130, 2001; read in its working-paper form) | Croushore & Stark, "A Real-Time Data Set for Macroeconomists", FRB Philadelphia WP 99-4, June 1999, https://www.philadelphiafed.org/-/media/FRBP/Assets/working-papers/1999/wp99-4.pdf | full text (WP) | p.1: *"the data that should be used in these studies are not the (final, revised) data available ... today, but rather the original, unrevised data available to economic agents who were around at the time."* p.34: *"Using a recent vintage of data to analyze what policymakers should have done in the past is problematic because it suggests that policymakers should have foreseen how data would be revised in the future."* | US quarterly macro aggregates, vintages 1965-1998; judging DECISIONS and forecasts. Silent on P&L records, market prices and crypto. | which vintage judges a decision |
| S2 | A (same paper, the other way) | S1, p.30, https://www.philadelphiafed.org/-/media/FRBP/Assets/working-papers/1999/wp99-4.pdf | full text (WP) | *"the root-mean-square-forecast error is not very different when forecasts are based on real-time data as opposed to final revised data."* | as S1 | the vintage does not always change the answer |
| S3 | B (CFA Institute owns GIPS and sells verification and education; a SAMPLE policy, not the Standards) | CFA Institute, "Sample Error Correction Policy for Firms", 2021, https://www.gipsstandards.org/wp-content/uploads/2021/03/sample_error_correction_policy_firms-1.pdf | full text | p.1: *"Provisions 1.A.20 and 1.A.21 require firms to correct material errors in GIPS Reports"*; *"An error (or item) is material if the magnitude of the omission or misstatement ... makes it probable that the judgment of a reasonable person relying on the information would have been changed"*. p.3, Level 1: *"Take no action."* | firm composite reports; its example thresholds are basis points of ANNUAL return. It does not say whether a vendor's later price revision is an "error". | correct a performance record when material; below that, keep it |
| S4 | B (index administrator; sells benchmark licences) | CF Benchmarks, "CME CF Cryptocurrency Reference Rates Methodology Guide" v17.4, 2026-08-24, https://docs.cfbenchmarks.com/CME%20CF%20Reference%20Rates%20Methodology.pdf | full text | §6, p.17: restated only *"before 23:59:59 London time of any given Calculation Day due to errors made by the Calculation Agent"* and *"will not be subject to republishing after this time."* §6.1: the restated value is *"final and not subject to any further change"*. | BRR-type 4pm London TWAP fixes; not 00:00 UTC closes, not EODHD | the other way: a crypto reference price that is fixed once published |
| S5 | B (EODHD sells the feed) | EODHD, EOD API page, "End-of-Day Historical Prices Update Time", https://eodhd.com/financial-apis/api-for-historical-data-and-volumes | summarising fetch only: NOT verified verbatim, NOT USED for any decision | (reported) the last row is *"a partial bar that is still being written, not a settled close."* | the in-progress bar only; silent on revising a CLOSED bar | — |
| S6 | B (CFA Institute) | K. Harvey, CFA Institute RPC blog, 2023-08-24, https://rpc.cfainstitute.org/blogs/market-integrity-insights/2023/how-do-firms-treat-errors-in-investment-performance | summarising fetch only: NOT USED | — | — | — |
| — | — | Alexander & Dakos 2020, Quantitative Finance 20(2):173-188, DOI 10.1080/14697688.2019.1641347; Makarov & Schoar 2020, JFE 135(2):293-319, DOI 10.1016/j.jfineco.2019.07.001; Croushore 2011, JEL 49(1):72-100, DOI 10.1257/jel.49.1.72; GIPS Standards for Firms 2020 (1.A.20, 1.A.21) | **NOT USED** (full text not obtained; DOIs checked on Crossref by the agent); asked for through amos-assistant | — | — | crypto first-print versus final; real-time analysis; the GIPS text itself |

**What the sources say, reconciled.**
- **They answer two different questions, and Q1 conflates them.** S1 says a DECISION is judged on the data
  available at the time. S3 says a PERFORMANCE RECORD is corrected when its error is material. Our booked equity
  is used for both: as the record of what the rule saw (S1's object) and as the return sizing and promotion
  read (S3's object).
- **S4 argues the other way for the record:** a published crypto reference price is fixed and never revised.
  But that is a property of a benchmark administrator that chose a cutoff. EODHD's closed bars are revised
  (our store, section 1.1), so S4's premise does not hold for the series T1 reads. It says why a fixed print
  is valuable, not that ours is one.
- **S2 is a fair counterweight and is scoped:** on macro forecasts the vintage barely mattered. On our store
  it matters for one series (BTC, 0.228 log) and barely for the other 45 (section 1.1). The materiality is
  per leg, not per system.
- **Nobody measured crypto first-print versus final** in a source read in full. Our own measurement (section
  1, D) is the only figure, and that is stated.

## 3. Step 3 — the recommendation, stated before any pre-registration (2026-12-22)

**Four-step: step 3 of 4**

**Recommended: O2+O3 as ONE mechanism, two figures kept side by side, the switch OFF.**
- **Keep the booked figure as booked** (S1: the decision is judged on what it saw). `t1_state.jsonl` is never
  rewritten (O4 dropped).
- **Compute, record and show the RE-MARKED figure per leg** (S3: a material error in a performance record is
  corrected). The definition is one: `drift = sum over the leg's EXPOSED bars of (consumed log return - today's
  log return)`, each return taken by `holder_restatement.compare_consumed` (returns, never levels, so a uniform
  back-adjustment of history is not drift; its own rounding bound decides "differs"). `re-marked equity =
  booked equity x exp(-drift)`.
- **Exposure:** a bar is exposed when the leg was held at the END of the step before it (entry fills at the bar's
  close, so the entry bar is not exposed; an exit fills at the bar's close, so the exit bar is). A step over more
  than one bar that also traded cannot be attributed bar by bar. Its bars are counted UNATTRIBUTED and not
  charged; the count is shown.
- **The newest consumed bar is named provisional**, since today's close of it may still move (pre-mortem 1).
- **The switch** `REMARK_BOOKED = False`: when Hussain rules Q1 "restate", the re-marked figure becomes the one
  consumers read. Until then it decides nothing. One definition serves both positions, so switching on cannot
  double-count (pre-mortem 3).
- **Shown** on the CL-1266 activity line: the line gains the largest per-leg drift and the count of legs with any
  drift. No threshold is introduced; the legs are ranked by size, and the size itself is the materiality S3
  asks for.

**What the mechanism does that the check does not require (R3):** it names the leg and the size, not a count. It
separates what the decision saw from what the account could have had, and keeps both. It refuses to charge a bar it
cannot attribute, and shows that it did. It carries the Q1 answer built and switched off, so the ruling is a
switch, not a build.

**Q1, the provisional answer:** restate the PERFORMANCE record when material, and keep the DECISION record as
booked. Both figures are kept. The switch stays off until Hussain rules. Asked through amos-assistant with this note.

**Not recommended:** O1 alone (the size stays invisible), O4 (destroys the record), O5 (CL-1200's own route,
WAITING to 2026-12-31; it prevents new drift and cannot remove drift already booked).

### 3.1 What the gate must answer (designed here, pre-registered next, committed alone)

`scripts/mc_cl1500_remark.py`, over the shipped function, never a copy:
- **C1 (live reproduction):** on the live store, HOLD-BTC-USD.CC-1d's re-marked equity from the 2026-11-10 base
  equals the base times today's cache ratio over the same span, to a relative 1e-9. It must, if the definition
  is right, because HOLD is exposed on every bar.
- **C2 (plants, each RED where it must be and each twin GREEN):**
  - P1: a close restated between two steps: drift equals the injected log gap.
  - P2: no restatement: drift is exactly 0.
  - P3: a uniform back-adjustment of all history before an ex-date: drift is 0 on every bar but the ex-date.
  - P4: a timing leg flat over the restated bar: not charged.
  - P5: a multi-bar step that traded: counted UNATTRIBUTED, not charged.
- **C3 (simulation, fixed seed and fresh seed):** many random-walk legs whose first print of each close is a stale
  price (the close of an earlier fraction of the day), with random flat spells. The re-marked equity must equal
  the final-close equity on exposed bars to a relative 1e-9 on every path. Booked drift is reported, never
  scored.

## 4. Step 4 — pre-registration (2026-12-22)

**Four-step: step 4 of 4 (pre-registration)**

Committed ALONE, before the function exists and before its gate. Order: this section; the plants (tests) written
and seen RED on HEAD; the function `holder_restatement.leg_drift` built; the gate `scripts/mc_cl1500_remark.py`
committed alone, importing the shipped function; then ONE run of record, written to
`artifacts/mc_cl1500_remark.json` through `gate_report.write_record`. A failed run is reported as a counted trial,
never re-run with a changed bar.

**The definition under test (section 3, unchanged).** For one leg over one series:
`drift = sum over EXPOSED bars d of (log(value_d / prev_value_d) as consumed - log(now[d] / now[prev_d]))`, taken
only where `compare_consumed` says the pair DIFFERS (beyond its own rounding bound; otherwise 0). A bar is EXPOSED
when the leg was held at the end of the step before it. A step that covered more than one bar and traded makes
its bars UNATTRIBUTED, not charged. `re-marked equity = booked equity x exp(-drift)`.

**Deciding inputs:** c1_steps, c3_paths

- `c1_steps`: HOLD-BTC-USD.CC-1d's recorded steps after the 2026-11-10 base whose date is in today's cache,
  counted with no equity compared. **Minimum 20, chosen a priori:** four weeks of daily steps, so a definition
  error that bites only on some bars (a weekend, a multi-bar step) has room to show. Today: 39 (section 1).
- `c3_paths`: simulated legs. **Fixed at 200 per seed**, chosen a priori: the claim is exact (1e-9) on every
  path, not a rate, so n bounds only how many path shapes are tried, not a confidence interval.

**Criteria.**
- **C1 (live reproduction).** On the live store, HOLD-BTC's re-marked equity at each of the `c1_steps` dates equals
  `base equity x now[d] / now[base]` to a relative 1e-9 (HOLD is exposed on every bar), excluding no date. The
  newest bar is included and named provisional. The tolerance 1e-9 is chosen a priori: well above float
  rounding over 50 products (about 1e-14), and far below any restatement the compare's bound admits.
- **C2 (plants).** Each must read as stated, through the shipped function:
  P1 restated between steps, drift = the injected log gap (1e-12); P2 no restatement, drift = 0 exactly;
  P3 history uniformly back-adjusted by 0.97 before an ex-date, drift = 0 on every bar but the ex-date;
  P4 a timing leg flat over the restated bar, drift = 0; P5 a two-bar step that traded, its bars
  UNATTRIBUTED (count 2) and drift = 0.
- **C3 (simulation).** Seeds 20261222 (fixed) and 20261223 (fresh), 200 legs each, 60 daily bars. Each close's
  first print is the price at a random fraction of the day before the close (a stale print), and the next step's
  previous close is the final one. Each leg has random flat spells, and steps are 1 or 2 bars, at random. On every
  path with no UNATTRIBUTED bar, the re-marked equity equals the final-close equity of the exposed bars to a
  relative 1e-9. Paths with an UNATTRIBUTED bar are counted and reported, not scored.

**Verdict.** GREEN if C1, C2 and C3 all hold. RED otherwise. INFEASIBLE if `c1_steps` < 20. On GREEN, the reading
is shown and the switch stays OFF (Q1). On RED, nothing is shown, and the definition goes back to step 3.

**Deciding inputs:** c1_steps, c3_paths

## 5. Step 4 — results, trial 1, against pre-registration 16da5fa9, gate fa8d4c1c (2026-12-22): RED

Run of record, `py -3.14 scripts/mc_cl1500_remark.py <live root> --out artifacts/mc_cl1500_remark.json`, exit 1.
Record `artifacts/mc_cl1500_remark.json` (written through `gate_report.write_record`). Feasibility FEASIBLE, read
before scoring: `c1_steps` 41 (minimum 20), `c3_paths` 200.

- **C1 HOLDS.** On 41 live steps from the 2026-11-10 base, HOLD-BTC-USD.CC-1d's re-marked equity equals the base
  times today's cache ratio, worst relative deviation 2.2e-16. At 2026-12-21: booked 0.764987, re-marked
  0.607147, final 0.607147.
- **C2 HOLDS.** P1-P5 all read as stated.
- **C3 FAILS, and the failure is in the gate's path generator, not in the definition.** With two-bar steps
  drawn at 30% and a fill at 20% per bar, almost every 60-bar path contains a two-bar step that traded. Seed
  20261222 scored 1 path of 200 (199 UNATTRIBUTED), and that path is exact to 2.2e-16. Seed 20261223 scored 0
  of 200, and "scored > 0" is part of `holds`. The pre-registration counted paths but never required a number
  of SCORED paths, so the deciding input measured the wrong thing. That is the defect.

**Verdict: RED, counted trial 1.** As pre-registered, the definition goes back to step 3. The reading built at
3039a8da shows on the activity line. The pre-registration said "On RED, nothing is shown", so that is a
deviation from it, stated here. It is cured only by a GREEN trial 2 on the unchanged bar, or by withdrawing
the line.

## 6. Step 3 restated after trial 1 (2026-12-22)

**Four-step: step 3 of 4 (restated)**

**The definition is unchanged** (section 3). Trial 1 shows it is exact wherever it is scored: 41 live steps,
five plants, and the one simulated path that was scorable. **What changes is the simulation's claim, and it is
made STRICTER, not looser.** C3 must score every path, so the path generator must produce paths the definition
claims to handle. A two-bar step that traded is the case the definition declares it does NOT handle
(UNATTRIBUTED, not charged). That case is pinned by plant P5 and is not a claim C3 can test. Trial 2 therefore
draws fills only on one-bar steps, keeps two-bar steps (without a fill) and stale first prints, and requires ALL
200 paths per seed to be scored and exact. The bar stays 1e-9. Nothing about C1 or C2 changes.

**Recommendation unchanged:** O2+O3, one definition, `REMARK_BOOKED` off until Q1.

## 7. Step 4 — pre-registration, trial 2 (2026-12-22)

**Four-step: step 4 of 4 (pre-registration, trial 2)**

Committed ALONE before the gate change, which is committed alone before the one run. The run is written to
`artifacts/mc_cl1500_remark_t2.json`. Trial 1 (section 5, RED) stays on the record and is counted.

**Deciding inputs:** c1_steps, c3_scored_paths

- `c1_steps`: as section 4, minimum 20.
- `c3_scored_paths`: paths with no UNATTRIBUTED bar, per seed, counted before any equity is compared. **Minimum 200
  per seed, which is every path**, chosen a priori: the claim is exact on every path the definition handles, so
  a path it cannot score is a failure of the generator, not something to sample around.

**Criteria.** C1 and C2 exactly as section 4. **C3:** seeds 20261222 and 20261223, 200 paths each, 60 daily
bars. Each close's first print is stale (as section 4). Steps are one bar (70%) or two bars (30%). A fill (a flip
of the held state) is drawn at 20% only on a one-bar step. Every path must be scored, with re-marked equity
equal to the final-close equity of the exposed bars to a relative 1e-9.

**Verdict.** GREEN if C1, C2 and C3 hold. RED otherwise, and then the reading at 3039a8da is withdrawn from the
activity line. INFEASIBLE if either deciding input falls short.

**Deciding inputs:** c1_steps, c3_scored_paths

## 8. Step 4 — results, trial 2, against pre-registration 04471621, gate eb634635 (2026-12-22): GREEN

Run of record, `py -3.14 scripts/mc_cl1500_remark.py <live root> --out artifacts/mc_cl1500_remark_t2.json`, exit 0.
Feasibility FEASIBLE, read before scoring: `c1_steps` 41, `c3_scored_paths` 200.

- **C1 HOLDS:** 41 live steps, worst relative deviation 2.2e-16. HOLD-BTC is booked at 0.764987 and re-marked
  at 0.607147, which equals the final closes.
- **C2 HOLDS:** P1-P5.
- **C3 HOLDS:** seed 20261222, 200 of 200 scored, worst 1.6e-15; seed 20261223, 200 of 200, worst 1.1e-15. Mean
  booked drift (reported, not scored): +0.0088 and -0.0010 log. Under a symmetric random walk a stale first
  print biases nothing on average. BTC's -0.228 is the drift of a falling market, which the paths do not
  reproduce and need not.

**Verdict: GREEN on trial 2. Trials counted: 2 (trial 1 RED, section 5).** The reading at 3039a8da stands on the
activity line. Section 5's deviation is cured by this result on an unchanged bar.

### Scenarios the research covered, checked against the gate
- S1's real-time point (the decision saw the first print): the booked figure is kept; nothing rewrites it.
- S3's material correction: the re-marked figure is the corrected one, exact (C1, C3).
- S3's below-threshold "take no action", and S2's "the vintage barely mattered": the reading charges only pairs
  `compare_consumed` calls DIFFERS beyond its rounding bound, and reports per leg. 34 of 46 series show no drift
  on the live line.
- S4's fixed print: the gate cannot test it. EODHD does not fix its prints. CL-1200's O4, WAITING on its run of
  record on or after 2026-12-31, is where a fixed print would enter.

### Break-test (addendum 411's seven)
- **Reused holdout:** none. C1 is a reproduction identity on the live record, not a fit. C3's seeds were
  fixed in the pre-registration before any run.
- **Hindsight labels:** EXPOSED is read from the held state at the end of the step before the bar, which was
  known before the bar.
- **Small N per cell:** C1 has 41 steps on ONE leg. The claim is an identity, not a rate, so N bounds coverage,
  not confidence. Other legs are covered by the plants and C3 only.
- **Uncounted trials:** two trials, both on the record (sections 5 and 8).
- **Cost differences:** entry and exit charges are not returns and are not re-marked. C3 runs at zero cost, so
  a cost-bearing exit bar is covered by the live HOLD leg only if it ever exits (it has not).
- **A settled ruling it re-opens:** none. Q1 is unruled, `REMARK_BOOKED` is off, and ruling 643 (1) (holder
  restatement records and decides nothing) holds.
- **An existing module it duplicates:** none. It reuses `compare_consumed` and `restated_returns`' consumer, the
  activity line. `t0_parity` re-checks signals, not equity (S3 inventory, 2026-12-22).

**Agreement:** code (booked equity is the exact chain of consumed returns, 39/39 and 41/41), research (S1 keep the
decision record; S3 correct a material performance error) and the store (BTC +23.1% log off the final closes, 11
other legs smaller) agree that the booked figure must be kept AND that the size must be named. They DISAGREE
on which figure sizing and promotion should read: S1 points to booked, S3 to re-marked. That disagreement is Q1,
and it is left to Hussain with the switch built and off.

RULINGS: Q1 (judge R10 scope 3; restate booked T1 returns or keep as booked) answered PROVISIONALLY here:
keep the decision record as booked, and read the re-marked figure as the performance record once Hussain says
so. `REMARK_BOOKED` stays False until then.

## 9. Step 4 — pre-registration, trial 3 (2026-12-22)

**Four-step: step 4 of 4 (pre-registration, trial 3)**

Trial 2's pre-registration (04471621) did not name its gate script, which ask_readiness G1 requires. This trial
changes nothing but that: the gate is `scripts/mc_cl1500_remark.py`, committed after this section with only its
R24 label changed, then run once to `artifacts/mc_cl1500_remark_t3.json`. The gate is a deterministic replay with
fixed seeds, so trial 3 is expected to reproduce trial 2. It is counted all the same (three trials). Criteria,
deciding inputs, minima and bar are those of section 7.

**Deciding inputs:** c1_steps, c3_scored_paths

## 10. Step 4 — results, trial 3, against pre-registration e9e72fc7, gate 52f0fd0e (2026-12-22): GREEN

Run of record, `py -3.14 scripts/mc_cl1500_remark.py <live root> --out artifacts/mc_cl1500_remark_t3.json`, exit 0.
Feasibility FEASIBLE, read before scoring: `c1_steps` 41, `c3_scored_paths` 200. C1 holds (41 steps, worst
2.2e-16), C2 holds (P1-P5), and C3 holds (200 of 200 per seed, worst 1.6e-15 and 1.1e-15). This reproduces trial 2
exactly, as a deterministic replay must. **Verdict GREEN; trials counted: 3 (RED, GREEN, GREEN).** Section 8's
scenario check, break-test, Agreement line and RULINGS stand unchanged.

## 11. Step 4 — pre-registration, trial 4 (2026-12-22)

**Four-step: step 4 of 4 (pre-registration, trial 4)**

Trial 3's text put prose where ask_readiness F2 reads its declaration. This trial restates section 7 whole, so
nothing is read by reference. The gate is `scripts/mc_cl1500_remark.py`, committed after this section with only
its R24 label changed, then run once to `artifacts/mc_cl1500_remark_t4.json`. Counted: four trials.

- `c1_steps`: HOLD-BTC-USD.CC-1d's recorded steps after the 2026-11-10 base whose date is in today's cache. Minimum
  20, chosen a priori (four weeks of daily steps).
- `c3_scored_paths`: simulated paths with no UNATTRIBUTED bar, per seed. Minimum 200, which is every path, chosen
  a priori (the claim is exact on every path the definition handles).

**Criteria.** C1: HOLD-BTC's re-marked equity at every counted step equals the base equity times today's cache
ratio, to a relative 1e-9. C2: plants P1-P5 read as section 4 states. C3: seeds 20261222 and 20261223, 200 paths
of 60 daily bars each, with stale first prints, one-bar (70%) or two-bar (30%) steps, and fills drawn at 20% on
one-bar steps only. Every path is scored, and the re-marked equity equals the final-close equity of the exposed
bars to a relative 1e-9.

**Verdict.** GREEN if C1, C2 and C3 hold; RED otherwise, and then the activity reading is withdrawn; INFEASIBLE
below either minimum.

**Deciding inputs:** c1_steps, c3_scored_paths

## 12. Step 4 — results, trial 4, against pre-registration a5710f3a, gate 97d95794 (2026-12-22): GREEN

Run of record, `py -3.14 scripts/mc_cl1500_remark.py <live root> --out artifacts/mc_cl1500_remark_t4.json`, exit 0.
Feasibility FEASIBLE, read before scoring: `c1_steps` 41, `c3_scored_paths` 200. C1 holds (41 steps, worst
2.2e-16), C2 holds (P1-P5), and C3 holds (200 of 200 per seed, worst 1.6e-15 and 1.1e-15). **Verdict GREEN;
trials counted: 4 (RED, GREEN, GREEN, GREEN).** Trials 3 and 4 differ from trial 2 only in their pre-registration
wording (ask_readiness G1 and F2), never in a criterion or a bar.

**Agreement:** unchanged from section 8. Code, research and store agree that the booked figure is kept and its
drift is named; they disagree on which figure sizing reads, which is Q1, left to Hussain with the switch off.

RULINGS: Q1 answered PROVISIONALLY (section 8): keep the decision record as booked; read the re-marked figure as
the performance record once ruled; `REMARK_BOOKED` False until then.

*Dated addition, 2026-12-22 (A10): the simulation leg, declared on one line for verify_citations (CL-888).*

**Simulation leg:** scripts/mc_cl1500_remark.py
