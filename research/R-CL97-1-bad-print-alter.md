# R-CL97-1: may the neighbour rule ALTER a series a decision reads, and which flags

*Cluster `F18-STATISTICAL-POLICY`, row **CL-97**. Session A2, worktree wt-A2,
2026-12-02, dispatched from batch B-2026-12-02. Builds on
`research/R-F18-statistical-policy.md` (2026-10-07), whose graded sources are
read again here, not re-searched. Measuring script:
`research/measure_cl97_shadow_flags.py`.*

## 1. The question

What CL-97 still owes, read from the record (R2: check for a disposition
before raising a ruling):

- **The policy's FORM is ruled.** Addendum 614 self-resolved it as R-F18-2
  (`config/outlier_policy.yaml`); addendum 1095 RATIFIED *"CL-97's built
  provisionals"* on Hussain's *"accepting all the provisionals as built."*
  This note does not re-open it.
- **The rule runs WATCH-ONLY.** Ledger, the 2026-10-09 sitting, CL-39
  sub-ruling 6, Hussain *"accepted"*: the rule *"runs in watch-only mode,
  flagging every price it judges bad and changing nothing, until evidence
  shows what it catches and whether it ever mistakes a real crash-and-recovery
  for an error; it then returns to him before it may fix data."* The same note:
  *"the HALT class 7 act of letting it alter data a decision reads remains
  owed."*
- **That return is the open ruling, and nobody has made it.** The data gate
  writes `bad_print` as a count (`research/data_gate.py`, *"(watch-only,
  sub-ruling 6)"*) and `seam_repair.watch_prints` says *"WATCH-ONLY ... Nothing
  is altered."*

**The question (R-CL97-1):** on the evidence the sitting asked for, may the
neighbour rule's flags alter the series the creation loop judges, and if so
which flags, and how?

Who consumes the answer: the creation loop's series preparation
(`scripts/loop_background.py` `prepare_instrument`, where CL-941/CL-948's
first-block neutraliser already alters bar 0 under its own provisional), and
through it every daily judgement. Not live orders, not money, not Sharia, not
an ARCH-06 ratification: under the standing rule (ledger 0766b79b) it is built
PROVISIONAL and the live act waits.

**Four-step: step 1 of 4**

## 2. Step 1 — each option broken alone on the stores

**Measured on the live tree, 2026-12-02** (derived from data:
`data/loop_state/bg_data_gate.json`, 4,535 records, run_on that day, and the
`data/cache` files each record names; `research/measure_cl97_shadow_flags.py`).

The shadow record, by interval:

| Interval | Series | Series flagged | Bars flagged |
|---|---|---|---|
| 1d | 1,002 | 67 | 170 |
| 1h | 883 | 75 | 149 |
| 4h | 883 | 28 | 38 |
| 8h | 884 | 10 | 12 |
| 15m | 883 | 287 | 1,258 |

Re-deriving the 1d flags bar by bar at the policy file's values gives the same
170 in 67 series, so the record and the rule agree.

**What the rule catches at 1d** (shape = how much of the jump the next bar
undoes; second reading = the instrument's own 1h file on that day):

| Shape | Bars | 1h agrees | 1h refutes | no 1h |
|---|---|---|---|---|
| one-bar spike, ≥80% undone | 125 | 3 | 25 | 97 |
| partial, 30-80% undone | 9 | | | |
| persists, <30% undone | 28 | | | |
| at the series' edge | 8 | | | |

**Real events it flags as errors — the sitting's own question, answered YES:**

- **NOK.US 2021-01-27**: 4.17 → 5.78 → 4.14 (+0.326, −0.334 in logs), stat
  11.1. The 1h file reads +0.338 that day: the move is in the intraday
  record. This is the January 2021 retail squeeze, a real crash-and-recovery
  in reverse.
- **USDC-USD 2023-03-11**: 0.9995 → 0.9715 → 0.9921, stat 69.6. A stablecoin
  sits so still that any real depeg is many MADs; no 1h reading exists. The
  date is the USDC depeg weekend; it is graded C until a source is read (step
  2), and no option below leans on it.
- **Stablecoins generally** (USDT, USDS, USDQ, USDC, PYUSD, RLUSD, USD1): 24
  of the 170 bars. Their neighbourhood MAD is near zero, so the rule's band is
  near the granularity allowance and real small depegs read as errors.

**What it catches that is not a one-bar error:** multi-bar junk blocks (JUP-USD
2025-06-03..06 at ~650x, APE-USD 2025-04-10..13, SPACE-USD 2022-05-05..06,
ARB-USD 2024-01-05..07, PLAY-USD 2023-12-09..10). The rule flags each bar of
the block; neutralising one bar inside a block leaves the block. And
**NOVO-B.CO** carries an exact doubling (log 0.693) on 2003-04-17,
2004-04-08, 2005-03-24 and 2006-04-13 that persists: an adjustment defect, not
a print, which no one-bar repair touches (routed in step 3).

### The options, each broken alone

| Option | What it alters at 1d | Breaks on |
|---|---|---|
| **O0 WATCH** (today) | nothing | 97+ junk spikes stay in judged series; the record says so and nothing acts |
| **O1 ALTER-ALL** | 170 bars, 67 series | NOK.US 2021-01-27 (1h agrees) and the stablecoin depegs erased: AHM 3(d) broken; block bars neutralised one at a time leave the block |
| **O2 ALTER-SPIKE** (≥80% undone) | 125 bars | still erases NOK.US 2021-01-27 (undone 102%, 1h agrees) and 2 crypto spikes the 1h file confirms |
| **O3 ALTER-REFUTED** (O2 and the 1h file refutes the daily print) | 25 bars (20 crypto, 5 fx) | erases no bar the 1h record confirms, by construction; 97 junk spikes with no 1h reading stay watch-only (recall about 1 in 5); and the 1h file is the same vendor's other product, so it is a second reading, not an independent one |
| **O4 REFUSE** (the gate refuses a flagged series) | 67 series leave the hunt | refuses NOVO-B.CO and every stablecoin for one bar each: a series-level answer to a bar-level defect |

No option survives whole. O3 is the only one that alters nothing the store
itself confirms as real.

**Four-step: step 2 of 4**

## 3. Step 2 — graded sources, full text, at each break

Sources read again from `research/R-F18-statistical-policy.md` §2 (read from
source 2026-10-07, quoted there in full) and five read today by a source
search (2026-12-02; the quotes are the fragments the fetch returned). An
unrefereed preprint sells nothing and is not peer-reviewed: it is graded E,
shapes a pre-registration, and decides nothing.

| Grade | Source | What it says, at which break |
|---|---|---|
| A | Arnott, Harvey & Markowitz (2019), *J. Financial Data Science* 1(1), item 3(d) (SSRN 3275654), read 2026-10-07 | O1, O2: *"In general, no influential observations should be deleted. Assuming the observation is based on valid data, the model should explain all data"*. A rule that alters NOK.US 2021-01-27 alters valid data |
| A | Barndorff-Nielsen, Hansen, Lunde & Shephard (2009), *Econometrics J.* 12(3), Q4 and footnote 8, read 2026-10-07 | the rule itself: *"Delete entries for which the mid-quote deviated by more than 10 mean absolute deviations from a rolling centered median ... of 50 observations"*: DELETE, from ONE series, at tick frequency |
| A | Brownlees & Gallo (2006), *CSDA* 51, Florence WP §3.1, read 2026-10-07 | *"The procedure is inevitably heuristic"*: the source of the rule's own γ says it decides nothing for certain |
| A | Verousis & ap Gwilym (2010), *J. Derivatives & Hedge Funds* 15(4), abstract only, NOT USED | its point that a return-only filter may overscrub is a paraphrase, not a quote |
| E | Cipollini, Cruciani, Gallo, Insana, Otranto & Spagnolo, "VOLARE", arXiv 2602.19732 (unrefereed preprint, read in part) | delete vs replace: *"Observations identified as outliers are set to NaN"*, then *"each outlier is replaced by the mean of the two preceding and two following valid prices"*. Against: *"excessive filtering may remove small but informative price movements."* |
| E | "Entropy and efficiency of the ETF market", arXiv 1609.04199, Appendix C.1 (unrefereed as fetched) | O1, O2, the counter-source: a Brownlees–Gallo filter *"spuriously identifies as outliers some genuine observations"*, at the open and close, on 1-minute ETF bars |
| C | R package `highfrequency`, `rmOutliersQuotes` documentation (rdrr.io) | the package prefers its advanced method because *"it will not incorrectly remove large price jumps"*: an admission, at C, that the Q4-style rule can |
| C | R. Maxwell, Quantpedia (the author directs FirstRate Data, which sells intraday data; Quantpedia sells research subscriptions) | *"over-cleaning is a problem"*; keep the cleaned set apart from the raw. Shapes nothing |
| B | Tick Data Inc., "High Frequency Data Filtering" white paper (Tick Data sells historical tick data and TCA tools), behind a signup, NOT USED | its page says *"Tick Data is phasing out the filter described in this white paper"* |

**At each break:**

- **O1 and O2 erase real moves.** A (AHM 3(d)) says valid data must stay;
  the store (step 1) shows the rule flags valid data (NOK.US, the 1h file
  agreeing). The E and C sources agree that single-series filters flag
  genuine observations. Nothing found argues the other way.
- **O3's second reading has NO source.** Every source found decides from one
  series; the search looked for a second-source gate in cleaning practice and
  found none (an Olsen patent lead returned 403 and is not cited). O3 is our
  own proposal, grade E: it is pre-registered and simulated before it is
  adopted (step 4).
- **Delete, replace or flag.** BNHLS delete (A); VOLARE replaces with the
  mean of two prices each side (E); the estate's precedent (CL-941/CL-948,
  addendum 1419) neutralises in place, keeping the date and recording an
  `outlier_policy.Exclusion`. Deleting a daily bar merges the two returns
  around it and moves every bar-count boundary (CL-941's finding: the holdout
  is cut by count). Replacing in place keeps the count.
- **O4, refusing a series, has no source.** BNHLS delete an entry, not an
  instrument.
- **O0, watch only,** is what Tick Data's retreat from its own filter and the
  over-cleaning warnings would favour, at B and C: they shape, they do not
  decide.
