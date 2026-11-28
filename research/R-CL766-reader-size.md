# R-CL766 — the D1 gate reads its reader's own size, apart from the label's count (F06-TRIAL-REGISTRY-BLANK-SLOTS, CL-766)

Session A13, worktree wt-A13, 2026-11-19. Research measured at b4f12a5b and built at 43800e60, after a
sync. Prior research read first: `research/R-CL758-basket-regime-label.md` (A8), which logged this row.

## 1. Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, CL-766: *"The D1 reader's per-regime
t-test (`_t_stat` / `_p_one_sided`, a pooled one-sided t on a slice whose observations share one persistent
position and two volatilities) runs above nominal with an EXACT look count"*. The evidence column cites the
oracle FWER *"0.077 at seed 7 q 0.3 (above the 0.0752 bar), 0.063 and 0.050 on seeds 11 and 4242"* and
*"F06 D1 COMPOSITION read 0.070 on seed 7"*.

- **Step 1, our own data.** No cached measurement of the reader's size exists. The 0.077 and 0.070 are
  each ONE 300-world cell.
- **Step 2, the failing thing's own docstring.** `scripts/mc_f06_trial_slots.py` `_p_one_sided`:
  *"Exact Student-t upper-tail p-value on n-1 degrees of freedom."* **That step answers.** Inside one slice
  of either world the values are `pos[i] * mkt[i]`, with `mkt[i]` drawn N(0, vol(state)) independently of the
  position and of every other bar, and a slice holds one state. So the values are iid N(0, vol²) whatever
  the position's persistence: a sign independent of a symmetric variable leaves it unchanged. The one-sided
  t-test is exact (Student 1908). The examined set depends on the regime path only, never on returns, and
  each regime's threshold is α / (m_s · 3) with m_s the slices actually read. So by Boole's inequality
  (Dunn 1961) the FWER is **at most** 0.05 conditional on every path. The same holds in CL-758's
  `mc_cl758_basket_labels` world, whose members draw independent returns (`world`: one `rng.gauss` per
  member and date).
- **Clause (a): two owners contradict.** The docstring and the construction say the reader is exact. The
  row says it runs above nominal. That contradiction is the finding, and §8 settles it by measurement.
- **Clause (c) does not apply.** No measurement was declared absent. One existed and was read beyond its
  precision.

## 2. Differential

- **G1, as logged: the reader is oversized.** Predicts slice p-values rejecting above their level, and a
  pooled FWER above 0.05 over many worlds.
- **G2: the reading was the 300-world cell's Monte Carlo error.** Predicts exact per-slice size, and a
  pooled FWER at or under 0.05, with single cells scattering ±2 SE (0.0126) around it.
- **G3: the reader is oversized only where members share a date.** CL-758's step 4 world has this
  structure, and A8 read 0.077 against 0.067 across the two worlds (*"a reading across two worlds, not a
  controlled comparison, stated"*, R-CL758). Predicts exactness at rho 0 and inflation at rho > 0, for the
  naive pooled reader only.
- **What separates them:** the reader's size per slice, measured on many slices, in each world.
  §8 measures it: **G2 holds for both worlds the row was read in, and G3 holds as a domain.** G1 as written
  is refuted.

## 3. Gap (R3)

**What is missing:** the D1 gate has no reading of its reader's own size. Its one figure, FWER over 300
worlds, mixes two causes: how the reader rejects, and how the label counts. A 300-world cell carries an SE
of 0.0126 on top of both.

**What the system does today in its absence:** an FWER over the bar cannot be attributed. CL-758's run went
RED on a label (*"POOLED-mean over the 0.0752 bar on 2 of 6 cases"*). A second pre-registration with an oracle
count was needed to see that the label was not the cause, and the remainder was then logged as a reader
fault that §8 shows is noise. A genuinely oversized reader, for example the naive pooled reader on
correlated members (§8: 19% at a 5% level), would read as a label's undercount.

**What the mechanism does that the check does not require.** No check is red today: the gate is GREEN on
seeds 7 and 11. The READER leg reads tens of thousands of slice p-values per seed against an exact binomial
bound, so it names a reader fault with power the FWER cell lacks (§9: P7's oversized reader fails at a
binomial tail far below the budget). It also names a reader fault apart from any label: the leg never reads
a count.

## 4. Classification

The change is to a Monte Carlo gate in `scripts/` and to a test. It touches no money, venue order, universe,
compliance status, amendment, append-only text, or external send. The new numbers, `READER_LEVELS`,
`READER_GATE` and P7's world, set the **gate's** sensitivity and sit in no trading decision path. Each
carries its R1 basis at its definition, as "chosen a priori". **Not parked.**

## 5. Pre-mortem

*Assume that a month from now the leg turned out wrong. Why?*
1. **It cries wolf.** An exactly sized reader fails the leg with probability at most `READER_GATE` (0.001)
   per reading, by construction of the exact tail. Three readings per run (two fixed seeds and the fresh
   one) keep the false-RED rate at most 0.003 per run. Accepted.
2. **It is blind where it matters most.** D1 claims at about α / (m · 3), around 2e-4. The deepest level is
   0.001 because one seed's ~47,000 slices expect only ~9 rejections at 2e-4. A reader exact at 0.001 and
   oversized only in the far tail would pass the leg. **Stated as the leg's limit.** The pooled measurement in
   §8 reads 0.000321 at 3e-4 and 0.000112 at 1e-4, both inside one SE.
3. **A future reader is oversized only conditionally.** For example, it might be fine on D1's world and not
   on a basket. The leg reads the gate's own world only. P7 exists so that the leg is shown to catch the one
   known conditional failure.
4. **The FWER twin's own false RED stays.** See §11; it is surfaced, not changed.

## 6. Research (graded)

| Grade | Source | What it says | Scope / how used |
|---|---|---|---|
| A | Morris, White & Crowther (2019), "Using simulation studies to evaluate statistical methods", *Statistics in Medicine* 38, doi 10.1002/sim.8086 (arXiv 1712.03198v3, fetched 2026-11-19) | §5.2, Table 6: the Monte Carlo SE of a rejection rate is √(p̂(1−p̂)/n_sim). §5.2: *"Monte Carlo standard errors quantify simulation uncertainty."* §5.3, eq. (1): n_sim = E(Coverage)(1−E(Coverage)) / (Monte Carlo SE_req)², *"with a similar expression if nsim is to be determined based on power"*. Their example: an SE of 0.5% at 95% needs 1,900 repetitions | At 300 worlds the SE on 5% is 1.26 points, so 0.077 is 2.1 SE from 0.05, and the six-case run had six chances. Resolving 5% against 7% needs ~1,900 worlds. §8 used 6,000. |
| A | Student (1908), "The probable error of a mean", *Biometrika* 6, 1-25; the t-test is exact for iid normal data | standard result, not re-fetched | Why the reader is exact inside a one-state slice of independent draws. |
| A | Dunn (1961), "Multiple comparisons among means", *JASA* 56, 52-64; Boole's inequality gives FWER ≤ Σ αᵢ under any dependence | standard result, not re-fetched | Why COMPOSITION's FWER is at most 0.05 once its p-values are exact. Bonferroni is tight only where the looks are near independent, as D1's are: positions differ per trial. |
| A, **arguing the other way** | Petersen (2009), *RFS* 22, 435-480, quoted in R-CL758 §step 2: *"When half of the variability in both comes from the time effect, the true standard error is eleven times the OLS estimate"* | Pooling observations that share a date effect understates the SE, so a pooled t is oversized | **The source that makes G3 real.** The naive pooled reader is wrong wherever members share a date, and §8 measures by how much. It does not apply to the two worlds CL-766 was read in, which have no shared date effect. |
| E | the estate's own note: memory "a rate tested on two worlds" (2026-10-09) | a 5% rule fires on one world in twenty; a rate needs ~200 worlds per cell | Pre-registrable, and borne out here: 20 seeds of 300 worlds scatter 0.033-0.073 around 0.051. |

## 7. Reconciliation

- **The code** (what runs): `_p_one_sided` is exact; `mc_cl758_dependence` already reads per date.
- **The vault** (what was ruled or recorded): the CL-766 row says the reader is oversized with an exact count.
- **The research:** exactness under iid draws (Student) and FWER ≤ α (Dunn) say the row cannot hold in its
  own worlds. Petersen says it does hold for a pooled reader under a time effect.

**Why they disagree:** the row generalised from a single cell (0.077) and from a cross-world comparison that
its author flagged as uncontrolled. The vault holds a reading beyond its precision, which is the stale-claim
cause. The literature's warning applies to a third world the row did not measure. The reconciled picture:
the reader is exact where it was used, is unsafe on correlated members, and the gate could tell neither.

## 8. Measured on this tree

`scripts/measure_cl766_reader_size.py`, read-only and seeded; it writes nothing.

**`--leg f06 --seeds 20`** runs the real, unmodified `d1_label_semantics`, seeds 1-20, 300 worlds each:
- COMPOSITION FWER per seed ranges 0.033 to 0.073 (seed 7: 0.070, as logged).
- **Pooled over 6,000 worlds: 0.0513, SE 0.0028.** That is within 0.5 SE of 0.05.
- No seed exceeded the 0.0752 bar.
- Slice size over **946,855 slices**: 0.100244 at 0.1, **0.049998 at 0.05**, 0.010109 at 0.01, 0.000989
  at 0.001, 0.000321 at 3e-4, 0.000112 at 1e-4. Every level is within 1.3 SE of nominal.

**`--leg dep --worlds 40`** uses CL-758's dependence world, q 0.8, on the same slices, about 7,150 per ρ:

| rho | naive pooled, at 0.05 / 0.01 / 0.001 | per-date, at 0.05 / 0.01 / 0.001 |
|---|---|---|
| 0.0 | 0.0509 / 0.0119 / 0.0014 | 0.0513 / 0.0113 / 0.0007 |
| 0.5 | **0.1935 / 0.1082 / 0.0520** | 0.0537 / 0.0117 / 0.0008 |
| 0.9 | **0.2379 / 0.1541 / 0.0918** | 0.0456 / 0.0092 / 0.0011 |

The binomial SE at each level is 0.0026, 0.0012 and 0.0004. The naive reader at ρ 0.5 rejects 52 times too
often at 0.001. The live same-date member correlations measured in R-CL758 have medians of +0.419 for
crypto and +0.153 for equities.

## 9. Simulation

The gate's own run, `py -3.14 scripts/mc_f06_trial_slots.py --fresh --run-on 2026-11-19` (seeds 7, 11 and
20261119), is recorded in the addendum with its check lines. The READER leg's plant and twin share one
world and one set of draws, and differ only in the reader:
- **P7:** the naive pooled member-day reader at ρ 0.5. It must fail the leg.
- **Twin:** the per-date reader on the same draws. It must pass.
- **The twin on D1's own reader:** it must pass on every seed.

**Scenario coverage against the research:** Petersen's time effect is P7's world. Morris et al.'s
precision point is the leg's reason, since slices outnumber worlds about 160 to 1. Exactness under iid draws
is the D1 twin. No source's scenario is left unread.

## 10. Plants

`tests/test_cl766_reader_size.py`: 6 tests, **6 RED on HEAD b4f12a5b** (the leg did not exist) and 6 GREEN
after. The plant is `test_cl766_plant_naive_pooled_reader_with_a_shared_date_factor_is_caught`. Its twin is
`test_cl766_twin_per_date_reader_on_the_same_world_is_quiet`. Further tests cover D1 carrying its real
reader's size, an empty reading as no pass, exact against shifted p-values, and the verdict naming the leg.

## 11. Break test (before adopting)

- **Reused holdout:** none; the leg reads null worlds only.
- **Hindsight labels:** none; regimes are generated, and the examined set reads the path only.
- **Small N per cell:** this is the defect itself. The leg reads about 47k slices per seed, not 300 worlds.
  Its far-tail blindness is stated (§5, item 2).
- **Uncounted trials:** P7 and the leg add checks, not trials of a strategy. Under the gate's budget an
  exactly sized reader fails at most 0.001 per reading.
- **Cost differences:** none; no cost is read.
- **A settled ruling it re-opens:** none. R-CL758's ruling (R-SUM, 09c2797a) is about the count and is
  untouched. The leg makes that ruling's oracle comparison unnecessary for reader faults.
- **An existing module it duplicates:** `capability_inventory --check` for "reader calibration" and
  "size of a test" found nothing. The "fwer" and "family-wise" hits (`research/cross_rule_door.py`,
  `rule_bench.py` and others) count bars, not a reader's size. `mc_cl758_dependence` already uses the
  per-date reader; the leg reuses its form as P7's twin rather than adding a reader.
- **What it does NOT change:** the FWER twin's criterion (≤ 0.05 + 2 SE per seed) stays as it is (R3: a
  check is never changed in the same act as a build). That criterion has its own false RED, at most about
  2.4% per seed at the boundary (P(Binomial(300, 0.05) ≥ 23)). Over the 20 measured seeds, 0 fired.
  Whether to judge it pooled over seeds by an exact binomial is left as a PROVISIONAL recommendation for
  Hussain in the addendum; it is not built.

**Agreement:** the code (an exact t on iid slices; Boole's bound), the research (Student, Dunn; Morris et
al. on the 300-world cell's precision) and the measurement (0.0513 ± 0.0028 over 6,000 worlds; 0.049998 over
946,855 slices) agree that the reader is exactly sized in the worlds CL-766 was read in. **They disagree with
the vault row**, which this note corrects. Research (Petersen) and measurement (19% at the 5% level, ρ 0.5)
agree that a pooled reader is oversized on correlated members. No production reader reads that way today, and
P7 now guards the gate against one.
