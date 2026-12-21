# R-CL1399-1: should a PARTIAL pair coverage fail §46's effective-instrument requirement in `shortlist.evaluate`? The four steps

F13-BREADTH-AND-THEME / CL-1399, session A13, worktree wt-A13, 2026-12-21. Dispatched from batch B-2026-12-18
(Hussain, 2026-12-18: "approved"). The cluster is one of the kinds Hussain kept: CL-1399's Where cell names
`adaptive_apex/compliance/shortlist.py`, which `provisional_build.KEPT_LOCI` ("compliance/") reads as a
structural keep that no clear lifts. So this note ends at a recommendation and its gate, and the build waits
for his ruling. Prior research, read and not repeated: `research/R-CL1143-CL1144-exposure-and-coverage.md`
(A10, sections 7 and 16). Measurement script and log: `research/R-F13-four-steps-gate/step1_measure.py`,
`step1_measure.log` (measured on the live stores, tree b4b4d6ee, 2026-12-21).



## Route (R4, with file and quote)

The claim, with file and quote: `adaptive_apex/compliance/shortlist.py`, `evaluate`: *"met = eff >=
MIN_EFFECTIVE_INSTRUMENTS"* after *"rho = mean_pairwise_correlation(_set)"*, where `mean_pairwise_correlation`
averages *"[rho for _, _, rho in _aligned_pairs(series)]"*, i.e. whichever pairs clear MIN_OVERLAP 60.

1. Our data: answered at step 1 below (the paper book and the 46 instruments' vendor histories).
2. The docstring: `evaluate`'s own comment says *"whether a partial coverage should fail this §46 requirement
   is a compliance decision, surfaced to the sitting, not taken here"*. The disagreement is declared, not
   explained.
3. Provenance and its scope: `MIN_EFFECTIVE_INSTRUMENTS` is *"primary source cited, ARCH-06 §46"*; MIN_OVERLAP
   60 is *"chosen a priori"*. Neither speaks to a partial pair set. Clause (c): the declared PARTIAL text
   explains that the figure is partial, never whether the verdict on it is right.
4. Consumers: `shortlist.evaluate` has NO production caller (Grep, 2026-12-21: `tests/test_shortlist.py`,
   `tests/test_cl1143_cl1144_exposure_and_coverage.py` only). `mean_pairwise_correlation` itself is read by
   `research/cross_asset_validation.evaluate` (KC5, which sets its electorate from `clusters`, not from
   rho-bar), `research/deflated_sharpe.effective_trials` (unwired, its own docstring: *"It has no production
   caller today"*) and `runtime/universe_state.assess` (refuses partial since 086fab27).
5. What happened: no shortlist verdict is stored anywhere (no caller writes one).
6. Ledger: addendum 1672 (A10's build) carries the question to the sitting; no ruling on it.

Clause (a) applies: two owners disagree (`universe_state.assess` returns None on a partial set, `evaluate`
returns a verdict on it). The disagreement IS the finding; the step that answered is 1.

## Differential

- **G-A, the verdict rule:** `evaluate` treats a subset mean as the set's rho-bar (the row's reading).
- **G-B, the estimator:** the subset mean is the wrong estimator, and a better one (a common-window mean, or
  bounds) would measure the set even when coverage is partial.
- **G-C, no gap that bites:** partial coverage never occurs on an instrument universe, so the verdict rule is
  never reached on a real shortlist.
Separating evidence: step 1 measures coverage on every universe our stores hold (G-C), and the stability of
the subset verdict as pairs age in (G-A against G-B).

## Gap

**Missing:** a rule for the effective-instrument verdict when only some of a set's pairs are measured. **Today
in its absence:** `evaluate` passes or fails on whichever pairs cleared 60 shared observations, carrying the
words PARTIAL, while the runtime owner of the same figure refuses it.

## Classification

A §46 compliance verdict (FIX_DRILL step 6: compliance). Kept kind by structure. Hussain rules; the build waits.
No new number is proposed in any option below.

## Pre-mortem

Assume the ruling was taken and failed in a month. (i) FAIL-on-partial made every young universe fail §46 and
a consumer read "not met" as "too correlated". Guard: the waiver's measured text names it UNMEASURABLE with the
pairs, distinct from not met by correlation (the three-outcome comment `evaluate` already carries). (ii) A
bounds rule reported an interval where §46 asks for "rho-bar reported", and a reader took the interval's end as
the figure. Guard: the text says which. (iii) Nothing changed because nothing calls `evaluate`. That is G-C,
measured below.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the stores show

`research/R-F13-four-steps-gate/step1_measure.log`:

| Universe | Members | Pairs measured | Complete |
|---|---|---|---|
| U1 paper book (t1_state paper returns; `universe_state`'s input) | 49 | 50 of 1,176 | no, all 49 short |
| U2 the paper book's 46 instruments, full vendor daily history | 46 | 1,035 of 1,035 | yes |
| U3 the same 46, each its last 252 returns | 46 | 1,035 of 1,035 | yes |
| U2 through `shortlist.evaluate` as built (stress survivors) | 44 | 946 of 946 | yes, met, effective 5.21 |

The paper book's subset verdict has MOVED as pairs aged in, while the book barely changed: 2026-12-09, 3 of
1,176 pairs, rho-bar 0.608, effective 1.62 (NOT MET, the row's own reading); 2026-12-10, 15 pairs, 0.234, 4.00
(MET); today, 50 pairs, 0.131, 6.71 (MET). The verdict follows which strategies turned 60 days old, not the
book.

### 1.2 The options, each broken alone

- **O1, FAIL partial as UNMEASURABLE (not met), matching `universe_state`.** U1: UNMEASURABLE. U2, U3: MET
  (coverage complete, unchanged). Broken: it abstains on any set with one young member, even where the
  measured pairs already settle the verdict whatever the unmeasured ones are. On our stores that case does not
  arise (U1 is 4% covered), so the break is theoretical here.
- **O2, keep the subset verdict, flagged PARTIAL (today).** U1: MET at 6.71 today, NOT MET at 1.62 eleven days
  ago, on one book. Broken: the verdict is a function of the inception dates, the selected-sample defect A10's
  sources name (Shi et al. 2020). It can pass a set the full set would fail.
- **O3, recompute on the dates every member shares.** U1: 0 common dates, UNMEASURABLE. U2: MET, rho-bar 0.207
  on 3,166 common dates against 0.165 pairwise. Broken: it is a different estimator from §43's worked example
  (the mean of pairwise correlations), so where coverage is complete it moves the figure (0.165 to 0.207), a
  change to a complete-coverage verdict that this row does not ask for; and one young member truncates every
  pair to its life.
- **O4, bounds (partial identification): MET only if met with every unmeasured pair at rho +1; NOT MET only
  if unmet with every unmeasured pair at -1; otherwise UNMEASURABLE.** U1: rho-bar in [-0.952, 0.963],
  UNMEASURABLE. U2, U3: identical to today. Broken: sound by construction but the -1 end is loose (a real
  set's unmeasured pairs are not -1), so it almost never reports NOT MET on partial data; and it reports an
  interval, which §46's "rho-bar reported" does not obviously admit.

### 1.3 Found while measuring, not the ruling's question

`evaluate`'s measured text carries a U+2192 arrow; printing it on a cp1252 console raises UnicodeEncodeError
(seen in the first step-1 run). `evaluate` returns the text and prints nothing, so no caller is broken; noted
only.

## 2. Step 2: sources at the breaks, fetched and quoted

A research-leg agent (2026-12-21) tried the external full texts; every host refused (NBER 403, Springer login,
PMC bot-check). No external source below was read past its abstract, so each is marked and NOT USED for the
decision. The deciding source is the governing text itself, read in full.

| Grade | Source | Depth | Quote | Bearing |
|---|---|---|---|---|
| governing (internal, full text) | ARCH-06 §46, vault `01-architecture/S46-probability-and-stress-assessment.md`, data-history paragraph | FULL TEXT | *"A requirement that cannot be measured is recorded as unmeasurable with the reason, and is not treated as met."* | decides between O1/O4 and O2: a set whose rho-bar is not measured is not met |
| governing (internal, full text) | the same paragraph | FULL TEXT | *"effective instrument count at least 2 with rho-bar reported"* and *"Any requirement not met is recorded as a waiver with a stated consequence, never passed over silently."* | the verdict is a WAIVER, not a block: O1 costs a waiver on young sets, not a refusal |
| governing (internal, full text) | ARCH-06 §43 worked example, as `shortlist.mean_pairwise_correlation` quotes it | FULL TEXT (module docstring) | *"at a mean pairwise correlation of 0.2, twelve streams reduce a thirty-year window to eight"* | the estimator is the mean of pairwise correlations: breaks O3, which is another estimator |
| A | Fisher, *Statistical Methods for Research Workers*, ch. VI s. 33 and 35, http://psychclassics.yorku.ca/Fisher/Methods/chap6.htm | FULL TEXT | *"with small samples the value of r is often very different from the true value"*; s. 35: *"this value will not, in small samples, be a very accurate estimate"* | each partial-set pair is measured on as few as 60 returns and the 1,126 unmeasured pairs on none: a subset mean is neither the set's value nor bounded near it (O2's break) |
| A | Shi, Lee, Fairchild & Maydeu-Olivares 2020, EPM 80(1) | ABSTRACT ONLY, NOT USED | (A10's table: pairwise-deletion estimates biased under MAR) | agrees with O2's break; not leaned on |
| A, argues the other way | Marsh 1998, SEM 5(1) | ABSTRACT ONLY, NOT USED | (A10's table: unbiased under MCAR) | would let O2 stand IF missingness were random; ours is by inception date (step 1), so it does not apply |
| A | Manski, partial identification (bounds on an unidentified parameter) | NOT FETCHED, NOT USED | none | O4's form; O4 is sound by arithmetic alone (each unmeasured rho lies in [-1, 1]), needing no source |

### 2.1 What the sources do to the step-1 options

- §46's own sentence settles the direction: an unmeasured requirement *"is not treated as met"*. O2 treats a
  4%-covered rho-bar as measured, so it is against the governing text, not merely against the literature.
- §46 also makes the consequence a WAIVER *"with a stated consequence"*: O1 does not refuse a young set, it
  records that breadth is unmeasured. The pre-mortem's (i) is answered by the text, not by a new rule.
- O3 changes the estimator §43 uses and moves complete-coverage figures (0.165 to 0.207 on U2): out.
- O4 differs from O1 only where the measured pairs settle the verdict whatever the rest are. Then the
  requirement IS measured in §46's sense (its truth value is known), but no single rho-bar is: §46 asks for
  rho-bar REPORTED. Whether an interval is "rho-bar reported" is a reading of §46 the text does not make.

## 3. Step 3: refined options and the recommendation

### 3.1 What steps 1 and 2 leave standing

O2 is against §46's own text and unstable on our one partial universe. O3 changes the §43 estimator. O1 and O4
stand; they differ only where the measured pairs settle the verdict alone, which no store of ours shows.

### 3.2 The refined options

- **O1' (O1 as a waiver, not a block):** partial coverage -> `met = False`, measured text *"NOT MEASURABLE:
  rho-bar from k of N pairs (PARTIAL ...) is not the set's"*, the consequence unchanged (*"or rho-bar could not
  be measured at all"* is already in it). Identical to `universe_state.assess` on the same input, so the two
  owners agree (clause (a) resolved).
- **O4' (O1' plus bounds):** as O1', except MET where the set meets the requirement with every unmeasured pair
  at +1, the text reporting the bound beside the partial figure. Needs a reading that an upper bound is "rho-bar
  reported", which §46 does not make; and on our stores it never differs from O1'.

### 3.3 Break-test before adopting (addendum 411's seven items), on O1'

- Reused holdout: none; no data selects the rule (it follows §46's sentence).
- Hindsight labels: none.
- Small N per cell: the point of the rule; a 4%-covered mean is the small-N figure it refuses.
- Uncounted trials: one option adopted, four broken and recorded here; nothing tuned.
- Cost differences: none (no cost enters rho-bar).
- A settled ruling it re-opens: none found. Addendum 1672 left the verdict to the sitting; §46 is applied, not
  amended. `MIN_OVERLAP` 60 and `MIN_EFFECTIVE_INSTRUMENTS` 2 are untouched.
- An existing module it duplicates: `universe_state.assess` already refuses partial; O1' reuses
  `shortlist.pair_coverage` / `coverage_phrase` and adds no estimator.

### 3.4 The recommendation

**O1': a partial pair coverage FAILS §46's effective-instrument requirement in `shortlist.evaluate` as NOT
MEASURABLE (a waiver with its reason, never passed silently), matching `universe_state.assess`.** Reason:
§46's own sentence (*"not treated as met"*), and step 1's measurement that the subset verdict moved from NOT MET
to MET on one book as strategies aged. It changes no verdict on any instrument universe our stores hold (U2,
U3 complete), so its cost today is nil; its value is that the next young universe cannot pass on its oldest
pairs. O4' is NOT recommended: it rests on a reading of "rho-bar reported" that is Hussain's to make and buys
nothing measurable today. Change set when ruled: `shortlist.evaluate` (the branch after `pair_coverage`), its
test, no other module.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl1399_partial_coverage.py` exists)

### 4.1 The question

On universes with ragged inception, how often does the subset verdict (O2, today) disagree with the verdict the
complete data would give, and do O1' and O4' ever give a wrong verdict (they may only abstain)?

### 4.2 The world

One-factor daily returns, member i: x_i = b_i f + sqrt(1 - b_i^2) e_i, f and e Gaussian, so the true rho_ij =
b_i b_j. m members in {5, 12, 30}; OLD members carry 500 returns, YOUNG members a length drawn uniformly from
20 to 120 (the paper book's range at step 1: 26 to 85), all ending on the same last date. Young share q in
{0.2, 0.5}. Loadings (b_old^2, b_young^2) in {(0.2, 0.2), (0.2, 0.8), (0.6, 0.2), (0.4, 0.6)}: equal
loadings (missingness unrelated to rho, the MCAR case Marsh describes) and three where age and correlation are
related (the step-1 case). D = 400 universes per cell. TRUTH: the `evaluate` verdict rule (effective >= 2 from
the mean pairwise correlation via `shortlist.mean_pairwise_correlation` and `effective_count`) on the SAME draw
before truncation (every member at 500).

### 4.3 The arms

O2: `mean_pairwise_correlation` on the truncated draw (pairs under `MIN_OVERLAP` 60 dropped, as built). O1':
O2 where `pair_coverage` is complete, else UNMEASURABLE. O4': O1' except the bounds verdict where it settles
(every unmeasured pair at +1 for MET, at -1 for NOT MET). Each arm reports wrong (a verdict opposite to truth)
and abstain rates per cell.

### 4.4 Seeds

1399 and 20261221, and one fresh seed passed as `--seed`, refused if equal to either.

### 4.5 The decision rule (fixed now)

VOID unless, on every seed and in every cell, O1' and O4' are wrong in 0 draws (they are sound by
construction; a wrong verdict means the gate or the library is broken). Then **O1' is ADOPTED as the
recommendation's evidence iff, on every seed, O2 is wrong in at least 5% of draws in at least one cell where
age and correlation are related**, and the result names each such cell. If no cell reaches 5%, the simulation
does NOT show O2's defect, and that is reported as the finding: the recommendation then rests on §46's text
and the step-1 store reading alone, said so in the ask. O4' is reported beside O1' (its abstain rate) and not
adopted by this gate (step 3.4).

### 4.6 What is NOT claimed

No claim about real universes beyond the paper book's range; no claim about the stress filter; the threshold
5% is chosen a priori as "more than rarely" and decides only whether the simulation adds evidence, never the
recommendation's direction (that is §46's sentence).

## 5. Step 4 results, against the pre-registration at 3b890552 (gate committed alone at 1122f35a)

Gate `scripts/mc_cl1399_partial_coverage.py` at 1122f35a, seeds 1399, 20261221 and fresh 2026122113, D 400 per
cell; record `artifacts/gate/mc_cl1399_partial_coverage_run1_1122f35a.json`. The library check passed on every
cell (no mismatch abort).

**Verdict by the pre-registered rule: VOID.** O1' and O4' gave a wrong verdict in 8-10 cells per seed (at most
0.1175, m 5, q 0.5, loadings 0.2 / 0.8). Every such draw is one where pair coverage was COMPLETE (every young
member had at least 60 returns), so O1' returned the as-built figure on windows shorter than the 500-day truth,
and sampling put it across the line. The pre-registration's premise, that O1' and O4' are wrong in 0 draws by
construction, was MINE and false: they are sound against the measured pairs, not against a longer history the
estimator never sees. That is a defect of the gate's truth, not of the rule, but the rule fixed in 4.5 says VOID
and VOID stands.

Reported, NOT counted as evidence (a void run): O2 was wrong in 9-11 related cells per seed at >= 5%, up to
0.53 (m 5, q 0.5, 0.2 / 0.8) and 0.525 (m 30, q 0.5, 0.4 / 0.6), and in each of those O1' abstained on
62-100% of draws. That is the shape §46's sentence predicts and step 1 measured; it is not leaned on.

### 5.1 What it does to R-CL1399-1

The pre-registration provided for the simulation not supporting the recommendation: the recommendation then
*"rests on §46's text and the step-1 store reading alone, said so in the ask."* It does. **The recommendation
stands unchanged: O1', a partial pair coverage fails §46's effective-instrument requirement as NOT MEASURABLE
(a waiver with its reason), matching `universe_state.assess`.** Its evidence is §46's sentence (A, governing,
full text) and step 1 (the subset verdict moved NOT MET -> MET on one book as members aged; no instrument
universe on our stores changes verdict). No second trial is run: R3, and the direction does not depend on it.

**Simulation leg:** scripts/mc_cl1399_partial_coverage.py (a gate with an R24 literal; run 1 VOID, recorded
above)

**Own measurement:** measured on the live stores (`data/tester/t1_state.jsonl`, `data/cache/*_daily.csv`),
derived from data, step 1.

**Agreement:** the governing text (§46: unmeasured is not met) and our measurement (the subset verdict follows
inception dates, NOT MET 1.62 to MET 6.71 on one book) agree on O1'. The simulation adds nothing: its run is
VOID on a truth defined against a history the estimator never sees, which is the pre-registration's error and
is recorded as such. Where they disagree: nowhere a decision turns on.
