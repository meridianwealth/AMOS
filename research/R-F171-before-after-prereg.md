# R-F171-before-after-prereg: do sessions run better on the split CLAUDE.md? The measurement, fixed before any after-data is read

*F171 / CL-691, session A7, worktree wt-A7, 2026-11-13. Asked by Hussain through amos-assistant:
"have we simulated how well the sessions run with this build and without?" The honest answer was
no: only single-question lookups on Sonnet and Haiku, no whole build, no Opus, no measured cost.
He answered "yes" to setting up a before-and-after measurement on real builds, with the measures
fixed now. **Everything in sections 1 to 6 is fixed by this commit. No after-window outcome was
read to write it**; the only data read are before-window baselines (section 7) and record shapes.
Nothing loaded changes. Logged as its own row, CL-693 (cluster F173-CUTOVER-MEASUREMENT), on
amos-assistant's routing; the ruling is ledger note bf671d83.*

**Read this first: this comparison can see LARGE changes only.** With 40 sessions after the split,
a true change of 25 points in a rate is detected about three times in four, and a change of 15
points only about one time in three (section 5). **A result of "no detectable change" therefore
means "no large change", never "no effect".**

## 1. Unit, windows and which file a session loaded

- **Unit:** a BUILDER SESSION: an interactive session (`entrypoint` `cli`) in any tree of this
  estate (the project folders whose names begin with the estate's path) whose records run
  `tools/safe_commit.py` or `tools/fold_claim.py` with `claim`. The assistant session and the
  headless `sdk-cli` runs are not builders and are reported apart.
- **Segments:** a session is cut into segments at each start, `/clear` and compaction, because
  CLAUDE.md is re-loaded at each. Measures that are per build are summed over a session's
  segments of one kind; a session with segments of both kinds is MIXED and reported apart.
- **Which file a segment loaded is MEASURED, never inferred from the date:** the prompt size of
  the segment's first model call (input + cache-creation + cache-read tokens). **OLD** if it is at
  or above 117,252 tokens (the before-window minimum, section 7). **CORE** if it is below that AND
  the segment began after 2026-11-13T10:16:59Z (the landing commit 243d1fb3's time). Anything else
  is UNCLASSIFIED: counted, listed and excluded.
- **Before window:** builder sessions started 2026-11-06 to 2026-11-12, all segments OLD.
- **After window:** builder sessions whose every segment is CORE, started on or after the landing.
- **Hook version:** an after session is tagged by whether it began before or after 14353a35 (the
  hook's noise fix, 2026-11-13); results are given for both and pooled.

## 2. Measures (each from a record the estate already keeps)

| # | Measure | Record | Direction that would be "better" |
|---|---|---|---|
| M1 | close passed FIRST time: the share of cluster closes whose first run reads CLOSED | the close queue (`tools/close_queue.py report`) joined to the submitting session | higher |
| M2 | skipped steps: share of builder sessions that never ran `tools/handoff_check.py`; `tools/record_ruling.py`; `tools/log_fault.py`; and never invoked the `build-method` skill | transcripts | lower |
| M3 | shell-law rows per builder session (REFUSE and REPORT apart) | the shell refusal record | lower |
| M4 | tokens per builder session: cache-creation, cache-read, uncached input and output, each apart; and the first-call prompt size | transcripts' `usage` (one count per message id) | lower |
| M5 | compactions per builder session | transcripts | lower |
| M6 | lookups: `where` skill calls and `tools/where.py` runs per session; hook injections per session and their characters | transcripts | reported, no direction |
| M7 | hook relevance: for each injection, whether the session then Read, ran or searched an artefact the injected row names within its next 15 tool calls | transcripts | higher; reported with its sample |
| M8 | red closes by cause (OWN, PEER, ENV, UNKNOWN) | the close queue | reported |
| M9 | tool calls and wall-clock minutes from a session's claim to its close submit | transcripts | lower |

M2's four steps are the ones R-F164B section 5 measured as most missed. M6 and M7 exist only
after the landing and are described, not compared.

## 3. The comparison and its materiality test

For each of M1 to M5 and M9: the after value minus the before value, with a 95% bootstrap interval
over sessions (2,000 resamples, seed 171). **A measure is reported as MOVED only if both hold:**
(a) the interval excludes zero; (b) the absolute difference exceeds the PLACEBO difference, which
is the same statistic computed between two halves of the old regime (sessions started 2026-10-30
to 11-05 against 2026-11-06 to 11-12). A difference no larger than what two old weeks show between
themselves is noise, whatever its interval. Otherwise the measure reads NO DETECTABLE CHANGE, with
the smallest change the sample could have detected (section 5). Nine measures are compared, so one
MOVED by chance is expected in about one of every two such tables at 5%; a single MOVED is
therefore reported as "one of nine, not corrected" and never as a finding by itself.

## 4. Confounds, stated before the data

- **Different clusters:** before and after sessions build different work; difficulty is not held.
- **The F21 hold** (2026-11-12 to 13): sessions waited on a build-alone claim, which lengthens M9
  and can change M4 for reasons unrelated to CLAUDE.md.
- **The dispatcher going live** (2026-11-12), the role checklists and other governance tools landing
  in the same days change M1 and M2 directly.
- **The usage limit** stopped sessions overnight on 2026-11-12 to 13: truncated sessions.
- **The hook changed at 14353a35**, inside the after window.
- **The model changed:** this estate's sessions moved model on 2026-11-13; token counts and
  behaviour differ by model. **The model of every session, before and after, is recorded from its
  own records** (the `model` field of its first model call). Every comparison is reported three
  ways: pooled; Opus sessions only; and every other model only. Where one model has fewer than 20
  sessions in a window, its comparison gives counts and no rate.
- **What it can show:** whether sessions on the core are visibly worse or better than the week
  before on these records. **What it cannot show:** that the split CAUSED a difference. Only the
  same-build replay (section 6) can.

## 5. Sample and when the first read comes

- **First read at 40 after-window builder sessions**, or on 2026-11-27 with whatever there is,
  whichever is first. Any rate is given with its count; under 20 sessions no rate is given at all,
  only counts.
- **Why 40 (simulated, 600 worlds a cell, seed 171, a 50% base rate, 66 before sessions, the
  section 3 bootstrap):** with 20 after sessions a true 25-point change is detected in 57% of
  worlds and a 15-point one in 26%; with 40, 74% and 36%; a 35-point change, 90% and 97%. A world
  with no change reads MOVED 7 to 8% of the time. **This comparison can see large changes only.**
- **Expected date:** the before window held 66 builder sessions in 7 days, so 40 should take
  about 4 to 5 days if the pace holds: around **2026-11-18**.

## 6. The stronger test, costed and NOT run: the same build under both setups

- **Design:** k small, already-landed clusters, each rebuilt from its base commit by a fresh
  session, once with the old CLAUDE.md and once with the core, hook and skill; r repeats each;
  graded on the same close checks. k = 5 and r = 2 gives 20 sessions.
- **Cost, derived from the before window (section 7):** a median builder session used about 46
  million cache-read tokens, 0.58 million cache-creation tokens and 0.13 million output tokens. Twenty
  sessions are about 0.9 billion cache-read, 12 million cache-creation and 2.6 million output
  tokens. The money figure must be taken from the current price sheet at the time, not from memory.
- **What it needs and why it waits:** a sandbox in which a session can run a whole build against
  a copy of the repository AND the vault with no path to the live stores, the board, the ledger
  or the claims (today a builder's tools write all four); and a way to pin the model. That
  sandbox does not exist. Hussain's to commission.

## 7. Baselines read to fix the rules above (before window only)

Measured on the transcripts, builder sessions started 2026-11-06 to 2026-11-12: **66 sessions**.
First-call prompt size: minimum 117,252 tokens, 5th percentile 118,685, median 135,032. Per
session, median (quartiles): cache-creation 577,095 (370,744 to 1,265,470); cache-read 45,895,899
(29,846,507 to 67,901,363); output 128,875 (88,615 to 158,265). Compactions: 0.06 a session.
The split removed about 156,000 characters from what loads, so a CORE first call is expected
near 96,000 tokens (at about four characters a token, an estimate).

## 8. Sources and agreement

| Grade | Source | Bears on |
|---|---|---|
| A | Nosek, Ebersole, DeHaven and Mellor 2018, "The preregistration revolution", PNAS (cited from memory; re-read before relying on a detail) | fixing measures and decision rules before the outcome is seen |
| A | Anthropic, Claude Code memory documentation (quoted in R-F164B section 4): CLAUDE.md is loaded at launch and re-injected after compaction | why a session is cut into segments |
| B | R-F164B-routing.md sections 5 and 7 (this estate's own replay and sandbox runs) | which steps are most missed; the only prior evidence, on single questions |

**Agreement:** the three legs agree on the design and on its limit. The literature says to fix the
measures and the decision rule first; our own baselines (section 7) give a way to MEASURE which
file a session loaded, and show that token use per session varies by a factor of three between
quartiles; the simulation (section 5) says a sample of 40 detects only changes of 25 points or
more with useful power. They disagree with the question's hope in one respect: an observational
before-and-after on this estate cannot attribute a change to the split, so the note says what a
causal test would cost and need.

## 9. The reader, and one defect it found in section 3 (dated 2026-11-13, appended; sections 1 to 8 unchanged)

*Appended by session A7 (worktree wt-A7) while building the reader, `scripts/measure_cutover.py`,
tested by `tests/test_f173_measure_cutover.py`. **No after-window outcome was read to write this
section or that script**: the reader was run only with `--placebo-only`, which reads the two old
weeks and gives a count of after sessions and nothing they did.*

**Why the reader is committed now.** Section 1 to 6 fix the measures; the code that computes them
is the other half of the fork. Every parsing choice below is fixed before the after data is read,
and the reader REFUSES to compute any after-window outcome until section 5's first-read condition
holds (40 after-window builder sessions, or 2026-11-27). The date of a read is passed in (`--on`),
never read from the clock.

**The readings the note left open, chosen a priori here:**

- A session is ONE top-level transcript file; `subagents/` files are not read. Its start is its
  first record's timestamp. Builder = entrypoint `cli` AND a Bash or PowerShell tool call that RAN
  `tools/safe_commit.py` or `tools/fold_claim.py claim` (a mention in a prompt or a hook does not count).
- Cuts: the file's start, every `compact_boundary` record, every user record carrying the `/clear`
  command. A segment with no model call after its cut is EMPTY and ignored. A session with any
  UNCLASSIFIED segment is UNCLASSIFIED (excluded); one with both OLD and CORE is MIXED.
- Usage: one count per message id, the last record of it. The session's model is its first call's.
- M1: a close is joined to a session by the job id its own submit run printed, else by the close
  record's submit row with the same cluster and `--session` name within ten minutes. A re-run
  (`rerun_of`) is not a close of its own. "First run" = the job's first `finished` row; a DIED
  first run is not a pass.
- M2's build-method step counts the `build-method` skill called OR typed as a slash command.
- M3 joins the shell law's rows by `session_id`. M7: an injection is the hook's fixed heading in an
  attachment record; its artefacts are those `scripts/measure_pointer_use.py`'s `artefacts_of`
  reads from the injected text; "used" = the artefact's path in the input of any of the next 15
  tool calls.
- M9: from the first `fold_claim.py claim` run to the first `close_queue.py submit` run.
- The smallest detectable change reported beside a NO DETECTABLE CHANGE is (1.96 + 0.84) times the
  difference's standard error (80% power, 5% two-sided, normal approximation; chosen a priori).

**Checked against section 7:** the reader finds **66** before-window builder sessions, the number
section 7 recorded.

**THE DEFECT, measured on this tree (derived from data: the transcripts, read `--placebo-only`):**
section 3's placebo window, 2026-10-30 to 11-05, holds **10** builder sessions classified OLD. Five
more are UNCLASSIFIED because the old CLAUDE.md was smaller then (first calls from 110,644 tokens,
below section 1's 117,252). Section 5 gives no rate under 20 sessions, so **the placebo can never
be computed, and section 3's MOVED needs it: as written, no measure could ever read MOVED.** Section
3 and section 5 contradict each other on this window; the contradiction is the finding.

**What the reader does about it, without changing the rule:** where the placebo cannot be computed
it says so. Its verdict is `NO PLACEBO: interval excludes zero, materiality unscorable` (or `NO PLACEBO:
interval includes zero`), and never `NO DETECTABLE CHANGE`, which would turn an unscorable test into
a silent negative.

**What would repair it is a change to a ruled design and is asked, not made** (S10; the ask goes to
amos-assistant with this note): widen the early placebo half to **2026-10-23 to 11-05**, and in
that window alone class a session by DATE (any segment before the landing loaded some version of the
old file; section 1's size rule exists to tell OLD from CORE AFTER the landing). Measured: that window
holds **46** builder sessions by date (31 by size). The cost: the early half is two weeks against one,
and the old file grew within it, so the placebo reads drift over a longer span, which makes MOVED
harder to reach and is the conservative direction. Until it is ruled, the reader runs the rule as written.

## 10. The placebo window, as ruled (dated 2026-11-13, appended; sections 1 to 9 unchanged)

*Appended by session A7 (worktree wt-A7). RULED by Hussain, "recommendation taken", recorded by
amos-assistant in the ledger note under addendum 1208 (commit b7c41abe): section 9's repair is taken.
**No after-window outcome was read to write this section**: the reader was run with `--placebo-only`.*

**What changed in the reader.** `PLACEBO_EARLY` is 2026-10-23 to 2026-11-05 (was 10-30 to 11-05).
Inside that window alone a session is classed by DATE: it is a placebo session if it has at least
one model call and every segment that made one began before the landing (2026-11-13T10:16:59Z).
That last condition is chosen a priori here: a placebo-dated session that ran on into the core file
is MIXED, and section 1 already keeps a MIXED session out of every window. Section 1's size rule is
unchanged everywhere else, including the before window. Plants:
`tests/test_f173_measure_cutover.py` `test_the_placebo_window_is_the_ruled_two_weeks` and
`test_in_the_placebo_window_a_session_is_classed_by_DATE_not_by_size` (both RED on db90309e), with
the twin `test_the_by_date_rule_holds_only_inside_the_placebo_window_and_only_before_the_landing`
(GREEN on both).

**Measured on this tree, 2026-11-13 (derived from data: the transcripts, `--placebo-only`):** the
placebo window holds **46** builder sessions, the number section 9 predicted, and the before window
still holds **66**. The placebo difference is now given for 12 of the 15 compared measures.

**What the widening does NOT repair, which is the finding (R3: a build that does not move a verdict
says so).** M1 (first close passed) and both M9 measures (claim to submit) have **1** placebo session
each, because the close queue's submit, which they read, first landed 2026-11-06 (42cb5bba), the
before window's first day. No early window can hold them, so at the first read M1 and M9 will say
`NO PLACEBO` and their materiality leg stays unscorable. The reader already says this rather than
reading a silent negative. Nothing further is asked: those two measures carry their interval alone.
