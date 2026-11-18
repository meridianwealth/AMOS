# R-CL843 — who receives a reopen when the closer no longer runs (the four steps)

F91-SESSION-ACCOUNTABILITY, row CL-843. Session A2, worktree wt-A2, opened 2026-11-18.
Base: `research/R-CL818-826-843-dead-holders-and-move-correction.md` (124010c6): its Route,
Differential 2, Gap, Classification and Pre-mortem for CL-843 stand and are not repeated here.
CL-818's reading (`health/assignment_health.stopped_holder_findings`, 6163cc29, addendum 1312) is
built and folded, so every option below can rest on a reading that already runs.

The four steps, in strict order, one commit each (Hussain via amos-assistant, 2026-11-18):
(1) break EVERY option alone, measured on our stores; (2) graded sources, quoted from full text;
(3) refine and recommend; (4) pre-register, then simulate.

## STEP 1 — each option broken alone, on our stores

Measured by `research/measure_cl843_reopen_options.py` (read-only), run 2026-11-18 at about 17:45Z
on the live board (`data/governance/assignments/assignments.jsonl`, 1,459 events), the activity
records `stall_reader.load` reads (commits since 2026-10-01, builder progress, close queue), and the
session registry folder as it is now. Derived from data, those stores named.

### The options

- **(i) Status quo.** The nightly reopens onto the closer whatever the closer's state;
  CL-818 names it STOPPED_HOLDER in shadow, nothing acts.
- **(ii) Reopen, then release.** In the same nightly run, when CL-818's guarded reading says the
  closer is not running, the reopen is followed by `assignments.release` (CL-756), its `why` naming
  the reading. Two existing verbs, composed.
- **(iii) Reopen onto nobody.** A new `reopened` shape with no session.
- **(E) Leases** (Gray and Cheriton 1989, held as E in the base note). Every hand expires unless
  the holder's activity renews it.

### What the stores show (shared by every option)

**A. The 63 reopens on the board, 2026-10-03 to 2026-11-18**, by whether the session reopened onto
acted anywhere after the reopen's date, and what happened next on the cluster:

| landed on | acted after | next event | n |
|---|---|---|---|
| current name (A1-A10, amos-assistant) | yes | closed by it | 3 |
| current name | yes | closed by another | 1 |
| current name | yes | released by it | 2 |
| current name | yes | released by another | 12 |
| current name | yes | still OPEN | 7 |
| retired `prod-*` name | yes | closed by it | 2 |
| retired `prod-*` name | yes | closed by another | 7 |
| retired `prod-*` name | yes | released by another | 11 |
| retired `prod-*` name | **no** | closed by another | 5 |
| retired `prod-*` name | **no** | released by another | 8 |
| retired `prod-*` name | **no** | **still OPEN** | **5** |

- **18 of 63 reopens (29%) landed on a session that never acted again.** All 18 are retired names.
  13 were cleared by another hand after **0, 0, 2, 5, 6, 6, 7, 7, 7, 7, 7, 10 and 11 days**
  (median 7). The other 5 are OPEN now: F05, F139, F147, F148 and F89, on prod-2f, 0d, 3c, 6c and
  55, the same five CL-818 names STOPPED_HOLDER.
- All 25 reopens onto a current name landed on a session that acted again. 12 of those were
  released by another session on 2026-11-17: the CL-756 repair, where the nightly reopened a
  release onto its releaser. Those 12 say nothing about who should receive a reopen.

**B. The pool a release goes to.** 96 releases on the board; 29 re-handed (all within a day);
67 never re-handed. **45 clusters are released now, never re-handed, and still hold open rows**,
which equals the nightly's ORPHAN 45 of 2026-11-18 (`data/health/harness_ledger.jsonl`). The
dispatcher hands only inside an approved batch (`governance/dispatcher.py` docstring, R-CL658-1)
and never picks a cluster OPEN to anyone (`dispatcher.py` `held = {k: ... if h[-1].state ==
"OPEN"}`). So a pooled cluster waits for the assistant to batch it; an OPEN one can never be picked.

**C. The registry now.** 12 names, all LIVE: A1-A10, amos-assistant and live-review. All 13 live
processes started after the 15:46Z machine stop, **first 15:50Z (amos-assistant), last 15:54Z
(A8, A9, A10, live-review): a 4-minute window**. 16 OPEN-hand holders; 11 read running; the five
`prod-*` read not running. **The registry keeps no history**: the folder holds only current
entries, so no store records what it read at a past nightly.

**D. Leases renewed by any activity of the holder**, over the board's 419 hands:

| lease L | hands of a holder who acted again later, expired anyway | hands of a holder who never acted again, expired |
|---|---|---|
| 24 h | 257 | 17 |
| 48 h | 205 | 24 |
| 72 h | 66 | 35 |
| 120 h | 12 | 59 |
| 168 h | 0 | 52 |

(The never-acted column is not monotone in L because a hand closed by another before the lease
ran out is not counted as expiring.)

### The breaks, option by option

**(i) Status quo.**
- **B1 — strands the work on a name nobody runs.** 18 of 63 reopens (29%). 13 were cleared by
  hand after a median of 7 days; 5 are stranded now. Measured (A).
- **B2 — the dispatcher cannot reach it.** An OPEN hand is never picked (`dispatcher.py` `held`),
  so the work moves only when a person notices. Read from code.
- **B3 — the board misreports.** It shows the cluster in progress under a name that is not
  running. CL-818 now names it, in shadow, so the misreport is visible, but nothing moves.
- Holds: it never takes work from a live session, and it makes no new act.

**(ii) Reopen, then release.**
- **B4 — the guard is one LIVE entry.** After a machine stop, sessions restart one by one. On
  2026-11-18 amos-assistant was up at 15:50Z and the A-sessions at 15:52-15:54Z. A nightly inside
  that window reads the registry as MEASURED (one LIVE entry) and every A-session as not running,
  so it would pool every reopen of the night onto nobody. The window is short (4 minutes measured,
  once), but the error is a burst, not a single item. Measured (C).
- **B5 — no history, so no false-pool rate.** The registry keeps no history (C), so the rate at
  which (ii) would have pooled a live session's reopen cannot be measured on our stores. On the
  board, every one of the 25 reopens onto a current name went to a session that acted again (A).
  None of them should have been pooled, and whether (ii) would have pooled any depends on a
  reading nobody kept.
- **B6 — the pool is deep.** A pooled reopen joins 45 released clusters with open rows (B). It
  becomes visible as ORPHAN and pickable by a batch, but nothing hands it sooner than the
  assistant's next batch.
- **B7 — a closed-then-reopened session loses context.** A session that is closed for the
  evening and resumes under the same name finds its reopened cluster pooled. Its research notes
  and progress rows survive (the builder log, `research/`); only the hand moves.
- Holds: accountability survives. The `reopened` event still lands on the closer, and the
  scoreboard (`assignments.scoreboard`, `s["reopened"] += a.reopened`) still charges it. A
  release is never reopened onto its releaser (`assignments.reopen`, CL-756), so the nightly
  cannot loop. It adds no number and no event shape.

**(iii) Reopen onto nobody.**
- **B8 — duplicates an existing module.** "Held by nobody" already exists as a release
  (CL-756). A second shape for the same state is the checklist's "an existing module it
  duplicates". Read from code.
- **B9 — loses the charge.** The scoreboard charges a reopen to `a.session`, the assignment's
  holder. A reopen with no session either charges nobody, which loses F91's own measure
  (accountability), or needs a new field carried into the fold and the scoreboard. Read from code
  (`assignments.fold`, the `reopened` branch; `scoreboard`).
- **B10 — every reader changes.** `fold`, `scoreboard`, `dispatcher` (`held`), `stall_reader`
  (`board_hands`) and `assignment_health` all read `session` off the current assignment. Read
  from code.
- **B11 — it would take reopens from live closers too, unless it is gated.** As an
  unconditional rule, it would take all 25 current-name reopens from sessions that acted again,
  including the 3 they closed themselves within 0-4 days. Gated on the CL-818 reading, it is (ii)
  with a new shape, and it carries B4 and B5 as well.

**(E) Leases.**
- **B12 — no safe lease is fast.** The first lease with no false expiry on the board is 168 h.
  At 120 h, 12 hands of returning sessions expire. At 72 h, 66 do. At 168 h a dead holder's hand
  expires 7 days after its last act, which is **no faster than the status quo's hand-pooling
  (median 7 days, A)**. Measured (D). This agrees with the base note's silence measurement
  (resumed gaps up to 164 h).
- **B13 — scope.** A lease governs every hand, not reopens. That widens CL-843 to a change in
  what holding a hand means, which is the board's ruled shape (CL-756 release, the
  close-claims-a-finish rule). It is "a settled ruling it re-opens".
- **B14 — activity is not liveness.** A session waiting on a ruling is alive and silent. That is
  why the base note took the registry over silence (Differential 1b, rejected).

### Step 1 result

| option | breaks | survives as |
|---|---|---|
| (i) | B1 (29% stranded, 5 now), B2, B3 | the fallback: it never takes a live session's work |
| (ii) | B4 (the burst after a stop), B5 (unmeasurable false-pool rate), B6, B7 | the candidate, if B4 and B5 can be closed in step 3 |
| (iii) | B8, B9, B10, B11 | dropped: (ii)'s effect with a new shape and a lost charge |
| (E) | B12 (no faster than (i) at a safe lease), B13, B14 | dropped: it re-opens a ruled shape for no speed |

Step 2 researches at B4 and B5 (failure-detector completeness and accuracy, and a startup grace
period), and at B12 (leases), from full text.
