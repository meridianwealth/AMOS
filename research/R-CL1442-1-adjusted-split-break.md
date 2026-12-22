# R-CL1442-1 — a vendor ADJUSTED daily series that breaks at a split record: served as a market move, refused, or cut (four steps)

Session A7, F70-DATA-GAP-OPEN-ITEMS, row CL-1442, 2026-12-14. Read-only on the live cache throughout
(argv = the live repo's `data/cache`); nothing here writes a store. Scripts and outputs are in
`research/cl1442/`.

## 1. Route (R4)

**The claim (the row, vault `05-build/open-items.md` CL-1442):** *"a cached `.US` daily
`adjusted_close` file carries history NOT restated for a later split: TECH_US_daily.csv reads exactly
4.0x the same vendor's ohlcv `adjusted_close` on every day before 2022-11-30 ... The cause is
unrouted: why the daily file's adjusted_close (fetched 2026-12-11 15:15) differs from the ohlcv
file's (09:11 the same day) is not read - the vendor's endpoint or our writer"*. File
`adaptive_apex/data_vendors/market_data.py`, `split_adjustment`: *"A daily series read on the
vendor's ADJUSTED close is adjusted by definition: a record applied to it can only write a false
jump (planted, seed 739539). Never touched."*

- Step 1 (our cached data): the vintage log `data/cache/vintages/TECH_US_daily.jsonl` and
  `TECH_US_ohlcv.jsonl` and the kept copies under `data/cache/vintages/kept/` read the vendor's
  history MOVING, not one file lagging the other: 2022-11-29 `adjusted_close` 80.169 (every fetch
  to 2026-12-11 09:11), 320.6759 (daily 12-11 15:15, ohlcv 12-11 17:40, change kind BACK_ADJUSTED),
  1282.7038 (ohlcv 12-12 11:07, daily 12-14 15:08, BACK_ADJUSTED again); the RAW `close` moved with
  it, 327.07 -> 1308.28 -> 5233.12. The row's 4.0x was one frame of a x4-per-step drift; the two
  files differed on 12-11 only because they were fetched either side of the vendor's change.
- Step 2 (the docstrings): both writers pass the vendor's response through unchanged -
  `get_daily` (`market_data.py` 1190-1226) and `get_daily_ohlcv` (1265-1292) fetch the WHOLE
  history and `_publish` (716-798) writes the text it is given; it reads the replaced file only to
  keep the vintage. No merge, no rescale: our writer cannot compound.
- Step 3 (provenance and its scope): "adjusted by definition" is the vendor's contract, planted
  against OUR records writing a false jump (seed 739539). Its scope is a CORRECT vendor series; it
  says nothing of a vendor series that is itself wrong at a split. R4 (c): the declaration explains
  why no record is applied; it places no bound on what the vendor's adjusted series carries.
- Step 4 (consumers): `get_daily` -> `_split_adjusted` (the loops' daily path, the default field of
  every `.US` symbol and, since addendum 1542 item 19, every non-US equity), `series/adjusted_source.py`
  and the readers it names (`research/held_book.py`, `research/family_scope.py`), the intraday split
  witness `split_records.adjusted_daily_witness` (reads `{safe}_daily.csv`), and 30 further modules
  and scripts that read the `adjusted_close` column of `_ohlcv.csv` directly (grep, 2026-12-14).
- Step 5 (the store of what happened): a direct vendor read on 2026-12-14 (`EodhdAdapter.fetch_ohlcv`,
  TECH.US 2022-11-25..2022-12-02 and 1997-11-14..20) returns 2022-11-29 close 5233.12, adjusted
  1282.7038, 2022-11-30 close 84.99 adjusted 83.3285; 1997-11-17 close 2304.0 -> 11-18 568.0. **The
  vendor serves it**; the cache is a faithful copy.

**The step that answered:** 5. The defect claim SURVIVES, with its cause re-routed: not our writer
and not "not restated" - the vendor's own adjusted (and raw) history is wrong at TECH's splits, and
moved twice in three days. Our gap is that nothing on our side reads an adjusted series against the
split records it is supposed to absorb.

## 2. What exists

`tools/capability_inventory.py --check` for `back_adjusted`, `split jump`, `unadjusted`, `raw jump`,
`adjusted by definition`: the restatement machinery (F29 `series/fingerprint.py` kinds,
`research/first_print.py`, `testing/holder_restatement.py`) classifies a refetch as BACK_ADJUSTED and
records it, but treats a back-adjustment as the vendor CORRECTING the past - none asks whether the
restated past is consistent with the split records. `series/split_adjust.py` reads records only
against series it may adjust (raw intraday, a raw daily `close`). `series/trusted_series.py` cuts only
the incomplete TAIL (R-TB-4). Nothing reads a vendor adjusted series at its own split dates.

## 3. Differential

- **G1 - our writer compounds** a rescale onto its previous output: refuted (step 2: no merge; step
  5: the vendor serves x16 directly).
- **G2 - the vendor is wrong at split dates, and our read path trusts the field by declaration**:
  supported. Measured over the whole cache (§5): 2,356 split-record readings on vendor adjusted
  series; 51 cross the record date beyond 8 sigma; 25 of those move by the record's own log ratio
  (a raw split left inside an "adjusted" field: 1177.HK six records, AES, TYL, EXPE, BHP, DPLM, SIVB);
  TECH's 2022-11-30 moves -2.734 against a 4:1 record (x16, NOT the ratio).
- **G3 - the break is transient vendor noise that heals on its own, so a cache refresh is the
  remedy**: partly. 86 break-states differ between a kept vintage and today's file and 84 of them
  HEALED (ROST and NVDA ohlcv among them; most others are the CL-984 field alternation, a `close`
  vintage) - but TECH's break is NEW (z 1.9 in the kept vintage, -135 today) and 25 split-sized
  breaks have stood in every vintage we hold. Refresh does not bound it.

The data separate them: G1 by the direct read, G3 by the standing breaks. G2 is the gap.

## 4. Gap (R3), classification, pre-mortem

**Gap:** no reading of a vendor ADJUSTED daily series against the split records it is meant to have
absorbed. Where the vendor leaves a split (or a wrong factor) inside the adjusted series, the read
path serves the discontinuity as a market return - TECH.US today: a -93.5% session on 2022-11-30, in
`get_daily`, in `_ohlcv.csv`'s adjusted column, and in the witness the intraday split reading takes
as ground truth (CL-1114, R-CL1114-1 §22). The system today records the refetch as BACK_ADJUSTED and
serves it.

**Classification:** a decision-path change (what a reader is served when the check fires) built on
reused constants - `split_adjust.NOISE_K` (8 sigma) and `SIGMA_BARS` (60), both ruled under F70 - and
one floor (sigma >= 1e-4, chosen a priori: a flat stretch, DPLM's 2000 data, has sigma 0 and makes
every move infinite). Not money, a venue order, the universe or compliance. Four steps, then built
PROVISIONAL under R-CL1442-1 (Hussain's direction 0766b79b, 2026-12-01: a ruling never parks a
build).

**Pre-mortem (assume it failed in a month):** (a) a correctly adjusted series moved beyond 8 sigma on
its split day (earnings on the effective date) and lost its history to a false cut; (b) the vendor
misdates a record by a session and the break sits a bar away from the date read; (c) the vendor
rescales the WHOLE history with no record (a wrong factor at a date with no split) - nothing reads
it; (d) consumers that read `_ohlcv.csv` directly never see the cut, so the gate is green and half
the estate still reads the break; (e) a cut leaves fewer bars than a consumer's floor and the cell
silently disappears instead of being named.

**Four-step: step 1 of 4**

## 5. Step 1 — each option, broken alone on our stores

**Measured** (derived from data, 2026-12-14, the live cache `data/cache` and `data/cache/splits`,
read-only): `research/cl1442/measure_adjusted_split_breaks.py` -> `measure_adjusted_split_breaks.out.json`
(every reading, z in the series' own robust sd over the 60 bars before); `measure_break_vintages.py`
-> `measure_break_vintages.out.json` (kept vintage vs today); `measure_options.py` ->
`measure_options.out.json` (a break = |z| >= 8 at a record's first bar on or after its date, sd
floored at 1e-4).

- **O0 (HEAD) serve the vendor's series:** 32 adjusted files (`_daily.csv` on `adjusted_close` and
  `_ohlcv.csv`) carry at least one break; every one is served as a market return. TECH.US: three
  (1997-11-18, 2000-12-04, 2022-11-30). Breaks it.
- **O1 refuse the series:** 32 files refused whole, including 11 whose only break is before 2002;
  a consumer loses a 25-year series for a 1990s vendor error. Breaks on cost: the refusal is wider
  than the defect.
- **O2 cut, declared: serve from the newest break's bar:** no false return served; bars lost median
  30.1% of the series; 10 of 32 keep less than ten years (TECH 89.2%: served from 2022-11-30, 1,003
  bars; DIFTY 92.6%; 1177.HK 74.3%). The cut is a DECLARATION in the reading, never a silent
  shortening (R-TB-4's own principle: "the exclusion visible rather than silent").
- **O3 serve the newest kept vintage with no break:** 0 of 32 have one that reads every broken record
  - even TECH's correct-at-2022 vintage carries the 1997 and 2000 breaks. Breaks: no vintage to fall
  back to.
- **O4 apply the record's ratio where the move matches it** (split_adjust's noise rule on the
  adjusted series): re-opens the settled "never touched" (planted seed 739539), and cannot correct
  TECH (x16 against a 4:1 record reads NOT_THE_RATIO). Breaks on the settled ruling and on the case
  that raised the row.

Step 1 leaves O2 standing alone, with pre-mortem (a), (d) and (e) to be broken in the simulation and
the consumer census.

**Four-step: step 2 of 4**

## 6. Step 2 — the sources, graded

Gathered by a research leg on 2026-12-14 (one question: how common vendor adjusted-series errors at
split dates are, how they are detected, and what is done with them). Its access limits are carried:
no peer-reviewed FULL text was fetched; the academic rows are abstract depth, and a row read at
abstract depth or below decides nothing here.

| Grade | Source | What it says (quote) | Scope | Used |
|---|---|---|---|---|
| B (EODHD sells the data API) | EODHD methodology, https://eodhd.com/help/methodology | *"adjusted_close is recalculated across the whole history every time a new split or dividend is added, so past adjusted values change over time by design"*; *"We provide only the current version of the data"*; *"raw OHLC is not rewritten for corporate actions"* | EODHD daily EOD, all symbols | yes: history moves and the vendor keeps no vintage, so our kept vintages are the only record; its raw-close claim is CONTRADICTED by our store (§1 step 5: TECH raw close 327.07 -> 1308.28 -> 5233.12) |
| B (same seller) | EODHD FAQ, https://eodhd.com/financial-academy/financial-faq/adjusted-close-and-close-whats-the-difference | adjustment by the Chicago Booth method, 4 decimals (the methodology page says CRSP) | EODHD | no: two descriptions of one method, neither bears on the break |
| A (abstract only) | Ince & Porter 2006, J. Financial Research 29(4), https://ideas.repec.org/a/bla/jfnres/v29y2006i4p463-479.html | unscreened vendor return data can change conclusions materially; screened data resemble CRSP | Datastream vs CRSP, US and four European markets | NOT USED (abstract depth; dated 2026-12-18: an abstract decides nothing here, so the row is withdrawn from every leg, section 15 included) - ~~shapes only: errors in a commercial return database are material and screening is the accepted response~~ |
| A (abstract only) | Landis & Skouras 2021, J. Banking & Finance 130, https://ideas.repec.org/a/eee/jbfina/v130y2021ics0378426621000868.html | guidelines and code that filter problematic data and keep the security | Datastream international, daily and monthly | NOT USED (abstract depth; dated 2026-12-18, as the row above) - ~~shapes only: screen and keep the security, do not drop it~~ |
| A-/B (abstract) | Francis, Mubako & Olsen 2018, Accounting Research Journal 31(3), https://ideas.repec.org/a/eme/arjpps/arj-06-2016-0065.html | *"stand-alone share prices adjusted with CRSP adjustment factors are inaccurate"* with spin-offs and rights | CRSP | shapes only: non-split actions (DD 2019, WFAFY 2013 in §5) are a known error class |
| B (Alpaca sells brokerage and data) | Alpaca forum 2025-09-20, https://forum.alpaca.markets/t/incorrect-historical-data-of-stock-split-ratios/17839 | *"there is a systemic bug mixing up the split ratio whenever it was converted from a spin-off"*; ~~12 symbols~~ 18 symbols *(dated correction, 2026-12-21, session A7: the checker's re-fetch, R-CL1442-1-adjusted-split-break.refetch.json S04, counted 18; the row is B and shapes only, and a larger count only strengthens "systemic", so no decision moves)* | one vendor's split table | shapes: vendor split errors are systemic, not single |
| C (QuantConnect sells a platform; anecdote) | QuantConnect forum, https://www.quantconnect.com/forum/discussion/2096/splits-missing-from-data/p1 | *"this was fixed & was caused by some out of date data"* | undated | NOT USED (C) |
| A- (against; first pages read) | Akey, Robertson & Simutin, "Noisy Factors?", https://www.ecgi.global/sites/default/files/2026-08/5693_noisy_factors.pdf | *"factor returns differ substantially depending on when the data were downloaded"*; *"more recent vintages do not perform better"* | Fama-French factor files | yes, AGAINST O3: a newer or older vintage is not evidence of being right - our O3 found none clean anyway |
| A (against; snippet only) | Kothari, Sabino & Zach 2005, J. Accounting & Economics 39(1), https://ideas.repec.org/a/eee/jaecon/v39y2005i1p129-161.html | truncating extreme observations creates spurious predictability | long-horizon event returns | yes, AGAINST a return-outlier screen: a cut keyed on any large return would remove genuine returns. O2 keys on a vendor RECORD's date only, never on a return alone - pre-mortem (a) is this source's case and the gate plants it |
| - | Rosenberg & Houglet 1974; Bennin 1980; Courtenay & Keller 1994 | figures second-hand from search snippets | CRSP/Compustat, monthly | NOT USED (not fetched) |

**What the sources settle:** none measures an error rate for EODHD or any retail vendor's daily
split adjustment (unsourced); the error class is established (A, abstract depth; B systemic); the
accepted response is screening that keeps the security (A, shapes), never dropping it - which breaks
O1 a second time; vintages are not a quality ranking (A-) - O3 a second time. The detector the
vendor itself proposes (rebuild from raw close and the splits endpoint, B) fails on our store,
because the vendor rewrote the raw close too.

**Four-step: step 3 of 4**

## 7. Step 3 — the options refined from steps 1 and 2, and the recommendation

Steps 1 and 2 leave one option standing, refined against the sources:

- **O2′ - a declared cut keyed on the vendor's RECORD, never on a return alone.** For a daily series
  on the vendor's adjusted close, each split record's first bar on or after its date is read: the
  log move from the bar before, in the series' own robust sd over `SIGMA_BARS` (60) bars before it,
  sd floored at 1e-4 (chosen a priori: DPLM's flat 2000 stretch has sd 0). |z| >= `NOISE_K` (8) is a
  BREAK. The series is served from the NEWEST break's bar, and the reading - every break, its z,
  the bar served from - is returned beside it, never hidden (R-TB-4's own rule: the exclusion
  visible rather than silent). Both constants are `split_adjust`'s, ruled under F70; no new number
  but the floor.
  - Against Kothari et al. (A, against): the cut is keyed on the record's date, so a large return on
    any other day is never cut; on a split day the cost of a false cut is history, never a false
    return (pre-mortem (a), planted in the gate).
  - Against Ince & Porter / Landis & Skouras (A, shapes): the security is kept; only the history
    before the vendor's error is withheld.
  - What it does that the check does not require: it reads EVERY record of EVERY adjusted series
    (32 files today, not the one TECH file the row names), it also guards the intraday split
    WITNESS (a broken witness is the reason HEAD's TECH 1h reading decides ALREADY_ADJUSTED), and it
    states what it withheld.
- **Placement:** one module, `adaptive_apex/series/adjusted_breaks.py` (`read`, `cut`), applied at
  `market_data.split_adjustment`'s adjusted-daily branch (the `get_daily` path, today "Never
  touched"), at `series/adjusted_source.py` (the shared adjusted reader `held_book` and
  `family_scope` stand on) and at `split_records.adjusted_daily_witness`. The 30 modules and scripts
  that read the `_ohlcv.csv` adjusted column directly are NOT reached by this build: named as a
  limit and an owed census (pre-mortem (d)), not claimed covered.
- **Limits stated now:** a misdated record (pre-mortem (b)) is not read a bar away; a rescale at a
  date with no record (pre-mortem (c)) is not read; a split whose log ratio is under 8 sd of its
  series (1.1 at sd 0.02) is not a break by this reading.

**Recommendation (R-CL1442-1):** (a) build O2′ as above, PROVISIONAL until ruled; the cut changes
what readers are served (TECH.US daily from 2022-11-30; 32 files in all, median 30.1% of bars
withheld), which is why it is a ruling and not a fix. (b) the alternative: keep serving the vendor's
series and only declare the breaks (sidecar and health line), leaving every false return served.

## 8. Step 4a: pre-registration 1 (fixed before the gate runs on its seeds)

**Gate:** scripts/mc_r_cl1442_1_adjusted_breaks.py
at blob 1ca840599cd007ebbc7c0cddc44742372cc7c2e4
**Candidate:** research/cl1442/candidate_adjusted_breaks.py
at blob e3e4b5ba277125cae365a26649ea7c2461f577ee
**Seeds:** 20261214 and 20261215 (never run before this commit; the design run used seed 1 only), 200
worlds each. **Records:** artifacts/mc_r_cl1442_1/run1.json (20261214), run2.json (20261215).
**Deciding inputs:** C1, C2, C3, C4
**Criteria** (each scored per seed; both seeds must hold):
- **C1** CORRECT worlds: no cut, 0 of 200. Materiality: a false cut withholds history from a
  correct series; any one is material because it is decided on a record, not drawn noise.
- **C2** RAW (ratios 1.5, 2, 4, 10, 0.5), RESCALE (x16 on 4:1), TWO and FLAT worlds: CUT with
  served_from the record's bar (TWO: the newer record), 0 failures and 0 exceptions of 1,600.
  Materiality: one miss serves a false return of 40% to 1500%.
- **C3** every served series reads CLEAN when read again: 0 of 2,600. Materiality: a break left
  inside is the defect itself.
- **C4** NEWS worlds (record bar moves 4, 6, 10, 15 sd): CUT exactly when the realised |z| >= 8,
  0 disagreements of 800. This scores that the cost Kothari et al. name is the stated one and no
  wider; it does not claim a news day is never cut.
- **C5** MISDATE worlds: the cut rate is REPORTED, not scored (a stated limit, §7).
**Plants (design run, seed 1, 40 worlds; each RED on its criterion):** --plant no-floor C2 RED
(40 exceptions); --plant oldest C3 RED 40/40; --plant any-day C1 RED 31/40.
**Outcome rule:** all of C1-C4 GREEN on both seeds -> O2' is adopted as the recommendation of
R-CL1442-1 and built PROVISIONAL; any RED -> not adopted, nothing built, back to step 3 (dated).

*Dated amendment to pre-registration 1, 2026-12-14, before any run on its seeds (session A7):* the
commit route refused the gate as pinned (blob 1ca84059...) because its `--out` wrote a record
directly; the record write now goes through `gate_report.write_record`. No criterion, seed, world or
plant changes. The gate pinned is now
scripts/mc_r_cl1442_1_adjusted_breaks.py
at blob 49286d155a5c568f572581cf0806ffbafcb43878

## 9. Step 4b: results against pre-registration 1 at 43af6b04 (amended 3a18a373)

Gate scripts/mc_r_cl1442_1_adjusted_breaks.py at blob 49286d15 (commit 635323b8), 200 worlds per seed.
Records: artifacts/mc_r_cl1442_1/run1.json, artifacts/mc_r_cl1442_1/run2.json.

| Seed | C1 (correct, no cut) | C2 (breaks cut at the record) | C3 (served reads clean) | C4 (news: cut iff z >= 8) | C5 misdate cut (reported) | Verdict |
|---|---|---|---|---|---|---|
| 20261214 | 0 / 200 | 0 / 1600 | 0 / 2600 | 0 / 800 | 0 / 200 | GREEN |
| 20261215 | **1 / 200** | 0 / 1600 | 0 / 2600 | 0 / 800 | 0 / 200 | **RED** |

**Outcome (by the pre-registered rule): RED. O2′ is NOT adopted and nothing is built.** One correct
world on seed 20261215 carried a Student-t (3 df) move beyond 8 robust sd on the record's own bar
and was cut. That is Kothari et al.'s objection (§6) arriving at the record date itself: the design
run's `--plant any-day` showed 31 of 40 correct 600-bar series carry such a day somewhere, so about
one record in two hundred lands on one. The cost of that cut is withheld history, never a false
return, but C1 was pre-registered at zero and is not changed here (R3: nothing about the check is
changed to accommodate the build).

**What the result says about the gap (R3, a build that would not move the verdict is the finding):**
one adjusted series alone cannot tell a vendor break from a genuine move on the record's bar - TECH's
x16 is, byte for byte, "a correct 4:1 split plus a -93% session". A reading that separates them needs
a SECOND reference for the record day. Candidates for the dated return to step 3: (i) the cached
intraday series (raw 1h across 2022-11-30 moved 327.07 -> 82.09, the record's ratio and no more,
R-CL1114-1 §22), (ii) the kept vintages where they READ the record (§5: TECH's 2022 vintage did),
(iii) stating the false-cut rate as the option's cost and asking it as part of R-CL1442-1.
CL-1442 stays OPEN; no ask is raised until the note reads READY.

**Four-step: step 3 of 4, again (dated)**

## 10. Step 3 again: a second reference for the record's session, and the cost of the breaks none can read

*Dated return to step 3, 2026-12-18 (session A7), by section 8's outcome rule after section 9's RED.
Section 9 found the gap the first option did not close: one adjusted series cannot tell a vendor
break from a genuine move on the record's own bar. This section measures what a SECOND reference
for that session can separate on our stores, and prices what it cannot.*

**Measured** (derived from data, 2026-12-18, the live cache `data/cache`, `data/cache/splits`,
`data/cache/vintages/kept` and the cached `_1h` / `_15m` intraday files, read-only):
`research/cl1442/measure_second_reference.py` -> `measure_second_reference.out.json` / `.out.txt`
(every one of section 5's 51 breaks against three references), `measure_base_rate.py` ->
`measure_base_rate.out.json` / `.out.txt` (how often a non-record bar reads |z| >= 8), and
`measure_options_2.py` -> `measure_options_2.out.json` / `.out.txt` (the refined option, both arms,
on the 32 files). The refined reading is `research/cl1442/candidate_adjusted_breaks_2.py`.

**Three second references, each reusing a constant already ruled under F70** (e = -log(ratio), the
raw jump the record writes; m = the adjusted series' move on the record bar; sd = its robust sd):

- **K2 intraday** (the cached intraday series' last bar of each session; read only where |e| >=
  `WITNESS_MIN_LOG`, the witness's own floor): a correct adjusted daily agrees with one of the
  intraday's two states. `|m - (m_int - e)| <= WITNESS_TOL * |e|` (the ruled 25% share): the intraday
  is raw and the daily's move IS the session's move net of the split - **REFUTED**, a genuine return,
  served. `|m - m_int| <= WITNESS_TOL * |e|`: no decision, because "the intraday adjusted and the
  daily correct" and "both raw" are the same numbers. Neither: **CONFIRMED**.
- **K1 ratio**: `|e| >= NOISE_MIN_LOG` and `|m - e| <= RESID_K * sd` - split_adjust's noise rule,
  conditions 3-4, the raw split left inside. Planted on adjusted worlds under F70 (0 of 1,680
  touched, R-F70-1 RATIFIED, addendum 722); it decides here only where K2 did not.
- **K3 vintage**: a kept vintage holding the record bar and the bar before reads |z| < 8 there - the
  vendor's own earlier print of the session disagrees: **CONFIRMED**. A vintage that AGREES is not
  evidence of a genuine move: TECH's 1997 and 2000 breaks and DPLM's 2000 break stand in every
  vintage we hold (section 3, G3).
- Otherwise **UNREFERENCED**.

**What the references read on our stores** (51 breaks, 32 files): K1 confirms 10; K2 is readable on
3 (intraday starts in October 2020 for most symbols) and confirms 2 (TECH 2022-11-30, daily and ohlcv:
intraday raw -1.348 = the 4:1 plus +3.9%, daily -2.734) and REFUTES 1 (DIFTY 2025-10-02: intraday
raw -1.702 on a 5:1 is a -8.8% session, daily -13.1%, inside the 0.40 tolerance); K3 is readable on 7
and confirms 2 (TECH 2022 again). **12 CONFIRMED, 1 REFUTED, 38 UNREFERENCED.** Every file but TECH
carries at least one break no reference reads.

**The base rate that prices an unreferenced break.** Over 9,279,048 non-record bars of 1,409 adjusted
files, 38,713 read |z| >= 8: **0.42%** (1990s 0.71%, 2000s 0.34%, 2010s 0.35%, 2020s 0.40%). That is
an UPPER bound on the genuine rate (the non-record bars carry vendor errors no record names). At it,
section 5's 2,356 record readings would show at most about 9.8 genuine |z| >= 8 moves; 51 were
read. So at least about 41 of the 51 are vendor errors, and of the 38 UNREFERENCED at most about 9
are genuine. The unreferenced set is also visibly vendor-shaped: TECH 1997/2000 move 2e, AES 2000 3e,
SIVB 1998/2000 and EXPE 2011 move -e (a split applied backwards or twice); 1177.HK 2004/2009, PSKY
2006 and TYL 1990 sit 2.5-7 sd from e; VTR 2015 and DD 2019 are spin-off dates (Francis et al.'s
non-split class, section 6).

**The option refined: O2''**, the declared cut of O2', with each break judged against K2, K1, K3 in
that order (K2 first: a session-level reading outranks a shape coincidence). A REFUTED break is never
cut. Two arms for the UNREFERENCED:

- **O2''(a) cut CONFIRMED and UNREFERENCED, serve REFUTED.** On the stores: 31 of 32 files cut,
  median 29.95% of bars withheld, 0 breaks left in any served series; DIFTY is SPARED (O2' withheld
  92.6% of it for a genuine session). Its cost, stated: on a record bar with no reference, a genuine
  move of 8 robust sd is cut - at most about 9 of the 38 on our stores, and about 0.4% of correctly
  adjusted records with no reference (section 9's C1 RED is this cost, measured). The cost is history
  withheld and declared, never a return.
- **O2''(b) cut CONFIRMED only, serve the UNREFERENCED declared.** On the stores: 5 files cut, 28
  breaks served as market returns (AES 2000 -87%, SIVB 1998 +102% and 2000 +107%, EXPE 2011 -51%, TYL
  1990 -61%, ...), at least about 19 of them vendor errors by the base rate. Breaks on the case that
  raised the row: a false return is what the gap is.

**Pre-adoption break-test (the seven items):**
- *Reused holdout:* the gate for O2'' runs on seeds no design has seen (20261216, 20261217); seeds 1,
  20261214 and 20261215 are spent.
- *Hindsight labels:* every reference reads the record's own session (the intraday's last bar of that
  date and the one before; a vintage's print of the same two dates); the 0.42% base rate is a
  population figure used to PRICE the arms, never inside the reading.
- *Small N per cell:* K2 is readable on 3 of 51 breaks and K3 on 7. Their store evidence is thin, so
  their behaviour is pinned by planted worlds in the gate, not inferred from three cases.
- *Uncounted trials:* O2' (trial 1, RED) and O2''(a)/(b) (trial 2) are both on the record here.
- *Cost differences:* none in money; the cost is withheld history (a) or served false returns (b),
  both counted above.
- *A settled ruling it re-opens:* none. No ratio is applied to an adjusted series ("never touched",
  planted seed 739539, stands); the constants are split_adjust's, ruled under F70, and the build
  imports them rather than copying them.
- *An existing module it duplicates:* `split_adjust.read_record`'s witness reads the ADJUSTED daily
  against the intraday to decide the INTRADAY's state; K2 reads the same pair the other way round,
  deciding the DAILY's. One pair, two readings: the build reuses `WITNESS_TOL` and `WITNESS_MIN_LOG`
  and names the relation.

**Limits stated now:** a misdated record (pre-mortem (b)); a rescale at a date with no record
(pre-mortem (c)); a split under 8 sd of its series; K2 only where an intraday series holds both
sessions (from October 2020 for most `.US` symbols); the 30 direct readers of `_ohlcv.csv`'s adjusted
column are not reached by this build (pre-mortem (d), an owed census).

**Recommendation (R-CL1442-1, restated):** (a) build O2''(a), PROVISIONAL until ruled: a declared cut
at the newest break no second reference refutes. TECH.US is served from 2022-11-30 (confirmed by the
intraday and a kept vintage); 31 of 32 files are cut; DIFTY is served whole. (b) the alternative:
O2''(b), cutting only confirmed breaks and serving the 28 unreferenced as returns, declared.

**Four-step: step 4 of 4, again**

## 11. Step 4c: pre-registration 2 (fixed before the gate runs on its seeds)

**Gate:** scripts/mc_r_cl1442_2_adjusted_breaks.py
at blob 3c9de132551719d0899336c9e6d7b37a5875cc1b
**Candidate:** research/cl1442/candidate_adjusted_breaks_2.py
at blob 4f702725210cbe2d11bb23ec296a64b97ace5b1a
**Seeds:** 20261216 and 20261217 (never run before this commit; the design run used seed 1 only, and
seeds 20261214 and 20261215 are spent on pre-registration 1), 200 worlds each.
**Records:** artifacts/mc_r_cl1442_2/run1.json (20261216), artifacts/mc_r_cl1442_2/run2.json (20261217).
**Deciding inputs:** C1, C2, C3, C4, C6
**Worlds** (600 bars, record at bar 400, Student-t 3 df daily moves at sd 0.01-0.03, ratio drawn from
1.5, 2, 4, 10, 0.5; an intraday reference is session closes with timing noise N(0, 0.25 sd)): A-REF,
N-REF (record bar moves 4, 6, 10, 15 sd), A-NOREF, N-NOREF, A-ADJ (intraday adjusted), R-REF, R-ADJ,
R-NOREF (the split left inside), X-REF, X-VINT, X-NOREF (TECH's x16 on 4:1), T (two records), F (flat
before), M (misdated). Each is described in the gate's docstring.
**Criteria** (each scored per seed; both seeds must hold):
- **C1** A-REF and N-REF: no cut, 0 of 1,000. Materiality: a genuine move that a second reference
  refutes is exactly the case pre-registration 1 lost; one cut there is the defect O2'' exists to remove.
- **C2** R-REF, R-ADJ, R-NOREF, X-REF, X-VINT, X-NOREF, T, F: CUT with served_from the record's bar (T:
  the newer record), 0 failures and 0 exceptions of 1,600. Materiality: one miss serves a false
  return of 40% to 1500%.
- **C3** every served series (M excepted) reads with no CONFIRMED or UNREFERENCED break: 0 of 3,800.
  Materiality: a break left inside is the defect itself.
- **C4** A-NOREF, N-NOREF and A-ADJ: CUT exactly when the realised |z| >= 8, 0 disagreements of 1,200.
  This scores that arm (a)'s stated cost (an unreferenced genuine move of 8 robust sd is cut) is that
  cost and no wider. It does not claim such a day is never cut.
- **C6** the confirming reference is the planted one: X-REF and R-ADJ by the intraday, X-VINT by the
  vintage, R-NOREF by the ratio or UNREFERENCED (the bar's own move can put it beyond RESID_K sd of
  the ratio; it is still cut, scored in C2), 0 failures of 800. Materiality: a break confirmed by a
  reference the world does not carry is a reading that can confirm from nothing.
- **Reported, not scored:** M's cut rate (a stated limit, section 7); arm (b)'s unreferenced breaks
  served on the same worlds (its cost); K1's share of R-NOREF.
**Plants (design run, seed 1, 40 worlds; each RED on its criterion):** --plant no-k2: C1 RED (119
N-REF worlds cut), and C6 RED (R-ADJ, X-REF); --plant adj-refutes: C2 RED (R-REF 40/40); --plant
oldest: C3 RED (T 40/40), and C2 RED (T); --plant no-floor: C2 RED (F 40/40 raised). A plant may turn a
second criterion RED besides its own. Design run healthy: GREEN; M cut 0/40; arm (b) served 201
unreferenced breaks; K1 took 35 of 40 R-NOREF. *Before freezing, the design run changed one criterion:*
C6 first required R-NOREF's reference to be the ratio, and 5 of 40 healthy worlds read UNREFERENCED
(the session's own move put the bar beyond 2 sd of the ratio, the ruled K1 tolerance) and were
still cut. C6 was widened to that case before any pre-registered seed ran.
**Outcome rule:** C1, C2, C3, C4 and C6 GREEN on both seeds: O2''(a) is adopted as R-CL1442-1's
recommendation and built PROVISIONAL. Any RED: not adopted, nothing built, back to step 3 (dated).

## 12. Step 4d: results against pre-registration 2 at 5a0e77eb

Gate scripts/mc_r_cl1442_2_adjusted_breaks.py at blob 3c9de132 (commit af4479d8), 200 worlds per seed.
Records: artifacts/mc_r_cl1442_2/run1.json, artifacts/mc_r_cl1442_2/run2.json.

| Seed | C1 (refuted genuine moves, no cut) | C2 (breaks cut at the record) | C3 (served reads clean) | C4 (unreferenced: cut iff z >= 8) | C6 (the planted reference) | M cut (reported) | arm (b) served (reported) | Verdict |
|---|---|---|---|---|---|---|---|---|
| 20261216 | 0 / 1000 | 0 / 1600 | 0 / 3800 | 0 / 1200 | 0 / 800 | 0 / 200 | 1,056 | GREEN |
| 20261217 | 0 / 1000 | 0 / 1600 | 0 / 3800 | 0 / 1200 | **1 / 800** | 1 / 200 | 1,051 | **RED** |

**Outcome (by the pre-registered rule): RED. O2''(a) is NOT adopted on this pre-registration and
nothing is built.** The one failure is X-VINT world 168 on seed 20261217: the kept vintage, correct by
construction, itself carries a genuine +8.16 robust-sd move on the record's bar, so it does not read
quiet there and cannot confirm. The break read UNREFERENCED and was cut at the record's bar (C2 and C3
held on it). This is the same property the design run found in K1 (section 11's widened C6 clause),
and it holds for K3 for the same reason. C6 as registered required K3 to confirm anyway. That is a
criterion naming more than the reading can know, not a break served or a genuine move cut. It is
recorded and not re-scored. The mechanism criteria C1-C4 held on 7,600 scored readings per seed.

**Four-step: step 3 of 4, again (dated)**

## 13. Step 3 again: O2''(a) unchanged, K3's limit stated, and the property C6 is for

*Dated return to step 3, 2026-12-18 (session A7), by section 11's outcome rule after section 12's RED.*

Section 12 does not move the option. Its mechanism criteria held on both seeds. It does state a limit
of K3, measured: **a kept vintage cannot confirm a break on a session that genuinely moved 8 robust sd
or more.** The correct print of that session is itself beyond the line, so the vintage does not read
quiet. The break is then UNREFERENCED. Arm (a) cuts it at the record's bar, and arm (b) serves it. K1
has the same limit at its own tolerance (section 11). Both are carried into the build's docstring as
stated limits.

**What C6 is for, restated before the next pre-registration:** a break is never CONFIRMED by a
reference the world does not carry. Where the world does carry one, the break is confirmed by it, or
read UNREFERENCED when the session's genuine move hides the reference, and it is still cut at the
record's bar (C2). C6 as registered in section 11 checked only the first half for R-NOREF and X-VINT,
and only on the four kinds that carry a reference. Pre-registration 3 states the property on every
kind. That is WIDER coverage: every no-reference world (A-NOREF, N-NOREF, X-NOREF, T, F) is now also
scored on never being confirmed by the intraday or a vintage.

Trials counted: O2' (pre-registration 1, RED); O2''(a) (pre-registration 2, RED on C6 only);
O2''(a) unchanged (pre-registration 3). The recommendation is unchanged: R-CL1442-1 (a), O2''(a).

**Four-step: step 4 of 4, again**

## 14. Step 4e: pre-registration 3 (fixed before the gate runs on its seeds)

**Gate:** scripts/mc_r_cl1442_3_adjusted_breaks.py
at blob 5f39b17c9d941cd0a326462e771190ca710f0bd6
**Candidate:** research/cl1442/candidate_adjusted_breaks_2.py
at blob 4f702725210cbe2d11bb23ec296a64b97ace5b1a
**Seeds:** 20261218 and 20261219 (never run before this commit; seed 1 is the design seed; 20261214-17
are spent), 200 worlds each.
**Records:** artifacts/mc_r_cl1442_3/run1.json (20261218), artifacts/mc_r_cl1442_3/run2.json (20261219).
**Deciding inputs:** C1, C2, C3, C4, C6
**Worlds:** section 11's, unchanged (the gate is gate 2 with only C6 and one plant changed).
**Criteria:** C1, C2, C3 and C4 exactly as in section 11, with the same counts and materiality.
- **C6** on every world kind, 0 failures of 3,800: no break is confirmed "intraday" in a world with
  no intraday reference, or "vintage" in one with no vintage. Also: X-REF and R-ADJ are confirmed by
  the intraday; X-VINT by the vintage or UNREFERENCED; R-NOREF by the ratio or UNREFERENCED (section
  13). Materiality: a reading that confirms from a reference the world lacks can cut any series on
  nothing.
- **Reported, not scored:** M's cut rate; arm (b)'s unreferenced breaks served; K1's share of R-NOREF.
**Plants (design run, seed 1, 40 worlds; each RED on its criterion, a second criterion may also
RED):** no-k2: C1 RED (N-REF 119), C6 RED (R-ADJ, X-REF); adj-refutes: C2 RED (R-REF 40); oldest: C3
RED (T 40), C2 RED (T); no-floor: C2 RED (F 40 raised); phantom (new, for C6's new clause): C6 RED on
the no-reference worlds (N-NOREF 106, X-NOREF 40, F 39, T 11, A-NOREF 2) and R-NOREF 5. Healthy:
GREEN; M 0/40; arm (b) served 201; K1 35/40.
**Outcome rule:** C1, C2, C3, C4 and C6 GREEN on both seeds: O2''(a) is adopted as R-CL1442-1's
recommendation and built PROVISIONAL. Any RED: not adopted, nothing built, back to step 3 (dated).

## 15. Step 4f: results against pre-registration 3 at a26e9223

Gate scripts/mc_r_cl1442_3_adjusted_breaks.py at blob 5f39b17c (commit 8d6f1333), 200 worlds per seed.
Records: artifacts/mc_r_cl1442_3/run1.json, artifacts/mc_r_cl1442_3/run2.json.

| Seed | C1 | C2 | C3 | C4 | C6 | M cut (reported) | arm (b) served (reported) | K1 on R-NOREF | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 20261218 | 0 / 1000 | 0 / 1600 | 0 / 3800 | 0 / 1200 | 0 / 4000 | 0 / 200 | 1,060 | 176 / 200 | GREEN |
| 20261219 | 0 / 1000 | 0 / 1600 | 0 / 3800 | 0 / 1200 | 0 / 4000 | 0 / 200 | 1,040 | 182 / 200 | GREEN |

C6 scored 4,000 readings per seed, not the 3,800 section 14 wrote: the gate scores C6 on M's 200 worlds
too ("every world kind"), and section 14's count left M out. The clause is the one registered. The 200
extra readings only add coverage, and no M world failed.

**Outcome (by the pre-registered rule): GREEN. O2''(a) is adopted as R-CL1442-1's recommendation and
is built PROVISIONAL.** What the gate shows: every genuine move a second reference refutes is served
(C1, 2,000 worlds); every vendor break is cut at its record, whatever reference does or does not exist
(C2, 3,200); an unreferenced record is cut exactly when its reading crosses 8 sd, and never otherwise
(C4, 2,400); no reference is ever named that the world does not carry (C6, 8,000). Arm (b) would have
served about 1,050 unreferenced vendor breaks per seed on the same worlds. The misdated raw split is
never cut (0 of 400): that limit stands, as stated in section 7.

**Agreement:** the three legs agree that a cut keyed on the vendor's record, and judged against a
second reference for the session, removes the vendor's breaks without cutting what a reference
refutes. Code: HEAD serves 51 breaks on 32 files. Stores: 12 breaks confirmed, 1 refuted, 38 with no
reference. Research: ~~screen and keep the security (Ince & Porter; Landis & Skouras), and~~ never cut on
a return alone (Kothari et al.) *(dated 2026-12-18: the two struck sources were read at abstract
depth only and are NOT USED, section 6; the research leg rests on Kothari et al., Akey et al. and the
vendor's own methodology, B)*. They DISAGREE on one point, which is carried as the ruling's cost:
the research's objection to truncation applies, in a narrower form, to the 38 breaks no reference
reads. Arm (a) cuts those, and at most about 9 of them are genuine by the 0.42% base rate.

**Four-step: READY**

## 16. Step 4g: pre-registration 4 (fixed before the wrapper gate runs on its seeds)

*Why a fourth:* pre-registration 3 (a26e9223) declares deciding inputs, but its gate writes no o4e
`feasibility` block read before scoring (ask_readiness F2, R-CL951-1 o4e, ratified in addendum 1542).
So its GREEN results (section 15) cannot stand as the ruled step 4. Its text is not edited. This is
the same test, with the block, on fresh seeds. *Also dated 2026-12-18:* section 6's two abstract-depth
rows (Ince & Porter; Landis & Skouras) are marked NOT USED and struck where section 15 leaned on them
(ask_readiness Q1). No criterion rested on them.

**What is tested:** gate 3, unchanged, loaded by its blob from git by the wrapper. The wrapper adds the
feasibility block, computed from the world design alone before any world is scored, and turns the run
RED if the counts gate 3 scores differ from the counts declared.

The gate under test: scripts/mc_r_cl1442_3_adjusted_breaks.py
at blob 5f39b17c9d941cd0a326462e771190ca710f0bd6

The wrapper gate: scripts/mc_r_cl1442_4_adjusted_breaks.py
at blob 27fee8217005b072aaec49ce245f5c0f82175790

The candidate: research/cl1442/candidate_adjusted_breaks_2.py
at blob 4f702725210cbe2d11bb23ec296a64b97ace5b1a

**Seeds:** 20261220 (run 1) and 20261221 (run 2), 200 worlds each. No design or gate has run either;
seeds 1 and 20261214-20261219 are seen. **Records:** artifacts/mc_r_cl1442_4/run1.json,
artifacts/mc_r_cl1442_4/run2.json.
**Criteria:** section 14's, unchanged in text: C1, C2, C3, C4 as section 11, and C6 as section 14, on
1,000 / 1,600 / 3,800 / 1,200 / 4,000 readings per seed. These are the feasibility block's declared
counts, each with a minimum of 1 (the module's floor; no power floor is claimed). Reported, deciding
nothing: M's cut rate, arm (b)'s unreferenced breaks served, K1's share of R-NOREF.
**Prediction:** GREEN on both seeds; M 0 of 200; arm (b) about 1,050 per seed; K1 about 88%.
**Deciding inputs:** C1, C2, C3, C4, C6
**Outcome rule:** all five GREEN on both seeds and the block FEASIBLE: O2''(a) is adopted as R-CL1442-1's
recommendation and built PROVISIONAL. Any RED: not adopted, nothing built, back to step 3 (dated).

## 17. Step 4h: results against pre-registration 4 at 858d19dc

Wrapper scripts/mc_r_cl1442_4_adjusted_breaks.py at blob 27fee821 (commit 2f5236d7) over gate 3 at blob
5f39b17c, 200 worlds per seed. Records: artifacts/mc_r_cl1442_4/run1.json, artifacts/mc_r_cl1442_4/run2.json.
The feasibility block is FEASIBLE on both and was read before scoring. The scored counts equal the
declared ones (no count_mismatch).

| Seed | C1 | C2 | C3 | C4 | C6 | M cut (reported) | arm (b) served (reported) | K1 on R-NOREF | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 20261220 | 0 / 1000 | 0 / 1600 | 0 / 3800 | 0 / 1200 | 0 / 4000 | 0 / 200 | 1,060 | 178 / 200 | GREEN |
| 20261221 | 0 / 1000 | 0 / 1600 | 0 / 3800 | 0 / 1200 | 0 / 4000 | 1 / 200 | 1,057 | 176 / 200 | GREEN |

**Outcome (by the pre-registered rule): GREEN. O2''(a) is adopted as R-CL1442-1's recommendation
and built PROVISIONAL.** The prediction held except on M: 1 of 200 misdated worlds was cut on seed
20261221 where 0 was predicted. M is reported and decides nothing. A raw split one bar after the
record's date is still a stated miss (section 7), and the one cut is the record's own bar crossing 8
sd by its genuine move. The agreement line of section 15 stands with its dated correction.

**Four-step: READY**

*Dated note, 2026-12-22 (session A7, at amos-assistant's request). Hussain saved three of this note's sources that
the re-fetch read only in summary or not at all. Each was read IN FULL from a local copy, which is copyrighted and
cited by path and sha256 prefix, never committed. Each row's depth in step 2 is superseded as stated here:*
- *Kothari, Sabino & Zach (2005), JAE 39(1) 129-161: `C:\Users\info\OneDrive\READING LIST FOR EDGE\PRICE HISTORY\Implications-of-survival-and-data-trimming-for-t_2005_Journal-of-Accounting-.pdf`,
  sha256 f2e9b6cf6de4e70f, 33 pages. Was "snippet only"; read in full. Verbatim: "Active deletion arises when
  extreme observations are truncated by the researcher. Simulations demonstrate that data deletion induces a
  negative relation between future returns and ex ante information variables." and "deleting a small number of
  extreme observations creates an appearance of significant mispricing". The row's paraphrase holds, and so does
  its use (against a cut keyed on a return alone).*
- *Akey, Robertson & Simutin, "Noisy Factors?" (ECGI WP 920/2023, rev. July 2024): `C:\Users\info\OneDrive\READING LIST FOR EDGE\PRICE HISTORY\ssrn-3930228.pdf`, sha256
  e343fccf23c7eeaa, 82 pages. Was "first pages read"; read in full. Both quotes are verbatim ("factor returns differ
  substantially depending on when the data were downloaded"; "more recent vintages do not perform better").*
- *Francis, Mubako & Olsen (2018), ARJ 31(3): `C:\Users\info\OneDrive\READING LIST FOR EDGE\PRICE HISTORY\crsp data.pdf`, sha256 bcb55ad734271a61, 11 pages. Was
  "abstract"; read in full. The quote is verbatim, and its scope is wider than the row says: "inaccurate in the
  presence of property dividend, spin-off and rights offering events".*
*Nothing read moves step 3 or the recommendation O2''(a). The JAE 2005 issue's other articles in that folder are
not cited and were not used.*

## 18. Step 1 again: a new option, O-R (rebuild from the raw close and the records), broken alone on our stores

**Why a return.** Hussain saved EODHD's full methodology text (2026-12-22, read in section 19). It offers a fourth
route the earlier steps did not break as an option: *"Because raw OHLC is not rewritten for corporate actions, you can
also rebuild an as-of adjusted series yourself by applying only the splits and dividends with ex-dates on or before
each date."* Step 2 named it once, as a detector, and said it fails "because the vendor rewrote the raw close too",
without a measurement in its own step-1 commit. This section is that measurement. **O-R:** serve the adjusted
series rebuilt from the cached raw close and the cached split (and dividend) records, in place of the vendor's
adjusted_close, so no history is withheld. If it cures the breaks, the cut is unnecessary.

**Scripts and stores** (read-only, live main tree, 2026-12-22): `research/cl1442/measure_raw_rebuild.py` over every
`data/cache/*_ohlcv.csv` (raw close beside adjusted_close, 451 files) with its `data/cache/splits/*_splits.csv` (826
files); `research/cl1442/measure_rebuild_breaks.py` over the break list of section 10
(`research/cl1442/measure_second_reference.out.json`). Outputs beside each. Tolerance log 1.25 / 2 on the log step,
chosen a priori (half of Chou, Lee & Chen's 25% split rule of thumb, so a day's genuine move does not pass for a
split). **No dividend record is cached anywhere in `data/cache`**, so the dividend half of O-R cannot be measured on
this store at all; at a split record bar the dividend factor is about 1, so the split-only reading below is not
moved by that gap.

**1. Does the raw close carry each split as the methodology says?** 713 cached split records of 25% or more with
both bars in the raw series: **682 UNTOUCHED** (the raw close steps by the record's ratio), **6 REWRITTEN** (no step:
the raw close was rewritten across the split, so O-R would apply it twice: COST 1993, EXPE 2011, MDLZ 2012, ON 2014,
SMERY 2026, ASML 2012), **25 MISMATCH** (a step that is neither the ratio nor none: TECH 1997 x4.06 and 2000 x3.85 on
2:1 records, 2022 **x61.57 on a 4:1 record**; 1177_HK six records at about the ratio squared; TYL 1990 x7.71 on 3:1;
EQIX 2002, JCI 2007, FSV 2015 and others). **31 of 713 records (4.3%) contradict the vendor's own sentence on its
own data**, which is R4 (a): two owners disagree, and the disagreement is the finding.

**2. Does O-R cure the breaks this note exists for?** The 34 unique breaks of section 10 (23 stems):

| class | breaks | what it means |
|---|---|---|
| CURES | 2 | SCHP_SW 2002 (10:1, rebuilt step 1.057), BHP_US 1995 (1.1, rebuilt 1.102): the raw close agrees with the record, so the break was in adjusted_close only |
| INHERITS | 15 | the raw close carries the break: TECH 2022-11-30 rebuilt step **x15.39** (the x16, untouched by a rebuild), TECH 1997 and 2000 x2.03 and x1.93, 1177_HK seven bars x1.31 to x3.83, TYL x2.57, EXPE x2.05 (rewritten raw, rebuild doubles it), NTOIY, ORG, 009540_KO |
| NO_RAW | 17 | no raw close is cached for the stem (AES, AHCHY, AJG, APH, CSUAY, DD, DIFTY, DPLM, ETN, PSKY, SIVB, TMUS, VTR, WFAFY): nothing to rebuild from without a new fetch |

Of the four breaks a second reference CONFIRMED with a raw close cached (1177_HK x4 by K1, TECH 2022 by K2 and K3),
**O-R inherits all four**.

**What breaks O-R, alone.**
- **On the store it cures 2 of 34 breaks and inherits 15.** On TECH, the case this cluster was opened for, the
  rebuilt series still carries x15.4 across 2022-11-30. A rebuild is only as good as the raw close and the record it
  multiplies, and on our store the raw close is where most of the breaks live.
- **It needs data we do not hold.** No dividend record is cached, and 17 of the 34 breaks have no raw close at all.
  EODHD's own recipe needs every event from the start date to today (section 19); our splits cache cannot show it is
  complete, and the vendor keeps no history of a corrected record (*"A correction overwrites the existing record"*).
- **It inherits a wrong RECORD exactly as a wrong raw close.** The MISMATCH class cannot say which of the two is
  wrong (TECH x61.57 against 4:1 is either a x16 raw close or a 64:1 event recorded as 4:1). Databento's
  adjustment-factor page (section 19; not our vendor, read as evidence of how factor errors arise) names the
  mechanisms: a factor RESCINDED years after its ex-date, a factor of 1 that is a placeholder, and several options
  on one event of which only one applies. A rebuild applies whatever the list says on the day it is read.
- **Where it does cure (2 of 34), it is the better answer**: nothing is withheld, and the adjusted series is the
  vendor's own method on the vendor's own raw close. So O-R does not replace the cut, but it is a candidate
  COMPLEMENT: rebuild where the raw close agrees with the record, cut where it does not. That refinement belongs
  to step 3, after the sources.

**Four-step: step 1 of 4 (again, for O-R)**

## 19. Step 2 again: the vendor texts Hussain saved, quoted (for O-R)

Saved 2026-12-22 under `C:\Users\info\OneDrive\READING LIST FOR EDGE\Vendor\`, read in full here; cited by path and
sha256 prefix. Two are Hussain's pastes of a page's KEY CONTENT (said so in each file's header), not the page
verbatim, and are graded and used as such.

| Grade | Source | Read | Quote | Bears on |
|---|---|---|---|---|
| B (EODHD sells the data) | EODHD, "How our end-of-day data is built", https://eodhd.com/help/methodology; local `eodhd_methodology_2026-12-22.txt`, sha256 f00775687d934053 | full text as pasted | *"Because raw OHLC is not rewritten for corporate actions, you can also rebuild an as-of adjusted series yourself by applying only the splits and dividends with ex-dates on or before each date."*; *"Previously published bars, splits and dividends can be corrected, and there is no fixed correction window."*; *"A correction overwrites the existing record, and change timestamps are not stored."* | O-R's premise, and that a corrected record or bar leaves no trace |
| B (EODHD sells the data) | EODHD, "Adjusted close and close: what's the difference", https://eodhd.com/financial-academy/financial-faq/adjusted-close-and-close-whats-the-difference; local `eodhd_adjusted_close_vs_close_2026-12-22.txt`, sha256 0dbc98a2c4932212 | key content as pasted | *"close: the actual last traded price of the day; never changes after the fact."*; the page's rebuild of AAPL 2020-01-01 to 2026-11-04, 1,720 days, *"largest absolute difference 0.0000"*; its caveat, *"request the events from that start date up to today, because every later split and dividend also changes earlier adjusted prices."* | O-R's recipe, and that it needs every event to today |
| B (Databento sells the data; not an AMOS vendor) | Databento, "Adjustment factors", https://databento.com/docs/datasets/adjustment-factors; local `databento_adjustment_factors_2026-12-22.txt`, sha256 c9831dd5843a5e4e | key content as pasted | *"Rescinded adjustments can happen years after the ex_date."*; *"Never apply multiple adjustments with the same ex_date, event_id and different options."*; a factor of 1 may be *"a DEFAULT placeholder when a factor could not be calculated"* | How a factor list goes wrong: what a rebuild inherits |

**What the sources say, reconciled with the store (section 18).**
- **The two EODHD pages disagree with each other.** One says the raw close *"never changes after the fact"*, the
  other that *"previously published bars ... can be corrected"* with no window and no trace. **Our store sides with
  the second.** 31 of 713 split records show a raw close that does not carry its split as stated (6 rewritten, 25
  neither), and CL-1500 measured closed BTC bars restated by 11% the next day. Under R4 (a) the contradiction is
  the finding: the premise O-R rests on ("raw OHLC is not rewritten") does not hold on 4.3% of our split records,
  and those are where the breaks live (section 18: 15 of the 17 measurable breaks are inherited).
- **The recipe is exact where its inputs are right.** AAPL's 0.0000 difference is one stock with clean records. It
  is consistent with our 2 CURES and says nothing about the 15 INHERITS.
- **It needs inputs we do not hold:** every dividend (none cached) and every event to today (the splits cache
  cannot show it is complete, and a correction leaves no trace).
- **A rebuild multiplies whatever the factor list says on the day it is read** (Databento: rescinds years later,
  placeholders, competing options). It moves the error from adjusted_close into the record list, and does not
  remove it.

**Four-step: step 2 of 4 (again, for O-R)**

## 20. Step 3 again: O-R refined against the store, and the recommendation restated

**O-R alone is not adopted.** On our store it cures 2 of the 34 breaks and inherits 15 (section 18), and the
premise it rests on is contradicted by the vendor's own other page and by 4.3% of our split records (section 19).
On TECH, the case this cluster exists for, the rebuilt series still steps x15.4 across 2022-11-30.

**Refined: O-R as a COMPLEMENT to O2''(a) (named O2''(a)+R).** Where a break's raw close agrees with its record
(the CURES class), serve the rebuilt series instead of the cut, so nothing is withheld. Everywhere else, the cut as
before. Broken here on its own terms:
- **It changes the served field.** With no dividend record cached, the rebuild is split-only, while the leg declares
  `adjusted_close` (splits AND dividends). Serving a split-only series under that name mixes two methods in one
  series, which the vendor itself warns against (section 19: *"check the method before you combine data from two
  sources"*). Making it honest needs every dividend for the stem fetched to today: a new vendor data dependency,
  with its own row and ruling, not a refinement of this one.
- **It reaches 2 of 34 breaks (6%)** on this store, and the case it cannot reach is the one that matters.
- **It re-opens nothing settled.** S5-C (R-F70-S4-S5) would read a rebuilt series as "a ratio applied", which is
  a further §46.3 question of its own.
So O2''(a)+R is NAMED for the ruling as a follow-up that becomes possible once dividend records are fetched, and is
**not recommended now.**

**What section 19 adds to O2''(a) without changing it:** the vendor confirms that corrections overwrite with no
trace. That is the reason O2''(a) keys a cut on a SECOND reference (the intraday series, a kept vintage), never on
the vendor's own record list alone, and it is the vendor-side mechanism behind CL-1500 (BTC restated next day).

**Recommendation, restated, unchanged:** adopt **O2''(a)** as built PROVISIONAL (c02ff031, `CUT_SERVED` off until
the S5 §46.3 ruling). O-R is not adopted. O2''(a)+R is named as a follow-up gated on a dividend fetch, with its own
row.

**Four-step: step 3 of 4 (restated after O-R)**

*Dated note, 2026-12-22 (session A7; standing rule of addendum 1833, full text only): the Alpaca forum thread
https://forum.alpaca.markets/t/incorrect-historical-data-of-stock-split-ratios/17839 was fetched RAW
(https://forum.alpaca.markets/raw/17839, 8,408 bytes, sha256 16f5d4e7a8f95969) and read in full. The quotes this
note carries from it are verbatim. Its scope is narrower than "18 symbols wrong": 18 symbols were REPORTED (22
lines), and Alpaca's staff reply of 2025-09-24 fixed 14 of them (APD, CAG, DHR, DXC, FMC, HLT, HPE, HSIC, JCI, MET,
VAR, VFC, VNO, XRX) and explained 4 as not errors (DD traded as DWDP, DELL had no earlier data, GE's split was
already held, IR's split adjusts a merger). The source still shows that a vendor's split record can be wrong and is
then overwritten (the spin-off-as-split bug, confirmed by the vendor), so no decision moves.*
