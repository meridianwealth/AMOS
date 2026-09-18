# APEX wiring — rules that must never be lost
- Read .claude/skills/apex-contract/SKILL.md before touching anything contract-related.
- The UI never computes truth: facts flow only through state/L.json → GET /l.json. One read-only exception (CR-029, signed 2026-09-18): GET /vault/<note>.md shows a governance note verbatim; never parsed into a fact, never written.
- NEVER edit contract/ during an implementation task. Propose via contract/changes/CR-###.md and stop.
- Every task ends with: `python scripts/check_contract.py` — must pass before you consider work done.
- Emit atomically: write state/L.json.tmp then os.replace().
- Inputs ledger (state/inputs.jsonl) is append-only. Never rewrite a line.
- If the spec is silent on a section's meaning: do NOT assume — file the question in contract/changes/ and move on (SPEC SILENT rule).
- Bridge binds 127.0.0.1 only. No external calls from bridge or page.

# Obligations that live in the emitter, never the UI
- universe rows: `tradable` follows class admission; `screen.pass===false` ⇒ no order path anywhere.
- schedules: bounded standing authorisation (cap+count+expiry), re-screen each execution, pause and ask on failure.
- learned: emit only with evidence, named downstream effect and a receipt.
- every unwitnessed value carries its [SIM] flag; VERIFIED comes only from the venue.

# Start here
- `SESSION_INSTRUCTIONS.md` — the copy-paste prompts for every session, in order, with the definition of done for each.

# Machine-readable design
- `design/apex_design.yaml` is the design contract: 58 ledger keys with shapes, consumers and emitter obligations, plus gates, coverage, constitution↔test map and the input record. GENERATED — never hand-edit; regenerate with `node scripts/gen_design_yaml.js > design/apex_design.yaml`.
- `BACKEND_DISCOVERY.md` is Session 0: what to read in the repo and the exact YAML to produce.

# Commands
- Validate: `python scripts/check_contract.py`
- UI regression: `node scripts/sweep.js` (must be green before a section counts as done)
- Charter self-check: `node scripts/charter_audit.js` (proves the charter still describes the oracle it ships with — run it after any design change lands)
- Bridge: `python bridge/serve.py` (serves ui/, /l.json, /input on 127.0.0.1:8787)
- Regenerate contract from UI (design side only, never mid-task): `python scripts/extract_contract.py ui/apex_v107.html`
