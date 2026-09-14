# extract_contract.py — spec (implement in Session 2; the contract must be reproducible from the UI at any time)
Input: ui/apex_v107.html
0. PREFER the embedded machine spec: parse <script id="apex-spec"> first — it carries contract_version,
   hard gates, command/receipt schemas, bus topics, page contracts, and the coverage table (with
   ui/spec/defer/refused statuses). The L-derived schema (steps 1-3) supplies the field-level shape;
   the two must agree on contract_version. scripts/sweep_v74.js is the UI regression baseline — run it
   (node scripts/sweep.js) alongside check_contract.py; a red sweep blocks a section as surely as a red schema.
1. Locate the base `const L={...}` object and the `render_pages()` Object.assign block; evaluate them
   (a JS sandbox via node -e in a subprocess is acceptable: load the file's <script>, stub DOM, call
   render_pages(), JSON.stringify(L)). Do not re-type values by hand.
2. Emit contract/fixtures/L.golden.json (the evaluated L, plus meta:{contract_version:"1.0.0"}).
3. Derive contract/l.schema.json by example: walk the fixture; scalars→type; arrays→items from first
   element (tuple arrays of strings allowed as {type:array, items:{type:string}}); objects→required=all keys.
   additionalProperties true at the root (forward-compatible), false inside sections.
4. Emit contract/inputs.schema.json per SKILL.md's input record.
5. Idempotent: running twice yields byte-identical output. Print a key census (all top-level L keys)
   and append it under the worksheet table if keys are missing there.
# check_contract.py — spec
Validate state/L.json (or a path arg) against l.schema.json (jsonschema lib, --break-system-packages ok);
check meta.contract_version == schema version; report absent-required keys as FAIL with the owning
chapter named (map in SKILL.md); exit non-zero on any FAIL. `--fixture` validates the golden fixture (CI sanity).
