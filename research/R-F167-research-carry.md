# R-F167 — research carried on the record, not in a scratchpad (F167-RESEARCH-CARRY / CL-682)

Session A5, worktree wt-A5, 2026-11-13. Dispatched from batch B-2 (Hussain, "yes",
ledger note under addendum 1206). Row text: vault `05-build/open-items.md`, row CL-682.

## Route (R4)

The claim, with its file and quote. Vault `05-build/open-items.md`, CL-682: *"nothing
requires a research-only or paused hand to commit its research note and log its progress
step before the hand is released, re-handed or the session cleared, so the next session
for that cluster starts the research over"*.

- Step 1, our own data. The board (`data/governance/assignments/assignments.jsonl`, 1,059
  events) and the builder log (`data/health/fix_loop/agent_events.jsonl`, 37 rows) are the
  stores. See Measured.
- Step 2, the docstrings. `adaptive_apex/health/fix_loop.py`, the CL-615 block: *"What it
  records: where the build IS — a FIX_DRILL step and the next act, with the files, commits
  and evidence in flight"*. Research notes are not among them. `tools/assignments.py`
  `release` closes a hand *"released unverified, deliberately"* and reads nothing about the
  hand's work.
- Step 4, the consumers. `tools/hooks/session_start.py` `progress_lines` and
  `tools/hooks/pre_compact.py` print `fix_loop.progress_block`, which shows the step and
  the next act but no research.
- Step 6, the ledger. No disposition on CL-682. Its ruling column reads "no". F165's
  withdrawal to F167 is a re-key, not a ruling.

**Step 1 answered.** The claim survives, and no owner contradicts it.

## Check what exists (S3)

`tools/capability_inventory.py --check` was run for progress, release, scratchpad,
research_note and agent_events. The result:

- **Hand progress** is CL-615's `hand_event`, `hand_progress` and `progress_block`, in
  `adaptive_apex/health/fix_loop.py`. It is extended here, not duplicated.
- **The research-only hand words** are `dispatcher.RESEARCH_ONLY` and `ORDER_HOLD`. They are
  left byte-identical, because `start_lines` matches old hand rows on them.
- **`tools/hooks/session_end.py`** records a `/clear` and documents that it cannot block.

## Differential

1. **The record has no place for research.** Progress rows cannot name a note, so even a
   diligent session cannot carry one that a successor's hook would show. Evidence: the
   `hand_event` fields.
2. **The doors read nothing.** `release` and `withdraw` end a hand with no look at whether
   its research is anywhere readable. Evidence: `tools/assignments.py`.
3. **Discipline alone: the sessions just did not commit.** Evidence against this being the
   whole story: no rule told a research-only hand to commit, the hold words say "RESEARCH
   ONLY to station 3" and nothing about where it goes, and FIX_DRILL step 8 names the note
   only as a build artefact.

What separates them: (1) and (2) are mechanism, and (3) is behaviour that the mechanism
never asked for. All three are closed together.

## Gap (R3)

**Missing:** a recorded, verifiable link from a hand to its COMMITTED research, shown to
every successor, and checked at the doors that end a hand for someone else.

**Today:** research lives wherever the session put it, usually its scratchpad. Release and
withdraw proceed blind, and the next holder's start hook shows the step and nothing else.

**What the mechanism does that the check does not require:**

- notes follow withdrawn keys (CL-343's `moved_to`) transitively, which is the F165 → F167
  case;
- a note is refused unless it is committed at HEAD, not merely named;
- the start, pre-compact and `show` readers list the notes on record, or say "NO RESEARCH
  NOTE ON RECORD";
- the research-only start line states the rule.

## Classification

Governance tooling. It does not touch money, venue orders, the universe or compliance. It
makes no §51 or §46.3 amendment, rewrites nothing append-only (FIX_DRILL gets a dated
addition only), makes no external send, and puts no new number in a decision path. The
two constants are a path prefix and the board name of the assistant. **Not parked.**

## Pre-mortem — assume it failed in a month: why?

1. **The door is ritualised.** The assistant passes `--no-note "n/a"` every time.
   *Mitigation:* the WHY lands in the board row's reason, where it can be counted. The
   leftover proposes that the nightly count them.
2. **The `/clear` happens before any door.** It is not held up, because the hook cannot
   block. *Mitigation:* the rule is in the session's own start line, the drill and the
   hook block, and the next holder's start says "NO RESEARCH NOTE ON RECORD".
3. **A note is committed on a session branch that is never merged.** It is still in the
   one shared object store and is readable through `git show <sha>:path`. The record names
   the session and the date, not the sha. The progress row's `commits` field can carry the
   sha.
4. **The assistant's placeholder exemption hides a working session's research** if that
   session ever holds a hand under the assistant's name. It does not: hands go to A1..A10
   by name (memory, session names ruled 2026-10-30).

## Research (graded)

| Source | Grade | Finding | Use |
|---|---|---|---|
| Starmer et al., *NEJM* 2014;371:1803, I-PASS, 9 sites, 10,740 admissions | A (multicentre; replicated in later I-PASS studies) | A structured handoff with REQUIRED use cut medical errors by about 23% and preventable adverse events by about 30%, as secondary summaries report. Sources differ on which figure is which, so the paper itself needs checking. | Decide: a handoff carried in a structured, required record beats free recall. |
| Urbach et al., *NEJM* 2014;370:1029, Ontario checklist, 101 hospitals | A, **argues the other way** | A MANDATED checklist made no significant change: operative mortality 0.71% → 0.65%. Leape's editorial says it was likely not actually used. | Shapes the door. It reads a VERIFIABLE committed note rather than a self-attested tick, and the escape is a stated reason on the record, not a silent flag. |
| Rigby et al., ICSE 2016; replicated by Nassif & Robillard, ICSME 2017 | A | Knowledge loss at turnover is fat-tailed: possible losses run to more than three times the expected loss, and a named successor cuts the expected loss by up to 15%. | Supports carrying research ACROSS re-hands and re-keys, not only within one hand. |

The figures were read from search summaries (2026-11-13), not from the full texts. The
decision rests on the direction of each finding, not on its size.

## Reconciliation

| Leg | What it shows |
|---|---|
| Code | CL-615 built the continuity spine for a hand's STEP. Research was left out silently: the block comment names files, commits and evidence. |
| Vault | CL-682 asks for the research to be committed and logged before release, re-hand or clear. |
| Research | Agrees, with Urbach's condition: the check must read what is real. |

**Why they disagreed:** an unbuilt intent. CL-615's own §Gap was the step and the next act,
and research was out of its scope.

## Measured (derived from data)

Measured on this tree, from the live board (`data/governance/assignments/assignments.jsonl`)
and `git log -- research/`, on 2026-11-13. The method was a name match: a note counts when
its filename carries `R-<F-no>-` or a row id of the cluster, and was first committed
between the outgoing hand's date and the re-hand date.

- There were **109** re-hands from a working session, meaning a holder other than
  amos-assistant. **73** of them had no matching note committed during the outgoing hand.
- This is an upper bound. A note named for a different id, or committed before that hand,
  is missed. The direction is plain all the same.
- The builder log holds **37** rows in all.
- CL-682's own measurement (assistant session, 2026-11-12) found four sessions with their
  research only in scratchpads.

## Simulation leg

No figure, threshold or policy in a decision path moves. The door is a presence check on
the record. There is no Monte Carlo, by step 13's own condition.

**Scenario coverage against the research:**

| Scenario | Covered by |
|---|---|
| Handoff within a key | `hand_research`, across instances |
| Handoff across a re-key | the predecessor chain |
| Departure without handoff (a `/clear`) | NOT preventable by a hook. Carried by the start-line rule and the next holder's "NO RESEARCH NOTE" line. Stated, not hidden. |

## Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell:** not applicable, because no
  statistic decides.
- **Uncounted trials:** none.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. The CL-615 design stands, and the research-only
  words are unchanged byte for byte.
- **An existing module it duplicates:** none. It extends `fix_loop`'s hand row and does
  not add a second record.
- **What broke in the break-test and was fixed:** an early design changed `RESEARCH_ONLY`'s
  text. That would have stopped `start_lines` from matching every hand row written before,
  so the rule went into a separate `CARRY_WORDS` instead.

## Agreement

**Agreement:** code, vault and research agree on the gap. They disagree only on what a hook
can do about `/clear`. The vault row asks for a check "before ... the session cleared", and
Claude Code's documented SessionEnd cannot block. That part is carried by the rule and the
successor's reading, not by a refusal, and it is stated as a leftover.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Starmer et al., *NEJM* 2014;371:1803, I-PASS, 9 sites, 10,740 admissions (line 99) |
| A | Rigby et al., ICSE 2016; replicated by Nassif & Robillard, ICSME 2017 (line 101) |
