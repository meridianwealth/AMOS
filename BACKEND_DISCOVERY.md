# Session 0 · Backend discovery — the instruction for Claude Code

**Purpose.** The design side is complete and machine-readable: `design/apex_design.yaml` names every
field the interface consumes (58), every hard gate (12), every backend obligation, and the input
record it posts. What is *not* known is your backend. This session reads the repo and produces one
file — `contract/backend_map.yaml` — which is the missing half of the wiring charter.

**Mode.** Plan mode. Read-only. Write exactly one file. No code, no refactors, no emitters, no
"while I was in there" fixes. If you find a bug, note it in `findings:`; do not fix it.

---

## Paste this into Claude Code at the repo root

> Read `CHARTER.md`, `CLAUDE.md`, the `apex-contract` skill, and `design/apex_design.yaml`. Then read
> this repository and produce `contract/backend_map.yaml` following the template in
> `BACKEND_DISCOVERY.md` exactly — same keys, same order, one entry per item.
>
> Rules for this session: plan mode, read-only except that one file. Never guess a path — if you
> cannot find something, write `null` and add a line under `findings:` saying what you looked for and
> where. Quote real file paths and real symbol names; a plausible-sounding path is worse than `null`,
> because it will be wired. For every one of the 58 ledger keys in the design YAML, say where its data
> lives today, in what shape, and how far it is from the shape the interface expects. Do not propose
> solutions in this file — that is Session 1's job; this session establishes facts.
>
> Finish by printing a summary: counts of exists / derivable / missing / wrong-shape, the five things
> you are least sure about, and anything in the repo that has no place in the design at all.

---

## What I need from the backend — in order of how much it blocks

### 1 · Shape of the repo (blocks everything)
- Language, runtime version, package manager, how it is started, how tests are run.
- Directory map to two levels, with one line per directory saying what lives there.
- Entry points: the process(es) that run continuously, and what each one's main loop does.
- Is there an existing HTTP surface, or would `bridge/serve.py` be the first one? (charter D1/D3)

### 2 · The tick (blocks the emitter, and D2)
- What is the unit of "a cycle" today: bar close, loop pass, cron, event-driven?
- Where in the code does one cycle begin and end — file and function.
- Is there already a place where a cycle's results are collected before being written or logged?
  If yes, that is where `render_pages` attaches; give me its path and what it currently holds.
- Wall-clock cadence in practice, and whether it varies by instrument or session.

### 3 · Where state actually lives (blocks every section)
For each store: path, format, writer, reader, whether it is append-only, and its retention.
- the trading book / positions · order state · fills
- receipts or any signed-action log
- strategy records, exam or backtest results, trial registry
- component/health/checker state, heartbeats
- market data cache, screening results and their timestamps
- work orders, incidents, anything resembling a task list

### 4 · The five obligations the design cannot fake
These are behaviours, not fields. For each: does it exist today, where, and if not — what is the
nearest thing that does?
1. **Envelope and kill enforced server-side** (MX-08) — is size capped anywhere other than at the UI?
   Is there a kill path that flattens a pot, and has it ever been drilled?
2. **Screen on touch** (C-2.1) — where is the compliance screen invoked, and is it invoked *per order*
   or per listing/day? Show me the call site.
3. **Class admission → `tradable`** (CA-001/CA-002) — is there any notion of instrument class today,
   and anything that decides what may be traded at all?
4. **Bounded standing authorisation** (CR-006) — does anything schedule repeated actions? What bounds
   it, and what happens to it when a precondition fails?
5. **Learning events** (CR-007) — do any components change parameters at runtime? Where is that
   recorded, and does the record contain evidence and a downstream effect, or only the new value?

### 5 · Identity, signatures, and the receipt chain (MX-07)
- How is an action attributed to Hussain today, if at all?
- Is there any hashing or chaining of records? Any passkey/WebAuthn anywhere?
- If a record were altered on disk, what would notice?

### 6 · Feeds and witnesses (MX-10)
- Every external data source: what it provides, how it is fetched, cached, and rate-limited.
- Is any value currently sourced from more than one provider?
- Which of the 58 keys could carry *real* values today, and which would be synthetic (`[SIM]`) until a
  feed lands? I need that split explicitly — it decides what the interface is allowed to stop marking.

### 7 · Tests and the enforcement chain (feeds the drift graph)
- Test framework, how tests are run, current pass state, coverage if measured.
- For each hard gate in the design YAML: is there a test that would fail if the gate were violated?
  Name it, or say `none`. This is what the drift graph's `test` column consumes.
- Any CI, hooks, or pre-commit checks.

### 8 · Orphans (the reverse direction)
Anything the backend does that the design has no surface for. For each: what it produces, and whether
it produces a decision, a record, a health state, or an input opportunity. Do not assume it should be
surfaced — most will not be — but nothing should be silently invisible.

---

## The file you must produce · `contract/backend_map.yaml`

```yaml
meta:
  repo: <name>
  commit: <sha>
  language: <lang+version>
  read_at: <iso8601>
  design_yaml_version: 1.8.0        # must match design/apex_design.yaml meta.contract_version

runtime:
  entry_points: [{path: , kind: daemon|cli|job, does: }]
  start: <command>
  tests: <command>
  http_surface: {exists: true|false, path: , framework: }

tick:                                # answers charter D2
  unit: bar-close|loop-pass|cron|event
  defined_in: {file: , symbol: }
  collection_point: {file: , symbol: , currently_holds: }   # null if none — then render_pages is net-new
  wall_clock: <e.g. ~60s, varies by instrument>

stores:
  - name: , path: , format: , writer: , reader: , append_only: true|false, retention: , holds:

ledger:                              # one entry per key in design/apex_design.yaml ledger (58)
  <key>:
    source: <file/table/path or null>
    shape_today: <what the data looks like now>
    matches_design: yes|close|no
    status: exists|derivable|missing|wrong-shape
    note: <only if status is not `exists`>

obligations:                         # the five behaviours
  envelope_kill: {exists: , where: , drilled: , gap: }
  screen_on_touch: {exists: , call_site: , per: order|listing|day, gap: }
  class_admission: {exists: , where: , gap: }
  bounded_authorisation: {exists: , where: , bounds: , on_failure: , gap: }
  learning_events: {exists: , where: , has_evidence: , has_effect: , gap: }

identity:
  attribution: , hashing: , passkey: , tamper_evidence:

feeds:
  - name: , provides: , fetch: , cache: , witnesses: <n>, keys_it_could_make_real: []
sim_split:
  real_today: []                     # keys that could carry witnessed values now
  sim_until_feeds: []                # keys that must stay [SIM]

enforcement:                         # feeds the drift graph
  - gate: <hard gate text or clause id>
    test: <test name or none>
    file: 

orphans:
  - capability: , where: , produces: decision|record|health|input|none, note:

findings:                            # anything you looked for and could not find, plus surprises
  - looked_for: , searched: , conclusion:

summary:
  counts: {exists: , derivable: , missing: , wrong_shape: }
  least_certain: []                  # five things, most important first
  no_place_in_design: []
```

## What happens next
Session 1 turns `missing` and `wrong-shape` rows into CRs and fills `contract/WORKSHEET.md`'s
"actual source" column from this file. Session 2 builds the extractor, bridge and validator. Only then
does any emitter get written — and `node scripts/charter_audit.js` plus `node scripts/sweep.js` must
stay green throughout.
