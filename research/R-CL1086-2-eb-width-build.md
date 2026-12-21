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
