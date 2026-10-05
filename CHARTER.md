# APEX WIRING CHARTER · v1
The constitution for folding the AMOS/APEX backend into the v71 UI.
Owner and only signature on contract changes: Hussain. Implementer: Claude Code. Design authority: the claude.ai project (this charter is its delegate in the repo).

## The laws
1. **One truth.** The UI never computes truth. Every fact it shows arrives through `/l.json`, emitted by the backend's `render_pages` step each tick. The page re-projects; it never re-derives. *(Amended 2026-09-18, CR-029 signed: ONE read-only, local-only exception - `GET /vault/<note>.md` returns a governance note VERBATIM for display; it is never parsed into a fact, never cached in `L`, never written.)*
2. **The contract is read-only during implementation.** `contract/` may be *proposed against*, never edited mid-task. A schema change is a versioned event signed by Hussain — file a `contract/changes/CR-###.md`, stop, and wait. (Enforced by hook — see `settings.example.json`.)
3. **Fields ship versioned, never renamed silently.** `L.meta.contract_version` accompanies every emit. The UI and validator check it.
4. **Word-formulas must be computable.** Any signage word the UI derives (counts, dates, states) must be derivable from emitted fields alone. If a word needs a fact, the fact is a field.
5. **SPEC SILENT blocks here too.** If a section's meaning is ambiguous and the charter doesn't say, do not assume — file the question in `contract/changes/` and move to the next section.
6. **Inputs are attribution records.** `POST /input` appends to an append-only JSONL ledger. Nothing is ever rewritten; corrections are reversal records citing the original id.
7. **Local-only.** The bridge binds 127.0.0.1. No vendor calls, no telemetry, from bridge or page.
8. **Permission is derived, never displayed-into-existence.** Tradability follows class admission and
   the live screen (CA-001, CA-002). Visibility on a board is not permission; a refused row must have
   no order path in any view.
9. **Standing authority is bounded or refused.** A recurring plan is signed once against a cap, a
   count and an expiry; each execution re-screens and files its own receipt; any failure pauses it and
   asks (CR-006). Open-ended standing authority is refused outright.
10. **A learning event must show what changed.** Evidence, named downstream effect, receipt — or it is
    not emitted (CR-007). A learner that cannot show what changed has only moved.
11. **Synthetic is always marked.** Every unwitnessed value carries its [SIM] flag to the UI; VERIFIED
    originates only from venue confirmation.

## Definition of done — per L section
A section is DONE when, and only when:
- the emitter writes it into `state/L.json` atomically (temp file + rename) each tick;
- `python scripts/check_contract.py` passes (schema + completeness);
- the UI renders it with the bridge running (spot-check the owning chapter);
- `node scripts/sweep.js` is green (a red sweep blocks the section like a red schema);
- the worksheet row is updated: actual source filled, status `exists` or `derivable`.
`missing` and `wrong-shape` rows are never "fixed" by bending the schema — they become CRs.

**The five gates (CR-022, SIGNED 2026-09-15 — method rewrite applied; superseded history
kept per append-only):** gate 1 `node scripts/sweep.js` · gate 2 `node scripts/charter_audit.js`
· gate 3 `python scripts/check_contract.py` + the backend chaos drill · gate 4
`cd verify && npx playwright test gate4.spec.js` · gate 5
`cd verify && npx playwright test gate5_dead.spec.js`. *(Gate 4's superseded forms, kept:
`chrome --headless=new --virtual-time-budget=8000 --dump-dom` grep, then
`node scripts/chrome_verify.js` — the CDP script stays on disk as the zero-dependency
fallback.)* Baseline updates are a signature event; masks carry reasons in
`verify/MASKS.md`; `retries: 0`, `maxDiffPixels: 0`; Playwright is the ruled packages
exception, `verify/` only.

## Roles
- **Claude Code**: extractor, bridge, validator, emitters, worksheet + orphan register, tests. Uses plan mode for all mapping sessions; a fresh-context subagent reviews each section's diff against this charter before it counts as done.
- **claude.ai (design side)**: rules on CRs, updates schema + fixture + UI on accepted changes, designs surfaces for triaged orphans.
- **Hussain**: signs CRs, sets tick cadence, answers SPEC-SILENT questions. Nothing else is asked of him.

## Amendments already on file (read before proposing one)
- **CA-001** · leverage is the hard line, not spot-only; the universe widens by class admission.
- **CA-002** · shorting refused permanently; unleveraged derivatives admissible only on Sharia
  approval of the class itself.
- CR-001 components registry · CR-002 strategy metrics · CR-003 positions/orders/fills ·
  CR-004 universe · CR-005 screen verdicts · CR-006 schedules (bounded authorisation) ·
  CR-007 learned (learning events) · CR-008 drift (spec↔code survey) · **CR-019 envelopes carry their
  basis (open | gated | not-viable)** · CR-015 lq answered and closed, no schema change.
  Contract is at **1.12.0** *(2026-09-22: CR-031…CR-045 signed as a batch — eleven new top-level keys, nine of them REQUIRED because each of those CRs promised the key is always emitted with a stated absence; `stopouts` and `lessons` are properties only, measured: their builders omit when their store is absent. 1.11.0 on 2026-09-18: CR-028 stage enum, CR-029 vault, CR-030 inputs/hash/asOf; 1.10.0 on 2026-09-16: CR-026 series + CR-027 receipts)*.
- **SIGNED (Hussain, in session, 2026-09-14 — "sign what needs signing"; contract shapes
  unchanged, backend work authorised):** CR-009 money · CR-010 schedules source · CR-011 appgrid ·
  CR-012 cal · CR-013 inbox · CR-014 alloc · CR-016 orders · CR-017 fills · CR-018 learned source ·
  CR-020 recon. **CR-021 kk answered by owner adoption** (the K-table reading; provisional against
  the design side).
- **CR-022 SIGNED, CR-023 SIGNED** (2026-09-15, GAP CLOSURE order): the Playwright
  method rewrite (five gates, applied above) and the bounded oracle-repair mandate +
  staleness ruling (LIVE/STALE/DEAD/INTEGRITY posture from emitted meta.seq/
  emitted_at/cadence_s; CR-023 carries a reconstruction notice — the canonical chat
  text wins if it differs).
- **CR-024 SIGNED, CR-025 SIGNED** (2026-09-15) — page vitals (status.vitals, PerformanceObserver + black-box buffer, lineage page-measured) and the seeded test-mode PRNG that unmasks the tape/status/L2 pixels + in-surface [SIM]. Both await Hussain's signature; nothing built behind them.
- **CR-028, CR-029, CR-030 SIGNED** (2026-09-18, in session, OneClick addendum 314; proposed the same day; research/R-RULINGS.md) - the tester stage vocabulary as the fixture enum (E5), the `vault` key (ruling B1: the constitution renders the vault), and `inputs` + `receipts.recent[].hash` + one-date `asOf` (B-070, A2, A11). Emitter side built and tested in OneClick; the fixture and worksheet wait for the signature.
- **CR-031 SIGNED 2026-09-22, CR-032 SIGNED 2026-09-22** (batch) (2026-09-19, charter UI track, build order C1; research/R-C1-executor.md) - `runs`, the ops executor's server-owned command states (MX-04: envelope via POST /input, lifecycle queued/executing/executed/verified/failed/expired, VERIFIED only on a witnessed artefact plus a chain receipt; emitter, loop and MC gate built in OneClick), and bridge-assigned input ids with the page posting the schema record (A12/B-073; B-074: every page signature had been refused 422). Fixture untouched until signed.
- **CR-033 SIGNED 2026-09-22** (batch) (2026-09-19, same session, build order B-036; research/R-B036-plan.md) - `plan`: the signed plan as a bounded standing authorisation (law 9: expiry required, bounds owned by the reader, revocable by a reversal citing the id) read back from the ledger; caps and the certain road computed server-side. Fixture untouched until signed.
- **CR-034 SIGNED 2026-09-22** (batch) (2026-09-19, same session, build order A3b; research/R-A3b-stopout.md) - `stopouts`: the per-strategy R-CL-16 stop-out distance per paper leg (the ruled calculator, worse-of per R-CL-19; two floors stated as unmeasured; every live leg unmeasured today). Fixture untouched until signed.
- **CR-035 SIGNED 2026-09-22** (batch) (2026-09-19, same session, build order D2; B-025/B-046/B-052) - `lessons`: the forward lessons ledger keyed by strategy id; the page's per-record LEARN controls open the record's own material and state the absence where no lesson is keyed. Fixture untouched until signed.
- **CR-036 SIGNED 2026-09-22** (batch) (2026-09-19, same session, build order C5; B-013; research/R-C5C6-crew.md) - `probes`: the nightly harness receipts folded per crew per lens by the health estate's own rule (minimum; newest run day only); a RED anywhere turns the lens down, skips alone are not graded, an absent ledger omits the key. MC gate scripts/mc_crew_probes.py.
- **CR-037 SIGNED 2026-09-22** (batch) (2026-09-19, same session, build order C6; B-027; research/R-C5C6-crew.md) - `posts`: one post per crew from that crew's own ledger, the newest row, its stamp verbatim; crews whose ledger is absent are listed, never filled in.
- **CR-038 SIGNED 2026-09-22** (batch) (2026-09-19, same session; B-078) - FIXTURE change: the four `learned` rows take the live shape (ISO stamp, loop name, a placeholder receipt id that cannot read as signed); the page-side copy of these rows was deleted the same day and the reader ages a row from its own stamp against `meta.emitted_at`.
- **CR-039 SIGNED 2026-09-22** (batch) (2026-09-19, same session, build order C2; B-029/B-050/B-030; research/R-C2-check-runner.md) - `probes.components` (the crew's spec components with the estate's own word) and command envelope `args` bounded by the executor's own rules; CMD-007 runs the health checker's own monitors for one component, CMD-008 runs the tests that import one module; the page stages, the signature files, nothing claims a pass.
- **CR-040 SIGNED 2026-09-22** (batch) (2026-09-19, same session, build order C11; B-022/B-023) - `inboxState`: the inbox's read / saved / archived marks as signed preference records on the ledger (kind inbox_state), folded newest-per-key; the page reads the fold first and keeps its device memory only until the ledger echoes. MC gate scripts/mc_inbox_state.py.
- **CR-041 SIGNED 2026-09-22** (batch) (2026-09-19, fifth session, build order C3; B-053; research/R-C3-learner-cards.md) - `learnerCards`: the learner report cards as a fold of the H32 receipts the health estate already files - per learner the newest heavy day, five answers with an explicit UNMEASURED state, the estate's own word; `learners` (CR-015) is derived from the same fold. The creation analyzer now names all five of its questions and grades the R-CL-14 tier budget for discipline and improvement from its own plan ledger. MC gate scripts/mc_learner_cards.py.
- **CR-042 SIGNED 2026-09-22** (batch) (2026-09-19, fifth session, build order C9; B-060 item 2; research/R-C9-failure-learning.md) - `failureLearning`: what each loop DID with its failures, one line per mechanism from its own record (failed, response, effect) with a status that is learned only where the effect is measured; the curated `remedy` / `effects` rows are untouched. MC gate scripts/mc_failure_learning.py.
- **CR-043 SIGNED 2026-09-22** (batch) (2026-09-20, sixth session, build order C10; B-014's residual; research/R-C10-crew-activity.md) - `crewActivity`: the crew page's activity from the crews' own ledgers - per crew three figures, the newest rows of its own ledger (stamp verbatim, the ledger's repeat count) and rows per day over the eight days ending at that STORE's newest day, each with its source file; the incident (the harness ledger's newest AMBER/RED WATCH receipt), the drill (its newest drill receipt; no store records a timing, none is printed), the quarantine (the authority ladder's rungs) and the two ruled dated boundaries. The page draws it and assigns nothing. MC gate scripts/mc_crew_activity.py.
- **CR-044 SIGNED 2026-09-22** (batch) (2026-09-20, sixth session, build order F3 / Q2; B-031; research/R-Q2-part-coverage.md) - `partCoverage`: how many of the registry's parts the health estate measures - tested (a test imports it), named (an exact implementation ref of a capability-matrix row the CAPABILITY checker grades), receipted (a module-keyed receipt on the ledger's newest day) - per crew, with the first unnamed parts by name; an absent record reads null, never 0; the page prints and grades nothing. MC gate scripts/mc_part_coverage.py.
- **CR-045 SIGNED 2026-09-22** (batch) (2026-09-20, sixth session, build order F7; research/R-F7-cmd009.md) - CMD-009 `run.learners`: the learner measurement from the run room - the executor map gains one arg-less row running scripts/run_learner_measurement.py for today (witness: the summary file); the parts page's learners shelf STAGES it, the signature is the act, the last run renders from runs.recent; the four analyzers' receipts land marked manual and the cards fold them at the next emit. No live POST proof until F10 (the stale listener on 8787).
- **CR-046 PROPOSED** (2026-09-22, seventh session, build order F23's remaining gap; research/R-F23-metric-gate.md) - `metrics.trades` and `metrics.fit` admit the reliability mark: both are typed number, required inside `metrics`, and the block forbids additional properties, so the R-A1 gate cannot reach them and an unreliable strategy still publishes a trade count and a fitness score from the same distrusted replay. The other seven fields are gated already; this is what the contract must say before the last two can be.
- **CR-047 PROPOSED** (2026-09-22, seventh session, build order F8; ruled by Hussain the same day) - retire `remedy` and `effects`: two keys of hand-typed text that answer 'what changed after a failure?' and cannot move with the data, now that CR-042's `failureLearning` answers the same question from eight mechanisms' own records. Removal from the schema, both fixtures and the emitter; the render sites read the measured line.
- **CR-048 PROPOSED** (2026-09-22, seventh session, build order F15; research in the CR itself) - a task row carries its SUBJECT, not only a sentence about it: optional `id`, `class` and `src` on each `tasks` item. The composer already holds the work order id, the finding id, the runbook fix class, the closure state and the two store paths, and flattens all of them into prose because the item admits no field for them. The argument is the signature: gDo() signs `g.do`, so the chain records an English sentence and nothing can join a signature back to the work order it settles.
- **CR-049 RULED 2026-10-05 (delegated)** (2026-10-04, ninth session; research in the CR itself) - **two LAWS have identity checks that never evaluate, and the gate reports GREEN.** Measured on the live L: four of eleven identities did not evaluate, and the contract's own declarations split them - `I1-cash-equity` (law 1) is declared N/A-BY-SHAPE with no key to check in this contract version, while `I3-learned-complete` (law 10), `I4-universe-screen` (law 8) and `I5-schedules-bounded` (CR-006's standing-authority bound) guard keys the contract DECLARES and the emitter did not carry. `universe` is designed in `design/apex_design.yaml` and absent from the 72 emitted keys; `contract/GAPS.md` G-02 records it fixture-fed and BLOCKED on ruling 2, but the CONSEQUENCE - that law 8's check has never run - was not recorded. The reporting half is built and break-tested; what a gate should DO when a law cannot be evaluated is the ruling sought, with three options, because option C would couple `check_contract` to a blocked ruling.


## Backend obligations carried by the spec, not by any field
These are `st: "spec"` rows in `#apex-spec`. They have no L field, so a section-by-section wiring pass
will never encounter them — which is exactly why they are listed here. None may be quietly skipped;
each is either implemented or filed as a CR with a date.

- **MX-07 · Hash-chained receipts + passkey signatures (S2).** `state/inputs.jsonl` gains `prev_hash`
  and `hash`; signatures move from an assumed identity to a passkey. Recovery ceremony documented,
  no backdoor. Until this lands, every receipt is *attributable but not tamper-evident* — say so.
- **MX-08 · Server-enforced envelope and kill (S4).** The envelope and the kill switch must hold in
  the backend, not only on the ticket; plus an out-of-band venue kill path, drilled quarterly. A
  UI-side envelope is a suggestion, and law 8 forbids suggestions standing in for permission.
- **MX-09 · Push channel (S1.5).** The machine must be able to reach an absent human: a verdict
  matures, an envelope breaches, a plan pauses. Check-in windows are the seed; without this the
  system is silent precisely when it most needs you.
- **MX-10 · Three-witness feeds and provenance diversity (S3).** Until feeds are witnessed, every
  price, mark, depth and volume stays `[SIM]` (law 11). Volume (B2) is the first to land.
- **MX-20 · Instrument-class admission (CA-001/CA-002).** Per class: venue adapter, three witnesses,
  kill path, Sharia screen on the class itself, signed CR. `tradable` is derived from this and from
  nothing else (law 8).

Each carries a stage marker (S1.5, S2, S3, S4). Claude Code does not implement these during section
wiring; it reports, in each session summary, whether the section it just wired depends on one.

## Change control
`contract/changes/CR-###.md`: what field/section, current contract shape, proposed shape, reason, blast radius (which chapters read it). Status: PROPOSED → SIGNED (Hussain) → APPLIED (design side bumps `contract_version`, updates schema+fixture+UI) → WIRED (emitter updated). No other path exists.

## Build order (updated for contract 1.7.0)
1. Extractor + bridge + validator green against the golden fixture (no backend yet).
2. **Home**: money · status · goal · tasks · changes · heartbeats · alive · asOf · tick.
3. **Crew & parts**: components (50-row registry) · checkers · joints · harmony · learners · lq ·
   attest · authority. Then `learned` — but only once its emission rule (law 10) is implemented.
4. **Work**: workorders · wip · runbooks · escal.
5. **Trade**: envelopes · appgrid · positions · orders · fills · compliance. `schedules` last in this
   group, because law 9 is a backend behaviour, not a field.
6. **Strategies**: strategies (nested records + metrics) · trials · verdicts · sched · stress · tiers.
7. **Markets**: universe (with derived `tradable` per law 8) · targeting · buckets · fabric · edge.
8. The rest, fan-out: recon · cal · effects · dataNeeds · remedy · kk · nearmiss · analytics · inbox.

## Session run order (prompts in FIRST_SESSIONS.md)
S1 plan-mode: repo survey → fill WORKSHEET.md + ORPHANS.md (no code).
S2: implement extractor per scripts/extract_contract.spec.md → schema + fixture; implement bridge + validator; all green on fixture alone.
S3+: one section per task, definition-of-done above, subagent review, commit per section.

## Open decisions (Hussain — answer in this file, then commit)
- D1 · Repo layout: `ui/` inside the backend repo (default) or sibling repo? → **Sibling repo — charter
  beside the backend; two append-only regimes stay separate.** (Hussain, 2026-09-11)
- D2 · "Each tick" means: per bar close / per loop pass / fixed interval (e.g. 60s)? → **Loop-pass (one
  emit per tester cycle, hourly today) PLUS an immediate emit on any bus event — kill.engaged,
  envelope.breach, receipt.filed, correction.filed, verdict.matured, run.\*. Hourly alone would break
  the ≤2s material-transition acceptance line.** (Hussain, 2026-09-11)
- D3 · Existing per-cycle emit file to shape L around (path), or render_pages is net-new? →
  **render_pages attaches at loop_tester.one_cycle; the per-cycle row dict is the seed. Net-new as an
  emitter, not as a collection point.** (Hussain, 2026-09-11)
