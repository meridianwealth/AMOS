# AMOS HEALTH CHECKER v8 — FOLD-IN INSTRUCTION BLOCK
## Amending amos_health_checker_v7.yaml (repo master) to implement the Master Architectural Control Standard v2.1

Date: 2026-09-08 · Author: Claude (planning) · For: Claude Code, against the repo master
Status: DRAFT FOR HUSSAIN'S RATIFICATION — nothing lands until ruled

---

## 0. MANIFEST (the v6 lesson: every bundle ships complete, with a manifest)

This bundle contains, in this one file:

1. §1 — Authority, naming, and what is untouched
2. §2 — The three posture decisions embedded in this draft (two ruled, one default)
3. §3 — New rulings H34–H45, register-ready text, every number marked
4. §4 — Spec amendments (per-section edit instructions against the v7 YAML)
5. §5 — Build-order extension: steps 15–22 appended, 1–14 untouched
6. §6 — Research and simulation queue (what is owed before provisional items firm up)
7. §7 — Fix-class-I asks for Hussain (inputs only the owner can provide)
8. §8 — Verification requirements for the landing act

Files that travel with this block when handed to Claude Code:
- amos_health_checker_v7.yaml (repo master — the file being amended)
- APEX/AMOS Master Architectural Control Standard v2.1 (the governing framework)
- This block

Working rules (copy verbatim into the Claude Code prompt, per standing instruction):
read the source before reasoning; grep for existing machinery and wire it (no fourth
copy); research with primary sources and a contrary source, grade A/B/C/D/E; ground
every number or write `unmeasured`; break your own fix before adopting it; separate
verified from inferred; one act per change, full suite per file, raw `git status
--short` and `git diff --numstat` per act; never lower a floor to make a result pass.

---

## 1. AUTHORITY, NAMING, UNTOUCHED

1.1 NAMING. The amended file is `amos_health_checker_v8.yaml`, superseding v7 the
way v7 superseded v6: one file, marked supersession, the v7 copy kept on disk marked
superseded as evidence. Never two files claiming the same version (the v21→v23 skew
class). The build MD is regenerated from the v8 build_order in the same act.

1.2 GOVERNING FRAMEWORK. Add to meta: the Master Architectural Control Standard
v2.1 (adopted 2026-09-08) is the governing framework; v8 is its implementation in
the checker estate. Where v2.1 and a standing estate ruling conflict, the standing
ruling wins until Hussain rules otherwise — two such conflicts were ruled this
period and are recorded in §2 below.

1.3 UNTOUCHED. Nothing in v7's existing machinery is weakened or removed by this
fold-in: the seven existing checkers, the ATTESTED ledger, H1–H21 and H27–H33,
build steps 1–14, the 200 wired monitors, cadence, authority ladder, storm mode,
work-order machine, runbooks, component lab, H32, and every standing estate ruling
(R1, R-002, two-lane, evidence-parameters-untouchable, never-lower-a-floor) remain
in force verbatim. v8 is additive plus two marked corrections (1.4).

1.4 MARKED CORRECTIONS (the established pattern — corrected, never silently
rewritten):
- H11 count: "SEVEN independent checkers" → "EIGHT independent checkers
  (corrected from seven after H34)".
- meta.scope.in_scope line: the residual "six lenses" phrase (flagged in the v6
  review, third generation carrying it) → "test every component through the eight
  checkers". This closes that finding permanently.

---

## 2. THE THREE POSTURE DECISIONS EMBEDDED IN THIS DRAFT

2.1 RULED — SCORECARD SHAPE (Hussain, 2026-09-08). §47's overall assurance
percentage is REJECTED; H19 upheld. Verdicts are words (fine / watch / not graded),
per-domain percentages may appear on a reporting page as reporting only, and no
overall single number exists anywhere. Embedded in H44.

2.2 RULED — REMEDIATION AUTHORITY (Hussain, 2026-09-08; CLOSED). Settled by
research (graded, on file) plus remediation_authority_sim.py revs 1–4b (grade D,
seeds named, bundle: REMEDIATION_AUTHORITY_SIM_RESULTS.md). Outcome: H38a + H38b
ratified as one package — controller orchestrate-only today with H39 live, the
dynamic per-entry policy running in shadow from day one, live per-entry authority
a future measured graduation. Full auto-apply REJECTED (mandate-constraint breach
by construction); C and I diagnostic-only in perpetuity (73–81% plausible-but-
wrong for code fixes in the program-repair literature, grade A; governance inputs
fail the deterministic-and-reversible test by definition). Embedded in H38.

2.3 DEFAULT PENDING RULING — GATE ADAPTABILITY (§37). This draft embeds the
conservative reading: the checker may MEASURE every gate (validity, false
negatives, false positives, regime dependence, via planted worlds and
counterfactuals) and may RECOMMEND hard/soft/weighted/shadow/removed — but every
such recommendation routes as fix class G (owner + governance), evidence
parameters remain outside every envelope, and no floor is ever lowered by the
checker or to make a result pass. v2.1 §37's own words support this ("no gate may
be weakened merely to generate trades"). Embedded in H45. FLAG: this is the one
decision in this draft Hussain has not explicitly ruled — strike or amend H45 at
ratification if the default is wrong.

---

## 3. NEW RULINGS H34–H45 (register-ready; H22–H26 remain RESERVED)

Every numeric value below is marked. Nothing here is measured yet; provenance for
each is the v2.1 standard plus, where stated, the 2026-09-08 research pass. Sims
are owed per §6 before any provisional value firms up.

**H34 — THE CAPABILITY CHECKER (eighth checker).** A new independent checker,
CAPABILITY, grades whether the right architecture exists at all: necessity,
sufficiency, ownership, placement, overlap, duplication, connection. It answers
v2.1 §§2–10 and §§24–29. Like every checker it is read-only, writes only the
ATTESTED ledger, and is AMBER-ONLY until its suites earn authority per H12.
Rationale: the seven existing checkers grade the health of what exists; nothing
grades whether what exists is what should exist. Provenance: v2.1 §§2–10; grade E
(declared framework, provisional) until the planted-world suite in step 15 exists.

**H35 — CAPABILITY INVENTORY, STATUS, AND GAP CLASSES.** The estate maintains a
live capability inventory (current / proposed / shadow / deprecated / missing /
required / optional / experimental), derived from the traceability matrix, the
glossary, the measured dependency graph, and the spec — never hand-assumed
complete. Every capability carries one primary lifecycle status from v2.1 §5's
fifteen. Every finding of the CAPABILITY checker is classified into exactly one of
G0–G12 (v2.1 §7) before a work order is cut — this classification field is added
to the H27 finding record, preventing every problem being read as "build a new
component". The capability matrix (v2.1 §48) is a reporting surface generated
from the inventory. Ownership rule (v2.1 §10): every material function names one
primary owner; the checker flags functions with zero or two-plus owners as G5.

**H36 — CREATION GATE, RETIREMENT, OVERLAP.** No new capability may be proposed
by any surface (including this checker) without the v2.1 §26 proposed-component
test answered in full, and creation proceeds only through the §27 gate: gap
proven, existing capabilities insufficient, composition insufficient,
configuration insufficient, interface change insufficient, minimum capability
defined, authority, tests, rollback. The preferred sequence is §30's: existing →
composition → interface → configuration → small extension → new capability →
architectural change. Complexity must earn its existence (this is R-002 stated
prospectively). Retirement (§28) and overlap resolution (§8: merge / separate /
redefine / route / retain-with-boundary) are standing questions the checker asks
quarterly; independent-assurance duplication (§9) is explicitly protected — the
checker never proposes merging a duplication whose purpose is preventing circular
validation.

**H37 — KNOWN-OPPORTUNITY REPLAY.** Real, qualifying market moves become ground
truth (v2.1 §35): each is traced through the full pipeline — universe → data →
detection → regime → family → creation → registration → backtest → qualification
→ paper — and the checker names the FIRST stage at which the opportunity was
lost, with a quantified state per transition (§57). The first-lost stage is then
classified per G0–G12. Strategy coverage (§36) is reported alongside: opportunity
types known vs detected vs covered vs generatable vs testable vs qualifiable.
The qualifying-move definition and the seed list of moves are fix class I —
Hussain provides them (§7 below); until provided, this surface reports
`unmeasured — awaiting ruled opportunity list`. Runs weekly against the list;
new list entries are I-class inputs, never scraped in by the checker itself.
Provenance: v2.1 §§35–36, §57; grade E until the step-16 planted world exists.

**H38a — REMEDIATION CONTROLLER v0 (ORCHESTRATE-ONLY; RATIFIED 2026-09-08).**
A closure state machine over the work-order stream implementing v2.1 §54:
DETECTED → DIAGNOSED → ROOT CAUSE ESTABLISHED → REMEDIATION DETERMINED →
REMEDIATION TESTED → REMEDIATION APPLIED → ORIGINAL FAILURE RESOLVED →
REGRESSION PASSED → RECURRENCE RISK ASSESSED → LEARNING STORED → PREVENTION
ESTABLISHED. The controller sequences and verifies; it applies NOTHING today —
every apply lands via existing routes (I/D/R Hussain from the page, C Claude
Code, G governance). A work order is CLOSED only at the end of the chain;
anything less is OPEN or FALSE-CLOSED. Full auto-apply (B_FULL) is REJECTED:
it breaches the mandate constraint by construction. Provenance: v2.1 §§14, 54;
research grades A/B on file; remediation_authority_sim.py (grade D, seeds
named).

**H38b — DYNAMIC PER-ENTRY AUTHORITY, SHADOW-FIRST (RATIFIED 2026-09-08).**
The designated evolution path, live in shadow from day one: the controller
computes, for EVERY I/D/R work order, what the dynamic policy would have
auto-applied and records the counterfactual outcome per runbook entry —
eligibility (D/R only, deterministic, severity under the cap) gates
APPLICATION, never learning (sim rev 4b: gating learning starved every entry
and collapsed the policy). An entry graduates to live auto-apply only on
CONSECUTIVE shadow vindications — any wrong counterfactual resets the count to
zero (sim rev 4: this consecutive-reset earning is a natural rotten-type
filter; bad fix types never graduate) — and only after (a) the pure-shadow
measuring phase completes, (b) owner page-response latency is MEASURED by
ALIVE over one full phase (the load-bearing prior), and (c) the H12 ladder is
applied to the apply path itself. Demote-fast is permanent: one live auto
failure de-authorises the entry back to shadow re-earn at double the count.
C and I are diagnostic-only in perpetuity. Graduation counts (provisional:
3 to earn, 6 to re-earn, 28-day shadow phase) are priors to be re-ruled from
shadow measurement. Combined-policy sim result: auto-caused wrong fixes
0.5–0.9/24wk in every world tested, worst case −0.7% vs pure orchestrate,
dominating the non-shadow dynamic variant on risk everywhere. Provenance:
Parasuraman–Sheridan–Wickens 2000, Calhoun 2011, Scerri et al. 2002 (grade A);
remediation_authority_sim.py revs 3–4b (grade D, seeds named).

**H39 — FALSE-CLOSURE TEST AND RECURRENCE RISK AT CLOSE.** Closing a work order
requires, beyond the existing full verification: (a) re-run of the original
failing probe on a FRESH seed (H9 applied to closure); (b) where the finding came
from a planted-world class, a re-probe from that class; (c) a recurrence-risk
line — the finding class's control-chart position from H33, written into the
closure record, so a class already trending is never closed quiet. Basis: the
program-repair literature's measured result that fixes passing all tests are
plausible-but-wrong the majority of the time (73–81% on C benchmarks, Qi et al. /
Le et al. / Smith et al., grade A) — "suite green" alone is a weak closure
oracle. The false-closure re-probe lag target is `unmeasured` until step 17's
planted overfitted-fix world measures it.

**H40 — INTERFACE SUFFICIENCY AND MINIMUM INFORMATION.** The nine §19 questions
(request sendable, information sendable, interpretable, response returns,
verifiable, failure detectable, replayable, auditable, safely terminable) become
checker questions on every material joint, asked over the measured dependency
graph — Harmony owns the timing half it already watches, ARCHITECTURE owns the
sufficiency half. The §18 minimum-information principle and §20 boundary test add
two questions: a component reading facts with no declared need is a KNOWLEDGE
BOUNDARY VIOLATION (AMBER, G3); a component lacking a fact its responsibility
requires is an INFORMATION SUFFICIENCY GAP (AMBER, G3). Both are detectable from
lineage records the truth layer already writes — wire, don't duplicate.

**H41 — ESCALATION LEVELS 3 AND 4.** H33's ladder is extended per v2.1 §§40–41:
first occurrence → local fix; recurrence → systemic analysis (H33 today, process
fix); repeated recurrence → ARCHITECTURAL analysis (level 3: the component may be
insufficient, misplaced, overloaded, poorly interfaced — a CAPABILITY-checker
review is opened, G7/G9/G10); persistent recurrence → META-CAPABILITY analysis
(level 4: does the estate lack the capability to fix this class at all — G12).
Rising remediation load in one component (v2.1 §44) triggers level 3 directly.
Escalation thresholds (how many recurrences per level) are `unmeasured` —
provisional values to be proposed from the H33 control charts once they hold
enough history, per §6.4.

**H42 — PREDICTIVE SIGNALS (MEASURING MODE).** The §43 signal set — recurring
failures (have: H33), remediation load (have: H33), bottleneck concentration
(have: constraint finder), dependency growth, interface complexity, unverified
components, knowledge gaps, capability pressure — becomes a PRODUCTIVE/
ARCHITECTURE surface. The four new signals start in measuring mode per H16:
recorded nightly from the two graphs and the inventory, control-charted,
`unmeasured` until each holds its observation floor (the existing n≥20 firm /
n≥6 provisional XmR convention, grade A/B as already ruled). No prediction is
emitted, and none can raise anything above AMBER, until measured. Forward
failure prediction beyond these signals is out of scope for v8 (would need its
own research; queued §6.4).

**H43 — NECESSITY ASSESSMENTS AND DECISION TAXONOMY.** The estate report carries
standing necessity lines for MetaBrain and Remediation Engine (v2.1 §§14–16):
status NOT-CURRENTLY-REQUIRED or FUNCTIONAL-GAP, and where a gap, the exact
missing functions named — never "build X". The evidence rule: a component is
required only when the §26 test passes against the live inventory. Every
CAPABILITY finding carries one §49 decision (keep / fix / adapt / reconfigure /
merge / separate / relocate / connect / shadow / replace / retire / create /
escalate) with what-why-how-next-test — "review required" alone is a malformed
finding and the checker's own Grounded pass rejects it. Any component that does
become justified enters as SHADOW first (§16): observe, analyse, propose — no
authority until earned, which is H12's ladder applied to architecture.

**H44 — ONE-TOUCH RUN AND THE SCORECARD SHAPE.** A single command, RUN FULL
ASSURANCE, executes every checker's light suite plus the CAPABILITY inventory
reconciliation and the known-opportunity trace, and produces one report:
per-checker and per-domain words on top (fine / watch / not graded), per-domain
percentages beneath as reporting only, NO overall number (Ruling 2.1; H19
upheld). The §56 acceptance matrix (twenty tests) is implemented as planted
cases: each test either maps to an existing DoD/planted world (named in the
implementation) or is built in step 22; tests not yet supported report SKIP with
the named dependency, never pass. Degraded mode (§§52–53): a missing capability
never aborts the run — the report states the assurance limitation in plain words
and continues at the strongest available level.

**H45 — GATE ADAPTABILITY (DEFAULT PENDING RULING — see §2.3).** The checker
measures every gate's validity, utility, strictness, false negatives, false
positives, and regime dependence via planted worlds and passed-over
counterfactuals (wiring the existing allocator-counterfactual machinery). It may
recommend hard / soft / weighted / hybrid / regime-conditional / shadow /
removed. Every recommendation is fix class G; evidence parameters stay outside
every envelope; no floor is lowered by the checker, and no gate is weakened to
generate trades. False-negative measurement uses the same counterfactual ledger
the allocator already writes — wire, don't duplicate.

---

## 4. SPEC AMENDMENTS (edit instructions against the v7 YAML)

Each is one act. Order within §4 is the landing order.

4.1 `meta` — version → v8; supersession line; governing-framework line (§1.2);
the two marked corrections (§1.4); checker list gains CAPABILITY (eight).

4.2 `rulings` — append H34–H45 verbatim from §3. H22–H26 remain RESERVED,
untouched.

4.3 `checkers` — new CAPABILITY block: lens description, question set (drawn
from v2.1 §6's sufficiency test — one question id per line, same convention as
the existing bank), cadence (light: inventory reconciliation nightly against the
two graphs; heavy: full sufficiency/overlap/ownership/placement pass quarterly,
plus on-architecture-commit trigger), authority (AMBER-only, H12 path), freeze
scope (none — CAPABILITY findings are never freezes; they are work orders and
owner asks).

4.4 `finding_record` (H27) — two new fields: `gap_class: G0–G12` (H35) and
`decision: <§49 taxonomy>` (H43). Both mandatory for CAPABILITY findings,
optional-but-encouraged elsewhere. Locator, envelope, verification unchanged.

4.5 `work_orders` — closure states per H38's chain; `false_closure_check` and
`recurrence_risk_at_close` per H39. WIP-8 unchanged.

4.6 `question_bank` — new questions: the nine H40 interface questions per
material joint; the two H40 boundary questions; the H42 measuring-mode signals;
the CAPABILITY per-component questions (4.3). Every one wired-or-SKIP per the
existing monitors.py discipline; none may pass unmeasured.

4.7 `runbooks` — three new entries: (i) first-lost-opportunity (symptom: replay
names stage X → checks → cause classes G1–G10 → fix class by class); (ii)
false-closure (symptom: closed order's probe re-fails on fresh seed → C, stop
and investigate — joins the two existing hard stops); (iii) knowledge-boundary
violation (→ G3, fix class C or G by whether the read is code or ruling).

4.8 `simulation_provenance` — add the §6 queue with owed-sim names and seeds
policy (fresh seeds, reproduced on Hussain's machine before ratification of any
provisional value).

4.9 `build_order` — steps 15–22 appended per §5; 1–14 byte-untouched.

4.10 Regenerate `CLAUDE_CODE_HEALTH_CHECKER_BUILD.md` from the v8 build_order
in the same act (the standing two-orderings lesson).

---

## 5. BUILD ORDER — STEPS 15–22 (appended; 1–14 untouched)

Derivation rule, same as rev 3: dependency-ordered, not importance-ordered.
15 precedes 16 and 21 (both consume the inventory); 17 is independent after the
step-3 work-order machine; 22 is last because it packages everything.

15. **CAPABILITY checker skeleton** — inventory derived from the traceability
matrix + glossary + measured graph + spec; the fifteen statuses; G0–G12
classification into the finding record; capability matrix as a report surface;
ownership pass. DoD: a planted orphan (implementation with no requirement) and a
planted two-owner function are both flagged and correctly G-classified.

16. **Known-opportunity replay** — the pipeline tracer over the ten §57 stages,
quantified state per transition, first-lost naming, coverage table. Blocked on
the I-class opportunity list (§7.1) — the block is surfaced as a work order on
day one of this step, per the step-13 precedent. DoD: a planted lost-opportunity
world (synthetic move the pipeline demonstrably drops at a known stage) has its
first-lost stage named correctly.

17. **Remediation Controller v0 (orchestrate-only) + H38b shadow ledger** —
closure state machine, false-closure check (fresh-seed re-probe + planted-class
re-probe), recurrence-risk-at-close from the H33 charts; the shadow ledger
records the would-be auto decision and counterfactual outcome for every I/D/R
order from day one (applies nothing). DoD: a planted overfitted fix (symptom
silenced, fault alive) is caught at the false-closure step and the order
reopens; a planted work-order stream yields a per-entry shadow vindication
record with consecutive-reset counting.

18. **Interface and boundary questions (H40)** — the nine sufficiency questions
per material joint plus the two boundary questions, over the measured graph and
lineage records. DoD: a planted un-auditable crossing and a planted
undeclared-read are both flagged.

19. **Escalation ladder L3/L4 (H41)** — extension of the H33 escalator;
remediation-load trigger. Thresholds provisional, marked, from-charts (§6.4).
DoD: a planted recurring class escalates past process fix to an architectural
review with a G7/G9/G10 classification.

20. **Predictive signals in measuring mode (H42)** — dependency growth,
interface complexity, unverified components, knowledge gaps recorded nightly;
XmR per the existing convention. DoD: baselines accumulating with correct
`unmeasured` labels; nothing above AMBER emitted.

21. **Necessity assessments + decision taxonomy (H43)** — MetaBrain and
Remediation Engine standing lines; §49 decision mandatory on CAPABILITY
findings; malformed-finding rejection wired into the Grounded pass. DoD: report
emits both necessity statuses with evidence lines; a planted "review required"
finding without what-why-how-next-test is rejected.

22. **One-touch + scorecard + acceptance matrix (H44)** — RUN FULL ASSURANCE
command; words-on-top report with reporting-only percentages and no overall
number; the twenty §56 tests as planted cases, each mapped to a DoD or built,
SKIP-with-named-dependency where unsupported; degraded-mode reporting. DoD: one
command produces the full report; all twenty tests runnable or honestly SKIPped.

---

## 6. RESEARCH AND SIMULATION QUEUE (owed before provisional values firm)

6.1 **remediation_authority_sim.py — DONE (2026-09-08, revs 1–4b).** Ruled the
§2.2 question; outcome in H38a/H38b. Script and results bundle ship with this
block; correction record (D1–D3, granularity, earning base) is inside both.
Owed remainder: reproduction on Hussain's machine before the landing act, and
the future graduation ruling once shadow vindication and page latency are
measured (H38b's conditions a–c).

6.2 **fault_localisation_sim** (Direction 1) — spectrum-based fault localisation
and causal attribution over the measured dependency graph, in workordersim-class
worlds; measures misdiagnosis rate of current locators vs SBFL-augmented ones;
confidence line per likely-cause. Research pass owed first (graded, contrary
source), then sim.

6.3 **proposal_quality_sim** (Direction 2) — fix proposals carrying predicted
effect, scored against measured effect at close (Experiment-style prediction
scoring); least-change envelopes; ranking by value ÷ blast radius ÷ effort.
Research pass owed first.

6.4 **threshold calibration** — H41 escalation counts and H42 signal limits
proposed from the live H33/H42 charts once history suffices; until then every
threshold reads `unmeasured` or `provisional, basis named` in every report.

Queue discipline: each item ships as research (graded) → sim in design_sims with
seeds → ruling text → instruction block — complete bundle with manifest.
Provisional values in v8 that lack their sim are marked so in the YAML itself.

---

## 7. FIX-CLASS-I ASKS (inputs only Hussain can provide)

7.1 **Qualifying-move definition + seed list** for known-opportunity replay
(H37): what counts as a move the estate should have caught — asset class, size
in bps, duration, liquidity floor — and an initial list of dated instances.
Surfaced as a work order on day one of step 16.

7.2 **Ruling on H45's embedded default** (§2.3): confirm or amend the
conservative gate-adaptability posture at ratification.

7.3 **Standing from earlier, unchanged**: the ratified milestone formulation for
the goal contract (blocks step 13's content; also feeds §35–36 coverage
reporting), and the H12a false-alarm-floor confirmation.

---

## 8. VERIFICATION REQUIRED FOR THE LANDING ACT

Full set, no exceptions, per the standing rule: every new planted world's test
green; all pinning tests green; dependents' contract tests green; full suite;
raw `git status --short` and `git diff --numstat` pasted per act; ledger
addendum recording the v7→v8 supersession; the regenerated build MD hash-tied to
the YAML's build_order. Failing-test-only verification is forbidden. Nothing in
this block lowers any floor.

--- END OF FOLD-IN INSTRUCTION BLOCK ---
