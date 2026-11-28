# R-CL743 (redo): close CL-693 on its first read, or read again? The four steps, in strict order

Session A14, worktree wt-A14, 2026-11-19. Cluster F173-CUTOVER-MEASUREMENT, row CL-743, dispatched from
batch B-7 (Hussain, 2026-11-19: *"yes"*). Method: Hussain's four steps, strict order, one commit each.
1. Break-test EVERY option alone, on our stores.
2. Research at each break, graded, quoted from full text.
3. Refine, and state the recommendation with its reason.
4. Pre-register (committed before any code is written or run), then simulate.

## Why this is a redo, and what is carried

Session A4's note `research/R-CL743-cutover-close-or-second-read.md` (pre-registration 9708597c, result
b7d821a6, reconciliation 2a3d1d73) was held as NOT four-step ready (amos-assistant's queue,
2026-11-17/18). Against the order Hussain tightened on 2026-11-18, it falls short in five places:
- **(i) One commit.** Steps 1 to 4 landed in one commit (9708597c).
- **(ii) Not every option broken.** Step 1 broke two options (O1, O2). The three refined options (its R1
  to R3) and the option finally recommended (R2's harm arm joined to R3's reassurance arm, its section 5)
  were never broken on the stores.
- **(iii) Sources not read.** Its section 2 says the sources *"were not re-read in this session"*.
- **(iv) Recommendation late.** No recommendation was stated before the pre-registration. One was
  stated after the run, and its section 5 itself labels it *"not itself a pre-registered option"*.
- **(v) Artefact uncited.** The run record `artifacts/mc_cl743_second_read/run_2026-11-17.json` does not
  cite its pre-registration's hash.

**Carried, by section, and not re-argued:**
- the Route, Differential, Gap and Pre-mortem of that note;
- its own measurement of the 16-point floor;
- its O1 and O2 breaks (its section 1). They are re-measured below where the stores have moved.

**Not carried:** its sources (re-fetched in step 2 of this note), its simulation and its recommendation.

**Blind to the after window.** No after-window OUTCOME is computed anywhere in this note. Addendum 1239
already published the first read (42 after sessions). This note reads after-window COUNTS and SHAPE
only: how many sessions, on which days, on which model, how many submitted a close, how many closes have a
first outcome. It reads M2 values only for the before and placebo windows, which were already published.
That keeps step 4's pre-registration blind beyond what 1239 made public.

## Route (R4), restated for the redo

- **The claim:** CL-743's own cell in vault `05-build/open-items.md`: *"R-CL693-1 (...) was break-tested
  on the read, not on the closure, and the read could detect only changes of 19 to 27 points with M1
  resting on 3 closes"*.
- **Step 2, the source's text:** `research/R-F171-before-after-prereg.md` section 11.5 tests the read.
- **Step 6, the ledger:** addendum 1239 closes CL-693 on R-CL693-1, PROVISIONAL.
- **No disposition of CL-743 or R-CL743-1 is on the record.** Searched 2026-11-19: the ledger at d1a92fb1
  (`grep -a "CL-743\|R-CL743"`, no hit) and the vault register (row OPEN). R2: nothing to re-ask.

## Step 1 — break-test every option alone, on our stores (2026-11-19)

### The stores, measured on this tree

Measured 2026-11-19 ~12:00Z (the scripts print JSON, redirected to the files named; they write nothing themselves) with the shipped reader's own functions (`scripts/measure_cutover.py`):
- `research/data/R-CL743/step1_breaktest.py` writes `step1_out.json`;
- `research/data/R-CL743/step1b_shape.py` writes `step1b_out.json`.

The inputs:
- the saved transcripts under `~/.claude/projects/C--dev-AdaptiveApex*`;
- `data/governance/close_queue.jsonl` of the live tree;
- `data/governance/shell_refusals.jsonl` of the live tree;
- `git log` of this tree at 43800e60.

| | placebo_early (10-23..11-05) | before (11-06..11-12) | after (since the landing), COUNTS |
|---|---|---|---|
| builder sessions | 46 | 66 | **147** (11-13: 35, 11-16: 32, 11-17: 33, 11-18: 33, 11-19 so far: 14) |
| submitted a close (`close_queue.py submit`) | **1** | **54 (82%)** | **82 (56%)** |
| median hours / median tool calls / mean segments | 23.2 / 320 / 3.04 | 4.66 / 180 / 1.06 | 1.21 / 136 / 1.00 |
| model | n/a | 64 Opus 5.5, 2 Fable 5.1 | 146 Opus 5.5 |
| M1 closes with a first outcome | 1 | 43 | **17** (in 13 sessions); counted, not scored |
| `never handoff_check.py` | 2% | 36% | not read |
| `never log_fault.py` | 17% | 30% | not read |
| `never record_ruling.py` | 74% | 83% | not read |
| `never build-method` | 100% | 33% | not read |

**The before window, split by exposure.** `never handoff_check.py`:
- **24% of the 54 sessions that submitted a close;**
- **92% of the 12 that did not.**

The other two tools barely depend on it:
- `log_fault.py`: 30% against 33%;
- `record_ruling.py`: 85% against 75%.

**Drift since the landing** (`git log --since=2026-11-13T10:17Z` on the paths the M2 measures read):
- `tools/handoff_check.py`, `tools/log_fault.py`, `tools/record_ruling.py` and `tools/build_method.py`:
  one commit each, 1490f7b5 (11-18, CL-853). It is a UTF-8 console fix. `record_ruling.py` also has
  aeebc572 (11-13, CL-703).
- `tools/close_queue.py`: 4 commits.
- `tools/hooks`: 4 commits.
- `FIX_DRILL.md`: 3 commits.
- `CLAUDE.md`: 1 commit.

None of these changes how a step is invoked, so the M2 regexes still match. The process around the steps
did change in the after window. Each item below is a ledger-recorded ruling:
- one cluster per session (CL-692, 11-16);
- the dispatcher's hands;
- `/clear` before each new hand;
- the four-step send-backs (11-17/18).

**Projection** (derived from data: the pace of the three full days 11-16..11-18, 32 to 33 a day): about
**430 after sessions by the end of 2026-11-27**. Of those, the 42 of the first read are about 10%.

### The options

Every candidate is broken here, including the ones A4's note added in its refine step, the one it
recommended after its run, and two it never considered (O6, O7). Measured breaks are in **bold**.

**O1. Close now on the first read, wording corrected** (A4's R1: tokens ANSWERED; behaviour UNANSWERED AT
THIS POWER, with each measure's smallest detectable change; R-CL693-1's reopen triggers kept).
- *Breaks on M1.* Closes whether sessions close better with 17 scored closes on record and more arriving.
  The question F171 asked first is left unread. But under the shipped rule M1 can never read MOVED: its
  placebo window holds **1** close (`placebo_diff` needs 20 a side), so it reads NO PLACEBO at any n.
- *Breaks on the record it leaves.* **The first read's M2 values are themselves confounded by exposure,
  which 1239 does not say.** Whatever 1239's `handoff_check` -13 points meant, a shift in the share of
  sessions that submit moves it by itself (see O2). O1 must therefore correct more than the "no change"
  wording: it must name the confound.
- *Holds:* tokens (uncensored per-call -34%, 1239 D1). It costs nothing. It does not re-read.

**O2. A naive second read at 2026-11-27, same shipped rule** (A4's R2).
- *Breaks on the placebo, MEASURED, which A4's simulation drew wrongly.* A4's worlds drew the placebo
  window at the before window's own rate (no drift). On the stores the placebo differences are:
  - **`handoff_check` +34 points;**
  - **`build_method` -67;**
  - **`log_fault` +13;**
  - **`record_ruling` +9.**

  The shipped rule reads MOVED only if |diff| > |placebo|. So a harm on `handoff_check` must exceed **34
  points** to be seen, at any n, and `build_method` must exceed 67. The 0.64 "harm found at Delta 15" that
  A4's table gives R2 does not exist on these stores for `handoff_check`. The placebo measures a regime
  change, not noise: only 1 placebo session submitted a close, because `close_queue.py submit` landed on
  11-06 and the build-method skill landed on 11-11 (1239 D2).
- *Breaks on exposure, MEASURED.* `never handoff_check` is 24% among sessions that submit and 92% among
  those that do not. The share that submitted fell from **82% before to 56% after** (a shape count). At the
  before window's own conditional rates and the after window's mix, the per-session rate is expected to
  move from 36% to about **54%, +18 points, with no change in behaviour at all**
  (0.56 x 0.24 + 0.44 x 0.92; derived from data). The measure reads a change in who the sessions are as a
  change in what they do.
- *Breaks on multiplicity.* Two looks at an uncorrected 5% (A4's O2, carried).
- *Breaks on drift.* Four process rulings landed inside the after window (above). Each one changes which
  sessions exist, not only how a session behaves.
- *Breaks on the reused holdout.* About 10% of a 11-27 read is the 42 sessions already read and
  published. Small, but non-zero and known.

**O3. One final non-inferiority read at a 15-point margin** (A4's R3).
- *Breaks on exposure, decisively.* The +18-point mechanical shift on `handoff_check` exceeds the
  15-point margin before any behaviour enters. So **"not worse by more than 15" cannot be shown for
  `handoff_check` even if sessions follow the drill exactly as before.** A4's 0.72 "useful reassurance"
  holds only in worlds without the mix shift.
- *Breaks on the margin's basis.* The 15 points is "the smallest harm the design could approach", which
  is a fact about the design. It does not say what harm matters. Non-inferiority wants a margin from the
  question (ICH E9's clinical-relevance basis), and none was stated. To be researched in step 2.
- *Breaks on the floor.* The before window caps power at about **16 points** (at n_after = 10^6: 16.6
  for `handoff_check`, 15.8 for `log_fault`, 12.8 for `record_ruling`, 16.2 for `build_method`; derived
  from data). With a 15-point margin, the one-sided bound must land below 15 while its half-width alone
  is about 10 points (1.645 x sqrt(p(1-p)/66 + p(1-p)/430) at p = 0.36). The observed difference must
  then be under about 5 points.
- *Holds on multiplicity:* one look, pre-registered.

**O4. One final read judged two ways: harm by the shipped rule, no-harm by the 15-point margin** (A4's
recommendation, after its run).
- *Breaks on every O2 and O3 break together.* Its harm arm is O2's arm, which is blind under 34 points on
  `handoff_check`. Its reassurance arm is O3's, which the mix shift defeats. On the stores, for
  `handoff_check`, it reads "unanswered" whatever the sessions did.
- *Breaks on its provenance.* It was chosen after the simulation (A4's section 5 says so), so it is a
  forking-path choice (Gelman and Loken, to be quoted in step 2).

**O5. The same-build replay** (R-F171 section 6: k landed clusters rebuilt from their base, once on the old
CLAUDE.md and once on the core; k = 5, r = 2 gives 20 sessions).
- *Breaks on availability, MEASURED.* The sandbox it needs now exists in part: `low_integrity.py` (F149 /
  CL-616, RP-BUILD-1, 305a04be). Its own gate `scripts/mc_build_sandbox.py` **reads FAILS**: from LOW
  integrity the live .env and Claude's credentials file are READABLE and outbound TCP is OPEN
  (`research/R-CL616-builder-replay.md` section 6). *"No replay case may run while it does."* Closing it
  is an OS act, Hussain's (options (a), (b) or (c) in that note).
- *Breaks on cost.* About 0.9 billion cache-read tokens for 20 sessions (R-F171 section 6, derived from
  the before window). RP-BUILD-1's 5-case pilot was approved at USD 15 to 50.
- *Breaks on n.* 20 sessions, 10 an arm, detect only very large effects on a binary step. Its strength is
  attribution, not power.
- *Holds:* it is the only option that tests cause. It also reuses RP-BUILD-1's sandbox, which is not
  duplicated.

**O6. Read M2 conditional on exposure** (each step's skip rate among sessions that submitted a close; new,
from the break above). Pre-registered before any after-window value of it is seen.
- *Breaks on the placebo.* The placebo window has **1** submitting session, so a conditional placebo can
  never exist. It must read without the shipped rule's placebo leg. That is a change of the check, which
  R3 bars in a build act. Here it would be a newly pre-registered measure, said so and ruled, not a
  repair of the old one.
- *Breaks on the floor.* 54 submitting before-sessions at `handoff_check` 24% give a floor of
  2.8 x sqrt(0.24 x 0.76 / 54) = **16 points**. That is no better than O3's.
- *Breaks on forking paths.* It is a new measure proposed after the first read was published. The 1239
  values are unconditional, so the conditional values have not been seen. But the choice was prompted by
  data (the shape counts), and that must be said.
- *Breaks on "submit" as the exposure.* A session may submit and skip `handoff_check` because the close's
  own pre-check runs it (FIX_DRILL's 2026-11-06/11-10 additions: `handoff_check.py --no-tests`, then
  `close_queue.py submit`). The conditional rate is the skip rate of a step the drill orders. Step 2 must
  check the conditional set against the drill's text.
- *Holds:* it removes the +18-point mechanical shift that defeats O2, O3 and O4.

**O7. Pool the placebo window into the before window** (112 sessions; lowers the floor to 12.7 points on
`handoff_check`). New.
- *Breaks, MEASURED, and dropped.* The placebo window is a different regime:
  - `handoff_check` skip 2% against 36%;
  - 1 of 46 sessions submitted, against 54 of 66;
  - `build_method` 100% against 33%;
  - 3.04 segments against 1.06.

  Pooling would compare the after window with a mixture of two regimes, and the floor it buys is
  fictitious. **No fix makes it honest: dropped.**

### What step 1 found, before any research

1. **A4's simulation was wrong about the stores in two ways, both measured.** The placebo is a regime
   change (+34 points on `handoff_check`), not noise. The share of sessions that close fell from 82% to
   56%, which moves the per-session skip rate by about +18 points with no change in behaviour. A4's "R2
   finds a 15-point harm 64% of the time" and "R3 reassures 72% of the time" do not hold on these stores.
2. **The first read's M2 values carry the same exposure confound.** 1239 does not name it. That bears on
   the wording of R-CL693-1 whatever is chosen.
3. **No option gets below about 16 points on any M2 step**, by either the unconditional or the
   conditional route. The floor is the before window's size, and O7, the only way to widen it, is
   dishonest.
4. **The only causal test (O5) is blocked on an OS act that is Hussain's** and is already before him under
   RP-BUILD-1.
5. Options left for step 2: **O1**, **O3** and **O6** (each with its breaks to research); **O5** (as a
   dependency, not an act of this row); **O2** and **O4** (kept only as comparators). **O7** is dropped.

## Step 2 — research at each break, graded, quoted from full text (2026-11-19)

**How it was read.**
- **Who read it:** three research legs, one per break family, run from this session (research-leg agents,
  WebFetch).
- **How the quotes came back:** every quote passed through the fetch tool's summariser, which caps a quote
  at 125 characters. So each quote is a verbatim fragment, not a whole sentence.
- **Checked by this session:** three of them were re-fetched against the source, Lakens 2017 (Europe PMC
  XML), Schumi and Wittes 2011 (Europe PMC XML) and Bernal et al. 2017 (OUP). All three matched.
- **The FDA guidance** was read page by page, with exact text.

**Sources NOT read and therefore NOT used.** Each one is named because a successor might assume it was read:
- **Lipsitch, Tchetgen Tchetgen and Cohen 2010** (negative controls): PMC gave a captcha, the KI copy
  returned 500, and Europe PMC timed out. Nothing is quoted from it, and the placebo's validity rests on
  the measurement in step 1, not on this paper.
- **Montgomery, Nyhan and Torres 2018:** the abstract and the journal's own summary only. That is not
  enough under the method, so it is not leaned on.
- **Rouder 2014:** behind a login.
- **Lakens, Scheel and Isager 2018:** not loaded.
- **Frangakis and Rubin 2002:** captcha.
- **Johari et al., "Peeking at A/B tests" (KDD 2017):** not fetched.
- **A4's citations of Pocock 1977, O'Brien-Fleming 1979 and Lan-DeMets 1983:** not re-read. Superseded
  here by Ciolino et al. 2023, which was read.

| Grade | Source (URL read) | Break | Verbatim, with location |
|---|---|---|---|
| A (expository note) | Altman and Bland, BMJ 1995;311:485 (full text, third-party copy acsu.buffalo.edu/~wdmccall/os512d/EvidAbs.html) | O1, reading absence | *"all that has been shown is an absence of evidence of a difference."*; *"One consequence of such low statistical power was a wide confidence interval for the treatment difference."* |
| Regulator guidance (non-binding; sells nothing) | US FDA, Non-Inferiority Clinical Trials, Nov 2016 (fda.gov/media/78504/download, 56 pp, exact text) | O3, the margin | §III.A p.5: M is set to *"some clinically relevant portion of M1 ... based on clinical judgment."* §III.C p.10: *"The choice of M2 is a matter of clinical judgment, but M2 can never be greater than M1"*. §IV.G p.31: *"An unplanned determination of non-inferiority following failure to show superiority, when the margin was not determined until results of the trial were known, would not be sufficient for demonstrating non-inferiority of the test drug."* §III.C p.9: the *"constancy assumption"*, that the control's effect now *"is similar to that observed in the past studies"*. **Partly the other way**, §V Q2 p.33: *"A typical value for M2 is often 50% of M1, at least partly because the sample sizes needed to retain a larger amount ... become impractically large."* |
| A | Lakens, "Equivalence Tests: A Practical Primer", SPPS 2017 (europepmc PMC5502906 fullTextXML; checked by this session) | O3, the margin | **Partly the other way**, as a fallback, Introduction: *"researchers set the bounds to the smallest effect size they have sufficient power to detect"*, offered *"To bootstrap the specification of equivalence bounds in psychology"*. Setting Equivalence Bounds: *"By far the best solution would be for researchers to specify their SESOI"*. A result can be *"undetermined (neither statistically different from zero nor statistically equivalent)."* |
| A (peer-reviewed review) | Schumi and Wittes, "Through the looking glass: understanding non-inferiority", Trials 2011;12:106 (europepmc PMC3113981; checked by this session) | O3, the margin | Choice of M2: *"Sometimes, investigators do not carry out such a formal analysis; instead they figure out how much money they can spend."* / *"From there, they determine the largest trial that they can run, and justify the margin after the fact."* / *"The EMA Guidance specifically warns investigators not to increase their non-inferiority margin" "when the scientifically derived margin produces an impractically large sample size."* (the EMA text itself second-hand) |
| A | Ciolino, Kaizer and Bonner, "Guidance on interim analysis methods in clinical trials", J Clin Transl Sci 2023;7:e124 (cambridge.org, open access, read to the Discussion) | O2, O4, repeated looks | Implications: *"Without appropriate methodology, the overall type I error is inflated as we introduce interim analyses."* Discussion: *"Modifications to the analysis plan or protocol that were not planned will be met with larger scrutiny."* |
| B (sells Optimizely's A/B platform: *"LP was employed by Optimizely, Inc., when this work was carried out"*) | Johari, Pekelis and Walsh, "Always Valid Inference", arXiv 1512.04922v3 (HTML, read to §7.3) | O2, repeated looks | §1: *"Even with 10,000 samples (...), Type I error can easily increase fivefold."* Scope: continuous monitoring with a data-chosen stop. Not one added look. |
| A (authors' standing; unpublished draft, a conceptual argument) | Gelman and Loken, "The garden of forking paths", 2013 (stat.columbia.edu PDF, 17 pp via a text extractor) | O4, O6, choices after data | p.1: *"the details of data selection and analysis were not pre-specified and, as a result, were contingent on data."* p.13: *"The idea is to perform two experiments, the first being exploratory but still theory-based, and the second being purely confirmatory with its own preregistered protocol."* |
| A | de Heide and Grünwald, "Why optional stopping can be a problem for Bayesians", Psychon Bull Rev 2021 (ar5iv 1708.08278, read to §6) | **argues the other way** on O2 | §5.1: *"Bayesian updating from prior to posterior is not affected by the employed stopping rule."* Its own caveat, §6: *"these senses become problematic for every test that makes use of default priors."* Scope: Bayesian posteriors with subjective priors. Our reads are frequentist. |
| A (peer-reviewed tutorial) | Bernal, Cummins and Gasparrini, "Interrupted time series regression ...", IJE 2017;46:348 (academic.oup.com; checked by this session) | O2, O3, drift and composition | *"A special category of time-varying confounders are other events that occur around the same time as the intervention."* With routine data, *"it is especially important to understand the potential impact of changes to data collection or recording"*, *"when these coincide with the implementation of the intervention."* A control: *"a control group or control outcome which would not have been affected by the intervention."* |
| Peer-reviewed, new, not replicated (short of A) | Hazlett, McMurry and Shinkre, "Post-Treatment Problems", Political Analysis 2026 (cambridge.org; read to §4.1) | O6, conditioning | §2.1: *"since M is post-treatment, conditioning on it blocks part of the effect of D on Y"*; it also *"can create an association between D and U"*. The remedy is to target those who would reach M under both regimes (Frangakis and Rubin's principal stratum) and report bounds. |
| Unreviewed preprint (no grade fits; sells nothing) | arXiv 2403.13398, "A unified framework for bounding causal effects on the always-survivor ..." (HTML, first 100k characters) | O6, conditioning | Comparing arms *"among only the observed survivors ... will result in selection bias"*; the always-survivor effect *"cannot be point identified without further assumptions"*. |

### What the research says at each break

- **O1 (reading absence).** Altman and Bland, A: the first read showed *"an absence of evidence of a
  difference"* and no more. R-CL693-1's "no detectable change" must carry its interval and its
  detectable size, never "no change". Step 1 adds what A4's O1 did not: the interval itself is confounded
  by exposure. Bernal et al.'s *"other events that occur around the same time"* and *"changes to data
  collection or recording"* name exactly what step 1 measured:
  - the four process rulings inside the after window;
  - `handoff_check`'s two rule changes inside the before window (11-06, the close queue runs it, *"one
    started by hand is not on the record"*, FIX_DRILL.md line 211; 11-11, the `--no-tests` pre-check
    enters the build-method skill, 625a62d3).
- **O3 (the 15-point margin).** The A sources and the regulator agree:
  - a margin is fixed from what matters (FDA *"clinical judgment"*; Lakens *"By far the best solution
    ... specify their SESOI"*);
  - a margin set from what the design can reach is a fallback (Lakens) or a known abuse (Schumi and
    Wittes: *"justify the margin after the fact"*).

  A4's 15 points was *"the smallest harm the design could approach"*, so it is the fallback, without a
  SESOI. It was proposed after the first read was published, and FDA §IV.G says a margin *"not
  determined until results ... were known"* is *"not sufficient"*. FDA's *"constancy assumption"* has a
  direct analogue: the before window's own `handoff_check` rate is not constant (two rule changes inside
  it). **No source supports a design-derived margin as evidence of no harm.** No source was found that
  gives a SESOI for a skip rate in agent sessions.
- **O2 and O4 (a second look).** Ciolino et al., A: unplanned looks inflate the error and *"will be met
  with larger scrutiny"*. Gelman and Loken, A: a later read should be a **separate confirmatory study
  with its own preregistered protocol**, not a re-read of the exploratory one. On our stores, that means
  only after sessions that were never read: the 42 of the first read excluded.
- **Arguing the other way (de Heide and Grünwald, A).** For a Bayesian with a subjective prior, the
  stopping rule does not matter. This does not rescue O2: our rule is frequentist (a bootstrap interval
  and a placebo leg), and the authors' own caveat excludes default priors. It is the strongest argument
  for "read again", and it does not reach our design.
- **O6 (conditioning on submission).** Hazlett et al. and the 2403.13398 preprint agree. Restricting to
  sessions that submitted gives a clean effect **only if the change did not alter who submits**.
  Otherwise the target is those who would submit either way, and only bounds are honest. Step 1 measured
  submission falling from 82% to 56%, and that fall is not shown to be unrelated to the split:
  - the one-cluster-per-session and dispatcher rulings are the likelier causes;
  - but they and the split share the after window (Bernal's co-interventions), so neither can be ruled
    out.

  O6 is therefore not a fix. At best it is a bound with an assumption that cannot be checked. With 26
  points of the sample moving out of the reached stratum, the bound is wide.
- **O5 (the replay).** Bernal's control *"which would not have been affected by the intervention"* is
  what O5 supplies by design: the same build, both setups, one moment. No source weakens it. Its only
  break is availability (step 1).

### Patterns from other fields at the breaks

- **Clinical non-inferiority (FDA; Schumi and Wittes).** When no external effect estimate exists to anchor
  M1, regulators do not accept an NI claim at all. A before/after process measurement has no M1. So on
  this design "not worse" can be argued, but it cannot be shown.
- **Software release engineering (canaries).** A guardrail metric is judged against a fixed pre-change
  baseline on a CONCURRENT control (canary against baseline fleet). The A/B pattern exists because
  before/after on a moving system cannot attribute. This is O5's pattern, at estate scale.
- **Epidemiology (controlled ITS; Bernal).** A control outcome unaffected by the intervention separates
  co-interventions. On this estate, every M2 step is named in the drill that both CLAUDE.md versions
  point to, so no M2 step is known to be unaffected by the split. No control outcome is available on
  these stores.

## Step 3 — refine (2026-11-19). The options as refined; the recommendation follows the break-test of the new ones

Steps 1 and 2 leave three honest shapes. Two of them carry elements no earlier option had, so by the
method they go back to step 1 and are broken on the stores in their own commit before any recommendation
is stated.

**R-A. Close now, honest (O1 refined).** CL-693 closes. R-CL693-1 is corrected by a dated note. The
correction says:
- *Tokens:* ANSWERED. First-call prompt -38%, per-call cache-read -34% (uncensored, 1239 D1). The split
  did what it was ruled for, which was cost.
- *Behaviour:* UNANSWERED BY THIS DESIGN. It is not "no change", and it is not "no detectable change"
  without its caveats. Each M2 value of the first read is recorded with three things:
  - its interval and its smallest detectable change (19 to 27 points at the first read);
  - the exposure confound: the share submitting a close fell from 82% to 56%, which moves
    `never handoff_check` by about +18 points with no change in behaviour (step 1);
  - the before window's own non-constancy: `handoff_check`'s rule moved on 11-06 and 11-11.
- *M1:* unread. Its placebo has 1 session, so the shipped rule can never score it.
- *The placebo:* reads a regime change, not noise. Measured: +34 on `handoff_check`, -67 on `build_method`.
- *Cause:* only a concurrent control can test it (O5). That is RP-BUILD-1's replay, already before Hussain
  as its sandbox gap. This row asks for nothing new there.
- *Reopen triggers kept from R-CL693-1:* a fault whose route names a rule now carried only in
  `CLAUDE_DETAIL.md` or `POINTERS.md`, or the section 6 replay commissioned.

**R-B. One fresh confirmatory read** (O3 and O6 refined by Gelman and Loken's *"second ... purely
confirmatory with its own preregistered protocol"*). Pre-registered now:
- *Sample:* only after sessions never read. The 42 of the first read are excluded.
- *Measure:* each M2 step's skip rate among sessions that submitted a close (O6). Reported with an
  assumption-free bound for those who would have submitted either way, in Hazlett et al.'s form.
- *Judged:* against a margin. **No margin with a basis other than the design exists** (step 2). So R-B
  needs Hussain to state the smallest harm that matters (FDA's *"clinical judgment"*, Lakens's SESOI), as a
  ruling, before the read.
- *When:* read once, at 2026-11-27.

**R-C. Hold CL-693 open until the replay (O5) can run.** The row closes on RP-BUILD-1's replay, and no
observational read is made in the meantime.

**Dropped at refine:**
- **O2, the naive re-read:** broken on the placebo, exposure, multiplicity and drift. It is not repairable
  without becoming R-B.
- **O4, A4's combination:** carries O2's and O3's breaks together, and it was chosen after the run.
- **O7:** dropped at step 1.

O2 and O4 stay in the simulation as comparators, so A4's reading can be scored on worlds that hold the
measured placebo and exposure.

### Step 1 again, for the elements R-B and R-C add (measured on the stores, 2026-11-19)

*(The line "See the next section (its own commit)" that stood here in the step-3 commit 1700d14c is replaced
by the section it pointed to, in its own commit as it said.)*

`research/data/R-CL743/step3_breaktest.py` writes `step3_out.json`. These are shape counts for the after
window. No M2 value is computed for any after session.

**R-B (one fresh confirmatory read, conditional on submission).**
- *Breaks on power, MEASURED.* Never-read after sessions number **105** now; they begin at
  2026-11-16T15:34Z. **51** of them submitted a close. Projected to 11-27: 388 unread and about 216
  submitting (derived from data at the measured 56% share).
  - Against the before window's 54 submitters at a 24% `handoff_check` skip rate, the smallest detectable
    change is **23 points now** and **18 points at 11-27**. The floor is **16**.
  - The one-sided 95% half-width at 11-27 is **10.7 points**.
  - So R-B could show "not worse by more than delta" only for a delta well above 11 points, and only when
    the observed change is near zero.
- *Breaks on the bound, MEASURED.* With submission falling from 82% to 56%, a trimming bound (Lee-type,
  **monotonicity assumed**) on the before skip rate in the stratum that would submit under both regimes
  is **[0%, 35%]**. That is 35 points wide before any after-window value is read. **The honest form of
  R-B, the bound, cannot exclude a harm of any size that matters.** The point form rests on the
  assumption step 2 says cannot be made.
- *Breaks on the margin.* It needs a SESOI that no source or record supplies (step 2). That would be a
  new number, ruled by Hussain, for a read the bound already shows cannot use it.
- *Holds:* it is not a re-read, so the multiplicity break of O2 does not apply.
- **No fix makes it honest.** Widening the before window is O7, which is dropped. Dropping the
  conditioning brings back the +18-point exposure shift.

**R-C (hold CL-693 open until the replay).**
- *Breaks on time, MEASURED from the ledger.* RP-BUILD-1's sandbox gate still reads FAILS (R-CL616 section
  6). No ruling of its options (a)/(b)/(c) is on the ledger (searched 2026-11-19 for "RP-BUILD-1"). Other
  work already waits on the same act: RP-REL-1's pilot (*"waits on the sealed sandbox RP-BUILD-1 needs"*,
  the dated note of 2026-11-17 under CL-616), and the builder role's entry. No date exists.
- *Breaks on duplication.* The replay is RP-BUILD-1's to run and R-F171 section 6's to design. Holding
  CL-693 open duplicates a dependency the register already records. It adds a row that can never be done
  by its own owner.
- *Breaks on what an open row says.* An open CL-693 reads as "behaviour unmeasured, pending". R-A's
  corrected record says the same thing with its reasons, at no cost.
- *Holds:* it is the only option that waits for a causal answer.

### The recommendation, from steps 1 and 2, stated BEFORE the pre-registration (2026-11-19)

**Recommended: R-A. Close CL-693 now, with R-CL693-1 corrected by a dated note.**

Three reasons:

1. **Every reading option fails on the stores, each for a measured reason.**
   - O2 and O4 cannot see a harm under 34 points on `handoff_check`, because the placebo is a regime
     change.
   - O3 and O4 cannot show "not worse by 15", because the +18-point exposure shift exceeds the margin
     with no change in behaviour.
   - R-B's honest form is a bound 35 points wide.
   - All of them need a margin that no source or record supplies (FDA §IV.G; Schumi and Wittes).

   So a read made on 11-27 would cost a session, add a look, and still have to say "unanswered". R-A
   says that now, with its reasons.
2. **What R-A corrects is the real defect CL-743 found, and it is larger than A4 found.** R-CL693-1's
   "no detectable change" was not only underpowered. Its M2 values are exposure-confounded and its
   placebo measures a regime. Altman and Bland: absence of evidence, recorded as such. Step 1 shows the
   record must also name the confounds, or a later reader will take the -13-point `handoff_check`
   figure as a finding.
3. **The causal question has one honest route, and it already exists.** The replay (O5) under RP-BUILD-1
   is Bernal et al.'s concurrent control. Routing to it by reference (R-A) gets everything R-C gets,
   without a row that its own owner can never close.

**What would change this recommendation.** It is stated here and pre-registered in step 4. If the
simulation shows a reading policy that, on worlds holding the MEASURED placebo and exposure, meets all
of:
- false harm at most 10% when nothing changed;
- wrong reassurance at most 10% when a 15-point harm is real;
- useful reassurance at least 50% when nothing changed;

then that read is recommended instead, and this paragraph is what it overturns. A4's 15 points is used
only as the simulation's yardstick of a material harm. It is not proposed as a margin.

**Against R-A, carried and not hidden:**
- whether the split changed how sessions follow the drill stays unknown until the replay;
- M1 (closes passing first time) is never read on this design;
- Gelman and Loken would allow one fresh confirmatory read, and R-A forgoes it because step 1 measured
  that it could not be honest here, not on principle.

## Step 4 — the simulation, PRE-REGISTERED (this section is committed before its script is written or run)

**Script (not yet written):** `scripts/mc_cl743_final_read.py`. **Record:**
`artifacts/mc_cl743_final_read/run_2026-11-19.json`, which carries this pre-registration's commit hash
in its `prereg` field, as the send-back of A4's run asked.

**What it asks.** Does any reading policy give honest verdicts on worlds that hold what step 1
MEASURED? If one does, the step-3 recommendation is overturned for that measure.

### Worlds (every figure derived from data in step 1 unless marked)

- **Before window:** 66 sessions. Each submits a close with probability **0.818**. Per measure, it skips
  the step with a probability that depends on submission:

  | measure | P(skip \| submitted) | P(skip \| not submitted) |
  |---|---|---|
  | `handoff_check` | 0.241 | 0.917 |
  | `log_fault` | 0.296 | 0.333 |
  | `record_ruling` | 0.852 | 0.750 |
  | `build_method` | 0.333 | 0.333 |

  `build_method` was not split by submission. Its no-dependence is **chosen a priori**, and stated.
- **Placebo early window:** 46 sessions, each measure drawn at its measured placebo rate: 0.022, 0.174,
  0.739 and 1.000.
- **After window:** sessions drawn with the same conditional skip rates plus a behavioural change
  **Delta**. Delta is added to both conditional rates and clipped to [0, 1].
- **The submission share in the after window:**
  - **W-M (measured):** 0.558.
  - **W-A4 (A4's world, the reproduction check):** 0.818, so there is no exposure shift. W-A4 also draws
    the placebo window at the before window's own unconditional rate, as A4's worlds did.
- **Sizes:** first read n = 42, final read n = 430 (step 1's projection). Never-read n = 388.
- **Delta:** in {0, +0.15, +0.25}. Positive is worse (more skipping). 0.15 is A4's figure, used only as
  the yardstick of a material harm. It is not a margin proposed for use.
- **Run size:** 400 worlds per cell. Seeds **743** (fixed) and **20261119** (fresh).
- **Intervals:** the shipped reader uses a percentile bootstrap with 2,000 resamples. **Departure,
  stated:** 500 resamples, for run time.

### Policies, each per measure

- **P-O2** (the naive second read). The shipped rule (`measure_cutover.compare`: the bootstrap 95%
  interval excludes zero AND |diff| > |placebo|) is applied at n = 42 and at n = 430.
  - *harm:* MOVED in the worse direction at either look;
  - *reassurance:* never. Its "no detectable change" is scored as reassurance, as R-CL693-1's wording
    would be read.
- **P-O3** (non-inferiority at 15, unconditional, n = 430).
  - *not worse:* the one-sided 95% upper bound of after minus before is below 0.15;
  - *harm:* the 99% interval excludes zero on the worse side.
- **P-O4** (A4's recommendation): harm by P-O2's arm, reassurance by P-O3's arm.
- **P-RB** (the conditional, never-read read). Submitting sessions only: before's submitters against the
  never-read after submitters.
  - *not worse:* the one-sided 95% upper bound is below 0.15;
  - *harm:* the 95% interval excludes zero on the worse side.
  - There is no placebo leg, because a conditional placebo cannot exist (step 1).
- **P-RA** (close now): no read. Its verdict is always "unanswered".

### Scored per policy, measure and world

- **(a) false harm** at Delta = 0;
- **(b) harm found** at Delta = 0.15 and at 0.25;
- **(c) wrong reassurance** at Delta = 0.15 (the policy says "not worse" or "no change");
- **(d) useful reassurance** at Delta = 0.

### The decision rule, fixed now

1. **The overturn test (stated in step 3).** For any measure where a policy meets all three of
   (a) <= 0.10, (c) <= 0.10 and (d) >= 0.50 **in W-M on both seeds**, R-A is overturned for that measure:
   that read is recommended for it. Its margin still goes to Hussain as a ruling, because it is a new
   number with no basis beyond the design (step 2).

   Where no policy meets the test for a measure, R-A stands for it.
2. **The reproduction check.** In W-A4 on `handoff_check`, P-O3 must reproduce A4's figures within
   +/- 0.10: useful reassurance about 0.72, wrong reassurance about 0.03 (A4's section 5, seed 743).
   - If it does not, the machinery differs from A4's, and the record reads RED (not a finding).
3. **Wording.** Every figure is reported, the overturning ones and the failing ones alike.

### R24 (the gate's plants)

- **GREEN** means the run completed, the reproduction check (rule 2) held, and each measure's verdict
  under rule 1 is recorded. GREEN does not mean "R-A wins".
- **Plant `--plant-a4-world`:** runs W-M's scoring on W-A4's draws. P-O3 on `handoff_check` must then
  MEET the overturn test, which shows the gate can see an honest read when one exists. If it does not,
  the run is RED.
- **Plant `--plant-no-reproduction`:** the before window is drawn at the wrong rate (0.5), so rule 2
  must fail and the run reads RED.

*Dated clarification, 2026-11-19, committed before the script is written (no data read):* the R24
paragraph above contradicts its commit message (b1dec7ef, *"plants ... must read RED"*) on
`--plant-a4-world`. The meaning is now fixed in the R24 convention:
- **The gate's verdict is RED whenever any measure meets the overturn test**, and that is so in both
  runs, the plant and the healthy one. RED means "a read is honest here".
- **Under `--plant-a4-world`, RED is expected.** It shows the gate can see an honest read.
- **A plant run that reads GREEN is a failed plant.**
- **On the healthy run (W-M), the gate's verdict IS the finding, whichever way it goes:**
  - GREEN means no read is honest, and R-A stands;
  - RED means rule 1 overturns R-A for the measures named.
- **`--plant-no-reproduction` reads RED** through rule 2.

## Step 4 result, run 1 (appended 2026-11-19 after the run; the sections above are unchanged)

**Runs** (`scripts/mc_cl743_final_read.py`; record `artifacts/mc_cl743_final_read/run_2026-11-19.json`,
whose `prereg` field cites b1dec7ef and cead95e3):
- **Healthy, seeds 743 and 20261119:** **RED** by rule 1. The reproduction check (rule 2) holds:
  - seed 743: useful 0.775, wrong 0.075;
  - seed 20261119: useful 0.810, wrong 0.095;
  - against A4's 0.72 and 0.03, each within 0.10.
- **`--plant-a4-world`:** RED, as required. It adds `handoff_check` P-O3 and P-O4 and `record_ruling`
  P-O2 to the overturns, which shows the gate sees an honest read when the exposure shift and the
  placebo regime are absent.
- **`--plant-no-reproduction`:** RED, as required (rule 2 fails: useful 0.995, wrong 0.710).

**W-M, the measured world (seed 743, fresh seed in brackets).** a = false harm, c15 = wrong reassurance at
a 15-point harm, d0 = useful reassurance with no change.

| measure | policy | a | c15 | d0 | meets rule 1 |
|---|---|---|---|---|---|
| handoff_check | P-O2 (naive re-read) | 0.158 (0.122) | **0.547 (0.542)** | 0.843 (0.877) | no |
| handoff_check | P-O3 (NI 15, unconditional) | **0.550 (0.578)** | 0.000 (0.000) | 0.010 (0.018) | no |
| handoff_check | **P-O4 (A4's recommendation)** | 0.158 (0.122) | 0.000 (0.000) | **0.010 (0.018)** | no |
| handoff_check | P-RB (conditional, never-read) | 0.055 (0.028) | 0.037 (0.037) | 0.755 (0.767) | **yes** |
| log_fault | P-O3 / P-O4 / P-RB | <= 0.06 | <= 0.055 | 0.72 to 0.79 | **yes** (all three) |
| record_ruling | P-RB | 0.007 (0.018) | 0.037 (0.050) | 0.860 (0.853) | **yes** |
| record_ruling | P-O3 / P-O4 | 0.000 to 0.013 | **0.17 to 0.19** | 0.93 to 0.96 | no |
| build_method | P-O3 / P-O4 / P-RB | <= 0.035 | <= 0.055 | 0.71 to 0.83 | **yes** (all three) |
| build_method | P-O2 | 0.000 | **1.000** | 1.000 | no (the -67 placebo hides everything) |

**Read against the rule committed in step 4:**
- **Rule 1 overturns R-A, in the modelled worlds, for all four measures.** There is at least one honest
  policy per measure: P-RB for every measure, and P-O3 and P-O4 also for `log_fault` and `build_method`.
  **By the rule I committed, the step-3 recommendation (R-A, close with no read) is overturned.** That
  is recorded here as the pre-registered finding, and it is not softened.
- **A4's recommendation (P-O4) fails on `handoff_check` exactly as step 1 predicted.** It reassures 1
  to 2% of the time when nothing changed, because the exposure shift defeats the margin. Its P-O3 arm
  alone calls false harm 55 to 58% of the time. The naive re-read reassures wrongly 54% of the time at a
  15-point harm.

**Scenarios the simulation MISSES, which the research covered (drill step 13, second half).** Stated
before anything is done about them:
1. **Post-treatment selection (Hazlett et al.; step 1's bound of [0%, 35%]).** In these worlds
   submission is independent of skipping, so P-RB's conditioning is harmless by construction. **The
   break that step 1 measured for P-RB is exactly the one these worlds assume away.** P-RB's 0.75 is
   therefore a figure for a world that step 1 says cannot be assumed.
2. **The before window's non-constancy (FDA's constancy assumption; step 2).** The worlds draw the before
   window from one regime. On the record, `build_method` moved from 21 of 23 sessions skipping to 1 of
   43 inside the before window, when the skill landed (1239 D2). `handoff_check`'s route moved on 11-06
   and 11-11. A before rate that mixes two regimes makes "not worse" against it meaningless for
   `build_method`. It is unmeasured for the others.
3. **Co-interventions (Bernal et al.):** attribution is not in any world. Even a clean read says the
   after window differs, not that the split caused it.

**Agreement (run 1):**
- **Where the legs agree:** the stores (step 1), the sources (step 2) and the simulation agree that A4's
  combined read and the naive re-read are not honest on these stores, and that an unconditional
  non-inferiority read fails on `handoff_check`.
- **Where they disagree:** the simulation finds honest conditional reads (P-RB) on all four measures, and
  honest unconditional reads on `log_fault` and `build_method`. Step 1's bound and step 2's sources say
  conditioning is honest only if the change did not alter who submits, which these worlds assume. And
  the `build_method` before rate is not constant. The disagreement is a scenario the worlds lack, not a
  result the worlds refute. The next section registers it before running it.

## Step 1 again: the before window's constancy, measured (2026-11-19, after run 1; before-window data only)

Run 1 named non-constancy as a scenario it lacked, so it is measured here before run 2 is registered.
`research/data/R-CL743/step4b_constancy.py` writes `step4b_out.json`. It reads before-window sessions
only, split at the build-method skill's landing, 625a62d3 at 2026-11-11T11:19:21Z.

| before window | sessions (submitted) | `handoff_check` skip, submitters | `build_method` skip, all | `log_fault` skip, submitters | `record_ruling` skip, submitters |
|---|---|---|---|---|---|
| early (11-06 to 11-11 11:19Z) | 23 (17) | **12 / 17 = 71%** (Wilson 95%: 47% to 87%) | **21 / 23** | 4 / 17 = 24% | 14 / 17 = 82% |
| late (11-11 11:19Z to 11-12) | 43 (37) | **1 / 37 = 2.7%** (Wilson 95%: 0.5% to 13.8%) | **1 / 43** | 12 / 37 = 32% | 32 / 37 = 86% |

**What it breaks.** The pooled before rates that every option compares against are mixtures of two
regimes for `handoff_check` (71% then 3%) and `build_method` (91% then 2%).
- **Every option judged against the pooled before window is broken for these two measures.** That covers
  the first read itself, O2, O3, O4 and R-B, and it is FDA's constancy assumption failing, measured. On
  the first read: its `handoff_check` -13 points and its `build_method` 33% to 5% are both mostly the
  skill's landing on 11-11, not the split (1239 D2 said this for `build_method`; it holds for
  `handoff_check` too).
- **R-A's correction must say this as well.**
- **For `log_fault` and `record_ruling` the window is roughly constant** (24% to 32%, 82% to 86% among
  submitters), and run 1's worlds stand for them.

## Step 3 again: R-D, refined from the constancy break (2026-11-19)

**R-D. One fresh confirmatory read against the LATE before window, for the two non-constant measures.**
- *Baseline:* the before window's post-skill half (11-11T11:19Z to 11-12, 43 sessions, 37 submitting).
  It is the regime the split landed into.
- *Sample:* never-read after sessions only.
- *`handoff_check`:* the skip rate among submitters, conditional, with the trimming bound reported beside
  it. At a 2.7% base rate the bound is narrow, which R-B's was not.
- *`build_method`:* unconditional. Its late rate barely depends on submission (0 of 37 submitters and 1
  of 6 non-submitters skip).
- *Interval:* exact or Wilson, because 1 event in 37 makes the percentile bootstrap degenerate.
- *Margin:* still Hussain's to state (step 2). It goes to him as a ruling only if R-D survives step 1.
- *Read:* once, at 2026-11-27.

`log_fault` and `record_ruling` are untouched by R-D: their before window is constant, and run 1 already
scored them.

## Step 1 for R-D, measured on the stores (2026-11-19)

The figures below are derived from data: `step4b_out.json` and `step3_out.json`, using the reader's own
`MDE_Z = 2.80`.
- **Holds on the regime.** The two acts aimed at these steps both landed before the split:
  - the skill and its `--no-tests` pre-check text, 625a62d3, 11-11T11:19Z;
  - the session-start hook's "BUILD METHOD" line, d89358cd, 11-11T13:04Z (`git log -S`).

  So the late before window and the after window share that regime, except for the late window's first
  1.75 hours. No act aimed at either step was found inside the after window. Searched: the hook text,
  the skill and FIX_DRILL.md (step 1's drift table).
- **Holds on the bound, under an assumption.** For `handoff_check` among submitters the late share
  submitting is 37/43 = 86%, against 56% after. The trim is 35%. The trimming bound on the before rate in
  the always-submit stratum is **[0%, 4.2%]**. That is narrow because the base rate is low, and it
  assumes monotonicity (the split made no session submit that otherwise would not).
- **Holds on power, if the base rate is what it looks like.** At p = 2.7% against 216 never-read
  submitters by 11-27, the smallest detectable change is **8.1 points** (9.8 at today's 51).
- **Breaks on small N per cell, MEASURED.** The base rate rests on **1 event in 37**. Its Wilson 95%
  interval is 0.5% to 13.8%. At the interval's top the detectable change is 17.3 points. A percentile
  bootstrap on one event degenerates, so R-D needs an exact or Wilson-based comparison, and its power is
  only as good as one session's worth of evidence.
  - `build_method`'s late baseline is 1 in 43 (Wilson 0.4% to 12.1%). Same break.
- **Breaks on the window's length and novelty.** The baseline covers 1.5 days, starting at the moment the
  skill arrived. A rate measured just after a new instruction may sit lower than it will later (novelty),
  so a later rise could be decay, not the split. There are too few events in the window (1) to measure a
  trend inside it: **unmeasurable on these stores, stated.**
- **Breaks on forking paths, partly.** The baseline was chosen after the first read was published
  (1239), and that read shows the after window's unconditional `handoff_check` value. R-D's sample
  excludes those 42 sessions, and no conditional after value has been seen. But the choice was made in
  knowledge of the published read, and that is said.
- **Breaks on attribution (as every option does).** Co-interventions inside the after window (step 1)
  mean a clean read says "differs", not "caused by the split".
- **Margin.** It still needs Hussain's SESOI (step 2). At a 2.7% base, a 15-point margin would allow a
  six-fold rise in skipping. So the margin question is sharper here than anywhere, and it is his.

## The recommendation, restated before run 2 is registered (2026-11-19)

Run 1 overturned R-A by the pre-registered rule, in worlds that lacked two measured breaks. One of those
(constancy) is now measured and has produced R-D. **The recommendation before run 2, stated now so the
run cannot choose it:**

1. **In every case, correct R-CL693-1 by a dated note** (R-A's correction), adding the constancy finding:
   - the first read's `handoff_check` and `build_method` changes are mostly the skill's landing on 11-11,
     inside the before window;
   - its M2 values carry the exposure shift;
   - its placebo reads a regime.

   This is owed whatever is read later, because the published record is misleading as it stands.
2. **One fresh confirmatory read at 2026-11-27, on never-read sessions only, for each measure that
   passes run 2:**
   - `log_fault` and `record_ruling` by P-RB (conditional on submission, against the constant pooled
     before window);
   - `handoff_check` and `build_method` by R-D (against the late before window, with Wilson-based
     intervals).

   The harm margin for each read goes to Hussain as a ruling. The simulation's 0.15 is a yardstick, not a
   proposal.
3. **For each measure that fails run 2, R-A stands:** the measure is recorded as UNANSWERED BY THIS DESIGN,
   and the cause is routed to RP-BUILD-1's replay.

Run 2 tests exactly the two breaks run 1 lacked, on the policies of point 2:
- post-treatment selection, at the measured 82% to 56% (86% to 56% for the late baseline);
- the late baseline's one-event uncertainty.

## Step 4, run 2 — PRE-REGISTERED (committed before its code is written or run; registered after run 1 was seen, and labelled so)

**Script:** `scripts/mc_cl743_final_read.py`, a `--run2` mode added after this commit. **Record:**
`artifacts/mc_cl743_final_read/run2_2026-11-19.json`, whose `prereg` field cites this commit.

### Worlds

**Before windows:**

| measures | before window | sessions | submitting | P(skip \| submitted) | P(skip \| not) |
|---|---|---|---|---|---|
| `log_fault`, `record_ruling` | pooled before window (constant, measured) | 66 | 0.818 | 0.296 and 0.852 | 0.333 and 0.750 |
| `handoff_check` | late before window | 43 | 0.860 | **drawn per world** from Beta(1 + 1, 1 + 36) | 5/6 = 0.833 |
| `build_method` | late before window | 43 | 0.860 | **drawn per world** from Beta(1 + 0, 1 + 37) | 1/6 = 0.167 |

For `handoff_check` and `build_method`, the true late rate among submitters is drawn per world from that
Beta distribution (a uniform prior, **chosen a priori**). This is the baseline's one-event uncertainty.

**The after window:** 388 never-read sessions.
- Each would submit under the before regime with that window's share (0.818, or 0.860 for the late
  baseline).
- Its latent skip-if-submitting is drawn at the true rate plus Delta.
- Would-be submitters are then turned into non-submitters until the after share is **0.558** (the trim).
  - **Selection s** tilts who is turned. A would-be skipper is turned with weight (1 + s), a would-be
    complier with weight (1 - s), scaled so the expected trimmed share is right (capped at 1).
  - s is in **{-1, -0.5, 0, +0.5, +1}**. +1 turns skippers first, which hides harm. -1 turns compliers
    first, which fakes harm.
  - Turned sessions skip at the non-submitter rate plus Delta.

**Delta** is in {0, +0.15, +0.25}; also reported at +0.10 without gating it. The run is 400 worlds per
cell, on seeds 743 and 20261119.

### Policies (submitters only, never-read sessions)

- **P-RB** for `log_fault` and `record_ruling`: as in run 1 (bootstrap, 500 resamples).
- **P-RD** for `handoff_check` and `build_method`: Newcombe's hybrid score interval for a difference of
  two proportions (Newcombe 1998, method 10, built from Wilson intervals).
  - *harm:* the 95% interval excludes zero on the worse side;
  - *not worse:* the 90% interval's upper end (one-sided 95%) is below 0.15.
  - For `build_method`, P-RD is unconditional, over all sessions.

### Decision rule, fixed now

Thresholds as in rule 1: false harm <= 0.10, wrong reassurance at 0.15 <= 0.10, useful reassurance at 0
>= 0.50, on both seeds.
- **READ (strict):** the thresholds are met at every s in {-1, -0.5, 0, +0.5, +1}. That measure's read is
  recommended.
- **READ (assumption named):** the thresholds are met at every |s| <= 0.5 but not at both ends. The read
  is recommended with the selection assumption stated to Hussain.
- **otherwise R-A** for that measure.

### R24

- **The verdict:** RED where any measure reaches READ (strict or named); GREEN where none does. The
  healthy run's verdict is the finding.
- **Plant `--plant-pooled-baseline`:** `handoff_check` is judged by P-RB against the pooled mixture
  before window (0.241 among submitters), while the after window continues the late regime. It must NOT
  reach READ for `handoff_check` (the constancy break is seen). A plant that reaches READ there failed.
- **Plant `--plant-no-selection`:** s = 0 everywhere. `log_fault` and `record_ruling` must reach READ
  (strict), which reproduces run 1's overturn for them. A plant that does not failed.

## Step 4 result, run 2 (appended 2026-11-19 after the run; the sections above are unchanged)

**Runs** (`scripts/mc_cl743_final_read.py --run2`; record `artifacts/mc_cl743_final_read/run2_2026-11-19.json`,
whose `prereg` field cites bfc8ef0d):
- **Healthy, seeds 743 and 20261119: GREEN. Every measure reads R-A on both seeds.**
- **`--plant-pooled-baseline`:** PLANT HELD (`handoff_check` does not reach READ against the two-regime
  before window).
- **`--plant-no-selection`:** PLANT HELD (all four measures reach READ (strict) at s = 0). This reproduces
  run 1's overturn, so run 2's machinery agrees with run 1's where their worlds coincide.

**Why no measure reaches READ** (seed 743; the fresh seed agrees on every verdict). Columns: a = false
harm at Delta 0, c15 = wrong reassurance at a 15-point harm, d0 = useful reassurance at Delta 0.

| measure (policy) | s = -0.5 (compliers stop submitting) | s = 0 | s = +0.5 (skippers stop submitting) |
|---|---|---|---|
| `log_fault` (P-RB) | **a 0.25**, d0 0.23 | a 0.04, c15 0.05, d0 0.74 | **c15 0.53** |
| `record_ruling` (P-RB) | **a 0.48**, d0 0.31 | a 0.03, c15 0.02, d0 0.85 | a 0.00, c15 0.04, d0 0.95 |
| `handoff_check` (P-RD, late baseline) | a 0.01, c15 0.00, d0 0.97 | a 0.00, c15 0.05, d0 1.00 | **c15 0.99** |
| `build_method` (P-RD, late baseline) | **a 0.10**, c15 0.00, d0 0.90 | a 0.08, c15 0.00, d0 0.91 | **c15 0.14** |

Every conditional read is honest only near s = 0. Which way selection runs decides whether the read
fakes harm or hides it:
- **for `handoff_check`, the measure the question most concerns, a moderate tilt towards skippers leaving
  the submitting stratum hides a 15-point harm 99% of the time;**
- **towards compliers leaving, `record_ruling` and `log_fault` read false harm 25 to 48% of the time.**

Nothing on the stores measures s (step 1's bound, step 2's Hazlett et al.). **By the rule committed at
bfc8ef0d, R-A stands for all four measures.**

**Labelled.** Run 2 was registered after run 1 was seen (bfc8ef0d says so in its title). It adds the two
scenarios run 1 lacked, both named in run 1's result before run 2 was written. It changed no threshold,
yardstick or policy of run 1. It added R-D's policy, which was itself broken on the stores first
(a8454818).

## Agreement (final)

- **Where the legs agree.** The stores, the sources and both runs agree on four things:
  - A4's combined read (P-O4) and the naive re-read are not honest on these stores;
  - the first read's M2 values are confounded:
    - by exposure (82% to 56% submitting);
    - by the before window's two regimes (`handoff_check` 71% to 3% and `build_method` 91% to 2% among
      the relevant sessions, at the skill's landing);
    - by a placebo that reads a regime;
  - no design-derived margin is evidence of no harm (FDA §IV.G; Schumi and Wittes; Lakens's fallback);
  - only a concurrent control attributes cause (Bernal et al.; R-F171 section 6).
- **Where they disagree.** Run 1, in worlds without selection, found honest conditional reads. Run 2,
  with the selection the stores cannot exclude, found none. The disagreement is resolved by the
  scenario, not by preference: run 1's worlds assumed what step 1 measured to be unknowable.
  - **Gelman and Loken would allow one fresh confirmatory read.** The stores say it cannot be honest
    here. That is the residual disagreement, and it is carried to Hussain.
  - **de Heide and Grünwald (arguing the other way)** do not reach a frequentist read.

## Reconciliation (code, record, research)

- **Code (what runs).** `scripts/measure_cutover.py` scores per-session "never ran X". It records
  `smallest_detectable` beside each verdict, and its placebo leg was ruled (addendum 1210). It neither
  conditions on exposure nor checks the before window's constancy. Both were unseen when it was
  pre-registered (834b3f07). It runs as ruled, and it is not changed here (R3: nothing about the check
  changes in the act of reading it).
- **Record (what was ruled).** R-CL693-1 closes CL-693 on "no detectable change", PROVISIONAL (1239). A4's
  R-CL743 recommended one final read (b7d821a6) that was never presented.
- **Research (what is known).** Altman and Bland on absence; FDA, Schumi and Wittes, and Lakens on
  margins; Ciolino et al. and Gelman and Loken on further looks; Bernal et al. on co-interventions and
  recording changes; Hazlett et al. on post-treatment conditioning.
- **Why they disagree, by the method's three causes:**
  - **a stale document:** R-CL693-1's "no detectable change", read as a finding;
  - **an unbuilt intent:** the reader's design could not see exposure or constancy, so the read is
    honest to its pre-registration and still misleading;
  - **an assumption the literature has overturned:** A4's margin from design reach, and A4's worlds
    without the measured placebo or exposure.

  The reconciled picture is R-A: close, with the record corrected to say what the first read can and
  cannot carry, and the causal question routed to the replay.

## The recommendation, final (R-CL743-1, for Hussain)

**R-A. CL-693 closes. R-CL693-1 is corrected by a dated note, and no second read is made.**
- **Tokens:** ANSWERED. Each call carries about a third fewer tokens: first-call prompt -38%, per-call
  cache-read -34%, uncensored.
- **Behaviour:** UNANSWERED BY THIS DESIGN, not "no change". The first read's M2 figures are confounded by
  exposure, by two regimes inside the before window, and by a placebo that reads a regime.
- **M1:** unread. Its placebo can never exist.
- **Cause:** waits on RP-BUILD-1's replay (its sandbox gap is already before Hussain). Nothing new is
  asked for it here.
- **What was tested against R-A:** five reading policies on measured worlds (two runs, two seeds each, four
  plants). None reads honestly once selection that the stores cannot exclude is allowed.
- **No new number is proposed.** The 0.15 was only a yardstick.

**Agreement:** the stores, the sources and both runs agree that no reading of CL-693's behaviour can be
honest on these stores (exposure, a two-regime before window and a regime placebo, measured; selection
unknowable) and that only a concurrent control attributes cause. They disagree only in that Gelman and
Loken would allow a fresh confirmatory read, which run 2 shows cannot be honest here.

## Sent back 2026-11-19 (amos-assistant): the gate PINNED before a fresh run

**The send-back.** The gate `scripts/mc_cl743_final_read.py` was added in run 1's results commit
(96c35bca) and modified in run 2's results commit (c87a2d73). So neither run is proved to come from a
script fixed before it ran.

**Pinned, in this commit alone.**
- **The gate is frozen as it stands at c87a2d73: git blob `f1ba27ab2b89990fe12644c17555e0aa1d9ff19d`.**
- The run-2 rule, policies, worlds and plants are unchanged from their pre-registration (bfc8ef0d).
- Two unused seeds are declared before running: **31415926** and **27182818**.

**What happens to the earlier runs.** Their results (96c35bca, c87a2d73) are **no longer the evidence for
the ask**. The pinned re-run below replaces them; its results come in a separate, later commit.

**What the re-run is.**
- Run 2, healthy, on the registered seeds (743, 20261119) and on the two new ones.
- Run 2's two plants.
- Run 1 on its registered seeds and its two plants, re-run from the same blob so that run 1's recorded
  overturn also rests on the pinned script.
- Before every run, the file executed is checked with `git hash-object` to equal the blob above.

**The reading holds only if** the run-2 verdict on the registered seeds and on the new seeds is GREEN with
every measure R-A, and every plant behaves as pre-registered. Otherwise the ask is re-written from the
pinned results, whatever they say.

## Pinned re-run, results (appended 2026-11-19 after the run, in its own commit; the pin is ae028ae7)

Every invocation checked first that `git hash-object scripts/mc_cl743_final_read.py` equalled the pinned
blob `f1ba27ab2b89990fe12644c17555e0aa1d9ff19d`. The log, with the blob stamped on each run:
`artifacts/mc_cl743_final_read/pinned_runs_2026-11-19.log`.

**Run 2** (record `pinned_run2_2026-11-19.json`, registered seeds 743 and 20261119 and new seeds 31415926
and 27182818): **GREEN. Every measure reads R-A on all four seeds.**
- **The registered seeds reproduce c87a2d73's record cell for cell.** The script is seeded and
  deterministic, so this shows that record came from these bytes.
- **On the new seeds, the decisive cells agree:**
  - `handoff_check` at s = +0.5 hides a 15-point harm 0.973 and 0.975 of the time;
  - `log_fault` at s = -0.5 reads false harm 0.22 and 0.24 of the time.
- **Plants:** `--plant-pooled-baseline` HELD; `--plant-no-selection` HELD (all four READ (strict), which
  reproduces run 1).

**Run 1** (record `pinned_run1_2026-11-19.json`, seeds 743 and 20261119): **RED by rule 1**, the same eight
overturns as 96c35bca. The reproduction check holds (0.775/0.075, 0.810/0.095).
- **Plants:** `--plant-a4-world` RED, `--plant-no-reproduction` RED (rule 2 fails), as required.

**The reading holds.** The recommendation R-CL743-1 (A) stands on the pinned results. They replace
96c35bca and c87a2d73 as the evidence for the ask.

**Agreement:** unchanged from the final Agreement above. The pinned re-run, on two seeds never used
before, agrees with it on every verdict.
