# R-CL918 — EVT-013's change criterion: proposed by its module, "ratified" by a ruling

Row CL-918, cluster F25-GOV-CITED-RULINGS, session A10, worktree wt-A10.
Research only until ruled. Logged by A8 while binding R-COV-12's 0.10 in
`adaptive_apex/health/ruled_figures.py`. This note follows the four steps in
strict order, one commit each. **This commit is STEP 1 only**: every option
broken alone, on our own stores. No recommendation is made here.

All four steps are in this note, each added by its own commit: step 1 cecdf2f4, step 2 ac23d0e0, step 3 a34bef13, the pre-registration 10b00211, the gate script 26207875, then the results.

## Route (R4)

**The claim, with its file and its quote.** Two owners disagree on whether
EVT-013's criterion (support-set change OR total variation >= 0.10) is ratified.

- `adaptive_apex/runtime/regime_events.py`, docstring: "THE CRITERION — PROPOSED
  2026-08-13, AWAITING RATIFICATION". Over the constant: "PROPOSED 2026-08-13,
  awaiting ratification". Provenance: "CHOSEN A PRIORI from the failure mode
  §21 names. Not derived from data; no external source is cited and none is
  claimed."
- `MILESTONE_LEDGER.md` addendum 46 (2026-08-13): "The EVT-013 change criterion
  and its threshold are **PROPOSED**, not ratified", and its section heading
  "THE EVT-013 CRITERION — PROPOSED, NOT RATIFIED".
- `adaptive_apex/governance/ruling_register.py`, R-COV-12 (IN_FORCE, ratified
  2026-08-14 by Hussain, `text_provenance="OPERATOR_VERBATIM"`): "...emitted by
  Apex's own machinery under EVT-013's ratified criterion (support-set change
  OR total variation >= 0.10) - never written by the builder."

**The steps, in order.**

1. Our own cached data: answers nothing about ratification. It is used below
   for what the criterion DOES.
2. The failing thing's own docstring: says PROPOSED. Answers against the ruling.
3. Provenance and scope: chosen a priori; scope is the event's firing rule.
4. Who consumes the value: `adaptive_apex/scenarios/family_regime.py` (the
   RG1-1 and RG2-3 oracles), `family_regime_builders.py` (the RG1-1, RG2-1 and
   RG2-3 builders) and `adaptive_apex/health/ruled_figures.py` (A8's binding).
   **No production decision reads it.** `regime_events.py` says so itself: "No
   consumer is required and none is wired." `scripts/regime_loop.py` records
   labels and does not call `detect`.
5. The store: `data/loop_state/cross_asset_regime_calls.jsonl` holds real
   distributions. No store holds an emitted EVT-013 event.
6. The ledger: 12 lines name EVT-013. Addendum 46 says PROPOSED twice.
   Addendum 69 (2026-08-14, "Ratified by: Hussain") says once, in its own
   prose: "which applies EVT-013's ratified criterion — support-set change
   **OR** total variation ≥ 0.10". No line ratifies the criterion. A
   whitespace-normalised search for "criterion is ratified", "ratify the
   criterion" and "ratifies the criterion" returns nothing.
7. External research: step 2 of this note, not yet done.

**The step that answered:** none. Steps 2 and 6 disagree with the register.
By R4 clause (a) the contradiction is the finding.

## What exists (drill step 3)

`tools/capability_inventory.py --check "total variation"` names one module,
`runtime/regime_events.py`. No second detector, and no measurement of the
threshold on record before this note.

## Differential

Two candidate gaps, and what separates them.

- **G1, a stale document.** Hussain adopted the criterion on 2026-08-14 when he
  ratified addendum 69, whose prose states it with its figure, and the module
  docstring and addendum 46 were never corrected.
- **G2, a word nobody ruled.** The session that wrote addendum 69 called the
  criterion "ratified" in passing. The ruling that day was about two builders.
  The backfill then copied the word into R-COV-12.

**Evidence that separates them, measured on this tree.**

- The estate's own form for ratifying a proposal, the same week: addendum 45's
  "ratification note, appended 2026-08-13" says "All three proposals in
  addendum 45 are RATIFIED by Hussain", names each one, and strikes the
  PROPOSED text. Addendum 46 carries no such note for the criterion.
- R-COV-12 is stored as `OPERATOR_VERBATIM`. Addendum 69 defines that label:
  "the ledger preserves the operator's words in quotation marks, and those
  words are stored." R-COV-12's distinctive phrases are not in the ledger at
  all: "drives a real distribution change", "never written by the builder" and
  "own machinery" each return 0 hits, whitespace-normalised. The only quoted
  operator words on this ruling in addendum 69 are: "drop the Apex-produced
  event → the oracle fails."
- So the word "ratified" has no quotable original, and the label that says it
  has one is wrong for this entry.

The evidence favours G2. It does not exclude G1: Hussain did ratify addendum
69 as a whole, and that addendum states the criterion and its figure.

## Gap (R3)

What is missing: a recorded act that settles the criterion's status, either
way. What the system does today in its absence: the module and addendum 46 say
PROPOSED; a ruling in force and `ruled_figures.py` treat 0.10 as a ruled
figure; three scenario builders and two oracles score against it. A reader of
the register is told a ratification happened that the ledger does not hold.

## Classification

A ruling question (the row's needs_ruling cell is YES). Ratifying a figure, or
correcting a ruling's text, is Hussain's. Nothing is built here.

## STEP 1 — every option broken alone, on our stores

**The measurement.** `research/measure_cl918_tv.py` (read-only, no random
draw), output `artifacts/measure_cl918_tv.json`, run 2026-11-20 on the live
store `data/loop_state/cross_asset_regime_calls.jsonl` (6,728 rows, 6,653 with
a distribution). It applies `regime_events.total_variation` and both limbs to
every pair of successive daily calls, one call per bar, within one estimator
version. The current version is CROSS-2 on PANEL-I2: 1,334 calls, 2021-07-22
to 2026-11-18, 1,333 pairs. All figures below are derived from data, that
store, that version, unless a version is named.

| Fact | CROSS-2, PANEL-I2 |
|---|---|
| Pairs | 1,333 |
| Day-to-day total variation, median | 0.037 |
| 75th, 90th, 99th percentile | 0.109, 0.247, 0.604 |
| Criterion fires | 370 (27.8% of days) |
| ...by the total-variation limb | 370 |
| ...by the support-set limb | 0 |
| Label changes | 137 |
| Label changes that did NOT fire (below 0.10) | 24, smallest 0.0087 |
| Fires with NO label change | 257 |

Fires of the total-variation limb at other thresholds (same 1,333 pairs):
0.01: 999 · 0.02: 840 · 0.05: 578 · **0.10: 370** · 0.15: 248 · 0.20: 174 ·
0.30: 93 · 0.50: 31.

The three other versions in the store agree in shape: 383 of 1,302 (CROSS-2,
PANEL-I1), 301 of 1,301 (unversioned, PANEL-I1), 933 of 1,695 (the first
sweep). The support limb fires 0 times in all four: every call has exactly
three states.

### Option A — ratify 0.10 as it stands, with its evidence

- **Break A1: the evidence it would be ratified with is partly untested and
  partly contradicted.** The module's reason is "0.10 is set high enough that
  estimator jitter and float noise cannot reach it". No measurement of jitter
  exists. On the store, a day-to-day move reaches 0.10 on 27.8% of days, and
  the 75th percentile is 0.109. Whether those moves are jitter or real
  movement, this store cannot say: the versioned data has no bar called twice,
  and the 1,018 same-bar recalls in the first sweep all have total variation
  0.0, which shows the estimator is deterministic and nothing about its noise.
- **Break A2: the event is not rare.** An event named "regime state changed"
  that fires on more than one day in four is a different thing from what a
  consumer would expect to act on. No consumer exists yet, so nothing has
  tested this.
- **Break A3: half of the criterion has never fired on real data.** The
  support-set limb fired 0 times in 5,631 pairs across four versions. It would
  be ratified on construction alone.
- **What holds.** The floor does the job §21 asks: 24 label changes below 0.10
  did not fire, the smallest at 0.0087. And 257 fires carried no label change,
  the converse case §21 names. Both claims of the docstring that can be
  checked on the store are true on it.

### Option B — re-derive the threshold

- **Break B1: the data names no threshold.** The fire count falls smoothly
  from 578 at 0.05 to 174 at 0.20. There is no gap or plateau that picks a
  value. A re-derivation needs an objective, and the objective needs a
  consumer. There is none.
- **Break B2: it moves scored scenarios.** RG1-1 scores "29 transitions fire"
  under 0.10 (addendum 69), and RG2-1 and RG2-3 read the same constant. A new
  value changes what those builders emit. R3: nothing about a check may change
  in the same act as a build.
- **Break B3: hindsight.** Any value fitted on this store is fitted on the
  whole history the scenarios replay. It would need a held-out span, and the
  store has one current estimator version with 1,333 days.
- **What holds.** B is the only option that would replace "chosen a priori"
  with "derived from data".

### Option C — strike R-COV-12's word "ratified" by dated note

- **Break C1: the entry is labelled the operator's own words.** Striking a
  word in an `OPERATOR_VERBATIM` text reads as editing Hussain. Measured
  above, the label is itself unsupported for this entry, so the correction
  has two parts, the word and the label, not one.
- **Break C2: it leaves the criterion with no status.** Three builders and two
  oracles go on scoring against a figure that is then, on every record,
  PROPOSED. `ruled_figures.py` binds 0.10 to R-COV-12 with the quote "total
  variation >= 0.10"; the figure stays in the ruling's text, so the binding's
  quote still matches, but what it asserts (a figure a ruling STATES) becomes
  a figure a ruling mentions.
- **Break C3: it may undo something Hussain meant.** G1 is not excluded. If he
  did mean to adopt the criterion on 2026-08-14, C records the opposite.
- **What holds.** C is the only option that changes no number and no scenario,
  and it makes the register agree with the module and with addendum 46.

## Limits of step 1

- One store, one estimator family (the cross-asset model). The per-asset
  loop's store holds labels only, so the criterion cannot be measured there.
- Successive DAILY calls. The criterion says nothing about the interval
  between calls, and a different cadence gives different counts.
- No emitted EVT-013 event exists in any store; every figure here is the
  criterion applied after the fact by the measurement script.

## STEP 2 — research at each break

Added 2026-11-20, its own commit. Two legs: more measurement on our store at
break A1 and A2, and outside sources. No recommendation yet.

### 2.1 Our store, at breaks A1 and A2

`research/measure_cl918_noise.py` (read-only, no random draw), output
`artifacts/measure_cl918_noise.json`, same store, run 2026-11-20. Derived
from data.

**The same bar, called by two versions.** The market did not move between the
two calls, so the distance is what the estimator's own definition contributes.
This is a proxy for estimator noise, not a measurement of it: a version change
is deliberate.

| Pair of versions, same bar | Bars | Median | 90th pct | 99th pct | At or over 0.10 | Label differs |
|---|---|---|---|---|---|---|
| CROSS-2: PANEL-I1 against PANEL-I2 (inputs changed only) | 1,303 | 0.0012 | 0.053 | 0.390 | 95 (7.3%) | 18 |
| PANEL-I1: unversioned against CROSS-2 (estimator changed) | 1,302 | 0.122 | 0.311 | 0.462 | 833 (64%) | 177 |

So a change of panel definition alone, under one estimator, moves one bar's
distribution past 0.10 on 95 bars. The docstring's "estimator jitter ...
cannot reach it" does not hold for that kind of movement.

**Fires that are undone.** On CROSS-2 / PANEL-I2, 84 of the 370 fires (22.7%)
are followed by a bar that is back within 0.10 of the bar before the fire. The
370 fires form 185 runs of consecutive firing days; 89 runs are a single day.

### 2.2 Outside sources, graded

Read in full text by this session from the saved PDFs (text extracted with
pdftotext) unless marked. A research leg found the sources; it could not
open PDFs, so what it reported from web pages is marked "via the leg" and
its quotes are short extracts.

| Grade | # | Source | Read | Why that grade |
| --- | --- | --- | --- | --- |
| B | 1 | Bulla, Mergner, Bulla, Sesboüé, Chesneau, "Markov-switching Asset Allocation: Do Profitable Strategies Exist?", MPRA Paper 21154 (2010; later Journal of Asset Management 12, 2011) | full text, this session | Peer-reviewed in its journal form, not replicated that I found. The authors sell nothing I could identify. Five indices, one filter setting |
| B | 2 | Ang and Timmermann, "Regime Changes and Financial Markets", NBER Working Paper 17182 (2011; later Annual Review of Financial Economics 2012) | sections 3 to 4 in full text, this session | A survey by two academics. Its illustration is a simulated path, not a measurement |
| B | 3 | Kuhn, Mandjes, Taimre, "Practical Aspects of False Alarm Control for Change Point Detection: Beyond Average Run Length", Methodology and Computing in Applied Probability 21 (2019) | abstract and introduction in full text, this session | Peer-reviewed theory. Not an empirical result, so "replicated" does not apply |
| B | 4 | Polunchenko and Tartakovsky, "State-of-the-Art in Sequential Change-Point Detection" (arXiv 1109.2938) | via the leg, web page, first 100k characters | Peer-reviewed review of theorems |
| B | 5 | NIST/SEMATECH e-Handbook of Statistical Methods, section 6.3.2 | via the leg, web page | Government handbook, standard normal-theory figures |
| B | 6 | Shu, Yu, Mulvey, "Regime-Aware Asset Allocation: a Statistical Jump Model Approach" (arXiv 2402.05272) | via the leg, web page | Preprint, one split. The authors propose the competing method (the jump model); that is their interest |
| B | 7 | Hamilton, the Econbrowser Recession Indicator Index, his own description | via the leg, web page | Practitioner rule, self-published, a public real-time record. He sells nothing |
| B | 8 | Poenaru-Olaru, Cruz, van Deursen, Rellermeyer, "Are Concept Drift Detectors Reliable Alarming Systems?" (arXiv 2211.13098) | via the leg, web page | Empirical comparison, not replicated |
| C | 9 | Wheeler, "Why Three-Sigma Limits?" (Quality Digest, 1996) | via the leg, web page | Argument without measurement. He sells SPC books and training |

No source is graded A. NOT USED, because not read in full text: Basseville and
Nikiforov (1993), Lorden (1971), Page (1954), Hamilton (1989), Nystrup et al.
(2015, 2020), Canonne's note on total variation, Lu et al.'s concept-drift
review.

### 2.3 What the sources say at each break

**At A1 (the reason given for 0.10 is a false-alarm claim nobody measured).**

- Source 3, abstract: "It is desirable to choose the threshold such that the
  number of false alarms is kept to a specified level."
- Source 4, via the leg: "the detection threshold should be set so as to
  guarantee that the PFA is exactly equal to the selected level", which it
  adds is "rarely possible".
- Source 2, section 3: "The updated regime probabilities track the underlying
  regime quite accurately, but at times miss an important regime change (as in
  the case of the third regime change) and at other times issue false alarms.
  This emphasizes the difficulty associated with real-time tracking of the
  underlying regime."
- Scope: sources 3 and 4 are about a statistic that accumulates evidence, with
  known before and after distributions. Our rule compares two successive
  model outputs and has no memory. Source 2's path is simulated, two states.
- What they do not show: that 0.10 is wrong, or what false-alarm rate it
  gives. No source gives the day-to-day movement of regime probabilities when
  the regime has not changed. That number has to come from us.

**At A2 (the event fires on 27.8% of days; 22.7% of fires are undone).**

- Source 1, section 1: "an important point with regard to the practical
  applicability of regime-switching models is the number of state changes,
  because frequent rebalancing of the portfolio is likely to eat up much of
  the potential excess returns".
- Source 1, section 3.2: "the sequence of predicted states is smoothed to
  further reduce the number of state shifts and thus transaction costs. Many
  alternative filtering procedures exist, but here we apply a simple median
  filter of lag k." Its Table 4, k = 6: DAX 188 changes before and 84 after,
  DJIA 190 and 60, NASDAQ 100 59 and 31, Nikkei 225 207 and 89, S&P 500 134
  and 46. "The number of state changes reduces by about 50-65%".
- Source 1 on how k was set: "A too high value delays the reaction to regime
  changes too much, whereas a too low value increases the number of
  transactions and therefore produces costs. The choice of six trading days
  produces good results for all indices, although further numerical
  optimization of k per index would improve the results. However, the primary
  goal is to develop a simple and robust strategy which simultaneously works
  for all markets".
- Source 6, via the leg: "HMM exhibits a notable frequency of regime shifts,
  totaling 115 times compared to JM's 14." Its remedy's constant is tuned on a
  validation period.
- Source 7, via the leg: a two-sided band. "When the index rises above 67%, we
  declare the economy to have been in a recession the preceding quarter", and
  the call "remains in effect until the index falls below 33%".
- Scope: all are two-state, one series, and act on a label or one probability.
  None uses a distance between distributions.
- Bearing: the known remedy for short-lived changes is persistence. EVT-013
  already has one: `detect`'s `observations` window and
  `MIN_SUPPORTING_OBSERVATIONS = 2` (2026-08-21). It is off unless a caller
  passes the window, and the measurement above passed none.

**At B1 and B3 (the data names no threshold; a fitted one is hindsight).**

- Source 1 chose one constant for all markets and declined to optimise it per
  index, for robustness. That argues for a simple fixed constant.
- Source 6 tunes its constant on a validation period. That argues for
  deriving it.
- Source 3: the usual criterion for a derived threshold, the average run
  length, "does not in general allow one to control the number of false alarms
  at every particular time instance", and "The ARL criterion is, however, not
  always informative". Deriving is not a settled recipe either.

**At A3 (the support-set limb never fires).** No source found addresses a
support-set trigger. On our store every call has three states, and ARCH-06
§21 caps the support at three, so the limb can only fire when a state's mass
is exactly zero.

**At C (the wording of a ruling).** This is the estate's own record and no
outside source bears on it. The evidence is in the Differential above.

### 2.4 The source that argues the other way

- Source 9 (grade C): "Three-sigma limits filter out nearly all probable noise
  and isolate the potential signals." A fixed constant, defended without a
  false-alarm calculation. Its limit: three sigma is a multiple of the
  process's own measured spread. A raw 0.10 is not, unless the spread is known.
- Source 7 (grade B): fixed cuts of 67 and 33 on one probability, no distance
  between distributions, run in public for years and called by its author "a
  historically reliable indicator".
- Source 8 (grade B), against distance triggers as alarms: "One major
  limitation of these detectors was the high false positive rate." Scope:
  machine-learning feature drift, not regime probabilities.
- Source 1's own choice, above: one simple constant for all markets.

### 2.5 Where step 2 leaves each option

- **A.** The floor's logic stands and fixed constants have respectable
  company. But the stated reason for 0.10, out of reach of estimator noise,
  is contradicted on our store in one measured case (95 bars) and supported
  by no source. The event as built fires often and is often undone; the
  literature's answer to that is persistence, which the detector has and no
  caller uses.
- **B.** No source supplies the number. A derivation needs our own
  measurement of movement under an unchanged regime, which does not exist,
  and the usual derivation criterion is itself contested.
- **C.** Unchanged by outside research.

## STEP 3 — the options refined, and the recommendation

Added 2026-11-20, its own commit, before any pre-registration or simulation.

### 3.1 One more fact from the code, found while refining

Break A3 (the support-set limb never fires) has a cause in the shipped
estimator. `adaptive_apex/runtime/cross_asset_regime.py`, `_distribute`:
"dist = {k: max(v, FLOOR) for k, v in dist.items()}", with `FLOOR = 1e-3`
(`runtime/regime_estimator.py`). Every state always carries mass, so the
support set cannot change. On this estimator the criterion is its
total-variation limb alone.

### 3.2 The refined options

No new option is added. Each is the step-1 option with its breaks answered or
stated.

- **A, refined: ratify the criterion as a FLOOR.** Ratify what steps 1 and 2
  support: the event is decided on the distribution and never on the label;
  any threshold above zero stops a label switch the distribution does not
  substantiate; 0.10 is chosen a priori. Strike the sentence steps 1 and 2 do
  not support, "0.10 is set high enough that estimator jitter and float noise
  cannot reach it". What it still carries: the event fires on 27.8% of days
  and 22.7% of fires are undone the next bar (breaks A1 and A2 are stated,
  not fixed), and the support limb is ratified on construction (A3).
- **B, unchanged: re-derive.** Not buildable now. It needs three things that
  do not exist: a consumer to derive against (B1), a measurement of movement
  under an unchanged regime (step 2.3), and a held-out span (B3). It also
  moves three scored scenarios (B2), which is its own ruling.
- **C, refined: correct the record, leave the criterion PROPOSED.** One dated
  note under addendum 69 and a dated correction on R-COV-12, saying two
  things. First, "ratified" was the ledger's own word: the criterion is
  PROPOSED, as addendum 46 and its module say. Second, R-COV-12's text is the
  ledger's formulation and not the operator's quoted words, so its
  `text_provenance` reads `LEDGER_FORMULATION` (answers break C1). R-COV-12's
  substance stands: the builder drives a real change through `detect` and
  never writes the event. The figure stays in the ruling's text, so
  `ruled_figures.py`'s quote still matches; A8's binding should then say the
  ruling MENTIONS 0.10 and does not set it (break C2, stated). The criterion
  is ratified, or re-derived, when a production consumer is first wired to
  EVT-013, with a measured rate of fires under an unchanged regime and a
  decision on the persistence window in hand. C3 (it may undo what Hussain
  meant) is answered by asking him: this is the ask.

### 3.3 The recommendation

**C, refined.** The reasons, from steps 1 and 2 only:

1. No ruling ratifies the criterion. The ledger's one "ratified" is a passing
   word in an addendum about two builders, and the register's "operator
   verbatim" label for it has no quoted original (Differential). The record
   should say what happened.
2. Nothing in production reads the event, so nothing waits on a ratification.
   The three scenarios that read 0.10 keep scoring exactly as today.
3. Ratifying now would ratify a stated reason that our store contradicts in
   one measured case (95 of 1,303 bars move 0.10 or more on an input change
   alone) and that no outside source supports. The floor's logic is sound;
   the specific 0.10 has no evidence for or against it yet.
4. The event as built fires on more than one day in four and is undone about
   one time in four. The remedy the literature uses, persistence, already
   exists in `detect` and no caller passes it. That is a design decision to
   take with a consumer in view, not to fix by ratifying a number today.
5. C changes no number, no scenario and no code path.

**What would change the recommendation.** If the stated reason for 0.10 is
true on the shipped estimator, that is, if day-to-day noise in its inputs
cannot produce a fire while the true regime is unchanged, then A as it stands
has its evidence and I would recommend A. Step 4 tests exactly that, with the
decision rule fixed before the code is written.

**Provenance of every figure in this section (R1):** derived from data, the
store `data/loop_state/cross_asset_regime_calls.jsonl`, by the two
measurement scripts named in steps 1 and 2. `FLOOR = 1e-3` is quoted from the
code.

## STEP 4a — PRE-REGISTRATION (committed before the gate script exists)

Added 2026-11-20, its own commit. No gate code has been written or run. The
gate script is committed next, alone, and its blob pinned here before any
scored run. Results are a separate commit.

**The question.** Step 3 said what would change the recommendation: whether
day-to-day noise in the shipped estimator's inputs can produce an EVT-013
fire while the true regime has not changed. That is the reason the module
gives for 0.10, and no measurement of it exists.

**The path, which is the shipped one.**

- The distribution: `adaptive_apex.runtime.cross_asset_regime._distribute`,
  with the parameter set fitted by `cross_asset_regime.fit` exactly as
  `scripts/cross_asset_loop.py` fits it (PANEL-I2 rows before
  `cross_asset_panel.EFFECTIVE_FROM`, span end `FIT_SPAN_END`, model CROSS-2).
- The event: `adaptive_apex.runtime.regime_events.detect` on
  `regime_assess.RegimeCall` objects. Nothing of either is re-implemented.
- The script: `scripts/mc_cl918_evt013_noise.py`. Output:
  `artifacts/mc_cl918/gate_seed<seed>.json`.

**The worlds.** A world fixes a TRUE level for each of the four inputs (vix,
term_ratio, participation, rho_proxy) and adds independent Gaussian noise each
day. Positions are stated in units of each input's own fitted logistic: z is
(level minus threshold) over scale, and "deep" is z of plus or minus
2 x ln 19 (the 5% to 95% band is plus or minus ln 19, so deep is two bands
out).

No-change worlds, 500 days each, the level never moves:

| Position | vix | participation | term_ratio | rho_proxy |
|---|---|---|---|---|
| N1 deep, all low | -deep | -deep | -deep | -deep |
| N2 deep, vix and participation high | +deep | +deep | -deep | -deep |
| N3 deep, all high | +deep | +deep | +deep | +deep |
| N4 on every threshold | 0 | 0 | 0 | 0 |
| N5 vix on its threshold, rest deep low | 0 | -deep | -deep | -deep |

Change worlds, 500 days: N1 for 250 days, then N2 from day 251. One true
change.

**The noise, and its provenance (R1).** Unknown, so it is swept, not assumed.
For each input, d is the Qn dispersion (`cross_asset_regime.qn_scale`) of its
day-to-day first differences over the whole live PANEL-I2: derived from data.
d is an UPPER proxy for noise, because real movement is in it too. Each world
runs at noise standard deviation m x d for m in 0.25, 0.5 and 1.0: chosen a
priori, to bracket "a quarter of all daily movement is noise" to "all of it".
That gives 15 no-change worlds and 3 change worlds.

**The arms.** `detect` at threshold 0.05, 0.10 and 0.20, each with the
persistence window off (`observations=None`, as every caller runs it today)
and on (`observations` = the trailing calls, `min_supporting` at its shipped
default 2). Six arms on the same draws. 0.05 and 0.20 are chosen a priori, a
halving and a doubling of the figure under review.

**Replications and seeds.** 100 replications per world per seed. Fixed seeds
918 and 20261120. One fresh seed, the run's UTC start time as HHMMSS, passed
with `--seed` and run once after the fixed seeds.

**The hypotheses, each with its number before the run.**

- **H1, the claim behind option A.** Arm 0.10, window off: in every one of
  the 15 no-change worlds the fire rate is at most 1% of days, on every seed.
  The 1% is chosen a priori: about one false event in 100 trading days is the
  loosest rate I would call "cannot reach".
- **H2, the floor, which must hold or the gate is broken.** In every world
  and arm, no event fires with total variation below the arm's threshold, and
  no pair has a changed support set. Expected 0 and 0.
- **H3, is a threshold derivable today (option B).** Some threshold of the
  three, window off, has a fire rate of at most 1% in all ten no-change
  worlds at m of 0.25 and 0.5, AND fires within 5 days of the true change in
  at least 95% of change-world replications at those m. Reported, pass or fail.
- **H4, what persistence buys.** Arm 0.10, window on against off: the fire
  rate in N4 and N5, and the change-world detection rate within 5 days.
  Reported as measured; no pass mark.

**The decision rule, fixed now.**

- H1 PASSES on all seeds: the stated reason for 0.10 holds on the shipped
  estimator, and the recommendation changes to A as it stands.
- H1 FAILS on any seed: the recommendation stays C refined. The results state,
  for each position, the smallest m at which the rate passes 1%.
- H2 fails: the run is void; nothing is concluded.
- H3 and H4 do not change the recommendation. They go into the ask as what a
  later ratification would have to settle.

**Plants (R24).** RED: P1, a detector with threshold 0 fires on the pair
{0.501, 0.499} to {0.499, 0.501}; P2, a detector that fires on a label change
alone fires below 0.10 in world N4. GREEN twin: the shipped `detect` at 0.10
on the same pairs fires on neither.

**The seven checks, before adopting anything from this run.**

- Reused holdout: none is scored. The fit is the loop's own pinned fit.
- Hindsight labels: none. The truth is the world's own fixed level.
- Small N per cell: 100 replications x 500 days per world per seed.
- Uncounted trials: three thresholds x two windows, all six reported.
- Cost differences: none; no return is computed.
- A settled ruling it re-opens: none. R-COV-12's substance is untouched.
- An existing module it duplicates: none; it calls the shipped functions.

**What this simulation cannot show.** The real size of the noise. The worlds
sweep it; they do not measure it. Independent Gaussian noise is a
simplification: real inputs are serially correlated, which would make false
fires rarer per day and longer when they come. And it is one estimator, the
cross-asset one.

## STEP 4b — RESULTS

Added 2026-11-20, its own commit, after the gate script was committed alone.

*Dated note, 2026-11-20, added one commit after the results (2f0f9d77):* the
pre-registration these results answer is STEP 4a above, commit 10b00211. The
results as first committed named that commit only in the note's opening
paragraph and not in this section, and `tools/ask_readiness.py` read NOT
READY on C1 ("the results (2f0f9d77) cite no pre-registration commit"). No
figure, hypothesis or verdict below is changed by this note.

**The gate as run.** `scripts/mc_cl918_evt013_noise.py` at commit 26207875,
blob b33100ddedaa50e6ddfac19ed71e8f7287d9c470 (checked with `git rev-parse`
against the working file before the runs). **A correction of my own:** that
commit's message names blob 3770410a and "two" smoke runs. Both are wrong.
3770410a was the script before its write was routed through
`gate_report.write_record`, which the commit route required; the committed
blob is b33100dd. Three unscored smoke runs were made, not two, all on seed 1
with one replication, to scratch. No scored run preceded the commit.

**Seeds.** Fixed 918 and 20261120; fresh 121652 (the run's UTC start time).
Records: `artifacts/mc_cl918/gate_seed918.json`, `gate_seed20261120.json`,
`gate_seed121652.json`. Each: 18 worlds, 100 replications, 500 days, 49,900
pairs per world, six arms on the same draws. Live PANEL-I2 at 3,984 rows
through 2026-11-18, fit on its first 2,351. Noise unit d, derived from data:
vix 1.133, term_ratio 0.0263, participation 0.0235, rho_proxy 0.0450. No call
was refused by `RegimeCall`.

**H1, the claim behind option A: FAILS on all three seeds.** Fire rate at
0.10 with no window, while the true regime never changes (seed 918; the other
two seeds agree to the second decimal):

| World | m = 0.25 | m = 0.5 | m = 1.0 |
|---|---|---|---|
| N1 deep, all low | 0 | 0 | 0 |
| N2 deep, vix and participation high | 0 | 0 | 0 |
| N3 deep, all high | 0 | 0 | 0.24% |
| N4 on every threshold | 58.2% | 86.1% | 93.9% |
| N5 vix on its threshold | 15.2% | 46.7% | 68.8% |

The claim is true deep inside a regime: even if all daily movement were
noise, 0.10 is never reached in N1 and N2 and almost never in N3. It is false
at a boundary: with a quarter of daily movement as noise, the event fires on
15% to 58% of days with nothing changed. The smallest m at which the rate
passes 1% is below 0.25 for N4 and N5, and above 1.0 for N1, N2 and N3.

**H2, the floor: PASSES.** 0 events below their arm's threshold and 0 changed
support sets, in every world, arm and seed. Plants: P1 fires at threshold 0
and not under the shipped `detect`; P2, a label trigger, would have fired
below 0.10 on 11,053 pairs across the three N4 worlds (seed 918), and the shipped `detect` fired on
none of them.

**H3, is a threshold derivable today: FAILS for all three.** Largest
no-change rate at m of 0.25 and 0.5: 96.3% at 0.05, 86.1% at 0.10, 56.0% at
0.20. Detection of the true change within 5 days is 100% at all three. No
threshold in the grid separates boundary noise from a change. The number
cannot come from the threshold alone.

**H4, what persistence buys, as measured (seed 918).**

- In N4 the window cuts the rate from 58.2% to 10.2% (m = 0.25).
- In N5 it does nothing: 15.2% to 15.0%. The label does not change there, so
  the count of observations agreeing with the new label is always enough.
- **In the change worlds, detection falls from 100% to 0% with the window on,
  on every seed and every m.** A change that completes in one bar is refused
  on its first day for having one supporting observation, and on the second
  day the prior call is already in the new regime, so the distance is small
  and nothing fires. The change is never reported. The one caller that passes
  a window, `build_rg2_1`, calls `detect` the same way (the prior call, and
  the calls up to the new one).

**The decision rule, applied.** H2 passed, so the run stands. H1 failed on
every seed, so **the recommendation stays C, refined.**

**Did the simulation miss a scenario the research covered?** The sources'
case of short-lived label switches is N4. Hamilton's two-sided band and Bulla's
median filter are persistence devices, tested here as the shipped window. A
serially correlated noise world is not covered and is named as a limit in the
pre-registration.

**The seven checks, after the run.** Nothing is adopted from this run but a
recommendation to correct a record, so none of the seven is engaged beyond
what the pre-registration stated. Uncounted trials: all six arms are reported.

**Agreement:** the three legs agree that the criterion's logic is sound and
its figure is unsupported. The code and the ledger say PROPOSED. Our store
shows the floor working (24 label changes below 0.10 not fired) and the
figure doing nothing special (no gap in the fire counts; 95 bars moved past
0.10 by an input change alone). The simulation shows 0.10 is out of reach of
noise only away from a threshold. The research supplies no figure and points
to persistence. They DISAGREE in one place: the research treats persistence
as the remedy, and the simulation shows the shipped persistence window, used
as its one caller uses it, loses a one-bar change altogether.

## What goes to Hussain (one ask)

Whether EVT-013's criterion is ratified. Recommended: it is not, and the
record is corrected (C, refined, section 3.2). The alternatives are A,
refined (ratify it as a floor, with the unsupported sentence struck) and B
(re-derive, not buildable today).

## Found on the way, not part of the ask

- The persistence window loses a one-bar change (H4). Logged through the door
  as its own row; see the ledger addendum for the id.
- R-COV-12's `text_provenance` label (step 1). Part of the recommended
  correction.
- The support-set limb cannot fire on the shipped cross-asset estimator
  (section 3.1). A fact for whoever ratifies the criterion later.
