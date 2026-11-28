# R-CL888 — what may stand as a research note's SIMULATION leg (F236 / CL-888): the scope ask, taken through the four steps

Session A6, worktree wt-A6, 2026-11-20. Research only: nothing is built and no bar moves until Hussain rules.

**Four-step: step 4 of 4**

## The defect, with its file and its quote (R4's form)

`tools/r24_conformance.py`:

> `_SIMULATION = re.compile(r"(scripts/mc_[a-z0-9_]+\.py|\b\d[\d,]*\s+worlds\b|\bsimulat(?:ion|ed)\b)", re.I)`

> `"simulation": bool(_SIMULATION.search(text)),`

The leg is read from the note's WORDS. Any of three things admits it: a script path (whether or not the file
exists), a world count, or the word itself, including in a sentence that says none was run. Two readers stand
on it: the ratchet (`tests/test_r24_proposal_legs.py`) and the landing refusal
(`r24_conformance.landing_reasons`, CL-863).

**What is already ruled, and is not re-opened here.** CL-322, ledger addendum 1298, Hussain 2026-11-18,
*"recommendation taken for cl 322"*: R-24 (c) binds EVERY research note; scoping by a note's declared kind was
rejected on its pre-registered kappa (0.554 against 0.6). So no option below may excuse a note from the leg by
what kind of note it is.

**The question for the ruling.** When the leg is read from something other than words, what counts as the
leg, and to which notes does the new reading apply?

## Step 1 — each option broken alone on our own stores

Everything in this step is **measured on this tree** at commit 31d02c64 by
`research/measure_cl888_sim_leg.py` (read-only, no clock, no randomness), with the live run store
`data/governance/gate_verdicts.jsonl` passed by path. Re-run it to re-derive any figure. The figures of
2026-11-19 in my hand-over (73, 143, 132, 59) are superseded: the tree moved. The figures were taken before
this note existed; a re-run counts this note too (533 notes, one more declared four-step note).

### 1.1 The population (measured)

| What | Count |
|---|---|
| Research notes (`research/R-*.md`) | 532 |
| Conform under today's word reading | 457 |
| Do not conform (4 of them declared four-step notes before step 4) | 75 |
| Of the 457: name a `scripts/mc_*.py` that exists | 380 |
| Of the 457: **text-only**, no existing `mc_` script behind the leg | **77** |

The 77, by what admitted them: 66 by the word alone, 10 by a world count with no script, 1 by naming a script
that does not exist (`R-CL800-venue-identity.md`, the row's own example). By month added: 15 in October, 62
in November. The count was 59 on 2026-11-19.

**What the 77 actually say (the finding of this step).** 55 of the 77 state in their own words that no
simulation was run or owed. The usual form is the one in `R-CL648-close-serial-lane.md`:

> No figure, threshold or policy NUMBER moves, so no `mc_` gate is owed (drill step 13).

That is the drill speaking. `FIX_DRILL.md` step 13 asks for a simulation *"where a figure, threshold or policy
moves"*; R-24 (c), as ruled in CL-322, asks for the leg in every note. **The two rules disagree, and the word
reading is what has been hiding the disagreement**: a note that follows step 13 and says so passes R-24 (c)
because it used the word. Of the 77:

| What stands where the simulation would be | Count |
|---|---|
| The simulation part of the note names an existing runnable file (17 of them a `tests/test_*.py`) | 20 |
| It names no file and says none was run or owed | 41 |
| It names no file and does not say so (a replay or table inline in the note, a peer's run cited) | 16 |

Only 6 of the 77 name no runnable file anywhere in their text. That is not comfort: 66 of the 77 name some
non-`mc_` script somewhere, mostly for unrelated reasons, so "names an existing file somewhere" admits almost
anything.

### 1.2 Option (a) — forward-only: a NEW note must name an `mc_` script that exists; old notes keep the word reading

Broken alone:

- **It misses every four-step note.** The landing refusal reads only a note a commit ADDS. A four-step note is
  added at step 1 carrying the marker, is admitted by the marker, and gains its legs by later EDITS, which the
  landing refusal never reads. Measured: of 52 notes added since 2026-11-19 (the day CL-863 landed), 8 were
  added carrying the marker. Those 8 are the notes behind asks to Hussain, the ones where the leg matters
  most. As drawn, (a) checks them never.
- **It refuses notes that follow the drill.** Of the 44 unmarked notes added since 2026-11-19, 15 are
  text-only, and 14 of those 15 say none was run or owed. Each would have been refused at landing for obeying
  step 13. The cheapest way past such a refusal is to name any existing gate.
- **Naming an existing gate is cheap.** Of the 380 notes with an existing script, 142 name only scripts that
  another note also names (114 scripts are named by more than one note; one script by 7). Of the 44 new
  unmarked notes, 10 conform through a script that their simulation part does not name: it is mentioned
  elsewhere in the note. Existence of a file does not make it this note's run.
- **Existence is not a run.** 19 of the 380 name a script with no row in the run store at all.
- **It leaves the record as it is.** 77 notes keep reading as triangulated, 55 of them by their own statement
  that nothing was simulated. The row's own example stays admitted.

### 1.3 Option (b) — every note read by script existence, the baseline re-pinned to the measured count

Broken alone:

- **The pin goes from 72 to 148** (152 nonconforming, less the 4 declared four-step notes). The pin's own
  comment says *"It moves DOWN only"*. A dated re-pin upward is allowed, as a dated act, and this would be the
  first.
- **It turns the ratchet red until a new record is written.** `r24_conformance.regressions` reads
  `artifacts/r24_ratchet/2026-10-19-01.json`; two notes recorded there as conforming
  (`R-I45-47-stage-contracts.md`, `R-I49-harness-crash.md`) lose the leg under script existence, and
  `test_the_nonconforming_note_count_only_falls_and_no_note_regresses` fails on them.
- **It marks 55 honest notes nonconforming for following step 13**, and, because the landing refusal shares
  the reader, refuses the next such note too. Same collision as (a), on the whole population.
- **It still admits a borrowed or never-run script**, as in 1.2.
- **A higher pin is headroom of zero but a debt of 148** with no owner: the ratchet says the count may only
  fall, and nothing in (b) makes it fall.

### 1.4 Option (c) — (a), plus a programme that retrofits the 77

Broken alone:

- **For 55 of the 77 the retrofit is a simulation written after the decision.** They say none was run; their
  rows are built and, in most cases, closed. A simulation designed now, knowing the answer that was adopted,
  is not an independent leg: it is the method's own *"hindsight labels"* item.
- **For 20 the leg may already exist under another name** (a planted test, a measurement script). Retrofit
  there is a pointer, not a run, and is honest only if a planted test or a replay is ruled to BE a simulation
  leg, which is the question, not a consequence of (c).
- **Cost.** Up to 57 new gates beside 510, on a nightly that is already over its limit (F120, open on this
  session).
- It inherits every break of (a) for new notes.

### 1.5 Option (d) — a DECLARED leg: the note names its simulation in one fixed line, read by path, never by words

Not among the three I first gave; added here from 1.1 so that it is broken before step 3 can lean on it. The
line names a file; the reader checks that the file exists and is of an admitted kind. Broken alone:

- **Which kinds are admitted is the whole question.** If only `scripts/mc_*.py`: it is (a) with a fixed line,
  and still refuses the 14-in-15. If a planted test (`tests/test_*.py`) or a replay script is admitted: 20 of
  the 77 could conform today by pointing at what they already ran, and whether a planted test on the real code
  is *"a simulation"* under R-24 (c) is not mine to say.
- **A declared file can still be borrowed.** The line makes the borrowing visible in one place; it does not
  stop it. A reverse check (the script names the note) is possible forward-only, never backward: only 189 of
  the 380 existing pairs would pass it today.
- **It must not admit "not owed".** A line reading *not owed, no figure moves* is a judged category, which is
  what CL-322 rejected. So under (d) the 41 notes that name no file and say none was run stay without a leg, visibly.
- **It needs a second landing point**: the edit that removes a four-step marker, or the four-step notes
  escape as in 1.2.

### 1.6 Option (e) — the RUN is the leg: the named gate must have a row in the run store

Also added here. Broken alone:

- **The store is not in git and not in a worktree.** `data/governance/gate_verdicts.jsonl` is a live store;
  the landing refusal and the ratchet run in worktrees and in sealed closes that do not carry it.
- **The row arrives after the note.** Of 147 gates first committed since the store began (2026-11-06), 31 had
  a row on or before their commit day, 99 got their first row one or more days later (median 1 day), and 17
  have none yet. A landing check on a run row would refuse most new notes on the day they are written.
- **A row is not a pass, and not this note's run.** The store carries GREEN, RED, TIMEOUT, NO_SIGNAL and
  NEEDS_ARGS; 77 gates in the tree have rows and never a GREEN one. The row says the nightly ran the gate, not
  that the note's author ran it for this question.
- 48 of the 510 gates in the tree have no row at all.

### 1.7 What step 1 leaves standing

Every option breaks. Three breaks are common to all of them and are what steps 2 and 3 must answer:

1. Step 13 and R-24 (c) disagree about whether a note with no moving figure owes a simulation at all. No
   reader change settles that; a ruling does.
2. A file's existence is neither a run nor this note's run.
3. The four-step notes land their legs by edit, where no landing check looks.

## Step 2 — sources fetched and quoted at each break

A no-shell research leg fetched the sources (SHELL USED: no). Its quotes came through an extraction tool, so I
downloaded each text again in this session and matched every quote below against the raw bytes by script. A
source whose raw text I could not download is listed and **NOT USED**, whatever the leg read.

### 2.1 Sources, graded

| Grade | Source | Read depth | Bears on |
|---|---|---|---|
| A | Morris, White & Crowther (2019), Using simulation studies to evaluate statistical methods, Stat Med 38(11):2074-2102 (Europe PMC full-text XML, PMC6492164) | full text; quotes matched on the raw XML | what a simulation is: break 1, options (d), (e) |
| A | Jia & Harman (2011), An Analysis and Survey of the Development of Mutation Testing, IEEE TSE 37(5):649-678 (course-hosted copy) | sections I to part of IX; quotes matched | what a plant test establishes: option (d) |
| A | Goldacre et al. (2019), COMPare, Trials 20:118 (PMC6375128). One cohort, not replicated here; the authors declare interests | full text to the Discussion; quotes matched | a declared commitment against a dated artifact: break 2, options (d), (e) |
| A | Turner, Shamseer, Altman, Schulz & Moher (2012), Does use of the CONSORT Statement impact the completeness of reporting, Systematic Reviews 1:60 (PMC3564748) | full text; quotes matched | **argues the other way**: a form-level rule has some effect |
| A | Heesen, Bright & Zucker (2019), Vindicating methodological triangulation, Synthese 196:3067-3081 (author-hosted copy). A formal model, not a measurement | full text; quotes matched | **argues the other way** on a uniform leg: break 1 |
| A | Nosek, Ebersole, DeHaven & Mellor (2018), The preregistration revolution, PNAS 115(11):2600-2606. Read as the July 2017 manuscript; wording may differ from print | full manuscript; quotes matched | a leg written after the decision: option (c) |
| A | Campbell (1979), Assessing the impact of planned social change; read as the 2011 JMDE reprint of the 1976 paper. Argued from cases, not measured | section read whole; quote matched | every reader here is an indicator: all options |
| B | Kaplow (2003), Transition Policy: A Conceptual Framework, NBER Working Paper 9596. Not peer-reviewed; the author sells nothing; it restates his 1986 Harvard Law Review analysis | two windows of the full text; quotes matched | **argues the other way** on forward-only: options (a), (b) |

Not used:

- Lawlor, Tilling & Davey Smith (2016), Triangulation in aetiological epidemiology, IJE 45(6). The leg read it; my download met a CAPTCHA, so no quote is checked. NOT USED.
- Kaplow (1992), Rules versus Standards, 42 Duke L.J. 557. The leg read the first half; my download was refused (403). NOT USED here. (CL-322 already carries it, read at abstract depth.)
- Kerr (1998), HARKing. Abstract-only (repository restricted). NOT USED.
- Munafo & Davey Smith (2018), Robust research needs many lines of evidence, Nature. Abstract-only (paywall). NOT USED.
- Rubin (2022), The Costs of HARKing. Abstract-only (blocked). NOT USED. It was sought as a source arguing the other way on option (c).

### 2.2 Break 1: does a note with no moving figure owe a simulation, and what is one?

Morris et al., section 1:

> "Simulation studies are computer experiments that involve creating data by pseudo-random sampling."

> "“Monte Carlo simulation” means statistical techniques that use pseudo-random sampling, and has many uses that are not simulation studies."

and section 3.4: *"Note that one important role of simulation is to verify that code is correct."*

Jia & Harman, section I:

> "Mutation Testing is a fault-based testing technique which provides a testing criterion called the “mutation adequacy score”. The mutation adequacy score can be used to measure the effectiveness of a test set in terms of its ability to detect faults."

Heesen et al., section 3, on when triangulating adds nothing:

> "Obviously the triangulator is not doing as well as the first purist. So if we know that asking people to report their own income is The One True Method there is no reason to use methodological triangulation."

and section 4: *"it does not show that science would be better off if all scientists were triangulators"*.

**Finding.** A planted test and a simulation are two kinds of evidence. A plant shows that a CHECK catches a
seeded fault; a simulation shows how a design behaves across generated conditions with the truth known. On
Morris's definition a deterministic plant test is not a simulation. Neither source says one may stand in for
the other. Heesen is the source that argues the other way from R-24 (c) as ruled: the formal case for
triangulation is not a case for requiring it everywhere.

**Scope.** Morris is a biostatistics tutorial; Jia & Harman is software testing; Heesen is a voting model with
stipulated assumptions. None studied engineering research notes. Heesen bears on CL-322's ruling, which this
ask does not re-open; it is recorded, not used to excuse a note.

### 2.3 Break 2: a named file is neither a run nor this note's run

Goldacre et al., abstract:

> "All five journals were listed as endorsing CONSORT, but all exhibited extensive breaches of this guidance, and most rejected correction letters documenting shortcomings."

Their method compared each report with *"a registry entry dated before trial commencement"*. Results: *"365
novel outcomes were reported without declaration in total, a mean of 5.4 per trial."*

Turner et al., conclusion, **the other way**:

> "The results of this review suggest that journal endorsement of CONSORT may benefit the completeness of reporting of RCTs they publish."

with its own limit: *"None of the included evaluations utilized an experimental design"*.

Campbell:

> "The more any quantitative social indicator is used for social decision-making, the more subject it will be to corruption pressures and the more apt it will be to distort and corrupt the social processes it is intended to monitor."

**Finding.** A declared commitment sat beside extensive breaches, and the breaches were seen only by
comparing each report with a dated artifact that existed BEFORE the work. A form-level rule still has some
effect (Turner), though the evidence is observational. Campbell's law does not choose between readers: a
file-existence line and a run row are indicators too, and each can be met in form.

**Scope.** Clinical trials in five high-impact journals; COMPare shows that an artifact check DETECTS, not
that it changes behaviour. No source measured whether a file-existence check resists gaming better than a
word check. None was found.

### 2.4 Break on option (c): a simulation written after the decision

Nosek et al.:

> "In postdiction, the data are already known and the postdiction is generated to explain why they occurred."

and, the other way, in the same paper: *"Generating postdictions is vital for discovery of possibilities not
yet considered."*

**Finding.** An analysis made with the outcome known is postdiction, not a test. It may still be worth
having, labelled as what it is. **Scope.** Hypothesis tests on data. A retrofit simulation makes new data, so
the circularity is not exact; what carries over is that its author picks the generating mechanism knowing the
decision already taken.

### 2.5 Break on options (a) and (b): forward-only or every note

Kaplow 2003, **the other way** from forward-only, section V.A.3:

> "the prospect of government transition mitigation creates an externality in private actors’ decisionmaking that would not otherwise exist. This suggests that, with regard to the efficiency of private actors’ behavior, no relief tends to be optimal"

and section VII: *"when the externality is preexisting ... retroactive application tends to be the efficient
transition policy"*. Grandfathering is defined there as *"exempting pre-enactment investments from reforms"*.

**Finding.** Kaplow argues against exempting the past: relief removes the reason to anticipate a tighter
rule, and where the fault pre-existed its discovery the new reading should reach back. **Scope.** An efficiency
argument about private actors and government reform, by his own statement *"largely ignoring problems of
implementation"*. It supports RE-COUNTING the old notes under the new reading. It says nothing for
manufacturing a late simulation, which is a different act (2.4).

### 2.6 What the full texts change against step 1

- Option (d) cannot quietly admit a planted test as "a simulation". If a plant is to stand as the leg, the
  record must call it a plant, as its own kind of leg. That is a ruling on what R-24 (c)'s third leg IS.
- Option (c) as a retrofit of simulations is postdiction for the 55 notes that ran none. A dated, labelled
  pointer to what a note already ran is not.
- Kaplow argues against plain forward-only (a): the old notes should at least be re-counted and named under
  the new reading, which the measurement script already does.
- For (d) and (e) the property the sources prize is an artifact that pre-dates the claim. File existence at
  HEAD does not show that; the commit order of the file and the note does.

## Step 1, continued — the refined option (f) broken alone on our own stores, before step 3 states it

Step 2 pointed at an option none of (a) to (e) is: a declared line naming the leg's file, with a planted run
named as its own kind, read at landing for notes born after a cutover and RE-COUNTED, not refused, for the
notes before it. It is broken here first, so step 3 states nothing unbroken. **Measured on this tree** at
fd0b8887 by the same script (its `refined_option` block); the tree had moved, so the population is 537 notes,
459 conforming by words, 78 of them text-only.

- **The line already exists in the wild, and mostly names nothing.** 8 notes carry a line beginning
  `**Simulation leg`. In 5 of the 8 it names no file: *"**Simulation leg.** None owed: no figure, threshold or
  policy moves."* So the reader cannot treat the line's presence as the leg. It must read a path out of it and
  refuse a line without one.
- **A plan is rare; a gate landing with its note is the norm.** Of the 381 notes with an existing script, 265
  first committed a named script in the note's own first commit, 114 name one committed on or before the
  note's day, and 2 name only scripts committed on a later day. So "the file exists in the tree the commit
  lands" refuses the row's failure (a script named and not written) and costs honest notes nothing.
- **A back-reference would refuse 4 in 10 honest new notes today.** Of 34 notes added since 2026-11-19 with an
  existing script, the script names the note in 20; 31 of the 34 scripts carry a conforming `R24` literal. A
  rule that the script must name the note breaks 14 honest notes to stop a borrowing nobody has measured as
  abuse. A conforming `R24` literal is nearly free (3 of 34).
- **The planted run reaches a little over half of the honest notes.** Of the 56 text-only notes that say none
  was run, 32 name an existing `tests/test_*.py` and 24 name none. If a planted run is admitted as its own
  kind, 32 can point at what they ran; 24 stay without a third leg, by name. Those 24 are the true size of the
  step 13 against R-24 (c) disagreement.
- **Reading post-cutover notes at every landing is affordable.** The 57 notes added since 2026-11-19 were
  touched by 188 commits; 34 of the 57 were touched more than once. That is where a four-step note gains its
  legs, and the check is one regex and one file-exists per commit.
- **What (f) does not fix.** A declared file can be borrowed (114 scripts are named by more than one note). A
  note whose figure moves can declare a plant where a simulation was owed: the reader cannot judge which was
  owed; `fix_loop.py prove` and review still must. And it is an indicator like any other (Campbell, 2.3).

## Step 3 — the options refined, restated, and the recommendation

### 3.1 What steps 1 and 2 leave of each option

| Option | Stands? | Why (step and section) |
|---|---|---|
| (a) forward-only, script must exist, new notes at their first commit | no, as drawn | never reads a four-step note (1.2); refuses a note that follows drill step 13 (1.2); exempts the past, against Kaplow (2.5) |
| (b) every note by script existence, re-pin 72 to about 148 | no | marks 55 honest notes nonconforming and refuses the next one (1.3); reds the recorded ratchet (1.3); the count then has no way down |
| (c) (a) plus retrofitted simulations | no | a simulation written knowing the decision is postdiction (2.4), for the 55 that ran none |
| (d) a declared line naming a file | the core of (f) | must read a path, not the line's presence (step 1 continued); must name a plant as a plant (2.2, 2.6) |
| (e) the run store | no | not in a worktree or a sealed close; the first row arrives after the note (1.6) |

### 3.2 The refined option (f), restated

1. **The leg is read from one declared line, by path.** `**Simulation leg:** scripts/mc_<name>.py`. The file
   must exist in the tree the commit lands and carry a conforming `R24` literal. The word, a world count, a
   path elsewhere in the text, and a line that names no file admit nothing.
2. **A planted run may stand as the third leg only under its own name.**
   `**Simulation leg (planted run):** tests/test_<name>.py`. The test file must exist in the landing tree. It
   is counted and printed apart from simulations, so the record never calls a plant a simulation.
3. **Reach, forward.** A note first committed after the cutover is read by (1) and (2) at EVERY landing that
   touches it and by the ratchet. A declared four-step note before step 4 stays admitted and listed, as today
   (CL-863); once the marker is gone it must conform.
4. **Reach, backward: re-count, do not refuse, do not retrofit.** The notes before the cutover keep their
   place under the pin of 72, which does not move. Those whose leg stands on words (78 today) are LISTED BY
   NAME in the conformance report and pinned as a second count that may only fall. A note leaves the list by
   a dated addition of the declared line pointing at what it already ran. No simulation is written after the
   fact for a decision already taken.
5. **Not in (f), and said so:** no back-reference from script to note (it would refuse 14 of 34 honest new
   notes); no run-store reading; no judgement of whether a simulation or a plant was the one owed.

### 3.3 The recommendation

**I recommend (f), with the planted run admitted under its own name (point 2).**

- It closes the row's fault: a planned script, the bare word, or someone else's world count no longer admits
  a note (1.1, 2.3).
- It ends the hidden disagreement between drill step 13 and R-24 (c) without excusing any note. Every note
  still owes a third leg that is a FILE; a note where no figure moves points at its plants, which drill step
  12 already makes it write (2.2).
- It reads the four-step notes where they gain their legs (step 1 continued).
- It tells the truth about the past without postdiction (2.4, 2.5).

Why not (f) with simulations only (point 2 dropped): 15 of the 16 text-only notes added since 2026-11-19 say
none was owed. Each would be refused at landing for following step 13, or would grow a throwaway `mc_` script
to pass (Campbell, 2.3). That is a defensible ruling, and it is Hussain's: it says R-24 (c) overrides step 13.

**What is Hussain's to rule, as two separate questions (one yes does not answer two):**

- **R-CL888-1, what the third leg may be.** (i) A simulation only. (ii) A simulation, or a planted run named
  as a planted run. Recommended: (ii). Basis: R-24 (c)'s text says *"a simulation"*; step 13 asks for one only
  *"where a figure, threshold or policy moves"*; Morris and Jia & Harman treat the two as different evidence,
  so (ii) changes what R-24 (c) admits and cannot be mine.
- **R-CL888-2, the reach.** (f)'s points 3 and 4: forward at every landing, the past listed and pinned apart.
  Against (a) and (b) as broken above. Recommended: (f).

Provenance of the figures an eventual build would carry: the cutover is the build's own commit (chosen a
priori: no earlier date can be enforced, no later one has a reason). The second pin is the measured count on
the build's tree (derived from data, `research/measure_cl888_sim_leg.py`). No other number enters.

### 3.4 What step 4 must test, and the worlds it must contain

The readers are deterministic, so a simulation earns its place only on what the stores cannot show: notes
that do not exist yet, in forms nobody has written yet. Step 4 pre-registers, then runs:

- **Worlds of synthetic notes with the truth known**, drawn by pseudo-random sampling: a simulation was run
  and its gate exists; only plants were run; nothing was run and the note says so; a planned script that does
  not exist; a borrowed gate; the word in a negated sentence or a peer's world count. Mix drawn around the
  measured shares, with the text noise seen in the stores (the eight existing line forms, stray paths, the
  word in headings).
- **Readers compared on the same notes:** today's words; script-exists-anywhere (the reading (a) and (b)
  share); (f) with simulations only; (f) with the planted run; (f) with a back-reference.
- **Landing points compared on synthetic commit histories:** at the first commit only (today), against every
  commit touching a post-cutover note.
- **It must be able to overturn me.** If script-exists-anywhere admits none of the must-refuse notes, the
  declared line adds nothing and the simpler reading wins. If (f) refuses honest notes under the text noise,
  the line is too brittle to rule on.
- **It cannot test:** whether authors game a declared line (no source measured it, 2.3), or whether a
  retrofit would have been honest. Both stay stated limits.

## Step 4 — pre-registration of the simulation (committed before any gate code exists)

The gate will be `scripts/mc_cl888_sim_leg_readers.py`, committed alone after this section and before any
scored run. Nothing below may change after that commit; a change is a new pre-registration.

### 4.1 The worlds

Each world is 60 synthetic notes (derived from data: 57 notes were added in the two days measured in step 1
continued) and a synthetic tree of gates and tests. 2,000 worlds per seed (chosen a priori: the readers are
deterministic, so the count only has to make a rare text form appear; 120,000 notes per seed shows a form
written once in a thousand about 120 times).

Each note is drawn into one TRUTH class. Shares are drawn per world from a Dirichlet with concentration 50
(chosen a priori) centred on the step-1-continued measurement at fd0b8887:

| Class | What is true | Centre | Basis |
|---|---|---|---|
| SIM | a simulation was run; its gate exists | 381 | derived from data: notes with an existing script |
| PLANT | only planted tests were run; the test file exists | 32 | derived from data: say none run, name a test |
| NONE | nothing was run and the note says so | 24 | derived from data: say none run, name no test |
| WORD | the word, a heading or a peer's world count; no file of its own | 21 | derived from data: the rest of the 78 |
| PLANNED | names a gate that does not exist | 1 | derived from data: the row's own example |
| BORROWED | names an existing gate that is another note's | 24 | chosen a priori: 5% of 483, since no store measures borrowing |

MUST-REFUSE classes: NONE, WORD, PLANNED. MUST-ADMIT: SIM, and PLANT where the reader admits planted runs.
BORROWED is reported, never scored: no reader here claims to stop it except the back-reference arm.

How each author writes (fixed here):

- Every note carries the word "simulation" somewhere, and with probability 0.5 (chosen a priori) a heading
  containing it.
- With probability 11/46 (derived from data, step 1 continued) a note names an unrelated existing gate
  elsewhere in its text.
- SIM writes `**Simulation leg:** scripts/mc_<own>.py`; PLANT writes
  `**Simulation leg (planted run):** tests/test_<own>.py`; BORROWED writes the SIM line naming another
  note's gate; PLANNED writes the SIM line naming a gate absent from the tree.
- NONE writes one of the five no-file forms measured in the stores (for example
  `**Simulation leg.** None owed: no figure, threshold or policy moves.` and
  `**Simulation leg:** not applicable.`). WORD writes no line.
- IN-SPEC noise, applied at random to SIM and PLANT lines: the path in backticks or bare; prose after the
  path; one or two spaces after the colon.
- OFF-SPEC forms, with probability 0.1 (chosen a priori) for SIM and PLANT: a full stop for the colon; the
  line without bold; a PLANT author using the plain SIM line for a test file; a SIM author using the planted
  line for a gate.
- A SIM gate lacks a conforming `R24` literal with probability 3/34 and does not name its note with
  probability 14/34 (both derived from data, step 1 continued).

### 4.2 The readers compared, on the same notes

- **W**: today's `_SIMULATION` regex, imported from `tools/r24_conformance.py`, not copied.
- **X**: the text names a `scripts/mc_*.py` that exists in the world's tree, anywhere in the note.
- **F1**: a line matching `^\*\*Simulation leg:\*\*` whose first path is a `scripts/mc_*.py` that exists and
  whose gate has a conforming `R24`. Nothing else admits.
- **F2**: F1, or a line matching `^\*\*Simulation leg \(planted run\):\*\*` whose first path is a
  `tests/test_*.py` that exists. A gate on the planted line, or a test on the plain line, admits nothing.
- **F2B**: F2, and the gate names the note.

### 4.3 The landing points compared

Each note also gets a commit history: with probability 11/57 (derived from data) it is born carrying a
four-step marker and gains its final text at a later commit, where the marker goes; otherwise its final text
is its first commit, and with probability 34/57 (derived from data) it is edited again, an edit that with
probability 0.1 (chosen a priori) removes its leg line. **L_add** reads only a note's first commit and admits
a marked note. **L_every** reads every commit and admits a marked note until the marker is gone. An ESCAPE is
a note whose final text F2 refuses and which no landing refused.

### 4.4 The criteria, fixed before the run

| # | Criterion | Basis of the figure |
|---|---|---|
| P1 | W admits at least 90% of MUST-REFUSE notes: the worlds reproduce the row's fault. If not, the run is VOID, not a pass | chosen a priori; on the stores W admits all 78 |
| P2 | F1 and F2 each admit 0 MUST-REFUSE notes | the reader is deterministic: any admit is a defect |
| P3 | F2 admits every in-spec SIM note whose gate has a conforming `R24` and every in-spec PLANT note; F1 admits the same SIM notes and 0 PLANT notes | as P2 |
| P4 | X admits more than 0 MUST-REFUSE notes | the overturn test: at 0, the declared line adds nothing over script existence |
| P5 | Under F2, L_every has 0 escapes and L_add has more than 0 | as P2; L_add above 0 reproduces break 1.2 |

Reported with no bar: every reader's admit rate on BORROWED; the share of honest SIM notes F2B refuses; the
share of off-spec SIM and PLANT notes F2 refuses (expected: all, and each refusal must be for the line's
form); the share of SIM notes refused for a gate without `R24`.

### 4.5 Plants, twins and seeds (R-24 (a))

- RED `--plant-presence`: F1 and F2 admit on the line's PRESENCE. P2 must FAIL (the NONE forms are lines).
- RED `--plant-anywhere`: F1 and F2 fall back to any existing gate named anywhere. P2 must FAIL.
- RED `--plant-add-only`: L_every reads only the first commit. P5 must FAIL.
- GREEN twin: the same readers on the same notes with no plant: P1 to P5 pass.
- Seeds: fixed 888 and 20261120; one fresh seed from the operating system, printed.

### 4.6 What overturns the recommendation

- P2 or P3 failing on any seed: (f)'s reader is not sound as specified. The recommendation is withdrawn until
  it is restated.
- P4 failing on every seed: script-exists-anywhere is as good; the simpler reading replaces the declared line.
- P5 failing: reading every landing does not close the four-step gap; point 3 of (f) is withdrawn.
- A plant that does not fail: the gate cannot see the fault it is built to see; the run is void.

### 4.7 What this run cannot show

The synthetic authors write what 4.1 tells them to. The run tests the READERS against forms, including forms
nobody has written yet; it does not test whether people will game a declared line (no source measured that,
2.3), nor R-CL888-1 itself, which is a ruling about what R-24 (c) admits and not a quantity.

## Step 4 — results, against the pre-registration at 0a5e79bd

The gate `scripts/mc_cl888_sim_leg_readers.py` was committed alone at bf3f43bf (blob d28dc31ec08a), after the
pre-registration (0a5e79bd) and before any run, and is unchanged. Run as pre-registered: fixed seeds 888 and
20261120, fresh seed 180496339; 2,000 worlds of 60 notes each, 120,000 notes per seed.

| # | Criterion | Seed 888 | Seed 20261120 | Fresh 180496339 | Verdict |
|---|---|---|---|---|---|
| P1 | W admits at least 90% of must-refuse notes | 100% of 11,513 | 100% of 11,335 | 100% of 11,330 | PASS: the worlds reproduce the fault |
| P2 | F1 and F2 admit 0 must-refuse notes | 0 and 0 | 0 and 0 | 0 and 0 | PASS |
| P3 | F2 admits every in-spec SIM and PLANT note; F1 the SIM notes and no PLANT | 77,798 of 77,798; 7,083 of 7,083; F1 0 PLANT | 77,711; 7,117; 0 | 77,895; 7,133; 0 | PASS |
| P4 | X admits more than 0 must-refuse notes | 2,752 (23.9%) | 2,666 (23.5%) | 2,659 (23.5%) | PASS: the declared line is not redundant |
| P5 | L_every 0 escapes, L_add more than 0 | 0 and 10,187 | 0 and 10,138 | 0 and 10,014 | PASS |

**The plants, each failing as it must** (seeds 888 and 20261120): `--plant-presence` fails P2 (2,666 and
2,678 must-refuse notes admitted); `--plant-anywhere` fails P2 (2,752 and 2,666) and P3; `--plant-add-only`
fails P5 (L_every escapes 10,187 and 10,138). The twin, the same run with no plant, passes.

**No overturn condition fired** (4.6). The recommendation of step 3 stands as stated.

### 4.8 Reported, with no bar (as pre-registered)

- **Borrowed gates are admitted by every reader but the back-reference**: F1 and F2 admit 91% of BORROWED
  notes (the rest borrowed a gate without `R24`), W and X admit all. (f) does not stop borrowing. Stated in
  3.2 and unchanged.
- **The back-reference refuses 41% of honest SIM notes** (41.0%, 41.2%, 41.0%). That is its input (14/34)
  returned, not a discovery; it confirms the arithmetic of leaving it out.
- **About one honest note in five is refused on its first try.** F2 admits 82% of SIM notes and 90% of PLANT
  notes. The refused are the off-spec lines (all refused, every one for the line's form) and SIM gates
  without a conforming `R24` (all refused). Each is cured by one line. A build owes a refusal message that
  quotes the exact line form.
- X, the reading options (a) and (b) share, admits about 24% of notes that ran nothing, through a gate
  mentioned elsewhere in the text.

### 4.9 What the simulation did and did not add (read this before leaning on it)

The readers are deterministic and the synthetic authors write what the pre-registration told them to. So P2,
P3 and P5 could only have failed through a defect in the reader's specification, and L_every's zero is true
by construction once the last commit is read. What the run adds to the stores: (1) the line form holds over
120,000 notes per seed in forms the stores do not yet contain, including the five no-file forms that already
exist; (2) script-exists-anywhere leaks at the measured stray-path rate, which is the case against (a) and (b)
as drawn; (3) the first-try refusal cost, about 18% for a SIM note, which no store could show. It does NOT
show that authors will not game a declared line, and it does not bear on R-CL888-1.

**Scenario check against the research (drill step 13).** Covered: a planned script (Goldacre's artifact
existing before the claim: PLANNED, refused); a line met in form (Campbell: the no-file forms, refused); a
plant named as a simulation (Morris, Jia & Harman: the off-spec wrong-kind lines, refused). Not covered, and
not coverable by a reader: a retrofit written after the decision (Nosek), which (f) handles by not asking for
one; Heesen's point that a uniform leg may not be warranted, which is CL-322's and is not re-opened.

## Agreement

**Simulation leg:** `scripts/mc_cl888_sim_leg_readers.py`

**Agreement:** the three legs agree on the mechanism and on its limit. The measurement on our own stores (78
of 459 conforming notes stand on words; 56 of them say none was run), the graded sources (a declared item is
checked against an artifact, Goldacre; a plant is not a simulation, Morris and Jia & Harman) and the
simulation (a declared line read by path admits no note that ran nothing and every in-spec note that ran
something) agree that the leg should be read from a named file and that a planted run must carry its own
name. They agree too on what is NOT closed: a borrowed gate passes every reader that does not ask the gate to
name the note. They DISAGREE on the past: Kaplow argues for applying the new reading to every note, Nosek
against writing the missing simulations afterwards; (f) follows both by re-counting and listing the old notes
without retrofitting them. Whether a planted run may stand as R-24 (c)'s third leg is not settled by any leg:
it is a ruling.

## The ask, as it stands for amos-assistant (two questions, kept separate)

**R-CL888-1. What may stand as a research note's third leg under R-24 (c)?**
- (i) A simulation only: a `scripts/mc_*.py` gate. A note where no figure moves then owes a gate anyway, and
  R-24 (c) overrides drill step 13.
- (ii) **RECOMMENDED.** A simulation, or a planted run named as a planted run and counted apart. Every note
  still owes a third leg that is a file; step 13 and R-24 (c) stop disagreeing.
- Evidence: 15 of the 16 text-only notes added since 2026-11-19 say none was owed (measured); Morris and
  Jia & Harman treat the two as different evidence (quoted, 2.2); under (i) the simulation's 7,083 PLANT notes
  per seed are all refused, under (ii) all admitted as planted (P3).
- Break-test of (ii): a note whose figure DOES move can declare a plant; the reader cannot tell. `fix_loop.py
  prove` and review still must.

**R-CL888-2. To which notes does the new reading apply?**
- **RECOMMENDED: (f).** Notes first committed after the build are read by the declared line at every landing
  that touches them. Earlier notes are not refused and not retrofitted: the ones standing on words (78 today)
  are listed by name and pinned as a second count that may only fall. The pin of 72 does not move.
- Against: (a) first commit only, which never reads a four-step note (10,014 to 10,187 escapes per seed);
  (b) every note with a re-pin to about 148, which marks 56 honest notes nonconforming and reds the recorded
  ratchet.
- Break-test of (f): borrowing is still admitted (91% in the simulation); about one honest note in five is
  refused on its first try and cured by one line.

Nothing is built. No bar, pin or threshold has moved. The build waits on both answers.

## The build (2026-11-20, after the ruling)

**RULED.** Hussain, ledger 6d451fde, *"the ones which are ready are ratified"*: R-CL888-1 option (ii) and
R-CL888-2 option (f), as recommended above. Built in session A6, worktree wt-A6, on 38c23093 and synced to fd123bbd before landing.

### Route (R4)

The defect claim, with its file and quote: `tools/r24_conformance.py`, `"simulation":
bool(_SIMULATION.search(text))`. Step 2 (the failing thing's own docstring) answered it. `note_legs` says
*"Which of the three legs a research note carries"*, and a leg is meant to be a different provenance class, so
admitting it on a word is a defect, not a design. Steps 1 and 3 to 5 are the measurement of step 1 above.

### Differential

1. **The reader is wrong**: the leg is read from words. Separated by the measurement (78 notes conform with no
   gate behind them; the row's own example names a gate that does not exist).
2. **The landing is wrong**: it reads only an ADDED note. Separated by the four-step notes: 11 of 57 notes
   added since 2026-11-19 were born marked and gained their legs by edits the landing never read.
3. **The rule is wrong**: step 13 and R-24 (c) disagree. Separated by the notes' own words (56 of 78 say none
   was owed). This one was a ruling, and it is now ruled: (ii).

All three were real; the build closes 1 and 2 and carries the ruling of 3.

### Gap (R3)

What was missing: a reading of the simulation leg from a FILE, and a landing that reads a note at every
commit that touches it. What the system did in their absence: it admitted any note that used the word,
named a planned script or quoted someone else's world count, and it never read a four-step note after its
first commit.

### Classification

Not money, a venue order, the universe or compliance, an amendment, an external send or a new number in a
decision path. One new count enters a test (the word-leg pin, 82, derived from data on the tree at fd123bbd);
the pin of 72 does not move. The append-only `artifacts/` gains one new record, written by exclusive create.

### Pre-mortem: "this failed in a month: why?"

- **A peer's note landed between my cutover list and my commit** and was read as post-cutover. Guarded: the
  list is taken at the HEAD my commit lands on, and the route refuses a moved HEAD.
- **Sessions write the line in a near form and are refused.** Expected about one in five on a first try
  (step 4). Guarded by the refusal quoting both exact forms.
- **A gate is borrowed.** Not guarded, as ruled; stated.
- **A note whose figure moves declares a plant.** Not guarded by the reader; review and `fix_loop prove`.
- **The cutover record is absent from a tree.** Then the reading is what it was before the build, never a
  refusal; `test_the_real_tree_carries_the_cutover_record_and_every_listed_note_exists` reds on the real tree.

### Reconciliation (code, vault, research)

The code read words; the vault's ruling (CL-322) binds every note; the drill's step 13 asks for a simulation
only where a figure moves; the research (Morris; Jia and Harman) treats a plant and a simulation as different
evidence. They disagreed because the rule had two owners and no reader of the leg's substance. The ruling
reconciles them: the leg is a file, and a plant is admitted under its own name.

### What was built

- `tools/r24_conformance.py`: `declared_leg` reads the first path on `**Simulation leg:**` (a gate that exists
  in the landing tree and carries a conforming `R24` literal) or `**Simulation leg (planted run):**` (a test
  that exists). `note_findings` reads a note the cutover record does not list by that line, and every other
  note as before. `landing_reasons(heads, texts, read)` reads the landing tree (the commit's own files first)
  and, for a note after the cutover, refuses at EVERY commit that touches it, quoting both line forms.
  `survey_notes` records `after_cutover`, `leg_kind` and `word_leg`; the tally counts declared simulations and
  planted runs apart; `word_leg_notes` lists the earlier notes standing on words; the report prints them.
  `cited_note_findings` reads the same way.
- `tools/safe_commit.py`: passes the landing tree's reader (`CG.show` at the expected HEAD).
- `adaptive_apex/health/fix_judgement.py`: `drill_note_gaps` reads a note the same way.
- `artifacts/r24_sim_leg_cutover.json` (new): the 554 notes at fd123bbd, written once by exclusive create (retaken after a sync: three notes had landed since 38c23093).
- `tests/test_r24_proposal_legs.py`: `WORD_LEG_NOTES_BASELINE = 82` and a test that the count only falls and
  is listed by name. `tests/test_cl863_note_landing.py`: the route test now pins the call with the reader.

**What the mechanism does that the check does not require:** the refusal names the exact line to write; a
gate landing in the same commit as its note counts; a planted run is counted apart in the report, so the
record never calls a plant a simulation; and the earlier notes are named, not only counted.

### Proof

- Plants and twins: `tests/test_cl888_declared_sim_leg.py`, 15 collected. On the base 38c23093 all 15 RED;
  after the build 15 passed.
- The R-24 note tests: 15 collected, 15 passed before; 31 collected, 31 passed after (15 new, 1 new in
  `test_r24_proposal_legs.py`).
- Through the real route: a dry run of a new note whose only simulation leg is the word was REFUSED with
  both line forms quoted; the base admits it.
- Census on fd123bbd, **measured on this tree**: 554 notes, 477 conforming, 4 declared four-step notes, 73
  nonconforming against the pin of 72, which does not move; 82 earlier notes stand on words only; 0 notes
  after the cutover; 1 declared simulation leg (this note's). The 73 is the base's own red, not this build's:
  A7's R-CL803-1 and R-CL803-2 dropped their four-step marker at their step 4 pre-registrations (f51b764c,
  d8f39c18) without an Agreement line. Both are notes from before the cutover, so the word reading is
  unchanged for them; under this build an edit like that to a later note is refused at landing.
- **A slip of my own, caught by the focused set before landing.** The first focused run read 707 collected,
  698 passed, 9 failed. Seven were mine: `drill_note_gaps` read a note in a test's temporary folder against
  the real repository's cutover record, so the note was taken as born after the build. Only a note in the
  repository's own `research/` folder is now subject to the record. The other two
  (`tests/test_cl755_eol_guards.py`) passed alone, 13 of 13, with this change in place. The drill step
  skipped was asking who else CONSUMES `drill_note_gaps` (R4 step 4) before changing what it reads.

The note's declared simulation leg is the line under step 4's Agreement section.
