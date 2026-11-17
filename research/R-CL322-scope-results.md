# R-CL322 — RESULTS: the R-24 (c) scope replay, run as pre-registered (1b3fe51f), and what it does NOT settle

Session A6, worktree wt-A6, F74 / CL-322, 2026-11-17. The rules were committed in `research/R-CL322-scope-prereg.md`
(1b3fe51f) before this run. Nothing was changed between the commit and the run. Replay run on this tree at 1b3fe51f.

## The replay, as pre-registered (measured)

Population: **434** notes. The two CL-322 notes are excluded. The count is 3 more than this morning's 431, because
peers' notes landed since.
Rule classes: PREREG 125, PROPOSAL 137, RECORD 172. Flags: GRADED_STRICT 332, GRADED_ANY 401, POINTER 50,
CITES_EXTERNAL 382.

| Option / detector | required | failing | copyable | HOLLOW | escaped |
|---|---|---|---|---|---|
| O1 every note / STRICT (today) | 434 | 111 | 50 | 16 | 0 |
| O1 every note / ANY | 434 | 61 | 0 | 16 | 0 |
| O2 proposal only / STRICT | 137 | 40 | 10 | 2 | 8 |
| O2 proposal only / ANY | 137 | 30 | 0 | 2 | 8 |
| O3 proposal + pointers / STRICT | 137 | 37 | 7 | 2 | 8 |
| O3 proposal + pointers / ANY | 137 | 30 | 0 | 2 | 8 |
| O4 cite-triggered / STRICT | 390 | 87 | 49 | 2 | 0 |
| O4 cite-triggered / ANY | 390 | 38 | 0 | 2 | 0 |

## The pre-registered overturn condition FIRED

The pre-registration said: *"overturned if … the PROPOSAL rule, spot-checked on 20 notes drawn by
`random.Random(20261117)` … misclassifies more than 4 of the 20 against my own reading recorded BEFORE I look at
the class."* My reading was recorded at 11:54:22Z, before the run. **Agreement: 10 of 20.** The rule misclassifies
10, against an allowed 4.
- 5 build notes were classed PREREG because they carry a "pre-registration" SECTION: `R-CL482`, `R-CL730`, `R-CL226`,
  `R-F72`, `R-CL616-robust-szz`.
- 5 build notes were classed PROPOSAL because a heading says "ruling" or "decision": `R-CL132`, `R-CL608..611`,
  `R-CL750`, `R-F50`, `R-F66`.

So my working recommendation (O3) is **overturned as measured**. The O2 and O3 rows rest on a classifier that does
not separate proposals from records in this estate's house style. They show no more than how the heading rule
splits the notes.

**A second flaw, found after the run and labelled as such (exploratory, not pre-registered):** CITES_EXTERNAL
over-matches. Its most common match heads are "Measured" (57), "Hussain" (47), "Received" (32), "Written" (20)
and "The" (20): dated phrases, not citations. The HOLLOW and escaped columns depend on that flag, so for O2, O3 and
O4 they are **not evidence**. Under O1, HOLLOW (16) is a LOWER bound, because an over-broad cite flag excuses notes
that cite nothing.

## What the replay DOES settle (detector-independent, measured)

- **The detector form is half the red.** Under O1, widening only the graded-row detector to the forms the notes
  already use cuts failing from 111 to 61. The 50 "copyable" notes grade their sources in a later table column,
  `(A)`, or "grade A". Copying each note's own grade into a first-column row (plan step 1, no check change) makes
  the same 50 conform.
- **At least 16 notes would need a source they never used** to conform under today's rule (a lower bound).
- **Classification by heading is not workable.** Any option that scopes by note kind needs the kind DECLARED, not
  inferred.

## Step 3, the refinement (proposed; not yet replayed)

**O5 declared kind.** Each new note states its kind on one line (`Kind: proposal | record | prereg`). The detector
binds a `proposal` to all four legs and a `record` to the measurement and Agreement legs. A `prereg` is bound to a
hash commitment instead (it is committed before its run). **An undeclared note is bound as a proposal**, so leaving
the line out cannot escape the rule; this is the uniform rule's protection against classification gaming. Old notes
stay under today's ratchet, which moves only down. O5 needs its own pre-registered replay, with classes taken from a
declared line on a sample hand-labelled blind, before it is put forward. That is not done here.

## Research, graded

**About the leg.** The leg was a research-leg brief run on a general-purpose agent, told to use only WebSearch,
WebFetch, Read, Grep and Glob. This session predates the `research-leg` agent type: `.claude/agents/research-leg.md`
exists, but the type was not loaded here ("Agent type 'research-leg' not found"). The agent reported **"SHELL USED:
no"**. That is its own report, and the tool restriction was given by instruction, not enforced. Sources are cited
only where the leg fetched them. Several primaries (NEJM, PMC, the Nosek and Strathern PDFs) were refused or came
back unreadable, so those rows are graded by reading depth.

| Grade | Source (depth) | Finding | Bearing |
|---|---|---|---|
| A | Cochrane Handbook ch. 14 (PRIMARY, a standard) | *"all Cochrane reviews should use GRADE to evaluate the certainty of evidence for important outcomes"* | grading is owed for decision-relevant claims, not for everything written: supports scoping by KIND |
| A | Cochrane Handbook ch. V, overviews (PRIMARY, a standard) | *"Overview authors should extract and report the GRADE assessments presented in the included systematic reviews"*; they lapse when the overview re-analyses | precedent for O3's pointer, but by CARRYING the grade, not by linking to it: supports plan step 1 (copy the note's own grade into its row) over a bare pointer |
| A | Kaplow (1992), Rules versus Standards, 42 Duke L.J. 557 (ABSTRACT; theory, no data) | a bright-line rule is cheaper to apply and to enforce than a judged category | **argues the other way**, for O1's uniform rule. O5 answers it by making the kind a declared bright line, with the default bound |
| B | Strathern (1997), European Review 5(3) (ABSTRACT) | audit takes on a life of its own that can threaten what it audits | **corrects my plan note's grade A to B**: a peer-reviewed essay, not a measurement, and the "measure becomes a target" wording is not confirmed from its text |
| A (single site) | Chalmers ADR action research, 2023 (ABSTRACT) | *"Practitioners raise concerns about documenting too much or too little"* | the over-documentation worry is reported, not measured |
| C | Nygard (2011), ADRs (PRIMARY, a consultancy essay) | records only for "architecturally significant" decisions, no graded evidence | decision-scoped practice; C, so it shapes nothing |
| A (via secondary) | Urbach et al., NEJM 2014 (SECONDARY; second-hand figures) | a mandated checklist: mortality 0.71% to 0.65%, not significant; *"it was not actually used"* | a mandate without use gives compliance on paper only; clinical, so bearing only by analogy |

**Corrected:** Campbell (1979) appears in my plan note and in this table's draft, but it was not fetched in this run.
It is cited from memory, so it is withdrawn here and not graded.

## Agreement

**Agreement:** the measurement, the simulation (the pre-registered replay) and the graded research agree that today's
rule overcounts. Half its red is the detector's form, and a blanket rule pushes at least 16 notes towards hollow
legs. Cochrane scopes grading to decision-relevant claims and carries reused grades rather than linking to them.
Kaplow argues the other way, for a bright line; O5 keeps the bright line, by declaration with the default bound. They DISAGREE on scope: the replay could not test proposal-only scoping, because inferring the kind fails 10
of 20. So the scope ask now goes forward as O5 (declared kind) rather than O3, with its own replay owed.
