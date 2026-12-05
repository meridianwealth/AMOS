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
