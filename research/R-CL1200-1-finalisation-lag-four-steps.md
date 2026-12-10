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
