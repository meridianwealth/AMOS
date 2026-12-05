# R-CL1086 — calibrating condition (d)'s anytime-valid stopping interval, by the four steps (F277 / CL-1086)

Session A11, worktree wt-A11, 2026-12-05. Cluster F277-D-GATE-CALIBRATION, row CL-1086,
owned by A11 (vault b4c946fa, door lines 29172741).

**What was ruled, and what was sent back.** Ledger addendum 1629, Hussain, verbatim:
*"switch condition accepted (d)"*. Since build 103a0de8, `promotion_judge.shortfall_ci_gate`
stops on `containment.uniform_half_width` (Z3), and still reports the 1.96 half-width as the
95% claim. The same addendum's RULINGS seam carries the send-back: *"R-F23-1's own send-back
(Singham & Schruben in full, and a calibration of (d) on our skewed shortfalls at realistic
look counts) is open, by four steps, with the switch standing meanwhile."*

The ask therefore has two parts: **(i)** read the grade-A source R-F23-1 rests on in full text;
**(ii)** calibrate (d)'s interval against our own skewed shortfalls at the look counts the T2
station actually makes. The switch itself is settled. This note does not re-open it, and no
option below goes back to a fixed coefficient (Z1 or Z2).

R2 check, before raising anything: `grep CL-1086` and `grep R-F23-1` over the ledger find the
ruling and the send-back above and nothing later. There is no disposition of the calibration
on record.

**Four-step: step 1 of 4**

## 1. Step 1 — break EVERY option alone, on our stores

Measurements: `research/measure_cl1086_shortfall_shape.py`, read-only over the live tree
`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod` on 2026-12-05. Its output is
`research/measure_cl1086_shortfall_shape.out.txt`; figures below are quoted from it.

### 1.0 What (d)'s sample is made of today (measured 2026-12-05)

* **M1, paper fills** (`data/tester/telemetry.jsonl`, the sum `scripts/t2_live_run._paper_fills_bps`
  takes): **77 fills across 48 strategies**. **44 of the 48 have one distinct per-fill value**
  (sd 0; paper charges the declared rate by construction, as that function's docstring says).
  The other 4 are two-valued (6.2 and 29.45 bps, an entry leg and an exit leg). The most active
  strategy, S-BG-0239, has **7 fills between 2026-09-01 and 2026-12-02**, about 0.08 a day.
* **M2, live fills** (`data/tester/live_orders.jsonl`): **the store does not exist; 0 rows.** No
  live per-fill shortfall has ever reached (d).
* **M3, the per-fill spread component** (the two stores `execution/quote_coverage.SPREAD_STORES`
  reads), half-spread per counted two-sided sample:

  | store : instrument | samples | mean bps | sd bps | skew | excess kurtosis |
  |---|---|---|---|---|---|
  | venue_fee_measurements : BTC-USD | 1,678 | 0.0381 | 0.2207 | **9.49** | **110.5** |
  | ibkr_quote_spreads : CHFZAR.FOREX | 155 | 0.6491 | 0.1139 | -0.67 | 0.31 |
  | ibkr_quote_spreads : EURUSD.FOREX | 29 | 0.0615 | 0.0250 | 1.10 | 0.21 |

  A live per-fill cost is fee + (fill − submission midpoint) (`exchange_rate_wire.realised_fill_cost`;
  a market-on-open fill is charged its fee alone, `t2_live_run` settlement). The fee is constant
  per venue and size, so **the spread and the seconds-long move are the dispersion (d) will see.**
  The seconds-long move is UNMEASURED (no live fill carries a reference quote).
* **M4, (d)'s limit** (`data/tester/t2_status.json`, 0.25 × `dial_bps`, 46 strategies with a dial):
  min **0.338**, p25 3.60, median **5.46**, max 40.0 bps.
* **M5, where the floor decides.** The anytime-valid width at n = 30 is 0.668 × sd, so (d) stops at
  the 30 floor whenever sd < 1.497 × limit: **sd below 0.506 bps at the tightest limit, 8.18 bps at
  the median.** Every measured spread sd (0.025 to 0.221 bps) is under both, so **on every measured
  instrument (d) would stop at n = 30, and the width, Z3 or any other, never chooses the stop.**
* **The look counts.** A look is one per fill (looks between fills repeat the same sample). At
  0.08 fills a day the most active strategy reaches 30 fills in about a year. Where the floor decides,
  the stop is the first look; the number of looks the width must survive is **one**.

**What this places beside the gate's 0.81-0.83.** That cell (`research/R-F268-live-order-path-four-steps.md`
§6.2) is a design with sd 1 against a limit of 0.333 (sd / limit = 3.0, twice the 1.497 at which the
floor stops deciding), on 10 looks, and counts coverage among the roughly 370 of 20,000 worlds that
stopped. **No measured instrument sits in that regime.** It is a real property of Z3 at sd / limit near
3; it is not, on today's stores, a property of the T2 station.

### 1.1 The regime the stores DO put (d) in: the floor, on a skewed shape

**M6/M7, resampled from our own store** (30 per-fill half-spreads iid, 20,000 draws, seed 20261205;
a constant fee moves nothing): how often the interval each option reports contains the store's own
mean, and the worst miss beyond the interval.

| shape | K0 shipped (1.96 at 30) | K1 anytime-valid at 30 | K2 1.96 at 60 | K3 Johnson centre at 30 |
|---|---|---|---|---|
| BTC-USD | **0.562**, worst miss 0.038 bps | 0.567, 0.032 | 0.717, 0.032 | 0.565, 0.032 |
| CHFZAR.FOREX | 0.935, 0.050 | 0.998, 0.021 | 0.945, 0.031 | 0.936, 0.057 |

**The finding of step 1, and it is not the one the send-back expected.** On BTC's shape the reported
95% interval covers the mean **56% of the time at the floor, and the anytime-valid interval 57%**. The
cause is not a stopping coefficient: half-spreads are almost always one tick with rare large spikes
(skew 9.5), so most 30-fill samples contain no spike, report s ≈ 0 and a mean below the true one. **No
multiplier on s can cover a sample whose s is zero.** Against materiality: the worst miss is 0.038 bps
against BTC's limit of 40 bps (a thousandth of it). On CHFZAR the worst miss, 0.05 bps, is 15% of the
tightest FX limit (0.338).

### 1.2 Each option, broken alone

**K0 — Z3 as shipped: stop on the anytime-valid width, report 1.96 as the 95% claim.**
Breaks: (i) where the floor decides (every measured instrument) the stop is a single fixed-n reading
and the anytime-valid width is idle; the reported interval's coverage is then the fixed-n figure,
0.562 on BTC's shape, 0.935 on CHFZAR's. (ii) Where sd / limit is near 3 (the gate's design, no
measured instrument), coverage among stops is 0.81-0.83 at 10 looks on skew (§6.2 of the F268 note).
(iii) The interval it reports (1.96) is not the interval it stopped on, so the record's "95%" is a
fixed-n claim made at a data-chosen n.

**K1 — Z3, and report the anytime-valid interval itself as the claim.**
Breaks: (i) on BTC's shape it covers 0.567: no better than K0, because s ≈ 0 defeats every width;
(ii) it is about twice as wide, so (c) and (d) would report one interval against two bounds; a reader
of the record must not take that as two checks; (iii) it changes what T-R3's record SAYS (the 95%
figure), which is a change to the testing spec's wording, not only to arithmetic.

**K2 — Z3, with the floor raised to 60 fills.**
Breaks: (i) coverage on BTC's shape rises only to 0.717, still far below 0.95; (ii) at 0.08 fills a
day it doubles the wait to the first possible promotion, about two years for the most active strategy;
(iii) 30 is the testing spec's own floor (T-R3; `containment.FLOOR_N`, *"T-R3's own fill floor"*):
raising it re-opens a settled number, a decision-path figure that is Hussain's.

**K3 — Z3, with Johnson's (1978) skew correction of the reported interval's centre.**
Breaks: (i) 0.565 on BTC's shape: the correction is a third-moment estimate from the same 30 points,
which see no spike either; (ii) on CHFZAR it slightly worsens the worst miss (0.057 vs 0.050);
(iii) it adds a moment estimate that is itself unstable at n = 30 on a kurtosis-110 shape.

**K4 — a variance floor: s is never taken below a declared per-instrument dispersion.**
Breaks: (i) the registry declares no per-instrument dispersion; any floor is a NEW NUMBER in a decision
path (drill step 6: stop and park for the sitting); (ii) a floor set from the store's own sd would make
(d) read the store, not the strategy's fills, and the store is quote samples seconds apart, not fills.

**K5 — Stein's two-stage procedure: the variance from the first 30 fills alone fixes the final n.**
Breaks: (i) where the floor decides it is K0 exactly (N = 30); (ii) its exactness is a normal-theory
result (the pilot variance independent of the mean), which a skew-9.5 shape breaks; (iii) a fixed N
cannot react to a pool whose dispersion changes when a new venue or size joins it.

**K6 — a bounded-range confidence sequence (betting / empirical-Bernstein), which uses a declared
upper bound on a per-fill shortfall instead of the sample variance.**
Breaks: (i) it needs that bound per venue and instrument, a new decision-path number (as K4); (ii) a
bound set too low is silently wrong when a fill exceeds it, a bound set high makes (d) unreachable at
our fill rate; (iii) no module in the estate computes one (to be confirmed by the inventory in step 2).

**K7 — keep K0, and record beside (d)'s verdict which regime decided it (the floor or the width) and
whether the sample can see the shape's tail (for example, the share of fills at the sample's modal
value).**
Breaks: (i) it changes no verdict, so a sample with s ≈ 0 still passes (d) at the floor; (ii) a
"tail not seen" flag needs a rule for when to raise it, which is a threshold; if it decides anything
it is a new number; (iii) it is a reading, and readings nobody acts on decay.

### 1.3 Two observations for routing, not defect claims

* **(d)'s limit on the tightest pool sits below every value in its own sample.** S-BG-7669
  (CHFSGD.FOREX): `dial_bps` 1.3522 (`t2_status.json`, the rates alone: buy 0.6761 + sell 0.6761),
  so the limit is 0.338 bps, while its paper fills read 6.2 and 29.45 bps. With sd 11.6 no width
  reaches 0.338 before thousands of fills. Whether (d)'s dial is meant to exclude the conversion and
  flat parts the fills carry is R4's question (step 4, who consumes the value), and step 2 routes it.
* **A two-valued paper sample is not noise.** An entry leg and an exit leg differ deterministically;
  (d) reads their difference as sampling variance. Routed in step 2 with the first.

### 1.4 Step-1 summary (no recommendation yet; that is step 3)

On today's stores (d) never stops anywhere but the 30 floor, so its stopping width is idle and the
calibration that decides coverage is the fixed-n one at n = 30. On our most skewed shape that coverage
is about 0.56 for every width, because the samples cannot see the tail; the miss is a thousandth of
that instrument's limit. The 0.81-0.83 cell is real for Z3 at sd / limit near 3, a regime no measured
instrument is in. Every option that would raise coverage on the skewed shape (K2, K4, K6) needs a new
or re-opened decision-path number.

**Four-step: step 2 of 4**

## 2. Step 2 — the sources, fetched, quoted from FULL TEXT, and graded

Every quote below was checked by this session against the text extracted with pypdf from the PDF
the URL served (whitespace, hyphenation and ligatures normalised; nothing else). The PDFs' sha256
prefixes are given so the bytes can be re-fetched and compared. Grades use addendum 411's scale.

### 2.1 Sources read in full text

| # | Source (full https:// URL that served the text) | Grade | Quote (full text, verified) | Bears on |
|---|---|---|---|---|
| S1 | Singham & Schruben, "Finite-sample performance of absolute precision stopping rules", INFORMS J. Computing 24(4):624-635, 2012; https://calhoun.nps.edu/server/api/core/bitstreams/849dbbf4-e658-410c-91cf-c5c46d9fe9be/content (sha256 63d27532e93983ba; a U.S. Government work) | A (peer-reviewed; replicated only by the authors' own analytics against their own simulation) | abstract, p. 624: *"we show that this rule will lead to a bias in coverage even if all of the assumptions supporting the procedure are true"*; *"it is optimal to increase the confidence coefficient used in the stopping rule"*. §1, p. 624: *"Stopping may occur when the sample variance is small, but the observations may not be centered near the true mean."* §6, p. 632: *"coverage is worse than what it would be for standard normal data, because the assumptions of the procedure are not met."* p. 633: *"The confidence coefficient of the procedure must be much higher than the coverage desired to compensate for the nonnormality or dependence of the underlying data."* p. 633: *"More research is needed to determine what adjustments must be made in the cases where the output distribution is completely unknown."* §3, p. 627: *"most practitioners start with a higher value of k to avoid stopping early."* §6, p. 633: *"One rule checks the stopping condition every five observations instead of after each one."* | R-F23-1's own grade-A basis, now read in full. The quote at `promotion_judge.py` (the STOP_Z comment) is verbatim. **Scope that the quote did not carry:** the rule studied starts at k = 2, not 30, and reports X̄ ± δ; the analytic results are for normal data only; the skewed case is Exp(1) by simulation; heavy tails beyond Exp(1) and starting samples above 2 are not studied |
| S2 | Singham & Schruben, "Analysis of sequential stopping rules", Proc. 2009 Winter Simulation Conference, pp. 723-730; https://www.informs-sim.org/wsc09papers/070.pdf (sha256 afc12151e6d1f9e9) | B (conference proceedings, review not established; the authors' own earlier version; nothing sold) | §1, p. 723: *"The extent of the loss depends on the level of output precision required by the procedure."* §4, p. 727: *"If the first few observations happen to be close together, the stopping rule could be met before a sample that represents the variance of the data can be collected."* §2, p. 724: *"Sequential stopping rules will lead to coverage that is less than desired."* | The mechanism step 1 measured on BTC's shape (a sample that has not seen the variance), named by the source |
| S3 | Howard, Ramdas, McAuliffe & Sekhon, "Time-uniform, nonparametric, nonasymptotic confidence sequences", Ann. Statist. 2021; https://arxiv.org/pdf/1810.08240 (v10, sha256 af405f91fa3fde0e) | A | p. 2, (P3): *"we make no assumptions on the stopping rule used by an experimenter to decide when to end the experiment, or when to act on certain inferences"*. §5, p. 18, on the "Naive SN" strategy, which *"plugs the empirical variance estimate ... into the two-sided normal mixture (14)"*: *"It ignores the facts that the observations are not sub-Gaussian with respect to their true variance and that the variance is estimated. This strategy is similar to that of Johari et al. (2017) and does not guarantee coverage."*; *"coverage rates can easily be inflated for asymmetric, heavy-tailed distributions, as we illustrate"*; on Ber(0.01): *"The naive self-normalized strategy, on the other hand, yields confidence intervals that are too small and fail to control false positive rate."*; on a three-point law that *"takes value 20 with probability 0.01"*: *"In this most difficult case, only the empirical-Bernstein strategy yields tight intervals while controlling false positive rates."* | **The decisive source.** `containment.uniform_half_width` plugs the sample variance into the two-sided normal mixture: it IS the "Naive SN" strategy. The paper that supplies its formula says it does not guarantee coverage on rare-spike data, which is BTC's shape (step 1, §1.1). The anytime guarantee (P3) belongs to the known-variance boundary, not to Z3 as shipped |
| S4 | Waudby-Smith & Ramdas, "Estimating means of bounded random variables by betting", JRSS-B 2024; https://arxiv.org/pdf/2010.09686 (sha256 d783b1200025fbdf) | A (as fetched a preprint, v. 2022-08-29) | abstract, p. 1: *"the classical problem of estimating an unknown mean from bounded observations"*; *"our bounds are adaptive to the unknown variance, and empirically vastly outperform existing approaches based on Hoeffding or empirical Bernstein inequalities"* | K6: the honest repair needs a KNOWN bound on each observation. A per-fill shortfall bound per venue is a number nobody has declared |
| S5 | Hesterberg, "What teachers should know about the bootstrap", The American Statistician 69(4), 2015; https://arxiv.org/pdf/1411.5279 (sha256 80e30e7435f9860a) | A (published version; the 5000 figure is the author's asymptotics plus his own simulation) | §4.5: *"The usual rule in statistics, of using classical t methods if n ≥ 30 and the data are not too skewed, is imprecise and inadequate."*; *"requires n ≥ 5000 for a 95% interval or two-sided α = 0.05 test, for an exponential population."* §5.6: *"All of the intervals badly under-cover on the right—the intervals are not long enough on the right side."* §8: *"For small samples it would be reasonable to make less than a full correction for skewness, because skewness is hard to estimate in small samples."* | **Argues the other way from T-R3's floor:** n = 30 is far from enough under skew 2; BTC's is 9.5. Also against K3 (a skew correction estimated from 30 points) |
| S6 | Boos & Hughes-Oliver, "How large does n have to be for Z and t intervals?", The American Statistician 54(2), 2000; read as the 1998 preprint https://www4.stat.ncsu.edu/~boos/papers/clt5.pdf (sha256 eb29a9ff899a7af9) | A for the journal text; the preprint may differ | §1: *"it depends mostly on the skewness of the X density"* (verified with the text layer's letter-spacing removed; the rest of the text layer is too garbled to verify) | Supports S5's direction only. Its rule of thumb and tables could not be verified from the bytes and are NOT USED |

### 2.2 NOT USED (full text not reached, or not verifiable by this session)

Chow & Robbins 1965 and Glynn & Whitt 1992 (Project Euclid served empty pages twice); Johnson 1978
(JSTOR, not reached even at abstract depth); Rhiel & Chaffin 1996 (read by a research leg through a
summariser only, so its quotes are not verified against bytes); Singham's 2010 thesis (downloaded,
not read); Boos & Hughes-Oliver's tables and rule of thumb (garbled text layer). S1 cites Chow-Robbins
and Glynn-Whitt for asymptotic validity as δ → 0; that is second-hand here and decides nothing.

### 2.3 What the full texts change against step 1

* **R-F23-1's grade-A basis, read at last, supports the direction it was cited for and not the
  regime we are in.** S1 recommends raising the stopping coefficient for normal data starting at
  k = 2. Our rule starts at 30, the stop is decided by the floor on every measured instrument (step 1,
  M5), and S1 says plainly that for an unknown distribution *"more research is needed"*. The STOP_Z
  comment quoted S1 accurately; what it left out is the scope.
* **Z3 as shipped is S3's "Naive SN", which S3 says does not guarantee coverage on asymmetric,
  heavy-tailed data.** That is what step 1 measured (0.567 at the floor on BTC's shape). The ruled
  switch is still better than Z2 in the near-floor regime (the F268 gate's own table). But the claim
  that (d) is "anytime-valid" holds only where the sample variance is close to the true one. The
  record's word "anytime-valid" (promotion_judge's reason text) overstates it on skewed data.
* **The honest repair S3 and S4 offer (empirical Bernstein or betting) needs a declared range per
  observation.** That is K6, and its bound is a new decision-path number (drill step 6). No module in
  the estate computes either: `tools/capability_inventory.py --check bernstein` and `--check hoeffding`
  find no module; `--check "confidence sequence"` finds only the mc_ harnesses
  (`scripts/mc_anytime_valid_gate.py`, `scripts/mc_live_edge_monitor.py`, `scripts/mc_prior_update.py`).
* **S5 and S6 argue the other way from the 30 floor itself.** On BTC's shape no floor this estate's
  fill rate can reach would bring coverage to 0.95 (step 1: 0.717 at 60). So coverage at the floor
  cannot be repaired by n. It can be repaired only by a bound (K6), or made honest by saying what the
  reading does and does not claim (K7).
* **Materiality is the source-free fact that decides the urgency.** On BTC's shape the worst miss is a
  thousandth of the limit. The precision claim (true half-width within the limit) holds by orders of
  magnitude wherever the floor decides. The coverage failure is real; on today's stores it does not
  move any verdict.

### 2.4 Routing the two §1.3 observations (R4)

Step 1 noted that the tightest pool's limit (S-BG-7669, 0.338 bps) sits below every value in its own
sample (6.2 and 29.45 bps), and that a two-valued entry/exit sample is read as noise. R4, in order:
(1) our cached data: `t2_status.json` gives `dial_bps` 1.3522 (rates only) beside an at-notional
total of 3,203.55 bps; (2) `shortfall_ci_gate`'s own docstring: *"95% CI half-width of mean shortfall
≤ 25% of the cost dial"*, and nothing on which dial; (3) provenance: the F68 note in
`t2_promotion_gate` says (d) is *"unchanged: its "25% of the dial" with n counted in fills is the
testing spec's own words (T1_exit_up)"*; (4) consumer: `t2_promotion_gate` passes the same
`cost_dial_bps` to (d) that `contain_cost` reads as the ROUND-TRIP dial and halves. **Clause (a): two
owners read one value two ways.** (c) converts the round trip to per fill; (d) sets per-fill
shortfalls against 25% of the round trip. That is a contradiction between owners and is the finding,
not a question of which is right. It is outside CL-1086's ask (which is (d)'s width, not its limit),
and its effect here is conservative: (d) holds. **It is a candidate fault for the door, sent to
amos-assistant with this note**, not built here.

**Four-step: step 3 of 4**

## 3. Step 3 — refine, and the recommendation with its reason (BEFORE any pre-registration)

### 3.1 Refinements considered (no new option is added, so step 1 needs no new leg)

* **K7 sharpened.** Steps 1 and 2 give K7 its content. Two readings beside (d)'s verdict, neither of
  which decides anything: **`regime`**, `"floor"` when the stop came at the first look (n = 30, the
  width already inside the limit there) and `"width"` otherwise; and **the reason text corrected**,
  so it no longer says the stopping width is "anytime-valid" without qualification. It says it is the
  normal-mixture boundary with the sample variance plugged in, which S3 (p. 18) says *"does not
  guarantee coverage"* on asymmetric, heavy-tailed data. No threshold is introduced: `regime` is read
  from n alone, and the wording is a fact about the arithmetic. A "tail-blind" flag (step 1, K7 (ii))
  is dropped: it would need a threshold, which is a new number.
* **K6 kept as the honest repair, and deferred.** S3 and S4 agree that only a bounded-range method
  (empirical Bernstein or betting) controls coverage on rare-spike data. Its per-venue range is a new
  decision-path number (drill step 6), so it is not built here. It becomes worth asking for when (d)
  first reads a live sample whose regime is `"width"`, because that is when coverage can move a verdict.
* **K1, K2, K3, K4, K5 stay broken** as step 1 left them: none lifts coverage on BTC's shape (0.567,
  0.717, 0.565, —, = K0), and K2 and K4 need a re-opened or new number.

### 3.2 The recommendation, and its reason

**R-CL1086-1: keep the ruled switch (Z3) exactly as it stops today, and build K7: record which regime
decided each (d) verdict, and correct the record's claim about the interval. Ask for K6 (a declared
per-venue shortfall range and an empirical-Bernstein width) only when (d) first reads a live sample
in the `"width"` regime.**

Reasons, each from steps 1 and 2:

1. **The calibration Hussain asked for is measured, and it says the width is not where coverage is
   decided today.** On every measured instrument (d) stops at the 30 floor (step 1, M5). The 0.81-0.83
   cell belongs to a regime (sd / limit near 3) that no measured instrument is in.
2. **Where the floor decides, no width fixes coverage on skewed data** (step 1, M7: 0.562 to 0.717 on
   BTC's shape across K0-K3). S3 says why: the plug-in variance is the weak part, not the coefficient.
3. **The miss is immaterial today.** The worst miss is 0.038 bps against BTC's 40 bps limit, and the
   precision claim holds by orders of magnitude at the floor. Building a repair that needs a new
   decision-path number, for a miss that moves no verdict, outruns its evidence (S9).
4. **The record must not claim more than the arithmetic gives.** Today's reason text says
   "anytime-valid". On skewed data that is not true (S3). K7 makes the claim honest at no cost and
   records the one fact (the regime) that says when K6 becomes worth asking for.
5. **It re-opens nothing.** The switch to Z3 is ruled (addendum 1629), T-R3's floor stays 30, and the
   95% figure stays T-R3's reported figure. It duplicates no module: `regime` is computed from (d)'s
   own n.

### 3.3 What step 4 must be able to overturn

* **If, in simulated worlds at our measured sd / limit ratios, (d) does NOT stop at the floor in at
  least 99% of the worlds that stop,** reason 1 falls. K7 alone is then not enough, and K6 is asked
  for now.
* **If, at those ratios, the mean's error among stops ever exceeds the limit at its 99th percentile**
  (on any shape, including the resampled BTC and CHFZAR shapes and S3's three-point law), reason 3
  falls. The miss would then be material, and K6 is asked for now.
* **If K0 at the floor covers at least 0.95 on the resampled BTC shape,** step 1's finding did not
  replicate. The correction of the record's wording (K7's second half) then rests on S3 alone, and the
  note says so.
* **Planted and healthy:** at the F268 design ratio (sd / limit = 3.0) the regime must read `"width"`
  for most stops (a plant that the regime reading can tell the two regimes apart); on normal data at a
  measured ratio, coverage at the floor must be at least 0.93 (the healthy twin).

**Four-step: step 4 of 4**

## 4. Step 4a — pre-registration (committed before the gate script and before any code)

**Simulation leg:** scripts/mc_cl1086_d_gate_calibration.py (a gate with an R24 literal). It is
committed ALONE after this section and before any run of record. Seeds: fixed **20261205** and
**7**; fresh, **the run day's ordinal** (`date.toordinal()`), printed in the results. Every
criterion is judged **per seed, per shape and per ratio**, never pooled. Inputs are read-only from
the live tree: `data/health/venue_fee_measurements.jsonl` and `data/health/ibkr_quote_spreads.jsonl`
(the counted two-sided half-spreads, as step 1's M3 reads them).

* **Worlds:** 20,000 per seed per (shape, ratio). A world draws per-fill shortfalls iid from its
  shape and looks once per fill from n = 30 up to a horizon of 230 fills (200 distinct looks). It
  stops the FIRST time the shipped stopping width, `containment.uniform_half_width(s², n)`, is at or
  below the limit. That is (d)'s rule as built at 103a0de8. The reported interval is
  mean ± 1.96·s/√n, as `shortfall_ci_gate` reports.
* **Shapes (6):** normal; t with 3 degrees of freedom; lognormal sigma 0.75 (the F268 gate's
  skewed shape); S3's three-point law (−1.408 and 1 with probability 0.495 each, 20 with probability
  0.01); the resampled BTC-USD half-spread store (1,678 samples); the resampled CHFZAR.FOREX
  half-spread store (155 samples). The true mean and sd are the shape's own (the store's own for the
  resampled ones).
* **Ratios r = sd / limit (limit = sd / r):** the measured ratios **0.0055** (BTC's spread sd against
  its own 40 bps limit), **0.34** (CHFZAR's sd against the tightest FX limit, 0.338) and **0.65** (a
  stress: the largest measured sd against the smallest measured limit); and the planted ratio
  **3.0** (the F268 gate's design, sd 1 against a limit of 0.333).
* **Read per cell:** the share of worlds that stop; among stops, the share stopping at n = 30
  (`regime` = `"floor"`); the coverage of the reported interval; the 99th percentile of
  |mean − true mean| / limit.

**Criteria** (each judged at every measured ratio, on every shape, on every seed):

* **C1 (reason 1, §3.3):** the share of stops at n = 30 is **>= 0.99**. If it fails anywhere, K6 is
  asked for now.
* **C2 (reason 3, §3.3; materiality):** the 99th percentile of |mean − true mean| among stops is
  **<= 1.0 × the limit**. The gate claims the mean is known to within the limit, so a larger error is
  material. If it fails anywhere, K6 is asked for now.
* **C3 (replication; reported, not a RED):** K0's coverage at the floor on the resampled BTC shape at
  r = 0.0055 is **< 0.95**. If it is >= 0.95 on a seed, the note says that the K7 wording rests on S3
  alone.
* **P1 (plant, RED as planted):** at r = 3.0 on the normal shape, the share of stops at n = 30 is
  **< 0.5**. The regime reading must tell the width regime from the floor regime. If P1 does not read
  as planted, the regime field cannot be trusted and K7 is not built as specified.
* **T1 (healthy twin):** at r = 0.34 on the normal shape, coverage of the reported interval is
  **>= 0.93**.

**Verdict:** GREEN when C1 and C2 hold in every measured cell, P1 reads as planted and T1 holds, on
every seed. C3 is reported beside it. Any other outcome is RED, and §3.3 says which recommendation
falls.

**Also reported, not judged:** every cell at r = 3.0 on every shape (the regime the F268 gate
measured), and the stop share.

## 5. Step 4c — results, against the pre-registration abaf0c90

The gate, scripts/mc_cl1086_d_gate_calibration.py, was committed ALONE at 8ab4ff01 after abaf0c90.
Run of record on 2026-12-05, seeds 20261205, 7 and 739955 (the day's ordinal): exit 1, **VERDICT
RED**. Raw output: `artifacts/mc_cl1086_d_gate_calibration/run_2026-12-05.txt`.

### 5.1 The cells (seed 20261205; the other two seeds agree to within 0.004 on every judged figure)

Each cell gives stop share / share of stops at n = 30 / coverage of the reported interval / p99 of
|mean − true mean| ÷ limit / median stop n.

| shape | r = 0.0055 | r = 0.34 | r = 0.65 (stress) | r = 3.0 (planted, not judged) |
|---|---|---|---|---|
| normal | 1.0 / 1.0 / 0.941 / 0.003 / 30 | 1.0 / 1.0 / **0.939** / 0.160 / 30 | 1.0 / 1.0 / 0.941 / 0.306 / 30 | 1.0 / **0.0** / 0.948 / 0.832 / 88 |
| t3 | 1.0 / 1.0 / 0.943 / 0.003 / 30 | 1.0 / 0.999 / 0.948 / 0.171 / 30 | 1.0 / 0.991 / 0.946 / 0.319 / 30 | 0.996 / 0.008 / 0.939 / 0.809 / 70 |
| lognormal | 1.0 / 1.0 / 0.900 / 0.003 / 30 | 1.0 / 1.0 / 0.906 / 0.173 / 30 | 1.0 / 0.994 / 0.906 / 0.315 / 30 | 0.999 / 0.023 / 0.886 / **1.037** / 73 |
| three-point (S3) | 1.0 / 1.0 / 0.863 / 0.003 / 30 | 1.0 / 1.0 / 0.867 / 0.190 / 30 | 1.0 / 0.997 / 0.864 / 0.363 / 30 | 0.999 / 0.072 / 0.861 / 0.876 / 32 |
| BTC store | 1.0 / 1.0 / **0.559** / 0.004 / 30 | 1.0 / 1.0 / 0.563 / 0.214 / 30 | 1.0 / **0.960** / 0.556 / 0.346 / 30 | 0.991 / 0.546 / 0.556 / 0.452 / 30 |
| CHFZAR store | 1.0 / 1.0 / 0.939 / 0.003 / 30 | 1.0 / 1.0 / 0.937 / 0.162 / 30 | 1.0 / 1.0 / 0.938 / 0.304 / 30 | 1.0 / 0.000 / 0.943 / 0.865 / 88 |

### 5.2 Each criterion, as written

* **C1 FAILS in one cell on every seed:** the BTC store at the stress ratio 0.65 stops at n = 30 in
  **0.960 / 0.962 / 0.962** of stops (seeds 20261205 / 7 / 739955), against >= 0.99. Everywhere else
  C1 holds (lowest 0.991, t3 at 0.65). The mechanism is the BTC shape's spikes: a sample of 30 that
  does contain one has an s large enough that the width, not the floor, decides. Ratio 0.65 is the
  pre-registered stress (BTC's sd against the tightest FX limit), a pairing no strategy has. The
  measured pairings (0.0055 and 0.34) hold C1 at 1.0. **That is a reason to read the failure, not to
  set it aside.**
* **C2 HOLDS everywhere:** the largest p99 of |mean − true mean| among stops at a measured ratio is
  ~~**0.363 × the limit** (three-point, 0.65)~~ *(struck 2026-12-05: that is seeds 20261205 and
  739955; `tools/verify_claims.py` read the run and found seed 7 higher)* **0.368 × the limit**
  (three-point, 0.65, seed 7; 0.363 on the other two seeds). The mean is known to within the limit the gate claims.
* **C3 replicates on every seed:** coverage at the floor on the BTC store at r = 0.0055 is **0.559 /
  0.560 / 0.562**, as step 1 measured (0.562).
* **P1 reads as planted:** at r = 3.0 on normal shortfalls the floor share is **0.0** on every seed.
  The regime reading tells the two regimes apart.
* **T1 holds:** normal at r = 0.34, coverage **0.939** (>= 0.93) on every seed.
* **Reported, not judged:** at the planted ratio 3.0, lognormal's p99 error reaches **1.04 × the
  limit**. The one material miss in the run is in the regime the F268 gate designed, which no measured
  strategy is in.

### 5.3 What the results do to the recommendation (§3.3, applied as written)

* **C1 failed, so by §3.3 "K6 is asked for now".** Reason 1 of §3.2 ("the width is not where coverage
  is decided today") holds at both measured ratios and fails at the stress ratio. On a shape like BTC's
  the width can decide a few percent of stops before any strategy's dispersion approaches its limit.
  **K6 (a declared per-venue shortfall range and an empirical-Bernstein width) moves from "ask later"
  to an ask now**, as R-CL1086-2. Its range is a new decision-path number, so it is Hussain's (drill
  step 6), and it is sent with this note.
* **C2 held, so reason 3 stands:** no miss at a measured or stress ratio is material.
* **K7 stands and is built:** P1 shows the regime reading can be trusted, and C3 shows the record's
  "anytime-valid" wording overstates coverage on our most skewed shape.
* **The stop itself is unchanged.** Z3 stays exactly as ruled.

**Agreement:** the three legs AGREE that the width is idle wherever the floor decides, and that the
plug-in variance, not the coefficient, is what fails on skewed data. Our stores (step 1: 0.56 at the
floor on BTC), the literature (S3 p. 18: the plug-in normal mixture *"does not guarantee coverage"*;
S1: *"more research is needed"* for unknown distributions) and the simulation (C3: 0.559-0.562) all
say so. They DISAGREE on one point: S1's remedy (raise the coefficient) cannot help a sample whose s is
near zero, and our stores are that case. The simulation also finds what neither source predicted: at
the stress ratio, the same spikes that make s ≈ 0 in most samples move the stop off the floor in
about 4% of them (C1).

### 5.4 Dated note, 2026-12-05: the two checkers' records

* `tools/verify_claims.py` (record `research/R-CL1086-d-gate-calibration.verify.json`) found one
  claim WRONG: C2's maximum was stated from one seed. It is corrected in place above. It changes no
  criterion (0.368 is far under 1.0). Its UNVERIFIABLE line is S3's quote, an external source.
* `tools/refetch_check.py` (record `research/R-CL1086-d-gate-calibration.refetch.json`) could not read
  the PDFs itself: S01 and S02 UNFETCHABLE (compressed streams), S03-S05 SUMMARY-ONLY. Its record is
  committed as it reads. Every step-2 quote was checked by this session against pypdf text of the
  served bytes, and the sha256 prefix of each PDF is in §2.1, so anyone can re-fetch and compare.
  The checker's own run did not confirm them, and the ask carries that fact.
