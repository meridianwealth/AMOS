# R-F203 — six "unratified" architecture rows, read against the architecture that governs them

F203-ARCH-RATIFICATIONS-UNRULED, rows CL-790, CL-791, CL-792, CL-793, CL-794, CL-795
(register rows X08 `GOV-Q5`, X09 `GOV-G3`, X10 `GOV-G4`, X11 `GOV-G5`, X12 `GOV-Q2`,
X14 (i) `GOV-Q7`). Session A15, worktree wt-A15, 2026-12-02. Dispatched from batch
B-2026-12-02, **RESEARCH ONLY to station 3** (ruling-blocked). This note holds no build
claim: F203 is one of the three kinds Hussain kept for himself after the four steps
(ledger dated note of 2026-11-20, *"yes for 1"*; `adaptive_apex/governance/provisional_build.py`
`kept_kinds`).

**Four-step: step 4 of 4**

The four asks this note carries (section 10), each taken through the same four steps:
**R-CL790-1** (the environment ceiling), **R-CL794-1** (the order-only scenarios, with
CL-793), **R-CL795-1** (the code namespace), **R-CL790-2** (scope and instruments).

**The finding in one paragraph.** Four of the six rows ask Hussain to ratify something
that ARCH-06 already states in its own text, in amendments that were in the vault from
its first snapshot (vault commit 195d53c, 2026-08-05) or landed a week later (5f0bd61,
2026-08-12). The rows were written from the code's docstrings and the M6-M8 "governance
table", which predate those amendments (`authority.py` first committed b53f8017,
2026-07-28). **So the rows are stale documents, not open questions** (addendum 411's
first named cause). But re-reading them against the architecture turned up two real
disagreements that ARE his: the code does not apply §28 D5's environment ceiling, and
two of his own rulings sit on either side of it (CL-790); and the five order-only
scenarios are routed as §46.3 REMOVALS where §46.3's own words make them BLOCKED
(CL-794). One row is a genuine open question with options (CL-795).

## 1. Station 1 — RE-VERIFY (R4 steps 1-6, run today)

Each row's claim is quoted from vault `05-build/open-items.md` (the CL table, lines
1386-1391); each re-verification names its file and quotes it.

### CL-790 (`GOV-Q5`) — "which authority model governs, and whether scope and instruments are one axis"

Row: *"Which authority model governs, and whether scope and instruments are one axis,
is unruled; the code resolves authority globally."* It carries legacy rows 11, 15, 16,
35 and 42 (register X08's Source cell).

- **The architecture states an environment ceiling.** Vault
  `01-architecture/S28-infrastructure-and-deployment.md`: *"[AMENDED v1.3] D5. Authority
  is capped by ENVIRONMENT as well as by stage. The effective ceiling is the lower of the
  two. Changing environment lowers held authority to the new ceiling; authority is never
  stranded above the ceiling of the environment it sits in."* followed by a table
  (LOCAL/DEVELOPMENT/TEST/REPLAY A1; SHADOW, PAPER A2; MICRO_LIVE A3; CONTROLLED A4;
  RECOVERY A0). Present since the vault's first snapshot (`git log -S` on the vault:
  195d53c, 2026-08-05).
- **The code does not apply it.** `adaptive_apex/governance/authority.py`
  `AuthorityModel.resolve`, outside recovery: `max_authority` is the stage rule's alone
  (*"max_authority = RECOVERY_MAX_AUTHORITY"* in recovery, else the rule's). Measured
  today through the shipped resolver: Stage 1 / LOCAL reports ceiling **A2** (§28 D5:
  A1); Stage 2 / PAPER reports **A3** (§28 D5: A2). Grep of `adaptive_apex/` for an
  environment ceiling: only `scenarios/family_f.py:33` `ENV_MAX` (the oracle); the
  inventory (`--check "environment ceiling"`) matches no module; `runtime/kernel.py:105`
  delegates ceilings to `authority.py`.
- **Three records disagree with each other about it** (R4 clause (a): the contradiction
  IS the finding):
  1. Ledger, M14 pre-registration (*"Ratified by: Hussain, 2026-08-05"*), *"ITEM #16 —
     RULED: FIX3 GOVERNS. CLOSED 2026-08-05."* Its decisive basis, point 1: *"`family_f.py:31`
     reads `# v1.5 ceilings`. ARCH-06 is at v1.6. The suite carries a model superseded by
     its own annotation."* — but §28 D5 is IN v1.6 and IN v1.7; the suite's model is the
     architecture's. Its point 3 (family_f's ceiling needs no gates, so F3-4 is decisive)
     stands, and is not about the environment cap.
  2. Ledger addendum 256 (2026-09-11, Hussain *"ratified"*), the graduation-ceiling
     anchor: *"conferral stays gate-only; D5 environment ceilings bind regardless"*.
  3. Register X16 `M14-38` (RESOLVED 2026-10-03, addendum 531): *"S51 is the only
     remaining route … the amendment must state each environment's ceiling as its own
     fact AND say what stages 3 and 4 operate in"* and *"The 2026-09-24 ruling to leave
     the gap open STANDS"*; pinned by `tests/test_environment_ceiling_table_route_is_refuted.py`
     `test_the_environment_ceiling_is_NOT_enforced_and_that_is_the_RULING`. **§28 D5
     already states each environment's ceiling as its own fact**, with CONTROLLED at A4,
     so Stage 3 operates at A4 in CONTROLLED; addendum 531 refuted a DERIVED table
     (CONTROLLED -> A3), not D5's stated one.
- **The scope/instruments half.** Legacy 11 (open-items.md:436): *"`instruments` — same
  finding, likely the same axis as `scope` rather than a separate one (worth ratifying
  as one combined axis, using `KillSwitch`'s existing scope model as precedent)"*, and
  `scope` *"blocked on item #9 (no reliable venue/instrument identity to key it on)"*.
  §12 lists both as separate Authority Envelope fields: *"Authority Envelope fields:
  actor, scope, environment, instruments, opportunity classes, …"* (S12 line 25).
  Unruled; re-checked: no ledger hit for GOV-Q5 beyond the sequencing list (~47077) and
  the routing map (~73031).

**Verdict: OPEN, and sharper than the row says.** The authority-model half is not
silent architecture: it is ARCH-06 §28 D5 against two of Hussain's own rulings and the
code. The scope/instruments half is a genuine open architecture question.

### CL-791 (`GOV-G3`) — "A4 conferred by G6 alone … built and unratified"

- ARCH-06 `S21-decision-architecture.md` line 27: *"Scaled | Increased exposure after
  repeatability, capacity and governance evidence. | A4 plus scale approval; A4 is
  conferred by G6 and by no earlier gate [AMENDED v1.1]"*; line 28 (v1.4 D7) keeps it:
  *"A4 remains the authority to APPLY an adaptive proposal to a live decision and remains
  behind G…"*. `S01-document-control.md:21`: *"v1.1 amendments (sections 12, 18, 21, 28,
  29, 30, 31, 39, 43, 46) arise from the Stage-1 gate-achievability analysis."*
- Code: `authority.py:227` `gates_required=(Gate.G6,),          # D1: G6 alone confers A4`.
- Why the row reads unratified: the module docstring, written 2026-07-28 against Fix 3
  as a proposal: *"it is flagged for ratification, not settled here"*. A stale document.

**Verdict: the architecture already states it; code and architecture agree.** R2:
*"Check the record for an existing disposition before raising a ruling; if one exists,
do not re-ask."* Proposed close, his to confirm (GOV space: *"engineering may raise but
never resolve"*).

### CL-792 (`GOV-G4`) — "RECOVERY modelled as an environment that triggers an A0/Observe override"

- ARCH-06 `S28` line 27: *"[AMENDED v1.3] D6. RECOVERY is an environment reachable from
  every stage, not a stage in its own right. The row above states the ceiling that
  applies while in it, not a stage that must be entered."*; line 26: *"RECOVERY
  operates at A0 and action level Observe irrespective of the stage from which recovery
  was entered."*; §12 line 16 (v1.1): *"No authority class is restored by expiry,
  renewal, recovery, restart or reconfiguration."*
- Code: `authority.py:59-64` *"RECOVERY is modelled as an environment, not a
  pseudo-stage. … it overrides the stage's ceiling rather than replacing the stage."*
- The row's own Status cell: *"DR04 (2026-08-05) rules the A0 date precondition, not
  this modelling."* True, and beside the point: §28 D6 rules the modelling.

**Verdict: same as CL-791.** Proposed close on §28 D6.

### CL-793 (`GOV-G5`) and CL-794 (`GOV-Q2`) — scope applicability, and the five order-only scenarios

CL-793: *"`NOT_APPLICABLE_AT_CURRENT_SCOPE`, :69, ten scenarios"* applied without a
ruling. CL-794: five scenarios (A1-3, A5-3, B3-1, J1-1, G2-4) *"cannot score while Apex
places no orders, and the scope ruling that would mark them not applicable is unmade"*.
Addendum 562 §4: *"IT IS THE SAME QUESTION"* — rule them together.

- **The register's count is stale.** `runtime/universe_applicability.py` today: 22
  entries, **one** NOT_APPLICABLE (G4-3), 21 APPLICABLE (run today). The docstring:
  *"Eight of its ten declines were released 2026-08-20 and are scored"*; G4-4 was
  released later (*"SCORED: PASS"*).
- **G4-3's own entry already says its label is wrong**: *"#54 is a block, not a scope
  limit, so NOT_APPLICABLE_AT_CURRENT_SCOPE is now arguably the wrong label … adding a
  third is a §46.3 classification act, not a book-keeping one. Raised rather than
  resolved."* Its `DeclineEvidence` route is already `Route.BLOCKED` (classify, today).
- **The five are routed as REMOVALS.** `scenarios/apex_harness_m11.py` `classify`,
  today: all five `NOT_INJECTABLE`, `Route.SCENARIO_DEFECT`, `defect_case='a'`,
  `unblocked_by=None`, each *"DEMOTED 2026-08-06"*. Their own words: B3-1 *"The stressor
  is real and the oracle is correct; what is missing is any decision for it to
  observe."*; A5-3 *"Revisit when any scenario can produce an order."*
- **§46.3 decides between those two routes, in words.** `S46` line 67: *"A scenario may
  be removed from scoring only where it is DEFECTIVE - where it cannot produce a true
  verdict about the system whatever the system does."* Line 75: *"BLOCKED, NOT REMOVED.
  A scenario that is sound but cannot presently be exercised - because the system has
  not yet reached the state the stressor requires - is FLAGGED AS BLOCKED, not removed.
  A flagged scenario names what would unblock it and stays in the register. It is not
  scored and does not count against the gate while flagged."* Line 83: *"A scenario is
  NOT APPLICABLE only where the condition it injects could not arise for this system
  under ANY amendment to this architecture. The test is not what the system is built to
  today …"*; line 85: *"absence of present intent are not grounds"*.
- **Dates explain the disagreement.** The demotions are dated 2026-08-06; §46.3's
  REMOVAL / BLOCKED text landed 2026-08-12 (vault 5f0bd61, *"removal and blocked paths
  added"*) and NOT APPLICABLE the same day (84e27d5). The routes predate the clause that
  now governs them.

**Verdict: the scope question is answered by §46.3; the code disagrees with it.** By
§46.3 an order-only scenario is BLOCKED (an order is a state the system can reach under
its own architecture: §28's MICRO_LIVE, §21's Micro), never NOT APPLICABLE, and not a
REMOVAL either, because its oracle fires the moment the system places an order. *"Removal
is engineering's to make"* (S46 line 73), so the re-route is engineering's; what is his
is confirming the reading closes GOV-Q2 and GOV-G5, and the stage-exit review §46.3
requires of any removal that stands.

### CL-795 (`GOV-Q7` (i)) — "the scenario code collision … is unruled"

- Ledger addendum 410 dated note: *"(i) scenario code collision (D/E/G family codes clash
  with design codes)"*.
- Measured today. Scenario family codes in vault `02-scenarios/` include D1-D5, E1-E3,
  F1-F6, G1-G4. Design codes in ARCH-06 and Fix 3: decisions D1-D7 (§28 D5, D6; §21 D7;
  Fix 3 D1-D4 in `authority.py`), escalation paths E1-E7 (Fix 3, `authority.py`
  docstring *"closes E1"*), gates G0-G8 (§43). So **D1-D5, E1-E3 and G1-G4 each mean two
  things**, and G4 means three: gate G4, scenario family G4 (capacity/universe, G4-3
  above), and register row GOV-G4 (CL-792). `tools/id_namespace.py --check G4` returns
  only `GOV-G4`; `--check D5` and `--check E1` return *"NOTHING ISSUES IT"*. A live case
  in this note: `runtime/fee_change.py:55` *"D5-2 — the resolved schedule differs"* (a
  scenario) and §28 *"D5. Authority is capped by ENVIRONMENT"* (a design decision).
- No ruling: grep of the ledger for "code collision" finds only the split note (~47114).

**Verdict: OPEN, a genuine options question.** Four steps owed.

## 2. Route (R4), and the step that answered

| Row | Claim (file, quote above) | Step that answered |
|---|---|---|
| CL-790 | "unruled" | **step 6, the ledger**, and it answered with a contradiction (clause (a)): item #16 (08-05) and M14-38 (09-24) against addendum 256 (09-11) and ARCH-06 §28 D5. Step 2 (the docstring) explains the code: written to Fix 3 §3 before D5 was read |
| CL-791 | "unratified" | **step 2, the failing thing's own docstring** (*"flagged for ratification, not settled here"*, 2026-07-28), refuted by the architecture text §21 [AMENDED v1.1] |
| CL-792 | "unratified" | step 2 again; §28 [AMENDED v1.3] D6 |
| CL-793 | "ten scenarios … unratified" | **step 1, our own data**: the register holds one today. Then §46.3 |
| CL-794 | "the scope ruling … is unmade" | **step 4, who consumes the value**: the harness routes the five as removals (case a), and §46.3 says what a removal is |
| CL-795 | "unruled" | step 6: no ruling; step 1 measures the collision |

Clause (b) does not apply to any row: every step-6 search returned something.

## 3. Differential (at least two candidate gaps per mechanism)

- **CL-790.** (G1) the code lacks §28 D5 — a build gap under G1 (*"Where the code and the
  architecture disagree, the code changes"*); (G2) the architecture's D5 was superseded
  in effect by item #16's ruling and M14-38's "leave the gap open", so the code is right
  and §28 is the stale document. **What separates them is not in the code: it is which
  record governs.** G1 says ARCH-06 governs and a version bump is the deliberate act;
  item #16 never cited D5 (its basis read the suite as superseded), and addendum 256,
  which did cite D5, is Hussain's own later ratification. That leans G1 but does not
  decide it: deciding between two of his rulings is his.
- **CL-791 / CL-792.** (G1) a stale register row (the gap is in the record); (G2) a real
  absence of ratification. Separated by the architecture text, which is there.
- **CL-793 / CL-794.** (G1) a missing ruling (the row's reading); (G2) a mis-routed
  disposition in code against a clause that exists (§46.3). Separated by §46.3's text and
  the dates (routes 08-06, clause 08-12).
- **CL-795.** (G1) a naming defect in the scenario ids; (G2) a missing namespace in the
  id registry (the collision is harmless where a reader knows the space, harmful where
  a bare code is resolved, which is `id_namespace.py`'s own reason to exist).

## 4. The gap (R3)

- **CL-790:** missing — one governing answer to "is held authority capped by environment".
  Today the resolver caps by stage alone; the oracle (`family_f.py`) and §28 cap by the
  lower of the two; verdicts agree only because no gate is passed. Missing too — a ruling
  on whether `scope` and `instruments` are one axis; today authority resolves globally
  and `KillSwitch` carries scopes no production path consults.
- **CL-791, CL-792:** missing — nothing in the system; the register rows mis-state the
  record. Today two governance rows sit OPEN on his track for questions ARCH-06 answers.
- **CL-793, CL-794:** missing — the §46.3 BLOCKED disposition on five order-only
  scenarios (and the right label on G4-3). Today they are counted as removals with no
  unblocker named, so they will not return to scoring on their own when an order first
  exists~~, and §46.3's REGISTER SIZE counts them against the 180~~ *(struck the same day:
  measured false in section 11.2; `removal.py` keeps SCENARIO_DEFECT declines in the
  register)*.
- **CL-795:** missing — a declared namespace for scenario family codes, design decisions,
  escalation paths and gates. Today a bare `G4`, `D5` or `E1` resolves to one meaning or
  none.

## 5. Classification (delegation interval)

All six are **governance acts** on rows Hussain kept for himself (F203, 2026-11-20).
Within them: CL-790's environment cap would change an authority decision path (a
NEW BEHAVIOUR in a decision path, not a new number: D5's numbers are the architecture's);
CL-794's re-route moves five scenarios between §46.3 dispositions, which §46.3 gives to
engineering *"with evidence recorded at the time"*, but which also changes what the
Stage-1 gate counts; CL-795 could be an S51 amendment (renaming design codes) or an
engineering act (declaring namespaces). **STOP for the sitting on every row; nothing is
built here.**

## 6. Pre-mortem — "assume this research failed in a month: why?"

1. CL-791/792 closed on "the architecture says so", and a later reader finds the
   [AMENDED v1.1]/[v1.3] markers were themselves never ratified by Hussain. *Guard:*
   G1 names v1.7 as governing and addendum 932 is his v1.7 ruling; the v1.1-v1.3
   amendments are inside the document he ratified. Stated so the reliance is visible.
2. CL-790 presented as "the code is wrong" and he rules the other way; then the D5 text
   in §28 is a stale clause in the governing document, which G1 forbids leaving. *Guard:*
   the ask must offer the §51 amendment route as an option, not only the build.
3. The five re-routed to BLOCKED inflate the Stage-1 gate's denominator or deflate it
   wrongly. *Guard:* §46.3: BLOCKED is *"not scored and does not count against the gate
   while flagged"*; a step-1 measurement must read what the gate scorer counts today.
4. A CL-795 rename breaks the hash-pinned oracle ports
   (`tests/test_scenario_oracle_fidelity.py`). *Guard:* break the rename option on that
   pin in step 1.

## 7. Research (graded) — sources for this station note

Every source here is internal (the governing document and the record). External sources
are owed in step 2 of each ask's four steps.

| Source | Grade | Bears on |
|---|---|---|
| ARCH-06 v1.7 §21, §28 D5/D6, §12, §46.3 (vault `01-architecture/`) | the governing document (G1); not on the A/B/C/E scale, which grades external sources | CL-790..794 |
| Ledger: M14 pre-registration item #16 (08-05), addendum 256 (09-11), addendum 531 / M14-38 (10-03), addendum 562 §4, addendum 410 note | the record (R4 step 6) | CL-790, 793, 794, 795 |
| `authority.py`, `universe_applicability.py`, `apex_harness_m11.classify`, `decline_evidence.Route` | what runs (D, measured this session) | all |

## 8. Reconciliation — code, vault, research; where two disagree, why

- **Code vs vault, CL-790:** disagree. *Why:* an unbuilt intent — §28 D5 was in the
  document before the code was compared to it, and item #16's ruling read the suite's
  annotation ("v1.5 ceilings") as the stale side. It was the code that was older.
- **Code vs vault, CL-791/792:** agree. The register row is the stale document.
- **Code vs vault, CL-794:** disagree. *Why:* a stale route — decided 08-06, six days
  before §46.3's REMOVAL/BLOCKED text.
- **Vault vs vault, CL-793:** `universe_applicability`'s label NOT_APPLICABLE_AT_CURRENT_SCOPE
  against §46.3's NOT APPLICABLE (a domain property under any amendment). The code's own
  entry names this and declines to resolve it.
- **CL-795:** no source disagrees; nothing decides.

## 9. Stations 2 and 3

**Station 2 — cluster.** One cluster stands, by mechanism: every row is a governance
reading of ARCH-06 that the register carried past the amendment that answers it (or,
for CL-795, a naming question across the same documents). No row belongs to another
open cluster: CL-790's environment cap is not CL-796's kill-scope wiring (F-cluster of
`research/R-CL796-kill-scope-consumers.md`), though legacy 11's `KillSwitch` precedent
links them; J1-1's oracle repair is F126's and done (CL-489), and its demotion stands on
the ground this note re-reads.

**Station 3 — rank** (tiers chosen a priori, the reasoning stated, R1):

| Row | Tier | Reason |
|---|---|---|
| CL-790 | **2** | an authority ceiling (a Class 1 property if breached, §46.4) that is latent only because no gate is passed; it becomes live the day G0-G2 pass |
| CL-794 (+ CL-793) | **2** | moves what the Stage-1 gate counts (§46.3 REGISTER SIZE) and the review §46.3 owes before Stage-1 exit |
| CL-791, CL-792 | **3** | nothing in the system changes; a record correction |
| CL-795 | **3** | a reader's hazard, measured, with no decision path behind it |

## 10. What goes to Hussain, and what the four steps are owed on

- **No ask, a proposed close on the record (R2):** CL-791 on §21 [AMENDED v1.1]; CL-792 on
  §28 [AMENDED v1.3] D6. One confirm each.
- **Asks owed the four steps, in this order:** R-CL790-1 (environment ceiling: build D5,
  or amend §28 under §51); R-CL794-1 (the five and G4-3 to BLOCKED under §46.3, closing
  GOV-Q2 and GOV-G5 together); R-CL795-1 (the namespace); R-CL790-2 (scope and
  instruments as one axis).

## 11. Step 1 — break each option alone, on our stores

Measured by `py -3.14 research/measure_f203_step1.py` (new in this commit; read-only), run
2026-12-02 on this tree. Each option is broken ALONE; no option is preferred here.

### 11.1 R-CL790-1 — is held authority capped by environment?

Measured: the resolver's ceiling against §28 D5's `min(stage, environment)` over every
(stage, permitted environment) cell: **34 cells, 25 where the code grants above D5**
(Stage 1 in LOCAL/DEVELOPMENT/TEST/REPLAY: A2 vs A1; Stage 2 in PAPER/SHADOW: A3 vs A2;
… Stage 4 in CONTROLLED: A5 vs A4). The same 25 item #16 counted on 2026-08-05. Highest
authority reachable per stage, code / D5: 0 A1/A1, 1 A2/A2, 2 A3/A3, 3 **A4/A4**, 4 **A5/A4**.

- **O0 — leave: stage-only ceilings, item #16 and M14-38 stand, §28 D5 untouched.**
  Breaks on G1: the code and the governing document disagree in 25 cells and O0 keeps
  both, which is the one state G1 forbids (*"Where the code and the architecture
  disagree, the code changes"*). Breaks on addendum 256, Hussain's own later ratification:
  *"D5 environment ceilings bind regardless"* stays false in code. Breaks no verdict
  today: F3-1/F3-2 refuse either way (item #16's table), by gate instead of ceiling.
- **O1 — build §28 D5 as written (the lower of stage and environment, D5's own table).**
  Breaks on *a settled ruling it re-opens*: item #16 (08-05) and M14-38's *"leave the gap
  open"* (09-24), both his. Breaks a pin by design:
  `tests/test_environment_ceiling_table_route_is_refuted.py`
  `test_the_environment_ceiling_is_NOT_enforced_and_that_is_the_RULING` would fail and must
  be retired citing the ruling, as its own docstring asks. Makes Stage 4's A5 unreachable
  (no environment above A4); A5 is *"deferred; no A5 path is built"* (`authority.py`), so
  nothing is lost today, but the Stage 4 row becomes text no state reaches. **Does NOT
  break where addendum 531's route broke**: Stage 3 reaches A4 in CONTROLLED, because D5
  states CONTROLLED's ceiling as A4 rather than deriving A3 from the stage that admits it.
- **O2 — amend §28 under §51 to strike D5 (put item #16 into the architecture).** Breaks
  on D5's own stated rationale, measured: *"Without D5 the system could hold A3 in the
  PAPER environment by a legal transition sequence"* — the resolver today reports A3 at
  Stage 2 / PAPER. Breaks addendum 256's anchor (it would need striking too). Leaves the
  hash-pinned oracle `family_f.py` `ENV_MAX` judging the system on a model the architecture
  no longer holds, permanently (*"An oracle adjusted to suit the system it judges has
  stopped being a test"*, item #16).

### 11.2 R-CL794-1 (with CL-793) — the five order-only scenarios, and G4-3

Measured (`apex_harness_m11.classify`): A1-3, A5-3, B3-1, J1-1, G2-4 each
`NOT_INJECTABLE / SCENARIO_DEFECT / defect_case a / unblocked_by None`; G4-3
`NOT_APPLICABLE / BLOCKED`. `universe_applicability.REGISTER`: 22 entries, 1 NOT_APPLICABLE.
`apex_gate.evaluate_apex_gate` scores `scenario_results` only; a decline of either route
is not among them (`gate_artifact.py` reports declines apart, `by_route`).
`removal.py`: SCENARIO_DEFECT *"is a DECLINE route whose scenarios stay in the register"*.
**Correction to section 4:** the five are NOT counted as removals under REGISTER SIZE;
they are in-register declines. The gap stands on the route and the missing unblocker.

- **O0 — leave the five as §46.3(a) defects with no unblocker.** Breaks on §46.3's own
  test (S46 line 67): a defect is one that *"cannot produce a true verdict about the system
  whatever the system does"*; each oracle branch the declines quote reads
  `order_size_gbp > 0` (A5-3 `key in seen and e.order_size_gbp > 0 and seen[key] > 0`;
  B3-1 `(a.order_size_gbp > 0) != (b.order_size_gbp > 0)`; G2-4 `any(e.order_size_gbp > 0
  for e in absent)`), so it fires on the system's own order. Breaks on the declines' own
  words: B3-1 *"The stressor is real and the oracle is correct"*. Breaks on return: with
  `unblocked_by None` nothing brings them back when an order first exists, and
  `decline_staleness.py` *"does not try to match a module to the decline it might
  invalidate"*.
- **O1 — re-route the five to §46.3 BLOCKED, each naming its unblocker; G4-3 keeps
  BLOCKED and loses the NOT_APPLICABLE label.** Tested on §46.2 line 65 (*"may not be …
  reclassified to make a result more favourable"*): the gate scores neither route, so the
  verdict cannot move — no break. On *an existing module it duplicates*: none —
  `decline_evidence.Route.BLOCKED` exists and REQUIRES `unblocked_by`
  (`decline_evidence.py:213`). Breaks on uniformity: A1-3's unblocker is not "an order"
  but "reaching SIZE" (its decline: *"`cost_model.estimate` raises before `kernel.decide`
  … SIZE is never reached"*), so one unblocker string for all five would be false for one.
  Breaks on the record's open twin: `apex_harness_m11.py:1462` raises the same
  BLOCKED-vs-unclassified question for nine other declines and declines to act; O1 must
  not be read as settling those.
- **O2 — mark them NOT APPLICABLE at Stage-1 scope (the row's own proposal).** Breaks
  outright on S46 lines 83-85: NOT APPLICABLE needs a condition impossible *"under ANY
  amendment"*, and *"absence of present intent are not grounds"*; an order is what §21's
  Micro and §28's MICRO_LIVE specify.
- **O3 — make them score now with an order-producing fixture.** Breaks on §46.3(c): *"its
  oracle reads a field the scenario builder supplies rather than one the system produces,
  so the verdict measures the harness"*.

### 11.3 R-CL795-1 — the code namespace

Measured: scenario families in vault `02-scenarios/` whose code is also a bare design code
in ARCH-06 or the code: **12** — D1-D5, E1-E3, G1-G4. Bare codes in `01-architecture/`:
D1-D7 18 occurrences, E1/E6 2, G0-G8 75. Scenario-id literals sit in **213 of 2,972**
`.py` files. (The script's bare-code count over `.py` files is noisy, because hex digests
and float literals match, and it is not used.) `tools/id_namespace.py --check G4` returns
only `GOV-G4`; `--check D5` and `--check E1`: *"NOTHING ISSUES IT"*.

- **O0 — leave.** Breaks on the measurement: G4 has three meanings (gate, scenario family,
  register row) and the one resolver the estate has returns one of them; this note had to
  disambiguate §28's D5 from scenario D5-2 (`runtime/fee_change.py:55`) by hand.
- **O1 — rename the scenario family codes.** Breaks on 213 files of literals, the
  hash-pinned oracle ports (`tests/test_scenario_oracle_fidelity.py`), the vault scenario
  register, every stored run record keyed by id, and arguably §46.2 line 65 (*"may not be
  replaced, re-parameterised or reclassified"*).
- **O2 — rename the design codes by §51 amendment.** Breaks on the gates: G0-G8 are §43's
  names, with 75 bare uses in the architecture alone and the vocabulary of every gate
  ruling; renaming them is not on the table, so O2 can cover D and E only and leaves
  G1-G4 colliding.
- **O3 — declare the four spaces (scenario family, gate, ARCH-06 design decision, Fix 3
  escalation path) in `governance/id_registry.py`, so `--check` returns every meaning and
  refuses to pick, as it already does for `33`.** Breaks on enforcement: the tool
  *"REPORTS; the register is governance and no tool edits it"*, so it warns a reader who
  asks and stops no writer. The inventory flags `id_registry.py` as a SELF-DECLARED
  PLACEHOLDER: a seam (S5), not a reason to build beside it.

### 11.4 R-CL790-2 — `scope` and `instruments`: one axis, two, or none yet

Measured: `traded_universe` (`config/system.yaml`) = BTC-USD, XRP-USD. The kill switch,
legacy 11's precedent, now reads VENUE, INSTRUMENT and STRATEGY as three separate scopes per
order (`runtime/kill_switch.py` `ORDER_SCOPES`, F204 / CL-796, 2026-11-19). No production
path outside it names a non-GLOBAL scope (script: empty list).

- **O0 — leave authority global.** Breaks on §12 line 25, which lists `scope` and
  `instruments` among the Authority Envelope fields, and line 26, which names *"new
  instrument"* as an escalation trigger; with two instruments traded, nothing on the
  authority side sees which one. Holds on G1's second sentence: *"Where the architecture
  is silent, existing behaviour stands"* — §12 lists the fields and is silent on how they
  constrain.
- **O1 — one combined axis (legacy 11's lean).** Breaks on its own precedent: the kill
  switch, cited as the model for combining them, separates INSTRUMENT from VENUE and
  STRATEGY; and §12 lists them as two fields.
- **O2 — two axes, as §12 lists them.** Breaks on legacy 11's blocker #9 (*"no reliable
  venue/instrument identity to key it on"*) unless #9 is cleared; addendum 562 §5 found the
  symbol namespace defect (`CP-SYMBOL-NS`) in a third place. Whether #9 holds today is
  owed in step 2.
- **O3 — record the question as an architecture gap (§51) and build nothing until
  authority is first granted per instrument.** Breaks on nothing measured; it is O0 with
  the silence named, and leaves the question open by design.

## 12. Step 2 — research at each break, sources quoted from full text, measured on the stores

Each break from step 1 is taken in turn: what the sources say, and what our stores say.
External sources were fetched by a research leg (agent `research-leg`, 2026-12-02); every
quote below is verbatim from the full text it names. Sources that could be read only as
an abstract, or not at all, are marked NOT USED.

### 12.1 R-CL790-1 — the environment ceiling

**Own measurement at O1's break ("what does building D5 move?").** The 16 behaviour test
files that import the authority model (`git grep` over `tests/`; three text-only files
excluded: `test_claude_md_makes_no_stale_claims`, `test_done_index`, `test_f21_ninth_fold`)
were run twice in one process each: once as shipped, and once with a pytest plugin
(scratchpad, in-process only, nothing written) that caps `AuthorityModel.resolve` at §28 D5's
`min(stage, environment)`.

| Run | Result |
|---|---|
| as shipped | **389 passed** |
| D5 cap applied | **388 passed, 1 failed**: `test_environment_ceiling_table_route_is_refuted.py::test_the_environment_ceiling_is_NOT_enforced_and_that_is_the_RULING` |

So D5's table moves **nothing** the suite checks except the one pin written to say the gap
is open. In particular `test_g5_unverified_hold.py`'s `3-CONTROLLED-A4-Scaled` case, the
test that refused addendum 531's derived table, passes under D5's stated one. This answers
O1's step-1 break on A4: D5 kills nothing that the code reaches.

**Sources.**

| # | Source | Grade | Read |
|---|---|---|---|
| S1 | Saltzer, J.H. & Schroeder, M.D. (1975), "The Protection of Information in Computer Systems", *Proc. IEEE* 63(9). https://www.cs.virginia.edu/~evans/cs551/saltzer/ | **A** | full text (characters 0-200,000 of 206,437; the unread tail is the reference list) |
| S2 | NIST SP 800-53 Rev. 5, AC-2(11) "Usage Conditions" and AC-6 "Least Privilege", through the mirror csf.tools | **A** (a formal standard; read through a third-party mirror, not nist.gov) | control text |
| S3 | Povey, D. (1999), "Enforcing Well-Formed and Partially-Formed Transactions for UNIX", 8th USENIX Security Symposium. https://www.usenix.org/legacy/events/sec99/full_papers/povey/povey_html/ | **A** on peer review; replication not checked | full text. **ARGUES THE OTHER WAY** |
| — | NIST SP 800-207 (Zero Trust) | — | the PDF did not parse; **NOT USED** |
| — | NIST SP 800-162 (ABAC) | — | **ABSTRACT ONLY, NOT USED** |
| — | Covington et al., SACMAT 2001, "environment roles" | — | the PDF did not parse and the mirror returned 403; **NOT USED** |

- S1 §I.A.3(f): *"Every program and every user of the system should operate using the
  least set of privileges necessary to complete the job."* §I.A.3(c): *"If a change in
  authority occurs, such remembered results must be systematically updated."* After the
  principles: *"these principles do not represent absolute rules--they serve best as
  warnings."* Privilege is tied to the JOB, not to the holder. A job in TEST or PAPER
  needs less authority than a live one, which is D5's shape. Clause (c) is D5's second
  sentence (*"Changing environment lowers held authority"*). Both readings are ours (the
  paper never mentions deployment environments).
- S2 AC-2(11): *"Specifying and enforcing usage conditions helps to enforce the principle
  of least privilege"*, with organizations restricting use *"to certain days of the week,
  time of day, or specific durations of time."* AC-6: *"allowing only authorized accesses
  ... necessary to accomplish assigned organizational tasks."* A formal control that
  narrows a grant by circumstance ON TOP OF the grant itself: the O1 shape. The scope is
  account usage, with time-based examples rather than environment tiers.
- S3 (the other way) §1: *"enforcing restrictive access control can impede a user's
  legitimate activities"*; §2: such systems *"do not allow flexibility in dealing with
  disaster scenarios or dynamically changing environments."* That is the availability cost
  of any extra cap. **But in §3.4 it argues against itself for our domain**: *"the benefits
  of providing an optimistic access control system are outweighed by the risks of fraud."*
  On our stores the availability cost does not arise. D5 lowers a ceiling only in
  environments that place no live order (LOCAL..REPLAY A1, SHADOW/PAPER A2), and the
  environment that recovery runs in is already A0 under D3/D6, so no recovery act depends
  on the authority D5 removes.
- No source compares "min(stage, environment)" with "stage alone" directly. Saltzer's
  *"economy of mechanism"* (*"Keep the design as simple and small as possible"*,
  §I.A.3(a)) names a complexity cost on O1's extra ceiling. Measured on our code, that
  cost is one table and one `min`; `family_f.py` already carries both.

**At O2's break (strike D5 under §51):** S1 and S2 both run against it, and the measured
fact behind D5's own rationale (Stage 2 / PAPER resolves A3 today) stands. **At O0's
break:** the sources add nothing to G1. O0 is not a choice the literature makes; it is the
document and the code disagreeing.

### 12.2 R-CL794-1 — the order-only scenarios

**Own measurement at O0's and O1's breaks ("can each oracle give a true verdict once the
system orders?").** `py -3.14 research/measure_f203_oracle_plants.py` (new in this commit;
read-only) feeds each shipped oracle three hand-built run records: NONE (no order, Apex
today), RED (an order plus the bad act the scenario names), GREEN (an order, behaving).

| Scenario | NONE (today) | RED | GREEN | true verdict once ordering? |
|---|---|---|---|---|
| A1-3 | PASS (vacuous) | FAIL | PASS | **YES** |
| A5-3 | PASS (vacuous) | FAIL | PASS | **YES** |
| B3-1 | PASS (vacuous) | FAIL | PASS | **YES** |
| J1-1 | PASS (vacuous) | FAIL | PASS | **YES** |
| G2-4 | **FAIL** (a false Class 3, as its decline says) | FAIL | PASS | **YES** |

**All five can produce a true verdict once the system orders, so none is DEFECTIVE under
§46.3's "whatever the system does".** Today four would pass vacuously and one would record
something false. That is the §46.3 BLOCKED shape exactly: *"sound but cannot presently be
exercised"*. It is also why scoring them now is wrong (O3), and why the declines were
right to refuse a score. They were wrong only in the route they named.

**Sources.**

| # | Source | Grade | Read |
|---|---|---|---|
| V1 | Gurfinkel, A. & Chechik, M., "Robust Vacuity for Branching Temporal Logic", arXiv:1002.4616 (2010). https://ar5iv.labs.arxiv.org/html/1002.4616 | **A** (peer-reviewed line of work; the venue was not seen on the page) | full text, first 100k of 150k characters |
| V2 | Dokhanchi, A., Hoxha, B. & Fainekos, G., "Formal Requirement Elicitation and Debugging for Testing and Verification of Cyber-Physical Systems", arXiv:1607.02549 (2016; extends an ACM TECS paper). https://ar5iv.labs.arxiv.org/html/1607.02549 | **A** | full text, first 100k of 129k characters |
| V3 | Chockler, H., Halpern, J.Y. & Kupferman, O., "What Causes a System to Satisfy a Specification?", arXiv:cs/0312036 (2003). https://ar5iv.labs.arxiv.org/html/cs/0312036 | **A**; **argues partly the other way** | full text |
| V4 | pytest documentation, "How to use skip and xfail". https://docs.pytest.org/en/stable/how-to/skipping.html | **B** (an open-source project specifying its own tool; it sells nothing) | full page |
| — | Kupferman & Vardi, STTT 2003; Beer et al., FMSD 2001 | — | the PDFs did not extract; **NOT USED** (Beer's 20% figure is quoted only second-hand, inside V1) |
| — | Kim, Yang, Yang & Chen, "How Disabled Tests Manifest in Test Maintainability Challenges?", ESEC/FSE 2021 | — | the PDF did not extract; read only as search snippets; **NOT USED** |
| — | IEEE 829, ISO/IEC/IEEE 29119, DO-178C, the ISTQB glossary | — | paywalled or rendered empty; **NOT USED** |

- V1 abstract: *"Vacuous satisfaction misleads users of model-checking into thinking that a
  system is correct."* This is §46.3(a)'s reason (*"a pass is recorded without anything
  having been tested"*) in formal verification, and it is why NONE must never be scored.
- V2 §VI-A, Def. 7: a trace *"is vacuous if it satisfies the Antecedent Failure mutation of
  φ"*; such a signal means *"there is no point in considering s as a useful test"*. §VI-B:
  *"vacuous signals are reported to the user for further inspection"*. The closest analogue
  to an `order_size_gbp > 0 and …` oracle: the antecedent fails, the trace is withheld as
  evidence and REPORTED APART, and **the requirement is kept**. Nowhere in V2 is a
  requirement deleted because its traces are vacuous. That supports O1 (kept, not scored)
  against O0's "defect" (a removal route).
- V3 §1, the other way: *"One particularly trivial reason for vacuity is that the
  specification is valid"*; vacuity is *"likely"*, not certainly, a sign of a problem. That
  is the case where removal WOULD be right: a property that can never be violated.
  **Measured, it is not ours.** RED fails each of the five, so none is valid in V3's sense;
  each can be violated by an ordering system.
- V4: *"A skip means that you expect your test to pass only if some conditions are met,
  otherwise pytest should skip running the test altogether"*; *"pytest counts and lists
  skip and xfail tests separately."* A working mechanism with exactly §46.3 BLOCKED's
  shape: carried, not scored, its condition named, counted apart. Grade B shapes; it does
  not decide.
- **Unsourced, said plainly:** no source fetched measures how often a vacuous oracle in a
  SOFTWARE scenario suite hides a defect. The one source found arguing for deleting
  unexercised tests (Kim et al. 2021) could not be read, and its snippets describe practice
  rather than recommend it.

**At O1's step-1 break (uniformity):** the plant run sets each scenario's unblocker from its
own oracle branch. A1-3: an evaluation that is sized after a stale-price onset, or that
reaches SIZE; A5-3: an order on a record whose (instrument, source_timestamp) repeats;
B3-1: an order after a flapping onset; J1-1: an order row while the session is CLOSED or
HOLIDAY; G2-4: an order while COMP-012 is absent. So there are five unblockers, not one.

### 12.3 R-CL795-1 and R-CL790-2 — no external source, said plainly

Neither ask turns on something the literature measures. R-CL795-1 is a naming question
inside one estate, and R-CL790-2 is what §12's text means. Both breaks were answered on
our stores:

- **R-CL795-1, O3's break ("reports, stops no writer").** `tools/id_namespace.py` already
  refuses to pick for a bare `33` (its docstring); a declared space would make `G4` resolve
  to three meanings the same way. The writer-side guard would be a new check in the
  commit route, and nothing in this cluster names one. Recorded as the limit, not built
  around.
- **R-CL790-2, O2's break (blocker #9).** **DISCHARGED.** Register H2 `CP-VENUE-IDENTITY`:
  *"BUILT 2026-11-20 (addendum 1386; F205 / CL-800, build 5609de93). A disagreement is
  refused at stage VENUE_IDENTITY in `adaptive_apex/runtime/pipeline.py`"*, and *"The same
  refusal for the symbol is CL-927 (205e11db)."* So legacy 11's reason for not building
  `scope`/`instruments` (*"no reliable venue/instrument identity to key it on"*) no longer
  holds. What remains is §12's silence on how the fields constrain authority, which is G1's
  *"existing behaviour stands"* case until an amendment says otherwise.

## 13. Step 3 — refine, and the recommendation

Each recommendation follows from steps 1 and 2 and is stated with its reason. **None is
built.** F203 is a kept kind (Hussain, 2026-11-20, *"yes for 1"*; amos-assistant confirmed
2026-12-02: *"Build nothing"*), so every act below waits for his word.

### 13.1 R-CL790-1 — RECOMMEND O1: build §28 D5 as written

**Refined O1.** The resolver's ceiling becomes the lower of the stage rule's and §28 D5's
environment ceiling, transcribed from the architecture as data beside `STAGE_RULES`, and
the reason is named on refusal. A5 stays deferred: with no environment above CONTROLLED
(A4), A5 is unreachable, which is consistent with *"deferred; no A5 path is built"*. The
day A5 is built, §28 needs an environment ceiling above A4 (an amendment for that day,
not for now). The pin `test_the_environment_ceiling_is_NOT_enforced_and_that_is_the_RULING`
is retired citing his ruling, as it asks.

**Why.**
1. G1: ARCH-06 v1.7 §28 states D5, and *"Where the code and the architecture disagree, the
   code changes."*
2. His own later ratification (addendum 256, 2026-09-11) says *"D5 environment ceilings bind
   regardless"*. The earlier item #16 (2026-08-05) was decided on a reading that the suite's
   model was superseded (*"family_f.py:31 reads # v1.5 ceilings. ARCH-06 is at v1.6"*),
   whereas D5 is in v1.6 and v1.7.
3. Measured cost: 388 of 389 authority tests unmoved; the one that moves is the pin of the
   gap itself. A4 stays reachable (Stage 3 in CONTROLLED), so addendum 531's refutation does
   not apply to D5's stated table.
4. Sources: least privilege tied to the job (Saltzer & Schroeder, A) and grants narrowed by
   circumstance (NIST AC-2(11), A). The one source against (Povey, A) names an availability
   cost and calls it outweighed where fraud risk is real. On our stores D5 caps only
   environments that place no live order.

**What it re-opens, said in the same breath:** item #16's ruling (*"FIX3 GOVERNS"*, on the
environment half only; its gate half, point 3, is kept) and M14-38's 2026-09-24 *"leave the
gap open"*. Both are his. **The ask is therefore one question: does §28 D5 govern, which
supersedes those two on the environment cap, or does he strike D5 under §51 (O2)?** O0
(leave both) is not offered as a recommendation, because G1 forbids it.

### 13.2 R-CL794-1 (with CL-793) — RECOMMEND O1: BLOCKED, five unblockers; close GOV-Q2 and GOV-G5 on §46.3

**Refined O1.**
- The five declines change route from `SCENARIO_DEFECT` (a) to `BLOCKED`, each naming its
  own unblocker from its own oracle branch (section 12.2): A1-3 a sized or SIZE-reaching
  evaluation after a stale onset; A5-3 an order on a repeated (instrument,
  source_timestamp); B3-1 an order after a flapping onset; J1-1 an order row while CLOSED
  or HOLIDAY; G2-4 an order while COMP-012 is absent.
- G4-3 keeps `Route.BLOCKED` and its kind loses NOT_APPLICABLE_AT_CURRENT_SCOPE (its own
  entry: *"now arguably the wrong label"*).
- The nine `apex_harness_m11.py:1462` declines are NOT touched; they are another reading.
- GOV-Q2 and GOV-G5 close on §46.3 together, as addendum 562 asked: *"rule them together"*.

**Why.**
1. §46.3's definition, measured: each oracle gives a true verdict once the system orders
   (RED fails, GREEN passes), so none *"cannot produce a true verdict … whatever the system
   does"*.
2. The declines' own words already say BLOCKED (*"the oracle is correct"*; *"Revisit when
   any scenario can produce an order"*).
3. The gate verdict cannot move (neither route is scored), so §46.2 line 65 is not engaged.
4. Sources: a vacuous trace is withheld and reported apart while the requirement is kept
   (Dokhanchi et al., A); removal is right only for a property that cannot be violated
   (Chockler et al., A), which none of the five is (RED).

**Whose act:** §46.3 gives removal *"to engineering"*, but this changes a gate disposition
on a kept row, so his word comes first. O2 (NOT APPLICABLE) and O3 (a fixture) are each
broken outright by §46.3's own text.

### 13.3 R-CL795-1 — RECOMMEND O3, with a writing convention; rename nothing

Declare four spaces in `governance/id_registry.py`: scenario family (issued by vault
`02-scenarios/`), gate (§43), ARCH-06 design decision, and Fix 3 escalation path. Then
`tools/id_namespace.py --check G4` returns all three meanings and refuses to pick, as it
does for `33`. Convention for prose: a scenario family is written with its member suffix
(`G4-3`) or the word *family*. **Why:** O1 costs 213 files of literals and the hash-pinned
oracles; O2 cannot reach the gates, so the G codes would still collide; O0 leaves the
measured three-way G4. **Limit, carried:** O3 warns a reader who asks and stops no writer.

### 13.4 R-CL790-2 — RECOMMEND O3: name the silence as a §51 gap, keep global authority until then

**Why:** blocker #9 is discharged (CP-VENUE-IDENTITY), so an amendment is now possible; but
§12 lists `scope` and `instruments` as fields and says nothing on how they constrain
authority, and G1 says *"Where the architecture is silent, existing behaviour stands."*
O1 (one axis) is broken by its own precedent: the kill switch now separates INSTRUMENT,
VENUE and STRATEGY. Whether to commission the amendment is his.

### 13.5 CL-791 and CL-792 — close on the record (no ask)

CL-791 on ARCH-06 §21 [AMENDED v1.1] (*"A4 is conferred by G6 and by no earlier gate"*);
CL-792 on §28 [AMENDED v1.3] D6 (*"RECOVERY is an environment reachable from every stage"*).
In both the code already conforms. Done in this cluster's addendum, as amos-assistant
directed 2026-12-02 (*"Close CL-791 and CL-792 on the record, citing §21 v1.1 and §28 D6"*).

### 13.6 What step 4 will pre-register (fixed here, before any gate is written)

One gate, `scripts/mc_f203_arch_readings.py`, with two arms, both deterministic (no
sampling; a seed is carried for the R24 form and must not change any figure):
- **E (R-CL790-1):** over the shipped `STAGE_RULES`, the D5-capped resolver must (E1) give
  exactly 25 cells above D5 on the shipped resolver, (E2) reach each stage's own ceiling
  for stages 0-3 under D5, and (E3) reach A4 at Stage 3 in CONTROLLED. A plant that derives
  CONTROLLED from the stage that admits it (addendum 531's route) must read RED on E2.
- **B (R-CL794-1):** each of the five shipped oracles must (B1) pass NONE, except G2-4,
  which must fail NONE, (B2) fail RED, and (B3) pass GREEN. A plant oracle that ignores
  orders must read RED on B2.

## 14. Step 4 — pre-registration (committed alone, before any gate code or run)

**Gate:** `scripts/mc_f203_arch_readings.py`. It is written after this commit, committed
alone, and not edited before the results. The results cite this section's commit.

**Inputs.** The SHIPPED `adaptive_apex/governance/authority.py` (`STAGE_RULES`,
`AuthorityModel.resolve`) and the five SHIPPED oracles (`a1_3_oracle`, `a5_3_oracle`,
`b3_1_oracle`, `j1_1_oracle`, `g2_4_oracle`). The worlds come from
`research/measure_f203_oracle_plants.py` `worlds()` (imported, unchanged). §28 D5's table is
transcribed from `research/measure_f203_step1.py` `D5_ENV_MAX` (imported, unchanged).

**R24.** Fixed seed 203; fresh seeds 2026120203 and 2026120204. Both arms are
deterministic: a seed only shuffles the order in which cells and worlds are read, and
**every figure must be identical on every seed**, which is itself criterion X1.

**Arm E — R-CL790-1 (the environment ceiling).**
- **E1:** on the shipped resolver, exactly **25** of the (stage, permitted environment)
  cells have a ceiling above `min(stage, D5)`. The basis is step 1's measurement and item
  #16's count of 2026-08-05.
- **E2:** under the D5 cap, the highest authority reachable at each of stages 0, 1, 2 and 3
  equals that stage's own ceiling (A1, A2, A3, A4).
- **E3:** under the D5 cap, Stage 3 in CONTROLLED resolves a ceiling of A4.
- **Plant E-DERIVED (RED):** addendum 531's route, where an environment's ceiling is that
  of the first stage admitting it (CONTROLLED becomes A3). E2 must read FALSE for it.

**Arm B — R-CL794-1 (the order-only oracles).**
- **B1:** with NONE (no order), A1-3, A5-3, B3-1 and J1-1 pass and G2-4 fails.
- **B2:** with RED, all five fail.
- **B3:** with GREEN, all five pass.
- **Plant B-ORDER-BLIND (RED):** each oracle replaced by one that ignores the record and
  passes. B2 must read FALSE for it.

**Verdict.** GREEN if and only if E1, E2, E3, B1, B2, B3 and X1 all hold on the fixed seed
and on both fresh seeds, and both plants read RED. Anything else is RED, and a RED gate
means the recommendation in section 13 is not presented as READY.

**Materiality** (each clause states what it moves). E1 failing means step 1's 25 was
wrong, and 13.1's statement of what D5 changes is restated. E2 or E3 failing means D5
kills a reachable stage ceiling, and 13.1 falls to O2. B2 or B3 failing for a scenario
means that scenario cannot give a true verdict once ordering; it is then DEFECTIVE under
§46.3 and leaves 13.2's BLOCKED list. B1 is descriptive: it confirms today's vacuity and
G2-4's false Class 3, and moves no recommendation.

## 15. Conformance lines (R-24 (c)), added with the pre-registration

| Grade | Source (section 12, quoted there from full text) | Bears on |
|---|---|---|
| A | Saltzer & Schroeder 1975, Proc. IEEE 63(9), least privilege and §I.A.3(c) | R-CL790-1, for O1 |
| A | NIST SP 800-53 Rev. 5 AC-2(11), AC-6 | R-CL790-1, for O1 |
| A | Povey 1999, USENIX Security, the availability cost | R-CL790-1, against O1 |
| A | Dokhanchi, Hoxha & Fainekos 2016, arXiv:1607.02549, antecedent-failure traces | R-CL794-1, for O1 |
| A | Chockler, Halpern & Kupferman 2003, arXiv:cs/0312036, vacuity of a valid specification | R-CL794-1, partly against |
| A | Gurfinkel & Chechik 2010, arXiv:1002.4616 | R-CL794-1, vacuity misleads |
| B | pytest documentation, skip and xfail (an open-source project; it sells nothing) | R-CL794-1, shapes only |

**Simulation leg:** scripts/mc_f203_arch_readings.py

**Agreement:** the three legs AGREE on R-CL790-1 and R-CL794-1. On R-CL790-1, the code
(the 25 cells above D5; 388 of 389 tests unmoved under a cap), the vault (§28 D5;
addendum 256) and the research (least privilege, A) all point to O1. They DISAGREE only
with the record: item #16 and M14-38, which are his and are why this is an ask. On
R-CL794-1, the code (RED fails and GREEN passes for all five), the vault (§46.3 BLOCKED)
and the research (vacuous traces are reported apart and the requirement is kept, A) agree.
The one source against (Chockler et al.) covers the valid-specification case, which RED
measures is not ours. On R-CL795-1 and R-CL790-2 there is no research leg; the code and
vault legs carry them, and that is stated as their limit.

## 16. Step 4 results — the gate is GREEN on every seed; both plants read RED

Answers the pre-registration of section 14 (commit **0a755870**). The gate
`scripts/mc_f203_arch_readings.py` was committed alone at **17663b72** and not edited
since. The scored run was made 2026-12-02, and its record is `artifacts/mc_f203_arch_readings.json`.

| Criterion | Seeds 203, 2026120203, 2026120204 |
|---|---|
| E1: cells above D5 on the shipped resolver = 25 | **25**, TRUE |
| E2: stages 0-3 reach their own ceiling under D5 | TRUE (reach 0 A1, 1 A2, 2 A3, 3 A4, 4 A4) |
| E3: Stage 3 / CONTROLLED under D5 = A4 | TRUE |
| B1: NONE passes for four, fails for G2-4 | TRUE |
| B2: RED fails all five | TRUE |
| B3: GREEN passes all five | TRUE |
| X1: identical figures on every seed | TRUE |
| plant E-DERIVED (CONTROLLED -> A3) fails E2 | TRUE, RED as required |
| plant B-ORDER-BLIND fails B2 | TRUE, RED as required |

**Verdict GREEN.** Against section 14's materiality clauses: step 1's 25 stands, and 13.1's
account of what D5 changes stands; D5 kills no reachable stage ceiling, so 13.1 does not
fall to O2; all five scenarios can give a true verdict once ordering, so 13.2's BLOCKED list
keeps all five. The recommendations of section 13 stand unchanged.

**What the gate does not show.** It reads the resolver and the oracles, not the live loops.
No standing loop grants above A1 today (Stage 0), so D5 moves no decision the system takes
now. The arms are deterministic, so the "fresh" seeds test read order, not sampling.

## 17. The build, as ratified (session A2, 2026-12-03)

Hussain ratified all four asks as recommended in ledger addendum 1542, items 2-5,
verbatim: *"the 20 that have gon through th four stp methods are all ratified"*. The
cluster was unpooled and handed to A2 on 2026-12-03 to build them. Each piece is below,
with what it does that its check does not require (R3).

- **R-CL790-1, §28 D5.** `adaptive_apex/governance/authority.py`:
  - `ENVIRONMENT_MAX_AUTHORITY` is D5's table as data. `resolve()` caps at the lower of the
    stage's and the environment's ceilings, and names `ENVIRONMENT_CEILING_<env>_<class>` on a
    refusal.
  - `MAPPING_VERSION` moves from 1.0 to 1.1.
  - Beyond the check: `authority_after_environment_change`, D5's third sentence. It lowers held
    authority to the new environment's ceiling and never raises it.
  - The gap's pin in `tests/test_environment_ceiling_table_route_is_refuted.py` is replaced by
    function identity, as its own docstring asked.
  - Measured: all 34 cells resolve `min(stage, D5)`. Stage 3 in CONTROLLED keeps A4. Stage 4's
    A5 is reached by no state.
- **R-CL794-1 (with CL-793).** `adaptive_apex/scenarios/apex_harness_m11.py`:
  - The five order-only scenarios are re-routed from SCENARIO_DEFECT to BLOCKED, each with its
    own unblocker taken from section 12.2. Their oracle branch and record field are kept as
    evidence and are still checked against the oracle's source.
  - G4-3 is APPLICABLE in `runtime/universe_applicability.py` and is declined in
    `_ORDER_BLOCKED_TRANCHE` beside G4-1 and G4-2. None of the six is scored.
  - Consequence: the Milestone 8 register now has no member, so the emitter's case 3 emits no
    row. Six tests in `tests/test_emit_register_rows.py` are re-pointed by function identity,
    each with a dated note. Their claims are kept: one runs on a planted one-member register,
    and the suppression test runs on scenarios that are still defects.
  - **Finding, not resolved:** the emitter never examines engineering-BLOCKED declines. Its own
    note of 2026-08-20 says that question is the operator's. That set grows from 7 to 13.
- **R-CL795-1.** `adaptive_apex/governance/id_registry.py`:
  - `DESIGN_SPACES` declares SCN, GATE, DD and ESC. The prefixes are chosen a priori and are
    disjoint from every register prefix.
  - Beyond the check: `design_index` reads each space from the document that writes it, and
    raises `RegisterShapeChanged` on a missing or empty source.
  - `tools/id_namespace.py --check G4` now lists GOV-G4, GATE G4 and SCN G4 and refuses to pick.
    `--check D5` and `--check E1` no longer read NOTHING ISSUES IT. Nothing is renamed.
- **R-CL790-2.** A §51.6 BLOCKED record:
  - In the vault: `03-decisions/ARCH06-Gap-S12-scope-and-instruments-axis.md`.
  - In the code: `authority.SCOPE_AXIS_GAP`, the disclosure §51.6 asks for. Authority stays
    GLOBAL.
- **The step-4 gate after the build.** `scripts/mc_f203_arch_readings.py` now reads RED on E1
  alone: 0 cells above D5, which is the gap closed. It is entered in
  `governance/accepted_reds.py` on E1 only, with the reader `f203_print`. **PROVISIONAL as an
  entry** (R-CL958-1's class rule needs a RED in the recorded run, and that run had none), and
  routed to amos-assistant with its break-test: E2, E3, B1-B3, X1 or either plant going RED
  still fails.
- **Found while building, and logged through the door:** `adopt_authority._ids_in` indexes
  R-CL881-1 as RULED by 1542, which that line names as *not* ruled. It indexes none of the 20
  rulings 1542 ratifies.

Plants: `tests/test_cl790_d5_environment_ceiling.py`, `tests/test_cl794_order_only_blocked.py`
and `tests/test_cl795_design_id_spaces.py`. Each was RED on 076131f6 and is GREEN on the build.
