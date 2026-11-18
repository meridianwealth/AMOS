# R-CL639-CL640 — the claim route's circular ruling block, and the claim that guarded nothing (F91)

Session A2, worktree wt-A2, 2026-11-11. Handed by Hussain at A2's terminal
("Take cluster F91-SESSION-ACCOUNTABILITY"), recorded to A2 by amos-assistant
the same day (prod-18, the previous holder, gone and holding no claims).

## Route (R4)

**CL-639, the claim, with its file and quote.** `tools/fold_claim.py`, the
claim branch: *"REFUSED: {c.key} is ruling-blocked by {hits} — a blocked
cluster holds no claim; research it to station 3"*, where `hits` is every
open row of the cluster the rulings sitting holds
(`tools/fold_clusters.py` `ruling_blocked`).

1. **Our own cached data.** The project's session transcripts hold every
   refusal the tool ever printed: 36 distinct (cluster, rows) refusals from
   2026-10-14 to 2026-11-10 (measured below). A7's probe
   (`research/R-F151-hook-upkeep.md` in wt-A7, section 6) counts 12 of 33
   auto-mode denials as the `--no-ruling-check` override.
2. **The failing thing's own docstring.** `tools/fold_claim.py`: *"Take a
   claim at BUILD start, for a READY cluster only — a cluster with an open row
   in the rulings queue holds no claim"*. It assumes an open row in the queue
   means a decision owed BEFORE the build.
3. **Provenance and its scope.** `alerts/rulings.ruling_cell` reads a RULED
   disposition that says part is still open as OWED (`_STILL_OPEN`): right for
   HIS queue, since the part is owed to him. The scope of that reading is the
   sitting, not the claim.
4. **Who consumes the value.** Two consumers read one class: the sitting (is
   it owed to him?) and the claim tool (may a build start?). A part owed AFTER
   a measurement the build makes is owed to him and must not block the build.
5. **The store of what happened.** Vault 1686501 (2026-11-10) is CL-616's
   cell at the refusal: *"RULED (ledger addendum 1122): 'recommendation
   taken'; the qualification bar for judgement roles still open (Hussain sets
   it on the 30-case requalification ...)"*. Addendum 1125: *"Taken by Hussain
   at this terminal with `--no-ruling-check`, because the block is circular."*
6. **The ledger.** Addendum 1133 rules the override stays his typed act (a)
   and names (b), a session acting on a recorded yes, as *"the upgrade if the
   need recurs after"* the circular gap is fixed. This build does not take (b).

Clause (a): two consumers of one class is the finding. Step 5 answered.

**CL-640, the claim, with its file and quote.** `fold_claims.py`'s docstring:
*"a unit is ... ``path::name`` — a top-level function or class, or
``path::module::NAME`` for a module-level constant"*; `touched_symbols` names
an edited constant ``module::NAME`` (`_names`: `f"module::{t.id}"`);
`check_commit` compares the claimed name to the touched name as strings
(`elif n in touched`). `validate_units` accepts any name. So a claim spelled
``path::NAME`` on a constant is granted and matches no edit. Step 2 answered
(the docstring states the two forms; the code never relates them).

## Differential

CL-639:
- **G1 — the claim tool reads "owed to him" as "owed before the build".**
  For: CL-616's refusal; the sitting's OWED class carries no "when". Against:
  none found.
- **G2 — the ruling's SHAPE is the defect** (a bar should be pre-registered
  before the measurement, so a deferred bar should not exist). For: Kerr 1998,
  Nosek et al. 2018 (graded below). Against: the shape is Hussain's ruling,
  given; the claim tool's job is not to re-rule it. G2 is recorded as a limit
  and a recommendation, not built.
- **G3 — the sitting should not hold the row at all** (class it CONDITIONAL).
  Against: it would take the open part off his queue and change a reader whose
  classes a frozen gate pins (`ruling_record`'s CL-394 N7 note); his queue is
  right as it is.

CL-640:
- **G1 — two spellings of one binding, compared as strings.** For: measured
  106 of 1,029 named claims in the bare form.
- **G2 — sessions mis-typed the unit.** Against: the docstring offers both
  forms and the tool printed CLAIMED; nothing told any session the unit was
  dead.

## Gap (R3)

CL-639: nothing distinguishes a ruling owed before a build from a part owed
after its measurement; today the tool refuses both, and only Hussain's typed
override passes. CL-640: nothing relates ``NAME`` to ``module::NAME``; today a
bare claim on a constant is granted, shows HELD, refuses no peer, and refuses
its own holder's edit as outside the claim.

**What the mechanism does that the check does not require.** It records on
the claims ledger which owed parts a build ran under (`deferred`), prints the
open clause with the instruction to set nothing it leaves open, says which
rule blocked each refused row, and stores every named unit in the one form the
commit route reads, noting a name the file does not bind.

## Classification

Governance tooling of the fold programme. No money, venue order, universe,
compliance, §51/§46.3 amendment, append-only rewrite, external send, or new
number in a decision path. The sitting's classes are unchanged. Ruling 1133
(the override is his) and Q1 of `research/R-WAVE-CLAIMS.md` (row split) are
untouched.

## Pre-mortem

Assume this failed in a month. (1) A session claimed past a deferral and SET
the deferred value itself — the tool prints and records the clause, but cannot
see a value set in code; the drill's HALT class on a new number is the guard.
(2) A recorder wrote a deferral to a sitting with a measurement word in it
("set by him after reading the sitting's figures") and released a block owed
before the build — the measurement noun is a heuristic; the record shows
`deferred` on the claim row for audit. (3) A real circular block was written
without the grammar (CL-45's "option (D) is the step") and still needs the
override — a false BLOCK, the old behaviour; the refusal now prints the
grammar that releases it. (4) A file defines a def and a constant of one name —
the two are one binding in Python, so collapsing them over-protects, never
under-protects.

## Research (graded)

| # | Source | Grade | Finding | Use |
|---|---|---|---|---|
| 1 | Coffman, Elphick & Shoshani, "System Deadlocks", ACM Computing Surveys 3(2), 1971, doi 10.1145/356586.356588 | A | deadlock needs mutual exclusion, hold-and-wait, no preemption and CIRCULAR WAIT; breaking any one prevents it | the claim waits on a ruling that waits on the claim's own output: a circular wait; this build breaks the cycle at the claim, not the ruling |
| 2 | Python Language Reference 4.2.1, "Binding of names" (docs.python.org) | A (the language's normative definition) | "function definitions ... assignment ... bind names"; "If a name is bound at the module level, it is a global variable" | a def and a constant share one namespace, so ``NAME`` and ``module::NAME`` are one binding: aliasing them is exact |
| 3 | Gray, Lorie, Putzolu & Traiger, granularity of locks, VLDB 1975 / IFIP 1976 | A | a lock names a resource in a hierarchy; correctness needs every requester to name the same resource the same way | a claim is a lock: two names for one binding defeat it |
| 4 | Kerr, "HARKing", Personality and Social Psychology Review 2, 1998; Nosek et al., "The preregistration revolution", PNAS 115(11), 2018 | A (the second's effectiveness is contested: van den Akker 2023) | a criterion set after seeing results is accommodation passed off as prediction | ARGUES THE OTHER WAY: a deferred bar is set after the measurement; recorded as a limit and a recommendation (below), not built |
| 5 | Arkes & Blumer 1985, OBHDP 35; Staw 1976, OBHP 16 (replications mixed) | A / B-grade replication record | sunk cost and escalation: a built thing biases the later decision toward it | ARGUES THE OTHER WAY: building before the ruling biases the ruling; mitigated by the build being a MEASUREMENT he asked for, not the decided option |
| 6 | FDA, "Adaptive Designs for Clinical Trials of Drugs and Biologics", 2019 (fda.gov/media/78495) | A (regulatory guidance; read through secondary summaries, the PDF's text not retrieved) | an interim decision is legitimate when its rule is prespecified | supports recording the deferral in the ruling itself, not inferring it |

No B or C source was leaned on.

## Reconciliation

Code: the claim tool blocks every queued row; the commit route compares names
as strings. Vault: CL-616's cell defers the bar to the build's requalification;
the register calls CL-639 and CL-640 engineering's, no ruling. Research: a
circular wait is broken by removing one edge (1); one binding must have one
name (2, 3); a deferred criterion invites HARKing (4) and a prior build biases
the decision (5). **Why they disagree:** the claim tool predates partial
rulings (an assumption the record since overturned: six partly ruled cells
appeared from 2026-10-08), and the two name forms were documented and never
related (an unbuilt intent). Reconciled: release only a part the RECORD itself
defers to a measurement, keep it on his queue, and record that the build ran
under it; give every binding one key.

## Measured on this tree

- **CL-640** (live claims ledger `data/governance/fold_claims/claims.jsonl`,
  2026-11-11, 1,932 rows, 1,177 claim rows): 1,029 distinct named claims;
  595 used ``module::``, 312 named a def or class, **106 named a module-level
  binding bare (10.3%) and guarded nothing**, 10 named nothing the file binds
  now, 6 named a gone or non-Python file. Among the 106: `CL_DISPOSITION` 21
  times, `FOLDED_CL_IDS` 17, `UNFOLDED_CL_BASELINE` 17, `CLUSTERS` 9,
  `FAULT_CLASS` 9, `UNFOLDED_CL_VAULT` 9, `NON_RECORD_SITES` 5 — the shared
  fold constants the claims existed to protect.
- **CL-639** (project transcripts, every printed refusal): 36 distinct
  (cluster, rows) refusals, 2026-10-14 to 2026-11-10. Read against the vault
  at each refusal's time: every one was a wholly owed row or a row not yet
  carrying its ruling, except F149's. Across the vault's whole history
  (652 commits of `05-build/open-items.md`): 781 distinct (row, cell) states,
  135 read OWED, **6 partly ruled** (CL-140, CL-45, CL-48, CL-51, CL-521,
  CL-616). Of those, by reading the ruling and its addendum, three were
  circular (CL-45 and CL-51: "option (D) is the step", a measurement; CL-616:
  the requalification) and three were separate decisions.
- **The shipped reader over that whole history releases exactly one state**,
  CL-616's (vault 83c287a and 1686501's wording). Zero false releases on the
  record. CL-45 and CL-51 stay blocked: their prose never says the open part
  waits on the step (a false BLOCK, the old behaviour; stated below).

## Simulation

`scripts/mc_cl639_cl640_claims.py`, clauses pre-registered in its docstring
before the first run, R24 declared. Fixed seeds 639 and 640, 1,000 worlds
each (trial 1, the only trial): N1 0, N2 0, N3 0; D1 0 false releases of 769
and 746 negatives; D2 recall 1.00 (by construction of the stated grammar; it
says nothing about prose outside it); D3 the record as labelled; D4 the
any-deferral arm false-releases 61% and 59% (se about 1.8%). Fresh seed
20261111: GREEN. Plants: `name_key` as identity reads RED on N1 (35, 38),
N2 (18, 15) and N3 (36, 51); `_MEASUREMENT` matching all reads RED on D1
(105 of 387, 116 of 366). Scenario coverage against the research: the
circular wait (1) is the D3 CL-616 case; aliasing (2, 3) is N1-N3; HARKing and
sunk cost (4, 5) are not simulable here and stay a limit.

## Break test (before adopting)

- **Reused holdout:** the reader was written from the six partly ruled cells;
  D3 is therefore in-sample. The out-of-sample read is the 775 other states
  of the record, where it released nothing. Honest: N = 6 partly ruled cells
  ever, one circular case in the grammar.
- **Hindsight labels:** "circular" was assigned by reading each ruling after
  the fact; the error direction of a wrong label is a false BLOCK only.
- **Small N per cell:** six real partial cells; the simulation's recall is
  grammar recall, not field recall. Stated.
- **Uncounted trials:** one design, one gate trial, no amendment.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none — 1133 (override his), Q1 (row
  split, his), CL-500 (the writer's deferral refusal) and the sitting's
  classes are unchanged; the deferral grammar is `ruling_record._DEFERRED`'s.
- **An existing module it duplicates:** none — the cell split is
  `rulings._fault_rows`, the class `rulings.ruling_cell`, the deferral
  `ruling_record._DEFERRED`, the addendum set `rulings._ledger_addenda`.

**Agreement:** code, vault and research agree that the two refusals were
defects of the tool, not of the rulings; they DISAGREE on whether a deferred
bar should exist at all (research 4 says set criteria first). That
disagreement is Hussain's ruling shape and is carried as a recommendation.

## Limits and recommendation

- A deferral written outside the grammar still blocks (CL-45's shape). The
  refusal prints the grammar; `tools/record_ruling.py --still-open "the X
  still open, set by him after <the measurement>"` writes it.
- The tool cannot see a build set the deferred value; the HALT class on a new
  number in a decision path is the guard.
- **Recommendation (untested as a ruling, raised to amos-assistant):** when a
  ruling defers a bar to a build's measurement, record the bar's VALUE before
  the measurement's result is read (Kerr 1998; Nosek 2018). Whether CL-616's
  bar of 0.60 was fixed before its 30-case result was read is not measured
  here.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Coffman, Elphick & Shoshani, "System Deadlocks", ACM Computing Surveys 3(2), 1971, doi 10.1145/356586.356588 (line 115) |
| A | Python Language Reference 4.2.1, "Binding of names" (docs.python.org) (line 116) |
| A | Gray, Lorie, Putzolu & Traiger, granularity of locks, VLDB 1975 / IFIP 1976 (line 117) |
| A | Kerr, "HARKing", Personality and Social Psychology Review 2, 1998; Nosek et al., "The preregistration revolution", PNAS 115(11), 2018 (line 118) |
| A | FDA, "Adaptive Designs for Clinical Trials of Drugs and Biologics", 2019 (fda.gov/media/78495) (line 120) |
