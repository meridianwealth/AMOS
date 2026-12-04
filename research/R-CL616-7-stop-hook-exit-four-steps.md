# R-CL616-7: the coordinator Stop hook's report-only week is over: switch it to blocking, or not?

F149-AGENT-ROLE-REGISTRY, row CL-616 (role 2, the coordinator). Session A5, worktree wt-A5, 2026-12-04.

## 1. The question

**The ruling, with its file and quote.** Dated note under ledger addendum 1182, 2026-11-13 (ledger c86eda07):
Hussain was asked *"report-only for one week, then blocking if the week's rate holds? (a) yes; (b) blocking from
the start; (c) not wired"* and answered *"a"*. The note's exit: *"After seven days the week's flags are labelled
and the switch to blocking is presented to him with the measured rate; it is not taken by this ruling."*

**The record.** `adaptive_apex/governance/experiment_exits.py` declares it as `EX-COORD-STOP-REPORT`. It has read
DUE since 2026-11-20 (12 days over at A15's addendum 1526). The coordinator told Hussain on 2026-12-02 that the
switch *"was to come to you. It never did."* (its own reply, row Q142 of the record). The hook has run report-only
since its wiring (`.claude/settings.json` 679fd0bb, 2026-11-13): Stop and UserPromptSubmit entries, each with
`--mode report`. Each mode is set per entry, so the two checks can be switched apart.

**The question.** On the week's measured rate, does the Stop check go to blocking, and does the bare-yes note?

**Four-step: step 1 of 4**

## 2. Step 1: each option broken alone on the stores

**What was measured (derived from data; all read-only, 2026-12-04):**
* **The record:** `data/governance/coordinator_checks.jsonl`, live tree, 177 rows, sha256 a9913363e980515e. 168
  one-question would-block rows and 9 bare-yes would-note rows, 2026-11-13T18:43 to 2026-12-03T13:23.
* **Labels:** two blind general-purpose readers labelled all 177 (shuffled with seed 20261204, no dates, the
  detector not named; `research/rcl616_7/extract_items.py`). They agreed on 164 of 177, Cohen's kappa 0.84. A5
  adjudicated the 13 disagreements. Labels: `research/rcl616_7/labels.json`.
* **Misses:** a third blind reader labelled a seeded sample of 60 of the 509 week turn ends the counter did NOT
  flag whose decision end carries a `?` (`research/rcl616_7/sample_unflagged.py`,
  `research/rcl616_7/unflagged_labels.json`).
* **Denominator:** end_turn replies in the 13 coordinator transcripts the record names.
* **CL-1062, found here and FIXED at bea114e9:** from 2026-11-20 the counter read the turn's own
  `STATE: WAITING-HUSSAIN` line as a second ask. The week is untouched by it; after the week, the fixed counter's
  labelled flags are 29 true of 33 (`research/R-CL1062-state-line-ask.md`).

| Measure | The pilot (A1, 2026-11-12, one reader, not blind) | The ruled week (11-13T18:43 to 11-20T18:44) |
|---|---|---|
| Turn ends | 2,676 in 25 days (107 a day) | 1,142 in 7 days (163 a day) |
| Flags | 121 (4.8 a day) | 101 (14.4 a day) |
| Precision | 63 of 70 labelled (0.90; Wilson 95% 0.81 to 0.95) | **83 of 101 (0.82; Wilson 0.74 to 0.88)** |
| False blocks a day | about 0.4 | **2.6** |
| Misses | 4 of 60 presentations | **12 of 60** sampled unflagged ends with a `?` (Wilson 0.12 to 0.32); 8 if one repeated two-part ask is one |
| Bare-yes notes | 37 in 25 days; about 10 of 14 sampled true | 8 in the week, 4 true; 9 overall, 5 true |

**Does the week's rate hold?** The precision is lower than the pilot's (0.82 against 0.90), but not distinguishably
so at this N (two-proportion z 1.42, two-sided p 0.155). The pilot's point estimate lies above the week's Wilson
upper bound (0.884). The flag rate is three times the pilot's, so false blocks run at 2.6 a day, not 0.4. **The
precision holds within its error; the false-block count does not.** Misses run at roughly 12 in 60, which scales to
about 70 to 100 in the week, against 83 true flags: the counter sees about half the two-ask endings.

**Was any harm recorded in the window?** The ledger after the ruling (line 99790 on) was searched for an ambiguous
"yes" incident (a bare yes read as two answers, bound to the wrong ask): none found. The hook guards against a harm
recorded three times between 2026-10-16 and 2026-11-12 (`coordinator_checks`' docstring) and not since, over the
20 days of the record. Absence searched, not proved.

### Option A. Switch the Stop entry to `--mode block` now (the fixed counter)
* It blocks about 12 true and 2.6 false endings a day at the week's rate. Each block is a forced extra turn that
  re-reads the coordinator's context: about 556k tokens a call, mostly cached
  (`research/R-CL616-role-2-coordinator.md` section 9.2). So about 8M cached tokens a day, of which about 1.4M are
  on false blocks.
* It cannot un-show the message: *"Hussain has already seen it"* (`coordinator_checks.stop_reason`). The block
  buys a follow-up that re-asks only the first ask. It does not prevent the multi-ask message.
* It misses about half the two-ask endings (a decision with no `?`, or two in one sentence).
* **Breaks on the false-block count, not on precision.**

### Option B. Keep both entries report-only (the status quo)
* Nobody reads the record: the exit sat DUE for 14 days. 83 true multi-ask endings reached Hussain in the week
  unchanged. The report mode was ruled as a week, not as a standing state.
* **Breaks: report-only for good is option (c) "not wired" in effect, which he did not choose.**

### Option C. Switch only the UserPromptSubmit entry to block (the bare-yes note), keep Stop reporting
* The note fires at the moment of harm: a bare "yes" after two or more open asks. It adds one line, about 45
  tokens, and no extra turn.
* It fired 9 times in 21 days, 5 true (Wilson 0.27 to 0.81). A false note costs one line of context and one
  clarifying question to Hussain.
* It does not reduce multi-ask messages. It makes the ambiguous answer safe instead.
* **Breaks on small N (9), and on no Stop decision being taken, which the ruling's exit asks for.**

### Option D. Switch both entries to block
* A's costs plus C's note.
* **Breaks where A breaks.**

### Option E. A second report-only week on the fixed counter, then present again
* The after-week data on the fixed counter already exist: 33 flags, 29 true (0.88; Wilson 0.73 to 0.95). A
  second week buys little evidence and puts the exit off again.
* **Breaks: it repeats R-CL989-1's lapse shape.**
