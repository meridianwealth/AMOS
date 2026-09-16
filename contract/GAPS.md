# GAPS.md — the measured gap register (Task 0, Builder Track)

Measured 2026-09-16 against: `contract/backend_map.yaml` (Session-0 read, commit b0ee305 —
its missing/wrong-shape counts are HISTORY: every one of those keys has since been emitted,
see WORKSHEET.md statuses), `contract/WORKSHEET.md` (current, all 58 keys exists/derivable),
`SECTION_SOURCES` in `adaptive_apex/reporting/l_emitter.py` (backend repo), the MX queue in
`design/apex_design.yaml` (coverage block), and — **substitution, on record**: the "Phase 6
static table" named by the track order was not found anywhere in this repo; in its place the
measured lie-injection differential of 2026-09-16 (backend ledger addendum 282: two bridges,
control vs fully-digit-mutated L, every page diffed) supplies the static/dynamic evidence.

Append-only. A closed gap keeps its row; status lines are dated and added beneath, never
edited away.

| Gap | Design provision | What exists today (verified in-repo) | What must be built | Blocking ruling | Tier |
|---|---|---|---|---|---|
| G-01 | metrics join at judge/backtest boundary → `strategies`, databank, dossiers, F28, graveyard | **Largely closed 2026-09-14** (backend addendum 277): `data/tester/strategy_metrics.json` measured by `scripts/measure_strategy_metrics.py`, ten metrics, R1 basis in-store; worksheet row `strategies: exists/live` | Remaining: dossier `exam` (null) + `verdicts` ([]) wait on their stores (verdict-maturation store absent — see G-08 family); UI databank still binds STR73 fixture (oracle patch, ruling 5's desk) | none for the remainder | 1 |
| G-02 | market-cap for `universe.cap` | `cap` [SIM]; universe key itself fixture-fed (the one non-live key of 58) | feed or nullable-cap CR, per ruling | **BLOCKED — ruling 2 (nullable vs feed)** | 1 |
| G-03 | MX-07 hash-chained receipts + passkey signatures → real `fills.rcp`, opens `learned` | fills emitted with `rcp` disclosing "MX-07 pending + venue id"; `learned` live and empty by law 10; prior art: `data/health/append_only_snapshots.json` (per-file length+sha256 guard — a tamper CHECK, not a chain); replay finding on record: inputs ledger has no integrity scan on READ | hash chain (prev_hash, hash) on a receipts store; signature layer per R-G03; integrity-scan-on-read for `state/inputs.jsonl` | R-G03 record → chat (receipts = full R-gate ruling) | 2 |
| G-04 | MX-10 three-witness price feeds | every market value single-witness EODHD, ships [SIM]; IBKR transport exists but `get_order_status` field bug (#40) breaks VERIFIED-from-venue | witness diversity + provenance; VERIFIED only from venue | none stated; #40 fix is a prerequisite | 2 |
| G-05 | MX-08 quarterly kill drill | **Partially exists**: `data/kill_switch.json` + `adaptive_apex/runtime/kill_conditions.py` (conditions + firing monitor, open item #18) are real; what has no mechanism is the QUARTERLY DRILL harness | scheduled drill that exercises the kill path and files receipts (pair with G-09) | none | 2 |
| G-06 | MX-09 push channel | nothing | push mechanism | **BLOCKED — ruling 4 (one-surface tripwire)** | 2 |
| G-07 | MX-20 class-admission object | **Partially exists**: class-scoped authority sign-off (`data/compliance/authority_signoff.json`), delegated admissions (backend addendum 229, fail-closed), Group A/B screening, access door | the typed per-class admission OBJECT bundling venue adapter + three witnesses + kill path + signed CR (MX-20: "no open questions remain") | none | 2 |
| G-08 | slot table → `sched` | worksheet: "honest empty — no slot store" | slot store + E×W×D÷F scheduler emit | none | 3 |
| G-09 | adversarial-run store → `stress` | worksheet: "honest empty — no adversarial store"; design sims exist as documents (`adaptive_apex/research/design_sims/`) but no run STORE | adversarial-run store; pair with G-05 drill | none | 3 |
| G-10 | dossier process → `compliance.pending` | **Five dossier DOCUMENTS exist** (`data/compliance/dossiers/{spot_crypto,spot_equity,physical_metal,sukuk_fund,screened_fund}.md`); no pending-queue process | the process: pending queue with states, emitting `compliance.pending` | none | 3 |
| G-11 | real reconciler (positions vs venue, cash vs ledger) | count-only; `recon` emits five honest strings (CR-020); prerequisites broken: decisions.jsonl no stable ids / trade_id collisions (#30), order-status field bug (#40) | reconciler engine; #30/#40 fixes come first | none, but #30/#40 are named prerequisites | 3 |
| G-12 | corp-actions + backup ownership | **Half-stale**: `adaptive_apex/runtime/corporate_actions.py` EXISTS (attribution engine, built 2026-08-07, M14 tranche 3 — attributes, deliberately does not adjust); capability_matrix has NO owner row for it (verified: zero 'corp' matches) | assign owner component; build the backup-ownership half; wire attribution into the emit | none | 3 |
| G-13 | appgrid wake | external (B1 purchase); `appgrid` gated-empty per MX-12 | track only | n/a | 3 |
| G-14 | live order routing + screen-on-touch at order moment | pipeline screen-on-touch real (C-2.1); live path has one governance-clean fill ever | order-moment screen + routing | **Tier 4: explicit chat go per gap** | 4 |
| G-15 | bounded recurring executor (CR-006) | no plan object (worksheet: schedules honest-empty; "cap+count+expiry+pause is net-new") | the executor per CR-006 | **Tier 4: explicit chat go** | 4 |
| G-16 | market data feeds ×4 classes + tick/redraw proof | EODHD (single witness) + IBKR transport; **commodities deliberately BLOCKED** (backend ledger) — the matrix is 3 classes without a ruling | feeds + witness diversity + tick proof | **Tier 4: explicit chat go**; commodities ruling | 4 |
| G-17 | heartbeat/`asof` per section | page-level staleness posture SHIPS (gate 5 STALE test green); **"unfixmes gate 5" is STALE — gate 5 was un-fixme'd in Phase 0** (CR-023 executed, addendum 280; today gate 5 runs 3/3, the fixme that exists is gate 4's strategies test) | per-section asof emission once the staleness shape is ruled | **BLOCKED — ruling 1 (staleness shape)** | 5 |
| G-18 | recurring drift-survey feeding `drift.surveyed` | one-shot survey: layer_map mtime + 6 complete chains emitted | the recurring survey process | none | 5 |
| G-19 | seeded test mode + in-surface [SIM] for tape/status/L2 | **CR-025 PROPOSED on file** (mulberry32 + [SIM]), unsigned | apply on signature | **BLOCKED — ruling 3 / CR-025 signature** | 5 |

## Task 0 disagreement list (register vs repo — the deliverable)

1. **G-01 is largely closed.** The register sells it as a Tier-1 static; the metrics join
   landed 2026-09-14 (strategy_metrics.json, ten measured metrics). What genuinely remains is
   the verdict/exam stores and the STR73 rebind — the latter already on the ruling list (5).
2. **G-05 overstates the absence.** Kill switch + kill-conditions monitor exist in the backend
   (`runtime/kill_conditions.py`, item #18). The missing thing is only the quarterly drill
   harness.
3. **G-07 overstates the absence.** Class-scoped sign-off, delegated admissions (fail-closed)
   and Group A/B screening exist; the gap is the typed admission object, not "machinery".
4. **G-10:** five ruled dossier documents exist on disk; the gap is the process/queue only.
5. **G-12 is half-stale.** The corp-actions ATTRIBUTION engine exists since 2026-08-07; what
   is missing is an owner (capability matrix: no row) and the backup-ownership half.
6. **G-17's "unfixmes gate 5" already happened** (Phase 0, CR-023). Gate 5 is 3/3 green today.
   The staleness ruling remains genuinely open — but its payoff claim is stale.
7. **G-11's real blockers are named defects** #30 (no stable decision ids, colliding
   trade_ids) and #40 (order-status field bug) in the backend repo — the register should carry
   them as prerequisites, or the reconciler will be built on sand.
8. **Register omissions** (same desk, not in any G-row): gate 4's live fixme ("strategies
   RENDER live rows", STR73); and the 2026-09-16 differential findings — ops/const/shadow/chart
   render fixture content with NO liveness dot (no L key → overlay draws nothing), the
   every-page masthead states a fixture receipt count and "EVERY FIGURE SIGNED", and static
   current-state remnants sit inside gaps/rules/parts/crew. All view-side; all misleading in
   exactly the way the dots exist to prevent.
9. **"Phase 6 static table" does not exist in this repo** — substituted (on record, above) by
   the measured differential. If the design side holds that table, send it over and this file
   gets a dated reconciliation pass.
10. **backend_map.yaml is a stale input for gap-finding**: its 6 missing + 4 wrong-shape keys
    all read `exists` in the worksheet today. GAPS.md therefore leans on the worksheet + the
    emitter's own SECTION_SOURCES as the current truth, with backend_map as provenance.

## Status appends (2026-09-16, Builder Track one-shot — rows above unchanged, per append-only)

- **G-03 · PHASE A BUILT.** `adaptive_apex/reporting/receipts.py` (SHA-256 chain, postures
  EMPTY/VALID/TAMPERED/TORN, append-refuses-broken-chain), `scripts/receipt_events.py`
  (idempotent chainer, wired into the tester cycle before each emit), 7 real fills chained,
  `fills.rcp` now carries real chained receipt ids with `unsigned` stated; `learned` reads
  lesson receipts through the CR-007 gate (0 qualify today — no REAL lesson names a
  response_route — the entrance is real, the emptiness is true); bridge POST /input refuses
  appends onto a torn inputs ledger (the owed MX-07 replay finding, closed). V-gate found and
  killed a real defect: `signed` was outside the hashed material. Phase B (passkey) awaits
  the R-G03 chat ruling — questions unchanged.
- **G-05 · BUILT AND EXERCISED.** `scripts/run_kill_drill.py` — shadow default, `--live` is
  the operator's quarterly act; first drill PASS on all four legs (fire, latch, refuse,
  release-record), receipted `rcp:35e067b89d19`; rides the nightly with a 90-day gate.
- **G-08 · WIRED, not built** — the register's premise was stale: `testing/scheduler.py`
  already implements T-R16. `sched` now projects allocation batches from telemetry; while
  none exists it states why (envelope ruled, no trigger yet); absent store omits the key.
- **G-09 · BUILT.** `data/health/adversarial_runs.jsonl`, projected by `stress` with receipt
  ids; chaos coverage came free via SECTION_SOURCES and caught two real defects on first
  contact (dead-vs-empty conflation; the estate-wide `_tail_jsonl` first-row loss).
- **G-10 · BUILT.** `compliance.pending` DERIVED: 5 dossiers on disk × 3 signed + 1 owed
  (currency-pair forex, the sign-off's own named gap) → pending 3, each named in the emit.
- **G-11 · ENGINE BUILT.** `runtime/reconciler.py` — typed per-identity verdicts + cash leg
  + UNIDENTIFIABLE for id-less rows; MC V-gate (seed 20260916, N=300) clean; venue legs
  unexercised (Stage 1, no live session); relationship to the pre-existing unwired
  `runtime/reconcile.py` (remediation engine, #12/#14) stated in the module docstring.
- **G-12 · DATED WORK ORDER** WO-2026-09-16-BT-G12 (owner assignment + backup-ownership
  half); the register's premise half-stale — the attribution engine has existed since
  2026-08-07; the recon emit now says so instead of "no owner, nothing exists".
- **G-04 · SPLIT.** Buildable half BUILT: `data_vendors/witnesses.py` declares per-class
  witness coverage (crypto 2/3, equity 1/3, fx 1/3, commodity 0 by ruling) without
  upgrading any mark. Feed half: NAMED RESEARCH REQUEST WO-2026-09-16-BT-G04 (vendor terms
  live behind operator accounts — R-gate rule 7).
- **G-07 · OBJECT BUILT.** `compliance/admission.py` — MX-20's five conditions typed per
  class, fail-closed, every condition carrying its basis; NOTHING is admitted today
  (condition 5, the signed CR, is unmet everywhere by construction — the signature is
  Hussain's). Enumerated in tests.
- **G-18 · BUILT.** `scripts/run_drift_survey.py` — recurring walk via the nightly,
  history in `data/health/drift_surveys.jsonl`, `drift.surveyed` reads the newest walk;
  broken chains recorded with the missing path named, never dropped.
- **G-17, G-02, G-19, G-06 · UNCHANGED — BLOCKED on rulings 1/2/3/4** (G-19 = CR-025
  signature). **G-13 · tracked** (external B1). **G-14/G-15/G-16 · NOT TOUCHED** — Tier 4
  requires an explicit per-gap go this order does not contain.
