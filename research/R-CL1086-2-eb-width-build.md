# R-CL1086-2 — building K6 for condition (d): a declared range and an empirical-Bernstein width, by the four steps (F277 / CL-1086)

Session A1, worktree wt-A1, 2026-12-21. Cluster F277-D-GATE-CALIBRATION, row CL-1086, re-handed
2026-12-18 (batch B-2026-12-18, Hussain "approved"). The earlier note,
`research/R-CL1086-d-gate-calibration.md` (A11, READY), is the research this build stands on. Its
sources S3 (Howard et al. 2021) and S4 (Waudby-Smith & Ramdas 2024) were read in full there and are
not re-fetched here.

**The ruling, and its trigger.** Ledger addendum 1654, RULINGS: *"CL-1086 RULED by Hussain, "yes":
R-CL1086-2 approved, a declared per-venue upper range on a per-fill shortfall and an empirical-Bernstein
width for condition (d), built when (d) first reads a live sample whose regime is "width"."* R2 check:
`grep R-CL1086-2 MILESTONE_LEDGER.md` finds addenda 1643 (asked) and 1654 (ruled), and no build. The
method (K6) is ruled. What is NOT ruled is which numbers the declared range takes, which EB form is
used, and what (d) does with a fill outside the range. Those are this note's four steps, and the
result is built PROVISIONAL on them.

## Step 1 — the trigger, measured, and every option broken alone on our stores

Measurement: `research/cl1086_2/measure_step1.py`, read-only over the live tree's
`data/tester/t2_status.json` (as_of 2026-12-21). Output: `research/cl1086_2/measure_step1.out.txt`.

### 1.0 The trigger has fired (own measurement, derived from data)

The live T2 station still prints the pre-K7 reason ("anytime-valid"), so it records no `regime`. The
regime is computed here with K7's own rule (`promotion_judge.shortfall_ci_gate`: `"floor"` when
`uniform_half_width(var, FLOOR_N) <= limit`, else `"width"`) from the station's own readings:

* Pool `(buy_and_hold, ibkr)`: **33 members, one fill each, pooled n = 33.** The 33 values are each
  member's own `mean_bps` (n = 1), so the pool is rebuilt exactly: min 20.17, max 176.06, mean 47.61,
  **sd 39.69 bps** (the station's printed 95% half-width, 13.541, is 1.96 × 39.686 / √33: they agree).
* The plug-in width at n = 30 is **26.49 bps**; the members' (d) limits (0.25 × round-trip dial) run
  11.67 to 101.23 bps, median 17.88. **25 of the 33 members read regime "width", 8 read "floor".**
* Every other pool has n below 30 or a single repeated value.

So (d) reads a live sample whose regime is "width": the trigger written into the ruling. The
dispersion is not the rare-spike shape the earlier note measured (BTC's half-spread, skew 9.5): it is
between instruments, 33 different all-in per-fill costs pooled under one (family, venue) key.

### 1.1 Route (R4)

The defect claim: *(d)'s plug-in width does not guarantee coverage where the width decides.* File and
quote: `adaptive_apex/testing/promotion_judge.py`, `shortfall_ci_gate`'s own comment, *"the normal
mixture with the sample variance plugged in, Howard et al.'s (2021) "Naive SN", which "does not
guarantee coverage" on asymmetric, heavy-tailed data (p. 18)"*. Step 2 of R4 (the failing thing's own
docstring) answers: the code already says so, and step 6 (the ledger, addendum 1654) says what was
ruled to repair it. Nothing contradicts; the claim survives as the ruled build.

### 1.2 Gap (R3)

**What is missing:** a width for (d) whose 95% claim holds on the shapes (d) reads, which needs a
range declared before the fills, and a rule for a fill outside it. **What the system does today
without it:** (d) stops on the plug-in normal-mixture width; on the live pool that is 24.77 bps at
n = 33, met for 8 members, and its coverage is unproven on a 33-instrument mixture.

### 1.3 Differential

* **G1, the width is the gap (the ruled reading).** Evidence for: S3 p. 18 and C3 of the earlier gate
  (0.559-0.562 coverage at the floor on BTC's shape). The live pool is right-skewed (mean 47.6,
  median 30.4, three values above 100).
* **G2, the pool is the gap, not the width.** 33 instruments with different costs are pooled under
  one key (T-R12); a width, however honest, bounds the pool mean, which is no member's cost.
  `shortfall_pool.py`'s docstring already names this (*"a member whose true cost exceeds the dial
  passes the FULL gate 17-22% of the time"*) and routes it to (c), which reads the member's own fills.
  Separating evidence: G2 is about what the mean IS; G1 is about whether the interval covers it. Both
  can hold. G2 is settled (T-R12 is ruled; (c) carries it) and outside this ruling, so it is recorded,
  not built.

### 1.4 Classification (drill step 6)

A NEW NUMBER in a decision path: the range. The method was ruled (addendum 1654), so the build
proceeds; the numbers are chosen below by option and built PROVISIONAL, routed to amos-assistant.
No money, venue order, universe or compliance act; (d) can only hold MORE strategies at T1, never
promote one.

### 1.5 Pre-mortem

"K6 failed in a month: why?" (a) A live fill exceeded the declared range and the width silently
under-covered (break Ra-ii below). (b) The width is so wide (d) is never met at our fill rate and
the row is reopened as "the gate cannot pass" (K6 break (ii) of the earlier note). (c) The EB form is
order-dependent and a re-pool reordered the fills, so two cycles disagree on the same data. (d) The
range was read from the very fills it bounds (snooping), so it is not a declared range.

### 1.6 The options, each broken alone

**The width (E).**

* **E1, Waudby-Smith & Ramdas's predictable plug-in empirical Bernstein (PrPl-EB, S4).** On the
  live pool, range [0, 303.68]: **70.55 bps** (prototype, scratch). Breaks: (i) it is
  order-dependent (λ_t reads the past only); over 200 random orders of the 33 values the width ran
  70.53-70.88 bps, so the dependence is real and small here; (ii) about 2.8 × the plug-in width, so
  (d) is met for **1** member (limit 101.2) instead of 8; (iii) its guarantee needs a common
  conditional mean, which a 33-instrument pool does not have (G2).
* **E2, Maurer & Pontil (2009) empirical Bernstein bound, made time-uniform by a union bound over
  n ≥ 30 (δ_n = α·30 / (n(n+1)), which sums to α).** On the live pool: **204.9 bps**. Breaks:
  (i) the 7R/3(n−1) range term dominates at n = 33, so (d) is met for no member; (ii) a source not
  read in full by this estate (it would need step 2's fetch).
* **E3, Howard et al.'s stitched empirical-Bernstein boundary (S3, Theorem 4 family).** Breaks:
  (i) it carries more tuning constants (the stitching η and s), each a new a-priori number;
  (ii) S3's own comparison (p. 18) groups it with E1 as the EB strategy, so it adds no coverage E1
  lacks; (iii) no closed-form check of it exists in the estate to replay.
* **E0, keep the plug-in (no build).** Breaks: it is the defect; the ruling chose K6.

**The range (R).** Every member's per-fill value on the live pool sits under its own (c) limit,
`(1 + COST_MARGIN) × per-fill all-in model` (`containment.COST_MARGIN = 0.5`, R-F68-1).

* **Ra, per venue: the largest (c) contain limit over every strategy the station reads on that
  venue**, low end 0. Live: **ibkr 303.68, kraken 135.0 bps.** Breaks: (i) a strategy with a huge
  model on the venue widens every pool there (today it is the same 303.68 as the pool's own max);
  (ii) a live fill above it (a spread spike) makes the width silently invalid unless detected;
  (iii) it moves whenever the registry moves, so a range "declared" is really "derived each cycle"
  from the models, never from fills.
* **Rb, per pool: the largest (c) contain limit among the pool's members.** Same 303.68 today.
  Breaks: (i) not "per venue" as the ruling reads; (ii) a new member with a big model widens the
  range mid-stream, so the range is not fixed in advance of the sequence; (iii) as Ra (ii).
* **Rc, a constant per venue chosen a priori (say ibkr 500, kraken 200).** Breaks: (i) a free new
  number; at 500 the E1 width is 114 bps and (d) is met for no member; (ii) nothing ties it to the
  costs the registry declares.
* **Rd, the pool's own observed max.** Breaks: the range is read from the data it bounds; the EB
  guarantee then does not hold (pre-mortem (d)). Dropped.

**A fill outside the range (X).**

* **X1, refuse (d) and name the fill.** Breaks: a fill below 0 (price improvement beyond the fee)
  refuses (d) for a favourable outcome; none exists today (min 20.17; no live fills, M2 of the
  earlier note).
* **X2, clip into the range.** Breaks: the interval then covers the clipped mean, not the mean; a
  silent change of the quantity claimed.
* **X3, widen the range to the observed extreme.** Breaks: Rd by the back door.

**Four-step: step 1 of 4**

## Step 2 — the sources, quoted from full text, and graded

S4 was re-fetched for this step (https://arxiv.org/pdf/2010.09686, 70 pages, sha256 prefix
**d783b1200025fbdf**, the same bytes the earlier note recorded) and its text layer extracted with
pypdf; every quote below was checked against that text. S3 is used as the earlier note quoted it.

| id | source | grade | what it says, verbatim | bears on |
|---|---|---|---|---|
| S4a | Waudby-Smith & Ramdas, "Estimating means of bounded random variables by betting", JRSS-B 2024, https://arxiv.org/pdf/2010.09686 (v. 2022-08-29), Theorem 2 and eq. (13)-(15) | A (peer-reviewed; preprint as fetched) | *"Theorem 2 (Predictable plug-in empirical Bernstein CS [PrPl-EB]) ... For any (0, 1)-valued predictable (λt) ... forms a (1−α)-CS for µ, as does its running intersection"*; *"vi := 4(Xi − µ̂i−1)²"*, *"ψE(λ) := (− log(1−λ)−λ)/4"*; λ is *"√(2 log(2/α) / (σ̂²t−1 t log(1+t))) ∧ c"* with σ̂²t = (1/4 + Σ(Xi − µ̂i)²)/(t+1), µ̂t = (1/2 + ΣXi)/(t+1), *"for some c ∈ (0, 1) (a reasonable default being 1/2 or 3/4)"* | E1's exact form and its one tuning constant |
| S4b | Waudby-Smith & Ramdas 2024, https://arxiv.org/pdf/2010.09686, §2 | A | the class Pµ is *"the set of all distributions P on [0, 1]∞ such that EP(Xt | X1, ..., Xt−1) = µ"* | the guarantee needs a range mapped to [0, 1] (R) and a common conditional mean (G2) |
| S4c | Waudby-Smith & Ramdas 2024, https://arxiv.org/pdf/2010.09686, §1, **arguing the other way on reachability** | A | empirical Bernstein inequalities *"outperform Hoeffding's method for low-variance distributions at large sample sizes"*; and of PrPl-EB against Howard et al.'s CM-EB: *"The two CSs perform similarly ... However, our later bounds will be tighter than both of these"* (the betting CSs) | at n = 33 EB need not beat a range-only bound; the betting CS is tighter than E1 |
| S3 | Howard, Ramdas, McAuliffe & Sekhon, Ann. Statist. 2021, https://arxiv.org/pdf/1810.08240, p. 18 (quoted in the earlier note, §2.1) | A | *"only the empirical-Bernstein strategy yields tight intervals while controlling false positive rates"*; the plug-in normal mixture *"does not guarantee coverage"* | why E0 is the defect, and why E1 not E0 |

**NOT USED.** Maurer & Pontil (2009) and Audibert, Munos & Szepesvári (2009) are cited by S4 (§1)
as the fixed-n empirical Bernstein inequalities; neither was fetched by this session, so E2's
constant (7/3) is from S4's citation and memory, not verified bytes. E2 is broken in step 1 on
width alone (204.9 bps), which needs no quote.

### 2.1 What the sources change against step 1

* **E1 is exactly S4's Theorem 2**, and its only free constant, c, has a source default (1/2 or
  3/4). The earlier prototype used c = 1/2; at c = 1/2 every λ on the live pool sits at the cap,
  so the centre is the plain mean.
* **The range is not a tuning choice in S4: it is the premise.** Theorem 2 holds for data on
  [0, 1]; a range that a fill can exceed voids it (S4b). So X1 (refuse and name) is the only X
  option that keeps the guarantee's premise visible; X2 changes the estimand, X3 is snooping.
* **The running intersection is licensed** (S4a, *"as does its running intersection"*), but it
  needs a stored history of past widths, which the station does not keep; recomputing from the
  full pool each cycle is the plain CS at time n.
* **The other way (S4c):** a betting CS is tighter than E1. It is not the ruled method
  (addendum 1654 names an empirical-Bernstein width) and would re-open a settled ruling, so it is
  recorded as the next repair if E1 proves unreachable, not built.

**Four-step: step 2 of 4**

## Step 3 — refine, and the recommendation with its reason (BEFORE any pre-registration)

### 3.1 Refinements

* **E1 at c = 1/2** (S4a's first default). c = 3/4 lets λ grow and narrows the width when σ̂ is
  large relative to the range; on the live pool every λ sits at the cap, so c is the width's main
  lever there. The more cautious default is taken; c = 3/4 is reported beside it in the gate, not
  judged.
* **Ra with its source made explicit:** the range for venue V is [0, max over every strategy the
  station reads on V of that strategy's (c) contain limit], where the contain limit is
  `(1 + containment.COST_MARGIN) × per-fill all-in model` (R-F68-1). **No new number:** it is the
  largest cost (c) already accepts as contained on that venue, read from the registry's models
  each cycle and never from a fill. A fill above it is one (c) already calls not contained.
* **X1, refuse:** a value outside the declared range makes (d) NOT met, and the reason names the
  value, the range and the venue. Refusing can only hold a strategy at T1. A negative value
  (improvement beyond the fee) is refused the same way; none exists on the stores.
* **The pool's order is the order the caller passes** (`shortfall_pool.pool_shortfalls`), recorded
  as a limit: step 1 measured the order effect on the live pool at 0.35 bps of 70.5.
* **The plug-in stays where no range is supplied.** `shortfall_ci_gate` keeps its signature;
  a `shortfall_range_bps` argument switches it to E1. The T2 station supplies the range; the
  Monte Carlo harnesses that call the gate are unchanged. K7's `regime` is kept and computed on the
  width that stops: "floor" when E1's width over the first 30 values is already within the limit.

### 3.2 The recommendation, and its reason

**Build K6 as E1 + Ra + X1, PROVISIONAL (R-CL1086-2's numbers, self-resolved): (d) stops on Waudby-
Smith & Ramdas's PrPl-EB width (c = 1/2) over the pool scaled by the venue's declared range
[0, the venue's largest (c) contain limit], and refuses a pool that holds a value outside it.**

1. **It is the ruled method, in its sourced form.** Addendum 1654 approved "a declared per-venue
   upper range ... and an empirical-Bernstein width"; E1 is S4's Theorem 2 with its one constant at
   the source's default (S4a).
2. **Its range is not a new number.** Ra reads the contain limit (c) already applies (R-F68-1), so
   the range claims nothing (c) does not already claim; Rc would add a free constant, Rd is snooping.
3. **It cannot silently under-cover.** S4b's premise (data in the range) is checked on every value;
   X1 turns a broken premise into a named refusal (pre-mortem (a)).
4. **E2 and E3 lose on step 1's own numbers or add constants** (204.9 bps; stitching η, s).
5. **It re-opens nothing:** Z3 stays the stop wherever no range is supplied; T-R3's 30 floor and
   T-R12's pooling are untouched; the betting CS (S4c) is recorded, not built.

**What it costs, stated:** on the live pool (d) is met for 1 member instead of 8 (step 1, E1 (ii)).
That is the honest width at n = 33 on a range of 303.68 bps (S4c: EB gains at large n). No
strategy is promoted or demoted by (d) alone today: every member of that pool is HOLDING_AT_T1 for
other reasons (`t2_status.json`).

### 3.3 What step 4 must be able to overturn

* If E1's coverage at the stop falls below 0.95 in any judged cell, reason 1 falls: the form is
  wrong or wrongly built, and the build does not proceed.
* If the plug-in (E0) on the same cell covers at least 0.95 on the BTC fill shape, the defect is
  not reproduced and the build rests on S3 alone, said so in the results.
* If a world holding an out-of-range value is ever met, reason 3 falls.
* Reported, not judged: the stop share and median n at the live limits, and c = 3/4 beside c = 1/2.

**Four-step: step 3 of 4**

## Step 4a — pre-registration (committed before the gate script and before any code)

**Gate:** `scripts/mc_r_cl1086_2_eb_width.py`, committed alone after this section. It carries its
own reference PrPl-EB (S4 eq. (13)-(15), c = 1/2) and the shipped plug-in
(`containment.uniform_half_width`), so it runs before the build exists; the build's test then pins
the shipped module to the gate's reference on fixed inputs.

**Seeds:** fixed 20261221 and 7; fresh: the run day's ordinal. **Worlds:** 4,000 per cell.
**Horizon:** 230 values (the earlier gate's). **Stop:** the first n ≥ 30 at which the width is
within the limit; coverage is |mean − true mean| ≤ the width that stopped, among the worlds that stop.

**Cells** (shape : values : declared range : limit):

* **B (BTC fill)**: 80 bps taker fee (the registry's Kraken v2, CLAUDE.md Cost table) + a half-spread
  resampled from `data/health/venue_fee_measurements.jsonl` BTC-USD (the earlier gate's loader),
  range [0, 135.0] (Ra, kraken, measured in step 1), limit 40.0 (0.25 × 160).
* **L (live pool)**: the 33 values of step 1 resampled iid, range [0, 303.68] (Ra, ibkr), limits
  11.67, 17.88, 24.67 and 101.23 (min, median, the largest "width" member, max; step 1).
* **N (normal, healthy)**: mean 50, sd 10, clipped into the range only if outside (none expected at
  ±25 sd), range [0, 303.68], limit 30.
* **G (lognormal)**: 20 × lognormal(0, 0.75) scaled, range [0, 303.68], limit 20.
* **X (excursion plant)**: cell B with one value per world replaced at a uniformly drawn position
  in 1..230 by 140.0 (above the range).

**Criteria (judged):**

* **C1:** E1's coverage at the stop is **≥ 0.95** in every cell with at least 200 stops, on each
  fixed seed; on the fresh seed **≥ 0.94** (Monte Carlo error at 4,000 worlds is about 0.004).
* **C2:** in cell X, **no** world is met at an n at or after its planted excursion (X1).
* **P1 (plant, must read RED for the plug-in):** E0 on cell B covers **< 0.95** among its stops.
* **T1 (healthy twin, must read GREEN):** E1 on cell N stops in **≥ 0.90** of worlds and covers
  **≥ 0.95**.
* **D1:** E1 recomputed on the same 33 live values twice gives the same width to 1e-12.

**Reported, not judged:** stop share and median stop n per cell and limit, for E1 (c = 1/2), E1
(c = 3/4) and E0; E1's width on the 33 live values and how many of the 33 members it meets.

**Consequences, written now (§3.3 applied):** C1 or C2 failing stops the build. P1 failing (E0
covers on B) means the build rests on S3 alone and the results say so. T1 failing means E1 is not
reachable even on healthy data and the build is dropped as not honest.

**Four-step: step 4 of 4 (pre-registration)**

## Step 4c — results, against the pre-registration 10570618

Run of record 2026-12-21, gate 9a0ff303, `artifacts/mc_r_cl1086_2_eb_width/run_2026-12-21.json`;
seeds 20261221, 7 and fresh 739971; 4,000 worlds per cell. **Verdict GREEN: no violation of C1, C2,
P1, T1 or D1.**

### 5.1 The cells (seed 20261221; the other two agree to within 0.03 on every figure below)

| cell | E0 plug-in: stop share, coverage, median n | E1 c = 1/2 | E1 c = 3/4 (reported) |
|---|---|---|---|
| B, BTC fill (range 135, limit 40) | 1.00, **0.678**, 30 | 1.00, **1.000**, 30 | 1.00, 1.000, 30 |
| X, B + one value of 140 | 1.00, 0.718, 30 | 0.87, 1.000, 30; **0 met after the excursion** | 0.87, 1.000, 30 |
| L, live pool, limit 11.67 | 1.00, 0.971, 106 | **0.30**, 1.000, 227 | 0.84, 1.000, 208 |
| L, limit 17.88 (median) | 1.00, 0.979, 51 | 1.00, 1.000, **143** | 1.00, 1.000, 115 |
| L, limit 24.67 | 1.00, 0.979, 32 | 1.00, 1.000, 100 | 1.00, 1.000, 77 |
| L, limit 101.23 | 1.00, 0.979, 30 | 1.00, 1.000, 30 | 1.00, 1.000, 30 |
| N, healthy normal (limit 30) | 1.00, 0.999, 30 | 1.00, 1.000, 76 | 1.00, 1.000, 52 |
| G, lognormal (limit 20) | 1.00, 0.987, 30 | 0.98, 1.000, 118 (3.2% of worlds hold an excursion above 303.68) | 0.99, 1.000, 84 |

Live reading: E1 on the 33 live values is **70.55 bps** (centre 47.61), identical on recompute
(D1); of the four listed limits it meets one (101.23).

### 5.2 Each criterion, as written

* **C1 held:** E1's coverage at the stop is 1.000 in every judged cell, every seed (floor 0.95,
  fresh 0.94). It is conservative, as a time-uniform bound read at one look is.
* **C2 held:** in cell X no world is met at or after its excursion, on any seed.
* **P1 read RED as planted:** the plug-in covers 0.678-0.692 on BTC fills at the real fee, range and
  limit, replicating the earlier note's C3 (0.559-0.562 on the half-spread alone).
* **T1 held:** E1 stops in every healthy world and covers 1.000, median n 76.
* **D1 held.**

### 5.3 What the results do to the recommendation (§3.3 applied as written)

Nothing in §3.3 falls: **E1 + Ra + X1 is built, PROVISIONAL.** Two findings the pre-registration
reported and did not judge, carried to the ask:

* **Where the plug-in is already honest, E1 costs fills.** On the live pool's shape the plug-in
  covered 0.97-0.98 (it is a moderate-skew mixture, not BTC's spike shape), and E1 needs about 3×
  the fills at the median limit (143 against 51). At the tightest limit E1 stops by 230 fills in
  only 30% of worlds. The guarantee is bought with reachability, as S4c said it would be at small n.
* **c = 3/4 recovers about a fifth of that** (115 against 143 at the median limit; 84% against 30%
  stopping at the tightest) with coverage still 1.000. c = 1/2 was pre-registered and is built; the
  choice of c is named in the ask, a source default either way (S4a).

**Agreement:** the three legs AGREE that the plug-in width is the weak part on spike-shaped fills:
our stores (step 1 here and the earlier note's M7), the literature (S3 p. 18; S4's premise, S4b) and
the simulation (P1: 0.68-0.69 on BTC fills; E1: 1.000). They DISAGREE on the live pool: the
simulation finds the plug-in already covers there (0.97-0.98), so on today's only width-regime
sample E1 changes reachability, not honesty. S4c predicted the cost; nothing predicted that the
first sample to fire the trigger would be the shape the plug-in handles.

**Classification and reconciliation, closed.** Code (what runs): (d) stops on the plug-in and the
station prints "anytime-valid". Vault (what was ruled): K6, addendum 1654. Research (what is known):
S3, S4. The code disagrees with the ruling because the build was deferred to a trigger, not because
either is stale; the trigger fired (step 1.0), so the code moves.

**Simulation leg:** scripts/mc_r_cl1086_2_eb_width.py (R24 literal; run of record artifacts/mc_r_cl1086_2_eb_width/run_2026-12-21.json). Built at 0db0e595, ledger addendum 1801.
