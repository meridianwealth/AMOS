# R-CREATION-COMPLETENESS — the creation loop judges the §E form before it judges the strategy

Addendum 767 Part 2. Raised by Hussain 2026-10-16, **not ruled**. Verbatim:
*"creation loop should judge performance of each strategy, it should judge
information completeness for execution(i say information completeness because
i think we have a set of rules that the strategy needs to write down like
filling some sort of appication form to ensure we get all the information we
need)"*. Confirmed meaning (767): the creation loop checks the
`Strategy-Intake-Feasibility-Checklist.md` §E form BEFORE it judges or passes a
strategy. Research and gate by prod-7a; returned through amos-assistant as a
provisional.

## §0 Pre-registration (written before the gate was run)

Fixed before `scripts/mc_creation_completeness.py` was executed the first time:

1. **The object.** The §E form: E9 entry, E10 exit, E11 holding, E12
   lookback, E13 sizing, E14 benchmark, E15 candidate, E15 sweep — each a
   value plus an R1 basis (one of the three forms) or `SPEC SILENT`.
2. **Invariants, every seed, zero tolerance.** I1 a complete form is never
   held. I2 a form missing one field is named by that field. I3 an omitted
   field §E15a supplies is filled from the convention and cited; a stated field
   wins. I4 SPEC SILENT is named. I5 an unbased or non-R1 value is named. I6 a
   time/target E10 beside a conditional E11 is named, its twin is not. I7 a
   candidate outside its sweep is named, its twin is not.
3. **The discrimination plant (I8).** The as-built presence check (spawn's
   R-CL-24 blank test) run through the same plants must FAIL. If it passes, the
   gate cannot tell a presence check from a completeness check and is void.
4. **Seeds.** 20 seeds from 20261016, 200 forms each. A failure on ANY seed is
   RED; the seed count is not raised after a RED.
5. **The live replay is recorded and gates nothing.** Its pass-set share is
   reported whichever way it reads; no threshold is fitted to it.
6. **What would refute the design.** (a) any I1 false hold on a clean form;
   (b) I8 GREEN; (c) the live replay finding a family whose form the module
   cannot build at all (it would mean the design does not fit the loop's
   families).
7. **Not changed by this work:** spawn's R-CL-24 check, the judge's gates 1-5,
   the tester intake, `config/data_gate_checks.yaml`, any threshold.

## §1 R4 routing — the direction's premise, read against the code

Each step read in order; the finding is stated with its file and quote.

1. **Cached data.** `data/loop_state/bg_passes.jsonl` (23 rows),
   `data/loop_state/bg_failures.jsonl` (5,462 judged rows),
   `data/trials/kc4_pool.jsonl` (39,662 S-BG spawn rows). Measured in §2.
2. **The failing thing's own docstring.** `adaptive_apex/testing/intake.py`
   `verify()` compares the ledger status, `family`, `instrument` and a spec
   hash — **no §E field**. The premise that an incomplete form halts or parks
   at intake is not what the tester does. *(Clause (a): 767's summary and the
   code disagree; the code is right about itself.)*
3. **Provenance and scope.** `adaptive_apex/research/spawn.py` already owns
   the check the direction asks for, before the judge: *"blank E-fields
   {missing}: R-CL-24 — the runner refuses to advance on a blank"*, and the
   creation loop calls `spawn(... e_fields={**E_COMMON, **E_FIELDS[family]})`
   in `scripts/loop_background.py` BEFORE the pilot and judge.
   `REQUIRED_E_FIELDS` stops at E14 (*"E14 benchmark and E15 sweep ride with
   the convention"*).
4. **Who consumes it.** Nobody. `SpawnedStrategy.e_fields` is used in memory
   and dropped; the trial row's `basis` reads *"spawned from shape ... origin
   ... tier"*. `intake.py`'s docstring says its hash covers *"origin and
   E-fields"*; it hashes that basis, which carries none. *(Clause (a) again —
   two owners of what the frozen identity contains.)* The scorecard writer's
   SPEC SILENT bar (`adaptive_apex/reporting/scorecard_writer.py`) is fed
   `has_silent_e_field=False` by `scripts/regenerate_scorecard.py`.
5. **The store of what happened.** §2.
6. **The ledger.** 767 Part 2 is the direction; no earlier disposition of
   creation-time completeness exists beyond R-CL-24 (the spawn station rule).
7. **External research.** §3.

**So the direction stands, but the gap is not the one it names.** The creation
loop does check the form before judging, and the check reads a constant. What
is missing is a form that is complete under §E (E15 and the R1 bases), TRUE
(consistent with itself and with the convention it cites), and KEPT. Logged
through the door as **CL-298** (cluster F88-CREATION-E-FORM, K09).

## §2 Measurement on the real records (2026-10-16, read-only)

| reading | passes (23) | judged rows (5,462) |
|---|---|---|
| held by the as-built check (blank or SPEC SILENT, E9–E14) | **0** | **0** |
| rows carrying the form at all | 0 | 0 (and 0 of 39,662 spawn rows) |
| E15 candidate and sweep on the form | 0 | 0 |
| any field with its R1 basis on the form | 0 | 0 |
| E11/E10 contradiction (seasonality, martingale_dca, volume_spike, vrp_timing) | 0 | **422** |
| family with no §E15a convention (form values author-only) | 6 | 2,972 |
| pass on an instrument with no registered cost schedule (§C) | 6 | — (F10 records it since 2026-10-12) |

Per field, at creation time, as the loop builds it (the gate's live replay,
`artifacts/mc_creation_completeness.json`): E9 to E14 are PRESENT as values on
all 22 hunted families and carry NO basis; E15 is FILLABLE FROM CONVENTION on
the six §E15a families (the run's own `run_specifications.GRIDS` candidate and
sweep match §E15a's) and AUTHOR-ONLY on the other sixteen, where `GRIDS` holds
it with its basis in a code comment.

**The share of today's pass set a full §E check would hold: 23 of 23** — and
every one of those holds is NO_BASIS, a recording gap rather than a missing
fact: the bases exist, in comments beside `GRIDS`. Six of the 23 also lack E15
on the form. None is held for a missing rule.

**One defect found by reading the form against its convention**, logged
through the door as **CL-299** (cluster F89-SEASONALITY-WINDOW, K05):
seasonality's E9 says *"first 3 trading days of month (E15a)"*, and
`r_seasonality` holds days 1–3 at the close, so the candidate earns the returns
of trading days 2–4; §E15a's window is the last trading day plus the first
three. The form was accurate about the code and wrong about the convention it
cited — a finding a check that reads only presence cannot make.

## §3 Sources, both ways

**For checking the form before the verdict (A).**
- Nosek, Ebersole, DeHaven & Mellor, *The preregistration revolution*, PNAS
  115(11), 2018: a prediction fixed before the data separates confirmatory
  from exploratory evidence. *Grade A; read in summary, not page-cited.*
- Chambers, *Registered Reports*, Cortex 49(3), 2013: the protocol is
  reviewed BEFORE results exist, so the decision cannot depend on them — the
  structural analogue of judging the form before the performance. *Grade A;
  summary.*
- Bailey, Borwein, López de Prado & Zhu, *Pseudo-mathematics and financial
  charlatanism*, Notices of the AMS 61(5), 2014; Harvey, Liu & Zhu, *... and
  the cross-section of expected returns*, RFS 29(1), 2016: an unrecorded
  trial makes deflation impossible. This is §E15's sweep, and it is why E15
  must be ON the record, not in code. *Grade A.*
- The estate's own: S024 and S162 (checklist §E) — the pre-registered
  candidate read about half the grid's best. *Grade D.*

**Against gating early on an exploratory search (B).**
- Szollosi, Kellen, Navarro, Shiffrin, van Rooij, Van Zandt & Donkin, *Is
  preregistration worthwhile?*, Trends in Cognitive Sciences 24(2), 2020:
  preregistration does not make a weak theory good, and enforcing it as
  bureaucracy costs effort without improving inference. *Grade A; summary.*
- Tukey, *We need both exploratory and confirmatory*, The American
  Statistician 34(1), 1980: a gate built for confirmation, applied to search,
  removes the search. *Grade A; summary.*
- The estate's own (§2): gating today holds 23 of 23 passes for a recording
  gap. A gate that holds everything for bookkeeping is the cost B names,
  measured.

| Grade | Source | Leg | Direction |
|---|---|---|---|
| A | Nosek et al. 2018; Chambers 2013 | literature | for: fix the protocol before the result |
| A | Bailey et al. 2014; Harvey, Liu & Zhu 2016 | literature | for: an unrecorded trial cannot be deflated |
| A | Szollosi et al. 2020; Tukey 1980 | literature | against: a confirmation gate on a search removes the search |
| D | §2, measured on the live stores | own measurement | 23 of 23 passes held by a full gate today, all for an unrecorded basis |
| D | `scripts/mc_creation_completeness.py`, 20 seeds × 200 simulated forms | simulation | the assessor names every planted gap; the presence check misses five kinds |

**Agreement:** the three legs agree that the form must be RECORDED, complete
and true, before the verdict; the literature disagrees with itself on whether a
missing record should STOP the work, and our own measurement settles that for
now: a gate on the record as it stands would hold every pass for bookkeeping.

**Where the two meet.** Both sides agree the RECORD must exist before the
verdict; they disagree on whether a missing record should STOP the work. The
creation loop's cells are pre-specified by construction (a fixed table and a
fixed grid, registered before the look by `edge_screen.open_screen`), so the
loop is closer to a registered report than to open exploration. That argues
for recording the form fully, and for gating only on what a record CANNOT
repair: a contradiction, a miscited convention, a candidate outside its sweep,
a SPEC SILENT entry or exit.

## §4 Design

**Module:** `adaptive_apex/research/creation_completeness.py`. `build_form`
applies §E15a RULE 1 (the spec wins) and RULE 2 (a convention-supplied field
is cited, its source `convention`). `assess` names every finding by field and
kind: BLANK, AUTHOR_ONLY, SPEC_SILENT, NO_BASIS, BASIS_NOT_R1, CONTRADICTION,
CANDIDATE_NOT_IN_SWEEP. `classify` gives the four readings §2 used.
`park_row` is a held cell's record on `remedy_routes.FIELD`, with its
knock-again trigger (a restated form is a new spawn under a new id, R-CL-22).
**It does not copy §E15a's text**: a convention enters as the caller's
`Convention`, built from the run's own candidate and sweep, so the checklist
stays the one owner of the words.

**Which fields a judged row should carry at creation:** all eight, each
`{value, source, basis_form, basis}`, written on the judged row and hashed
into the trial row's basis at spawn — which is what `intake.py`'s docstring
already says the hash covers.

**Gate or record:** RECORD (`GATES = False`, pinned by a test). Gating is
Hussain's (767 Part 2) and, if ruled, takes CL-39 sub-ruling 1's shape: shadow
until planted-fault evidence (this gate), zero false alarms on clean forms
(I1), every refused live pass adjudicated (§2's 23 are all NO_BASIS, and each
adjudicates to "record the basis", not "refuse"), and the line registered.
**Visibility:** a held cell's `park_row` names its missing fields and kinds;
folding those per family into one open item is the `tools/data_gaps.py`
shape and belongs to the wiring build, since the parking store is the loop's.

## §5 Break-test results

`scripts/mc_creation_completeness.py`, 20 seeds × 200 forms, first run,
**GREEN**: I1–I7 zero failures on every seed; I8 — the as-built presence check
— RED on every seed, failing I4, I5 (both), I6 and I7. The live replay builds a
form for all 22 hunted families (refutation (c) did not occur).

**Known gaps of the gate itself.** (i) I6 reads E10's words by pattern; a time
barrier phrased outside the pattern would pass. It matches all four real
cases. (ii) The plants generate forms of one shape; a real §E written by a
person may fail in ways the generator does not produce. (iii) The gate cannot
tell a TRUE basis from a plausible one — R1 asks for the basis to be stated,
and only a reader can check that it is right.

## §6 Recommendation — PROVISIONAL (R-CC-1)

**R-CC-1.** The creation loop RECORDS the full §E form (E9–E15, each with its
R1 basis and source) on every judged row and in the spawn trial's hashed
basis, assessed by `creation_completeness` in shadow, before the judge runs.
It does NOT gate now. Gating opens only on the kinds a record cannot repair —
CONTRADICTION, CANDIDATE_NOT_IN_SWEEP, SPEC_SILENT on E9/E10/E15, and a
convention cited but not run — after one sweep of shadow records shows no
false alarm on a clean form, with every live hold adjudicated, by CL-39
sub-ruling 1.

*Break-test:* GREEN above; artifact `artifacts/mc_creation_completeness.json`.
*Known gap:* the bases have to be WRITTEN — moving the families' bases from
`GRIDS` comments onto the form is CL-298's fold; until it is done, a gate on
NO_BASIS would hold every pass.
*Separate issue:* the seasonality window, CL-299.

## §7 What this does NOT do

It changes no gate, no threshold, no check, and nothing on the loop's decision
path: spawn's R-CL-24 test, gates 1–5 and the tester intake are as they were.
The module has no caller in a standing loop yet (K03 until wired; the wiring
is R-CC-1's build, CL-298).
