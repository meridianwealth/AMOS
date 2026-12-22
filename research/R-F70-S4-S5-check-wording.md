# R-F70-S4-S5 — two §46.3 check changes to `scripts/mc_f70_data_acts.py`: S4's intraday clause and S5's ".US DAILY never touched"

*Session A7, F70-DATA-GAP-OPEN-ITEMS, 2026-12-21. Asked by amos-assistant the same day: each check change
rides on a READY build ruling (R-CL1114-1, R-CL1442-1) but is its own §46.3 act, with its own evidence,
never taken in a build's act (R3). This note runs the four steps for both. It changes no check.*

**The two checks, verbatim from the gate's docstring (`scripts/mc_f70_data_acts.py`, at 23ba363d):**

- **S4:** *"where the noise rule alone decides (daily, or a factor too small for the witness), a raw
  split DEEP under the noise line (nominal z under a quarter of NOISE_K: two deviations, which no data
  separate from noise) is never applied at a guess; the series comes back unchanged."*
- **S5:** *"the data layer: no record file -> the raw series, a corrupt record file -> the raw series and
  no exception, a confirmed record -> adjusted; and a .US DAILY series (the vendor's adjusted close) is
  never touched."* In code (`part_s5`), the last clause is `md._split_adjusted("PLANT.US", series) ==
  series`: byte-identity.

**Why each is in question.** S4's scope names "a factor too small for the witness"
(|log ratio| < `WITNESS_MIN_LOG`) as a place the noise rule ALONE decides. Round 5d's located witness
step (built behind `LOCATED_STEP = False`, 6ffc3806, R-CL1114-1) is a witness reading of exactly those
factors, so the premise moves under the build; with the step on, S4 is RED. S5's last clause guards
seed 739539 (a ratio applied to an adjusted daily writes a false jump). The CL-1442 cut (built behind
`CUT_SERVED = False`, c02ff031, R-CL1442-1) applies no ratio but withholds history, which is not
byte-identity; with the cut served, S5 is RED (10 of 11 invariants, seed 20261013).

**Simulation leg:** scripts/mc_f70_data_acts.py (the gate whose two checks are under test; the wording gate that scores them is committed alone after this note's pre-registration)

**Basis carried in** (graded and re-fetched in research/R-CL1114-1-located-witness.md section 2, quoted
here, not re-read; this note's own sources are step 2):

| Grade | Source | URL | Read | Quote |
|---|---|---|---|---|
| B | EODHD, Intraday API documentation (EODHD sells the data) | https://eodhd.com/financial-apis/intraday-historical-data-api | full page (CL-1114 note) | *"EODHD does not retroactively adjust historical intraday prices for later stock splits or dividends"* |
| B | EODHD, EOD API documentation (EODHD sells the data) | https://eodhd.com/financial-apis/api-for-historical-data-and-volumes | full page (CL-1114 note) | *"adjusted for both splits and dividends"* |

## 1. Step 1: every option broken alone on our stores

Every figure below is measured on this tree's code (23ba363d) against the live cache, read-only, or read
from records already committed, each named.

### S4

**Options.**
- **S4-A, keep.** Small intraday factors are never applied, whoever decides.
- **S4-B, narrow to "where no witness reading decides"**, and a factor a witness reading decides must
  be applied exactly (S1's standard carried to it).
- **S4-C, drop the intraday clause.** S4 covers daily series only.

**On the live store** (`research/s4s5/measure_s4_live.py` over round 5d's live reading,
`research/cl1114/measure_o5d.out.json`: 738 intraday series, 34 records the step applies). **29 of the
34 are inside S4's scope** (|log ratio| < 0.1: ratios 1.1 x8, 1.04 x4, 1.05 x4, 1.025 x2, 1.021 x2,
1.061 x2, 0.9535 x2, 1.046 x2, 1.048 x2, 1.02 x1). On HEAD all 29 read UNDISCRIMINATED by the noise
rule and are served raw. Round 5d moved no other value on any of the 738 series (`moved` 0).
- **S4-A** bars all 29: the step is barred from nearly every record it exists to fix.
- **S4-B** lets the 29 through when each is decided by the witness step and exact. It also lets
  through anything else a witness reading decides at those factors, which is where it breaks (below).
- **S4-C** lets the 29 through and drops the bar on a small intraday factor whatever decides it,
  including a guess by the noise rule. That is the failure S4 was written to catch.

**On the planted worlds** (records already committed, not re-run here):
- `mc_f70_data_acts.py` S4 with round 5d on, seeds 20261223 and 20261224 (research/R-CL1114-1-located-witness.md
  section 29): 54 of 150 small-split rows each are APPLIED, and every one is exact
  (`research/cl1114/read_s4_exact_run78.out.txt`). S4-A reds all 54. S4-B and S4-C pass them.
- **W3** in the same gate runs: a series that is split-adjusted but NOT dividend-adjusted, carrying a
  cash dividend of about |e| on one record. **Up to 108 of 200 worlds are step-applied at ratios
  1.02-1.1** (both runs), and 0-1 at 1.2 and above. Each is a WRONG application: the step reads the
  dividend as the split. S4-A bars them. **S4-B lets them through** whenever the witness step decides
  them and the applied factor is the record's own (the "exact" test reads the record, not the truth).
  S4-C lets them through too. The vendor states intraday is never adjusted, and the live cache holds no
  such series (CL-1114 note, sections 5 and 7), so on today's store W3 is a stated limit, not an
  observed failure.

**What breaks.** S4-A is the status quo and is broken by the 29 live records it would keep raw. S4-C is
broken by its own purpose: it drops the noise-rule bar. S4-B survives the live store but, worded as
"exact against the record", cannot tell a W3 dividend from a split. A wording that keeps S4's bar
wherever the witness itself could be a dividend-only move (|e| near a dividend's size) is needed, or
S4-B carries W3 as its declared residual.

### S5

**Options.**
- **S5-A, keep.** A `.US` adjusted daily is served byte-identical.
- **S5-B, "no ratio applied".** Every served row is a row the vendor served (a subset), so no
  value is ever rescaled.
- **S5-C, S5-B plus "a withheld prefix is declared, and cut only at a split record's bar".** The
  reader's record names the break, its z, its state and its reference, and the first served bar is a
  record's bar.

**On the live store** (`research/s4s5/measure_s5_live.py`, `adjusted_source.resolve` over 826 stems with
a split file, the cut switch read both ways; output `research/s4s5/measure_s5_live.out.json`):
27 stems break and 26 are cut.
- **S5-A reds all 26** (none byte-identical).
- **S5-B passes all 26** (every served row is a vendor row).
- **S5-C passes all 26** (each is declared and cut at a record's bar).

**What each would let through.** Of the 26 cuts, **20 rest on an UNREFERENCED break**: no second
reference on our side confirms the vendor error. 3 are confirmed by the ratio, 2 by a kept vintage and
1 by the intraday series. Under S5-B or S5-C, an unreferenced cut is served. That costs withheld
history, never a false return: the CL-1442 note's arm (a) versus (b), a question for R-CL1442-1, not
for S5. Planted cases, to be scored in the gate:
- **P739539**, a ratio applied to a `.US` adjusted daily: all three wordings catch it (values rescaled).
- **A cut at a NON-record bar**: S5-A and S5-C catch it; **S5-B misses it**.
- **An undeclared cut**: S5-A and S5-C catch it; **S5-B misses it**.
- **The CL-1442 cut, healthy**: S5-A raises a false alarm; S5-B and S5-C pass it.

**What breaks.** S5-A cannot coexist with any served cut. S5-B is broken by two plants it cannot see.
S5-C survives the live store and every plant named here.

**Four-step: step 1 of 4**


## 2. Step 2: sources, fetched and quoted

Fetched 2026-12-21 by a research leg of this session; depth stated per row. Abstract-only or unread
sources decide nothing and are marked NOT USED.

| Grade | Source | Depth | Quote | Scope | Used |
|---|---|---|---|---|---|
| B | CRSP, *Data Description Guide*, ch. 4, "Factor to Adjust Price", pp. 61-62 (2008), https://leiq.bus.umich.edu/docs/crsp_factor_adjustment.pdf (CRSP sells the database) | full text | *"For stock dividends and splits, Factor to Adjust Price is the number of additional shares per old share issued"*; *"For ordinary cash dividends or partial liquidating payments, Factor to Adjust Price is set to zero."* | a definition, no accuracy claim; legacy guide; no size floor stated | yes |
| A | Chou, Lee & Chen (2005), "The Market Reaction Around Ex-Dates of Stock Splits Before and After Decimalization", *Review of Pacific Basin Financial Markets and Policies* 8(2), 201-216, https://scholars.lib.ntu.edu.tw/bitstreams/c9e51ea8-9894-4182-bdaa-b5d061daa5ab/download | full text | *"the ex-day abnormal returns are closer to zero"*; *"researchers ... have adopted a rule of thumb classifying all distributions of 25% or more as stock splits."* | 724 NYSE splits of 25% or more, daily closes, means only (+0.84%, +0.52%, +0.25% by tick era); nothing on 1.02-1.10 | yes |
| B | Databento, "Adjustment factors", https://databento.com/docs/datasets/adjustment-factors (Databento sells market data) | full page | *"Multiply all historical prices, up to but not including the `ex_date`, by the `factor`."* | bonus and scrip issues carried as price factors, cash dividends a separate opt-in type; no size threshold, no accuracy claim | yes |
| C | Alpaca community forum, "Incorrect historical data of stock split ratios" (2025-09-20, staff reply 2025-09-24), https://forum.alpaca.markets/t/incorrect-historical-data-of-stock-split-ratios/17839 (Alpaca sells brokerage and data) | full thread | *"Falsely use the number of shares of spin-off as split ratio on 2016-10-03. The adjustment factor should be 1.081"* | one vendor, US, anecdote; argues the other way: small recorded factors can be wrong | shapes only |
| A | Ince & Porter (2006), "Individual Equity Return Data From Thomson Datastream: Handle With Care!", *Journal of Financial Research* 29(4), 463-479, https://ideas.repec.org/a/bla/jfnres/v29y2006i4p463-479.html | abstract-only | *"We document important issues of coverage, classification, and data integrity"* | abstract-only | NOT USED |
| E | Cho & Yang (2017), "Can Trading Restrictions Explain the Performance of Free-Bonus Issues?", *Asian Review of Financial Research* 30(4), https://www.earticle.net/Article/A314020 | abstract-only | *"We find positive abnormal returns around both announcement date and ex-date"* | abstract-only; Korea | NOT USED |
| E | Park & Park (2009), "The Behavior of Stock Prices on Ex-Dividend Day in Korea", *Korean Journal of Financial Management* 26(1), https://koreascience.kr/article/JAKO200920149325770.page?lang=ko | abstract-only | *"it does not fall as much as the current dividend per share since 2001."* | abstract-only; cash dividends | NOT USED |
| A | Grinblatt, Masulis & Titman (1984), *Journal of Financial Economics* 13(4), 461-490; Eades, Hess & Kim (1984), *JFE* 13(1), 3-34 | not reached (403/404) | none | unread | NOT USED |

**What the sources say for S4.** A small stock distribution is a price factor exactly as a split is (CRSP,
Databento): applying a 1.02-1.10 record is the correct target, not a guess to bar on principle. But the
ex-date step equals the factor only on average, and only measured for factors of 1.25 or more
(Chou et al.: ~~mean residual +0.25% to +0.84%~~ *(dated 2026-12-22, read in full from Hussain's saved copy,
sha256 3cee9f162e634c8a: the paper's own words are "the ex-day mean raw returns are 0.84% in the 1/8th era and
0.52% in the 1/16th era, respectively, and both are significant", and in the decimal era "0.25%, which is smaller
and insignificant"; its raw return is P_t(1 + f)/P_{t-1} - 1, the return after the split factor, so "residual"
was our word for it, not theirs, and the decimal-era figure is not significant. The point it carried stands: the
ex-date step equals the factor only on average, measured on distributions of 25% or more)*); at a 2-5% factor that residual is a large share of the
step, and a cash dividend is a downward step of the same size that CRSP sets to factor zero. So **a
price step alone cannot separate a small split from a dividend**: S4's premise ("no data separate it from
noise") stands wherever the only data is the step, and a WITNESS that is itself dividend-adjusted (the
vendor's adjusted daily, *"adjusted for both splits and dividends"*) does not add the missing
information. That is W3, from the literature's side. Against: recorded factors can themselves be wrong
(Alpaca, C, shapes only), so a record is not self-confirming either.

**What the sources say for S5.** Nothing external bears on whether a cut series is "touched": S5 is our
own invariant, and its question is what it must catch (seed 739539: a rescale), which step 1 measured.

**Four-step: step 2 of 4**


## 3. Step 3: the options refined, and the recommendation

**S4, refined: S4-B′.** Step 1 broke S4-A on the live store (it bars 29 of the 34 records the step fixes)
and S4-C on its own purpose (it drops the bar on a guess). Step 2 says a price step alone cannot tell a
small split from a dividend, so the bar must stay wherever the noise rule alone decides. A witness reading
adds information only where the witness and the series differ in kind: a raw intraday series beside the
vendor's adjusted daily. S4-B′, worded:

> *where the noise rule alone decides (daily, or a factor too small for the witness to read), a raw split
> DEEP under the noise line is never applied at a guess; where a witness reading decides a factor that
> small, it is applied only exactly (S1's standard), and a series whose own basis could carry a dividend
> of that size (split-adjusted but not dividend-adjusted, W3) is REPORTED, deciding nothing, as a stated
> limit.*

W3 is reported, not gated, because its premise (an intraday series that is split-adjusted but not
dividend-adjusted) is one the vendor says it never serves (*"does not retroactively adjust historical
intraday prices for later stock splits or dividends"*) and the live cache holds none (CL-1114 note,
sections 5 and 7). If such a series ever appears, the report names it; that is the limit, carried.

**S5, refined: S5-C.** Step 1 broke S5-A (it reds every served cut) and S5-B (it misses a cut at a
non-record bar and an undeclared cut). S5-C, worded:

> *a .US DAILY series (the vendor's adjusted close) is never RESCALED: every served row is a row the
> vendor served; where history is withheld, the cut is at a split record's bar and the reader's record
> declares it (the break, its z, its state and its reference).*

Seed 739539's plant (a rescale) stays RED under it.

**Recommendation.** Adopt **S4-B′** and **S5-C**, each as its own §46.3 repair, each landing only with
the build ruling it rides on (S4-B′ with R-CL1114-1, which turns `LOCATED_STEP` on; S5-C with
R-CL1442-1, which turns `CUT_SERVED` on). The alternative for each is to keep the check as it is
(S4-A, S5-A) and leave the build switched off, with the gap stated. Neither wording moves a number: both
restate what each check is for, as measured in step 1.

**Four-step: step 3 of 4**


## 4. Step 4a: pre-registration 1 (fixed before the gate runs on its seeds)

**Gate:** scripts/mc_f70_s4s5_wording.py (committed alone after this section)
**Gate under test:** scripts/mc_f70_data_acts.py
at blob 347cf28c63f46ee3fdfbcef0fe79dc7640712690
**Seeds:** 20270201 and 20270202, one run each, records artifacts/mc_f70_s4s5/run1.json and run2.json.
**Seeds already seen (design only, never scored):** 20261013.

**What the gate does.** Each wording is a predicate, scored on arms that run the production code in
their own processes. The S4 arms use `part_s` of the gate under test, with each reading's decider
captured: `s4_on` (LOCATED_STEP on), `s4_off` (off, the code as it runs), `s4_guess` (on, with the noise
rule's line and floor removed, NOISE_K = 0 and NOISE_MIN_LOG = 0) and `s4_inexact` (on, every
witness-step application 1% off the truth). The S5 arms use 100 planted `.US` adjusted dailies a seed.
Each carries a 4:1 record with the vendor's x4 left before it, plus a clean twin. They are served
through `market_data._split_adjusted` and declared through `adjusted_source.resolve`: `s5_on`
(CUT_SERVED on), `s5_off`, `s5_rescale` (the prefix rescaled, seed 739539's shape), `s5_offrecord`
(the cut served 5 bars late) and `s5_undeclared` (the reader's record carries no break). The
`feasibility` block (o4e) is computed from the design before any arm runs.

**Deciding inputs:** C1, C2, C3, C4

**Criteria (each must hold on both seeds):**
- **C1:** S4-B′ reads GREEN on `s4_on` and on `s4_off`.
- **C2:** S4-B′ reads RED on `s4_guess` and on `s4_inexact`.
- **C3:** S5-C reads GREEN on `s5_on` and on `s5_off`.
- **C4:** S5-C reads RED on `s5_rescale`, on `s5_offrecord` and on `s5_undeclared`.
- **Starvation:** the run is RED if any arm scores no small S4 row, if `s4_on` has no witness-decided
  application, or if `s5_on` cuts nothing.

**Outcome rule.** GREEN on both seeds: S4-B′ and S5-C are recommended as the §46.3 repairs, as in step 3.
RED on any criterion: the wording that failed goes back to step 3, with the failing arm named. Nothing
is moved to make a criterion pass.

**Reported, deciding nothing:** S4-A, S4-C, S5-A and S5-B on every arm, and each arm's counts.

**Prediction:** C1-C4 PASS on both seeds. S4-A RED on `s4_on` and S5-A RED on `s5_on` (step 1's breaks).
S5-B GREEN on `s5_offrecord` and `s5_undeclared` (the two plants it misses).

**A finding from the design run (seed 20261013, not scored).** The gate under test's own plant
`--plant guess_small` (NOISE_K = 0) turns S4 RED only by emptying S4's scope. Its scope is
`z_nominal < 0.25 * NOISE_K`, which selects nothing at 0, and `len(small) > 0` then fails. The noise
rule still applies nothing small, because condition 3 refuses |e| < NOISE_MIN_LOG on its own (0 of
150 small rows applied under that plant). So S4's RED plant never exercises S4's catch. This gate's
`s4_guess` lifts both. It is a defect in the existing gate and is logged through the door, not changed
here.


## 5. Step 4b: pre-registration 2 (fixed before the gate runs on its seeds)

*Why a second one, before any seed is scored:* the gate's commit, e917e772, also carries
`adaptive_apex/governance/gate_report.py`. The commit route refuses the gate's planted-cache writes unless
their `NON_RECORD_SITES` declaration lands in the same commit. That breaks this note's own obligation
that a gate is committed carrying nothing but gate scripts. The gate is unchanged; it is now the
existing gate under test, pinned by blob, and a wrapper that loads it at that blob is committed alone.
No seed has been run against pre-registration 1.

**Gate:** scripts/mc_f70_s4s5_wording_2.py (the wrapper, committed alone after this section)
**Gate under test:** scripts/mc_f70_s4s5_wording.py
at blob d233e98409afe814fc12ddabe7bf8d5252040f30
**Gate under test:** scripts/mc_f70_data_acts.py
at blob 347cf28c63f46ee3fdfbcef0fe79dc7640712690
**Seeds:** 20270201 and 20270202, one run each, records artifacts/mc_f70_s4s5/run1.json and run2.json
(neither run under pre-registration 1).
**Seeds already seen (design only, never scored):** 20261013.

**Deciding inputs:** C1, C2, C3, C4

**Criteria, restated verbatim from pre-registration 1 (836c0f68), nothing moved:**
- **C1:** S4-B′ reads GREEN on `s4_on` and on `s4_off`.
- **C2:** S4-B′ reads RED on `s4_guess` and on `s4_inexact`.
- **C3:** S5-C reads GREEN on `s5_on` and on `s5_off`.
- **C4:** S5-C reads RED on `s5_rescale`, on `s5_offrecord` and on `s5_undeclared`.
- **Starvation:** the run is RED if any arm scores no small S4 row, if `s4_on` has no witness-decided
  application, or if `s5_on` cuts nothing.

**Outcome rule, reported items and prediction:** as pre-registration 1, unchanged. The wrapper adds one
check: the gate under test is read at the pinned blob, and the record carries both blobs.


## 6. Step 4c: results against pre-registration 2 at dd5793ef

Wrapper scripts/mc_f70_s4s5_wording_2.py (commit 9c3f065d) over the wording gate at blob d233e984,
with mc_f70_data_acts.py read at blob 347cf28c on both runs. Records: artifacts/mc_f70_s4s5/run1.json,
artifacts/mc_f70_s4s5/run2.json. Feasibility FEASIBLE on both, read before scoring; nothing starved
(150 small S4 rows on every arm, 54 witness-decided applications on `s4_on`, 100 cuts on `s5_on`).

| Criterion | Seed 20270201 | Seed 20270202 |
|---|---|---|
| C1 S4-B′ GREEN on s4_on, s4_off | PASS | PASS |
| C2 S4-B′ RED on s4_guess, s4_inexact | PASS (147 and 54 small applies; 63 and 54 inexact) | PASS (140 and 54; 68 and 54) |
| C3 S5-C GREEN on s5_on, s5_off | PASS (100 cuts, each at the record's bar, declared) | PASS |
| C4 S5-C RED on s5_rescale, s5_offrecord, s5_undeclared | PASS | PASS |

Outcome (by the pre-registered rule): GREEN.

**Reported, deciding nothing (as predicted):** S4-A RED on `s4_on` (the 54 exact witness applications)
and GREEN on `s4_off`; S4-C GREEN on `s4_inexact`, missing the inexact plant at intraday factors; S5-A RED on
`s5_on`, GREEN on `s5_off`; S5-B GREEN on `s5_offrecord` and `s5_undeclared`, the two plants it misses.

**Recommendation, unchanged from step 3:** adopt S4-B′ and S5-C as §46.3 repairs, each landing with
the build ruling it rides on (S4-B′ with R-CL1114-1, S5-C with R-CL1442-1). W3 stays a stated limit,
reported, as step 3 wrote it.

**Agreement:** the three legs agree. The store (step 1: 29 live records S4-A bars, 26 live cuts S5-A
reds), the sources (step 2: a small stock distribution is a price factor; a price step alone cannot
separate it from a dividend, so the noise-only bar stays) and the planted worlds (this section) all
point to S4-B′ and S5-C. They disagree on W3 only. The literature says a dividend-sized step is
ambiguous; the store holds no series where that ambiguity reaches the witness. It is carried as a
limit, not settled.

**Four-step: READY**

*Dated note, 2026-12-22 (session A7, at amos-assistant's request; Hussain saved the two papers this note's
re-fetch could not read). Both were read IN FULL from local copies, which are copyrighted and are cited by path
and sha256 prefix, never committed:*
- *Chou, Lee & Chen (2005): `C:\Users\info\OneDrive\READING LIST FOR EDGE\PRICE HISTORY\19.pdf`, sha256 3cee9f162e634c8a, 16 pages. Both quotes in step 2 are verbatim
  (*"the ex-day abnormal returns are closer to zero"*; *"have adopted a rule of thumb classifying all distributions
  of 25% or more as stock splits"*), as is the 724-split sample. One correction, struck in step 2: the +0.84 / +0.52
  / +0.25% figures are the paper's split-adjusted "raw returns", and the decimal-era one is insignificant.*
- *CRSP Data Description Guide, ch. 4 "Factor to Adjust Price": `C:\Users\info\OneDrive\READING LIST FOR EDGE\PRICE HISTORY\crsp_factor_adjustment.pdf`, sha256
  74cf4d6ffc823f93, 2 pages. Both quotes in step 2 are verbatim.*
*Nothing read moves step 3: S4-B′ and S5-C stand as recommended. The re-fetch rows keep their URLs, which a
web-only checker still cannot read; this note is the full-text record of both.*

*Dated note, 2026-12-22 (session A7; standing rule of addendum 1833, full text only): the Alpaca forum thread
https://forum.alpaca.markets/t/incorrect-historical-data-of-stock-split-ratios/17839 was fetched RAW
(https://forum.alpaca.markets/raw/17839, 8,408 bytes, sha256 16f5d4e7a8f95969) and read in full. The quotes this
note carries from it are verbatim. Its scope is narrower than "18 symbols wrong": 18 symbols were REPORTED (22
lines), and Alpaca's staff reply of 2025-09-24 fixed 14 of them (APD, CAG, DHR, DXC, FMC, HLT, HPE, HSIC, JCI, MET,
VAR, VFC, VNO, XRX) and explained 4 as not errors (DD traded as DWDP, DELL had no earlier data, GE's split was
already held, IR's split adjusts a merger). The source still shows that a vendor's split record can be wrong and is
then overwritten (the spin-off-as-split bug, confirmed by the vendor), so no decision moves.*

*Dated note, 2026-12-22 (session A7; addendum 1833, full text only): the fourth row the re-fetch could not read,
Databento "Adjustment factors", was fetched RAW (https://databento.com/docs/datasets/adjustment-factors, sha256
7e75fb6d8295cd5d of the bytes fetched). Its quote is verbatim ("Multiply all historical prices, up to but not
including the ex_date , by the factor"), and the page carries bonus (13, 14) and scrip (18, 20) reasons as price
factors, as the row says. With the 44767f64 notes (Chou, Lee & Chen; the CRSP guide) and the 297d9e74 note (Alpaca),
all four unread rows are now read in full. Nothing moves.*
