# R-CL888 — what may stand as a research note's SIMULATION leg (F236 / CL-888): the scope ask, taken through the four steps

Session A6, worktree wt-A6, 2026-11-20. Research only: nothing is built and no bar moves until Hussain rules.

**Four-step: step 1 of 4**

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
