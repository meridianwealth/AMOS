# R-CL768-1: does a ruled form behind a wrapper refuse from landing, or get its own report-only week?

F121-AGENT-LAW-HOOKS, row CL-768. Session A5, worktree wt-A5, 2026-12-03.

The build is 6b543175 (ledger addendum 1328). It refuses a ruled form behind a wrapper from the day it landed,
PROVISIONALLY, as R-CL768-1 (P1). F121's close F121-20261119T124825Z-279 came back NOT_CLOSED on check A (F272 /
CL-1043): *"addendum 1328 rests on R-CL768-1, a self-resolved reading with no four-step note cited"*.
`adopt_authority.ruled_index` holds no ruling for R-CL768-1 (read 2026-12-03, it returns None), so Hussain never
ruled it. This note runs the four steps on it. The build's own note is `research/R-CL768-wrapped-forms.md`.

## 1. The question

**The row, with file and quote.**
- `adaptive_apex/governance/shell_law.py` before 6b543175: `_program` *"skips only argument-less wrappers"*, so
  `timeout 60 git stash` read as the program `timeout` and no rule matched.
- 6b543175 made `shell_law.unwrap` one reading of what a simple command runs. From that commit, a ruled form behind
  a wrapper is judged as the form, and since `ENFORCE_FROM` (2026-11-04) a match REFUSES.
- R-LAW-2 (ledger addendum 941, RULED by Hussain, *"yes"*): the hook *"runs REPORT-ONLY for one week from its
  landing, then exits 2 with the clause as stderr"*. `shell_law.py` carries it as `LANDED_ON = "2026-10-28"`,
  `ENFORCE_FROM = LANDED_ON + 7 days`.

**The question.** Is the wrapped reading a NEW rule, owed its own report-only week as R-LAW-2's hook was, or the
SAME rule read correctly, enforced at once?

**Four-step: step 1 of 4**

## 2. Step 1 — each option broken alone on the stores

**The stores** (both live, read-only, 2026-12-03; `research/measure_rcl768_1_options.py`, output
`research/rcl768_1/step1_measure.json`):
- `data/governance/shell_refusals.jsonl`, the live record of every R-LAW-2 refusal and report: 38 rows in all.
- This project's Claude Code transcripts (`~/.claude/projects/C--dev-AdaptiveApex*`), every Bash or PowerShell
  call, replayed through today's `shell_law.judge`.

**The window** is from LANDED = 2026-11-19, 6b543175's commit day (`git log --format=%cs -1 6b543175`), to today:
14 days. The wrapper set is `research/R-CL768-replay.py`'s CANDIDATES, chosen a priori in R-CL768 section 4. It
is not chosen here.

**Measured (derived from data):**
- **Refusal record.** 20 rows since LANDED: REFUSE 16 (all `write_before_read`) and REPORT 4. **0 rows are led
  by a wrapper.** In 14 days, no refusal and no report rested on the unwrapping.
- **Transcripts.** 28,835 shell calls since LANDED. **646** (2.2 %) lead a segment with a wrapper: timeout 552,
  time 93, xargs 48, env 3, command 1, Start-Process 1. Today's `judge` matches **0** of the 646.
- The build's own replay (addendum 1328), before LANDED: 2,101 of 72,283 calls wrapped, G2 0 (no wrapped call
  on record hid a ruled form).

So, across both replays (2,101 wrapped calls up to 11-19 and 646 from 11-19, at most 2,747, since calls on
11-19 itself can fall in both), a wrapped ruled form was typed **zero** times, and the unwrapping refused
nothing. Neither leg has a single positive.

### Option A. Refuse from landing (as built, P1)

- *What it costs on the stores:* 0 refusals made through the unwrapping in 14 days, so 0 false refusals.
- *What it buys on the stores:* also 0. No wrapped ruled form was typed, so A has prevented nothing that is on
  record.
- *Where it breaks:* a mis-unwrapping, an option value read as the program, refusing an ordinary call. The record
  shows none. The 145 ORDINARY-behind-a-wrapper plants in `tests/test_cl768_wrapped_forms.py` pin the parser, not
  live traffic.
- **Survives on the stores, on vacuous evidence.** No positive in either direction. Its case rests on the
  clause, not on a measurement.

### Option B. A report-only week for the wrapped reading (11-19 to 11-26)

- *What it would have recorded:* the record holds 0 wrapped rows in the window. A week of reports would have
  recorded **nothing**, so it would have produced no evidence for or against enforcing.
- *What it costs:* for the week, `timeout 60 git stash` or `env -u X git clean -x` would have landed. These are
  the very forms CL-167 names as deleting or rewinding an ignored live store. On the record that exposure was
  never used.
- *Where it breaks:* the week's purpose in R-LAW-2 was to see what the hook matches before it refuses. Measured
  here, it would have matched nothing. A week that cannot record a row cannot inform a decision. The window
  closed on 11-26, so taking B now changes nothing that runs.
- **Fails alone, as an evidence device.** On these stores it buys no information and keeps an exposure open.

### Option C. Refuse only behind the wrappers this estate types; report behind the rest

- Observed N > 0 since LANDED: timeout, time, xargs, env, command, Start-Process. Before LANDED, nohup (3).
  N = 0: sudo, nice, stdbuf, ionice, exec, builtin, start.
- *Where it breaks:* the forms and the clause are R-LAW-2's own. A ruled form behind `nice` or `stdbuf` is the
  same act as behind `timeout`. C reopens exactly the gap CL-768 closed, for the wrappers least watched.
- It also adds a second axis, the wrapper's history, to a law that judges the act.
- **Fails alone.**

### Option D. Refuse where the wrapper's options parse fully; report where an unknown option was skipped

- This targets A's one stated break: an option value misread as the program.
- *On the stores:* 0 wrapped matches, so D and A make identical decisions on all 646 calls. The difference lives
  only in calls nobody typed.
- *Where it breaks:* it needs a parse-confidence signal `unwrap` does not produce today. That is a build, with a
  new state to test, to cure a risk measured at 0.
- **Survives, but unsupported.** On these stores it is A with extra machinery.

**Summary of Step 1.** The stores separate none of the options by outcome: 0 wrapped refusals, 0 wrapped matches.
They separate them by what each leaves exposed. B and C leave a ruled form landing behind a wrapper. A and D do
not, and they differ only on calls never typed.
