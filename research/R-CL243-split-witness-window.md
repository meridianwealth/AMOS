# R-CL243 — the split window: read a fresh split at its seam, or hold it

*Session `prod-18`, 2026-10-14. Cluster F70 `DATA-GAP-OPEN-ITEMS`, its one
open row CL-243. Built from HEAD 4a86d82 after the machine crash; the crashed
session's uncommitted design was treated as unverified residue (Hussain,
relayed in session and confirmed in this one: "Yes, replace") and is kept
byte for byte under `artifacts/cl243_2026-10-14/crash_residue/`.*

## 1. The gap, named (R3)

**What is missing.** A way to read a vendor split record in the first trading
days after it on a `.US` intraday series. `witness_shift`
(`adaptive_apex/series/split_adjust.py`) splits its windows at the RECORDED
date, skips `WITNESS_GAP = 2` days each side and needs 3 each side, so it
returns None until five witnessed sessions exist after the split.

**What the system does in its absence.** The record falls to the noise rule,
which refuses a clean split (condition 4, NOT_THE_RATIO, because the
residual line tightens as a split gets cleaner) or anything under log 1.5
(condition 3, UNDISCRIMINATED), and `market_data._split_adjusted` serves the
series RAW with the whole split jump in it. CL-243's row measured TELWY.US
(5:1, 2026-10-07): witness None, verdict NOT_THE_RATIO, log jump -1.65 left
in the read series.

**Measured (D, our own stores)** — `scripts/measure_cl243_split_window.py`
over every cached 1h and 15m `.US` series with records: 214 readings on 107
split events; the full-series verdicts are APPLIED 192, UNDISCRIMINATED 16,
ALREADY_ADJUSTED 4, DISAGREES 2. On HEAD, **45 of the 192 are served raw for
exactly four trading days** (jump log 0.118 to 2.303). The row assumed the
witness and the intraday cache end on the same day; **they do not** — on
2026-10-14 TELWY.US's 1h cache ran to 10-13 and its daily to 10-09 — so the
window was also measured with the witness lagging 1 and 2 sessions:

| design | raw-jump record-days, lag 0 / 1 / 2 | corruptions | held record-days (real splits; never-applied) |
|---|---|---|---|
| HEAD | 180 / 225 / 268 | 0 | — |
| crash residue (3-DAY seam window) | 90 / 135 / 180 | 0 | — |
| B: bar-pooled seam reading | 0 / 45 / 90 | 0 | — |
| C: B + hold while the witness LAGS | 0 / 0 / 0 | 0 | 0/45/90; 8/12/16 (incl. SAUHY DISAGREES) |
| **D (shipped): B + hold while the PRIMARY cannot read yet** | **0 / 0 / 0** | **0** | **0/45/90; 8/12/16** |

Full-series verdict, bar and reading identical to HEAD on all 214 readings
for B, C and D. D's never-applied holds are two records, both intervals:
KAOOY.US 2026-06-30 (a 1.2 the noise floor never decides; 4-6 sessions) and
GSK.US 2022-07-22 (1-2 sessions); each releases once the primary reads.

## 2. The three legs

### Graded sources (read by a research agent from source; quotes in the scratchpad file `cl243_research.md`, PDFs extracted with pypdf, `[WF]` = through WebFetch's summariser)

| Grade | Source | What it says | What it does here |
|---|---|---|---|
| A | Rousseeuw & Hubert, "Anomaly Detection by Robust Statistics", WIREs DMKD 8 (2018) e1236, p.3 | the median's *"breakdown value is about 50% ... since the clean data need to be in the majority"*; the mean's is 1/n | The seam reading pools BARS by median, so a stale print from the other side of a split (one bar of 7 or 26) cannot move it; a day's LAST bar (the crashed design's per-day statistic) has breakdown 0 |
| A | Hubert, Rousseeuw & Van Aelst, Statistical Science 23 (2008), §2 | breakdown is *"the smallest amount of contamination that can have an arbitrarily large effect"* - a COUNT over the sample | `SEAM_MIN_BARS = 3`: the smallest sample with a median one bad print cannot move |
| A | Barndorff-Nielsen, Hansen, Lunde & Shephard, Econometrics Journal 12 (2009), §3.1 (2008 pre-print) | every cleaning step DELETES (*"the inclusion of poor quality observations can cause more harm than good"*); aggregation uses the median (T3, Q4) | The hold: an unconfirmable observation is withheld, never repaired or served |
| A | Brownlees & Gallo, CSDA 51 (2006), §3.1 (working paper) | wrong ticks are *"detect[ed] and remov[ed]"* against a same-day trimmed reference; thresholds by *"visual inspection"* | Supports the hold and the same-day reference; their own admission is why every threshold here was fixed before a planted run |
| B | CRSP Data Descriptions Guide, ch.5 p.117 (CRSP sells the data) | *"If there is a gap in trading where possible split events are not known, all adjusted values are set to missing"*; splits apply on the ex-date | The closest precedent for the hold, and the ex-date convention the seam reading's after side relies on |
| B | EODHD intraday / EOD / splits docs (EODHD sells the data) `[WF]` | intraday bars are never adjusted; `adjusted_close` is RECOMPUTED from the corporate-action table; the split `date` is the ex-date | Confirms the premise; names hazard E1 (section 5) |
| B | QuantConnect LEAN, `CorporateFactorProvider.cs`; QC docs (QC sells a platform) `[WF]` | applies a daily factor file to every intraday bar; live adjustment waits *"when the factor files are ready"* | A practitioner precedent for waiting; LEAN never confirms from prices |
| C | Rossi, MPRA 38303 (2011), unrefereed, on Ince & Porter 2006 | split dates wrong in Datastream; the field's answer was a SCREEN | Leans nothing; Ince & Porter itself CITED AND NOT QUOTED (403) |

**Read the other way (AGAINST).** Every primary source deletes rather than
repairs, and none confirms a split from price data - read strictly, that is
the hold alone and no seam reading at all. And the median protects only
while the clean bars are the majority: a split whose DATE is wrong puts a
whole day on the wrong side. **Reconciled, not dismissed:** in this module
the side is never decided by the median. The ruled match (`seam_repair.
matched_index`, +-3 bars, sub-ruling (ii), unchanged) locates the jump from
the PRICES, and the seam reading splits at that bar; a record a whole day out
(7 bars) is outside the match and reads DISAGREES, never applied. The seam
reading only measures SIZE either side of a bar the data already located, so
the date-error argument does not reach it; the stale-print argument, which
does, is what the median answers. The "no repair" argument is answered by
the measurement itself: the seam reading applies a record only where the
FULL series would apply it at the SAME bar (0 corruptions in 15,552 planted
readings a seed, and in 2,548 real record-days at each of three lags,
measured), and where it cannot say so, the hold withholds.

### Own measurement (D)

Section 1's table, measured on the real cache; the records are under
`artifacts/cl243_2026-10-14/prod18/` (`measure_shipped_lag*.json`,
`measure_head_lag*.json`, the latter on HEAD's module read into a scratch
file). The witness-unadjusted hazard (E1) was also measured: of 1,277
recorded splits of |log| >= 0.1 with a daily witness either side, 5 show the
witness itself moving by about the ratio on the split day (CHT.US 2008,
CHTR.US 2016, PSKY.US 2006, TYL.US 1990, UL.US 1999) - all before the
intraday span, none recent.

### Simulation (planted worlds)

`scripts/mc_f70_data_acts.py` part S7: 15,552 readings per seed - the gate's
intraday worlds, ratios 0.5 to 10, read as of 1-6 sessions with the witness
lagging 0-2, in three variants (clean; a STALE pre-split last bar, VWDRY.US
2021-05-07; the post-split price printed EARLY, SMERY.US 2026-06-22).
Pre-registered in `artifacts/cl243_2026-10-14/preregistration_prod18.md`
before each run.

* **Design C FAILED its own pre-registered gate** on seed 20261013 and was
  DROPPED, not tuned: one world (sigma 0.02, ratio 1.25, early print) whose
  first post-split session drifted ~10% open to close; a one-session median
  against that day's close read -0.281 against -0.223, outside the 25%
  tolerance, fell to the noise rule and was served raw. C held only where
  the witness lagged; here it did not. **The finding: a single session's
  median cannot separate a small split from that session's drift, and no
  tolerance proportional to |log factor| fixes it.**
* **Design D** (pre-registered after C's failure, which the file says) moves
  the hold to "the primary witness cannot read YET" and covers an
  inconclusive seam reading. **GREEN on 12 seeds** - fixed 20261013 and 71,
  ten never run (20261421-20261430): 0 raw jumps served, 0 adjusted worlds
  applied or changed, 0 raw worlds read already adjusted, no adjusted world
  held once the primary can read. Two runs of one seed print one digest.
  Plants on 20261013: `no_hold`, `last_bar_seam` (the crashed design's
  per-day last-bar reading) and `cut_after` each RED.
* **`seam_never` reads GREEN** - pre-registered as a red plant and it is not
  one: with the seam reading removed the hold covers the window, so nothing
  is served raw and only LIVENESS falls (applied from the first session with
  the witness current: 1,385 of 1,386 rows -> 1,118). Recorded as a liveness
  probe and NOT re-aimed; the pre-registration's own plant list was the
  defect (it was not revisited when liveness became a reported rate).

**Agreement:** all three legs point the same way and meet at the shipped
design - the A-grade cleaning literature withholds what it cannot confirm
(the hold), the A-grade robustness literature says a bar median survives the
stale print a split leaves (the seam reading), our own cache shows the raw
window is 180-268 record-days today and 0 under D with no corruption, and
the planted worlds show the same at 12 seeds while refuting the design that
held only on witness lag. Where they DISAGREE - the literature would not
confirm from prices at all - the measurement decides: the seam reading never
applies where the full series would not, at the same bar.

## 3. Reconciling code, vault and research

* **Code vs vault.** L58's row (vault `05-build/open-items.md`) says the
  adjustment touched 0 of 104 adjusted series, and addendum 695's limit (1)
  names *"a split too recent for the witness"* as one of six left raw. Both
  hold: the census reproduces HEAD exactly. The vault never said the raw
  window was bounded; R4 (c) - a declared limit explains the absence of an
  adjustment, never the size of the error.
* **Code vs research.** HEAD's witness reads each day's LAST bar - breakdown
  0, the estimator the robustness literature warns against - and its fixed
  two-day gap guards a date drift the ruled match already locates. Neither
  was wrong for the five-day window it was designed for; both are wrong one
  day after a split.
* **Vault vs research.** Nothing ruled requires serving raw; F70's ruling is
  "applied only where the data confirm", and the hold applies nothing.

## 4. Before adopting - the seven checks

| check | finding |
|---|---|
| reused holdout | no holdout: a data-layer read. The planted seeds are counted - 20261013 SEEN by C, D confirmed on ten never run |
| hindsight labels | the census reads each as-of day with the series AND witness truncated to that day; the reference verdict uses the full series, which is the label, never an input |
| small N per cell | real: 45 windowed records, 28 split events - stated as such; planted: 6,012 raw rows per seed |
| uncounted trials | four designs counted here (residue, B, C, D); C dropped; no constant tuned between runs |
| cost differences | none - no trade is priced; the price of the hold is data days, stated in section 1 |
| a settled ruling it re-opens | none: sub-ruling (ii)'s +-3 bars and 25% are imported unchanged; R-F70-1's witness is unchanged where it reads (criterion: 0 of 214 full-series readings moved) |
| an existing module it duplicates | `capability_inventory --check split` / `trusted`: the trusted-prefix mechanism (R-TB-4) cuts on bar COMPLETENESS from a sidecar, not on a split, and is not on this read path; no other split reader exists |

## 5. Rulings and limits

* **R-CL243-1 (SELF-RESOLVED, PROVISIONAL until Hussain's confirm):** a
  recent split record no witness reading can decide yet is HELD - the `.US`
  intraday series is served cut before its matched bar - rather than served
  raw, until the primary witness reads (at most `WITNESS_GAP` + 3 witnessed
  sessions plus the witness lag). Grounds: section 2; reversible by setting
  `_primary_waits` to return False (the `no_hold` plant is that act).
* **R-CL243-2 (SELF-RESOLVED, PROVISIONAL):** `SEAM_MIN_BARS = 3` - R1,
  chosen a priori from the median's breakdown, not swept.
* **LIMIT - hazard E1, measured and not guarded:** the reading trusts the
  daily `adjusted_close` to be rescaled for a split on the first sessions
  after it. If the vendor lags, a raw split reads ALREADY_ADJUSTED and is
  served raw - as on HEAD, not worse. 5 of 1,277 historical records look
  like it, none in the intraday span. Logged as its own fault (LEFTOVERS).
* **LIMIT - a held series ends early:** station 1's staleness reads the
  cache's sidecar (`adaptive_apex/research/data_defects.py` `staleness`), so a held series
  opens no refetch item; a forward reader sees no new bar for the held days,
  which is true.
