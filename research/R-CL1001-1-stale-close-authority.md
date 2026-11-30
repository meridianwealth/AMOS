# R-CL1001-1: who ends a stale queued close, and where its hand goes

F265-QUEUED-CLOSE-REOPEN-ROUTE, row CL-1001. Session A2, worktree wt-A2, 2026-11-30.

The build is 967b1dfe (ledger addendum 1455). It skips a stale close and never cancels one, PROVISIONALLY. The
assistant relayed that Hussain's cancel of the 26 stale closes today was *"a one-time act on that batch. It is not a
standing rule"*. So both questions are open, and this note runs the four steps on them before the ask. The build's
own note is `research/R-CL1001-queued-close-reopen.md`.

## 1. The question

**The row, with file and quote.**
* A row that joins a cluster whose close is QUEUED leaves that close certain to fail R. Since 967b1dfe,
  `close_queue.tick` *"SKIPPED, not started and not canceled"* such a close.
* The hand stays OPEN, so `assignments.hand` refuses anyone else: *"is OPEN to {cur.session} ...; close it first,
  with a reason"*.
* The owner reads FREE, because `dispatcher.hand_busy` returns None while a close of its own is active.
* So the reopened rows are visible (`held_reading` says REOPENED), but nobody is handed them until someone cancels
  the close AND releases or keeps the hand.

**The questions.**
- **(a)** Whose act is the cancel of a stale queued close?
- **(b)** After the cancel, does the hand go back to the pool (any free session, via the batch) or stay with its
  owner?

**Four-step: step 1 of 4**

## 2. Step 1 — each option broken alone on the stores

**The stores.** All three are live and read-only, as of 2026-11-30 about 17:10Z:
- `data/governance/close_queue.jsonl` (`close_queue.fold`);
- the board (`assignments.fold`);
- the ledger.

**Measured (derived from data):**
- **Queue wait.** For closes submitted since 2026-11-16, the time from submit to first start is: n = 61, median
  **84.0 h**, p90 267.8 h, max 296.6 h. Finished runs per day over 11-21..11-30: 5, 4, 4, 3, 1, 4, 1, 1, 2, 4.
- **Outcomes since 11-16.** 49 NOT_CLOSED, 24 DIED, 11 CLOSED. **7** of the 49 NOT_CLOSED carried `BAD R`, and
  those runs used 7.4 slot-hours.
- **Stale closes.** 16 of 99 active before the cancel (addendum 1455), 0 of 83 after.
- **Today's 26 cancels.** All 26 were by amos-assistant, with the reason *"stale: rows reopened after submit; cancel
  approved by Hussain 2026-11-30"*.
  - All 26 hands were then RELEASED (`closed` with `release`).
  - **10** were handed again the same day: **4 to the same owner, 6 to another session** (F10 A8→A3, F43 A1→A8,
    F235 A12→A11, F91 A2→A14, F204 A9→A6, F46 A4→A11). **16** are still released.
- **OPEN hands per session now.** A4 15, A3 10, A5 10, A6 10, A10 8, A2 8, A8 7, A7 6, A14 6, A1 5, and 1-3 for the
  others. Most are hands with a close submitted. The vault row records 15 builders idle against 9 offered
  clusters on 2026-11-30.
- **Precedent.** F160's queued close -77 was cancelled by its OWNER's session when new rows were logged into F160
  with Hussain's go (ledger, addendum 1169: *"F160's queued close F160-20261112T130054Z-77 was cancelled with its
  reason, because it would have read the new rows unfolded"*).

### (a) Whose act is the cancel?

**A0. Nobody: the skip stands forever (as built).**
- *Breaks:* the rows stay unbuildable. The hand is OPEN, so no one else can be handed it, and the owner reads free
  and is handed other work.
- Measured: before the 26 cancels, 16 clusters were in this state. The skip saves the 7.4 slot-hours, but not the
  rows.
- **Fails alone.**

**A1. Hussain, each time (the state before today, and today's act).**
- *Breaks:* each stale close is an ask of his. About 16-26 arose over about 13 days (closes pinned 11-17..11-29),
  which is 1-2 a day.
- His word today was one act on 26.
- It does not fail on correctness. It fails on his attention, the estate's scarcest input (addendum 1134).

**A2. The owner cancels its own stale close.**
- *Breaks:* the owner may be gone, cleared, or deep in another hand. A close is submitted so that the session can
  clear (ROUTE_LINE: *"It returns at once, and the session may clear"*). Measured: 16 of today's 26 hands have no
  one on them yet.
- It works where the owner is live, which is the F160 precedent.

**A3. The assistant cancels on the `staled` row.**
- *Breaks:* it cancels another session's standing act. Is that reversible? Yes, the owner can resubmit. But the
  close loses its place, and the median wait is 84 h.
- It acts on one register reading. A row open only in the working copy (CL-890's disputed cells) could cancel a
  sound close.

**A4. The runner cancels automatically.**
- *Breaks:* all of A3's, with no one looking.
- It also writes a cancel inside a pass that must never stop a close (`run_runner`: *"never stops a close"*).

### (b) Where does the hand go?

**B1. Back to the pool (release).**
- *Breaks:* the new holder lacks the owner's context. The research record carries some of it (CL-682), but not
  all.
- It is the act the assistant chose today (26 of 26 released), and when re-handed, 6 of 10 went elsewhere.

**B2. Kept by the owner.**
- *Breaks:* one hand per context (CL-692) puts the reopened rows behind whatever the owner holds.
- Measured: owners hold up to 15 OPEN hands. Today the assistant gave 6 of 10 re-hands to someone else.

**B3. Kept while the owner is free, else to the pool** (a step-3 candidate).
- Not broken alone yet. It needs a reading of "free" that `dispatcher.freedom` already provides.

**Step 1 finding.** No single (a) option is clean.
- A0 strands the rows.
- A1 spends his attention.
- A2 fails when the owner is gone.
- A3 and A4 cost the close's place in an 84-hour queue on one register reading.

For (b), the record already shows B1 in use (26 of 26) and the pool picking another session more often than not
(6 of 10).
