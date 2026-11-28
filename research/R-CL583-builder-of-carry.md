# R-CL583 — a close-only hand's carried builder, and which hand a report covers

*F144-BUILDER-OF-CARRY / CL-583. Session adaptive-apex-oneclick-prod-8a, 2026-11-09.
Handed by Hussain at this terminal ("okay fix it here"), split from F91 by
amos-assistant (26a60bc2).*

## 1. The gap

`assignments.builder_of` answers "who built this cluster?" for a close-only
hand, and `hand --close-only` stamps the answer on the hand row
(`built_by`, `built_on`). The verifier then read **only the stamp**. Two
defects followed:

- **The carry short-circuit (the fault as logged).** Walking newest first, the
  first close-only hand returned its own stamp. A builder who reported after
  that stamp was made could never be reached.
- **The stamp is a snapshot read as the truth.** Even with the walk fixed, a
  close-only hand made before its builder reported keeps the stale stamp. The
  only remedy was a manual re-hand, and that is exactly how F10 arrived:
  codex-f10-20261106 built F10 on 2026-11-06, wrote its report under §28.F on
  2026-11-09, and two close-only hands made earlier that day both carry
  prod-49.

What the system did without the mechanism: the close refused A and L, and
named a builder who did not build it.

## 2. Sources, graded

| Finding | Source | Grade |
|---|---|---|
| A stored derived value is correct only while it is maintained on every change to its base; otherwise recompute it at read | Gupta and Mumick, "Maintenance of Materialized Views: Problems, Techniques, and Applications", IEEE Data Eng. Bull. 18(2), 1995 | A |
| Redundant stored facts produce update anomalies | Codd, "Further Normalization of the Data Base Relational Model", 1972 | A |
| **The other way:** a value recorded at a time is a fact about what was believed then, and must be kept, not overwritten (transaction time vs valid time) | Snodgrass, *Developing Time-Oriented Database Applications in SQL*, 1999; the estate's own `known_by` cost lookups | A (book on the peer-reviewed TSQL2 work) |
| Read models are projections recomputed from the event log | Fowler, "Event Sourcing" (martinfowler.com); a consultant who sells books and training | B |

These are cited from the published works and were not re-read this session.

**Reconciled.** The stamp is the materialised view, the board's two
append-only ledgers are the base, and nothing maintains the view when a report
lands. The two A sources do not conflict once the stamp is read as *what the
hand believed* (Snodgrass) and the builder is recomputed at the close
(Gupta and Mumick). So the stamp is **kept** and named when it differs, and the
verifier recomputes. Nothing is overwritten, which the board's append-only rule
requires anyway.

**The vault and the code against that.** F91's addendum 8 (commit 650adf9e)
rules the builder as "the NEWEST earlier holder whose five-section report is
on record". The carry was an implementation shortcut and was never ruled. The
`hand` docstring still says "carried forward through an earlier close-only
hand", which is the stale document. No ruling is reopened.

## 3. The design

1. `builder_from(assigns, records, cluster)`: addendum 8's walk over an
   explicit history. A close-only hand is never the builder, and its carry is
   a fallback only (C2 below).
2. The verifier re-resolves the builder over the hands before the one it
   verifies, and its `close_only` line names the stamp when they differ.
3. A report may name its hand (`for_hand`, `assignments.py report
   --for-hand`). The pilot showed the unnamed rule (same session, on or after
   the hand) cannot tell two hands of one session apart when the report
   post-dates both. The record does not carry the fact, so the rule is not
   guessed at: an unnamed report reads exactly as before, and a named one is
   exact. A named hand the session never held is refused.

## 4. Monte Carlo (scratchpad `mc_cl583.py`; pre-registered in its docstring)

Worlds are random board histories driven through the real `hand`, `close` and
`record_handoff` on temp roots. Ground truth comes from generation (which hand
built, and when its report was filed), never from the walk. Seed 583,
3,000 histories.

Two amendments were made after looking, and both are recorded in the
docstring:
- **After the 300-world pilot:** grade C1 on worlds the record determines;
  report the ambiguous ones, and re-run with every report naming its hand.
- **After the first graded run:** the ambiguity flag first counted only hands
  up to the query hand. A report from a build *after* the query also satisfies
  the rule for an earlier hand, so the flag now counts the whole board. That
  was a flaw in the flag, not in the design. With the flag fixed, every miss
  that remained was an ambiguous world.

| Class (unnamed reports) | n | NEW exact | stamp exact |
|---|---|---|---|
| determinable, report after the close-only hand | 188 | **188** | 112 |
| determinable, reports on time | 775 | **775** | 775 |
| ambiguous, late | 389 | 312 | 247 |
| ambiguous, on time | 424 | 307 | 307 |

With every report naming its hand: **1,776 of 1,776 exact**; the stamp is
exact on 361 of 577 late worlds.

- **C1** GREEN: determinable 963 of 963, named 1,776 of 1,776.
- **C2** GREEN: no world that resolved before resolves to nothing.
- **C3** GREEN: wherever no report was late, NEW equals the stamp on every
  world, ambiguous ones included.
- **C4** GREEN: the stamp misses 76 of 188 determinable late worlds.

## 5. Break-test before adoption

- **Reused holdout / hindsight labels:** none. Truth is generated, not
  labelled after the fact.
- **Small N per cell:** the smallest graded cell is 188.
- **Uncounted trials:** one design and two flag amendments, all listed above.
- **Cost differences:** none.
- **Settled ruling reopened:** none. Addendum 8 is implemented as ruled.
- **Module duplicated:** none. `builder_of` is now a wrapper over
  `builder_from`, its one owner.
- **Scenario the research covers that the MC does not:** a report whose
  session later loses the cluster to a WITHDRAWN move (CL-343). The walk reads
  assignments of the same key only, so a moved cluster's builder is read on
  its successor key. Not exercised here; stated.
- **The ambiguity left in place:** an unnamed report post-dating two hands of
  one session. It is stated in `reports_hand`, pinned by
  `test_twin_an_unnamed_report_keeps_addendum_8s_rule`, and closed for every
  report that names its hand.

## 6. Tests

`tests/test_cl583_builder_of_carry.py`: 7 tests. On the shipped code the three
plants and the refusal fail, and the two twins and the closer guard pass. On
the fix, all 7 pass.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Gupta and Mumick, "Maintenance of Materialized Views: Problems, Techniques, and Applications", IEEE Data Eng. Bull. 18(2), 1995 (line 31) |
| A | Codd, "Further Normalization of the Data Base Relational Model", 1972 (line 32) |
| A | Snodgrass, *Developing Time-Oriented Database Applications in SQL*, 1999; the estate's own `known_by` cost lookups (line 33) |
| B | Fowler, "Event Sourcing" (martinfowler.com); a consultant who sells books and training (line 34) |
