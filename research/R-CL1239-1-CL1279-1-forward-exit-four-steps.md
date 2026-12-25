# R-CL1239-1 and R-CL1279-1 — how a forward strategy leaves the book when no test can decide on it. Four steps

**Four-step: step 1 of 4**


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
| A | Wald 1947, *Sequential Analysis*, Wiley, §3.8 pp. 61-63 | archive.org OCR of the book | *"If the sequential probability ratio test does not lead to a final decision for n ≤ n0, accept H0 at the [n0-th trial]"*; and of the truncated error bounds, *"These upper bounds may considerably exceed a(n0) and β(n0)"* | O2: a truncated test that FORCES a decision pays in error rate; Wald's form has no third outcome |
| A | Johari, Pekelis & Walsh, *Always Valid Inference*, arXiv 1512.04922v3 (Operations Research version not seen) | arXiv HTML, first 100k of 162k characters | §5.1: users stop at a rejection *"or at time M (in which case they do not reject the null unless the p-value at time M is also below α)"*; §4: *"a real user cannot wait forever… sacrifices some detection power"* | O3: at a cap the always-valid test does not accept the null, it fails to reject; CL-1313's test form |
| A | Waudby-Smith & Ramdas 2022, *Estimating means of bounded random variables by betting*, JRSS-B (arXiv 2010.09686v7) | arXiv HTML, first 100k of 230k characters | §2: data are *"[0,1]-valued random variables with conditional mean μ"* | CL-1313: an e-process needs bounded support, which P&L lacks without clipping; not adopted |
| A | Pepelyshev & Polunchenko 2015, *Real-time financial surveillance via quickest change-point detection methods*, Statistics and Its Interface (arXiv 1509.01570v2) | arXiv PDF, 14 pp., in full | §2: *"h > 0 is a detection threshold preset so as to achieve the desired level γ > 1 of the ARL to false alarm"*; §3: the score uses *"the centered and standardized n-th data point"* | CL-1363: a detection threshold is set against a false-alarm budget on standardised data; a fixed raw 0.10 has no stated false-alarm rate |
| A | Falck, Rej & Thesmar 2022, *When do systematic strategies decay?*, Quantitative Finance 22(11) (arXiv 2105.01380v1 read) | arXiv PDF, 45 pp., in full | §4 p.17: *"we are cognizant of the fact that we might have missed important (statistically-significant) proxies in both sets"* | CL-1242: an untested alternative is REPORTED beside an attribution, not used to block it |
| B | Benhamou, Saltiel, Guez & Paris 2019, *Testing Sharpe ratio: luck or skill?*, arXiv 1905.08042v2 (self-published; the authors appear to be at an asset manager, which sells management — not verified) | arXiv HTML, in full | §3.1: *"in the presence of auto correlation, this rule of thumb is wrong"*; Table 3: 150 daily periods need a Sharpe *"at least equal to 2.9"* at autocorrelation -30% | the opposing source: a single strategy's P&L decides slowly at any test; shapes the expectation that every test here has low power at months |
| B | Asikanius et al., *Clinical trials with interim analyses: Standardizing terminology*, arXiv 2410.01478 (regulatory and industry statisticians; preprint) | ar5iv render, in full | *"No claim is possible about whether a treatment effect is present or absent"* after a futility stop; *"non-binding futility analyses are generally preferable"* | O3: futility is a third outcome, distinct from shown-absent |
| E | Li 2017, *A Two-stage Online Monitoring Procedure for High-Dimensional Data Streams*, arXiv 1712.05074v1 (venue unconfirmed) | arXiv PDF, 35 pp., in full | §3.2.1: *"the control limit c is to show that it depends on the control limit h"* | argues AGAINST an uncalibrated first-stage trigger even when a second test confirms (CL-1363) |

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
