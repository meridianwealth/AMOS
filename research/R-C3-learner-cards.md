# R-C3 — the learner report cards, from the H32 receipts the estate already files

*2026-09-19, fifth session. Research → break-test → MC → build, per the ruled
method. Closes B-053 fully (the shelf reads "none yet" over an honest empty and
the nine cards the copy promises do not exist on any surface).*

## 1. What exists (measured, not recalled)

**The estate already measures learner health per question, with a receipt per
answer.** `adaptive_apex/health/learning_health.py` (build step 14, H32) carries
three analyzers, each reading its loop's OWN ledger and filing `CheckReceipt`
rows with `question_id = H32.<loop>.<question>` on `data/health/harness_ledger.
jsonl` (7,378 receipts on 2026-09-19; 53 under the H32 prefix). They run in
`scripts/run_health_checker.py`'s `run_weekly_heavy` — the spec's cadence is
*"light nightly (discipline), heavy at each boundary"*; the heavy pass ran on
2026-09-07, 2026-09-08 (the build days) and 2026-09-13 (a Sunday, `is_weekly_
boundary`). The next is the coming Sunday. Measured on the newest heavy day:

| Ledger key (component) | improving | disciplined | not overfitting | not frozen | forgets correctly |
|---|---|---|---|---|---|
| `fabric` (8 Attention index) | GREEN — index beat its shadow (40 challenges, 8 promotions) | GREEN | SKIPPED, named | GREEN — index moved | SKIPPED, named |
| `creation` (23 Trial registry, 20 Edge screen) | **no receipt** | **no receipt** | **no receipt** | GREEN / AMBER (1 of 3 runs) | RED / GREEN (2 of 3 RED) |
| `tester` (41 Promotion judge) | SKIPPED, named | GREEN | SKIPPED, named | SKIPPED, named | SKIPPED, named |

Outcomes are GREEN / AMBER / RED / SKIPPED; a SKIPPED receipt's detail names
what it waits on (*"UNMEASURED — waiting on: …"*). The one-word fold is already
ruled and cited: `lesson_word` — RED anywhere → *failing*, AMBER → *watch*, all
SKIPPED → *not graded*, else *fine* (minimum across questions; the same rule as
`component_score`, Breck et al. 2017).

**The five questions and their order are contract.** CR-015 (CLOSED): `lq` is
the H32 question bank, order fixed; `learners[i] = [name, [0|1 ×5]]`, positional.
The emitter's `_lq()` returns that order; `_learners` emits a row only when ALL
FIVE answers are measured and maps GREEN → 1, anything else → 0. It emits `[]`
today (the emitter is right — B-053), by calling `analyze_creation_learning`
LIVE at every emit (a 103,249-row read of `kc4_pool.jsonl` per emit, to return
nothing).

**Two more H32-prefixed question sets share the ledger.** `H32.<loop>.stage3_
filling / stage4_self / stage5_cross` (item 14 S3–S5, `health/loop_stages.py`,
nightly since 2026-09-18) are NOT the five learner questions and already have
their own surface (`L.loops`, `LOOP LEARNING STAGES`). A fold that does not
exclude them by name would either mis-count them as answers or let their
nightly day masquerade as a heavy-run day.

**The spec names nine learners; the analyzers cover three loops.** `LEARNERS`
(verbatim from the v10 master): fabric attention index & router credits ·
bucket parameters (P-R33) · tier budget (R-CL-14) · edge map regime weights ·
family conventions · tester channel authority · allocator slot-score weights ·
owner calibration (Train) · goal contract versions. The analyzers' own
docstrings name which they measure: fabric → the first two; tester → channel
authority; creation → none by name (its two receipts read the trial registry
and the edge screen). Stores for the other five, searched (inventory + glob +
newest mtime): `bg_regime_dials.json` (fifteen dials, every value 0.0, no
history); `data/tester/telemetry.jsonl` carries **0** `candidate_table` batches
(the allocator has never run — `_sched` already says so); `regime_estimator_
accuracy.json` and `judge_calibration.jsonl` (2026-08-28, 83 rows) are not an
owner-calibration series; `goal_contract.json` holds five versions (v1–v5,
2026-09-09 → ratified v5) with no update rule to grade against; family
conventions has no store of its own. None of the five can be scored today.

**What the page does.** Three shelves and a 9×5 glance grid render `L.learners`
as ✓/✗ from the binary flags (`l[1][i]?'✓':'✗'`); `lrnTitle/lrnBadge/lrnTone`
count the array (B-053's first fix); the dossier's REPORT CARD opens only for a
registry row with the learner flag, and the LIVE registry (`_components`) sets
that flag to 0 on every module — so no dossier card can open live. Under the
sweep the fixture serves nine invented learners ("Regime reader", "Crowding
proxy" …) with invented ticks; a fixture key is a contract key, so those rows
stay until a CR changes them.

**The tier budget has a plan ledger with a shadow arm.** `data/loop_state/
bg_hunt_allocation.jsonl` (23 `plan` rows, 2026-09-18 → 19; `phase` 2026-Q3,
`tier_split` KK/KU/UU 0.50/0.35/0.15 on every row, `focus` arms, `shadow.arms`
with `slice 0.1` — P-R5's pre-registered shadow slice, `arms[a].looks/finds`).
Phases are quarters (`phase_calendar.phase_of`); the first boundary this ledger
will see is 2026-10-01.

## 2. The gap, named

No projection carries the H32 answers to the page, and the contract's binary
shape cannot say *unmeasured* — so the emitter must emit nothing and the page
shows no report card for any learner, measured or not. In its absence: a
learner whose forgetting question went RED twice in three heavy runs (the
creation loop's exact-spec re-asks, 2 of 3) is invisible; a learner with three
of five answers measured GREEN reads the same as one nobody measures; and the
creation analyzer's three silent questions are indistinguishable from
questions that were asked and skipped.

## 3. Alternatives weighed (break-testing the obvious builds)

1. **Fill the binary shape with 0 for SKIPPED.** Breaks CR-015's meaning: a ✗
   would read as a failed answer when nothing was asked — the vacuous-truth
   defect in mirror image. **Rejected.** The binary key keeps its rule (all
   five measured or nothing) and gains no new semantics.
2. **Use −1 or 0.5 in the number array for unmeasured / AMBER.** The schema
   admits numbers, so it would validate — and silently redefine a closed CR.
   **Rejected** — an additive key with named states (CR-041), the binary key
   derived from the same fold so the two can never disagree.
3. **Run the analyzers live at emit time** (as `_learners` does today).
   Breaks the record: the page would show an answer no receipt carries, and
   the emit would pay a six-figure-row read every cycle. **Rejected** — the
   projection reads the ledger's receipts; a manual runner files receipts
   MARKED manual on the same ledger (the C2 pattern) so an on-demand
   measurement is a record before it is a pixel.
4. **Fold the whole ledger history** (a RED last week colours this week).
   Same defect as C5's alternative 2. **Rejected** — per learner, only the
   NEWEST heavy day folds, printed on the card; within that day the last
   receipt per question in ledger order decides (a manual re-measure the same
   day supersedes the nightly's, as the ledger order says it should).
5. **Key the cards by the nine spec names** with five empty cards. Would
   invent a per-learner card from receipts the analyzer files per LOOP
   (fabric's receipts are one set for two named learners). **Rejected** —
   cards are keyed as the ledger keys them (`fabric` / `creation` / `tester`),
   each naming the spec learners its analyzer's docstring names; the five
   learners no analyzer covers are LISTED by name as unmeasured, never as
   cards with dashes that would read as five asked-and-skipped questions.
6. **Map "creation" to a spec learner by inference.** Rejected as inference;
   built instead: the creation analyzer gains two measurements that READ the
   R-CL-14 tier budget's own plan ledger, which is what makes "tier budget
   (R-CL-14)" its named learner by the same rule the other two analyzers use.
7. **Leave the creation analyzer's three silent questions silent.** That is
   the gap re-stated. Built instead (§4).

## 4. Proposal (built)

**OneClick `adaptive_apex/health/learning_health.py` — the creation analyzer
names all five** (the discipline fabric and tester already follow):
- `disciplined` — MEASURED from `bg_hunt_allocation.jsonl`: consecutive plan
  rows in the SAME phase whose `tier_split` differs are off-boundary updates
  of the R-CL-14 split (chasing, RED with the count); a change across a phase
  boundary is the boundary's own act; zero rows → SKIPPED, named. *Rule from
  the spec's own H32 line ("every update at a boundary"); the split is the
  learned parameter (focus, budget and class mix are measured throughput,
  re-derived each tick by design — stated in the receipt).*
- `improving` — MEASURED from the newest plan row as finds-per-look on the
  FOCUS arms against the SHADOW arms (P-R5's slice is the no-learning
  counterfactual the spec names: *"shadow slice"*); GREEN when focus yield
  exceeds shadow yield, AMBER otherwise; zero finds on both sides → SKIPPED
  naming the looks counted (today: 0 finds on 2 focus and 13 shadow arms).
- `not_overfitting` — SKIPPED, named: waiting on a planted-world score series
  beside the resolved-cell series (`bg_predictions.jsonl` carries the live
  side only; the MC gate is run by hand, not stored per boundary).

**OneClick `adaptive_apex/reporting/learner_projection.py`** (observer prefix;
imports `LEARNERS` and `lesson_word` from the health estate so the names and
the fold are the estate's): `QUESTIONS` in CR-015 order; `GROUPS` = the three
ledger keys with component, crew and the spec learners each analyzer names
(basis: the analyzers' docstrings, 2026-09-07/08); `fold(rows)` → per group
the newest heavy day, five answers `{st, detail, on, component}` with `st ∈
fine | watch | failing | unmeasured`, counts, and the estate's `word`;
`binary(cards)` → the `learners` contract rows (all five measured or nothing;
1 iff fine); `project(root)` → `L.learnerCards` or a STATED absence.

**Emitter:** `learnerCards` in `SLICE` and `SECTION_SOURCES`; `_learners`
becomes `binary(obj["learnerCards"])` — one fold, two keys, no live analyzer
call in the emit path.

**`scripts/run_learner_measurement.py`** — runs the three analyzers for a
`--run-on` day and appends their receipts to the harness ledger with
`inputs_note` prefixed *manual H32 measurement* (the C2 marking), writing a
summary file; the route by which the live proof lands a same-day measurement.
Not wired as an executor command in this act (recorded: the natural CMD-009).

**MC gate `scripts/mc_learner_cards.py`:** random receipt worlds (three
groups, five questions plus stage-receipt noise, several days, duplicates
within a day, every outcome); invariants I1 newest-day-per-group, I2
SKIPPED-or-absent → unmeasured, I3 last-in-ledger-order-wins within the day,
I4 word = the estate's `lesson_word` and binary rows only when all five are
measured, I5 stage receipts never answer and never date a card. Plant
`--plant-skip-is-fine` must go RED on I2.

**Charter:** `lrnCards()` reads `L.learnerCards`; the three shelves and the
glance grid render each card's five answers as ✓ ⚠ ✗ — (one glyph map,
`LRNMARK`), the estate's word, the measured day and the component; the five
unmeasured learners are listed by name with why; `lrnTitle/lrnBadge/lrnTone`
count the cards (failing · watch · unmeasured; *not graded*); with the key
absent the binary contract rows render as before under a stated line. Sweep
+6; mc_render PR21 + `--plant-learners` (the unmeasured glyph replaced by the
fine glyph in source); CR-041 PROPOSED; live proof `verify/research/
live_proof_c3.js` (a manual measurement lands → the creation card gains its
two new answers at the next emit).

## 5. What the mechanism does that no check requires (R3)

An unmeasured answer is distinguishable from a failing one, and a question the
analyzer never asked is distinguishable from one it asked and skipped (the
detail says which). The card prints the heavy-run day, so a stale measurement
reads stale rather than current. A manual re-measurement is a ledger record
first and supersedes the nightly's answer for that day by ledger order, never
by clock. The binary `learners` key can no longer disagree with the cards.
The creation loop's tier budget is graded for discipline against its own plan
ledger every heavy run from now on, and its improving question will grade
itself the day a find lands on either arm. The five learners no analyzer covers
are named on the page as such, which is the list of measurement work still
owed — not a row of dashes.

## 6. Recorded, not built

- CMD-009 (run the learner measurement from the run room) — the runner exists;
  the executor map entry is a later act.
- The dossier's REPORT CARD reads the contract's binary rows against the
  fixture's learner names; the live registry flags no module as a learner, so
  the section never opens live. The nine spec learners are estate concepts,
  not modules — a per-module learner flag would be an invention. Left as is.
- Five spec learners have no analyzer: edge map regime weights (dials all 0.0,
  no history), family conventions (no store), allocator slot-score weights
  (no batch has run), owner calibration (no series), goal contract versions
  (no update rule to grade). Each is a measurement build with its own
  research, not this act's.
- The fixture's nine invented learner rows stay (a fixture key is a contract
  key); CR-041 proposes no change to `learners`.
