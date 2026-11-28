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

* **R-CL243-1 (~~SELF-RESOLVED, PROVISIONAL until Hussain's confirm~~ RATIFIED -
  Hussain, ledger addendum 722, which ratifies every self-resolved
  provisional of addendum 711; dated 2026-10-15):** a
  recent split record no witness reading can decide yet is HELD - the `.US`
  intraday series is served cut before its matched bar - rather than served
  raw, until the primary witness reads (at most `WITNESS_GAP` + 3 witnessed
  sessions plus the witness lag). Grounds: section 2; reversible by setting
  `_primary_waits` to return False (the `no_hold` plant is that act).
* **R-CL243-2 (~~SELF-RESOLVED, PROVISIONAL~~ RATIFIED - Hussain, ledger
  addendum 715, on a RESTATED reason; dated 2026-10-15):** `SEAM_MIN_BARS = 3`
  ~~- R1, chosen a priori from the median's breakdown, not swept.~~ The
  break test (`artifacts/breaktest_provisionals_2026-10-14/thresholds/`,
  `prereg-seam.md` and `seam_*`) REFUTED that reason and kept the value: 3
  is a trade against session drift - real-cache record-days served raw fall
  28 / 22 / 13 / 3 / 0 for k = 1..5, and in the ruling's words "higher k
  misreads more drifted sessions as splits"; 5 was offered and not taken.
  The breakdown argument is true and does not decide k: a thin first session
  with two stale prints of three still reads ALREADY_ADJUSTED at k = 3.
* ~~**LIMIT - hazard E1, measured and not guarded:**~~ *Guarded since
  2026-10-15 - section 7 (CL-261).* ~~the reading trusts the
  daily `adjusted_close` to be rescaled for a split on the first sessions
  after it. If the vendor lags, a raw split reads ALREADY_ADJUSTED and is
  served raw - as on HEAD, not worse. 5 of 1,277 historical records look
  like it, none in the intraday span. Logged as its own fault (LEFTOVERS).~~
* **LIMIT - a held series ends early:** station 1's staleness reads the
  cache's sidecar (`adaptive_apex/research/data_defects.py` `staleness`), so a held series
  opens no refetch item; a forward reader sees no new bar for the held days,
  which is true.

## 6. The print from the other side (F70 follow-up, session prod-18, 2026-10-15)

**The gap, named (R3).** A split applied at its bar can leave ONE print from
the other side of it standing in the seam's first sessions. Whichever bar the
adjustment lands on, that print sits a whole split factor off the bars beside
it, and the series carries two false returns of the split's size. Until this
build the system served them. The break test of R-CL243-2 counted about 440
such planted errors per seed, independent of `SEAM_MIN_BARS`
(`artifacts/breaktest_provisionals_2026-10-14/README.md`, fault candidate 5).

**The legs.**
* **Graded source (A):** CRSP's rule for an observation it cannot trust is
  to set it missing, and the high-frequency cleaning literature deletes a
  bad print rather than repairing it (Barndorff-Nielsen, Hansen, Lunde and
  Shephard 2009; Brownlees and Gallo 2006) - section 2's sources, reused.
  The other way, read: a repair keeps the bar count, but a repaired stale
  print is an invented price, and the hold already serves a cut series.
* **Measured on our own stores (D):** `scripts/measure_cl243_split_window.py`'s
  census plus a round-trip census over every cached 1h and 15m `.US` series
  with records: of 192 applied records, ONE carries the print - VWDRY.US
  2021-05-07 1h, whose 19:30 bar repeats 2021-05-06 19:30 exactly (63.159999)
  and was served as +1.54 then -1.60 on the full series and on every one of
  its first 12 as-of days. After the build: 0 of 192, every reading on 214
  records prefix-identical to addendum 711's census, 0 corruptions
  (`artifacts/f70_followup_2026-10-15/census_design2/`).
* **Simulated (D):** gate part S8 (`scripts/mc_f70_data_acts.py`) on the break
  test's own grid of thin first sessions.

**Two designs, counted.** Design 1 (a tolerance round trip, a run reaching the
series' end needing no step back) FAILED its pre-registered confirmation on
seeds 20261531..40: it deleted a real +6.7% overnight session at the live
edge (S8b) and missed drifted stale prints (S8a). Design 2 keeps two rules:
a STALE REPEAT after the bar (the price IS a pre-split raw price of the two
sessions before, to 1e-9 - what a stale print is), which needs no step back;
and a CLOSED round trip either side, never at the series' end.
`artifacts/f70_followup_2026-10-15/preregistration.md` carries both designs,
every counted change and the confirmation rule and result.

**Agreement:** the legs agree on the mechanism - the bad print is the other
side's price, the literature and CRSP delete such prints, and the one real
case is an exact repeat that the stale-repeat rule deletes alone.

**Limits.** Inside the noise (a split under `WITNESS_PLACE_K` of the
displaced bar's own deviations) the round-trip rule refuses and the print
stays - the fail-safe direction, reported by S8. A stale print that is not an
exact repeat after the bar is caught only if its round trip closes. Where
the adjustment lands on the next session's bar, the deletion takes the real
post-split print rather than the stale one (counted by S8): either choice
leaves one bar wrong, and a deleted bar is absent, not wrong.

## 7. The witness not yet rescaled (CL-261, session prod-18, 2026-10-15)

**The gap, named (R3).** Every witness reading trusts the vendor's adjusted
close to be rescaled for the split already. Nothing checked it. Where the
vendor had not yet recomputed it, the witness carried the split itself, both
readings read ~0, and a raw split read ALREADY_ADJUSTED and was served raw.

**The legs.**
* **Graded source (B):** EODHD documents that adjusted closes are recomputed
  from its corporate-action table, without stating the lag (section 2,
  hazard E1).
* **Graded source (A):** the midpoint is the equal-prior, equal-variance
  decision boundary between two hypotheses (Hastie, Tibshirani and Friedman,
  *The Elements of Statistical Learning*, section 4.3): the witness carries
  the split when its own move is nearer the factor than zero, made safe by
  requiring the split to stand `WITNESS_PLACE_K` of the witness's own daily
  deviations. The other way, read: a tolerance on the match (design 1's 25%)
  is the stricter reading, and it missed a lagging witness on any day the
  market moved on top of the split (seeds 20261531 and 20261533).
* **Measured on our own stores (D):** of 1,277 historical `.US` records with
  a witness either side, 5 read like an un-rescaled witness, all before 2020
  (fault CL-261's row); on the intraday span, 0 of 214 records are refused
  by the check after the build (the census above).
* **Simulated (D):** gate part S9 - the witness is the raw daily close for
  u = 0, 1, 3, 99 sessions, then the rescaled one.

**What it does.** Where the witness moves with this series by the split's
size and the primary could not read yet, the record is HELD - the series
cut before the bar - and decided on nothing: a refetch rewrites the witness
whole, so a vendor's rescale arrives by itself. After the hold the witness
is read exactly as before.

**Why it only holds - three designs, counted.** On the day, "a raw series
with a lagging witness" and "an adjusted series with a real move of the
split's size" are the SAME data; only a later refetch separates them.
Design 2 read a refused witness as absent and let the noise rule decide,
and it applied a split to an ADJUSTED series that had moved +0.645 on the
record's day (planted seed 20261647) - a corruption HEAD never makes.
Design 3 holds and never decides on that witness, so the worst it does to
a sound series is a hold. `artifacts/f70_followup_2026-10-15/preregistration.md`
carries the designs and their confirmations.

**Agreement:** the legs agree - the vendor's own description admits a lag,
the decision rule is the standard two-hypothesis boundary, and the census
shows the check is silent where the witness is sound.

**Limits.** A vendor lagging PAST the hold reads as on HEAD (ALREADY_ADJUSTED,
served raw): after the hold it is indistinguishable from a real move, and
HEAD's reading is the one that never corrupts an adjusted series (S9
reports the count). Where the split sits inside twice the witness's daily
noise multiple, the midpoint rule can err on a day the market moves half
the split against it, and a split under the multiple is not checked at all
(S9 reports both; as on HEAD, not worse).

**Self-resolved here (addendum 718's route):** R-CL261-1 - a witness whose
own move is nearer the split than zero (the midpoint), the split standing
`WITNESS_PLACE_K` of its daily deviations, HOLDS a young record and never
decides it; R-F70-5 - a stale repeat or a closed
round trip of an applied split's size is DELETED, with `MISPLACED_SESSIONS`
2 and `MISPLACED_TOL` 0.5 (R1 beside each in
`adaptive_apex/series/split_adjust.py`). Each researched and break-tested
above; ~~IN FORCE, AWAITING PRESENTATION~~ RATIFIED - both, by Hussain, ledger
addendum 735 (dated 2026-10-15).

*CL-273 (the seam reading's breakdown, a ruling): A against B against hybrids
was designed and break-tested 2026-10-15, nothing built -
`artifacts/cl273_ab_2026-10-15/preregistration.md` carries the hashed rule,
the result, the attacks and the recommendation.*

## 8. F70 closed (session prod-18, 2026-10-15)

**CL-273 - RULED A (Hussain, addendum 737).** The seam reading stays as R-CL243-2 ratified it. Its two failure modes are a stated LIMIT and re-open on any real-cache instance. Section 7's comparison (`artifacts/cl273_ab_2026-10-15/`) is the evidence.

**CL-274 - FIXED (a repair of the check, its own act).** F70's S6 now accepts a fail-closed refusal with the series unchanged between 1x and 2x `WITNESS_PLACE_K` nominal deviations, which is S1's own "well above the noise". ALREADY_ADJUSTED is RED at every z. The pre-registered rule held (`artifacts/f70_close_2026-10-15/prereg_cl274.md`, hashed before the change):
- S6 is GREEN on the two seeds where it was RED on HEAD, both RED only through that band;
- S6 is GREEN on ten fresh seeds;
- every plant's verdict is unchanged, and `raw_witness` is still RED.

**CL-272 - a stated LIMIT (self-resolved R-CL272-1, IN FORCE, AWAITING PRESENTATION).** Two pre-registered tests refuted P1, the witness path's missing condition 2 (refuse when the chosen bar's own move is nearer zero than the split; `artifacts/f70_close_2026-10-15/prereg_cl272.md`).
- On ten fresh seeds it changed nothing: the one misplacement there was a genuine 7.4 sd move of the split's size next to the true bar, which agrees with the split.
- On twenty more it refused 17 placements that were EXACT, while the shipped code misplaced none.
- On the seen seed 20261903 it removed 16 misplacements. So the chosen bar's own move does not separate a misplaced split from a correctly placed one whose bar carries an opposite move.
- Placing at the ex-date's opening bar instead would breach R-F70-1's ratified placement standard (about 2 of that bar's deviations against 8).
- Measured at 1 in 2,400 fresh full-series worlds, and 0 of 214 real records.

**Agreement:** the measurements agree that neither CL-272 nor CL-273 has a data-driven separator inside the ruled match. Both are recorded as limits with a re-open trigger rather than guarded by a rule that would err the other way.
