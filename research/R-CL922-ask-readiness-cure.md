# R-CL922 — the ask-readiness reader reads the step headings builders write, a rename has a cure at any time, and the reading reaches the builder at the first commit (F249-ASK-READINESS-UNREADABLE-NO-CURE: CL-922, CL-923, CL-938)

Session A6, worktree wt-A6, 2026-11-20. Built on a48124c7. The module is my own (F197 / CL-769, 8078a5a5).
Not a four-step ask: the three rows say "Needs a ruling: no" and no option here is a governance call
(classification below).

## Route (R4)

The defect claims, each with its file and quote:

- **CL-922.** `adaptive_apex/governance/ask_readiness.py`, its docstring: *"a false NOT READY costs the builder a
  heading rename"*; `judge`'s O1 text *"(UNREADABLE: name the step in its heading)"*; `introductions`, which dated a
  heading by the commit that first carried its words. Reproduced on this tree: `tools/ask_readiness.py
  research/R-F85-entitlement-and-what-waits-on-it.md` printed three O1 findings ending *"(UNREADABLE: name the step
  in its heading)"*, though the note's steps landed in order (684f238f, ceca0209, b22a8918, 17eba877, then the
  pre-registration b842dca5, the results 0c1ac625).
- **CL-923.** Same file: `_HEADING = re.compile(r"^(#{2,4})\s+(.*\S)\s*$")` reads levels 2 to 4 only; `classify`
  read *"pre-registration or results heading ... at level 2"* on the word alone. Reproduced: `--rev 871ab5ee` on
  research/R-CL910-section18-registration.md printed *"read: results 871ab5ee"*, the commit that added
  *"## 8. Sources for R-CL99-1 and R-CL99-5 (the effect size, and what an underpowered result may do)"*.
- **CL-938.** Same file, the finding *"UNREADABLE: no results heading (...); a note with no results has not reached
  step 4"*. Reproduced: research/R-CL803-2-kraken-tif-with-fees.md and research/R-CL932-nightly-smoke-budget-options.md
  both printed only that line, the first with its steps headed *"# STEP 2 —"* at level 1.

Step 2 of the routing answered (the failing thing's own docstring): the module's own stated asymmetry is the
claim that fails. Clause (a) applies: the docstring (a rename is the cost) and `introductions` (a rename is dated
at the rename) are two owners that contradict, and the contradiction is the finding.

## What exists (S3)

`tools/capability_inventory.py --check` was not needed to find the owner: the rows name the one module, which is
mine. What else reads step headings: `tools/r24_conformance.py` reads a note's SIMULATION leg (its own line form,
F236 / CL-888), not the four steps; `tools/assignments.py report` calls `ask_readiness.check`; nothing else
(`grep -rl ask_readiness` over adaptive_apex/, tools/, scripts/, tests/: id_registry.py, benchmark.py and
fold_clusters.py carry its fault ids only). A rename tracker exists nowhere in the estate; git's own (`git blame
-M/-C`) dates moved lines, not edited ones (source 3 below).

## Differential

1. **The classifier is too narrow** (CL-922 as A9 measured it): F85's headings name the step after the row id,
   *"## 7. CL-741, step 1 of the four steps"*. Evidence for: widening `_STEP_N` alone turns F85 READY. Evidence
   against it being the WHOLE gap: any form the reader does not foresee still has no cure after the results.
2. **The dating has no cure** (CL-922 as worded): a heading is dated by the commit that first carried its WORDS, so
   any rename re-dates the step. Evidence: A9's replay, renamed headings end *"(it landed after)"*. This holds
   whatever the classifier reads, so it is separate from 1.
3. **The reading reaches the builder too late** (CL-923's second half, CL-938): the check is run when the ask
   reaches the assistant, and its no-results message names the wrong cause. Evidence: R-CL803-2 and R-CL932 read
   identically though one has three steps read and the other none at the time A7 measured.
4. **The results test is too loose** (CL-923's first half): *"result"* anywhere in a level-2 heading. Separate
   locus: `classify`.

All four are real and independent; the build closes each, because closing 1 alone leaves 2's next instance with
no cure, and closing 2 alone leaves 3's builder finding out after the results.

## Gap (R3)

Missing: (i) a reading of the heading forms builders write (an id before the step, level 1); (ii) a dating that
survives a rename, so an unreadable heading has a cure at any time; (iii) a message that tells "nothing read" from
"not finished"; (iv) the reading at the commit that lands each step. Today, in their absence: a note whose steps
ran in order is held NOT READY with a stated remedy that cannot work after the results (F85, R-CL910), and a
builder who runs the check early is told "step 4 not reached" whether or not any step is read.

What the mechanism does that the check does not require: it dates a STEP by the words under its heading rather than
by the heading's words, so the reader stops depending on a label; it shows every re-dating in the verdict
(`renamed` fact) so the assistant sees it; and through the one commit route it prints, at the commit that lands a
research note's headings, each heading that names a step but is not read as one, and nothing when every step is read.

## Classification

Not money, a venue order, the universe or compliance; no §51/§46.3 amendment; no append-only rewrite; no external
send; no new number in a decision path (the classifier's rules are words, and the rename rule is "a run of heading
lines replaced one for one by heading lines, nothing else in the run", which has no threshold). The verdict still
refuses nothing (CL-769's stance, kept), and the commit route's new lines are PRINT-ONLY. R-CL769-1 (the three
strict readings, PROVISIONAL) is not re-opened: (a) a step whose heading does not name it is still UNREADABLE and
NOT READY; (b) and (c) are untouched.

## Pre-mortem

Assume this failed in a month. (1) A builder renames an unrelated early section (say "Route") to "Step 1" after the
fact and the reader dates it early: the reader reads form and order, never substance, as its LIMITS already say;
the `renamed` fact names the commit, so the assistant sees a late rename. (2) The id prefix reads a heading that is
not a step, e.g. a title "R-CL888 step 1 ..." : only headings that BEGIN with ids then "step k" are read, and the
corpus replay below lists every heading whose class changed. (3) A level-1 title is read as results: results and
pre-registration without "Step 4" are read only where the heading BEGINS with the word, and the corpus replay
names every level-1 heading classed. (4) Builders ignore a printed line: the line is printed by the route they
already use at the moment the heading lands, and only when something is wrong (the Google paper's warning about
noise, below); holding is still the assistant's act. How it would show: a four-step ask reaching the assistant
NOT READY with an "is not read as it" finding whose heading landed after this build. The measure is the
`assignments.py report` readings of the next asks.

## Sources, graded

Read for this build by a research-leg agent, the quotes from the fetched texts; grades on addendum 411's scale.

| # | Source | Depth | Grade | What it says, verbatim | Scope |
|---|---|---|---|---|---|
| 1 | Menzies, Nichols, Shull, Layman, "Are delayed issues harder to resolve? Revisiting cost-to-fix of defects throughout the lifecycle", Empirical Software Engineering 2017 (https://ar5iv.labs.arxiv.org/html/1609.04886) | full text (to ~100k of ~115k characters) | single peer-reviewed dataset, not replicated: short of A, used as the source that argues the other way | *"We found no evidence for the delayed issue effect"*; *"DIE is not some constant across all projects."*; *"We do not claim that our findings generalize beyond the projects using the TSP process."* | 171 TSP projects; effort, not whether a late fix is POSSIBLE |
| 2 | git-blame documentation (https://git-scm.com/docs/git-blame) | full text | primary specification (the 411 grades do not apply) | on -M: *"Detect moved or copied lines within a file."*; on -C: *"In addition to `-M`, detect lines moved or copied from other files that were modified in the same commit."* | moved or copied text only; no option carries an EDITED line's date |
| 3 | git-diff documentation (https://git-scm.com/docs/git-diff) | full text | primary specification | *"The default similarity index is 50%."* | whole-file renames |
| 4 | CommonMark 0.31.2 §4.2 ATX headings (https://spec.commonmark.org/0.31.2/) | full text of §4.2 | primary specification | an ATX heading opens with *"1–6 unescaped `#` characters"* | ATX only |
| B | Distefano, Fähndrich, Logozzo, O'Hearn, "Scaling Static Analyses at Facebook", CACM 62(8) 2019 (author's accepted manuscript, https://discovery.ucl.ac.uk/10084236/1/O%27Hearn%20AAM%20scaling-static-analysis-at-facebook.pdf) | full text, 10 pages | B: peer-reviewed venue, one company on its own tool, not replicated; Facebook sells nothing here but gains reputation and adoption for Infer (open source) | *"We assigned 20-30 issues to developers, and almost none of them were acted on."*; *"Next, we switched Infer on at diff time."*; *"the fix rate rocketed to over 70%"*; *"The same program analysis, with same false positive rate, had much greater impact when deployed at diff time."* | one before/after switch, not controlled; the batch arm is about 25 issues, and who received the finding changed with when |
| B | Sadowski, Aftandilian, Eagle, Miller-Cushon, Jaspan, "Lessons from Building Static Analysis Tools at Google", CACM 61(4) 2018 (https://6826.csail.mit.edu/2020/papers/google-analysis-cacm.pdf) | full text, 9 pages | B: as above, Google on its own tools (Tricorder, Error Prone) | *"the dashboard saw little use because a bug dashboard was outside the developers' usual workflow"*; *"Tricorder presents issues only when a developer is changing the code in question, before the change is committed"*; and, arguing the other way, *"not a warning, which the Clang team found Google developers ignored"*, *"the presence of effective false positives caused developers to lose confidence in the tool"* | simple code checks; click counts, not fix rates; no controlled timing comparison |
| 5 | Boehm & Basili 2001, "Software Defect Reduction Top 10 List", IEEE Computer 34(1) | ABSTRACT-ONLY (a search excerpt; the PDF did not render) | NOT USED | — | nothing here relies on it |

Every quote in the two B rows was matched by script against the PDFs downloaded again with curl
(11 of 12 found; the twelfth, a Sadowski sentence on "a justification for inaction", did not match the text and
is not used). Johnson et al., ICSE 2013, was reached only as a vendor's repost (PVS-Studio, which sells a static
analyser): NOT USED.

What the two B sources decide (let B shape, never decide). They agree that a finding shown in the developer's own
workflow, at the change, is acted on far more than one shown in a separate later report: that shaped the choice to
print through `tools/safe_commit.py`, the route every commit already takes, rather than leave the reading to a
tool run later. The Google paper also argues the other way, and that changed the build: a warning shown at the
right moment is still ignored when it is noisy. So the route prints ONLY when a heading names a step and is not
read as it, and stays silent on a healthy step commit and on every note with no step heading. That a commit-time
print gets acted on by THIS estate's sessions is not shown by either source; it is grade E, and the measure is in
the pre-mortem.

What the others decide. Source 1 argues against the usual "late is 100x dearer" claim, and it bears on the shape of the
cure: the build does not lean on cost escalation at all. Its reason for the early reading is that the late fix was
IMPOSSIBLE, not dearer: a held ask with no honest cure (CL-922's measurement). That is why the build gives a cure at
any time (the rename rule) AND the early reading, rather than only the early reading. Sources 2 and 3: git carries a
line's date only when its text moves intact; our rename rule is narrower than "any edit" and wider than git's, and
the difference is deliberate: a heading is the step's LABEL, the words under it are the step, and the rule carries
the date only when the words under the heading do not change in the run. Source 4: headings run to level 6, and the
reader now reads 1 to 4 (5 and 6 are not used in this corpus as step headings; see the measurement).

## Reconciliation

Code (what runs): the shipped reader dates by heading words, reads levels 2 to 4, and reads results on the word
anywhere at level 2. Vault (what was ruled): the four-step method (2026-11-14, -17, -18, -19) asks that each step be
its own commit, in order; nothing ruled says a heading's words are the record of when a step landed. Research: git
dates moved text, not edited labels (sources 2, 3). Where code and vault disagree, the cause is an UNBUILT INTENT in
my own build: CL-769's docstring states the cure (a rename) and the dating does not deliver it. The reconciled
reading: date a step by its words, read the heading only to know WHICH step it is.

## Measured on our stores

Measured on this tree, 2026-11-20 (derived from data: every committed `research/R-*.md` note's own git
history, read by `research/measure_cl922_heading_reading.py --shipped a48124c7 --json`; the shipped module read
from git at a48124c7, the candidate from the working tree; record
`artifacts/cl922_heading_reading/replay_2026-11-20.json`, about 17 minutes a run):

| | notes |
|---|---|
| notes with history | 565 |
| READY under both | 20 |
| NOT READY under both | 544 |
| **READY -> NOT READY** (a regression) | **0** |
| NOT READY -> READY | 1: research/R-F85-entitlement-and-what-waits-on-it.md, CL-922's own case, no finding left |
| finding text changed, verdict kept | 506 |
| headings classed differently at HEAD | 33 notes |

CL-938, measured: 465 notes said only *"UNREADABLE: no results heading ... has not reached step 4"*. Now 369 of them
say *"UNREADABLE: no heading opens any step"* (build notes and pre-method asks, where that is true) and 96 say
*"IN PROGRESS: read so far ..."* with each step's commit. One message covered both states; now each is named.

The 33 notes whose headings class differently, every change (the record lists each heading):
- read as steps for the first time: 4 level-1 "Step 2"/"STEP 2 —", 3 level-1 step 3, 1 level-1 step 1, 3 level-1
  pre-registrations ("# Pre-registration: role 4 ...", "# STEP 4 — PRE-REGISTRATION"), and F85's four level-2
  "CL-741, step k" headings;
- no longer read: 27 level-2 headings whose only "pre-registered" is inside parentheses ("Simulation
  (pre-registered)", "Benchmark (E, pre-registered)": build-note sections, not a pre-registration), and 3 level-2
  results: R-CL910's two "Sources for ... (... result ...)" (CL-923's case) and one "§3 The gate (results)". None of
  the 30 changes a verdict.

**An uncounted trial, counted.** The first candidate read results and pre-registration at level 2 only where the
heading BEGAN with the word. Its replay (same script, same 565 notes) also had 0 regressions and the one cure, but
dropped 97 level-2 headings the shipped reader was right on ("10. Simulation results (run after section 6 was
committed)", "The replay, as pre-registered (measured)"). It was replaced by the parentheses rule, which keeps them.

CL-923's counterfactual, re-read: R-CL910 stays NOT READY with one finding, *"O1: no step 2 landed after a step
1"*: its first commit (d275dcca) carries no heading naming step 1; its first step-1 heading is *"# Step 1 again"*
(c9af6bf4), after step 2. That reading is correct of the note as committed, and it has a cure now: rename the first
commit's top heading in a commit that changes headings only.

## Simulation

**Simulation leg (planted run):** tests/test_cl922_ask_readiness_cure.py

No figure or threshold moves; the policy that moves (which headings are read, and how a step is dated) is
replayed above on every research note's REAL history, which is the scenario set the research covers (A9's F85,
A15's R-CL910, A7's R-CL803 notes are all in it). The planted run: 17 tests collected; on the shipped module 11 fail
(every plant, plus twins that exercise the new behaviour: the late-rename twin, the fenced-code twin, the
in-progress twin, the quiet-reading twin) and 6 pass; on the build 17 pass. With CL-769's own 19 tests: 36 passed.
Each plant's shape is a row's measurement: F85's id-before-step (CL-922), R-CL910's "Sources for ... result" at
871ab5ee (CL-923), R-CL803-2's level-1 "# STEP 2 —" (CL-938).

## Break-test before adopting

- Reused holdout / hindsight labels: the corpus replay reads only committed history; the plant shapes were taken from
  the three rows' measurements before the code was written, and the replay is the held-out test of the whole corpus.
- Small N per cell: three notes produced the rows; the replay runs on all of them (counts above).
- Uncounted trials: two near-miss regexes were tried; the first flagged "What step 1 leaves for the later steps" on
  R-CL932 and was narrowed to "step k" followed by a separator, `of`, or the end. Both are recorded here.
- Cost differences: none (a reader, no venue).
- A settled ruling it re-opens: R-CL769-1 (a) is kept (an unnamed step is still UNREADABLE); the verdict still
  refuses nothing; the route's lines refuse nothing.
- An existing module it duplicates: none; `r24_conformance` reads a different leg; git has no edited-line dating.

**Agreement:** the three legs agree on the gap and disagree on one point, recorded. Code and measurement agree:
the shipped reader held F85 for a label, and its no-results message covered 465 notes in two states. Vault and code
agree once the dating follows the words, not the label. The research DISAGREES with the rename rule's reach: git
carries a line's date only when its text moves intact, and treats a reworded line as new. The build follows git for
everything but a heading line replaced by a heading line with nothing else in the run, because the method dates a
STEP, and a step is the words under its heading; the `renamed` fact makes every such re-dating visible to the
assistant, so the departure is never silent. On the commit-time print the two B sources agree with the code leg's
need (the reading came too late), and the Google paper's counter-finding (a noisy warning is ignored) is why the
print stays silent unless a step heading goes unread; whether this estate's sessions act on it is grade E, not shown.
