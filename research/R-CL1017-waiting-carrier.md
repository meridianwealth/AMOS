# R-CL1017 — who holds a register item whose residue waits on data (F72 / CL-1017, register Z02 `M14-E24`)

**Four-step: step 1 of 4**

Session A13, worktree wt-A13, 2026-12-02. Handed by the dispatcher (F160 / CL-658) at A13's F10 close
submit, from batch B-2026-12-02b (Hussain, 2026-12-02: *"all 14 with the four research ones built
provisionally"*), labelled RESEARCH ONLY to station 3 because CL-1017's Needs-a-ruling cell reads YES.
amos-assistant's standing word (2026-12-01): solve the ruling with graded research, build the
recommendation PROVISIONAL with its break-test, and stop only at an act that is Hussain's own.

**The row, quoted** (vault `05-build/open-items.md`, CL-1017): *"register item Z02 (`M14-E24`) reads OPEN
with no open carrier once CL-992 folds: E2-4 scores only when a consistent effective-vs-quoted divergence
exists, and since CL-992 every live fill reaches the execution record with its quote, but no live fill
exists at Stage 0, so the item's residue is waiting on data and nobody holds it (CL-961)."* Its
Needs-a-ruling cell: *"PROVISIONAL carrier (amos-assistant 2026-12-01, option 1): whether a data-waiting
register item carries a CL row is with Hussain"*.

**The register item, quoted** (vault `05-build/open-items.md`, Z02): remedy *"more fills — NOT live
trading, and NOT an order"*, gate `m14-stage-1`, done-when *"E2-4 scores once a consistent
effective-vs-quoted divergence exists"*.

**Settled rulings this note does not re-open** (R2, each read at its line):
- CL-39 sub-ruling 7 (ledger, dated note of 2026-10-09 under addendum 665): *"waiting on data is good but
  the wiring has to be done properly so it comes into the fault log as a data issue or the capability
  register as a missing item so we can see what the opportunity cost it and fix it."* Its scope as ruled
  is *"the CL-39 build and every WAITING ON DATA state the gate writes"* — the creation gate's states, not
  a register item; it is read here as the nearest ruled intent, not as already governing Z02.
- CL-703 (addendum 1189): a ruling that holds a row's question to a named later occasion is the state
  DEFERRED, written only by `tools/record_ruling.py --deferred-to` and *"REFUSED unless the addendum's own
  RULINGS words defer the row"*; its LEFTOVER: *"no reader of an occasion's arrival; the watch lists it and
  the assistant raises it ... LIMIT - measured: occasions are free text"*.
- CL-961 (F74): a register item open with no open carrier is work nobody holds; the close's R check fails
  a hand whose fold leaves one.
- Ledger 113629 (A12, 2026-12-01): closing M14-E24 on the CL-992 build was relayed and WITHDRAWN as untrue.
- Addendum 18/19 (2026-08-07): three IBKR execution probes at £100 notional each, RULED (basis (b)); none
  has written the execution record (M1 below).

## 1. Step 1 — the measurement, and every option broken alone on our stores

`research/measure_cl1017_waiting_carrier.py` (read-only; run 2026-12-02 ~18:40Z against the live tree
`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`, code at 7a20644f). Every figure below is **derived from
data** from it.

### 1.1 What the stores say today

| # | Measured | Value |
|---|---|---|
| M1 | `data/forward/execution_quotes.jsonl` (the execution record E2-4 reads) | ABSENT; `read_executions` = 2 historical (§32's ISUS legs), 0 non-historical, 0 measurable non-historical |
| M2 | E2-4's inputs | exactly §32's two legs, as before CL-798: it cannot move until a measurable non-historical execution exists |
| M3 | F72's rows and their reading | rows 227, 530, 798, 904, 992, 1017; `open_rows` reads 992 and 1017 open. CL-992 is open only until the close's runner applies its committed fold note (`fold_notes/F72-FILL-CAPTURE-UNSCHEDULED.json`, `"992": "DONE"`, addendum 1443; the close subtracts a committed fold note, CL-676), so the hand's residue is CL-1017 alone |
| M3 | DEFERRED ids on the record; clusters the dispatcher holds for a deferral | `CL-221` only; `deferred_held` = {} (F72 is not held) |
| M4 | F72 in the live assignments store | handed 6 times, closed 5: amos-assistant, A9, amos-assistant, A12, A12, **A13 (today, at the F10 close submit)** |
| M5 | register items open with no open carrier (CL-961) | 6 (CP-POSTONLY, CR-BARCLOSE-OWNER, CR-BOUNDARY-OWNER, CR-CHECK-CAN-ANSWER, CR-PILOT-TRADE-UNIT, HC-GOV-INTERVAL); M14-E24 is not among them because CL-1017 carries it |
| M5 | `CARRIES` in `tools/fold_clusters.py` | 49 entries, 24 of them open; M14-E24's carriers 798, 992, 1017 (992 and 1017 open) |
| M6 | DEFERRED occasions on the watch, and readers of their arrival | 1 (CL-221, *"once the first strategies are promoted to T2 and Stage 1 is exited (scripts/score_milestone.py reads the exit; declaring it is Hussain's)"*); no code anywhere reads whether an occasion has arrived (grep of `adaptive_apex/`, `scripts/`, `tools/` for an occasion-arrival reader: none; the CL-703 LEFTOVER says the same) |

Where the event comes from: the production `LiveBot` defaults `validate_only=True`
(`adaptive_apex/runtime/live_bot.py:91`), so no live order fills at Stage 0; the probe runner
(`scripts/run_execution_probe.py --confirm`) places a REAL order and is Hussain's act. Either source
writes the record (`SOURCES = ("probe", "history", "live")`, `execution_record.py:75`). The event E2-4's
re-score waits on is therefore **a fact in one store**: the first measurable non-historical row.

### 1.2 Route (R4), the gap and the differential

- **Route.** Step 2, the failing thing's own docstring: `handoff_check.py:831`, *"close the item with its
  evidence, or give its residue an open carrier"* — two exits, neither for a residue whose condition is
  data. Step 4, who consumes: the dispatcher (`dispatcher.pick_next`) hands any cluster with an open,
  undeferred row, so a data-only carrier is handed as work (M4). Step 6, the ledger: CL-703 built the
  state for "ruled, held to an occasion", with no reader of arrival (its LIMIT). Answered at step 6.
- **Differential.** (a) *A missing record state* for "waits on data": refuted — CL-703's DEFERRED is that
  state for a question held to an occasion, and it already does what a waiting carrier needs (not asked,
  not handed, stays an open carrier). (b) *A missing reader of the occasion's arrival*: supported — M6, and
  for this row the occasion is machine-observable (M1), unlike CL-221's, which is Hussain's declaration.
  (c) *A missing ruling*: supported — the deferral is written only from his words (CL-703's refusal), so
  CL-1017 cannot enter the state without them.
- **Gap (R3).** What is missing: a way for a register item whose only residue is data to be HELD without
  being HANDED, and a reader that says, from the store, when that data has arrived. What the estate does
  today in its absence: it hands the carrier to a session as work (six hands of F72, M4), the session can
  build nothing, and when the first fill lands nothing notices — E2-4 would be re-scored only if someone
  happened to run the harness.
- **Classification** (delegation interval). Recording a deferral is Hussain's ruling (the ask). A reader
  that REPORTS an occasion's arrival from a store moves no money, places no order, adds no number to a
  decision path and amends nothing: engineering, buildable provisionally. Running a probe is his act and
  is not proposed here.
- **Pre-mortem** ("it failed in a month: why?"). (i) the reader said ARRIVED on a historical or unmeasurable
  row, and a re-score ran on nothing new; (ii) the store was unreadable and the reader said "not yet",
  hiding a fill; (iii) the reader was registered for a row whose cell was never deferred, so a live
  question read as parked; (iv) the dispatcher released the cluster on ARRIVED without his word, re-opening
  CL-703's design that the deferral is his to lift; (v) a second waiting item copied a free-text occasion
  with no reader and the silent state returned.

### 1.3 Every option, broken alone on our stores

**O1 — keep CL-1017 as an open, handed carrier in F72 (today's state, amos-assistant's option 1).**
Breaks: F72 is handed as work with nothing buildable — six hands, the sixth today (M4) — and the
dispatcher re-hands it at every close submit, against the 2026-12-01 word that a ruling-held hand is
released to the pool, not held idle. Its close can never pass R before a live fill, so the cluster is
handed and returned indefinitely. And it reads no store: the first fill lands and nothing re-scores E2-4
(M6). Holds the item; does not watch it.

**O2 — no CL row: Z02 declares itself waiting, and the CL-961 orphan check exempts a declared item.**
Breaks: CL-961 is the estate's fix for exactly "work nobody holds" (M5: still 6 orphans); an exemption
class is a hole in its check, and the register cell's free text would be the only record — the silent
state sub-ruling 7 refused (*"the wiring has to be done properly so it comes into the fault log"*).
Nothing reads the store either. Breaks on both halves of the gap.

**O3 — CL-1017 stays open and is recorded DEFERRED to an occasion (CL-703), the occasion named in text.**
Measured on the code: with CL-992 folded, F72's only open row would be deferred, so `deferred_clusters`
holds F72 and `pick_next` stops handing it; CL-1017 stays an open carrier, so CL-961 is satisfied; the
watch lists it for the assistant. Breaks only on the second half: the occasion is free text and nothing
reads its arrival (M6; CL-703's own LIMIT), so the first measurable fill is silent until a person reads
the ticket list. And it needs his words: `record_ruling --deferred-to` refuses without them.

**O4 — file it under `research/data_gaps.py` as a new missing-input kind ("live fills").**
Breaks: `data_gaps.KINDS` is a closed set mapped from the creation gate's gap classes, its park store
holds creation CELLS, and its opportunity cost is counted in parked cells; E2-4 is a scenario, not a cell.
It would duplicate an owner (the register already carries Z02) and bend a module ruled for another
purpose (the seventh pre-adoption check: an existing module it duplicates or distorts).

**O5 — close M14-E24 citing the CL-992 build.** Already withdrawn on the record (ledger 113629): Z02's
done-when is unmet (M1: zero measurable non-historical rows). Breaks R3. Listed so it is not re-proposed.

**What step 1 leaves standing.** O3 alone survives its first half (held, not handed, still carried); every
option fails the second half (nothing reads the store). The second half is buildable without a ruling;
the first half needs his words.

### 1.4 Prior research on record, as its note graded it (each read in full in the sources step)

| Grade | Source | Finding, as `research/R-CL703-deferred-to-occasion.md` carries it |
|---|---|---|
| A | Chapman et al. 2001, NegEx, J Biomed Inform 34(5); and ConText (Harkema et al. 2009) | a hypothetical / future-conditional status is a distinct state, not a negation or an assertion |
| B | Apache Airflow's `deferred` task state (the project sells nothing; hosted vendors sell managed Airflow) | a task waiting on a trigger is its own state, released when the trigger fires |

**Simulation leg:** scripts/mc_cl1017_occasion_reader.py (owed at step 4: committed alone, after its
pre-registration and before any scored run).

**Agreement:** owed at step 3, after the sources are read in full.

## 2. Step 2 — graded sources, quoted from full text, at each break of step 1

*Dated correction, 2026-12-02 (A13):* step 1 says the measurement ran *"~18:40Z"*. That is wrong. It ran
before step 1's commit 3c84a2f0, which landed at ~18:24Z, and the progress row recording it reads
`"at": "18:25:39Z"`. The figures are unchanged. Separately, the vault register `05-build/open-items.md`
was emptied at 18:25:23Z and restored from vault HEAD 7d8e9d5 (amos-assistant, 2026-12-02). Step 1 read
it before that, and the restored copy still carries CL-1017's row (checked 18:26Z).

The sources were fetched by a research-leg reader on 2026-12-02. Each row says how deep it was read.

| Grade | Source | Read | Quote (verbatim) | Scope, and the break it bears on |
|---|---|---|---|---|
| E | Khatoonabadi, Costa, Mujahid & Shihab, *Understanding the Helpfulness of Stale Bot for Pull-based Development: An Empirical Study of 20 Large Open-Source Projects*, ACM TOSEM (DOI 10.1145/3624739; arXiv 2305.18150). Peer-reviewed, no independent replication found, so it is not A on the 411 scale: a single study, worth pre-registering against | full text, first 100,000 of 118,699 characters (sections 7–8 tail unread) | §5.2: *"overall 14% fewer contributors were active each month during the first year of adoption."* §5.2: *"closed PRs had 22% lower resolution time in the last month of the first year of adoption."* §7: auto-closing *"could wrongly close PRs that may still be under progress despite being inactive for some time"* | **ARGUES THE OTHER WAY** (for O5-style closing): auto-closing waiting items cut the backlog's latency, and it cost contributors. Measured on GitHub pull requests that were INACTIVE, not on items waiting on a named external event. Bears on O5 (close) and O2 (drop the carrier) |
| C | Apache Airflow, *Deferrable Operators & Triggers* (stable docs, the project's own specification). The Apache project sells nothing; hosted vendors sell managed Airflow | full text | *"When it has nothing to do but wait, an operator can suspend itself and free up the worker for other processes by deferring."* *"the task no longer occupies a worker slot, and you have more free workload capacity."* *"The trigger runs until it fires, at which point its source task is re-scheduled by the scheduler."* | A mechanism description with no measured effect, so C as evidence. It shapes the design only: a waiting item holds no worker (O1 breaks), and a TRIGGER, not a person, ends the wait (O3's missing half). R-CL703 graded the same source B; read in full here, it carries no measurement, so C is the honest grade for an effect claim |
| C | Atlassian KB, *Comments not updating status in Jira Service Management Cloud* (vendor documentation; Atlassian sells Jira) | full text | the default rule *"When a comment is added → update the status"*; detection fails when *"the assignee or agent who added the comment is also assigned a customer-side role on the same request."* | A vendor's waiting state ends on the EVENT, not on a person noticing, and the vendor documents a way the event reader misfires (the reader confuses who acted). Bears on the pre-mortem (i): a reader must not count a row from the wrong SOURCE as the event |
| A | Valdivia Garcia & Shihab, *Characterizing and predicting blocking bugs in open source projects*, MSR 2014 (extended in JSS 143, 2018) | **abstract-only** (the full-text PDFs returned 403) — **NOT USED** | *"These bugs may increase maintenance costs, reduce overall quality and delay the release of the software systems."* | Not used: abstract-only. Its second-hand figures (median days to fix) were NOT read and are not cited |

Carried from step 1 (R-CL703's reading, A): Chapman 2001 (NegEx) and Harkema 2009 (ConText): a
future-conditional status is a distinct state, neither asserted nor negated.

### 2.1 What the sources change against step 1

- **O1 (handed carrier)** is broken again by the C-grade mechanism. A waiting item that holds a worker
  slot is the cost a deferred state exists to remove, and here the slot is a session's hand (M4: six
  hands). This is shaping only; no measured figure rests on it.
- **O5 / O2 (close, or drop the carrier)**: the one source that argues for automatic closing measured a
  real gain in latency and backlog, and a real loss of contributors. Its own §7 names the failure that
  matters here: an item can be closed while its work is still alive. Z02's done-when is a measurement
  that has not happened yet (M1), so closing it is the §7 failure by construction. The source does not
  rescue O5. It does argue against leaving waiting items OPEN AND ASSIGNED, which supports holding them
  out of the dispatch (O3).
- **O3's missing half**: both the C-grade mechanisms end the wait on the EVENT (a trigger fires; a
  comment moves the status), and one documents a misfire where the reader confuses who acted. That
  shapes the reader: it must read the store, count only a measurable row from a live or probe SOURCE
  (never `HISTORICAL`, never an unquoted row), and say UNREADABLE rather than "not yet" when the store
  cannot be read.
- **What no source covers:** nothing found measures held-unassigned against open-assigned for items
  waiting on data. That comparison is E, our own to run: the step-4 gate.

## 3. Step 3 — the options refined, and the recommendation

**What steps 1 and 2 leave.** The gap has two halves. **Hold:** the item must stay carried (CL-961) without
being handed as work (M4). Only O3 does this, and it is CL-703's settled state. **Watch:** something must
read the store and say when the data has arrived. No option does this today (M6), and both C-grade
mechanisms say the EVENT should end the wait, not a person noticing. O1, O2, O4 and O5 stay broken as
step 1 left them; step 2 adds nothing that rescues them, and the one contrary source makes O5 worse
(its own §7).

**Not an option, by a settled ruling (R2):** releasing the cluster automatically on arrival. CL-703
(addendum 1189) keeps the lift of a deferral as his act, and the assistant raises it. A reader may
REPORT arrival; only his word lifts the deferral.

### The recommendation (PROVISIONAL R-CL1017-1, self-resolved under the 2026-12-01 word; Hussain confirms)

**R-CL1017-1 (the ruling).** Yes: a register item whose only residue is data carries a CL row. That row is
recorded **DEFERRED to an occasion**, the occasion is named as a **store event**, and a reader the estate
runs says when the event has happened. For CL-1017 the occasion is *"the first measurable live or probe
execution in the execution record (`data/forward/execution_quotes.jsonl`); then E2-4 is re-scored"*. The
recording is his: `tools/record_ruling.py --deferred-to` refuses without his words in an addendum's
RULINGS line, which is the ask. Until he rules, CL-1017 stays an open carrier, as it is today.

**The provisional build (engineering, buildable now; it reports and decides nothing):**
`adaptive_apex/governance/occasion_readers.py`, a reader of an occasion's arrival.
- A registry, one entry per deferred row whose occasion is a store event. It names the row, the store,
  and the predicate in words. Its first entry is CL-1017 → the execution record.
- One reading per entry: **ARRIVED** (with its evidence: how many qualifying rows, and the newest
  `recorded_on`), **NOT_YET** (the store was read and holds none), or **UNREADABLE** (the store could not
  be read: said, never folded into NOT_YET; pre-mortem (ii)). A row on the watch with no registered
  reader reads **NO_READER**, which says the occasion is free text (CL-221 today).
- CL-1017's predicate counts only rows that are both **measurable** (carry a quote) and whose source is
  `live` or `probe`, never `history` and never §32's `HISTORICAL` legs. This answers pre-mortem (i) and
  the misfire step 2's Jira source documents.
- It reads no clock (S8): arrival is a fact of the store, dated by the store's own `recorded_on`.
- It is wired where the watch is already read: `tools/rulings_tickets.py`'s DEFERRED listing prints each
  row's reading. A registered reader on a row that is NOT yet deferred is printed as such (pre-mortem
  (iii)), so CL-1017's watch works today and keeps working after his ruling.
- It never edits a cell, lifts a deferral or hands a cluster (pre-mortem (iv)).

**What the mechanism does that the check does not require (R3).** CL-961's check needs only an open
carrier, which CL-1017 already is. The reader adds what neither the check nor CL-703 has: the first real
fill turns into a visible ARRIVED on the list the assistant reads, with its evidence. Without it, that
fill would be silent.

**The seven pre-adoption checks.** Reused holdout and hindsight labels: none (no fit, and the reader reads
only what the store recorded). Small N per cell: one qualifying row is enough to say ARRIVED, but ARRIVED
means "re-score E2-4 now", not "Z02 done"; the done-when (*"a consistent divergence"*) is still E2-4's to
judge, and the evidence carries the count. Uncounted trials: none. Cost differences: none (no cost
figure). A settled ruling it re-opens: none; CL-703's state and its lift are kept as ruled, and CL-39
sub-ruling 7's intent is served, not widened. An existing module it duplicates: `research/data_gaps.py`
(creation cells, closed KINDS) and `health/deferral.py` (HC-39c, a health finding's rung) are other
objects; `alerts/rulings.py` owns the deferral STATE and is read, not changed.

**Agreement:** the three legs AGREE on the gap. The code has no reader of arrival (M6), the vault records
Z02 as waiting on fills and CL-703's LIMIT as unbuilt, and the research ends a wait on its event. They
DISAGREE on closing: the one contrary source (E, Stale bot) found auto-closing waiting items shortened the
backlog. It is reconciled, not overruled: that study measured INACTIVE items, and its own §7 names the
failure closing Z02 would be, because Z02's measurement has not happened.

## 4. Step 4 — pre-registration (committed alone, before its gate or any code exists)

**Gate:** `scripts/mc_cl1017_occasion_reader.py`, with an `R24` literal. It is committed alone after this
section and before any scored run. It drives the reader `adaptive_apex/governance/occasion_readers.py`,
which is built after the gate commit and before the results.

**Worlds.** Each world is a synthetic execution-record store written to a scratch directory. It is drawn
from a seeded RNG over these row kinds:
- quoted `live`;
- quoted `probe`;
- quoted `history`;
- an unquoted `live` or `probe` row (unmeasurable);
- a row repeating one of §32's `HISTORICAL` keys;
- 0 to 6 rows per world.

Each world also has a fixed share of store faults: the file absent (a valid empty store, so NOT_YET),
one malformed JSON line, or a path that is a directory (both UNREADABLE). n = 2,000 worlds per seed,
chosen a priori: it puts every kind combination in well over 100 worlds at these draw rates. **Truth,
computed from the drawn rows and never from the reader:** ARRIVED iff at least one row is quoted, sourced
`live` or `probe`, and not a `HISTORICAL` duplicate; UNREADABLE iff the store is malformed or unreadable;
NOT_YET otherwise.

**Seeds:** fixed 1017, and fresh 2026120219, chosen now and never run before.

**Arms.** SHIPPED: the reader as built. Three plants, each one swap of the shipped predicate or its
error path:
- P1 counts any non-historical row, quoted or not;
- P2 folds an unreadable store into NOT_YET;
- P3 admits `history`-sourced rows.

**Criteria.**
- **C1** — SHIPPED reads truth in every world on both seeds: 0 false ARRIVED, 0 false NOT_YET, 0
  UNREADABLE missed.
- **C2** — each plant reads at least one world wrong on each seed: the gate sees the fault it was built
  for.
- **C3** — deterministic: a second run of the fixed seed reproduces the same per-arm counts.
- **C4** — the live tree: the reader on `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod` reads CL-1017
  NOT_YET with 0 qualifying rows, matching step 1's M1. It reads the store only.

**Verdict rule, fixed now.** ADOPT iff C1 to C4 all hold. If C1 fails on any seed, the reader is not
adopted and the provisional build is withdrawn, not tuned against the gate. A C4 mismatch is a finding
about the store and is reported, not fixed in the reader. Every run is counted in the results, and a
smoke run counts as a run.

## 5. Step 4 — results (pre-registration 36f801cc, gate 86d4a5b6, every run counted): ADOPT

One scored run, 2026-12-02, of `scripts/mc_cl1017_occasion_reader.py` at its committed bytes, driving
`adaptive_apex/governance/occasion_readers.py` as committed in fca29cb8 (built after the gate, unchanged
since the run). No other run, smoke or scored, was made. Record:
`artifacts/mc_cl1017_occasion_reader/mc_cl1017_1017_2026120219.json`. Exit 0.

| Seed | Truth (ARRIVED / NOT_YET / UNREADABLE) | SHIPPED wrong | P1 false ARRIVED | P2 UNREADABLE missed | P3 false ARRIVED |
|---|---|---|---|---|---|
| 1017 (fixed) | 901 / 674 / 425 | 0 of 2,000 | 155 | 425 | 143 |
| 2026120219 (fresh) | 905 / 679 / 416 | 0 of 2,000 | 148 | 416 | 136 |

- **C1 HELD.** SHIPPED read truth in all 4,000 worlds: 0 false ARRIVED, 0 false NOT_YET, 0 UNREADABLE
  missed.
- **C2 HELD.** Every plant read worlds wrong on both seeds (136 to 425), so the gate sees each fault it was
  built for.
- **C3 HELD.** The second run of seed 1017 reproduced the per-arm counts exactly.
- **C4 HELD.** On the live tree, CL-1017 reads NOT_YET with 0 qualifying rows (*"no measurable live or
  probe execution (absent)"*), matching step 1's M1.

**Verdict: ADOPT**, by the rule fixed in section 4. The reader is adopted PROVISIONALLY under
R-CL1017-1. The deferral itself is still his to record.

**A finding the build met (logged through the door, not fixed here).** `execution_record.read_rows`
returns `[]` for any path that is not a file, a directory included. Its own docstring says *"[] when the
store is absent"*: a directory is not absent, so a store that cannot be read reads as empty, and E2-4
would score on the historical legs alone. The reader does not inherit this: it reads such a path as
UNREADABLE, which is the gate's "directory" fault.
