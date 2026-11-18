# R-CLEAR-PER-CLUSTER — one cluster per context window: how to enforce the clear

Session A10, worktree wt-A10, 2026-11-13. Research and design only. **Nothing is built until Hussain rules.**
His words, through amos-assistant: *"sessions can take more than one cluster but not in the same context window.
so we should still be clearing context after every cluster is built and submitted"*, then *"we have to enforce
clear. see how we can do it"*.

## 1. What a clear is, measured and sourced

| Fact | Source | Grade |
|---|---|---|
| `SessionStart` fires with `source` one of `startup`, `resume`, `clear`, `compact`, `fork`; `SessionEnd` has `reason` `clear` | hooks reference, code.claude.com/docs/en/hooks, fetched 2026-11-13 through a summarising fetch, so the wording is to be re-read on the raw page before it is quoted in code | B (the vendor's own documentation of its product) |
| The docs do NOT say whether `/clear` changes `session_id` | same page: silent | — |
| **`/clear` changes the session id, and the process registry follows it** | measured on this machine: pid 93208 started 2026-11-11 14:04 UTC as session a2f1b0d5 (its transcript's first line is 14:04:06), and the same pid's registry file `~/.claude/sessions/93208.json` now reads `sessionId` effb29fd, a context that began with `/clear` on 2026-11-12 | D |
| **Compaction keeps the session id** | measured: 7 transcripts since 2026-11-09 hold a compaction marker and continue in the same file, this session's among them | D |
| `--resume` reuses the id; `--fork-session` is the documented way to get a new one on resume | CLI reference, same fetch | B |
| No hook, flag or tool can type `/clear` | hooks and CLI reference: silent | — |
| No environment variable carries the local session id | same pages: silent (`CLAUDE_ENV_FILE` exists for SessionStart hooks, and not in a PowerShell hook) | — |

**So the session id IS the context window.** It is new at startup and at `/clear`, and unchanged by compaction and
resume. A tool already reads it without any hook: `adaptive_apex/governance/session_identity.py` `observed` walks
the caller's process ancestry to the registry file, whose entry carries `sessionId`. The commit route's
`Session-Observed` trailer is written from the same reading.

**Against the sketch's hook store.** A SessionStart hook writing (name, session_id, source, time) is not needed. The
registry file answers "which context is calling" at the moment of the act, and a hook store would be a second copy
that a failed or edited hook leaves stale (the hooks sit in a file a session can edit, R-LAW-3).

## 2. The rule proposed

**A context may claim for build one cluster only.** At `tools/fold_claim.py claim`, the tool reads the caller's
observed session id and writes it on the claim row (`context`). A claim on cluster B is REFUSED when an earlier
claim row carries the same `context` and another cluster A. The refusal names A and the act: report to
amos-assistant, so Hussain clears this session.

- The claims ledger stores neither a context id nor a time today (2,265 rows, read 2026-11-13), so the rule starts
  at its own build. Rows without `context` are ignored.
- It needs no clock and no hand time. The board's hand rows carry a date and no time (measured for CL-668).
- The tool refuses; the hook only presents. That follows A7's finding, as amos-assistant relayed it, that hooks route and detect and tools refuse.

**Exemptions the break test forced (section 4):**
1. **A red that came back.** A cluster whose newest close reads NOT CLOSED may be claimed in any context of its
   owner. Otherwise a session on its next cluster could not fix the red the dispatcher just returned to it.
2. **A caller with no observed session** (Hussain's own terminal) is not refused, as on every other route.
3. **A session whose board role is not engineering** (amos-assistant) is not refused: it holds many clusters as a
   placeholder and builds none.

## 3. Replay on the transcript store (2026-11-09 to 2026-11-13)

Method: every transcript under the estate's project folders touched since 2026-11-09 (302 files, 41 project
folders), read for `fold_claim.py claim <cluster>` in a shell call, grouped by transcript file (one file is one
session id).

- **61 contexts claimed for build.**
- **7 claimed more than one cluster in one context:**
  - amos-assistant: five clusters in one context;
  - prod-8a: twice (F10 then F144; F145 then F146);
  - prod-6c: F148 then F140;
  - A1: F119 then F159;
  - A6: F141 then F17;
  - A10: F160 then F140, this session, on a relayed "fix it asap".
- **So 6 of 60 engineering build contexts (10%) started a second cluster without a clear.** The rule would have
  refused each. These are the cases it exists for.
- **False refusals: 1 of 61, the assistant's,** removed by exemption 3. Not measured: whether any second claim was
  a fault-door line logged into another cluster and not a build. The claim would have to be read by hand.
- **Not seen by the rule:** research on a second cluster, which claims nothing (section 5).

## 4. Break test

| Case | Reading | Verdict |
|---|---|---|
| compaction | the id is unchanged, so a compacted context is still one context | holds (D) |
| resume after a crash | `--resume` keeps the id: the same cluster continues, a new one is refused, and the old context is loaded, so that is right | holds (B, not measured here) |
| a re-hand of the same cluster | the key is the cluster, so it is the same cluster | holds |
| a cluster handed to a brand-new session | no earlier row carries its id | holds |
| a red returns to an owner now on its next cluster | REFUSED by the plain rule; this is what forced exemption 1 | fixed by exemption 1 |
| research-only hands | no claim, so no refusal and no detection | LIMIT (section 5) |
| the assistant's placeholder session | refused by the plain rule (1 of 61) | fixed by exemption 3 |
| worktrees | the registry is per process, not per tree | holds |
| declaring another name | the key is the OBSERVED id from the process tree, not the declared name | holds |
| a tool run outside the session's process tree (a detached child) | reads as unobserved and is not refused | LIMIT: detected, not prevented, as 28.F(iii) is |
| a session editing the tool | one account runs everything | LIMIT, the same as every route |
| urgent work Hussain directs into a busy context | refused until he clears | his decision 2 below |

## 5. What it does not enforce

- **"Built AND submitted."** The rule fires at the next cluster's first claim. It does not force the submit.
- **Research in the old context.** A session can read and write notes for cluster B after building A, and nothing
  refuses it. A detection is cheap if wanted: the nightly can name every session id whose commits serve two
  clusters, once the commit trailer carries the id.
- **The wait itself.** A session cannot type `/clear`. Under enforcement a refused session stops and waits for him.

## 6. Cost in typed acts, and the launcher

Measured rate: 61 build contexts over five days, about 12 a day.

| Option | What Hussain types | What it stops |
|---|---|---|
| **A. Enforce at the claim** (section 2) | one `/clear` (plus `/build-method`) per cluster, about 12 to 24 typed acts a day, each at a moment a session is already waiting for him | a second cluster in one context: 6 of 60 in the replay |
| **B. A fresh process per cluster** (`research/R-HANDSOFF-LAUNCHER.md`) | none per cluster | the same, by construction: a new process is a new context |
| **C. Detect only** (the nightly names contexts serving two clusters) | none | nothing; it reports |

`research/R-HANDSOFF-LAUNCHER.md` section 7 recommends its variant A first and defers the headless variant until a
replay and a message test exist. **The launcher is the real answer to "enforce clear"**, because it removes the
typed act that enforcement otherwise multiplies. **Option A is the small build that holds until then**, and the
two do not conflict: under the launcher every claim is a context's first.

## 7. Decisions that are Hussain's

1. **A, B or C.** Recommended: A now, B as its replacement once the launcher's own tests exist.
2. **Urgent work in a busy context.** Under A, either he always clears first, or the assistant may record a
   one-time waiver row on the board quoting his word. Recommended: no waiver. One clear is cheap, and a waiver is
   the loophole the six cases went through.
3. **Whether the three exemptions stand as written** (a returned red; his own terminal; a non-engineering role).

## 8. If A is ruled, the build

- `fold_claim` writes `context` on each claim row and refuses a second cluster.
- Plants: a second cluster in one context is refused; the same after a compaction is refused; a new id is granted;
  a returned red is granted; the assistant's role is granted.
- A replay gate over the transcript store reproduces section 3's counts.
- The start hook's text is unchanged.

## 9. Dated addition, 2026-11-13 — door and fold claims, measured (amos-assistant's question)

**Question:** was any second claim in the six cases a fault-door line and not a build? If so, the rule would refuse
logging a fault, which must never happen.

**Measured** (the same transcripts, each claim's `--file` and `--fn` units read):
- In all six contexts the SECOND cluster's claims held code units. None was door-only, so each was a real second
  build.
- But bookkeeping-only claims do occur, and the plain rule would mishandle both kinds found:
  - prod-8a's context 1d4cd2c1: its FIRST claim, on F10, held only `id_registry.py` and `test_one_register.py`.
    That is the fold of a cluster built in an earlier context. Its F144 build then followed. The plain rule counts
    F10 as the context's cluster and refuses F144, which is a FALSE refusal.
  - This session: a door claim for CL-692's lines under F172 (`benchmark.py`, `fold_clusters.py` and this note).
    The plain rule would refuse it, which is refusing the fault door.

**Correction to section 3:** 1d4cd2c1 was one build, not two. **5 of 60 engineering build contexts (8%)** started a
second build without a clear, not 6.

**The rule, amended:** only a BUILD claim counts and only a BUILD claim is refused. A claim is a build claim when it
holds at least one unit outside the record set. The record set is:
- the fold's shared files (`fold_clusters.SHARED_WRITES`: the id registry, the one-register test, the cluster table);
- the benchmark's `FAULT_CLASS`;
- the ledger;
- research notes.

A claim of record units alone (a door line, a fold, an addendum, a note) is never counted as the context's cluster
and never refused, under any cluster. A fault can always be logged, and a fold can always be finished in a fresh
context before the next build.

**What that opens, stated:** a session could write a research note for a second cluster in the old context. That
is section 5's research limit again, not a new one.

**Plants to add if A is ruled:** a door-only claim under a second cluster is granted; a fold-only claim followed by
a build is granted; a build claim after a build claim is refused.

## 10. Dated addition, 2026-11-13 — the ROUTE and the SWITCH (Hussain chose A; design for his ruling, nothing built)

His words, through amos-assistant: *"yes. but if its refused. how wil the refusal route towards me? and can it be like
a switch as well so if i need to automate it and let the clusters build without context clearing i should be able
to"*.

### 10.1 The route

1. **The refusal text**, printed by `tools/fold_claim.py` and nothing written to the claims ledger: *"REFUSED
   (one cluster per context, CL-692): <session> already built <cluster A> in this context window; report to
   amos-assistant so Hussain clears this session"*.
2. **One record row per refusal**, append-only, in a governance record of its own beside the claims ledger:
   session, observed context id, cluster A, the refused cluster B, the time. It is written under the record's
   lock, as one line.
3. **amos-assistant relays it** and marks it relayed (an `ack` verb, on the pattern of `close_queue.py report --ack`).
4. **The backstop is a P1 page.** A refusal unrelayed for `CLOSE_UNRELAYED_PAGE_S` (3,600 s) pages Hussain, through
   a rule written on the pattern of `adaptive_apex/alerts/rules.py` `close_results`, with its words in
   `adaptive_apex/alerts/wording.py`: who is waiting, on what, and that the act is his `/clear`.
5. **The start hook** prints the session's own unrelayed refusal at its next start, so a session that resumes
   without being cleared is told why it is still refused.

**Break test: a refused session that never messages.** The record row exists without the message: the refusal is
written BEFORE the text is printed, so a session that ignores it changes nothing. The page fires after an hour. Cost
to him: one page read, and one `/clear` plus `/build-method`, the act the refusal exists to ask for.

### 10.2 The switch

- **One state, read from a record and not from a file a session edits:** the fold of an append-only flip record in
  the governance data folder. Each flip row holds the new state (ON = refuse; OFF = record only, option C), the
  authority token, who ran it, and the time.
- **No valid flip means ON**, as he ruled.
- **Flipped by one verb** (on the pattern of `tools/release.py adopt --by`): the token must be an `ADD-N`, a
  `R-...-n` or an `RT-n` that the COMMITTED ledger records RULED or RATIFIED by Hussain, AND whose text names the
  switch and the state, as `adopt_authority.resolve` requires a ruling to name the release. A name is not an
  authority, and a refused session has no such ruling to cite.
- **The reader re-checks every flip's authority when it reads**, not only when it is written. A row appended by
  hand, without the verb or with a token that does not resolve, is IGNORED (the state stays as it was), and the
  nightly names it. So editing the record cannot flip the switch either.
- **OFF** records every second build claim as a refusal row would be recorded, marked "recorded, not refused". The
  nightly lists every context that served more than one build. That is option C.

**Break test:**

| Case | Result |
|---|---|
| a flip with no ruling | the verb refuses; a hand-written row is ignored at read and named by the nightly |
| a ruling that says "yes" without naming the switch | does not resolve, the same as an adopt token that does not name its release |
| the switch read from a release versus the working tree | `fold_claim` is run from each session's own tree, so its code is the working line's, not a release's; the flip record lives under `data/`, which a release reaches through its junction, so both read one record. The nightly runs from the release, so its listing is live only once a release carrying the reader is adopted (stated, F109) |
| a crash mid-flip | a flip is one line written under the record's lock; a torn last line does not parse and is ignored, so the state stays the previous one, and the nightly names the torn row |
| a crash between the refusal row and the printed text | the row is already written; the session prints nothing, and the page still fires |

### 10.3 What each costs him, in typed acts

| State | Per cluster | Per refusal | Per flip |
|---|---|---|---|
| ON (refuse) | one `/clear` + `/build-method`, about 12 to 24 a day at the measured rate | one page to read; the replay suggests about one a day (5 in five days) | — |
| OFF (record only) | none | none; the nightly lists them | — |
| flipping either way | — | — | one sentence of ruling through amos-assistant, which the assistant records; the verb is then run by the assistant, not by him |

### 10.4 Decisions for his ruling (before any build)

1. The route as written (refusal record, assistant relay, page after an hour, start-hook line).
2. The switch as written (default ON; flipped only by a resolving ruling naming the switch and the state; hand
   edits ignored and named).
3. Whether the verb that flips it may be run by amos-assistant on his recorded ruling, or only by him at his own
   terminal. Recommended: by the assistant, since the authority is the ruling and not the hand that types it, as
   for `adopt`.

## 11. Dated addition, 2026-11-13 — waking amos-assistant on a SUBMIT and on a REFUSAL, and what a wake costs

Hussain, through amos-assistant: *"do we need hooks for this as well so once close is submitted the hook calls for you
to make extra sure we are getting the message. i dont wanna leave it to chance and waste time"* and *"can we do proper
research and break test it? and also does the close results watcher cost us tokens?"*

### 11.1 Does it need a hook?

**No new hook.** A hook runs inside the session that owns it.
- The estate's own re-arm hook (`tools/hooks/close_rearm.py`) quotes the hooks reference: an `asyncRewake` hook
  that exits 2 *"wakes Claude immediately even when the session is idle"*. That is the session running the hook.
- So a hook in a BUILDER session cannot wake the assistant. It could only write something the assistant's side
  reads, and the submit already writes exactly that: `tools/close_queue.py submit` appends its `submitted` row to the
  close record before it prints anything.
- So the source is the record, and the question is who READS it and how fast:
  - the assistant's existing `wait` (re-armed by `close_rearm.py` on start, compact and Stop), or
  - the alerts daemon, a standing loop under `scripts/daemon_manager.py` with its own P0 down-alarm, which no
    session's health can stop.

### 11.2 Does the watcher cost tokens?

**Waiting costs nothing.** The waiter is an operating-system process blocked on the record. No model runs while it
waits.

**Each exit costs a full assistant turn,** measured on the assistant's newest transcript (9f5827d9, read 2026-11-13):
- **a median of 23 API calls per wake turn** (p90 33), over 7 wake-like turns, a small sample;
- a **median context of 295,417 tokens per call** over the last 400 calls (A1 measured 556,178 earlier), almost all
  of it served from cache;
- a **median output of 500 tokens per call**;
- 1 of 466 call gaps was over an hour, so the 1-hour cache almost never expires mid-day. A gap that does expire
  rewrites the whole context at the cache-write rate.

**Prices** (Anthropic list prices per million tokens, from the Claude API skill's model table, cached 2026-11-03; not
fetched live):
- Opus 5.5: $4 input, $20 output, $0.20 cache read.
- Fable 5.2: $8 input, $40 output, $0.20 cache read.
- A 1-hour cache write is 2x the input price.

Which model the assistant runs is not measured here. Whether these sessions are billed per token or against a plan's
usage limit is not recorded in the estate. On a plan, the figures below are a share of the limit, not dollars.

**Per wake, Opus 5.5, at the 295k median:**
- 23 calls x 295k cached x $0.20/M = $1.36;
- writes of about 3k new tokens a call at $8/M = $0.55;
- output 23 x 500 x $20/M = $0.23;
- **total about $2.1 a wake**, or about $3.3 at A1's 556k. At Fable 5.2, about $2.9 (295k).

**Per day:**

| Wake source | Wakes a day (measured on the close record, 2026-11-10 to 12) | Cost a day, Opus 5.5 at 295k |
|---|---|---|
| finished closes (today) | about 20 | about $42 |
| + every submit | +18 to 38 | +$38 to $80 |
| + refusals (section 3's rate) | +about 1 | +$2 |

### 11.3 The options

| Option | Wakes a day | Cost | Latency to Hussain | Notes |
|---|---|---|---|---|
| sketch: watch also exits on every submit and refusal | 40 to 60 | about $84 to $124 | seconds plus a relay turn | doubles the assistant's spend to deliver a sentence that needs no judgment |
| (a) batch: one wake per N minutes carrying everything new | at most 60/N an active hour | saves each wake's fixed calls, not per-item work | up to N minutes | trades his waiting for tokens |
| (b) coalesce: wait about 2 minutes after a first event for others | bursts become one | small: bursts are a minority of days | about +2 minutes | cheap to add to any option |
| (c) clear the assistant's context more often | unchanged | per-call cost scales with context; 295k down to 100k cuts the cached-read part about 3x | unchanged | the biggest lever on EVERY wake; free |
| **(d) submits straight to his phone from the alerts layer** | **0 for submits** | **no tokens** | the alert queue's own cadence | *"<session> submitted <cluster>: clear it"*; the assistant still wakes on refusals and on finished closes, as today |

**Recommended:**
- **(d) for submits.** The only content is "this session is done, clear it", which needs no model.
- **The existing watch for finished closes and refusals.** About 21 wakes a day, unchanged from today plus one.
- **(c) as standing practice for the assistant.**
- **(b) inside the alert rule** for bursts.

That puts the clear request in front of him without leaving it to the builder, and without paying a model to relay
it.

### 11.4 Break test

| Case | (d) for submits | the watch for refusals and finished closes |
|---|---|---|
| the assistant's session is down | unaffected: the alerts daemon sends | no wake; the refusal's and the finished close's own P1 pages fire after an hour from the alerts daemon |
| the assistant's context compacts mid-wake | unaffected | `close_rearm` re-arms on compact; the `noticed` row was written before the report printed, and `report` keeps it until acked, so a lost turn is recovered from the record, and the hour's page backstops |
| a burst of five submits | five rows; (b) coalesces them into one message within its window, inside the queue's send budget (fewer than 10 sends in 10 minutes, `alerts/queue.py`) | one waiter exits on the first and its report carries every unnoticed close |
| the watch's lock held by a dead process | — | the lock is a file lock held by the waiter's open handle; the operating system releases it when the process dies (Windows `msvcrt` locking, B), and CL-632's session-gone exit releases it when the session ends. To be planted in the build, not assumed |
| duplicate wakes | the alert key is the submit's job id, so it is sent once | one waiter by the lock; one `noticed` row per close |
| the page fires while the assistant is relaying | — | `close_results` pages a close only while it is unreported an hour after finishing, so a relay that has not acked can draw one duplicate page. Fix in the build: the assistant acks when it STARTS relaying |

### 11.5 Decisions for Hussain

1. Submits to his phone from the alerts layer (d), instead of waking the assistant. Recommended.
2. The refusal wakes the assistant through the existing watch, with the hour's page as backstop. Recommended.
3. Whether the assistant's context should be cleared on a standing rule, to cut every wake's cost (c). Its own
   decision; recommended.

## 12. Pre-registration of the build (2026-11-13, after Hussain's ruling, before any code)

RULED: *"A10's recommendation is accepted"* (amos-assistant's ledger note dba4b93c under addendum 1182), on all five
decisions of sections 10 and 11.

* **C1, one build per context.** `tools/fold_claim.py claim` reads the caller's OBSERVED session id
  (`session_identity.live_reading`), writes it as `context` on the claim row (`fold_claims.claim`), and asks
  `adaptive_apex/governance/clear_rule.py` `decide` before claiming. A BUILD claim, meaning one holding a unit
  outside the record set, is refused when a granted build claim of the same context names another cluster.
  - *Plants:* a second build in one context is refused; the same context after a compaction (the same id) is
    refused.
  - *Twins:* a new id is granted; the same cluster again is granted.
* **C2, record-only claims.** A claim of record units alone is never counted and never refused. The record set: the
  fold's shared files (`id_registry.py`, `test_one_register.py`, `fold_clusters.py`), `benchmark.py::FAULT_CLASS`,
  the ledger, `CLAUDE.md`, `POINTERS.md`, `FIX_DRILL.md` and `research/*.md`.
  - *Plants (section 9's three):* a door-only claim under a second cluster is GRANTED; a fold-only claim then a
    build is GRANTED; a build after a build is REFUSED.
* **C3, exemptions.** Each is granted:
  - a returned red: the newest close of the cluster's current hand reads NOT CLOSED, DIED or REFUSED;
  - an unobserved caller;
  - a session whose board role is `assistant`.
* **C4, the route.** The refusal row is written BEFORE the words print. The words name the session, the cluster
  built and the act. `tools/clear_rule.py ack` marks a refusal relayed. The alert rule `clear_rule` pages P1
  `clear_refused:<id>` for a refusal unacked after `CLOSE_UNRELAYED_PAGE_S`, with a WORDED entry. The start hook
  prints the session's own unrelayed refusals.
* **C5, the switch.**
  - It is the fold of an append-only flip record. No valid flip means ON.
  - A flip is valid only when `adopt_authority.resolve` authorises its token against the COMMITTED ledger, with
    the binding name `CLEAR-SWITCH-<ON|OFF>` that the ruling's addendum must name.
  - `tools/clear_rule.py flip` refuses an invalid token, and refuses any Claude Code session but amos-assistant.
  - A hand-written or torn row is ignored at read and paged P1 `clear_switch:<n>`.
  - With OFF, a second build is RECORDED, not refused, and listed P2 `clear_recorded:<id>` in the daily digest.
* **C6, the submit to his phone.** `tools/close_queue.py submit` records the submitter's context on its row. The
  alert rule pages P1 `clear_submit:<job>` once the submit is `SETTLE_S` (120 s, chosen a priori so a burst
  lands in one pass) old, while the submitting session's live registry entry still carries that context. It
  resolves when the session is cleared or gone. The assistant is not woken.
* **C7, the replay gate** `scripts/mc_cl692_clear_rule.py` runs `decide` over the transcript store since 2026-11-09
  and must reproduce section 9's counts: 5 engineering second builds refused, 0 record-only claims refused, the
  assistant exempt.

*Dated note, 2026-11-13, during the build:* C6 as built differs in one place from section 12. `tools/close_queue.py submit` writes the context as its OWN `context` row beside the `submitted` row, not as a field of it, so `adaptive_apex/governance/close_queue.py` is untouched; A9 held that module for F140. `close_queue.fold` ignores the row, and the alert rule reads a context from either. The pinned test is `test_c6_the_context_row_beside_a_submit_is_read_and_the_queue_ignores_it`. The replay gate's I3 was also amended on its first run, because the assistant's real claims were one build plus record-only claims; see the gate's docstring.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| B | hooks reference, code.claude.com/docs/en/hooks, fetched 2026-11-13 through a summarising fetch, so the wording is to be re-read on the raw page before it is quoted in code (line 12) |
| B | CLI reference, same fetch (line 16) |
