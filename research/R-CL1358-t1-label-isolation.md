# R-CL1358 — one torn label or learning input stopped the whole T1 paper book

Session A10, worktree wt-A10, 2026-12-24. Cluster F309-T1-COMMON-MODE-INPUTS, row CL-1358
(audit R06 depth, W11.06 ablation). Base f43cee9f9. Engineering row, no ruling owed (row cell
`eng | no`).

## 1. Route (R4, the defect claim with its file and its quote)

**Claim:** a torn LABEL input stops every T1 leg. `scripts/t1_paper_run.py` `main`, at f43cee9f9:

    if cut_path.exists():
        cut = json.loads(cut_path.read_text(encoding="utf-8"))

and

    for _r in _jr.rows(PASSES):

both outside any guard, beside `_record_consumed`, whose own docstring says *"Never raises: the
record must not stop a paper step."*

1. Our own cached data: the row's replay (2026-12-10, release 0ba5bb7e, 43 legs): torn cut ->
   JSONDecodeError, 0 of 43 stepped; one non-JSON line in bg_passes -> UnparsableRow, 0 of 43;
   planted raise in `RunningScoreLedger` -> 0 of 43. Reproduced today on f43cee9f9 by the plants of
   §11 (each raises out of `main`).
2. The failing thing's own docstring: `main` has none; the sibling `_record_consumed` and
   `_record_inputs` both say a record "must not stop a paper step". **(a): a contradiction inside
   one runner** — that is the finding.
3. Provenance and scope: the cut is T-R20's "documentation contract" (`basis` on the bucket row);
   bg_passes is read "for creation-score labels" (the row) and feeds only `ledger_update`.
4. Who consumes the value: `bucket_of` -> the `bucket_fields` telemetry row only;
   `creation_of` -> `ledger_update` only; `ledger_update`, `rate_for`, `composition_for` -> the
   period row's `learning` block only. A grep of `adaptive_apex/` and `scripts/` for readers of
   `f25_ledger`, `exchange_rate` and `composition` off the period row finds none outside the runner
   and its gates. No paper decision reads any of them (the row's ablation: 0 of 43 changed).
5. The store that records what happened: `data/tester/loop_run.log` (2,345 lines today) has 0
   `UnparsableRow` / `JSONDecodeError` lines: latent, no live occurrence.
6. The ledger: no disposition of CL-1358 before this build.

The defect claim SURVIVES steps 1-6.

## 2. Check what exists (drill step 3)

`tools/capability_inventory.py --check fail-open` names deploy_gate, shell_law, store_floor,
freeze_board, holdout_discipline: none isolates a station's inputs. `--check "label input"`: no
module. Present and reused: `adaptive_apex/governance/jsonl_rows.py` (the strict reader, unchanged),
`adaptive_apex/health/loop_error.py` `error_fields` (any `*_errors` field on a loop's progress row)
and `alerts/rules.py` `loop_recorded_error` (F211 / CL-1248: one P1 per loop episode of RUN_FLOOR=3
in-error cycles). The tester is a loop in `health/loop_stages.LOOPS` ("tester"), so a field the
tester writes onto its progress row is already paged. Nothing new is built for the page.

## 3. Differential (drill step 4)

- **G1 (taken): the runner has no isolation boundary between decision inputs and label inputs.**
  Evidence for: the two reads and the ledger sit beside guarded records in the same function;
  ablation shows they decide nothing.
- **G2: the stores are written unsafely (the cut torn by its writer).** Evidence against:
  `prospecting/boundary_learning.py` writes through `durable_replace` (F98 / CL-336), bg_passes
  through a locked append; the torn file in the replay was a plant. A safe writer narrows the
  trigger; it does not stop a reader of another loop's store from halting on any corruption (disk,
  hand edit, a future writer). Not the gap.
- **G3: the strict reader is wrong to raise.** Evidence against: `jsonl_rows.rows` raising
  `UnparsableRow` on a non-residue line is CL-544's deliberate design for stores whose rows decide
  something; the protective inputs need it. The gap is which reads may degrade, not the reader.

## 4. Gap (R3, named before the build)

**Missing:** a boundary in `t1_paper_run.main` between inputs that DECIDE (registry, T0 pins,
screening register: fail-closed) and inputs that only LABEL or LEARN (the bucket cut, bg_passes, the
F25 ledger, the exchange-rate field, the composition verdict), with the failure of a label read put
on the record and paged.

**What the system does today without it:** any one of the five raising stops every leg for that
cycle (common-mode: every strategy's book date is lost at once), and the only trace is `t1_rc`
non-zero; the book date is lost until a person repairs a store another loop owns.

**What the mechanism does that the check does not require:** (i) each failed label read leaves
its own field ABSENT with the error on the period row or bucket row (`{"unread": why}`,
`membership_version: "unread"`, `rate: None`), never a default that reads as a measurement;
(ii) the snapshot names every failed read for the cycle; (iii) the tester carries them onto its
progress row as `t1_label_errors`, so the existing loop-error page fires after 3 cycles; (iv) a
per-strategy wire failure no longer stops the strategies after it.

## 5. Classification (drill step 6)

No money, venue order, universe or compliance input; no §51/§46.3 amendment; no append-only
rewrite; no external send. No new number in a decision path: the protective inputs are untouched,
and no decision reads the isolated values (§1 step 4). Engineering, inside the delegation interval.

## 6. Pre-mortem (drill step 7)

Assume it failed in a month:
1. **A protective input was later wrapped in `label_read`** and a torn screening register let
   blocked strategies trade on paper. Guard: the docstring names what it is NOT for, and
   `test_twin_a_torn_protective_input_still_halts_the_book` keeps a protective read fail-closed.
2. **A label stayed unread for weeks and nobody acted** (rc 0 looks healthy). Guard: the loop-error
   page (one P1 per episode), the printed line, and the snapshot field; the label reads "unread" on
   every row written, so it is never mistaken for a value.
3. **The tester read yesterday's snapshot** after T1 crashed before writing. Guard:
   `t1_label_errors` returns {} unless `as_of` is this cycle's day; a T1 crash is still paged by
   `tester_station_failing` on rc.
4. **A downstream reader expected a float rate.** Checked: no reader of the period row's
   `learning.exchange_rate` outside the runner (§1 step 4).

## 7. Research, graded (drill step 8)

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| A | Gray, *Why Do Computers Stop and What Can Be Done About It?*, Tandem TR 85.7, 1985, §"Fault containment through fail-fast software modules" — full text quoted in `research/R-CL123-regime-loop-lifecycle.md` (read then from the PDF; not re-read here) | processes *"check all their inputs, intermediate results, outputs and data structures as a matter of course. If any error is detected, they signal a failure and stop"* | **argues the other way**: fail-fast, stop on a bad input |
| A | Candea & Fox, *Crash-Only Software*, HotOS IX 2003 — full text quoted in the same note (paper's own HTML; not re-read here) | *"All important non-volatile state is managed by dedicated state stores, leaving applications with just program logic"* | the unit of containment is the component that owns the state |
| A | Huang et al., *Gray Failure: The Achilles' Heel of Cloud-Scale Systems*, HotOS 2017 — full text quoted in `research/R-CL1248-loop-recorded-error.md` (primary PDF; not re-read here) | *"the system's failure detectors may not notice problems even when applications are afflicted by them."* | a degraded run that exits 0 must still be observable |

### 7a. The opposing source and what it changed

Gray's fail-fast is the case for the code as it was: a bad input should stop the module. It is
right about the MODULE that owns the input; his containment unit is the module, so its failure does
not spread. Here the failing reads are of stores owned by OTHER loops (prospecting, creation), and
the stopped module is the whole paper book: the fault crosses the containment boundary instead of
being contained by it. What it changed: the PROTECTIVE inputs keep Gray's behaviour (stop), and a
label failure still *"signal[s] a failure"* (the page) — only the stop is removed, and only for
reads no decision stands on. Huang's gray failure is why the signal could not be dropped with the
stop: an rc of 0 over a degraded run is exactly the differential observability that paper names.

**Decision on A:** contain at the owner boundary (Candea & Fox), keep fail-fast for decision inputs
(Gray), and keep the degraded run observable (Huang).

## 8. Reconciliation (drill step 9) — code, vault, research

Code: two guarded records (`_record_consumed`, `_record_inputs`) and three unguarded label reads in
one function. Vault: the row (open-items CL-1358) names the same split and its stated mechanism
("record the read failure, step the legs, mark the labels absent"); the protective controls are
named there as fail-closed by intent. Research: as §7a. They agree; the code's disagreement with
itself is an unbuilt intent (the never-raise rule written for two records and not carried to the
three label reads beside them).

## 9. Own measurement (drill step 10) — measured on the live tree, 2026-12-24, read only

Derived from data: `data/prospecting/bucket_cut_v1.json` parses (version ebkt-2026-10-01, 185
members, 24,061 bytes, mtime 2026-10-03); `data/loop_state/bg_passes.jsonl` reads 57 rows, 0
unreadable (167,569 bytes, mtime 2026-10-29); `data/tester/loop_run.log` 2,345 lines, 0
`UnparsableRow`/`JSONDecodeError`/`LABEL READ` lines. Latent today; the row's replay (n = 1 window,
43 legs, 6 plants) is the measurement of the consequence.

## 10. Contract (drill step 11)

`fix_loop.py take CL-1358` refused: *"not a live row in the queue (state absent); only the checker
opens rows"*, so no checker contract can be written for it. Stated here instead: what goes quiet —
a torn label store no longer sets `t1_rc` non-zero; what must not move — protective inputs still
halt (`t0_frozen.jsonl` torn -> raise), the healthy run's rows are byte-for-byte the same shape
plus `label_errors: {}` in the snapshot; by the next tester cycle after release adoption.

## 11. Plants and twins (drill step 12)

`tests/test_cl1358_t1_label_isolation.py`, 12 tests, end-to-end through `main` on the CL-482
harness. Plants: torn cut; corrupt bg_passes line; `RunningScoreLedger` raising; `ledger_update`
raising; `composition_for` raising; `rate_for` raising. Twins: healthy labels read and nothing
named; an absent cut is not an error; a torn T0 pin file still halts the book; the tester carries
today's errors under an error-named field (`error_fields` -> `t1_label_errors`), ignores another
day's and a clean snapshot, and records an unreadable snapshot rather than raising. On f43cee9f9:
11 failed, 1 passed (the protective twin); the six plants failed by raising out of `main`
(JSONDecodeError, UnparsableRow, RuntimeError planted), the other five on the absent mechanism.
With the build: 12 passed.

## 12. Simulation (drill step 13)

**Simulation leg (planted run):** tests/test_cl1358_t1_label_isolation.py

No gate script: no figure, threshold or policy number moves; the change is which reads may raise
(CL-888's planted-run form). The plants of §11 replay the row's six measured plants plus three wires the row's
plant set did not cover (`ledger_update`, `composition_for`, `rate_for`).

**Scenario coverage vs the research:** Gray's case (a bad decision input stops the module) is
the protective twin; Huang's (a degraded run still observable) is the tester-carry pair.

## 13. Break-test before adopting (drill step 14)

reused holdout: none (no fit). hindsight labels: none. small N per cell: the replay is n = 1
window, stated; the mechanism's correctness does not rest on N. uncounted trials: one build, no
trial. cost differences: none (no cost read touched). a settled ruling it re-opens: none found —
the fail-closed rule for protective inputs is kept, and the never-raise rule for records
(F16 / CL-480, CL-663) is extended, not changed. an existing module it duplicates: none — the page
is `loop_recorded_error`'s, reused through its field grammar, not a new rule.

## 14. Triangulation (drill step 15)

**Agreement:** code (two records already never raise), vault (the row's stated mechanism and its
fail-closed controls) and research (contain at the owner, fail-fast for decisions, stay
observable) agree. Where they could disagree — Gray's stop-on-bad-input — the disagreement is
resolved by scope (decision inputs only), and the plants check both sides.

## 15. Build (drill step 17)

- `scripts/t1_paper_run.py`: `label_read` / `label_absent` / `LABEL_ERRORS_FIELD` /
  `LABEL_UNREAD`; `main` reads the cut, bg_passes and the F25 ledger through `label_read`, wraps
  the three per-strategy learning wires, and writes `label_errors` into
  `blocked_snapshot_t1.json`.
- `scripts/loop_tester.py`: `T1_SNAPSHOT`, `t1_label_errors(on)`; `one_cycle` adds
  `t1_label_errors` to the progress row when non-empty.

## 16. Prove (drill step 18)

Recorded in the addendum: plants 12/12 with the build, 11 RED on f43cee9f9; neighbour tests (every
test file naming `t1_paper_run`, `loop_tester` or `loop_recorded_error`, 56 files) and the closure
set, collected and passed.
