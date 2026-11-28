# R-F08 — the hunt by shape: one look per rule, BHY over the phase, draws sized to m

*2026-10-07. Cluster `F08-HUNT-BY-SHAPE` (CL-21, CL-34, CL-77, CL-113), fold label L22. The rulings this
builds on were given the same day and are quoted, not re-opened: CL-77 (a) the look budget is FULL COVERAGE
per phase with BHY at phase end (note under addendum 481, "yes"); CL-77 (b) the prior rule is 486 AS AMENDED BY
495 (note under addendum 495, "yes"). CL-34's budget share is NOT ruled; session 7d holds it in the sitting, and
everything here that depends on it is marked PROVISIONAL.*

## 1. What the three sources said, and where they disagreed

**The code** (station 1, re-verified). `scripts/loop_background.py` built the screen id as
`SCREEN-{instrument}-{shape}-{date}-01` in the reuse probe and `edge_screen.open_screen` built it again: two
spellings of one key, and neither carried the rule. Nothing under `adaptive_apex/` implements a step-up procedure
over a p-vector; the one BHY in the estate (`scripts/mc_reading_breaks.py` `haircut`) adjusts a single maximum.
`screen_core` calibrates with 999 draws. The UU finder, the NONE path and the ratchet live only in scripts.

**The vault** (the register rows). CL-77 names the cost gate as the REGISTRY's cost against the shape's
break-even. CL-113 says the reuse is invisible in the pool by construction.

**The ledger.** Addendum 489 simulated **plain BH** at phase end ("3% false-discovery rate at 26% power"); the
ruling of 2026-10-07 names **BHY**. That is a contradiction between two owners, recorded (R4 (a)); the build
obeys the ruling and reports BH beside it.

**Where they disagree, and why.** (i) BH vs BHY — 489 measured one, the register row and the ruling name the
other; the row's text was written from Harvey-Liu's recommendation, the simulation from the cheaper procedure.
(ii) The cost owner — CL-77 component (3) names the registry (10 keys); the live loop prices from the fabric's
cost blocks (G09, 110 blocks). An unbuilt intent (the registry gate) against a built route (the fabric) that
arrived later; both are measured in I5 below.

## 2. Literature, graded

| Grade | Source | What it says | How read |
|---|---|---|---|
| A | Benjamini & Yekutieli 2001, *Ann. Statist.* 29(4) | Theorem 1.3: "When the Benjamini Hochberg procedure is conducted with q/(Σ 1/i) taking the place of q in (1), it always controls the FDR at level less than or equal to m0/m q." Theorem 1.2: plain BH suffices under PRDS | quoted from source (PDF extracted) |
| A | Harvey & Liu, *Backtesting*, JPM 2015 | "We adopt the choice in Benjamini and Yekutieli [2001] by setting c(M) equal to Σ 1/j. This allows our test to work under arbitrary dependency" | quoted from source |
| A | Phipson & Smyth 2010, *SAGMB* 9 | the exact Monte-Carlo p is (b+1)/(m+1); "the family-wise error rate depends on the relative accuracy on the p-values, rather than on additive errors ... When a non-zero p-value is mis-estimated as zero, the relative error is 100%" | quoted from source |
| A | Knijnenburg, Wessels, Reinders & Shmulevich 2009, *Bioinformatics* 25(12) | GPD tail of the permutation distribution: "the 250 most extreme permutation values as exceedances", Anderson-Darling fit at P > 0.05, the empirical estimate whenever M ≥ 10 | quoted from source (Europe PMC full text) |
| A | Gneiting & Raftery 2007, *JASA* 102 | a scoring rule "is strictly proper if the maximum is unique"; the Brier score is their Example 1 | quoted from source |
| A | Gu, Kelly & Xiu 2020, *RFS* 33 | ML forecasts earn large OOS gains with no mechanism — and "these improved predictions are only measurements. The measurements do not tell us about economic mechanisms" | quoted from source — **the source arguing the other way on CL-34** |
| A | Morita, Thall & Müller 2008, *Biometrics* | the prior effective sample size by curvature matching | CITED AND NOT QUOTED — shapes only the approximation stated in `shape_prior.morita_ess` |
| A | Lo & MacKinlay 1990 | nonsynchronous trading induces lead-lag | CITED AND NOT QUOTED (via 7d's note) — shapes only the microstructure flag |
| B | Session 7d, `research/R-CL34-uu-new-shapes.md` (2026-10-07) | NONE lanes: A alone 29% false-new, B 8%, A AND B 1% at 17% recall; 7 of 10 real discoveries PARTNER-led, 6 ADRs | the estate's own measurement, self-published within the estate; adopted as measured |

**The source that argues the other way, for each decision.** BHY: the same paper's Theorem 1.2 (BH under PRDS)
— and I3 below measured it. The tail fit: Phipson & Smyth. The proposer: Gu, Kelly & Xiu.

## 3. Our own data — measured (grade D)

* **CL-113, on real data** (`scripts/mc_hunt_by_shape.py` I1; 85 cached daily series, every 12th by name, blind;
  the loop's own `rs.SINGLE[family]` positions and its own on/off comparison on the dev span): the shape-keyed id
  served **850 inherited verdicts, and 324 (38.1%) disagree with the verdict the rule's own positions give.**
  The row said the inherited verdict was computed on another rule's positions; measured, it is WRONG for its own
  rule more than one time in three. Limit: the loop filters dev dates through regime labels; this uses every date.
* **The registry gate's m** (I4): over the 10 registered keys and the loop's five bar sizes, a phase is **165
  looks at a $1,000 clip and 330 at $10,000**. 150 cell-shapes are refused for having no measured break-even (8 of
  11 shapes), 105 / 60 for cost over break-even (all crypto at 160 bps). Every refusal is named.
* **The fabric's m** (I5): 110 published blocks, 92 with a round trip, median 186 bps; **one instrument per
  shape** clears 28.8 bps. Both cost owners admit little; they admit DIFFERENT cells.
* **Compute** (timed on this machine): one calibrated look at 42,093 draws ≈ 4 s, so a 330-look phase ≈ 20 min.

## 4. Simulation — the proposal against the alternatives (`scripts/mc_hunt_by_shape.py` I2, I3)

Worlds: 330 looks (the measured m), 5% true edges at z-shift 4 and 1% at 3; independent, positively correlated
(common factor, ρ 0.5 — PRDS) and **negatively paired** (ρ −0.8, trend-against-stretch on one instrument — not
PRDS). Calibrated p is the exact (b+1)/(D+1), b ~ Binomial(D, tail). 400 reps.

| world | per-look 5% (today) | BHY at 999 draws | BH, sized draws | **BHY, sized draws (built)** |
|---|---|---|---|---|
| independent | FDR 0.488, power 0.99 | FDR 0.000, power **0.00** | FDR 0.055, power 0.88 | FDR 0.006, power 0.71 |
| positive factor | FDR 0.277, power 0.99 | 0.000, **0.00** | 0.028, 0.83 | 0.004, 0.65 |
| negative pairs | FDR 0.491, power 0.99 | 0.000, **0.00** | 0.050, 0.87 | 0.008, 0.70 |

**Reading.** (1) The ruled control at the core's default calibration finds NOTHING: at m = 330 a lone discovery
needs p ≤ 2.4·10⁻⁵ and 999 draws cannot go below 10⁻³ (I2). That is the ruling's own reversal condition —
*"full coverage costs more trials than BHY carries at useful power"* — firing for a reason nobody had stated.
(2) Sizing the draws to m restores it exactly, with no extrapolation. (3) BHY costs ~17 points of power against
BH; BH held FDR ≈ q even in the non-PRDS world here. That is a reading for Hussain, NOT a change: BHY is ruled.

## 5. Break-testing the research, and what I improvised

* **Knijnenburg's tail fit was the obvious remedy, and it is REJECTED for now.** At the measured m the exact
  estimator is affordable (≈ 20 min a phase), and Phipson & Smyth show the error that matters is RELATIVE at
  the smallest p — exactly where a GPD extrapolation is weakest and where BHY reads. **E:** pre-register the
  tail fit for the day m outgrows the compute (`shape_hunt.MAX_DRAWS_PER_LOOK`, a priori 200,000 — the plan
  then reports COMPUTE-BOUND and refuses to run with fewer draws, never cuts them silently).
* **The improvised part: the plan sizes its own calibration.** `look_ledger.draws_needed(m)` and
  `PhasePlan.reversal_reading()` make the ruling's reversal condition a number every phase prints.
* **Checked before adopting** — reused holdout: `dev_frame` hands the rule dev rows only. Hindsight labels:
  none; the finder's `assert_causal` refuses a leaky feature, and the calendar is the series' real dates.
  Small N per cell: the prior's thin-window rule (< 30 effective looks returns a notch); I1's n is stated.
  Uncounted trials: CL-113 now registers one trial per rule — the reverse of before, and the reason the pool
  will grow; unscored looks count in m at p = 1. Cost differences: the gate's verdict moves with the clip, so
  `size_usd` is required and has no default. A settled ruling re-opened: NONE — BHY and full coverage are
  obeyed and BH is reported, not used. An existing module duplicated: NONE — `screen_core`'s cost gate,
  calibration and statistic routing are CALLED; the harness logic is ported with fidelity tests against the
  harnesses, not re-invented.

## 6. What the build does that no check requires

It counts looks that carry no p-value; it sizes the calibration to the phase; it quarantines a phase whose screen
failed its calibration instead of discounting it; and it keeps every refused cell named. A planner that dropped
refusals reads GREEN on every other test (I4's plant).

**Agreement:** the code, the ledger and the literature agree that every look must be counted and controlled
together (BY 2001; Harvey-Liu 2015; the 2026-10-07 ruling); they DISAGREE on BH vs BHY (489's simulation vs the
ruling — the ruling governs, BH is reported), and on which cost owner gates a look (registry vs fabric — both
measured, the disagreement recorded). The measurement agrees with the simulation that the ruled control is
empty at default draws and restored by sized draws; it agrees with 7d's research that the NONE path needs two
lanes; and the literature's tail-fit remedy is set aside on the literature's own warning, not on taste.

## 7. Limits

I1 uses every dev date where the loop filters by regime labels; I3's worlds are Gaussian z-scores, not screen
statistics on series; the 200,000-draw cap is a priori; SUPPORTS priors stay vague until the screen's power at the
published effect is measured; the finder's real-data run is 7d's 32 series, not re-run here; Morita and Lo-MacKinlay
are cited, not quoted.
