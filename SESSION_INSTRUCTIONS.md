# Claude Code — session instructions
Everything below is copy-paste. Run the sessions in order; do not start one before the previous
session's output exists. Two gates must be green at the end of every session that writes code:
`node scripts/charter_audit.js` and `node scripts/sweep.js`.

---

## Session 0 · Pre-flight (Hussain, five minutes, no Claude Code)

    winget install OpenJS.NodeJS.LTS
    node --version                      # expect v20+ or v22+
    node scripts/charter_audit.js       # expect AUDIT GREEN
    node scripts/sweep.js               # expect SWEEP GREEN
    cp settings.example.json .claude/settings.json

Then open `CHARTER.md`, scroll to **Open decisions**, and write in:

    D1 · Repo layout: sibling repo — charter beside the backend; two append-only regimes stay separate.
    D2 · Tick: loop-pass (one emit per tester cycle, hourly today) PLUS an immediate emit on any bus
         event — kill.engaged, envelope.breach, receipt.filed, correction.filed, verdict.matured,
         run.*. Hourly alone would break the ≤2s material-transition acceptance line.
    D3 · Collection point: render_pages attaches at loop_tester.one_cycle; the per-cycle row dict is
         the seed. Net-new as an emitter, not as a collection point.

Backend discovery is already complete: `contract/backend_map.yaml`
(11 exists / 35 derivable / 7 missing / 5 wrong-shape).

---

## Session 1 · Map and propose — PLAN MODE, NO CODE

Paste:

> Read CHARTER.md (including the new D1/D2/D3 answers and the section "Backend obligations carried by
> the spec, not by any field"), CLAUDE.md, the apex-contract skill, design/apex_design.yaml and
> contract/backend_map.yaml. Parse `#apex-spec` inside ui/apex_v107.html.
>
> Produce three things and nothing else:
>
> 1. `contract/WORKSHEET.md` filled — for all 61 ledger keys (59 before 1.11.0, 58 before 1.10.0), set "actual source" from
>    backend_map.yaml and set status to exists | derivable | missing | wrong-shape. Where
>    backend_map and the design disagree on shape, the worksheet records the design's shape and the
>    status wrong-shape; do not reconcile them here.
> 2. `contract/ORPHANS.md` filled — every backend capability with no contract field, triaged by the
>    test in the skill: does it produce a decision, a record, a health state, or an input opportunity?
>    If no, note that its Chapter-02 registry row already surfaces it and close. If yes, write the
>    surfacing brief; do not design the surface.
> 3. Draft CRs in `contract/changes/` for the 12 missing and wrong-shape rows, numbered from CR-009.
>
> For each of the 7 **missing** rows state explicitly which it is: the data does not exist anywhere,
> or the data exists but nothing collects it. Those are different CRs and the distinction decides the
> work. For each of the 5 **wrong-shape** rows, the default is that the emitter moves to the contract;
> if you believe the contract should move instead, say so in the CR and stop — that is a design
> decision for the owner, not an implementation choice.
>
> Also report, per section, whether it depends on any of the five spec-level obligations (MX-07 hash
> chain, MX-08 server envelope and kill, MX-09 push channel, MX-10 witnessed feeds, MX-20 class
> admission). These have no fields, so wiring will never encounter them by accident.
>
> Do not write code. Do not edit contract/l.schema.json or the fixtures. Do not touch ui/.
> Finish with: counts by status, the five things you are least certain about, and every question you
> could not answer from the repo.

---

## Session 2 · Extractor, bridge, validator — fresh session

Paste:

> Implement, per scripts/extract_contract.spec.md:
>
> - `scripts/extract_contract.py` — evaluate the oracle's L (base object plus the render_pages
>   Object.assign block) in a stubbed DOM via node, emit contract/fixtures/L.golden.json and
>   contract/l.schema.json plus contract/inputs.schema.json. Idempotent: two runs, byte-identical
>   output. Print a key census and fail loudly if it is not 61 keys (59 before 1.11.0 on 2026-09-18; 58 before 1.10.0, 2026-09-16).
> - `scripts/check_contract.py` — validate state/L.json (or a path arg) against the schema; check
>   meta.contract_version equals the schema version (1.8.0); FAIL naming the owning chapter for any
>   absent required key; `--fixture` validates the golden fixture; non-zero exit on any FAIL.
> - `bridge/serve.py` — stdlib only, binds 127.0.0.1:8787, serves ui/ static, GET /l.json from
>   state/L.json, POST /input validates against inputs.schema.json, appends state/inputs.jsonl,
>   returns {id, state:"queued"}. No external calls. No telemetry.
>
> Definition of done: extractor idempotent and census = 58; `check_contract.py --fixture` green;
> the bridge serves the UI and Settings → Posture reads **live** with state/L.json set to the golden
> fixture; `node scripts/sweep.js` and `node scripts/charter_audit.js` both still green.
>
> Do not write any emitter in this session. Do not edit ui/. Do not edit contract/ other than the
> generated schema and fixture files.

---

## Session 3 · The monitoring slice — the first real emitter

This is the session that makes Overview live. Eleven keys only.

Paste:

> Implement `render_pages` at the collection point named in CHARTER.md D3, emitting **only** these
> keys each cycle, per D2 cadence (loop-pass plus immediate emit on bus events):
>
>     heartbeats · alive · checkers        → the health checker
>     joints · harmony · wip · tasks       → the four crews and what blocks them
>     learned · components                 → the learning loop and registry health
>     drift                                → the spec↔code survey
>     money · status                       → so the hero is not stale while the rest is live
>
> Rules for this session:
> - Write to state/L.json atomically: temp file then os.replace(). Never a partial file.
> - `meta.contract_version` accompanies every emit.
> - Anything not yet witnessed carries its [SIM] flag so the UI keeps marking it (charter law 11).
> - `drift.chain` rows that are not `aligned` must carry a reason and a filed work order; `surveyed`
>   must be a real walk timestamp, never "now" hardcoded (CR-008).
> - `learned` entries are emitted only with evidence, a named downstream effect and a receipt
>   (CR-007). If a component changes a parameter and you cannot cite those three, do not emit.
> - `joints` must carry real hand-off counts and medians — the crew graph's pulse rate IS the median,
>   so an invented number becomes an invented animation.
> - Every key not in the eleven keeps coming from the UI fixture; do not stub them server-side.
>
> Definition of done: `check_contract.py` green against the live state/L.json; sweep and audit green;
> with the bridge running, Overview shows real hand-off rates, real drift breaks and real learning
> marks; the worksheet rows for those eleven keys are updated to `exists`.
>
> Then have a fresh-context subagent review the diff against CHARTER.md: contract untouched, atomic
> write, no truth computed UI-side, [SIM] flags correct, obligations enforced in the emitter and not
> in the interface. Report gaps only.

---

## Sessions 4+ · Fan-out, one section per task

Same shape, one L section at a time, in the CHARTER build order. Every session ends with: both gates
green, worksheet row updated, subagent review, and a one-line note in the summary saying whether the
section depends on MX-07/08/09/10/20.

## Standing rules for every session
- `contract/` is read-only during implementation. Propose via `contract/changes/CR-###.md` and stop.
- Never edit `ui/` — the oracle is the design side's artifact; a UI change is a request back to chat.
- If the spec is silent on a section's meaning, do not assume: file the question and move on.
- A red sweep blocks a section exactly as a red schema does. Green is the gate, not the check count.
