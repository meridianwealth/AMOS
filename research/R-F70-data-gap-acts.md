# R-F70 — the data acts behind the two data-gap open items (CL-212, CL-213)

*Cluster `F70-DATA-GAP-OPEN-ITEMS`, 2026-10-13, session prod-29. The items
were logged by F03 (addendum 690) as "DATA acts, not code fixes". This note is
the evidence for what was done, what was built so the acts are honest, and
what each act could and could not reach.*

## 0. What the two rows said, and what station 1 found

| row | said | found on our own stores and the vendor |
|---|---|---|
| CL-212 MORE_HISTORY | route 2 "source deeper history (development only, holdout fixed by date)" OWED for every gap | **4,654 parked cells** (2,134 crypto intraday, 1,216 FX intraday, 548 US intraday, 442 crypto daily) and **766 judged SHORT, 9 tier 1, every tier-1 cell DAILY**. Daily history was cut at `market_data.DEFAULT_START` = 1990, whose comment ("earlier than anything the estate trades has existed") is false: the vendor serves CTAS from 1983-08-19, FUJIY from 1980-03-17, SKFRY from 1985-10-25, COHR from 1987-10-02. Intraday 5m/1h start October 2020 at the vendor for every market (its own documentation), and 108 of 137 parked US and 36 of 38 FX intraday series begin exactly there. |
| CL-213 CLEAN_SERIES | route 5 "repair by a dated record, or refetch"; "no split or corporate-action record is cached" | **No split record was in any store**, so no equity split could be repaired — and the vendor's intraday bars are UNADJUSTED: of 107 vendor split records inside the cached US 1h spans, **98 sat in the series as raw one-bar jumps and 97 passed the e^3 seam line** (a real split is log 0.69 to 2.30), on **87 of 431 US intraday series**. Station 1 could not see them, so the loop hunted on them. |

The row's own remedy was break-tested before anything was built (handover
question 1): "source deeper history" for daily is takeable for some
instruments and impossible for most (§3); for intraday, a 1m route exists for
US and FX but is a different feed for FX (§4).

## 1. Sources, graded

| Grade | Source | What it says, quoted or measured | Used for |
|---|---|---|---|
| A | Linnainmaa & Roberts (2018), *The History of the Cross-Section of Stock Returns*, RFS 31(7). Read in the NBER w22894 text. | *"When examined out-of-sample by moving either backward or forward in time, anomalies' average returns decrease"*; *"pre-sample data existing before the discovery of the anomaly"* as one of three eras; and, AGAINST over-reading a pre-sample failure: under unmodelled risk *"we would have expected them to be similar across periods, absent structural breaks in the risks that matter to investors"*. | The pre-sample block as an honest re-judgement (data that selected nothing) — CL-41 (i)'s ruled route — and the stated limit that a pre-sample FAIL may be a break, not only overfitting. |
| A | Pesaran & Timmermann (2007), *Selection of estimation window in the presence of breaks*, J. Econometrics 137:134-161 (abstract read; body CITED AND NOT QUOTED). | Pre-break data trade bias against variance; with breaks of unknown time and size *"exploiting the bias-variance trade-off [is] difficult"*. | THE SOURCE ARGUING THE OTHER WAY: older data is not simply "more data". It shaped the design — the block is kept APART from the series the loop fits, never spliced in, so no estimate silently mixes regimes and no holdout boundary moves. |
| A | Bailey, Borwein, López de Prado & Zhu (2014), MinBTL (already quoted in `required_depth.py` by F03). | Required depth grows with the log of the trials. | Why every re-judgement look is COUNTED (registered in the live pool before the block is read). |
| A | Brownlees & Gallo (2006), *Financial econometric analysis at ultra-high frequency: data handling concerns*, CSDA 51 (abstract read; body CITED AND NOT QUOTED). | Constructing a time series from raw intraday data, and the consequences of the handling, *"are not fully understood"*. | Shaped, not decided: intraday bars must be handled (adjusted, aggregated) deliberately, and a handling rule is tested on planted and real data before use. |
| B | EODHD, *Intraday historical data API* documentation (the vendor's own page; it sells the data). | *"1-minute data available since 2004"* (US); *"5-minute and 1-hour intervals available from October 2020"*; FX/crypto 1m *"since 2009"*. Measured: AAPL 1m served for 2008; EURUSD and CHFSGD 1m from about 2012, not 2009. | Where deeper intraday history could come from (§4). |

**C sources: none leaned on.**

## 2. CL-213 — the split adjustment, and the measurement sub-ruling (ii) owed

The ruled CL-40 record match (+-3 bars, 25% of the ratio as an absolute log
residual of 0.223) was *"adopted provisionally, measured once split records are
cached"* (Hussain, "yes for both", 2026-10-09). The records are now cached
(826 symbols, 0 fetch errors), so it was measured.

**Measured on 104 real vendor records whose series state is read from the data
(raw jump present, or none):**

| rule | raw splits applied | already-adjusted series corrupted |
|---|---|---|
| the ruled match alone | 104 / 104 | **26 / 104 (25%)** — 24 of them ratios under 1.25, inside the 0.223 tolerance of NO jump |
| F70's rule (`series/split_adjust.py`) | **98 / 104** (93 by the witness) | **0 / 104** |

The six left raw are refused for a stated reason (a split too recent for the
witness; two non-US daily records the noise rule cannot separate; three small
ratios under the noise floor) and stay as the vendor served them.

**SEVEN designs, all counted** (pre-registration kept in the session
scratchpad and transcribed here): (1) ruled match + nearer-than-zero + 4 sd;
(2) + a residual line, session-aware noise, K 6 -> 8 by the pre-registered
fallback after K 6 failed its unseen seed; (3) + the WITNESS — the vendor's
own split-adjusted daily series, against which a raw intraday series' ratio
falls by the split factor and an adjusted one stays flat (the same
triangulation CL-40's ruled step 3 uses for FX); (4) a witness-path residual
guard, REFUTED on real data (it lost 18 real splits) and reverted; (5)
dominance on the witness path; (6) `.US` daily never adjusted (its field IS the
adjusted close), placement >= 3 sd, a noise-path floor of log 1.5 — **failed
two confirmations as pre-registered** (recorded, not re-run: 20261101..05 on
two refusal reasons the invariants did not list, then 20261204 on a real
wrong-bar application); (7) placement 8 sd (= NOISE_K, a priori; the weakest
real witness application stood 11.9 sd, so it costs nothing real). **Design 7
passed ten seeds no design had seen (20261301..10).**

The simulation is `scripts/mc_f70_data_acts.py`: fat-tailed walks in daily and
intraday shapes (the intraday shape has a 3x overnight move on the session's
opening bar — the scenario the real records exposed and the first worlds did
not model), ten ratios including reverse splits, records drifted 0-3 bars or 5
bars, a witness carrying a 2% dividend inside its window. **The ruled match
alone corrupts 673 of 1,680 adjusted worlds; design 7 corrupts none.** Six
plants each re-break their own invariant.

## 3. CL-212 — the pre-sample block, and the counted re-judgement

**Why not move `DEFAULT_START` back.** The judge's holdout is the last 25% of
the dated series (`holdout.boundary_for_dated`); prepending years moves every
boundary into bars that were development data and selected cells — a reused
holdout. So the block lives in `data/cache/presample/`, which `get_daily` never
opens, every bar strictly before its BOUNDARY (the date the loop's series
began), with a basis check on the boundary bar (`BASIS_TOL` 1e-4, a priori).

**Measured, the act** (250 daily instruments with judged SHORT cells):
ELIGIBLE (>= `FRESH_BLOCK_YEARS` 2.71) 58, serving 136 cells and 4 tier-1
near-misses; EXHAUSTED (nothing earlier at the vendor) 174; SHORT_BLOCK 10;
BASIS_MISMATCH 8 (refused rather than spliced: TRI.TO's history before 2008 is
on another basis). Route 2 is therefore TAKEABLE for 136 of 540 daily SHORT
cells and visibly not for the rest — the fold now says which, per cell.

**The ruled re-judgement route was not wired.** `holdout_discipline` knew only
643 (2)'s forward retry, and its 642 floor (*"a later read of the SAME held-out
data can never grant a pass"*) would have clamped any pass. A pre-sample block
is not the same data — it precedes even the development data — so the texts
reconcile: `PRESAMPLE_RETRY` is a decision 642 does not clamp, counted as a
trial exactly as 643 (3) counts a retry (`required_depth` counts it as a spent
variant too). R4 (a): this was a gap in one owner, not a contradiction between
two.

**The counted re-judgement** (`scripts/run_presample_rejudge.py`) calls the
loop's own `judge_survivor`, with the family's fixed grid point, the cost
`prepare_instrument` charges today (called in a sandbox — the F10 order is
inline there and pinned by source tests, so it is CALLED, never copied), the
block's own labels and trips, and the spawn and held-out batch registered in
the LIVE pool before the block is read. No uncounted dry run was ever made on
a real block. **Result: all four eligible tier-1 cells FAIL** (FUJIY x2,
SKFRY, CTAS) — on KC1, KC2 and KC3 as well as sufficiency; plateau and regime
lag pass. Read with Linnainmaa & Roberts: consistent with in-sample selection
not surviving out of sample backward, and — their own caveat, and Pesaran &
Timmermann's — not able to exclude a break between the 1980s and the sample.
Either way it is the ruled verdict of a counted look, and those cells now wait
on calendar only.

## 4. What was measured and NOT built

* **The intraday pre-sample.** US 1m from 2004 would extend 548 parked US
  intraday cells by up to 16 years, and the split records it needs now exist;
  it costs about 250 API calls a symbol and needs the 1m resample proved against
  native 1h first (AAPL: median 0 bp apart, 65% of hours within 0.1 bp — same
  feed). **FX cannot take it**: the native FX 1h bar is ONE print (O=H=L=C)
  and 1m resampled sits a median 3 bp from it in 100% of overlapping hours — a
  different feed, which can never be spliced onto the series it would precede.
* **Re-judging tier-2 cells.** 132 more ELIGIBLE cells are tier 2; counted
  looks at cells the ruling parks would raise every hurdle for little value.

**Agreement:** the three legs agree on the split rule — the source leg (data
handling must be deliberate, B: the vendor documents its own intraday as
unadjusted by omission), the measured leg (98/104 raw repaired, 0/104 adjusted
touched on real records) and the simulation (0 of 1,680 adjusted worlds
corrupted on twelve seeds, ten unseen) — and they DISAGREE with the ruled
provisional tolerance used alone (26/104 real, 673/1,680 planted corrupted),
which is the measurement sub-ruling (ii) asked for. On the pre-sample route the
A sources agree it is an honest test and disagree on what a failure MEANS
(overfitting versus a break); the build keeps the block apart for exactly that
reason, and the four measured FAILs are recorded with both readings.

## 5. Self-resolved, ~~PROVISIONAL until Hussain's confirm~~ RATIFIED

*Dated note, 2026-10-15 (session prod-18): all four below are RATIFIED by
Hussain in ledger addendum 722, which ratifies every self-resolved
provisional ruling of addendum 695, each as worded here.*

* **R-F70-1** — the split adjustment's added conditions (witness, dominance,
  placement 8 sd, noise 8 sd, residual 2 sd, floor log 1.5; `.US` daily never
  adjusted). Only REFUSES more than the ruled match; `seam_repair` and the ruled
  tolerance are unchanged.
* **R-F70-2** — `PRESAMPLE_RETRY`: CL-41 (i)'s pre-sample route admitted by the
  holdout discipline, unclamped by 642's floor (whose premise, the same
  held-out data, is false for it), counted per 643 (3).
* **R-F70-3** — the pre-sample block's eligibility is the ruled
  `FRESH_BLOCK_YEARS` (2.71) over the WHOLE block; the loop's judge then splits
  the block 75/25 as it splits any series, so the sufficiency door reads only
  the block's last quarter (all four tier-1 re-judgements failed that door too).
* **R-F70-4** — re-judgement is run for TIER 1 only (the ruled ranking).
