# R-CL1070 — the point-in-time replay ledger records the timing permutation it promises (F199 / CL-1070)

Session A5, worktree wt-A5, 2026-12-11. Cluster F199-PIT-REPLAY-PROOFS (dispatched from batch
B-2026-12-11b, Hussain "yes"). Engineering row, no ruling asked: no figure, threshold, gate or
decision path moves. The block this fixes is RECORD-ONLY (`decides: False`, R-L02-1/R-L02-2).

## Route (R4, step that answered: 2, the failing thing's own docstring; clause (a))

The defect claim, with its FILE and QUOTE:

- `adaptive_apex/research/pit_replay.py`, module docstring part 4: *"Every replay is one row in an
  append-only ledger beside the pool (`data/trials/pit_replays.jsonl`): strategy, window,
  admissibility label, paper Sharpe, trips, regimes, permutation p, the candidate basis."*
- The same file, `replay_judged` at HEAD 396a94dc: `block["timing"] = timing_report(sid, result,
  series, dev_n)` and later `row = record_replay(ledger_path, result, replay_on=run_on,
  known=dict(known) if known is not None else None)`, with no `timing=`.
- `record_replay`: `"timing": dict(timing) if timing else None`.

Step 1 (our cached data) confirmed it: 297 of 297 ledger rows read `"timing": null`. Step 2 (the
docstring) answered it. Under clause (a) two owners disagree (the docstring and `record_replay`'s
own `timing` parameter say the row carries p; the only production caller never passes it), and that
contradiction IS the finding.

## Check what exists

`tools/capability_inventory.py --check "replay ledger timing"` and `--check "permutation p ledger"`:
no module. Readers of the ledger, by grep of `pit_replays`/`REPLAY_LEDGER`/`record_replay` across
`adaptive_apex/`, `scripts/`, `tools/`: `pit_replay.replay_judged` itself (the look count and
`_relook_block`, CL-977), `pit_replay.ReplayLedgerIndex`, `scripts/mc_pit_replay.py` (calls
`record_replay` without timing, its own fixtures), `scripts/mc_cl695_pit_capture.py` (reads the
ledger, does not read timing). No reader re-derives or backfills timing. Nothing to reuse beyond
`record_replay`'s existing parameter.

## Differential

1. **The call site drops an argument** (`replay_judged` never passes `timing=`). Evidence for: the
   code above; a temp-ledger run of `replay_judged` writes null while its block holds a p (plant
   1, RED on HEAD).
2. **`timing_report` fails in production and returns nothing.** Evidence against: `timing_report`
   returns `{"error": ...}` on failure, a non-empty dict, which `record_replay` would have written;
   and the judged rows of 2026-12-09..10 carry a real p (34 of 34, below). So the computation runs.
3. **The ledger rows predate the timing code.** Partly true and it SEPARATES two populations: the
   judged rows (`bg_failures.jsonl` `paper_replay`) carry no `timing` key at all for 263 looks of
   2026-11-19..12-08, and carry a dict for 34 looks of 2026-12-09..10. `timing_report` entered the
   code on 2026-11-18 (0b7da178), so the 263 are release lag (the standing loop ran a release
   without it), not this defect. But the 34 computed looks are ALSO null on the ledger, which only
   candidate 1 explains.

`fix_loop.py diagnose` is not run: `fix_loop.py take CL-1070` answered *"REFUSED: CL-1070 is not a
live row in the queue (state absent); only the checker opens rows"*. The row is an unfolded fault
row; the fold note carries it (as F325's did).

## Gap

**What is missing:** the ledger, the one store of replays and the one read by CL-695's R-CL695-3,
does not carry the timing permutation the module promises it carries, and a relook's block (CL-977,
read from the ledger's first look) carries no timing at all. **What the system does today in its
absence:** the p is written only on the judged row's block; a reader of the ledger sees null on
every row and cannot tell "never computed" from "computed and dropped", and must rebuild every
replay's positions to get it (which R-CL695-1, addendum 1609 item 5, had to do).

**What the mechanism does that the check does not require (R3):** (1) a relook's block now carries
the first look's RECORDED timing, so a relook reports the p of the look it stands on rather than
nothing; (2) where the first look's row holds none (every row written before this build), the block
says `UNRECORDED` with the reason, never a missing key or a bare None (R4 clause (c): an absence is
declared, not read as a value); (3) the rare fallback relook branch (CL-977's late key miss) no
longer carries a p recomputed on this look, matching its own rule that a relook never carries the
recomputed figures.

## Classification

Not in the delegation interval: no money, venue order, universe or compliance; no §51/§46.3
amendment; no append-only store rewritten (the 297 null rows are left as written, NOT backfilled:
appending a supplement row with the same key would count as a second look, and rewriting is
forbidden); no external send; no new number in a decision path (the timing block is record-only and
read by no verdict). Engineering's to build.

## Pre-mortem

"Assume this fix failed in a month: why?"
- **The live ledger still reads null.** The standing loop runs a release, not this tree; the
  ledger moves only after a release built from a commit carrying this is adopted (Hussain's act,
  CL-244). This is the most likely "failure" and is a deploy lag, stated in the contract below.
- **A consumer reads `timing is None` as "no p".** After this build a new row is never null from
  `replay_judged`; old rows stay null. The relook block says UNRECORDED for them. A future reader of
  the raw ledger must treat null as "written before CL-1070", which this note and the constant's
  comment say.
- **Row size.** The timing dict is five numbers and a seed (~150 bytes per look; 297 looks in 23
  days), immaterial.
- **The permutation is mistaken for a lookahead proof.** It is not (Masters, below); the block
  already carries `lookahead_proof` separately, and the ledger carries what the docstring names.

## Research (graded)

The literature on replay, snooping and the permutation test is graded and quoted in tree in
`research/R-CL57-59-pit-replay.md` §3 and `research/R-F199-pit-replay-proofs.md` (step 8). It is
cited, not re-graded. This row is a wiring defect; what the sources settle is only whether the
derived p belongs on the ledger row.

| Grade | Source | What it contributes here |
|---|---|---|
| B | Masters 2020, *Permutation and Randomization Tests for Trading System Development* (self-published; sells the book and its C++ code), graded at `research/R-F199-pit-replay-proofs.md` step 8 | the test `timing_skill` runs; it answers timing against chance, **not lookahead**. Shapes only the scope: the ledger carries the p as a timing report, never as a proof |
| A | Arnott, Harvey & Markowitz, JFDS 2019, quoted at `research/R-CL57-59-pit-replay.md` §3 | a replay is never true out-of-sample; supports keeping the record record-only (`forward_evidence: False`), which this build does not touch |
| A | Codd 1970, *CACM* 13(6), "A Relational Model of Data for Large Shared Data Banks" (recalled, not re-read this session) | **ARGUES THE OTHER WAY:** a derived value stored beside its source is redundant and can come to disagree with it; store the source and derive. Answered below: here the source (the replayed positions and the window's returns) is NOT on the ledger, so the p cannot be derived from the ledger at all, and the block and the row are written from the same dict in one act |
| D | this tree's measurement (below) | 297 of 297 rows null; 34 looks computed and dropped |

## Reconciliation

- **The code** wrote null on every row: one dropped argument.
- **The vault** (open-items CL-1070, A15's 2026-12-04 finding; F199's rulings R-L02-1/R-L02-2,
  CL-977) intends the ledger to be the record of each look and a relook to read the first look's
  record, never recompute.
- **The research** says the p is a timing report only (Masters) and that a stored derivable is a
  consistency risk (Codd).

Where they disagree, and why: the code and the vault disagree because of an **unbuilt intent**
(the parameter was built, its one caller never wired). The research's dissent (Codd) assumes the
source is stored beside the derived value; on this ledger it is not, so the assumption does not
hold, and the p is recorded once, from the same object, in the same act.

## Measured on this tree

Derived from data, the live stores read 2026-12-11 from the live tree:
- `data/trials/pit_replays.jsonl`: 297 rows, replay_on 2026-11-18 .. 2026-12-10, `timing` null on
  297 of 297; 0 relook rows.
- `data/loop_state/bg_failures.jsonl` `paper_replay` blocks with `state == "replayed"`: 297, every
  ledger key found on one (297 of 297). 263 (2026-11-19 .. 2026-12-08) have NO `timing` key (the
  release lag above); 34 (2026-12-09: 9, 2026-12-10: 25) carry a `timing` dict with `p_value`.
  So the 34 p's exist on the judged rows and were dropped from the ledger; the 263 were never
  computed.

Plants on HEAD 396a94dc (`tests/test_cl1070_replay_ledger_timing.py`, the code at HEAD): 6 failed
(every plant, for its stated reason: `assert None is not None`, `None == {'error': ...}`,
`KeyError: 'timing'` on the relook block, `isinstance(None, dict)`), 2 passed (both twins). On the
fix: 8 passed. With the nine existing replay test files (`test_cl977_replay_look_first`,
`test_cl721_replay_wiring`, `test_cl827_judged_replay`, `test_cl972_first_print_leg`,
`test_f199_derived_basis`, `test_f199_pit_companion`, `test_f199_r1_admissibility`,
`test_f199_replay_proof`, `test_f199_survivorship_label`): 102 collected, 102 passed.

## Contract

- **Goes quiet:** a new `pit_replays.jsonl` row with `"timing": null` from `replay_judged`, from the
  first standing-loop run on a release that carries this build.
- **Must not move:** the one-look rule (look_number, relook refusal, the index counting a look
  once, CL-988), the block's figures and verdict fields, `record_replay`'s contract for its other
  callers (no timing given, null written), the judged row's `paper_replay` block.
- **By:** the first creation-loop judgement after the next release adoption (an adoption is
  Hussain's act; this build does not request one).

## Simulation

**Simulation leg (planted run):** tests/test_cl1070_replay_ledger_timing.py

Not owed as a Monte Carlo: no figure, threshold or policy in a decision path moves. The check is
the deterministic replay above (plants RED on HEAD, green on the fix; twins green on both).
Scenarios the research covered: the p reported as a timing report and never a gate (unchanged:
the block stays `decides: False`); an errored permutation (recorded as its error, plant 2); a
relook (carries the recorded p, plant 3, or UNRECORDED for a pre-fix row, plant 4).

## Break-test before adopting

Reused holdout: none (no holdout is read differently; a relook still reads nothing). Hindsight
labels: none. Small N per cell: not a statistical claim; the plants are deterministic. Uncounted
trials: none; no look is added or re-run. Cost differences: none. A settled ruling it re-opens:
none (R-L02-1, R-L02-2 and CL-977's one-look rule are kept, and pinned by the twins and the nine
existing files). An existing module it duplicates: none; `record_replay`'s own `timing` parameter
is used, not a new writer. Backfill of the 297 null rows: DROPPED, it cannot be made honest
(append-only, and a same-key supplement row would count as a look).

**Agreement:** all three legs agree that the ledger row should carry the look's timing report,
written once from the block's own dict (code: an unwired parameter; vault: the ledger is the look's
record; research: Masters' p as a report, never a proof). They DISAGREE only on whether a derived p
belongs beside its source (Codd): it does here, because the source is not on the ledger. The 263
looks whose p was never computed stay unrecorded and are said to be.

### Break test F199-PIT-REPLAY-PROOFS#1
- attack the check's own claim :: `research/data/R-CL1070/breaktest.out` (item 1: the written row equals the block's report after a JSON round trip, p in [0, 1]; a row the plant only compared before serialising could have hidden a non-JSON value)
- include files I did not write :: `research/data/R-CL1070/breaktest.out` (2a: a copy of the live data/trials/pit_replays.jsonl, 297 rows written by the creation loop, each as a relook's first look: 297 read UNRECORDED; 2b: a copy of the live cache's 000270_KO_daily.csv, 7,619 bars, replayed: the row carries its p)
- vary the world size :: `research/data/R-CL1070/breaktest.out` (item 3: series of 300, 900 and 2,500 bars, each replayed with the row's timing equal to the block's)
- try the obvious fix and show it is wrong :: `tests/test_cl1070_replay_ledger_timing.py` (the obvious fix, passing timing= alone, leaves test_plant_a_relook_carries_the_first_looks_recorded_timing and test_plant_a_relook_of_a_row_written_without_timing_says_so RED: a relook block still carries no timing)
- run it where I did not write the tests :: `py -3.14 tools/suite_time.py focused --paths adaptive_apex/research/pit_replay.py tests/test_cl1070_replay_ledger_timing.py --run` (16 files with the loop and store-write censuses: 178 collected, 178 passed; addendum 1723)
- reproduce on the unchanged code first :: `tests/test_cl1070_replay_ledger_timing.py` run on HEAD 396a94dc before the edit: 6 plants failed, 2 twins passed (section "Measured on this tree")
- walk it on the AST, not on a string :: `research/data/R-CL1070/breaktest.py` (item 7: ast walk of replay_judged finds 1 record_replay call, and it passes timing=)
