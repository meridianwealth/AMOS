# R-CL1409 — a PARK vanished from the table, and the pre-screener's empty record read as "drained"

F327-ATTENTION-LADDER-UNWIRED / CL-1409, parts (2) and (3). Session A15,
worktree wt-A15, 2026-12-11. Built on 9d6f6793. No figure, threshold or
screening rule moves; no ruling is read or self-resolved. Part (1), the
versioned taxonomy's missing importer, and the PIN/PARK WRITER are NOT
built here (see Not built).

## Route

**The claim, with its file and quote** (vault `05-build/open-items.md`
CL-1409, measured 2026-12-10 by A6, research/R-FABRIC-CONTRACT-2026-12-10.md
section 5, GOVERNANCE.md): `adaptive_apex/prospecting/emission.py`
`if lane_entry is not None and lane_entry.event is FabricEvent.PARK:` then
`continue`; and `pre_screener.py` `untouched = [n for n in snapshot.all_nodes`
/ `if gate.buckets.get(n.instrument, n.venue) is None]` after `run_tick`
routed every snapshot node.

1. Our own data: `data/prospecting/fabric_ledger.jsonl` (live tree): PIN 0,
   PARK 0, SCREEN_VERDICT 0 (the row's count, 159,234 rows).
2. The failing thing's own docstring: `emission.py` step 4 says "Parked
   patches leave the table; pinned patches rank first, reason shown".
3. Provenance and scope: the spec, `amos_edge_prospecting_v4.yaml`
   `manual_lane`: "Hussain may PIN a patch ... or PARK one out at any time;
   logged with a one-line reason, shown on the targeting table (P-R29)".
   `P-R36_background_pre_screener` (ratified 2026-09-02): "verdicts cached
   ahead of touch".
4. Consumer: creation reads the table's rows (a parked patch's instruments
   must stay out of them); Hussain reads the table for his lane (C-G12).

Steps 2 and 3 answer by **clause (a): two owners contradict.** The code's
docstring says a parked patch leaves the table; the spec says the park is
shown on it. That contradiction is the finding. Reconciled below.

## Differential

- **G1 (part 2): the park is dropped where it should be shown.** Separating
  evidence: the spec text above against the `continue`; `TargetingTable`
  had no field that could show a park.
- **G1' (part 2, rejected): the park should keep its rows, marked.** That
  would put parked instruments back on creation's queue (creation reads
  rows), which is what a PARK exists to stop. Rejected.
- **G2 (part 3): the pre-screener is wired after screen-on-touch, so it
  cannot screen.** Evidence: `run_prospecting.py` calls `pre_screen_tick`
  after `run_tick`, which routes every `snapshot.all_nodes`; the queue reads
  the same snapshot. So its queue is empty by construction.
- **G2' (part 3, rejected for this build): move the pre-screen before
  touch.** It would change WHICH path pays for a screen, not any verdict
  (one gate, one bucket store), but it reorders the compliance path, which
  this build does not touch (Classification). What the row names as the
  harm is the RECORD: "its record (0 rows) reads as 'nothing to screen'
  rather than 'cannot screen'". That is built.

## Gap

Missing: a place on the table that shows every PIN and PARK in force with
its reason; and a pre-screen result that says why it screened nothing. Today
in their absence: a parked patch would vanish from the table with no visible
mark, and the pre-screener reports "queue drained" on every tick.

## Classification

The table's presentation and a summary string. The rows creation reads are
unchanged (a parked patch's instruments still leave them, as before); no
screening verdict, order or bucket changes. Not money, a venue order, the
universe, compliance, a §51/§46.3 amendment, an append-only rewrite, an
external send, or a new number. Inside the delegation interval. The
compliance-path reorder (G2') is named, not built.

## Pre-mortem

*Assume this fix failed in a month. Why?*

- **A park is written and nobody reads the block.** The block is on the
  same table JSON every reader loads; the count of instruments held out is
  carried so the park's effect is visible. The writer does not exist yet
  (Not built), so today the block is empty on the live table.
- **An old table without the block fails to load.** `load` reads
  `payload.get("manual_lane") or ()`: an absent block is an empty lane.
- **A bare PARK breaks the tick.** `FabricEntry` already refuses a PIN or
  PARK without a reason (P-R29), and the table refuses one too.
- **The "cannot screen" text is wrong on a tick that touched nothing.** It
  is emitted only when the queue is empty AND the snapshot has nodes, i.e.
  every node already carries a cached verdict; the text says "cached
  verdict", not "routed this tick".

## Research

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | `amos_edge_prospecting_v4.yaml` `manual_lane` and `P-R29_manual_lane` (ratified spec, "T-R18 pattern extended from strategies to markets") | a PIN or PARK is logged with a one-line reason and shown on the targeting table | the governing text for part 2 |
| A | `amos_edge_prospecting_v4.yaml` `P-R36_background_pre_screener` (ratified by Hussain 2026-09-02) | the pre-screener caches verdicts ahead of touch, on sub-reserve budget | why an empty queue after touch is "cannot", not "drained" |
| E | The other way: the code's own docstring, "Parked patches leave the table" | a park removes the patch from the table entirely | reconciled: it leaves the ROWS, and is shown in the lane block |

## Reconciliation

Code (what runs): parks dropped silently; pre-screen after touch. Spec
(what was ruled): parks shown with a reason; pre-screen ahead of touch.
Research: the spec itself is the primary source. Cause of the disagreement:
**a stale document inside the code** (the docstring's "leave the table" was
read as "vanish"; struck by a dated note in place) and **an unbuilt intent**
(no field could show a park; the pre-screen was wired after touch). Reconciled:
the park leaves the rows and is shown in `manual_lane`; the pre-screen's
record says it cannot screen.

## Own measurement

Measured on this tree (wt-A15, 9d6f6793): the live ledger's PIN, PARK and
SCREEN_VERDICT counts are the row's (0, 0, 0); the live table has no
lane field. Plants on HEAD 9d6f6793 (HEAD export in scratch, PYTHONPATH
first): `tests/test_cl1409_lane_shown_and_prescreen_record.py`, 5 RED,
1 GREEN (the drain twin, which HEAD already satisfies); the pre-screen plant
fails on `'queue drained'.startswith('cannot screen')`, the lane plants on
the missing `manual_lane`. After the build: 6 collected, 6 passed.

Focused set (`suite_time.py focused --scanners`, 76 files for 4 paths):
1104 collected, 1102 passed, 2 errors at setup
(`test_f45_citation_artifacts_path`, `test_f48_cited_evidence_unstaged`),
ENV: both pass alone (2/2) and import nothing of this build. Live lane:
6 collected, 6 passed.

## Simulation

**Simulation leg (planted run):** tests/test_cl1409_lane_shown_and_prescreen_record.py

No mc_ gate owed: no figure, threshold or policy moves.

## Break-test before adopting

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost
differences: n/a, no estimate. A settled ruling it re-opens: none; P-R29 and
P-R36 are applied as ratified, and the screening order is untouched. An
existing module it duplicates: `manual_lane_state` is the one fold of the
lane and is reused; no second lane store (its docstring: "a second store of
pin state beside the ledger would be R-002's shape").

## Not built (open on the row)

- **Part (1): `prospecting/taxonomy.py` has no importer and no store.** Its
  caller is the tick in `scripts/run_prospecting.py`, held by A8 (F321).
- **The PIN/PARK writer.** P-R29 makes the lane Hussain's; a writer a
  session could call would let a session steer the universe's attention.
  Who may write it (and how a tool tells his typed command from a
  session's) is the open question; not decided here.
- **Moving the pre-screen ahead of touch (G2').** It reorders the compliance
  path; named, not built.

**Agreement:** the spec and the code's behaviour disagree on the park and
on the pre-screen's place; the code's own docstring disagreed with the spec
(clause (a)). Reconciled on the spec for what this build touches (the park
is shown, the record says cannot screen); the screening order is left as it
runs, so where code and spec still disagree is named in Not built.
