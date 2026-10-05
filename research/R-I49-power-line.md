# R-I49 — what the weekly power receipt should compare (I49, CL-91 shape)

*Research, break tests and build, 2026-10-05, under Hussain's standing
instruction for health-checker upgrades this session. Companion to
`research/R-I48-gate-floor-and-calibration.md`, which found the defect.*

## 1. Route — the claim, with its file and quote (R4)

`HC.plants.power` (`adaptive_apex/health/plant_weekly.py`) read *"against
H2's 0.80 power (named, not re-derived — R-3): best DRIFT pass rate 0.00"*
every week, AMBER. The harness's own docstring (`scripts/plant_strategies.py`,
R4 step 2) calls DRIFT a premium a long holder owns, and the doors KC1/KC2
measure a candidate AGAINST buy-and-hold (step 4, the consumer): a timing
family that passed DRIFT would be the defect. H2 owes power *"at MinTRL
lengths"* (step 3, the provenance's scope); addendum 530 (step 6) already
states the estate certifies no Sharpe ≤ 1 on one instrument at 3,300 bars.
The claim survives as a defect of the RECEIPT: the instrument compares the
wrong class against a bar it does not owe at this length.

## 2. Gap

**Missing:** a power reading on the class the families are FOR, against what
the first door itself would pass at the development length. **What runs
today:** a weekly AMBER that is true of nothing — it would read AMBER on a
perfect estate, so it cannot tell a healthy gate set from a broken one.

## 3. Differential

(a) The doors are too strict (I50's question); (b) the harness plants are too
weak for 3,300 bars; (c) the receipt grades the wrong class. Separated: (c) is
true by the consumers' definitions (§1); (b) is true of DRIFT 0.25 and of the
weaker plants (MinTRL table, R-I48 §4) and is already CL-15; (a) is what a
CORRECT receipt should be able to show — so the repair must leave a reading
that can separate (a) from (b).

## 4. Pre-mortem

The repair failed in a month — why? (1) It went GREEN on everything because
the bar was lowered until it passed (the ratchet's wrong direction). (2) Its
verdict hung on an a-priori capture figure. (3) It quietly dropped the NULL
false-pass reading, the half that was right. Each is a break test (§8).

## 5. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Bailey & López de Prado, *The Sharpe ratio efficient frontier*, Journal of Risk 15(2), 2012 | MinTRL, the length below which a Sharpe cannot be told from zero — the ceiling's formula, Φ(SR·√L − z) for normal returns |
| A | Lo, *The statistics of Sharpe ratios*, Financial Analysts Journal 58(4), 2002 | the standard error of an estimated Sharpe, which the normal-case ceiling rests on |
| A (contrary) | Harvey & Liu, *Backtesting*, Journal of Portfolio Management 42(1), 2015; Harvey, Liu & Zhu, *…and the cross-section of expected returns*, RFS 29(1), 2016 | a single-test significance bar is TOO LENIENT where many strategies are tried; a multiple-testing haircut legitimately lowers power below it. Applied: the ceiling is an UPPER bound, and a shortfall under it is a calibration SIGNAL for I50, never by itself proof a door is wrong |
| D | `scripts/mc_gate_power_ceiling.py` (seed 20261005) | the simulated first door: 0.98 at SR 1.0, 0.57 at 0.5, 3,300 bars, full capture — the analytic ceiling reproduces both to 0.01 |
| D | the newest complete harness seed on this tree | TREND 0/24, NULL 0/24, DRIFT 0/36, DECAY 0/12 |
| E | the follower's capture of 0.5 | **chosen a priori**: a follower lagging a quarter of each ~120-bar TREND regime (≈30 bars) is wrong-way for that quarter, keeping half the mean. Not load-bearing — §8 test 2 |

## 6. Reconciliation

Code: the receipt compares DRIFT to 0.80. Vault: H2 owes 0.80 at MinTRL
lengths; addendum 530 states the floor; CL-13/CL-65 already record that the
gates refuse true edges. Research: the significance door's power is a known
function of Sharpe and length, and a multiple-testing door below it is
legitimate. They disagree only in the code, and the code was written before
530: the reconciled receipt is the ruled H2 bar evaluated AT this length —
the ceiling — on the class the families are for.

## 7. Classification

Inside the delegation interval: a weekly health receipt's reading. No money,
no order, no number in a trading decision path; H2's 0.80 is not touched,
only evaluated at its stated scope.

## 8. Break tests

1. **Does the repair lower the bar until it passes?** No: on the live seed it
   still reads AMBER (TREND 0/24 against a ceiling of 0.57) — for a TRUE
   reason now. The ratchet moved the reading, not the threshold.
2. **Does the verdict hang on capture?** No: the 2σ floor at n=24 stays above
   zero for any capture ≥ 0.2 (floor 0.91 at 1.0, 0.36 at 0.5, 0.16 at 0.35,
   0.06 at 0.25); 0/24 is a shortfall at all of them.
3. **NULL kept?** Yes, against a 5% band with its 2σ allowance; a planted
   8/24 reads AMBER with TREND healthy.
4. **Small N:** one cell can never read a shortfall (floor 0); stated in the
   re-pinned test.
5. **A correction R-I48 owes, found here:** R-I48 §5 says a real follower
   (c ≈ 0.5) sits at power ≈ 0.33. In that simulation `c` is TIME IN THE
   MARKET, so the captured Sharpe is S·√c: at S = 1.0, c = 0.5 its own table
   reads 0.82, and the analytic formula gives 0.82. The 0.33 is the table's
   S = 0.5 column. The conclusion it supported (power is lost at the first
   door for weak plants) stands on the 0.25/0.5 columns; the sentence does
   not. A dated note is appended to R-I48.

**Checked before adopting:** no holdout touched; no hindsight label (the
ceiling is computed, not fitted to the seed); N stated and its limit pinned;
no uncounted trial; no cost change; settled ruling — H2 served at its scope,
not re-opened; duplicate module — none: the formula is MinTRL's, and the
simulated leg is the existing `mc_gate_power_ceiling.py`.

## 9. Result

The receipt now reads: *POWER LOST BEYOND THE SIGNIFICANCE DOOR — TREND 0/24
below 0.36*. That is the evidence CL-13/CL-65 (I50) need: the other doors
refuse edges MinTRL would admit. Whether that refusal is right is I50's
ruling (the SESOI/cost ratio), not this receipt's.

**Agreement:** the three legs agree. The literature (A) gives the first
door's power as a function of Sharpe and length; the simulation reproduces
it to 0.01 at both measured strengths; the measurement on this tree shows the
full gate set at 0/24 on a class whose first-door ceiling is 0.57. **Where
they disagree, the finding:** the contrary source says a door below the
ceiling can be right, so the receipt names the shortfall and routes it to
I50's ruling instead of calling a door broken.
