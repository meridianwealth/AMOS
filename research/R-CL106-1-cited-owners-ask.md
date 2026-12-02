# R-CL106-1 — which owner is right, for each figure whose comment cites an owner that does not carry it, and the calibration haircut's own ruling id

Session A1, worktree wt-A1, cluster F25-GOV-CITED-RULINGS, row CL-106 (governance). Started
2026-12-02. Handed by the dispatcher from batch B-2026-12-02; amos-assistant's order: solve the
ruling with the four steps and build the recommendation PROVISIONAL (memory note of 2026-12-01,
"a ruling never parks a build"). CL-918, the other row of this hand, is already RULED (ledger note
6d451fde, *"the ones which are ready are ratified"*, R-CL918-1 option (a)) and is built in the same
hand; it is not part of this ask.


**Simulation leg:** scripts/mc_cl106_cited_owners_r2.py

**The row's own words** (`05-build/open-items.md`, CL-106, Blocked-on cell): *"**YES** — per pair,
which owner is right; for R-EST-9, the haircut's own id (a renumber is the register's act)"*. Its
Status cell: *"Open: each cited pair's owner is unruled; the register backfill and the R-EST-9
renumber are not done"*.

## Route (R4)

The defect claim, with its file and quote, re-read on this tree at 4ae6c300 by
`adaptive_apex/health/cited_values.py` `scan` and `scan_misnamed` (the detector the row was found
by, addendum 594), each read against its owner by hand:

| Site | Constant | The comment's claim (quoted) | The owner, as it stands |
|---|---|---|---|
| `adaptive_apex/health/checkers/double_loop.py:36` | `AMBIGUITY_FLOOR = 0.10` | *"H19's threshold, reused: if a weighted-sum goal's ambiguity exceeds 0.10 the checker refuses to optimise and asks). Nothing new is chosen."* | H19 (`amos_health_checker_v10.yaml`): *"basis: 'archsim.py: weighted sums are gameable by re-weighting (ambiguity 0.20); ordered priorities are not'"* — no threshold |
| `adaptive_apex/health/closure_chain.py:107` | `CHART_WINDOW_DAYS = 28` | *"H33's window: "3 in a 4-week window" (learning_health.RECURRENCE_LIMIT)."* | H33: *"recurrence escalation: recurring finding classes become process fixes"* — no window |
| `adaptive_apex/health/gap_escalation.py:51` | `WINDOW_DAYS = 28` | *"H33's own window (the class_maturity note: "recurring past 3 in 28 days")."* | as above |
| `adaptive_apex/research/design_sims/tablesim.py:47` | `MOVER_RATE = 3.0` | *"ruled qualifying moves/day (H37 list rate)"* | H37: *"The qualifying-move definition and the seed list of moves are fix class I (Hussain); until provided this surface reports "unmeasured - awaiting ruled opportunity list""* |
| `adaptive_apex/research/deflated_sharpe.py:231` | `MINTRL_CONFIDENCE = 0.95` | *"R-CL-16 states in terms that "the 95% confidence is the same level used for MinTRL and PSR; nothing new …"* | R-CL-16 (`ruling_register.py`, LEDGER_FORMULATION): *"The drawdown limit is CALCULATED, never chosen: the strategy own loss quantile plus the triple-penance time quantile, recomputed with every running-score update. Broker margin is a hard floor and a fact, not a rule."* — no level |
| `adaptive_apex/research/drawdown_limit.py:91` | `DRAWDOWN_CONFIDENCE = 0.95` | *"R-CL-16: "the 95% confidence is the same level used for MinTRL and PSR; nothing new is chosen.""* | as above |
| `scripts/mc_cl199_forward_stopout.py:86` | `SIZE_MAX = 0.05` | *"criterion S: R-CL-16's ruled 95% confidence"* | as above (CL-868 named it the third instance of this class) |
| `adaptive_apex/runtime/regime_forecast.py:115` | (title) | *"R-EST-9 — THE CALIBRATION HAIRCUT. Ruled by Hussain, 2026-08-25."* | register R-EST-9 (2026-08-14, OPERATOR_VERBATIM): *"statsmodels becomes a test-side oracle, not production. …"* |

The routing, in order. Step 1 (our cached data) does not apply. Step 2 (each constant's own
docstring) is the claim itself. **Step 3 (the provenance and its scope) answered**: the owner
named does not carry the figure in every row above, and the detector's reading reproduces (7
UNBACKED, 1 misnamed). Step 6 (the ledger) was then read for each, because the row's own caution
is that *"a module may carry a ruling the record never wrote down"*: that reading is step 1 of the
four steps below, and it moves three of the eight. Clause (a) applies to two of them: a ledger
record and the health-checker master disagree on the same owner.

## What exists (the drill's capability check)

- The detector: `adaptive_apex/health/cited_values.py` (I51, addendum 594), receipt
  `HC.arch.cited_values`, keyed to CL-106 and CL-868 in `id_registry.CONDITION_FAULTS` (CL-511,
  95953a0b). The work order WO-2026-10-06-0003 retires only when CL-106 is DONE and the receipt is
  quiet after it.
- The reverse lens: `adaptive_apex/health/ruled_figures.py` (CL-92), which binds a ruled figure to
  its sites. None of these eight is bound there.
- The register: `adaptive_apex/governance/ruling_register.py`; the alias precedent for a forward
  re-mapping of an id is R-CL-16 itself (*"Alias: R-EST-3o, which remains valid wherever already
  cited - the mapping is FORWARD, not a rewrite"*).
- `tools/capability_inventory.py --check` for "cited value", "ruling register" and "provenance":
  the three modules above; nothing that resolves a citation to a different owner.

## Differential

1. **The comments are wrong; the owners are right.** Each figure was chosen by its author, and the
   comment borrowed an owner's authority. Evidence for: H19, H33, H37 and R-CL-16 carry no such
   figure; the scanner's reading reproduces.
2. **The comments are right; the owners are stale.** A ruling sets the figure, and the owner the
   comment names is not where it was written down (a ledger addendum is). Evidence for: the row's
   own caution; and see step 1, which finds this true for three of the eight.
3. **Both are partly right: the figure is ruled, the citation names the wrong record.** This is
   distinguishable from 2 only by reading the ledger near each owner, which step 1 does.

What separates them is the ledger, read per pair (step 1's measurement).

## Gap (R3)

**Missing:** for each of the eight, a citation a reader can follow to the record that actually
sets the figure, and for the haircut, a register entry under an id of its own. **What the system
does today in its absence:** the receipt `HC.arch.cited_values` reads AMBER every night on these
eight, work order WO-2026-10-06-0003 cannot retire, and a reader who follows a citation (as
addendum 477(a) did, below) lands on an owner that does not say what the comment says it says.

## Classification

Not a new number in a decision path, if the recommendation corrects records only: every option
that changes a figure (option 3 below) is inside the delegation interval and would STOP. A
correction of code comments and a register backfill is engineering's (the row's own owner cell:
*"engineering for the register backfill once the id is ruled"*). Which owner is right is the
ruling asked here, self-resolved PROVISIONAL by the route of 2026-12-01.

## Pre-mortem

Assume the fix failed in a month. Likeliest causes: (i) a corrected comment still trips the
detector (a wording the scanner reads as a claim), so the receipt stays AMBER and the order cannot
retire; (ii) a figure that WAS ruled is relabelled "chosen a priori", erasing a real ruling (the
row's own caution); (iii) the haircut gets a new id but its eighteen code citers keep "R-EST-9", so
the collision survives under a quieter title; (iv) a test pins the old words. Step 1 measures
(ii) and (iv); the gate in step 4 tests (i) and (iii).

## 1. Step 1 — each option broken ALONE on our stores (2026-12-02, session A1)

### The measurement every option is broken against

`research/measure_cl106_owners.py` at 4ae6c300, record `artifacts/cl106_owners/step1_run1.json`.
For each pair it reads the owner's own text, every ledger line naming the constant, every ledger
line within 40 lines of a mention of the owner id that states the figure (the window is chosen a
priori as one addendum section, a limit: a ruling written farther from its id is missed), the
commit that introduced the claim, the constant's consumers, and any test pinning the claim's words.
Each "near owner" hit was then read by hand. The result, per pair:

| Constant | Owner states it | Ledger, read by hand | Introduced | Consumers | Tests pinning the words |
|---|---|---|---|---|---|
| `AMBIGUITY_FLOOR` 0.10 | no | **no record**: the one hit is CL-106's own description (line 71539) | 9836fa79, 2026-09-09, health checker v8 | `double_loop.py:159` (the checker refuses to optimise and asks the owner) | 3 in `tests/test_cited_values.py`, all as scanner fixtures |
| `CHART_WINDOW_DAYS` 28 | no | **ruled**: addendum 257, Hussain *"confirm"* on the formulation *"…trips the SAME 3-in-28-day escalation every other class uses; no new numbers anywhere"*; addendum 255's H72 note: *"56d = the ratified 28d phase doubled (A by reuse)"* | c32f8e66, 2026-09-19 | `closure_chain.py:261,264` | 1 scanner fixture |
| `WINDOW_DAYS` 28 (gap_escalation) | no | as above, same ruling | 5fbb0819, 2026-09-22 | the gap escalation's window | none |
| `MOVER_RATE` 3/day | no, and the owner says the list is AWAITED | **ruled criterion, ledger's mechanisation**: addendum 223 (2026-09-09), *"RULED CRITERION (Hussain, this conversation): "top gainers of the day for the past week on Kraken spot, as opportunities we should have captured." Mechanised as: top 3 per UTC day"*. The 3 is the ledger's, his words carry no count. The H37 block in the governing master still says the list is awaited, eighty-four days after it landed | 045b74be, 2026-09-09 (the same session) | `tablesim.py` only, a design simulation; no production consumer | none |
| `MINTRL_CONFIDENCE` 0.95 | no | **primary source, not a ruling**: the 95% is Bailey & López de Prado's; addendum 106 implements R-CL-16 citing their 2014 stop-out paper, *"trace the 95% quantile of cumulative performance"*. No ledger line rules a level under R-CL-16. Addendum 477(a) (2026-10-01, self-resolved) then cites the false quote as authority: *"with PSR's 0.95 and MinTRL's confidence the same level by R-CL-16's own words ("nothing new is chosen")"* | 843ebb17, 2026-08-27 | the MinTRL gate door (`deflated_sharpe.py:236,291`), `plant_weekly.Z95`, two `mc_` scripts | 1: the docstring of `tests/test_minimum_track_record_length.py` near line 148 repeats the quote |
| `DRAWDOWN_CONFIDENCE` 0.95 | no | as above | a3edc9d7, 2026-08-27 | `drawdown_limit.calculate`, `mc_cl199_forward_stopout` | the same docstring |
| `SIZE_MAX` 0.05 (mc_cl199) | no | as above; the 0.05 is 1 − 0.95 | 58c5b111, 2026-10-09 | the gate's criterion S only | 1 scanner fixture |
| R-EST-9 title | the register's R-EST-9 is another ruling | **ruled, unregistered**: addendum 82 (the second of two headings numbered 82, line 20179), *"R-EST-9, the calibration haircut. RULED 2026-08-25 (Hussain)"*, *"Proposed by Hussain during the library re-run"*; the formula is the ledger's: *"p_adj = base + 0.5 * (p_raw - base)"* | — | 37 code lines cite R-EST-9: 18 mean the haircut, 7 the statsmodels oracle; the ledger, 23 lines (5 haircut, 4 oracle) | `tests/test_forecast_haircut.py`, `tests/test_f11_regime_modules.py`, `tests/test_regime_filter.py`, `tests/test_cited_values.py`, `tests/test_cl868_cited_values_precision.py` name the id |

Free ids measured the same way: R-EST-16, R-EST-17 and R-EST-18 appear nowhere in the ledger or
the tree.

**So the row's premise holds for four of the eight and fails for three.** The 28-day windows are
ruled (the code is right, it cites the wrong record); the mover rate's criterion is ruled and its
count is the ledger's mechanisation (the code is half right, and the governing master is stale);
the floor and the three confidence figures have no ruling (the code's citations are wrong). The
haircut is ruled and has no register entry.

### Option 1 — correct each citation to the record that actually carries the figure; register the haircut under a fresh id

Each comment names the record that sets its figure, or states that none does and what the figure
rests on. No figure changes. The haircut is registered as R-EST-16 with a forward alias note
(addendum 82 titled it R-EST-9; the alias stays valid where already cited, as R-CL-16 and R-EST-3o),
and its code citers move to the new id.

Broken alone:
- **1a. It decides "which owner is right" by engineering's reading of the ledger.** For the three
  no-record figures the decision is a labelling one (a priori, or a primary source), which changes
  no behaviour; but a ruling that exists only in a chat transcript, never in the ledger, would be
  erased by "chosen a priori". Measured: none of the four shows any ledger trace beyond its own
  introducing commit. The limit stands as stated.
- **1b. The detector may still read a corrected comment as a claim.** `_CLAIM` matches
  `ruled|named|reused|nothing new` and any `H33's` / `R-…'s` possessive; `_BASIS` exempts
  `a priori|measured|derived from data|at least|…` within 100 characters. A correction that says
  "ruled in addendum 257" for a 28 is a ruled claim the scanner checks against the ledger quote,
  not the H block; whether it then reads AGREE is not known until run. This is what the step-4
  gate measures.
- **1c. Thirty-seven code lines cite R-EST-9; moving eighteen is a wide edit.** Missing one leaves
  the collision under a quieter title (pre-mortem iii). Two runtime strings (`regime_forecast.py`
  lines 344 and 349) are written into forecast notes; changing them changes new records' text
  (old records keep the old id, which the alias covers).
- **1d. Three tests name R-EST-9 as the haircut**; their docstrings move with the code, by function
  identity (S2).
- **1e. It leaves the H37 master stale.** The governing master is G3's derived file; correcting
  it is a separate act. Option 1 names it and does not do it.

### Option 2 — make the owners carry the figures (amend H19, H33, H37 and R-CL-16)

Broken alone:
- **2a. R-CL-16's text is a LEDGER_FORMULATION.** Adding *"the 95% confidence is the same level
  used for MinTRL and PSR"* to it writes ruling text no ledger line holds: the addendum-61 defect
  the register's `text` field exists to prevent (*"a paraphrase recorded here is the defect
  addendum 61 already produced"*).
- **2b. H19 measured 0.20 and set no threshold.** Writing 0.10 into H19 adds a number to the
  governing master with no basis but this comment.
- **2c. H37's list rate is the owner's input** (fix class I, Hussain's). Writing 3/day into the
  master as his would put the ledger's mechanisation in his mouth.
- **2d. H33's window is ratified, but in addendum 257, not in H33's block.** Amending the master
  to carry it is the one part of this option that is honest; it is option 1's citation fix, done
  in the master instead of the code, and the master is G3's governed file.
- **2e. The haircut** cannot be made to fit by amending anything: R-EST-9 already holds another
  ratified ruling.

### Option 3 — re-derive each figure from data

Broken alone:
- **3a. Two of the figures are in money-path gates**: `MINTRL_CONFIDENCE` is the MinTRL door
  (gate 1) and `DRAWDOWN_CONFIDENCE` sets the drawdown limit the forward stop-out reads. A new
  value is a NEW NUMBER IN A DECISION PATH: the drill's step 6 says STOP.
- **3b. A confidence level is not estimable from data**: it is a choice of error rate. There is
  nothing on our stores to derive 0.95 from.
- **3c. The 28-day windows are ruled** (addendum 257); re-deriving them re-opens a settled ruling,
  which the seven-item checklist names.
- **3d. The ambiguity floor has no store.** `double_loop`'s ambiguity score is computed on demand;
  no record of its distribution exists to derive from.

### Option 4 — the haircut keeps R-EST-9; the 2026-08-14 oracle ruling is renumbered

Broken alone:
- **4a. The oracle ruling was registered first** (2026-08-14 backfill, OPERATOR_VERBATIM, its
  words located in the ledger before registration). The haircut's use of the id came eleven days
  later. Moving the earlier holder rewards the collision.
- **4b. The oracle ruling is cited by `governance/declared_plants.py:172` with its verbatim text**,
  and by 7 code lines and 4 ledger lines; renumbering it moves a declared plant.
- **4c. Its own break is smaller in count**: 7 oracle code citers against 18 haircut citers.
  Option 4 edits fewer lines. That is the one point in its favour.

## 2. Step 2 — the sources, graded, read at each of step 1's breaks (2026-12-02, session A1)

A research leg found and graded the sources; I then read each PDF's full text myself (extracted
locally with pypdf from the leg's saved copies) and every quote below was checked in that second
read, except Lippert, which a second fetch read in full. Grade per addendum 411: **A** peer-reviewed
and replicated, **B** practitioner-measured and self-published by a seller (named), **C** marketing
or anecdote, **E** worth pre-registering. No source sells anything.

| Grade | Source | Read | Bears on |
|---|---|---|---|
| A | Bailey, D. H. & López de Prado, M. (2012), "The Sharpe Ratio Efficient Frontier", *Journal of Risk* 15(2); authors' copy, SSRN 1821643 | full text, 46 pp | the 0.95s (3a, 3b, 1a) |
| A | Tan, L., Yuan, D., Krishna, G. & Zhou, Y. (2007), "/*iComment: Bugs or Bad Comments?*/", SOSP | full text, 14 pp | which side is wrong when code and comment disagree (1, 2) |
| A | Wen, F., Nagy, C., Bavota, G. & Lanza, M. (2019), "A Large-Scale Empirical Study on Code-Comment Inconsistencies", ICPC | full text, 11 pp | how comments fall out of step (pre-mortem iii) |
| A, argues the other way | Parnas, D. L. & Clements, P. C. (1986), "A Rational Design Process: How and Why to Fake It", *IEEE TSE* SE-12(2) | full text, 12 pp | amend the governing document, not the code (option 2) |
| A (measured), argues the other way | Ibrahim, W. M., Bettenburg, N., Adams, B. & Hassan, A. E., "On the Relationship between Comment Update Practices and Software Bugs", *JSS* (2011 manuscript) | read by the research leg only, NOT second-read by me | whether stale comments matter at all |
| C | Lippert, E. (2004), "Aargh, Part Five: Comment Rot", MSDN blog | full page | anecdote, not leaned on |
| — | Ratol & Robillard (2017), ASE; Fluri et al. (2007) | leg read Ratol only; Fluri not reached | NOT USED (not second-read) |

### Each step-1 break, read against the sources

**The 0.95s (breaks 1a, 3a, 3b).** Bailey & López de Prado state the level as a parameter of
their results, not as a rule: *"MinTRL is expressed in years, subject to a confidence level of
95%. A PSR(0) > 0.95 indicates that a SR is greater than 0 with a confidence level of 0.95."* The
paper's own definition makes the level the user's input: MinTRL is the length needed *"with a
given degree of confidence"* (leg's reading; my second read confirmed the two quoted sentences,
and searched the full text for any sentence calling 95% a convention or justifying it: none).
So the true basis of all three figures is **the primary source's chosen level, adopted** — an
A-graded citation, not a ruling. That supports option 1 for these three and breaks option 3
further: the source itself treats the level as a choice, which no store can derive (3b).

**Which side is wrong (options 1 and 2).** Tan et al. measured both directions in real systems:
*"60 comment-code inconsistencies, 33 new bugs and 27 bad comments"*, and *"Nineteen of them (12
bugs and 7 bad comments) have already been confirmed by the corresponding developers"*. Their
reason to trust code over comment by default: *"code typically has gone through a series of
testing whereas comments cannot be tested"*. Read at our breaks: the side to correct is decided
per case, not by rule — which is what step 1 found here (three of eight comments right about the
figure and wrong about the record; four wrong about both). The scope limit: Tan studied lock and
call rules in C, not comments citing an external owner; no source measures that case.

**The other way: amend the document (option 2).** Parnas & Clements: *"If a change invalidates a
design document, it and all subsequent design documents must be faked to look as if the change
had been the original design."* This is the strongest case for option 2: the governing document
should say what the code does. It breaks against our owners in a way their process does not
cover: their documents are engineering's to edit, while R-CL-16's text and the H blocks record
rulings (2a, 2c); faking a ruling's text is the addendum-61 defect. It does apply, cleanly, to
one place: the H37 block of the governing master, which is stale against addendum 223 (1e, 2d).
That edit is G3's derived-file route and is named, not done, in this hand.

**Does a stale citation matter (pre-mortem, and whether to fix at all).** Ibrahim et al. (leg's
reading only, so weighed lightly) found *"inconsistent changes are not necessarily correlated with
more bugs"*. Against it, on our own record: addendum 477(a) cited the false R-CL-16 quote as
authority for a self-resolved ruling. A stale citation here is not a latent bug, it was used to
decide something. Lippert's *"Wrong comments are usually much worse than no comments at all"* is
C and only illustrates.

**How a correction fails (pre-mortem iii).** Wen et al. built their taxonomy from *"500 commits"*
of *"code-comment inconsistencies fixed by developers"*, and quote the commonest failure: *"the
developer forgets to update the comment, thus referring in it to an identifier that does not
exist anymore in the code"*. For the haircut this is the risk that one of eighteen citers keeps
the old id: the gate in step 4 must count every citer, not only the titled line.

### What step 2 leaves for each option

- **Option 1** is supported for the four no-record figures (the 0.95s by an A source's own words)
  and for the three ruled ones (cite the record that rules them). Its residual risk is a missed
  citer and the scanner's reading of the new words.
- **Option 2** has its best source behind it but applies honestly only to the H37 master (and,
  as a citation, to H33). For R-CL-16, H19 and H37's count it would write ruling text no ruling
  holds.
- **Option 3** is broken further by the A source: the level is a choice.
- **Option 4** has no source for or against; its break is the register's own first-holder rule.

## 3. Step 3 — refine, then RECOMMEND, before any pre-registration (2026-12-02, session A1)

### Refinement

No new option is added; each is refined against its breaks.

- **Option 1, refined (1′): per pair, cite the record that actually carries the figure.** Steps 1
  and 2 split the eight into three kinds, and each gets its own correction:
  - **ruled, wrong record cited** (the two 28-day windows): cite ledger addendum 257, Hussain's
    *"confirm"* on *"the SAME 3-in-28-day escalation"*, and say H33's own block states no window;
  - **ruled criterion, ledger's count** (`MOVER_RATE` 3/day): cite addendum 223's ruled words
    *"top gainers of the day"* and say the 3 is the ledger's mechanisation, *"top 3 per UTC day"*;
  - **no ruling** (`AMBIGUITY_FLOOR` 0.10, the three 0.95/0.05 figures): state the true basis.
    For the 0.95s that is an A source's own level, *"subject to a confidence level of 95%"*
    (Bailey & López de Prado 2012), adopted; for the floor, chosen a priori by the health checker
    v8 build (9836fa79, 2026-09-09), with H19's measured 0.20 named as what H19 does say.

  For the haircut: register it as **R-EST-16** (free, step 1), `LEDGER_FORMULATION`, its text the
  ledger's own formula line from addendum 82, its basis carrying the forward alias (*"titled R-EST-9
  in addendum 82; R-EST-9 remains the 2026-08-14 oracle ruling"*), on R-CL-16 / R-EST-3o's
  precedent. **Every** haircut citer moves to R-EST-16, not only the titled line (break 1c, Wen's
  failure). The two runtime note strings move too: new records carry the new id, old records keep
  the old one, which the alias covers. Test docstrings move by function identity (1d, S2).

  Answers to the breaks: 1a is stated as a limit (no ledger trace of any of the four no-ruling
  figures; a ruling given only in chat cannot be recovered by anyone); 1b is what the step-4 gate
  tests on the shipped scanner; 1c and 1d are answered by moving every citer and counting them;
  1e is answered by logging the stale H37 master through the door as its own row, not edited here.

  **What it also corrects, found in step 1:** addendum 477(a) cited the false R-CL-16 quote as
  authority. The ledger is append-only, so the build's addendum carries a dated note under 477
  saying the quoted words are not R-CL-16's and that 477(a)'s 5% stands on R-KILL-4 alone (its
  first ground, *"The estate's one significance level is hansen_spa.KC4_SIGNIFICANCE_LEVEL = 0.05,
  ruled by R-KILL-4"*), which the register's R-KILL-4 text does carry (*"Significance level ALPHA =
  0.05"*, bound in `ruled_figures.py`).

- **Option 2, refined (2′): amend only where the owner is engineering's to amend.** That leaves
  the H37 block of the master (stale against addendum 223) and a citation of addendum 257 inside
  H33's block. Both are edits to G3's governing file; neither moves a figure. For R-CL-16, H19 and
  H37's count, option 2 stays broken (2a-2c). So 2′ is a complement to 1′, not an alternative.
- **Option 3** stays broken: two of the figures sit in money-path gates (STOP), and the A source
  treats the level as a choice. Not refinable.
- **Option 4** stays broken on the first-holder rule (4a) and the declared plant (4b). Its one
  advantage (7 citers to move against 18) does not outweigh moving an earlier, verbatim-recorded
  ruling to make room for a later, formulated one.

### RECOMMENDATION: option 1′, with the H37 master logged as its own row

**Per pair, the owner that is right:**

| Constant | Right owner | Correction |
|---|---|---|
| `CHART_WINDOW_DAYS`, `WINDOW_DAYS` (28) | ledger addendum 257 (RATIFIED, Hussain "confirm") | cite 257; the code's figure stands |
| `MOVER_RATE` (3/day) | addendum 223: Hussain's ruled criterion, the ledger's count | cite 223 and say whose the 3 is |
| `AMBIGUITY_FLOOR` (0.10) | none: chosen a priori (9836fa79) | say so; H19's 0.20 named |
| `MINTRL_CONFIDENCE`, `DRAWDOWN_CONFIDENCE` (0.95), `SIZE_MAX` (0.05) | Bailey & López de Prado's chosen level, adopted (primary source, A) | cite the source; R-CL-16 named as carrying no level |
| the haircut | its own id, **R-EST-16**, registered | register; move every citer; alias kept |

**Why, from steps 1 and 2 only.** (1) It changes no figure, so nothing in a decision path moves
and no settled ruling is re-opened (the 28-day ruling is affirmed, not re-derived). (2) It makes
every citation followable to a record that holds the figure, which is the gap. (3) It is the only
option that does not write words into a ruling that no ruling holds. (4) It closes the haircut's
collision by the register's own forward-alias precedent rather than by moving the first holder.

**What would change the recommendation.** If the shipped scanner still reads any corrected
comment as UNBACKED, the wording is wrong and is fixed before the build (not the scanner: R3
forbids changing the check to suit the build). If a haircut citer is left on R-EST-9 after the
edit, the build is incomplete. If a ledger or chat record turns up ruling 0.10, 0.95 or the count
3 by those numbers, that pair moves to "ruled, cite the record". Step 4 tests the first two on the
shipped scanner over copies of the eight shipped files.

**Provisional.** This is self-resolved under the 2026-12-01 route; it goes to amos-assistant with
its break-test for Hussain's confirm. On a "no" for any pair, that pair's comment is restored and
the register entry stays; nothing else depends on it.

## 4. Pre-registration of the step-4 gate (committed BEFORE `scripts/mc_cl106_cited_owners.py` exists; 2026-12-02, session A1)

**The question.** Does recommendation 1′, worded exactly as below, read clean on the SHIPPED
detector, change no figure, and leave no haircut citer on R-EST-9 — while the same path still
alarms on the faults it is meant to catch?

**The path.** `adaptive_apex/health/cited_values.py` as shipped: `pairs_in` with an `Owners` built
exactly as `scan` builds it (the register, `amos_health_checker_v10.yaml`, the vault, the ledger),
and `misnamed_in` with the register dict `scan_misnamed` builds. The gate reads the seven shipped
files and the haircut citers from the tree at its run, applies each replacement IN MEMORY (no
file is written), and scans the edited text. A replacement whose old text is not found exactly
once is a gate error, not a pass.

**The wordings (W1-W7), fixed here; the gate carries them verbatim.**

- W1 `double_loop.py`, the block above `AMBIGUITY_FLOOR`:
  `#: Ambiguity floor for asking the owner: if a weighted-sum goal's ambiguity` /
  `#: exceeds 0.10 the checker refuses to optimise and asks. CHOSEN A PRIORI by` /
  `#: the health checker v8 build (9836fa79, 2026-09-09); no ruling sets it. The` /
  `#: H19 block measured an ambiguity of 0.20 for weighted sums and states no` /
  `#: threshold (CL-106, R-CL106-1, provisional).`
- W2 `closure_chain.py`: `#: The window of the H33 recurrence escalation, 28 days: RATIFIED in ledger` /
  `#: addendum 257 (Hussain, "confirm", on "the SAME 3-in-28-day escalation every` /
  `#: other class uses"). The H33 block in the master states no window (CL-106).`
- W3 `gap_escalation.py`: `#: The window of the H33 recurrence escalation, 28 days: RATIFIED in ledger` /
  `#: addendum 257 (Hussain, "confirm", "3-in-28-day"); the H33 block states none (CL-106).`
- W4 `tablesim.py`, the inline comment of `MOVER_RATE`: `# qualifying moves/day: addendum 223
  mechanised Hussain's criterion "top gainers of the day" as top 3 per UTC day (CL-106)`
- W5 `deflated_sharpe.py`, the R1 paragraph above `MINTRL_CONFIDENCE`:
  `#: R1 — BASIS: **primary source cited.** Bailey & López de Prado (2012), "The` /
  `#: Sharpe Ratio Efficient Frontier", state MinTRL "subject to a confidence level` /
  `#: of 95%": the level is their choice, adopted here, and the drawdown stop-out` /
  `#: quantile uses the same level. Picking a different one here would put two` /
  `#: confidence levels in one gate. *(Corrected 2026-12-02, CL-106 / R-CL106-1,` /
  `#: provisional: this comment quoted R-CL-16 as stating the level; the register` /
  `#: text of R-CL-16 states none.)*`
- W6 `drawdown_limit.py`, the R1 paragraph above `DRAWDOWN_CONFIDENCE`:
  `#: R1 — BASIS: **primary source cited.** The 95% of Bailey & López de Prado` /
  `#: (2012, 2014), adopted, the same level as MinTRL's. *(Corrected 2026-12-02,` /
  `#: CL-106 / R-CL106-1, provisional: this comment quoted R-CL-16 as stating the` /
  `#: level; the register text of R-CL-16 states none.)*`
- W7 `mc_cl199_forward_stopout.py`, the inline comment of `SIZE_MAX`: `# criterion S: 1 - 0.95,
  the drawdown limit's confidence (Bailey & López de Prado's 95%, adopted; CL-106)`
- **H (the haircut):** in `adaptive_apex/runtime/regime_forecast.py`, `scripts/cross_asset_loop.py`,
  `scripts/regime_loop.py`, `tests/test_forecast_haircut.py` and `tests/test_f11_regime_modules.py`,
  every `R-EST-9` becomes `R-EST-16`; the titled line becomes
  `#: **R-EST-16 — THE CALIBRATION HAIRCUT. Ruled by Hussain, 2026-08-25.** (Titled R-EST-9 in` /
  `#: ledger addendum 82; the register's R-EST-9 is the 2026-08-14 oracle ruling.)`
  and the register dict gains R-EST-16 with the text *"The exit monitor's probability is shrunk
  toward a base rate before it is allowed to move a regime forecast: p_adj = base + 0.5 * (p_raw -
  base)"* and a basis naming *"the calibration haircut, titled R-EST-9 in ledger addendum 82"*.
  Left on R-EST-9 by design, as history of CL-106 or of addendum 82 under the alias:
  `scripts/mc_cited_values.py`, `scripts/mc_f11_regime_modules.py`, `cited_values.py`,
  `detector_changes.py`, `id_registry.py`, and the detector's own test fixtures.

**Hypotheses, each with its number fixed now.**

- **H1.** With W1-W7 applied, the shipped detector reads **0** UNBACKED among the seven pairs, and
  **0** new UNBACKED anywhere in the seven edited files.
- **H2.** Every constant's value, read by AST before and after, is **unchanged** (7 of 7).
- **H3.** With H applied, `misnamed_in` over the five edited files reads **0**, and the count of
  `R-EST-9` tokens left in those five files is **0**.
- **H4 (no collateral).** Every `R-EST-9` line outside the five files (the oracle's citers in the
  register, `declared_plants.py` and `tests/test_regime_filter.py`, and the history left by
  design) is untouched: **24** lines before and after, of 37 in `adaptive_apex`, `scripts`, `tools`
  and `tests`, the five files holding the other 13.

**Plants, on the same path (RED must be seen, or the gate is void).**

- **P1.** The ORIGINAL seven comment texts, scanned the same way: **7 of 7** read UNBACKED.
- **P2.** W1 with one clause planted back, *"H19's threshold, reused: 0.10"*: reads UNBACKED.
- **P3.** The haircut's original title against a register WITHOUT R-EST-16: `misnamed_in` reads
  **1**.
- **P4.** H applied to all but one citer (the gate drops the seed-chosen one): H3's count reads
  **1**, not 0.

The healthy twins are W1-W7 and H as worded; they differ from P1-P4 only by the correction.

**Seeds.** The gate is deterministic in its verdict; the seed orders the files and chooses P4's
dropped citer, so a verdict that depended on order would show. Fixed seeds **106** and
**20261202**; one fresh seed, the run day as an integer, chosen at the run.

**Decision rule.** All four plants RED and H1-H4 holding on every seed: build 1′ exactly as
worded. Any plant not RED: the gate is void and is fixed before anything is read. H1 failing on a
wording: that wording is revised by a dated amendment to this pre-registration and the gate re-run
before the build; the detector is never changed to suit the wording (R3). H3 or H4 failing: the
citer list is wrong and is corrected the same way.

**R1, every number above.** 0, 7 and 1 are counts the hypotheses require exactly; 24 and 37 are
measured on this tree (the per-file count `git grep -c -w R-EST-9` at 71c3c652). The seeds are
chosen a priori (the row number and today's date).

### Pre-registration amended (2026-12-02, session A1), before the gate exists

H3 as written at 51d20350 contradicts H's own wording: the alias line H prescribes, *"(Titled
R-EST-9 in ledger addendum 82; the register's R-EST-9 is the 2026-08-14 oracle ruling.)"*, carries
two `R-EST-9` tokens on purpose. **H3 now reads:** with H applied, `misnamed_in` over the five
files reads **0**, and every `R-EST-9` token left in them is on that one alias line: **2** tokens,
**1** line. P4's expected count becomes **3** tokens (the alias line's 2 plus the dropped citer's
1). Nothing else changes; no gate code exists yet.

### Pre-registration amended a second time (2026-12-02, session A1), before the gate is committed

A smoke run of the uncommitted gate on seed 106 (verdict VOID, disclosed here and in the results)
showed the first amendment was itself wrong: H's alias sentence spans TWO lines, the title line
ending *"(Titled R-EST-9 in"* and the continuation line. **H3 now reads:** 0 misnamed, and every
`R-EST-9` token left in the five files is in that alias sentence: **2** tokens on **2** lines (the
title line and the continuation). P4 still expects **3** tokens. Two gate defects the same run
showed are fixed in the gate before its commit and change no hypothesis: H4 counted the gate's own
file (it now excludes itself), and P2's planted clause sat beside W1's "CHOSEN A PRIORI", which the
detector correctly reads as a stated basis; the plant now goes at the end of the block, more than
100 characters from it, where only the plant can be read.

### Pre-registration amended a third time (2026-12-02, session A1): run 1 VOID, gate r2

**Run 1** (`scripts/mc_cl106_cited_owners.py` at c1bed4b5, record `artifacts/mc_cl106/run1.json`)
read **VOID** on every seed: P1, P3 and P4 RED as required, **P2 not RED**. H1-H4 all held, but a
VOID run is not read for its hypotheses, by the decision rule. Two defects of the gate, not of the
recommendation:

- **P2 cannot be planted in W1.** W1 itself carries the honest clause *"The H19 block measured an
  ambiguity of 0.20"*, and the detector exempts any claim within 100 characters (`CLAIM_REACH`) of
  a basis word, `measured` among them. Every place in W1's five lines is within reach of either
  "A PRIORI" or "measured". This is the detector's rule working as built, and it is also a stated
  limit of it: a false claim written beside any basis word is not read. Named in the results.
- **The fresh seed equalled a fixed one.** "The run day" on 2026-12-02 is 20261202, already fixed.

**Gate r2** (`scripts/mc_cl106_cited_owners_r2.py`, to be committed alone after this amendment)
is r1 with two changes only: **P2** now appends `#: R-CL-16's level, reused: 0.95.` to the end of
W5's block in `deflated_sharpe.py`, where no basis word is within reach, and must read
`MINTRL_CONFIDENCE` UNBACKED; the **fresh seed** is `int("c1bed4b5", 16)`, the r1 gate's commit,
chosen a priori. Hypotheses, the other plants, the wordings and the decision rule are unchanged.

## 5. Step 4 results against the pre-registration at 51d20350, as amended at 59b19a18, ff581482 and cba30446 (2026-12-02, session A1)

**Runs, all disclosed.** (1) One smoke run of the uncommitted r1 gate, seed 106, VOID: it found
the H3 wording error and two gate defects, all fixed before r1's commit by the second amendment.
(2) Run 1, r1 at c1bed4b5, `artifacts/mc_cl106/run1.json`: **VOID** on every seed (P2 not RED;
third amendment). (3) Run 2, gate r2 at 0d5babe7, `artifacts/mc_cl106/run2_r2.json`, seeds 106,
20261202 and fresh 3250508981 (`int("c1bed4b5", 16)`): **GREEN on every seed.** No other run was
made.

| | Pre-registered | Run 2, each of three seeds |
|---|---|---|
| P1 original seven read UNBACKED | 7 of 7 (RED) | 7 of 7 |
| P2 residual R-CL-16 claim in W5 | UNBACKED (RED) | UNBACKED |
| P3 original title, no R-EST-16 | 1 misnamed (RED) | 1 |
| P4 one citer dropped | 3 tokens (RED) | 3 (dropped: a runtime note string, a loop label, a docstring line, by seed) |
| H1 UNBACKED after W1-W7 | 0 | 0 |
| H2 values unchanged | 7 of 7 | 7 of 7 |
| H3 misnamed / tokens / lines left | 0 / 2 / 2 | 0 / 2 / 2 |
| H4 R-EST-9 lines elsewhere | 24 before and after | 24 and 24 |

*Dated note, 2026-12-02, same session, form only:* the gates run are `scripts/mc_cl106_cited_owners.py` (r1, run 1, VOID) and `scripts/mc_cl106_cited_owners_r2.py` (r2, run 2, GREEN). The pre-registration's other `mc_` paths are files the haircut move leaves untouched, not gates; named here because `tools/ask_readiness.py` reads as gates the paths both sections name. No figure, hypothesis or verdict changed.

**The decision rule, applied.** All four plants RED and H1-H4 held on every seed: **build 1′
exactly as worded.** The recommendation of step 3 stands unchanged.

**What the runs showed beyond the hypotheses.** Run 1's VOID is a finding about the detector, not
the recommendation: a false claim written within 100 characters of ANY basis word (`measured`,
`a priori`, `at least`, …) is not read, so a comment that states one honest basis can carry a
dishonest second one unseen. It is the detector's `CLAIM_REACH`, chosen a priori in addendum 594
and stated there; this note does not change it (R3), and names it for whoever next tunes the
detector.

**Did the simulation miss a scenario the research covered?** Wen et al.'s commonest failure, a
citer left behind, is P4 and H3, over every citer by seed. Tan et al.'s "bad comment" is P1. The
case no source covers, an owner-citing comment, is the whole gate. Not covered: a ruling given
only in chat and never written down (limit 1a), which no gate over our records can test.

**The seven checks, after the run.** Reused holdout, hindsight labels, small N, cost differences:
not engaged (no figure, no data split). Uncounted trials: all three runs reported. A settled
ruling re-opened: none; the 28-day ruling is affirmed and cited. An existing module duplicated:
none; the build edits comments and registers one ruling in the existing register.

**Agreement:** the three legs agree that the code's figures stand and its citations are what is
wrong. The code (step 1) shows four citations with no record behind them and three that cite the
wrong record; the ledger shows two rulings (addenda 257 and 223) the owners' blocks never absorbed;
the research (Bailey & López de Prado) gives the 0.95s an A-graded basis of their own. They
DISAGREE in one place: Parnas & Clements would have the governing document amended to match, and
for the H37 master that is right, so the stale H37 block is logged as its own row rather than left.
