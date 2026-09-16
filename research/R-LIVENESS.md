# R-LIVENESS — the rebind architecture for "absolutely everything dynamic"

Filed 2026-09-16 under Hussain's full-liveness mandate ("sign what needs signing and
finish it all off in one go... graded research before implementation... break test the
research... if we have a superior proposal, Monte Carlo it and double-check it against
scenarios the research covered... keep everything modular"). Signatures recorded by that
message: CR-025 (SIM marks), CR-026 (strategy series), CR-027 (receipts emit), and the
stated-default path on the cadence store (defer, with the toggle saying why).

## The question

A 576KB single-file SPA renders ~30 fixture constants instead of the live L on the worst
pages, and overwrites two live keys at load. What ARCHITECTURE rebinds it so that every
surface is live/honest-gated/ruled-static — modularly, testably, without a rewrite?

## Alternatives (four), sources tiered inline

- **A1 · Scattered in-place edits** — patch each of ~40 render sites to read L directly.
  Evidence against: the render sites expect the fixture SHAPES (STR73's nested
  exam/trust/stress objects; RCP's id/st fields) — 40 shape adaptations inline means 40
  places to get one field wrong, and the truth harness's own docstring concedes 0% deep-
  lie coverage [S1: scripts/check_invariants.py docstring, read in-repo]. Rejected.
- **A2 · Separate adapter file injected by the bridge** — precedent exists and works:
  `bridge/liveness_overlay.js` is injected, never part of ui/ [S1: bridge/serve.py +
  overlay source, read in-repo]. Evidence against, found by breaking the idea: (i) the
  CONTRACT is extracted from ui/apex_v107.html — L keys consumed only in an injected
  file are invisible to `scripts/extract_contract.py`, so the new keys (receipts,
  series) would never enter the schema and check_contract would refuse the emit
  [S1: extractor behaviour verified this session — schema regenerated from the UI file
  alone]; (ii) the fragility spike proved the single-file property is load-bearing
  (offline-openable, sweep assumptions) [S1: addendum 280]. Rejected for key-consuming
  code; the overlay stays the right home for meta-chrome only.
- **A3 · Full render rewrite to read L natively** — correct end-state, weeks of surgery,
  maximal regression surface under a one-shot mandate; the five gates' pixel baselines
  would churn wholesale and reviewability dies. Rejected as this act (remains the
  long-term direction the adapter makes cheap).
- **A4 · ONE delimited in-file adapter module (chosen)** — a single contiguous block
  inside apex_v107.html between machine-findable markers
  (`/*==LIVE-ADAPTER==*/ ... /*==/LIVE-ADAPTER==*/`): pure functions L → legacy shapes
  (STR73 rows, registry, pending list, crew statuses, ops history, joint parse), called
  from `pullL`'s tick so every projection refreshes with the merge; fixture constants
  deleted or demoted to empty seeds. Modular BY STRUCTURE (one block, named pure
  functions, no render code inside), extractor-visible (new-key reads live in the block,
  in the file), and — the improvisation this mandate asked for — **testable outside the
  browser**: the MC harness extracts the block by its markers and runs the same bytes in
  Node. One source, zero copies, no drift (the R-002 lesson applied to JS)
  [S1: R-002 history, CLAUDE.md cost section].

## Break-test of A4 (lie / die / drift) — before building

- **Lie**: an adapter maps the wrong L field into a legacy slot (plausible wrong value —
  the deep-lie class nothing currently catches). Catch built FOR this: the MC harness's
  trace property (below) — every scalar in adapter output must equal some scalar
  reachable in the input L or a declared constant; a hardcoded or cross-wired value
  fails N seeded trials.
- **Die**: L key absent (dead store, young estate) → adapter must yield the HONEST-GATED
  shape, never throw mid-render (a throw kills the whole template literal — observed
  behaviour class) and never return fixture. MC absence trials enumerate every key
  deleted one at a time.
- **Drift**: the UI file is edited later and the markers or shapes rot. Catch: the MC
  harness lives in verify/ and runs in gate 3's session habit; a marker missing or a
  shape mismatch fails loudly. Residual stated: nothing forces a future editor to route
  new fixtures through the adapter — the differential (re-run per session) is the
  standing tripwire for that.

## The Monte Carlo, designed before implementation

Harness: `verify/research/mc_adapter.js` (seed 20260916, N=300 per property).
1. **Trace property**: generate N random L documents (schema-shaped, seeded values);
   run every adapter; walk every output scalar; assert it appears among input scalars,
   declared constants, or derived joins (whitelist per adapter, stated in code).
2. **Absence honesty**: for each of the consumed keys × N/10 trials, delete the key;
   assert gated shape, no throw, no fixture value in output.
3. **Mutation sensitivity** (the differential's property, pre-implementation): mutate
   every digit in L; assert every adapter output changes wherever its source changed —
   an output insensitive to its own source's mutation is a rebind that silently failed.
Results (method, seed, N, violations) go in the session report; a first clean run is
reported with suspicion per the V-gate rule and answered by planting one deliberate
cross-wire and watching the harness catch it.

## Scenario cross-check — does A4 cover what the research covered?

The audit's finding matrix (research/UI_LIVENESS_AUDIT.md, G1-G7 + per-page): G5
overwrites → Phase 0 deletions (adapter-independent); G1 header bug → skeleton fix
(outside adapter, listed); G6 motion → rebind (crew feed adapter) + CR-025 SIM marks
(chart/book, seeded path already scaffolded by APEX_SEED); G7 half-real sign → adapter
uses the bridge's OWN response id (the only honest receipt); G3 dot blindness →
page-keys regeneration (design data, signed); dead controls (vopen, LINES/BARS, canvas
click, pulse label) → each is a named fix OUTSIDE the adapter — the adapter pattern does
NOT cover dead event handlers, and saying so here is the double-check this mandate
demanded: five items ride alongside the architecture, not inside it.

## Verdict

A4 + Phase-0 deletions + five named non-adapter fixes + two contract additions
(CR-026 series, CR-027 receipts — signed) + CR-025 applied. Implement only after
mc_adapter.js exists and its planted-defect run catches the plant.
