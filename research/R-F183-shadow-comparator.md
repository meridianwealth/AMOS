# R-F183 — what the shadow challenge should compare (F183-SHADOW-COMPARATOR-DEPLETION, CL-718)

Session A8, worktree wt-A8, 2026-11-16. Base 053c3934. Research only: the comparator is
pre-registered (`data/prospecting/shadow_preregistration.md`, *"Changing any value after a
tick has used it is a phase re-ruling, KC4-countable"*), so this note ends in one ask, and
nothing is built before the ruling.

**The method is Hussain's, verbatim (ledger note under addendum 1221, a1a58fce):** *"the
monte carlo shouldnt just be for a against be. what we need to first do is breaktest our two
proposals and where they break we should brainstorm along with researching on finding patterns
and anomalies. research should be related to what can be applied to our trading system but
doesnt have to be limited to just the trading world. once we have refined options we should
then simulate and compare"*. The sections follow that order:
- §2–§4: break-test (a) and (b), each on its own;
- §5: research at each break, from any field;
- §6: the refined options;
- §7–§8: the simulation, pre-registered before it ran, and its results.

**The two proposals as sent back.**
- **(a)** Keep the pre-registered comparator. A shadow promotes when its raw yield
  (finds / spend) beats the weakest focused patch's raw yield by 20%. This is what runs
  meanwhile.
- **(b)** Compare depletion-adjusted yield: raw yield × 1/(1 + trials_in_cluster/24), both
  sides, the same 20% margin.

## 1. Route (R4)

**The claim.** `adaptive_apex/prospecting/focus_allocator.py` `allocate_attention` decides
*"beats = (_yield_of(ev) > weakest_yield * (1.0 + SHADOW_MARGIN) and ev.spend > 0)"*, with
`_yield_of` = finds / spend. The index it challenges
(`adaptive_apex/prospecting/attention_index.py`) is *"shrunk_yield_per_cost x extractability x
(1 - crowding)^1 x depletion + exploration_bonus"*.

1. **Cached data.** Measured, §4. The disagreement is real: every live promotion went to a
   patch the index ranked 12th or lower.
2. **The docstrings.** `attention_index.py` says depletion is *"diminishing returns per trial
   already spent in the patch's cluster (P-R24, foraging analogue; designed-in leaving rather
   than oscillation against our own deflation accounting). Scale a priori."* The allocator's
   docstring says nothing about why the challenge leaves depletion out.
3. **Provenance and its scope.** The comparator is pre-registered with basis *"chosen a
   priori; grade E — mirrors T-R17's anti-churn posture"*. That covers the MARGIN. Nothing
   in the pre-registration says why raw yield, and not the index's own terms, is the measured
   quantity. The depletion scale is *"A priori (P-R24, foraging analogue); grade E until
   measured"*. By clause (c), a declared gap explains the ABSENCE of a measurement, never the
   value of one, so §4 measures both.
4. **Consumers.** The applied promotion (F170, addendum 1221) puts the patch into focus for one
   tick. That focus reaches `emission.run_tick`'s table order, the creation loop's attention
   hand-off and the pre-screener's `patch_rank`. H32.fabric.improving counts each promotion
   as the index losing.
5. **The store.** `data/prospecting/fabric_ledger.jsonl`, `data/prospecting/presence_records.json`
   and `data/loop_state/bg_progress.jsonl`, all live, read 2026-11-16.
6. **The ledger.** Addendum 1221 and its dated note a1a58fce. There is no earlier disposition on
   the comparator. R2 was checked by grepping the ledger for CL-718 and "comparator".

**What answered.** Step 1 answered, and by clause (a) the contradiction between P-R5 (the
challenge) and P-R24 (depletion) is the finding.

## 2. The measurements the break-tests stand on

All figures below are **derived from data**. Each is reproduced by a script committed beside
this note, and each script names the store it reads:
- `research/measure_f183_comparators.py` (the fabric ledger): per live challenge, both
  comparators' decisions;
- `research/measure_f183_marginal_yield.py` (the presence recut and the 2026-11-16
  universe): hit rate by the order in which cells were opened, and each family's hit rate
  per asset class;
- `research/measure_f183_downstream.py` (bg_progress and the universe): the ladder past the
  presence hit, which is the pilot and then the judge.

**M1. Both comparators on every live challenge** (97 ticks with a challenge, 2026-09-02 →
2026-11-16):

| | promotions |
|---|---|
| (a) raw yield, 20% margin (live) | **26** |
| (b) depletion-adjusted yield, 20% margin | **0** |
| (b) with NO margin | 1 |
| both (a) and (b) | 0 |

- Of (a)'s 26 promotions:
  - 20 were crypto patches, of 8 distinct patches in all;
  - 15 had depletion ≤ 0.05 (≥ 456 trials in cluster);
  - the median index rank was 37 of 43;
  - in 0 was the shadow's index above the weakest focused patch's.
- (b)'s ratio, shadow over weakest, has a median of 0.295 and a maximum of 1.148 across the
  97 challenges.

**M2. Does the hit rate fall as a patch is mined?** P-R24's foraging reading predicts that it
does. The cells of each patch were ordered by when they were opened, and the hit rate was
taken in each attempt-weighted quartile:

| patch | attempts | depletion | quartile 1 → 4 |
|---|---|---|---|
| equity/US/unclassified | 4,997 | 0.005 | 0.593, 0.584, 0.623, 0.630 |
| crypto/global/spot-route | 2,800 | 0.008 | 0.832, 0.858, 0.777, 0.842 |
| forex/global/majors | 1,852 | 0.013 | 0.756, 0.748, 0.713, 0.757 |
| crypto/global/board-admitted | 1,382 | 0.017 | 0.977, 0.965, 0.971, 0.954 |

In the four most-mined patches the hit rate at rung 1 does **not** fall with mining. The
smaller patches are noisy in both directions.

**M3. The same family, by asset class.** The hit rate of the presence screen:

| family | crypto | equity | forex |
|---|---|---|---|
| ma_crossover | 0.973 | 0.273 | 0.617 |
| breakout | 0.969 | 0.383 | 0.679 |
| faber_sma | 0.933 | 0.350 | 0.573 |
| trend | 0.928 | 0.358 | 0.586 |
| bollinger_squeeze | 0.991 | 0.458 | 0.898 |

The screen fires far more readily on crypto for the same rule. Part of a patch's raw yield is
its class's screen base rate.

**M4. The ladder past the hit.** A hit is a cell that reached the pilot or the judge. The
counts are from bg_progress outcomes: `screen: absent` is a miss; `pilot: killed` and
`pilot: refused` stop at the pilot; `judged: FAILED` and `judged: PASSED…` reach the judge.

| class / patch | attempts | raw yield | judged passes | passes per attempt |
|---|---|---|---|---|
| crypto (class) | 5,054 | **0.882** | 2 | **0.0004** |
| equity (class) | 9,666 | 0.606 | 28 | 0.0029 |
| forex (class) | 1,855 | 0.744 | 9 | 0.0049 |
| commodity (class) | 871 | 0.685 | 0 | 0.0 |
| crypto/global/spot-route | 2,800 | 0.827 | 0 | 0.0 |
| equity/US/semis | 493 | 0.714 | 9 | 0.0183 |

- At class level, raw yield runs AGAINST the judged outcome. The class with the highest
  yield has the lowest pass rate, 7–12× below equity and forex.
- The share of hits that reach the judge is flat across classes (0.455–0.529). The pilot
  does not filter crypto harder; the judge does.
- The judge's deflated score is a RANKING score and gates nothing (addendum 621, quoted in
  `adaptive_apex/research/judge.py`). A pass count is therefore NOT deflated by the trial
  count. Depletion's deflation reading is not already inside it.
- **Small N.** There are 40 judged passes in the whole store, and 0–12 per patch. Every
  per-patch pass rate in M4 is a small-count rate, and §6 treats it as one.

## 3. Break-test of (a), raw yield, alone

| # | where (a) breaks | the evidence |
|---|---|---|
| A1 | **Depletion-blind.** It promotes the patches the index has deliberately drained. | M1: 15 of 26 at depletion ≤ 0.05, median rank 37 of 43 |
| A2 | **Confounded by the class base rate.** It ranks how easily the screen fires in a class, not opportunity. | M3: the same family hits 2–3.5× more often on crypto than on equity |
| A3 | **Inverted against the outcome it stands in for.** The proxy and the costly outcome move in opposite directions across classes. | M4: crypto's yield 0.882 against 0.0004 passes per attempt; 20 of 26 promotions were crypto; crypto/spot-route promoted 3 times with 0 passes in 2,800 attempts |
| A4 | **Unshrunk.** A shadow with a handful of attempts can show a yield of 1.0 and beat any focused patch. | Not seen live: the smallest promoted shadow had about 60 attempts. It is a structural exposure, simulated in §7 |
| A5 | **Re-consults the same evidence.** The seeded rotation brings the same shadows back on a roughly 9-day cycle, and the evidence barely moves between visits, so the same promotion repeats. | M1: board-admitted, lookthrough-admitted and research-only promoted on 10-07/08/09, 10-16/17/18, 10-25/26/27, 11-06/07/08 and 11-15/16, each over the same weakest patch. Dwork et al. 2015 (§5): each consultation of a holdout leaks |
| A6 | **The two sides are measured differently.** The weakest focused patch is the weakest by INDEX, but it is compared on raw yield. A patch held in focus by its exploration bonus reads as a weak incumbent. | M1: in 3 of 26, the bonus was ≥ half of the weakest patch's index |

**Where (a) holds.** It is independent of the index's priors, so it CAN disagree with the
index, and it does, 26 times. That is the property P-R5 asks of a challenge (*"without a
standing challenge the fabric overfits its own focus"*). Its break is not that it disagrees;
it is that the quantity it disagrees ON is the wrong one (A2, A3).

## 4. Break-test of (b), depletion-adjusted yield, alone

| # | where (b) breaks | the evidence |
|---|---|---|
| B1 | **Inert: it never promotes.** | M1: 0 of 97 with the margin, 1 of 97 without it, median ratio 0.295 |
| B2 | **It echoes the index.** With large evidence the shrunk yield is close to the raw yield, so (b) equals the index's exploitation term. A shadow is by construction ranked below the weakest focused patch on that index, and (b) can disagree only through the exploration bonus and the shrinkage. Both are small at live evidence levels. A challenge that asks the incumbent's own question cannot find what the incumbent misses. | arithmetic of `attention_index`; B1 is its measurement |
| B3 | **It inherits an untested prior.** Depletion's scale 24 is a priori, grade E. A comparator that applies the prior on both sides can never measure whether the prior is right. | M2: the hit rate does not fall with mining, so depletion's hit-rate reading is unsupported at rung 1 |
| B4 | **It penalises the best converters.** | M4: equity/US/semis (9 passes in 493, the highest pass rate measured) sits at depletion 0.046; forex/global/majors (9 in 1,855) at 0.013. Either would lose a (b) challenge to a fresh, low-pass patch |
| B5 | **It inherits A2 and A3.** Depletion rescales the yield but does not change what is measured, so the class base rate and the inversion remain inside it. | M3 and M4 apply to the yield inside (b) unchanged |

**Where (b) holds.** It never promotes a drained patch, but only because it never promotes
anything. B1 and B2 make (b) the pre-F170 behaviour by another route: a challenge that cannot
change the focus.

## 5. Research at the breaks

The sources were fetched in this session, 2026-11-16, by a delegated reader. Each quote below
is taken from the fetched text. Quotes are short because the fetch tool truncates; fragments
are marked. Three sources could not be read and carry no quote. Grades: **A** peer-reviewed
and replicated · **B** practitioner-measured, self-published by someone selling something (what
they sell is named) · **C** marketing, anecdote or conceptual only · **E** worth pre-registering.

| # | source | grade | break | read? | what it says (verbatim) | for the comparator |
|---|---|---|---|---|---|---|
| S1 | Prentice 1989, *Stat Med* 8(4):431 | A | A2, A3 | abstract (Europe PMC) | a surrogate needs "the true endpoint rate at any follow-up time to be independent of treatment" given the surrogate (fragment) | a hit stands in for a pass only if pass-per-hit does not depend on the patch's class. M4: it does, about 20–35× crypto against equity |
| S2 | Fleming & DeMets 1996, *Ann Intern Med* 125:605 | A, **against the proxy** | A3 | **no**: metadata only, paywalled | no quote | not leaned on |
| S3 | Chen, Geng & Jia 2007, *JRSS B* 69:919 | A, **against the proxy** | A3 | abstract | "We define such a phenomenon as a surrogate paradox."; "the sign of the treatment effect on the true end point is unpredictable" (fragment) | M4 is this paradox: crypto raises the surrogate and lowers the outcome |
| S4 | Athey, Chetty, Imbens & Kang, NBER w26463 (Rev Econ Stud 2026) | A, **for a proxy, conditionally** | A2, A3 | abstract and full text (ar5iv 1603.09326) | "the average treatment effect on the surrogate index equals the treatment effect on the long-term outcome."; "The three critical assumptions, Unconfoundedness, Surrogacy, and Comparability, are strong." | a proxy is legitimate as an INDEX: the predicted outcome, fitted where both rungs are seen. This is comparator e |
| S5 | Hohnhold, O'Brien & Tang 2015, KDD | **B: Google, which sells search ads, measured its own system** | A3 | full PDF | "the short-term effect is not always predictive of the long-term effect" | industry's fix was to model long from short, not to rank on short |
| S6 | Dmitriev, Frasca, Gupta, Kohavi & Vaz 2016, IEEE Big Data | **B: Microsoft's ExP team, which sells the products tested; Kohavi now sells experimentation training** | A3 | abstract page | "Ideally, an OEC is based on metrics in a short-term experiment that are good predictors of long-term value." | judge a challenger on a validated OEC; raw yield predicts the outcome negatively across classes |
| S7 | Manheim & Garrabrant 2018, arXiv 1803.04585 | C | A3 | abstract | "The importance of Goodhart effects depends on the amount of power directed towards optimizing the proxy." | a promotion rule is optimisation pressure on its proxy. Shapes only |
| S8 | Kandasamy et al. 2016, NIPS (multi-fidelity bandit) | A | A2, A3 | abstract and full text | lower fidelity means lie "within ζ(m), a known quantity, of its highest fidelity mean"; "It is possible for the lower fidelities to be misleading under this assumption." | a cheap rung may prune only with a known, bounded bias. A rung that reverses the ranking across classes may filter WITHIN a class and cannot rank ACROSS classes |
| S9 | Grover et al. 2018, AISTATS (delayed-feedback best-arm) | A | A4, c's sparsity | abstract | delay costs "can be offset if we have access to partial feedback received before a pull is completed" (fragment) | combine the rare costly outcome with a calibrated early signal; do not replace one with the other |
| S10 | Charnov 1976, *Theor Popul Biol* 9:129 | A | B3 | **no**: 403 | no quote | the rule is quoted through S11 |
| S11 | Kane et al. 2017, CogSci 39 (overharvesting) | A, **against the depletion prior as built** | B3 | full PDF | "leave the depleting patch when the local reward rate within a patch matches the overall lon[g-term average]" (fragment); "animals, including rats, monkeys, and humans, tend to stay in patches longer than is predicted by MVT" | in MVT, depletion is the MEASURED local rate falling. M2: ours does not fall at rung 1 |
| S12 | Bailey & López de Prado 2014, *J Portfolio Mgmt* (DSR) | A | A1, B3 | full PDF | "Not controlling for the number of trials involved in a particular discovery leads to over-optimistic performance expectations." | supports a trial-count penalty, which is against (a). Against (b)'s form: the hurdle grows like √(2 ln N) in EFFECTIVE independent trials, at the judged rung, not like 1/(1+n/24) at rung 1 |
| S13 | Harvey, Liu & Zhu 2016, *RFS* 29:5 | A | A1 | abstract | a new factor "needs to clear a much higher hurdle, with a t-ratio greater than 3.0" (fragment) | the hurdle rises with the searched family, and it applies at the judged rung |
| S14 | Efron & Morris 1975, *JASA* 70:311 | A | A4, c and d | full PDF; symbols transcribed | the empirical Bayes estimators were "slightly to substantially better than the MLE, with no substantial errors in the other direction." | shrink each patch's pass rate toward its class before any comparison. 0–12 passes per patch are noise as raw ratios |
| S15 | Thall, Fox & Wathen 2015, *Ann Oncol* 26:1621 | A, **against adaptive allocation** | A5 | abstract (full text blocked by CAPTCHA) | "Outcome AR has several undesirable properties."; "a greatly overestimated actual treatment effect difference" (fragment) | estimate from the NON-adaptive shadow attempts; a promotion must not feed the estimate it was judged on |
| S16 | Villar, Bowden & Wason 2015, *Stat Sci* 30:199 | A, the balance to S15 | B1 | abstract | "bandit approaches offer significant advantages"; "severe limitations, in terms of their resulting statistical power" (fragment) | an exploit-heavy index buys reward and loses the power to learn. The shadow must buy the learning the index cannot, and an inert (b) buys none |

Kohavi et al. 2009/2010 ("Controlled experiments on the web") was sought and is **not read**:
the PDF was unreadable.

**Patterns and anomalies, by break.**
- **A2 and A3** are the *surrogate paradox* (S3), in the field where it was named, clinical
  trials. Prentice's criterion (S1) fails here. The remedy that survived in medicine, economics
  and online experimentation is the same: a surrogate INDEX that predicts the costly outcome
  and is validated where both rungs are seen (S4, S5, S6). The bandit literature agrees: a
  cheap rung prunes only within a known bias (S8).
- **A4** and the sparsity of passes are Stein's problem (S14). Shrink by class, and decide by
  posterior, not by a raw ratio.
- **A5** is the reusable-holdout leak (Dwork 2015, carried from R-F170 §5) and outcome-adaptive
  bias (S15). The shadow is valuable BECAUSE its rotation is not adaptive.
- **B1 and B2.** An exploit-only comparator has no power to learn (S16). This is the bandit
  version of "(b) echoes the index".
- **B3.** Depletion is an assumed curve where foraging theory expects a measured one (S11). Its
  INTENT, a trial-count hurdle, is sound (S12, S13), but it belongs at the judged rung, in √ln N
  form.

## 6. Refined options

Brainstormed from the breaks and the research. Each is one change to the measured quantity
or the decision rule, so that each break is answered by the smallest change that answers it.

| option | the quantity, both sides measured the same way | the decision | answers | what it costs |
|---|---|---|---|---|
| **a** (live) | raw hit yield | 20% margin | n/a | breaks A1–A6 |
| **b** | hit yield × 1/(1 + n/24) | 20% margin | A1 | breaks B1–B5 |
| **c** | posterior-mean PASS rate per attempt, Beta prior centred on the patch's CLASS pooled pass rate, strength N0 = 500 attempts | 20% margin | A2, A3 (it measures the outcome), A4 (shrunk), B1 (it is not an index term) | it rests on rare passes (40 in the store), so most of its signal is the class prior |
| **d** | c's posteriors | P(v_shadow > v_weakest) ≥ 0.80 | as c; the margin becomes a probability (S14) | it can fire on a confident small difference |
| **e** | the surrogate index (S4): the index's own shrunk hit yield × the CLASS's pooled pass-per-hit | 20% margin | A2, A3 (calibrated to the costly rung by class), A4 (shrunk), B1 | it trusts the class mapping (S4's "Comparability"); within a class it inherits rung-1's ranking, which S8 allows |

**Considered and not carried.**
- **A recent-window (marginal) yield,** MVT's local rate. M2 shows no fall at rung 1 to detect.
  It would also re-measure the screen's permissiveness (A2).
- **A √(2 ln N) DSR hurdle in the comparator.** S12 and S13 place the hurdle at the judged
  rung. A pass count already arrives AFTER the judge, whose deflated score ranks but does not
  gate (addendum 621). Putting the hurdle into a promotion rule would be a second hurdle at the
  wrong rung. Recorded as a finding for the index's depletion term (§10), not as an option.
- **Estimating only from shadow attempts** (S15). The live store does not mark which attempts
  were made under a shadow look. Recorded as a LIMIT and carried into the E pre-registration
  (§10).

## 7. Simulation: pre-registration

Written before the pre-registered run. The script is `scripts/mc_f183_shadow_comparator.py`;
its header and `R24` literal carry this text.

**Scored on the comparator's own decisions against the world's truth.**
- **precision:** of the promotions, the share where the shadow's true pass rate beats the
  weakest focused patch's;
- **recall:** of the challenges where the shadow truly beats the weakest by the 20% margin,
  the share that were promoted;
- **drained share:** the share of promotions to a patch at depletion ≤ 0.05;
- **value over oracle:** the focus's true pass rate summed over the run, against the top-K
  by true rate.

Outcomes alone cannot separate comparators while the tenure is one tick (F170). This was
recorded before the run.

**Worlds.** 30 patches in 4 classes:

| class | patches | screen base rate | pass rate per attempt | basis (R1) |
|---|---|---|---|---|
| crypto | 4 | 0.882 | 0.0004 | M4, derived from data |
| equity | 20 | 0.606 | 0.0029 | M4, derived from data |
| forex | 2 | 0.744 | 0.0049 | M4, derived from data |
| commodity | 4 | 0.685 | 0.0010 | rate chosen a priori: half the pooled rate, against 0 passes in 871 live attempts, because a zero class makes every comparator agree |

Other world constants:
- patch spread inside a class: lognormal σ = 1.0, chosen a priori (equity/US/semis is about
  1.8σ above equity);
- hit-rate concentration: 20, chosen a priori;
- history: 10–2,000 prior attempts, log-uniform, as F170;
- 6 attempts per focused patch per tick, derived from data (about 17,000 live attempts over 94
  ticks and about 30 patches);
- K = 8, T = 90.

| kind | what it is |
|---|---|
| **measured** | the proxy is anti-aligned with the outcome across classes, as M4 |
| **aligned** | the hit rate rises with the true pass rate. This is the world where (a) IS right: the coverage twin |
| **depleting** | measured, and the true pass rate halves at 300 in-cluster trials (chosen a priori). Depletion's best case, where (b) should do best |

**The decision rule.**
- **(i) The plant.** (a) in `measured` has precision below c's → RED, on every seed.
- **(ii) A comparator qualifies** on every seed if it:
  - gains at least `MATERIAL` = 0.05 precision over (a) in `measured`;
  - gains at least 0.05 over (a) in `depleting`;
  - loses at most `NO_LOSS` = 0.02 against (a) in `aligned`.

  Both figures are chosen a priori, as F87 and F170.
- **(iii) Among the qualifiers,** the recommendation is the one with the highest mean precision
  across the three kinds. A tie within 0.01 goes to the simpler rule (fewer constants).
- **(iv) The shipped path.** (a)'s focus and promotions must equal
  `focus_allocator.allocate_attention` tick for tick on 2 worlds per kind per seed.
- **Seeds:** 7, 11, and 739936 (2026-11-16's ordinal). Seed 1 was the disclosed smoke run and
  is excluded. 60 worlds per kind per seed.

*(Disclosure, item 4 of the break test, written at the time: the simulation script was
drafted while the §5 research was still running. One smoke run was made to check that it
executes. It used seed 1, 2 worlds per kind, and wrote only to the session scratchpad, at
2026-11-16 ~12:55Z. Its figures are not used anywhere in this note. Its seed is excluded from
the pre-registered run.)*

## 8. Simulation results: RED, no refined comparator qualifies

The run: 2026-11-16, seeds 7, 11 and 739936, 60 worlds per kind per seed, 13 s. Record:
`artifacts/mc_f183_shadow_comparator.json`.

**Shipped path.** (a)'s focus and promotions equal `allocate_attention` on 1,620 ticks, with 0
mismatches. **The plant** is RED on every seed: (a)'s precision in `measured` is below c's.

| precision, range over 3 seeds | measured | depleting | aligned (the coverage twin) |
|---|---|---|---|
| a, raw yield (live) | 0.29–0.31 | 0.20–0.23 | 0.99–1.00 |
| b, depletion-adjusted | 0.28–0.30 | 0.22–0.27 | 0.99–1.00 |
| c, class-shrunk pass rate | 0.80–0.83 | 0.73–0.76 | 0.79–0.80 |
| d, posterior P ≥ 0.80 | **0.89–0.90** | **0.83–0.88** | 0.84–0.87 |
| e, surrogate index | 0.68–0.71 | 0.61–0.63 | 0.87–0.90 |

**Promotions, recall and value.**
- **Recall** in `measured`: a 0.12, b 0.02, c 0.64–0.66, d 0.43–0.47, e 0.44–0.46.
- **Promotions per cell:**
  - b promotes about 1/7 as often as a (165–345 against 1,158–1,305). This is (b)'s inertia
    (B1), reproduced off the live data.
  - b's drained share is 0.0. Every other comparator's is 0.33–0.45. The model's history is
    log-uniform 10–2,000, so drained patches are common.
- **Value over oracle** moves by less than 0.01 across comparators in every kind:
  - measured 0.375–0.394;
  - aligned 0.468–0.495;
  - depleting 0.446–0.480.

**Against the decision rule.**
- (ii) requires a gain of at least 0.05 in `measured` and in `depleting`, and a loss of at most
  0.02 in `aligned`.
- c, d and e each gain 0.39–0.66 precision in `measured` and `depleting`, and each LOSES
  0.09–0.20 in `aligned`: c 0.19–0.20, d 0.12–0.15, e 0.09–0.12.
- None passes the coverage twin.
- b gains nothing anywhere (−0.015 to +0.056) and fails as well.
- **The gate is RED, and the rule is not moved** (R3: nothing about the check is changed to
  accommodate the result).

**What the RED says (R3: "where a build does not move the verdict, that is the finding").**
1. **The trade is real and lopsided.** Every comparator that measures the costly outcome pays
   in the one world where the cheap proxy is already right, because a class prior or a pass
   count is noisier than a hit rate the outcome tracks. The loss there (0.09–0.20) is a
   fraction of the gain where it is not (0.39–0.66).
   - Which world the estate is in is a measurement, not an assumption: M4 is the
     `measured` world, the proxy reversed across classes.
   - But a world's class mapping can change (S4's "Comparability").
2. **The comparator is the small lever.**
   - With a one-tick tenure, no comparator moves the focus's value by as much as 0.01.
   - The index, which ranks on the same rung-1 yield, carries the surrogate paradox itself:
     value over oracle is 0.38 in `measured` against 0.48 in `aligned`.
   - That is a gap in the index, not in the challenge. It is logged through the door as
     **CL-729** (F183, needs a ruling: the index terms are the spec).
3. **(b) is dropped.** It answers A1 by firing almost never, and it fails every world.

## 9. Break test (seven items), on the options carried

1. **Reused holdout.** d and e compare on evidence the challenge does not feed back. The
   tenure is one tick and the one-per-tick cap is unchanged. S15 asks that the estimate come
   from non-adaptive attempts. The live store cannot separate shadow attempts (LIMIT L1).
2. **Hindsight labels.** None. Every quantity is read from rows written before the tick. The
   class rates are pooled over the store to date.
3. **Small N per cell.**
   - Live: 40 passes in all, 0–12 per patch. That is why c, d and e shrink by class (S14).
   - In the model: 1,115–1,831 promotions per cell.
   - A shadow-first window must be long enough to resolve its promotions downstream (§10).
4. **Uncounted trials.**
   - One smoke run, disclosed in §5's note (seed 1, excluded).
   - One pre-registered run.
   - No constant moved between them.
   - Adopting any comparator is a phase re-ruling and a KC4 trial
     (`shadow_preregistration.md`).
5. **Cost differences.** None. Attention is unmetered this phase. The comparator reads stores
   that already exist: bg_progress outcomes and the presence recut.
6. **A settled ruling it re-opens.** Yes: the pre-registered comparator, and only by ruling.
   The 20% margin, the 10% slice, the one-per-tick cap and F170's one-tick tenure are
   untouched by c and e. d replaces the margin with a probability, which is a second
   re-ruling.
7. **An existing module it duplicates.**
   - `capability_inventory --check shadow`, `--check presence` and `--check surrogate` were
     run.
   - `adaptive_apex/research/cell_prediction.py` reads the same outcome vocabulary per cell,
     not per patch.
   - `presence_seeding.recut_from_bg_progress` is the recut c, d and e would extend with pass
     counts, not duplicate.

**LIMITs.**
- **L1.** Shadow-look attempts are not marked in the store, so S15's non-adaptive estimate
  cannot be taken live yet.
- **L2.** Value over oracle is bounded by the one-tick tenure, so the comparator's effect on
  outcomes is unmeasurable at this tenure (F170 §7 found the same).
- **L3.** The class constants are this store's figures, and the commodity rate is chosen a
  priori.

## 10. Triangulation, and the one ask

**Agreement:**
- Measurement M4, sources S1, S3, S4, S6 and S8, and the simulation agree that raw yield is
  the wrong quantity across classes. In the world the live data show, its precision is below a
  coin (0.29–0.31).
- All three legs agree that (b) is inert.

**Disagreement:**
- The simulation's coverage twin disagrees with adopting any refined comparator outright: each
  costs 0.09–0.20 precision where the proxy is right.
- The research (S4's Comparability, S15) disagrees with trusting a class mapping that has not
  been validated forward.
- That disagreement is the finding, R4 clause (a). It points to evidence-first, not to a
  build.

**The ask (one, returned to Hussain through amos-assistant).** CL-718: (a) stays in force;
(b) is dropped (inert in all three legs). For the comparator:
- **Recommended: d (posterior P ≥ 0.80 on class-shrunk pass rates), in SHADOW beside (a)**,
  and nothing it decides changes the focus.
  - Each tick records what d would have promoted.
  - d is scored on the downstream passes of the patches each comparator picked, against the
    seeded rotation (S4, S5, S6: validate the mapping where both rungs are seen).
  - The decision comes at a pre-registered count of downstream-resolved shadow picks. That
    count is to be fixed in the shadow's pre-registration before it starts.
  - Shadow-first is the estate's own route for a criterion that has not been validated
    (addendum 623).
- **The alternative: adopt d now**, accepting the measured 0.12–0.15 loss if the class
  mapping turns aligned. This is a phase re-ruling and a KC4 trial.
- **The larger lever is CL-729,** the index measuring rung-1 presence. That is a separate row
  with its own ruling.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Prentice 1989, *Stat Med* 8(4):431 (line 178) |
| A | Kandasamy et al. 2016, NIPS (multi-fidelity bandit) (line 185) |
| A | Grover et al. 2018, AISTATS (delayed-feedback best-arm) (line 186) |
| A | Charnov 1976, *Theor Popul Biol* 9:129 (line 187) |
| A | Bailey & López de Prado 2014, *J Portfolio Mgmt* (DSR) (line 189) |
| A | Harvey, Liu & Zhu 2016, *RFS* 29:5 (line 190) |
| A | Efron & Morris 1975, *JASA* 70:311 (line 191) |
