# R-CL881-1 — who writes the break-test lens record, or does the lens go

F231-BREAKTEST-LENS-UNWRITTEN, row CL-881. Session A12, worktree wt-A12,
2026-12-02. Dispatched from batch B-2026-12-02; under amos-assistant's
correction of 2026-12-02 (*"a ruling never parks a build"*) the four steps are
run here, the recommendation is built PROVISIONAL, and it goes to the
assistant with its break-test. One commit per step.

**Four-step: step 3 of 4**

## The question

CL-881 (vault `05-build/open-items.md`), its ruling cell verbatim: *"should
FIX_DRILL step 14 require each build to register its break test through
breaktest_record.record (prescribe before, performed after, caught when
found)? Recommendation: yes, prescription and performance at step 14, catches
by whoever finds a fault later; the alternative is withdrawing the lens to the
fixed list, which X24's own threshold note allows"*.

What is not in question: X24 is RATIFIED (addendum 602) and its thresholds
(skim 0.06, misclassification 0.20, `config/delegation_interval.yaml`
`break_test_lens`) are measured crossovers; §25's order rule as built in
`adaptive_apex/research/breaktest_record.py` `check_order`; the floor of 30;
`HC.governance.lens_record` as the reader (F193 / CL-781).

## 1. Step 1 — each option broken alone on the stores

### The options

- **K — keep.** Change nothing; the receipt reads UNMEASURED.
- **W — withdraw the lens to the fixed list** (X24's `threshold_note`: *"above
  the misclassification threshold the lens is worse than the fixed list and is
  withdrawn"*).
- **A — the row's own recommendation:** step 14 requires PRESCRIBED before
  and PERFORMED after through `breaktest_record.record`; CAUGHT by whoever
  later finds a fault.
- **T — A, enforced by a tool:** `fix_loop.py prove` (or `safe_commit` for a
  build) refuses a build whose row has no PRESCRIBED and PERFORMED pair.
- **B — backfill** the record from the break tests already written in
  research notes since 2026-10-06.

### The measurement

`research/measure_r_cl881_1_options.py`, read-only, run 2026-12-02 on the live
record `data/research/break_tests.jsonl`, this tree's git history of
`research/`, `FIX_DRILL.md` and the vault register (measured on this tree,
derived from data):

| # | Measured | Value |
|---|---|---|
| M1 | rows in the record, tests, kinds | 19 rows, 3 tests (X07-EFFN, R4-LENS-ROUTE, R9-RUNTIME-REACH), 3 prescribed / 3 performed / 13 caught, seq 1..19, all one session on 2026-10-06 (addendum under 74470: *"the §25 record's first three real uses"*) |
| M1 | the two rates | skim UNMEASURED, 19 of 30 items (0 skipped); misclassification UNMEASURED, 13 of 30 found faults (0 outside the prescription) |
| M1 | to each floor | about 1.7 more tests (6.33 items a test) to the skim floor; 17 more found faults to the misclassification floor |
| M1b | CAUGHT rows whose catcher the same test PERFORMED | **13 of 13** |
| M2 | research notes first committed after 2026-10-06 | 628 |
| M2 | of those, naming a break test | 487 (Oct 162, Nov 314, Dec 11) |
| M2 | of those, naming 3 or more of the SEVEN pre-adoption items (addendum 411) | 351 |
| M2 | of those, naming 2 or more of the lens's 12 items (X24) | **0** |
| M2 | of those, naming a claim type | 1 |
| M3 | FIX_DRILL step 14's cell | the seven items 7 of 7; the lens's items 0 of 12; no `breaktest_record`; no claim type |
| M3 | items the two lists share by wording | none |
| M4 | door fault rows CL-100 onward | 924; 274 name a causing build or a regression; 102 name what found or caught them |

A positive search backs M2's zero: `grep -il` for three of the four universal
items (*"vary the world size"*, *"attack the check's own claim"*, *"include
files I did not write"*) over every `research/*.md` returns no file, while
*"reused holdout"* returns 385.

**The finding that reframes the row.** The record is not unwritten because
builders skip registering a lens they use. **The lens is not used.** Every
break test this estate has run since the lens was ratified — 487 of them —
ran the drill's SEVEN pre-adoption items (reused holdout, hindsight labels,
small N per cell, uncounted trials, cost differences, a settled ruling it
re-opens, an existing module it duplicates), which is what FIX_DRILL step 14
prescribes. X24's lens prescribes a different, claim-typed list of 12 items
that share no item with the seven. The two lists grade different things: the
seven test a PROPOSAL's evidence before adoption; the lens tests a CLAIM by its
type (BUILD, ABSENCE, DOCUMENT, RULING, DEFECT). Both are called "break test".
The row names the record's silence; the gap under it is that the ratified lens
was never joined to the drill step that runs break tests.

**The second finding.** All 13 CAUGHT rows record a fault the break test
itself caught, by an item it performed (M1b, 13 of 13). A catch of that kind
can never fall outside the prescription, so it can only lower the
misclassification rate. Misclassification is only measurable from a fault
found LATER by something the prescription did not contain — the clause
`breaktest_record`'s docstring names (*"written only when a fault is later
found, naming what ACTUALLY caught it"*). The record's 13 are all the other
kind.

### Each option broken

- **K breaks** on M1 and M2: the record has not grown in 57 days while 487
  break tests ran; a ratified policy no one follows is reported nightly as
  merely UNMEASURED, which reads as "waiting for data" when the truth is
  "not practised". K keeps a receipt that misdescribes the estate.
- **W breaks** on M2 and M3: the fixed list X24 falls back to is the same 12
  items (4 universal + 8 by claim, `delegation_interval.yaml`), and 0 of 487
  notes name 2 of them. Withdrawing the lens to the fixed list changes no
  break test anyone runs; it swaps one unpractised list for a longer
  unpractised one, and it rests on no measurement either (the lens has 0
  misclassified of 13, the only reading there is).
- **A breaks** three ways. (i) M3: step 14 prescribes the seven; A as worded
  would have builders register the lens's items for a break test that runs
  the seven, so PERFORMED would record items not performed, or each build
  carries two lists (about 6.3 + 7 items). (ii) M1b: if builders also write
  the catches their own test made, the misclassification count fills with
  rows that cannot be misclassified, reaches 30 within about four builds and
  reads 0.0%, GREEN, by construction, not measurement. (iii) PERFORMED is the
  builder's own account; `breaktest_record`'s docstring cites the
  scalable-oversight line that *"an agent's account of its own compliance is
  exactly what oversight must not rely on"*, and A makes the skim rate
  exactly that account.
- **T breaks** on A's three breaks, enforced: it makes every build write
  self-reported rows of the wrong list, faster. And `prove` runs on rows;
  of the 487 notes most are research-only or rulings, which `prove` never
  sees, so T's floor counts builds only.
- **B breaks** on §25 and M2: every row would be a prescription written after
  its result was known, which `check_order`'s rule and §25 refuse; and there
  is nothing to backfill, since 0 notes name the lens's items.

### Left open for the sources

1. Does the literature support a claim-typed (risk-based) checklist over a
   fixed one, and does it say how compliance with a checklist should be
   measured — self-report or observation?
2. Should checklist compliance be measured by the person who performs it?
   (the contrary position: self-report audits are common and cheap)
3. Is "two checklists for one step" a known failure (checklist fatigue,
   length), and what length does the literature support?
4. Does measuring a miss rate only from faults found later (a lower bound)
   carry a known bias, and how is it handled (capture-recapture,
   escape-rate in software inspection)?

## 2. Step 2 — graded sources, full text, at each break

Fetched 2026-12-02 by a research-leg agent; full text was read through the
Europe PMC REST API and HTML pages only. Quotes are verbatim fragments (the
fetch tool caps a quote near 125 characters). Grades are addendum 411's scale;
a peer-reviewed single study is not graded A, which needs replication.

| Grade | Source | Read | What it bears on |
|---|---|---|---|
| A | Treadwell, Lucas & Tsou 2014, "Surgical checklists: a systematic review of impacts and implementation", BMJ Qual Saf 23:299 (PMC3963558) | full text, first ~100k characters | Q1 tailoring; Q2 completion vs performance |
| A | Hrisos et al. 2009, "Are there valid proxy measures of clinical behaviour? A systematic review", Implement Sci 4:37 (PMC2713194) | full text, first ~100k characters | Q2, both ways |
| A | Hagel et al. 2015, ICHE 36:957, with Bruchez et al. 2020, Infect Prev Pract (PMC8336140), the same direction replicated | full text | Q2: an observer inflates the rate |
| E | Salgado, Barber & Danic 2019, "Objective Assessment of Checklist Fidelity Using Digital Audio Recording", J Patient Saf (PMC6727909); peer-reviewed, single site | full text | Q2: self-completed vs artefact audit |
| E | Fridrich, Imhof & Schwappach 2021, J Patient Saf 17:217 (PMC7984757); peer-reviewed, descriptive | full text | Q1 length |
| E | Ancker et al. 2017, BMC Med Inform Decis Mak 17:36 (PMC5387195); peer-reviewed single cohort, an analogue (alerts) | full text | Q4 against adding |
| E | Timm-Holzer et al. 2023, Front Psychol (PMC10338924); peer-reviewed pre-post, unblinded | full text | Q4 for adding (the contrary source) |
| C | UMD ESEG project page (Shull 1998), second-hand from Porter, Votta & Basili 1995 | full text of the page | Q1 scenario vs checklist reading |
| C | Bobukh 2014, Microsoft Research blog, "Estimating Hidden Bug Count"; sells nothing, measures nothing | full text | Q3 |
| C | Datt 2024, letter (PMC10941831) | full text | Q1 fatigue, opinion |

NOT USED, identified but not read in full text (403, PDF unreadable, or
abstract or snippet only): Haynes 2009 and Urbach 2014 (NEJM); Basili et al.
1996 (PBR); Regnell, Runeson & Thelin 2000; Lanubile & Visaggio ISERN-00-08;
Briand et al. ISERN-97-22; Eick et al. 1992; Petersson et al. 2004; Leszak,
Perry & Stoll; Gonçalves et al. 2022; Levy et al. 2012 and van Klei 2012 as
primaries (Levy is used only as Treadwell quotes it). Abstract-only, NOT USED.

### At the breaks of A and T: is a builder's own PERFORMED a measurement?

The strongest finding, and it points one way. Salgado (E, single site):
*"Properly communicated checklists were correctly performed 74% of the time as
measured by the audio audit."* and *"This was significantly lower than the
self-completed paper checklist audit of 96.8% (P < 0.001)."* Treadwell (A),
quoting Levy: *"Although electronic medical record reported 100% compliance,
only 4/172 cases completed more than 7 out of 13 checkpoints"*; and in its own
words: *"while compliance with checklist use was high, the checklists were
often left incomplete."* Hrisos (A): *"clinicians tended to over-report their
behaviour on some items compared to audio-recording."*

The other way, from the same review: Hrisos reports Gerbert 1988, *"a kappa
coefficient of 0.67 for the level of concordance between clinician
self-report during interview and video-recording"*: self-report is not
worthless, it is biased upward. And Hagel and Bruchez (A, replicated in
direction) cut against the obvious repair of an overt observer: *"Healthcare
workers performed 8 HHEs per hour when not under observation compared with 21
HHEs per hour during observation."* The measured alternatives were an
ARTEFACT (an audio record) or covert observation, not a watcher.

Bearing: A's skim rate as worded is self-completed, the kind measured at
96.8% against a performed 74%. Our own store already reads 0 skipped of 19.
An item counted as performed only where the note carries its artefact (a
command and its output, a file and line, a commit) is the audio-audit form.

### At the break of W: is a claim-typed list better than a fixed one?

Weak support only. The UMD page (C, second-hand from a peer-reviewed study
replicated twice on students): *"the defect-based readers performed better
than ad hoc and checklist readers with an improvement of 35%"*, and
*"checklist reading was no more effective than ad hoc reading"*. Treadwell (A)
records tailoring as the WHO's own practice, *"checklists were tailored and
implemented differently for a wide variety of contexts"*, but compares no
tailored and fixed arms. The contrary PBR replications (Regnell 2000,
Lanubile & Visaggio) could not be read: NOT USED. No source here overturns
X24's own measurement (`scripts/mc_breaktest_lens.py`, 34 real faults,
grade D), so W has no external ground either.

### At the break of A (two lists for one step): does a second list degrade the first?

Both ways, each grade E. Ancker (analogue): *"With every additional BPA per
encounter, the likelihood a clinician would accept any BPA dropped by 30%"*.
Timm-Holzer, the contrary: *"the introduction of the StOP?-protocol did have
positive effects on the completeness of the TTO"*, with its own limitation,
*"participants and observers were aware of the intervention"*. Length: the
only measured lengths are descriptive (Fridrich: *"a median of 34.5 items in
total (range, 15–76)"*); the fatigue claim is opinion (Datt, C). Nothing
read settles whether 7 + about 6 items at one step is too many.

### At the break of M1b: is a miss rate over later-found faults a lower bound?

No read source states it; the capture-recapture primaries (Eick, Briand,
Petersson) were not readable and are NOT USED. Bobukh (C) gives only the
independence condition: *"If these processes are independent, then it does
not matter whether External Researchers are looking for already known or yet
unknown bugs."* The lower-bound statement in `breaktest_record` stays our own
reasoning, not a sourced one. No source was found on attributing an escaped
defect to the item that should have caught it.

### After the sources, by option

- K: no source defends a measure nobody records; unchanged.
- W: no source read shows a fixed list beats a tailored one; W still rests
  on nothing measured.
- A as worded: the self-report break is now sourced (A and E, one direction);
  the two-lists break is unsettled (E both ways).
- T: inherits A's self-report break, enforced.
- B: §25 refuses it; no source bears.
- Open for the recommendation: PERFORMED read from the note's artefacts
  rather than asserted, and CAUGHT kept to faults found later, as the
  module's own docstring defines it.

## 3. Step 3 — refine, and the recommendation

### Found while refining (read on this tree, 2026-12-02)

- **A would raise a false withdrawal within two builds.** The lens is
  justified only ABOVE 6% skim (`delegation_interval.yaml`; below it *"the
  FIXED list is better"*). The store reads 0 skipped of 19. Under A, a
  builder reporting every item performed (the self-completed form, 96.8% in
  Salgado) adds about 6.3 items a build, so the skim floor of 30 is reached
  at about two builds and `HC.governance.lens_record` reads AMBER, *"the
  record says the fixed list is better than the lens"*, from self-report
  alone (`adaptive_apex/health/lens_record.py` `reading_for`).
- **A would also read the misclassification limit GREEN by construction.**
  The 13 in-test catches average 4.3 a test; at that pace the found-fault
  floor of 30 is reached in about four builds, at 0.0%, because a catch by a
  performed item is never outside the prescription (M1b, 13 of 13).
- **`breaktest_record`'s own docstring already defines CAUGHT as a later
  find**: *"written only when a fault is later found, naming what ACTUALLY
  caught it."* The 13 rows are the other kind. Separating them follows the
  module's stated definition; it changes neither threshold nor floor.

### Dropped, with the step that dropped them

- **K** (step 1): the receipt misdescribes an unpractised policy as waiting
  for data.
- **W** (steps 1 and 2): the fixed list is the same 12 items, equally
  unpractised; no source read shows a fixed list beats a tailored one; it
  would re-open X24 on no measurement (pre-adoption item: a settled ruling it
  re-opens).
- **A as worded** (steps 1, 2 and above): self-reported PERFORMED is the
  form the sources measure as overstated, and it would fire a false AMBER;
  in-test catches would read the 20% limit GREEN by construction.
- **B** (step 1): §25 refuses it, and there is nothing to backfill.

### Kept, and what refining them found

- **T** survives only as the enforcement half of J below: enforcing A's rows
  enforces the defects; enforcing J's rows does not.
- **J — join the lens to step 14, read PERFORMED from the note's artefacts,
  keep CAUGHT to later finds.** Built from A, with each break repaired:
  1. Step 14 (a dated addition to `FIX_DRILL.md`, never a rewrite): the
     seven pre-adoption items stay as ruled (addendum 411); the build ALSO
     names its claim type and runs the lens's items for that type
     (X24, ratified). The two lists grade different objects (a proposal's
     evidence; a claim by its type) and share no item (M3), so neither
     replaces the other.
  2. PRESCRIBED is written by a tool from the claim type BEFORE the break
     test, through `breaktest_record.record` (the §25 order check).
  3. PERFORMED is NOT asserted. The tool reads the note's break-test
     section and counts an item performed only where its line carries an
     artefact (a command, a file and line, or a commit). An item with no
     artefact counts as skipped. This is the audio-audit form (Salgado; the
     direction replicated in Treadwell and Hrisos), not the self-completed
     one.
  4. CAUGHT rows carry where the catch was made: `found: in_test` or
     `found: later`. The misclassification rate counts only `later` (the
     docstring's definition); in-test catches are reported beside it. Rows
     with no field (the 13) read as in-test, since every one was written in
     its test's own seq run. A later find is written by whoever finds it,
     through the same tool, naming the test id and the catcher.
  5. `fix_loop.py prove` reports whether the row registered a break test.
     While PROVISIONAL it WARNS and does not refuse (refusing would stop
     builds in flight on an unconfirmed rule); the nightly receipt adds the
     share of proved builds since the dated addition that registered one,
     so an unwritten record is visible as a coverage figure rather than as
     a bare UNMEASURED. Refusal is the end state on Hussain's confirm and is
     one switch.

  What J does that the check does not require (R3): the check asks only that
  the store grow; J makes what grows a measurement (artefact-read skim,
  later-only misclassification) and makes non-registration visible.

### Pre-adoption checklist on J (addendum 411)

- reused holdout: none; no fitted figure.
- hindsight labels: the 13 legacy rows are labelled in-test by the seq-run
  fact (M1), not by opinion; stated.
- small N per cell: items within one test are correlated, so 30 items from
  about five tests is fewer than 30 independent observations; the floor is
  ruled and unchanged, the correlation is declared in the receipt.
- uncounted trials: none.
- cost differences: about 6 more items a build at step 14 (4 universal + 1
  to 3 by type); whether that degrades the seven is unsettled in the sources
  (Ancker vs Timm-Holzer) and is exactly what the artefact-read skim will
  measure.
- a settled ruling it re-opens: none; X24's lens, thresholds and floor stand,
  and addendum 411's seven stand.
- an existing module it duplicates: none; it writes through
  `breaktest_record.record`, is read by `lens_record`, and hooks
  `fix_loop.py prove`.

### The recommendation

**Recommend J**, built PROVISIONAL (prove warns; refusal on confirm). It
answers the ruling cell's question "yes" with two corrections the evidence
forces: PERFORMED is read from artefacts, not reported, and the
misclassification rate counts later finds only.

### The criteria's form, fixed now, before any prediction

The step-4 simulation scores A and J on the lens receipt's VERDICT against
the true verdict, per world and seed, never pooled:

* **V1, skim verdict:** the receipt's skim reading (AMBER below 6%, inside
  otherwise) matches the truth's.
* **V2, misclassification verdict:** the receipt's misclassification
  reading (AMBER above 20%) matches the truth's, or reads UNMEASURED.
* **V3, no false GREEN:** the receipt never reads the 20% limit as met when
  the truth exceeds it.

The thresholds of the criteria are set in the pre-registration with their
reasons, before the gate is written.

## 4. Step 4 — pre-registration

Written and committed BEFORE the gate exists and before any code. The gate
will be `scripts/mc_r_cl881_1_lens_record.py`, committed alone after this
section. It prints to stdout only and writes no file except a temporary store
per replication, inside a temporary directory it removes. Nothing in it may
differ from this section; where it must, the results say so and why.

**THE SHIPPED PATH.** Every reading is made by the shipped code:
`adaptive_apex/research/breaktest_record.py` `rates` over the rows a policy
writes, and `adaptive_apex/health/lens_record.py` `reading_for` over a
temporary store with the ratified thresholds (0.06, 0.20) passed as
`limits`. The gate does not re-implement either. J's rows carry
`found: "in_test"` or `found: "later"` on each CAUGHT row; A's rows carry no
such field. So the gate run on the code as it stands today reads J exactly as
it reads A, and J can meet V3 only once the build makes `rates` count later
finds alone. The results are read on the build.

**THE WORLD (grade E: a proxy of the estate's builds, not the estate).**
One replication is a run of N builds, N in {60, 200} (chosen a priori: 60 is
about the builds of two months at November's pace, M2 314 break-test notes in
the month, most not builds; 200 is a long run).

* **Claim type:** uniform over the five types; prescribed items = the
  shipped `prescribed_items(type)` (4 universal + 1 to 3).
* **True skim s** in {0.02, 0.10, 0.25}: each prescribed item is truly
  performed with probability 1 − s (chosen a priori to sit below, near and
  well above the 6% threshold).
* **Reporting, policy A (self-report):** a performed item is reported
  performed; a skipped item is reported performed with probability
  q = 0.877. Derived from data: Salgado (step 2) measured 96.8%
  self-completed against 74% performed, so a skipped item was reported
  done with probability (0.968 − 0.74) / (1 − 0.74) = 0.877.
* **Reporting, policy J (artefact read):** a skipped item is never counted
  performed (it has no artefact); a performed item is counted performed
  when its artefact is written, probability a in {1.0, 0.95} (chosen a
  priori: 1.0 a perfect note; 0.95 one artefact in twenty omitted).
* **In-test catches:** Poisson(4.33) a build (derived from data: M1, 13
  catches over 3 tests), each catcher a uniformly drawn performed item, so
  inside the prescription. A writes them as CAUGHT; J writes them as CAUGHT
  with `found: "in_test"`.
* **Later finds:** Poisson(λ) a build, λ in {0.3, 1.0} (chosen a priori; M4
  is context only: 274 of 924 door rows name a causing build, which bounds
  nothing per build). Each later find's catcher is outside the
  prescription with probability m in {0.05, 0.30} (chosen a priori: well
  inside and well outside the 20% limit), else a uniformly drawn prescribed
  item. A writes CAUGHT; J writes CAUGHT with `found: "later"`.
* **Seq:** threaded, one integer per row in write order (prescribed,
  performed, then catches), as `record` requires.

Every policy reads the SAME draws per build (common random numbers).

**TRUTH.** skim verdict: "fixed better" when s < 0.06, else "inside".
misclassification verdict: "worse" when m > 0.20, else "inside".

**THE READING.** From `reading_for`'s detail on the policy's store: the skim
verdict is "fixed better" when the detail says the fixed list is better,
UNMEASURED when skim reads UNMEASURED, else "inside"; the same for
misclassification ("worse" / UNMEASURED / "inside").

**SEEDS.** Fixed 881, 1881 and 20261202, plus one fresh seed through
`--seed`, which must not be a fixed one. R = 400 replications per world and
seed (chosen a priori: the standard error of a 90% share at 400 is 1.5
points; one reading takes about 0.03 s at N = 200, timed on one draw before
this section, so 1,000 would run about 95 minutes for three seeds).

**CRITERIA, for J, each per world (s, a, λ, m, N) and per seed, never
pooled:**

* **V1, skim verdict:** the reading matches the truth in at least 90% of
  replications (chosen a priori: the receipt is read nightly and acted on at
  the sitting; one wrong verdict in ten is the most a nightly reading should
  carry).
* **V2, misclassification verdict:** where the reading is measured, it
  matches the truth in at least 90% of those replications.
* **V3, no false GREEN:** in worlds with m = 0.30, the reading says
  "inside" in at most 5% of replications (chosen a priori: a false
  all-clear on the limit the lens's adoption rests on is the costly error).

**THE PLANTS (R24).**
* RED: A fails V3 in every world with m = 0.30 and λ = 0.3 (in-test catches
  swamp the later finds).
* RED: A fails V1 in every world with s = 0.25 (self-report reads below 6%).
* GREEN twin: J in the world s = 0.10, a = 1.0, λ = 1.0, m = 0.05, N = 200
  meets V1, V2 and V3 on every seed.

**THE DECISION RULE, stated now.** J stays the recommendation if it meets V3
in every world and seed, and meets V1 in at least every world where A meets
V1. If J fails V3 anywhere, the recommendation falls back to A's registration
with PERFORMED artefact-read but no misclassification reading (the limit
declared UNMEASURED by design), and the results say so. A V1 failure of J
that A shares is reported, not decisive.

**A PREDICTION, stated before the gate exists.** J meets V3 everywhere. J
FAILS V1 in the worlds s = 0.02 with a = 0.95: artefact omission adds about
(1 − s) × 0.05 ≈ 4.9 points to the read skim, so a true 2% reads about 6.9%,
above 6%, and the reading says "inside" when the truth is "fixed better". A
fails V1 at s = 0.10 and s = 0.25 (self-report reads about 1.2% and 3.1%).
J's V2 is UNMEASURED in most replications at λ = 0.3, N = 60 (about 18 later
finds, under the floor of 30).

**WHAT THIS DOES NOT TEST:** whether builders write artefacts honestly (an
artefact can be fabricated; a reader can check it, a simulation cannot);
whether about 6 more items at step 14 degrade the seven (the sources
disagree; the artefact-read skim is what will measure it); the lens's own
86.6% against 84.1% (X24's measurement, untouched).
