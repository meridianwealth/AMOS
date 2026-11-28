# R-CL396 — g4's accounting of the held book

F02-GATES-THAT-CANNOT-FAIL, row CL-396 (logged by prod-8a, 2026-10-26, while
folding CL-308). Session adaptive-apex-oneclick-prod-49, 2026-10-26.
Pre-registration `artifacts/mc_cl396_g4_accounting/preregistration.md`
(sha1 123971e9), written before any code; gate
`scripts/mc_cl396_g4_accounting.py`, records `run_seed<N>.json` beside it.

## Gap (R3, named before the build)

**Missing:** `adaptive_apex/research/judge.py` `g4_correlation_to_book` had
no account of a held-book member it could form no pair with — *"`if not
pairs: continue`"*. `tail_correlations` forms none below 60 shared dates
(`MIN_ALIGNED_OBSERVATIONS`) or where a leg has zero variance on them
(`alignment.pearson` returns None). The member stayed in `book_size`, in
neither the measured count nor `unmeasured_pairs`, and the reason never named
it.

**What the system does without it:** a reader of the record cannot tell a
thin book from a skipped one, and cannot tell how much of the book the mean
speaks for.

**Measured on our own stores (2026-10-26, HEAD a40c895d):**
- The live held book has 6 members (weights 0.03 to 1.88). Leave-one-out on
  the daily book: 30 pairs, 24 measured, 6 unmeasured for a thin TAIL, 0
  skipped. So on daily cells the row's defect is latent.
- An intraday candidate (the last 800 bars of the cached `005930_KO_1h.csv`,
  keys like `2026-10-26 04:00`) shares **0** dates with every member. HEAD's
  record reads `book_size=6, unmeasured_pairs=0`, with a reason blaming thin
  tails. In the creation loop's failure ledger, **2,665 of 5,521** judged rows
  are intraday cells (4h 912, 1h 788, 8h 647, 15m 318), and g4 is computed on
  every cell. So the defect is not latent there: it is the reading on about
  half of everything judged.
- **0 of 5,544** judged rows in `bg_failures.jsonl` and `bg_passes.jsonl`
  carry any g4 field. The creation loop computed g4 and persisted none of it,
  and `scripts/calibration_run.py` read `g4.shrunk_pairs`, a field the record
  lost on 2026-09-03 (R-CL-25), so it raised AttributeError on its first
  judged cell.

**What the mechanism does that the check does not require:** the check is
"book_size minus measured minus unmeasured should be zero". The build also:
- refuses a record that breaks that identity at construction
  (`G4Record.__post_init__`), so no future caller can drop a member;
- names every unmeasured member with a cause from a closed vocabulary read
  from the data (`calendar`, `thin_overlap`, `degenerate`, `thin_tail`,
  `degenerate_tail`);
- records the unmeasured share of the book's running-score WEIGHT (a count
  cannot tell one heavy member from five light ones);
- records the no-assumption interval for the whole-book mean;
- carries all of it to the store through ONE serializer,
  `g4_persisted_fields`, used by all three writers.

## Sources, graded

| Grade | Source | What it says (verbatim) | Used for |
|---|---|---|---|
| A | CONSORT 2010 Statement, Schulz, Altman & Moher, checklist items 13b and 16 (quoted from a journal's reproduction of the checklist, Springer ESM 402_2025_6000; the BMJ and PMC pages refused the fetch) | 13b: "For each group, losses and exclusions after randomisation, together with reasons"; 16: "For each group, number of participants (denominator) included in each analysis" | Every unit entered is accounted for, each exclusion with its REASON, and the denominator stated. That is I1 and the cause vocabulary. |
| A | Rubin (1976), "Inference and missing data", *Biometrika* 63(3), quoted from the estate's own note `research/R-F16-forward-exposure.md` (abstract) | "it is appropriate to ignore the process that causes missing data if the missing data are 'missing at random'" | Dropping a member is harmless only if why it is missing is unrelated to its correlation. A young sibling of the candidate's own family is both thin and similar: not at random. |
| A | Horowitz & Manski (2000), "Nonparametric analysis of randomized experiments with missing covariate and outcome data", *JASA* 95(449): 77-84; CITED, quoted through Gabriel, Sjölander & Sachs (arXiv 2010.05220) because the JASA text was not reachable | (Gabriel et al.) Horowitz and Manski "derive bounds ... making no assumptions about the missingness mechanism" | The interval puts each unmeasured member anywhere in [-1, 1], so no imputation is made and R-CL-25's "never blended" holds. |
| A | Longin & Solnik (2001), "Extreme correlation of international equity markets", *J. Finance* 56(2), quoted from `research/R-F42-sim-calibration.md` | "Correlation increases in bear markets, but not in bull markets." | Body and tail correlation differ, so a body figure is not a tail figure. That is the basis of the break test of the contrary arm. |
| A | Stambaugh (1997), "Analyzing investments whose histories differ in length", *JFE* 45(3): 285-331; abstract via RePEc — **THE OPPOSING SOURCE** | "The longer histories provide greater information about moments of returns" | Argues against truncating to the common sample: use what short histories carry. Tested as arm D3 below. |

**Argues the other way: Stambaugh.** Don't throw away a short history;
estimate from it. His method links the short-history asset to the
long-history ones through a joint normal / linear model. That model is about
body moments. Our figure is a lower-TAIL correlation, and Longin & Solnik
show the tail does not follow the body. Imputing a tail figure from a body
figure is the blend R-CL-25 removed. R-CL-25's basis is that the shrinkage
direction flips with tail composition, measured on our data (P2.1). D3 below
measures what that rule costs and what it saves.

## Simulation (pre-registered, GREEN)

`scripts/mc_cl396_g4_accounting.py`, seeds 20261026, 7 and 396 (fixed in the
pre-registration), 300 worlds per scenario (S1 MCAR thinning, S2 MNAR
thinning, S3 one member of each cause). Every invariant held on every seed:

- **I1:** accounting holds on every world.
- **I2:** the interval contains what it bounds.
- **I3:** the measured mean is unchanged against HEAD to 1e-12.
- **I4:** every planted cause is named correctly.
- **I7:** two runs are byte-identical.
- **I6, the live leg:** an intraday candidate reads 6 of 6 members `calendar`
  at weight share 1.0; leave-one-out holds I1 on every member.

12 plants ran and all 12 went RED: P-drop, P-onecause, P-countshare and
P-collision, each on 3 seeds. The twin was GREEN.

- **I5, the share is load-bearing (finding):** on S2, the error of the
  measured mean against the full-information mean rises with the unmeasured
  weight share. Spearman is 0.70, 0.68 and 0.74, permutation p 0.0005 on
  every seed. A record without the share cannot tell its reader how far the
  mean may be from the book's.
- **Contrary arm D3, pre-registered worlds:** D3 beats D0's point
  materially on every seed and scenario. RMSE 0.058–0.073 against
  0.099–0.148; 95% intervals of the difference exclude 0 by 0.016–0.108.
- **D3's POST-HOC break test** (labelled post-hoc; scratch script, not in
  the gate). The pre-registered worlds give every member the SAME crash
  shock, so the tail always moves with the body: the one condition under
  which a body figure proxies a tail figure. With each member's crash drawn
  on its own, so that body and tail decouple (S4, S2's thinning kept), D3's
  RMSE advantage is not material on 2 of 3 seeds: intervals
  [-0.021, 0.011] and [-0.021, 0.008], and [-0.034, -0.008] on the third.
  D3 also picks up a systematic BIAS of **+0.054 to +0.062**, while D0's
  point stays unbiased (-0.013 to +0.001). D3 trades variance for bias in
  exactly the condition R-CL-25's own basis says holds on our data.
  **Not adopted; R-CL-25 is not re-opened, and no ruling is raised.**

## Differential

- **D0 (HEAD):** the skip. P-drop is RED: the identity breaks on S1, S2 and
  S3, and P-collision too: a member literally named "candidate" collapses
  the two series onto one key.
- **D1 (count only):** fixes I1 but cannot tell a calendar mismatch from a
  thin history, and the interval cannot be formed without the weights.
- **D2 (the build):** every invariant.
- **D3 (contrary):** see above.

## Pre-mortem — "it goes wrong because…"

1. *A daily candidate whose keys carry a time component.* It reads
   `calendar` against a date-keyed book. That is the right word, and the
   cause is named rather than hidden.
2. *Zero-weight members.* They are counted and named, and add 0 to the
   share. The book's weight is the denominator, which is never zero (the
   all-zero book is refused).
3. *A caller constructs a G4Record by hand.* The identity refusal fires
   unless the counts add up. The only hand-built records in the tree are
   cold-start ones (book_size 0), which still construct.
4. *The single-shock R-CL-25 case.* It needs regime labels g4 does not
   thread. If it ever arises it is refused loudly, never filed under a
   wrong cause.
5. *The persisted block bloats the judged row.* Measured: at most one entry
   per held-book member (6 today).

## Route (R4)

1. **Cached data first:** the live held book and the intraday cache, above.
2. **The failing thing's docstring:** *"held book is a sequence of (name,
   returns_mapping, running_score) for EVERY passed strategy"*. Every member
   was meant to be read, so skipping one contradicts the function's own
   contract.
3. **Provenance and scope:** R-CL-25 (addendum 168) rules a thin pair
   *"recorded `unmeasured`"*. A member with fewer than 60 shared dates
   necessarily has fewer than 60 joint tail observations, so R-CL-25 governs
   it by its own words, and nothing new is ruled.
4. **Consumers:** the three writers and `scorecard_writer`'s columns 30–33.
   The scorecard writer has no live caller.
5. **The store:** 0 of 5,544 rows carry g4.
6. **The ledger:** addenda 168 and 169, and the CL-308 fold (prod-8a) that
   logged the row.
7. **Then the literature.**

The defect claim survives every step.

## Reconciliation

- **The code:** skipped the member; the loop persisted nothing; a writer
  read a removed field.
- **The vault:** R-CL-25 says count and surface; F23 reserves the g4
  columns; the judge's own docstring says every member.
- **The research:** account for every unit with its reason (CONSORT); a drop
  is harmless only at random (Rubin); bound without assuming (Horowitz &
  Manski).

They disagree because R-CL-25's build (2026-09-03) handled the thin TAIL the
estimator reports and never met the member the estimator does not report.
And the persistence step was never built for g4 although it was for g3: an
unbuilt intent, not a stale document. Reconciled as D2.

**Agreement:** the graded sources, the measurement on our own stores, and the
pre-registered simulation all agree on D2. The sources are CONSORT 13b/16,
Rubin 1976 and Horowitz-Manski 2000. The measurement covered the live
six-member held book, 2,665 of 5,521 judged rows intraday, and 0 of 5,544
rows carrying g4. The simulation (`scripts/mc_cl396_g4_accounting.py`,
3 seeds × 900 worlds, 12 of 12 plants RED) is GREEN. They disagree on one
thing, and it is named: the opposing source's imputation (D3) wins on the
pre-registered worlds and loses its edge to a +0.06 bias once tail and body
decouple, so the reconciled picture keeps R-CL-25.

## Classification

K15 CONSERVATION-GAP: members in are not members accounted. Engineering;
`Needs a ruling` no. **No provisional:** the build restates R-CL-25 for the
case its text already covers, and changes no verdict (g4's line is unruled
and gates nothing). R3 re-score: no scenario module reads g4, so nothing to
re-score.

## Found on the way

- **The calibration writer's dead field and the loop's missing persistence.**
  FIXED in this diff, logged through the door into F02.
- **g4 cannot measure an intraday candidate at all** (every member reads
  `calendar`). The natural fix is to compound the candidate's bars to the
  book's daily clock, and it was **measured and not built**:
  `scripts/measure_series_clock.py` finds 42 of 152 FX crosses (including the
  traded CHFSGD and CHFZAR) and 9 crypto series whose intraday and daily
  files disagree by ONE day. ZARAUD reads -0.045 at lag 0 and 0.942 at
  lag -1. A naive aggregation would silently report a near-zero correlation
  for them. So the build is blocked on a clock check, and both are logged
  through the door: the clock as a DATA fault, the intraday g4 into F02.

## Limits

- The interval bounds what the unmeasured members could do. It carries no
  estimation error of the measured pairs: it is not a confidence interval,
  and its own docstring says so.
- Rows judged before this fold carry no g4 field and are not back-filled.
- The scorecard writer reads the new keys but has no live caller.
