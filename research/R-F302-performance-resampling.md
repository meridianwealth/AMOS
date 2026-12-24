# R-F302: an interval on the Sharpe and the mean, the trade-order drawdown, and the seed band on a gating p (F302-PERFORMANCE-RESAMPLING: CL-1307, CL-1308, CL-1309)

Session A9, 2026-12-24, built at base a7ef48e0 in wt-A9. Dispatched from batch B-2026-12-24a. The three
rows are logged and not yet folded (`tools/id_namespace.py --check CL-1307`: "REGISTER ROW: none yet"), so
`fix_loop.py take` refuses them; this note carries the drill's sections in its order.

## 1. Route (R4)

The three defect claims, each with its FILE and QUOTE (vault `05-build/open-items.md` lines 1902-1904):

* **CL-1307**, `adaptive_apex/research/monte_carlo.py`, `adaptive_apex/research/robustness_gate.py`: *"No
  confidence interval is computed on a selected strategy's Sharpe ratio or returns: a pass carries point
  estimates only."*
* **CL-1308**, `adaptive_apex/research/monte_carlo.py`: *"`path_risk` resamples bar returns, not trades ...
  No module resamples the trade list."*
* **CL-1309**, `adaptive_apex/research/hansen_spa.py`, `scripts/loop_background.py`: *"Nothing reruns a
  gating p-value under other seeds to see whether a marginal pass is a seed artefact."*

Steps, in order. **1 (our cached data):** the live sweep rows (`data/loop_state/bg_*.jsonl`) carry
`kc4_spa_p` and a `performance` block (`performance_profile.record`) with per-bar Sharpe, mean, sd, moments
and drawdown, and no interval anywhere; the trade statistics there are hit ratio and averages, no
resampling. **2 (docstrings):** `monte_carlo.py`'s own docstring: *"Nothing asks 'what could this strategy
DO?'"* and `path_risk` *"resamples the strategy's own returns"* (bars); `performance_profile.py`: *"Pure: no
clock, no store, no randomness"* and *"NOTHING here may SELECT"*. **3 (provenance and scope):** the rows
are logged with *"measured 2026-12-10 at 1d05c2ff"*; re-checked here at a7ef48e0 (section 2). **4 (who
consumes):** `judge_survivor`'s row (the sweep) and `hold_route.judge_hold`'s row are the two judged-row
writers (`judge.py:275`); the forward stage reads them. **5 (store):** measured in section 4. **6
(ledger):** no disposition exists for CL-1307..1309 (`grep -n "CL-1307\|CL-1308\|CL-1309"
MILESTONE_LEDGER.md` finds only the dispatch). **The step that answered: 1 and 5** -- the stores show the
absence directly, and the KC4 measurement in section 4 shows the seed band is not empty on our own rows.
The claims SURVIVE (R4 (b)); they are not answered away.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check`: "confidence interval" -> only `scripts/mc_reading_breaks2.py`
(a break-test script); "sharpe interval" and "trade sequence" -> no module; "bootstrap" and "resampl" ->
`hansen_spa` (SPA), `monte_carlo` (path risk), `walk_forward`, `pbo`, none an interval or a trade shuffle.
Read before building: `monte_carlo.path_risk` (stationary bootstrap of BAR returns; its docstring records a
true block permutation "built as a candidate and REFUTED" as a null, a different question),
`deflated_sharpe` (the Mertens/BLdP moment formula inside PSR, line 213; reused as the iid cross-check,
not re-derived), `performance_profile` (the per-window RECORD; pure by its own contract, so the resampling
is NOT put inside it, it sits beside it), `hansen_spa._stationary_bootstrap_indices`. **Nothing built here
duplicates them:** the new module computes an interval (none existed), shuffles trades (none did), and
reads a p's own Monte Carlo error (none did). Newest-mtime Glob of `adaptive_apex/research/*resampl*`,
`*interval*`, `*seed*`: none before this build.

## 3. Differential

* **G1 (chosen): the three readings are absent mechanisms.** Evidence: section 2; the rows carry no field.
* **G2: they exist under another name.** `performance_profile` (point figures only), `path_risk` (bars,
  drawdown p95 of a retired door), `deflated_sharpe` (PSR is a one-sided probability against a reference,
  not an interval, and is iid by its own source, see section 7). Separates G1 from G2: none of them emits a
  lower and upper bound on the selected strategy's Sharpe, a trade-order distribution, or a p's MC error.
* **G3: the gap is one of governance, not mechanism** (an interval exists in principle via PSR inversion and
  the reader should compute it). Separated by the consumer: no reader can recompute a dependence-robust
  interval from the stored moments (Ledoit & Wolf 2008: no simple formula exists under dependence), and the
  trade list and the SPA draws are not stored.

## 4. Gap (R3), and the measurement on our stores

**Measured on this tree** (derived from data, `scripts/measure_f302_seed_stability.py`, output
`research/data/R-F302/seed_band_live.json`, read-only over the live `data/loop_state/bg_*.jsonl`):
**7,018 stored KC4 rows; 1,374 KC4 passes (p < 0.05); 147 rows (2.1%) sit within 1.96 Monte Carlo
standard errors of 0.05 at B 10,000 (half-width 0.0043); 67 of the 1,374 passes (4.9%) are such marginal
passes.** The screen's 999-draw p is indexed in `phase_looks.jsonl` (`phase_ledger.INDEX_BASENAME`); no
such file exists under the live data root on 2026-12-24, so the screen leg reads 0 rows -- an absence on
the store, not a measurement of zero.

**The gaps.** CL-1307: no interval; the system records a point Sharpe and the forward stage judges against
it. CL-1308: no trade-order distribution; the risk the forward stage expects is one realised ordering.
CL-1309: no record of a p's own simulation error; 67 KC4 passes stand on a p that another seed could have
put on the other side of 0.05, and nothing says which.

**What the mechanism does that the check does not require (R3):** (i) the interval is studentised and
dependence-robust and carries the iid interval BESIDE it, so a reader sees where the iid reading is liberal
(the check asks only for "an interval"); (ii) the trade leg records BOTH an order-only permutation and a
composition bootstrap AND tests its own exchangeability assumption (runs test, lag-1), which the
literature attacks (section 7); (iii) the seed leg costs nothing on a clear p (the band says no seed is
likely to cross) and reruns only a straddling p, on fixed seeds, and never replaces the fixed-seed verdict
(the check asks only that "something reruns").

## 5. Classification

Not money, a venue order, the universe or compliance; no §51/§46.3 amendment; no append-only rewrite; no
external send. **No new number in a decision path:** every reading is a RECORD (`gates: False`), formed
after `final` in `judge_survivor` and after the judgement in `judge_hold`; a test pins that order. The
figures it introduces (level 0.95, 1,999 resamples, 30-bar floor, band z 1.96, 4 reruns, stride 7,919)
decide nothing. The rows' own words: *"a ruling only if it is made to decide a verdict, since its threshold
is a governance figure."* Not parked. **What WOULD be a ruling, surfaced not taken:** gating on an interval
bound, a ruin probability or a seed flip.

## 6. Pre-mortem

Assume this failed in a month. (1) The interval is mis-calibrated on our series (GARCH-like crypto, short
holdouts) and readers trust a too-narrow band -- the gate measures coverage on four DGPs including GARCH and
AR(1) t5 at T 250, and the iid interval sits beside it. (2) The trade-order distribution is read as the
forward risk although trades cluster -- the record carries a runs test and the gate REPORTS the clustered
world's understatement rather than hiding it. (3) Reruns are used to shop for a passing seed -- the code
never returns a best seed, the record states the fixed-seed verdict stands, and reruns happen only on a
straddling p. (4) Cost: a rerun is 4 SPA runs at B 10,000 (about 0.6 s each at T 250, measured) on 2.1% of
rows -- inside the nightly budget (F120's own limit), stated. (5) The block T^(1/3) is wrong for a series --
recorded as an a priori choice, Ledoit & Wolf's calibration named as NOT RUN.

## 7. Research, graded

| Grade | Source (read in full; local text sha256 prefix or URL) | What it settles here | Scope |
|---|---|---|---|
| A | Ledoit, O. & Wolf, M. (2008) "Robust performance hypothesis testing with the Sharpe ratio", J. Empirical Finance 15:850-859, doi 10.1016/j.jempfin.2008.03.002 (reading list, sha ba13470cddf25b7a) | The studentised circular block bootstrap (s3.2.2, eq. 6-8) is the method; iid and HAC inference are liberal in finite samples (Table 1: t6-VAR rejects 14.5% / 7.9% at nominal 5%, Boot-TS 5.1%); Remark 3.1: Opdyke's time-series formulas "are incorrect, since they are equivalent to the formulae for the i.i.d. case" | Difference of two ratios, T 120; single ratio "straightforward" (s3.2); block chosen by calibration |
| A | Lo, A. W. (2002) "The Statistics of Sharpe Ratios", FAJ 58(4):36-52 (open copy, sha 2042a6992ca93c63) | The sqrt(q) annualisation "is correct only under the assumption of IID returns" (p. 41); so the per-bar figure is the record and the annualised one is labelled iid | Monthly fund data |
| A | Bailey, D. H. & Lopez de Prado, M. (2012) "The Sharpe ratio efficient frontier", J. Risk 15(2), SSRN 1821643 (open copy, sha 7a756315dc645e34) | The iid non-normal SE: appendix code `(1-sr*stats[2]+sr**2*(stats[3]-1)/4.)**0.5` over `(obs-1)**0.5`, raw kurtosis; they rely on Opdyke for validity under dependence (s1, s2.4) | iid stated as the framework (s1: "We do not explicitly address the case of serially-conditioned processes") |
| A | Davidson, R. & MacKinnon, J. G. (2000) "Bootstrap tests: how many bootstraps?", Econometric Reviews 19(1):55-68 (author copy, research leg) | The MC error of a bootstrap p, B^(1/2)(p_B - p) ~ N(0, p(1-p)) conditional on the data (s5); a fixed seed is "conditioning on the simulation randomness" (s3) | Pivotal toy model, alpha .05 |
| A | Gandy, A. (2009) JASA 104(488), doi 10.1198/jasa.2009.tm08368, arXiv math/0612488 (research leg, full text) | Resampling risk: for a fixed n, sup over p of the flip probability is at least 0.5 (s1): a fixed B only narrows the band in which flips occur | Worst case over the true p |
| A | Andrews, D. W. K. & Buchinsky, M., Cowles DP 1141R (1997) (research leg, full text; the Econometrica 2000 version NOT USED, no open text) | "one can obtain a 'different answer' from the same data merely by using different simulation draws if B is chosen to be too small" (s1) | Relative accuracy of p, not the flip rate |
| A | Phipson, B. & Smyth, G. K. (2010) SAGMB 9(1) art. 39, arXiv 1603.05766 (research leg, full text) | **Argues the other way:** a fixed-m test with (b+1)/(m+1) is exactly valid unconditionally; small m only costs power (s4, s7) | Size averaged over data; says nothing about one data set's flip |
| B | Njoroge, P. M., MQL5 article 24469 (research leg, full text; sells strategy-development services) | Order-only permutation p95 1.00-1.10x realised vs composition bootstrap 1.36-1.54x on 820 trades; "a resampling scheme that ignores the dependence can understate the tail" | One rule, one instrument |
| B | AmiBroker User's Guide, "Monte Carlo simulation" (research leg; sells the software) | Sequential trade bootstrap understates drawdown with overlapping trades; percent-of-equity sizing compounds | Tool specification |

**Sources that argue the other way, read:** Phipson & Smyth (above) against needing large B or seed
variation for validity; Feigenbaum (2001, arXiv cond-mat/0107445, C, preprint) and Johansen & Sornette
(arXiv cond-mat/0010050, read in part) that shuffling destroys the dependence large drawdowns are made of;
Picard (2021, arXiv 2109.08203, C) that seed searches are a selection hazard.

**NOT USED (not read in full):** Opdyke (2007) J. Asset Management 8(5) (paywalled); Mertens (2002) (no
copy); Magdon-Ismail et al. (2004) J. Appl. Prob. 41(1) (no open copy; our earlier notes disagree on
whether it was read -- R-F02 grades it, R-CL1235 marks it unread: an R4 (a) contradiction recorded, not
resolved here); Bailey & Lopez de Prado (2015) triple penance (the eScholarship link served an HTML page,
not the PDF); Burghardt, Duncan & Liu (2003) (paywalled); Andrews & Buchinsky (2000) Econometrica (no
open text). No claim here rests on them.

**What the sources settle.** A: a dependence-robust interval on a Sharpe needs a time-series bootstrap and
studentisation (Ledoit & Wolf); the iid skew-kurtosis SE is correct for iid data and liberal under
dependence (Ledoit & Wolf against Bailey & Lopez de Prado's reliance on Opdyke: **the two A sources
DISAGREE on this point, and the gate measures it in W4**). A: a bootstrap p carries a binomial MC error
and a fixed seed conditions on it rather than removing it (D&M, Gandy, A&B). B shapes: order-only
permutation versus composition bootstrap are different questions, and trade dependence makes either
understate. **Unsourced, chosen a priori:** the band width (no source gives a band rule) and the number
of reruns (Henderson 2018: "no specific number of trials").

## 8. Reconciliation

* **Code vs research.** The code's only interval-like reading is PSR (iid, by Bailey & Lopez de Prado's
  own framing); Ledoit & Wolf say the iid formula is liberal under dependence. Why they disagree: an
  assumption the literature has since overturned for dependent data (Ledoit & Wolf's Remark 3.1 on
  Opdyke). Resolved by recording both and measuring the gap (gate G1, W4).
* **Code vs vault.** The vault rows ask for an interval and a trade MC "to run and record" and say a
  threshold would be a ruling; the code's `performance_profile` already states the "records, never
  selects" posture (CL-49, measured choice inflation). Agree; the build follows that posture.
* **Research vs vault.** Gandy's result (no fixed B bounds the flip rate near the line) says a rerun on
  other seeds will flip some marginal rows however large B is; the vault row asks only to measure it. No
  disagreement; the measurement leg quantifies it (67 marginal passes).

## 9. Pre-registration (committed alone, before the gate was run)

**Simulation leg:** scripts/mc_f302_performance_resampling.py

**Simulation leg (planted run):** tests/test_f302_performance_resampling.py

Seeds: 302 (fixed) and the run day (fresh). Criteria, each on both seeds, read from the gate's `R24`
literal (the literal governs if this text and it ever differ):

* **G1 (CL-1307)**, four worlds at T 250, true per-bar Sharpe 0.10, unit variance: W1 normal iid, W2 t5
  iid, W3 GARCH(1,1) (0.05, 0.10, 0.85), W4 AR(1) 0.2 with t5 innovations. 400 replicates per world,
  999 resamples each. (a) bootstrap Sharpe coverage >= 0.95 - 2 se_R (0.928) in EVERY world; (b) the same
  for the mean. **RED plant `--plant-iid`** reads the same record's `iid_sharpe_lo/hi`: MUST breach (a)
  in W4.
* **G2 (CL-1308)**, trade lists of n 7 (exact enumeration) and n 40 (2,000 paths), worlds IID (normal
  trades) and CLUSTER (win/loss state persisting with probability 0.8), 400 replicates. (a) invariants on
  every replicate; (b) IID: a fresh ordering of the same trades has maxDD <= perm_p95 in >= 0.928 at n 7
  and n 40; (c) IID runs-test flag rate (p < 0.05) <= 0.05 + 2 se at n 40; (d) CLUSTER runs-test flag rate
  >= 0.50 at n 40. **RED plant `--plant-realised`** (p95 := the realised drawdown, the row's fault): MUST
  breach (b). REPORTED, not gated: the CLUSTER world's coverage of NEW trades by `boot_p95`.
* **G3 (CL-1309)**, the SHIPPED `hansen_spa.spa_test` at KC4's block 5 and B 10,000, one fixed data set
  (candidate plus a 4-member pool, T 250) shifted so p is near 0.05 ("near") and near 0.005 ("far"), 100
  base seeds. (a) the sd of p over seeds is within [0.80, 1.25] of `mc_p_band`'s se (a priori: an sd from
  100 draws has about 7% sampling error, so the bracket is over 3 of them); (b) among near bases whose band
  straddles, `seed_stability` records a flip on >= 0.50; (c) at far, the band straddles on <= 0.05 + 2 se of
  bases. **RED plant `--plant-same-seed`** (reruns on the base seed): MUST breach (b).

A RED criterion on the shipped code is a FINDING to record, not a reason to edit the criterion (R3).

**Agreement:** before the run, the legs AGREE that the three readings are absent (code and stores, section
2 and 4) and that the iid Sharpe interval is the one to distrust under dependence (Ledoit & Wolf, A); they
DISAGREE on whether the iid skew-kurtosis SE survives dependence (Bailey & Lopez de Prado via Opdyke say yes,
Ledoit & Wolf say no), which G1's W4 world measures. The measurement leg (67 marginal KC4 passes) and the
literature (Gandy: no fixed B removes flips near the line) agree that the seed band is not empty. Results
are appended in section 10 after the run; this line is restated there.

## 10. Results (session A9, 2026-12-24): the gate is RED on three pre-registered criteria; the plants all breach; one mechanism changed as a result

Run on the shipped code at a8406baf, seeds 302 (fixed) and 20261224 (fresh): `research/data/R-F302/gate_run.txt`
(record `artifacts/R-F302/gate.json`). Plants: `research/data/R-F302/plant_iid.txt`, `plant_realised.txt`,
`plant_same-seed.txt`. The criteria are not edited (R3); each RED is a finding.

**Plants: every RED plant breached its target on both seeds.** `--plant-iid`: W4 Sharpe coverage 0.87 and
0.89 (line 0.928). `--plant-realised`: IID order coverage 0.53 / 0.65 (302) and 0.51 / 0.67 (fresh) at
n 40 / n 7. `--plant-same-seed`: 0 flips on 57 and 85 straddling bases. The gate can see each fault.

**G1 (CL-1307).** Bootstrap Sharpe coverage, seed 302 / fresh: W1 0.938 / 0.940, W2 0.958 / 0.953, W3 0.933 /
0.948, **W4 0.9275 / 0.933**. Mean coverage 0.930-0.953 in every cell; (b) GREEN on both seeds. **(a) is
RED on the fixed seed only, by 0.0007** (W4 0.9275 against 0.9282). The iid interval in the same records
covers 0.87 / 0.89 in W4, so the bootstrap moves W4 from 0.87-0.89 to 0.93: the build moves the reading,
and it still undercovers slightly under AR(0.2) t5 at T 250. Cause, not tested here: the block is T^(1/3)
a priori and Ledoit & Wolf's calibration (Algorithm 3.1) is NOT RUN. Recorded, not tuned. **The two A
sources' disagreement is settled on our worlds for Ledoit & Wolf**: the iid skew-kurtosis SE
(Bailey & Lopez de Prado's) is liberal under dependence (0.87-0.89 at nominal 0.95) and accurate under iid
fat tails and GARCH (0.93-0.96).

**G2 (CL-1308).** GREEN on every criterion and both seeds: invariants on every replicate; IID order
coverage 1.00 (n 7, exact) and 0.945 / 0.955 (n 40); IID runs flag rate 0.035 / 0.055 at n 40 (line 0.072);
CLUSTER runs flag rate 0.97 / 0.95 at n 40. REPORTED: at n 7 the runs test has little power (CLUSTER flag
0.25 / 0.27). **REPORTED, the counter-sources measured:** NEW trades from the same process are covered by
`boot_p95` 0.88 / 0.88 at n 40 IID but only **0.66 / 0.69 in CLUSTER** (and 0.78-0.80 at n 7 IID): a
trade-resampled p95 understates forward drawdown when trades cluster, exactly Feigenbaum's and Njoroge's
point, and the record's runs test is what flags it.

**G3 (CL-1309).** (c) GREEN both seeds (far: 0 straddling of 100). **(a) RED both seeds: the sd of the
SPA p over seeds is 1.337 / 1.354 times the binomial se at p near 0.05** (far: 1.19 / 1.14). Routed (R4
step 2): `hansen_spa.spa_test` estimates omega "from the bootstrap itself" (its own comment), so the
observed statistic moves with the seed as well as the exceedance count; the binomial error is a FLOOR for
SPA, not its error. **(b) RED on 302** (22 of 57 straddling bases flipped, 0.39; fresh 77 of 85, 0.91): the
tuned p landed at 0.0538 on 302 against 0.0504 fresh, so fewer reruns could cross.

**What changed because of (a) (R3: the build did not move the verdict on one leg, and that is the
finding).** The band cannot be what chooses which KC4 rows to rerun. The wiring now passes `always=True`:
every judged row's KC4 is rerun on the four fixed seeds (cost derived from data: at most 22 judged rows a
day on the live store in December, times 4 SPA runs of about 0.6 s at T 250), and the record carries the
measured p's. The band stays on the record labelled a floor (module docstring), and
`test_wiring_kc4_reruns_every_row_because_the_band_is_a_floor` pins it. The gate is NOT re-scored as GREEN
on that change: G3(a) is a fact about SPA, and it stays RED.

**Agreement:** the three legs AGREE that the readings were absent (code, stores) and that a dependence-robust
interval is needed (Ledoit & Wolf, A; W4 0.87-0.89 for the iid interval). They DISAGREED on the iid
skew-kurtosis SE under dependence; the simulation sides with Ledoit & Wolf. Measurement (67 marginal KC4
passes) and simulation (77 of 85 near bases flip on fresh) agree the seed band is real, and the simulation
DISAGREES with the binomial formula the literature gives for an exceedance p (D&M s5): for SPA it is 1.34x
too narrow, because SPA is not a fixed-statistic Monte Carlo test. The interval leg itself still
undercovers by 0.0007 in one world on one seed.

## 11. CL-1695 (logged by this build, same cluster): the screen's p carries its band (session A9, 2026-12-24)

**Route.** CL-1309 named three stochastic components. KC4's SPA is built above. `path_risk`'s p95 gates
nothing: its door is retired (`robustness_gate.py:170`, RETIRED_DOORS). The screen's 999-draw p DOES gate a
look (`ScreenOutcome.present`: `p_value <= level`), and the build above did not reach it, so it was logged
through the door as CL-1695 (vault dbb8ca26, door lines ec0a8161) and built here rather than left open.

**Measured on this tree** (derived from data, `scripts/measure_f302_seed_stability.py` over the live
`data/trials/kc4_pool.jsonl`, `research/data/R-F302/seed_band_live.json`): **2,012 screen resolutions carry
their p, all at 999 draws; 451 are admissions (p <= 0.05); 99 sit inside 1.96 binomial standard errors of
0.05 (half-width 0.0135), including 51 of the 451 admissions (11.3%)**, more than twice KC4's share (4.9%).

**Why the binomial band is right here and was not for SPA.** `calibrated_p` computes the statistic once on
the real series; only the null draws move with the seed, so the exceedance count is binomial and its error
is the p's seed error (Phipson & Smyth 2010 s4, A; Davidson & MacKinnon 2000 s5, A). Measured: over 200
seeds on one fixed series, the p's sd is 0.976 and 0.933 times the binomial se
(`research/data/R-F302/cl1695_screen_seed_spread.txt`; scope: a mean statistic under the block-resample
null at p 0.55-0.60, not at the line). So the screen needs no reruns: its band is its error.

**Built.** `CalibratedResult.band(line)` and `band_clause(line)`; `ScreenOutcome.result_summary` appends the
clause ("Monte Carlo band +/-0.0135 (se 0.0069, 999 draws) straddles the level: another seed could cross
it"). It carries neither verdict phrase and never comes first, so `loop_background`'s substring read and
`look_ledger.p_from_summary` are unchanged (test-pinned). A RECORD: `present` reads the p, never the band.
**Simulation leg (planted run):** tests/test_f302_performance_resampling.py: the three CL-1695 tests failed
on HEAD's `screen_core` (no `band`, `research/data/R-F302/cl1695_plants_on_head.txt`) and pass after.

**Agreement:** for the screen, the literature (binomial error of a fixed-statistic MC p), the simulation
(sd ratio 0.93-0.98) and the store (51 marginal admissions) agree. For SPA they disagree (section 10), and
that is why KC4 reruns every row while the screen records its band only.

Focused set for the `screen_core` change (`research/data/R-F302/focused_cl1695.txt`): 1,345 collected, 1,340
passed, 3 failed, 2 xfailed; live lane 4 collected, 4 passed. Two failures were MINE:
`tests/test_cl1402_long_leg.py` hands `ScreenOutcome` a duck-typed calibration (`p_value`, `draws`, no
methods). `band_clause` now reads only those two fields, and the file reran 13 of 13 with this one (31 of
31). The third is the PEER census red already routed (`test_vault_path`, A12's CL-1680).

## 12. Break test (drill step 14), written after the build: a step this note skipped until the hand-off check named it

The seven pre-adoption items, each against this build:
* **Reused holdout:** none. The interval and trade legs read the windows the judge already read and decide nothing; no holdout is re-entered to choose anything (`judge_survivor` forms `final` first, pinned by `test_wiring_twin_verdict_formed_before_the_records`).
* **Hindsight labels:** none. No label is computed; the trade list is the one `trades_in_window` already returned.
* **Small N per cell:** stated, not hidden. Below 30 returns the interval is refused with that reason; at n 7 the runs test has power 0.25-0.27 (G2, reported) and the bootstrap p95 covers new trades only 0.78-0.80.
* **Uncounted trials:** none added. The KC4 reruns are recorded and never replace the verdict, so they are not trials; the module returns no best seed (Picard 2021's hazard).
* **Cost differences:** none; no cost enters any reading.
* **A settled ruling it re-opens:** none. R-KILL-4's level, block, resamples and seed are read from `hansen_spa`, and `FALSE_PASS_LEVEL` from `screen_core`; nothing is re-decided.
* **An existing module it duplicates:** checked in section 2. `deflated_sharpe`'s moment formula is the iid cross-check, not re-derived; `hansen_spa._stationary_bootstrap_indices` is not duplicated (the interval uses a circular block bootstrap, as its source prescribes, not the SPA's stationary one).

### Break test F302-PERFORMANCE-RESAMPLING#1
- attack the check's own claim :: `research/data/R-F302/gate_run.txt` (G3(a) refuted the binomial band for SPA, 1.34x; the build changed to always-rerun) and the three plant runs `research/data/R-F302/plant_iid.txt`, `research/data/R-F302/plant_realised.txt`, `research/data/R-F302/plant_same-seed.txt`
- include files I did not write :: `research/data/R-F302/focused_cl1695.txt` (`tests/test_cl1402_long_leg.py`, a peer's, caught the duck-typed calibration break)
- vary the world size :: `scripts/mc_f302_performance_resampling.py` (trades n 7 exact and n 40 sampled; SPA near p 0.05 and far p 0.005; four DGPs at T 250)
- try the obvious fix and show it is wrong :: `research/data/R-F302/gate_run.txt` G3(a): the obvious fix (rerun only rows whose binomial band straddles) misses SPA rows, so 30885d8f reruns every row
- run it where I did not write the tests :: `scripts/measure_f302_seed_stability.py` over the live stores, `research/data/R-F302/seed_band_live.json` (147 KC4 and 99 screen p's in band)
- reproduce on the unchanged code first :: `research/data/R-F302/plants_before_wiring.txt` and `research/data/R-F302/cl1695_plants_on_head.txt`
- walk it on the AST, not on a string :: `tests/test_f302_performance_resampling.py` (`_judge_survivor_src` locates `judge_survivor` with `ast`; the order checks inside the function are on its source text, not a walk of the tree)
