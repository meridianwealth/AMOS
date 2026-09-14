# Orphan register · backend capabilities with no contract field (Session 1, plan mode)
Triage test: does it produce a decision, a record, a health state, or an input opportunity for Hussain?
NO → already surfaced by its Chapter-02 registry row; note it and close. YES → surfacing brief below; design side places it (planogram row, schema+fixture extension, UI); then it wires like any section.

*Filled 2026-09-11 from `contract/backend_map.yaml` (Session 0), re-checked against contract 1.9.0.
Briefs state what needs a surface and why; they do not design one.*

| Capability | Where in backend | Produces (decision/record/health/input?) | Triage | Brief filed |
|---|---|---|---|---|
| Bitemporal cost registry (dated fee schedules, supersede-not-overwrite, stated gaps) | adaptive_apex/execution/cost_registry.py | decision | YES | B-1 below |
| Per-domain scenario verdicts (136-scenario oracle suite + gate scorer) | adaptive_apex/scenarios/ + gate_scorer | record | YES | B-2 below |
| Regime estimation (per-asset + cross-asset loops, fitted estimator) | scripts/regime_loop.py · scripts/cross_asset_loop.py · runtime/regime_parameters.py | input | YES | B-3 below |
| G1-CERT screened-vs-compliant claim gate | adaptive_apex/compliance/g1_cert.py | decision | YES | B-4 below |
| Opportunity replay (ruled missed-opportunity list replayed through stage probers) | adaptive_apex/health/stage_probers.py + data/health/opportunity_list.json | health | YES | B-5 below |
| Vault §-reference graph tooling (sectiongraph backlinks/report) | tools/sectiongraph.py | record | NO — its OUTPUT is what MX-27's governance graph consumes; the tool needs no surface of its own | closed |
| Capability inventory (generated does-this-exist check) | tools/capability_inventory.py | none — session tooling by design | NO — noted so it is not mistaken for missing | closed |

## Surfacing briefs

### B-1 · Cost schedule history and stated gaps
Every money figure the UI will show is priced through a registry that (a) resolves the fee that
applied THEN, not now — two Kraken schedules coexist because the fee genuinely doubled — and (b)
attaches stated gaps (unmeasured components declared, never zero). CR-019's envelopes now carry the
registry's basis SENTENCES, but no key renders the schedule HISTORY or the per-estimate exclusions.
Without a surface, a user reading a June figure beside a September figure cannot see they were priced
under different laws, and cannot see which cost components are interim. The brief: the schedules
table (instrument/venue/version/effective range/components) and the exclusions need a home — likely
near `envelopes`/`fills`, but placement is the design side's call. Blast radius: trade + money.

### B-2 · Per-domain scenario verdicts
The estate scores 136 governance scenarios across domains A–K with oracles; `stress` and `exams` show
aggregates only. The per-domain verdict grid is how the owner sees WHICH class of failure the estate
is proven against and which scenarios remain unscoreable (four are, for one shared reason — vault
open-items #54). Brief: a per-domain verdict record (domain, scenario count, scored/unscored, last
re-score date). Blast radius: crew/rules.

### B-3 · Regime state
Two standing loops maintain a fitted per-asset and joint regime view (R-EST-6, ruled parameters);
MX-02 already anticipates "fills+regime become bus fields" but no L key exists. Regime is an INPUT
opportunity: it changes what the owner should expect of every strategy's current performance. Brief:
current regime per admitted instrument + the joint view, with the estimator's fitted provenance.
Blast radius: chart + strategies.

### B-4 · The claim gate (screened vs compliant)
G1-CERT gates what may be ASSERTED about Sharia status outside engineering — AMOS is screened, not
compliant, and the gate enforces the distinction. The `sharia` key shows screening state but not the
claim boundary itself. This is a decision surface with real weight: the owner should see, in the
Sharia chapter, exactly what claim the estate is currently entitled to make and under which ruling.
Blast radius: sharia + settings.

### B-5 · Opportunity replay receipts
Fix class I: Hussain's ruled list of missed opportunities is replayed through per-stage probers, and
each miss is attributed to the exact pipeline stage that dropped it. `edge.missed` can carry the
count, but the per-stage attribution — WHERE the funnel loses ruled opportunities — is the actionable
health state and has no shape in the key. Brief: replay outcomes (opportunity, stage, verdict, date)
under the edge or crew surface. Blast radius: edge + crew.
