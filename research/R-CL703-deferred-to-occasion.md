# R-CL703 — a ruling that holds a row's question to a named later occasion: the record's missing state

Session A9, worktree wt-A9, F35-SITTING-RULING-ROUTE, row CL-703 (logged through the door by A9, vault 55e0a4f,
repo 309cf184; routed by amos-assistant 2026-11-13). Base measured: repo 309cf184.

## Route (R4)

**The claim, with its file and quote.** `MILESTONE_LEDGER.md` addendum 1060's RULINGS line: *"CL-221 RULED by
Hussain, \*"yes"\* (R-CL221-1: ... the futures eligibility question raised again by the assistant once the first
strategies are promoted to T2 and Stage 1 is exited, prod-7a's futures research hand stood down)"*, and its Reading
(iv): *"prod-7a's F71 research-only hand is stood down ... to be handed again at (iii)"*. The register's CL-221 cell
(vault 05-build/open-items.md): *"... \*Dated note 2026-11-04 (Hussain, via amos-assistant):\* RULED (ledger
addendum 1060): "yes"."* `rulings.routing` reads it RULED, `fold_clusters.ruling_blocked` drops it, and on
2026-11-13 the board read *"F71-PERMISSION-OWNERS-DISAGREE#2 OPEN A9 handed 2026-11-13 by dispatcher"*.

Steps, in order: (1) cached data — the ledger and register as they stand, read above; (2) the failing thing's own
docstring — `ruling_record._DEFERRED`'s comment: *"a ruling that DEFERS part of the decision back to him"*, with two
forms, *"set/decided/chosen/ruled/fixed/named by him after/once/when/later"* and *"his to set ... after"*; neither
matches 1060's words; (3) provenance and its scope — the CL-500 pattern was *"Measured on the whole ledger
2026-11-03: this form matches one RULINGS segment, 1006's"*: its scope was that day's ledger, and 1060 was written
the next day; (4) who consumes it — `plan` (the writer's refusal) and `record_gaps` (report-only); the dispatcher
reads only `ruling_queue_ids`, which holds QUEUED_CLASSES, so no consumer of a deferral reaches dispatch at all;
(5) the store of what happened — the board and `data/governance/dispatch/batches.jsonl` B-1 list F71; (6) the
ledger — no later ruling lifts R-CL221-1. **Step 4 answered**: even a perfect `_DEFERRED` would only have
REPORTED; the record route's one deferral form, `--still-open`, puts the row on his sitting NOW, which is an R2
re-ask of a question he deferred to an occasion. Clause (a) holds: the two owners (the cell and the ruling it
cites) contradict, and that is the finding.

## Differential

Three candidate gaps, and the evidence that separates them:

1. **The lexicon is narrow** (`_DEFERRED` lacks the "raised again ... once" form). TRUE but not sufficient:
   widened alone, `record_gaps` lists CL-221 as DEFERRED_RECORDED_WHOLE and tells the session to record it with
   `--still-open`, which queues it on the sitting now (R2 re-ask), and nothing stops the dispatcher. Read from the
   code, not run: `dispatcher.waves_view` builds `blocked` from `fold_clusters.ruling_queue_ids` alone, and
   `record_gaps` is called by `tools/rulings_tickets.py` only, so a widened lexicon never reaches `pick_next`.
2. **The record has no state for "ruled, held to occasion X"** — the cell can say RULED (handed) or OWED (asked);
   CONDITIONAL exists but is not a held state (`ruling_blocked` does not read it, so a CONDITIONAL cluster is
   handed for build too, by design: CL-132's conditional rows are buildable). SEPARATING EVIDENCE: 1060's Reading
   (iv) stands the RESEARCH hand down as well, so neither the existing "blocked → research only" hand nor
   CONDITIONAL expresses it.
3. **The dispatcher should read the ledger directly**. Rejected: the register cell is the one place the sitting,
   the claim route and the dispatcher already read (CL-307: `tools/record_ruling.py` is the one writer), and a
   second reader of prose at dispatch time repeats the defect class this row is.

Gap 2 is the gap; gap 1 is the detector that finds rows in it.

## Gap (R3)

**Missing:** a record state DEFERRED — "he ruled, and held the row's question to a named later occasion" — with a
writer (`record_ruling.py --deferred-to`, refused unless his ruling's own words defer the row), a reader
(`rulings.ruling_cell` → DEFERRED; not in QUEUED_CLASSES), a watch (`rulings.deferred_watch`, printed by
`tools/rulings_tickets.py` with the occasion), and two consumers that honour it (`dispatcher.pick_next` skips an
all-deferred cluster for build AND research; `tools/fold_claim.py` refuses its claim).
**Today in its absence:** a deferred row reads RULED, its cluster is READY, and the dispatcher hands it.

**What the mechanism does that the check does not require:** the occasion is carried in the cell and listed for the
assistant, so the question is raised when the occasion comes (1060 names the assistant as the one who raises it);
a mixed cluster is still handed, so a deferral holds one question and not the unrelated rows filed beside it; a
part still open NOW beats a deferral, so a deferral can never hide an owed ruling; and the writer refuses a
deferral his ruling does not state, so no session can hold a cluster on its own say-so.

## Classification

Not parked. No money, venue order, universe or compliance change: the futures scope is R-CL221-1's and is not
touched (the build ENFORCES his stand-down, it decides nothing about futures). No §51/§46.3 amendment, no
append-only rewrite (the register cell takes an appended dated note through the one writer), no external send, no
new number in a decision path. The one new pattern is a text form in a governance reader, measured below.

## Pre-mortem

Assume it failed in a month. Why?
- **A future deferral uses a fourth phrasing** ("revisit at", "after the sitting of X") — the detector misses it
  and the cell is recorded whole again. Mitigation: the writer's DEFERRED form is the state; the detector is only
  the net. The R4 honest limit applies: the lexicon was validated on the record that produced it.
- **The occasion arrives and nobody notices.** Mitigation: `deferred_watch` is printed by `rulings_tickets.py`,
  the first thing a resuming session runs (W8). Not built: a machine reader of each occasion (Stage 1 exit has
  one, `scripts/score_milestone.py`, but occasions are free text) — named as a leftover, not claimed.
- **A deferral is recorded on a row that also carries an unrelated owed part.** The still-open precedence makes
  it read OWED, so it is asked, never hidden (plant 2).
- **The dispatcher's deferral read fails** (vault unreadable): `read_world` names it in `unread`, as it does the
  sitting, and the hand goes out with that line on it.

## Research, graded

| Source | Grade | What it says | Bearing |
|---|---|---|---|
| Chapman et al. 2001, *A simple algorithm for identifying negated findings and diseases in discharge summaries* (NegEx), J Biomed Inform 34(5) | A | pre-negation triggers within a fixed window negate a finding; replicated across corpora | the deferral form runs through the estate's existing `verb_negated` (CL-394), so "not raised again once X" is not a deferral (plant 5) |
| Harkema et al. 2009, *ConText: an algorithm for determining negation, experiencer, and temporal status from clinical reports*, J Biomed Inform 42(5) | A | extends NegEx with HYPOTHETICAL and HISTORICAL status: a finding that applies at a future time is a distinct status, not present and not absent | the direct analogue: "raised again once X" is a hypothetical-temporal status of the question, a third state between RULED and OWED, not either |
| Graber, Franklin & Gordon 2005, *Diagnostic error in internal medicine*, Arch Intern Med 165 | A | premature closure is the commonest cognitive error | the differential: the narrow-lexicon reading closes early and leaves dispatch untouched |
| Mitchell, Russo & Pennington 1989, *Back to the future: temporal perspective in the explanation of events*, J Behav Decis Making 2 | A | prospective hindsight raises reasons for failure found by ~30% | the pre-mortem above |
| Workflow-engine "deferred task" state (e.g. Apache Airflow's `deferred` task state, documented by the Apache project) | B — practitioner-documented, the project sells nothing but the hosted vendors that maintain it sell managed Airflow | a task waiting on a trigger is its own state, released by the trigger, not re-queued or failed | shapes the design: a held state with its trigger named, not a flag on RULED |
| **Argues the other way:** the CL-500 comment in `ruling_record.py` (2026-11-03): a deferral word is *"deliberately NOT a `_PARTIAL` word: that would change what `ruled_rows` retires, which the CL-394 gate's N7 freezes"* | D (our own measured record) | widening what reads as unruled moves frozen gates | honoured: the new form is added to `_DEFERRED` only, never to `_PARTIAL`; `ruled_rows` and `ledger_contradictions` measured unchanged below |

Decided on A (the hypothetical-temporal status is a distinct state); B shaped it (the state names its trigger).

## Reconciliation

- **Code** (what runs): a deferral is detected in one form and only reported; the dispatcher reads only the
  sitting's queue; `--still-open` is the only deferral the writer can record.
- **Vault** (what was ruled): R-CL221-1 (iii)-(iv) holds the question and stands the hand down until the occasion;
  CL-132's CONDITIONAL is "watched, never asked" but buildable.
- **Research**: a future-conditional status is a third state (ConText), released by its trigger (Airflow).
- **Why they disagree:** an unbuilt intent — 1060 ruled a state the record could not hold, so the assistant wrote
  RULED, the nearest state, and the dispatcher took RULED at its word. Not a stale document and not an overturned
  assumption.

## Measurement on our stores

Measured on this tree 2026-11-13 (repo 309cf184, vault 36a279a), the whole ledger (1121 addenda) and the whole
register (700 rows), old `_DEFERRED` against new:

| Reader | Old | New |
|---|---|---|
| `deferred_rulings` (whole ledger) | CL-246 | CL-221, CL-246 |
| `record_gaps` | CL-246 DEFERRED_RECORDED_WHOLE | CL-221 and CL-246 DEFERRED_RECORDED_WHOLE |
| `ledger_contradictions` | CL-322, CL-516, CL-643, CL-649, CL-666 | unchanged |
| register classes | NOT_OWED 554, RULED 95, OWED 40, CONDITIONAL 6, PROVISIONAL 1, UNREADABLE 4 | unchanged (no cell carries the DEFERRED words yet) |

The candidate looser form *"waits/held/deferred/stood down ... until/once"* matched three more RULINGS sentences —
836 (CL-342 *"held by amos-assistant until its replay is solved"*, a routing note), 843 (CL-348, provisionals in
force) and 1052 (CL-490, strategies held until a later act) — none of which defers a row's ruled question to an
occasion, so it was not taken. The taken form matches exactly one sentence on the whole ledger, 1060's.

The writer's dry run on the live register (`tools/record_ruling.py --addendum 1060 --rows CL-221 --unassigned --by
A9 --on 2026-11-04 --deferred-to "..."`): *"CL-221: WILL WRITE ... "yes"; DEFERRED to an occasion: the futures
eligibility question, raised again by the assistant once the first strategies are promoted to T2 and Stage 1 is
exited ..."*, and the plan's requeue check passed (the row leaves the sitting's queue).

## Simulation

`scripts/mc_cl703_deferred_to_occasion.py`, R24 literal in the script, two legs (generated grammar; the real
ledger and register against meaning read by hand), five plants that must read RED, seeds 7, 11 and the ordinal of
`--run-on`. Result (run 2026-11-13, n = 2000 per seed, record `artifacts/mc_cl703_deferred_to_occasion/mc_cl703_2026-11-13.json`): **GREEN** — shipped readers 0 misses on L1 and nothing wrong on L2 at seeds 7, 11 and 739933, the real held set exactly {F71-PERMISSION-OWNERS-DISAGREE} and the deferred ids exactly {CL-221} after the writer records it; every plant RED at every seed: occasion form removed (L1 sentence:defer, L2 "CL-221 not read as deferred in addendum 1060"), still-open precedence removed (L1 cell:deferred_open), dispatcher skip removed (L1 dispatch:all, L2 "the dispatcher handed F71-PERMISSION-OWNERS-DISAGREE"), mixed cluster held (L1 cluster:mixed, dispatch:mixed), negation ignored (L1 sentence:negated). L2 reads the real world once and every plant scores that same world (a done-index rebuild costs minutes).

Scenario coverage against the research: ConText's three statuses map to RULED / OWED / DEFERRED, and its negation
leg to plant 5; the trigger-release shape (Airflow) is carried as the watched occasion; the one research scenario
not covered is an automatic release on the trigger, deliberately not built (the occasion is declared by him:
1060 *"declaring it is Hussain's"*).

## Break-test before adopting (the seven)

- **Reused holdout:** L2's meaning was read by hand from the sentences, not from the readers' output; the same
  three negative addenda that rejected the looser form are L2's negatives — named, not hidden: the taken form was
  chosen BEFORE L2 was written, on the whole-ledger count.
- **Hindsight labels:** 1060 is the sentence that produced the form; L2 scoring it is circular for that one row,
  which is why L1's grammar (six verbs × four temporal words, negated and decoy forms) carries the generality.
- **Small N per cell:** one real positive of the new form; stated, and the R4 honest limit carried.
- **Uncounted trials:** two forms tried (loose, taken), both reported.
- **Cost differences:** none; no figure moves.
- **A settled ruling it re-opens:** none. R-CL221-1 is enforced, not re-read; R2 is honoured (the row is not asked).
- **An existing module it duplicates:** CONDITIONAL (`conditional_watch`) is the nearest; it is buildable by
  design, so DEFERRED is a separate state with its own watch beside it, not a duplicate. `claim_readiness`'s
  DEFERRED_TO_BUILD (CL-639) is a different thing: a part that waits on THIS build, which unblocks the claim.

**Agreement:** the three legs agree that a deferral to an occasion is a distinct state (ConText's temporal status;
the measured record, where 1060 is the only such sentence and the dispatcher handed its cluster; the gate's
plants). They DISAGREE on generality: the research says phrasing will vary, the measurement has one real instance —
so the writer's explicit DEFERRED form is the state, and the lexicon is only the net that finds unrecorded ones.

## Leftovers named

- `tools/fold_clusters.py` `--waves` and `--status` still show an all-deferred cluster as READY (the file was
  claimed by A3 during this build); the dispatcher and the claim route, which act, both honour DEFERRED.
- No machine reader of an occasion's arrival; the watch lists it for the assistant.
- `scripts/fix_loop.py take 703` refused: *"703 is not a live row in the queue (state absent); only the checker
  opens rows"* — the nightly checker has not yet opened the row.

## CL-707 — the board's views (added 2026-11-13, session A9, once A3 and A2 released tools/fold_clusters.py)

**Route.** `tools/fold_clusters.py` `next_view`, the ONE computation `--waves`, `--status` and the dispatcher read
(CL-645), built its waves from `ruling_blocked` alone, so with CL-221 recorded DEFERRED (vault f4021ae) `--waves`
still packed F71-PERMISSION-OWNERS-DISAGREE into a build wave and listed it in the research layer, while
`dispatcher.pick_next` and `tools/fold_claim.py` held it. Step 4 answered (who consumes it): the two views and the
dispatcher read different held sets, clause (a).

**Differential.** (1) The views read the wrong set: they never read `rulings.deferred_ids`. (2) The dispatcher's
rule differs from what the views should show: rejected, the board must show what will be handed, so the views
read the dispatcher's own `deferred_clusters`, never a copy.

**Gap.** Missing: one held set read by the board and the dispatcher alike. Built: `fold_clusters.deferred_held`
(the dispatcher's rule, read once per view); `next_view` leaves its clusters out of the build waves (so the
dispatcher's `waves_view`, which reads `next_view`, and both views agree); `--waves` drops them from the research
layer and prints them on a DEFERRED line, and `--status` prints the same line after RULING-BLOCKED. Beyond the
check: an unreadable deferral is said on the view, never swallowed.

**Classification.** Not parked: a view of an existing rule, no new number, no ruling.

**Pre-mortem.** A third view of readiness is added later and reads `ruling_blocked` directly: CL-645's one
computation is the guard, and `next_view` now carries the deferral inside it.

**Reconciliation and measurement.** Measured on this tree 2026-11-13 after the fix: `--waves` names F71 once, on
the DEFERRED line (CL-221), and in no build wave or research row. **Simulation:** none of its own; no figure,
threshold or policy moves. The held set is `dispatcher.deferred_clusters`, gated by
`scripts/mc_cl703_deferred_to_occasion.py` (its `dispatcher_skip_removed` and `mixed_cluster_held` plants).

**Agreement:** the code (the dispatcher's set), the record (CL-221 DEFERRED) and the view now name the same one
cluster; plant `tests/test_cl707_deferred_board_view.py::test_plant_a_deferred_cluster_is_not_in_the_build_waves`
RED on d931b7e7, twin GREEN.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Chapman et al. 2001, *A simple algorithm for identifying negated findings and diseases in discharge summaries* (NegEx), J Biomed Inform 34(5) (line 89) |
| A | Harkema et al. 2009, *ConText: an algorithm for determining negation, experiencer, and temporal status from clinical reports*, J Biomed Inform 42(5) (line 90) |
| A | Graber, Franklin & Gordon 2005, *Diagnostic error in internal medicine*, Arch Intern Med 165 (line 91) |
| A | Mitchell, Russo & Pennington 1989, *Back to the future: temporal perspective in the explanation of events*, J Behav Decis Making 2 (line 92) |
