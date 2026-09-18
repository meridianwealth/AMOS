# Run order — exact prompts (contract 1.8.0 · oracle ui/apex_v107.html)

## Before Session 1 (Hussain, five minutes)
- Answer D1 / D2 / D3 at the bottom of CHARTER.md and commit.
- `cp settings.example.json .claude/settings.json` (hook blocks writes to contract/, runs the
  validator at Stop).
- Check the charter still matches the design: `node scripts/charter_audit.js` → expect **AUDIT GREEN**.
- Check the sweep runs: `node scripts/sweep.js` → expect **SWEEP GREEN** (the count grows with the design — the word GREEN is the gate, not the number).

## Session 0 (plan mode) — backend discovery
Run **BACKEND_DISCOVERY.md** first: it is the instruction that asks the repo for everything the
charter still lacks, and it produces `contract/backend_map.yaml`. Session 1 cannot fill the worksheet
honestly without it.

## Session 1 (plan mode: Shift+Tab until "plan mode on")
"Read CHARTER.md, CLAUDE.md, the apex-contract skill, design/apex_design.yaml and
contract/backend_map.yaml (from Session 0), then parse #apex-spec inside
ui/apex_v107.html. Survey the backend: for every row in contract/WORKSHEET.md find the actual source
file/ledger and set its status. Pay particular attention to the five 'emitter obligations that are not
fields' at the foot of the worksheet — for each, say whether the backend can enforce it today. Then
sweep for capabilities with no contract field and fill contract/ORPHANS.md with triage. Do not write
code. Output: both files filled, plus draft CRs in contract/changes/ for every missing or wrong-shape
row."

## Session 2 (fresh session)
"Implement scripts/extract_contract.py and scripts/check_contract.py per
scripts/extract_contract.spec.md, and bridge/serve.py: 127.0.0.1:8787, serves ui/ static, GET /l.json
from state/L.json, POST /input validates against contract/inputs.schema.json, appends
state/inputs.jsonl, returns {id,state:'queued'}. Done when: the extractor is idempotent and its key
census lists all 61 keys (59 before 1.11.0 on 2026-09-18; 58 before 1.10.0, 2026-09-16); check_contract.py --fixture is green; the bridge serves the UI and Settings →
Posture reads 'live' with state/L.json = the golden fixture; and node scripts/sweep.js stays green."

## Sessions 3+ (one section per task, CHARTER build order)
"Wire section <name>: emitter per its WORKSHEET row (source <path>), into the render_pages step,
atomic write to state/L.json each tick (cadence per D2). Definition of done: check_contract.py green,
sweep green, the owning chapter renders live, worksheet row updated. If the section has an obligation
in CHARTER laws 8–11 (universe→derived permission, schedules→bounded authorisation, learned→evidence
rule, any synthetic→[SIM] flag), implement the obligation in the emitter — not in the UI — and say in
your summary how it is enforced. Then have a subagent review the diff against CHARTER.md: contract
untouched, atomic write, no truth computed UI-side, obligations enforced server-side. Report gaps only."

## The three sections that are behaviour, not data — handle with care
- **universe** (CR-004/005): `tradable` derives from class admission; `screen.pass===false` ⇒ no order path.
- **schedules** (CR-006): cap + count + expiry; re-screen per execution; pause-and-ask on any failure.
- **learned** (CR-007): emit only with evidence + downstream effect + receipt.
