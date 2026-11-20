# R-CL942 — the fault door's own two lines cannot land on a cluster their own row holds

Session A9, worktree wt-A9, F27-FAULT-INTAKE, row CL-942 (logged by amos-assistant 2026-11-20; handed with F27,
asked first because it blocks door lines estate-wide). Base measured: repo 937cda50 (synced to a48124c7 at claim).

## Route (R4)

**The claim, with its file and quote.** The register row CL-942 (vault `05-build/open-items.md`): *"REFUSED:
F03-DATA-GATE-GATES-NOTHING is ruling-blocked by CL-941 — a blocked cluster holds no claim; research it to station
3"*, the words `tools/fold_claim.py` prints at its ruling-block refusal (line 395 at base: *"a blocked cluster
holds no claim; research it to station 3"*).

Steps, in order: (1) our own cached data — the live claims ledger (`data/governance/fold_claims/claims.jsonl`) holds
91 granted claims whose units are only the door's two constants (measured below), so a door-only claim is a routine
act; (2) the failing thing's own docstring — `tools/fold_claim.py`: *"a cluster with an open row in the rulings
queue holds no claim"*, and `tools/log_fault.py`: the door *"writes three places in one act ... It does NOT commit,
fold, or write a disposition: a logged fault is OPEN, and folding it is a session's act"*; (3) provenance and its
scope — the ruling-block rule is `research/R-WAVE-CLAIMS.md`'s: RESEARCH claims nothing, a BUILD is claimed for a
READY cluster. Its scope is a BUILD; the door's lines are not a build. `adaptive_apex/governance/clear_rule.py`
(CL-692) already draws that line for the one-build-per-context rule: *"a record-only claim - a fault-door line, a
fold, an addendum, a note - is never counted and never refused, so a fault can always be logged"*; (4) who consumes
it — `tools/safe_commit.py` refuses an edit outside a held claim, so without a claim the lines cannot be committed;
(5) the store — the claims ledger shows ONE overridden claim, A2's F03 claim of 2026-11-20, which held the door
lines AND build units under Hussain's typed `--no-ruling-check`; (6) the ledger — no ruling says a fault's own
record lines wait on its ruling. **Step 3 answered**, with clause (a): two owners contradict. The clear rule says a
door line is a record act never refused; the claim route refuses it. That contradiction is the finding.

## Differential

1. **The door should commit its own lines.** Separating evidence: `tools/log_fault.py` deliberately does not commit
   (*"Stage the three files by explicit path after `git diff` on each"*), the commit route is per-session with its
   own claim (§28.F(ii)), and the door runs from any tree. Committing would make the door a second commit route.
   Rejected: a larger change than the gap, and it duplicates `safe_commit`.
2. **`fold_clusters.ruling_blocked` should ignore a row whose door lines are unlanded.** Separating evidence: the
   row DOES block building — CL-941's cluster F03 still must not be built past its ruling. Ignoring the row would
   open the build, not just the record. Rejected: it widens the hole the check exists to close.
3. **The claim route lacks a record-claim class for the door's lines** (chosen). Separating evidence: the clear rule
   already has a record set, so the estate's own design names record acts as a class; the claim route has none.
   A claim of ONLY `benchmark.py` FAULT_CLASS and `fold_clusters.py` CLUSTERS builds nothing.

Gap 3 is the gap. `fix_loop.py diagnose` is not run: CL-942 is not in the fix queue (logged by the assistant into a
handed cluster); this note carries the differential.

## Gap (R3)

**Missing:** a record-claim class in the claim route: a claim whose units are ONLY the door's own two constants is
granted past an open (or deferred) ruling, and the claim row records `ruling_check: record`.
**Today in its absence:** a row logged needing a ruling blocks its own cluster, the claim for its two door lines is
refused, the lines sit uncommitted in a worktree, the vault row has no FAULT_CLASS, and only Hussain's typed
`--no-ruling-check` lands them (A2, CL-941; A15, CL-940; CL-949 open now with neither line at the live head).

**What the mechanism does that the check does not require:** it is narrow by construction — the whole file, any
function, any other constant of the same two files, or `--from-forecast` makes the claim a build claim, read whole,
so the exemption admits the record and never the build; an extension of a record claim with a build unit is read
again and refused; the row says `ruling_check: record`, so the record shows which claims went past a ruling and why;
both spellings of a constant are one binding (`fold_claims.name_key`, CL-640), so a session cannot dodge or trip it
by spelling; and the door's paths are pinned by a test against `tools/log_fault.py`'s own, so if the door moves the
record set fails loudly instead of silently admitting nothing.

## Classification

Not parked. No money, venue order, universe or compliance change; no §51/§46.3 amendment; no append-only rewrite;
no external send; no new number in a decision path. It is a governance-tool admission rule. Its scope (which units
count as the door's) is engineering, and a session's claim of the door lines is a record act the clear rule
already treats as never refused (CL-692, RULED 2026-11-13). The register's needs-ruling cell reads `no`.

## Pre-mortem

Assume it failed in a month. Why?
- **A record claim is used to land something other than a door line in CLUSTERS** — e.g. edit another cluster's
  rows while the cluster is held. LIMIT, stated: the claim is not narrowed to the blocking row's own lines; the
  commit route compares names, not lines. Mitigation: the row is marked `record`, the edit is in a record constant
  whose every line the close and the board read, and `fault_intake` proves the door's own insertions byte-wise.
- **The door grows a fourth write** (e.g. `id_registry.py`). The pin test fails (`DOOR_UNITS` against
  `log_fault.BENCHMARK`/`CLUSTERS`) only for the two named paths; a new path would need adding. Named as a limit.
- **A session claims the door lines and a build in two calls.** Tested: the second call is read whole and refused.
- **A deferred cluster's record claim is read as standing his deferral down.** It is not: the cluster stays
  DEFERRED for the dispatcher (`deferred_clusters` is not touched); only the record lands.

## Research, graded

| Grade | Source | What it says | Bearing |
|---|---|---|---|
| A | Saltzer & Schroeder 1975, *The protection of information in computer systems*, Proc. IEEE 63(9) | least privilege; fail-safe defaults; complete mediation | the exemption grants the least unit set that records the fault, and defaults to refusing anything else |
| A | Leape 2002, *Reporting of adverse events*, NEJM 347(20) | reporting systems succeed when reporting is simple and never blocked by the process it reports on | a fault's record must not wait on the ruling the fault itself asks for |
| A | Mohan et al. 1992, *ARIES: a transaction recovery method ... using write-ahead logging*, ACM TODS 17(1) | the log record is written before, and independent of, the action it records | the door's lines are the log; the build is the action the ruling gates |
| A | Graber, Franklin & Gordon 2005, *Diagnostic error in internal medicine*, Arch Intern Med 165 | premature closure is the commonest cognitive error | the differential's three candidates |
| A | Mitchell, Russo & Pennington 1989, J Behav Decis Making 2 | prospective hindsight surfaces failure reasons | the pre-mortem |
| A | **Argues the other way:** Saltzer & Schroeder's *complete mediation* — every access checked, no bypass | an exemption is a bypass of the check | honoured: the check still runs for every claim; the record claim is a verdict of the check (it reads the units), recorded on the row, not a skip of it |

Decided on A: least privilege plus write-ahead logging says the record is admitted narrowly and alone.

## Reconciliation

- **Code** (what runs): the claim route refuses every claim on a ruling-blocked cluster; the clear rule exempts
  record claims, including the door's FAULT_CLASS line.
- **Vault** (what was ruled): CL-692 (RULED) made record claims never refused "so a fault can always be logged"; no
  ruling holds a fault's own record behind its ruling.
- **Research**: the log precedes and is independent of the action it records.
- **Why they disagree:** an unbuilt intent — CL-692 named the record class for one gate (the clear rule), and the
  ruling gate, older (`R-WAVE-CLAIMS`), was never given it. Not a stale document, not an overturned assumption.

## Measurement on our stores

Measured on this tree 2026-11-20 (repo 937cda50 / live a48124c7), the live claims ledger
(`data/governance/fold_claims/claims.jsonl`, 3922 rows) and the live sitting:

| Reading | Value |
|---|---|
| granted claim rows | 2260 |
| claims holding ONLY the door's two constants | 91 (78 in November, 13 in October) |
| claims holding a door unit beside build units | 177 |
| claims with the ruling check overridden | 1 (A2, F03, 2026-11-20: door lines + `first_bar.py`, `loop_background.py`, a test) |
| clusters ruling-blocked on the live sitting now | 32 |
| register rows >= CL-900 with a door line missing at the live head | 1: CL-949 (needs ruling YES, OPEN) |

## Simulation

**Simulation leg:** scripts/mc_cl942_record_claim.py

`scripts/mc_cl942_record_claim.py`, R24 literal in the script. A deterministic replay (no seed), pre-registered
here before its first run:

- **G1** every door-only claim row in the first 3922 rows of the live claims ledger reads as record (all 91)
- **G2** no other claim row reads as record (0)
- **G3** A2's overridden F03 build claim does not read as record
- **G4** on the LIVE sitting, every ruling-blocked cluster grants a door-only claim through the real tool (temp
  ledger) marked `ruling_check: record`, and refuses a claim adding one build unit
- Plants: `--plant any-door` (any door unit makes a record claim) must break G2, G3 and G4's refusal half;
  `--plant none` (the tool before this build) must break G1 and G4's grant half.

Scenario coverage against the research: least privilege (G2, G4-refuse), the log independent of the action (G1,
G4-grant), complete mediation (every claim still passes the check; G3 shows the override remains the instrument for
a build). Not covered: a record claim used to edit a non-door line inside CLUSTERS (the stated limit).

RESULT (run 2026-11-20, records `artifacts/mc_cl942_record_claim/mc_cl942_2026-11-20*.json`): **GREEN** — G1 91 of
91 door-only claims read record, G2 0 of the rest, G3 the overridden F03 build claim not record, G4 all 32 live
ruling-blocked clusters granted a door-only claim marked `record` and refused the build claim. `--plant any-door`
**RED**: G2 177 wrong, G3 false, G4 refused none of 32. `--plant none` **RED**: G1 0 of 91, G4 granted none of 32.
(The replay reads 2262 claim rows in its 3922-row prefix against 2260 in the measurement table: the ledger grew
between the two reads; the prefix is fixed from here.) The first `--plant any-door` run died on a transient
PermissionError reading the vault register (a peer writing it); rerun, recorded here, not hidden.

## Break-test before adopting (the seven)

- **Reused holdout:** G1-G3 read the same ledger the measurement counted; G4 reads the live sitting, which the
  design never saw. Stated.
- **Hindsight labels:** "door-only" is a structural label (the units), not a judgement after the fact.
- **Small N per cell:** one overridden claim (G3); stated. 91 door-only claims and 32 blocked clusters carry G1/G4.
- **Uncounted trials:** one design built; candidates 1 and 2 rejected on separating evidence, not run.
- **Cost differences:** none; no figure moves.
- **A settled ruling it re-opens:** none. CL-692's record class is extended to the gate it was not given; no
  ruling-held BUILD is admitted, so no open ruling is pre-empted.
- **An existing module it duplicates:** `clear_rule.is_record_unit`. Not reused: its set is wider (whole
  `fold_clusters.py`, `id_registry.py`, research notes, the ledger), right for counting builds and wrong for a
  ruling gate, where a whole-file claim on `fold_clusters.py` would admit code. The narrower `DOOR_UNITS` lives
  beside the gate that needs it.

**Agreement:** the three legs agree that the fault's record is a different act from the build its ruling gates
(write-ahead logging; CL-692's ruled record class; the store, where 91 door-only claims are routine and the one
override carried build units). They DISAGREE on breadth: CL-692's record set is a whole-file set, and the research
(least privilege) and the gate's G2 say a ruling gate must admit the two named constants only — so the narrow set
is built here and the clear rule's wider set is left as it is, each right for its own gate.

## CL-986 — a record claim under an ALONE cluster was itself ALONE (added 2026-11-20, session A9, F27)

**Route (R4).** The claim, with its file and quote: `tools/fold_claim.py` at 42d95742, *"alone = a.alone or
bool(c and c.alone)"* — `alone` is read from the CLUSTER, never from the units; `fold_claims.decide`: *"if alone
or h.alone or overlap(union, h.units)"* and, waiting, *"an ALONE wait reserves everything (CL-701)"*. Step 2
answered (the docstrings): ALONE is the F21 and F19 clusters' BUILD rule (`tools/fold_clusters.py` notes:
*"Running it concurrently with any of them guarantees a conflict"*); CL-942 made a door-only claim a record
claim, and the record claim inherited the build's ALONE flag. Clause (a): CL-692 says the door is always open,
CL-701 makes an F21 door landing a board-wide lock.

**Differential.** (1) The record claim inherits ALONE from its cluster (chosen: the five waits below are all
door-only claims under F21). (2) ALONE itself is too wide and should be per-file. Rejected here: ALONE for a
BUILD is ruled design (CL-701) and two clusters' notes give its reasons; this row is about a claim that builds
nothing. (3) An ACTIVE alone holder should also let record claims past. Not taken: when F21 builds alone, a
door landing into `fold_clusters.py` is the conflict ALONE exists to stop; stated as a LIMIT.

**Gap (R3).** Missing: a record claim is never ALONE. Today: it waits on every holder and, waiting, reserves
against every new claim. What the mechanism does that the check does not require: it still waits on a holder of
its own two constants (overlap), so two door landings never race; a build claim under the same cluster is ALONE
as before.

**Classification.** Not parked; engineering, needs-ruling `no`.

**Pre-mortem.** A record claim granted while F21 builds alone could land a CLUSTERS line under F21's feet: only
if F21's build holds no CLUSTERS unit; then the line is a door line, the one thing ALONE never needed to stop.

**Research.** The A-graded sources above (Saltzer & Schroeder's least privilege; Gray & Reuter 1993 ch. 7-8 lock
compatibility, where a lock's mode follows the operation, not the transaction's label).

**Reconciliation.** Code took ALONE from the cluster; the record (CL-701) ruled ALONE for builds; the research
says the lock mode follows what is locked. Why they disagree: CL-942 added a claim class and did not decide its
ALONE mode.

**Measurement.** Measured on this tree 2026-11-20, the live claims ledger (4108 rows): door-only rows: 111
claims, 107 releases, 41 waits, 5 of them ALONE (A5 on 2026-11-17 and 2026-11-20, A3 three times on 2026-11-20,
all F21). Replayed through `fold_claims.decide` on the state before each: 3 of the 5 are granted at once
(rows 3774, 4087, 4101); 2 still wait on holders whose units overlap (rows 2934, 4082), which is right.

**Simulation leg (planted run):** tests/test_cl986_record_claim_not_alone.py

No figure moves; the planted run is the gate (CL-888): two plants RED on 42d95742, two twins green.

**Break-test.** Reused holdout: the five waits are the defect's own evidence; the twins carry the rest. Small N:
five; stated. A settled ruling re-opened: none, CL-701 is unchanged for builds. An existing module duplicated:
none, `door_record_claim` is reused.

**Agreement:** the store (5 ALONE door waits, 3 needless), the record (CL-692's always-open door) and the
research (a lock's mode follows the operation) agree; they DISAGREE on an active ALONE build, where this build
keeps CL-701's wait, so the door yields to a live F21 build.
