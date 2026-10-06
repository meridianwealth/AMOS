# How to run the build — operator's guide

*Plain language. Written 2026-10-06 for Hussain. This is about MANAGING the
work, not doing it.*

---

## The idea in four sentences

There are 88 open faults. They have been sorted into **24 jobs** (we call them
clusters), where each job is one broken mechanism and all its related faults.
One Claude window does one job. You can run several windows at once, so long
as they are working on jobs that do not touch the same files — and a tool works
out which combinations are safe.

---

## Step 1 — Do the repair job first, on its own

Open **one** window. Give it this:

> Take cluster F21-GOVERNANCE-TOOLING. Read BRIEF_F21_GOVERNANCE_TOOLING.md
> at the repo root first, in full.

Then paste your usual method block (graded research, break-test, Monte Carlo,
check context before building).

**Why this one first.** It fixes the tool that decides whether a job is
finished. That tool is currently broken: it reads the word "BUILT" anywhere in
a row and marks the row done — so two of our own jobs are being reported as
finished when they are not. If you start ten windows before fixing it, you get
ten reports of "done" that you cannot trust. Fixing it first roughly cuts
false "done" reports by two thirds.

**Do not run anything else while this window works.** It edits the shared
machinery that every other window would be writing through.

---

## Step 2 — Ask the tool which jobs can run together

When F21 is finished, run this one command:

```
py -3.14 tools/fold_clusters.py --waves
```

It prints the jobs grouped into waves. **Everything inside one wave is safe to
run at the same time.** It also prints a warning about how many windows to
actually use — read it.

---

## Step 3 — Open one window per job in that wave

For each job in the wave, open a window and paste **three things**:

**(a) The job.** One line, swapping in the job's name:

> Take cluster F04-SHAPE-MAP-COVERAGE. Run
> `py -3.14 tools/fold_clusters.py --cluster F04-SHAPE-MAP-COVERAGE`
> and `py -3.14 tools/fold_clusters.py --protocol`, then read
> HANDOVER_2026-10-06_fault_fold_L10.md in full before writing anything.

**(b) Your method block** — the one you have been pasting all along.

**(c) This warning**, which saves a wasted session:

> The test suite is NOT green and it is not your fault: there are 4
> long-standing failures named in the handover. Record how many tests were
> COLLECTED and how many PASSED, before and after your work, and compare
> against those 4. Other sessions are live in this tree — coordinate before
> writing to any shared file.

**How many windows.** Use **3 to 5** to start. The tool may say more are
safe on file conflicts, but every window also writes to the same few
record-keeping files, and that is the real limit. Go wider only once you are
comfortable.

**Pick jobs from different areas** where you can — one on the trading loop,
one on the health checker, one on governance. That way if two windows do
collide, it is obvious which is which.

---

## Step 4 — Judge whether a job is actually done

A window will tell you it has finished. Three things make that believable:

1. **It reports two numbers, before and after** — tests collected and tests
   passed — and the only difference is the tests it added.
2. **It wrote an addendum** to the ledger with its evidence.
3. **It says what it did NOT finish.** A job that claims everything is done is
   more suspicious than one naming two loose ends.

If a window reports "done" with no numbers, treat it as unfinished.

---

## Step 5 — Repeat

Run `--waves` again, take the next wave, open windows. Repeat until the jobs
run out.

**Expect roughly 45-50 windows of work in total**, because most jobs are too
big for one window. Running them 10 at a time means about 5 rounds instead of
24. You are buying speed, not less work.

---

## The three things most likely to go wrong

**Two windows editing the same file.** The tool prevents the predictable cases,
but its map of which job touches which file has been wrong twice already. If a
window says another session has changed a file under it, that is this. Tell the
windows to talk to each other before writing.

**A window claiming done when it is not.** This is what Step 1 fixes. After
that, the check in Step 4 is your protection.

**A window running out of room mid-job.** Each window has a memory limit. A
job abandoned halfway through is worse than one not started, especially on the
trading loop. Tell every window: *check your remaining context before starting
to build, and report back rather than start something you cannot finish.*

---

## One job to treat differently

**F19** is a tidying job on the main trading loop file. It looks low priority
and it is not: 17 of the 24 jobs have to edit that one file, so until it is
split up they mostly cannot run in parallel. Doing it early takes the whole
programme from about 18 rounds to about 5. Its groundwork is already done and
written up in the handover.

Suggested order: **F21 (the repair) → F19 (the unblock) → everything else,
wide.**

---

## Quick reference

| What you want | Command |
|---|---|
| The list of jobs | `py -3.14 tools/fold_clusters.py` |
| Which can run together | `py -3.14 tools/fold_clusters.py --waves` |
| One job in detail | `py -3.14 tools/fold_clusters.py --cluster F04` |
| Which jobs clash | `py -3.14 tools/fold_clusters.py --conflicts` |
| The rules windows must follow | `py -3.14 tools/fold_clusters.py --protocol` |
| Check nothing has been missed | `py -3.14 tools/fold_clusters.py --check` |
