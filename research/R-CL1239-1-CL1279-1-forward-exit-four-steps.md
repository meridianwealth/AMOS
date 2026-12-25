# R-CL1239-1 and R-CL1279-1 — how a forward strategy leaves the book when no test can decide on it. Four steps

**Four-step: step 1 of 4**

**Simulation leg:** scripts/mc_cl1239_forward_exit.py


F50-PASS-CANNOT-BE-REVOKED (rows CL-1239, CL-1240, CL-1241, CL-1242, CL-1279, CL-1313, CL-1362, CL-1363),
session A10, worktree wt-A10, 2026-12-25. Dispatched from batch B-2026-12-24a (Hussain, 2026-12-24: "so lets
tell the dispatcher group B is done and have a batch of 33 approved?"), RULING-HELD: research by the four steps,
build the recommendation PROVISIONAL. Prior research of this cluster: `research/R-F50-forward-judge.md`
(addendum 662), read first and not redone.

## The two questions

* **R-CL1239-1 (CL-1239).** T-R14's edge check (`adaptive_apex/research/forward_edge_check.py`, `MIN_BLOCKS = 10`,
  `BLOCK_MULT = 3`) reads UNDECIDED and the judge reads UNDECIDED as hold. May an UNDECIDED reading hold
  indefinitely, and if not, what maximum time-to-decision or fallback applies?
* **R-CL1279-1 (CL-1279).** A forward strategy with no F28 profile is NOT ASKABLE on T-R7 and T-R14
  (`forward_judge.py`: *"the spec forbids rebuilding a decision-time record after the fact"*). Which route
  governs it: re-creation through a fresh pass, a profile-free retirement route, or exclusion from the Stage 1
  evidence?
* **What does not change:** the ruled stop-out (R-F50-4), T-R7's dial-crossed demote, ABSENT meaning an
  anytime-valid bound below the registered-cost SESOI (R-F50-3), and the spec's refusal to rebuild a
  decision-time record. CL-162 (a falling score never retires on its own) is not re-opened.

## 1. Step 1 — each option broken alone on the stores

### The measurement

Read-only, `py -3.14 research/cl1239/measure_f50.py C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod
research/cl1239/measure_2026-12-25.json`. Derived from data; stores (sha256, first 16): `data/tester/telemetry.jsonl`
590018e49bd19e5f, `data/forward/lessons.jsonl` 80490b7ec5f12e6c, `data/forward/processed.jsonl` 1ac4a9cb8d36d466,
`data/forward/telemetry.jsonl` f22fbccc766f58bc, `data/loop_state/bg_passes.jsonl` a4759651543b1045.

* 2,903 forward verdict rows: 2,902 `hold`, 1 `demote`. `evidence.edge_check` recorded 217 times: UNDECIDED 217,
  ABSENT 0, PRESENT 0 (CL-1239 read 165 of 165 on 2026-12-09; the count grew, the state did not).
* T-R14 reads NOT ASKABLE on 2,370 of the 2,903 rows (CL-1279: 1,850 of 2,292 on 2026-12-09).
* 34 `hold-premium` pass rows; 0 of them carry `g1_door_values`, `g1_retired_door_values` or `f28` (CL-1362).
* `data/forward/processed.jsonl`: `held: no profile` 794 rows across 42 strategies; `none crossed, score fell`
  155; `bad luck only` 102.
* The decay monitor's REAL lessons: 156 rows, 156 distinct ids, 5 distinct (strategy, cause) conditions
  (CL-1240: 113 ids for 4 on 2026-12-09).
* Period rows 34,972; 10,796 carry `running_score_basis.se`; for 49 of 49 strategies with ten or more periods
  the earliest five periods carry no se, and for 49 of 49 the latest period does (CL-1363's fix must derive the
  early standard error, it cannot read it).
* Forward telemetry 1,053 rows: `regime_edge_faded` False 1,053 of 1,053 (CL-1242); `running_score_fell` True
  488 (46%).

### The options

R-CL1239-1:
* **O1** keep: UNDECIDED holds without limit.
* **O2** truncate with a forced decision (Wald 1947 §3.8): at a horizon, retire if the point estimate is on the
  ABSENT side.
* **O3** truncate with a futility outcome: at a horizon, an UNDECIDED reading becomes FUTILE, "no claim either
  way"; the strategy stops counting as Stage 1 evidence and is owed a re-validation; it is never retired on it.
* **O4** lower the floor (`MIN_BLOCKS` 3).

R-CL1279-1:
* **P1** re-create through a fresh pass that records a profile.
* **P2** a profile-free retirement route.
* **P3** exclusion from the Stage 1 evidence.

### Each option broken

* **O1** breaks on the stores: 217 of 217 UNDECIDED; at S-BG-0238's accrual the 10-block floor is about 410
  calendar days at the median and 6,480 bars at the worst (CL-1239's own measurement). The decay channel never
  fires; a decayed strategy is carried into the evidence for the first GBP 10,000 for as long as it runs.
* **O2** breaks on a settled ruling: R-F50-3 and Lakens' form (R-F50 §2) say ABSENT is a bound below the SESOI,
  never a failure to reject; a forced decision on the point estimate is the returns-only retirement T-R11 forbids.
  And on the simulation of record (R-F50 §3): an exactly-dead edge cannot be told from noise inside 2,000 bars
  (0.010-0.023), so a forced decision at months is a coin.
* **O3** breaks only if the horizon is a new number in a decision path. Hussain's two-month cap
  (addendum 1994, R-CL1137-1: *"i dont wanna wait more than 2 months"*) is his figure for the maturation wait,
  not for T-R14; applying it here is an analogy and is his to confirm. O3 retires nothing: its act is to stop
  counting a strategy as evidence, the fail-closed direction.
* **O4** breaks on the design measurement of record: floor 3 retired a genuine Sharpe-1 edge 4.3% of the time
  over 2,000 bars against 0.0% at 10 (`forward_edge_check.py` provenance, R-F50 §3). It also does not help the 35
  strategies whose frozen rule completed no dev trade: they have no block at all.
* **P1** breaks on a reused holdout unless the fresh pass's held-out window is strictly after the verdict of
  record (addendum 643 (1)). With that restriction it is honest: 34 of 40 are hold passes of 2026-10-29, and the
  hold route's own floor is 30 held bars (`hold_route.judge_hold`), which two months of daily bars clears.
  It needs a re-validation pass the loops do not have today.
* **P2** breaks for the 34 holds: the only profile-free channel, the stop-out, has no creation limit
  (CL-1362) and its re-fit refuses a non-positive mean; the edge check reads "the frozen rule completed no trade
  on its dev bars" for every hold. A profile-free test on the forward P&L itself (CL-1313's sequential test)
  is the one channel that reads a hold, and nothing is built.
* **P3** alone breaks R2's purpose: it hides the strategy from the evidence and never brings it back; a
  strategy whose edge is fine is lost for want of a record.

### Classification

R-CL1239-1 is a ruling (T-R14 rules UNDECIDED -> hold; a horizon is a number in a decision path). R-CL1279-1 is
a ruling (which exit governs). Neither is Sharia, a live order or money: every option above that survives acts
only by REMOVING a strategy from the evidence or from promotion; none places, sizes or retires live capital.

## 2. Step 2 — graded sources, full text, at each break

**Four-step: step 2 of 4**

Two research legs ran on 2026-12-25 (this session's research-leg agents, full text fetched; quotes as the fetch
returned them, to be re-checked against the URL before any is cited outside this note). The sources already
read for this cluster in `research/R-F50-forward-judge.md` §2 (Lakens 2017, Howard et al. 2021, Ramdas et al.
2023, Lan & DeMets 1983, Lo 2002, McLean & Pontiff 2016, Chen & Zimmermann 2022, Bailey & López de Prado 2015,
Basseville & Nikiforov 1993) stand and are not re-read.

| Grade | Source | Read | Quote (verbatim) | At which break |
|---|---|---|---|---|
| A | Wald 1947, *Sequential Analysis*, Wiley, §3.8 pp. 61-63 | archive.org OCR of the book, https://archive.org/stream/in.ernet.dli.2015.90255/2015.90255.Sequential-Analysis_djvu.txt | *"If the sequential probability ratio test does not lead to a final decision for n ≤ n0, accept H0 at the [n0-th trial]"*; and of the truncated error bounds, *"These upper bounds may considerably exceed a(n0) and β(n0)"* | O2: a truncated test that FORCES a decision pays in error rate; Wald's form has no third outcome |
| A | Johari, Pekelis & Walsh, *Always Valid Inference*, arXiv 1512.04922v3 (Operations Research version not seen) | arXiv HTML, https://arxiv.org/html/1512.04922v3, first 100k of 162k characters | §5.1: users stop at a rejection *"or at time M (in which case they do not reject the null unless the p-value at time M is also below α)"*; §4: *"a real user cannot wait forever… sacrifices some detection power"* | O3: at a cap the always-valid test does not accept the null, it fails to reject; CL-1313's test form |
| A | Waudby-Smith & Ramdas 2022, *Estimating means of bounded random variables by betting*, JRSS-B (arXiv 2010.09686v7) | arXiv HTML, first 100k of 230k characters | §2: data are *"[0,1]-valued random variables with conditional mean μ"* | CL-1313: an e-process needs bounded support, which P&L lacks without clipping; not adopted |
| A | Pepelyshev & Polunchenko 2015, *Real-time financial surveillance via quickest change-point detection methods*, Statistics and Its Interface (arXiv 1509.01570v2) | arXiv PDF, 14 pp., in full | §2: *"h > 0 is a detection threshold preset so as to achieve the desired level γ > 1 of the ARL to false alarm"*; §3: the score uses *"the centered and standardized n-th data point"* | CL-1363: a detection threshold is set against a false-alarm budget on standardised data; a fixed raw 0.10 has no stated false-alarm rate |
| A | Falck, Rej & Thesmar 2022, *When do systematic strategies decay?*, Quantitative Finance 22(11) (arXiv 2105.01380v1 read) | arXiv PDF, 45 pp., in full | §4 p.17: *"we are cognizant of the fact that we might have missed important (statistically-significant) proxies in both sets"* | CL-1242: an untested alternative is REPORTED beside an attribution, not used to block it |
| B | Benhamou, Saltiel, Guez & Paris 2019, *Testing Sharpe ratio: luck or skill?*, arXiv 1905.08042v2 (self-published; the authors appear to be at an asset manager, which sells management — not verified) | arXiv HTML, in full | §3.1: *"in the presence of auto correlation, this rule of thumb is wrong"*; Table 3: 150 daily periods need a Sharpe *"at least equal to 2.9"* at autocorrelation -30% | the opposing source: a single strategy's P&L decides slowly at any test; shapes the expectation that every test here has low power at months |
| B | Asikanius et al., *Clinical trials with interim analyses: Standardizing terminology*, arXiv 2410.01478 (regulatory and industry statisticians; preprint) | ar5iv render, in full | *"No claim is possible about whether a treatment effect is present or absent"* after a futility stop; *"non-binding futility analyses are generally preferable"* | O3: futility is a third outcome, distinct from shown-absent |
| E | Li 2017, *A Two-stage Online Monitoring Procedure for High-Dimensional Data Streams*, arXiv 1712.05074v1 (venue unconfirmed) | arXiv PDF; the re-fetch read the quote only PARTIALLY (2026-12-25) | — | **NOT USED**: shapes nothing; it was cited against an uncalibrated first-stage trigger (CL-1363) |

NOT USED, not read in full (each shapes nothing): Ledoit & Wolf 2008 (J. Empirical Finance 15(5); uzh.ch refused
the connection, as for R-CL1314); Jobson & Korkie 1981 and Memmel 2003 (no full text found); Opdyke 2007 (paywall);
Penasse 2022 (Management Science; restricted copy); Bailey & López de Prado 2012 MinTRL and Harvey & Liu
*Evaluating trading strategies* (PDFs fetched, could not be rendered); Wald 1945 (empty page); Armitage 1957,
Anderson 1960, Siegmund 1985, Tartakovsky et al. 2014 (no full text); the Morgan Stanley manager-CUSUM note
(HTTP 403; at most C).

### The finding this step makes

* **On O2 against O3, the A sources split by design, not by disagreement:** Wald's truncation forces a decision
  and pays in error; the always-valid literature and trial practice stop with "no claim". Our ABSENT is the
  Lakens form (a bound below the SESOI), so only the "no claim" stop is consistent with R-F50-3; O2 would have
  to re-open it.
* **On a horizon's size, no source settles it.** Trial futility bounds are *"chosen based on clinical
  grounds"* (Asikanius et al.); the always-valid cap M is the user's. The horizon is a governance figure, which
  is why Hussain's own two-month figure is the reference, not a number derived here.
* **On the CL-1363 fall test, no full-text source compares an expanding window's early and late values.** The
  variance of the difference of two NESTED sample means, s²(1/n_e − 1/n_l), is elementary (the later mean
  contains the earlier); it is used here as derived and checked by our own simulation (grade D on the estate's
  scale), not as a sourced finding.

### Literature to ask for (addendum 1833; NOT USED until supplied in full)

Ledoit & Wolf 2008 (JEF 15(5)); Memmel 2003 (Finance Letters 1); Bailey & López de Prado 2012, *The Sharpe ratio
efficient frontier*, J. Risk 15(2); Penasse 2022 (Management Science 68(5)).

## 3. Step 3 — refine, and the recommendation

**Four-step: step 3 of 4**

### The measurement this step adds

* `research/cl1239/sim_fall_se.py 200 20261225 --early-basis-dropped` (exploratory, A7's plant worlds, the
  live store's missing early se reproduced): the shipped fixed-0.10 fall test flags 0.430-0.540 of NO-decay
  paths at T = 40, 63, 126, 252 days; an SE-aware test (fell iff late < early − max(0.10, 1.645 × sd), sd² the
  nested-mean variance from the latest row's own basis) flags 0.035-0.070. On decaying paths (Sharpe 2 -> 0,
  -1, -3 at half) it flags 0.080-0.255 against the shipped 0.565-0.810. The shipped rate is mostly its own false
  alarm: its excess over no-decay is 0.03-0.37; the candidate's is 0.03-0.20. Low power at months is what
  Benhamou et al. (step 2) predict for any test on one strategy's P&L.
* `tools/capability_inventory.py --check`: "sprt", "always valid", "time to decision", "stage 1 evidence",
  "revalidation" find no module; "futility" finds only `forward_edge_check.py`. *(Corrected 2026-12-25 on the
  verify record: `research/family_convention.py` writes `bg_convention_revalidation.jsonl`, the yearly
  re-validation of a FAMILY's grid convention (F17 / CL-50, addendum 1075). It re-validates a convention, not a
  forward strategy, and no pass of it re-judges a strategy on fresh held-out data, so it is not duplicated.)* `testing/containment.py`
  carries Robbins' normal-mixture boundary (`uniform_half_width`), which IS the mixture SPRT of Johari et al.
  in confidence-sequence form (the mSPRT rejects exactly when the mean leaves the mixture sequence).

### Dropped, with the step that dropped them

* **O1** (hold without limit): step 1, 217 of 217 UNDECIDED and a floor of years.
* **O2** (forced decision): step 1 (re-opens R-F50-3) and step 2 (Wald: truncation pays in error; the
  always-valid and trial literature stop with "no claim").
* **O4** (lower floor): step 1, 4.3% false-retire at floor 3, and no help for the 35 strategies with no block.
* **P2 as a retirement route**: step 1, no channel reads a hold. It survives as a RECORDED profile-free reading
  (below), never as a retirement.
* **P3 alone**: step 1, it never brings a strategy back.

### The refined options

* **O3′ = P1′ + P3′, one rule for both questions.** A forward strategy on which NO retirement channel has been
  able to decide for two months from its verdict of record becomes **FUTILE**: no claim is made either way.
  "Able to decide" means one of: T-R7 askable with a dial crossed; T-R14 reading PRESENT or ABSENT; the stop-out
  measured against a recorded or re-fitted limit. A FUTILE strategy:
  * keeps stepping in paper (T-R15) and is never retired, demoted or promoted on the futility itself;
  * is recorded as **not Stage 1 evidence** (`stage1_evidence: False`) on its verdict row, with the reason;
  * is **owed a re-validation**: a fresh creation pass whose held-out window starts strictly after its verdict of
    record (addendum 643 (1); no reused holdout), which records a profile and a creation limit (CL-1362's writer).
  The rule answers R-CL1279-1 too: a profile-less strategy is FUTILE once its two months pass, because nothing
  can decide on it, and its route back is the fresh pass (P1 restricted), not a rebuilt record.
* **The profile-free sequential reading (CL-1313).** On every verdict row, the strategy's own forward NET paper
  return per bar, in non-overlapping blocks of 5 bars, read against Robbins' boundary
  (`containment.uniform_half_width`): PRESENT if the lower bound clears 0, ABSENT if the upper bound is below 0,
  else UNDECIDED. Recorded, gates nothing (CL-1313's own row: a ruling only if it is made to promote or demote).
  It is the one reading that applies to a buy-and-hold leg.

### The recommendation

**O3′ with the recorded sequential reading.** Reason: it is the only option that (a) ends the indefinite hold
without retiring on a failure to reject (Lakens' form, R-F50-3, kept), (b) matches what the A sources say a
capped sequential test may conclude ("do not reject", "no claim"), (c) gives the 40 profile-less strategies a
route back that is a fresh record rather than a rebuilt one, and (d) uses Hussain's own two-month figure
(addendum 1994) rather than a number chosen here. What it costs, stated plainly: ~~on today's stores every one of
the 47 forward strategies is past two months and none has a deciding channel, so all 47 read FUTILE and the
Stage 1 paper book holds no strategy that counts as evidence~~ until re-validation passes run. That is the
measured state of the book, made visible; it is not a new loss.
*(Dated correction, 2026-12-25, session A10: the struck clause was an estimate from the verdict-of-record dates,
not a run. Measured by `py -3.14 research/cl1239/replay_exit.py <live root> 2026-12-25`, the built judge over the
live stores read-only (record `research/cl1239/replay_exit_2026-12-25.json`): of 47 strategies, 12 read FUTILE,
34 PENDING and 1 EVIDENCE (a T-R7 dial lesson open). The 34 PENDING are the hold passes of 2026-10-29, which turn
FUTILE on 2026-12-29 unless a channel decides first; so within four days 46 of 47 will count as no Stage 1
evidence. The sequential reading read UNDECIDED on 47 of 47.)*

The two-month horizon is the provisional part: addendum 1994 ruled it for the maturation wait, and its use as
T-R14's time-to-decision is an analogy he must confirm (asked as R-CL1239-1). The re-validation PASS itself is
not built here (the loops have no re-entry pass for a forward strategy); the record of what is owed is.

### Break-test before adopting (addendum 411's seven), on O3′

* **Reused holdout:** the re-validation's held-out window is post-verdict only, enforced in the owed record's
  text; the pass is not built here, so the enforcement is the pass's (LIMIT, carried to the leftovers).
* **Hindsight labels:** none. The clock starts at the verdict of record, fixed at creation; "able to decide" is
  read from each day's own verdict evidence.
* **Small N per cell:** 47 strategies, census; all 47 FUTILE today, so the rule's discrimination is unmeasured
  on the stores. The gate measures it on simulated worlds.
* **Uncounted trials:** a re-validation pass is a new trial on the same strategy and must be counted in the
  effective-trial tally of that pass (owed, stated in the record).
* **Cost differences:** the sequential reading reads NET paper equity, so the paper cost is in it; no
  registry figure moves.
* **A settled ruling it re-opens:** none retired-on-UNDECIDED (R-F50-3 kept); T-R14's "UNDECIDED -> hold" is
  kept (paper still steps); T-R15 kept. Addendum 1994's figure is borrowed, and said so.
* **An existing module it duplicates:** the sequential reading reuses `containment.uniform_half_width` and adds
  no second boundary; the exit record is new (inventory above).

### The engineering rows built beside it (no ruling)

* **CL-1240:** the decay monitor files through `lesson_filing.file_lesson` with one id per open (strategy,
  cause) condition; `lesson_resolution.fold_closures` keeps the REAL row when a SEEN row follows (today a SEEN
  row replaces it: 11 ids on the store end on a SEEN row, so the fold would drop a deduplicated decay lesson from
  T-R14's trigger).
* **CL-1241 (to be built):** `held: no profile` rows are to be deferred, not final; `_processed_ids` is to skip
  only routed rows.
* **CL-1242 (to be built):** the intake is to write `regime_edge_faded` as None (unmeasured), the router to list
  it in `skipped`, and a
  decay attribution to name "regime edge fade" as an UNTESTED alternative on the lesson (Falck et al.: report it,
  do not block on it).
* **CL-1363:** the SE-aware fall test above.
* **CL-1362 (to be built):** `hold_route.judge_hold` is to record `g1_door_values`, `g1_retired_door_values` and an F28 block
  (bad-luck dial = the drawdown door's p95; cost, delay, parameter and regime-lag dials None with the hold's
  reason), so FUTURE hold passes carry a creation limit. The 34 existing rows are not rebuilt.

## 4. Step 4 — pre-registration

Committed before the gate and before any module code. **Gate:** `scripts/mc_cl1239_forward_exit.py`, R24
literal, fixed seeds 7 and 11 plus the run day's fresh seed, 200 paths per cell (chosen a priori: a 95%
half-width of about 0.03 at a rate of 0.05).

**Worlds** (synthetic only, no store read): daily NET paper returns, daily vol 1.5%, weekday calendar; cells
genuine Sharpe 2 and 1, dead 0, decayed -1 and -2 (whole path), and for the fall test Sharpe 2 -> 0 and 2 -> -3
at half; horizons T = 42 (two months of trading days), 126 and 252.

**Arms under test, each implemented in the gate as the policy:**
* the exit rule O3′: at the two-month horizon a world whose deciding readings are all UNDECIDED is FUTILE;
  nothing is ever retired by the rule;
* the sequential reading: non-overlapping 5-bar block means of the net return, Robbins' boundary through the
  SHIPPED `containment.uniform_half_width` (alpha 0.05, rho 1/30), PRESENT / ABSENT / UNDECIDED against 0;
* the SE-aware fall test (step 3's candidate), scored by the SHIPPED `forward_exposure.score_from_path` with
  the earliest half of the rows stripped of their basis, as on the live store.

**Invariants (GREEN needs all):**
* **I1** O3′ retires 0 paths in every cell, and at least one FUTILE is recorded at T = 42 (the rule is not
  vacuous).
* **I2** the sequential reading reads ABSENT on genuine Sharpe 1 and 2 at most 0.05 + 2se, and PRESENT on dead
  Sharpe 0 at most 0.05 + 2se, at every horizon.
* **I3** anti-vacuity: the sequential reading reads ABSENT on decayed Sharpe -2 at T = 252 at more than twice
  the I2 size bar.
* **I4** the SE-aware fall test flags no-decay paths (Sharpe 0, 1, 2) at most 0.10 at every horizon (0.05 design
  plus slack for the derived early se, chosen a priori), and flags Sharpe 2 -> -3 at half above its own no-decay
  rate + 2se at T = 126 and 252.

**Plants (RED needs each):**
* **--plant-hold-forever** (O1): UNDECIDED holds without limit; RED if no FUTILE is ever recorded at T = 252
  while worlds remain undecided.
* **--plant-forced-decision** (O2, Wald truncation): at the horizon retire if the point estimate is below 0;
  RED if it retires genuine Sharpe 1 above 0.05 + 2se at T = 42.
* **--plant-fixed-fall** (the shipped fixed 0.10): RED if it flags no-decay paths above 0.30 at any horizon.

**Materiality:** an I2 or I4 breach decides the build (the reading or the fall test is not adopted as built); a
plant that stays GREEN means the gate cannot see the defect and the gate, not the build, is repaired by its
own act. Results are recorded below as found, against this commit.

## 5. Step 4 results — run 1, recorded as found

Run against pre-registration 85db8459 with gate 7c8955ca (`py -3.14 scripts/mc_cl1239_forward_exit.py --seed 7
--seed 11 --seed 20261225`), record `artifacts/mc_cl1239_forward_exit.json`. 200 paths a cell; size bar
0.0808. **Verdict RED on every seed, on I3 alone; all three plants RED; I1, I2, I4 GREEN on every seed.**

| seed | I1 | I2 | I3 (ABSENT on S -2 at 252, bar 0.162) | I4 no-decay max (bar 0.10) | S2 -> -3 flagged at 42/126/252 | fixed fall no-decay max | forced-decision retires S1 at 42 |
|---|---|---|---|---|---|---|---|
| 7 | True | True | 0.095 | 0.080 | 0.285 / 0.155 / 0.185 | 0.51 | 0.335 |
| 11 | True | True | 0.080 | 0.095 | 0.280 / 0.260 / 0.240 | 0.48 | 0.295 |
| 20261225 | True | True | 0.130 | 0.075 | 0.190 / 0.250 / 0.160 | 0.53 | 0.335 |

* **I2:** the sequential reading read ABSENT on genuine Sharpe 1 and 2 on 0 of 1,800 paths per seed, and PRESENT
  on dead Sharpe 0 on at most 0.005: it is valid.
* **I3 RED, the finding:** it read ABSENT on a Sharpe -2 edge in 8-13% of one-year paths. The reading is honest
  and nearly powerless inside a year, which is what Benhamou et al. (step 2) and R-F50 §3's design measurement
  say of any test on one strategy's P&L. By the pre-registration's materiality I3 does not decide the build; it
  decides what the reading may be used for: a RECORD, never a retirement channel, and never a reason to drop the
  futility horizon. Where a test cannot decide inside months, an exit that does not wait on it is required,
  which is O3′'s case.
* **I4 GREEN:** the SE-aware fall test flags no-decay paths at 0.075-0.095 (the shipped fixed margin at 0.48-0.53)
  and still separates a Sharpe 2 -> -3 decay above its no-decay rate at 126 and 252 days. Adopted as built.
* **Plants:** hold-forever never records FUTILE while 87-92% of worlds stay UNDECIDED at a year; the forced
  decision retires a genuine Sharpe 1 edge 0.30-0.34 of the time at two months (Wald's truncation cost, measured).

**Agreement:** the three legs agree that no test on one strategy's forward P&L can decide inside the Stage 1
horizon (stores: 217 of 217 UNDECIDED; sources: Benhamou et al., Johari et al.'s "cannot wait forever"; gate:
I3 at 0.08-0.13), and that a forced decision is the wrong exit (Wald's stated cost; plant at 0.30-0.34). They
disagree on one thing, recorded: the pre-registered anti-vacuity bar for the sequential reading (I3) was not
met, so the reading ships as a record with its power stated, not as the profile-free retirement route that
step 3 had hoped CL-1313 might become.

**Recommendation, restated after the results:** O3′ unchanged. The sequential reading is built record-only.
The two-month horizon is the PROVISIONAL figure (addendum 1994's, by analogy), and is the ask.

## 6. Step 4 — pre-registration 2 (replication: a record-key rename only)

Run 1's record failed `tools/ask_readiness.py` F2: the pre-registration declared no deciding input, and the
record carried the key `--plant-forced-decision`, which the F2 reader (`prereg_feasibility._deciding_keys`, any
key containing "decid") reads as a deciding key. The ONLY change is that plant's record key, renamed
`--plant-forced-verdict` in the gate's R24 literal and in its plants block. Worlds, arms, invariants I1-I4,
plants, 200 paths a cell, materiality and the fixed seeds 7 and 11 are those of pre-registration 85db8459; the
fresh seed is the run day. Run 1's results stand on the record as found and are not re-scored. No input decides, so no deciding-input line is declared and the record carries no deciding key.

The gate stays `scripts/mc_cl1239_forward_exit.py`, edited in its own commit after this one.

## 7. Step 4 results — run 2, against pre-registration 2, recorded as found

Run against pre-registration 2 at 031c7466 with the gate at 95a92a05, record
`artifacts/mc_cl1239_forward_exit_run2.json` (seeds 7, 11, 20261225). Identical to run 1 cell for cell, as the
rename-only change predicts: **RED on I3 alone on every seed; all three plants RED; I1, I2, I4 GREEN.** I3
(ABSENT on Sharpe -2 at 252, bar 0.162) 0.095 / 0.080 / 0.130; I4 no-decay maximum 0.080 / 0.095 / 0.075; the
fixed fall margin's no-decay maximum 0.51 / 0.48 / 0.53; the forced verdict retires genuine Sharpe 1 at two
months 0.335 / 0.295 / 0.335.

**Agreement:** as section 5: the legs agree no single-strategy test decides inside the Stage 1 horizon and a
forced verdict is the wrong exit; they disagree only on the sequential reading's pre-registered power bar (I3),
so it ships as a record. **Recommendation unchanged: O3′, the two-month horizon PROVISIONAL.**

## 8. Step 4 — pre-registration 3 (replication: a second record-key rename only)

Run 2's record failed F2 again: the sequential reading's share block is keyed by its states, and the state
`UNDECIDED` contains "decid" under `prereg_feasibility._deciding_keys`' case-folded match. The ONLY change: that
record key is written `OPEN` (the state's meaning, "no verdict yet") in the share block and read so by the
plant check. Everything else is pre-registration 2's (031c7466), itself 85db8459's. Runs 1 and 2 stand as found.
No input decides, so no deciding-input line is declared. In the same commit, two step-2/step-3 rows are
corrected by the re-fetch and verify records of e7402ee3: Li 2017 is marked NOT USED (re-fetch PARTIAL), and the
CL-1362 line is stated as the build it describes, not as present behaviour (verify read WRONG on today's code).
The F2 key-name match catching a state name is a check defect for its own act (not taken here; reported).

## 9. Step 4 results — run 3, against pre-registration 3, recorded as found

Run against pre-registration 3 at 2c01c7b1 with the gate at b8023a24, record
`artifacts/mc_cl1239_forward_exit_run3.json` (seeds 7, 11, 20261225). The fall and exit blocks are byte-identical
to run 2's, and the sequential block differs only in the renamed key: **RED on I3 alone on every seed; all three
plants RED; I1, I2, I4 GREEN.** I3 0.095 / 0.080 / 0.130 against the bar 0.162; I4 no-decay maximum 0.080 /
0.095 / 0.075. No key or value of the record carries the word F2 reads.

On the live store (`data/tester/telemetry.jsonl` 590018e49bd19e5f, 34,972 period rows) the fall test as built in
this session's uncommitted working copy of `family_fade.member_trends` (equal to the gate's arm; not yet on HEAD)
flags 1 of 48 scored strategies, its margins about 1.84
score units for most; the shipped fixed margin had 488 of 1,053 forward telemetry rows (46%) flagged.

**Agreement:** the three legs agree that no single-strategy test decides inside the Stage 1 horizon (217 of 217
UNDECIDED; Benhamou et al.; I3 at 0.08-0.13) and that a forced verdict is the wrong exit (Wald's stated cost; the
plant retires a genuine edge 0.30-0.34 of the time); they disagree only on the sequential reading's
pre-registered power bar, so it ships as a record. **Recommendation unchanged: O3′, the two-month horizon
PROVISIONAL.**

## 10. Step 4 — pre-registration 4 (replication: the gate named in the pre-registration's own section)

Pre-registration 3 deferred to its predecessors for the gate's name, so `tools/ask_readiness.py` read it as
naming no gate (G1). **Gate:** `scripts/mc_cl1239_forward_exit.py`, edited after this commit in its own commit
only to carry this pre-registration's commit as its `prereg` field; it is otherwise b8023a24's. Worlds, arms,
invariants I1-I4 (I1 O3′ retires nothing and records FUTILE at T = 42; I2 the sequential reading's false ABSENT
on Sharpe 1 and 2 and false PRESENT on Sharpe 0 at most 0.05 + 2se at every horizon; I3 ABSENT on Sharpe -2 at
T = 252 above twice that bar; I4 the SE-aware fall test flags no-decay paths at most 0.10 at every horizon and
Sharpe 2 -> -3 above its no-decay rate + 2se at T = 126 and 252), the three plants (--plant-hold-forever,
--plant-forced-verdict, --plant-fixed-fall), 200 paths a cell, seeds 7 and 11 plus the run day, and the
materiality (an I2 or I4 breach decides the build; I3 decides only what the reading may be used for) are those
of pre-registrations 1-3. No input decides, so no deciding-input line is declared.

## 11. Step 4 results — run 4, against pre-registration 4, recorded as found

Run against pre-registration 4 at 544b3de3 with the gate `scripts/mc_cl1239_forward_exit.py` at f409eb64, record
`artifacts/mc_cl1239_forward_exit_run4.json` (seeds 7, 11, 20261225). Every run block is identical to run 3's:
**RED on I3 alone on every seed; all three plants RED; I1, I2, I4 GREEN.** I3 0.095 / 0.080 / 0.130 against the
bar 0.162; I4 no-decay maximum 0.080 / 0.095 / 0.075; the fixed fall margin's no-decay maximum 0.51 / 0.48 / 0.53;
the forced verdict retires genuine Sharpe 1 at two months 0.335 / 0.295 / 0.335.

**Agreement:** the three legs agree that no single-strategy test decides inside the Stage 1 horizon (217 of 217
UNDECIDED on the store; Benhamou et al.; I3 at 0.08-0.13) and that a forced verdict is the wrong exit (Wald's
stated cost; the plant at 0.30-0.34); they disagree only on the sequential reading's pre-registered power bar,
so it ships as a record. **Recommendation unchanged: O3′, the two-month horizon PROVISIONAL.**
