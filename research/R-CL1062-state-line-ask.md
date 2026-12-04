# R-CL1062: the coordinator's one-question check counts the turn's own STATE line as an ask

Cluster F149-AGENT-ROLE-REGISTRY, row CL-1062. Session A5, worktree wt-A5, 2026-12-04.
* Logged through the door: vault dc3e879c, door lines b8396ea6.
* Found while labelling the report-only week of the coordinator Stop hook (EX-COORD-STOP-REPORT, the exit owed
  under CL-616 by Hussain's ruling, ledger c86eda07). The exit itself is `research/R-CL616-7-stop-hook-exit-four-steps.md`.

## Route (R4)

**The claim, with its file and quote:** `adaptive_apex/governance/coordinator_checks.py`, `asks`: *"The decision
asks a reply ends on, an echo of the ask before it merged into it."* It counts every `?` sentence of the decision
end. `adaptive_apex/governance/session_state.py`, `parse`: *"(state, detail) from the LAST declaration line of
`message`"*, a line F250 / CL-926 (ruled R, ledger 199f1283) requires at the end of every turn. Its
WAITING-HUSSAIN detail names the ask, so it often ends in `?`.

**How each step of R4 answered:**
* **Step 1, our cached data:** `data/governance/coordinator_checks.jsonl` (live tree, 177 rows, sha256
  a9913363e980515e). Every one of the 67 one-question rows after 2026-11-20T18:44 carries a `STATE:` line in its
  `decision_end`; none of the 101 in the ruled week does. Row example, `asks()` on HEAD returns
  *['Make it private, or remove the files?', 'STATE: WAITING-HUSSAIN public evidence repo ships vendor data: make
  private or remove?']*.
* **Step 2, the docstring:** `coordinator_checks` merges *"A short echo of the ask before it"* (at most three words,
  or eight ending "yes or no"). A declaration line is longer than either, so it is never merged.
* **Step 5, the store of what happened:** `.claude/settings.json` gained `turn_state.py` on Stop at 66d48b6d
  (2026-11-20, Hussain's "wire it"). The flag record's precision falls on that day (Measured, below).

By clause (a), two owners contradict each other on one line: CL-926's owner reads it as a declaration of state,
and CL-616's counter reads it as a decision ask. That contradiction IS the finding.

## Differential

1. **The counter has no reading of a declaration line.** Separated by the store: the precision change coincides
   with the wiring day to the row, and removing the declaration lines clears 38 of the 41 false flags.
2. **The coordinator really did ask two things more often after 2026-11-20.** Ruled out by the labels: 41 of the
   67 later flags are labelled single-ask by two blind readers (below), and 38 of those 41 carry only the body's
   ask plus its declaration.
3. **The declaration form is wrong to restate the ask.** Ruled out: CL-926 is ruled (R), and its WAITING-HUSSAIN
   detail is meant to name what the turn waits on. A declaration that lists every wait is correct state.

## Gap

The one-question counter has no reading of the turn-state declaration. In its absence:
* in report mode, every single-ask turn records a would-block row, so the week's rate the switch to blocking is
  judged on is polluted from 2026-11-20 on;
* in block mode it would block a turn that obeyed the rule, at a forced context re-read each (median about 556k
  tokens a call, `research/R-CL616-role-2-coordinator.md` section 9.2);
* the declaration line also occupies one of the two paragraphs of the decision end when a reply carries no
  Recommendation marker, so a real second ask above it falls out of view (6 of the 7 flags the fix adds, below);
* the bare-yes grounding note reads the asks the Stop hook stored, so it counts the declaration too.

## Classification

Not a parked class. A reader fix in governance tooling: no money, venue order, universe or compliance, no §51 or
§46.3 amendment, no append-only rewrite, no external send, and no new number in a decision path. The switch to
blocking stays Hussain's and is not taken here.

## Pre-mortem

Assume the fix failed within a month. Why?
1. **A real ask lives only in the declaration line.** Then the reply's body asked nothing, and the declaration
   restates a wait. Accepted: a declaration is never a new ask. The 3 labelled-true flags the strip loses (Q141,
   Q142, Q149) all carry their second decision in the body WITHOUT a question mark; the declaration only listed
   every wait. That is the counter's stated limit (a decision with no `?`), not this fix's.
2. **The declaration grammar changes** (a new state word, a new decoration). The strip uses the owner's own
   compiled line, `session_state._LINE`, so it moves with the owner. A private name is imported; a rename in
   `session_state` fails the import at once, loudly (and `tests/test_cl1062_state_line_ask.py` with it).
3. **Prose naming "STATE:" mid-sentence is stripped.** No: the owner's line is anchored at the line start
   after markup only. Pinned by the twin `test_green_twin_a_sentence_that_mentions_state_is_not_stripped`.

## Research

| Grade | Source | Quote | Scope |
|---|---|---|---|
| A | Python `re` documentation (primary documentation, sells nothing), `re.MULTILINE`. docs.python.org/3/library/re.html | *"When specified, the pattern character '^' matches at the beginning of the string and at the beginning of each line (immediately following each newline)"* | The owner's line carries `re.M`, so one substitution removes every declaration line wherever it stands, never the text around it. |
| B | Claude Code hooks reference (vendor on its own product; Anthropic sells Claude Code), the Stop input's `last_assistant_message`, quoted and graded in `research/R-CL616-role-2-coordinator.md` section 9.1 | (read there, fetched 2026-11-12) | The Stop hook sees the whole final message, declaration included: the counter must remove it itself. |
| **Argues the other way:** our own ruling | F250 / CL-926, ruled R, ledger 199f1283; `session_state.parse` | *"(state, detail) from the LAST declaration line"*; WAITING-HUSSAIN needs a detail | It argues the declaration IS the ask, restated for machines. Answered: a restatement is the same ask, so at most it should merge as an echo; removing it and merging it give the same count when the body asks, and a declaration listing several waits is state, not several new asks. |

**Simulation leg (planted run):** `tests/test_cl1062_state_line_ask.py`, 8 tests: 5 RED plants failed on HEAD
1eb1feb7's `coordinator_checks` (5 failed, 3 passed); after the fix 8 passed. The replay on the live record and
the transcripts (Measured) is the second leg; it moves no figure, threshold or policy of its own, so no
`scripts/mc_*.py` gate is owed (drill step 13's trigger).

## Reconciliation

* **Code:** the counter reads the whole decision end, the declaration with it.
* **Vault:** CL-926 (ruled) requires the declaration; CL-616 role 2's ruling (c86eda07) asks for the week's rate.
* **Research:** a multiline anchor removes the line exactly; the vendor hands the hook the whole message.

**Agreement:** the three agree once the counter removes what the declaration's owner reads as a declaration. The
disagreement was two rulings landing a week apart, each right on its own, with no reader of the other.

## Measured on this tree's stores

Read-only, 2026-12-04, `data/governance/coordinator_checks.jsonl` (live tree, sha256 a9913363e980515e) and the
coordinator's 13 transcripts named by the record's session ids:
* **Labels.** Two blind general-purpose readers labelled all 177 rows (shuffled, seed 20261204, no dates, the
  detector not named): agreement 164 of 177, Cohen's kappa 0.84; A5 adjudicated the 13 disagreements (8 are one
  repeated CL-716 ask with a conditional sub-option, read as one ask).
* **On the record's decision ends**, one-question rows, labelled true / flagged by the fixed counter:

| Window | Rows | True | HEAD counter flags | Fixed counter flags (true of them) |
|---|---|---|---|---|
| Ruled week, 11-13T18:43 to 11-20T18:44 | 101 | 83 | 101 | 101 (83) |
| After, to 12-03T13:23 | 67 | 26 | 67 | 26 (23) |

* **On full transcript turn ends** (end_turn with text): the week 1,142 ends, 110 flags before and after (none
  moved, none carried a declaration); after the week 943 ends, 72 flags on HEAD, 39 fixed. 40 HEAD flags are
  cleared and 7 are new. Read by A5, 6 of the 7 new are true multi-ask endings the declaration had pushed out of
  the two-paragraph decision end (e.g. 2026-11-28T13:53, "Private or public? / Full history or a clean snapshot?
  / Who sets it up? / Shall I prepare that?"); one (2026-12-02T18:56) is a title question plus its options.
* **So after the week, the fixed counter's labelled flags are 29 true of 33** (23 + 6 of 26 + 7), against 26 of
  67 on HEAD.

## Break test (drill step 14)

* **Reused holdout:** the fix was shaped on the after-week rows it is scored on. Bounded: the fix has no free
  parameter (it deletes exactly the owner's lines), and the week, untouched by it, is the control.
* **Hindsight labels:** the labellers were blind to the detector and the dates; A5 adjudicated 13 and labelled the
  7 new flags alone (stated, one reader).
* **Small N:** 67 after-week rows; the precision claim is 29 of 33.
* **Uncounted trials:** one rule tried (strip the declaration line); the regex `^.*STATE:.*$` used to find it is
  the measurement, not the build.
* **Cost differences:** none; the hook's cost per run is unchanged.
* **A settled ruling it re-opens:** none. CL-926 and c86eda07 both stand; the switch is not taken.
* **An existing module it duplicates:** none. `capability_inventory --check coordinator_check` finds only
  `coordinator_checks.py`; the strip reuses `session_state`'s line rather than writing a second.

## Build

`adaptive_apex/governance/coordinator_checks.py`: `strip` first removes every line `session_state._LINE` matches,
then code, inline code, blockquotes and quotes as before. `asks`, `tail`, `stop_reason` and the prompt note all
read through `strip`, so the Stop block, the report row and the bare-yes note are fixed together.

**What it does that the check does not require:** the plants require only that a one-ask turn with its
declaration counts one. The mechanism also (i) restores the two-paragraph decision end to the reply's own words,
recovering real second asks the declaration displaced, (ii) fixes the bare-yes grounding note's open-ask list by
the same path, and (iii) keys on the owner's compiled line, so a future change to the declaration grammar cannot
reopen the disagreement silently.
