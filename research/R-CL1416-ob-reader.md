# R-CL1416 build: creation reads the targeting table's mode and cutover_ref, and binds only to a referenced sole source (F336 / CL-1416, the O-B reader)

Session A11, worktree wt-A11, 2026-12-18. R-CL1416-1 Q1 was RULED B by Hussain on 2026-12-14 (addendum 1757). That
ruling is the design's gated cutover: until the pre-registered comparison rules a cutover at a phase boundary, the
table reorders creation's queue and filters nothing. This is the reader that 1757's LEFTOVERS name. It is built
PROVISIONAL under ledger 0766b79b, on the READY four-step note `research/R-CL1416-creation-sole-source.md` (claim row
PROVISIONAL), because Q2 of the same row, whether the cutover pre-registration is re-ruled for power, is still open.
Q2 does not change this reader. It changes only the rule that would write the flip.

## Route (R4)

The claim, with its file and quote: `adaptive_apex/prospecting/creation_universe_sync.py` `load_targeting_rows`
returns `rows if isinstance(rows, list) else []`. The table's `mode` and `cutover_ref` are read by nothing on the
creation side. And `adaptive_apex/prospecting/emission.py` `run_tick` builds every table with `mode="shadow",`, so
a flip written onto the table is overwritten on the next tick.
- Step 2 (own docstring): `targeting_table.py` says *"`sole_source` without that reference is refused — the
  contract"*. The contract exists on the WRITE side only.
- Step 4 (who consumes the value): `scripts/loop_background.py` main and `scripts/run_prospecting.py` both read
  rows only. Measured: `grep cutover_ref|sole_source` outside `targeting_table.py` finds no reader.
- Step 6 (the ledger): addendum 1757 rules B and lists the reader as an open BUILD.
The claim survives: a ruled cutover has no path to creation.

## Differential

- **G1, an unbuilt reader (chosen).** The seam (`MODES`, the constructor's refusal) exists, and no consumer reads
  it. Evidence: the route above, and step 1 of the four-step note (O-B: *"`load_targeting_rows` drops `mode`, so
  no consumer could ever see a cutover"*).
- **G2, a flip that cannot persist (found in this build, and closed with it).** Even with a reader, `run_tick`
  hard-codes `mode="shadow"`. A flip would last at most until the next fabric tick. The evidence that separates G1
  from G2: a reader-only build passes a reader test and still never binds live, so G1 alone is the check, not the
  gap.
- **G3, the comparison that writes the flip is missing.** Real, and NOT this build. The comparison's decision rule
  is the open Q2. Building its writer before Q2 is answered would build on a rule that may be re-ruled. It is stated
  STILL OPEN.

## Gap

Missing: a path from a ruled cutover to creation. Today, in its absence, creation hunts its whole merged universe
whatever the table says, and a `sole_source` flip, if anyone wrote it, would be erased by the next tick. That is
correct only while the table is in shadow, and only by accident.

## Classification

This touches the universe creation hunts, which the drill lists as a STOP class. The universe change is Hussain's
ruled B (addendum 1757): bind at the boundary, and only on the comparison. The build changes nothing today. The
live table is `shadow`, binding reads False, and creation keeps all 1,258 cells (measured below). It adds no
number. It is built PROVISIONAL (ledger 0766b79b) because CL-1416's Q2 is open. Not Sharia, not a venue order,
not money.

## Pre-mortem

Assume this failed within a month. Why?
- **A sole_source table with no rows stops creation.** It cannot. `source_binding` refuses an empty sole source,
  logs it, and keeps the whole universe.
- **A hand-written flip without its reference binds creation.** It is refused at the reader and at the emitter
  (`carried_mode` carries it as shadow, with the reason), so the tick never crashes on the constructor's refusal.
- **The flip is erased by the next tick.** Closed: `carried_mode` carries a valid flip forward. Writing `shadow`
  back is the rollback.
- **The table goes missing on the cutover day and creation silently widens.** It does widen, by design, and the
  log line says "no targeting table". A missing table is not an empty one (targeting_table.load's own rule).
- **The sweep crashes.** The reader tolerates absence and bad JSON exactly as `load_targeting_rows` did.

## Research

The four-step note `research/R-CL1416-creation-sole-source.md` carries the graded sources (step 2, nine rows).
Those bearing on the reader:

| Grade | Source | Verbatim | Bears on |
|---|---|---|---|
| A | Breck, Cai, Nielsen, Salib, Sculley, "The ML Test Score", IEEE BigData 2017, https://research.google.com/pubs/archive/aad9f93b86b7addfea4c419b9100c6cdd26cacea.pdf (Google) | *"Models can be quickly and safely rolled back to a previous serving version."* (Infra 7) | the flip persists, and flipping back is the rollback |
| A | Nosek, Ebersole, DeHaven, Mellor, "The preregistration revolution", PNAS 2018, https://pmc.ncbi.nlm.nih.gov/articles/PMC5856500/ (Center for Open Science) | *"Preregistration distinguishes analyses and outcomes that result from predictions from those that result from postdictions."* | binding only on a cutover_ref keeps the cutover a prediction |
| B, argues the other way | Johari, Pekelis, Walsh, "Always Valid Inference", arXiv:1512.04922v3, https://arxiv.org/abs/1512.04922 (Optimizely, which sells A/B testing) | *"the opportunity cost of longer experiments is large"* | against waiting a full phase; that is Q2's question, not the reader's |

**Simulation leg (planted run):** tests/test_cl1416_ob_reader.py. No figure, threshold or policy moves in this
build. The rule's own gate is `scripts/mc_r_cl1416_1_cutover_rule.py` (results 043e6f40), and Q2 carries it.

## Reconciliation

- **Code:** the table can carry `sole_source`, and nothing reads it. The emitter writes `shadow` regardless.
- **Vault and ledger:** Q3 (addendum 163) and 1757 rule a gated cutover, and the pre-registration says *"the
  table's `mode` flips to `sole_source` with `cutover_ref` naming this file plus the comparison record's id"*.
- **Research:** the cutover is shadow first, with a rollback.
- **Where they disagree, and why:** the code built the write-side contract and stopped. That is an unbuilt intent,
  not a stale document. The build supplies the read side and the persistence.

## Measurement (measured on this tree, against the live stores, 2026-12-18)

On the live `data/prospecting/targeting_table.json` (generated 2026-12-18, 101 rows, mode `shadow`, cutover_ref
none), `source_binding` reads False with "shadow", and `carried_mode` reads `('shadow', None, 'carried')`. Creation
keeps all 1,258 cells of the merged universe (hand file, synced and discovered). If the same table were bound, it
would keep 101 of 1,258: crypto 53 of 552, equities_singles 48 of 637, and 0 in every other class (forex 0 of 28,
commodities 0 of 17, research_only 0 of 11). That is the order step 1 measured on 2026-12-11 (120 of 1,258), and
it is why B gates the flip on the comparison. Script: `research/data/R-CL1416/ob_live_measure.py`, output
`research/data/R-CL1416/ob_live_measure_2026-12-18.txt`, run from wt-A11 against the live tree, read-only.

## Plants

`tests/test_cl1416_ob_reader.py`: 15 nodes. The 14 written first were all RED on HEAD 1aa41359: the plants because
the fault is real, the twins only because the functions were absent. The 15th
(`test_twin_sole_source_whose_rows_name_nothing_is_refused`) was added after break test #3 found its case. The
build passes 15/15.

## Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** none. The reader decides nothing
  statistical, and the comparison is not built here.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. It builds 1757's B and Q3's gated cutover, and keeps the constructor's
  refusal.
- **An existing module it duplicates:** none. `capability_inventory --check sole_source` names only
  `targeting_table.py`, the write side. The reader reuses `load_targeting_rows` and `row_symbols`, the CL-1431
  spelling rule, so the filter matches exactly and never by base (a twin pins ASML.US against ASML.AS).

## What the mechanism does that the check does not require (R3)

1757 asks for a reader that filters only on a referenced sole source. The build adds three things the ask does not
require:
- It makes a flip survive the fabric's next tick, and makes flipping back the rollback.
- It refuses an empty sole source, one whose rows name no instrument, and an unknown mode, keeping the whole
  universe, and says why.
- It logs the binding state on every sweep pass, so a cutover or a rollback is visible in bg_run.log.

**Agreement:** the code, the ledger and the research agree that creation binds only after the pre-registered
comparison. The live measurement agrees that nothing changes today (shadow, 0 cells dropped). They DISAGREE on one
point, carried to Q2: the research (S5, S7-S9) says the pre-registered rule may hold a better table for a phase,
and that is the open re-ruling, not this reader.

**STILL OPEN:** the comparison that writes the flip (G3) waits on Q2.

### Break test F336-CREATION-OFF-TABLE-SOURCE#3
- attack the check's own claim :: `py -3.14 research/data/R-CL1416/breaktest_ob.py --live <live root>` item 1, 13 adversarial tables and cells (number ref, null or upper-case mode, rows as a dict, bare list, truncated and empty file, emitter with a blank ref or unknown mode); output `research/data/R-CL1416/breaktest_ob_2026-12-18_run1.txt` and `_run2.txt`. Run 1 FOUND a defect: a `sole_source` table whose rows name no instrument bound creation and kept 0 cells. `source_binding` now counts named rows only, and `tests/test_cl1416_ob_reader.py::test_twin_sole_source_whose_rows_name_nothing_is_refused` pins it. Run 2: 0 FAIL
- include files I did not write :: `py -3.14 tools/suite_time.py focused --paths adaptive_apex/prospecting/creation_universe_sync.py adaptive_apex/prospecting/emission.py scripts/loop_background.py tests/test_cl1416_ob_reader.py --run`, which runs every test file that imports or reads the three changed modules (the store-write census `tests/test_f200_append_census.py` among them)
- vary the world size :: `research/data/R-CL1416/breaktest_ob.py` item 3: 0 cells, a one-row table, and 100,001 cells against the live 101-row table (0.005 s); `research/data/R-CL1416/ob_live_measure_2026-12-18.txt` gives the live 1,258-cell universe
- try the obvious fix and show it is wrong :: `research/data/R-CL1416/breaktest_ob.py` item 4. A reader alone is wrong: `git show 1aa41359:adaptive_apex/prospecting/emission.py` hard-codes `mode="shadow",`, and a flip saved the base way reads back as shadow after one tick. With `carried_mode`, the flip survives
- run it where I did not write the tests :: `py -3.14 research/data/R-CL1416/ob_live_measure.py` against the LIVE tree's stores (table, hand file, synced and discovered universes): shadow, 0 cells dropped
- reproduce on the unchanged code first :: `py -3.14 -m pytest tests/test_cl1416_ob_reader.py` on HEAD 1aa41359 before the build: 14 failed
- walk it on the AST, not on a string :: `research/data/R-CL1416/breaktest_ob.py` item 7 walks `scripts/loop_background.py` main's AST. All four calls are present; `bind_to_table` is called only inside `if _bind` and before `attention_order`; there is no second rows reader
