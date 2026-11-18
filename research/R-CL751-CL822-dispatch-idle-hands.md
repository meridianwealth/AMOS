# R-CL751-CL822 — the dispatcher hands work that is done, and names the wrong hold (F160, CL-751, CL-822)

*Session A5, worktree wt-A5, 2026-11-18. Handed by the dispatcher from batch B-6 (Hussain, 2026-11-18: "yes").
Grades as addendum 411: **A** peer-reviewed and replicated, **B** practitioner and self-published (what is sold,
named), **C** anecdote, **E** worth pre-registering; figures **D** (our measurement) or **E** (a priori).
The measurement script is `research/measure_cl751_researched_blocked.py` (read-only over the live stores).*

## Route (R4)

**CL-751's claim, with its file and quote:** `adaptive_apex/governance/dispatcher.py` `pick_next`, docstring:
*"When no batch cluster is ready, the first ruling-blocked one is offered RESEARCH ONLY (stations 1-3, the
research's section 3). Never a cluster outside the batch."* Nothing in the function reads whether the research is
already done.

**CL-822's claim, with its file and quote:** the same function, where `if research:` (returning
*"no approved cluster is ready; RESEARCH ONLY ... by ..."*) precedes `if held_back:` (returning
*"no approved cluster may be built now; ... ALONE and building"*).

- Step 1 (our cached data) answered both. The fix-loop builder log (`data/health/fix_loop/agent_events.jsonl`)
  carries F115's row: step 15, note `research/R-F115-basket-paper-route.md`, commit b5081add, NEXT *"research to
  station 3 done (b5081add); waits on R-CL401-1"*. The dispatcher, read today, still treats F115 as a research
  candidate (measured below). CL-822's evidence is the assistant's `read_world('A6')` of 2026-11-17 in the row.
- Step 2 (the docstring) says what the code does and is accurate: this is a mechanism gap, not a misreading.
- Step 6 (the ledger): **R-CL658-1 is RATIFIED** (dated note under addendum 1151, 2026-11-11): *"the dispatcher
  never hands outside it."* CL-751's second half, *"buildable clusters logged since the batch was set are never
  offered because they sit outside the batch"*, is therefore the ratified behaviour. By R2 it is not re-asked.
  What this build may do inside that ruling is make those clusters VISIBLE where the coordinator reads, so the
  next batch can name them. That is what is built (G3 below), and the hand stays inside the batch.
- No earlier ruling orders a ruling-blocked research hand against an ALONE-held one: the `research` before
  `held_back` order came with CL-670's build (ea06b2b1, engineering), so changing it re-opens nothing.

## Differential

1. **G1, the research offer reads no record of finished research.** Separated by measurement: of 9 unfinished
   ruling-blocked batch clusters, 2 have a committed note recorded on their hand row (F115, F53). F115's note
   cites its only open row, CL-401; today's pick would still offer it. **Taken.**
2. **G1', the research notes are not recorded at all (CL-682's carry is not followed).** Partly true: F08 has
   three notes in `research/` (R-F08-hunt-by-shape.md, R-F08-cross-rule-and-published.md, R-CL22-76-screen-core.md)
   and no board history, so no recorded note. Those notes predate CL-682 (2026-11-13). Not the gap of this row:
   recording is CL-682's built route. Stated as a limit; this build reads only recorded notes.
3. **G2, the reason is right but the order is wrong (CL-822).** With an ALONE cluster building, every ready
   cluster is held back, and the research branch fires first, so the hold that actually stops the batch is
   never printed, and a session is given a ruling-blocked cluster that stops at station 3 instead of a READY
   cluster that builds the moment the ALONE hand closes. **Taken.**
4. **G2', only the words are wrong.** A why-text fix alone would print the hold but still hand the cluster that
   can go nowhere. Rejected: measured below by the simulation.
5. **G3, outside-batch buildable clusters are unseen.** The ratified ruling forbids handing them. Today nothing
   names them anywhere a coordinator reads. **Taken in the form the ruling allows: named, never handed.**

## Gap (R3)

**Missing:** (a) a test, at pick time, of whether a ruling-blocked cluster's research is already on record for
every row it now holds; (b) an order that prefers a READY cluster held only by the build order over a cluster
held by a ruling; (c) any line naming READY clusters that sit outside the standing batch.
**What the system does today in their absence:** it hands F115-style clusters back for research already done,
so the session idles; it hands a ruling-blocked cluster and prints a ruling as the reason while an ALONE hand is
the real hold; buildable rows outside the batch wait until the coordinator notices them by hand.

**What the mechanism does that no check requires:** the researched test is per ROW, not per cluster: a row that
joined after the note (F11's CL-782, measured) re-opens the research offer, so a cluster is never skipped on
research that predates its newest row; the skip names the notes and the rulings it waits on, so the coordinator
can see why nothing was handed; the outside-batch list rides on the submit's own `NEXT: nothing handed` line,
which already reaches amos-assistant (CL-667), and in `tools/dispatch.py next`.

## Classification

No money, venue order, universe, compliance, section 51 or 46.3 amendment, append-only rewrite or external send.
No number enters a decision path: the pick is an order and a filter. The outside-batch half of CL-751 is a
settled ruling (R-CL658-1, ratified) and is not re-opened: nothing outside the batch is handed.

## Pre-mortem

Assume it failed in a month. (1) A note that cites a row only in passing marked the row researched, and a cluster
needing research was never offered: the test is a citation, not a reading of the note's depth (a limit, stated;
a false skip is visible, because the skip line names the notes). (2) Notes were committed but never recorded with
`fix_loop.py progress --note`, so nothing changed: the F08 case; CL-682's carry words are on every research-only
hand, and the skip only ever errs toward today's behaviour. (3) The note file was read from the wrong tree: it is
read from the LIVE root, where committed notes land; a note missing there counts as absent, never as present.
(4) The held-back cluster was handed research-only and its session then built it the moment ALONE released, while
an older ruling-blocked cluster aged: ruling-blocked clusters cannot be built in any case until he rules, so
nothing is delayed that could have been built.

## Research, graded

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | Harchol-Balter, *Performance Modeling and Design of Computer Systems*, Cambridge UP 2013, ch. on work-conserving scheduling | (textbook result, replicated across the queueing literature) a non-idling (work-conserving) policy never leaves a server idle while work it may do is waiting; idling policies only win with setup costs or future-arrival knowledge | servers, not people; the "work it may do" here is a READY cluster held by order, which a work-conserving rule would prefer to research that cannot advance |
| A | Rubinstein, Meyer and Evans 2001, *J. Exp. Psychol.: Human Perception and Performance* 27(4), 763-797 | (peer-reviewed, replicated task-switching cost) switching between tasks costs time beyond each task's own | **argues the other way** against handing a session a cluster it may have to drop: a held-back hand is kept by the same session when ALONE closes, so no switch; a ruling-blocked research hand is the one that forces a switch at station 3 |
| A | Graber, Franklin and Gordon 2005, *Arch. Intern. Med.* 165(13), 1493-1499 | premature closure is the commonest cognitive error | why the differential above keeps G1' and G2' with their evidence |

Decided on A; nothing leans on B or C.

## Reconciliation

- **Code** (what runs): `pick_next` offers the first ruling-blocked batch cluster before any held-back one and
  reads no research record.
- **Vault** (what was ruled): CL-751 and CL-822 rows (OPEN, eng, no ruling); R-CL658-1 ratified, never outside the
  batch.
- **Research**: work-conserving order (A) agrees with preferring a held-back READY cluster; task switching (A)
  agrees with not handing a dead-end hand.

**Agreement:** the three legs agree that a hand must carry work the session can advance: the code (CL-751, CL-822 evidence) hands dead-end research, the vault rows ask for it to stop, and the work-conserving result (A) prefers the held-back READY cluster. They DISAGREE on one point, the outside-batch offer: CL-751 asks for it and R-CL658-1 (ratified) forbids it. The ruling governs, so those clusters are named and never handed. The simulation (D) agrees with the measurement: OLD hands dead-end research where NEW hands none.
- **Disagreement, and why:** CL-751's own text asks for outside-batch clusters to be OFFERED; the ruling says
  never. Cause: the row was written before the ratification was read against it (a stale reading, not a stale
  ruling). Reconciled: named, not handed.

## Measured on our stores (derived from data, the stores named)

Live root `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`, 2026-11-18 ~19:30Z: 11 batches, current B-6b; 25
ruling-blocked clusters in the register; 9 of them are batch clusters, unfinished; 2 of those have a recorded note
(F115, F53). Row citation over recorded notes, all 25 blocked clusters: F115 rows [401] cited [401] (skipped
under the fix); F11 rows [04, 52, 782] cited [04, 52] (offered, CL-782 uncited); F53 rows [825, 828] cited []
(offered, and OPEN to A10 anyway). ALONE building now: none; today's pick is F02-GATES-THAT-CANNOT-FAIL for build,
so the defect is not firing at this instant: it fires at a moment the batch has no READY cluster (CL-751, the
evidence of 2026-11-16) or an ALONE hand is building (CL-822, 2026-11-17).

## Pre-registration (before any code; `scripts/mc_cl751_822_idle_hands.py`)

World: a batch of N clusters (READY, ruling-blocked with research on record, ruling-blocked without, ALONE), drawn
per seed; sessions free one at a time and are handed by the shipped `pick_next`; an ALONE episode holds back every
READY cluster for its duration. Policies: OLD (the pick at HEAD 31eaf1ab, `research` before `held_back`, no
researched skip; reproduced in the gate as the plant) and NEW (the shipped pick).

- **I1** (CL-751) NEW hands 0 research-only hands on a cluster whose every open row is cited by a recorded note;
  OLD hands more than 0 over the seeds (the plant is RED).
- **I2** (CL-822) whenever an ALONE cluster is building and a READY batch cluster is held back, NEW's pick is the
  held-back cluster with `hold == "order"` and its why names the ALONE cluster; OLD fails this on at least one seed.
- **I3** (row-level) a cluster whose recorded notes cite all but one open row is still offered by NEW, every seed.
- **I4** (R-CL658-1) NEW hands 0 clusters outside the batch, and every READY outside-batch cluster appears in
  `Pick.outside`.
- **I5** NEW's picks are unchanged from OLD's on every world with no ALONE building and no researched cluster
  (nothing else moved).
- **I6** the policies call the shipped function (`D.pick_next is` the module's).

Seeds: fixed 20251118 + range(40), and one fresh seed per run, both reported. Materiality: any non-zero count on
I1, I2, I4 or I5 is a failure (counts, not rates).
