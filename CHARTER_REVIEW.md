# Charter review · round 2 · against ui/apex_v106.html (contract 1.8.0)

## Method
`scripts/charter_audit.js` now performs this audit mechanically: it evaluates the shipped oracle,
enumerates the real `L` (58 keys), parses `#apex-spec` (12 gates, 30 coverage rows), and checks 22
properties of the charter against them. Re-runnable; exits non-zero on any failure. This file records
what the run found.

## Round 2 findings — three real, all fixed
1. **Four backend obligations existed in the spec and nowhere in the charter.** MX-08 (server-enforced
   envelope and kill), MX-09 (push channel), MX-10 (three-witness feeds), MX-20 (class admission) are
   `st:"spec"` rows with **no L field** — so a section-by-section wiring pass would never encounter
   them. A wiring charter that omits them delivers a system whose envelope is a UI suggestion and
   whose feeds are unwitnessed, with no one having decided that. Now a named section in CHARTER.md,
   each with its stage marker, and each session must report whether its section depends on one.
   *This was the serious one.*
2. **CR-008 (drift) was not indexed** in the amendments list, though the file shipped.
3. **A stale key count** (57) in the Session 2 prompt after `L.drift` took it to 58. Also replaced the
   hard-coded sweep count with the rule that GREEN is the gate, not the number — the count grows with
   every design round and a number in prose goes stale by design.

## What the audit verifies on every run
- every emitted L key has a worksheet row and a skill census entry;
- contract version agrees across spec, skill, worksheet and sweep;
- key counts and sweep-size claims are not stale;
- every `st:"spec"` obligation is named in the charter;
- every CR/CA file is indexed;
- no charter file references a superseded oracle;
- the input `object` enum covers every object the UI actually posts (10 today);
- the hook still blocks `contract/` writes and runs the validator at Stop;
- the definition of done names both gates;
- all four behaviour laws are present.

## Unchanged since round 1 — owner action, not defects
D1 (repo layout), D2 (what "each tick" means), D3 (existing per-cycle emit file) remain unanswered.
ORPHANS.md, contract/fixtures/ and bridge/ are empty by design; Sessions 1 and 2 produce them.

## Limitation, restated
This proves the charter describes **the design**. It cannot prove sufficiency against **your backend**,
because no backend file has been read. Session 1 exists to close that, and every worksheet row still
has an empty "actual source" column until it does.
